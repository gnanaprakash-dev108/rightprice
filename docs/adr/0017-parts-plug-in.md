# 0017 A new part plugs in with one line per shared file

Status: Accepted, part F0, 3 Dec 2026 (the coordinator's merge-safety rules for parts built side by side). File:
`foundation/parts.py`.

**Context.** Several parts are built at once on separate branches. Each one editing the middle of `server.py`,
`mcp_server.py`, `rules/access.py`, `check_server.py` and `check_browser.py` makes merges conflict. FastAPI's
`APIRouter`/`include_router` cannot be used as it is: `server.py`'s permission gate and its list of addresses
(`route_keys`, the check "every address has a permission") read the app's routes one at a time, and an included router
breaks that (tried in F0: `'_IncludedRouter' object has no attribute 'path'`).

**Decision.** A part keeps its code in modules of its own:
- routes: a `foundation.parts.Router("<part>")` with `@router.get(path, permission)` / `.post(...)`; `server.py` gets one
  line, `foundation.parts.include(app, "<module>")`, which puts each route on the app and its permission in
  `access.ROUTES` (so `rules/access.py` is not edited either);
- AI assistant tools: a `tools(tool, assistant)` function in the part's module; `mcp_server.py` gets one line,
  `foundation.parts.tools(tool, ASSISTANT, "<module>")`; each tool still names the route it mirrors;
- checks: `checks/<part>_checks.py` with `run(c, check, server)`, called from one tagged unit of `check_server.py`, and
  `checks/<part>_browser.py` with `run(data, check, cb)`, called from one section of `check_browser.py`;
- tables: numbered `db/` files in the part's own range (F0: 030 and up), additive only (no drop, rename or type change),
  each statement safe to run twice, so the code before it still runs on the new tables (a rollback is a redeploy).

F0 itself is built this way (`foundation.install(app)` in server.py, `foundation/mcp_tools.py`, `checks/foundation_*.py`).
Existing routes are not moved.
