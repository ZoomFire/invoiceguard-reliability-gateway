# Complete invoice request flow

This is a source-grounded execution trace, not a claim that webhook delivery is part of every submission. It follows the existing integration test `tests/test_provider_integration.py::test_invoice_and_job_are_atomic_and_replay_does_not_add_work`, which uses isolated PostgreSQL test data, an ephemeral loopback mock-provider HTTP server and an injected worker.

## Concrete request being traced

The test builds a valid payload with `valid_invoice("INV-WORKER-ATOMIC")` (`tests/test_api.py`) and sends:

```http
POST /api/v1/invoices
X-API-Key: <fixture-issued tenant test key>
Idempotency-Key: worker-atomic-replay
Content-Type: application/json
```

Request body from that helper:

```json
{
  "reference_number": "INV-WORKER-ATOMIC",
  "seller": {"name": "Northwind Supplies", "tax_id": "SELLER-1"},
  "buyer": {"name": "Contoso Retail", "tax_id": "BUYER-1"},
  "currency": "inr",
  "issue_date": "2026-12-09",
  "line_items": [{"description": "Widget", "quantity": "2.000", "unit_price": "50.00", "tax_amount": "18.00"}],
  "total_amount": "118.00"
}
```

The first response is **201 Created** with `processing_status: "queued"`; the same request/key replay is also 201 and has `Idempotency-Replayed: true`. The test then runs the worker and verifies one provider invoice/call, one local invoice/job/idempotency claim, and completion. Detailed measured synthetic DB observations are recorded in [the test report](../docs/TEST_REPORT.md). The test fixture truncates tables in `invoiceguard_test`; never aim it at a development or production database.

## System sequence

```mermaid
sequenceDiagram
  participant UI as React InvoiceCreatePage
  participant C as web/src/api.ts
  participant API as FastAPI
  participant Auth as API-key + scope dependencies
  participant S as InvoiceService
  participant R as SQLAlchemy repository
  participant DB as PostgreSQL
  participant W as InvoiceWorker process
  participant P as Loopback mock provider
  UI->>C: api.create(key, body, idempotencyKey)
  C->>API: POST /api/v1/invoices + headers
  API->>Auth: authenticate key; require invoices:write
  API->>API: Pydantic parse + validate InvoiceCreate
  API->>S: create_idempotent(payload, key, tenant, correlation)
  S->>S: canonicalize + SHA-256 fingerprint
  S->>R: create_idempotent(...)
  R->>DB: claim key + invoice/items/submission/job/audit in one transaction
  DB-->>UI: 201 queued + Idempotency-Replayed=false
  W->>DB: claim due job with lease/fencing token
  W->>P: POST invoice outside DB transaction
  P-->>W: normalized accepted/rejected/failure result
  W->>DB: guarded state update + audit, or retry/reconciliation schedule
  UI->>API: later GET invoice, events, jobs
  API->>DB: tenant-scoped reads
  DB-->>UI: current invoice/job/audit view
```

## Step-by-step code execution

For each step, “caller → return → next” describes the actual call boundary. HTTP/API validation errors are standardized by `app/main.py`; they do not all arise from the same function.

| Step / source | Inputs and caller | Return / DB work / next action | Errors and security/performance notes |
|---|---|---|---|
| 1. Form: [`InvoiceCreatePage`](../web/src/pages/WorkspacePages.tsx#L586), mutation near L607 | Operator fills reference, parties, currency, date, lines, total. Submit handler calls TanStack `mutation.mutate()`; `mutationFn` builds body and calls `api.create(apiKey, body, idem)`. | Mutation resolves to `Invoice`; on success it shows “durable job queued” and navigates to invoice detail. | Browser decimal preview uses integer cents; it is usability feedback, not authoritative validation. API key is used from the in-memory gated session, not a shared demo credential. |
| 2. Typed client: [`api.create` and `request<T>`](../web/src/api.ts#L22) | `api.create(key, body, idem, scenario?, signal?)` delegates to `request<Invoice>(path, key, init)`. | Adds `X-API-Key`, JSON content type, `Idempotency-Key` (and optional mock-only scenario); `fetch` posts same-origin `/api/v1/invoices`; successful JSON becomes `Invoice`. | Non-2xx becomes `ApiError(status, message, payload)`; invalid JSON can throw during parsing. No automatic retry is performed here, so the caller must retain the same idempotency key for a retry. |
| 3. Route/dependencies: [`create_invoice`](../app/api/v1.py#L219), service dependency at `get_invoice_service` L188 | FastAPI receives `InvoiceCreate` body, `Idempotency-Key`, optional `X-Mock-Scenario`, `Request`, and injected service/principal. Client calls endpoint. | After dependencies and body validation succeed, route calls `service.create_idempotent(...)`, sets `Idempotency-Replayed`, returns `InvoiceRead` (201). | Mock scenario outside local development/test mock mode raises `ConflictError` → 409. Request validation errors are normalized to 422 by `app/main.py::validation_error` L117. |
| 4. Authentication: [`require_api_key`](../app/core/auth.py#L65) | FastAPI `Security(api_key_header)` supplies credential and `Request`; route’s `require_scope("invoices:write")` dependency calls it. | Parses key prefix, SHA-256 hashes full key, loads key by prefix and tenant, constant-time compares digest, checks key and tenant active/expiry; returns `Principal(key_id, tenant_id, scopes)`. | Missing/malformed/invalid → 401; DB outage → 503; quota → 429 with retry hint; insufficient `invoices:write` scope → 403 from `require_scope` L109. Raw secret is not stored or logged. SQL reads key prefix and tenant; credentials are not passed to business service. |
| 5. Schema validation: [`InvoiceCreate`](../app/schemas/invoice.py#L39), line model L22 | FastAPI/Pydantic parses JSON before entering route body. Fields include reference, seller/buyer, 3-letter currency, issue date, lines and total. | Normalizes currency uppercase, rejects floats for decimal money, validates `Decimal` bounds/scales and checks demo total using per-line `ROUND_HALF_UP`; returns typed model to route. | Invalid/missing/extra data or mismatched total raises request validation → standardized 422. This demo arithmetic is not tax law. |
| 6. Fingerprint: [`InvoiceService.create_idempotent`](../app/services/invoices.py#L13) calls [`invoice_request_fingerprint`](../app/services/idempotency.py#L42) | Service receives typed payload, key, correlation ID, optional mock scenario/max attempts and tenant ID from route. | Canonical request bytes (normalized fields, fixed-scale decimal strings, ordered line items) → SHA-256 digest; service passes payload/key/digest and metadata to repository. | Fingerprint is identity comparison, not encryption. Schema validation/canonicalization reject or normalize input before digest; list order remains meaningful. |
| 7. Atomic local write: [`SqlAlchemyInvoiceRepository.create_idempotent`](../app/repositories/invoices.py#L135) | Service calls with payload, idempotency key, fingerprint, tenant, correlation, scenario and retry limit. | `session_factory.begin()` opens transaction. PostgreSQL `INSERT ... ON CONFLICT DO NOTHING ... RETURNING` claims unique `(tenant_id, operation, key)`. Winning path writes invoice/lines, provider submission, processing job and `invoice.queued` audit; then completes claim. Context commits all together. | Same key/same fingerprint selects prior claim and tenant-scoped invoice → replay; changed fingerprint → conflict/409. Duplicate business reference → unique constraint/409. `IntegrityError`/`OperationalError` are classified; operational DB error → 503. Rollback prevents partial durable enqueue. |
| 8. ORM/schema: [`models.py`](../app/db/models.py#L112), session factory [`session.py`](../app/db/session.py#L21) | Repository constructs ORM models and uses session factory bound to PostgreSQL `Engine`. Alembic migrations create schema. | SQLAlchemy maps typed objects to relational rows; transaction commit makes invoice and job visible together. No broker is involved: the jobs table is the durable queue. | FK, unique, check and numeric constraints provide DB-level protection. `sessionmaker` creates sessions; `begin()` commits on success and rolls back on exception. Pool/DB latency affects API latency. |
| 9. HTTP acknowledgement | Route serializes `InvoiceRead` and sets `Idempotency-Replayed: false` for creation or `true` for replay. | Client receives 201 and a local durable invoice representation; processing status is queued. This says nothing yet about provider acceptance. | Response is only sent after transaction returned/committed; commit or DB errors become error responses instead. |
| 10. Job claim: [`InvoiceWorker.run_once`](../app/worker.py#L90) → [`claim_next`](../app/repositories/jobs.py#L349) | Worker process calls `run_once`; repository receives worker ID, time, lease duration and correlation ID. | SQL selects earliest due pending/retry job, `FOR UPDATE SKIP LOCKED`; increments attempt/fencing token, sets lease/worker/execution stage, moves invoice state, writes audit; returns `JobLease` or `None`. | Other workers skip locked row. Expired leases are recovered first; DB operational error becomes `DatabaseUnavailableError`. Lease and fencing token prevent stale workers from committing results. |
| 11. External-start fence: [`mark_external_started`](../app/repositories/jobs.py#L423), invoked from worker before provider I/O | `JobLease` with claim token/fencing token and correlation ID. | Rechecks lease ownership/current token, records external-started stage and audit, then permits network call. If terminal state already won, external effect can be skipped. | Stale lease raises `StaleJobLeaseError` (caught by worker loop) or returns false. This durable marker informs crash recovery whether replay may be ambiguous. |
| 12. Adapter boundary: [`EInvoiceProvider`](../app/providers/contracts.py#L61), [`MockMarminProvider.submit_invoice`](../app/providers/mock_marmin.py#L27) | Worker builds `InvoiceSubmission` from lease’s external reference, invoice ID, reference, currency and total; passes correlation ID and test-only scenario. | HTTPX sends JSON to loopback simulator `/v1/invoices`; response is converted to normalized `ProviderResult`. | Timeout → `ProviderTimeout(accepted_may_have_occurred=True)`; transport failure → `ProviderUnavailable`; malformed response → `ProviderProtocolError`; 429 honors `Retry-After`; known 422 rejection is classified. `create_http_client` restricts URL to loopback and disables env proxy trust/redirects. |
| 13. Outcome classification: [`_handle_submit_result`](../app/worker.py#L172), [`_handle_status_result`](../app/worker.py#L180) | `run_once` supplies lease and `ProviderResult`; exception handlers route classified errors here or to retry helpers. | Known terminal outcome → `jobs.complete(...)`. Pending/ambiguous → reconciliation job. A later status `not_found` permits resubmit only when adapter contract says definitive; inconclusive stays reconciliation. | Never blindly retry uncertain provider acceptance. Retry limit/backoff can end in `manual_review`; exact semantics depend on provider lookup/idempotency contract. |
| 14. Guarded outcome persistence: [`complete`](../app/repositories/jobs.py#L456), [`schedule`](../app/repositories/jobs.py#L508) | Worker passes current `JobLease`, normalized result or retry/reconcile metadata (job type, delay, error category, retry safety, status override). | In a new transaction, repository revalidates lease, updates submission/job/invoice, clears lease or schedules next attempt, and writes audit event. Worker heartbeat returns to idle in `finally`. | Lease mismatch rejects stale result; terminal state conflict is preserved/audited. DB operational errors surface to worker loop, leaving durable lease recovery to repository. |
| 15. Webhook callback (separate optional path): [`receive_mock_webhook`](../app/api/v1.py#L127), [`receive`](../app/repositories/webhooks.py#L31) | Provider HTTP callback supplies raw body, timestamp, event ID and signature; receiver validates configured account, size/skew, HMAC, schema, quota, external reference/status/revision. | Repository resolves provider account→tenant and inserts inbox row with unique provider/account/event ID; duplicate same digest is harmless, same ID/different content conflicts. A later `process_one` claims inbox `SKIP LOCKED`, checks external reference/revision and updates invoice/submission/audit. | Not called automatically in the primary worker test. Invalid signature/shape → 401/422; body too big → 413; quota → 429; storage down → 503; conflicting event ID → 409. Durable inbox plus revision guards enables retry/deduplication. |
| 16. Read model: [`get_invoice`](../app/api/v1.py#L272), job/events routes L361/L369 | Workspace queries invoice by ID, jobs, and audit events using same API key/scoped `Principal`. | Service/repository perform tenant-filtered reads and return typed records/pages; API returns current state. Relevant SQL is scoped `SELECT` by invoice ID + tenant; events/jobs use tenant and invoice filters. | No cross-tenant disclosure; missing invoice returns 404. Read DB outage is classified as 503. |
| 17. UI refresh: [`InvoiceDetailPage`](../web/src/pages/WorkspacePages.tsx#L916) | On navigation, TanStack Query functions call `api.invoice`, `api.events`, `api.jobs`; invoice query includes API key and ID. | UI renders status/job/audit details and polls invoice every 3s until accepted (current code stops polling at accepted). | API errors are rendered by `QueryError`; polling increases reads and is bounded by the configured status condition. No server push is claimed. |

## Important query boundaries

- **Auth lookup:** `SELECT ApiKeyModel WHERE key_prefix = ...`, then tenant lookup if digest/status/expiry checks pass (`app/core/auth.py::require_api_key`).
- **Idempotency claim:** PostgreSQL insert-on-conflict against the named unique constraint, then scoped `SELECT` of existing claim and invoice for replay (`app/repositories/invoices.py::create_idempotent`).
- **Worker claim:** eligible due jobs ordered by scheduled/created time and ID, limited to one and selected with `FOR UPDATE SKIP LOCKED`; the claim transaction writes lease/fencing/audit (`app/repositories/jobs.py::claim_next`).
- **Webhook inbox:** unique insert-on-conflict, then lookup by provider/account/event ID to distinguish duplicate delivery from conflicting event reuse (`app/repositories/webhooks.py::receive`).
- Actual generated SQL can vary by SQLAlchemy/PostgreSQL version; the statements above describe repository query semantics, not a captured SQL log.

## Executed evidence and boundaries

`tests/test_provider_integration.py::test_invoice_and_job_are_atomic_and_replay_does_not_add_work` is the reproducible execution trace. Its fixture invokes the real FastAPI route, PostgreSQL repository, loopback HTTP mock and injected worker; it checks `queued`, same-key replay, exactly one local job/audit enqueue, no provider call before worker execution, then one provider record/call and completed job after one worker run.

### Captured local execution (2026-12-10)

- **Preflight:** `TEST_DATABASE_URL` and `TEST_MIGRATION_DATABASE_URL` both resolved to host `127.0.0.1`, database `invoiceguard_test`; observed Alembic head was `20261209_07`. PostgreSQL was started directly in the ignored workspace-local `.local/postgres` cluster; development database was not opened or modified.
- **Reproduction:** `$env:PATH="$(Resolve-Path '.local/postgres/pgsql/bin').Path;$env:PATH"; .\.venv\Scripts\python.exe -m pytest tests/test_provider_integration.py::test_invoice_and_job_are_atomic_and_replay_does_not_add_work -q -s --log-cli-level=INFO` (in PowerShell, assign the resolved path to a variable before setting PATH if needed). Result: **1 passed in 1.54s**.
- **API logs:** create request returned `201` in **76.34 ms**, request ID `50ec0037-4475-4cfd-a57c-142d4cd0be8a`, `idempotency_replayed=false`; same-key replay returned `201` in **21.13 ms**, request ID `532cdef5-3924-42a7-80c9-0af2db01a70e`, `idempotency_replayed=true`. One worker run finished in **72.95 ms**. These are one test execution's structured logs, not benchmark/SLO values.
- **Provider mock:** test assertions observed no provider record before worker execution and exactly **one mock invoice and one submission call** afterward. In the timeout integration test, counts differ because a status lookup is another HTTP call; that is a separate scenario.
- **Read-only post-test database query:** `current_database() = invoiceguard_test`; reference `INV-WORKER-ATOMIC`; normalized currency `INR`; total `118.00`; invoice and provider submission `accepted`; job `submit_invoice/completed`, attempt count `1`; idempotency state `completed`. The four ordered audit event types were `invoice.queued`, `job.claimed`, `job.external_started`, `invoice.accepted`.
- **Cleanup:** query sessions were disposed, PostgreSQL was stopped (it had been stopped before this run), and `127.0.0.1:55432` was checked closed. The fixture leaves the synthetic test row until the next test fixture truncation; no production/development data was touched.

The broader Phase 10 suite passed 67 isolated PostgreSQL tests; see [the test report](../docs/TEST_REPORT.md) for full-suite command and environment preflight.

This is local mock evidence. The webhook stage is a separate optional callback flow and is covered by separate security/webhook tests; the happy-path trace does not claim a callback occurred. No real Marmin request, public customer data, hosted deployment, or exactly-once external side-effect guarantee is involved.
