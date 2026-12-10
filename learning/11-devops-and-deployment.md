# Phase 9 — Deployment and DevOps, beginner to working configuration

> Hinglish notes teach the concepts; English remains the language of code/configuration. Phase 9 configuration is prepared, but Docker/cloud execution is still blocked on host tooling, GitHub remote, and billing approval.

## Lesson 1 — Laptop se public internet tak request ka safar

### Localhost and server

`localhost` (`127.0.0.1`) tumhare current computer ka loopback address hai. Browser me `http://localhost:5173` kholne par request isi laptop ke Vite process tak jaati hai. Dost ke laptop ka `localhost` uska apna laptop hai; tumhare laptop ka nahi. Isliye local URL automatically internet par public nahi hota.

**Server** koi special magic machine nahi: software jo network par request sunta, kaam karta, response bhejta hai. Laptop bhi server ban sakta hai, lekin sleep, home router/NAT, dynamic IP, firewall, TLS, uptime aur data backup usko dependable public host nahi banate.

**Deployment/hosting**: code ko aise cloud machine/service par build aur run karna jahan internet traffic route ho, process monitor ho aur state durable storage me rahe. Deployment sirf `git push` nahi; build, config, secrets, DB migration, health check aur rollback bhi uska part hain.

### IPs, ports, DNS, domain

- **IP address:** network device ka routeable address. Public IP internet se reachable ho sakta hai; private IP sirf local/VPC/network ke andar routable hota hai.
- **Port:** ek machine par kaunsi app ko traffic dena hai—jaise API 8000, Vite 5173, mock provider 8010. Ports service boundaries hain, separate machines nahi.
- **DNS:** human-readable naam ko IP me resolve karta hai. `invoiceguard-api.onrender.com` ek hostname hai, IP nahi.
- **Domain/subdomain:** `example.com` domain; `api.example.com` subdomain. Render initially platform subdomain deta hai; custom domain abhi kharida/configure nahi.
- **Firewall:** allowed inbound/outbound traffic ki policy. Database ka public inbound route band rakho; API ka HTTPS route public hota hai.

### HTTP, HTTPS, TLS and reverse proxy

HTTP request/response protocol hai. HTTPS = HTTP over TLS: browser server certificate check karta hai, connection encrypt hoti hai, aur browser verified server se baat kar raha hai. Managed host certificate renew karta hai. **Reverse proxy/load balancer** public connection receive karke healthy app instance ko forward karta hai; TLS aksar proxy par terminate hota hai. App andar private HTTP listener use kar sakti hai.

### InvoiceGuard request diagram

```mermaid
sequenceDiagram
  participant B as Browser
  participant D as DNS
  participant H as Cloud HTTPS proxy
  participant A as FastAPI + React dist
  participant P as PostgreSQL
  participant W as Background worker
  participant M as Private mock provider
  B->>D: resolve platform hostname
  D-->>B: public service address
  B->>H: HTTPS GET /product or /app
  H->>A: forward to healthy API container
  A-->>B: React HTML/JS; same-origin API calls
  B->>H: authenticated invoice POST + Idempotency-Key
  H->>A: route request
  A->>P: transaction: invoice + idempotency + durable job
  P-->>A: committed row/result
  A-->>B: HTTP 201
  W->>P: claim durable job with lease
  W->>M: private mock submission
  M-->>W: accepted/result or simulated failure
  W->>P: persist result/retry/reconciliation state
  M->>H: signed callback to private API host
  H->>A: route webhook to API
  A->>P: verify, deduplicate, enqueue durable webhook event
```

The browser never connects to PostgreSQL. It only knows the public HTTPS host. API, worker, provider and DB use same-region private network/DNS in the proposed Render topology. A same-origin frontend means JavaScript calls `/api/...` on the website's own origin; CORS does not need a separate cross-origin allowlist.

### Environments

- **Development:** laptop, mock provider, change fast. `APP_ENV=development`.
- **Test:** isolated synthetic data and disposable state. `APP_ENV=test`; current test fixture is PostgreSQL-specific.
- **Staging:** production-like cloud but non-customer test data, used before release. No staging environment exists yet.
- **Portfolio:** public demo configuration. Only mock provider, no shared API key, workspace remains locked without an individual key.
- **Production:** customer financial environment. Currently intentionally rejected by settings because real provider/worker-safe production integration is missing.

### Analogy and failure cases

Cloud host ko apartment building samjho: DNS address dhoondhta hai, reverse proxy lobby/concierge hai, API office, database locked records room, worker back-office clerk, and private service hallway. Agar `localhost` ko inter-service address samjha, container apne aap ko call karega. Agar SQLite/DB container filesystem ko durable samjha, redeploy pe records kho sakte hain. Agar health check sirf process ko ping kare, DB down hone par deployment healthy dikh sakti hai—isi liye `/ready` DB readiness check karta hai.

### Actual files

- Docker build: [`Dockerfile`](../Dockerfile) — frontend build stage, Python dependency stage, non-root app process.
- Local multi-service network/state: [`docker-compose.yml`](../docker-compose.yml).
- Cloud services/env wiring: [`render.yaml`](../render.yaml).
- Main app static fallback and health routes: [`app/main.py`](../app/main.py).
- API configuration: [`app/core/config.py`](../app/core/config.py).
- Worker process: [`app/worker.py`](../app/worker.py).
- Provider simulator and callback host policy: [`mock_provider/main.py`](../mock_provider/main.py).
- Current architecture/cost limits: [`docs/DEPLOYMENT_ARCHITECTURE.md`](../docs/DEPLOYMENT_ARCHITECTURE.md) and [`docs/HOSTING_COMPARISON.md`](../docs/HOSTING_COMPARISON.md).

## Lesson 2 — Cloud services and hosting choice

Cloud computing means renting compute/network/storage on demand instead of owning a data-center server. **On-prem** means company owns/runs the hardware. **VM/IaaS** gives more machine control but leaves OS/network operations to you. **PaaS** runs app processes and gives deploy/health/log/network abstractions. **SaaS** is a finished product you use. **Serverless** runs code on managed events/requests; it may scale to zero and is not automatically suitable for a forever-polling worker.

Managed PostgreSQL handles database process/patch/backup features, but your team still owns schema, query safety, credentials, access control, retention decisions and restore exercises. Region is a geographic location; availability zones are separate failure domains in a region. Ephemeral disk is disposable; persistent volume survives app restarts but may restrict multi-instance scaling. Horizontal scaling adds instances; vertical scaling gives one instance more CPU/RAM; autoscaling changes count based on load.

Shared responsibility: provider secures physical/cloud layers; team secures app code, credentials, permissions, schema, safe defaults and customer data. Render is selected because it directly supports Docker web + private services + worker + managed Postgres and Blueprint wiring. Its free tier is not durable enough for this full stack. Railway has usage pricing and volumes but DB backups/operations need checking. Vercel is a great static frontend but Hobby is personal/non-commercial and functions are not a permanent worker. Cloudflare can be excellent after adapting to Workers/Queues and a different persistence architecture. Fly.io, AWS, Google Cloud and Azure can run the stack but require more billing/ops design. Point-in-time sources and comparison are in `docs/HOSTING_COMPARISON.md`.

## Lesson 3 — Docker essentials

Docker packages application runtime and dependencies into an **image**; running an image creates a **container**. Analogy: image = recipe/blueprint, container = one running kitchen made from that recipe. A VM virtualizes a complete OS kernel; a container isolates processes while sharing host kernel. Docker Engine builds/runs containers; Docker Desktop packages Engine and tools for Windows/macOS; CLI sends commands to Engine; registry stores images.

`Dockerfile` instructions: `FROM` chooses a base layer; `WORKDIR` sets working folder; `COPY` adds only selected files; `RUN` executes build-time commands; `ENV` declares defaults; `EXPOSE` documents a listener; `USER` selects identity; `CMD` provides default arguments; `ENTRYPOINT` fixes the startup wrapper; `HEALTHCHECK` reports process health. **Multi-stage build** lets Node/npm and compilers stay in builders while only output/runtime libraries enter final image. Build cache reuses unchanged earlier layers; put lockfiles before source copies.

Container writable filesystem is ephemeral. Docker volume stores state outside the replaceable container. Port mapping publishes host-port → container-port. Container DNS resolves service names on a private Compose network. Image layers make cache-efficient builds but can leak secrets if copied; `.dockerignore` removes `.env`, `.git`, local DB and development junk from build context. Secrets must be runtime env/secret manager, never `ARG`, `ENV` baked into an image or `COPY`.

InvoiceGuard's image builds React, installs runtime Python packages in a build stage, copies migrations/API/provider/static bundle, starts an entrypoint and drops app commands to UID `invoiceguard`. The mock provider gets a persistent SQLite mount; Postgres has a named volume locally. Image build/size are **not verified** until Docker runs.

## Lesson 4 — Docker Compose

Compose describes multiple containers in one YAML project: `db`, `migrate`, `api`, `worker`, `mock-provider`. Compose creates a private network, and `api` can call `mock-provider:8010`; inside API container `localhost:8010` means the API container, not provider. `depends_on` with health/success conditions coordinates startup order; it does not repair runtime outages. Named volumes preserve DB and provider files across container recreation. No `down -v` unless intentionally deleting them.

Migrations are a one-shot service and API/worker wait for completion. `scripts/migrate_with_lock.py` holds a Postgres advisory lock so overlapping platform pre-deploy steps cannot run Alembic simultaneously. Hosted Render gives separate internal service hostnames; Blueprint feeds exact `hostport` into environment, and entrypoint adds `http://` before process startup. This configuration has not been executed because Docker CLI/engine is absent here.

## Lesson 5 — CI/CD and GitHub Actions

Git working tree has edits; staging area is the next commit selection; commit is a local snapshot; remote (`origin`) is another Git repository; push sends commits, fetch reads remote refs, pull fetches plus integrates. Branch isolates work; PR gives review and check results. This project is published at `https://github.com/ZoomFire/invoiceguard-reliability-gateway`; the current local branch tracks `origin/main`.

Continuous Integration runs checks automatically on pushes/PRs. Continuous Delivery keeps every change deployable but waits for approval; Continuous Deployment automatically ships passing changes. GitHub Actions workflow is YAML: event → jobs → steps; runner is temporary VM; service container starts Postgres; artifact can be a build output (none uploaded here); cache reuses downloaded packages. `permissions: contents: read` minimizes token access. No deploy secrets are configured, and untrusted PR jobs do not receive them.

Our `.github/workflows/ci.yml` runs backend integration tests against disposable PostgreSQL and frontend typecheck/lint/Vitest/build. The first GitHub run exposed two outage-test assumptions about the local PostgreSQL port; after switching to a dynamically chosen unused port, current run `48509978216` passed both jobs on `5639d47` with 67 backend tests. Render `autoDeployTrigger: checksPass` waits for linked CI checks, but cloud deploy has not been triggered.

## Lesson 6 — migrations, health, monitoring, rollback

Migration transforms schema between versions. Run it against intended DB before new app receives traffic. PostgreSQL advisory lock serializes simultaneous migration commands, but app/schema compatibility still needs expand/contract discipline. `/health` means process responds; `/ready` also checks DB. If new release fails health, stop routing/promoting it and roll app back to a compatible image; do not blindly downgrade a live financial schema. Backups/restore and rollback are different recovery tools. No hosted runbook/monitoring is active yet.

## Safe local commands

1. Install Docker Desktop and enable Linux containers.
2. `Copy-Item .env.docker.example .env.docker`; replace only the sample local secrets.
3. `docker compose --env-file .env.docker config` checks configuration rendering.
4. `docker compose --env-file .env.docker up --build -d` builds and starts the isolated stack.
5. Check `docker compose --env-file .env.docker ps`, `/health`, `/ready`, `/docs`, then create a local scoped key and test synthetic invoice data.
6. Stop with `docker compose --env-file .env.docker down` (retains named volumes).

These commands are instructions, not completed checks. Don't run them until Docker is installed. Never point container tests at `invoiceguard_dev` or customer data.

## Checkpoint

I will ask seven questions one at a time. Checkpoint one: explain, in your words, the difference between a Docker image and a running container.
