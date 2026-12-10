"""Independent HTTP simulator with a SQLite database of its own."""

import json
import hashlib
import hmac
import os
import sqlite3
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncIterator
from uuid import uuid4
from datetime import datetime, timezone
from urllib.parse import urlsplit

import httpx

from fastapi import FastAPI, Header, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field
from app.core.config import Settings

SCENARIOS = {"success", "validation", "before_accept_timeout", "after_accept_timeout", "rate_limit", "unavailable", "malformed", "duplicate"}


class SubmitBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    external_reference: str = Field(min_length=1, max_length=200)
    invoice_id: str = Field(min_length=1, max_length=80)
    reference_number: str = Field(min_length=1, max_length=80)
    currency: str = Field(min_length=3, max_length=3)
    total_amount: str = Field(min_length=1, max_length=40)


class WebhookDeliveryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    provider_account_id: str = Field(min_length=1, max_length=120)
    external_reference: str = Field(min_length=1, max_length=200)
    status: str = Field(pattern="^(pending|accepted|rejected)$")
    revision: int = Field(ge=1, le=2_147_483_647)


def webhook_receiver_is_allowed(settings: Settings) -> bool:
    secret = settings.mock_webhook_secret
    parsed = urlsplit(settings.invoiceguard_webhook_url)
    allowed_hosts = {"127.0.0.1", "::1"} if settings.app_env in {"development", "test"} else set()
    if settings.app_env == "portfolio":
        allowed_hosts = {settings.mock_webhook_allowed_host} if settings.mock_webhook_allowed_host else {"api"}
    return bool(
        secret
        and settings.app_env in {"development", "test", "portfolio"}
        and parsed.scheme == "http"
        and parsed.hostname in allowed_hosts
        and parsed.path == "/api/v1/webhooks/mock-provider"
        and not parsed.username
        and not parsed.password
        and not parsed.query
        and not parsed.fragment
    )


def _connect(database_path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(database_path, timeout=5)
    connection.row_factory = sqlite3.Row
    return connection


def create_mock_app(database_path: str | Path | None = None) -> FastAPI:
    path = Path(database_path or os.getenv("MOCK_PROVIDER_DB", ".local/mock-provider.sqlite3"))
    settings = Settings()
    path.parent.mkdir(parents=True, exist_ok=True)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        with _connect(path) as connection:
            connection.execute("PRAGMA journal_mode=WAL")
            connection.execute(
                """CREATE TABLE IF NOT EXISTS provider_invoices (
                    external_reference TEXT PRIMARY KEY,
                    provider_invoice_id TEXT NOT NULL UNIQUE,
                    request_json TEXT NOT NULL,
                    status TEXT NOT NULL CHECK(status IN ('pending','accepted','rejected','validation_failed')),
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )"""
            )
            connection.execute(
                """CREATE TABLE IF NOT EXISTS provider_webhook_events (
                    event_id TEXT PRIMARY KEY, payload_json TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )"""
            )
            connection.execute(
                """CREATE TABLE IF NOT EXISTS webhook_delivery_attempts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, event_id TEXT NOT NULL,
                    attempt INTEGER NOT NULL, response_status INTEGER,
                    outcome TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )"""
            )
            connection.execute(
                """CREATE TABLE IF NOT EXISTS provider_calls (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    correlation_id TEXT,
                    scenario TEXT NOT NULL,
                    external_reference TEXT,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )"""
            )
        app.state.db_path = path
        yield

    app = FastAPI(title="InvoiceGuard independent mock provider", version="1.0.0", lifespan=lifespan)
    app.state.db_path = path
    app.state.settings = settings

    def record_call(correlation_id: str | None, scenario: str, reference: str | None) -> None:
        with _connect(path) as connection:
            connection.execute(
                "INSERT INTO provider_calls(correlation_id, scenario, external_reference) VALUES(?,?,?)",
                (correlation_id, scenario, reference),
            )

    def response_for(row: sqlite3.Row) -> dict[str, object]:
        return {
            "provider": "mock_marmin",
            "external_reference": row["external_reference"],
            "provider_invoice_id": row["provider_invoice_id"],
            "status": row["status"],
        }

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "service": "independent-mock-provider"}

    @app.get("/v1/stats")
    def stats() -> dict[str, int]:
        with _connect(path) as connection:
            invoices = connection.execute("SELECT count(*) FROM provider_invoices").fetchone()[0]
            calls = connection.execute("SELECT count(*) FROM provider_calls").fetchone()[0]
        return {"invoice_count": int(invoices), "call_count": int(calls)}

    @app.post("/v1/webhooks/deliver")
    def deliver_webhook(body: WebhookDeliveryRequest) -> dict[str, object]:
        """Private-network portfolio simulator or loopback-only local HTTP event sender."""
        active_settings: Settings = app.state.settings
        if active_settings.app_env not in {"development", "test", "portfolio"} or not active_settings.mock_provider_allow_webhook_simulation:
            raise HTTPException(status_code=404, detail="Not found.")
        receiver = active_settings.invoiceguard_webhook_url
        secret = active_settings.mock_webhook_secret
        if not webhook_receiver_is_allowed(active_settings):
            raise HTTPException(status_code=503, detail="Local webhook delivery is not configured.")
        assert secret is not None
        event_id = str(uuid4())
        event_timestamp = datetime.now(timezone.utc).isoformat()
        payload = {
            "provider_account_id": body.provider_account_id,
            "event_type": "invoice.status.changed",
            "occurred_at": event_timestamp,
            "external_reference": body.external_reference,
            "status": body.status,
            "revision": body.revision,
        }
        raw = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        with _connect(path) as connection:
            connection.execute(
                "INSERT INTO provider_webhook_events(event_id,payload_json) VALUES(?,?)",
                (event_id, raw.decode("utf-8")),
            )
        response_status = None
        outcome = "delivery_failed"
        attempts = 0
        with httpx.Client(timeout=2.0, follow_redirects=False, trust_env=False) as client:
            for attempt in range(1, 4):
                attempts = attempt
                timestamp = str(int(time.time()))
                message = timestamp.encode("ascii") + b"." + event_id.encode("ascii") + b"." + raw
                signature = "v1=" + hmac.new(secret.encode("utf-8"), message, hashlib.sha256).hexdigest()
                try:
                    response = client.post(receiver, content=raw, headers={
                        "Content-Type": "application/json", "X-Webhook-Timestamp": timestamp,
                        "X-Webhook-Event-Id": event_id, "X-Webhook-Signature": signature,
                    })
                    response_status = response.status_code
                    outcome = "delivered" if 200 <= response.status_code < 300 else "http_error"
                except httpx.HTTPError:
                    response_status = None
                    outcome = "transport_error"
                with _connect(path) as connection:
                    connection.execute(
                        "INSERT INTO webhook_delivery_attempts(event_id,attempt,response_status,outcome) VALUES(?,?,?,?)",
                        (event_id, attempt, response_status, outcome),
                    )
                if outcome == "delivered":
                    break
                time.sleep(0.05 * attempt)
        return {"event_id": event_id, "delivery_status": outcome, "attempts": attempts, "response_status": response_status}

    @app.post("/v1/invoices")
    def submit_invoice(
        body: SubmitBody,
        response: Response,
        scenario_header: str | None = Header(default=None, alias="X-Mock-Scenario"),
        correlation_id: str | None = Header(default=None, alias="X-Correlation-ID"),
    ) -> dict[str, object]:
        scenario = scenario_header or "success"
        if scenario not in SCENARIOS:
            raise HTTPException(status_code=400, detail="Unknown local mock scenario.")
        record_call(correlation_id, scenario, body.external_reference)
        if scenario == "before_accept_timeout":
            time.sleep(1.5)
            raise HTTPException(status_code=504, detail="Simulated pre-accept timeout.")
        if scenario == "rate_limit":
            raise HTTPException(status_code=429, detail="Simulated rate limit.", headers={"Retry-After": "3"})
        if scenario == "unavailable":
            raise HTTPException(status_code=503, detail="Simulated provider outage.")
        if scenario == "validation":
            raise HTTPException(status_code=422, detail="Simulated provider validation failure.")
        with _connect(path) as connection:
            provider_id = str(uuid4())
            inserted = connection.execute(
                "INSERT OR IGNORE INTO provider_invoices(external_reference, provider_invoice_id, request_json, status) VALUES(?,?,?,?)",
                (body.external_reference, provider_id, json.dumps(body.model_dump()), "accepted"),
            )
            if inserted.rowcount == 0:
                response.status_code = 200
            row = connection.execute(
                "SELECT * FROM provider_invoices WHERE external_reference=?", (body.external_reference,)
            ).fetchone()
        if scenario == "malformed":
            return {"not": "a provider result"}
        if scenario == "after_accept_timeout":
            time.sleep(1.5)
        return response_for(row)

    @app.get("/v1/invoices/by-reference/{external_reference}")
    def get_invoice(external_reference: str, correlation_id: str | None = Header(default=None, alias="X-Correlation-ID")) -> dict[str, object]:
        with _connect(path) as connection:
            connection.execute(
                "INSERT INTO provider_calls(correlation_id, scenario, external_reference) VALUES(?,?,?)",
                (correlation_id, "status_lookup", external_reference),
            )
            row = connection.execute(
                "SELECT * FROM provider_invoices WHERE external_reference=?", (external_reference,)
            ).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Provider invoice not found.")
        return response_for(row)

    return app


app = create_mock_app()
