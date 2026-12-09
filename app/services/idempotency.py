"""Canonical request fingerprints for invoice creation idempotency."""

import json
from decimal import Decimal
from hashlib import sha256

from app.schemas.invoice import InvoiceCreate


def _fixed(value: Decimal, scale: int) -> str:
    """Return a fixed-scale decimal string after schema validation."""
    return format(value.quantize(Decimal(1).scaleb(-scale)), f".{scale}f")


def canonical_invoice_request(payload: InvoiceCreate) -> bytes:
    """Encode the semantic request deterministically, preserving item order.

    Pydantic has already stripped allowed surrounding whitespace and normalized
    currency to uppercase. Dictionary keys are sorted by JSON encoding; list
    order is intentionally left alone because invoice positions are meaningful.
    """
    canonical = {
        "reference_number": payload.reference_number,
        "seller": payload.seller.model_dump(mode="json"),
        "buyer": payload.buyer.model_dump(mode="json"),
        "currency": payload.currency,
        "issue_date": payload.issue_date.isoformat(),
        "line_items": [
            {
                "description": item.description,
                "quantity": _fixed(item.quantity, 3),
                "unit_price": _fixed(item.unit_price, 2),
                "tax_amount": _fixed(item.tax_amount, 2),
            }
            for item in payload.line_items
        ],
        "total_amount": _fixed(payload.total_amount, 2),
    }
    return json.dumps(canonical, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def invoice_request_fingerprint(payload: InvoiceCreate) -> str:
    """Return a SHA-256 digest (not encryption) of canonical invoice input."""
    return sha256(canonical_invoice_request(payload)).hexdigest()
