# Ambiguous outcome reconciliation

Distributed systems cannot atomically commit a local PostgreSQL transaction and an unrelated provider's HTTP side effect. A timeout only says the caller did not receive a complete answer; it does not say the provider did nothing.

Each submission receives a stable external reference before any HTTP call. The worker commits `execution_stage=external_started` before making the call. If the result is lost or malformed, the job becomes a reconciliation job and the invoice becomes `submission_uncertain`. A later worker queries provider status with that reference. `accepted` and `rejected` finalize local state. `pending` remains `provider_pending` and schedules another lookup. An inconclusive result stays in reconciliation and never becomes permission to blindly POST.

The local mock can prove `not_found` is definitive because its lookup and unique reference use one strongly consistent SQLite database. Only that adapter contract permits safe resubmission after lookup returns no record. Many providers are eventually consistent or do not offer a lookup; for them, not-found is inconclusive and repeated uncertainty eventually reaches `manual_review` for an operator. Do not generalize the mock guarantee to Marmin without authoritative provider documentation and contract testing.

## Crash windows

| Crash point | Durable evidence | Recovery |
|---|---|---|
| Before claim commit | Job remains eligible | Another worker claims it |
| After claim, before external-start commit | Expired lease, stage `claimed` | Requeue submission |
| After external-start commit, before/during/after HTTP | Expired lease, stage `external_started` | Reconcile by external reference |
| After provider answer, before local result commit | Same ambiguous external-start evidence | Reconcile; fencing rejects stale writes |
| After local terminal commit | Completed job and audit state | No further provider call |

This limits duplicate effects when the provider offers stable lookup/idempotency behavior. It cannot provide exactly-once semantics against an arbitrary external system.
