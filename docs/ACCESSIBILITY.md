# Accessibility notes

- Semantic landmarks, headings, forms, labels, buttons, links, status regions, and table headers are used.
- The interactive flow exposes component labels and responds to keyboard focus as well as pointer hover.
- Step and scenario selectors expose tab/radio semantics and selected state.
- Inputs have labels or accessible names; action icons receive `aria-label` text.
- Status pills always include textual state, not color alone.
- Focus-visible rings are present; reduced motion is respected.
- Validation errors and asynchronous outcomes are exposed with status/live regions where implemented.

This is a source review, not a formal WCAG 2.2 AA audit. Contrast ratios, screen-reader output, keyboard focus order, and rendered mobile dialogs still need browser verification. The Vite native module was blocked before browser inspection.
