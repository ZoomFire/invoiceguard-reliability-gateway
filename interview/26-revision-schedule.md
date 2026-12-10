# Product Engineer interview revision schedule

Interview date: **December 17, 2026**. Current date: **December 10, 2026**. That leaves **seven preparation days (Dec 10–16)** before interview day. This plan assumes roughly 2–3 hours daily; if time is shorter, complete the core block first and skip the optional extension. The learner tracker remains the source of truth for demonstrated understanding.

## Daily structure

- **Core (about 90 minutes):** recall yesterday's material without notes, study one focused topic, then explain one answer aloud.
- **Practice (about 45 minutes):** solve a code, SQL, debugging, or design task before checking the repository guide.
- **Optional (about 30 minutes):** resume/project pitch or extra revision. Take breaks; do not trade sleep for another topic.

## Schedule

| Date | Core focus | Practice and evidence | Interview output |
|---|---|---|---|
| **Thu Dec 10** | Product problem, ERP/invoice domain, product boundaries | Explain `queued` vs provider `accepted`; trace the first request from route to committed invoice/job using [request flow](04-complete-request-flow.md) | 60-second project pitch; clearly state local mock and no deployment |
| **Fri Dec 11** | REST, FastAPI, Pydantic, auth and request lifecycle | Trace a create request; explain API key scope, validation errors, response status, and tenant filter from [FastAPI lesson](06-fastapi-interview.md) | Answer “What happens when a request arrives?” in 2 minutes |
| **Sat Dec 12** | SQL, relational model, SQLAlchemy, migrations, transactions, Decimal | Attempt 5 queries from [SQL practice](07-sql-practice.md); explain invoice/job atomicity and half-cent rounding; use only the isolated test DB for execution | Draw the invoice, job, submission, and idempotency relationships |
| **Sun Dec 13** | Idempotency, fingerprints, uniqueness, concurrency and locks | Walk through same-key replay, changed-payload conflict, then two concurrent claimants; cite the repository constraint and test | Explain how database uniqueness arbitrates a race across API processes |
| **Mon Dec 14** | Provider adapter, worker leases, retries and reconciliation | Debug an after-accept timeout; explain why status lookup precedes any resubmission and when `not_found` is safe | Draw submit → timeout → reconcile → accepted/safe retry |
| **Tue Dec 15** | Webhooks, security, React/TypeScript, Docker/CI boundaries | Explain signature verification, dedupe and ordering; inspect one UI query; distinguish passing CI from unverified Docker/cloud deployment | Describe one threat and one defense; state what remains unverified |
| **Wed Dec 16** | System design, debugging, [DSA fundamentals](27-dsa-fundamentals.md) and [AI-assisted ownership](28-ai-assisted-ownership.md) | 35-minute design prompt, one 25-minute coding/SQL exercise, then a 20-minute mock interview with [scorecard](23-mock-interview-scorecard.md) | Deliver project pitch, one tradeoff, one failure analysis, measured evidence, limitation, and honest AI-assistance disclosure |
| **Thu Dec 17** | Interview day: light recall only | Review the [cheatsheet](25-final-revision-cheatsheet.md), capability evidence, and 3 questions you previously missed; no new deep topic | Keep answers structured: context → design/invariant → evidence → tradeoff/limitation |

## DSA and coding routine

Use 20–25 minutes on Dec 11–16 for one small problem from [the DSA lesson](27-dsa-fundamentals.md): arrays/hash maps, strings, sorting/searching, stack/queue, or basic complexity. Explain time and space complexity aloud. Prioritize correctness, tests for boundary cases, and clear communication over attempting an advanced topic at the last minute.

## Review loop and adjustment

At the end of each day, write down: (1) one answer you explained without notes, (2) one point you could not explain, and (3) the source/test you used to resolve it. Start the next day by revisiting the unresolved point. Move time toward weak areas based on demonstrated answers; reading a lesson alone does not advance the [knowledge tracker](24-knowledge-tracker.md).

## Scope limits

This is a short interview-preparation plan, not a claim that every topic can be mastered in seven days. Give most time to API/backend fundamentals, SQL, idempotency/concurrency, provider failure handling, and explaining the project's verified evidence. Mention frontend, Docker, and CI accurately, including unverified deployment boundaries.
