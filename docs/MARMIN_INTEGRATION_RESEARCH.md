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

---

## Phase 6 addendum

Research checked against the official Businesses API documentation on 2026-12-09. This is research only: InvoiceGuard has no Marmin credentials, sandbox provisioning, or real-provider calls.

## Verified official contract

- Marmin's current `20260507` docs describe server-to-server authentication: Client ID as HMAC-SHA256 message, Client Secret as HMAC key, Base64 signature in `X-HMAC-Signature`, exchanged for a short-lived JWT used as a Bearer token. API Integration must be enabled/provisioned for the organization. See [auth overview](https://docs.ae.marmin.ai/docs/2026-05-07/flow/businesses/auth/overview) and [token endpoint](https://docs.ae.marmin.ai/docs/2026-05-07/flow/businesses/auth/api-keys).
- Webhooks cover sales and purchase invoice/credit-note create/update events. Docs describe latest-state events, retry delivery, and a dead-letter queue after maximum retries. See [event list](https://docs.ae.marmin.ai/docs/2026-05-07/integration/webhooks/events) and [delivery behavior](https://docs.ae.marmin.ai/docs/2026-05-07/integration/webhooks/delivery-and-retry-behavior).
- Current webhook signature is HMAC-SHA256 over the raw request body, Base64 encoded in `X-HMAC-Signature`. Current docs also describe `X-Marmin-Signature` as a same-value alias scheduled to be removed 2026-12-31. Verify the current header and compare using constant-time logic in any adapter. See [signature verification](https://docs.ae.marmin.ai/docs/2026-05-07/integration/webhooks/signature-verification) and [request format](https://docs.ae.marmin.ai/docs/2026-05-07/integration/webhooks/request-format).
- Documented payload includes `org_id`, `event_type`, `profile_id`, `resource_id`, `resource_url`, `event_timestamp`, and `webhook_event_id`. Docs say fetch the resource URL for latest state. Do not fetch a user-supplied URL without strict host/path allowlisting and redirect protections.
- Marmin expects HTTP 200 for acknowledged events and retries non-2xx. It asks receivers to acknowledge within 2 seconds and process afterward; slow endpoints can be blocked with events held until restored. See [expected response](https://docs.ae.marmin.ai/docs/2026-05-07/integration/webhooks/expected-response) and [response time/blocking](https://docs.ae.marmin.ai/docs/2026-05-07/integration/webhooks/response-time-and-blocking).
- The delivery page states that only the latest event per document is retained, older pending events are discarded, and the service guarantees no stale/out-of-order event delivery. The published payload has no sequence/revision field, so consumers should still treat it as a latest-state notification rather than depending on a complete transition log. See [delivery behavior](https://docs.ae.marmin.ai/docs/2026-05-07/integration/webhooks/delivery-and-retry-behavior).
- The older wiki URL `https://wiki.marmin.ai/en/api-integration` was not readable in the research tool. The versioned developer docs above were readable and used as primary sources.

## Separate concepts

- General practice: authenticate the exact raw bytes, persist an inbox record before acknowledgement, deduplicate deliveries, and process state changes idempotently.
- InvoiceGuard mock: signature `v1=` + hex HMAC of timestamp, event ID and raw body; explicit mock `revision`; JSON fields and account mapping are synthetic.
- Unknown: actual account enablement, provisioned secret values, exact sandbox organization, organization-specific subscriptions, and live payloads. Not tested.

The mock route returns 202 on first durable acceptance and 200 on duplicate; a Marmin adapter should follow Marmin's documented 200 behavior. No real integration is claimed.
