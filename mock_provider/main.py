"""Independent HTTP simulator with a SQLite database of its own."""

import json
import os
import sqlite3
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncIterator
from uuid import uuid4

from fastapi import FastAPI, Header, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field

SCENARIOS = {"success", "validation", "before_accept_timeout", "after_accept_timeout", "rate_limit", "unavailable", "malformed", "duplicate"}


class SubmitBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    external_reference: str = Field(min_length=1, max_length=200)
    invoice_id: str = Field(min_length=1, max_length=80)
    reference_number: str = Field(min_length=1, max_length=80)
    currency: str = Field(min_length=3, max_length=3)
    total_amount: str = Field(min_length=1, max_length=40)


def _connect(database_path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(database_path, timeout=5)
    connection.row_factory = sqlite3.Row
    return connection


def create_mock_app(database_path: str | Path | None = None) -> FastAPI:
    path = Path(database_path or os.getenv("MOCK_PROVIDER_DB", ".local/mock-provider.sqlite3"))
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
