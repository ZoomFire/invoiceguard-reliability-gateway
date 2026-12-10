# Debugging scenarios

Do not read an answer key first. For each scenario, say: observed symptom, first safe read-only check, likely fault boundary, hypothesis, minimal experiment, and rollback/verification.

1. API returns 503 from `/ready` but `/health` is 200. What dependency should you inspect?
2. Same idempotency key returns 409. Which persisted value is intentionally being compared?
3. Invoice remains queued and job is pending. What would you inspect before manually retrying?
4. Worker heartbeat is fresh but job lease expired. What race might be present and how does fencing help?
5. Provider returned 200 but local job became uncertain. Which layers can disagree?
6. Webhook got 401 although payload looks valid. Which exact bytes and headers are part of the mock signature?
7. Duplicate webhook callback returns 200 rather than 202. Why is that a safe acknowledgement?
8. Workspace shows a 403 for metrics but invoice list works. Which scope differs?
9. Container API starts but `/ready` is 503. Which startup dependency may be absent?
10. On GitHub Actions, two outage tests fail: readiness returns 200 and webhook receipt returns 401, although they pass locally. Compare the CI PostgreSQL port, test URL construction, and expected failure path before changing application code.

Scenarios 1–8 refer to implemented local paths; scenario 9 is a Docker diagnostic for an unexecuted container setup; scenario 10 is based on the actual first GitHub Actions run and its corrected test fix. No destructive step should target a non-test database.

## Debugging method

For every scenario, write down these steps before proposing a code change:

1. **Bound the symptom:** exact endpoint/command, timestamp, correlation or job ID, expected result, observed status/body, and whether it is repeatable.
2. **Read the state:** use logs and read-only health/status/database queries. Compare related state rows and audit events; do not edit a lease, delete a queue row, or resend a provider request while the outcome is uncertain.
3. **Choose the boundary:** request validation, authentication/scope, PostgreSQL transaction, worker lease, provider transport, webhook receipt, frontend scope, or runtime wiring.
4. **State a falsifiable hypothesis:** say what observation would support it and what observation would rule it out.
5. **Run the smallest safe experiment:** prefer an isolated test database, local mock scenario, or targeted test. Preserve the original evidence.
6. **Verify recovery:** confirm both the client-visible result and durable invoice/job/submission/audit state, then note any cleanup and remaining risk.

## Source map (not an answer key)

Use these files/tests to investigate after stating your hypothesis. The names help locate evidence but do not tell you which explanation is correct.

| Scenarios | Starting evidence |
|---|---|
| 1, 9 | `app/main.py` health/readiness routes; `tests/test_api.py::test_health_and_readiness`, `tests/test_database.py::test_database_readiness_failure_is_reported_as_503`; Compose health checks. |
| 2 | `app/services/idempotency.py`, `app/repositories/invoices.py`; `tests/test_idempotency.py::test_same_key_with_different_payload_is_409`. |
| 3–5 | `app/worker.py`, `app/repositories/jobs.py`, `app/repositories/provider_submissions.py`; `docs/QUEUE_ARCHITECTURE.md`, `docs/RECONCILIATION.md`, and provider integration tests. |
| 6–7 | `app/core/webhook_signatures.py`, webhook receiver/repository; `tests/test_security_webhooks.py` signature, dedupe and retry cases. |
| 8 | `app/core/auth.py`, route scope dependencies, frontend metrics query; security and frontend tests. |
| 10 | `.github/workflows/ci.yml`, outage-test helpers and commit history around the portability fix. The original CI issue came from the test's closed-port assumption differing from CI's PostgreSQL port, not from changing application behavior. |

## Practice submission template

```text
Scenario number:
Observed facts (no diagnosis yet):
First read-only check:
Likely boundary and hypothesis:
Smallest safe experiment:
Expected confirming/disconfirming evidence:
Recovery verification:
Remaining uncertainty:
```

Try one scenario at a time. The review should challenge your evidence and safety of the experiment before suggesting a fix. Do not mark this lesson practiced based only on reading the source map.
