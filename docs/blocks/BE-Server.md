# BE-Server: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#be-server). The web requests layer: reads a request, checks who may make it, calls one rule and shapes the answer; serves the front end; what every rule shares (the rate master in use, kept answers, small conversions).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Exchange rates fetched every working day (17 Dec 2026, branch fx17; GP's "Market prices like a trading app", stage 2, approved A-E; not merged)

Three addresses for the daily exchange rates (rules/fx_daily.py): `GET /api/fx-daily`, `POST /api/fx-daily/settings`, `POST /api/fx-daily/fetch` (Fetch now, in a worker thread).

## Share lines put on the app (17 Dec 2026, branch claude/share-lines; not merged)

server.py: one line includes rules/line_share.py (its three addresses and their permission).

## Yarns added by costings (14 Dec 2026, branch yarn-month-rules; GP's Yarn prices by month, R4; not merged)

`server.py`: imports rules.yarn_prices (sets masters.AUTO_YARN); the middleware YarnsAddedByCostings adds the yarns a request's
costings named that were not on the list in one rate version before the answer goes out; the first fill of the yarn prices runs at
start in a thread.

## PUT /api/tables (12 Dec 2026, Dec 11 track 2, branch dec11-t2-save; not merged)

`server.py`: the route `PUT /api/tables` beside `PUT /api/table/{sheet}` (its rule is BE-Rates' `rules/rates.py` save_tables): several Standard tables in one rate version. Checked by check_server's part "sheets".
## Yarn prices in GP's yarn list format; a yarn with no price yet (12 Dec 2026, GP, part K; track 6, branch dec11-t6-yarn; not merged)

Part K: Yarn prices' Export as shown, `POST /api/lists/yarn-prices/download` (page:prices), in `rules/table_tool.py` SHOWN_LISTS and READS.

## Dec 11 job, part J (12 Dec 2026, branch dec11-t5-purchases; GP's Purchases as Order / Fabric / Supplier, J4 and J9-J13)

- server.py: the two Order group addresses (GET /api/purchases/orders, /download), beside the purchase lines'.

Checked: check_server ordergroups and access, check_browser ordergroups (and the title and crumb checks moved to the new names), blocks_check, ruff, node --check.

## The viewer of each request (12 Dec 2026, dec11-t4-server; GP's Dec 11 job, parts H and I)

server.py's ViewerContext holds each screen request's sign-in headers for rightcost.viewer_now(); GET /api/costs keeps its
JSON per viewer (`_costs_body` keyed by full, source and viewer); POST /api/list reads the person's lines.

## /vendor/ immutable, out of the version (12 Dec 2026, branch dec11-t1-step1; GP's Dec 11 job, prompt C, track 1's first step; not merged)

- server.py FreshFiles: a file under web/vendor/ (a library's released files, the version in the folder's name) is sent immutable;
  _web_version() leaves web/vendor/ out (a library changes its folder name instead); index() stamps the theme's CSS and AG Grid's
  script like the app's own files.

## Two saves of the rates at once: one refused, no change lost (10 Dec 2026, improvement round track 1; not merged)

`rules/common.py`: `get_masters_at()` gives the rate master with the rate_version id it was read at (both of one version: read again if a save came between). The re-read after a change is under a lock, so requests at the same moment wait for one read instead of each making its own. `get_masters()` is unchanged for its callers.

After the cold review: `get_masters_at` reads through `masters.load_at` (id and workbook in one statement), and the lock is an RLock.

Checked: check_server's part "rates" (checks/rate_conflict_checks.py: two saves from the same version give one success and one 409 with the first change kept, also inside the write itself; a stale cotton price refused; six requests after a change read the rate master once), check_browser's section "rates" (checks/rate_conflict_browser.py: the 409 shown on a Rate card chip, every typed figure kept, nothing saved).

## Track 5, lighter pages: fewer looks, gzip, files kept a year (10 Dec 2026, improvement round, branch of track 5; GP: build without asking; not merged)

`GET /api/costs/status` ({ready, updating}, from rules/brain.py busy, as /api/costs says them): what the pages other
than Right cost's ask while the costings are worked out. Compression: Starlette's GZipMiddleware (no new package), 1 KB
and over, level 6, for the page, scripts, stylesheets, JSON and CSV; fonts, pictures, zip, Excel and PDF left alone, /mcp
never touched (class Compressed). The `?v=` of each script and stylesheet is now its content's stamp (the first 12 hex
of its SHA-256, kept per file until its time or size changes), so it changes exactly when the file does, whatever a
deploy does to the files' times; a file asked with its own stamp is served `public, max-age=31536000, immutable`,
anything else (no stamp, an old stamp, sw.js) stays no-cache. The service worker's version (`data-v`) also takes the
build id (BUILD), so every deploy starts a new worker. Measured (empty made-up data, Home, Chromium, the worker off so the browser's own cache is what counts): first visit 1541 KB on the wire before, 618 KB after; a repeat visit 150 KB before (every file asked again, 304s), 32 KB after (the scripts and stylesheets not asked at all). Checked: checks/speed_checks.py (part "speed").

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

Every "today" here is India's (`foundation/clock.py` `today_india`/`today_iso`), times kept stay UTC (`store._now`, now `clock.stamp`), and a time or day said in words is in the one style (`clock.when`/`clock.day`, `common._day`). Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## Sign-in headers dropped where App Service skips its sign-in (8 Dec 2026, branch claude/claude-connector-179670146619623; the cold security review, GP's answers; not merged)

`NoSignInHeadersWhereSkipped`, the outermost layer: on /mcp*, /.well-known/oauth-*, /oauth/token* and /oauth/revoke*
(the addresses Easy Auth lets through, by prefix) any X-MS-CLIENT-PRINCIPAL* header a caller sent is dropped before
anything reads it. Every other address is untouched. Checked: check_server connector, access and assistant parts.

## Claude's own sign-in in McpGate (8 Dec 2026, branch claude/claude-connector-179670146619623; GP's approved plan; not merged)

/mcp also takes an access token from Claude's own sign-in (BE-Connect), which acts as the person who allowed it; without a
good token the 401 says where to sign in (WWW-Authenticate resource_metadata), with the same words as before. The part
rules.connector_routes is put on the app with one line. Checked: check_server connector part.

## GP's decision "One table: Right cost's" (7 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

GP: "as per WFX toolbar and item column header with same functionality; FE Right cost list is having the same, so I want exactly as it is" (Purchase lines, the Fab library and the Supplier list on Right cost's table). `rules/table_tool.py`: the search of every list on Right cost's table reads as Right cost's own: `match` (like, the default, or exact; anything else 400), `terms` (a pasted list split on commas, tabs or new lines, else the words), `matcher` (like: every word, or any entry of a pasted list; exact: the code, or a supplier's name, one of the entries, case aside), `values` (a filter's several values, sent with new lines between them: any of them). `query` reads `q` up to 4,000 characters (a pasted list of codes) and answers `match`. The Supplier list's `against` takes several values and its search both kinds (exact: the name or the key). Two new addresses for the ticked rows' export, as the small lists': `POST /api/lists/purchase-lines/download` (page:purchase_lines) and `POST /api/lists/fab-library/download` (page:fab_library); the Supplier list's go to `POST /api/lists/rightcost/download` (its page's permission). `server.py`: `GET /api/fab-library/search` takes `match`. Nothing writes; no figure, rule or permission changed. Checked: check_server parts f3 (the new F3-C checks: exact and like on each list, two values ticked, the downloads following the search) and f3b (the two new addresses as the others: written as sent, the cap, refused without the page).

## Part P1, the cold review of PR 68 (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "P1"; not merged)

`server.py`: at start, after the SQL files, rules/mill_rekey.run_once() (the one-time mill re-key; never raises, the app starts on the old keys if it fails).
Checked: check_server part p1 (a forced error leaves the app up).

## The build header (4 Dec 2026, branch claude/bold-goldberg-0v4g5t-speed, PR 67; the faster deploy)

`server.py` reads the file `BUILD` beside it once at start (the deploy writes the commit's id there; only letters, digits,
`.`, `-` and `_`, at most 64; anything else, or no file, gives no header). A new outermost layer, `BuildHeader`, adds
`X-RightPrice-Build: <id>` to every answer, the token-free 401 of `/mcp/health` and the 503 of a missing database
included. The deploy's last step waits for its own commit's id there, so the old instance cannot pass for the new one
(docs/AZURE_DEPLOY.md, "How a deploy works"). Nothing else changes; a laptop has no `BUILD` and sends no header. Checked:
check_server's smoke test "Deploy: with a BUILD file every answer says X-RightPrice-Build ..." (OK here).

## Part F3-B, the table tool on the small lists (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

The small lists' downloads as shown (part F3-B), one per page and with that page's permission: `POST /api/lists/rightcost/download` (page:rightcost), `POST /api/lists/uploads/download` (page:list), `POST /api/lists/forecast/download` (page:forecast); each writes what the page sends (shown_file: the formula guard, at most 200,000 rows, the body at most 24 MB), the file named in plain words; nothing leaves that the page did not show. In PAGE_USES of those pages; NOT_MIRRORED (files for the screen). And the fourth review: write() takes over mkstemp's descriptor at once, opens the workbook inside its try, and removing the file never hides what went wrong; the downloads' folder settled under a lock, any failure making it (not only one already there) giving a private folder instead. Checked: check_server part f3b.

## Part F3-A, the third cold review and the runs of 9acddcd (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

The downloads' folder is made for this user only (0700) and used only when it is a real folder of this user's (not a link), else a private folder of the process's own; each file is written through the descriptor mkstemp gives, never opened again by name. Checked: check_server part f3.

## Part F3-A, the second cold review of 3239262..0be19ab (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

Downloads are streamed from their file and the file removed as the sending ends (no Range honoured: a bad Range header can no longer leave a file behind); they are written in their own folder (`rightprice-downloads` in the temp folder) and any left over an hour (a send that never finished) is removed by the next download. The formula guard's minus: left as it is only for a plain number, or a number and % then words with no operator (+ - * / ^ & = @ ( | ! tab CR); "-1 -2", "-1 *A1", "-5 / 2" get the '. Checked: check_server part f3.

## Part F3-A, the cold review of 3239262 (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

`rules/table_tool.py`: downloads are written to a file row by row and sent from it (`FileDownload`, `respond`; server.py `_file` too), never held whole in memory; an Excel workbook is closed even when refused midway. The formula guard: = + @, a tab or a carriage return always get a ' in a CSV; a minus only when what follows is not a figure, or the text holds something a formula needs ("-3.2% against ..." stays as it is; "-2+3" does not). `POST /api/costs/download` takes at most 24 MB (BodyLimit, 413 in words before it is read). `GET /api/groups?code=` finds one group exactly. Checked: check_server part f3.

## Part F3-A, one table tool on the big lists (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

GP's decision: grow Right cost's table into one shared table tool and use it on the five big lists (Right cost's list, the Supplier list, the Fab groups, Purchase lines, the Fab library). No figure, rule or permission changed; the desktop side panel is as it was. New part `rules/table_tool.py` (a part's Router, one `foundation.parts.include` line in server.py): what the big lists share on the server: the query (q, sort, dir, offset, limit; a bad sort or order is a 400 in words), natural sorting with blanks last, the window, the columns chosen (`cols`, an unknown one a 400), and the file as shown, CSV (UTF-8 with its mark) or Excel, written with the formula guard (a cell starting with = + - @, a tab or a carriage return is written as text: a `'` before it in a CSV; Excel's own text cells, formulas off) and a cap (200,000 rows; Purchase lines up to an Excel sheet's own 1,048,575; over it a 413 in words). Its routes, each with its page's permission, added to the page's reads (`install`): `GET /api/suppliers/download` (page:rightcost), `GET /api/groups/download` (page:groups), `GET /api/fab-library/download` (page:fab_library); they write nothing. `GET /api/suppliers` and `GET /api/groups` answer as before when not asked for a page, else a page with `total`; `GET /api/fab-library/search` takes offset, sort, dir and bought. Checked: check_server part f3 (checks/f3_checks.py), suite (front_end_calls, every GET), access.

No section of the old PROGRESS.md was about this block alone, and none names its files; see [docs/HISTORY.md](../HISTORY.md).

## Part P2, the gap study's rows 7 to 16 (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-p2; not merged)

Two lines put part P2's routes on the app: `foundation.parts.include(app, "rules.fabric_detail")` and `(app, "rules.rate_versions")`.
