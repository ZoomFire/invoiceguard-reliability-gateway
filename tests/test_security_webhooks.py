"""PostgreSQL integration tests for credential scope and signed webhook inbox."""

import hashlib
import json
import socket
import sqlite3
import time
from datetime import datetime, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor
from threading import Thread
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.engine import make_url
import httpx
import uvicorn

from app.core.auth import issue_api_key, revoke_api_key
from app.core.config import get_settings
from app.core.webhook_signatures import sign_mock_webhook
from app.db.models import DEFAULT_TENANT_ID, WebhookIntegrationModel
from app.db.session import create_database_engine, create_session_factory
from app.main import create_app
from app.repositories.webhooks import SqlAlchemyWebhookRepository
from app.repositories.jobs import SqlAlchemyJobRepository
from tests.conftest import DatabaseFixture, auth_headers, unused_loopback_port
from tests.test_api import valid_invoice
from mock_provider.main import create_mock_app, webhook_receiver_is_allowed


def test_portfolio_webhook_receiver_is_confined_to_private_api_service() -> None:
    from app.core.config import Settings

    private_service = Settings.model_validate({
        "app_env": "portfolio",
        "mock_webhook_secret": "synthetic-only-secret",
        "invoiceguard_webhook_url": "http://api:8000/api/v1/webhooks/mock-provider",
    })
    public_target = Settings.model_validate({
        "app_env": "portfolio",
        "mock_webhook_secret": "synthetic-only-secret",
        "invoiceguard_webhook_url": "http://attacker.example/api/v1/webhooks/mock-provider",
    })
    wrong_path = Settings.model_validate({
        "app_env": "portfolio",
        "mock_webhook_secret": "synthetic-only-secret",
        "invoiceguard_webhook_url": "http://api:8000/other",
    })
    generated_private_host = Settings.model_validate({
        "app_env": "portfolio",
        "mock_webhook_secret": "synthetic-only-secret",
        "invoiceguard_webhook_url": "http://invoiceguard-api-a1b2:10000/api/v1/webhooks/mock-provider",
        "mock_webhook_allowed_host": "invoiceguard-api-a1b2",
    })
    unlisted_host = Settings.model_validate({
        "app_env": "portfolio",
        "mock_webhook_secret": "synthetic-only-secret",
        "invoiceguard_webhook_url": "http://invoiceguard-api-evil:10000/api/v1/webhooks/mock-provider",
        "mock_webhook_allowed_host": "invoiceguard-api-a1b2",
    })

    assert webhook_receiver_is_allowed(private_service)
    assert not webhook_receiver_is_allowed(public_target)
    assert not webhook_receiver_is_allowed(wrong_path)
    assert webhook_receiver_is_allowed(generated_private_host)
    assert not webhook_receiver_is_allowed(unlisted_host)


def test_missing_and_insufficient_credentials(database: DatabaseFixture) -> None:
    with TestClient(create_app(repository=database.repository)) as client:
        assert client.get("/api/v1/invoices").status_code == 401
        assert client.get("/api/v1/invoices", headers={"X-API-Key": "not-a-valid-key"}).status_code == 401
        read_key, _ = issue_api_key(database.session_factory, DEFAULT_TENANT_ID, ["invoices:read"])
        assert client.get("/api/v1/jobs", headers={"X-API-Key": read_key}).status_code == 403
        metrics_key, _ = issue_api_key(database.session_factory, DEFAULT_TENANT_ID, ["ops:read"])
        assert client.get("/api/v1/workers/health", headers={"X-API-Key": metrics_key}).status_code == 403
        assert client.post(f"/api/v1/invoices/{uuid4()}/retry", json={"action": "retry"}, headers={"X-API-Key": read_key}).status_code == 403


def test_expired_api_key_is_rejected(database: DatabaseFixture) -> None:
    expired_key, _ = issue_api_key(database.session_factory, DEFAULT_TENANT_ID, ["invoices:read"], datetime.now(timezone.utc) - timedelta(seconds=1))
    with TestClient(create_app(repository=database.repository)) as client:
        assert client.get("/api/v1/invoices", headers={"X-API-Key": expired_key}).status_code == 401


def test_key_revocation_and_digest_only_storage(database: DatabaseFixture) -> None:
    key, row = issue_api_key(database.session_factory, DEFAULT_TENANT_ID, ["invoices:read"])
    with database.owner_engine.connect() as connection:
        digest = connection.scalar(text("SELECT key_digest FROM api_keys WHERE id=:id"), {"id": row.id})
    assert digest == hashlib.sha256(key.encode("ascii")).hexdigest()
    assert digest != key
    app = create_app(repository=database.repository)
    with TestClient(app) as client:
        assert client.get("/api/v1/invoices", headers={"X-API-Key": key}).status_code == 200
        assert revoke_api_key(database.session_factory, str(row.id))
        assert client.get("/api/v1/invoices", headers={"X-API-Key": key}).status_code == 401


def test_api_request_quota_and_body_limit(database: DatabaseFixture, monkeypatch) -> None:
    settings = get_settings()
    monkeypatch.setattr(settings, "api_rate_limit_per_minute", 1)
    key, _ = issue_api_key(database.session_factory, DEFAULT_TENANT_ID, ["invoices:read"])
    with TestClient(create_app(repository=database.repository), headers={"X-API-Key": key}) as client:
        assert client.get("/api/v1/invoices").status_code == 200
        limited = client.get("/api/v1/invoices")
        assert limited.status_code == 429
        assert limited.headers["Retry-After"]
    monkeypatch.setattr(settings, "max_request_body_bytes", 64)
    with TestClient(create_app(repository=database.repository)) as limited_client:
        oversized = limited_client.post("/api/v1/invoices", content=b"x" * 65)
    assert oversized.status_code == 413


def test_cross_tenant_invoice_access_is_hidden(database: DatabaseFixture) -> None:
    tenant_b = uuid4()
    with database.owner_engine.begin() as connection:
        connection.execute(text("INSERT INTO tenants(id,name,status) VALUES(:id,:name,'active')"), {"id": tenant_b, "name": f"tenant-{tenant_b}"})
    key_a, _ = issue_api_key(database.session_factory, DEFAULT_TENANT_ID, ["invoices:read", "invoices:write"])
    key_b, _ = issue_api_key(database.session_factory, tenant_b, ["invoices:read", "invoices:write"])
    with TestClient(create_app(repository=database.repository), headers=auth_headers(database)) as client:
        created = client.post("/api/v1/invoices", json=valid_invoice("TENANT-A-INV"), headers={"X-API-Key": key_a, "Idempotency-Key": "tenant-a-key"})
        assert created.status_code == 201
        assert client.get(f"/api/v1/invoices/{created.json()['id']}", headers={"X-API-Key": key_b}).status_code == 404
        tenant_b_created = client.post("/api/v1/invoices", json=valid_invoice("TENANT-A-INV"), headers={"X-API-Key": key_b, "Idempotency-Key": "tenant-a-key"})
        assert tenant_b_created.status_code == 201
        assert tenant_b_created.json()["id"] != created.json()["id"]
        assert client.get(f"/api/v1/invoices/{tenant_b_created.json()['id']}", headers={"X-API-Key": key_a}).status_code == 404


def _signed_request(client: TestClient, secret: str, *, event_id: str, payload: dict, timestamp: int | None = None, raw_body: bytes | None = None, signature: str | None = None):
    stamp = str(timestamp if timestamp is not None else int(datetime.now(timezone.utc).timestamp()))
    body = raw_body if raw_body is not None else json.dumps(payload, separators=(",", ":")).encode()
    sig = signature or sign_mock_webhook(secret, stamp, event_id, body)
    return client.post("/api/v1/webhooks/mock-provider", content=body, headers={
        "Content-Type": "application/json", "X-Webhook-Timestamp": stamp,
        "X-Webhook-Event-Id": event_id, "X-Webhook-Signature": sig,
    })


def test_webhook_signature_dedup_and_out_of_order_protection(database: DatabaseFixture, monkeypatch) -> None:
    secret = "synthetic-only-webhook-secret"
    settings = get_settings()
    monkeypatch.setattr(settings, "mock_webhook_secret", secret)
    with database.session_factory.begin() as session:
        session.add(WebhookIntegrationModel(
            tenant_id=DEFAULT_TENANT_ID, provider="mock_marmin", provider_account_id="synthetic-account",
        ))
    with TestClient(create_app(repository=database.repository), headers=auth_headers(database)) as client:
        created = client.post("/api/v1/invoices", json=valid_invoice("WEBHOOK-INVOICE"), headers={"Idempotency-Key": "webhook-invoice"})
        assert created.status_code == 201
        invoice_id = created.json()["id"]
        payload = {
            "provider_account_id": "synthetic-account", "event_type": "invoice.status.changed",
            "occurred_at": datetime.now(timezone.utc).isoformat(),
            "external_reference": f"invoiceguard:{invoice_id}", "status": "accepted", "revision": 2,
        }
        event_id = str(uuid4())
        first = _signed_request(client, secret, event_id=event_id, payload=payload)
        duplicate = _signed_request(client, secret, event_id=event_id, payload=payload)
        assert first.status_code == 202 and first.json()["duplicate"] is False
        assert duplicate.status_code == 200 and duplicate.json()["duplicate"] is True
        altered = dict(payload, status="rejected")
        assert _signed_request(client, secret, event_id=event_id, payload=altered).status_code == 409
        tampered_id = str(uuid4())
        stamp = str(int(datetime.now(timezone.utc).timestamp()))
        original_raw = json.dumps(payload, separators=(",", ":")).encode()
        tampered_raw = original_raw.replace(b"accepted", b"rejected")
        original_signature = sign_mock_webhook(secret, stamp, tampered_id, original_raw)
        assert _signed_request(client, secret, event_id=tampered_id, payload=payload, timestamp=int(stamp), raw_body=tampered_raw, signature=original_signature).status_code == 401
        stale_timestamp = int((datetime.now(timezone.utc) - timedelta(hours=1)).timestamp())
        assert _signed_request(client, secret, event_id=str(uuid4()), payload=payload, timestamp=stale_timestamp).status_code == 401
        repository = SqlAlchemyWebhookRepository(database.engine, database.session_factory)
        assert repository.process_one()
        old_event = dict(payload, status="pending", revision=1)
        assert _signed_request(client, secret, event_id=str(uuid4()), payload=old_event).status_code == 202
        assert repository.process_one()
        invoice = client.get(f"/api/v1/invoices/{invoice_id}")
        assert invoice.json()["processing_status"] == "accepted"
        with database.owner_engine.connect() as connection:
            statuses = connection.execute(text("SELECT status, count(*) FROM webhook_events GROUP BY status")).all()
        assert dict(statuses) == {"processed": 2}


def test_concurrent_webhook_redelivery_creates_one_inbox_row(database: DatabaseFixture) -> None:
    with database.session_factory.begin() as session:
        session.add(WebhookIntegrationModel(
            tenant_id=DEFAULT_TENANT_ID, provider="mock_marmin", provider_account_id="concurrent-account",
        ))
    repository = SqlAlchemyWebhookRepository(database.engine, database.session_factory)
    arguments = {
        "provider": "mock_marmin", "provider_account_id": "concurrent-account",
        "provider_event_id": str(uuid4()), "event_type": "invoice.status.changed",
        "event_timestamp": datetime.now(timezone.utc), "external_reference": "invoiceguard:synthetic",
        "provider_status": "accepted", "event_revision": 1, "payload_digest": "a" * 64,
    }
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: repository.receive(**arguments), range(2)))
    assert sorted(results) == [False, True]
    with database.owner_engine.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM webhook_events WHERE provider_account_id='concurrent-account'")) == 1


def test_unresolved_webhook_reference_retries_then_fails(database: DatabaseFixture) -> None:
    with database.session_factory.begin() as session:
        session.add(WebhookIntegrationModel(
            tenant_id=DEFAULT_TENANT_ID, provider="mock_marmin", provider_account_id="missing-invoice-account",
        ))
    repository = SqlAlchemyWebhookRepository(database.engine, database.session_factory)
    now = datetime.now(timezone.utc)
    assert repository.receive(
        provider="mock_marmin", provider_account_id="missing-invoice-account",
        provider_event_id=str(uuid4()), event_type="invoice.status.changed",
        event_timestamp=now, external_reference="invoiceguard:does-not-exist",
        provider_status="accepted", event_revision=1, payload_digest="b" * 64,
    )
    assert repository.process_one(now=now + timedelta(seconds=1), max_attempts=2)
    assert repository.process_one(now=now + timedelta(seconds=5), max_attempts=2)
    with database.owner_engine.connect() as connection:
        status_row = connection.execute(text("SELECT status,attempt_count,error_category FROM webhook_events WHERE provider_account_id='missing-invoice-account'")).one()
    assert tuple(status_row) == ("failed", 2, "invoice_reference_unresolved")


def _unused_loopback_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def test_mock_provider_makes_actual_signed_http_delivery(database: DatabaseFixture, monkeypatch, tmp_path) -> None:
    secret = "synthetic-local-delivery-secret"
    monkeypatch.setattr(get_settings(), "mock_webhook_secret", secret)
    monkeypatch.setenv("MOCK_WEBHOOK_SECRET", secret)
    monkeypatch.setenv("MOCK_PROVIDER_ALLOW_WEBHOOK_SIMULATION", "1")
    with database.session_factory.begin() as session:
        session.add(WebhookIntegrationModel(
            tenant_id=DEFAULT_TENANT_ID, provider="mock_marmin", provider_account_id="http-test-account",
        ))
    api_port = _unused_loopback_port()
    provider_port = _unused_loopback_port()
    api = uvicorn.Server(uvicorn.Config(
        create_app(repository=database.repository), host="127.0.0.1", port=api_port,
        log_level="critical", access_log=False,
    ))
    api_thread = Thread(target=api.run, daemon=True)
    api_thread.start()
    provider_path = tmp_path / "webhook-provider.sqlite3"
    provider_url = f"http://127.0.0.1:{provider_port}"
    monkeypatch.setenv("INVOICEGUARD_WEBHOOK_URL", f"http://127.0.0.1:{api_port}/api/v1/webhooks/mock-provider")
    provider = uvicorn.Server(uvicorn.Config(
        create_mock_app(provider_path), host="127.0.0.1", port=provider_port,
        log_level="critical", access_log=False,
    ))
    provider_thread = Thread(target=provider.run, daemon=True)
    provider_thread.start()
    try:
        deadline = time.monotonic() + 5
        while (not api.started or not provider.started) and time.monotonic() < deadline:
            time.sleep(0.01)
        assert api.started and provider.started
        credential, _ = issue_api_key(database.session_factory, DEFAULT_TENANT_ID, ["invoices:write", "invoices:read"])
        with httpx.Client(timeout=3.0) as client:
            created = client.post(f"http://127.0.0.1:{api_port}/api/v1/invoices", json=valid_invoice("HTTP-WEBHOOK"), headers={
                "X-API-Key": credential, "Idempotency-Key": "http-webhook-invoice",
            })
            assert created.status_code == 201
            delivery = client.post(f"{provider_url}/v1/webhooks/deliver", json={
                "provider_account_id": "http-test-account",
                "external_reference": f"invoiceguard:{created.json()['id']}",
                "status": "accepted", "revision": 1,
            })
            assert delivery.status_code == 200
            assert delivery.json()["delivery_status"] == "delivered"
            assert delivery.json()["attempts"] == 1
        assert SqlAlchemyWebhookRepository(database.engine, database.session_factory).process_one()
        with sqlite3.connect(provider_path) as connection:
            attempts = connection.execute("SELECT count(*) FROM webhook_delivery_attempts").fetchone()[0]
        assert attempts == 1
    finally:
        api.should_exit = True
        provider.should_exit = True
        api_thread.join(timeout=5)
        provider_thread.join(timeout=5)


def test_mock_provider_retries_failed_http_delivery(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("MOCK_WEBHOOK_SECRET", "synthetic-retry-secret")
    monkeypatch.setenv("MOCK_PROVIDER_ALLOW_WEBHOOK_SIMULATION", "1")
    monkeypatch.setenv("INVOICEGUARD_WEBHOOK_URL", f"http://127.0.0.1:{_unused_loopback_port()}/api/v1/webhooks/mock-provider")
    provider_path = tmp_path / "retry-provider.sqlite3"
    with TestClient(create_mock_app(provider_path)) as client:
        result = client.post("/v1/webhooks/deliver", json={
            "provider_account_id": "retry-account", "external_reference": "invoiceguard:retry",
            "status": "accepted", "revision": 1,
        })
    assert result.status_code == 200
    assert result.json()["delivery_status"] == "transport_error"
    assert result.json()["attempts"] == 3
    with sqlite3.connect(provider_path) as connection:
        attempts = connection.execute("SELECT count(*) FROM webhook_delivery_attempts").fetchone()[0]
    assert attempts == 3


def test_terminal_webhook_prevents_stale_worker_external_submission(database: DatabaseFixture, monkeypatch) -> None:
    secret = "synthetic-terminal-race-secret"
    monkeypatch.setattr(get_settings(), "mock_webhook_secret", secret)
    with database.session_factory.begin() as session:
        session.add(WebhookIntegrationModel(
            tenant_id=DEFAULT_TENANT_ID, provider="mock_marmin", provider_account_id="race-account",
        ))
    with TestClient(create_app(repository=database.repository), headers=auth_headers(database)) as client:
        created = client.post("/api/v1/invoices", json=valid_invoice("WEBHOOK-WORKER-RACE"), headers={"Idempotency-Key": "webhook-worker-race"})
        assert created.status_code == 201
        invoice_id = created.json()["id"]
        jobs = SqlAlchemyJobRepository(database.engine, database.session_factory)
        lease = jobs.claim_next("race-worker", lease_seconds=30)
        assert lease is not None
        payload = {
            "provider_account_id": "race-account", "event_type": "invoice.status.changed",
            "occurred_at": datetime.now(timezone.utc).isoformat(),
            "external_reference": f"invoiceguard:{invoice_id}", "status": "accepted", "revision": 1,
        }
        assert _signed_request(client, secret, event_id=str(uuid4()), payload=payload).status_code == 202
        assert SqlAlchemyWebhookRepository(database.engine, database.session_factory).process_one()
        assert jobs.mark_external_started(lease) is False
        assert client.get(f"/api/v1/invoices/{invoice_id}").json()["processing_status"] == "accepted"
        completed_job = jobs.get_job(lease.id)
        assert completed_job is not None
        assert completed_job.status == "completed"


def test_database_unavailable_during_receipt_is_not_acknowledged(database: DatabaseFixture, monkeypatch) -> None:
    secret = "synthetic-database-failure-secret"
    monkeypatch.setattr(get_settings(), "mock_webhook_secret", secret)
    test_url = get_settings().test_database_url
    assert test_url
    unavailable_url = make_url(test_url).set(port=unused_loopback_port())
    unavailable_engine = create_database_engine(unavailable_url.render_as_string(hide_password=False))
    try:
        app = create_app(repository=database.repository)
        app.state.webhook_repository = SqlAlchemyWebhookRepository(unavailable_engine, create_session_factory(unavailable_engine))
        payload = {
            "provider_account_id": "not-looked-up", "event_type": "invoice.status.changed",
            "occurred_at": datetime.now(timezone.utc).isoformat(),
            "external_reference": "invoiceguard:unknown", "status": "accepted", "revision": 1,
        }
        with TestClient(app) as client:
            response = _signed_request(client, secret, event_id=str(uuid4()), payload=payload)
        assert response.status_code == 503
        with database.owner_engine.connect() as connection:
            assert connection.scalar(text("SELECT count(*) FROM webhook_events")) == 0
    finally:
        unavailable_engine.dispose()
