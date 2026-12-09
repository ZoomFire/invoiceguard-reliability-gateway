# Frontend security

- API keys are entered by the user and held only in React memory; they are not persisted in localStorage, sessionStorage, cookies, or URLs.
- API requests send the key in `X-API-Key`; backend scopes and tenant boundaries remain authoritative.
- No key is embedded in the Vite source or public environment variables.
- No cookie authentication is used, so the frontend does not add cookie CSRF behavior.
- Financial creates are not automatically retried. The UI exposes a stable idempotency key for one submission intent.
- Playground invoice scenarios require a connected key and submit synthetic data only to the existing local API/mock flow.
- Unsupported or administrative actions are not fabricated. Recovery still depends on backend scope and development/test restrictions.

Production deployment still needs HTTPS, an appropriately restricted API-key issuance process, deliberate CORS policy, CSP/security headers, rate limiting suitable for multiple processes, and an operator-reviewed deployment configuration.
