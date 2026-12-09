# Phase 5 known limitations

- The only runnable provider adapter is a local mock. There is no live Marmin client or claim about its idempotency, lookup consistency, or retry semantics.
- A provider-side effect cannot be atomically committed with PostgreSQL. Reconciliation reduces uncertainty; arbitrary external providers can still make duplicate avoidance impossible without their cooperation.
- One synchronous worker handles one job at a time; there is no async pool, lease renewal, or horizontal-load benchmark.
- The current API uses one fixed demo tenant and has no authentication or authorization. Operator retry routes only run in development/test and are not production controls.
- Heartbeat and queue metrics are diagnostic snapshots, not a full monitoring/alerting platform. Throughput rates, histograms, provider-specific circuit breakers, and dashboards are absent.
- Retry scheduling stores one current job row rather than an immutable attempt table. Audit events preserve transitions, but retention, privacy, and partitioning are future design work.
- Provider lookup may be eventual or unavailable. After bounded inconclusive reconciliation, the system stops automated action and requires manual review.
- Graceful shutdown does not interrupt a synchronous HTTP call. Lease length must exceed the adapter timeout; production execution needs renewal and orchestration coordination.
