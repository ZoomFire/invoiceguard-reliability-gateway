# InvoiceGuard learning roadmap

## Goal
Build a reliable e-invoicing gateway while learning the underlying engineering concepts. Implementation progress and demonstrated understanding are tracked separately in [16-learning-progress.md](16-learning-progress.md).

Current work: Phases 0–9 have implementation artifacts; Phase 0–8 have local verification evidence with the limitations in `docs/PROJECT_CAPABILITY_MATRIX.md`. Phase 9 container/cloud execution is blocked. Phase 10 is now an interactive mastery curriculum; earlier checkpoints are still unanswered and no mastery is inferred from implementation.

## Phases

0. Environment, Internet/networking foundations, HTTP, client-server architecture, Git and repository hygiene.
1. FastAPI, REST, validation, request lifecycle and OpenAPI.
2. PostgreSQL, relational modeling, transactions, SQLAlchemy and migrations.
3. Idempotency, payload hashing, constraints and concurrency.
4. HTTPX, provider contracts, adapters and safe mock integration.
5. Durable jobs, workers, leases, retry policy, reconciliation and state machines.
6. API keys, tenant authorization, signed webhooks and audit logging.
7. React/TypeScript operations dashboard.
8. Pytest, integration/concurrency tests and Locust load scripts.
9. Docker, CI and deployment, subject to available environment and explicit external setup.
10. Repository audit, system design, code walkthrough, technical interview preparation and demonstrated knowledge tracking. See `interview/README.md`.

## Learning protocol
Each phase introduces a real-life analogy, a simple definition, an internal flow, project use, tradeoffs, an implementation walkthrough, observed output, interview practice, and a knowledge checkpoint. Commands `EXPLAIN AGAIN`, `SHOW FLOW`, `SHOW CODE`, `DEBUG MODE`, `QUIZ ME`, `INTERVIEW MODE`, `NEXT PHASE`, `CONTINUE BUILD`, `REVISE ALL`, and `PROJECT STATUS` are supported.

## Phase 10 plan — interview on 2026-12-17

The original plan had eight preparation days from Dec 9 through Dec 16, 2026. As of Dec 10, Dec 9 is past; use the remaining seven days (Dec 10–16) as a focused revision plan, not a promise to master every topic. Each day includes active recall, hands-on practice and a short review; adjust based on quiz results.

| Date | Focus | Practice/output |
|---|---|---|
| Dec 9 | Business problem, product pitch, repo map | Past: explain InvoiceGuard in 30–60 seconds; identify mock/deployment boundaries |
| Dec 10 | Python, FastAPI, HTTP and REST | Trace one route; solve one small validation/API exercise |
| Dec 11 | PostgreSQL, SQL, transactions, decimals | Do 5 SQL prompts and explain rollback/NUMERIC |
| Dec 12 | Idempotency, concurrency and race conditions | Explain same-key replay and draw concurrent transaction timeline |
| Dec 13 | Workers, retry, provider ambiguity, webhooks | Walk through after-accept timeout and authenticated callback |
| Dec 14 | Security, React/TypeScript, product reasoning | Explain API scopes, tenant check, one UI flow and a product tradeoff |
| Dec 15 | System design and DevOps | Design the hypothetical 1M/day workload; explain why deployment is unverified |
| Dec 16 | Mock interviews, debugging and revision | Two short mock rounds, weak-topic recall, prepare honest demo/pitch |
| Dec 17 | Interview day | Light recall and rest; no new large topic |

Daily routine suggestion: 30 minutes spaced recall, 45 minutes coding/SQL, 30 minutes explaining one system flow aloud, then revise the weakest answer. DSA is intentionally a small daily block because Product Engineer relevance depends on the interview format; keep 20–30 minutes for arrays, hash maps, strings, complexity and one timed problem.
