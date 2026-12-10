# Security and webhook interview

## Implemented controls

- API keys are returned once; the database stores SHA-256 digests. `hmac.compare_digest` compares presented digest to stored digest. Expiry, revocation, tenant status and scopes are checked in [auth.py](../app/core/auth.py#L33).
- Routes request scopes such as `invoices:write`, `invoices:read`, `jobs:read` and `admin:recovery`.
- Tenant IDs come from authenticated key metadata, not a client-selected request parameter; repositories apply tenant filters.
- Webhook receiver checks timestamp skew, raw-body size, strict fields, HMAC, account mapping, quota, event uniqueness and revision ordering before durable acknowledgement.

## Interview answer: why HMAC the raw body?

“The receiver and sender must authenticate the same bytes. Parsing and reserializing JSON can change whitespace or field order and invalidate a legitimate signature. We verify timestamp/event metadata plus the exact raw body before trusting normalized fields; constant-time digest comparison reduces timing leakage. The local mock scheme is not asserted to match Marmin.”

**Hinglish:** JSON parse/re-serialize karne se bytes badal sakte hain, isliye signature check pehle original bytes par. Timestamp replay window aur event ID duplicate delivery rokne me help karte hain.

## Not implemented

No JWT/OAuth/browser sessions, public signup, CSP policy, PostgreSQL RLS, centralized secret manager, per-account secret rotation workflow, full penetration test, or security certification. CORS is not configured for a separate-origin deployment.
