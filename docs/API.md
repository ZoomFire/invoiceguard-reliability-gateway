# InvoiceGuard API

Interactive contract is generated at `/docs`; OpenAPI JSON is at `/openapi.json`.

| Method | Path | Purpose | Success |
|---|---|---|---|
| GET | `/health` | Process health | 200 |
| GET | `/ready` | PostgreSQL readiness | 200 or 503 |
| GET | `/api/v1` | API version info | 200 |
| POST | `/api/v1/invoices` | Validate and idempotently persist an invoice and its items in PostgreSQL | 201 |
| GET | `/api/v1/invoices?page=1&page_size=20` | List a page | 200 |
| GET | `/api/v1/invoices/{invoice_id}` | Retrieve one record | 200 |

Errors use `{"error":{"code":"...","message":"...","details":...,"request_id":"..."}}`. Validation returns 422, idempotency mismatch/business duplicate returns 409, absent invoice 404, database unavailability 503, unexpected application error 500. Every response includes `X-Request-ID`.

## Idempotent invoice creation

`POST /api/v1/invoices` requires `Idempotency-Key`. Use one key for retries of the same logical submission. The key is 1–128 ASCII letters, digits, `.`, `_`, `:`, or `-`; do not send invoice data or secrets in the key. Current scope is the fixed server-side demo tenant plus operation `invoice.create.v1`. There is no client tenant-selection header or query parameter.

- New key and valid body: HTTP 201, `Idempotency-Replayed: false`, one invoice.
- Same key and equivalent body: same HTTP 201 and response body, `Idempotency-Replayed: true`, no new invoice.
- Same key but different canonical invoice data: HTTP 409; original invoice stays unchanged.
- Different key but same tenant/reference number: HTTP 409 from the separate business uniqueness rule.
- Retry a timeout with the same key and exact intended operation. Do not use a new key merely because the first response was lost.

Keys have no automatic expiry. Removing an old key could allow a late retry to create a second invoice; any retention policy must be designed explicitly. See [docs/RELIABILITY.md](RELIABILITY.md) and [docs/SECURITY.md](SECURITY.md).

### PowerShell example

```powershell
$invoice = Get-Content .\examples\invoice.json -Raw | ConvertFrom-Json
$invoice.reference_number = "INV-MANUAL-$(Get-Date -Format yyyyMMddHHmmss)"
$body = $invoice | ConvertTo-Json -Depth 10 -Compress
$key = "invoice-request-$([guid]::NewGuid().ToString('N'))"

curl.exe -i http://127.0.0.1:8000/api/v1/invoices `
  -H "Content-Type: application/json" `
  -H "Idempotency-Key: $key" `
  --data-raw $body

# Retry the exact same operation with the same $key and $body.
curl.exe -i http://127.0.0.1:8000/api/v1/invoices `
  -H "Content-Type: application/json" `
  -H "Idempotency-Key: $key" `
  --data-raw $body
```

In Postman, use POST to `/api/v1/invoices`, set the `Idempotency-Key` header, select raw JSON, and resend unchanged body/key to observe replay. Swagger `/docs` exposes the required header and its limits.

Money must be represented as JSON strings. Demo total = sum of each `quantity × unit_price` rounded half-up to cents, plus supplied line tax amounts. This does not implement a jurisdiction's tax rules.

Invoice data and idempotency records persist in local PostgreSQL. The API assigns all requests to one seeded development tenant because tenant authentication/selection is not implemented. This portfolio MVP does not yet integrate with an external provider or claim exactly-once external processing.
