"""PostgreSQL persistence, constraints, and transaction tests."""

from decimal import Decimal
from uuid import UUID

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import inspect, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError

from app.core.config import get_settings
from app.db.models import DEFAULT_TENANT_ID, InvoiceItemModel, InvoiceModel
from app.db.session import create_database_engine, create_session_factory
from app.main import create_app
from app.repositories.invoices import SqlAlchemyInvoiceRepository
from tests.conftest import DatabaseFixture
from tests.conftest import auth_headers
from tests.conftest import unused_loopback_port


def invoice_payload(reference: str = "INV-DB-001") -> dict:
    return {
        "reference_number": reference,
        "seller": {"name": "Northwind Supplies", "tax_id": "SELLER-1"},
        "buyer": {"name": "Contoso Retail", "tax_id": "BUYER-1"},
        "currency": "INR",
        "issue_date": "2026-12-09",
        "line_items": [
            {"description": "Widget", "quantity": "2.000", "unit_price": "50.00", "tax_amount": "18.00"}
        ],
        "total_amount": "118.00",
    }


def test_migration_version_and_tables_exist(database: DatabaseFixture) -> None:
    inspector = inspect(database.owner_engine)
    assert {"tenants", "invoices", "invoice_items", "idempotency_records", "provider_submissions", "processing_jobs", "audit_events", "worker_heartbeats", "api_keys", "webhook_integrations", "webhook_events", "alembic_version"}.issubset(
        set(inspector.get_table_names())
    )
    with database.owner_engine.connect() as connection:
        revision = connection.scalar(text("SELECT version_num FROM alembic_version"))
    assert revision == "20261209_07"


def test_postgres_persists_invoice_and_related_items(database: DatabaseFixture) -> None:
    with TestClient(create_app(repository=database.repository), headers=auth_headers(database)) as client:
        created = client.post(
            "/api/v1/invoices", json=invoice_payload(), headers={"Idempotency-Key": "persist-created"}
        ).json()
        retrieved = client.get(f"/api/v1/invoices/{created['id']}").json()
    assert retrieved["line_items"][0]["description"] == "Widget"
    with database.engine.connect() as connection:
        row = connection.execute(
            text("SELECT total_amount, subtotal, tax_amount FROM invoices WHERE reference_number = :ref"),
            {"ref": "INV-DB-001"},
        ).one()
        item_row = connection.execute(
            text("SELECT quantity, line_total FROM invoice_items WHERE invoice_id = :id"),
            {"id": UUID(created["id"])},
        ).one()
    assert row.total_amount == Decimal("118.00")
    assert row.subtotal == Decimal("100.00")
    assert row.tax_amount == Decimal("18.00")
    assert item_row.quantity == Decimal("2.000")
    assert item_row.line_total == Decimal("118.00")


def test_line_extensions_use_half_up_rounding_before_persistence(database: DatabaseFixture) -> None:
    payload = invoice_payload("INV-ROUND-HALF-UP")
    payload["line_items"] = [
        {"description": "Half-cent A", "quantity": "0.001", "unit_price": "5.00", "tax_amount": "0.00"},
        {"description": "Half-cent B", "quantity": "0.001", "unit_price": "5.00", "tax_amount": "0.00"},
    ]
    payload["total_amount"] = "0.02"

    with TestClient(create_app(repository=database.repository), headers=auth_headers(database)) as client:
        response = client.post(
            "/api/v1/invoices", json=payload, headers={"Idempotency-Key": "round-half-up-lines"}
        )
    assert response.status_code == 201

    with database.engine.connect() as connection:
        invoice = connection.execute(
            text("SELECT subtotal, tax_amount, total_amount FROM invoices WHERE reference_number = :ref"),
            {"ref": "INV-ROUND-HALF-UP"},
        ).one()
        line_totals = connection.execute(
            text("SELECT line_total FROM invoice_items WHERE invoice_id = :id ORDER BY position"),
            {"id": UUID(response.json()["id"])},
        ).scalars().all()
    assert invoice.subtotal == Decimal("0.02")
    assert invoice.tax_amount == Decimal("0.00")
    assert invoice.total_amount == Decimal("0.02")
    assert line_totals == [Decimal("0.01"), Decimal("0.01")]


def test_database_unique_constraint_rejects_duplicate_reference(database: DatabaseFixture) -> None:
    with TestClient(create_app(repository=database.repository), headers=auth_headers(database)) as client:
        assert client.post(
            "/api/v1/invoices", json=invoice_payload(), headers={"Idempotency-Key": "unique-first"}
        ).status_code == 201
        duplicate = client.post(
            "/api/v1/invoices", json=invoice_payload(), headers={"Idempotency-Key": "unique-second"}
        )
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "conflict"
    with database.owner_engine.connect() as connection:
        constraint_exists = connection.scalar(
            text(
                "SELECT EXISTS (SELECT 1 FROM pg_constraint "
                "WHERE conname = 'uq_invoices_tenant_reference')"
            )
        )
    assert constraint_exists is True


def test_failed_invoice_item_insert_rolls_back_invoice_header(database: DatabaseFixture) -> None:
    from datetime import date

    invoice = InvoiceModel(
        tenant_id=DEFAULT_TENANT_ID,
        reference_number="INV-ROLLBACK-001",
        seller_name="Seller",
        buyer_name="Buyer",
        currency="INR",
        issue_date=date(2026, 12, 9),
        subtotal=Decimal("10.00"),
        tax_amount=Decimal("0.00"),
        total_amount=Decimal("10.00"),
    )
    with pytest.raises(IntegrityError):
        with database.session_factory.begin() as session:
            session.add(invoice)
            session.flush()
            session.add(
                InvoiceItemModel(
                    invoice_id=invoice.id,
                    position=1,
                    description="Invalid zero-quantity line",
                    quantity=Decimal("0.000"),
                    unit_price=Decimal("10.00"),
                    tax_amount=Decimal("0.00"),
                    line_total=Decimal("0.00"),
                )
            )
            session.flush()
    with database.owner_engine.connect() as connection:
        count = connection.scalar(
            text("SELECT COUNT(*) FROM invoices WHERE reference_number = 'INV-ROLLBACK-001'")
        )
    assert count == 0


def test_database_readiness_failure_is_reported_as_503() -> None:
    settings = get_settings()
    assert settings.test_database_url
    unavailable_url = make_url(settings.test_database_url).set(port=unused_loopback_port())
    engine = create_database_engine(unavailable_url.render_as_string(hide_password=False))
    repository = SqlAlchemyInvoiceRepository(engine, create_session_factory(engine))
    try:
        with TestClient(create_app(repository=repository)) as client:
            response = client.get("/ready")
        assert response.status_code == 503
        assert response.json() == {"status": "not_ready"}
    finally:
        engine.dispose()
