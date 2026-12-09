# InvoiceGuard API

Interactive contract is generated at `/docs`; OpenAPI JSON is at `/openapi.json`.

| Method | Path | Purpose | Success |
|---|---|---|---|
| GET | `/health` | Process health | 200 |
| GET | `/ready` | PostgreSQL readiness | 200 or 503 |
| GET | `/api/v1` | API version info | 200 |
| POST | `/api/v1/invoices` | Authenticated, scoped, tenant-derived idempotent invoice creation | 201 |
| GET | `/api/v1/invoices?page=1&page_size=20` | Tenant-scoped invoice page | 200 |
| GET | `/api/v1/invoices/{invoice_id}` | Tenant-scoped invoice | 200/404 |
| POST | `/api/v1/webhooks/mock-provider` | HMAC-authenticated durable mock webhook inbox | 202/200 duplicate |

Errors use `{"error":{"code":"...","message":"...","details":...,"request_id":"..."}}`. Validation returns 422, idempotency mismatch/business duplicate returns 409, absent invoice 404, database unavailability 503, unexpected application error 500. Every response includes `X-Request-ID`.

## Authentication and scopes

All invoice, submission, job, audit and operational routes except the public health/readiness/API-info endpoints require `X-API-Key`. Create a local key using `python -m scripts.manage_api_key create`; the secret is shown once and only a digest is stored. Use `python -m scripts.manage_api_key revoke <key_id>` to revoke. Scope matrix is in [AUTHORIZATION.md](AUTHORIZATION.md). `401` means invalid/missing/expired/revoked credentials; `403` means a valid key lacks scope. Tenant is obtained from the key record; callers cannot choose it.

## Idempotent invoice creation

`POST /api/v1/invoices` requires `Idempotency-Key`. Use one key for retries of the same logical submission. The key is 1–128 ASCII letters, digits, `.`, `_`, `:`, or `-`; do not send invoice data or secrets in the key. Idempotency scope is the authenticated tenant plus operation `invoice.create.v1`. There is no client tenant-selection header or query parameter.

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

Invoice data, idempotency records, and queued provider work persist in local PostgreSQL. Tenant scope comes from the API key; API reads and replays cannot cross tenant boundaries. See [asynchronous processing](#phase-5-asynchronous-processing-and-operations).

## Signed mock webhooks

Only the independent local mock protocol is implemented. Configure `MOCK_WEBHOOK_SECRET` and map a trusted provider account with `python -m scripts.manage_webhook_integration synthetic-account`. Send `POST /api/v1/webhooks/mock-provider` with `X-Webhook-Timestamp`, `X-Webhook-Event-Id`, and `X-Webhook-Signature`. The exact protocol and payload are documented in [WEBHOOK_PROTOCOL.md](WEBHOOK_PROTOCOL.md); architecture and worker behavior are in [WEBHOOK_ARCHITECTURE.md](WEBHOOK_ARCHITECTURE.md). This endpoint does not parse or accept the real Marmin payload/signature format.

## Provider submission demo (Phase 4 behavior, historical)

Phase 4 submitted inline after an explicit action. Current behavior is asynchronous as described in the Phase 5 section below: invoice creation atomically queues work and only the separate worker submits it.

1. Start the independent mock service in a second terminal: `python -m uvicorn mock_provider.main:app --host 127.0.0.1 --port 8010`.
2. Start InvoiceGuard with `PROVIDER_MODE=mock` and `MOCK_PROVIDER_BASE_URL=http://127.0.0.1:8010`.
3. Create an invoice as usual. A durable job is already queued in the same transaction.
4. Run `python -m app.worker` in another terminal and check the database-backed result using the submission ID returned by the provider-submissions acknowledgement route. A status GET never calls the mock.

`X-Mock-Scenario` is a local-development test control. Supported values: `success`, `validation`, `before_accept_timeout`, `after_accept_timeout`, `rate_limit`, `unavailable`, `malformed`, and `duplicate`. It is forwarded only to the loopback mock adapter. Do not expose this control in a real provider deployment.

Submission intent and job are committed in PostgreSQL before any HTTP call. A timeout or malformed response moves to reconciliation by stable external reference. Retry policy and recovery are described in [Retry policy](RETRY_POLICY.md) and [Reconciliation](RECONCILIATION.md).

The mock service owns a separate `.local/mock-provider.sqlite3` file and process. It does not share InvoiceGuard's PostgreSQL transaction. It stores only the demo request fields, call history, and simulated status. The request/response is not a Marmin regulatory payload. Live Marmin mode is disabled; see [Marmin integration research](MARMIN_INTEGRATION_RESEARCH.md).

## Phase 5 asynchronous processing and operations

Current `POST /api/v1/invoices` atomically persists the invoice, provider submission, durable job, idempotency response, and initial audit event. The invoice response starts with `processing_status: queued`; a repeat with the same key returns the same invoice without creating another job.

`POST /api/v1/invoices/{invoice_id}/provider-submissions` returns HTTP 202 while work is active, or HTTP 200 if already terminal, with the existing submission. It does not itself make an HTTP call. `GET /api/v1/provider-submissions/{submission_id}` is a read-only database lookup; it never polls the provider.

| Endpoint | Behavior |
|---|---|
| `GET /api/v1/jobs?page=1&page_size=20&status=pending` | Paginated durable jobs |
| `GET /api/v1/jobs/failed` | Dead-lettered and manual-review jobs |
| `GET /api/v1/jobs/{job_id}` | Current job state, attempts, lease/fencing metadata and safe error details |
| `GET /api/v1/invoices/{invoice_id}/events` | Append-only audit events in time order |
| `POST /api/v1/invoices/{invoice_id}/retry` | Development/test-only state-checked recovery; body `{"action":"retry"}` for dead-lettered safe work or `{"action":"reconcile"}` for manual review |
| `GET /api/v1/metrics` | Queue counts, ready age and completed-job duration p50/p95 for 24h |
| `GET /api/v1/workers/health` | Heartbeat age and worker status snapshot |

Run the worker separately with `python -m app.worker`. See [worker local lab](WORKER_ARCHITECTURE.md#local-lab), [queue model](QUEUE_ARCHITECTURE.md), and [state machine](STATE_MACHINE.md). Operator routes are intentionally not production authorization controls.
