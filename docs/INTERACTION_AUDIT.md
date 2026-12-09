# Interaction audit

Status meanings: **Source-reviewed** means the UI action has an implementation path and typed API contract; **Automated** means exercised by a browser test; **Not browser-verified** means the host blocked Vite before the application could render.

| Area | Interaction | Implemented behavior | Evidence/status |
|---|---|---|---|
| Public navigation | Product, how it works, playground, developers, OpenAPI, workspace | Route/link navigation | Source-reviewed; not browser-verified |
| Public navigation | Features, integrations, security, about | Route/link navigation | Source-reviewed; not browser-verified |
| Public home | Pipeline components | Hover, keyboard focus, or click updates explanatory copy | Source-reviewed; not browser-verified |
| How it works | 12 step selector | Select step to update technical explanation | Source-reviewed; not browser-verified |
| Developer guide | Language tabs | Switch cURL/Python/JavaScript example | Source-reviewed; not browser-verified |
| Developer guide | Copy example | Copies active code sample when browser clipboard is available | Source-reviewed; not browser-verified |
| Workspace theme | Theme button | Switch theme tokens | Source-reviewed; not browser-verified |
| Workspace connect | API key form | Verify by actual tenant invoice read; key held in memory | Source-reviewed; not browser-verified |
| Invoice explorer | Search, page controls, refresh, detail links | Filter current server page; API pagination and navigation | Source-reviewed; not browser-verified |
| Invoice form | Parties, line items, total, submit | Client estimate plus backend validation; one POST with idempotency key | Source-reviewed; not browser-verified |
| Invoice detail | Persisted status, job and audit history | Query existing invoice/job/events APIs | Source-reviewed; not browser-verified |
| Jobs | Status filter, pagination, detail | Query jobs API | Source-reviewed; not browser-verified |
| Recovery | Retry/reconcile | Backend state/scope checks; UI disables unsupported states | Source-reviewed; not browser-verified |
| Webhooks | Inbox browser | Clearly reports missing list API; no fake events | Capability limitation disclosed |
| Metrics | Refresh and 15s polling | Actual tenant metrics API | Source-reviewed; not browser-verified |
| Metrics | Worker health | Actual heartbeat endpoint; backend requires `admin:ops` | Source-reviewed; not browser-verified |
| Playground | Supported mock scenarios and invalid-signature probe | Actual local API calls; no external provider | Source-reviewed; not browser-verified |
| Playground | Out-of-order webhook injection | Disabled; no safe user-facing event injection API | Capability limitation disclosed |
