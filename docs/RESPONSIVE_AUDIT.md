# Responsive layout audit

## Executed checks

The local browser loaded 20 route patterns at viewport widths 360, 390, 430, 768, 1024, 1280, 1440 and 1920 CSS pixels (height 900px). Each check compared `documentElement.scrollWidth` and `body.scrollWidth` to the viewport's layout width. After the fix, all **160 route/viewport combinations had no document-level horizontal overflow**. Console warnings/errors were empty. This is a DOM geometry check plus one visually inspected homepage screenshot, not a saved per-page screenshot suite.

Routes covered: home, product, features, how-it-works, playground, developers, integrations, security, about, workspace overview, invoices, new invoice, invoice detail, jobs, job detail, webhooks, recovery, audit, metrics and settings. Protected workspace routes displayed the key-required gate; they were not populated with connected tenant data.

## Verified issue and fix

At 360px the header's brand and action group exceeded the mobile flex container because the default 18px `.nav-inner` gap remained inherited while both children had fixed/min-content widths. Set the gap to zero only in the existing max-560px breakpoint; existing padding/action gap preserves visual separation. The repeated 160-case sweep passed. See `web/src/workspace-details.css` near the max-560px `.nav-inner` rule.

## Limitations

Browser viewport geometry was used; screenshots for every viewport were not saved to `docs/screenshots/phase-08/`. No touch-device hardware, 200/400% zoom, landscape-only viewport, visual comparison baseline, or every workspace control with real data was exercised. This does not certify all content is usable at all sizes.
