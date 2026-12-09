# Phase 3 security notes

## Implemented safeguards

- `Idempotency-Key` is required and constrained to 1–128 permitted ASCII characters. FastAPI rejects missing, oversized, or malformed values before database access.
- Idempotency rows are scoped to tenant and versioned operation. The public API uses the fixed demo tenant and does not accept a client-controlled tenant ID.
- Invoice retrieval filters by the current tenant scope. A UUID belonging to another tenant resolves as 404 through this API.
- The fingerprint, invoice, line items, and completion reference are not written to logs. Logs record only the operation, request correlation ID, and whether the result was replayed; the raw key and invoice body are omitted.
- Key claims and invoice state share one transaction, preventing a committed claim without its invoice or an invoice without its claim through this route.
- Fingerprints are SHA-256 equality digests, not encrypted data. They are not used as authentication tokens or authorization proof.
- No expiry task deletes keys. Expiring a key without understanding late client retries could re-enable duplicate financial records.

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

Local idempotency covers creation of the local invoice record only. It does not guarantee exactly-once payment or provider submission. Later work needs durable jobs/outbox state, authenticated provider requests, provider-specific idempotency support where available, and reconciliation for ambiguous timeouts.
