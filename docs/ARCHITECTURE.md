# InvoiceGuard architecture — Phase 4

```text
Client
  | HTTP/JSON
Uvicorn (ASGI)
  -> FastAPI app / request ID middleware / standardized error handlers
  -> versioned sync route (FastAPI thread pool)
  -> Pydantic body + Idempotency-Key validation
  -> InvoiceService / canonical request fingerprint
  -> InvoiceRepository Protocol
  -> SQLAlchemy transaction -> PostgreSQL
       tenant + operation + key UNIQUE claim
       tenants -> invoices -> invoice_items
       idempotency_records -> saved invoice response reference
  <- Pydantic response model <- SQLAlchemy result
  <- JSON response + correlation and replay headers

Asynchronous path:
  POST /invoices
  -> one PostgreSQL transaction: idempotency + invoice/items + provider submission + job + audit
  -> 201 invoice response (processing_status=queued)
  -> separate worker claim transaction (FOR UPDATE SKIP LOCKED + lease + fencing token)
  -> commit before HTTPX provider call
  -> independent mock-provider process + separate SQLite state
  -> accepted/rejected, safe retry scheduling, or reconciliation job
  -> PostgreSQL state transition + append-only audit event
  GET /provider-submissions/{id} -> database-only status read
```

The route handles HTTP concerns, the service coordinates the use case and fingerprint, schemas validate request/response data, and the repository abstracts storage. One `SessionFactory.begin()` transaction claims the scoped key, writes the invoice/items and stores the completed response reference. PostgreSQL `INSERT ... ON CONFLICT DO NOTHING` plus a unique constraint coordinates concurrent callers, including different API processes sharing this database. The matching key/body returns the same invoice; key/body mismatch and a different key with a duplicate business reference return 409. See [docs/RELIABILITY.md](RELIABILITY.md) for failure timelines and tradeoffs.

Alembic owns schema changes; the API never creates tables at startup. Dev and test databases use separate credentials. The migration owner changes schema; the runtime role can perform DML only. PostgreSQL is both invoice store and durable queue. The worker never holds a DB transaction during provider HTTP. The mock has its own SQLite persistence and process, so PostgreSQL cannot atomically commit provider state. Ambiguous outcomes are reconciled by stable reference when the adapter contract supports it. Tenant scope is derived from authenticated API-key metadata and applied by application queries; clients cannot select another tenant, and PostgreSQL RLS is not enabled. Local idempotency and fencing do not guarantee exactly-once external delivery. Real Marmin calls remain unimplemented; see [research](MARMIN_INTEGRATION_RESEARCH.md).

See [distributed systems overview](DISTRIBUTED_SYSTEMS.md), [durable queue](QUEUE_ARCHITECTURE.md), [worker](WORKER_ARCHITECTURE.md), [retry policy](RETRY_POLICY.md), and [reconciliation](RECONCILIATION.md).

---

## Phase 6 addendum

```mermaid
flowchart LR
  ERP[ERP client] -->|X-API-Key| API[FastAPI: auth + scopes]
  API -->|principal tenant filter| PG[(PostgreSQL)]
  PG -->|processing_jobs| W[Invoice worker]
  W -->|loopback HTTP| MP[Mock provider + SQLite]
  MP -->|signed HTTP callback| WH[Webhook receiver]
  WH -->|durable normalized inbox| PG
  W -->|inbox process_one| PG
```

FastAPI validates requests and authenticates machine keys. Invoice creation commits invoice/items, idempotency claim/result, provider submission, processing job, and initial audit in one PostgreSQL transaction. A worker claims invoice jobs using `FOR UPDATE SKIP LOCKED`, performs outbound mock HTTP outside the claim transaction, and records outcome. A callback receiver verifies HMAC on raw bytes, maps signed provider account to tenant and commits a normalized deduplicated event before acknowledging. Worker polls the existing invoice queue first and then the durable webhook inbox.

The provider simulator owns a separate SQLite database and never edits InvoiceGuard data. Live Marmin integration is unimplemented. See `WEBHOOK_ARCHITECTURE.md`, `QUEUE_ARCHITECTURE.md`, and `WORKER_ARCHITECTURE.md`.
