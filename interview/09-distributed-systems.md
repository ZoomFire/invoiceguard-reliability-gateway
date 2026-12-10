# Distributed systems and worker reliability

## Implemented mechanisms

Invoice creation writes work into PostgreSQL in the same transaction. Workers claim with `FOR UPDATE SKIP LOCKED`, persist a lease and increment a fencing token, perform network I/O after the claim transaction, then commit a guarded result. Retry policy supports bounded backoff/jitter and provider `Retry-After`; ambiguous outcomes create reconciliation work. Webhooks use a durable inbox with uniqueness and revision guards.

## Interview answer: why reconcile after timeout?

**English:** “A read timeout only says the client did not receive a timely response. The provider may have committed the operation. Blind POST retry can duplicate an external financial effect. If the provider supports a stable external reference and status lookup, we query it first; retry only when the outcome is sufficiently known to be safe. Otherwise the item reaches manual review.”

**Hinglish:** Timeout = response nahi mila; iska matlab provider ne reject kiya ye nahi. Pehle status lookup; certainty na ho to manual review, blind retry nahi.

## Implemented vs studied vs production work

Implemented/tested: leases, fencing, backoff, `Retry-After`, manual-review state, durable webhook inbox. Studied/design-only: CAP tradeoffs, circuit breakers, broker/Kafka migration, distributed backpressure. Production work still needed: shared rate limits, lease renewal for long calls, provider contracts, operational alerting, crash/soak/DR exercises. The transactional outbox name is not a separate table here: the durable job is enqueued in the same DB transaction.

Practice: draw “provider accepted, worker lost response, DB still uncertain”; narrate the test `test_timeout_after_acceptance_is_reconciled_without_second_post`.
