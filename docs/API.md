# InvoiceGuard API — Phase 1

Interactive contract is generated at `/docs`; OpenAPI JSON is at `/openapi.json`.

| Method | Path | Purpose | Success |
|---|---|---|---|
| GET | `/health` | Process health | 200 |
| GET | `/ready` | Current in-process readiness | 200 |
| GET | `/api/v1` | API version info | 200 |
| POST | `/api/v1/invoices` | Validate and keep an invoice in temporary memory | 201 |
| GET | `/api/v1/invoices?page=1&page_size=20` | List a page | 200 |
| GET | `/api/v1/invoices/{invoice_id}` | Retrieve one record | 200 |

Errors use `{"error":{"code":"...","message":"...","details":...,"request_id":"..."}}`. Validation returns 422, duplicate reference 409, absent invoice 404, unexpected application error 500. Every response includes `X-Request-ID`.

Money must be represented as JSON strings. Demo total = sum of each `quantity × unit_price` rounded half-up to cents, plus supplied line tax amounts. This does not implement a jurisdiction's tax rules.

Storage is volatile in-process memory; do not use this API as a durable invoice service.
