# Phase 7 — Frontend engineering (Hinglish)

## React components and JSX

React component ek reusable function hai jo UI return karta hai. JSX HTML jaisa syntax hai jo TypeScript expressions ke saath browser elements banata hai. `HomePage`, `InvoiceListPage`, aur `InvoiceDetailPage` alag components hain, isliye public product site aur operator workflows ek huge component mein mix nahi hote.

## State and event handling

`useState` us local value ko rakhta hai jo badalne par component ko dobara render karata hai. Playground ka selected scenario, invoice form ke fields, theme, aur one-tab API key state examples hain. Buttons state setter call karte hain; React nayi state se UI render karta hai.

## Routing

React Router URL ko page tree se map karta hai. Public pages `PublicLayout` share karte hain; `/app/...` routes `WorkspaceLayout` share karte hain. `WorkspaceGate` bina API key ke protected data pages ko connect-key screen par rokta hai. Ye UX guard hai; backend `require_scope` hi actual authorization karta hai.

## API client and server state

`web/src/api.ts` `X-API-Key`, idempotency headers, typed path shapes, aur structured errors handle karta hai. TanStack Query invoices/jobs/metrics/audit ko server state ke roop mein rakhta aur read endpoints ko bounded intervals par refresh karta hai. Financial create ek mutation hai; query retry globally disabled hai.

## Financial values

JavaScript `Number` binary floating-point hota hai, isliye currency math ke liye decimal fraction seedha add/multiply nahin karna chahiye. Invoice form decimal strings parse karke BigInt cents/milli-units mein line extension calculate karta hai; `app/schemas/invoice.py` backend `Decimal` aur half-up rounding se authoritative total validate karta hai.

## Responsive design and accessibility

CSS Grid/Flexbox wide layouts ko smaller screens par single-column mein reflow karte hain. `@media` breakpoints workspace sidebar ko drawer banate hain. Labels, focus-visible rings, textual statuses, keyboard-operable scenario/step selectors, aur `prefers-reduced-motion` practical accessibility support dete hain. Browser/AT audit abhi verify nahin hua.

## Browser credential boundary

API key React memory mein rahti hai, `localStorage` mein nahin. Reload par user ko phir connect karna padta hai; ye long-lived browser storage risk ko reduce karta hai. Server har request par tenant/scope check karta hai. Frontend hiding security boundary nahin hai.

## Interview prompt

**Why use server state tooling for job views, but local state for form inputs?**

Server state remote API se aati hai, loading/error/polling/caching lifecycle rakhti hai. Form draft state current UI interaction hoti hai aur remote data source nahin. Dono ko mix karne se invalidation aur save semantics confusing ho sakte hain.
