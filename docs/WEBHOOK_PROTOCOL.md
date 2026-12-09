# Local mock webhook protocol (not Marmin's protocol)

`POST /api/v1/webhooks/mock-provider` accepts at most `WEBHOOK_MAX_PAYLOAD_BYTES` (default 64 KiB). Required headers:

| Header | Value |
|---|---|
| `X-Webhook-Timestamp` | Unix seconds; maximum absolute skew is `WEBHOOK_MAX_CLOCK_SKEW_SECONDS` (default 300) |
| `X-Webhook-Event-Id` | Stable provider event ID, 1–120 chars |
| `X-Webhook-Signature` | `v1=` + 64 lowercase hexadecimal HMAC-SHA256 characters |

Exact message bytes are UTF-8/ASCII timestamp, ASCII `.`, ASCII event ID, ASCII `.`, then the exact raw HTTP body bytes. HMAC key is `MOCK_WEBHOOK_SECRET`. No JSON parse/serialization occurs before verification. JSON schema includes provider account, event type `invoice.status.changed`, timezone-aware event time, external reference, `pending|accepted|rejected`, and positive monotonic mock revision.

The server resolves `(mock_marmin, provider_account_id)` from `webhook_integrations`. New valid events are persisted before `202`; same ID/same payload digest is acknowledged `200`; same ID/different digest is `409`; bad signature/timestamp/account is rejected. Raw bodies and signatures are not stored. The inbox retains only normalized fields and a payload digest.

The mock sender uses real HTTP, stable event ID across retries, a fresh timestamp/signature per attempt, up to three delivery attempts, a fixed loopback receiver URL, and no redirects/proxy inheritance. Enable only in a local mock process with `MOCK_PROVIDER_ALLOW_WEBHOOK_SIMULATION=1`, `MOCK_WEBHOOK_SECRET`, and optional loopback `INVOICEGUARD_WEBHOOK_URL`. This protocol is synthetic and intentionally differs from Marmin's Base64 signature over raw body in `X-HMAC-Signature`.
