# InvoiceGuard — Phase 9: Docker, DevOps, CI/CD & Live Cloud Deployment

Continue working on our existing InvoiceGuard project.

Act as my:

- Principal DevOps Engineer
- Cloud Solutions Architect
- Senior Backend Engineer
- Senior Full-Stack Engineer
- Site Reliability Engineer
- Infrastructure Security Engineer
- Release Engineer
- Personal Technical Mentor

Your objective is to deploy our complete InvoiceGuard application to a publicly accessible cloud environment.

You will perform the implementation, infrastructure configuration, testing and deployment, but you must teach me every important engineering concept from scratch in simple Hinglish.

I am preparing for a Product Engineer interview at Marmin on December 17, 2026.

The final deliverable should be a professional, publicly accessible, functional portfolio product with a verified deployment URL.

## 1. Recover and verify project context

Before making any changes:

- Inspect the complete existing repository.
- Review README and engineering documentation.
- Review learning notes.
- Review Git status and commit history.
- Verify Phase 0 through Phase 8.
- Read the existing production readiness report.
- Review actual automated test results.
- Inspect existing Docker configurations.
- Inspect existing CI/CD configurations.
- Inspect backend architecture.
- Inspect frontend production build configuration.
- Inspect PostgreSQL migrations.
- Inspect background worker architecture.
- Inspect independent mock provider architecture.
- Inspect authentication and demo isolation.
- Identify deployment blockers.

Do not assume previous phases are complete.

Do not ask me for previous prompt attachments when repository inspection is sufficient.

Do not restart the project from scratch.

Save this specification as:

docs/phases/PHASE_09_REQUIREMENTS.md

## 2. Preserve the existing premium frontend

Do not redesign the website.

Preserve:

- Premium public landing page.
- Original branding.
- Product pages.
- Interactive architecture explorer.
- Live Playground.
- Developer portal.
- Operational workspace.
- Existing typography.
- Existing animations.
- Micro-interactions.
- Light and dark themes.
- Responsive layouts.
- Existing backend functionality.
- Existing API contracts.

Only modify existing functionality where necessary to fix verified deployment, security, performance or compatibility issues.

The deployed website must retain the same polished experience as the local application.

## 3. Mandatory Build and Learn methodology

For every important concept, explain:

1. What is it?
2. Why do we need it?
3. Simple real-life analogy.
4. How does it work internally?
5. How do real companies use it?
6. How are we using it in InvoiceGuard?
7. What happens without it?
8. Actual configuration or code walkthrough.
9. Engineering tradeoffs.
10. Interview questions and answers.

Use simple Hinglish for concept explanations.

Use English for source code, configuration files, comments and technical documentation.

Provide exact file paths and relevant line numbers.

Follow:

Learn → Implement → Execute → Verify → Understand → Document.

Teach incrementally while deploying.

Do not spend the entire session explaining theory before starting implementation.

## 4. Lesson 1 — What happens when software is deployed?

Teach from absolute scratch:

- What is localhost?
- What is a server?
- What is deployment?
- What is hosting?
- Development environment.
- Test environment.
- Staging environment.
- Production environment.
- Public IP address.
- Private IP address.
- Ports.
- DNS.
- Domain names.
- Subdomains.
- HTTP and HTTPS.
- TLS certificates.
- Reverse proxies.
- Firewalls.
- Load balancers.

Explain why an application running on my laptop is not automatically accessible to other internet users.

Explain what happens when a user opens our deployed InvoiceGuard URL.

Trace:

Browser → DNS → Cloud Hosting → HTTPS → Reverse Proxy → Frontend → Backend → PostgreSQL → Background Worker.

Use diagrams and real project examples.

## 5. Lesson 2 — Cloud computing

Teach:

- What is cloud computing?
- On-premises infrastructure.
- Virtual machines.
- Physical servers.
- Infrastructure as a Service.
- Platform as a Service.
- Software as a Service.
- Serverless computing.
- Managed services.
- Managed databases.
- Cloud regions.
- Availability zones.
- Persistent storage.
- Ephemeral storage.
- Horizontal scaling.
- Vertical scaling.
- Auto-scaling.
- Shared responsibility model.

Compare suitable hosting approaches, including:

- Render.
- Railway.
- Vercel.
- Cloudflare.
- Fly.io.
- AWS.
- Google Cloud.
- Azure.

Explain which services are suitable for static frontends, persistent APIs, managed PostgreSQL and continuously running workers.

Do not assume all platforms support background processing equally.

## 6. Research current hosting options

Research current official hosting documentation and pricing before selecting infrastructure.

Our priority is:

- Free or minimum-cost deployment.
- Public HTTPS URL.
- Reliable portfolio demonstration.
- PostgreSQL persistence.
- Support for background processing.
- Secure environment variables.
- Simple GitHub integration.
- Minimal operational complexity.

Evaluate Render as the initial candidate.

Compare alternatives if Render's current restrictions prevent the complete application from functioning.

Verify:

- Free-tier availability.
- Compute limits.
- Database limits.
- Database expiration policies.
- Service suspension policies.
- Cold starts.
- Background worker availability.
- Persistent storage.
- Network restrictions.
- Build limits.
- Monthly costs.
- Required payment methods.

Record official source URLs and verification dates.

Create:

docs/HOSTING_COMPARISON.md

Do not assume free tiers or pricing remain unchanged.

Do not purchase infrastructure, activate billing or enter payment information without my explicit approval.

## 7. Select the deployment architecture

Consider these alternatives.

### Architecture A — Single cloud service

- React production build served by the backend or suitable static server.
- FastAPI backend.
- Managed PostgreSQL.
- Application-managed worker where operationally supported.
- Independent mock provider component.

Advantages:

- Lower infrastructure complexity.
- Potentially lower hosting cost.
- Simpler same-origin browser security.

Limitations:

- Shared resource usage.
- Service suspension may pause processing.
- More careful process lifecycle management.

### Architecture B — Separate services

- Dedicated frontend hosting.
- Dedicated FastAPI service.
- Managed PostgreSQL.
- Dedicated background worker.
- Independent mock provider service.

Advantages:

- Better separation of responsibilities.
- Independent scaling.
- More reliable continuous processing.

Limitations:

- Additional cost.
- More deployment configuration.
- More networking and security considerations.

Select the simplest architecture that actually supports our product requirements.

Do not sacrifice financial correctness, tenant isolation or reliable state persistence to reduce cost.

Clearly distinguish a portfolio deployment from production-grade enterprise infrastructure.

Document the decision in:

docs/DEPLOYMENT_ARCHITECTURE.md

## 8. Lesson 3 — Docker fundamentals

Teach from absolute scratch:

- What is Docker?
- Why containers exist.
- Virtual machines versus containers.
- Docker Engine.
- Docker Desktop.
- Docker daemon.
- Docker CLI.
- Docker image.
- Docker container.
- Docker registry.
- Docker Hub.
- Dockerfile.
- Image layers.
- Build context.
- Container filesystem.
- Port mapping.
- Container networking.
- Volumes.
- Bind mounts.
- Environment variables.
- Container isolation.

Explain the difference between:

- Source code.
- Docker image.
- Running container.

Use our actual InvoiceGuard application.

Show what happens when we build a Docker image and start a container.

Inspect my Windows environment and existing Docker installation.

Do not modify global Windows security settings.

Do not install unnecessary software.

If administrator access or manual Docker Desktop configuration is required, provide exact instructions.

## 9. Create production Docker configurations

Inspect existing Dockerfiles before creating new ones.

Implement appropriate production Docker configurations for:

- FastAPI backend.
- React frontend build.
- Background worker.
- Independent mock provider where necessary.

Use multi-stage builds where beneficial.

Explain important Dockerfile instructions:

- FROM.
- WORKDIR.
- COPY.
- RUN.
- ENV.
- EXPOSE.
- USER.
- CMD.
- ENTRYPOINT.
- HEALTHCHECK.

Requirements:

- Compatible dependency versions.
- Reproducible installation.
- Appropriate base images.
- Non-root runtime user where practical.
- Minimal unnecessary dependencies.
- Efficient build caching.
- Correct signal handling.
- Graceful shutdown.
- Appropriate health checks.
- No embedded secrets.
- No unnecessary development dependencies in production images.

Create or improve:

- Dockerfile.
- .dockerignore.
- Additional service Dockerfiles where justified.

Explain every important line in Hinglish.

Build actual images and record their sizes.

Do not claim container builds succeed unless executed.

## 10. Lesson 4 — Docker Compose

Teach:

- What is Docker Compose?
- Multi-container applications.
- Services.
- Networks.
- Volumes.
- Service discovery.
- Container DNS.
- Dependency ordering.
- Health checks.
- Environment configuration.

Create or improve docker-compose.yml.

Support the existing architecture:

- Backend.
- Frontend or combined application.
- PostgreSQL.
- Worker.
- Mock provider.

Ensure:

- Persistent PostgreSQL storage.
- Isolated development configuration.
- Safe database initialization.
- Correct service networking.
- Appropriate startup dependencies.
- Health-based readiness where supported.
- Graceful shutdown.
- Environment-based credentials.

Explain why localhost inside a container refers to that container rather than another service.

Demonstrate communication between containers using service names.

Never delete existing important volumes.

## 11. Verify the complete containerized application

Execute actual Docker build and startup commands where supported.

Verify:

- Backend container starts.
- Frontend production build works.
- PostgreSQL becomes ready.
- Database migrations succeed.
- Background worker starts.
- Mock provider starts.
- Services communicate correctly.
- Health checks succeed.
- API documentation loads.
- Website renders correctly.
- Authentication works.
- Demo isolation works.

Execute critical invoice workflows through the containerized application.

Demonstrate:

- Successful invoice submission.
- Duplicate request protection.
- Durable job processing.
- Timeout reconciliation.
- Signed webhook processing.

Inspect actual container logs.

Demonstrate container restart and persistent database behavior.

Record failures and their fixes.

## 12. Lesson 5 — Git and GitHub engineering workflow

Teach:

- Git repository.
- Working directory.
- Staging area.
- Commit.
- Branch.
- Remote repository.
- Origin.
- Push.
- Pull.
- Fetch.
- Merge.
- Pull request.
- Merge conflicts.
- Git tags.
- Releases.
- Conventional commits.
- Branch protection.
- Code review.
- GitHub repository settings.

Review our existing Git history.

Preserve existing commits and unrelated user modifications.

Do not rewrite Git history unnecessarily.

Do not use destructive Git commands.

Ensure the repository contains a meaningful engineering history.

## 13. Prepare the GitHub repository

Review:

- Repository name.
- README.
- Repository description.
- Source code organization.
- Architecture documentation.
- Learning documentation.
- Screenshots.
- License where appropriate.
- .gitignore.
- .env.example.
- Contribution instructions where useful.
- Deployment instructions.
- Test documentation.
- Known limitations.

Inspect all files for sensitive data before publishing.

Check for:

- API keys.
- Database URLs containing credentials.
- Webhook secrets.
- Provider credentials.
- Private financial data.
- Real customer information.
- Personal information.
- Local environment files.
- Large unnecessary artifacts.

Do not expose secrets in the output.

Do not automatically change an existing repository's visibility.

If a new public repository is required, obtain my approval before publishing.

Use an existing authenticated GitHub session where available.

Never invent repository URLs or authentication results.

## 14. Improve the README for engineering recruiters

Create a professional README containing:

- Project name and concise description.
- Problem statement.
- Target users.
- Verified live deployment URL after deployment.
- Actual website screenshots.
- Feature overview.
- Architecture diagram.
- Technology stack.
- Invoice processing lifecycle.
- Idempotency architecture.
- Background worker architecture.
- Retry and reconciliation strategy.
- Webhook security.
- Tenant isolation.
- Actual test results.
- Actual performance measurements.
- Local setup instructions.
- Docker instructions.
- API documentation.
- Demo instructions.
- Known limitations.
- Future improvements.

Clearly state that InvoiceGuard is an independent portfolio project inspired by general e-invoicing integration challenges.

Clearly identify mock provider behavior.

Do not claim affiliation with Marmin.

Do not fabricate production users, reliability percentages, performance statistics or regulatory certifications.

## 15. Lesson 6 — CI/CD fundamentals

Teach from scratch:

- Continuous integration.
- Continuous delivery.
- Continuous deployment.
- Build pipelines.
- Automated testing.
- Quality gates.
- Build artifacts.
- Deployment artifacts.
- Release pipelines.
- Pipeline stages.
- Build failures.
- Deployment failures.
- Rollbacks.
- Environment promotion.

Explain the difference between:

Manual workflow:

Write code → Manually test → Manually deploy.

Automated workflow:

Git push → Automated checks → Build → Approved deployment.

Explain why CI/CD is important in professional software engineering teams.

## 16. Lesson 7 — GitHub Actions

Teach:

- GitHub Actions.
- Workflows.
- Events.
- Jobs.
- Steps.
- Runners.
- Actions.
- YAML.
- Environment variables.
- GitHub Secrets.
- Artifacts.
- Dependency caching.
- Service containers.
- Job dependencies.
- Workflow permissions.

Explain the structure of a workflow file.

Create or improve:

.github/workflows/ci.yml

Include appropriate stages for:

### Backend quality checks

- Dependency installation.
- Ruff or existing linting.
- Pyright where configured.
- Unit tests.
- PostgreSQL integration tests.
- Migration verification.

### Frontend quality checks

- Dependency installation.
- TypeScript type checking.
- ESLint or existing linting.
- Component tests.
- Production build.

### Critical integration checks

- Provider integration.
- Idempotency.
- Worker reliability.
- Webhook security.
- Critical end-to-end flows where supported.

Use official and appropriately trusted actions.

Use minimal workflow permissions.

Do not expose deployment secrets to untrusted pull requests.

Do not bypass failing checks merely to obtain a green pipeline.

## 17. Implement deployment automation

Determine the selected hosting provider's supported deployment mechanisms.

Use one appropriate approach:

- Git-based automatic deployment with required CI checks.
- Provider deployment hooks.
- GitHub Actions deployment workflow.
- Container registry-based deployment.

Do not create conflicting deployment mechanisms.

If deployment depends on successful CI checks, ensure a failing test prevents unsafe release promotion.

Protect production credentials.

Use GitHub environment protections where appropriate.

Teach:

- Deployment triggers.
- Build stages.
- Deployment secrets.
- Release promotion.
- Deployment history.
- Rollback strategy.

Create necessary deployment configuration files.

Do not trigger unauthorized paid infrastructure.

## 18. Lesson 8 — Managed PostgreSQL

Teach:

- What is a managed database?
- Database hosting.
- Database connection URLs.
- Database authentication.
- Private networking.
- Public networking.
- TLS database connections.
- Connection limits.
- Connection pooling.
- Database backups.
- Point-in-time recovery.
- Database migration.
- Database availability.
- Storage persistence.

Provision or connect to an authorized managed PostgreSQL instance.

Verify current hosting limits and expiration policies.

Use environment variables for database credentials.

Never commit credentials to Git.

Do not transfer important local financial data into a public demo database.

Seed only synthetic demo data.

Use separate development, test and deployed environments.

## 19. Production database migrations

Design a safe migration strategy.

Ensure:

- Alembic is the authoritative migration mechanism.
- Migrations execute against the correct database.
- Migration failures prevent unsafe application startup.
- Multiple service instances do not concurrently perform unsafe schema changes.
- Database credentials are protected.
- Existing data is not deleted.
- Required database constraints remain intact.

Prefer a dedicated migration or pre-deployment step where supported.

Explain how schema changes are coordinated with application releases.

Execute actual migrations in the deployment environment.

Verify the current migration revision.

Document the commands and results.

## 20. Production environment configuration

Create a clear configuration matrix for:

- Local development.
- Automated testing.
- Portfolio deployment.
- Future enterprise production deployment.

Review settings for:

- Application environment.
- Database URL.
- Provider mode.
- Provider base URL.
- Webhook secrets.
- Authentication.
- Allowed origins.
- Public application URL.
- Worker configuration.
- Worker leases.
- Queue limits.
- Retry policies.
- Logging.
- Request limits.
- Demo session limits.

Ensure the publicly accessible deployment cannot accidentally enable real financial provider submission.

Use mock-provider mode for public demonstrations.

Fail safely when required secrets are missing.

Do not silently fall back to insecure production defaults.

## 21. Public demo security

The deployed portfolio website must allow interviewers to explore the product safely.

Implement or verify:

- Isolated synthetic demo sessions.
- Narrowly scoped demo permissions.
- Tenant separation.
- Request quotas.
- Simulation limits.
- Protected administrative operations.
- Safe recovery actions.
- Restricted provider destinations.
- No production credentials.
- No real tax authority submissions.
- No sensitive customer information.

Do not expose privileged API keys in browser JavaScript.

Do not provide public users with unrestricted administrative access.

Ensure one visitor cannot view another visitor's private demo session data.

If safe interactive public access cannot be provided within hosting constraints, clearly distinguish public read-only functionality from authenticated or local interactive functionality.

Never conceal these limitations.

## 22. Deploy the premium frontend

Deploy the actual production React build.

Verify:

- Homepage.
- Public product pages.
- Feature pages.
- How It Works.
- Interactive architecture explorer.
- Developer portal.
- Live Playground.
- Workspace access.
- Light and dark themes.
- Mobile navigation.
- Static assets.
- Fonts.
- Favicon.
- Page metadata.

Ensure single-page application routes work when directly opened or refreshed.

Configure appropriate API routing.

Do not leave localhost API URLs in the deployed frontend.

Verify that production browser requests reach the correct deployed backend.

Inspect the actual public website in a browser.

Do not claim deployment success based only on a successful build.

## 23. Deploy the FastAPI backend

Configure appropriate production startup commands.

Verify:

- Application binds to the correct hosting port.
- Database connectivity.
- Environment configuration.
- Authentication.
- API routes.
- OpenAPI generation.
- Health checks.
- Readiness checks.
- Structured logging.
- Graceful shutdown.
- Request limits.
- Error handling.

Configure HTTPS through the hosting platform or a suitable reverse proxy.

Do not expose internal ports unnecessarily.

Verify:

- GET /health
- GET /ready
- Appropriate public API documentation
- Authorized invoice submission
- Authorized invoice retrieval

Use actual deployed endpoints and synthetic test data.

## 24. Deploy background processing

This is a critical requirement.

Ensure invoice processing does not silently stop after deployment.

Evaluate whether the hosting provider supports:

- Dedicated background workers.
- Long-running processes.
- Scheduled jobs.
- Service suspension.
- Process restarts.
- Persistent database access.

Prefer a dedicated worker when available within the approved budget.

If using an application-managed worker for the portfolio demo:

- Ensure correct application lifespan management.
- Ensure only intended worker instances start.
- Preserve safe concurrent job claiming.
- Preserve PostgreSQL-backed durable state.
- Verify restart recovery.
- Document hosting suspension limitations.
- Do not claim continuous background processing while the service is suspended.

If free hosting cannot reliably support the architecture, propose a verified alternative or clearly explain the limitation.

Never replace actual workers with fake frontend status transitions.

## 25. Deploy the independent mock provider

Preserve independent provider persistence and failure semantics.

Ensure:

- Provider state persists where required.
- Timeout-after-acceptance remains realistic.
- Provider status lookup works.
- Signed webhook delivery works.
- Failure simulation remains restricted.
- The mock provider cannot submit real financial transactions.

Use a separate service or an appropriately isolated component based on the approved deployment architecture.

If the provider shares a physical PostgreSQL instance, preserve separate transactional boundaries and appropriate logical isolation.

Do not use ephemeral filesystem storage for provider records required across restarts.

## 26. Lesson 9 — Networking and reverse proxies

Teach:

- Forward proxy.
- Reverse proxy.
- API gateway.
- Load balancer.
- TLS termination.
- Same-origin requests.
- Cross-origin requests.
- CORS.
- DNS records.
- A records.
- CNAME records.
- Health check routing.
- Static file serving.
- SPA routing.
- HTTP security headers.

Explain our actual deployment networking.

If the frontend and backend use separate origins, configure CORS explicitly.

If using a same-origin deployment, explain why it simplifies browser communication.

Do not add unnecessary Nginx infrastructure if the hosting platform already provides appropriate routing.

Do not purchase a custom domain.

Use a verified platform-provided HTTPS subdomain initially.

## 27. Lesson 10 — Production monitoring

Teach:

- Application logs.
- Infrastructure logs.
- Request logs.
- Structured logging.
- Metrics.
- Distributed tracing.
- Health checks.
- Readiness checks.
- Worker heartbeats.
- Uptime monitoring.
- Alerting.
- Error tracking.
- Incident response.

Verify useful monitoring for:

- Backend availability.
- Database connectivity.
- Worker status.
- Queue backlog.
- Provider failures.
- Retry attempts.
- Reconciliation.
- Webhook failures.
- Authentication failures.

Use existing application metrics and available hosting logs.

Do not introduce expensive observability services unnecessarily.

Document which operational signals are available and which remain future improvements.

Never expose secrets or sensitive invoice information in logs.

## 28. Lesson 11 — Deployment failures and debugging

Teach how to investigate:

- Failed builds.
- Missing dependencies.
- Incorrect Python versions.
- Incorrect Node.js versions.
- Incorrect startup commands.
- Port binding errors.
- Database connection failures.
- Migration failures.
- Missing environment variables.
- CORS failures.
- HTTP 502.
- HTTP 503.
- HTTP 504.
- Worker startup failures.
- Browser asset-loading failures.
- SPA routing failures.
- Cold starts.
- Out-of-memory failures.

For every actual deployment error:

1. Explain what the error means.
2. Show relevant logs.
3. Identify the root cause.
4. Implement the smallest correct fix.
5. Redeploy.
6. Verify the fix.
7. Update the debugging journal.

Do not silently modify important configurations without explaining them.

## 29. Production smoke testing

After deployment, execute actual smoke tests.

### Scenario A — Public website

Open the deployed URL.

Verify the website renders correctly.

### Scenario B — Navigation

Verify all major public pages and workspace navigation.

### Scenario C — Invoice submission

Submit a synthetic invoice using an authorized demo session.

Verify persistent database creation and queued processing.

### Scenario D — Duplicate prevention

Repeat the same submission intent.

Verify that the original invoice is reused according to the documented idempotency contract.

### Scenario E — Background processing

Observe the actual queued-to-terminal-state lifecycle.

### Scenario F — Timeout reconciliation

Trigger the synthetic timeout-after-acceptance scenario.

Verify the final provider record and local invoice state.

### Scenario G — Webhook security

Execute a valid signed mock webhook and verify processing.

Verify rejection of invalid signatures using authorized test controls.

### Scenario H — Tenant isolation

Verify one synthetic demo tenant cannot access another tenant's resources.

### Scenario I — Mobile experience

Open the deployed website at representative mobile viewport sizes.

Verify navigation, forms and playground interactions.

### Scenario J — Direct route refresh

Refresh deep links and confirm correct routing.

### Scenario K — Persistence and recovery

Where safely supported, restart relevant services and verify durable invoice and queue state.

Avoid disruptive tests against public users or shared environments.

For each scenario, record:

- Actual URL.
- Test command or browser action.
- Expected behavior.
- Actual behavior.
- Relevant logs.
- Relevant database observations.
- PASS, FAIL or BLOCKED.

Never fabricate deployment test results.

## 30. Browser visual verification

Use available browser automation tools.

Open the actual deployed website.

Capture screenshots of:

- Premium homepage.
- Product page.
- Interactive architecture explorer.
- Developer portal.
- Live Playground.
- Workspace overview.
- Invoice Explorer.
- Invoice Details.
- Recovery Center.
- Mobile homepage.
- Mobile playground.

Inspect:

- Typography.
- Spacing.
- Images.
- Fonts.
- Navigation.
- Responsiveness.
- Interactive controls.
- Animations.
- Theme switching.
- Browser console errors.
- Failed network requests.

Fix verified issues without redesigning the website.

Save deployment screenshots under:

docs/screenshots/deployment/

Do not substitute local screenshots for actual deployment screenshots without labeling them.

## 31. Performance verification after deployment

Measure modest, authorized requests to the deployed application.

Record:

- Initial page load observations.
- API response latency.
- Cold-start behavior where observable.
- Warm-request latency.
- Background processing latency.
- Provider simulation latency.
- Frontend asset size.
- Unexpected error rate.

Do not run aggressive load tests against free hosting infrastructure.

Respect provider resource limits and acceptable-use policies.

Distinguish local benchmarks from deployed measurements.

Never invent Lighthouse scores or latency improvements.

Explain the effect of cloud region, network latency and service suspension.

## 32. Lesson 12 — Release management and rollbacks

Teach:

- Release versions.
- Semantic versioning.
- Git tags.
- Deployment revisions.
- Release artifacts.
- Rollbacks.
- Forward fixes.
- Rolling deployment.
- Blue-green deployment.
- Canary deployment.
- Database migration compatibility.

Create a verified release version when appropriate.

Suggested initial release:

v1.0.0-demo

Only tag a release after the relevant implementation and checks succeed.

Explain how to restore a previous application version if a deployment fails.

Do not assume application rollback automatically reverses database schema changes.

Document a safe database-compatible recovery strategy.

## 33. GitHub repository final presentation

Ensure the repository presents InvoiceGuard professionally.

Include:

- Clear repository description.
- Verified website URL.
- Actual screenshots.
- Architecture documentation.
- Meaningful commit history.
- CI workflow.
- Docker configuration.
- API examples.
- Demo instructions.
- Test reports.
- Performance reports.
- Deployment documentation.
- Known limitations.

If using badges, ensure they point to actual relevant workflow or repository information.

Do not create fake status badges.

Do not include unsupported claims.

Ensure the repository is suitable for engineering recruiters reviewing my project.

## 34. Practical learning exercises for me

Provide exercises that I can independently execute.

Exercise 1:

Build the backend Docker image and explain the important Dockerfile instructions.

Exercise 2:

Start the multi-service application using Docker Compose.

Exercise 3:

Inspect container logs and identify a background worker event.

Exercise 4:

Explain how two containers communicate over a Docker network.

Exercise 5:

Create a small Git commit and observe the CI workflow.

Exercise 6:

Read a GitHub Actions failure log and explain its cause.

Exercise 7:

Open the deployed website and inspect browser network requests.

Exercise 8:

Explain where production environment variables are stored.

Exercise 9:

Trace a deployed invoice from browser to database to worker to provider.

Exercise 10:

Explain how a failed deployment can be recovered safely.

Provide actual Windows PowerShell-compatible commands where appropriate.

Use our actual project configuration.

Do not perform destructive infrastructure operations.

## 35. Engineering documentation

Create or update:

- docs/HOSTING_COMPARISON.md
- docs/DEPLOYMENT_ARCHITECTURE.md
- docs/DEPLOYMENT.md
- docs/DOCKER.md
- docs/CI_CD.md
- docs/ENVIRONMENT_CONFIGURATION.md
- docs/PRODUCTION_SECURITY.md
- docs/OPERATIONS_RUNBOOK.md
- docs/MONITORING.md
- docs/RELEASE_CHECKLIST.md
- docs/ROLLBACK_STRATEGY.md
- docs/DEPLOYMENT_TEST_REPORT.md
- docs/PRODUCTION_READINESS.md
- docs/KNOWN_LIMITATIONS.md
- docs/DECISIONS.md
- README.md

Include:

- Actual infrastructure architecture.
- Official hosting references.
- Deployment commands.
- Verified configuration.
- Environment variable descriptions without secret values.
- Actual deployment results.
- Actual smoke test results.
- Actual screenshots.
- Cost and hosting limitations.
- Troubleshooting instructions.
- Rollback procedures.
- Known operational risks.

## 36. Learning documentation

Create or update:

- learning/11-devops-and-deployment.md
- learning/13-interview-questions.md
- learning/14-debugging-journal.md
- learning/15-technical-glossary.md
- learning/16-learning-progress.md
- learning/17-code-walkthrough.md
- learning/18-revision-cheatsheet.md

Include:

- Beginner-friendly Hinglish explanations.
- Real-world analogies.
- Docker fundamentals.
- Dockerfile walkthrough.
- Docker Compose walkthrough.
- Git and GitHub workflows.
- GitHub Actions YAML explanations.
- Cloud computing fundamentals.
- Deployment architecture.
- Networking diagrams.
- Actual configuration references.
- Debugging examples.
- Interview questions.
- Revision notes.

Track implementation completion separately from my demonstrated understanding.

## 37. Git hygiene

Review Git status before making changes.

Create meaningful incremental conventional commits for verified work.

Suggested commit themes:

- build: add production Docker configuration
- build: configure multi-service container environment
- ci: implement automated backend and frontend checks
- security: harden public demo configuration
- feat: configure cloud deployment
- fix: resolve deployment compatibility issues
- test: verify deployed invoice workflows
- docs: document infrastructure and deployment procedures

Only commit actual completed work.

Never commit secrets.

Preserve unrelated user changes.

Do not perform destructive Git operations.

## 38. Marmin interview preparation

Prepare at least 35 technical interview questions with professional English answers and Hinglish explanations.

Cover:

- What is deployment?
- What is cloud computing?
- What is a virtual machine?
- What is a container?
- Containers versus virtual machines.
- What is Docker?
- Docker image versus container.
- What is a Dockerfile?
- What are Docker image layers?
- What is a multi-stage Docker build?
- What is Docker Compose?
- What is a Docker volume?
- How do containers communicate?
- What is port mapping?
- What is a reverse proxy?
- What is DNS?
- How does HTTPS work?
- What is a managed database?
- What is ephemeral storage?
- What is CI/CD?
- Continuous delivery versus continuous deployment.
- What is GitHub Actions?
- What is a CI runner?
- What is a build artifact?
- How do you manage production secrets?
- What are health and readiness checks?
- What happens if a deployment fails?
- What is a rollback?
- What is horizontal scaling?
- What is vertical scaling?
- How do you deploy background workers?
- How do you monitor a production API?
- How do you investigate an HTTP 502 error?
- How did you deploy InvoiceGuard?
- What would you change before deploying InvoiceGuard for enterprise financial customers?

Use verified project implementation in all project-specific answers.

Do not claim unsupported production capabilities.

## 39. Knowledge checkpoint

Ask me seven questions, one at a time.

Topics:

1. Docker image versus container.
2. Why Docker Compose is useful.
3. How a public browser request reaches the backend.
4. What happens after a Git push triggers CI.
5. Why production secrets must not be committed to Git.
6. Why durable background processing is challenging on free hosting.
7. How to recover safely from a failed deployment.

Evaluate my reasoning.

Explain incorrect answers using simple examples.

## 40. Final release checklist

Classify every item as:

PASS / FAIL / BLOCKED / NOT APPLICABLE.

Evaluate:

- Backend tests.
- Frontend tests.
- Integration tests.
- Type checking.
- Production build.
- Docker build.
- Docker Compose startup.
- GitHub repository.
- GitHub Actions.
- Cloud application startup.
- Managed PostgreSQL.
- Database migrations.
- Background worker.
- Mock provider.
- Authentication.
- Tenant isolation.
- Public demo security.
- Invoice submission.
- Duplicate prevention.
- Retry processing.
- Timeout reconciliation.
- Webhook processing.
- Premium website.
- Live Playground.
- Responsive design.
- HTTPS.
- Monitoring.
- Deployment documentation.
- Verified public URL.

Do not mark the deployment complete if critical components fail.

A public frontend without working backend processing is not a complete InvoiceGuard deployment.

## 41. Final deployment report

At completion, provide:

### Public website

Verified deployed URL.

### GitHub repository

Verified repository URL.

### API documentation

Verified Swagger or developer documentation URL.

### Infrastructure

Actual hosting provider, deployed components and verified architecture.

### Cost

Actual selected hosting plan and expected charges, including known free-tier limitations.

### Implementation

Actual implemented and deployed features.

### Testing

Actual test counts and deployment smoke test results.

### Performance

Actual measured local and deployed observations, separately labeled.

### Security

Implemented controls and remaining risks.

### Screenshots

Actual deployment screenshots where available.

### Limitations

Unimplemented features, service suspension, database expiration and operational constraints where applicable.

### Learning

Concepts covered and code references.

### Git

Actual commit summary and release version.

### Next phase

System design, resume preparation and technical interview readiness.

Never provide an invented deployment URL.

## 42. Execution priorities

Start immediately by auditing the existing repository.

Proceed in this order:

Stage A: Verify Phase 8 readiness.

Stage B: Teach deployment and Docker fundamentals.

Stage C: Implement production Docker configurations.

Stage D: Verify the complete containerized application.

Stage E: Prepare GitHub repository.

Stage F: Configure GitHub Actions.

Stage G: Research and select suitable cloud hosting.

Stage H: Configure managed PostgreSQL.

Stage I: Configure secure production environment.

Stage J: Deploy frontend and backend.

Stage K: Deploy worker and mock provider.

Stage L: Execute database migrations.

Stage M: Verify public demo security.

Stage N: Execute deployment smoke tests.

Stage O: Inspect actual deployed website.

Stage P: Fix deployment issues and reverify.

Stage Q: Finalize documentation and release.

If account authentication, billing approval or manual infrastructure setup is required, provide exact steps and continue all other independent work.

Do not claim you have completed an external action unless it actually succeeded.

Do not purchase infrastructure without approval.

Do not create unnecessary paid resources.

Do not stop after writing deployment instructions if actual deployment is possible with available authorized tools.

Do not proceed to Phase 10 until requested.

Begin with:

**Lesson 1 — What happens when we deploy an application from localhost to the internet, and how will InvoiceGuard's frontend, backend, database, background worker and provider communicate in the cloud?**

Teach and implement incrementally.

Our final objective is a verified, publicly accessible, professional InvoiceGuard product.

Start now.