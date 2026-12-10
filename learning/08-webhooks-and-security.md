# 08 — Webhooks, API security and identity (Hinglish)

## 1. Authentication vs authorization

Office mein gate ID card verify karta hai: “tum kaun ho?” Yeh authentication hai. Room ka badge check karta hai ki “tum is room mein ja sakte ho?” Yeh authorization hai. Valid API key but missing scope = 403; missing/invalid key = 401.

InvoiceGuard key `ig_<id>_<secret>` mein ID indexed lookup ke liye hai, secret random hai. Database mein raw key nahi, SHA-256 digest hota hai. `hmac.compare_digest` safe comparison karta hai. Password alag hai: human password kam entropy ka hota hai, so slow password hashing KDF chahiye; random machine API key ke liye fast SHA-256 acceptable hai.

`python -m scripts.manage_api_key create` clear key ek baar dikhata hai. Key ka tenant DB row se resolve hota hai. Body/header ka tenant trust nahi karte. Har invoice/job/submission/audit query `principal.tenant_id` par filter hoti hai. Company A aur B ka same invoice reference alag tenant uniqueness mein allowed hai.

## 2. HMAC and webhooks

Webhook provider ka callback hai. Polling mein hum baar-baar provider ko poochte hain; webhook mein provider event bhejta hai. Valid HMAC se pata chalta hai shared secret holder ne exact bytes bheje aur bytes badle nahi. JSON parse karke phir stringify karenge toh whitespace/order bytes badal sakte hain; isliye raw body verify hota hai.

Local mock v1 message: `timestamp + "." + event_id + "." + raw_body`; HMAC-SHA256; header `v1=<hex>`. Marmin ka actual documented protocol alag: raw body only, Base64, `X-HMAC-Signature`. Dono ko mix nahi karna.

Replay ke liye fresh timestamp window + unique `(provider, account, event_id)` constraint use hota hai. Same event/body retry is normal, so it gets successful duplicate acknowledgement; same ID with changed digest gets conflict. Inbox transaction commit ke baad API ACK karta hai. Worker baad mein row lock leke invoice/submission/status/audit update karta hai.

```mermaid
sequenceDiagram
  Provider->>Receiver: raw body + event ID + timestamp + HMAC
  Receiver->>Receiver: size/skew/HMAC/schema checks
  Receiver->>Postgres: integration mapping + unique inbox insert
  Postgres-->>Receiver: commit
  Receiver-->>Provider: 202 (new) / 200 (duplicate)
  Worker->>Postgres: SKIP LOCKED claim + invoice row lock
  Worker->>Postgres: state + audit + event completion commit
```

## 3. State ordering and failure handling

Mock events have signed monotonic revisions. Revision 3 ke baad revision 2 aaye, toh audit ke saath ignore. Real providers may not provide revisions; timestamp alone total ordering proof nahi. Marmin docs say latest document state; actual adapter should fetch its documented resource safely, not use our mock revision.

HMAC fail ho toh no inbox write. DB fail ho toh no ACK success. Unknown invoice reference retries bounded times; phir `failed` record investigation ke liye rahega. Terminal `accepted/rejected` state conflicting old worker output se overwrite nahi hoti.

## 4. Threat model and safeguards

Assets: invoice money fields, tenant boundaries, API secrets, signing secret, provider outcome, audit history. Attack surfaces: REST routes, webhook endpoint, local operator scripts, mock callback, provider HTTP. Controls: least scope, tenant filter, body limits, pagination, process-local token bucket, ORM parameters, loopback-only local mock URLs or exact private portfolio callback host, no redirect/proxy inheritance, safe logs.

OWASP API 2023 risks especially relevant: BOLA (object ID cross-tenant), broken auth/function permission, resource exhaustion, SSRF and unsafe third-party consumption. Current app uses process-local rate limits; that is not a cluster quota. The browser UI uses no cookie auth, so classic cookie-based CSRF is not the current flow; CSP/security headers and full XSS review still need work. CORS would not authenticate an API client.

## 5. Source walkthrough

- `app/core/auth.py`: key generation, digest-only persistence, credential lookup, tenant principal, scope check.
- `app/api/v1.py`: route-specific scopes and raw webhook request verification.
- `app/core/webhook_signatures.py`: exact signed bytes and constant-time comparison.
- `app/repositories/webhooks.py`: transactional account mapping, dedupe, inbox processing, invoice lock, audit.
- `app/worker.py`: normal invoice job first, inbox work if none eligible.
- `alembic/versions/20261209_07_auth_webhook_security.py`: schema revision.

## 6. Tradeoffs / interview recap

API keys fit machine integration; JWT/OAuth add no value without user or delegation flows. Database digest allows revocation/expiry but DB metadata is security sensitive. Shared mock secret is simpler but production should have per-integration secrets. Process-local token buckets are cheap but each replica has its own limits. The receiver uses HTTP 202 for new mock events; Marmin docs expect HTTP 200 and require a separate adapter.

**Q:** Why is the key not encrypted? **A:** We only need to verify a random high-entropy secret; store digest and compare. Encryption would allow recovery unnecessarily.

**Q:** Why not ACK before DB commit? **A:** Provider may stop retrying after ACK, so losing the event would lose state.

**Q:** Does HMAC prevent replay? **A:** No. Timestamp window and persistent event dedupe are separate controls.

**Progress:** Code and tests are implemented; learner understanding has not been demonstrated yet. Checkpoint remains pending.
