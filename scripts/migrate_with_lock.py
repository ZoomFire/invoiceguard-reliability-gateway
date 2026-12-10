"""Run Alembic once at a time across concurrently deploying services."""

import os
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import text

from app.db.session import create_database_engine

LOCK_ID = 736_294_105_331


def main() -> None:
    migration_url = os.environ.get("DATABASE_MIGRATION_URL")
    if not migration_url:
        raise RuntimeError("DATABASE_MIGRATION_URL must point to the deployment database.")

    root = Path(__file__).resolve().parent.parent
    engine = create_database_engine(migration_url)
    try:
        with engine.connect() as lock_connection:
            lock_connection.execute(text("SELECT pg_advisory_lock(:lock_id)"), {"lock_id": LOCK_ID})
            try:
                command.upgrade(Config(str(root / "alembic.ini")), "head")
            finally:
                lock_connection.execute(text("SELECT pg_advisory_unlock(:lock_id)"), {"lock_id": LOCK_ID})
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
