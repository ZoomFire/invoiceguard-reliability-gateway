# Architecture decision interview guide

| Decision | Problem / selected approach | Alternatives and tradeoff | When another approach fits better |
|---|---|---|---|
| Python + FastAPI | Typed API, Pydantic validation, OpenAPI and async-capable ASGI; familiar and quick for this portfolio | Flask/ Django / Go / Java; framework richness, ecosystem, throughput/team skills vary | Choose another stack for existing org standards, CPU-heavy work or team expertise |
| PostgreSQL + SQLAlchemy | Relational constraints and ACID transactions coordinate invoice, idempotency and job writes | MongoDB or separate KV store; can scale/document-flexibly but complicates cross-record invariants | Use document DB when aggregate access dominates and relational constraints are not central |
| PostgreSQL-backed queue | Small system shares durable transactions and avoids operating broker | Redis/RabbitMQ/Kafka offer different throughput/retention/fanout semantics and add operations | Migrate when measured DB queue contention, replay/fanout or throughput requirements justify it |
| Idempotency + unique constraints | Client retry and concurrent requests safely map to one local invoice | Client-side dedupe or preflight SELECT races | Keep DB uniqueness as invariant; enrich API validation for usability |
| SHA-256 fingerprint | Detect same key reused with changed normalized request | Store canonical JSON or keyed digest | Persist canonical payload when explainability/replay is required and data policy permits |
| Worker + reconciliation | Avoid blocking clients and avoid blind retries after uncertain provider effects | Synchronous request or broker-based workers | Synchronous flow only for fast, deterministic, non-critical side effects |
| Independent mock provider | Deterministic network/failure testing without real calls | Recorded fixtures, provider sandbox | Sandbox/contract tests before claiming compatibility; never treat mock as contract proof |
| API keys + scopes | Machine-to-machine access with simple scoped credentials | OAuth client credentials/JWT/session identity | OAuth when delegated identity, broad ecosystem interoperability or centralized IAM is required |
| HMAC webhook verification | Shared-secret authentication of callback body | Asymmetric signatures, mTLS | Use provider's published protocol; rotate/manage keys centrally at scale |
| React + TypeScript | Interactive multi-route portfolio product with typed API boundary | Server-rendered HTML/other UI frameworks | SSR when search/indexing, first paint or server-side data access justifies complexity |
| GitHub Actions CI + Docker configuration | CI gives repeatable quality gates; Dockerfile/Compose define a portable runtime recipe but have not been built or run | VM scripts/other CI; buildpack or managed runtime | Choose the deployment mechanism the team can operate, then test the actual packaged artifact |
| Separate API, worker and mock processes | Separates request handling, background work and provider simulation; the local worker is a separate process and Compose/Render describe multi-service topology | Single combined process or managed queue | Separate services when lifecycle, scaling or failure isolation justifies the operational cost; hosted topology still needs deployment validation |

Answer shape: name the constraint, compare two plausible options, explain the choice and what evidence would make you change it. Avoid “X is always best.”

**Evidence boundary:** GitHub Actions run [48520519723](https://github.com/ZoomFire/invoiceguard-reliability-gateway/actions/runs/48520519723) passed the configured CI jobs on commit `c62f63b`. It does not build or deploy the Docker image. Docker/Compose and Render entries above describe repository configuration; no cloud service or public URL is verified.
