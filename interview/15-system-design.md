# System design mock — e-invoicing platform

## Prompt

Design a reliable e-invoicing integration platform capable of processing one million invoices per day. This is a hypothetical interview load, not an InvoiceGuard benchmark.

## Candidate instructions

Start by asking clarifying questions. Then state functional and nonfunctional requirements, estimate average and peak load with explicit assumptions, sketch the components/data flow, choose data and queue semantics, and walk through duplicate requests and an ambiguous provider timeout. Explain cost and operational tradeoffs. Do **not** jump straight to Kafka or claim exactly-once external delivery.

The candidate should present their design before opening the [practice notes](../learning/12-system-design.md). This file deliberately does not include an ideal answer in advance.

## Candidate workspace

Write short notes under each heading before asking for feedback. Keep assumptions visible so the interviewer can challenge them.

1. **Clarify:** What counts as accepted, rejected, duplicated, or still processing? What delivery and ordering guarantees are required? What tenant/authentication, data-retention, and provider constraints apply?
2. **Requirements:** List the user-visible API operations and measurable availability/latency/recovery targets. Separate hard requirements from assumptions.
3. **Traffic math:** Show average requests/day ÷ seconds/day, assumed peak-to-average multiplier, retry multiplier, and storage estimate (invoice size × daily volume × retention). State what traffic you are estimating: API calls, new invoices, or provider attempts.
4. **Data model:** Identify durable invoice, idempotency, provider-attempt/current-submission, job/lease, and webhook-receipt state. Mark unique keys and tenant ownership.
5. **Flow:** Trace one create request through durable commit, asynchronous provider call, status query, callback, and terminal state.
6. **Failure walk-through:** Explain same-key concurrent requests, changed payload under a reused key, duplicate business reference, worker crash before network I/O, timeout after possible provider acceptance, and duplicate/out-of-order callback.
7. **Operations and tradeoffs:** Describe queue lag, retry/dead-letter/manual review, rate limits, observability, database backup/restore, scaling bottlenecks, and what you would defer at first.

Do not claim external exactly-once execution: local uniqueness and durable state can make local effects idempotent, but an external provider may accept a request while the response is lost. Explain how your design resolves that uncertainty using the provider's real contract, and what happens when status lookup is unavailable or inconclusive.

### Sizing scratchpad (fill in; do not treat these as given facts)

| Quantity | Your assumption/formula | Result |
|---|---|---|
| Average invoice creates/sec | 1,000,000 ÷ 86,400 | |
| Peak create rate | average × your stated peak multiplier | |
| Provider attempt rate | creates × (1 + your retry/duplicate assumption) | |
| Daily invoice storage | daily invoices × estimated durable bytes/invoice | |
| Retained invoice storage | daily storage × retention days, then state index/replica overhead separately | |

These calculations only establish a rough order of magnitude. They do not determine worker count, database sizing, or a service-level objective without latency distributions, provider limits, connection budgets, and workload measurements.

## Evaluation rubric (10 points)

- 0–2: clarifies semantics, reliability and tenant/security needs.
- 0–2: transparent traffic/storage estimates, including peak and retry assumptions.
- 0–2: coherent API, durable state, queue/worker and provider/webhook flow.
- 0–2: handles idempotency, timeouts, retries, ordering and recovery correctly.
- 0–1: discusses scaling and provider rate limits without overengineering.
- 0–1: explains tradeoffs, observability, operations and failure recovery.

Scores are assigned only after an actual candidate answer.

Feedback should point to a specific missing assumption, invariant, or failure transition. Do not reveal the practice notes until the candidate has written or spoken a complete first design.
