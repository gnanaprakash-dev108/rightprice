# 0015 Security headers, body limits and rate limits in the app

Status: Accepted, part F0, 3 Dec 2026. File: `foundation/web.py`.

**Decision.**
- Every answer carries `X-Content-Type-Options: nosniff`, `Referrer-Policy: same-origin`, `X-Frame-Options: DENY`,
  `Permissions-Policy` (no camera, microphone, location or payment), `Cross-Origin-Opener-Policy: same-origin` and a
  Content-Security-Policy with `frame-ancestors 'none'`; HSTS (one year) on https.
- The CSP allows the pages' inline script today; a strict policy (no inline script) is sent as Report-Only alongside and
  becomes the policy when the switch `security_headers_strict` is on, after the inline script is moved out.
- A request body is refused (413) over 30 MB, over 210 MB for a Fab library upload and over 41 MB for a purchase file,
  whether declared or streamed.
- Rate limits per client address (the last `X-Forwarded-For` entry, the one App Service's front end adds; earlier entries are whatever the caller typed, so they are never used. `TRUSTED_PROXIES` in foundation/web.py goes to 2 if Front Door is ever put in front): 600 requests a minute on `/mcp`, 30 uploads a minute;
  over that, 429 with Retry-After. The switch `rate_limits` turns them off at once if they ever stand in a buyer's way.
- Secrets come from the environment only (`DATABASE_URL`, `RIGHTPRICE_MCP_TOKEN`, `ANTHROPIC_API_KEY`,
  `APPLICATIONINSIGHTS_CONNECTION_STRING`); the error log scrubs the database password from any message.

**Consequences.** The limits are per app instance (kept in memory); with several instances each counts its own.
