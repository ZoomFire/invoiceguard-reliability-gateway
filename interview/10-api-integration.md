# Lesson — External API integration and provider adapters

This lesson describes InvoiceGuard's **local mock provider adapter**. The name `MockMarminProvider` means “mock for the provider role”; it is not a Marmin SDK, live integration, or verified Marmin payload mapping.

## 1. What is an API integration?

**Hinglish:** API integration mein do alag software systems HTTP ya kisi agreed protocol se data exchange karte hain. Internal invoice model aur external provider ka request/response contract zaroori nahi ki same ho. Adapter external details ko boundary par rakhta hai aur baaki application ko ek stable interface deta hai.

The provider adapter pattern is useful when there may be multiple providers or one external contract can change independently from the invoice workflow.

## 2. Why does this boundary exist?

Network requests fail in ways a database write does not: timeout, reset, rate limit, provider validation response, wrong content type/body, redirect, or ambiguous server failure. If those details leak through every route/repository, failure handling becomes scattered and provider-specific.

InvoiceGuard's [`EInvoiceProvider`](../app/providers/contracts.py#L61) protocol defines `submit_invoice` and `get_status`. The worker consumes normalized `ProviderResult` values and classified exceptions. It does not parse mock HTTP JSON itself.

## 3. Input, output and actual call path

Worker builds an [`InvoiceSubmission`](../app/providers/contracts.py#L10) from the durable job/invoice: stable external reference, internal invoice ID, reference number, currency, and decimal amount string. [`MockMarminProvider.submit_invoice`](../app/providers/mock_marmin.py#L27) sends this to the local simulator's `POST /v1/invoices` with a correlation ID. The mock owns a separate SQLite state file; the API's PostgreSQL transaction cannot commit that provider database.

On a valid response, [`provider_result_from_json`](../app/providers/contracts.py#L75) converts JSON into a `ProviderResult` with provider, external reference, optional provider invoice ID, normalized status, and optional message. The worker then completes, schedules retry, or reconciles.

This is a small **synthetic** example of the parser's normalized response shape, not a published external provider contract:

```json
{
  "provider": "mock_marmin",
  "external_reference": "invoiceguard:synthetic-id",
  "provider_invoice_id": "mock-123",
  "status": "accepted",
  "message": "Accepted by local mock"
}
```

## 4. Adapter and contract responsibilities

| Concern | Source/function | Current responsibility |
|---|---|---|
| Provider-neutral data/errors | [`contracts.py`](../app/providers/contracts.py) | Dataclasses, result statuses, protocol, timeout/unavailable/protocol exceptions |
| HTTP submission/status lookup | [`MockMarminProvider`](../app/providers/mock_marmin.py#L19) | Builds local HTTP calls, handles status codes, parses JSON and raises normalized errors |
| Retry hint parsing | [`parse_retry_after`](../app/providers/mock_marmin.py#L111) | Parses seconds or HTTP date into nonnegative delay |
| HTTP client policy | [`create_http_client`](../app/providers/mock_marmin.py#L89) | Restricts URL to HTTP loopback, bounds timeouts, disables redirects and environment proxy trust |
| Local provider simulation | [`mock_provider/main.py`](../mock_provider/main.py) | Deterministic outcomes and independent SQLite persistence |
| Workflow decisions | [`InvoiceWorker`](../app/worker.py#L90) | Converts normalized results/errors into terminal completion, safe retry, or reconciliation |

One important future contract check for a real adapter: verify that echoed provider/reference identifiers match the request and follow the real provider's documented semantics. A structurally valid JSON object alone does not prove it describes the intended invoice.

## 5. Failure classification: status code is not the whole story

- **Known accepted/rejected/validation failure:** normalized terminal result; update local job/submission/invoice state. A 422 in this mock adapter is treated as a definitive validation failure.
- **429 with `Retry-After`:** this mock returns it before writing a provider record and marks the failure safe to retry. The delay becomes a minimum schedule. A real provider's 429 semantics must be confirmed before using the same safety flag.
- **Mock 503:** simulator injects it before provider persistence; adapter marks it safe to retry. HTTP 503 in an arbitrary provider is not automatically proof of no side effect.
- **Timeout:** may occur after the server committed but before the client received a reply; `ProviderTimeout` marks acceptance as possibly occurred. Reconcile before another POST.
- **Malformed 2xx response:** success cannot be trusted, but the provider may have committed. Raise `ProviderProtocolError`, then reconcile.
- **Other transport/server failures:** adapter conservatively raises a normalized unavailable/error. Worker retries only when `safe_to_retry=True`; otherwise it schedules reconciliation.
- **Status lookup `not_found`:** resubmission is safe only if `provider.not_found_is_definitive` is true. The mock uses one SQLite store for writes/reads; real eventual consistency may make absence inconclusive.

The worker uses the adapter's safety classification, not a blanket “retry all 5xx” rule. That classification must be grounded in each provider's contract.

## 6. Timeout example: why stable references matter

If the mock accepts an invoice then loses the response, InvoiceGuard retains a stable `external_reference`. The worker schedules a status lookup for that reference. If lookup returns accepted, it completes locally without a second submit. If lookup returns pending/inconclusive, it schedules another lookup. Only the mock's strong/definitive not-found contract permits a new submit.

This does not give exactly-once behavior across two databases. It makes an ambiguous operation recoverable under the mock's assumptions. A real provider may need its own idempotency token, stronger query semantics, or operator review.

## 7. HTTP safety and resource handling

The local adapter reuses an HTTPX client, bounds connect/pool/overall timeout, disables redirects, and sets `trust_env=False`. It refuses non-loopback/mock URLs. This reduces accidental calls to a production host in the mock mode. Client construction belongs to app/worker startup and the client is closed at process shutdown.

This guard is intentionally incompatible with a live remote provider. A real adapter should have a separate allowlisted HTTPS base URL, secure credential source, TLS verification, bounded connection/read timeouts, redirect policy, secret redaction, response-size limits, and provider-specific API-version validation. Do not weaken the mock guard to make a real-provider URL work.

## 8. Retry-After parsing and bounded schedules

[`parse_retry_after`](../app/providers/mock_marmin.py#L111) accepts delta seconds or HTTP-date. Worker backoff uses capped exponential delay plus jitter, and the provider hint is a lower bound. The worker stores a future `scheduled_at` and releases the worker; it does not sleep inside the database transaction or reserve a worker slot while waiting.

Malformed/negative hints are ignored (parsed as no delay or zero). A positive `Retry-After` is a minimum and can exceed the local exponential-backoff cap; the current code does not impose a separate maximum on a large positive provider hint. For a real adapter, validate/clamp this input against a documented operational policy so a provider hint cannot defer work unexpectedly far into the future.

## 9. Local failure scenarios and evidence

The simulator defines success, validation, before/after-accept timeout, rate limit, unavailable, malformed, and duplicate-reference behavior. The integration tests exercise six failure scenarios plus success paths; duplicate-reference behavior has no dedicated scenario test. Specific ambiguous recovery tests are linked from the [distributed-systems lesson](09-distributed-systems.md#10-timeouts-and-tested-recovery-scenarios). These deterministic tests show our state machine responds as expected; they do not estimate a real provider recovery percentage.

Test [`test_provider_failure_scenarios_follow_classified_policies`](../tests/test_provider_integration.py) checks validation/rate-limit/unavailable branches. `test_timeout_after_acceptance_is_reconciled_without_second_post`, `test_timeout_before_acceptance_reconciles_then_safely_retries_mock_contract`, and `test_malformed_response_reconciles_provider_acceptance` cover the uncertain outcomes. The [capability matrix](../docs/PROJECT_CAPABILITY_MATRIX.md) lists the present evidence and caveats.

## 10. What real Marmin integration would require

The repository's [Marmin integration research](../docs/MARMIN_INTEGRATION_RESEARCH.md) records public documentation review and a mismatch between the current simple portfolio invoice and the richer documented e-invoice model. It does not prove account provisioning, credentials, sandbox behavior, or adapter compatibility. Before enabling a live adapter, the team would need an approved provisioned sandbox, confirmed auth/version/rate/status/webhook contract, reviewed field mapping, redacted secrets, provider contract tests, and failure/reconciliation testing against that sandbox.

Public documentation can change; re-check the provider's current official contract before implementing. InvoiceGuard remains an independent portfolio project and makes no claim about Marmin's internal systems or defects.

## 11. Alternatives and tradeoffs

- Put provider HTTP and branching directly in the worker: fewer abstractions initially, but harder to test multiple contracts and mock failure categories independently.
- Use a provider-neutral protocol plus adapter (current design): keeps workflow decisions separate from wire-format details; still requires real adapter contract tests.
- Use provider SDK: can reduce transport boilerplate but introduces SDK/version coupling and does not remove need to classify ambiguous outcomes.
- Use provider-side idempotency only: valuable when the actual provider guarantees it; not assumed here.
- Synchronous API call: simpler response flow but couples ERP request latency/availability to provider and complicates crash recovery.

## 12. Interview answer

**English:** “I isolate provider HTTP behind a protocol and adapter. The worker supplies a stable external reference and consumes normalized results/errors. The mock lets us deterministically test validation, rate limits, transport failures, malformed responses, and ambiguous timeouts. We only retry failures explicitly classified as safe; otherwise we reconcile the provider status first. The adapter is loopback-only and uses bounded timeouts. This proves our local workflow behavior, not compatibility with Marmin; a live adapter needs provisioned sandbox contract tests and reviewed payload mapping.”

**Hinglish cue:** contract/interface → wire adapter → normalized result/error → safe retry vs reconcile → mock evidence ≠ live provider.

## 13. Active recall

Classify each case and say whether another POST is currently safe: (a) mock 429 with a 3-second `Retry-After`; (b) timeout after upload; (c) malformed HTTP 200; (d) mock lookup says `not_found`; (e) a real provider returns 404 from an eventually consistent lookup. Use the adapter's explicit `safe_to_retry` and `not_found_is_definitive` rules, not status-code intuition alone.
