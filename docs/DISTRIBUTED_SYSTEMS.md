# Distributed systems lessons for InvoiceGuard

## What counts as distributed?

A distributed system has independent components that communicate across a boundary, often a network, and can fail separately. A one-process program shares memory and usually has one lifecycle. InvoiceGuard is a modular monolith, but its API, PostgreSQL, worker process, and provider mock are independent components. Network calls can time out, one process can restart while another continues, and shared state must be coordinated durably.

**Hinglish:** ek hi product ke parts alag process ya machine par chal sakte hain. Network beech me hai, to ek part band ho sakta hai jab doosra abhi chal raha ho. Isliye har part ki failure alag sochni padti hai.

## Architecture choices

| Style | Shape | Useful when | Tradeoff |
|---|---|---|---|
| Monolith | One deployable application | Small product, simple operations | Boundaries can blur as code grows |
| Modular monolith | One deployable with clear internal modules | Shared transactions and one team | Modules still share runtime/deployment |
| Microservices | Independently deployed services | Teams/domains need independent ownership and scaling | Network, deployment, observability, and data consistency costs |
| Event driven | Components react to published events | Loose temporal coupling and fan-out | Delivery, ordering, replay, and schema evolution need care |

Microservices are not automatically better. Splitting a small system can add network failure modes and operational cost before there is a need for independent release or scaling. InvoiceGuard keeps the API modular while running a distinct worker and external provider boundary; this is enough to encounter real distributed failure problems.

## Failure and quality vocabulary

- **Partial failure:** one component fails while other components remain available. Example: API and PostgreSQL are healthy, provider is not.
- **Network partition:** communication between components is interrupted. Each side may still run but cannot safely infer the other's state.
- **Fault tolerance:** continue providing defined behavior despite some component failures.
- **Reliability:** perform the intended operation correctly over time.
- **Resilience:** detect, contain, recover from, and learn from failures.
- **Availability:** ability to serve requests now. A system may be available but return a safe `uncertain` result rather than a false success.
- **Scalability:** handle increased load by adding resources or changing design. Horizontal adds instances; vertical adds capacity to one machine.
- **Replication:** keep copies of data/process capacity for availability or read/load distribution; replication introduces lag and consistency choices.

Payment authorization, shopping checkout, ride booking, and e-invoice submission share the same central challenge: a local service may lose the response after another system has performed an external effect.

## Synchronous versus asynchronous

Synchronous flow: `Client → API → Provider → wait → response`. If the provider takes 30 seconds, client timeout, connection occupancy, and API worker capacity all suffer. Provider outage couples invoice intake to provider availability.

Asynchronous flow: `Client → API → PostgreSQL (invoice + job) → 202`; independently `Worker → Provider → persist outcome`. HTTP 202 means the request was accepted for processing, not that the invoice was accepted by the provider. InvoiceGuard's invoice creation currently returns 201 for the invoice resource with `processing_status=queued`; the explicit provider-submission acknowledgement returns 202 while the work remains active. The two meanings remain separate.

**Hinglish:** 202 ka matlab “kaam queue me pakka save hua”, “provider ne invoice accept kar liya” nahi. Client baad me status/events poll karke final state dekhta hai. Polling easy hai; event/webhook push later option hai.

FastAPI `BackgroundTasks` runs after the response in the same application process. It is useful for small best-effort work, but a process crash loses in-memory tasks and multiple replicas need coordination. A PostgreSQL row persists until a worker claims it. It is not a general-purpose broker and creates polling/database load, but fits this MVP's transaction and infrastructure needs.

## Queue and broker choices

A queue contains work offered by producers and claimed by consumers. FIFO is a possible ordering, not a universal property. InvoiceGuard orders eligible rows by scheduled time, creation time, then ID; `SKIP LOCKED` means jobs are not strict global FIFO when an earlier row is locked. A backlog is ready work not yet processed; consumer lag/oldest-ready age reveals delay. Backpressure means slowing or rejecting intake when downstream capacity is exceeded; current project measures backlog but has no intake throttling.

| Technology | Typical strengths | Cost/limitations |
|---|---|---|
| PostgreSQL queue | Atomic business row + job, existing durable database, familiar SQL | Polling adds DB work; queue contention/retention compete with OLTP |
| Redis | Fast ephemeral coordination/queues, rich ecosystem | Persistence/HA and durability depend on deployment/configuration; separate system |
| RabbitMQ | Routing, acknowledgements, consumer flow control | Broker operations and message/data consistency boundary |
| Kafka | Durable ordered partitions, replay, high-throughput event log | Partition/key design and consumer semantics; not a simple per-job delayed queue |
| Amazon SQS | Managed queues and visibility timeout | Cloud dependency, at-least-once duplicates, visibility/retention configuration |
| Celery | Python task framework with several brokers | Framework does not remove broker/delivery semantics or external side-effect ambiguity |

We use PostgreSQL only. A dedicated broker becomes appropriate if measured queue load harms OLTP, provider/event fan-out grows, independent retention/throughput is needed, or broker-specific routing/consumer features justify operations cost. A migration would need an outbox/relay or other durable handoff to avoid a new dual-write gap.

## Delivery guarantees and CAP intuition

At-most-once avoids re-execution but may lose work. At-least-once retries until completion but can duplicate execution. Exactly-once effect across independent database and provider cannot be guaranteed by a local queue alone. Idempotent consumer logic, provider idempotency keys, stable references, and reconciliation reduce risk when the remote contract supports them.

CAP theorem describes tradeoffs during a network partition for replicated data: a distributed datastore cannot guarantee both linearizable consistency and full availability on both partition sides. InvoiceGuard has one PostgreSQL authority today, so this is a conceptual design concern rather than a tested multi-region configuration. Our safer policy is to fail readiness/new durable acceptance if PostgreSQL is unavailable rather than claim work that was not persisted.

## Million/day interview sketch (hypothetical)

Start by clarifying payload size, peak-to-average ratio, provider limits, latency SLO, tenant isolation, and whether acceptance means local persistence or provider acceptance. One million/day averages `1,000,000 / 86,400 ≈ 11.6 invoices/sec`; a 10× peak assumption would be ~116/sec, but both are interview assumptions, not measurements. Define API contract and idempotency, persist invoice+outbox/job atomically, partition work by tenant/provider if ordering is needed, horizontally scale workers with bounded concurrency, respect provider quotas, reconcile ambiguity, and isolate tenants through authenticated principals. Measure database indexes/pool, oldest queue age, provider saturation, p95/p99 completion latency, and DLQ/manual review. Add broker/partitioning/HA only after load and SLO evidence. Include cost, retention, encryption, secrets, and operator authorization in the design.

InvoiceGuard is a starting point for that conversation, not a million/day benchmark. A bounded 10-job local comparison is recorded in [TEST_REPORT](TEST_REPORT.md); two worker processes were slower than one in that small sample. It currently uses one PostgreSQL instance, one synchronous job at a time per worker process, local mock provider, and no tenant authentication or HA deployment.
