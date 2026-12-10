# Frontend performance

## Verified build size

`npm run build` passed after replacing the host-blocked native Rollup binding with `@rollup/wasm-node`. Vite reported one initial JS chunk of **412.92 kB raw / 123.23 kB gzip** and CSS of **66.65 kB raw / 13.71 kB gzip**. `index.html` is **1.27 kB raw / 0.58 kB gzip**. These are build outputs, not a full network waterfall or Core Web Vitals result.

The browser loaded all 20 public/workspace routes. No route-specific JS splitting was added: the public marketing surface, playground and operator workspace share one built application chunk. There is no measured Lighthouse score, LCP, INP, CLS, field data, bundle budget, network request count or rendering profile. The API browser uses server-side pagination and bounded TanStack Query refresh for operational state; financial POSTs are not automatically retried.

CSS/SVG-like assets avoid video or 3D payload. Google Fonts use preconnect and system fallbacks. Reduced-motion is supported. A local WASM parser replacement avoids Rollup's native module restriction, with no measured speed comparison against the native parser.

## Next optimization gate

Measure a production-like route and request waterfall before adding lazy routes or reducing the premium site's interactions/animations. Verify any code-splitting change with bundle analysis and actual browser navigation. Do not present lab build bytes as user-perceived speed or real-user Core Web Vitals.
