# Frontend architecture

InvoiceGuard's frontend is a React 19 + TypeScript single-page application in `web/`. Vite serves local development requests and proxies `/api`, `/health`, `/ready`, and the OpenAPI routes to the existing FastAPI process. After `npm run build`, FastAPI serves `web/dist` as a same-origin static application when the build output exists.

## Route areas

- Public product site: `/`, `/product`, `/features`, `/how-it-works`, `/playground`, `/developers`, `/integrations`, `/security`, and `/about`.
- Protected workspace: overview, invoices, invoice submission/details, jobs, webhook capability explanation, recovery, audit history, metrics, and API key settings under `/app`.

React Router separates the two page shells. TanStack Query owns server state, bounded polling, and caching. `api.ts` is a small typed HTTP client matching `app/api/v1.py`. `session.tsx` owns the theme and in-memory API key. No credential persistence is used.

## Actual API boundaries

The UI consumes invoice list/read/create, jobs and failed jobs, invoice audit events, recovery, queue metrics, and worker health. Metrics use `ops:read`; heartbeat detail uses the stricter `admin:ops` scope and displays authorization errors when unavailable. A tenant-scoped webhook inbox list is not present; the UI says so and does not create synthetic records. API key issuance/revocation stays in the local operator CLI.

The invoice form mirrors the current schema and computes a display estimate with integer decimal units. The backend remains authoritative. The playground creates only synthetic invoice data and only submits requests when an authenticated API key is connected. Financial POSTs are not retried automatically.

## Serving and local development

```powershell
npm --prefix web install
npm --prefix web run dev
npm --prefix web run typecheck
npm --prefix web run build
```

Run FastAPI at `127.0.0.1:8000` for the Vite proxy. To serve the built site from FastAPI, run `npm --prefix web run build`, then start/restart the API. The API only mounts the SPA when `web/dist/index.html` exists.
