"""Race identical invoice-reference submissions against the live local API."""

from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from uuid import uuid4

import httpx
from sqlalchemy import text

from app.core.config import get_settings
from app.db.session import create_database_engine


def main() -> None:
    settings = get_settings()
    if not settings.database_url:
        raise RuntimeError("Set DATABASE_URL in .env.")
    payload = json.loads(Path("examples/invoice.json").read_text(encoding="utf-8"))
    reference = f"INV-CONCURRENT-{uuid4().hex[:12]}"
    payload["reference_number"] = reference

    def submit(index: int) -> int:
        return httpx.post(
            "http://127.0.0.1:8000/api/v1/invoices",
            json=payload,
            headers={"Idempotency-Key": f"business-ref-{index}"},
            timeout=10,
        ).status_code

    with ThreadPoolExecutor(max_workers=12) as executor:
        statuses = list(executor.map(submit, range(12)))
    engine = create_database_engine(settings.database_url)
    try:
        with engine.connect() as connection:
            count = connection.scalar(
                text("SELECT COUNT(*) FROM invoices WHERE reference_number = :reference"),
                {"reference": reference},
            )
    finally:
        engine.dispose()
    print(f"Reference: {reference}")
    print(f"HTTP status counts: 201={statuses.count(201)}, 409={statuses.count(409)}")
    print(f"Unexpected statuses: {[code for code in statuses if code not in (201, 409)]}")
    print(f"Persisted invoice rows for that reference: {count}")


if __name__ == "__main__":
    main()
