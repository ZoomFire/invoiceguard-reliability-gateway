# Webhook architecture

```mermaid
sequenceDiagram
  participant M as Mock provider
  participant R as FastAPI receiver
  participant DB as PostgreSQL inbox
  participant W as Existing worker
  M->>R: POST raw bytes + timestamp/event ID/HMAC
  R->>R: size, clock-skew, HMAC, schema checks
  R->>DB: integration lookup + unique inbox insert (one transaction)
  DB-->>R: committed / duplicate
  R-->>M: 202 accepted / 200 duplicate
  W->>DB: claim pending event with FOR UPDATE SKIP LOCKED
  W->>DB: lock tenant invoice, enforce revision/terminal guard
  W->>DB: apply state + submission + audit + inbox completion
```

Invoice jobs remain in `processing_jobs`. Webhook events use the durable inbox table itself as the consumer worklist, rather than inventing a second generic job schema for short database-only state updates. `InvoiceWorker.run_once()` alternates a webhook opportunity with invoice jobs to avoid starving inbox events during a busy invoice queue. Inbox processing does no remote network I/O while holding a DB transaction.

`process_one` atomically locks one eligible inbox event with `SKIP LOCKED`, resolves the invoice through provider submission external reference and tenant, then locks the invoice. Unknown references retry with bounded exponential spacing and eventually become failed for investigation. Successful updates, audit, event completion and provider-submission status share a transaction. A mock revision lower/equal to the last applied revision is audited and ignored. Conflicting terminal outcomes are preserved as failed inbox records and audited.

Limitations: the mock uses explicit revisions that are not claimed to exist in Marmin. Marmin documents latest-state webhook semantics and its own payload/signature; a real adapter must fetch/normalize supported current state safely and handle that provider's contract. Inbox retention/cleanup and a public operator UI are deferred.
