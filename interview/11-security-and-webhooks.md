# Lesson — Authentication, authorization and webhook security

This is a source-grounded explanation of InvoiceGuard's machine API keys and **local mock webhook protocol**. It is not a security certification or a claim of compatibility with a real provider's webhook contract.

## 1. Authentication versus authorization

**Hinglish:** Authentication ka sawal hai “request kis identity/key se aayi?” Authorization ka sawal hai “is identity ko kaunsa kaam karne ki permission hai?” InvoiceGuard API key se tenant/key identity nikalta hai, phir route ki required scope verify karta hai.

- Missing/invalid/expired/revoked key or suspended tenant → generic **401**.
- Valid key but missing required scope → **403**.
- Storage unavailable during auth → fail closed with **503**.

## 2. API key creation and storage

[`issue_api_key`](../app/core/auth.py#L33) generates an `ig_<16-hex-id>_<random-secret>` credential. The secret has 32 bytes of randomness encoded for transport. The complete plaintext is returned once; the database stores a lookup prefix and SHA-256 digest, not the credential. A fast digest is appropriate for this high-entropy random key; do not reuse this design for human passwords.

[`require_api_key`](../app/core/auth.py#L65) bounds/validates the header format, finds the key row by prefix, hashes the supplied credential, uses `hmac.compare_digest`, checks active/revoked state, expiry and tenant status, then returns an immutable `Principal(key_id, tenant_id, scopes)`. The raw credential is not logged. [`revoke_api_key`](../app/core/auth.py#L55) changes persisted status so subsequent requests fail.

## 3. Route scopes and tenant isolation

Routes declare a dependency such as `require_scope("invoices:write")`; [`require_scope`](../app/core/auth.py#L109) calls key authentication and compares the permission against the principal's scopes (or explicit wildcard). The route passes `principal.tenant_id` to service/repository code. A client does not select the tenant in the invoice body or query string.

Repositories also include tenant predicates. Cross-tenant tests verify that a caller cannot retrieve another tenant's invoice. There is **no PostgreSQL Row-Level Security**; correctness depends on the application consistently passing and filtering by tenant. This is a known boundary, not a claim of defense in depth equivalent to RLS.

## 4. Key API request flow

```mermaid
sequenceDiagram
  participant C as ERP client
  participant R as FastAPI route
  participant A as require_api_key / require_scope
  participant DB as PostgreSQL
  C->>R: X-API-Key + request
  R->>A: resolve required scope
  A->>DB: key-prefix lookup + tenant status
  A->>A: digest + constant-time compare + expiry/revocation/scope
  A-->>R: Principal(key ID, tenant ID, scopes)
  R->>DB: tenant-filtered operation
  R-->>C: response
```

API keys are machine credentials sent in a header. This project does not implement browser login, cookies, JWT sessions, OAuth, public signup, or a key issuance UI. Local management scripts restrict key creation/revocation to development/test, as described in [`AUTHENTICATION.md`](../docs/AUTHENTICATION.md).

## 5. Webhook threat model and raw-byte signature

Webhook endpoint is an inbound machine callback, so it does not authenticate with an ERP API key. The local route [`receive_mock_webhook`](../app/api/v1.py#L127) checks a configured mock secret, timestamp skew, payload size, signature, strict JSON schema, and rate limit. The signature scheme in [`webhook_signatures.py`](../app/core/webhook_signatures.py) is:

```text
v1=hex(HMAC-SHA256(secret, timestamp + "." + event_id + "." + exact_raw_body_bytes))
```

Both sides must sign the same bytes. Parsing and reserializing JSON before verification could alter whitespace, escaping, or field order. The verifier checks the signature format and compares with `hmac.compare_digest`. Timestamp skew (default max 300 seconds) limits replay window; event-ID deduplication handles legitimate provider redelivery within/after that window.

## 6. Durable inbox: authenticate, map, deduplicate, acknowledge

After successful signature and payload checks, route computes SHA-256 digest of the raw body and calls [`SqlAlchemyWebhookRepository.receive`](../app/repositories/webhooks.py#L31). In a PostgreSQL transaction, repository maps `(provider, provider_account_id)` to a trusted tenant, then inserts one inbox record under the unique `(provider, provider_account_id, provider_event_id)` key.

- First event: transaction commits inbox row, then local mock receiver returns **202** accepted.
- Same event ID + same digest: harmless duplicate, **200** duplicate response.
- Same event ID + different digest: **409** conflict; do not overwrite the original event.
- Unknown account: generic **401** to avoid revealing account mapping.
- Database unavailable: **503** and no success acknowledgement, so delivery may be retried.

The ack means “durably recorded locally,” not “invoice state already changed.” A worker later applies the event. This protects against losing an event after acknowledging but before processing.

## 7. Event processing, ordering and state invariants

[`process_one`](../app/repositories/webhooks.py#L66) claims a pending/due inbox row with `FOR UPDATE SKIP LOCKED`, resolves submission by tenant/provider/external reference, and locks invoice/submission rows. The state update, audit record and inbox completion commit together.

The local mock payload has an explicit `revision`. An event whose revision is less than or equal to the last applied invoice revision is marked processed and audited as stale. Unknown invoice references are retried with bounded delay, then marked failed. A conflicting accepted/rejected terminal state is preserved and the inbox event is failed/audited rather than overwriting the terminal invoice.

The explicit revision is **mock protocol behavior**. Project research says Marmin documents latest-state webhook semantics and its own payload/signature; do not assume it provides this revision field. A real adapter must follow its actual contract, safely resolve its current state and never fetch an arbitrary user-supplied URL without strict host/path and redirect controls.

## 8. Rate limits and resource bounds

Request body size is bounded by ASGI middleware; webhook route also has a webhook payload limit (default 65,536 bytes). API and webhook limits use [`app/core/rate_limit.py`](../app/core/rate_limit.py): an in-memory per-process token bucket. It returns **429** with `Retry-After`, but limits are not shared across multiple API instances and reset on process restart. This is local abuse friction, not a distributed quota system.

## 9. Defensive responses and failure mapping

| Failure | Local response/result | Why |
|---|---|---|
| Invalid/stale signature or unknown account | Generic 401 | Reject unauthenticated callback without exposing mapping details |
| Oversized raw body | 413 | Bound accepted payload size |
| Valid signature but invalid strict JSON/event shape | 422 | Reject unsupported payload |
| Same event ID, changed signed content | 409 | Stable event identity was reused inconsistently |
| Per-process quota exhausted | 429 + `Retry-After` | Ask sender to back off |
| Inbox DB unavailable | 503 | Do not acknowledge data that was not durably stored |

These codes describe the local mock endpoint. A real provider may require a different success status or response deadline; the delivery contract must be checked before an adapter is deployed.

## 10. Security tests and what they prove

`tests/test_security_webhooks.py` covers missing/insufficient, expired/revoked keys, digest-only storage, quotas/body size, cross-tenant access, tampered/stale webhook signatures, replay/dedupe/content conflict, concurrent duplicate delivery, unknown references, HTTP delivery retry, stale worker versus terminal webhook, and DB unavailable without acknowledgement. These are local test paths, not a complete penetration test or proof of correctness under every infrastructure topology.

Important cases: [`test_key_revocation_and_digest_only_storage`](../tests/test_security_webhooks.py#L87), [`test_cross_tenant_invoice_access_is_hidden`](../tests/test_security_webhooks.py#L115), [`test_webhook_signature_dedup_and_out_of_order_protection`](../tests/test_security_webhooks.py#L141), [`test_concurrent_webhook_redelivery_creates_one_inbox_row`](../tests/test_security_webhooks.py#L185), and [`test_database_unavailable_during_receipt_is_not_acknowledged`](../tests/test_security_webhooks.py#L333).

## 11. Limits and alternatives

Not implemented: JWT/OAuth/user sessions, public signup or key UI, PostgreSQL RLS, centralized secret manager, automated secret rotation workflow, separate-origin CORS policy, CSP, centralized distributed rate quotas, full penetration test, or security certification. The webhook secret is injected by configuration; production-grade storage/rotation is not verified.

Alternatives include mTLS, OAuth client credentials, signed JWTs, provider-managed signatures, and RLS. Each changes provisioning, revocation, key rotation and operational requirements. The project uses API keys for simple ERP machine identity and a synthetic HMAC protocol for the mock. Do not claim one method is universally best.

## 12. Interview answer

**English:** “For ERP requests, InvoiceGuard stores only a digest of a high-entropy API key, compares it in constant time, checks expiry/revocation and scopes, and derives tenant identity from the key. Repository queries filter by tenant, though PostgreSQL RLS is not configured. For mock webhooks, we verify timestamp plus event ID and exact raw-body HMAC before parsing, map provider account to tenant, insert/dedupe a durable inbox row transactionally, then process it asynchronously with revision and terminal-state guards. The webhook scheme and rate limits are mock/local; they are not claimed as Marmin-compatible or production-certified.”

**Hinglish cue:** key identity → permission scope → tenant boundary; webhook raw bytes sign → account map → durable dedupe → later process; limitation honestly.

## 13. Active recall

Explain why the webhook endpoint first verifies the exact raw body and commits a deduplicated inbox row before acknowledging. Include what the ack means, what happens on a duplicate, and why the local HMAC/revision protocol cannot be called Marmin-compatible.
