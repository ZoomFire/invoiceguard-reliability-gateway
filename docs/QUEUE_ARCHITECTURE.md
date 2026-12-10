# Durable queue architecture

InvoiceGuard stores work in PostgreSQL so a process restart does not erase accepted work. The invoice create transaction writes the invoice header and items, idempotency record, provider submission row, initial `processing_jobs` row, and `invoice.queued` audit event. If any write fails, the transaction rolls back as one unit. An idempotency replay returns the original invoice and creates no second job.

## Claiming work

The worker opens a short transaction, recovers expired leases, then selects one due job with `FOR UPDATE SKIP LOCKED`. It marks that row `processing`, increments its attempt count and fencing token, assigns a random claim token and lease deadline, and commits. `SKIP LOCKED` lets another worker take a different row instead of waiting on the first worker's lock. The provider HTTP request happens after commit, so slow external I/O never holds a database row lock.

The job row is the durable queue. PostgreSQL's unique tenant/dedupe key prevents duplicate queue entries for an invoice submission. The provider submission has a unique invoice/provider constraint. Both protections are database constraints, so they work across processes.

## Why the queue is at least once

A worker can crash after the provider accepted an invoice but before the worker commits that answer. The queue must execute the job again to make progress, so execution is at least once. A lease and fencing token prevent an old worker from overwriting the state written by a newer claimant, but they cannot undo an HTTP request already received by a provider. The worker therefore records the external-start boundary and reconciles uncertain work by stable external reference before considering another submission.

## Persistence and indexes

The eligible-job partial index orders due `pending` and `retry_scheduled` rows by schedule, creation, and ID. A second partial index finds expired `processing` leases. Audit events record enqueue, claims, provider boundaries, retries, terminal outcomes, recovery, and operator action. They complement mutable current-state rows rather than replacing them.

The current implementation intentionally handles one job at a time per worker process. It supports tenant-scoped API keys/queries but has no PostgreSQL RLS, high-availability deployment, production throughput target, exactly-once provider effects, or production-grade schema rollout at arbitrary load.
