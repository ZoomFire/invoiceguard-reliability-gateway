# System design mock — e-invoicing platform

## Prompt

Design a reliable e-invoicing integration platform capable of processing one million invoices per day. This is a hypothetical interview load, not an InvoiceGuard benchmark.

## Candidate instructions

Start by asking clarifying questions. Then state functional and nonfunctional requirements, estimate average and peak load with explicit assumptions, sketch the components/data flow, choose data and queue semantics, and walk through duplicate requests and an ambiguous provider timeout. Explain cost and operational tradeoffs. Do **not** jump straight to Kafka or claim exactly-once external delivery.

The candidate should present their design before opening the [practice notes](../learning/12-system-design.md). This file deliberately does not include an ideal answer in advance.

## Evaluation rubric (10 points)

- 0–2: clarifies semantics, reliability and tenant/security needs.
- 0–2: transparent traffic/storage estimates, including peak and retry assumptions.
- 0–2: coherent API, durable state, queue/worker and provider/webhook flow.
- 0–2: handles idempotency, timeouts, retries, ordering and recovery correctly.
- 0–1: discusses scaling and provider rate limits without overengineering.
- 0–1: explains tradeoffs, observability, operations and failure recovery.

Scores are assigned only after an actual candidate answer.
