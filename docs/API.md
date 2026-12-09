# InvoiceGuard API

Interactive contract is generated at `/docs`; OpenAPI JSON is at `/openapi.json`.

| Method | Path | Purpose | Success |
|---|---|---|---|
| GET | `/health` | Process health | 200 |
| GET | `/ready` | Current in-process readiness | 200 |
| GET | `/api/v1` | API version info | 200 |
| POST | `/api/v1/invoices` | Validate and persist an invoice and its items in PostgreSQL | 201 |
| GET | `/api/v1/invoices?page=1&page_size=20` | List a page | 200 |
| GET | `/api/v1/invoices/{invoice_id}` | Retrieve one record | 200 |

Errors use `{"error":{"code":"...","message":"...","details":...,"request_id":"..."}}`. Validation returns 422, duplicate tenant/reference 409, absent invoice 404, database unavailability 503, unexpected application error 500. Every response includes `X-Request-ID`.

Money must be represented as JSON strings. Demo total = sum of each `quantity × unit_price` rounded half-up to cents, plus supplied line tax amounts. This does not implement a jurisdiction's tax rules.

Invoice data persists in the local PostgreSQL database. The API currently assigns all requests to one seeded development tenant because tenant authentication/selection is not implemented. The simple in-process API is a portfolio MVP, not a production invoice service.
