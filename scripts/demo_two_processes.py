"""Send same-key requests to two local API processes sharing PostgreSQL."""

from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from uuid import uuid4

import httpx
from sqlalchemy import text

from app.core.config import get_settings
from app.db.session import create_database_engine


BASE_URLS = ("http://127.0.0.1:8000", "http://127.0.0.1:8001")


def main() -> None:
    settings = get_settings()
    if not settings.database_url or "invoiceguard_dev" not in settings.database_url:
        raise RuntimeError("This demonstration requires the local invoiceguard_dev database.")
    for base_url in BASE_URLS:
        response = httpx.get(f"{base_url}/ready", timeout=10)
        response.raise_for_status()
    payload = json.loads(Path("examples/invoice.json").read_text(encoding="utf-8"))
    reference = f"INV-TWO-PROCESS-{uuid4().hex[:10]}"
    key = f"two-process-{uuid4().hex}"
    payload["reference_number"] = reference

    def submit(index: int) -> tuple[int, str | None, str | None]:
        response = httpx.post(
            f"{BASE_URLS[index % len(BASE_URLS)]}/api/v1/invoices",
            json=payload,
            headers={"Idempotency-Key": key},
            timeout=30,
        )
        body = response.json()
        return response.status_code, response.headers.get("Idempotency-Replayed"), body.get("id")

    with ThreadPoolExecutor(max_workers=20) as pool:
        results = list(pool.map(submit, range(20)))
    engine = create_database_engine(settings.database_url)
    try:
        with engine.connect() as connection:
            invoices = connection.scalar(
                text("SELECT count(*) FROM invoices WHERE reference_number = :reference"),
                {"reference": reference},
            )
            claims = connection.scalar(
                text("SELECT count(*) FROM idempotency_records WHERE idempotency_key = :key"), {"key": key}
            )
    finally:
        engine.dispose()

    print(f"Processes: {BASE_URLS}; requests: {len(results)}")
    print(f"HTTP 201: {sum(status == 201 for status, _, _ in results)}; unexpected: {[r for r in results if r[0] != 201]}")
    print(f"Created responses: {sum(replayed == 'false' for _, replayed, _ in results)}")
    print(f"Replay responses: {sum(replayed == 'true' for _, replayed, _ in results)}")
    print(f"Distinct response invoice IDs: {len({invoice_id for _, _, invoice_id in results})}")
    print(f"Committed invoice rows: {invoices}; idempotency rows: {claims}")


if __name__ == "__main__":
    main()
