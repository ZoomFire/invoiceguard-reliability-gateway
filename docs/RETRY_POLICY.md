# Retry policy

Retry policy depends on what is known about the provider effect, not just the HTTP status. `safe_to_retry` means the adapter can establish that the provider did not accept the operation. Timeouts, malformed responses, and ambiguous 5xx results are not automatically classified as safe.

## Delay

For attempt *n*, local delay is `min(max_delay, base_delay × 2^(n−1))` plus bounded symmetric jitter. The implementation uses a uniformly sampled multiplier within `1 ± jitter_fraction`, clamps local delay at the configured maximum, and never sleeps a worker thread. The durable job's `scheduled_at` holds the next eligible time.

When a provider supplies `Retry-After`, the parsed integer seconds or HTTP-date delay is a minimum. The worker does not retry before that time, even if it exceeds the local backoff cap. Invalid or past dates are ignored. Rate limiting may still be ambiguous, so a provider adapter must declare whether a 429 definitively preceded acceptance before treating it as a safe POST retry.

The local mock provides one deterministic safe 503-before-write case and a 429 case that is not assumed safe. Its semantics are a test contract only. Exhausted safe submission attempts become `dead_lettered`; exhausted ambiguous reconciliation attempts become `manual_review`. Dead-letter recovery may explicitly retry; ambiguous recovery must reconcile.

## Operational notes

Do not sleep while holding a transaction, row lock, or worker lease. Persist the next schedule and let the worker process other work. Watch ready queue depth, oldest ready age, attempts, completion latency, dead letters, manual review, and heartbeat age. This project reports current counts and recent completion duration; it does not yet calculate time-windowed rates or alert thresholds.
