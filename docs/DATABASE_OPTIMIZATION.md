# Database performance and integrity review

## Measured paths

The invoice page query filters by tenant and sorts newest-first with a stable ID tie-breaker. Existing composite index `ix_invoices_tenant_created` matches tenant + created timestamp + ID. Existing historical 10,000-row query-plan observation in `docs/TEST_REPORT.md` saw a sequential scan/top-N sort before a matching index and an index scan after; one-run timings (5.632 ms and 0.085 ms) are not a reproducible speedup claim.

Current Phase 8 API benchmark exercised authenticated invoice listing against the isolated PostgreSQL test DB: 30 requests, mean 13.11 ms, p50 10.91 ms, p95 14.38 ms, p99 75.12 ms. It did not create a large dataset, isolate SQL execution, or run `EXPLAIN ANALYZE`; HTTP/auth/middleware/client overhead is included.

Job claiming and pending-work queries use existing status/schedule indexes and `FOR UPDATE SKIP LOCKED`; webhook events have a partial eligible-event index; audit and tenant/time indexes are present in migration/model definitions. No Phase 8 schema index change was justified by a comparable measured bottleneck, so no migration was added.

## How to inspect safely

Use the dedicated test DB and a bounded read query. `EXPLAIN ANALYZE` executes the SELECT, so keep it read-only; do not run it over mutating SQL.

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT id, reference_number, created_at
FROM invoices
WHERE tenant_id = '00000000-0000-0000-0000-000000000001'
ORDER BY created_at DESC, id
LIMIT 20;
```

Compare actual rows, estimated rows, scan type, sort, buffer hits/reads, and execution time. A sequential scan can be correct for small/selective data; indexes add write and storage costs. Confirm statistics and workload before proposing a migration.

## No optimization claims

PostgreSQL model columns retain NUMERIC precision, unique constraints, tenant predicates and foreign-key integrity. No N+1 issue, connection-pool saturation, lock hot spot, or production-scale query bottleneck was measured in Phase 8. No indiscriminate index was added.
