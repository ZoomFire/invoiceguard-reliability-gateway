# Interaction audit

## Evidence labels

- **Browser smoke:** page rendered in the local Vite browser and URL/heading observed.
- **Browser exercised:** interaction was activated and its visible/state result checked.
- **Component test:** Vitest + React Testing Library exercised behavior in jsdom.
- **Source-only / gated:** implementation inspected, but protected operation was not executed against a connected workspace.
- **Not verified:** no executed evidence yet.

## Pages and interactions

| Page/area | Expected behavior | Actual observation | Status |
|---|---|---|---|
| Public home | Brand, hero, navigation, architecture and footer render | Hero and page DOM visible; screenshot visually inspected in local browser | Browser smoke |
| Product, Features, How it Works, Developers, Integrations, Security, About | Route to the correct page | Each route produced the expected page heading | Browser smoke |
| Playground | Explain local synthetic scenarios; API actions only with local credential | Route rendered; scenarios were not submitted because no test key was connected to the active dev API | Source-only / gated |
| Public navigation | Mobile menu opens, route selection closes it, Escape closes it | Menu opened, Product route worked, Escape closed menu | Browser exercised + component tests |
| Theme | Toggle light/dark tokens and accessible label | Both states observed; returned to light before browser session ended | Browser exercised + component test |
| Architecture/pipeline selectors | Update explanatory copy | Source/DOM controls present; selector changes not exercised in this pass | Source-only |
| Developer examples | Tabs switch code; copy button copies active sample | Not exercised | Not verified |
| API reference | Open local OpenAPI docs | `/docs` returned HTTP 200 during backend startup check; blank-target click behavior not exercised | Smoke only |
| Workspace overview, invoice list/new/detail, job list/detail, webhooks, recovery, audit, metrics, settings | Show authorized tenant data/actions or safe gate | All 11 route patterns rendered. Without a connected key, protected pages showed connect-workspace gate; no tenant data or mutation was exercised in browser | Browser smoke / gated |
| Workspace key session | Verify a local key, hold in memory, disconnect | Source implements this; no test key entered into browser | Source-only |
| Search/filter/pagination/details | Query API and update visible rows | Not exercised with connected tenant data | Not verified |
| Invoice creation | Validate totals and submit once with stable idempotency key | Unit test covers synthetic integer-cent totals; backend integration tests cover real API create/idempotency. Browser submission not exercised | Component/backend tests; browser gated |
| Recovery controls | State- and scope-checked operation | Backend tests cover scope/state checks. Browser operation not invoked | Backend tests; browser gated |
| Webhook inbox | Clearly disclose missing list route | UI states browsing unavailable instead of fabricating events | Source/browser smoke |
| Copy-code | Copy selected developer snippet | Not exercised | Not verified |

## Automated frontend component suite

`npm test` runs 7 Vitest tests: API key header/one request, standardized 401 `ApiError`/no automatic retry, synthetic totals in cents, public route navigation, Escape dismissal, theme state and naming, and protected workspace gating. It does not cover every table/form/dialog, every error/loading/empty state, or full API-backed browser journeys.

## Remaining audit work

Automated Playwright user journeys, connected test-tenant forms/search/recovery, clipboard behavior, workspace mobile drawer/focus management, keyboard-only path audit, and playground action controls remain unverified. Keep these explicit follow-ups rather than treating source existence as proof.
