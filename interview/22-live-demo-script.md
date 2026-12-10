# Local project demo script

## Before the demo

- Use a local API key with only needed scopes and synthetic invoice data.
- Confirm `.env` is not printed/shared. Confirm the API is in development/test with the mock provider.
- The repository currently has no deployed URL. Present the public site as local unless a future deployment is independently verified.

## Sequence (about five minutes)

1. Start at the public product page and explain the ERP timeout/duplicate problem.
2. Show the developer API example and the mock-provider boundary.
3. In the local workspace, submit one synthetic invoice; explain 201 means persisted/queued, not externally finalized.
4. Replay the same idempotency key; show replay metadata and that local invoice/job count remains one.
5. In a safe local/test run, trigger after-accept timeout; show `submission_uncertain`, reconciliation and eventual accepted state.
6. Show job and audit history; explain which endpoint/scope provides each view.
7. Close with evidence: 67 backend tests, 7 frontend tests, 80% statement coverage and limits (mock only, no cloud, not production load).

Never claim the browser demo itself performed a Marmin request. If local servers or a key are unavailable, use the recorded test evidence rather than manufacturing a live state.
