"""Per-test isolation for the dedicated PostgreSQL test database."""

from collections.abc import Iterator
from dataclasses import dataclass

import pytest
from sqlalchemy import Engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.db.session import create_database_engine, create_session_factory
from app.repositories.invoices import SqlAlchemyInvoiceRepository


@dataclass
class DatabaseFixture:
    engine: Engine
    owner_engine: Engine
    session_factory: sessionmaker[Session]
    repository: SqlAlchemyInvoiceRepository


@pytest.fixture
def database() -> Iterator[DatabaseFixture]:
    settings = get_settings()
    if not settings.test_database_url or not settings.test_migration_database_url:
        raise RuntimeError("Run scripts/setup_local_postgres.ps1 and migrate the test database first.")
    owner_engine = create_database_engine(settings.test_migration_database_url)
    engine = create_database_engine(settings.test_database_url)
    try:
        with owner_engine.begin() as connection:
            connection.execute(text("TRUNCATE TABLE worker_heartbeats, audit_events, processing_jobs, provider_submissions, idempotency_records, invoice_items, invoices"))
        factory = create_session_factory(engine)
        yield DatabaseFixture(
            engine=engine,
            owner_engine=owner_engine,
            session_factory=factory,
            repository=SqlAlchemyInvoiceRepository(engine, factory),
        )
    finally:
        engine.dispose()
        owner_engine.dispose()
