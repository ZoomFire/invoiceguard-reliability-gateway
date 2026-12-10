# InvoiceGuard — project overview and Lesson 1

## The product in three sentences

InvoiceGuard is an independent portfolio application that accepts invoice data, validates and persists it in PostgreSQL, and coordinates mock e-invoicing provider submission through a durable background job. It protects clients from duplicate create requests with database-backed idempotency, and handles uncertain provider outcomes through status reconciliation. Its React website exposes product information and a key-gated local operations workspace.

This project is **not** an official Marmin system, does not claim to document a Marmin defect, and has no real Marmin adapter. Its provider behavior is simulated locally.

## Three audience explanations

- **Business stakeholder:** “If an accounting system times out while sending an invoice, the business needs to know whether it was accepted and avoid sending it twice. InvoiceGuard records the request, tracks processing, and exposes recovery state.”
- **Product manager:** “The product turns a fragile one-shot integration into an observable workflow: validate, acknowledge, process asynchronously, then show accepted, rejected, retrying, or uncertain outcomes.”
- **Backend engineer:** “FastAPI authenticates a scoped machine key, validates an invoice, and commits the idempotency claim, invoice, provider submission, job, and audit event atomically in PostgreSQL. A worker then calls a mock provider outside the DB transaction and reconciles ambiguous responses.”

## Lesson 1 — what problem does the app solve?

An e-invoicing integration sits between a company's ERP/accounting software and a service that validates or transmits invoices. The tricky case is a network timeout: the provider may have accepted the invoice even though the sender never received the response. Retrying blindly can create a duplicate; refusing to retry can leave a valid invoice stuck.

InvoiceGuard separates **request acceptance** from **provider processing**. The API can return `queued` after a durable PostgreSQL transaction; a worker performs provider I/O later. If the response is ambiguous, the worker schedules a lookup/reconciliation step before deciding whether another submission is safe. `app/repositories/invoices.py` implements the transaction; `app/repositories/jobs.py` claims durable work; `app/worker.py` classifies outcomes.

Analogy: a courier counter gives you a receipt once the parcel is registered, while a tracking system updates delivery later. If the tracking page stalls, the courier checks the package registry before dispatching another parcel.

## What is real and what is not

- Verified locally: REST API, PostgreSQL persistence, idempotent request replay, a PostgreSQL-backed worker queue, mock provider HTTP, retry/reconciliation paths, API-key scopes, mock signed webhooks, React build and tests.
- Verified: GitHub Actions CI has passed the configured backend and frontend jobs. Prepared but not execution-verified: Dockerfile image build and Compose runtime. The Render Blueprint has not been provisioned; no cloud deployment or public URL exists.
- Not implemented/verified: real Marmin provider calls, cloud deployment, public URL, production operations, or a claim of one-million-invoice capacity. See the [capability matrix](../docs/PROJECT_CAPABILITY_MATRIX.md).

## First request sketch

`POST /api/v1/invoices` with `X-API-Key` and `Idempotency-Key` is authenticated and validated. PostgreSQL commits the invoice and one processing job together; the worker later submits to the independent mock. In the integration test `test_invoice_and_job_are_atomic_and_replay_does_not_add_work`, the first create is `queued`, a replay creates no second job, and one worker run produces one mock provider record.

## Interview version (English)

“I built InvoiceGuard as an independent portfolio project to explore failure-safe financial integrations. It accepts invoices through a typed REST API, uses PostgreSQL transactions and idempotency to prevent duplicate local records, and processes provider submissions asynchronously. When a provider timeout leaves acceptance uncertain, a worker reconciles status instead of blindly repeating the external side effect. The provider is a local mock; I have not deployed it or integrated Marmin.”

Hinglish cue: pehle problem, phir atomic DB transaction, phir async worker, phir timeout par lookup. Mock provider aur deployment limitation khud clearly bolna.

## Active recall — question 1 of 5 (pending)

**Imagine ERP ko `queued` response mila aur provider request timeout ho gayi. Duplicate invoice se bachne ke liye InvoiceGuard kaunsa next step leta hai, aur kyun?**

Hint from `app/worker.py::_handle_status_result`: `accepted` completes; `pending` schedules another reconciliation lookup; only a provider-contractually definitive `not_found` schedules a safe retry. An inconclusive lookup stays in reconciliation. Explain why this avoids duplicate external submissions. Then answer the question in your own words; the learner tracker remains **Introduced** until you do, and I’ll review it before asking question 2.
