"""HTTP-level tests for the Phase 1 API."""

from collections.abc import Iterator
from uuid import uuid4

from fastapi.testclient import TestClient
import pytest

from app.main import create_app
from app.core.auth import issue_api_key
from app.db.models import DEFAULT_TENANT_ID
from tests.conftest import DatabaseFixture


@pytest.fixture
def client(database: DatabaseFixture) -> Iterator[TestClient]:
    credential, _ = issue_api_key(database.session_factory, DEFAULT_TENANT_ID, ["*"])
    with TestClient(create_app(repository=database.repository), headers={"X-API-Key": credential}) as test_client:
        yield test_client


def valid_invoice(reference: str = "INV-TEST-001") -> dict:
    return {
        "reference_number": reference,
        "seller": {"name": "Northwind Supplies", "tax_id": "SELLER-1"},
        "buyer": {"name": "Contoso Retail", "tax_id": "BUYER-1"},
        "currency": "inr",
        "issue_date": "2026-12-09",
        "line_items": [
            {
                "description": "Widget",
                "quantity": "2.000",
                "unit_price": "50.00",
                "tax_amount": "18.00",
            }
        ],
        "total_amount": "118.00",
    }


def post_invoice(client: TestClient, payload: dict, key: str | None = None):
    return client.post(
        "/api/v1/invoices",
        json=payload,
        headers={"Idempotency-Key": key or f"test-{uuid4()}"},
    )


def test_health_and_readiness(client: TestClient) -> None:
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/ready").json() == {"status": "ready", "storage": "postgresql"}


def test_api_info(client: TestClient) -> None:
    assert client.get("/api/v1").json() == {"name": "InvoiceGuard API", "version": "v1"}


def test_create_invoice_returns_201_and_correlation_id(client: TestClient) -> None:
    response = client.post(
        "/api/v1/invoices",
        json=valid_invoice(),
        headers={"Idempotency-Key": "test-create", "X-Request-ID": "bad"},
    )
    assert response.status_code == 201
    assert response.headers["X-Request-ID"]
    body = response.json()
    assert body["reference_number"] == "INV-TEST-001"
    assert body["total_amount"] == "118.00"
    assert body["currency"] == "INR"
    assert body["status"] == "received"


def test_missing_required_field_is_standardized_422(client: TestClient) -> None:
    payload = valid_invoice()
    del payload["buyer"]
    response = post_invoice(client, payload)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"
    assert response.json()["error"]["details"]


def test_malformed_json_uses_standard_validation_envelope(client: TestClient) -> None:
    response = client.post(
        "/api/v1/invoices",
        content='{"reference_number":',
        headers={"Content-Type": "application/json", "Idempotency-Key": "test-malformed"},
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


@pytest.mark.parametrize(
    ("field", "value"),
    [("quantity", "-1.000"), ("quantity", "0.000"), ("unit_price", "-0.01")],
)
def test_invalid_monetary_or_quantity_values_are_rejected(
    client: TestClient, field: str, value: str
) -> None:
    payload = valid_invoice()
    payload["line_items"][0][field] = value
    assert post_invoice(client, payload).status_code == 422


def test_total_mismatch_is_rejected(client: TestClient) -> None:
    payload = valid_invoice()
    payload["total_amount"] = "117.99"
    response = post_invoice(client, payload)
    assert response.status_code == 422
    assert "calculated demo total" in response.json()["error"]["details"][0]["message"]


def test_float_money_input_is_rejected(client: TestClient) -> None:
    payload = valid_invoice()
    payload["line_items"][0]["unit_price"] = 50.0
    assert post_invoice(client, payload).status_code == 422


def test_retrieve_existing_and_missing_invoice(client: TestClient) -> None:
    created = post_invoice(client, valid_invoice()).json()
    retrieved = client.get(f"/api/v1/invoices/{created['id']}")
    assert retrieved.status_code == 200
    assert retrieved.json()["id"] == created["id"]

    missing = client.get("/api/v1/invoices/not-a-real-id")
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "not_found"


def test_duplicate_reference_returns_409(client: TestClient) -> None:
    assert post_invoice(client, valid_invoice(), "business-ref-first").status_code == 201
    response = post_invoice(client, valid_invoice(), "business-ref-second")
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "conflict"


def test_pagination_returns_requested_page(client: TestClient) -> None:
    for index in range(3):
        assert client.post(
            "/api/v1/invoices", json=valid_invoice(f"INV-PAGE-{index}"), headers={"Idempotency-Key": f"page-{index}"}
        ).status_code == 201
    response = client.get("/api/v1/invoices?page=2&page_size=2")
    assert response.status_code == 200
    assert response.json()["page"] == 2
    assert response.json()["page_size"] == 2
    assert response.json()["total"] == 3
    assert len(response.json()["items"]) == 1


def test_invalid_pagination_is_rejected(client: TestClient) -> None:
    assert client.get("/api/v1/invoices?page=0").status_code == 422
