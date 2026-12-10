# SQL practice — InvoiceGuard PostgreSQL schema

These prompts use the current PostgreSQL table/column names in [`app/db/models.py`](../app/db/models.py). Write your own queries first; I will review your attempt and then show a solution with reasoning. This file intentionally does not pre-fill the answers.

## Table and column quick reference

| Table | Useful columns for these exercises |
|---|---|
| `tenants` | `id`, `name`, `status`, `created_at` |
| `api_keys` | `id`, `tenant_id`, `key_prefix`, `key_digest`, `scopes`, `status`, `expires_at`, `created_at`, `revoked_at` |
| `invoices` | `id`, `tenant_id`, `reference_number`, `currency`, `subtotal`, `tax_amount`, `total_amount`, `status`, `processing_status`, `created_at`, `updated_at` |
| `invoice_items` | `id`, `invoice_id`, `position`, `description`, `quantity`, `unit_price`, `tax_amount`, `line_total` |
| `idempotency_records` | `id`, `tenant_id`, `operation`, `idempotency_key`, `request_fingerprint`, `state`, `invoice_id`, `response_status`, `created_at`, `completed_at` |
| `provider_submissions` | `id`, `invoice_id`, `provider`, `external_reference`, `provider_invoice_id`, `status`, `created_at`, `updated_at` |
| `processing_jobs` | `id`, `tenant_id`, `invoice_id`, `provider_submission_id`, `job_type`, `status`, `attempt_count`, `scheduled_at`, `lease_expires_at`, `last_error_category`, `completed_at`, `created_at`, `updated_at` |
| `audit_events` | `id`, `tenant_id`, `invoice_id`, `job_id`, `event_type`, `from_state`, `to_state`, `occurred_at` |
| `webhook_events` | `id`, `tenant_id`, `provider`, `provider_account_id`, `provider_event_id`, `external_reference`, `event_revision`, `provider_status`, `status`, `attempt_count`, `next_attempt_at`, `received_at`, `processed_at` |
| `worker_heartbeats` | `worker_id`, `status`, `active_job_id`, `started_at`, `last_seen_at` |

**Security note:** `api_keys.key_digest` is secret-adjacent authentication material. Never select or print it in practice output. Use synthetic tenant IDs and references if you create fixtures.

## Prompts

1. Count invoices by `processing_status` for one tenant.
2. Find invoices whose `processing_status` is `rejected`, newest first. (The separate `status` column is constrained to `received`.)
3. Return the 10 newest invoices with their tenant names.
4. Return each invoice and its line items ordered by invoice and item `position`.
5. Count line items per invoice, including invoices with zero items.
6. Compute average `attempt_count` grouped by processing-job `status`.
7. Find jobs in `manual_review` with invoice reference and last error category.
8. Find `pending` or `retry_scheduled` processing jobs due now (`scheduled_at <= now()`).
9. Count provider submissions by `provider` and submission `status`.
10. Query the count for each tenant/reference pair that appears more than once. This should return zero rows because `(tenant_id, reference_number)` is unique.
11. Find completed idempotency records completed during the last day. Return only safe metadata; do not expose keys or fingerprints.
12. Count webhook events by `status` and tenant.
13. For each tenant/provider/provider-account/external-reference stream, find webhook events older than its greatest `event_revision`. Explain why comparing revisions across tenants/accounts would be wrong.
14. Find invoices with more than one audit event.
15. Find worker heartbeats older than a supplied interval, showing worker ID, status and last-seen time.
16. Return each tenant's invoice volume, highest first.
17. Find invoices that have a provider submission but no processing job referencing that submission.
18. Find active API keys expiring in the next seven days. Return key ID/prefix and expiry only—never `key_digest`.
19. For each invoice with a completed job, calculate elapsed time from invoice creation to the latest completed job's `completed_at`. State why this includes queue wait and is not provider-call latency.
20. Use read-only `EXPLAIN` for the tenant/newest-invoice page query. Identify the filter/order columns and the existing composite index that may be relevant; do not claim a speedup without measured representative data.

## How to work through them

Start with prompts 1–5 (filter/group/join), then 6–10 (aggregates/constraints), then 11–15 (timestamps/windowing/security boundaries), and finish with 16–20. For each query, state the intended result, join keys, tenant scope, and handling of missing related rows before typing SQL.

Use PostgreSQL syntax (`now()`, interval literals, window functions). For a read-only `SELECT`, prefer a local isolated `invoiceguard_test` connection. Verify the database target without displaying its password before running anything. These prompts do not require inserts or updates; do not run destructive SQL. `EXPLAIN` plans a query but does not execute the `SELECT`; `EXPLAIN ANALYZE` executes it, so only use that on an explicitly safe read-only query and synthetic/isolated data.

## Practice format

Send one prompt number and your SQL attempt. I will check correctness, tenant safety, duplicate rows, `NULL` behavior, timestamp interpretation, and whether the query matches the requested semantics before revealing a reference solution. The learner tracker changes only after you demonstrate the skill.
