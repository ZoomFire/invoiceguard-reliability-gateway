"""Drive the live InvoiceGuard API and separate local mock provider."""

import argparse
from uuid import uuid4

import httpx


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api", default="http://127.0.0.1:8000")
    parser.add_argument(
        "--scenario",
        choices=("success", "validation", "before_accept_timeout", "after_accept_timeout", "rate_limit", "unavailable", "malformed", "duplicate"),
        default="after_accept_timeout",
    )
    args = parser.parse_args()
    idempotency_key = f"demo-{uuid4()}"
    invoice = {
        "reference_number": f"INV-DEMO-{uuid4().hex[:10]}",
        "seller": {"name": "Northwind Supplies", "tax_id": "SELLER-DEMO"},
        "buyer": {"name": "Contoso Retail", "tax_id": "BUYER-DEMO"},
        "currency": "INR",
        "issue_date": "2026-12-09",
        "line_items": [{"description": "Provider integration demo", "quantity": "1.000", "unit_price": "100.00", "tax_amount": "18.00"}],
        "total_amount": "118.00",
    }
    with httpx.Client(base_url=args.api, timeout=5.0) as client:
        created = client.post("/api/v1/invoices", json=invoice, headers={"Idempotency-Key": idempotency_key})
        created.raise_for_status()
        invoice_id = created.json()["id"]
        print(f"Local invoice created: {invoice_id}")

        submitted = client.post(
            f"/api/v1/invoices/{invoice_id}/provider-submissions",
            headers={"X-Mock-Scenario": args.scenario},
        )
        if submitted.status_code == 504:
            uncertain = submitted.json()
            submission_id = uncertain["submission"]["id"]
            print("Provider result: uncertain (timed out); looking up status without resubmitting")
        else:
            submitted.raise_for_status()
            submission_id = submitted.json()["id"]
            print(f"Provider result: {submitted.json()['status']}")

        current = client.get(f"/api/v1/provider-submissions/{submission_id}")
        current.raise_for_status()
        print(f"Status after lookup: {current.json()['status']}")

        replay = client.post("/api/v1/invoices", json=invoice, headers={"Idempotency-Key": idempotency_key})
        replay.raise_for_status()
        print(f"Same-key invoice replay: {replay.headers['Idempotency-Replayed']}; provider submission was a separate action.")


if __name__ == "__main__":
    main()
