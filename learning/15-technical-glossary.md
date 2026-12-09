# Technical glossary

## Phase 3 concurrency and request reliability

- **Idempotency:** repeating one logical operation yields one durable effect. Hinglish: retry aaye, duplicate invoice na bane.
- **Idempotency key:** client-generated identifier for retries of one operation; scoped here by tenant + operation.
- **Request fingerprint:** deterministic SHA-256 digest of normalized request semantics, used to detect key reuse with different data.
- **Canonicalization:** serialize equivalent input into identical bytes by fixed decimal scales, sorted object keys, and normalized currency/date, while preserving line-item list order.
- **Race condition:** timing-dependent result from concurrent access to shared state, such as check-before-insert.
- **Critical section:** shared-state work that needs coordination.
- **Mutex:** in-process lock; it does not coordinate multiple API processes.
- **Atomic database constraint:** rule enforced by PostgreSQL as part of a write, e.g. the scoped unique key.
- **ON CONFLICT:** PostgreSQL insert clause to resolve a unique conflict without a separate check-then-insert window.
- **Replay:** return the saved invoice for the same scoped key and matching fingerprint; Phase 3 keeps HTTP 201 and sets a replay response header.
- **TOCTOU:** time-of-check to time-of-use gap in which state changes after checking but before acting.
- **Exactly-once effect:** desired business result; a local transaction cannot by itself ensure exactly-once delivery to an external provider.
- **Tombstone:** retained minimal key record that can prevent an old retry from being treated as new after response data expires.

| Term | Beginner definition |
|---|---|
| ACID | Transaction properties: atomicity, consistency, isolation, durability. |
| Alembic | SQLAlchemy's migration tool for versioning database schema changes. |
| Backend | Server-side program that applies rules, accesses data/services, and responds to clients. |
| ASGI | Python interface between asynchronous application servers and web frameworks. |
| Blocking I/O | An operation that occupies its thread while waiting, preventing that thread from doing other work. |
| Concurrency | Multiple tasks make progress during overlapping time periods. |
| Connection pool | Bounded set of reusable database connections. |
| Correlation ID | Request identifier copied into responses and logs to connect related records. |
| Decimal | Base-10 numeric type useful for exact decimal financial representation with chosen rounding. |
| Dependency injection | Supplying a component's dependency from outside that component. |
| Deadlock | Cycle of transactions waiting on locks held by one another. |
| Event loop | Scheduler that coordinates coroutines and resumes them when awaited work is ready. |
| Idempotent | Repeating an operation has the same intended effect as performing it once. |
| In-memory repository | Temporary process-local storage; data is lost on process restart. |
| Isolation level | Rule set for which concurrent commits a transaction can observe. |
| MVCC | Multi-Version Concurrency Control; PostgreSQL row versions support transaction snapshots. |
| Migration | Versioned operation that changes database structure. |
| Normalization | Organizing related facts to reduce duplication and update anomalies. |
| Middleware | Code that runs around an HTTP request/response. |
| OpenAPI | Machine-readable description of API operations, inputs, and outputs. |
| Pydantic model | Python model that parses, validates, and serializes structured data. |
| Primary key | Chosen non-null row identifier. |
| Foreign key | Constraint requiring a referenced row to exist. |
| Unique constraint | Database rule forbidding duplicate values or combinations. |
| REST | Architectural style that uses resources and a uniform interface for network APIs. |
| Serialization | Converting application values into a wire format such as JSON. |
| Deserialization | Parsing a wire format such as JSON into application values. |
| Transaction | Unit of database work committed together or rolled back together. |
| Flush | Send pending ORM changes as SQL inside the current transaction. |
| Commit | Make a transaction's successful changes permanent. |
| Rollback | Undo uncommitted changes from the current transaction. |
| Savepoint | Marker inside a transaction to roll back part of the work. |
| NUMERIC | PostgreSQL exact decimal type with declared precision and scale. |
| Uvicorn | ASGI server used to receive HTTP requests and run the FastAPI application. |
| Client | Program that requests data or an operation from a server. |
| DNS | Naming system that looks up network records for a host name. |
| HTTP | Protocol for structured web requests and responses. |
| HTTPS | HTTP protected by TLS encryption and certificate-based server authentication. |
| IP address | Address used to route network packets to a device/interface. |
| JSON | Text format for structured data, commonly used in APIs. |
| Port | Numbered endpoint for an application service on a host. |
| TLS | Protocol that protects a network connection and authenticates its peer. |
| Timeout | A deadline expired before a response arrived; it does not by itself prove whether remote work happened. |

## Phase 5 distributed systems

| Term | Meaning |
|---|---|
| Acknowledgement | Confirmation that the receiving component accepted a request/message; HTTP 202 here confirms durable queued work, not provider acceptance. |
| At-least-once | Work is retried until resolved, so it can execute more than once. |
| Backpressure | Mechanism to slow intake when downstream work accumulates faster than consumers can process it. |
| Backoff | Delay before retry, often increasing after repeated failures. |
| Dead letter | Persisted safe work that exhausted automated attempts and awaits operator attention/recovery. |
| Distributed system | Independent components coordinate over communication boundaries and can fail separately. |
| Fencing token | Monotonically increasing claim version that rejects stale worker database writes. |
| Jitter | Random adjustment to retry delay that spreads workers over time. |
| Lease | Time-limited ownership of a job; expiry enables recovery after worker loss. |
| Manual review | State for unresolved ambiguity that automation cannot safely decide. |
| Message/job | Durable instruction to perform work, stored here as a PostgreSQL row. |
| Reconciliation | Compare local and provider state by a stable reference to resolve uncertainty. |
| Retry-After | Provider hint for the earliest allowed retry time; treated as a minimum. |
| `SKIP LOCKED` | PostgreSQL row-lock option that lets another claimant skip rows already locked. |
| Temporal decoupling | Producer and consumer do not need to be running at the same moment because work is persisted. |
| Transactional outbox | Pattern storing business state and publication intent atomically before a separate relay publishes it. |
| Visibility timeout | Broker-style period during which a delivered message is hidden from other consumers; our database equivalent is a lease. |
| Worker | Separate process that claims durable jobs and performs provider I/O. |
# Phase 6 security vocabulary

- **Authentication:** checking a credential to establish machine identity. Hinglish: “tum kaun ho?”
- **Authorization:** permission check after identity. “Tum kya kar sakte ho?”
- **API key digest:** one-way SHA-256 representation used to validate random credential without storing recoverable plaintext.
- **Scope:** least-privilege permission such as `invoices:read` or `admin:recovery`.
- **Tenant isolation:** ensure a principal can query only its customer's rows.
- **HMAC:** keyed integrity/authenticity tag computed over exact bytes.
- **Raw body:** original HTTP body bytes before parsing; signature input can depend on exact spacing/encoding.
- **Replay attack:** reuse a valid captured request. Timestamp windows limit freshness; durable unique IDs dedupe retries.
- **Webhook inbox:** persistent table where signed events wait for background application.
- **Event digest:** payload hash used to detect event-ID reuse with altered data.
- **Out-of-order event:** older state notification arrives after newer one; only trusted versions or authoritative state can order them.
- **Token bucket:** rate limiter that refills capacity continuously and charges tokens per request.
- **BOLA:** Broken Object Level Authorization; object ID lookup lacks ownership check.
- **SSRF:** Server-Side Request Forgery; attacker-controlled URL makes server contact unintended network resources.
- **RLS:** PostgreSQL Row-Level Security; database-enforced row policies (not enabled here).
- **Least privilege:** give each API key only required tenant and actions.
