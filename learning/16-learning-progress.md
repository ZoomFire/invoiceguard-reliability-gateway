# Learning progress

| Phase | Implementation | Understanding demonstrated |
|---|---|---|
| 0 — Foundations | Foundation complete: Git repository initialized, Python virtual environment created, dependency metadata and safe environment template added, roadmap and networking note written. | Introduced; checkpoint not yet answered. |
| 1 — Backend and REST API | Implemented and verified before PostgreSQL persistence: versioned API, schema validation, errors/logging, and 14 tests passed. | Concepts and answers documented. Phase 0 checkpoint and Phase 1 quiz remain unanswered; no mastery claimed. |
| 2 — PostgreSQL and database engineering | Implemented and verified: local PostgreSQL 18.7; tenant/invoice/item schema; two Alembic revisions; transactional repository; dev/test role separation; 19 PostgreSQL tests; restart, rollback, outage, query, isolation, concurrency and query-plan demonstrations. | Lessons and 25 database interview answers documented. Phase 2 quiz pending; no mastery claimed. |
| 3 — Idempotency and concurrency | Implemented and verified: required scoped Idempotency-Key, canonical SHA-256 request fingerprint, PostgreSQL idempotency table, atomic invoice/item/replay transaction, business-reference protection, tenant-scoped reads, 32 PostgreSQL tests, unsafe-race lab, 10/50/100 concurrency measurements, actual server restart replay, and two-process shared-database test. | Phase 2 quiz remains unanswered; Phase 3 checkpoint pending. No understanding/mastery claimed. |
| 4 — Provider integration and HTTP | Implemented and verified: official Marmin contract research, provider Protocol/HTTPX adapter, independent loopback mock service with separate SQLite persistence, PostgreSQL submission records, explicit submit/status routes, safe timeout uncertainty and status lookup, deterministic provider scenarios, 45 passing tests, and live success/after-accept-timeout demos. Live Marmin calls remain disabled because credentials and compliant request fields are unavailable. | Phase 0–3 checkpoints/quizzes remain unanswered; Phase 4 quiz pending. No understanding/mastery claimed. |
| 5 — Distributed systems and background workers | Implemented and verified: atomic invoice/job/idempotency/audit transaction, PostgreSQL `SKIP LOCKED` queue, leases/fencing, worker process, bounded retry scheduling with jitter and `Retry-After`, ambiguity reconciliation, dead-letter/manual-review states, operations APIs/heartbeats/metrics, and migration 06. | Phase 0–4 checkpoints remain unanswered; Phase 5 checkpoint pending. No understanding/mastery claimed. |
| 6 — Webhooks, authentication and API security | Implemented and verified: hashed API keys/scopes/expiry/revocation; tenant-filtered invoice/job/submission/audit/metrics routes; signed durable webhook inbox with deduplication, unresolved-reference retries and revision/terminal guards; migration 07; loopback mock sender with HTTP retries. Full suite: 59 passed; Pyright clean. | Phase 0–5 knowledge checkpoints remain unanswered. Phase 6 seven-question checkpoint pending. No understanding/mastery claimed. |
| 7 — Frontend and product experience | React/TypeScript public product site and protected workspace source implemented; typed API client, in-memory key, real-data routes, synthetic mock playground, responsive styles, accessibility affordances, theme tokens, and docs. TypeScript source check passes. Vite production/dev execution is blocked by Windows Application Control denying Rollup's native module; browser render not verified. | Learning notes added; no learner checkpoint answered and no mastery claimed. |

Progress is not mastery. Understanding remains unverified until the learner explains concepts in the checkpoint.

## Phase 5 verification

- Migration `20261209_06` was applied to development and test databases.
- Final full suite after queue/worker integration: **47 passed**. Dedicated provider/worker integration suite: **15 passed**.
- `npx --yes pyright`: **0 errors, 0 warnings** after the final typing fixes.
- A measured 10-job local comparison recorded one-process and two-process throughput, latency, and mock record counts in `docs/TEST_REPORT.md`; the tiny sample did not show a two-worker speedup.
- Cross-process local demo and phase-specific live observations are recorded after execution in `docs/TEST_REPORT.md`.
