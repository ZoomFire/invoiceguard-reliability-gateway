"""HTTP integration tests through an independent loopback mock process."""

from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
import socket
from threading import Thread
import time
from uuid import uuid4

from fastapi.testclient import TestClient
import httpx
import pytest
import uvicorn

from app.main import create_app
from app.providers.mock_marmin import MockMarminProvider, create_http_client
from app.providers.submissions import SqlAlchemyProviderSubmissionRepository
from mock_provider.main import create_mock_app
from tests.conftest import DatabaseFixture
from tests.test_api import valid_invoice


@pytest.fixture
def mock_provider_url(tmp_path) -> Iterator[str]:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    server = uvicorn.Server(
        uvicorn.Config(create_mock_app(tmp_path / "provider.sqlite3"), host="127.0.0.1", port=port, log_level="error")
    )
    thread = Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 5
    while not server.started and time.monotonic() < deadline:
        time.sleep(0.01)
    assert server.started
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        server.should_exit = True
        thread.join(timeout=5)


@pytest.fixture
def provider_client(database: DatabaseFixture, mock_provider_url: str) -> Iterator[TestClient]:
    http_client = create_http_client(mock_provider_url, timeout_seconds=0.2)
    provider = MockMarminProvider(http_client)
    submissions = SqlAlchemyProviderSubmissionRepository(database.engine, database.session_factory)
    try:
        with TestClient(create_app(repository=database.repository, provider=provider, submission_repository=submissions)) as client:
            yield client
    finally:
        http_client.close()


def make_invoice(client: TestClient, reference: str) -> str:
    response = client.post(
        "/api/v1/invoices",
        json=valid_invoice(reference),
        headers={"Idempotency-Key": f"provider-test-{uuid4()}"},
    )
    assert response.status_code == 201
    return response.json()["id"]


def test_provider_submission_is_separate_from_invoice_create_replay(
    provider_client: TestClient, mock_provider_url: str
) -> None:
    with httpx.Client(base_url=mock_provider_url) as mock:
        assert mock.get("/v1/stats").json() == {"invoice_count": 0, "call_count": 0}
    payload = valid_invoice("INV-PROVIDER-REPLAY")
    key = "provider-local-replay"
    first = provider_client.post("/api/v1/invoices", json=payload, headers={"Idempotency-Key": key})
    assert first.status_code == 201
    invoice_id = first.json()["id"]
    second = provider_client.post("/api/v1/invoices", json=payload, headers={"Idempotency-Key": key})
    assert second.status_code == 201
    assert second.headers["Idempotency-Replayed"] == "true"
    with httpx.Client(base_url=mock_provider_url) as mock:
        assert mock.get("/v1/stats").json() == {"invoice_count": 0, "call_count": 0}

    submitted = provider_client.post(f"/api/v1/invoices/{invoice_id}/provider-submissions")
    assert submitted.status_code == 202
    assert submitted.json()["status"] == "accepted"
    repeated = provider_client.post(f"/api/v1/invoices/{invoice_id}/provider-submissions")
    assert repeated.status_code == 202
    assert repeated.json()["id"] == submitted.json()["id"]
    with httpx.Client(base_url=mock_provider_url) as mock:
        assert mock.get("/v1/stats").json() == {"invoice_count": 1, "call_count": 1}


def test_after_accept_timeout_is_uncertain_then_status_lookup_finds_acceptance(provider_client: TestClient) -> None:
    invoice_id = make_invoice(provider_client, "INV-AFTER-TIMEOUT")
    response = provider_client.post(
        f"/api/v1/invoices/{invoice_id}/provider-submissions",
        headers={"X-Mock-Scenario": "after_accept_timeout"},
    )
    assert response.status_code == 504
    assert response.json()["error"]["code"] == "provider_outcome_uncertain"
    submission_id = response.json()["submission"]["id"]
    refreshed = provider_client.get(f"/api/v1/provider-submissions/{submission_id}")
    assert refreshed.status_code == 200
    assert refreshed.json()["status"] == "accepted"
    repeated = provider_client.post(f"/api/v1/invoices/{invoice_id}/provider-submissions")
    assert repeated.status_code == 202
    assert repeated.json()["status"] == "accepted"


def test_before_accept_timeout_remains_uncertain_and_is_not_resubmitted(provider_client: TestClient) -> None:
    invoice_id = make_invoice(provider_client, "INV-BEFORE-TIMEOUT")
    response = provider_client.post(
        f"/api/v1/invoices/{invoice_id}/provider-submissions",
        headers={"X-Mock-Scenario": "before_accept_timeout"},
    )
    assert response.status_code == 504
    submission_id = response.json()["submission"]["id"]
    refreshed = provider_client.get(f"/api/v1/provider-submissions/{submission_id}")
    assert refreshed.status_code == 200
    assert refreshed.json()["status"] == "uncertain"
    repeated = provider_client.post(f"/api/v1/invoices/{invoice_id}/provider-submissions")
    assert repeated.status_code == 409


def test_malformed_success_response_requires_status_lookup(provider_client: TestClient) -> None:
    invoice_id = make_invoice(provider_client, "INV-MALFORMED")
    response = provider_client.post(
        f"/api/v1/invoices/{invoice_id}/provider-submissions",
        headers={"X-Mock-Scenario": "malformed"},
    )
    assert response.status_code == 504
    refreshed = provider_client.get(f"/api/v1/provider-submissions/{response.json()['submission']['id']}")
    assert refreshed.status_code == 200
    assert refreshed.json()["status"] == "accepted"


@pytest.mark.parametrize(
    ("scenario", "expected_status", "expected_code"),
    [("validation", "validation_failed", "http_422"), ("rate_limit", "rejected", "http_429"), ("unavailable", "uncertain", "unavailable")],
)
def test_provider_failures_are_normalized_and_persisted(
    provider_client: TestClient, scenario: str, expected_status: str, expected_code: str
) -> None:
    invoice_id = make_invoice(provider_client, f"INV-{scenario.upper()}")
    response = provider_client.post(
        f"/api/v1/invoices/{invoice_id}/provider-submissions",
        headers={"X-Mock-Scenario": scenario},
    )
    assert response.status_code == 202
    assert response.json()["status"] == expected_status
    assert response.json()["error_code"] == expected_code
    if scenario == "rate_limit":
        assert response.json()["retry_after_seconds"] == 3


def test_mock_provider_idempotent_external_reference_returns_same_invoice(mock_provider_url: str) -> None:
    with httpx.Client(base_url=mock_provider_url) as client:
        payload = {
            "external_reference": "stable-reference",
            "invoice_id": "local-id",
            "reference_number": "INV-DUP",
            "currency": "INR",
            "total_amount": "118.00",
        }
        first = client.post("/v1/invoices", json=payload)
        second = client.post("/v1/invoices", json=payload, headers={"X-Mock-Scenario": "duplicate"})

    def send_duplicate() -> httpx.Response:
        with httpx.Client(base_url=mock_provider_url) as client:
            return client.post("/v1/invoices", json=payload)

    with ThreadPoolExecutor(max_workers=8) as pool:
        concurrent = list(pool.map(lambda _: send_duplicate(), range(8)))
    results = [first, second, *concurrent]
    assert all(response.status_code == 200 for response in results)
    assert len({response.json()["provider_invoice_id"] for response in results}) == 1
    with httpx.Client(base_url=mock_provider_url) as client:
        assert client.get("/v1/stats").json()["invoice_count"] == 1


@pytest.mark.parametrize(
    "url",
    [
        "http://169.254.169.254",
        "http://example.com",
        "https://127.0.0.1:8010",
        "http://user:secret@127.0.0.1:8010",
        "http://127.0.0.1:8010/unexpected-path",
    ],
)
def test_mock_http_client_rejects_non_loopback_destinations(url: str) -> None:
    with pytest.raises(ValueError, match="loopback only"):
        create_http_client(url)
