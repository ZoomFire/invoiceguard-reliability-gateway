# External API integration

`EInvoiceProvider` in [contracts.py](../app/providers/contracts.py#L61) defines submit/status operations and normalized result/error categories. `MockMarminProvider` in [mock_marmin.py](../app/providers/mock_marmin.py#L19) uses HTTPX with explicit timeout handling and parses retry hints. The independent simulator stores its own state in SQLite. The boundary keeps network-specific responses out of the core repository.

## Interview answer: why a mock?

“The mock lets us deterministically test success, validation, 429, 503, malformed responses and before/after-acceptance timeouts without sending financial data to an external service. It validates our own state transitions and recovery code. It does not prove compatibility with Marmin; that requires credentials, documentation review, sandbox contract tests and provider-approved sample payloads.”

Hinglish: Mock se failure cases repeatable hote hain. Lekin mock apne rules follow karta hai; real provider ke contract ka substitute nahi.

## Practice

Classify each response as known rejection, known acceptance, retryable known-no-effect, or ambiguous: HTTP 422; HTTP 429 with `Retry-After`; read timeout after request upload; malformed 200; status lookup says accepted. Explain which categories permit another POST and what evidence would change the answer.
