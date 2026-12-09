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

Separate explicit path:
  POST /invoices/{id}/provider-submissions
  -> submission intent transaction (PostgreSQL)
  -> EInvoiceProvider Protocol
  -> HTTPX pooled client (loopback-only mock URL)
  -> independent mock-provider process
  -> separate SQLite state + deterministic response
  <- normalized provider result persisted in PostgreSQL
  GET /provider-submissions/{id} -> provider status lookup
```

The route handles HTTP concerns, the service coordinates the use case and fingerprint, schemas validate request/response data, and the repository abstracts storage. One `SessionFactory.begin()` transaction claims the scoped key, writes the invoice/items and stores the completed response reference. PostgreSQL `INSERT ... ON CONFLICT DO NOTHING` plus a unique constraint coordinates concurrent callers, including different API processes sharing this database. The matching key/body returns the same invoice; key/body mismatch and a different key with a duplicate business reference return 409. See [docs/RELIABILITY.md](RELIABILITY.md) for failure timelines and tradeoffs.

Alembic owns schema changes; the API never creates tables at startup. Dev and test databases use separate credentials. The migration owner changes schema; the runtime role can perform DML only. Provider submission is opt-in and synchronous for this demo; it is not a durable queue/worker. The mock has its own SQLite persistence and process, so PostgreSQL cannot atomically commit provider state. A provider timeout is stored as uncertain and requires status lookup; no automatic retry is performed. All public requests use a seeded fixed demo tenant; clients cannot select it. Local idempotency does not claim exactly-once external delivery. Real Marmin calls remain disabled; see [research](MARMIN_INTEGRATION_RESEARCH.md).
