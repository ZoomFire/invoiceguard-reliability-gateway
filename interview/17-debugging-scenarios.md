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
