"""PostgreSQL-backed request idempotency and concurrency tests."""

from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
import json
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.db.models import DEFAULT_TENANT_ID
from app.core.config import get_settings
from app.db.session import create_database_engine, create_session_factory
from app.main import create_app
from app.schemas.invoice import InvoiceCreate
from app.repositories.invoices import SqlAlchemyInvoiceRepository
from app.services.idempotency import canonical_invoice_request, invoice_request_fingerprint
from tests.conftest import DatabaseFixture
from tests.conftest import auth_headers


def invoice_payload(reference: str = "INV-IDEM-001") -> dict:
    return {
        "reference_number": reference,
        "seller": {"name": "Northwind Supplies", "tax_id": "SELLER-1"},
        "buyer": {"name": "Contoso Retail", "tax_id": "BUYER-1"},
        "currency": "inr",
        "issue_date": "2026-12-09",
        "line_items": [
            {"description": "Widget", "quantity": "2.000", "unit_price": "50.00", "tax_amount": "18.00"}
        ],
        "total_amount": "118.00",
    }


def post_invoice(client: TestClient, payload: dict, key: str):
    return client.post("/api/v1/invoices", json=payload, headers={"Idempotency-Key": key})


def test_same_key_replays_stable_invoice_response(database: DatabaseFixture) -> None:
    with TestClient(create_app(repository=database.repository), headers=auth_headers(database)) as client:
        first = post_invoice(client, invoice_payload(), "retry-after-timeout")
        second_payload = json.loads(json.dumps(invoice_payload(), sort_keys=True))
        second_payload["currency"] = "INR"
        second_payload["line_items"][0]["quantity"] = "2"
        second_payload["line_items"][0]["unit_price"] = "50"
        second_payload["total_amount"] = "118"
        replay = post_invoice(client, second_payload, "retry-after-timeout")

    assert first.status_code == replay.status_code == 201
    assert first.json() == replay.json()
    assert first.headers["Idempotency-Replayed"] == "false"
    assert replay.headers["Idempotency-Replayed"] == "true"
    with database.owner_engine.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM invoices")) == 1
        assert connection.scalar(text("SELECT count(*) FROM idempotency_records")) == 1
        state, response_status, invoice_id = connection.execute(
            text("SELECT state, response_status, invoice_id FROM idempotency_records")
        ).one()
        assert state == "completed"
        assert response_status == 201
        assert str(invoice_id) == first.json()["id"]


def test_replay_survives_a_new_application_repository(database: DatabaseFixture) -> None:
    settings = get_settings()
    assert settings.test_database_url
    with TestClient(create_app(repository=database.repository), headers=auth_headers(database)) as first_app:
        first = post_invoice(first_app, invoice_payload("INV-APP-RESTART"), "app-restart-key")
    restarted_engine = create_database_engine(settings.test_database_url)
    try:
        restarted_repository = SqlAlchemyInvoiceRepository(
            restarted_engine, create_session_factory(restarted_engine)
        )
        with TestClient(create_app(repository=restarted_repository), headers=auth_headers(database)) as second_app:
            replay = post_invoice(second_app, invoice_payload("INV-APP-RESTART"), "app-restart-key")
        assert replay.status_code == 201
        assert replay.headers["Idempotency-Replayed"] == "true"
        assert replay.json() == first.json()
    finally:
        restarted_engine.dispose()


def test_same_key_with_different_payload_is_409(database: DatabaseFixture) -> None:
    with TestClient(create_app(repository=database.repository), headers=auth_headers(database)) as client:
        created = post_invoice(client, invoice_payload(), "fixed-client-key")
        changed = invoice_payload()
        changed["buyer"]["name"] = "Different Buyer"
        conflict = post_invoice(client, changed, "fixed-client-key")

    assert created.status_code == 201
    assert conflict.status_code == 409
    assert conflict.json()["error"]["message"] == "This Idempotency-Key was already used with different invoice data."
    with database.owner_engine.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM invoices")) == 1
        assert connection.scalar(text("SELECT count(*) FROM idempotency_records")) == 1


def test_missing_or_malformed_key_is_rejected(database: DatabaseFixture) -> None:
    with TestClient(create_app(repository=database.repository), headers=auth_headers(database)) as client:
        missing = client.post("/api/v1/invoices", json=invoice_payload())
        malformed = post_invoice(client, invoice_payload(), "contains spaces")
        oversized = post_invoice(client, invoice_payload(), "k" * 129)
        openapi = client.get("/openapi.json").json()

    assert missing.status_code == malformed.status_code == oversized.status_code == 422
    key_parameter = next(
        item
        for item in openapi["paths"]["/api/v1/invoices"]["post"]["parameters"]
        if item["name"] == "Idempotency-Key"
    )
    assert key_parameter["required"] is True
    assert key_parameter["schema"]["minLength"] == 1
    assert key_parameter["schema"]["maxLength"] == 128
    replay_header = openapi["paths"]["/api/v1/invoices"]["post"]["responses"]["201"]["headers"]
    assert replay_header["Idempotency-Replayed"]["schema"]["enum"] == ["true", "false"]


def test_creation_log_does_not_include_raw_idempotency_key(database: DatabaseFixture) -> None:
    secret_like_key = "private-key-value-987654"
    with patch("app.api.v1.logger.info") as log_info:
        with TestClient(create_app(repository=database.repository), headers=auth_headers(database)) as client:
            response = post_invoice(client, invoice_payload(), secret_like_key)
    assert response.status_code == 201
    args, kwargs = log_info.call_args
    assert args == ("invoice creation completed",)
    assert kwargs["extra"]["operation"] == "invoice.create.v1"
    assert kwargs["extra"]["idempotency_replayed"] is False
    assert secret_like_key not in json.dumps({"message": args[0], "extra": kwargs["extra"]})
    assert "idempotency_key" not in kwargs["extra"]


def test_canonical_fingerprint_normalizes_json_order_and_decimal_scale() -> None:
    original = invoice_payload()
    reordered = json.loads(json.dumps(original, sort_keys=True))
    reordered["currency"] = "INR"
    reordered["line_items"][0]["quantity"] = "2"
    reordered["line_items"][0]["unit_price"] = "50"
    reordered["line_items"][0]["tax_amount"] = "18"
    reordered["total_amount"] = "118"

    first = InvoiceCreate.model_validate(original)
    second = InvoiceCreate.model_validate(reordered)
    assert canonical_invoice_request(first) == canonical_invoice_request(second)
    assert invoice_request_fingerprint(first) == invoice_request_fingerprint(second)

    changed = invoice_payload()
    changed["line_items"][0]["description"] = "Another item"
    assert invoice_request_fingerprint(InvoiceCreate.model_validate(changed)) != invoice_request_fingerprint(first)


def test_line_item_order_is_semantically_significant() -> None:
    payload = invoice_payload()
    payload["line_items"] = [
        {"description": "A", "quantity": "1", "unit_price": "50", "tax_amount": "0"},
        {"description": "B", "quantity": "1", "unit_price": "50", "tax_amount": "18"},
    ]
    payload["total_amount"] = "118"
    original = InvoiceCreate.model_validate(payload)
    reversed_payload = dict(payload)
    reversed_payload["line_items"] = list(reversed(payload["line_items"]))
    reversed_order = InvoiceCreate.model_validate(reversed_payload)
    assert invoice_request_fingerprint(original) != invoice_request_fingerprint(reversed_order)


def test_concurrent_same_key_creates_one_invoice_and_replays_other_responses(database: DatabaseFixture) -> None:
    def send(_: int):
        with TestClient(create_app(repository=database.repository), headers=auth_headers(database)) as client:
            return post_invoice(client, invoice_payload("INV-IDEM-CONCURRENT"), "concurrent-key")

    with ThreadPoolExecutor(max_workers=10) as pool:
        responses = list(pool.map(send, range(10)))

    assert [response.status_code for response in responses] == [201] * 10
    assert sum(response.headers["Idempotency-Replayed"] == "false" for response in responses) == 1
    assert len({response.json()["id"] for response in responses}) == 1
    with database.owner_engine.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM invoices")) == 1
        assert connection.scalar(text("SELECT count(*) FROM idempotency_records")) == 1


def test_same_key_concurrent_different_payloads_have_one_winner(database: DatabaseFixture) -> None:
    first_payload = invoice_payload("INV-IDEM-COMPETE-A")
    second_payload = invoice_payload("INV-IDEM-COMPETE-B")

    def send(payload: dict):
        with TestClient(create_app(repository=database.repository), headers=auth_headers(database)) as client:
            return post_invoice(client, payload, "contended-key")

    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(send, [first_payload, second_payload]))

    assert sorted(response.status_code for response in responses) == [201, 409]
    with database.owner_engine.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM invoices")) == 1
        assert connection.scalar(text("SELECT count(*) FROM idempotency_records")) == 1


def test_distinct_keys_and_business_references_are_not_blocked(database: DatabaseFixture) -> None:
    with TestClient(create_app(repository=database.repository), headers=auth_headers(database)) as client:
        responses = [
            post_invoice(client, invoice_payload(f"INV-INDEPENDENT-{index}"), f"independent-key-{index}")
            for index in range(10)
        ]
    assert all(response.status_code == 201 for response in responses)
    assert len({response.json()["id"] for response in responses}) == 10
    with database.owner_engine.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM invoices")) == 10
        assert connection.scalar(text("SELECT count(*) FROM idempotency_records")) == 10


def test_business_reference_is_unique_even_with_distinct_keys(database: DatabaseFixture) -> None:
    with TestClient(create_app(repository=database.repository), headers=auth_headers(database)) as client:
        first = post_invoice(client, invoice_payload("INV-BUSINESS-UNIQUE"), "business-key-a")
        duplicate = post_invoice(client, invoice_payload("INV-BUSINESS-UNIQUE"), "business-key-b")

    assert first.status_code == 201
    assert duplicate.status_code == 409
    with database.owner_engine.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM invoices")) == 1
        # Failed business transaction rolls back its idempotency claim too.
        assert connection.scalar(text("SELECT count(*) FROM idempotency_records")) == 1


def test_tenant_scope_isolation_and_api_does_not_expose_tenant_selection(database: DatabaseFixture) -> None:
    other_tenant = uuid4()
    with database.owner_engine.begin() as connection:
        connection.execute(
            text("INSERT INTO tenants (id, name, status) VALUES (:id, :name, 'active')"),
            {"id": other_tenant, "name": f"scope-test-{other_tenant}"},
        )
    payload = InvoiceCreate.model_validate(invoice_payload("INV-SCOPED-KEY"))
    fingerprint = invoice_request_fingerprint(payload)
    default_result = database.repository.create_idempotent(payload, "same-tenant-local-key", fingerprint)
    other_result = database.repository.create_idempotent(
        payload, "same-tenant-local-key", fingerprint, tenant_id=other_tenant
    )
    assert default_result.record.id != other_result.record.id

    with TestClient(create_app(repository=database.repository), headers=auth_headers(database)) as client:
        assert client.get(f"/api/v1/invoices/{other_result.record.id}").status_code == 404
        operation = client.post("/api/v1/invoices", json=invoice_payload(), headers={"Idempotency-Key": "api-scope"})
        assert operation.status_code == 201
        openapi = client.get("/openapi.json").json()
        header_parameters = openapi["paths"]["/api/v1/invoices"]["post"]["parameters"]
        assert all(item["name"].lower() != "tenant-id" for item in header_parameters)


def test_invoice_failure_rolls_back_invoice_items_and_idempotency_claim(database: DatabaseFixture) -> None:
    valid = InvoiceCreate.model_validate(invoice_payload("INV-ROLLBACK-IDEM"))
    invalid_line = valid.line_items[0].model_copy(update={"quantity": Decimal("0.000")})
    invalid = valid.model_copy(update={"line_items": [invalid_line]})
    fingerprint = invoice_request_fingerprint(valid)

    with pytest.raises(IntegrityError):
        database.repository.create_idempotent(invalid, "retry-after-db-failure", fingerprint)
    with database.owner_engine.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM invoices")) == 0
        assert connection.scalar(text("SELECT count(*) FROM invoice_items")) == 0
        assert connection.scalar(text("SELECT count(*) FROM idempotency_records")) == 0

    recovered = database.repository.create_idempotent(valid, "retry-after-db-failure", fingerprint)
    assert recovered.replayed is False
