# Processing state machine

Invoice processing state is separate from the original invoice business status. The invoice's original `status` remains `received`; `processing_status` describes asynchronous work.

```mermaid
stateDiagram-v2
    [*] --> queued
    queued --> processing: worker claim
    processing --> accepted: provider accepted
    processing --> rejected: provider rejected or validation failed
    processing --> retry_scheduled: known safe retry
    processing --> submission_uncertain: timeout / malformed / ambiguous result
    processing --> provider_pending: provider says pending
    submission_uncertain --> reconciling: reconciliation claim
    reconciling --> accepted: lookup accepted
    reconciling --> rejected: lookup rejected
    reconciling --> provider_pending: lookup pending
    reconciling --> retry_scheduled: definitive not found + safe contract
    retry_scheduled --> processing: due job claim
    submission_uncertain --> manual_review: ambiguity exhausted
    retry_scheduled --> failed: safe attempts exhausted
    failed --> queued: operator permits retry
    manual_review --> reconciling: operator permits reconciliation
```

Every state change that crosses a queue or provider boundary emits an append-only audit event with a correlation ID. The processing job and provider submission are the mutable operational projections. Terminal accepted/rejected and failure/review states remain visible for operators. Recovery endpoints are restricted to local development/test and check the current job state before changing it.
