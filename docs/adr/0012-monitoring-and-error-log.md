# 0012 Request logs, an in-app error log, optional Application Insights

Status: Accepted, part F0, 3 Dec 2026 (GP: errors must be visible without Azure access). Files: `foundation/web.py`,
`foundation/errors.py`, `foundation/telemetry.py`, `foundation/health.py`.

**Decision.**
- Every request gets a request id (kept from `X-Request-ID` when well formed, else made) returned on the answer, and one
  JSON line on stdout: time, id, method, path (no query), status, milliseconds, who. App Service keeps stdout in its log
  stream. `RIGHTPRICE_REQUEST_LOG=off` silences it.
- Every 500 and above and every unhandled error, every failed brain run and every failed background job (uploads, Fab
  library uploads, costings, forecasts, fetches) is written to `error_log`: time, request id, where, method, path, status,
  error type, message (500 characters), the last frames of the traceback (2,000), who. Never a request body, a figure or a
  password. Kept 90 days and at most 50,000 rows.
- Admins read it on Settings and account > Error log; the AI assistant through `recent_errors(limit, since)`, to check the
  live site after each deploy; `/api/health/deep` (admins, or the MCP token) sums the database, migrations, rules, the brain
  and the errors.
- Application Insights only when `APPLICATIONINSIGHTS_CONNECTION_STRING` is set and `azure-monitor-opentelemetry`
  (`requirements-monitoring.txt`) is installed; otherwise nothing is loaded.

**Consequences.** The error log does not depend on Azure. Turning Application Insights on is GP's decision (it adds a
package to the deploy and a cost).
