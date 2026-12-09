# Frontend performance

The frontend uses a small Vite/React stack, server-side API pagination, TanStack Query polling only for changing operational state, and CSS/SVG-like primitives rather than video or 3D. Read-only job and metric refresh intervals are bounded; POST requests are never retried by query defaults. Reduced-motion is honored.

Fonts are loaded from Google Fonts with preconnect hints and system fallbacks. No Lighthouse, Core Web Vitals, bundle-size budget, or route-code-splitting result is claimed. Production build and browser measurement remain blocked on this host because Application Control denied Rollup's native module.
