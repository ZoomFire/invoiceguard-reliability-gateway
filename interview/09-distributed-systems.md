# Lesson — Distributed systems and worker reliability

This lesson describes the local implementation and its limits. A passing deterministic test is not a production reliability or exactly-once guarantee.

## 1. What problem does a background worker solve?

**Hinglish:** ERP request aur external provider ka kaam ek hi HTTP request mein karoge to user ko provider ki speed/outage ka wait karna padega. InvoiceGuard pehle PostgreSQL mein invoice plus durable job commit karta hai, phir worker alag process mein provider se baat karta hai. API ka `queued` response local durable acceptance hai; provider acceptance baad mein hoti hai.

The pattern is sometimes called a **transactional outbox** because business state and pending work are committed in one database transaction. This repo has no separate `outbox` table: the durable `processing_jobs` row is inserted in the same transaction as invoice/submission/idempotency/audit state.

## 2. Why is this distributed?

The API, PostgreSQL, worker, and mock-provider process can fail independently and do not share one atomic transaction. PostgreSQL is the source of truth for local invoice/workflow state. The mock provider keeps separate SQLite state. There is no distributed commit that can atomically update both databases and transfer an HTTP response.

Analogy: a warehouse writes a dispatch instruction to its own ledger, then a courier takes it away. If the courier returns without a receipt, the warehouse cannot infer that the parcel was never delivered; it checks tracking before sending a second one.

## 3. Actual job lifecycle

```mermaid
stateDiagram-v2
  [*] --> pending: invoice transaction commits job
  pending --> processing: claim row lock + lease
  retry_scheduled --> processing: due claim
  processing --> completed: known terminal provider result
  processing --> retry_scheduled: explicitly safe retry
  processing --> pending: reconcile scheduled
  processing --> dead_lettered: safe attempts exhausted
  processing --> manual_review: ambiguous attempts exhausted
  processing --> pending: lease expires / recover
```

The repository inserts the job with the invoice inside the create transaction. [`claim_next`](../app/repositories/jobs.py#L349) selects an eligible due job in scheduled/created/ID order, locks one row with `FOR UPDATE SKIP LOCKED`, marks it processing, increments attempt count and fencing token, stores the worker/claim token/lease expiry, and returns a `JobLease`.

## 4. Worker flow and transaction boundary

[`InvoiceWorker.run_once`](../app/worker.py#L90) asks the repository for a lease, records busy heartbeat, then calls [`mark_external_started`](../app/repositories/jobs.py#L423) in a separate short DB transaction. Only after this durable stage marker does it call the provider adapter. The HTTP request runs **outside** the DB transaction, so a slow provider does not hold database row locks or a transaction open.

On a normalized result, `complete` or `schedule` opens another transaction, verifies the lease, updates invoice/submission/job state, clears the lease, and writes an audit event. The worker returns its heartbeat to idle in `finally`.

## 5. Concurrent claiming: `SKIP LOCKED`

Two workers can race to claim a due row. PostgreSQL row locking makes one hold the candidate; another using `SKIP LOCKED` skips the held row and can claim other work or report none. The test [`test_two_workers_cannot_claim_the_same_job`](../tests/test_provider_integration.py#L242) runs two repositories concurrently and asserts exactly one receives the lease.

This prevents the same database job being actively claimed by both workers at once. It is not a promise that an external provider sees only one request: a worker can lose its response after the provider has acted, which is why timeout reconciliation still matters.

## 6. Leases, expired-work recovery and fencing

A lease lets another process recover work if the owner disappears. [`_recover_expired`](../app/repositories/jobs.py#L286) treats the persisted `execution_stage` differently:

- If the lease expired **before** `external_started`, provider I/O is known not to have begun; the job can be requeued as a submit job.
- If it expired **after** `external_started`, the external side effect may have happened; recovery converts work to `reconcile_submission`, marks the invoice uncertain/reconciling, and checks provider state first.
- If attempts are exhausted after ambiguous work, state goes to `manual_review`; a safe-to-retry submission can instead become `dead_lettered`/failed.

The fencing token increments on each claim. `_lease_is_current` checks ownership/token/stage/expiry before accepting a completion or schedule update; a stale worker cannot overwrite newer state. Tests [`test_expired_lease_after_external_start_is_fenced_and_reclaimed_as_reconciliation`](../tests/test_provider_integration.py#L257) and [`test_expired_lease_before_external_io_requeues_submission`](../tests/test_provider_integration.py#L282) exercise the two branches.

**Limitation:** there is no lease renewal and each worker processes one item synchronously. The lease must exceed the bounded HTTP timeout plus local handling time. Long-running production calls would require renewal or a different execution policy.

## 7. At-least-once work and the exactly-once boundary

When a worker crashes, its durable job can be attempted again. That is retryable/at-least-once processing behavior: an external request might have been sent even if local completion was not stored. Database idempotency protects local create records; it cannot roll back a provider side effect.

The adapter sends a stable external reference and supports status lookup. After an ambiguous response the worker reconciles first; an explicit resubmit is allowed only when the provider contract says `not_found` is definitive. The local mock has that contract; a real provider may be eventually consistent or may not offer lookup. Thus the project claims neither universal exactly-once delivery nor a real-provider guarantee.

## 8. Retry versus reconciliation

[`_handle_submit_result`](../app/worker.py#L172) completes known accepted/rejected results, schedules reconciliation for `pending`, and reconciles other uncertain results. Exceptions are classified: a provider timeout and malformed response are ambiguous; a `ProviderUnavailable` or `ProviderError` marked `safe_to_retry` can schedule another submit; a definitive 422 is a terminal rejection.

[`_handle_status_result`](../app/worker.py#L180) completes known terminal lookup results. `pending` or inconclusive status schedules another lookup. Only `not_found` combined with `provider.not_found_is_definitive` schedules a resubmit. This is an explicit adapter contract check, not an assumption from HTTP 404 alone.

## 9. Backoff, jitter, Retry-After and exhaustion

[`retry_delay_seconds`](../app/worker.py#L41) uses bounded exponential backoff: `base × 2^(attempt−1)` capped locally, then symmetric jitter. A provider `Retry-After` is treated as a minimum and may exceed the local cap. The worker stores `scheduled_at` and returns, rather than sleeping while holding a job/worker slot.

At `max_attempts`, a known-safe submission retry can be dead-lettered for operator action. An ambiguous submit/reconciliation exhausts to `manual_review`, because another POST could duplicate a provider-side invoice. Test [`test_ambiguous_failures_exhaust_to_manual_review_and_operator_can_only_reconcile`](../tests/test_provider_integration.py#L301) verifies the operator endpoint permits reconciliation and rejects an unsafe blind retry.

## 10. Timeouts and tested recovery scenarios

Timeout means “the caller did not receive a timely answer,” not “the provider definitely rejected.” Three deterministic mock integration tests cover ambiguous recovery:

1. [`after-accept timeout`](../tests/test_provider_integration.py#L167): mock persists the invoice but drops the response; status lookup finds it and no second submit is sent.
2. [`before-accept timeout`](../tests/test_provider_integration.py#L184): mock has no record; definitive lookup says not found; the worker resubmits and then reaches accepted.
3. [`malformed provider response`](../tests/test_provider_integration.py#L201): response cannot be trusted; reconciliation discovers the accepted provider record.

They demonstrate those specific deterministic flows; 3/3 is not a statistical production recovery rate. The full scenario set and current count are in the [capability matrix](../docs/PROJECT_CAPABILITY_MATRIX.md).

## 11. Heartbeats, audit and operations visibility

The worker updates heartbeat state (`idle`, `busy`, `stopping`) and active job; audit events record claim, external-start, completion/recovery/manual-review transitions. API reads expose job and event history. These help an operator answer “is a worker alive?” and “what happened to this invoice?” They do not provide hosted alerting, a metrics backend, an SLO, automatic paging, or proof of operational readiness.

## 12. Alternatives and design tradeoffs

- **Synchronous provider call in API:** simpler flow, but request latency/outage coupling and harder crash recovery.
- **PostgreSQL durable queue:** shares the transaction/source of truth and uses tested row locks; may be suitable for modest workloads but requires careful polling/index/connection capacity.
- **Redis Streams, RabbitMQ, Kafka:** useful for higher throughput, fan-out, independent retention/consumer groups; adds infrastructure and a DB/broker dual-write boundary unless an outbox relay is used.
- **Provider idempotency key only:** can help if the real provider contract guarantees it; not assumed here.
- **Human-only recovery:** safest for rare uncertain effects but slow and operationally expensive.

This portfolio choice prioritizes one-store durability and inspectable local tests. It is not universally best; workload, provider guarantees and operations capability determine the production architecture.

## 13. Interview answer

**English:** “InvoiceGuard commits each invoice and its durable job atomically in PostgreSQL. Workers claim jobs with `FOR UPDATE SKIP LOCKED`, a lease and fencing token, then commit an external-start marker before making provider HTTP outside the transaction. Known-safe transient failures use bounded backoff and `Retry-After`; ambiguous outcomes create reconciliation work. If the lease expires after external I/O may have started, recovery reconciles rather than blindly resubmitting. The provider is a local mock, and exactly-once external effects are not claimed.”

**Hinglish cue:** atomic local enqueue → lock/lease/fence → network DB ke bahar → safe error retry, uncertain outcome lookup → provider boundary limitation.

## 14. Active recall — do not skip the pending first question

The project’s current interactive session still has the Lesson 1 timeout question pending. Answer that in your own words before moving the knowledge tracker or beginning later interactive lessons: what does the API know after `queued`, what is unknown after timeout, and why does the worker look up status before any resubmission?
