"""Measure sequential and concurrent local retries using one request key."""

from concurrent.futures import ThreadPoolExecutor
import json
from math import ceil
from pathlib import Path
import statistics
from time import perf_counter
from uuid import uuid4

import httpx
from sqlalchemy import text

from app.core.config import get_settings
from app.db.session import create_database_engine


BASE_URL = "http://127.0.0.1:8000"


def percentile(values: list[float], percent: int) -> float:
    ordered = sorted(values)
    index = max(0, ceil((percent / 100) * len(ordered)) - 1)
    return ordered[min(index, len(ordered) - 1)]


def run_case(label: str, count: int, *, sequential: bool, example: dict, engine) -> None:
    payload = dict(example)
    reference = f"INV-IDEM-{label.upper()}-{uuid4().hex[:10]}"
    payload["reference_number"] = reference
    key = f"demo-{uuid4().hex}"

    def submit(_: int) -> tuple[int, bool, float]:
        started = perf_counter()
        try:
            response = httpx.post(
                f"{BASE_URL}/api/v1/invoices",
                json=payload,
                headers={"Idempotency-Key": key},
                timeout=30,
            )
        except httpx.RequestError:
            return 0, False, (perf_counter() - started) * 1000
        elapsed_ms = (perf_counter() - started) * 1000
        return response.status_code, response.headers.get("Idempotency-Replayed") == "true", elapsed_ms

    started = perf_counter()
    if sequential:
        outcomes = [submit(index) for index in range(count)]
    else:
        with ThreadPoolExecutor(max_workers=count) as pool:
            outcomes = list(pool.map(submit, range(count)))
    total_seconds = perf_counter() - started

    with engine.connect() as connection:
        persisted = connection.scalar(
            text("SELECT count(*) FROM invoices WHERE reference_number = :reference"),
            {"reference": reference},
        )
        claims = connection.scalar(
            text(
                "SELECT count(*) FROM idempotency_records "
                "WHERE operation = 'invoice.create.v1' AND idempotency_key = :key"
            ),
            {"key": key},
        )

    statuses = [status for status, _, _ in outcomes]
    latencies = [latency for _, _, latency in outcomes]
    replayed = sum(is_replay for _, is_replay, _ in outcomes)
    created = sum(not is_replay and status == 201 for status, is_replay, _ in outcomes)
    conflicts = statuses.count(409)
    unexpected = [status for status in statuses if status not in (201, 409)]
    error_rate = len(unexpected) / count * 100
    print(f"\n{label}: requests={count}; mode={'sequential' if sequential else 'concurrent'}")
    print(
        f"  HTTP: created={created}; replayed={replayed}; conflicts={conflicts}; "
        f"unexpected={unexpected}; unexpected_error_rate={error_rate:.2f}%"
    )
    print(f"  Database: committed invoices={persisted}; idempotency rows={claims}; duplicate creations prevented={count - persisted}")
    print(
        "  Latency ms: "
        f"mean={statistics.fmean(latencies):.2f}; p50={percentile(latencies, 50):.2f}; "
        f"p95={percentile(latencies, 95):.2f}; p99={percentile(latencies, 99):.2f}; "
        f"total={total_seconds:.3f}s; throughput={count / total_seconds:.2f} requests/s"
    )


def main() -> None:
    settings = get_settings()
    if not settings.database_url or "invoiceguard_dev" not in settings.database_url:
        raise RuntimeError("This demonstration requires the local invoiceguard_dev DATABASE_URL.")
    example = json.loads(Path("examples/invoice.json").read_text(encoding="utf-8"))
    engine = create_database_engine(settings.database_url)
    try:
        run_case("sequential-10", 10, sequential=True, example=example, engine=engine)
        for concurrency in (10, 50, 100):
            run_case(f"concurrent-{concurrency}", concurrency, sequential=False, example=example, engine=engine)
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
