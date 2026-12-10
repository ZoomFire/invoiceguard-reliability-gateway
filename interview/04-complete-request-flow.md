# Complete invoice request flow

This trace is grounded in `tests/test_provider_integration.py::test_invoice_and_job_are_atomic_and_replay_does_not_add_work`. The test uses `invoiceguard_test`, an ephemeral loopback mock-provider HTTP server, synthetic invoice data and an injected worker. The complete test suite was rerun with **66 passed** after the DB URL preflight.

```mermaid
sequenceDiagram
  participant C as React/ERP Client
  participant API as FastAPI route
  participant Auth as API-key dependency
  participant S as InvoiceService
  participant R as PostgreSQL repository
  participant W as InvoiceWorker
  participant P as Local mock provider
  C->>API: POST invoice + X-API-Key + Idempotency-Key
  API->>Auth: require invoices:write
  Auth->>R: digest lookup, active key/tenant/scopes/quota
  API->>S: create_idempotent(payload, key, tenant)
  S->>R: canonical SHA-256 + transaction
  R->>R: unique claim, invoice/items, submission, job, audit
  R-->>C: 201 queued + Idempotency-Replayed=false
  C->>API: replay same key and same body
  API->>R: find completed claim; return original invoice
  R-->>C: 201 queued + Idempotency-Replayed=true
  W->>R: claim row using SKIP LOCKED, lease and fencing token
  W->>P: HTTP submit outside DB transaction
  P-->>W: accepted (or classified failure)
  W->>R: fenced outcome transition + audit event
```

## Step-by-step source map

1. **Client:** the public developer page shows an API example; the key-gated workspace invokes the typed API client in `web/src/api.ts`. The backend integration test uses `client.post("/api/v1/invoices", ...)` around line 105.
2. **Route and input:** `create_invoice` in [app/api/v1.py](../app/api/v1.py#L201) requires a Pydantic `InvoiceCreate`, a constrained `Idempotency-Key`, and an `invoices:write` principal. FastAPI returns the declared `InvoiceRead` shape.
3. **Authentication:** `require_api_key` in [auth.py](../app/core/auth.py#L65) parses the key prefix, hashes the presented credential, compares digests with `hmac.compare_digest`, checks revocation/expiry/tenant status, and builds a `Principal`. `require_scope` checks `invoices:write` (around line 109).
4. **Idempotency:** `InvoiceService.create_idempotent` calls `invoice_request_fingerprint`; [idempotency.py](../app/services/idempotency.py#L15) serializes normalized fields (including fixed-scale decimal strings) before SHA-256 hashing. The raw key is not logged.
5. **Transaction:** `SqlAlchemyInvoiceRepository.create_idempotent` in [invoices.py](../app/repositories/invoices.py#L135) attempts a PostgreSQL `INSERT ... ON CONFLICT DO NOTHING` against the scoped unique idempotency constraint. For the winning request it creates the invoice/items, provider submission, durable job and initial audit event, then completes the claim in the same transaction. A database error rolls back the group.
6. **Response replay:** if the same scoped key already exists, the repository compares fingerprints and loads the existing tenant-scoped invoice. Same payload returns the stored invoice; changed payload raises a conflict; a duplicate business reference under a different key is rejected by the database constraint.
7. **Worker claim:** `SqlAlchemyJobRepository.claim_next` in [jobs.py](../app/repositories/jobs.py#L349) claims eligible work with PostgreSQL row-locking/`SKIP LOCKED`, a lease and fencing token. Another worker skips the locked row.
8. **Provider call:** `InvoiceWorker.run_once` in [worker.py](../app/worker.py#L90) calls the adapter outside the DB claim transaction, so a slow network does not hold a row lock/transaction open. `MockMarminProvider` in [mock_marmin.py](../app/providers/mock_marmin.py#L19) performs HTTP to the separate local simulator.
9. **Outcome/recovery:** accepted/rejected results update guarded states and audit records. Timeouts with possible provider acceptance schedule reconciliation; only a known-safe outcome can later authorize resubmission. See `_handle_submit_result` and `_schedule_reconciliation` in [worker.py](../app/worker.py#L172).
10. **Webhook path:** [receive_mock_webhook](../app/api/v1.py#L126) checks timestamp skew, body size, HMAC over the raw bytes/event metadata, strict payload shape, and account quota, then `SqlAlchemyWebhookRepository.receive` stores/deduplicates the normalized inbox event. Processing occurs later via `process_one` in [webhooks.py](../app/repositories/webhooks.py#L66).
11. **Read/update:** React queries invoice/job status using `web/src/api.ts` and TanStack Query. The API does not promise live push; the workspace uses bounded polling where configured.

## Verified test observations

The integration test asserts: first invoice `processing_status == "queued"`; replay returns `Idempotency-Replayed: true`; exactly one job and one `invoice.queued` audit event exist; provider stats are zero before worker execution; after `worker.run_once()`, provider stats are one invoice/one call and job status is `completed`.

I reran this exact test and then performed a read-only, parameterized query against the guarded loopback `invoiceguard_test` database. The observed synthetic row was: `INV-WORKER-ATOMIC`, invoice `accepted`, provider submission `accepted`, job `submit_invoice/completed`, one attempt, idempotency `completed`, one invoice for that reference, one associated job and four associated audit events. This is a captured local test record; it contains no real customer data. The test fixture truncates its dedicated tables before the next test run.

This is a local mock integration proof, not a production trace, a Marmin result, or proof of exactly-once external execution. The test fixture truncates tables in the dedicated test database before tests; it is not safe to point it at development or production.
