# BE-Platform: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#be-platform). The foundation under every page: request logging and request ids, security headers, body and rate limits, the error log, the change record, feature switches, the database rules' background check, deep health and the optional Application Insights (`foundation/`), and their MCP tools.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

New `foundation/clock.py`: the app's one clock: `today_india`, `today_iso`, `now_utc`, `utc_naive`, `stamp` (UTC, as kept), `now_india`, `instant` (a kept time without a zone is UTC), `india`, `day`, `when`, `day_iso`, and `use(clock)` for a made-up clock in the checks. IST is defined once here (it was in four files). `foundation/errors.py` counts back from UTC. Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## Claude's own sign-in: its rate limit (8 Dec 2026, branch claude/claude-connector-179670146619623; not merged)

RateLimit has a bucket for Claude's sign-in (`/oauth/`: OAUTH_PER_MIN, 120 a minute per caller, RIGHTPRICE_OAUTH_PER_MIN),
and `foundation/parts.py` says a part's `assistant` is a function now. Checked: check_server connector part.

## Part P1, the cold review of PR 68 (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "P1"; not merged)

`foundation/health.py`: tables.steps_not_applied lists rules/mill_rekey.py's step while it is not done (it failed at start: the error log says why).
Checked: check_server part p1.

## Part F0, the foundation (3 Dec 2026, branch claude/sleepy-dirac-dknzrp-f0)

GP's brief: the foundation for ten years (database rules, a change record, a golden costing set, a lint gate, security,
monitoring, feature switches, the decisions written down); and, added the same day, errors visible without Azure access.
Decisions: [docs/adr/](../adr/README.md) 0009 to 0016.
- **New package `foundation/`**, put in by two lines in `server.py` (`foundation.install(app)`) and two in `mcp_server.py`
  (`mcp_tools.register`); nothing else in those files changed.
  - `web.py`: the middlewares (outermost first) RequestLog (request id on every answer as `X-Request-ID`, one JSON line
    per request on stdout, 5xx and unhandled errors to the error log), SecurityHeaders (CSP, nosniff, Referrer-Policy,
    X-Frame-Options, HSTS on https; the strict CSP report-only), RateLimit (`/mcp` 600 a minute, uploads 30 a minute, per
    address; 429) and BodyLimit (413 over 30 MB; Fab library 210 MB, purchase files 41 MB). The admin routes:
    `GET /api/admin/audit|errors|flags`, `POST /api/admin/flags`, `GET /api/flags`, `GET /api/health/deep`.
  - `errors.py`: the error log (no request body, figures or passwords; 90 days, 50,000 rows); failed background jobs
    copied in once each (every 60 s); uncaught thread errors; the brain's failed runs (`rules/brain.py`, one line).
  - `audit.py`: `record(entity, id, action, before, after, c=tx)`, wired into app settings (`store.change_settings`),
    freight rates, supplier locations and the freight template (`rules/freight.py`), order types and the purchase-series
    deletion (`rules/purchases.py`), users and roles (`data_users.log`), feature switches.
  - `flags.py` (switches `security_headers_strict` off, `error_log` on, `rate_limits` on; 15 s cache), `integrity.py`
    (validates db/030's rules and builds the unique index on live dated yarn rates in the background; reports, never
    changes data), `health.py` (deep health), `telemetry.py` (Application Insights only with
    `APPLICATIONINSIGHTS_CONNECTION_STRING` and `requirements-monitoring.txt` installed).
  - `mcp_tools.py`: `recent_errors(limit, since)`, `change_record`, `deep_health`, `feature_switches`,
    `set_feature_switch` (the last needs manage users).
- **Checked:** `checks/foundation_checks.py` (check_server part "foundation"): rules validated, invalid writes refused,
  headers and request id, HSTS only on https, 413 declared and streamed, 429, audit rows for settings, order types and
  switches with who, the error log from a failing request and from a failed background job (copied once), trimming, deep
  health, the MCP tools.
- **Runs on Python 3.11, 3 Dec 2026 (on 9a36a11, main at 03a9aea merged):** check_engine.py (with the golden set) ALL OK;
  check_server.py suite, assistant and access,move,layer ALL OK; check_browser.py shards 1/3, 2/3, 3/3 ALL OK;
  tools/blocks_check.py ALL OK; ruff check . clean; node --check on every front-end script; every .py compiled on 3.11.
  db/030 and 031 applied to a fresh copy of the seed database and every rule validated (no problem), then the copy dropped.
