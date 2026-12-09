# Tenant isolation

The authenticated API-key row is the only public source of tenant identity. No request accepts a tenant ID for data selection. Invoice create passes `principal.tenant_id` into the repository; read/list, idempotency replay, jobs, provider submissions, audit events, recovery and queue metrics include the same tenant predicate. A random UUID does not grant object access: a cross-tenant object resolves as 404.

Workers are internal service actors and claim eligible jobs across tenants. The claimed job's tenant is retained on its records and audit events. Webhook tenant attribution is resolved from the signed provider account ID through `webhook_integrations`; it is never taken from an unsigned header or a client-selected tenant.

This is application-enforced shared-schema isolation. PostgreSQL row-level security is not enabled; it is a possible defense in depth if database roles and transaction-local tenant context are designed carefully. Current app DB roles can access rows directly, so API query scoping remains a critical boundary.
