"""Bounded loopback API benchmark using only the dedicated PostgreSQL test DB."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from math import ceil
import os
import logging
from pathlib import Path
import socket
import statistics
from threading import Thread
from time import perf_counter, sleep
from uuid import uuid4

import httpx
import uvicorn
from sqlalchemy import text
from sqlalchemy.engine import make_url

from app.core.auth import issue_api_key
from app.core.config import get_settings
from app.db.models import DEFAULT_TENANT_ID
from app.db.session import create_database_engine, create_session_factory


def percentile(values: list[float], percent: int) -> float:
    ordered = sorted(values)
    index = max(0, ceil(percent * len(ordered) / 100) - 1)
    return ordered[min(index, len(ordered) - 1)]


def guarded_test_settings():
    initial = get_settings()
    if not initial.test_database_url or not initial.test_migration_database_url:
        raise RuntimeError("Configure the dedicated test database first.")
    parsed = make_url(initial.test_database_url)
    migration = make_url(initial.test_migration_database_url)
    if (
        not parsed.database
        or not parsed.database.endswith("_test")
        or parsed.database == make_url(initial.database_url).database
        or parsed.host not in {"127.0.0.1", "localhost"}
        or migration.database != parsed.database
        or migration.host not in {"127.0.0.1", "localhost"}
    ):
        raise RuntimeError("Refusing benchmark: database URLs must target a distinct loopback *_test database.")

    os.environ["DATABASE_URL"] = initial.test_database_url
    os.environ["DATABASE_MIGRATION_URL"] = initial.test_migration_database_url
    os.environ["APP_ENV"] = "test"
    get_settings.cache_clear()
    settings = get_settings()
    if settings.provider_mode != "mock":
        raise RuntimeError("The loopback API benchmark requires PROVIDER_MODE=mock.")
    return settings


def summarize(label: str, statuses: list[int], latencies: list[float], elapsed: float) -> None:
    unexpected = [status for status in statuses if status != 200]
    print(
        f"{label}: requests={len(statuses)} success={len(statuses)-len(unexpected)} "
        f"unexpected_statuses={unexpected[:10]} error_rate={len(unexpected)/len(statuses):.2%} "
        f"mean_ms={statistics.fmean(latencies):.2f} p50_ms={percentile(latencies,50):.2f} "
        f"p95_ms={percentile(latencies,95):.2f} p99_ms={percentile(latencies,99):.2f} "
        f"throughput_rps={len(statuses)/elapsed:.2f} wall_seconds={elapsed:.3f}"
    )


def main() -> None:
    settings = guarded_test_settings()
    # Import only after DATABASE_URL has been replaced with the guarded test URL.
    from app.main import app

    logging.getLogger("invoiceguard.http").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)

    app_engine = app.state.database_engine
    if app_engine is None:
        raise RuntimeError("Test API failed to configure a PostgreSQL engine.")
    owner_engine = create_database_engine(settings.test_migration_database_url)
    factory = create_session_factory(create_database_engine(settings.test_database_url))
    run_id = uuid4().hex[:12]
    references = [f"P8-{run_id}-{count}" for count in (1, 10, 25, 50, 100)]
    idempotency_keys = [f"p8-{run_id}-{count}" for count in (1, 10, 25, 50, 100)]
    issued_keys: list[str] = []
    issued_ids = []

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(("127.0.0.1", 0))
    sock.listen(128)
    port = sock.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, log_level="error", access_log=False))
    thread = Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)

    try:
        with owner_engine.connect() as connection:
            revision = connection.scalar(text("SELECT version_num FROM alembic_version"))
        if revision != "20261209_07":
            raise RuntimeError(f"Test database migration is not at expected head: {revision!r}.")

        thread.start()
        deadline = perf_counter() + 10
        while not server.started and thread.is_alive() and perf_counter() < deadline:
            sleep(0.02)
        if not server.started:
            raise RuntimeError("Isolated benchmark API did not start.")

        read_key, row = issue_api_key(factory, DEFAULT_TENANT_ID, ["invoices:read"])
        issued_keys.append(read_key)
        issued_ids.append(row.id)
        with httpx.Client(base_url=f"http://127.0.0.1:{port}", timeout=10) as client:
            for route in ("/health", "/api/v1/invoices?page=1&page_size=20"):
                statuses, latencies = [], []
                started = perf_counter()
                for _ in range(30):
                    request_started = perf_counter()
                    response = client.get(route, headers={"X-API-Key": read_key} if route.startswith("/api/") else {})
                    latencies.append((perf_counter() - request_started) * 1000)
                    statuses.append(response.status_code)
                summarize(route, statuses, latencies, perf_counter() - started)

            example = __import__("json").loads(Path("examples/invoice.json").read_text(encoding="utf-8"))
            for index, count in enumerate((1, 10, 25, 50, 100)):
                key, row = issue_api_key(factory, DEFAULT_TENANT_ID, ["invoices:write"])
                issued_keys.append(key)
                issued_ids.append(row.id)
                payload = dict(example, reference_number=references[index])

                def submit(_: int) -> tuple[int, bool, float]:
                    begin = perf_counter()
                    response = httpx.post(
                        f"http://127.0.0.1:{port}/api/v1/invoices",
                        json=payload,
                        headers={"X-API-Key": key, "Idempotency-Key": idempotency_keys[index]},
                        timeout=30,
                    )
                    return response.status_code, response.headers.get("Idempotency-Replayed") == "true", (perf_counter() - begin) * 1000

                begin = perf_counter()
                if count == 1:
                    outcomes = [submit(0)]
                else:
                    with ThreadPoolExecutor(max_workers=count) as pool:
                        outcomes = list(pool.map(submit, range(count)))
                elapsed = perf_counter() - begin
                statuses = [status for status, _, _ in outcomes]
                latencies = [latency for _, _, latency in outcomes]
                if any(status != 201 for status in statuses):
                    raise RuntimeError(f"Unexpected invoice benchmark statuses at concurrency {count}: {statuses}")

                with owner_engine.connect() as connection:
                    persisted = connection.scalar(text("SELECT count(*) FROM invoices WHERE reference_number=:r"), {"r": references[index]})
                    job_count = connection.scalar(text("SELECT count(*) FROM processing_jobs WHERE invoice_id IN (SELECT id FROM invoices WHERE reference_number=:r)"), {"r": references[index]})
                    claim_count = connection.scalar(text("SELECT count(*) FROM idempotency_records WHERE idempotency_key=:k"), {"k": idempotency_keys[index]})
                replay_count = sum(replayed for _, replayed, _ in outcomes)
                print(
                    f"POST same-key concurrency={count}: requests={count} created={count-replay_count} "
                    f"replayed={replay_count} invoices={persisted} jobs={job_count} claims={claim_count} "
                    f"unexpected_failures={count-sum(s==201 for s in statuses)} "
                    f"mean_ms={statistics.fmean(latencies):.2f} p50_ms={percentile(latencies,50):.2f} "
                    f"p95_ms={percentile(latencies,95):.2f} p99_ms={percentile(latencies,99):.2f} "
                    f"throughput_rps={count/elapsed:.2f} wall_seconds={elapsed:.3f}"
                )
                if (persisted, job_count, claim_count, replay_count) != (1, 1, 1, count - 1):
                    raise RuntimeError(f"Idempotency invariant failed at concurrency {count}.")

    finally:
        server.should_exit = True
        if thread.is_alive():
            thread.join(timeout=10)
        with owner_engine.begin() as connection:
            for reference, key in zip(references, idempotency_keys, strict=True):
                invoice_id = connection.scalar(text("SELECT id FROM invoices WHERE reference_number=:r"), {"r": reference})
                if invoice_id is not None:
                    connection.execute(text("DELETE FROM audit_events WHERE invoice_id=:id"), {"id": invoice_id})
                    connection.execute(text("DELETE FROM processing_jobs WHERE invoice_id=:id"), {"id": invoice_id})
                    connection.execute(text("DELETE FROM provider_submissions WHERE invoice_id=:id"), {"id": invoice_id})
                    connection.execute(text("DELETE FROM invoice_items WHERE invoice_id=:id"), {"id": invoice_id})
                    connection.execute(text("DELETE FROM idempotency_records WHERE idempotency_key=:k"), {"k": key})
                    connection.execute(text("DELETE FROM invoices WHERE id=:id"), {"id": invoice_id})
            if issued_ids:
                connection.execute(text("DELETE FROM api_keys WHERE id = ANY(:ids)"), {"ids": issued_ids})
        owner_engine.dispose()
        factory.kw["bind"].dispose()


if __name__ == "__main__":
    main()
