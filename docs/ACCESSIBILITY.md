# Accessibility review

## Existing patterns observed

- Semantic header, navigation, main/footer landmarks, headings, links, buttons, form labels and table structures are present.
- Controls use descriptive accessible names; invoice statuses include text rather than color alone.
- Focus-visible styles and reduced-motion CSS are present in source.
- Mobile public navigation exposes `aria-expanded` / `aria-controls`, closes with Escape, and returns focus to its opener.
- Workspace route gating states the API-key requirement and does not render protected content without a key.

## Checks executed

- Browser DOM snapshot showed semantic landmarks, public page H1, named menu/theme buttons, and route links.
- Vitest exercises public navigation by user-event click, Escape dismissal, theme labels/state, and no-key workspace content gating.
- Actual browser click opened/closed the mobile menu, visited Product, and toggled dark/light theme.
- No axe-core automated scan, quantitative contrast computation, Windows screen-reader test, full keyboard-only navigation audit, dialog focus-trap exercise, or reduced-motion visual comparison was run.

## Result and limits

The verified controls are positive evidence, not WCAG 2.2 AA certification. Contrast ratios, all form error announcements, workspace drawer focus behavior, focus order across every route, zoom and screen-reader output remain release checks. Automated accessibility tools can find some structural issues but cannot establish full conformance.
