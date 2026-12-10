# Frontend and product engineering

The product site is React 19 + TypeScript + Vite. `web/src/main.tsx` composes public routes and gated workspace routes; `api.ts` provides typed HTTP calls; `session.tsx` keeps theme and entered API key in app memory. TanStack Query manages server state and bounded polling where present. The UI displays queued/failed/accepted backend state rather than pretending the provider call is synchronous.

## Interview answer: why build a public product experience?

“A recruiter should understand the user problem, product behavior and system boundaries before reading an admin table. The public site explains the integration and architecture; the key-gated workspace demonstrates operational flows using a connected local key. Separating public product education from sensitive operations improves clarity without embedding a shared credential.”

Hinglish: website sirf dashboard nahi; pehle user ko samajh aata hai product kyu hai, phir authorized user operational state dekh sakta hai.

## Practice

Open `web/src/pages/WorkspacePages.tsx`: trace one invoice query and one mutation to `web/src/api.ts`. Explain loading/error/empty states, when query invalidation or polling is used, and why financial POST mutation is not automatically retried. Browser E2E and screen-reader/contrast audits remain unverified.
