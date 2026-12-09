# Reliability and request idempotency

## Why duplicate requests happen

A browser double click, mobile reconnect, HTTP client retry, proxy retry, or response timeout can send the same logical operation more than once. The especially ambiguous case is: PostgreSQL commits, then the process/network fails before the client receives HTTP 201. The client cannot know whether the write happened and must retry safely.

An API request is a delivery attempt; an invoice row is persisted state; provider submission is a separate external side effect. Local idempotency makes invoice creation replayable. It does not make a provider integration exactly-once.

## Unsafe check-then-insert race

```mermaid
sequenceDiagram
    participant A as Request A
    participant B as Request B
    participant DB as PostgreSQL
    A->>DB: SELECT invoice WHERE tenant/ref
    DB-->>A: no row
    B->>DB: SELECT invoice WHERE tenant/ref
    DB-->>B: no row
    A->>DB: INSERT invoice
    B->>DB: INSERT invoice
    Note over DB: Without a UNIQUE constraint, both rows commit
```

The test-only `scripts/demo_unsafe_race.py` reproduces this using a disposable table in `invoiceguard_test`, independent connections and a barrier after each empty check. No unsafe check is used in the production repository.

## Chosen request flow

```mermaid
sequenceDiagram
    participant C as Client
    participant API as FastAPI
    participant S as InvoiceService
    participant DB as PostgreSQL
    C->>API: POST invoice + Idempotency-Key
    API->>API: Validate key and Pydantic body
    API->>S: Canonicalize and SHA-256 fingerprint
    S->>DB: BEGIN; INSERT claim ON CONFLICT DO NOTHING
    alt New scoped key
        DB-->>S: claim id
        S->>DB: INSERT invoice and items; mark claim completed
        S->>DB: COMMIT
        API-->>C: 201 + Idempotency-Replayed: false
    else Existing key, same fingerprint
        DB-->>S: existing completed claim and invoice id
        API-->>C: same 201 response + Idempotency-Replayed: true
    else Existing key, different fingerprint
        API-->>C: 409 Conflict; no invoice change
    end
```

The key scope is `(tenant_id, operation, idempotency_key)`. The operation is versioned as `invoice.create.v1`. The current public API uses one fixed demo tenant because authentication does not exist; a client cannot select a tenant. The repository takes the tenant as an internal parameter to test isolation and prepare the future authenticated service boundary.

The request fingerprint is SHA-256 over canonical JSON. Pydantic first strips accepted surrounding whitespace and uppercases currency. Canonicalization sorts object keys, uses ISO dates, formats quantity at three fractional places and monetary values at two, omits insignificant JSON spacing, and preserves line-item array order because item position is meaningful. SHA-256 is a digest, not encryption; it is only used for equality comparison and never logged.

## Atomicity and concurrent requests

One PostgreSQL transaction inserts a `processing` claim, inserts the invoice and items, then changes the claim to `completed`, storing the response status and invoice ID. The database CHECK constraint prevents an invalid completed shape. The transaction commits only after all writes succeed. Since the processing claim is uncommitted while work is in progress, another `INSERT ... ON CONFLICT DO NOTHING` for the same unique key waits for the first transaction. After commit, the waiter reads the completed row; after rollback/crash, the waiter can acquire the key itself. There is no durable stuck-processing state in this MVP.

The composite database constraint is the synchronization primitive shared by threads, worker processes, and separate API instances using this PostgreSQL database. No process-local lock or Redis lock is required. A separate unique `(tenant_id, reference_number)` business constraint remains in force. Thus two different keys for the same tenant/reference do not bypass business duplicate prevention; the loser receives 409 and its just-created key claim rolls back with its invoice transaction.

This read-after-conflict path assumes PostgreSQL's default **Read Committed** isolation, which the current engine uses. PostgreSQL can detect an `ON CONFLICT DO NOTHING` row from a concurrent transaction that was not visible to that INSERT statement's snapshot; the next SELECT statement receives a fresh snapshot and reads the committed claim. If deployment changes the transaction isolation to Repeatable Read or Serializable, serialization behavior and retries must be reviewed before rollout; this MVP does not have a generic transaction retry loop.

If the same key is reused for different canonical data, the original invoice remains unchanged and the new request gets 409. Matching retries return the original 201 status/body and an `Idempotency-Replayed: true` header. The effect is idempotent even though the replay header differs from the first response.

## Failure points

- Before a transaction: no claim or invoice exists; retry normally.
- During invoice/item writes: PostgreSQL rolls back claim, invoice and items together.
- Before commit: same rollback behavior.
- After commit but before HTTP response: retry finds the completed claim and returns the invoice already committed.
- After external provider submission: not handled here. A future outbox/job, provider idempotency contract, and reconciliation process are needed; a local database transaction cannot atomically commit a remote HTTP effect.

An `IntegrityError` leaves a SQLAlchemy transaction unusable until rollback. Here the `Session.begin()` context handles rollback while unwinding before the error is mapped. The expected business-reference constraint is converted to a 409 only after that rollback; unknown integrity errors continue to surface rather than being hidden.

## Key and retention policy

The required header accepts 1–128 ASCII characters from letters, digits, `.`, `_`, `:`, and `-`. The example `invoice-request-001` is for documentation; production clients should use sufficiently random values. The current policy has **no automatic expiry or deletion**: silently freeing a key could allow a late retry to create a second financial record. This means the table grows over time. A production retention/tombstone and archive policy needs explicit product, legal, and recovery requirements before implementation.

## Local performance lab

`python scripts/demo_idempotency.py` sends 10 sequential retries, then 10, 50, and 100 concurrent requests for one key per case to `127.0.0.1:8000`. It reports actual statuses, replay count, committed rows, prevention count, unexpected error rate, mean/p50/p95/p99 client-observed latency, wall time and throughput. It queries PostgreSQL to verify persisted rows. This is a small single-host smoke test, not a capacity benchmark. Expected 201 replays are not errors; conflicts are counted separately. No public service is targeted.

Duplicate creations prevented = total attempts minus invoice rows persisted for that unique test reference. Latency percentiles use nearest-rank over each request's measured round trip; client scheduling, local network, Python, Uvicorn and PostgreSQL all contribute. Results are recorded in `docs/TEST_REPORT.md` after actual execution.

Observed in one run: sequential 10 attempts created 1/replayed 9 (14.44 req/s); concurrent 10 created 1/replayed 9 (17.63 req/s); concurrent 50 created 1/replayed 49 (53.55 req/s); concurrent 100 created 1/replayed 99 (60.06 req/s). There were zero unexpected HTTP errors and one persisted invoice/key row per case. The full measured latency percentiles and wall times are in `docs/TEST_REPORT.md`; this is a local smoke observation, not a production capacity claim.

**Throughput** is completed HTTP attempts divided by wall time. **Latency** is one request's client-observed round trip; p50 is the nearest-rank median, p95/p99 show the slower tail, and mean can be pulled by outliers. **Unexpected error rate** here counts only statuses outside expected 201/409; a conflict is reported separately. **Database contention** occurs when same-key insertions wait on the unique index entry. A bounded connection pool can queue callers when active DB work exceeds pool capacity; monitor pool wait/timeout and database metrics before making sizing claims.

## Phase 4 provider submission boundary

The caller explicitly POSTs to `/api/v1/invoices/{id}/provider-submissions`. Invoice creation/replay never does this call. PostgreSQL commits one `submitting` row per `(invoice, provider)` before the HTTP request. A unique constraint prevents a second handler from creating a parallel submission. Completed and uncertain attempts are not POSTed again by repeating this endpoint.

HTTP 2xx results normalize to provider states. Validation errors and rate limits are persisted with safe error codes. Phase 5 worker behavior, including automatic retries and stable-reference reconciliation, is documented in [Queue architecture](QUEUE_ARCHITECTURE.md), [Retry policy](RETRY_POLICY.md), and [Reconciliation](RECONCILIATION.md). Status GET is local database-only.

The demo mock process stores provider records in its own SQLite database, independent of InvoiceGuard's PostgreSQL transaction. Its unique external reference makes the mock's repeated POST return the same record. That is a mock contract, not evidence of Marmin's idempotency behavior. A crash can leave a `submitting` record, which blocks a second POST; the status GET may still reconcile it by stable reference. Automatic stale-submission recovery/leases are future work.

## System design boundary

- **One application instance:** request threads share one repository/engine; separate Sessions are coordinated by the same PostgreSQL constraint.
- **Multiple instances/processes:** correctness is unchanged as long as each instance uses the same PostgreSQL database and compatible migrations. No Python mutex or local cache is the authority.
- **Two-process check:** two local Uvicorn processes on ports 8000/8001 received 20 same-key requests; one created, 19 replayed, all shared one invoice ID, and PostgreSQL had one invoice/key row. This directly checks cross-process arbitration on one host.
- **100 simultaneous same-key requests:** in this one local run, one invoice was created and 99 responses replayed, with 0 unexpected HTTP failures. Observed p95 was 1,238.91 ms and throughput 60.06 requests/s for that burst. This says nothing definitive about a different host or sustained load.
- **10,000 invoice requests/day:** arithmetic average is about 0.116 requests/second, but real traffic is bursty. The local burst experiment is not a capacity guarantee; test expected burst shape and broader DB workload before production sizing.
- **Temporary PostgreSQL outage:** readiness is 503 and create operations cannot commit; callers should retry with the same key once the service is ready. The test suite retains Phase 2 outage handling.
- **Network timeout:** outcome is ambiguous; use the same key and unchanged payload. The database decides whether the retry creates or replays.
- **Remote provider timeout:** not solved by this local transaction. Later provider integration needs durable job/outbox state, provider-supported keys where available, and reconciliation.

---

## Phase 6 addendum

Existing Phase 5 reliability remains: invoice + job + idempotency + audit commit atomically; PostgreSQL worker claims are fenced; retry/reconciliation policies treat ambiguous transport differently from verified safe retry; local provider and DB are independent failure domains.

Phase 6 adds an at-least-once webhook receipt model: sender retries may deliver the same event; a provider/account/event unique key and body digest make receiver dedupe durable. Acknowledge only after inbox transaction commit. The worker processes event row and invoice update in one DB transaction with row locks, revision guards and audit. A process crash before commit leaves the inbox event eligible; a crash after commit leaves it processed. This does not promise end-to-end exactly once outside PostgreSQL.

Webhook references that do not yet resolve receive bounded retries and then `failed` status for investigation. Conflicting terminal provider states are failed and audited rather than overwriting confirmed invoice state. A terminal webhook can complete/skip an unstarted invoice submission; a worker with an already claimed lease rechecks terminal state before making outbound HTTP. No real provider resource fetch or Marmin transition is implemented.

API quotas and webhook quotas are in-process token buckets. They protect a single local process but reset on restart and are not globally coordinated. Production deployment needs shared quota storage/gateway controls, alerting, inbox retention policy, provider-specific key rotation and operational review.
