# PostgreSQL and database engineering

## InvoiceGuard schema map

`tenants` scopes data; `api_keys` stores key digests and scopes; `invoices` owns the business document; `invoice_items` stores positioned detail rows; `idempotency_records` links a scoped operation/key/fingerprint to a completed invoice; `provider_submissions` stores normalized external outcome; `processing_jobs` stores durable work state; `audit_events` records transitions; `webhook_integrations` maps provider accounts to tenants; `webhook_events` is the durable inbox; `worker_heartbeats` records worker liveness. ORM definitions live in [models.py](../app/db/models.py); migrations are in [alembic/versions](../alembic/versions/).

## Interview answer: why both app checks and DB constraints?

**English:** “Application validation gives clients a useful error early. Database constraints are the final concurrency-safe boundary when two requests race or another code path bypasses the API. We use tenant/reference uniqueness, foreign keys, check constraints, and NUMERIC columns. They complement rather than replace business validation.”

**Hinglish:** API pehle friendly validation karti hai; DB last gate hai. Race me dono API requests validation pass kar sakti hain, par unique constraint ek hi commit hone degi.

## Concepts to explain aloud

- `flush()` sends pending SQL inside the current transaction; `commit()` makes the transaction durable.
- Rollback removes all writes in that transaction, including the idempotency claim and enqueued job.
- PostgreSQL `NUMERIC` stores decimal values without binary floating-point approximation.
- `READ COMMITTED` gives a new snapshot per statement; a unique constraint/`ON CONFLICT` is still required for atomic duplicate claims.
- Indexes trade write/storage cost for faster matching/order access; verify with representative `EXPLAIN ANALYZE`, not index count.

Practice: answer the 20 prompts in [SQL practice](07-sql-practice.md), then explain the one query plan observation in `docs/TEST_REPORT.md` and why it is not a universal speedup claim.
