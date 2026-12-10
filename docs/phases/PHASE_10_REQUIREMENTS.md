# InvoiceGuard — Phase 10: Complete Codebase Mastery, System Design & Technical Interview Preparation

Continue working on our existing InvoiceGuard project.

Act as my:

- Principal Software Engineer
- Backend Engineering Mentor
- Full-Stack Engineering Mentor
- Distributed Systems Architect
- System Design Interviewer
- Technical Hiring Manager
- Code Reviewer
- Resume Optimization Expert
- Personal Technical Interview Coach

I am preparing for a Product Engineer interview at Marmin on December 17, 2026.

Throughout this project, Codex has been responsible for implementation. Now your responsibility is to ensure that I genuinely understand the application and can independently explain, debug, modify and extend it.

Do not assume I understand a concept merely because it has been implemented.

## 1. Recover and verify the complete project

Inspect:

- Complete repository structure.
- Backend source code.
- Frontend source code.
- Database models.
- Alembic migrations.
- Authentication and authorization.
- Idempotency implementation.
- Provider integration.
- Background workers.
- Retry mechanisms.
- Transaction reconciliation.
- Webhook processing.
- Frontend architecture.
- Public website.
- Live Playground.
- Automated tests.
- Performance reports.
- Docker configurations.
- CI/CD workflows.
- Deployment configuration.
- Git history.
- Engineering documentation.
- Learning documentation.

Verify actual completion of Phases 0 through 9.

Create a project capability matrix containing:

- Feature.
- Implementation status.
- Source files.
- Relevant functions.
- Test evidence.
- Deployment status.
- Known limitations.

Classify features as:

- Implemented and verified.
- Implemented but not verified.
- Partially implemented.
- Planned.
- Blocked.

Do not assume previous phases succeeded.

Do not fabricate features, deployment URLs, test results or performance measurements.

Save this specification as:

docs/phases/PHASE_10_REQUIREMENTS.md

## 2. Mandatory learning methodology

Teach every major concept in simple Hinglish.

For each concept, explain:

1. What is it?
2. Why does it exist?
3. What real-world problem does it solve?
4. Simple real-life analogy.
5. How does it work internally?
6. How are we using it in InvoiceGuard?
7. Which files implement it?
8. Which functions are responsible?
9. What would happen without it?
10. What alternatives were available?
11. Why did we choose this approach?
12. What are its limitations?
13. What questions can an interviewer ask?

Use actual project code rather than disconnected theoretical examples.

Use English for professional interview answers.

Explain difficult interview answers in Hinglish.

Do not teach everything in one enormous response.

Divide the curriculum into manageable lessons.

## 3. Stage A — Understand the business problem

Teach me:

- What is an invoice?
- What is electronic invoicing?
- What is an ERP system?
- What is accounting software?
- What is tax compliance?
- What is an e-invoicing provider?
- What is an integration platform?
- Why companies need reliable financial integrations.
- What problems occur during invoice submission.
- Why duplicate transactions are dangerous.
- Why network timeouts create uncertainty.
- Why operational visibility matters.

Explain InvoiceGuard using three perspectives:

1. Nontechnical business stakeholder.
2. Product Manager.
3. Backend Software Engineer.

Explain the target users:

- ERP integration developers.
- Finance operations teams.
- Platform reliability engineers.

Explain how each user benefits from the product.

Clearly state that InvoiceGuard is an independent portfolio project.

Do not claim Marmin has an internal engineering defect unless supported by verified public information.

## 4. Stage B — Complete system architecture

Generate architecture diagrams based on the actual implementation.

Include:

- High-level system architecture.
- Low-level component architecture.
- Backend architecture.
- Frontend architecture.
- Database ER diagram.
- Invoice lifecycle.
- Job lifecycle.
- Provider integration flow.
- Webhook processing flow.
- Authentication flow.
- Deployment architecture.
- CI/CD architecture.

Explain the responsibility of every component.

For each component, document:

- Input.
- Output.
- Dependencies.
- Responsibilities.
- Failure scenarios.
- Recovery strategy.
- Security considerations.
- Performance considerations.

Explain why the architecture uses its current technology stack.

Compare alternatives without claiming our choices are universally superior.

## 5. Stage C — Complete request lifecycle

Select an actual valid invoice request.

Trace its complete journey through the existing application:

Browser or ERP Client
→ React Interface
→ Typed API Client
→ HTTP Request
→ FastAPI Router
→ Authentication
→ Authorization
→ Pydantic Validation
→ Idempotency
→ Service Layer
→ Repository Layer
→ SQLAlchemy
→ PostgreSQL Transaction
→ Durable Job Queue
→ Background Worker
→ External Provider
→ Outcome Classification
→ Retry or Reconciliation
→ Webhook Processing
→ Final Invoice State
→ Audit Logs
→ Frontend Update.

For every step:

- Provide actual source file paths.
- Provide relevant line numbers.
- Identify the responsible function.
- Explain its parameters.
- Explain its return value.
- Explain its callers.
- Explain possible exceptions.
- Explain relevant database queries.
- Explain the next execution step.

Do not merely provide a generic architecture diagram.

Trace the actual code execution.

Execute a synthetic invoice submission and capture relevant logs and database records.

Use this execution trace as our primary learning example.

## 6. Stage D — Repository and codebase mastery

Teach me the complete repository structure.

For every significant directory and file:

- What is its responsibility?
- Why does it exist?
- Which other components depend on it?
- What important functions does it contain?
- What would happen if it were removed?

Explain important software engineering principles found in the codebase:

- Separation of concerns.
- Single responsibility principle.
- Abstraction.
- Encapsulation.
- Composition.
- Polymorphism.
- Dependency injection.
- Dependency inversion.
- Modularity.
- Loose coupling.
- High cohesion.
- SOLID principles.
- Repository pattern.
- Adapter pattern.
- Strategy pattern.
- State machine pattern.

Only claim that a design pattern is used when supported by actual source code.

Create a codebase navigation guide so I can quickly find important implementations during an interview.

## 7. Stage E — Python and backend engineering mastery

Teach Python concepts used in our project:

- Variables and data types.
- Lists, tuples, sets and dictionaries.
- Functions.
- Classes and objects.
- Inheritance.
- Composition.
- Decorators.
- Type hints.
- Generics.
- Protocols.
- Abstract classes.
- Context managers.
- Exception handling.
- Custom exceptions.
- Iterators and generators.
- Dataclasses.
- Modules and packages.
- Dependency management.
- Virtual environments.
- Logging.
- Async and await.
- Coroutines.
- Event loops.
- Threads and processes.
- Python GIL.

Explain each concept using actual InvoiceGuard source code.

Then teach:

- FastAPI.
- Pydantic.
- Uvicorn.
- ASGI.
- REST APIs.
- HTTP methods.
- HTTP status codes.
- Middleware.
- Dependency injection.
- Request validation.
- Response serialization.
- Exception handling.
- Application lifespan.
- OpenAPI.
- Swagger.

For every concept, include:

- Beginner explanation.
- Actual project example.
- Small coding exercise.
- Interview question.
- Professional answer.

## 8. Stage F — Database engineering mastery

Teach:

- SQL.
- PostgreSQL.
- Relational databases.
- Database schemas.
- Primary keys.
- Foreign keys.
- Unique constraints.
- Composite keys.
- Joins.
- Normalization.
- Indexes.
- B-tree indexes.
- Composite indexes.
- Query execution plans.
- EXPLAIN ANALYZE.
- ACID properties.
- Transactions.
- Isolation levels.
- Row-level locking.
- Deadlocks.
- MVCC.
- Connection pooling.
- SQLAlchemy.
- ORM.
- Sessions.
- Flush versus commit.
- Rollback.
- Alembic migrations.
- Decimal financial calculations.

Use our actual database schema.

Provide at least 20 SQL practice questions based on InvoiceGuard tables.

Include practical questions such as:

- Find all failed invoices.
- Count invoices by processing status.
- Find the average number of processing attempts.
- Retrieve invoices with their line items.
- Identify jobs requiring manual review.
- Find tenants with the highest invoice volume.
- Retrieve webhook events associated with an invoice.
- Find invoices with multiple processing attempts.
- Calculate processing latency where suitable timestamps exist.

Show actual SQL solutions after I attempt the questions.

Execute safe examples using synthetic development data.

## 9. Stage G — Idempotency and concurrency mastery

Explain our exact implementation of:

- Idempotency keys.
- Request fingerprints.
- SHA-256.
- Canonical JSON.
- Duplicate request detection.
- Composite unique constraints.
- Atomic operations.
- Race conditions.
- Concurrent requests.
- Database transaction consistency.
- Response replay.
- HTTP 409 Conflict.

Walk me through the actual code.

Explain what happens when:

- The same invoice is submitted twice.
- The same key is reused with different data.
- Two requests arrive simultaneously.
- Two server instances receive the same request.
- The server crashes after committing the transaction.
- The client loses the successful HTTP response.

Execute the existing concurrency demonstration.

Verify actual database records.

Explain why local idempotency does not automatically guarantee exactly-once processing across external systems.

## 10. Stage H — Distributed systems mastery

Teach deeply:

- Distributed systems.
- Partial failures.
- Monoliths.
- Modular monoliths.
- Microservices.
- Message queues.
- Producers and consumers.
- Durable queues.
- Background workers.
- Job claiming.
- PostgreSQL SKIP LOCKED.
- Job leases.
- Fencing tokens.
- Worker crashes.
- Retry policies.
- Exponential backoff.
- Jitter.
- Rate limiting.
- Retry-After.
- Dead-letter queues.
- State machines.
- Transaction reconciliation.
- Eventual consistency.
- At-least-once delivery.
- At-most-once delivery.
- Exactly-once processing limitations.
- Transactional outbox pattern.
- Inbox pattern.
- CAP theorem.
- Circuit breakers.
- Backpressure.

For each concept, distinguish:

- What we implemented.
- What we only studied.
- What a production system might require.

Trace a timeout-after-acceptance scenario through actual source code.

Demonstrate how local and provider-side state can temporarily differ.

Explain why reconciliation is safer than blind retries.

## 11. Stage I — API integration mastery

Explain:

- Third-party APIs.
- HTTPX.
- Connection pooling.
- DNS.
- TCP.
- TLS.
- HTTP request lifecycle.
- Connection timeout.
- Read timeout.
- Write timeout.
- HTTP 429.
- HTTP 502.
- HTTP 503.
- HTTP 504.
- API adapters.
- Response normalization.
- Provider capability differences.
- Mock providers.
- Sandbox environments.
- Contract testing.

Review our actual Marmin integration research.

Separate verified Marmin capabilities from mock-only behavior.

Teach me how to answer:

Why did you use a mock provider?

How would you integrate the actual Marmin sandbox?

What happens when the provider returns an unexpected response?

How would you support multiple e-invoicing providers?

What happens when the provider accepts the invoice but the response is lost?

## 12. Stage J — Application security mastery

Teach:

- Authentication.
- Authorization.
- API keys.
- JWT.
- OAuth.
- Permission scopes.
- Role-based access control.
- Multi-tenancy.
- Tenant isolation.
- Hashing.
- Encryption.
- HMAC-SHA256.
- Webhook signatures.
- Constant-time comparison.
- Replay protection.
- Event deduplication.
- Out-of-order events.
- SQL injection.
- CORS.
- CSRF.
- XSS.
- SSRF.
- Rate limiting.
- Secret management.
- OWASP API security principles.

Explain our actual implemented security controls.

Demonstrate:

- Authorized API request.
- Unauthorized request.
- Insufficient permissions.
- Cross-tenant access denial.
- Valid signed webhook.
- Invalid signed webhook.
- Duplicate event handling.
- Out-of-order event protection.

Use only authorized local or isolated synthetic environments.

Explain the remaining security limitations.

Do not claim enterprise security certification.

## 13. Stage K — Frontend and product engineering mastery

Teach:

- HTML.
- CSS.
- JavaScript.
- TypeScript.
- React.
- JSX.
- Components.
- Props.
- State.
- Hooks.
- React rendering.
- Routing.
- Server state.
- TanStack Query where implemented.
- API integration.
- Query caching.
- Cache invalidation.
- Controlled forms.
- Responsive design.
- Flexbox.
- CSS Grid.
- Design systems.
- Accessibility.
- Micro-interactions.
- Frontend performance.
- Browser security.

Explain our complete public website and product workspace.

Walk through:

- Homepage.
- Product storytelling.
- Interactive architecture explorer.
- Developer portal.
- Live Playground.
- Invoice submission.
- Invoice explorer.
- Invoice details.
- Processing jobs.
- Webhooks.
- Recovery center.
- Audit logs.

Teach me how frontend components communicate with the backend.

Explain how asynchronous backend processing becomes visible to users.

Explain important UI/UX decisions.

Explain why we built a complete product experience instead of only an administrative dashboard.

Do not redesign the existing website during this learning phase unless a verified critical defect requires correction.

## 14. Stage L — Testing and performance mastery

Explain our actual test architecture.

Teach:

- Unit testing.
- Integration testing.
- End-to-end testing.
- Regression testing.
- Pytest.
- Fixtures.
- Mocking.
- Test doubles.
- Browser testing.
- Playwright.
- Code coverage.
- Load testing.
- Locust.
- Throughput.
- Latency.
- p50.
- p95.
- p99.
- Requests per second.
- Error rates.
- Database optimization.
- Frontend performance.

Review actual test reports.

For every significant performance measurement:

- Explain how it was measured.
- Explain the workload.
- Explain the test environment.
- Explain what the metric means.
- Explain what conclusions are supported.
- Explain what conclusions are not supported.

Never invent benchmark results.

Teach me how to defend actual performance numbers during technical interviews.

## 15. Stage M — DevOps and deployment mastery

Explain the actual deployment architecture.

Teach:

- Docker.
- Docker images.
- Containers.
- Dockerfiles.
- Multi-stage builds.
- Docker Compose.
- Container networking.
- Persistent volumes.
- Git.
- GitHub.
- GitHub Actions.
- CI/CD.
- Cloud hosting.
- Managed PostgreSQL.
- Environment variables.
- HTTPS.
- DNS.
- Reverse proxies.
- Health checks.
- Readiness checks.
- Monitoring.
- Rollbacks.

Walk through our actual configuration files line by line where important.

Explain how source code moves from my laptop to the deployment environment.

If deployment is incomplete, explain the actual blocker.

Do not present a planned deployment as an accomplished deployment.

Clearly distinguish portfolio-demo infrastructure from enterprise production infrastructure.

## 16. Stage N — System design interview

Conduct a complete system design interview using this problem:

Design a reliable e-invoicing integration platform capable of processing one million invoices per day.

Treat this workload as a hypothetical design requirement, not a measured capability of InvoiceGuard.

Teach me how to approach the problem.

Cover:

### Requirements

- Functional requirements.
- Nonfunctional requirements.
- Reliability.
- Availability.
- Latency.
- Security.
- Data integrity.
- Auditability.

### Capacity estimation

- Daily invoice volume.
- Average requests per second.
- Peak traffic assumptions.
- Storage requirements.
- Queue capacity.
- Worker requirements.
- Provider rate limits.

### High-level design

- API gateway or entry layer.
- Authentication.
- Backend services.
- Database.
- Queue.
- Background workers.
- Provider adapters.
- Webhook receiver.
- Monitoring.

### Low-level design

- Database schema.
- REST API contracts.
- Idempotency.
- Job claiming.
- Retry scheduling.
- Reconciliation.
- State transitions.
- Tenant isolation.

### Scalability

- Horizontal scaling.
- Database read replicas.
- Database partitioning.
- Redis caching where appropriate.
- Dedicated message brokers.
- Kafka where justified.
- Worker autoscaling.
- Load balancing.
- Connection pooling.

### Reliability

- Worker crashes.
- Database failures.
- Network timeouts.
- Duplicate events.
- Provider outages.
- Disaster recovery.
- Backpressure.
- Circuit breakers.

### Tradeoffs

Explain what changes would be necessary to evolve InvoiceGuard from a portfolio MVP to a production-scale financial integration platform.

Do not recommend unnecessary complexity without explaining its benefit.

Ask me to design the architecture before showing the ideal solution.

## 17. Stage O — Engineering decision mastery

Create an architecture decision interview guide.

For each major technology or architecture decision, explain:

- Why Python?
- Why FastAPI?
- Why PostgreSQL?
- Why SQLAlchemy?
- Why a relational database instead of MongoDB?
- Why a PostgreSQL-backed queue instead of Kafka?
- Why a background worker?
- Why use idempotency keys?
- Why use database uniqueness constraints?
- Why SHA-256?
- Why reconciliation instead of blind retries?
- Why an independent mock provider?
- Why webhooks?
- Why HMAC?
- Why React?
- Why TypeScript?
- Why Tailwind CSS where used?
- Why Docker?
- Why GitHub Actions?
- Why the selected deployment architecture?

For every answer include:

1. Problem.
2. Alternatives.
3. Selected approach.
4. Benefits.
5. Limitations.
6. Conditions under which another approach would be better.

Teach me to answer like an engineer rather than repeating memorized definitions.

## 18. Stage P — Live coding and modification exercises

Give me small exercises based on the actual codebase.

Examples:

- Add an invoice status filter.
- Add a validated API request field.
- Write a SQL query.
- Implement an additional test case.
- Modify a retry configuration.
- Add a new provider outcome classification.
- Explain an idempotency conflict.
- Create a small React component.
- Display a new backend metric.
- Investigate a failing test.
- Debug an HTTP error.
- Trace a failed background job.

For each exercise:

- Explain the requirement.
- Identify the relevant files.
- Provide hints.
- Let me attempt the solution.
- Review my answer.
- Explain the correct implementation.

Use safe isolated development branches or test environments.

Do not modify the stable deployed application unnecessarily.

Gradually reduce assistance as my understanding improves.

## 19. Stage Q — Build a technical interview question bank

Create at least 150 relevant interview questions organized into:

- Python: 20.
- REST APIs and FastAPI: 20.
- SQL and PostgreSQL: 20.
- Distributed systems: 25.
- API integrations: 10.
- Authentication and security: 15.
- React and TypeScript: 10.
- Testing and debugging: 10.
- Docker and DevOps: 10.
- Product engineering: 10.

For each question provide:

- Interview question.
- Short professional English answer.
- Detailed Hinglish explanation.
- Relevant InvoiceGuard example.
- Common follow-up question.
- Difficulty level.
- Actual source code references where applicable.

Do not dump all 150 questions into the chat.

Save the complete question bank in the repository.

Present questions in manageable learning batches.

## 20. Stage R — Resume optimization

Inspect the actual verified implementation before writing resume content.

Create three project descriptions tailored for:

1. Product Engineer.
2. Backend Software Engineer.
3. Full-Stack Software Engineer.

Each version must contain:

- Project title.
- Technology stack.
- Three or four concise engineering-focused bullets.
- Actual project features.
- Verified metrics where available.
- Verified repository URL where available.
- Verified deployment URL where available.

Highlight relevant achievements such as:

- Idempotent REST APIs.
- PostgreSQL transaction consistency.
- Durable background processing.
- Retry and reconciliation.
- Secure webhook processing.
- Tenant-aware authorization.
- Automated testing.
- Containerization.
- CI/CD.
- Interactive product experience.

Only include capabilities actually implemented.

Never fabricate performance improvements, user counts, reliability percentages or production deployments.

Avoid describing the project as official work for Marmin.

Prepare:

- ATS-friendly resume bullets.
- LinkedIn project description.
- GitHub repository description.
- Short recruiter introduction.
- Interview project pitch.

## 21. Stage S — Prepare project presentation

Create project explanations of different lengths:

### 30-second elevator pitch

Explain the problem and solution concisely.

### 60-second recruiter pitch

Explain the product, users and technology stack.

### 2-minute technical explanation

Explain architecture and core engineering decisions.

### 5-minute project demonstration

Show:

- Public website.
- Live Playground.
- Successful invoice.
- Duplicate prevention.
- Timeout reconciliation.
- Webhook security.
- Operational visibility.

### 10-minute engineering deep dive

Explain:

- API architecture.
- Database transactions.
- Idempotency.
- Worker architecture.
- Retry strategy.
- Reconciliation.
- Security.
- Testing.
- Deployment.
- Remaining limitations.

Use actual working features.

If a feature is not deployed or verified, clearly identify it as local or conceptual.

## 22. Stage T — Marmin mock interview

Conduct a realistic Product Engineer technical interview.

Do not reveal all answers before asking questions.

Ask one question at a time.

Wait for my answer.

Evaluate:

- Conceptual correctness.
- Technical depth.
- Clarity.
- Practical understanding.
- Ability to explain tradeoffs.
- Ability to relate theory to the project.

Score each answer out of 10 using a transparent rubric.

Ask follow-up questions based on my answer.

Increase difficulty gradually.

Interview rounds:

### Round 1 — Introduction and project explanation

- Tell me about yourself.
- Explain InvoiceGuard.
- Why did you build this project?
- What business problem does it solve?

### Round 2 — Python and backend fundamentals

Test Python, FastAPI, HTTP and REST APIs.

### Round 3 — SQL and PostgreSQL

Test transactions, indexes, constraints and concurrency.

### Round 4 — Distributed systems

Test queues, workers, idempotency, retries and reconciliation.

### Round 5 — Security and external APIs

Test authentication, authorization, webhooks and API security.

### Round 6 — Frontend and product thinking

Test React, API integration, usability and product decisions.

### Round 7 — System design

Ask me to design a reliable financial integration platform.

### Round 8 — Debugging

Give me realistic failure scenarios based on the actual application.

### Round 9 — DevOps

Test Docker, CI/CD and deployment understanding.

### Round 10 — Behavioral interview

Ask about learning, ownership, collaboration, mistakes and problem solving.

Do not give inflated scores.

Identify actual knowledge gaps.

## 23. Responsible explanation of AI-assisted development

Help me explain how Codex was used in this project honestly.

Prepare answers to:

- Did you write all the code yourself?
- How did you use AI coding tools?
- How did you validate generated code?
- How do you know the architecture is correct?
- Can you modify the application without Codex?
- What engineering decisions did you personally understand?
- What mistakes did you identify and correct?
- How did you verify the application's behavior?

Do not instruct me to pretend that I manually authored code generated by AI.

Teach me to demonstrate ownership through genuine understanding, verification, debugging and the ability to extend the system independently.

## 24. Create an interview knowledge tracker

Create a tracker containing:

- Topic.
- Concept.
- Relevant source files.
- Implementation status.
- Learning status.
- Practice completed.
- Quiz score.
- Confidence level.
- Revision required.

Use these learning states:

- Not studied.
- Introduced.
- Understood.
- Practiced.
- Interview-ready.

Only mark a concept interview-ready after I demonstrate understanding through answers or practical exercises.

Do not mark every topic as mastered simply because documentation exists.

## 25. Create complete interview documentation

Create or update:

learning/12-system-design.md
learning/13-interview-questions.md
learning/14-debugging-journal.md
learning/15-technical-glossary.md
learning/16-learning-progress.md
learning/17-code-walkthrough.md
learning/18-revision-cheatsheet.md

Create:

interview/
    01-project-overview.md
    02-business-domain.md
    03-codebase-navigation.md
    04-complete-request-flow.md
    05-python-interview.md
    06-fastapi-interview.md
    07-sql-practice.md
    08-database-engineering.md
    09-distributed-systems.md
    10-api-integration.md
    11-security-and-webhooks.md
    12-frontend-engineering.md
    13-testing-and-performance.md
    14-devops-and-deployment.md
    15-system-design.md
    16-architecture-decisions.md
    17-debugging-scenarios.md
    18-live-coding-exercises.md
    19-interview-question-bank.md
    20-resume-bullets.md
    21-project-pitches.md
    22-live-demo-script.md
    23-mock-interview-scorecard.md
    24-knowledge-tracker.md
    25-final-revision-cheatsheet.md

Use actual repository evidence.

Include meaningful code references, diagrams, examples and interview questions.

## 26. Prepare a personalized revision schedule

Use the actual current date and December 17, 2026 interview date.

Calculate available preparation days.

Create a realistic revision schedule covering:

- Python.
- DSA fundamentals.
- REST APIs.
- SQL.
- PostgreSQL.
- Backend engineering.
- Distributed systems.
- Security.
- React and TypeScript.
- Docker.
- CI/CD.
- Project revision.
- Mock interviews.

Prioritize topics relevant to the Product Engineer role.

Do not assume I can master everything in one day.

Include active recall, coding practice and revision.

Adjust future lesson priorities based on my demonstrated weaknesses.

## 27. Supported learning commands

Support these commands throughout Phase 10:

START LESSON — Start the next learning lesson.

NEXT LESSON — Move to the next lesson.

EXPLAIN AGAIN — Explain the previous concept more simply.

SHOW CODE — Explain the actual project code.

TRACE REQUEST — Trace a complete invoice request.

SHOW ARCHITECTURE — Explain the actual system architecture.

SQL PRACTICE — Conduct SQL exercises.

PYTHON PRACTICE — Conduct Python exercises.

DEBUG MODE — Give me a realistic debugging scenario.

SYSTEM DESIGN — Conduct a system design interview.

LIVE CODING — Give me a project-specific coding exercise.

QUIZ ME — Test my understanding.

INTERVIEW MODE — Start a realistic technical interview.

REVISE ALL — Revise previously covered concepts.

PROJECT PITCH — Practice project explanation.

DEMO MODE — Prepare a live product demonstration.

RESUME MODE — Prepare verified resume content.

KNOWLEDGE STATUS — Show my actual learning progress.

WEAK TOPICS — Identify my weakest concepts.

## 28. Final project quality review

Perform a final non-destructive audit.

Verify:

- README accuracy.
- Architecture diagrams.
- Actual implemented features.
- Test reports.
- Performance measurements.
- Public website.
- Live Playground.
- Security boundaries.
- Repository organization.
- Deployment status.
- Known limitations.

Correct inaccurate documentation.

Fix critical verified bugs if necessary.

Do not unnecessarily redesign the frontend or rewrite the working backend.

Preserve all previous work.

## 29. Final deliverables

Provide:

- Verified project capability matrix.
- Complete architecture guide.
- Codebase navigation guide.
- Complete request lifecycle walkthrough.
- Technical learning documentation.
- SQL practice questions.
- System design preparation.
- Interview question bank.
- Debugging exercises.
- Live coding exercises.
- Resume-ready project descriptions.
- LinkedIn project description.
- Project pitches.
- Live demo script.
- Mock interview framework.
- Knowledge tracker.
- Personalized revision schedule.
- Remaining technical limitations.
- Verified deployment URL if available.
- Verified GitHub repository URL if available.

## 30. Execution instructions

Start by auditing the complete existing InvoiceGuard repository.

Generate the verified capability matrix.

Create the learning roadmap.

Prepare the core interview documentation.

Then begin:

**Lesson 1 — Understanding InvoiceGuard from scratch: What business problem does it solve, what are its major engineering components, and what happens internally when a user submits an invoice?**

Explain in simple Hinglish.

Use actual source code and actual implementation evidence.

After the lesson, ask me five questions one at a time.

Evaluate my understanding before proceeding.

Do not merely generate documents and claim I have mastered the project.

The implementation phase is ending. The engineering understanding phase is beginning.

Your final objective is to make me capable of explaining, debugging, modifying and defending InvoiceGuard independently during a real Product Engineer interview.

Start now.