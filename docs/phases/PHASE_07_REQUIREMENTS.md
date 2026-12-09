# InvoiceGuard — Phase 7: Premium Full Website, Product Experience & Frontend Engineering

Continue working on our existing InvoiceGuard project.

Act as a multidisciplinary team consisting of:

- Principal Frontend Engineer
- Senior Full-Stack Engineer
- Senior Product Designer
- UI/UX Architect
- Creative Developer
- Interaction Designer
- Accessibility Engineer
- Performance Engineer
- Quality Assurance Engineer
- Personal Technical Mentor

## 1. Main objective

Do not build just an administrative dashboard.

Build a complete, premium, visually exceptional, interactive and fully functional SaaS website and web application for InvoiceGuard.

The product must feel like a mature technology platform built by an experienced engineering and product design team.

Users should enjoy exploring the website, interacting with its components, understanding its functionality and using its features.

Pay attention to every small detail.

The quality of interaction, visual hierarchy, typography, spacing, responsiveness, animations, loading states, buttons, navigation and error handling must be consistently excellent.

Avoid the appearance of a generic AI-generated or vibe-coded website.

## 2. Preserve existing engineering work

Before implementing anything:

- Inspect the complete repository.
- Review existing frontend files.
- Review backend API contracts.
- Verify previous phases.
- Inspect Git status and existing changes.
- Execute relevant tests.
- Understand existing authentication and authorization.
- Understand the invoice lifecycle.
- Understand background workers, queues and reconciliation.
- Understand existing simulation capabilities.

Do not restart the project from scratch.

Do not rewrite working backend functionality unnecessarily.

Do not break existing API contracts.

Preserve unrelated user changes.

Save this specification as:

docs/phases/PHASE_07_REQUIREMENTS.md

This specification supersedes previous Phase 7 visual design requirements while retaining all existing functional, security and educational requirements.

## 3. Design philosophy

Take inspiration from the design principles of:

- Apple
- Linear
- Stripe
- Vercel
- Raycast
- Framer

Do not directly copy their branding or proprietary designs.

Combine:

- Apple's attention to small details.
- Linear's typography and visual hierarchy.
- Stripe's product storytelling.
- Vercel's developer experience.
- Raycast's polished interactions.
- Framer's purposeful motion design.

The visual identity must be original to InvoiceGuard.

Create a coherent product identity rather than combining disconnected templates.

## 4. Complete website architecture

Separate the experience into two connected parts.

### A. Public marketing and product website

Create:

- Home
- Product
- Features
- How It Works
- Live Playground
- Developers
- API Documentation
- Integration Guide
- Security and Reliability
- About

### B. Authenticated product workspace

Create:

- Overview
- Invoice Explorer
- Invoice Submission
- Invoice Details
- Processing Jobs
- Webhook Explorer
- Recovery Center
- Audit Logs
- Operational Metrics
- Settings where supported
- API Key Management where supported

Every page must have a clear purpose.

Do not create empty routes or unnecessary placeholder pages.

Ensure smooth navigation between the public website, live playground and product workspace.

## 5. Original brand identity

Create a refined InvoiceGuard visual identity.

Define:

- Logo or original logomark.
- Brand typography.
- Primary accent color.
- Neutral color palette.
- Surface colors.
- Border colors.
- Semantic status colors.
- Iconography system.
- Visual spacing system.
- Light theme.
- Dark theme.
- Favicon.
- Page metadata.
- Social sharing metadata.

Prefer a restrained, professional visual language.

Avoid excessive purple gradients, generic glowing blobs and unnecessary glassmorphism.

Use depth and visual effects only where they improve the experience.

Ensure that both light and dark themes are intentionally designed, not simply color-inverted versions.

## 6. Premium homepage

Create an exceptional homepage with strong product storytelling.

### Navigation

Implement:

- Premium responsive navbar.
- Original InvoiceGuard logo.
- Product navigation.
- Features navigation.
- Developers navigation.
- Security navigation.
- Live demo access.
- Workspace access.
- Theme switcher.
- Responsive mobile menu.

Navigation must remain readable, accessible and consistent while scrolling.

### Hero section

Suggested headline:

Every invoice. Every transaction. Protected.

Suggested supporting text:

Reliable e-invoicing infrastructure built to prevent duplicate transactions, recover failures and deliver operational visibility.

Create two clear actions:

- Explore Live Demo
- Read Documentation

Build an original interactive hero visualization showing:

ERP → InvoiceGuard → Queue → Worker → External Provider → Reconciliation.

Use purposeful motion to illustrate the flow of an invoice through the system.

The visualization should respond to user interaction.

Clearly label conceptual visualizations as illustrative.

Do not represent decorative animations as live production activity.

### Product demonstration section

Show realistic product previews featuring:

- Invoice transaction timeline.
- Failure recovery.
- Secure webhook processing.
- Duplicate prevention.
- Operational monitoring.

Use actual application screenshots or working embedded product components wherever practical.

### Problem and solution section

Explain:

- Why duplicate invoices happen.
- Why external API timeouts are dangerous.
- Why webhooks can arrive multiple times.
- Why manual recovery is difficult.
- How InvoiceGuard addresses these problems.

Create clear visual storytelling rather than large walls of text.

### Feature showcase

Create engaging feature sections for:

- Idempotency.
- Durable job processing.
- Intelligent retry scheduling.
- Transaction reconciliation.
- Webhook security.
- Auditability.
- Tenant isolation.
- Developer observability.

Each feature should have a meaningful visual demonstration or interaction.

Avoid repeating the same card layout for every section.

### Interactive architecture section

Create an interactive architecture explorer.

Users should be able to select a component and understand:

- What it does.
- Why it exists.
- What technologies it uses.
- How it communicates with other components.
- What happens when it fails.

### Developer section

Show actual API examples.

Include:

- Python examples.
- JavaScript examples.
- curl examples.
- Request headers.
- Example responses.
- Copy-code controls.
- API integration steps.

All examples must match the actual backend API contracts.

### Final call to action

Encourage users to explore the live playground or launch the workspace.

Do not add fake pricing, fake testimonials, fake customer logos or fabricated usage statistics.

### Footer

Create a professional footer with:

- Product navigation.
- Developer resources.
- Security information.
- Documentation.
- Repository link if verified.
- Project information.
- Appropriate independent portfolio project disclaimer.

## 7. Product and feature pages

Create thoughtful individual product sections or pages explaining:

- Reliable invoice processing.
- Duplicate transaction protection.
- Background job processing.
- Retry and reconciliation.
- Webhook security.
- Operational visibility.

Each page should communicate:

- The real-world problem.
- The proposed solution.
- How the feature works.
- Interactive visual examples.
- Relevant backend architecture.
- Practical use cases.
- A clear next action.

Do not present InvoiceGuard as an official Marmin product.

Do not claim real-world customer adoption, certification or regulatory compliance.

## 8. Interactive How It Works page

Create a visually engaging step-by-step product experience.

Allow users to explore:

1. Invoice submission.
2. Request validation.
3. Idempotency checking.
4. Database persistence.
5. Durable job creation.
6. Background worker processing.
7. External provider communication.
8. Retry scheduling.
9. Transaction reconciliation.
10. Webhook processing.
11. Final invoice state.
12. Audit history.

Use interactive diagrams, animated connection paths, expandable explanations and meaningful tooltips.

Provide a distinction between conceptual architecture demonstrations and live execution.

Make the experience understandable even to a nontechnical user while providing deeper technical details for developers.

## 9. Live Playground — flagship product experience

This must be the strongest feature of the website.

Create a highly polished interactive playground where users can safely experience real InvoiceGuard behavior.

Include scenarios supported by the actual backend:

- Successful invoice processing.
- Duplicate invoice submission.
- Provider timeout.
- Timeout after provider acceptance.
- Temporary provider outage.
- Rate limiting.
- Transaction reconciliation.
- Duplicate webhook.
- Invalid webhook signature.
- Out-of-order webhook.
- Worker recovery where safely supported.

Design the playground as a guided interactive workspace.

Include:

- Scenario selection.
- Clear scenario description.
- Synthetic invoice configuration.
- Execute simulation control.
- Actual API request.
- Actual API response.
- Live transaction status.
- Worker processing timeline.
- Retry countdown based on persisted schedule.
- Reconciliation observations.
- Provider-side observations where available.
- Final outcome.
- Explanation of why the system behaved that way.

Use smooth animations to communicate real state changes.

Do not create fake frontend-only simulations when the feature claims to execute actual backend operations.

Do not fabricate response times, retry attempts or recovery outcomes.

Use an isolated synthetic demo environment.

Protect all simulation endpoints with appropriate authorization, resource quotas and tenant isolation.

Never allow public visitors to submit real financial transactions to external providers.

## 10. Developer experience

Build a premium developer portal.

Include:

- Quickstart guide.
- Authentication guide.
- API reference.
- Invoice submission guide.
- Idempotency guide.
- Webhook integration guide.
- Error handling guide.
- Retry and reconciliation guide.
- Example requests.
- Example responses.
- Integration architecture.

Add:

- Syntax highlighting.
- Code language tabs.
- Copy-to-clipboard controls.
- Documentation search.
- Clear section navigation.
- Deep links.
- Endpoint method labels.
- Expandable request and response details.

Use the actual OpenAPI schema.

Link to the existing Swagger documentation where appropriate.

Do not duplicate documentation in a way that creates inconsistent API contracts.

## 11. Product workspace design

The workspace must be a usable enterprise application, not just a collection of KPI cards.

Create:

- Responsive application shell.
- Collapsible navigation.
- Workspace indicator.
- Breadcrumbs.
- Global search where supported.
- Page-specific actions.
- Theme controls.
- Contextual help.
- System health indicators.
- Clear navigation between related entities.

Make the application visually consistent with the public website.

Avoid excessive dashboard clutter.

Prioritize operational workflows.

## 12. Invoice submission experience

Create an excellent invoice creation workflow.

Include:

- Clear form sections.
- Seller and buyer information.
- Invoice details.
- Dynamic line items.
- Currency selection where supported.
- Tax information.
- Financial summary.
- Inline validation.
- Helpful error messages.
- Submission confirmation.
- Appropriate draft behavior.
- Idempotency protection.

Make adding and removing line items smooth and intuitive.

Preserve the same idempotency key for retries of the same submission intent.

Never trust frontend monetary calculations as authoritative.

Use actual backend validation.

After successful submission, guide the user to the invoice detail and processing timeline.

## 13. Invoice Explorer

Build a powerful and elegant data exploration experience.

Include:

- Search.
- Server-side pagination.
- Status filtering.
- Supported date filtering.
- Sorting.
- Column controls where useful.
- Clear status indicators.
- Row-level actions.
- Invoice details navigation.
- Responsive table behavior.
- Contextual empty states.

Ensure every filter, control and action works with actual backend data.

Make the table feel responsive and lightweight.

Avoid cramped layouts and excessive nested cards.

## 14. Invoice Details

Create a comprehensive invoice detail experience.

Include:

- Invoice overview.
- Seller and buyer details.
- Financial totals.
- Line items.
- Current processing state.
- Provider reference.
- Processing attempts.
- Webhook events.
- Associated jobs.
- Audit history.
- Correlation IDs.
- Authorized recovery actions.

Build a visually polished transaction timeline using actual persisted backend events.

Make failures understandable.

Clearly explain when an invoice requires human review.

Do not present an uncertain invoice as successfully processed.

## 15. Operational monitoring pages

Implement fully functional pages for:

- Processing Jobs.
- Webhooks.
- Recovery Center.
- Audit Logs.
- Operational Metrics.

Each page must have:

- Meaningful information hierarchy.
- Actual backend data.
- Relevant search and filtering.
- Useful details views.
- Clear loading states.
- Empty states.
- Error states.
- Responsive layouts.
- Appropriate permissions.

Ensure users can navigate between related invoices, jobs, webhook events and audit records.

Use safe recovery actions supported by the backend.

Never introduce unsafe blind resubmission functionality.

## 16. Design system and component library

Build reusable components with consistent behavior.

Include:

- Buttons.
- Icon buttons.
- Inputs.
- Selects.
- Search fields.
- Dropdown menus.
- Tooltips.
- Popovers.
- Dialogs.
- Drawers.
- Tabs.
- Tables.
- Pagination.
- Status indicators.
- Toast notifications.
- Skeleton loaders.
- Empty states.
- Error states.
- Confirmation dialogs.
- Code blocks.
- Timelines.
- Metric visualizations.
- Charts.

Define design tokens for:

- Color.
- Typography.
- Spacing.
- Border radius.
- Shadows.
- Motion.
- Focus states.
- Component sizing.

Every component must have consistent default, hover, active, focus, disabled and loading states.

Prefer accessible component primitives where appropriate.

Do not unnecessarily reinvent reliable existing components.

## 17. Micro-interactions and attention to detail

Pay special attention to the small details that distinguish premium software.

Implement purposeful interactions such as:

- Subtle button press feedback.
- Smooth hover transitions.
- Consistent focus indicators.
- Dropdown entrance and exit transitions.
- Smooth accordion expansion.
- Copy-button success feedback.
- Toast notifications.
- Clear form submission feedback.
- Animated status transitions.
- Smooth skeleton-to-content transitions.
- Accessible dialog transitions.
- Keyboard-friendly command navigation where useful.

Use an established motion library only if justified.

Keep animations smooth and restrained.

Avoid animating every element unnecessarily.

Support prefers-reduced-motion.

Do not make users wait for decorative animations before they can complete tasks.

## 18. Typography and visual hierarchy

Create a professional typography system.

Use suitable high-quality fonts with reliable fallbacks.

Define:

- Display headings.
- Page headings.
- Section headings.
- Body text.
- Supporting text.
- Labels.
- Numeric metrics.
- Code typography.

Ensure consistent:

- Font weights.
- Line heights.
- Letter spacing.
- Text alignment.
- Paragraph width.
- Heading spacing.

Use tabular numerals where helpful for financial values and operational metrics.

Avoid tiny unreadable text and oversized headings inside functional application screens.

## 19. Responsive implementation

Implement and verify all major pages at:

- 360px
- 390px
- 430px
- 768px
- 1024px
- 1280px
- 1440px
- 1920px

Do not treat responsive design as simply shrinking the desktop layout.

Create appropriate experiences for mobile, tablet and desktop.

Verify:

- Navbar behavior.
- Sidebar behavior.
- Hero section.
- Text wrapping.
- Interactive architecture diagrams.
- Tables.
- Forms.
- Buttons.
- Charts.
- Dialogs.
- Mobile menus.
- Documentation navigation.
- Footer.

Avoid horizontal page overflow, clipped content, overlapping components and inaccessible touch targets.

Ensure that all functionality remains usable on mobile devices.

## 20. Accessibility and usability

Follow practical WCAG 2.2 AA design principles.

Implement:

- Semantic HTML.
- Visible keyboard focus.
- Appropriate color contrast.
- Accessible form labels.
- Keyboard-operable components.
- Accessible dialogs.
- Focus management.
- Screen reader announcements.
- Reduced-motion support.
- Accessible validation messages.
- Status indicators that do not depend only on color.

Do not claim formal accessibility compliance without sufficient evidence.

## 21. Frontend architecture

Use the existing appropriate frontend stack.

Prefer:

- React.
- TypeScript.
- Vite.
- Tailwind CSS.
- React Router.
- TanStack Query.
- Accessible component primitives.
- Lucide icons.
- Appropriate charting library.
- Vitest.
- React Testing Library.
- Playwright.

Use a motion library where genuinely useful.

Do not add unnecessary dependencies.

Maintain:

- Clear component architecture.
- Feature-based organization.
- Reusable layouts.
- Typed API clients.
- Consistent error handling.
- Secure authentication.
- Maintainable styling.
- Appropriate server-state management.

Do not place the entire application in one large React component.

## 22. Real API integration

Inspect the actual backend before connecting features.

Implement:

- Typed API client.
- Request and response validation where justified.
- Authentication handling.
- Query caching.
- Cache invalidation.
- Appropriate polling.
- Request cancellation.
- Loading states.
- Error handling.
- Retry behavior appropriate to each operation.

Never automatically retry non-idempotent financial submissions without verified safety.

Do not invent API endpoints or response fields.

If a required endpoint is missing, implement the smallest justified secure addition with tests.

Do not rewrite the entire backend.

All operational statistics must come from actual backend data.

Clearly label synthetic demo data.

## 23. Frontend security

Ensure:

- No privileged API keys in frontend source code.
- No secrets in Vite public environment variables.
- No production provider credentials in browser bundles.
- No credentials in URLs.
- No long-lived privileged tokens in localStorage.
- Proper authorization error handling.
- Secure tenant isolation.
- Protected administrative controls.
- Restricted public demo sessions.
- Appropriate CORS configuration.
- Appropriate CSRF safeguards if cookies are used.

Use an architecture consistent with our existing security implementation.

Backend authorization must remain authoritative.

## 24. Performance optimization

The website must feel fast and responsive.

Implement where appropriate:

- Route-based code splitting.
- Lazy loading.
- Efficient image loading.
- Optimized SVG assets.
- Font loading optimization.
- Appropriate caching.
- Debounced search.
- Server-side pagination.
- Efficient rendering.
- Reduced bundle size.
- Controlled animation complexity.

Avoid large autoplay videos or heavy 3D effects that damage the experience.

Only introduce advanced visual effects if the performance impact is justified.

Measure actual performance using available browser tools.

Do not fabricate Lighthouse scores or Core Web Vitals.

## 25. Every interaction must work

Perform a complete interaction audit.

Inspect:

- Every button.
- Every link.
- Every navigation item.
- Every dropdown.
- Every search field.
- Every filter.
- Every tab.
- Every form.
- Every dialog.
- Every theme control.
- Every copy-code control.
- Every simulation control.
- Every operational action.

Create an interaction inventory documenting:

- Page.
- Component.
- Expected behavior.
- Implemented behavior.
- Test status.
- Remaining limitations.

Remove dead buttons and placeholder interactions.

If functionality is unavailable, clearly communicate that limitation.

Do not create decorative controls that suggest unsupported functionality.

## 26. Mandatory browser visual inspection

Use available browser automation tools and Playwright to open the actual application.

Capture and inspect screenshots of every major page.

Test desktop, tablet and mobile layouts.

Review:

- Typography.
- Spacing.
- Alignment.
- Color consistency.
- Component consistency.
- Visual hierarchy.
- Navigation.
- Buttons.
- Interaction feedback.
- Overflow.
- Accessibility.
- Light theme.
- Dark theme.

Do not consider implementation complete after generating JSX and CSS.

Actually render the application.

Inspect the result.

Identify problems.

Fix them.

Render again.

Repeat until major visual and functional issues are resolved.

Save screenshots under:

docs/screenshots/

If browser inspection is unavailable, clearly report the blocker rather than claiming successful visual verification.

## 27. Testing

Execute:

- TypeScript type checking.
- Frontend linting.
- Unit tests.
- Component tests.
- Browser-based integration tests.
- End-to-end tests.
- Backend regression tests.
- Production build.

Verify critical workflows:

- Landing page to live playground.
- Landing page to workspace.
- Invoice creation.
- Duplicate request handling.
- Invoice status updates.
- Failure simulation.
- Timeout reconciliation.
- Webhook monitoring.
- Authorized recovery.
- Theme switching.
- Mobile navigation.
- Responsive forms.
- Authentication and authorization errors.

Fix actual failures.

Do not hide TypeScript errors or suppress tests merely to make the build pass.

## 28. Mandatory Build and Learn methodology

Codex will implement the code, but I must understand every important concept.

Teach me in simple Hinglish:

- HTML and CSS.
- JavaScript.
- TypeScript.
- React.
- JSX.
- Components.
- Props.
- State.
- Hooks.
- React rendering.
- Routing.
- API integration.
- Server state.
- TanStack Query.
- Caching.
- CSS Grid.
- Flexbox.
- Responsive design.
- Design systems.
- Micro-interactions.
- Accessibility.
- Browser security.
- Frontend performance.
- Testing.
- Product engineering.

For every significant feature, explain:

1. What is the concept?
2. Why is it needed?
3. How does it work?
4. How are we using it?
5. Which source files implement it?
6. What are the important functions?
7. What happens when it fails?
8. What might an interviewer ask?

Show actual source code references with file paths and line numbers.

Do not dump entire files into the chat.

Teach incrementally while implementing.

## 29. Implementation sequence

Do not attempt to build everything as one giant unverified change.

Implement and verify in this order:

Stage A: Existing project audit.

Stage B: Brand identity and design system.

Stage C: Responsive public website navigation and footer.

Stage D: Premium homepage.

Stage E: Product and feature pages.

Stage F: Interactive How It Works page.

Stage G: Developer portal.

Stage H: Live Playground.

Stage I: Application workspace shell.

Stage J: Invoice submission and management workflows.

Stage K: Operational monitoring and recovery pages.

Stage L: Micro-interactions and visual polish.

Stage M: Mobile and tablet optimization.

Stage N: Accessibility and security verification.

Stage O: Browser testing and visual refinement.

Stage P: Production build and documentation.

After each stage:

- Verify the implementation.
- Inspect the relevant browser rendering.
- Explain the important concepts.
- Run appropriate tests.
- Update progress.
- Fix issues before continuing.

Do not stop after creating a design proposal.

Prioritize the complete working product experience over unnecessary decorative complexity.

## 30. Documentation

Create or update:

- docs/FRONTEND_ARCHITECTURE.md
- docs/DESIGN_SYSTEM.md
- docs/PRODUCT_REQUIREMENTS.md
- docs/USER_JOURNEYS.md
- docs/INTERACTION_AUDIT.md
- docs/RESPONSIVE_AUDIT.md
- docs/ACCESSIBILITY.md
- docs/FRONTEND_SECURITY.md
- docs/FRONTEND_PERFORMANCE.md
- docs/TEST_REPORT.md
- docs/KNOWN_LIMITATIONS.md
- learning/09-frontend-engineering.md
- learning/13-interview-questions.md
- learning/14-debugging-journal.md
- learning/15-technical-glossary.md
- learning/16-learning-progress.md
- learning/17-code-walkthrough.md
- learning/18-revision-cheatsheet.md

Maintain meaningful conventional Git commits.

Never commit secrets.

Preserve unrelated user changes.

## 31. Final acceptance criteria

The frontend is complete only when:

- The public website is visually polished and functional.
- Users can understand the product without opening the dashboard.
- The public website and workspace share a coherent visual identity.
- Every major page has a clear purpose.
- The live playground executes actual supported backend workflows.
- All primary user journeys work.
- Important controls are functional.
- Actual data is displayed correctly.
- Responsive layouts are verified.
- Light and dark modes are consistent.
- Accessibility issues are addressed.
- Security boundaries remain intact.
- Browser console errors are resolved or documented.
- Type checking passes.
- Production build succeeds.
- Tests pass or remaining failures are explicitly documented.
- Actual screenshots are captured where tooling permits.
- Remaining limitations are disclosed.

## 32. Final instruction

Do not build a generic dashboard.

Do not produce a template-like landing page.

Do not prioritize quantity of pages over quality of experience.

Think carefully about every detail, from the position of a navigation item to the loading state of an invoice submission.

The experience should be engaging, intuitive, trustworthy, responsive and technically impressive.

Create a product that users genuinely enjoy exploring.

Start by auditing the existing repository, defining the visual identity and building the complete product experience.

Implement the website step by step, inspect every major result and teach me the concepts throughout.

Start implementation now.