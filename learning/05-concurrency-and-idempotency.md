# Phase 3 — Concurrency, race conditions and idempotency

## 1. Why duplicates happen

Imagine payment ka spinner ghoom raha hai, user ko timeout milta hai, par bank ne payment pehle hi accept kar li. User retry karta hai. Server ko pehli request ka HTTP response nahi mila ya client tak nahi pahucha—isse committed result erase nahi hota. Browser button disable karna helpful UX hai, par ERP retries, mobile reconnect, proxy retries, multiple tabs, aur different API instances ko control nahi karta.

- Duplicate **request**: same delivery attempt arrives more than once.
- Duplicate **database row**: two invoice rows are committed.
- Duplicate **business transaction**: same logical invoice/payment is applied twice.
- Duplicate **provider submission**: external provider receives the same invoice twice. Phase 3 does not integrate providers.

Payment analogy: food delivery checkout retries after a mobile reconnect; the same order should not charge twice. E-commerce clients may retry an order after a gateway timeout, and ERP software may resend an invoice when its acknowledgement was lost. The invoice endpoint's local durable effect is protected here; payment/provider effects are not.

Teaching card — **idempotency**:

- **What:** repeated invocation with same operation identity and input has one intended durable effect.
- **Why:** network delivery and client acknowledgement are separate; a timeout does not reveal commit status.
- **Analogy:** a numbered claim ticket at a counter; showing the same ticket gets the same parcel, not a second parcel.
- **Internals/real systems:** the server records the key and accepted result durably, then replays that result on retry.
- **InvoiceGuard:** PostgreSQL binds a tenant + operation + key to a canonical fingerprint and invoice reference.
- **Without it:** a retry could create another invoice or downstream operation.
- **Tradeoff:** retained keys use storage; expiry is dangerous without a late-retry/retention policy.

Mathematical form: **f(f(x)) = f(x)**. Software idempotency means same logical operation repeated has the same intended durable effect. HTTP response codes need not be identical; this API keeps 201 and signals replay in a header.

HTTP semantics: GET is safe and idempotent; PUT and DELETE have idempotent intended effects; POST is not idempotent by default. A custom POST idempotency key gives this route an application-level retry contract. Here the response status/body stays 201 and a replay header indicates that the earlier effect already exists.

## 2. Race condition

Do requests ka shared state (database) par interleaving result badal sakta hai. “Check then insert” ek atomic operation nahi hai:

~~~mermaid
sequenceDiagram
    participant A as Request A
    participant B as Request B
    participant DB as Database
    A->>DB: SELECT key exists?
    DB-->>A: no
    B->>DB: SELECT key exists?
    DB-->>B: no
    A->>DB: INSERT
    B->>DB: INSERT
    Note over DB: without UNIQUE, both rows can commit
~~~

Run **python scripts/demo_unsafe_race.py**: it creates a random disposable table in local **invoiceguard_test**, synchronizes two independent database transactions at a barrier after their empty checks, inserts both rows, and drops that table in **finally**. The production API never uses this unsafe pattern.

Concurrency tasks make overlapping progress; parallelism executes at once on separate cores. A critical section is a shared-state update that needs coordination. A mutex coordinates threads in one process; a Python GIL does not make a PostgreSQL transaction atomic, and separate processes do not share an in-process mutex. Database uniqueness coordinates all application instances using that database.

More primitives in simple terms: a thread runs work within one process; a process has its own memory; an async task is a coroutine scheduled by an event loop and only yields at await points. Thread-safe means an object's shared state stays valid when threads use it concurrently. A semaphore allows a bounded number of callers at once; a mutex typically permits one. PostgreSQL row/table locks coordinate database work. In InvoiceGuard the sync FastAPI handler runs in the worker pool and PostgreSQL sessions use separate connections; the GIL does not serialize database commits.

TOCTOU means **time of check to time of use**: the database may change between a SELECT saying “free” and a later INSERT. Atomicity closes this gap by making the uniqueness decision part of the INSERT itself.

| Coordination option | Scope and use | InvoiceGuard decision |
|---|---|---|
| In-memory mutex | One process; good for local mutable objects | Not correctness mechanism; cannot coordinate workers/instances or restart |
| Application lock | Depends on lock service/scope | Avoid separate ad hoc check-and-lock logic |
| UNIQUE + atomic INSERT | Shared PostgreSQL database; natural for unique claims | Selected for request key and separately for business reference |
| SELECT FOR UPDATE | Pessimistically locks an existing row before state transitions | Not needed to create a new uniquely keyed request |
| Optimistic version check | Rejects stale updates using a version column | No mutable invoice-update flow exists yet |
| Distributed lock | Coordinates via external service/lease | No Redis requirement; DB already owns durable state |

PostgreSQL `INSERT ... ON CONFLICT` applies to unique conflicts. It is not a general substitute for row locks when implementing multi-row state machines. Deadlocks are lock-wait cycles; PostgreSQL aborts a transaction, and callers may retry known transient failures with bounded backoff. The current creation path is short and has no custom retry loop.

## 3. Idempotency key contract

**POST /api/v1/invoices** requires a client-generated **Idempotency-Key** (1–128 allowed ASCII characters). Keep it the same for retries of one logical operation; use a fresh random key for a new operation. Scope is authenticated tenant + versioned operation **invoice.create.v1** + key. The tenant comes from the API-key principal, not a caller-selected field; see the current [auth implementation](../app/core/auth.py) and [capability matrix](../docs/PROJECT_CAPABILITY_MATRIX.md).

| Request | Result | Durable invoice effect |
|---|---|---|
| New key, valid invoice | 201, **Idempotency-Replayed: false** | one invoice + items |
| Same key, equivalent request | same 201/body, replay header **true** | unchanged |
| Same key, changed request | 409 conflict | original unchanged |
| New key, same tenant/reference | 409 business conflict | one invoice only |

Business identity and request identity differ. Idempotency protects retries; **UNIQUE (tenant_id, reference_number)** independently protects the invoice business rule. A different request key cannot bypass it.

## 4. Canonical fingerprint

Hashing maps input bytes to a fixed digest; encryption is reversible with the right key, while a hash is not. SHA-256 gives a deterministic 64-hex-character digest and makes stored-key comparisons compact. A digest is not authorization and not encryption; known or guessable invoice content may be inferred by someone who can read the database.

Any fixed-length hash has a finite output space, so collisions are mathematically possible for arbitrary inputs. SHA-256 collisions are considered computationally infeasible to find in ordinary application use; here the digest is a comparison fingerprint, not the sole business uniqueness rule.

InvoiceGuard rules:

1. Pydantic validates fields, strips permitted surrounding whitespace and uppercases currency.
2. Encode object properties with sorted JSON keys, no whitespace, UTF-8, ISO date.
3. Format money as two decimal digits and quantity as three.
4. Keep invoice item list order: invoice position affects meaning.
5. Hash the canonical bytes with SHA-256; never log raw key or request payload.

Therefore JSON object-key order and **"50" vs "50.00"** do not change the fingerprint, but reordered invoice items or a changed buyer do.

Actual implementation: `invoice_request_fingerprint(payload)` hashes `canonical_invoice_request(payload)` in **app/services/idempotency.py**. The canonicalizer builds stable fields and fixed-scale decimals before JSON encoding; it never hashes raw HTTP bytes.

## 5. PostgreSQL and transaction behavior

The schema has unique **(tenant_id, operation, idempotency_key)**. The repository starts a transaction, runs PostgreSQL **INSERT ... ON CONFLICT DO NOTHING**, then either creates invoice + items and marks the claim completed or loads the completed claim and its invoice. One transaction owns all four changes. The replay row stores a link to the immutable invoice and status 201 rather than copying financial response JSON.

The SQLAlchemy form of the atomic claim is in **app/repositories/invoices.py**:

~~~python
claim_id = session.execute(
    pg_insert(IdempotencyRecordModel)
    .values(
        tenant_id=tenant_id,
        operation=operation,
        idempotency_key=idempotency_key,
        request_fingerprint=fingerprint,
        state="processing",
    )
    .on_conflict_do_nothing(constraint="uq_idempotency_tenant_operation_key")
    .returning(IdempotencyRecordModel.id)
).scalar_one_or_none()
~~~

For simultaneous requests with a new same key, PostgreSQL's unique constraint makes competing inserts wait/resolve. The winner commits one invoice; the other request finds the completed fingerprint and returns the same invoice. Different fingerprints produce 409. This works with multiple local processes/instances sharing PostgreSQL and does not rely on the GIL or an in-memory lock.

If invoice-item insertion fails, SQLAlchemy **Session.begin()** rolls back the claim, invoice and items. After a process crash before commit, retry may acquire the key. After commit but before HTTP response, retry replays the result. A replay header may differ while the intended durable effect stays the same.

An **IntegrityError** aborts the transaction. SQLAlchemy's context rolls back while unwinding; PostgreSQL's business-reference conflict is mapped to 409 only after that rollback. Unknown database errors are not silently changed into success. PostgreSQL's Read Committed snapshot behavior was demonstrated in Phase 2; the unique index, not a preflight SELECT, is the atomic arbiter.

## 6. Storage and security tradeoffs

The dedicated table separates request retry lifecycle from invoice business columns and can grow into future operation state. Its composite key avoids collisions between tenants and operations. Current tenant identity comes from the authenticated API-key principal rather than caller input. Invoice GET is tenant scoped in the repository.

There is no automatic key expiry/deletion. Table growth is real; dropping keys without recovery/late-retry policy could admit duplicates. Current API-key and process-local request limits exist, but shared quotas, retention/tombstones and archival are required before public production exposure. Local idempotency cannot promise exactly-once side effects at an external tax/payment provider; durable jobs and reconciliation are implemented locally.

## 7. Code map

- **app/api/v1.py**: required header validation, response replay header, request-correlated outcome log.
- **app/services/idempotency.py**: canonical JSON and fingerprint.
- **app/services/invoices.py**: service computes fingerprint and delegates.
- **app/db/models.py**: scoped unique record and completion-shape constraints.
- **app/repositories/invoices.py**: atomic claim/create/replay path.
- **alembic/versions/20261209_03_idempotency_records.py**: additive table migration.
- **tests/test_idempotency.py**: canonicalization, replay, mismatch, tenant scope, rollback and independent concurrent TestClients.
- **scripts/demo_idempotency.py**: actual local HTTP requests and DB row counts/latencies.
- **scripts/demo_two_processes.py**: 20 same-key submissions spread over two API processes.
- **scripts/demo_unsafe_race.py**: deliberately unsafe isolated teaching demo.

Run **python -m pytest -q**, **python scripts/demo_unsafe_race.py**, then **python scripts/demo_idempotency.py**. See actual measurements in **docs/TEST_REPORT.md**, API examples in **docs/API.md**, and system limitations in **docs/RELIABILITY.md** and **docs/SECURITY.md**.

## Quick interview answers

- **Is POST idempotent?** Not by default. The service adds an application idempotency key and persists its effect.
- **Why not an in-memory lock?** It cannot coordinate across processes or survive restart; PostgreSQL unique constraints can.
- **What is the fingerprint?** A canonical, deterministic digest to compare semantic request bodies for one scoped key.
- **Does this guarantee exactly-once external submission?** No. It guarantees one local invoice result for a key. Remote provider timeouts need provider-supported idempotency and reconciliation.
- **Why 409 for changed input?** The scoped key already names a different accepted operation; silently changing its meaning is unsafe.

At least 25 deeper database/reliability interview questions are in **learning/13-interview-questions.md**.
