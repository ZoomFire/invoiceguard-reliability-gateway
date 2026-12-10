# Final revision cheatsheet

- **Business risk:** timeout does not mean provider rejected; state can be uncertain.
- **Create contract:** authenticated `POST /api/v1/invoices` + `Idempotency-Key` → Pydantic validation → fingerprint → atomic PostgreSQL write → 201 `queued`.
- **Duplicate protection:** unique scoped key + fingerprint + tenant/reference unique constraint; same body replays, changed body conflicts.
- **Worker:** PostgreSQL `SKIP LOCKED` + lease + fencing; outbound call outside DB transaction.
- **Recovery:** classify known safe retry vs ambiguous outcome; reconcile before repeating uncertain provider submission.
- **Webhook:** verify raw bytes/signature/timestamp, map provider account to tenant, persist/dedupe, then process order-aware event.
- **Money:** Python `Decimal`, PostgreSQL `NUMERIC`, explicit two-decimal rounding; no tax-law certification.
- **Security:** API-key digest/scopes, tenant filtering, rate limits are process-local; no sessions/OAuth/RLS.
- **Evidence:** 67 backend tests, 7 frontend tests, 80% Python statement coverage on isolated local suite; bounded synthetic benchmark, not production capacity.
- **Honesty:** provider is mock; Docker/cloud configs are not executed. Public repo: `https://github.com/ZoomFire/invoiceguard-reliability-gateway`. GitHub Actions run `48509978216` passed both jobs on `5639d47`, including 67 backend tests and 81% CI coverage. No deployment URL.
- **System design:** ask requirements, state assumptions, estimate average/peak, explain invariants/failure paths and tradeoffs before naming technology.
- **AI ownership:** disclose AI assistance; demonstrate ownership through verified explanations, debugging and modifications rather than claiming unaided authorship.
