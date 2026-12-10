# Knowledge tracker

Learning state reflects demonstrated understanding, not document coverage.

Allowed states: **Not studied**, **Introduced**, **Understood**, **Practiced**, **Interview-ready**. Current assessment is intentionally conservative: topics start as Not studied; Lesson 1 is Introduced until the learner answers its question. No topic is Interview-ready yet.

| Topic | Relevant source/docs | Implementation status | Learning status | Practice | Quiz score | Confidence | Revision required |
|---|---|---|---|---|---|---|---|
| Business problem / product boundaries | `interview/01-project-overview.md`, `02-business-domain.md` | Implemented locally; mock only | Introduced | Lesson 1 question pending | — | — | Yes |
| Repository navigation | `interview/03-codebase-navigation.md` | Implemented | Not studied | — | — | — | Yes |
| REST/FastAPI request lifecycle | `app/api/v1.py`, `app/main.py` | Implemented/tested locally | Not studied | — | — | — | Yes |
| PostgreSQL/SQLAlchemy | `app/db/models.py`, `app/repositories/`, Alembic | Implemented/tested locally | Not studied | SQL practice pending | — | — | Yes |
| Decimal arithmetic | `app/schemas/invoice.py`, `app/repositories/invoices.py` | Implemented/tested locally | Not studied | — | — | — | Yes |
| Idempotency/concurrency | `app/services/idempotency.py`, `app/repositories/invoices.py` | Implemented/tested locally | Not studied | race explanation pending | — | — | Yes |
| Workers/retries/reconciliation | `app/worker.py`, `app/repositories/jobs.py` | Implemented against mock | Not studied | timeout trace pending | — | — | Yes |
| API integrations | `app/providers/` | Mock implemented; real Marmin blocked | Not studied | — | — | — | Yes |
| Auth/security/webhooks | `app/core/auth.py`, `app/repositories/webhooks.py` | Implemented/tested locally | Not studied | — | — | — | Yes |
| React/TypeScript/product | `web/src/` | Implemented/tested locally | Not studied | — | — | — | Yes |
| Testing/performance | `tests/`, `docs/TEST_REPORT.md` | Local tests/benchmarks verified | Not studied | defend limits pending | — | — | Yes |
| Docker/CI/deployment | `Dockerfile`, `.github/workflows/ci.yml`, `render.yaml` | Config prepared, execution blocked | Not studied | — | — | — | Yes |
| System design | `interview/15-system-design.md` | Hypothetical design exercise only | Not studied | learner design pending | — | — | Yes |
| AI-assisted ownership | Phase 10 interview lessons | Human understanding not yet assessed | Not studied | ownership answer pending | — | — | Yes |
