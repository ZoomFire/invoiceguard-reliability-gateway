# AI-assisted development and engineering ownership

## First principle: describe authorship truthfully

Phase 10 records that Codex was responsible for implementation across this project. Do not claim that you manually wrote every line or that every design was solely yours. You can still demonstrate ownership by explaining the code, questioning tradeoffs, checking behavior, identifying failure cases, and making a small change yourself.

Repository artifacts prove that code, tests, reports, and CI results exist. By themselves they do **not** prove who personally ran a command, understood a design, or found a defect. Speak in first person only for work you actually did; otherwise describe it as project/repository evidence.

## Evidence you can point to

- [Test report](../docs/TEST_REPORT.md): PostgreSQL test setup, regression history, local test results, and the CI portability failure/fix.
- [Capability matrix](../docs/PROJECT_CAPABILITY_MATRIX.md): capability status, source/tests, deployment boundary, and metric context.
- [CI workflow](../.github/workflows/ci.yml): actual configured quality gates; a passing run verifies those gates on its runner, not production deployment.
- Current implementation and exercises: [`app/services/idempotency.py`](../app/services/idempotency.py), [`app/repositories/invoices.py`](../app/repositories/invoices.py), [`app/worker.py`](../app/worker.py), and [live-coding prompts](18-live-coding-exercises.md).

One concrete validation incident is documented in the test report: the first public CI run had two outage-test failures because the tests assumed the local PostgreSQL port was closed, while CI PostgreSQL listened on another port. A helper then selected an unused loopback port; the affected tests and a later complete CI run passed. This shows why environment assumptions must be checked. Do not claim personal credit for this diagnosis unless you personally performed and can explain the investigation.

## Interview answer scaffold

Adapt this to your real contribution; do not recite it if it is inaccurate:

> “I used Codex as the primary implementation assistant, so I do not present the code as unaided manual authorship. I’m responsible for understanding and verifying what I present. The repository has PostgreSQL-backed tests for transaction, idempotency and worker behavior, frontend tests and checks, static analysis, and GitHub Actions runs. One documented CI failure exposed a hard-coded port assumption in outage tests; the test setup was changed to use an unused loopback port, and the corrected workflow passed. I can explain the core invariants and limitations, and I’m validating my ability to modify the code independently through small exercises.”

Only say “I’m responsible for verifying” if you can explain the actual evidence and are prepared to reproduce a check. If your personal verification was limited, say so plainly and describe the next step you have completed yourself.

## Questions an interviewer may ask

### “Did you write all the code yourself?”

Be direct that Codex generated substantial implementation. Do not evade by describing only tests or architecture. Then explain how you distinguish generated output from behavior you have personally inspected or demonstrated.

### “How did you validate generated code?”

Describe specific checks with boundaries: PostgreSQL-backed tests against the isolated test database; concurrency assertions over committed rows; frontend typecheck/lint/tests/build; Ruff/Pyright; and CI on GitHub-hosted runners. Do not imply coverage proves correctness or that CI proves Docker/cloud deployment.

### “How do you know the architecture is correct?”

Avoid claiming it is universally correct. Cite invariants that are tested (for example atomic invoice/job creation and idempotent replay), then state assumptions and limits (mock provider only, no production deployment/scale proof, no RLS, and no exactly-once external side effect).

### “Can you change it without Codex?”

There is no repository artifact that proves independent skill. Demonstrate it: complete one exercise in [live coding](18-live-coding-exercises.md) or [DSA practice](27-dsa-fundamentals.md) without assistance, explain your choices, then use tests as evidence. Until then, say that you are building and assessing this ability, not that the repository proves it.

### “What mistake did you find?”

The CI port assumption above is a valid project example. Say “the CI run exposed…” unless you personally debugged it. Explain the observed mismatch, the isolated test-only fix, and the regression evidence. Do not invent an individual contribution to make the story stronger.

## Ownership exercise

Choose one change small enough to finish in a scratch branch without AI assistance. Recommended: add a focused unit test for the canonical fingerprint's preserved line-item order, or explain and extend an existing validation test. Before opening a reference solution:

1. State expected behavior and one negative case.
2. Find the implementation and test fixture yourself.
3. Make the smallest change and run only the safe focused test.
4. Explain what the test proves and what it does not prove.
5. If stuck, use a hint, record that assistance, and keep the result honest.

Do not change the learner tracker to **Practiced** until you complete and explain an exercise. A correct answer to a conceptual question alone does not prove independent modification.
