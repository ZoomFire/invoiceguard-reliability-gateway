# Lesson — PostgreSQL, relational data and SQLAlchemy

This lesson uses the current schema and repository code. It does not claim production database operations or that the learner has mastered SQL. The 20 SQL prompts are in [SQL practice](07-sql-practice.md); solutions stay withheld until the learner attempts them.

## 1. What is a relational database?

**Hinglish:** Relational database data ko tables (relations) mein rakhta hai. Har row ek record hota hai; columns uski properties hoti hain. Tables ko primary key/foreign key se joda ja sakta hai. PostgreSQL InvoiceGuard ka durable source of truth hai for local invoice, job, idempotency, audit, auth metadata, and webhook inbox state.

Database tab useful hai jab multiple requests/processes ko shared state, durable writes, constraints, transactions, aur queryable relationships chahiye. In-memory Python dictionary process restart par chala jaata hai aur multiple API workers ke beech shared arbiter nahi hota.

## 2. Schema map and ownership

The ORM mappings are in [`app/db/models.py`](../app/db/models.py). Major relationships:

```mermaid
erDiagram
  TENANTS ||--o{ INVOICES : owns
  INVOICES ||--|{ INVOICE_ITEMS : contains
  TENANTS ||--o{ API_KEYS : authenticates
  INVOICES ||--o{ IDEMPOTENCY_RECORDS : replays
  INVOICES ||--o{ PROVIDER_SUBMISSIONS : submits
  INVOICES ||--o{ PROCESSING_JOBS : processes
  INVOICES ||--o{ AUDIT_EVENTS : records
  TENANTS ||--o{ WEBHOOK_EVENTS : scopes
  TENANTS ||--o{ WEBHOOK_INTEGRATIONS : maps
```

- `tenants` define the ownership boundary. `api_keys` hold key prefix/digest/scopes, not the plaintext credential.
- `invoices` store header/parties/currency/totals and processing status. `invoice_items` hold ordered lines.
- `idempotency_records` associate tenant + operation + key + request fingerprint with the resulting invoice.
- `provider_submissions` normalize the external submission state; `processing_jobs` store durable work, attempts, schedule and lease fields.
- `audit_events` record state changes; `worker_heartbeats` expose worker liveness.
- `webhook_integrations` map a provider account to a tenant; `webhook_events` is the durable, deduplicated inbox.

These are actual PostgreSQL ORM models, not a claim that every relationship has been comprehensively tested in every possible state. The mock provider keeps its own simulator state separately in SQLite; that is not part of this PostgreSQL ER diagram.

## 3. Keys, constraints, normalization

Every table has a UUID primary key. Foreign keys connect child records to owners and use `ON DELETE RESTRICT` for core invoice/tenant relationships, protecting records from accidental cascading deletion. Examples of uniqueness: `uq_invoices_tenant_reference`, `uq_invoice_items_position`, and `uq_idempotency_tenant_operation_key`.

**Hinglish:** API validation user ko jaldi samajh aane wala error deti hai. DB unique/check/FK constraints final gate hain. Do simultaneous requests dono app-level “doesn't exist” check pass kar sakte hain; unique constraint phir bhi conflicting commit ko rok sakti hai.

Schema is normalized enough to separate invoice header, line items, idempotency, provider/job lifecycle, and audit data. Party fields are stored directly on the invoice record in this current model; don't claim a separate customer master table exists. JSONB is used where flexible structured data is appropriate, such as API key scopes and audit details.

## 4. Column types and financial decimals

`InvoiceModel` stores amounts as `NUMERIC(14,2)`; line quantity is `NUMERIC(12,3)`. Python uses `Decimal`, not binary `float`. Schemas reject JSON floats for money and require decimal strings such as `"12.50"`. The demo total rule rounds each quantity × unit-price extension to cents with `ROUND_HALF_UP`, adds provided line taxes, then checks the submitted total.

For example, `Decimal("1.005").quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)` yields `1.01`. This is the project's explicit demo rule, not a claim about tax law, all currency scales, or regulatory invoice correctness. See [`InvoiceCreate`](../app/schemas/invoice.py#L39), [`_new_invoice`](../app/repositories/invoices.py#L89), and `tests/test_database.py::test_line_extensions_use_half_up_rounding_before_persistence`.

## 5. Transactions and ACID

A transaction groups statements into one commit/rollback unit. In repository code, `with self._session_factory.begin() as session:` scopes that unit. If invoice/item/job/idempotency/audit persistence raises before commit, the context rolls the transaction back, so no partial local invoice+job should be committed.

ACID in this context:

- **Atomicity:** all transaction writes commit together or roll back together.
- **Consistency:** constraints and app rules keep rows within declared invariants.
- **Isolation:** concurrent transactions see state according to the configured PostgreSQL isolation level and locking/constraint rules.
- **Durability:** after commit, committed data is expected to survive process restart subject to the database's actual storage/backup configuration. This local project does not verify managed production backups or HA.

The repository's transaction includes local DB work only. It cannot atomically commit an external provider HTTP side effect with PostgreSQL; the worker/reconciliation design addresses that distributed boundary separately.

## 6. SQLAlchemy session: flush, commit, rollback

SQLAlchemy maps Python classes to tables and creates SQL. A `Session` tracks ORM objects and database conversation; it is not itself the database or a global cache. With the transaction context, leaving normally commits; an exception causes rollback. `flush()` sends pending SQL inside the still-open transaction and retrieves generated/default fields where needed; it does **not** make the transaction durable. `commit()` commits. The project often uses flush before building dependent records so generated IDs/constraints are available while preserving atomicity.

The engine/session factory is configured in [`app/db/session.py`](../app/db/session.py): synchronous PostgreSQL engine, a bounded connection pool (`pool_size=5`, `max_overflow=5`), pre-ping and session options. These values are current local settings, not load-tested production sizing recommendations.

## 7. Isolation, race conditions and row locking

PostgreSQL's default `READ COMMITTED` gives each statement a snapshot of rows committed before that statement begins. A prior `SELECT` alone is not a safe uniqueness claim. InvoiceGuard uses unique indexes plus `INSERT ... ON CONFLICT DO NOTHING ... RETURNING` for the idempotency claim, then reads the conflicting record and compares fingerprints. Unique constraints arbitrate competing transactions across API processes.

For queue work, [`claim_next`](../app/repositories/jobs.py#L349) uses PostgreSQL row locking with `FOR UPDATE SKIP LOCKED`; this allows workers to skip work another worker has locked. Leases/fencing tokens protect later state updates from stale workers. These mechanisms reduce specific duplicate-claim races; they do not make arbitrary external side effects exactly-once.

A deadlock can occur when transactions lock the same rows in different orders. Keep transactions short, use consistent lock ordering where possible, and handle/retry only errors whose operation is known to be safe. Never place slow external HTTP calls inside a DB transaction; this worker commits its claim before provider I/O.

## 8. Indexes and query plans

Indexes speed selected lookups/orderings by adding storage and write-maintenance cost. Current examples include invoice `(tenant_id, created_at DESC, id)`, unique tenant/reference and idempotency keys, and a partial eligibility index for pending/retry webhook events. A composite index should align with actual predicates/order-by and often begins with equality-filter columns.

`EXPLAIN` displays a planned strategy without running the query. `EXPLAIN ANALYZE` actually executes it and reports observed timings/rows; only run it for a safe SELECT against isolated synthetic data. **No query-plan measurement is claimed in this lesson or current report.** A sequential scan on a tiny test table may be correct; don't call an index faster without representative data and measurements.

Exercise query (inspect the plan; do not insert or update data):

```sql
EXPLAIN
SELECT id, reference_number, created_at
FROM invoices
WHERE tenant_id = '00000000-0000-0000-0000-000000000001'
ORDER BY created_at DESC, id
LIMIT 20;
```

## 9. SQL and practical joins

SQL states which rows/columns to read. Example to count invoices by status for one tenant:

```sql
SELECT processing_status, count(*) AS invoice_count
FROM invoices
WHERE tenant_id = '00000000-0000-0000-0000-000000000001'
GROUP BY processing_status
ORDER BY processing_status;
```

For invoice headers plus line detail, join `invoice_items` on `invoice_id`; for invoices with zero lines use `LEFT JOIN`, not `INNER JOIN`. `GROUP BY`, aggregates, ordering, filtering, and join semantics are the main tools practiced in [`07-sql-practice.md`](07-sql-practice.md). Treat tenant filter as a security condition, not a UI convenience.

## 10. Migrations and schema evolution

Alembic revisions in [`alembic/versions`](../alembic/versions/) are version-controlled schema changes. `alembic upgrade head` applies forward revisions; a downgrade exists per revision but must be assessed for data loss before use. ORM model edits alone do not alter an already-created database. CI verifies an empty PostgreSQL schema can migrate to head; local audit reported revision 07. This is migration verification, not proof of zero-downtime production rollout.

Safe schema rollout often uses expand → deploy compatible code → backfill → contract. That pattern matters for live systems; this repository has no live cloud database to validate it against.

## 11. Why PostgreSQL/SQLAlchemy here, and alternatives

PostgreSQL offers transactions, constraints, `ON CONFLICT`, JSONB, row-level locks, and `SKIP LOCKED` used by the queue and idempotency paths. SQLAlchemy provides typed ORM mappings and transaction/session tools. PostgreSQL also serves as one durable store for invoices and queue jobs, avoiding a second broker in this portfolio setup.

Alternatives include raw SQL, Django ORM, SQLite for application persistence, or a dedicated message broker. A broker can suit higher-throughput/fan-out workloads but adds operations and a consistency boundary. SQLite is used for mock provider state, but does not provide the same tested concurrent locking behavior for this app's production-like PostgreSQL queue. No choice is universally best.

## 12. Interview answer and active recall

**English:** “InvoiceGuard uses PostgreSQL as its local source of truth. Constraints enforce tenant/reference uniqueness, foreign keys, valid states and numeric precision. SQLAlchemy transaction scopes make invoice, line, idempotency and durable-job writes atomic. Unique conflict handling and queue row locks arbitrate concurrent claims. Decimal arithmetic plus `NUMERIC` preserves base-10 amounts under the documented demo rounding rule. These are locally/CI verified paths; cloud durability, production sizing and regulatory tax correctness are not claimed.”

**Hinglish cue:** schema/constraints batayo → transaction batayo → concurrency ka DB arbiter → Decimal/NUMERIC → limitation clear karo.

Before checking solutions, choose **one** prompt from [SQL practice](07-sql-practice.md) and write its query. Then explain in your own words: if an invoice-item insert fails inside the create transaction, why should neither invoice nor job survive? Relevant evidence: `tests/test_database.py::test_failed_invoice_item_insert_rolls_back_invoice_header` and `tests/test_provider_integration.py::test_invoice_and_job_are_atomic_and_replay_does_not_add_work`.
