# API key authentication

InvoiceGuard uses API keys for machine-to-machine ERP clients. A key has `ig_<12 hex id>_<random secret>` form. The identifier locates a row; SHA-256 over the full high-entropy credential is stored, never plaintext. High entropy makes a fast digest appropriate for verification; human passwords need a slow password KDF because they have low entropy.

Create locally with `python -m scripts.manage_api_key create --scopes invoices:read,invoices:write,jobs:read,audit:read`. Save the one-time `credential=` output in a secure local secret store. Revoke with `python -m scripts.manage_api_key revoke <key_id>`. Scripts are restricted to `APP_ENV=development|test`, use a migration/owner DB URL, and are not API routes. Expiry defaults to 90 days.

The request sends `X-API-Key`. Prefix lookup is indexed; digest comparison uses `hmac.compare_digest`. Revoked, expired, malformed, unknown and suspended-tenant credentials all return a generic 401. Database unavailability fails closed with 503. Scope failure returns 403. Credential values are not logged.

JWTs are not added: no user dashboard needs browser sessions, federation or delegated OAuth. Marmin's outbound API is a separate contract: its current docs describe backend HMAC-SHA256/Base64 token authentication that returns a short-lived JWT; InvoiceGuard has no live Marmin credentials or adapter.
