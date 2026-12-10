# Engineering decisions — Phase 2

## PostgreSQL 18.7 for local development

The MVP needs durable relational invoice headers/items, unique and foreign-key constraints, transactions, NUMERIC money, and SQL joins. PostgreSQL meets those needs and has production-like isolation/index behavior. MySQL is also relational and would be viable; SQLite is convenient but does not substitute for PostgreSQL-specific concurrency tests; MongoDB is useful when document flexibility is more important than relational constraints. This is a project-specific choice, not a universal ranking.

The host has no Docker or preinstalled PostgreSQL. We use the EDB Windows binary archive with a pinned SHA-256 from the PostgreSQL Windows download page, unpacked under ignored `.local/`. The server runs as a user process bound only to `127.0.0.1:55432`; no system service, admin installer, or machine-wide PATH/security modification is used. PostgreSQL data lives under `.local/postgres/data`.

## Synchronous SQLAlchemy/Psycopg

Existing route functions are synchronous `def` handlers. FastAPI dispatches these to its worker thread pool, so synchronous Psycopg is consistent and does not block an async handler's event loop. We did not add an async driver plus async session lifecycle to only some of the stack. The engine has a bounded pool and `pool_pre_ping`; each repository method creates/finishes its own session.

## Driver packaging on this host

Windows application control blocked compiled Python extension DLLs from package wheels. SQLAlchemy is installed as its pure-Python build; Psycopg uses its Python implementation with PostgreSQL's local `libpq.dll`. The app adds the local bin directory only to the Python process DLL lookup/PATH before driver use. This does not alter machine settings. A normal server deployment can use a standard platform-appropriate Psycopg package.

## Schema scope and tenant behavior

Phase 2 implements `tenants`, `invoices`, and `invoice_items`, enough for persistent invoice creation/retrieval. A deterministic dev tenant supports the current API contract before tenant authentication exists. Processing jobs, webhook events, audit logs and API keys stay in the ER diagram/documentation until their behavior is implemented in later phases.

## Data integrity and money

UUID primary keys, explicit foreign keys, named unique/check constraints, `ON DELETE RESTRICT`, and `NUMERIC(14,2)`/`NUMERIC(12,3)` protect database state. Invoice reference uniqueness is `(tenant_id, reference_number)` and is race-safe; it is not a complete idempotency-key implementation. Money remains Decimal in Python and exact NUMERIC in PostgreSQL.

## Transactions and migrations

One SQLAlchemy `Session.begin()` unit adds an invoice and all line items; an exception rolls all of it back. Alembic migrations are the only schema creation path; there is no `create_all()` on app startup. The runtime `invoiceguard_app` role is separate from `invoiceguard_owner`, which owns migrations. Dev and test databases have different URLs; tests use only `invoiceguard_test`.

## Index choice

The list query filters by tenant, orders newest first with a stable UUID tie-break, and limits a page. The composite `(tenant_id, created_at DESC, id ASC)` index matches that access path. A 10,000-row disposable test transaction showed a sequential scan + top-N sort before the index and an index scan after; one-run timings are recorded as observations, not a benchmark claim.

## Health versus readiness

`/health` says the API process is running and remains independent of PostgreSQL. `/ready` executes `SELECT 1` and returns 503 if PostgreSQL is unavailable. This was verified while stopping and restarting only the local database.

## Phase 3 request idempotency

Use a dedicated `idempotency_records` table with `UNIQUE (tenant_id, operation, idempotency_key)`, a canonical request fingerprint, processing/completed state, response status, and an invoice reference. Do not put client request keys directly into `invoices`: a separate record has clear request lifecycle/scope and can later hold durable operation state without coupling invoice business identity to transport retries. We also rejected an in-memory lock because it cannot coordinate Uvicorn workers or multiple instances, and rejected Redis because PostgreSQL already owns the durable transaction and unique constraint required here.

The claim, invoice, items, and successful-completion fields are written in one transaction using PostgreSQL `INSERT ... ON CONFLICT DO NOTHING`. Replays reference the original invoice instead of storing a duplicate financial response body; this assumes the current invoice response is append-only. The replay keeps HTTP 201 and adds `Idempotency-Replayed: true`. A matching effect with a replay marker is easier for existing clients to handle consistently; the response body/status remain the stored result semantics.

Fingerprint canonicalization normalizes currency, whitespace accepted by schemas, dates, money to two decimals and quantities to three decimals, sorts object keys, and preserves line-item ordering. SHA-256 is used as a deterministic digest; it is neither encryption nor a secret. A mismatch for an already-used key returns 409. The current demo tenant is fixed until authentication exists; tenant is not accepted from request data.

Keys do not expire automatically. Storage grows, but silently reusing an expired key could permit duplicate financial work. Expiry, tombstones and archive policy require a later explicit recovery/retention decision. Provider submissions and exactly-once external effects are outside Phase 3.

## Phase 5 durable jobs in PostgreSQL

Use PostgreSQL `processing_jobs` rather than adding Redis/Kafka/RabbitMQ for this MVP. The invoice, idempotency record, submission, job, and initial audit event must commit together. `FOR UPDATE SKIP LOCKED` distributes eligible rows to concurrent workers; an expiring lease and increasing fencing token protect local state. The provider call runs outside the claim transaction. Retry time is stored in `scheduled_at`, with jitter and provider `Retry-After` as a lower bound. Ambiguous outcomes transition to reconciliation; only a provider adapter with a verified definitive-not-found or idempotency contract may authorize resubmission. Safe attempts dead-letter; unresolved ambiguity goes to manual review. This remains at-least-once execution and is not a universal exactly-once external guarantee.

---

## Phase 6 addendum

1. **API key over JWT/OAuth:** the integration is server-to-server and needs static machine identity/scopes; no dashboard user/session exists. This avoids token infrastructure without a use case.
2. **Digest at rest:** API key secret has 256-bit random entropy, allowing SHA-256 digest lookup; unlike passwords, it is not human-chosen. Full credential is revealed once by local CLI.
3. **Tenant from principal:** never trust caller tenant selectors. Application query predicates provide tenant isolation; PostgreSQL RLS is deferred.
4. **Webhook inbox uses normalized fields:** commit event before ACK; avoid retaining full financial payload. Unique constraint + digest distinguishes retry from reused ID.
5. **Existing worker drains inbox:** event processing is a short DB-only state transaction, so the inbox is a durable worklist. No redundant general processing job is introduced.
6. **Mock revision is not provider reality:** only synthetic tests use revisions. Actual Marmin documentation says events represent latest state and has a different raw-body/Base64 HMAC contract.
7. **Process-local rate limits:** no Redis dependency for a local demo; document lack of cross-process coordination.
8. **No live Marmin calls:** credentials, provisioned account, full UAE invoice schema and sandbox access are unavailable. Do not infer live compatibility from mock tests.

## Phase 8 quality engineering

1. **Measure only in the dedicated test database:** the HTTP benchmark validates loopback and a distinct `*_test` PostgreSQL database before app startup; it uses synthetic references and removes its own rows. This prevents accidental test traffic from reaching the dev database or a provider.
2. **Verify financial invariants, not only HTTP success:** same-key load requires one invoice, one processing job, one idempotency record, and N−1 replays. A fast burst with duplicate durable effects fails the benchmark.
3. **Use Rollup WASM under host policy:** Windows Application Control blocks the native Rollup binding. The official `@rollup/wasm-node` package is an npm alias for `rollup`; Vite dev and production build now run without changing the OS policy. Native-vs-WASM performance was not compared.
4. **Fail closed for production:** both supported provider modes are currently local mock or disabled, and the worker has no production adapter. `APP_ENV=production` raises settings validation instead of appearing deployable while work cannot be safely delivered.
5. **Fix measured overflow at the source:** remove the inherited mobile flex gap at max 560px, rather than clipping the page; the repeated 160 route/viewport sweep then showed zero document overflow.
6. **Don't add database indexes without measured evidence:** current index/query shape matches tested access paths; no Phase 8 query-plan bottleneck justified a migration.

## Phase 9 deployment decisions

1. **Prepare a portfolio-specific `APP_ENV=portfolio`:** retain the hard failure for `production`; this profile only supports the explicit mock provider and never enables real submission.
2. **Choose Render paid resources for the first complete topology:** current free Postgres expiration, suspended web services, and no free worker/private services cannot support persistent end-to-end invoice processing.
3. **Serve React from FastAPI for same-origin UX:** this uses the existing static fallback and avoids a separate frontend/API CORS boundary.
4. **Keep worker, mock provider, and database private:** public HTTP terminates at the API; the mock callback is signed and host allowlisted.
5. **Use PostgreSQL advisory locking for migration commands:** separate services may deploy concurrently, so migration execution must serialize and remain idempotent.
6. **Keep GitHub Actions validation separate from deployment secrets:** this workflow uses read-only permissions and no credentials; deployment automation cannot be activated before a repository remote and approved account setup.
7. **Do not represent manifests as a deployment:** the public GitHub repository is configured and has one CI run (frontend passed; two backend outage tests failed due to a port assumption now fixed locally, remote rerun pending). Docker and Render billing/provisioning remain unavailable or unapproved here. Reports label those artifacts as prepared, not verified in those environments.
