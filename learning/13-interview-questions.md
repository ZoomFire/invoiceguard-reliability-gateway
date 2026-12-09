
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
