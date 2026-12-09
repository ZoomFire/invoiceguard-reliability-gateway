# Learning progress

| Phase | Implementation | Understanding demonstrated |
|---|---|---|
| 0 — Foundations | Foundation complete: Git repository initialized, Python virtual environment created, dependency metadata and safe environment template added, roadmap and networking note written. | Introduced; checkpoint not yet answered. |
| 1 — Backend and REST API | Implemented and verified before PostgreSQL persistence: versioned API, schema validation, errors/logging, and 14 tests passed. | Concepts and answers documented. Phase 0 checkpoint and Phase 1 quiz remain unanswered; no mastery claimed. |
| 2 — PostgreSQL and database engineering | Implemented and verified: local PostgreSQL 18.7; tenant/invoice/item schema; two Alembic revisions; transactional repository; dev/test role separation; 19 PostgreSQL tests; restart, rollback, outage, query, isolation, concurrency and query-plan demonstrations. | Lessons and 25 database interview answers documented. Phase 2 quiz pending; no mastery claimed. |
| 3 — Idempotency and concurrency | Implemented and verified: required scoped Idempotency-Key, canonical SHA-256 request fingerprint, PostgreSQL idempotency table, atomic invoice/item/replay transaction, business-reference protection, tenant-scoped reads, 32 PostgreSQL tests, unsafe-race lab, 10/50/100 concurrency measurements, actual server restart replay, and two-process shared-database test. | Phase 2 quiz remains unanswered; Phase 3 checkpoint pending. No understanding/mastery claimed. |

Progress is not mastery. Understanding remains unverified until the learner explains concepts in the checkpoint.
