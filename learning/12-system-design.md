# System design — interview practice

## Exercise: one million invoices/day (hypothetical)

This is an interview workload, **not a measured InvoiceGuard capacity**. At a 24-hour average, 1,000,000 / 86,400 ≈ **11.6 invoice creates/second**. For discussion, assume a 10× peak of about **116/s**; state the assumption and ask the interviewer to confirm burst shape and provider limits. Payload retention, retries, audit and webhook amplification can dominate storage and work volume, so quantify them before sizing.

## Requirements to clarify before drawing

- Who are the tenants and what does “processed” mean: accepted by API, provider acknowledged, or legally finalized?
- Required durability, availability, p95/p99 API latency, provider latency, regionality and data retention?
- Provider idempotency/status lookup, webhook ordering/signatures and quotas?
- Data residency, encryption, audit retention, tenant deletion and disaster recovery requirements?
- Peak-to-average ratio, invoice payload size, line-item count and expected retry fraction?

## Sketch only — design before reading a solution

```text
ERP clients
  -> edge/API gateway (TLS, auth, quotas)
  -> stateless invoice API
      -> PostgreSQL: invoices + unique idempotency claim + transactional outbox/job
  -> partitioned durable queue / PostgreSQL queue at smaller scale
  -> provider-specific worker pools (per-provider concurrency/rate limits)
  -> external providers
  <- signed webhook ingress -> durable inbox -> ordered/idempotent state updates
  -> reconciliation jobs for uncertain outcomes
  -> metrics, traces, audit, alerting and operator recovery
```

This is a starting prompt, not an answer key. In the mock interview, the learner must first draw and explain a design. After the attempt, compare a scaled design with InvoiceGuard's current implementation.

## Current MVP vs hypothetical scale

Current InvoiceGuard uses FastAPI, PostgreSQL, and one synchronous job loop per worker process, with `FOR UPDATE SKIP LOCKED`, leases, fencing tokens, and a local mock HTTP provider. At one million/day, first measure queue age and provider constraints; then consider more API replicas, worker pools partitioned by provider/account, a dedicated broker only if PostgreSQL queue contention warrants it, connection-pool budgets, partition/retention strategy, shared quotas, and tested backup/restore. Kafka is not automatically justified by this average rate.

## Capacity estimation prompt

If average invoice payload is `B` bytes and audit/webhook/retry multiplier is `M`, rough daily primary storage starts at `1,000,000 × B × M`; add indexes, replicas, WAL, backups, and retention overhead. Worker count depends on provider concurrency, rate caps, and service time: approximate required in-flight workers as arrival rate × average service time, then validate under provider limits and retries.

## Reliability cases to discuss

- DB commit succeeds but API response is lost: client retries with the same key; database uniqueness replays the original invoice.
- Worker dies before external I/O: lease expires and safe work is reclaimed.
- Worker dies after provider accepted but before local commit: treat as ambiguous; lookup/reconcile before retry.
- Webhook duplicates or arrives out of order: inbox uniqueness and revision guard prevent duplicate/stale transitions.
- Provider slows down: bounded concurrency, `Retry-After`, backoff/jitter, queue-age backpressure and circuit-breaking policy.
- Region loss: restore/recovery point objectives and replay semantics must be defined; current InvoiceGuard has no tested DR design.
