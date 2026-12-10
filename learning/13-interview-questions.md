
## Phase 7 — Frontend and product engineering

1. **Why separate the public site and authenticated workspace?** Their users and actions differ; independent layouts allow clear information hierarchy while shared brand tokens keep one product identity.
2. **What is server state?** Data owned by an API, such as invoices and jobs, with loading, errors, refresh and staleness. TanStack Query owns these lifecycles.
3. **Why not persist the API key in localStorage?** It is a long-lived script-readable credential. This UI keeps it in memory, accepting a reconnect on reload.
4. **How is the browser prevented from authorizing itself?** It cannot. Route gating improves UX; the FastAPI scope dependency and tenant-filtered repository query are authoritative.
5. **Why use BigInt in the invoice total preview?** Currency amounts arrive as base-10 strings. Integer cents and milli-quantity avoid binary floating-point drift; backend Decimal still decides validity.
6. **Why disable automatic query retries for mutations?** Repeating a financial create can duplicate an external effect. A caller must retain the same intent key and inspect persisted status.
7. **Why does the webhook page say browsing is unavailable?** The backend accepts/processes events but lacks a tenant-scoped inbox-list route. Rendering guessed data would mislead operators.
8. **How do reduced-motion preferences work?** CSS `prefers-reduced-motion` disables long animations for users who request less motion.
9. **What does the worker poll do?** The detail view polls a safe GET endpoint to show persisted processing status; it does not submit a provider request.
10. **What would you test before production?** Browser flows, keyboard/focus and contrast, API error handling, responsive breakpoints, CSP/CORS, bundle and Core Web Vitals, plus end-to-end execution against isolated backend fixtures.

## Phase 8 — Testing, performance and reliability (30 questions)

### 1. What is software testing, and why test a working application?

**English:** Testing compares actual behavior with an explicit expected result. A service may work on one happy-path request while still failing on retries, invalid data, races, or outages. InvoiceGuard asserts durable invoice/job state as well as HTTP status.

**Hinglish:** Ek baar chalna proof nahi; har important condition ko repeatable tareeke se check karna test hai. HTTP 201 ke saath DB me exactly one invoice bhi verify karte hain.

### 2. Unit tests vs integration tests?

**English:** Unit tests isolate a rule and run quickly. Integration tests exercise boundaries between components, such as FastAPI, SQLAlchemy and PostgreSQL. A PostgreSQL lock guarantee cannot be established by a mock alone.

**Hinglish:** Unit ek chhota function; integration real components ko jodta hai. `SKIP LOCKED` ke liye actual PostgreSQL chahiye.

### 3. What is an end-to-end test?

**English:** It drives a user journey through the actual UI and application services. It catches wiring and navigation problems but costs more and is usually fewer than unit/integration tests.

**Hinglish:** Browser se click karke real API, DB aur worker tak ka poora raasta check karna E2E hai. Is project me browser smoke hua, automated Playwright E2E abhi baki hai.

### 4. What is regression testing?

**English:** Re-running tests for previously working behavior after a change. A focused regression case should be added for each important discovered bug.

**Hinglish:** Bug fix ke baad wahi case test me rakhte hain, taaki future edit se bug wapas na aaye.

### 5. What is a test fixture?

**English:** A fixture creates controlled setup and cleanup. InvoiceGuard’s `database` fixture uses `invoiceguard_test` and disposes its pools after each test.

**Hinglish:** Fixture test ka ready, known starting point hai. Isse har test pichhle test ke data par depend nahi karta.

### 6. What is mocking?

**English:** A mock is a programmable test double that can return outcomes or record calls. It is useful for pure branching, but a mock does not prove a real HTTP or database contract.

**Hinglish:** Mock nakli collaborator hai jise hum control karte hain. Provider ke asli HTTP behavior ke liye loopback integration test bhi chahiye.

### 7. What is code coverage?

**English:** Coverage reports which executable lines ran. InvoiceGuard measured 80% across 1,936 app/mock-provider statements; worker coverage was 58%, so important branches remain unexecuted. Coverage is not correctness.

**Hinglish:** Line chalna aur line sahi test hona alag cheezein hain. 80% coverage se ye claim nahi ki har bug pakda jayega.

### 8. What is a flaky test?

**English:** A flaky test has nondeterministic outcomes under the same intended setup, often due to timing, shared state or external dependencies. Use isolated data and controlled clocks/services.

**Hinglish:** Same code kabhi pass kabhi fail ho because timing ya shared DB badal gayi—ye flaky test hai.

### 9. How do you test distributed systems?

**English:** Inject controlled failures at boundaries, then assert durable state, retries and recovery—not just exceptions. InvoiceGuard tests stale leases, ambiguous provider outcomes, webhooks and retry exhaustion; OS crash/soak tests remain unrun.

**Hinglish:** Network timeout ke baad invoice/job/provider record check karo. Sirf exception simulate karna enough nahi.

### 10. How do you test financial correctness?

**English:** Use decimal inputs, explicit rounding rules, database precision constraints and independent assertions on committed values. InvoiceGuard rejects float money and uses `Decimal` with PostgreSQL `NUMERIC`.

**Hinglish:** Paisa float me drift kar sakta hai. Decimal, fixed precision aur DB ke stored total ko verify karna chahiye.

### 11. How do you test concurrent requests?

**English:** Start independent clients together, use production-like database constraints, and assert both responses and final row counts. InvoiceGuard’s 100-client same-key burst returned 100 HTTP 201 responses but left one invoice/job/claim and 99 replays.

**Hinglish:** Requests ek saath bhejo; final PostgreSQL rows count karo. Sirf response status se duplicate nahi pata chalega.

### 12. Load testing vs stress testing?

**English:** Load testing checks behavior under expected traffic; stress testing deliberately exceeds expected capacity to find failure boundaries. Our run is a short bounded concurrency burst, not a stress/soak capacity study.

**Hinglish:** Expected load par behavior alag, hadd se aage le ja kar limit dhoondhna stress test alag.

### 13. What is throughput?

**English:** Throughput is completed requests or jobs per unit time. The local 100-request same-key burst measured 70.42 HTTP responses/s; this is one laptop run, not production capacity.

**Hinglish:** Ek second me kitne kaam complete hue. Local number ko production guarantee nahi bolte.

### 14. What is latency?

**English:** Latency is the elapsed time for one operation from the chosen measurement boundary. The benchmark uses client-observed HTTP wall time, including local scheduling and database work.

**Hinglish:** Request bhejne se response milne tak ka waqt; measurement me kaunsa boundary include hai, woh batana zaroori hai.

### 15. What does p95 latency mean?

**English:** 95% of measured requests completed at or below p95; 5% took longer. At concurrency 100, p95 was 1,184.93 ms in our one run.

**Hinglish:** 100 requests me roughly 95 itne waqt ke andar, baaki 5 aur late. Ye guarantee nahi, measured sample ka quantile hai.

### 16. Why can average latency be misleading?

**English:** A few very slow requests can create a poor tail while the average remains moderate; p95/p99 expose some of that tail. Small samples make tail quantiles noisy.

**Hinglish:** Average slow requests ko chhupa sakta hai. Tail percentiles dekhna useful hai, par sample size bhi batana chahiye.

### 17. What is a performance bottleneck?

**English:** It is the constrained resource limiting end-to-end throughput, such as CPU, DB connections, lock contention, network or provider latency. Measure before optimizing because improving a non-bottleneck may do nothing.

**Hinglish:** Jo resource sabse zyada rok raha hai wahi bottleneck. Pehle evidence, phir optimization.

### 18. How do you optimize a database query?

**English:** Inspect query shape and realistic cardinality, examine `EXPLAIN (ANALYZE, BUFFERS)`, verify estimates and indexes, then measure a comparable workload. Avoid indexes without a demonstrated access-path need.

**Hinglish:** Plan dekho, actual rows/time compare karo, relevant index lagao, phir same workload dobara measure karo.

### 19. What does `EXPLAIN ANALYZE` do?

**English:** PostgreSQL executes the statement and reports actual plan nodes, row counts and timing. Use read-only bounded queries for inspection because it really runs the statement.

**Hinglish:** Ye sirf plan nahi dikhata—query chalata bhi hai. Isliye test DB par safe SELECT hi use karo.

### 20. What is connection pooling?

**English:** A pool reuses a bounded set of database connections, avoiding connection setup per request and limiting database pressure. Pool size and overflow should match measured concurrency and server limits.

**Hinglish:** Har request naya DB connection na banaye; reusable fixed pool. Bahut bada pool DB ko overload kar sakta hai.

### 21. How do you investigate a slow API?

**English:** Reproduce the exact route and workload, correlate request IDs, separate client/network/app/DB/provider time, inspect SQL and pool wait, and compare percentiles. Change one measured bottleneck at a time.

**Hinglish:** Request ID se logs jodo; endpoint, DB, provider aur queue time alag karo; guess se optimization mat karo.

### 22. How do you measure frontend performance?

**English:** Use production builds, browser network/Performance tools, lab metrics and field metrics where available. We measured bundle bytes and route rendering, but did not measure Lighthouse or Core Web Vitals.

**Hinglish:** Dev server alone performance proof nahi. Production bundle aur actual browser load dekho; lab score ko user field metric se alag rakho.

### 23. What are Core Web Vitals?

**English:** LCP measures main-content load, INP interaction responsiveness and CLS layout instability. They were not measured for InvoiceGuard, so I make no CWV claim.

**Hinglish:** Main content kab aaya, click ka response, layout kitna hila—teen alag UX signals.

### 24. What is code splitting?

**English:** It divides a bundle so routes/features can load only when needed. InvoiceGuard currently ships one main JS chunk at 412.92 kB raw; splitting is a candidate, but should follow route-level measurement.

**Hinglish:** Saara JavaScript ek saath bhejne ke bajay zaroorat par load. Pehle waterfall dekho, phir split karo.

### 25. What is observability?

**English:** It is the ability to infer system health from logs, metrics and traces. InvoiceGuard has structured request logs, IDs and persisted audit/queue state but no central monitoring platform.

**Hinglish:** System ke andar kya hua samajhne ke signals—logs detail, metrics trends, traces request journey.

### 26. Logs vs metrics vs traces?

**English:** Logs describe individual events; metrics aggregate counts/latencies; traces connect work across service boundaries. They answer different diagnostic questions.

**Hinglish:** Log ek ghatna, metric trend/count, trace poore request ka safar.

### 27. What is an SLO?

**English:** A Service Level Objective is an internal measurable reliability target, often availability or latency over a window. InvoiceGuard has no production traffic baseline, so defining a defensible SLO is future work.

**Hinglish:** Team ka measurable target. Data ke bina arbitrary percentage bolna responsible nahi.

### 28. How do you test worker crash recovery?

**English:** Persist claim/external-start stages, stop a worker at controlled boundaries, wait for lease expiry, run another worker, and verify provider state before any resubmission. We test lease transitions and reconciliation deterministically, but not an OS kill mid-I/O.

**Hinglish:** Crash point ke baad pehle provider lookup karo; uncertainty me blindly POST repeat mat karo.

### 29. How do you verify security before deployment?

**English:** Test auth scopes, tenant isolation, input limits, webhook signatures, secret handling, dependency advisories and production config; then perform threat review and deployment-specific tests. InvoiceGuard’s `APP_ENV=production` now fails closed because no production adapter exists.

**Hinglish:** Unit tests ke saath config, keys, tenant boundaries, dependencies aur deployment controls check karo. Local mock pass ko security certification nahi bolna.

### 30. How did you test and improve InvoiceGuard?

**English:** In the Phase 8 run I rebuilt the isolated PostgreSQL test schema, ran 62 backend tests and 7 Vitest tests, measured 100 same-key HTTP requests with one durable invoice/job/claim, checked 20 routes at eight viewports, fixed a mobile flex overflow, and made production mode fail closed. A later Phase 10 audit reran 67 backend tests; local results are not production capacity or live-provider proof.

**Hinglish:** Maine correctness ko rows se verify kiya, route/layout sweep ki, measured mobile overflow fix kiya aur unsupported production setup ko startup par reject kiya. Har number local scope ke saath hi batata hoon.

## Phase 9 — Docker, cloud, CI/CD and deployment (35 questions)

### 1. What is deployment?
**English:** Deployment builds and releases software into a target environment with its configuration, network routing, secrets, persistence, health checks, and recovery process. A successful build alone is not a deployment.
**Hinglish:** Code ko build karke server par chalana plus config, DB, network, health aur rollback set karna deployment hai; sirf build kaafi nahi.

### 2. What is cloud computing?
**English:** Cloud computing rents on-demand compute, storage, and networking from a provider instead of requiring a team to own data-center hardware.
**Hinglish:** Apne server kharidne ke badle provider se compute/storage/network rent par lena cloud hai.

### 3. What is a virtual machine?
**English:** A VM virtualizes hardware and runs its own operating-system kernel, giving strong isolation but more OS administration than a typical container.
**Hinglish:** VM ek virtual computer hai jisme apna OS kernel chalta hai; control zyada, maintenance bhi zyada.

### 4. What is a container?
**English:** A container is an isolated application process with packaged runtime dependencies that shares the host kernel and can be recreated from an image.
**Hinglish:** Container packaged app process hai jo host kernel share karta hai aur image se dobara ban sakta hai.

### 5. Containers versus virtual machines?
**English:** VMs virtualize a full machine/OS; containers isolate processes while sharing a kernel. Containers usually start faster and use fewer resources, while VMs have a separate kernel boundary.
**Hinglish:** VM me complete guest OS; container me shared kernel ke upar isolated app process.

### 6. What is Docker?
**English:** Docker is a toolchain and runtime ecosystem for building, distributing, and running container images and containers.
**Hinglish:** Docker image banana, registry me bhejna aur container chalaane ke tools deta hai.

### 7. Docker image versus container?
**English:** An image is an immutable packaged filesystem and metadata; a container is one running or stopped instance created from that image.
**Hinglish:** Image blueprint/package; container us blueprint se bana ek actual run instance.

### 8. What is a Dockerfile?
**English:** A Dockerfile is a declarative sequence of build instructions that creates image layers, runtime files, user, health check, and default command.
**Hinglish:** Dockerfile image ki recipe hai—base, files, install steps aur start command batata hai.

### 9. What are Docker image layers?
**English:** Layers are cached filesystem changes from build steps. Stable dependency layers placed earlier can be reused when later source files change.
**Hinglish:** Har build step layer banata hai; source badalne par stable dependency layers reuse ho sakti hain.

### 10. What is a multi-stage Docker build?
**English:** It uses separate build and runtime stages so compilers and frontend tooling can produce artifacts without shipping those tools in the final image.
**Hinglish:** Build stage me compiler/npm, final stage me sirf app aur runtime deps; image chhoti aur simpler hoti hai.

### 11. What is Docker Compose?
**English:** Compose describes and runs a multi-container application, including service configuration, networks, volumes, health checks, and startup dependencies.
**Hinglish:** Compose ek YAML se API, DB, worker aur provider jaise containers ko ek saath chalata hai.

### 12. What is a Docker volume?
**English:** A volume stores container data outside its replaceable writable layer so state can survive container recreation.
**Hinglish:** Volume container delete/recreate hone par bhi database files ko bachata hai.

### 13. How do containers communicate?
**English:** Containers on a shared network resolve service DNS names and connect to the target container port; `localhost` always refers to the current container.
**Hinglish:** Same Compose network par `api` jaise service name use hota hai; container ka localhost usi container ka hota hai.

### 14. What is port mapping?
**English:** Port mapping forwards a host address/port to a container's listening port. It is needed for host/browser access but not for internal service-to-service traffic.
**Hinglish:** Host port ko container port se jodna mapping hai; internal calls ke liye host publish karna zaroori nahi.

### 15. What is a reverse proxy?
**English:** A reverse proxy accepts client traffic, terminates TLS if configured, and forwards requests to healthy application instances.
**Hinglish:** Reverse proxy public request receive karke healthy app tak forward karta hai aur TLS handle kar sakta hai.

### 16. What is DNS?
**English:** DNS maps a hostname to network addresses or other DNS records so clients do not need to remember IP addresses.
**Hinglish:** DNS naam ko network address tak resolve karta hai—phone contacts jaise.

### 17. How does HTTPS work?
**English:** HTTPS uses TLS to authenticate the server certificate and encrypt HTTP traffic between the client and TLS endpoint.
**Hinglish:** Browser certificate validate karta hai aur request/response encrypted channel me bhejta hai.

### 18. What is a managed database?
**English:** A managed database provider operates the database service and may supply patching, backups, monitoring, and failover features; the application team still owns data/schema/access policy and restore validation.
**Hinglish:** Provider DB server chalata hai, par schema, permissions, data policy aur restore test hamari responsibility rehti hai.

### 19. What is ephemeral storage?
**English:** Ephemeral storage can disappear when an instance restarts, redeploys, or is replaced; durable records belong in a persistent database or volume.
**Hinglish:** Ephemeral disk temporary hai; restart/deploy ke baad files gayab ho sakti hain.

### 20. What is CI/CD?
**English:** CI automatically builds/tests changes. Delivery makes a validated release available for an approval step; deployment automatically promotes it into an environment.
**Hinglish:** CI check chalata hai; delivery release ready karta hai; continuous deployment passing change ko automatically ship karta hai.

### 21. Continuous delivery versus deployment?
**English:** Continuous delivery keeps changes deployable but often waits for a human approval; continuous deployment automatically releases every change that passes policy.
**Hinglish:** Delivery me final approve manual ho sakta hai; deployment me pass hote hi auto release.

### 22. What is GitHub Actions?
**English:** GitHub Actions runs event-triggered workflows composed of jobs and steps on hosted or self-hosted runners.
**Hinglish:** GitHub event ke baad temporary machine par workflow jobs/steps chalata hai.

### 23. What is a CI runner?
**English:** A runner is the machine or environment that executes workflow steps; hosted runners are usually disposable and should not be treated as persistent storage.
**Hinglish:** Runner workflow ka temporary computer hai; job ke baad local state par bharosa nahi.

### 24. What is a build artifact?
**English:** An artifact is a generated output such as a compiled frontend bundle or image that can be stored and promoted between workflow stages.
**Hinglish:** Source se bani deployable file/image artifact hai; is project workflow abhi artifact upload nahi karta.

### 25. How do you manage production secrets?
**English:** Store secrets in the platform or dedicated secret manager, scope access to required services, rotate them, and never bake them into source, logs, Docker layers, or browser code.
**Hinglish:** Secret dashboard/secret manager me, minimum services ko do, rotate karo; repo/image/browser me mat daalo.

### 26. What are health and readiness checks?
**English:** Liveness asks whether the process responds; readiness asks whether it can safely serve work, including critical dependencies such as the database.
**Hinglish:** Health process zinda hai; readiness kehta hai ki dependencies ke saath ab traffic lena safe hai.

### 27. What happens if a deployment fails?
**English:** Stop promotion, inspect build/startup/health logs, retain existing durable data, and route traffic to the last compatible healthy release while investigating.
**Hinglish:** Promotion roko, logs dekho, data safe rakho, last compatible healthy version par wapas jao.

### 28. What is a rollback?
**English:** A rollback restores an earlier application release or data backup. Schema changes need a compatibility plan; application rollback does not automatically reverse migrations safely.
**Hinglish:** App release aur DB schema alag rollback domains hain; purana app naye schema ke saath compatible hona chahiye.

### 29. Horizontal versus vertical scaling?
**English:** Horizontal scaling adds instances; vertical scaling increases one instance's resources. Local rate limits and attached disks may constrain horizontal scaling.
**Hinglish:** Horizontal = aur instances; vertical = ek instance ko zyada CPU/RAM. Shared state design dono par impact karta hai.

### 30. How do you deploy background workers?
**English:** Run a separately supervised long-lived process that claims durable jobs from shared storage, uses bounded retry/leases, handles shutdown, and reports heartbeat and outcomes.
**Hinglish:** Worker ko alag managed process chalao; durable queue, lease, retry, graceful shutdown aur heartbeat zaroori.

### 31. How do you monitor a production API?
**English:** Combine health/readiness, structured logs, request IDs, latency/error metrics, database/queue signals, alert thresholds, and a practiced incident/restore process.
**Hinglish:** Logs ke saath latency, errors, DB, queue age aur alerts dekho; sirf `/health` production monitoring nahi.

### 32. How do you investigate an HTTP 502?
**English:** Check proxy health events, app process/port binding, startup logs, readiness, upstream timeouts, and database/provider errors; reproduce a small request and correlate logs by request ID.
**Hinglish:** Proxy se upstream tak chain check karo—port, process, health, timeout, DB; request ID se logs jodo.

### 33. How did you deploy InvoiceGuard?
**English:** I prepared a Docker multi-service topology, CI workflow, migration lock and Render Blueprint. The first GitHub run exposed two fixed-port assumptions in outage tests; after replacing them with dynamic unused-port selection, all 66 backend tests and frontend checks passed in CI. Docker and cloud deployment remain unverified.
**Hinglish:** Main ise deployed nahi bolunga: config ready hai, par Docker build/CI/cloud run verify nahi hue.

### 34. Why not use Render's free tier for the complete app?
**English:** Current free web services sleep, free Postgres expires after 30 days and lacks backups, and dedicated worker/private services are not free; this undermines durable queue processing.
**Hinglish:** Free tier me worker nahi, DB expiry aur cold starts hain; isliye persistent invoice demo ke liye fit nahi.

### 35. What would you change before enterprise financial use?
**English:** Implement and contract-test a real provider, identity and tenant isolation, shared rate limiting, secret management, backups/restore, TLS/egress policy, HA/monitoring, incident response, compliance review, and sustained failure testing.
**Hinglish:** Real provider, stronger tenant/session model, shared limiter, secrets, backups, alerting, compliance aur chaos/soak testing chahiye.
