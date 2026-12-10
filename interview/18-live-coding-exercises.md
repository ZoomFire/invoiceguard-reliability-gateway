# Project-specific live-coding exercises

These are interview practice tasks, not approved product requirements. Use a scratch branch/worktree and synthetic data. Before coding, restate expected behavior and ask about ambiguous states. For database-backed exercises use only `invoiceguard_test`; its fixtures truncate test tables. Never point them at development or production.

For each exercise, work in this order: clarify expected behavior → name the invariant → inspect the existing path → implement the smallest change → add a focused positive and negative test → run the narrow test → explain tradeoffs and remaining gaps. Do not weaken an assertion just to get a green result.

## Exercise 1 — Filter invoice list by processing status

**Starting points:** `app/api/v1.py::list_invoices`, `app/services/invoices.py`, `app/repositories/invoices.py`, `app/schemas/invoice.py`, `app/db/models.py`, `tests/test_api.py`, `web/src/api.ts`.

Add an optional `processing_status` filter to the invoice list. Before editing, distinguish invoice processing states (such as `queued`, `submission_uncertain`, `accepted`) from processing-job states (`pending`, `retry_scheduled`, `dead_lettered`). Decide how an unknown status should be rejected and how total/page metadata should be calculated after filtering.

**Acceptance checks:**

- No filter preserves current list behavior and ordering.
- A valid status returns only rows for the authenticated tenant and the expected status.
- Invalid status returns the API's standard validation response.
- Pagination and total count describe the filtered result set.
- Tests include a second tenant or otherwise prove tenant isolation is preserved.
- The implementation does not silently expose job state as invoice state.

Do not add an index before checking existing indexes and explaining the expected query shape and write/storage tradeoff.

## Exercise 2 — Add a bounded request field

Add a fictional `purchase_order_note` field to a scratch schema variant. Define its type, maximum length, whitespace policy, optionality, persistence or non-persistence, and API response behavior before coding. Add valid-boundary, over-boundary, empty/whitespace, and omitted-field tests. Explain why validation must be enforced server-side even when the React form also validates.

Keep this as an exercise: a new invoice field may require coordinated request/response schema, ORM model, migration, repository mapping, frontend type, and compatibility changes. Do not claim a schema-only edit is complete.

## Exercise 3 — Explain join cardinality with read-only SQL

Using the actual `invoices` and `invoice_items` schema in `app/db/models.py`, write a parameterized, read-only query for one tenant's invoice headers and item details. Explain why an invoice with three items appears in three joined rows and why `COUNT(*)` after the join is not necessarily the number of invoices. Show how you would count distinct invoice IDs or aggregate items without changing stored data.

Do not run a write statement. Use `EXPLAIN` only if the database target is the isolated test DB or a disposable local fixture; explain that a plan is not a latency benchmark.

## Exercise 4 — Concurrent idempotency conflict

Extend the pattern in `tests/test_idempotency.py` to synchronize concurrent requests that reuse one key with different canonical invoice payloads. State expected HTTP results and database invariants before writing the test.

**Acceptance checks:** one payload wins; the other receives the documented conflict; exactly one invoice, item set, completed key claim, provider submission, and queued job remain; replaying the winning payload returns the same invoice. Test against PostgreSQL because a mock or SQLite substitute does not establish PostgreSQL's unique-conflict behavior.

## Exercise 5 — Add a provider outcome category

Use `app/providers/contracts.py`, `app/worker.py`, the mock provider and `tests/test_provider_integration.py`. Introduce a hypothetical outcome only after defining whether it is terminal, retryable, or ambiguous. Update parsing, persistence/state transitions, audit behavior, API representation, and tests as needed.

Your explanation must cover the crash window after external I/O. A new status string alone is not a safe provider integration. Do not classify an uncertain result as safe to resubmit unless the provider contract makes that conclusion definitive.

## Exercise 6 — Accessible empty invoice state

In `web/src/pages/WorkspacePages.tsx`, find the invoice-list empty result. Add a useful empty message and next action that distinguishes “no invoices exist” from a filtered search with no matches if both states can occur. Add a component test for the state and verify semantic heading/button/link behavior with accessible queries.

Do not put credentials in browser storage or bypass API authorization to make the empty state display data.

## Exercise 7 — Webhook revision ordering

Study `app/repositories/webhooks.py` and `tests/test_security_webhooks.py`. Add a focused test where a newer provider revision is applied before an older one. Assert the older event is durably handled without reverting the newer invoice state, and assert the expected audit outcome. Also test a duplicate event ID and distinguish duplicate delivery from a distinct stale event.

The test should verify persisted state, not only the HTTP acknowledgement. Do not assume revision numbers are comparable across different provider accounts or invoices.

## Exercise 8 — Debug one failing test safely

Choose a failing test or use this supplied incident: two outage tests pass locally but fail in CI because the test tries to make a port unavailable while CI's PostgreSQL service listens elsewhere. First identify the test's environment assumptions, then form a minimal reproduction and propose an isolated-port strategy. Explain why changing application readiness behavior or weakening the expected status would be the wrong first move.

For every exercise, describe the requirement first. I can give hints, review your attempt, and then provide a reference implementation. Reference solutions should follow the learner's attempt, not precede it.
