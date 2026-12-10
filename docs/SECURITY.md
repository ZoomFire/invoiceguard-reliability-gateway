# Phase 4 security baseline (historical)

> This section records the Phase 4 security state and is superseded where noted by the Phase 6 addendum below. Current API keys, scopes, tenant derivation, webhook protections and remaining risks are described in the Phase 6 sections.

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

---

## Phase 6 addendum

Phase 6 adds machine API keys, scope authorization, credential-derived tenant filters, signed mock webhooks, payload limits, and process-local rate limiting. This is an engineering MVP, not a penetration-test result, compliance claim, or public-deployment certification.

## Authentication and permissions

- `X-API-Key` credentials are generated from cryptographic randomness. The cleartext is returned once by `python -m scripts.manage_api_key create`; only SHA-256 digest, nonsecret key prefix, tenant, scopes, state and expiry are stored in PostgreSQL.
- Key checks use a constant-time digest comparison. Keys can be revoked and expire; tenant suspension also disables their use. No public key-management route exists.
- Authenticated scope checks are server-side. `401` means missing/invalid/expired/revoked identity; `403` means valid identity without the route scope.
- Tenant ID comes from the API key row. Request body, query and headers cannot select a tenant. Invoice, job, submission, audit and queue metric reads use that tenant.
- Key issuance/revocation and provider-account mappings use local administrative scripts. Keep owner credentials away from the API process.

## Webhook boundary

The `/api/v1/webhooks/mock-provider` endpoint is intentionally not API-key authenticated; it verifies the independent mock protocol. It checks timestamp skew, signature over exact raw bytes, payload size/schema and configured provider account mapping. HMAC comparison is constant time. Event identity is unique per provider/account, payload digest detects event-ID reuse with altered content, and a durable inbox transaction commits before `202` acknowledgement. Duplicates receive `200` without a second event effect.

Mock signature v1 is `v1=` plus lowercase hex HMAC-SHA256 over `timestamp + "." + event_id + "." + raw_body`. Secret comes from `MOCK_WEBHOOK_SECRET`; no secret is logged. The mock sender and receiver deliberately do not claim to implement Marmin's signature protocol.

## API threat controls

| Threat area | Current control | Remaining concern |
|---|---|---|
| Object-level authorization | Tenant predicates on invoice, job, submission, audit and metrics queries | Application enforced; PostgreSQL row-level security not enabled |
| Authentication/function authorization | Hashed API keys, scopes, expiry/revocation; admin scopes for recovery/worker health | No interactive dashboard/session login |
| Property assignment/data exposure | Strict Pydantic request models and response schemas | Review any future fields before exposing them |
| Resource consumption | 1 MiB global body cap; smaller webhook cap; pagination max; per-key and per-provider-account token bucket | Rate buckets are process-local, not shared across API instances |
| SSRF / unsafe upstream | Local/test mock URLs are loopback-only; redirects/proxy env are disabled; portfolio callback host is explicitly allowlisted for the private API service | A future live adapter needs fixed configured hosts and egress controls |
| SQL injection | SQLAlchemy expression queries and bound values | Raw SQL still needs review when introduced |
| CORS/CSRF/XSS | No browser session or cookie auth and no permissive CORS middleware; API key remains explicit | The React UI exists, but CSP/security headers and full XSS/accessibility review remain unverified |
| Secrets | `.env` excluded from Git; configuration placeholders only; secrets omitted from logs | Production secret manager/rotation is deployment work |

The 2023 OWASP API Security Top 10 labels are used as an awareness checklist, not as proof of coverage: [official OWASP list](https://api-security.owasp.org/editions/2023/en/0x11-t10/).

## Operations

- `/health` and `/ready` disclose only process/storage status and are public.
- `GET /api/v1` is public. Invoice/job/submission/audit endpoints require a key and matching tenant scope.
- `GET /metrics` requires `ops:read` and is tenant-scoped. `GET /workers/health` requires `admin:ops` because heartbeat data is process-wide. Recovery requires `admin:recovery` and remains development/test only.
- Failure simulation headers only work in local/test mock mode. The provider simulator is loopback-bound locally; the portfolio simulator is private-network-only with webhook simulation enabled only for its allowlisted API callback.
- Logs include request ID, route, status and duration; never log authorization headers, raw webhook bodies, signatures or secrets.

## Local controls and test

Run `pytest tests/test_security_webhooks.py -q` for missing/scope auth, digest storage, revocation, tenant boundary, signature tampering, timestamp rejection, deduplication and stale-event protection. The full suite is the compatibility check. No test sends data to Marmin.

## Concepts (Hinglish)

Authentication gate par ID check karna hai; authorization badge ke permissions check karna hai. Tenant ID key ke server-side record se aata hai, isliye client `tenant_id` badal kar doosri company ka invoice nahi dekh sakta. Webhook HMAC ek sealed envelope jaisa hai: raw bytes badlenge toh signature match nahi karega. Inbox row commit hone ke baad hi acknowledgement milta hai; worker baad mein event process karta hai.
