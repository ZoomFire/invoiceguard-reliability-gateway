# Hosting options comparison

**Research checked: 9 December 2026.** Pricing, free limits and plan names change; recheck official pages immediately before provisioning. Prices below are published USD list rates, not an account-specific quote.

| Platform | Frontend | Persistent API | Managed PostgreSQL | Always-on worker | Cost / constraints for this app | Fit |
|---|---|---|---|---|---|---|
| Render | Static site or API-served React build | Docker web service with HTTPS, health checks, private networking | Native managed Postgres | Dedicated background worker | Free web sleeps after 15 idle minutes; free DB expires after 30 days and has no backup; free worker/private services unavailable. Smallest paid services list at $7/mo, Postgres compute $6/mo, disk $0.25/GB. | **Selected**: direct Blueprint and Docker support for all existing processes; paid portfolio setup is simple and durable enough for a demo. |
| Railway | Static hosting or service | Long-running container service | PostgreSQL template/container with volume; verify backup/HA responsibility | Long-running service process | Trial has temporary credits; Hobby is $5/mo with $5 usage included according to current plan docs, then metered usage. Volume makes data persistent but does not by itself make a self-hosted DB managed/backed up. | Good low-complexity alternative if user already has account; still usage billing and DB operations need care. |
| Vercel | Excellent static/React hosting | Functions for request/response work, bounded execution; not this durable loop worker | External managed PostgreSQL | No continuously running worker process | Hobby plan restricted to non-commercial personal use; usage limits and separate DB/worker required. | Frontend-only deployment, not a complete InvoiceGuard stack. |
| Cloudflare | Pages / Workers | Workers are request-oriented; database options differ from PostgreSQL | No native PostgreSQL service in this topology | Queues/consumers can process events, but require adapting the current SQLAlchemy worker/runtime architecture | Generous entry tiers but different data/runtime model and porting effort. | Strong edge alternative after a deliberate architecture rewrite, not a drop-in. |
| Fly.io | Static app via proxy or app container | Long-running Machines | Managed Postgres is a separately priced service | Long-running Machine | Compute is metered by size/region; official pricing currently lists shared 1x 512 MB around $3.19/month in a listed rate table; managed Postgres costs separately. No assumed always-free allowance. | Flexible but more operations and pricing arithmetic than Render. |
| AWS | S3/CloudFront or container service | ECS/Fargate, App Runner or EC2 | RDS/Aurora | ECS service / task | Usually paid resources, region-specific pricing, IAM/networking setup and multiple services. | Production platform, excessive operational scope for first portfolio launch. |
| Google Cloud | Cloud Storage/CDN or Firebase Hosting | Cloud Run | Cloud SQL | Cloud Run worker/Jobs or GKE | Cloud Run has a request-based free allowance, but Cloud SQL and continuously running worker costs are separate; billing account and quota discipline matter. | Viable pay-per-use alternative, more setup for private DB and durable continuous worker. |
| Azure | Static Web Apps | Container Apps / App Service | Azure Database for PostgreSQL | Container Apps worker | Service-specific free quotas, but managed PostgreSQL and always-on compute commonly cost extra; region/plan pricing must be calculated. | Viable enterprise stack, more complex than this project needs. |

## Recommendation and safety decision

Use Render's paid Hobby-level resources for the portfolio architecture, not the free tier. A same-origin API-served frontend, managed PostgreSQL, private provider, and dedicated worker map directly to current code. Expected baseline is about $27.55/month for the selected smallest compute/storage components, before usage/tax. No resources have been created and no billing has been activated. The user must review the final dashboard estimate and authorize billing before provisioning.

If a zero-cost-only requirement is imposed, deploy the static public website alone and label API/workspace features as local-only. That would not meet the brief's complete functional deployment requirement, so it is not reported as a successful InvoiceGuard deployment.

## Official sources

- Render [free instance limitations](https://render.com/docs/free), [pricing](https://render.com/pricing), [Blueprint specification](https://render.com/docs/blueprint-spec), [Docker deploys](https://render.com/docs/docker), [background workers](https://render.com/docs/background-workers), [private networking](https://render.com/docs/private-network), and [persistent disks](https://render.com/docs/disks).
- Railway [plans](https://docs.railway.com/pricing/plans), [free plan](https://docs.railway.com/pricing/free-plan), [pricing FAQs](https://docs.railway.com/pricing/faqs), and [volumes](https://docs.railway.com/volumes).
- Vercel [limits](https://vercel.com/docs/limits) and [fair-use guidelines](https://vercel.com/docs/limits/fair-use-guidelines).
- Fly.io [resource pricing](https://fly.io/docs/about/pricing/).
- Google Cloud [Cloud Run pricing](https://cloud.google.com/run/pricing).

Cloudflare, AWS and Azure were screened for architecture suitability, not priced to a complete account-specific estimate. Verify them from their respective current official pricing calculators before reconsidering.
