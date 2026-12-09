# Phase 4 security notes

## Implemented safeguards

- `Idempotency-Key` is required and constrained to 1–128 permitted ASCII characters. FastAPI rejects missing, oversized, or malformed values before database access.
- Idempotency rows are scoped to tenant and versioned operation. The public API uses the fixed demo tenant and does not accept a client-controlled tenant ID.
- Invoice retrieval filters by the current tenant scope. A UUID belonging to another tenant resolves as 404 through this API.
- The fingerprint, invoice, line items, and completion reference are not written to logs. Logs record only the operation, request correlation ID, and whether the result was replayed; the raw key and invoice body are omitted.
- Key claims and invoice state share one transaction, preventing a committed claim without its invoice or an invoice without its claim through this route.
- Fingerprints are SHA-256 equality digests, not encrypted data. They are not used as authentication tokens or authorization proof.
- No expiry task deletes keys. Expiring a key without understanding late client retries could re-enable duplicate financial records.
- Provider submission is an explicit route; invoice creation and its replay do not trigger the external side effect.
- Provider submission IDs are read/updated through the invoice's fixed demo-tenant scope. Mock external references are generated server-side.
- The HTTPX mock client requires HTTP on loopback, disables redirects and environment proxy inheritance, uses bounded connect/read/pool timeouts, and never uses user invoice fields to choose a destination.
- The mock's failure scenario header is only meaningful to the local mock adapter. Bind the mock server to `127.0.0.1`; do not expose it to a public network.
- Logs use an allowlist of metadata. Provider credentials and bodies are not logged. The local mock does not receive or require secrets.
- Live Marmin mode is not implemented/enabled. Official credentials are not present; no real e-invoice submission occurs.

## Current trust boundary

Authentication and tenant authorization are not implemented. The demo tenant is fixed in server code. Do not expose arbitrary tenant selection as a substitute for authentication. Before multi-tenant production use, derive tenant scope from an authenticated principal, ensure every read/write/query is scoped to that principal, and add authorization tests.

## Risks requiring later controls

- Random-key abuse can grow `idempotency_records`; future rate limits, quotas, monitoring, and retention/archive policy are needed.
- The 128-character app limit is not a replacement for the HTTP server's overall header-size limit.
- An attacker with access to an existing tenant's key and identical payload can replay its response only if they are also authorized as that tenant. Authentication is therefore a prerequisite to real tenant isolation.
- Do not log payloads, raw keys, access tokens, or full request headers. The current middleware logs request metadata only.
- A digest of predictable invoice content can be guessed by someone who can read the digest table. Restrict database access; do not treat fingerprints as confidential storage.
- Rate limiting and abuse detection are future work. This local MVP is not hardened for public Internet exposure.

## External side effects

Local idempotency covers creation of the local invoice and durable job. Fenced worker leases protect local state from stale claimants, but they do not guarantee exactly-once provider submission. A production integration needs authenticated provider requests, provider-specific idempotency support where available, and contract-backed reconciliation for ambiguous timeouts.

Operator recovery routes are available only with `APP_ENV=development` or `test`; they are not production authorization controls. Heartbeats and queue endpoints expose internal operational state and must remain behind authenticated operator access before any public deployment. Error details persisted on jobs are bounded and currently originate from adapter messages; production adapters must redact secrets and personal data before raising errors.
