# SQL practice — InvoiceGuard schema

Use the current table/column names in [models.py](../app/db/models.py). Attempt each query before looking up solutions. I will provide solutions after your attempts, per the learning plan.

1. Count invoices by `processing_status` for one tenant.
2. Find invoices in `rejected` state, newest first.
3. Return the 10 newest invoices with their tenant names.
4. Return each invoice and its line items ordered by position.
5. Count line items per invoice, including invoices with zero items.
6. Compute average `attempt_count` grouped by job status.
7. Find jobs in `manual_review` with invoice reference and last error category.
8. Find pending or retry-scheduled jobs due now.
9. Count provider submissions by provider and status.
10. Find a tenant/reference duplicate (should return at most one due to the unique constraint).
11. Find idempotency records completed in the last day.
12. Count webhook events by processing status and tenant.
13. Find webhook events whose `event_revision` is lower than the latest revision for the same external reference.
14. Find invoices with more than one audit event.
15. Find workers whose heartbeat is older than a supplied interval.
16. Return each tenant's invoice volume, highest first.
17. Find invoices with a provider submission but no associated processing job.
18. Find active API keys expiring in the next seven days.
19. Calculate average time from invoice creation to provider submission update where timestamps exist.
20. Show the query plan for the tenant/newest invoice page and explain which predicate/order could use a composite index.

Do not run destructive SQL. Use a transaction and synthetic data for any insert/update practice. Never query credentials or secret digests for presentation.
