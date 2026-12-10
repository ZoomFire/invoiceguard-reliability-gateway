# Lesson — React, TypeScript and product engineering

This lesson follows the checked-in web app. The site is a client-side React SPA, not an SSR application. CI verifies TypeScript, lint, Vitest, and a Vite production build; browser end-to-end, screen-reader, and full contrast audits are not claimed.

## 1. What does the frontend do?

**Hinglish:** Frontend user ko product samajhne, synthetic scenario chalane, aur authorized workspace mein backend state dekhne/operate karne ka interface deta hai. React UI ko components mein divide karta hai; TypeScript data aur function shapes ko compile-time par check karne mein help karta hai. Browser API/database ka authority source nahi—backend permissions, validation aur persisted status decide karta hai.

InvoiceGuard uses React 19, TypeScript, Vite, React Router, TanStack Query, and Lucide icons. Vite serves local development and bundles static assets; FastAPI can serve `web/dist` when built.

## 2. Product information architecture: public vs workspace

[`main.tsx`](../web/src/main.tsx) composes `BrowserRouter`, `QueryClientProvider`, and `SessionProvider`. Public routes include home/product/features/how-it-works/playground/developers/integrations/security/about. `/app` routes show invoices, jobs, recovery, audit, metrics, and settings.

[`PublicLayout`](../web/src/components/Shell.tsx) provides public navigation/footer. [`WorkspaceLayout`](../web/src/components/Shell.tsx#L158) provides operational navigation, responsive sidebar, and theme controls. Settings is reachable without a key so the operator can enter one; data routes are wrapped in [`WorkspaceGate`](../web/src/components/Shell.tsx#L416), which asks for a key before showing workspace content.

The gate is a UX/navigation guard only. It is not authorization: backend API routes must still authenticate the key, check scopes, and filter by tenant on every request.

## 3. Session and API key handling

[`SessionProvider`](../web/src/session.tsx#L18) holds the API key in React state. It does not persist it to localStorage, sessionStorage, cookies, or the URL; reload clears the key. The theme toggles a `data-theme` attribute on the document root.

The settings screen sends one read request to verify the key, then stores it in session context. Every [`request`](../web/src/api.ts#L22) call attaches `X-API-Key`. The key remains present in browser process memory (including React state/query use); “not persisted” does not mean the key is invisible to browser memory/debugging tools. This is a local operator workspace, not a browser identity provider.

## 4. Typed API boundary and error handling

[`api.ts`](../web/src/api.ts) wraps `fetch`, adds the API prefix and key header, JSON-encodes request bodies, parses JSON, and returns typed results. HTTP errors become `ApiError(status, message, payload)`. Query screens render explicit loading skeletons and `QueryError` messages: 401 authentication failure, 403 scope guidance, and 422 validation details.

Some response calls are generic and `api.create` currently accepts `body: unknown`; TypeScript does not fully verify the invoice request payload shape before sending. The server's Pydantic schema remains authoritative. A future improvement could define a frontend `InvoiceCreate` type shared/generated from OpenAPI while retaining server validation.

The wrapper calls `JSON.parse` for a nonempty response body; malformed JSON currently raises a parse error rather than `ApiError`. Current API responses are JSON, but a defensive production client could classify content-type/parse failures explicitly.

## 5. Server state: queries, cache and polling

Global TanStack Query defaults in [`main.tsx`](../web/src/main.tsx#L39): 5-second `staleTime`, no refetch on window focus, and no automatic retry for queries or mutations. Query keys include resource plus relevant key/page/ID, so distinct tenants/pages are not intentionally aliased in cache.

- Overview metrics refresh every 15 seconds; invoice list is loaded as a page query.
- Invoice detail polls its state every 3 seconds and currently stops when it reaches `accepted`. Other terminal states such as rejected/failed/manual-review are not in that stop condition, so they can continue polling; this is a concrete improvement opportunity.
- Jobs and metrics screens also poll at bounded intervals; do not describe this as server push/WebSocket.
- Queries disable retry. Mutations inherit global `retry: false` to avoid blindly repeating financial POSTs.

## 6. Create invoice form and money in the browser

[`InvoiceCreatePage`](../web/src/pages/WorkspacePages.tsx#L586) holds form state for parties, currency, dates, line items, and a UUID idempotency key initialized once for this intent. It serializes amounts as strings. It calculates a preview using scaled integer cents/BigInt in `decimalUnits` and `calculateCents`, then submits once through `api.create`. The backend recomputes/validates the monetary rule; browser preview is for feedback, not a financial trust boundary.

After the server returns the invoice, UI navigates to its detail page and displays a durable-queued acknowledgement. If the request outcome is uncertain, the user should reuse the same intent/key and must not create a new key for the same potentially accepted request. If the invoice data is changed, the key must represent a new intent; backend fingerprint checking rejects reuse with changed content.

The form is not saved as a draft. A browser reload loses the entered form and in-memory key, a product limitation worth stating in an interview.

## 7. Playground and public product experience

The public pages explain the business problem, architecture, developer contract and boundaries. The playground creates synthetic invoice payloads with integer cents, connects through the actual local API when an API key is present, and displays persisted state as it changes. It does not call a live provider or send real customer transactions. Replaying the same scenario uses the prior body and idempotency key. The invalid-webhook scenario sends a deliberately invalid proof to the local endpoint; the out-of-order injection is explicitly unavailable.

“Live playground” means interactive local demo behavior in this repository. There is no verified public hosted URL or visitor-shared credential.

## 8. Component interactions and a concrete flow

```mermaid
sequenceDiagram
  participant U as Operator
  participant P as React page
  participant Q as TanStack Query mutation
  participant A as Typed API wrapper
  participant F as FastAPI
  participant DB as PostgreSQL
  U->>P: Fill invoice form
  P->>P: Preview totals with integer minor units
  U->>Q: Submit once with stable Idempotency-Key
  Q->>A: api.create(key, JSON body, idem)
  A->>F: POST /api/v1/invoices + X-API-Key
  F->>DB: Authenticate, validate and commit invoice/job
  DB-->>F: Local resource persisted
  F-->>A: 201 invoice, processing_status=queued
  A-->>P: Typed response / ApiError
  P->>U: Navigate to detail and display state
  P->>A: Poll GET while status is nonterminal (current page stops only at accepted)
```

The worker/provider happens after the route has returned; the frontend reads backend state rather than simulating acceptance.

## 9. Accessibility and responsive behavior

Source includes semantic headings/labels, accessible names for controls, navigation aria labels, Escape handling for mobile menus, and sidebar keyboard focus handling. Component tests cover public navigation, Escape close, theme control names, and that the workspace gate does not render protected content without a key.

These source patterns and unit/component assertions are useful evidence, but they do not replace a complete keyboard-only, screen-reader, browser/device, or WCAG contrast audit. Do not claim full accessibility conformance from the existing tests.

## 10. Testing and verified boundary

Seven frontend Vitest tests currently cover the API client and shell components: key header/error conversion/synthetic decimal totals; public navigation/menu/theme; and workspace gating. CI also runs TypeScript typecheck, ESLint, and Vite build. No browser end-to-end tests exercise invoice form submission, workspace API flows, or the full playground. The build output proves static bundle generation, not browser visual quality or production hosting.

## 11. Tradeoffs and alternatives

- **React SPA:** reused typed components and client routing; tradeoff is no server rendering/SEO optimization for dynamic app routes and reliance on API availability.
- **TanStack Query:** cache and polling for async server state; choose intervals carefully to avoid unnecessary read load.
- **In-memory credential:** avoids persistent browser storage for a local demo; reload requires re-entry and it does not replace backend access control.
- **Polling:** easy to understand and works with current status API; WebSocket/SSE could reduce polling at scale but adds connection/state complexity.
- **Frontend decimal preview:** BigInt minor units avoid binary float for this two-decimal demo rule; backend remains authority and jurisdictional/tax rules are not encoded.
- **Generated/shared API types:** could reduce request/response drift; current client has local TS types and some request fields are `unknown`.

## 12. Interview answer

**English:** “I built a React/TypeScript SPA with public product education and a key-gated operator workspace. A typed fetch wrapper adds the API key and converts server errors into UI states; TanStack Query handles cache and bounded polling. The create form uses a stable idempotency key and BigInt-based decimal preview, while FastAPI/PostgreSQL remain the authority. The key stays in memory only, the playground uses synthetic data against a local mock, and the existing seven frontend tests are unit/component tests—not browser end-to-end coverage.”

**Hinglish cue:** public product vs operator UI → typed request/error → async query state → browser guard is not backend auth → local mock/testing limitation.

## 13. Active recall

Trace one create submission from the React form to the API and back. Explain why (a) the idempotency key belongs to one intent, (b) browser validation does not replace server validation, (c) `retry: false` matters for financial mutations, and (d) `WorkspaceGate` is not a security boundary.
