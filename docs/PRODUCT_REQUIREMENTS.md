# Product requirements

## Product promise

Help engineers submit invoices through a durable, tenant-scoped boundary that makes duplicate requests safer and ambiguous provider outcomes easier to investigate.

## Audience and journeys

- Engineers learn the system from public product, flow, security, and developer pages.
- Operators connect a locally issued, scoped API key and inspect only their tenant's persisted invoices, jobs, audit history, and metrics.
- An operator submits a validated invoice once, retains its idempotency key, and follows the actual status.
- A reviewer inspects a failed/manual-review job before invoking a backend state-checked recovery action.
- A visitor uses the playground only with a key for invoice simulations; all invoice payloads are synthetic and go to the local mock.

## Guardrails

Backend authorization remains authoritative. No frontend key issuance, provider secrets, real-provider calls, unverified performance claims, or automatic retries of financial submissions. Unsupported APIs are disclosed in the workspace.

## Out of scope for this iteration

Account signup, OAuth, multi-user browser sessions, key management APIs, a global webhook inbox listing endpoint, live Marmin integration, production hosting, tax rules, and formal compliance certification.
