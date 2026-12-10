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
| PostgreSQL | Relational database with transactions, constraints, JSONB, and concurrency controls. |
| Query plan | Database's chosen steps to read or change data. |
| Referential integrity | Foreign-key rules that keep relationships valid. |
| REST | Resource-oriented HTTP style using methods such as GET, POST, PATCH, DELETE. |
| SQLAlchemy | Python toolkit and ORM for mapping models and issuing SQL. |
| Transaction | Group of database operations committed or rolled back as one unit. |
| Unique constraint | Database rule rejecting duplicate key values. |

## Phase 3 onward: database and API reliability

- **Tenant isolation:** include a tenant identity in every read/write scope so one customer cannot access another's rows.
- **Retry:** repeat work after a transient failure using bounded attempts and delay.
- **Webhook:** provider-to-application HTTP event notification, validated with a signature and deduplicated.
- **Worker lease:** time-limited ownership of a queued job, renewed by heartbeat and fenced by a token/version.
- **Dead letter:** terminal queue state for work that exhausted automatic retry policy.
- **Reconciliation:** compare local state with provider state to resolve ambiguous outcomes.

## Phase 8 testing and performance

- **Assertion:** check that observed output equals the expected result. Hinglish: test ka pass/fail rule.
- **Fixture:** known test setup/cleanup, for example a dedicated PostgreSQL engine.
- **Deterministic test:** same controlled input gives the same result; no timing lottery.
- **Flaky test:** passes/fails depending on scheduling or external state.
- **Regression test:** test that preserves a fix against future breakage.
- **Unit test:** isolate one function/rule; **integration test:** connect real components such as FastAPI and PostgreSQL.
- **Contract test:** verifies both provider/client sides conform to a shared API contract.
- **E2E test:** drives a complete user journey through browser and real application boundaries.
- **Mock/stub/fake:** programmable stand-in / canned response / simplified functional substitute.
- **Code coverage:** proportion of executable lines visited; not proof of assertion quality.
- **Latency:** duration for one request; **throughput:** completed operations per second.
- **p50/p95/p99:** latency quantiles; p95 has 95% of samples at or below it.
- **Load/stress/spike/soak:** expected traffic / beyond expected / sudden burst / sustained load.
- **Saturation:** a resource reaches its capacity and requests queue or fail.
- **Bottleneck:** current limiting resource in a path.
- **Connection pool:** bounded set of reusable DB connections.
- **Index scan/sequential scan:** lookup through an index / reading the table in sequence.
- **EXPLAIN ANALYZE:** execute a query and show actual plan/timing; use only bounded read queries for inspection.
- **Core Web Vitals:** LCP (main content), INP (interaction responsiveness), CLS (visual layout shifts).
- **Code splitting:** deliver smaller route/feature chunks when needed instead of one initial JavaScript bundle.
- **Observability:** infer internal system behavior from logs, metrics and traces.
- **SLO/SLA:** internal service objective / customer-facing reliability agreement.
- **Fail-closed configuration:** reject startup when required safety conditions are not met.
- **Image/container:** immutable runtime package / running or stopped instance of that package.
- **Dockerfile/build context:** ordered image-building steps / files available to the build.
- **Multi-stage build:** compile/build in one stage and copy only runtime output to the final stage.
- **Docker Compose:** declarative multi-container service, network, volume, health and startup setup.
- **Container registry:** remote storage and distribution for built images.
- **Container volume:** persistent filesystem mounted into a container.
- **Ephemeral filesystem:** service files may disappear on restart or replacement.
- **Port mapping:** host listener forwards to a container listener; private peers can use service DNS.
- **Reverse proxy:** public HTTP/TLS edge that routes requests to application services.
- **CI runner:** machine/environment executing automated workflow jobs.
- **CI/CD:** automated integration checks/build and release/deployment flow.
- **Build artifact:** generated output such as a frontend bundle or container image.
- **Health/readiness:** process responsiveness / ability to serve safely with required dependencies.
- **Managed database:** provider-operated database service; app team still owns schema, access and restore decisions.
- **Deployment rollback:** return application release to compatible revision; database recovery needs its own plan.
- **Advisory lock:** PostgreSQL session-level lock used to serialize migration runners.
- **Portfolio environment:** mock-only public demo profile, distinct from financial production.
