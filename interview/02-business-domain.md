# Lesson 2 — Business domain: reliable e-invoicing integration

This is the next written lesson in sequence. It does not change the learner tracker: Lesson 1 is still Introduced until its active-recall answer is demonstrated.

## 1. Concept: ye kya hai?

**Hinglish:** Invoice ek business record hai jo batata hai kisne kisko kya goods ya service di, kis price par, aur kitna payable hai. ERP (Enterprise Resource Planning system) ya accounting software aam taur par company ke orders, customers aur ledger ka source hota hai. E-invoicing ka matlab invoice data ko structured electronic format mein exchange ya provider/authority ko submit karna hai. Exact format aur legal rules country aur provider ke hisaab se badalte hain.

Provider external service hoti hai jo invoice validate, transmit ya uska status report karti hai. Integration platform internal ERP model ko provider ke API contract se connect karke delivery, errors aur status ko manage karta hai.

## 2. Ye problem kyun exist karti hai?

**Hinglish:** ERP aur provider ke data models, uptime, authentication aur response rules alag ho sakte hain. Network timeout mein client ko jawab nahi mila; isse ye prove nahi hota ki provider ne invoice accept nahi ki. Provider shayad write commit kar chuka ho. Blind retry duplicate financial submission bana sakti hai; retry na karna valid invoice ko atka sakta hai.

## 3. Real-world problem kya solve hota hai?

Integration ko do facts alag dikhane chahiye: “hamne request durably receive ki” aur “provider ne invoice accept ki.” InvoiceGuard pehle PostgreSQL mein local invoice aur processing job persist karke `queued` return karta hai. Worker baad mein provider se baat karta hai. Ambiguous result par status lookup hota hai; sirf contractually definitive absence ke baad mock adapter safe resubmit allow karta hai.

**Boundary:** `queued` ka matlab provider acceptance nahi. Portfolio mock ka behavior real tax filing, legal compliance, ya provider guarantee nahi hai.

## 4. Simple analogy

**Hinglish:** Courier counter parcel register karke receipt de deta hai. Receipt ka matlab parcel deliver ho gaya nahi; iska matlab courier ke system mein booking darj hai. Tracking service baad mein delivery dikhati hai. Agar tracking page timeout ho, parcel ko bina record check kiye dobara dispatch karna duplicate bhej sakta hai. InvoiceGuard ka API receipt hai; PostgreSQL job aur worker/tracking step hain.

## 5. Andar kaise kaam karta hai?

1. `POST /api/v1/invoices` route (`app/api/v1.py::create_invoice`) typed request, headers aur dependencies leta hai. FastAPI/Pydantic schema validation route body ko service tak jaane se pehle check karti hai.
2. `InvoiceService.create_idempotent` (`app/services/invoices.py`) request aur key ko coordinate karta hai; `invoice_request_fingerprint` (`app/services/idempotency.py`) canonical payload ka SHA-256 fingerprint banata hai.
3. Repository `create_idempotent` (`app/repositories/invoices.py`) tenant + operation + key par PostgreSQL unique constraint se competing claim serialize karta hai. Ek transaction idempotency record, invoice/lines, provider submission, durable job aur audit data write karti hai. Same key/same fingerprint stored response replay karta hai; same key/different fingerprint conflict hota hai.
4. `InvoiceWorker.run_once` (`app/worker.py`) job claim karta hai aur `EInvoiceProvider.submit_invoice` (`app/providers/contracts.py`) call karta hai. Network I/O database transaction ke bahar hota hai.
5. Known accepted/rejected result complete hota hai. Timeout ya malformed/ambiguous response `reconcile_submission` schedule karta hai. `get_status` se accepted mile to complete; pending/inconclusive ho to lookup baad mein repeat; definitive `not_found` ho to mock provider ke documented contract ke tahat safe submission retry hoti hai.

**Relevant database operations:** invoice creation path `INSERT ... ON CONFLICT DO NOTHING ... RETURNING` se idempotency claim leta hai, conflict par scoped record `SELECT` karta hai, aur transaction ke andar related records persist karta hai. Worker repository atomic claim/lease operations se jobs select/update karta hai. Ye flow `tests/test_provider_integration.py::test_invoice_and_job_are_atomic_and_replay_does_not_add_work` aur timeout tests mein exercised hai.

## 6. InvoiceGuard mein iska istemal

Teen perspectives:

- **Business stakeholder:** ERP request ka durable acknowledgement milta hai aur operations uncertain/failed state dekh sakte hain.
- **Product Manager:** UI/API ek synchronous provider call ke bajay validate → queue → process → status workflow dikhati hai.
- **Backend engineer:** scoped auth, schema validation, fingerprinted idempotency, atomic PostgreSQL persistence aur leased worker outcome classify karte hain.

Target users portfolio personas hain, observed customers nahi:

- ERP integration developers: stable API, idempotent retry aur correlation.
- Finance operations: failed, queued ya manual-review records ki visibility.
- Platform reliability engineers: job state, worker heartbeat aur queue diagnostics.

## 7. Kaunse files/functions responsible hain?

| Responsibility | Source/function | Input → output |
|---|---|---|
| HTTP contract/auth/validation | `app/api/v1.py::create_invoice` | HTTP body + headers → HTTP response |
| Use-case coordination | `app/services/invoices.py::InvoiceService.create_idempotent` | validated invoice + idempotency metadata → record/replay or domain error |
| Stable request identity | `app/services/idempotency.py::invoice_request_fingerprint` | canonical payload → SHA-256 digest |
| Atomic local persistence | repository `create_idempotent` in `app/repositories/invoices.py` | payload + key + fingerprint + tenant → persisted invoice/job result |
| External provider boundary | `app/providers/contracts.py::EInvoiceProvider` | submission/reference → normalized result or classified provider error |
| Durable delivery/recovery | `app/worker.py::InvoiceWorker.run_once`, `_handle_status_result` | claimed job → complete, retry, reconcile or later manual review |
| Repeatable local provider | `app/providers/mock_marmin.py::MockMarminProvider` | HTTP request → normalized mock outcome |

`create_invoice` caller route ka HTTP client hai; service route se call hoti hai; repository service se; worker CLI alag process se `run_once`/loop chalata hai; adapter worker ke through invoke hota hai. Request path ke exceptions auth/validation/domain errors ke roop mein API handlers se translate hote hain. Provider boundary `ProviderTimeout`, `ProviderUnavailable`, `ProviderProtocolError` aur classified `ProviderError` raise kar sakti hai; worker inhe retryable vs ambiguous policy mein badalta hai.

## 8. Iske bina kya hota?

**Hinglish:** Synchronous provider call ERP request ko provider latency/outage se baandh deti. Blind retry duplicate external invoice bana sakti. Durable job na ho to API response ke baad process crash se work kho sakta. Status/audit na ho to finance team ko ye samajhna mushkil hota ki invoice pending hai, rejected hai ya outcome uncertain.

## 9. Alternatives kya the?

- Request thread mein provider ko synchronously call karna.
- Timeout ke baad har error ko blindly POST retry karna.
- Broker jaise Redis Streams/RabbitMQ/Kafka use karna.
- Provider-side idempotency key only par rely karna.
- Human-only manual recovery.

Ye options context ke hisaab se valid ho sakte hain. Broker higher throughput/fan-out de sakta hai par extra infrastructure/operations mangta hai. Synchronous flow simpler hai, lekin latency aur outage coupling badhata hai.

## 10. Ye approach kyun chuna?

**Hinglish:** Is portfolio ke liye PostgreSQL already source of truth hai, isliye same DB transaction invoice aur durable job ko atomic bana sakti hai; alag broker ki zaroorat nahi. Worker/provider boundaries retry aur mock failure scenarios ko independently exercise karne deti hain. Ye universally best architecture nahi: measured scale, operational capacity aur provider contract se choice badlegi.

## 11. Limitations/tradeoffs kya hain?

- Real Marmin adapter, credentials, sandbox contract test aur hosted callback verified nahi.
- Definitive `not_found` tabhi safe hai jab actual provider lookup strongly consistent aur external reference unique ho. Mock ka local SQLite contract ye guarantee karta hai; real provider ke liye assume nahi karna.
- Local idempotency apne PostgreSQL writes protect karta hai; external side effect ke exactly-once hone ki guarantee nahi.
- One synchronous worker process per process design, local load snapshot, no cloud deployment, no sustained soak/chaos evidence.
- Invoice total demo arithmetic hai; jurisdictional tax/compliance certification nahi.
- Operational personas hypothesized hain; customer research evidence nahi.

## 12. Interviewer kya pooch sakta hai?

1. `queued` aur `accepted` ka business difference kya hai?
2. Read timeout se acceptance ka pata kyun nahi chalta?
3. Same idempotency key ke saath body badal dein to kya hona chahiye?
4. Invoice aur job ko ek transaction mein kyun persist kiya?
5. `not_found` par retry safe hone ke liye provider se kya guarantee chahiye?
6. PostgreSQL queue ke badle message broker kab introduce karoge?
7. InvoiceGuard tax-compliant hai ya production-ready? Evidence ke saath jawab do.

**Professional English answer:** “InvoiceGuard separates durable local acceptance from external provider processing. It stores the invoice and job atomically in PostgreSQL, then a worker submits it. If the outcome is ambiguous, it looks up the provider state before resubmitting. The provider is a local mock, so I do not claim real Marmin compatibility, tax compliance, or production deployment.”

## Active recall — Lesson 2

ERP receives `queued`, then the provider request times out. In one or two sentences, explain what the integration knows, what remains unknown, and why it must check provider status before retrying. Use your own words; the learner tracker changes only after your answer demonstrates the idea.
