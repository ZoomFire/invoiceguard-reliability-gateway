# InvoiceGuard — Phase 8: Testing, Performance Engineering, Quality Assurance & Production Hardening

Continue working on our existing InvoiceGuard project.

Act as my:

- Principal Software Engineer
- Senior Quality Assurance Engineer
- Backend Performance Engineer
- Frontend Performance Engineer
- Site Reliability Engineer
- Application Security Engineer
- Database Performance Engineer
- Personal Technical Mentor

Your objective is to transform the existing InvoiceGuard application into a thoroughly tested, optimized, secure and deployment-ready product.

You will perform the implementation and testing, but you must teach me every important engineering concept in simple Hinglish.

I am preparing for the Marmin Product Engineer interview on December 17, 2026.

## 1. Recover and verify project context

Before making any changes:

- Inspect the complete existing repository.
- Review README and engineering documentation.
- Review learning notes.
- Review Git status and commit history.
- Verify Phase 0 through Phase 7.
- Inspect actual backend architecture.
- Inspect PostgreSQL models and migrations.
- Inspect provider integration.
- Inspect authentication and authorization.
- Inspect background worker architecture.
- Inspect retry and reconciliation workflows.
- Inspect webhook processing.
- Inspect the complete public website and product workspace.
- Review existing automated tests.
- Identify incomplete implementations and known limitations.

Do not assume previous phases are complete.

Do not ask me for previous prompt attachments when repository inspection is sufficient.

Save this specification as:

docs/phases/PHASE_08_REQUIREMENTS.md

## 2. Non-negotiable preservation requirements

Do not redesign the entire frontend.

Do not replace the existing premium visual identity.

Preserve:

- Existing public website.
- Existing product branding.
- Typography.
- Color palette.
- Layouts.
- Design system.
- Animations.
- Micro-interactions.
- Light and dark themes.
- Responsive behavior.
- Existing working features.
- Existing API contracts.
- Unrelated user changes.

Only modify visual components when fixing a verified usability, accessibility, responsiveness, performance or functional problem.

Do not introduce regressions while optimizing the application.

Do not remove functionality merely to make tests pass.

## 3. Mandatory Build and Learn methodology

For every important concept, explain:

1. What is it?
2. Why do we need it?
3. Simple real-life analogy.
4. How does it work internally?
5. How do real companies use it?
6. How are we using it in InvoiceGuard?
7. What happens if we do not use it?
8. Actual source code walkthrough.
9. Engineering tradeoffs.
10. Interview questions and answers.

Use Hinglish for explanations.

Use English for source code, comments and engineering documentation.

Provide exact source file paths and relevant line numbers.

Follow:

Learn → Implement → Execute → Measure → Understand → Optimize → Verify → Document.

Never fabricate test results, performance metrics or security findings.

## 4. Stage A — Establish a baseline

Before optimizing anything, measure the existing application.

Record:

- Backend test status.
- Frontend test status.
- End-to-end test status.
- Type checking results.
- Linting results.
- Backend startup status.
- Frontend production build status.
- Database migration status.
- Existing API response latency.
- Existing background job processing performance.
- Frontend bundle size.
- Browser console errors.
- Known accessibility issues.
- Known responsive design issues.
- Current security findings.

Create:

docs/BASELINE_REPORT.md

Record actual commands and observations.

Distinguish verified results from unavailable measurements.

Do not optimize without understanding the baseline.

Teach me why engineers measure before making changes.

## 5. Lesson 1 — Software testing fundamentals

Teach from absolute scratch:

- What is software testing?
- What is quality assurance?
- What is a software bug?
- What is a test case?
- Expected versus actual behavior.
- Assertions.
- Test suites.
- Test fixtures.
- Test isolation.
- Deterministic tests.
- Flaky tests.
- Regression testing.
- Positive testing.
- Negative testing.
- Boundary value testing.
- Equivalence partitioning.
- Smoke testing.
- Sanity testing.
- Acceptance testing.

Explain the testing pyramid.

Compare:

- Unit tests.
- Integration tests.
- Contract tests.
- Component tests.
- End-to-end tests.

Explain why having thousands of tests does not automatically mean that an application is reliable.

Use actual InvoiceGuard examples.

## 6. Lesson 2 — Backend testing with Pytest

Teach:

- Pytest.
- Test discovery.
- Assertions.
- Fixtures.
- Fixture scopes.
- Parametrized tests.
- Mocking.
- Monkeypatching.
- Test doubles.
- Stubs.
- Fakes.
- Dependency overrides.
- FastAPI TestClient.
- HTTPX test clients.
- Code coverage.

Explain which tests require a real database and which can safely use isolated test doubles.

Review the existing backend test architecture.

Improve it where necessary.

Do not duplicate tests without a clear benefit.

## 7. Backend unit testing

Review and test important business logic, including:

- Invoice request validation.
- Financial calculations.
- Decimal precision.
- Request fingerprint generation.
- Canonical JSON.
- Idempotency key validation.
- Provider response normalization.
- Provider error classification.
- Retry delay calculation.
- Jitter.
- Retry-After parsing.
- State transition validation.
- HMAC signature verification.
- Timestamp validation.
- API key verification.
- Permission checks.
- Sensitive data redaction.

Include boundary and invalid input cases.

Explain the purpose of every significant test.

## 8. PostgreSQL integration testing

Use an isolated PostgreSQL test database.

Test:

- Database connectivity.
- Database migrations.
- Persistent invoice creation.
- Invoice item relationships.
- Transaction rollback.
- Composite unique constraints.
- Idempotency records.
- Concurrent invoice submission.
- Atomic invoice and job creation.
- Job claiming.
- Job leases.
- Stale worker protection.
- Webhook event deduplication.
- Tenant isolation.
- Audit event persistence.
- Financial data precision.

Do not use SQLite as a substitute for PostgreSQL-specific concurrency or locking tests.

Ensure tests cannot accidentally target a production or important development database.

Explain database test isolation and cleanup.

## 9. Provider integration testing

Test the existing independent mock provider using actual local HTTP communication.

Cover:

- Successful invoice submission.
- Validation rejection.
- Timeout before acceptance.
- Timeout after acceptance.
- HTTP 429.
- HTTP 503.
- Malformed provider responses.
- Connection failure.
- Status lookup.
- Duplicate submission handling.
- Unsupported provider capabilities.

Verify actual provider-side database state.

Do not rely exclusively on mocked exceptions to prove external transaction behavior.

Never access real production tax infrastructure during testing.

## 10. Distributed system reliability testing

Teach:

- Fault injection.
- Chaos engineering.
- Failure domains.
- Recovery testing.
- Resilience testing.
- Graceful degradation.
- Recovery time objective.
- Recovery point objective.

Use controlled local experiments only.

Test:

- Worker unavailable.
- Worker crash before provider submission.
- Worker crash during provider communication.
- Worker crash after provider acceptance.
- Expired job leases.
- Multiple concurrent workers.
- Database temporarily unavailable.
- Provider temporarily unavailable.
- Retry exhaustion.
- Reconciliation failure.
- Manual-review workflows.

Prove that uncertain financial submissions are not blindly retried.

Verify local and provider-side invoice records after every critical experiment.

Clearly distinguish implemented guarantees from unverified assumptions.

## 11. Webhook testing

Verify:

- Valid signed events.
- Missing signatures.
- Invalid signatures.
- Modified payloads.
- Expired timestamps.
- Duplicate event delivery.
- Conflicting event identifiers.
- Out-of-order delivery.
- Concurrent event processing.
- Failed event persistence.
- Lost acknowledgements.
- Provider webhook retries.
- Concurrent webhook and reconciliation updates.

Verify actual state transitions and database records.

Ensure confirmed invoice states cannot incorrectly regress.

## 12. Authentication and authorization testing

Create at least two isolated synthetic tenants.

Test:

- Valid API keys.
- Missing credentials.
- Invalid credentials.
- Revoked credentials.
- Expired credentials.
- Insufficient permissions.
- Unauthorized invoice access.
- Unauthorized job access.
- Unauthorized webhook access.
- Unauthorized audit log access.
- Cross-tenant idempotency replay.
- Unauthorized recovery operations.
- Unauthorized simulation controls.

Verify that protected information is not leaked through response bodies, logs, metrics or error messages.

## 13. Frontend quality assurance

Inspect the actual complete website in a browser.

Review every major public page:

- Home.
- Product.
- Features.
- How It Works.
- Live Playground.
- Developer Portal.
- Documentation.
- Security.
- About.

Review every implemented workspace page:

- Overview.
- Invoice Explorer.
- Invoice Submission.
- Invoice Details.
- Processing Jobs.
- Webhooks.
- Recovery Center.
- Audit Logs.
- Settings where supported.

For every page, verify:

- Visual consistency.
- Typography.
- Spacing.
- Alignment.
- Functional navigation.
- Button behavior.
- Loading states.
- Empty states.
- Error states.
- Success feedback.
- Form validation.
- Keyboard navigation.
- Responsive behavior.
- Theme consistency.
- Browser console errors.

Preserve the existing premium design.

Do not make arbitrary visual changes.

## 14. Complete interaction audit

Inspect every implemented interactive element:

- Buttons.
- Links.
- Dropdowns.
- Tabs.
- Search fields.
- Filters.
- Pagination.
- Forms.
- Dialogs.
- Tooltips.
- Popovers.
- Theme switchers.
- Copy-code controls.
- Simulation controls.
- Recovery controls.
- Mobile navigation.

Verify that every control performs its advertised action.

Remove misleading placeholder interactions or clearly communicate unsupported functionality.

Create:

docs/INTERACTION_AUDIT.md

Record:

- Page.
- Component.
- Expected behavior.
- Actual behavior.
- Test status.
- Problems identified.
- Fixes applied.
- Remaining limitations.

Do not mark an interaction as tested unless it was actually exercised.

## 15. Lesson 3 — Frontend testing

Teach:

- Vitest.
- React Testing Library.
- Component tests.
- User-event testing.
- Mock API responses.
- Browser automation.
- Playwright.
- Browser contexts.
- Test selectors.
- Test isolation.
- End-to-end tests.
- Visual regression testing.

Explain why tests should generally verify user-visible behavior instead of depending unnecessarily on internal component implementation.

Use our actual React application.

## 16. Frontend component tests

Implement or improve tests for:

- Navigation.
- Buttons.
- Dialogs.
- Invoice tables.
- Invoice forms.
- Search.
- Filters.
- Pagination.
- Status indicators.
- Error messages.
- Loading skeletons.
- Empty states.
- Theme switching.
- Authentication error handling.
- Authorization restrictions.
- Failure simulation controls.
- Transaction timelines.

Test important keyboard and focus interactions.

Do not create brittle tests that fail because of insignificant styling changes.

## 17. End-to-end browser tests

Use Playwright or the existing browser testing framework.

Verify actual critical user journeys.

### Journey A — First-time visitor

Open homepage → Explore product → Understand architecture → Open Live Playground.

### Journey B — Successful invoice processing

Open workspace → Submit synthetic invoice → Observe queued status → Observe worker processing → Verify final provider acceptance.

### Journey C — Duplicate protection

Submit invoice → Repeat submission using the same idempotency key → Verify existing invoice response → Verify database record count.

### Journey D — Failure recovery

Open Live Playground → Trigger timeout-after-acceptance → Observe uncertain state → Observe reconciliation → Verify final state.

### Journey E — Webhook processing

Trigger supported signed webhook scenario → Observe event persistence → Verify invoice state update.

### Journey F — Authorization

Attempt a restricted operation using insufficient permissions → Verify safe denial.

### Journey G — Responsive experience

Open website on mobile → Navigate pages → Submit synthetic invoice → Observe transaction status.

Use actual backend workflows for critical end-to-end tests.

Do not replace real backend interactions with fake browser responses for these scenarios.

## 18. Responsive design verification

Test representative viewport widths:

- 360px.
- 390px.
- 430px.
- 768px.
- 1024px.
- 1280px.
- 1440px.
- 1920px.

Check:

- Navigation.
- Sidebar.
- Hero section.
- Interactive architecture.
- Live Playground.
- Data tables.
- Forms.
- Dialogs.
- Charts.
- Documentation.
- Footer.
- Touch targets.
- Horizontal overflow.
- Text wrapping.
- Button alignment.
- Content clipping.

Verify both light and dark themes.

Capture and inspect actual browser screenshots where tooling permits.

Fix verified layout problems without disturbing unrelated design elements.

Save screenshots under:

docs/screenshots/phase-08/

## 19. Accessibility audit

Teach:

- Accessibility.
- Semantic HTML.
- ARIA.
- Screen readers.
- Keyboard navigation.
- Focus traps.
- Focus management.
- Color contrast.
- Reduced motion.
- Accessible labels.
- WCAG principles.

Use available accessibility tools, such as axe-core, where appropriate.

Verify:

- Keyboard-operable navigation.
- Accessible buttons.
- Form labels.
- Dialog focus management.
- Status announcements.
- Meaningful heading hierarchy.
- Color contrast.
- Reduced-motion preferences.
- Accessible error messages.

Fix high-priority accessibility problems.

Do not claim formal accessibility certification based on automated scanning alone.

## 20. Lesson 4 — Performance engineering fundamentals

Teach from scratch:

- What is performance engineering?
- Latency.
- Throughput.
- Response time.
- Requests per second.
- Average response time.
- Median.
- p50.
- p95.
- p99.
- Concurrent users.
- Error rate.
- Saturation.
- Bottlenecks.
- CPU utilization.
- Memory utilization.
- I/O wait.
- Network latency.
- Database contention.

Explain why average latency alone can hide important user experience problems.

Use actual InvoiceGuard measurements.

## 21. Lesson 5 — Load testing

Teach:

- Load testing.
- Stress testing.
- Spike testing.
- Soak testing.
- Capacity testing.
- Ramp-up.
- Think time.
- Virtual users.
- Workload distribution.
- Closed-loop versus open-loop workloads.

Explain the purpose of Locust.

Review existing load-testing scripts.

Create or improve reproducible Locust workloads.

Use synthetic invoice data and authorized local environments only.

Never run uncontrolled load tests against public websites or production systems.

## 22. Backend performance benchmarks

Measure representative workloads:

A. Health endpoint.

B. Invoice retrieval.

C. Invoice creation.

D. Invoice listing with pagination.

E. Concurrent requests using the same idempotency key.

F. Concurrent requests using distinct invoice references.

G. Background job processing.

H. Webhook event ingestion.

I. Mixed operational workloads.

Start with a small controlled load.

Increase concurrency gradually where the laptop and environment can safely support it.

Suggested concurrency levels:

- 1 user.
- 10 users.
- 25 users.
- 50 users.
- 100 users if safely supported.

These are test targets, not guaranteed system capacity.

Record:

- Test duration.
- Number of requests.
- Requests per second.
- Average latency.
- p50 latency.
- p95 latency.
- p99 latency where statistically meaningful.
- Unexpected error rate.
- Expected conflict responses.
- CPU utilization where measurable.
- Memory utilization where measurable.
- Database connection usage.
- Queue backlog.

Use repeatable test configurations.

Do not invent numbers.

Stop or reduce the workload if resource consumption becomes unsafe.

## 23. Verify financial correctness under load

Performance alone is not sufficient.

During controlled concurrent testing, verify:

- Number of submitted requests.
- Number of unique business invoices.
- Number of committed invoice records.
- Number of committed processing jobs.
- Number of idempotent replays.
- Number of provider-side records.
- Number of duplicate external records.
- Number of unexpected failures.

Ensure optimizations do not compromise:

- Financial accuracy.
- Idempotency.
- Transaction consistency.
- Tenant isolation.
- Webhook deduplication.
- State transition correctness.
- Safe reconciliation.

Explain why a fast but financially incorrect system is unacceptable.

## 24. Database performance optimization

Teach:

- Database indexes.
- Sequential scans.
- Index scans.
- Query execution plans.
- EXPLAIN ANALYZE.
- Composite indexes.
- Partial indexes.
- Query selectivity.
- Database statistics.
- Connection pooling.
- N+1 queries.
- Query optimization.
- Transaction duration.
- Lock contention.

Inspect actual slow or expensive queries.

Analyze:

- Invoice listing.
- Invoice status filtering.
- Job claiming.
- Pending job retrieval.
- Webhook event queries.
- Audit event queries.
- Metrics aggregation.

Use controlled synthetic datasets where required.

Identify justified improvements.

Do not create indexes indiscriminately.

Measure performance before and after each meaningful optimization.

Preserve database constraints and data integrity.

Use Alembic migrations for schema changes.

## 25. Worker performance optimization

Review:

- Job polling frequency.
- Worker concurrency.
- Database connection usage.
- Job claim batch size.
- External HTTP client reuse.
- Retry scheduling.
- Reconciliation scheduling.
- Lock duration.
- Lease configuration.
- Graceful shutdown.

Identify actual inefficiencies.

Compare one-worker and multi-worker configurations where practical.

Measure:

- Jobs processed per second.
- Queue processing latency.
- Oldest pending job age.
- Provider response latency.
- Retry processing behavior.
- Reconciliation success.
- Database contention.

Do not introduce unsafe parallelism.

Preserve reliable external submission handling.

## 26. Frontend performance optimization

Teach:

- Core Web Vitals.
- Largest Contentful Paint.
- Interaction to Next Paint.
- Cumulative Layout Shift.
- JavaScript bundle size.
- Tree shaking.
- Code splitting.
- Lazy loading.
- Browser caching.
- Network waterfalls.
- Rendering performance.
- Long tasks.
- Layout thrashing.
- Unnecessary re-renders.

Inspect actual frontend production build.

Measure where tooling permits:

- JavaScript bundle size.
- CSS bundle size.
- Initial loading behavior.
- Network request count.
- Route loading behavior.
- Rendering performance.
- Lighthouse results.

Distinguish lab measurements from real-user field metrics.

Optimize where justified:

- Route-based code splitting.
- Lazy-loaded heavy components.
- Efficient image formats.
- Optimized SVG assets.
- Font loading.
- Query caching.
- Debounced search.
- Server-side pagination.
- Reduced unnecessary requests.
- Efficient component rendering.

Preserve premium visual quality and purposeful animations.

Do not remove meaningful interactions simply to improve a synthetic performance score.

## 27. Backend observability

Teach:

- Logging.
- Metrics.
- Traces.
- Structured logs.
- Correlation IDs.
- Counters.
- Gauges.
- Histograms.
- Monitoring.
- Alerting.
- Service-level indicators.
- Service-level objectives.
- Service-level agreements.
- Error budgets.

Review existing observability.

Verify useful signals for:

- API requests.
- API errors.
- Provider communication.
- Queue depth.
- Worker health.
- Retry attempts.
- Reconciliation attempts.
- Failed jobs.
- Webhook failures.
- Authentication failures.

Ensure metrics represent actual behavior.

Avoid sensitive information leakage and uncontrolled high-cardinality metrics.

Do not introduce unnecessary observability infrastructure for the initial MVP.

## 28. Production security hardening

Review:

- Authentication.
- Authorization.
- Tenant isolation.
- Input validation.
- API request limits.
- Pagination limits.
- Rate limiting.
- CORS.
- CSRF where relevant.
- SQL injection prevention.
- SSRF prevention.
- Browser security.
- Secret management.
- Log redaction.
- Public demo isolation.
- Administrative endpoint protection.

Verify that production mode cannot accidentally enable unsafe local development features.

Ensure simulation endpoints cannot access real financial providers.

Check public frontend bundles for embedded credentials.

Check environment files and Git history for accidental secret exposure without printing sensitive values.

If an actual secret is discovered, report its location safely and recommend rotation.

## 29. Dependency and static analysis

Use available appropriate tools:

Backend:

- Ruff.
- Pyright.
- Pytest.
- pip-audit.
- Bandit where justified.

Frontend:

- TypeScript type checking.
- ESLint.
- npm audit.
- Frontend test runner.
- Production build.

Explain each tool and its limitations.

Distinguish confirmed vulnerabilities from potential issues and false positives.

Do not blindly execute destructive dependency upgrades.

Do not use forced upgrades merely to suppress warnings.

Verify compatibility and run regression tests after dependency changes.

Do not disable type checking or lint rules to hide implementation issues.

## 30. Resource usage and stability

Review the application's behavior during normal local execution.

Check for:

- Unclosed database sessions.
- Unclosed HTTP clients.
- Excessive background tasks.
- Unnecessary polling.
- Unbounded memory growth.
- Repeated timers.
- Excessive logs.
- Connection pool exhaustion.
- Improper resource cleanup.
- Shutdown problems.

Fix verified resource management issues.

Use bounded local experiments.

Do not consume unnecessary storage, CPU or memory on my Windows laptop.

## 31. Production configuration review

Review:

- Development configuration.
- Test configuration.
- Production configuration.
- Environment variables.
- Database connection settings.
- Worker settings.
- Provider mode.
- Authentication settings.
- CORS settings.
- Logging settings.
- Request limits.
- Health checks.
- Readiness checks.

Verify that required production secrets cannot silently fall back to insecure defaults.

Ensure production configuration fails safely when essential settings are missing.

Prepare the application for Phase 9 deployment.

Do not deploy to paid infrastructure or purchase services during this phase.

## 32. Database migration verification

Verify migrations against a fresh isolated PostgreSQL database.

Test:

- Clean database initialization.
- Migration to current revision.
- Migration history.
- Required tables.
- Required indexes.
- Required constraints.
- Application compatibility.

Where safe and appropriate, test migration reversal in a disposable environment.

Never downgrade or delete important existing data.

Explain why migration verification is necessary before deployment.

## 33. Production build verification

Execute the actual backend and frontend production preparation commands.

Verify:

- Backend dependencies install correctly.
- Frontend dependencies install correctly.
- TypeScript compilation succeeds.
- Frontend production build succeeds.
- Required static assets are present.
- Environment configuration works.
- API integration works with the built frontend.
- Application startup works.
- Health and readiness endpoints behave correctly.

Test the production frontend build, not only the development server.

Identify remaining deployment prerequisites.

Do not claim live deployment has succeeded unless a real deployment is performed and verified.

## 34. Before-and-after optimization report

Create a measurable comparison using actual results.

Include:

- API latency before and after.
- p95 latency before and after.
- Throughput before and after.
- Unexpected error rate.
- Database query performance.
- Queue processing performance.
- Frontend bundle size.
- Browser performance observations.
- Automated test results.
- Accessibility findings.
- Security findings.

For every optimization, explain:

1. Original problem.
2. Root cause.
3. Change implemented.
4. Why the change works.
5. Actual measured improvement or regression.
6. Tradeoffs.
7. Remaining limitations.

Use comparable test conditions.

If an optimization produces no measurable improvement, report that honestly.

## 35. Practical learning exercises for me

Provide exercises I can execute independently.

Exercise 1:

Run a single backend unit test and explain its assertions.

Exercise 2:

Run a PostgreSQL integration test and inspect database changes.

Exercise 3:

Execute a controlled duplicate-submission concurrency test.

Exercise 4:

Run a small Locust workload and interpret the latency report.

Exercise 5:

Compare average latency with p95 latency.

Exercise 6:

Use EXPLAIN ANALYZE on an invoice query.

Exercise 7:

Inspect the website using browser developer tools.

Exercise 8:

Execute an end-to-end Playwright test.

Exercise 9:

Interpret a frontend performance report.

Exercise 10:

Investigate a controlled worker failure using logs and correlation IDs.

Provide actual PowerShell-compatible commands where appropriate.

Explain expected behavior and ask me to interpret observed results.

## 36. Engineering documentation

Create or update:

- docs/BASELINE_REPORT.md
- docs/TEST_STRATEGY.md
- docs/TEST_REPORT.md
- docs/PERFORMANCE_REPORT.md
- docs/LOAD_TEST_REPORT.md
- docs/DATABASE_OPTIMIZATION.md
- docs/FRONTEND_PERFORMANCE.md
- docs/INTERACTION_AUDIT.md
- docs/RESPONSIVE_AUDIT.md
- docs/ACCESSIBILITY.md
- docs/SECURITY_REVIEW.md
- docs/PRODUCTION_READINESS.md
- docs/KNOWN_LIMITATIONS.md
- docs/DECISIONS.md

Include:

- Actual test commands.
- Actual test results.
- Actual performance measurements.
- Test configurations.
- Hardware and environment details.
- Before-and-after comparisons.
- Root cause analysis.
- Screenshots where available.
- Security findings.
- Remaining risks.
- Deployment prerequisites.

## 37. Learning documentation

Create or update:

- learning/10-testing-and-performance.md
- learning/13-interview-questions.md
- learning/14-debugging-journal.md
- learning/15-technical-glossary.md
- learning/16-learning-progress.md
- learning/17-code-walkthrough.md
- learning/18-revision-cheatsheet.md

Include:

- Simple Hinglish explanations.
- Real-life analogies.
- Actual code examples.
- Actual benchmark results.
- Debugging techniques.
- Performance engineering concepts.
- Common mistakes.
- Interview questions.
- Revision notes.

Track implementation completion separately from my demonstrated understanding.

## 38. Git hygiene

Before committing:

- Review Git status.
- Review actual code differences.
- Run relevant tests.
- Verify migrations.
- Execute type checking.
- Execute linting.
- Verify production build.
- Check for exposed secrets.
- Explain significant changes.

Create meaningful conventional commits.

Suggested commit themes:

- test: expand backend reliability coverage
- test: add critical browser workflows
- fix: resolve verified responsive layout issues
- perf: optimize measured database bottlenecks
- perf: improve frontend loading performance
- security: harden production configuration
- docs: publish verified performance and test results

Only create commits for actual completed changes.

Do not overwrite unrelated user work.

Do not use destructive Git commands.

## 39. Marmin interview preparation

Prepare 30 relevant interview questions with professional English answers and Hinglish explanations.

Cover:

- Unit testing versus integration testing.
- End-to-end testing.
- Regression testing.
- What is a test fixture?
- What is mocking?
- What is code coverage?
- What is a flaky test?
- How do you test distributed systems?
- How do you test financial transaction correctness?
- How do you test concurrent requests?
- What is load testing?
- Load testing versus stress testing.
- What is throughput?
- What is latency?
- What is p95 latency?
- Why can average latency be misleading?
- What is a performance bottleneck?
- How do you optimize database queries?
- What is EXPLAIN ANALYZE?
- What is connection pooling?
- How do you investigate a slow API?
- How do you measure frontend performance?
- What are Core Web Vitals?
- What is code splitting?
- What is observability?
- Logs versus metrics versus traces.
- What is an SLO?
- How do you test worker crash recovery?
- How do you verify security before deployment?
- How did you test and optimize InvoiceGuard?

Use verified project results in the answers.

Never include invented performance statistics.

## 40. Knowledge checkpoint

Ask me seven questions, one at a time.

Cover:

1. Unit tests versus integration tests.
2. Why PostgreSQL-specific behavior requires real PostgreSQL testing.
3. Average latency versus p95 latency.
4. How to investigate a slow backend API.
5. How database indexes affect read and write performance.
6. How to prove that duplicate protection still works under load.
7. How to verify that an application is ready for deployment.

Evaluate my reasoning.

Correct misunderstandings using our actual implementation.

## 41. Final production-readiness assessment

Create a release readiness checklist.

Classify findings as:

- PASS.
- FAIL.
- BLOCKED.
- NOT APPLICABLE.

Evaluate:

- Core backend functionality.
- Financial correctness.
- Database migrations.
- Idempotency.
- Worker reliability.
- Retry safety.
- Reconciliation.
- Webhook security.
- Authentication.
- Tenant isolation.
- Public website quality.
- Workspace functionality.
- Live Playground.
- Responsive design.
- Accessibility.
- Type checking.
- Automated tests.
- Performance.
- Production build.
- Secret management.
- Production configuration.

Separate critical release blockers from noncritical future improvements.

Do not mark the application as production-ready if critical correctness or security issues remain.

Distinguish portfolio-demo readiness from enterprise financial production readiness.

## 42. Phase completion report

Provide:

- Phase 8 implementation status.
- Initial baseline.
- Bugs discovered.
- Bugs fixed.
- Files created and modified.
- Actual backend test results.
- Actual frontend test results.
- Actual end-to-end test results.
- Actual load-test results.
- Actual latency and throughput measurements.
- Database optimization results.
- Frontend performance results.
- Responsive verification results.
- Accessibility findings.
- Security findings.
- Production build status.
- Git commit summary.
- Remaining limitations.
- Deployment readiness assessment.
- Phase 9 prerequisites.
- My learning progress.

Provide concise executive findings first, followed by detailed technical evidence.

## 43. Execution instructions

Start by auditing the existing repository.

Implement and verify incrementally in this order:

Stage A: Baseline measurement.

Stage B: Backend unit and integration tests.

Stage C: Financial correctness and concurrency testing.

Stage D: Distributed system failure testing.

Stage E: Authentication and webhook security testing.

Stage F: Complete website interaction audit.

Stage G: Responsive and accessibility verification.

Stage H: End-to-end browser testing.

Stage I: Controlled load testing.

Stage J: Database and worker optimization.

Stage K: Frontend performance optimization.

Stage L: Production security hardening.

Stage M: Final regression testing.

Stage N: Production build verification.

Stage O: Documentation and release readiness assessment.

Prioritize critical correctness, security and functional problems before cosmetic or minor performance improvements.

Do not spend the entire session generating documentation without executing actual tests.

Do not redesign existing working frontend pages unnecessarily.

Complete actual verification and optimization.

Do not proceed to Phase 9 until requested.

Begin with:

**Lesson 1 — What is software testing, why does a working application still need automated tests, and how can we prove that InvoiceGuard remains correct when thousands of requests or unexpected failures occur?**

Start now.