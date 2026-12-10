# Knowledge tracker

Learning state reflects demonstrated understanding, not document coverage.

Allowed states: **Not studied**, **Introduced**, **Understood**, **Practiced**, **Interview-ready**. Current assessment is intentionally conservative: topics start as Not studied; Lesson 1 is Introduced until the learner answers its question. No topic is Interview-ready yet.

| Topic | Relevant source/docs | Implementation status | Learning status | Practice | Quiz score | Confidence | Revision required |
|---|---|---|---|---|---|---|---|
| Business problem / product boundaries | `interview/01-project-overview.md`, `02-business-domain.md` | Implemented locally; mock only | Introduced | Lesson 1 question pending | — | — | Yes |
| Repository navigation | `interview/03-codebase-navigation.md` | Implemented | Not studied | — | — | — | Yes |
| REST/FastAPI request lifecycle | `app/api/v1.py`, `app/main.py` | Implemented/tested locally | Not studied | — | — | — | Yes |
| DSA fundamentals | `interview/27-dsa-fundamentals.md`, `interview/18-live-coding-exercises.md` | Concept practice only; no new data-structure feature claimed | Not studied | set/map, binary search, stack and complexity exercises pending | — | — | Yes |
| PostgreSQL/SQLAlchemy | `app/db/models.py`, `app/repositories/`, Alembic | Implemented/tested locally | Not studied | SQL practice pending | — | — | Yes |
| Decimal arithmetic | `app/schemas/invoice.py`, `app/repositories/invoices.py` | Implemented/tested locally | Not studied | — | — | — | Yes |
| Idempotency/concurrency | `app/services/idempotency.py`, `app/repositories/invoices.py` | Implemented/tested locally | Not studied | race explanation pending | — | — | Yes |
| Workers/retries/reconciliation | `app/worker.py`, `app/repositories/jobs.py` | Implemented against mock | Not studied | timeout trace pending | — | — | Yes |
| API integrations | `app/providers/` | Mock implemented; real Marmin blocked | Not studied | — | — | — | Yes |
| Auth/security/webhooks | `app/core/auth.py`, `app/repositories/webhooks.py` | Implemented/tested locally | Not studied | — | — | — | Yes |
| React/TypeScript/product | `web/src/` | Implemented/tested locally | Not studied | — | — | — | Yes |
| Testing/performance | `tests/`, `docs/TEST_REPORT.md` | Local tests/benchmarks verified | Not studied | defend limits pending | — | — | Yes |
| Docker/CI/deployment | `interview/14-devops-and-deployment.md`, `Dockerfile`, `.github/workflows/ci.yml`, `render.yaml` | CI verified; Docker/cloud configuration not execution-verified | Not studied | explain configured vs executed vs deployed | — | — | Yes |
| System design | `interview/15-system-design.md` | Hypothetical design exercise only | Not studied | learner design pending | — | — | Yes |
| Debugging / live coding | `interview/17-debugging-scenarios.md`, `18-live-coding-exercises.md` | Scenarios grounded in local code and tests; exercises are prompts, not completed work | Not studied | one evidence-first diagnosis and one scratch implementation pending | — | — | Yes |
| Project communication / resume | `interview/20-resume-bullets.md`, `21-project-pitches.md`, `22-live-demo-script.md` | Claims tied to verified local evidence and stated limits | Not studied | deliver a 60-second pitch and defend one metric pending | — | — | Yes |
| AI-assisted ownership | `interview/28-ai-assisted-ownership.md`, `docs/TEST_REPORT.md` | Project verification evidence is documented; personal understanding/contribution not yet assessed | Not studied | honest authorship answer and independent scratch change pending | — | — | Yes |
