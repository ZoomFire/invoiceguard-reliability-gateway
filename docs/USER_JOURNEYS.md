# User journeys

1. **Understand the product:** Home → Product or How it works → read the implementation boundaries → try the local playground.
2. **Connect a local integration:** Integrations guide → start PostgreSQL/mock/API/worker → issue a narrow key → send the documented sample request.
3. **Connect a workspace:** Workspace → API key & settings → paste a locally issued credential → verify with a tenant-scoped invoice read → key stays in memory.
4. **Submit an invoice:** New invoice → enter parties and line items → keep the generated Idempotency-Key for this intent → submit once → invoice details and persisted timeline.
5. **Inspect work:** Overview → invoice, job, or metrics page → use backend status and event data → refresh/poll only read endpoints.
6. **Recover carefully:** Recovery Center → inspect the persisted failure and safe-to-retry flag → ask the backend to validate retry/reconcile → inspect the resulting job.

The app does not offer signup or frontend key creation. A local operator creates credentials through `scripts.manage_api_key`.
