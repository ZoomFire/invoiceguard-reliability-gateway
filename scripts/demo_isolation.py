"""Compare PostgreSQL READ COMMITTED and REPEATABLE READ snapshots."""

from sqlalchemy import text

from app.core.config import get_settings
from app.db.session import create_database_engine


TABLE = "invoiceguard_isolation_demo"


def read_value(connection) -> int:
    return connection.execute(text(f"SELECT value FROM {TABLE} WHERE id = 1")).scalar_one()


def main() -> None:
    settings = get_settings()
    if not settings.test_migration_database_url:
        raise RuntimeError("Configure the dedicated test database first.")
    engine = create_database_engine(settings.test_migration_database_url)
    created = False
    try:
        with engine.begin() as connection:
            exists = connection.execute(
                text("SELECT to_regclass(:table_name)"), {"table_name": f"public.{TABLE}"}
            ).scalar_one()
            if exists is not None:
                raise RuntimeError(f"Refusing to overwrite existing test table {TABLE}.")
            connection.execute(text(f"CREATE TABLE {TABLE} (id integer PRIMARY KEY, value integer NOT NULL)"))
            connection.execute(text(f"INSERT INTO {TABLE} (id, value) VALUES (1, 1)"))
            created = True

        with engine.connect().execution_options(isolation_level="READ COMMITTED") as first:
            first_transaction = first.begin()
            try:
                print(f"READ COMMITTED, session A first read: {read_value(first)}")
                with engine.begin() as second:
                    second.execute(text(f"UPDATE {TABLE} SET value = 2 WHERE id = 1"))
                print("Session B updated value to 2 and committed.")
                print(f"READ COMMITTED, session A second read: {read_value(first)}")
            finally:
                first_transaction.rollback()

        with engine.connect().execution_options(isolation_level="REPEATABLE READ") as first:
            first_transaction = first.begin()
            try:
                print(f"REPEATABLE READ, session A first read: {read_value(first)}")
                with engine.begin() as second:
                    second.execute(text(f"UPDATE {TABLE} SET value = 3 WHERE id = 1"))
                print("Session B updated value to 3 and committed.")
                print(f"REPEATABLE READ, session A second read: {read_value(first)}")
            finally:
                first_transaction.rollback()
    finally:
        if created:
            with engine.begin() as connection:
                connection.execute(text(f"DROP TABLE {TABLE}"))
        engine.dispose()


if __name__ == "__main__":
    main()
