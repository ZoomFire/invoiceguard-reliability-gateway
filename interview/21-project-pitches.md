# Project pitches

## 30-second elevator pitch

“InvoiceGuard is an independent portfolio project exploring reliable e-invoicing integrations. It accepts invoice requests through FastAPI, uses PostgreSQL transactions and idempotency to avoid duplicate local work, and processes submissions asynchronously through a durable worker. If a provider outcome is ambiguous, it reconciles status before retrying. The provider is a local mock; I have not integrated Marmin or deployed the project.”

## 60-second recruiter pitch

“I built InvoiceGuard to learn how financial integrations should behave when networks fail. ERP developers send typed invoice requests to a FastAPI API. PostgreSQL stores the invoice, idempotency result, provider submission and background job atomically. A worker claims jobs with leases and fencing, calls an independent mock provider, and classifies failures into safe retries or reconciliation. The React/TypeScript site explains the product and provides a key-gated operations workspace. I verified 67 backend tests and 80% backend statement coverage locally; GitHub CI passed 67 backend and 7 frontend tests with 81% backend coverage. This is an independent portfolio project with no real Marmin adapter or cloud deployment.”

## 2-minute technical pitch

Start with the timeout ambiguity. Explain the API's scoped key authentication, Pydantic validation and canonical request fingerprint; PostgreSQL's unique idempotency claim and tenant/reference constraint; one transaction for invoice, item, provider submission, job and initial audit; and response replay for the same key/body. Then explain `SKIP LOCKED`, lease expiry and fencing, provider I/O outside the database transaction, and why an ambiguous timeout schedules a status lookup before another POST. Mention HMAC inbox persistence, duplicate/out-of-order protection, tests and limits: mock provider only, process-local rate limit, no production environment or deployment. Close with one real measurement and its test boundary rather than broad reliability claims.

## 5-minute demo outline

1. Explain this is a local portfolio build and use only the mock provider/test key.
2. Show a successful synthetic invoice and its `queued` response.
3. Replay the same idempotency key and show replay metadata/one row invariant.
4. Trigger `after_accept_timeout` only in local/test; show uncertainty followed by reconciliation.
5. Show job/audit state and a signed webhook test or documented flow.
6. Finish with limitations: no real Marmin call, no cloud URL, and no production capacity claim.

Do not demo destructive database reset scripts against anything except `invoiceguard_test`.
