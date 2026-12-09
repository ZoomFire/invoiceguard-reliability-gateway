# Marmin API integration research

Research date: 2026-12-09. This note describes the official public **Businesses API Integration** documentation. It is not a claim that InvoiceGuard has been provisioned or tested against Marmin.

## Verified contract

- Marmin documents separate Businesses API Integration, Partners, Product Wiki, and SFTP surfaces. This implementation targets the Businesses API Integration surface only.
- The integration is not self-service: a Marmin team provisions the organization/account and enables the API Integration feature. Client ID and Client Secret are provided through the Developer Dashboard. InvoiceGuard has no credentials and no live Marmin calls are enabled.
- The token flow is backend-only. `GET /auth/token?client_id=...` accepts a fresh Base64 HMAC-SHA256 signature in `X-HMAC-Signature`; the Client ID is the message and Client Secret the HMAC key. It returns a short-lived JWT and expiry. Reuse a JWT until expiration. Do not expose or log credentials, signatures, or JWTs. The legacy `X-Marmin-Signature` alias is scheduled for removal on 2026-12-31.
- The documented sandbox API base is `https://api-sandbox.ae.marmin.ai`. Sales invoice creation is `POST /api/sales-invoices/{business_profile_id}`, with a Bearer token and `X-API-Version: 20260507`.
- The create request is a UAE e-invoice payload conforming to UBL 2.1 with PINT AE customization. It requires fields absent from InvoiceGuard's current MVP, including transaction profile execution ID, a complete customer party and address, document lines with tax categories, and (conditionally) payment means and other regulatory data. Customer endpoint identifiers/schemes are documented as required. We therefore do not transform today's MVP invoice into a purportedly compliant Marmin request.
- The official docs list 60 requests/minute per authenticated account for the invoice create and retrieve endpoints. They describe rate-limit response headers and 429 guidance. This phase does not implement external retries.
- The create API may return a document that continues processing. Retrieval exposes `meta_info.peppol_status.overall_status`: `PENDING`, `APPROVED`, `REJECTED`, or `VALIDATION_FAILED`. The Peppol status log is a separate endpoint and may require Phase 2 subscription; both counterparties need Peppol eligibility for transmission.

## Phase 4 decisions and limits

The implemented adapter contract is provider-neutral and the tested provider is an independent local HTTP mock with its own SQLite file. The app does not authenticate to Marmin, send regulatory payloads, claim provider acceptance as UAE compliance, or treat InvoiceGuard's local create idempotency key as external exactly-once delivery. Submission is an explicit API action. A timeout after sending is recorded as uncertain; callers can query the mock by stable external reference rather than triggering an automatic second POST. Durable queueing, autonomous retries, webhooks, and reconciliation remain out of scope for this phase.

Before a real adapter is enabled, provision sandbox access and confirm subscription features, organization/business profile setup, API version, credentials and JWT lifecycle, exact create and status responses for the account, and a reviewed mapping from a richer compliant invoice model. Credentials must be injected from a secret store/environment and redacted from logs.

## Official sources

- [Businesses API overview](https://docs.ae.marmin.ai/docs/2026-05-07/flow/businesses)
- [Authentication overview](https://docs.ae.marmin.ai/docs/2026-05-07/flow/businesses/auth/overview)
- [HMAC SHA-256 signature](https://docs.ae.marmin.ai/docs/2026-05-07/flow/businesses/auth/generate-hmac-signature)
- [Obtain JWT access token](https://docs.ae.marmin.ai/docs/2026-05-07/flow/businesses/auth/api-keys)
- [Create a sales invoice](https://docs.ae.marmin.ai/docs/2026-05-07/flow/businesses/sale-documents/sale-invoices/create)
- [Retrieve a sales invoice and its status](https://docs.ae.marmin.ai/docs/2026-05-07/flow/businesses/sale-documents/sale-invoices/retrieve)
- [Get Peppol status logs](https://docs.ae.marmin.ai/docs/2026-05-07/flow/businesses/sale-documents/sale-invoices/retrieve-peppol-status-log)
- [Rate limiting](https://docs.ae.marmin.ai/docs/2026-05-07/supporting-resources/rate-limiting)
- [API changelog](https://docs.ae.marmin.ai/docs/2026-05-07/api-versioning/change-log)
