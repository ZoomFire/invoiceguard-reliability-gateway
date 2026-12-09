"""Reproduce check-then-insert duplication in a disposable test-only table."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

from sqlalchemy import text
from sqlalchemy.engine import make_url

from app.core.config import get_settings
from app.db.session import create_database_engine


def main() -> None:
    settings = get_settings()
    if not settings.test_migration_database_url:
        raise RuntimeError("TEST_MIGRATION_DATABASE_URL is required.")
    url = make_url(settings.test_migration_database_url)
    if url.database != "invoiceguard_test" or url.host not in ("127.0.0.1", "localhost"):
        raise RuntimeError("Refusing to run: this lab is restricted to local invoiceguard_test.")

    engine = create_database_engine(settings.test_migration_database_url)
    table = f"race_lab_{uuid4().hex}"
    quoted_table = f'"{table}"'
    barrier = Barrier(2)
    try:
        with engine.begin() as connection:
            connection.execute(text(f"CREATE TABLE {quoted_table} (business_key text NOT NULL)"))

        def unsafe_request(_: int) -> int:
            with engine.begin() as connection:
                exists = connection.scalar(
                    text(f"SELECT count(*) FROM {quoted_table} WHERE business_key = :key"), {"key": "same-invoice"}
                )
                barrier.wait(timeout=15)
                if exists == 0:
                    connection.execute(
                        text(f"INSERT INTO {quoted_table} (business_key) VALUES (:key)"),
                        {"key": "same-invoice"},
                    )
                return int(exists)

        with ThreadPoolExecutor(max_workers=2) as pool:
            observed_before_insert = list(pool.map(unsafe_request, range(2)))
        with engine.connect() as connection:
            rows = connection.scalar(text(f"SELECT count(*) FROM {quoted_table} WHERE business_key = 'same-invoice'"))
        print(f"Both requests observed an existing-row count of zero: {observed_before_insert == [0, 0]}")
        print(f"Rows inserted without a database UNIQUE constraint: {rows}")
        print("This table is an intentionally unsafe teaching lab; the invoice endpoint never uses this pattern.")
    finally:
        with engine.begin() as connection:
            connection.execute(text(f"DROP TABLE IF EXISTS {quoted_table}"))
        engine.dispose()


if __name__ == "__main__":
    main()
