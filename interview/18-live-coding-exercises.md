# Project-specific live-coding exercises

Complete these in a separate branch/worktree or with a scratch file. Do not alter stable code just to practice.

1. Add a tenant-scoped invoice processing-status filter: identify schema/API/repository/tests; preserve pagination and indexes.
2. Add a Pydantic field with bounds and an explicit negative test.
3. Write a safe SQL query joining invoices to items and explain duplicate row effects.
4. Add a same-key/different-payload concurrent test; assert one winner and no second invoice.
5. Add a provider outcome category in the mock contract and test how the worker classifies it.
6. Add a React accessible empty state for an empty invoice list, with a component test.
7. Add a webhook event revision test and explain ordering semantics.
8. Debug a failing test using output and a minimal reproduction; do not weaken assertions to get green.

For each exercise, describe the requirement first. I will give hints, review your attempt and then show a reference implementation if needed.
