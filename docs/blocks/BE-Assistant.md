# BE-Assistant: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#be-assistant). RightPrice for an AI assistant (Claude Desktop and others): the MCP tools, on the web app at `/mcp` or on a laptop.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Exchange rates fetched every working day (17 Dec 2026, branch fx17; GP's "Market prices like a trading app", stage 2, approved A-E; not merged)

New read-only tool `exchange_rates_daily` (mirrors GET /api/fx-daily): the daily rates, each currency's last with its change, the last 7 fetches, the switches. The two POSTs are in NOT_MIRRORED (an Admin's clicks on the screen). Checked: check_server assistant (the tool called read-only, watched).

## Share lines: no tool (17 Dec 2026, branch claude/share-lines; not merged)

mcp_server.py includes rules/line_share.py's NOT_MIRRORED (one line): sharing is a click on Right cost's list. Claude's reads
through a person's sign-in show the lines shared with them, as the screens do.

## Saving from New cost updates the same line (16 Dec 2026, branch claude/newcost-save-same-line; GP's "Stage 1"; not merged)

`add_fabric_to_list` with `replaces_key` now updates that line in place (the same key; status, remarks, steps and mill columns
stay; each choice changed goes in its Log), as New cost's Save does; its words say so. Checked: check_server part assistant.

## GP's cost table, stage 2 (14 Dec 2026, branch rc14-tables; FE-Rates-Ratecard brief parts T, M; GP's answers Q1-Q6; not merged)

`mcp_server.py`: the two-key tables as rates.py; the example names Weaving_Types.

## The sheets' Save addresses are not mirrored (12 Dec 2026, Dec 11 track 2, branch dec11-t2-save; not merged)

`mcp_server.py` NOT_MIRRORED, with GP's reasons (prompt D6): `PUT /api/tables` "the assistant saves one table at a time (edit_rate_table)"; `POST /api/mill-cards/{key}/save` "the assistant's mill-card tools: Later"; `POST /api/freight-rates/batch` "set_freight_rate adds one rate at a time". No tool changes. Checked: check_server's assistant part.
## Yarn prices in GP's yarn list format; a yarn with no price yet (12 Dec 2026, GP, part K; track 6, branch dec11-t6-yarn; not merged)

Part K: `POST /api/yarn-list/upload` and `POST /api/lists/yarn-prices/download` are named in NOT_MIRRORED (a file GP brings in on the screen; a list as the screen shows it).

## Claude's quote tools per person (12 Dec 2026, dec11-t4-server; GP's Dec 11 job, parts H and I)

find_fabrics, fabric_brief, negotiation_pack, fabric_list, tracker_steps and the tools by key read the caller's lines
(the fixed key: everyone's); add_fabric_to_list refuses a replaces_key of another's line; remove_fabric_list_rows removes only
lines the caller sees; remove_tracker_step and remove_my_tracker_step 404 on another's line. Descriptions: "THIS ADDS ROWS TO
THE PERSON'S OWN RIGHT COST (with the fixed key: rows only admins see)", "THIS REMOVES THE PERSON'S OWN ROWS (whoever sees
everyone: anyone's)"; upload_to_fabric_list and calculator_upload say only complete, costed lines are added. uploads_log takes
uploaded_by.

## Two saves of the rates at once: one refused, no change lost (10 Dec 2026, improvement round track 1; not merged)

rate_table gives `rate_version`; edit_rate_table, add_cotton_price, intake_add_rows and apply_cost_sheet_drafts take an optional `base_version` (refused with 409 if anyone saved the rates since). Without it they work as before: the tool reads and writes at once, and edit_rate_table's save is tied to the version its own read checked the old figures on.

After the cold review: without base_version, edit_rate_table passes the version it read as its own base, so a save made meanwhile is told "The rates changed while this was being saved: try again."

Checked: check_server's part "rates" (checks/rate_conflict_checks.py: two saves from the same version give one success and one 409 with the first change kept, also inside the write itself; a stale cotton price refused; six requests after a change read the rate master once), check_browser's section "rates" (checks/rate_conflict_browser.py: the 409 shown on a Rate card chip, every typed figure kept, nothing saved).

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

Every "today" here is India's (`foundation/clock.py` `today_india`/`today_iso`), times kept stay UTC (`store._now`, now `clock.stamp`), and a time or day said in words is in the one style (`clock.when`/`clock.day`, `common._day`). Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## Claude sign-in: the Calculator switch, and "mine" by address (8 Dec 2026, branch claude/claude-connector-179670146619623; the cold security review, GP's answers; not merged)

The tools mirroring an address held back by the Calculator's "shown to admins first" switch are refused, and left out of
tools/list, for a person whose screens would refuse it (`calculator.feature_refusal` / `feature_shown_to`; the fixed key
and an Admin keep them); calculator_overview hides what its screen hides. A step recorded through Claude keeps the
person's sign-in address beside "<name> via Claude" (`by_email`, in the step's extra fields), and
`remove_my_tracker_step` matches both, so two people of the same name cannot remove each other's steps. Checked: check_server connector, access and assistant parts.

## Claude's own sign-in: per-person tools (8 Dec 2026, branch claude/claude-connector-179670146619623; GP's approved plan; not merged)

Every tool records its change under `caller_name()` (the fixed key: "AI assistant"; a person through Claude: "<name> via
Claude") instead of the fixed name, and tools/list shows only the tools the caller's role may use (the others are refused
plainly when called). The parts' `tools(tool, assistant)` now get a function. Checked: check_server assistant, access and
connector parts.

## GP's decision "One table: Right cost's" (7 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

GP: "as per WFX toolbar and item column header with same functionality; FE Right cost list is having the same, so I want exactly as it is" (Purchase lines, the Fab library and the Supplier list on Right cost's table). `mcp_server.py`: the two new addresses for the ticked rows' export (`POST /api/lists/purchase-lines/download`, `POST /api/lists/fab-library/download`) are in NOT_MIRRORED with why: files for the screen; `purchase_lines` and `find_in_fab_library` give the same rows. No tool changed.

## Part P1, the cold review of PR 68 (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "P1"; not merged)

`mcp_server.py` quote_alerts: leads with Right cost's reconciled totals (right_cost_totals, and right_cost_in_words: "N quotes (M without metres, not in the Rs)"); the alert rows' own rupees follow, renamed alert_rows_rupees_above_ranges.
Checked: check_server's assistant part (BE-Assistant) and BE-NegoDesk's parts; the tool's name, route and permission are unchanged.

## Part P1, figures a buyer can trust in a meeting (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "P1"; not merged)

`find_fabrics` rows give `should_cost_plus_freight_per_m`, `basis`, `rupees_above_top_of_range`, `older_quote` and `in_the_totals`; `quote_alerts` gives Right cost's own totals; `calculator_overview` documents the one rule; new `fabric_brief_at_price` mirrors `GET /api/costs/brief` (PINNED, and called in the read-only watch).
Checked: check_server's new part p1 (19 checks) and the parts of BE-NegoDesk (calculator, walkaway, meeting, quote_history, club, p1, with stage2, brain, costsheets) and BE-Engine (saved, list, brief, blends, p2 ...), the suite only; its assistant part (BE-Assistant); check_browser's new section p1 (desktop and iPhone 13), and f25 and p2; check_engine; tools/blocks_check.py; ruff. The one mismatch in the BE-NegoDesk run (the brain's Fab library download, run without the library part) is the same on origin/main.

## Part F3-B, the table tool on the small lists (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

NOT_MIRRORED: the small lists' downloads as shown (`POST /api/lists/rightcost/download`, `/uploads/download`, `/forecast/download`): files of what the screen shows, which the lists' own tools give the same rows of.

## Part F3-A, the cold review of 3239262 (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

`find_in_fab_library` as before part F3: nothing searched finds nothing, at most 200 codes. Checked: check_server assistant.

## Part F3-A, one table tool on the big lists (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

GP's decision: grow Right cost's table into one shared table tool and use it on the five big lists (Right cost's list, the Supplier list, the Fab groups, Purchase lines, the Fab library). No figure, rule or permission changed; the desktop side panel is as it was. `mcp_server.py` NOT_MIRRORED: the three new downloads (`GET /api/suppliers/download`, `GET /api/groups/download`, `GET /api/fab-library/download`), each a file of what a list already gives (list_suppliers, GET /api/groups, find_in_fab_library). Checked: check_server assistant.

## Part F2.5, seven tools (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-f25)

`walkaway_prices`, `meeting_sheet_mills`, `meeting_sheet`, `meeting_agreed_prices` (writes, as the meeting sheet's Save),
`quote_history_of`, `quotes_to_requote`, `club_orders`, registered from mcp_server.py with one line; each pinned to its
route. `GET /api/meeting/download` is not mirrored (a file: `meeting_sheet` gives the same rows). Checked: check_server's
F2.5 parts and assistant.

## Part P2, the gap study's rows 7 to 16 (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-p2; not merged)

Four tools from part P2 (`foundation.parts.tools`, one line each in mcp_server.py): `fabric_cost_lines`, `fabric_quotes_side_by_side`, `rate_versions` (read only) and `go_back_to_rate_version` (writes; the person confirms, then confirm="GO BACK"); `GET /api/costs/groups` is in NOT_MIRRORED (the same figures as fabric_cost_lines). Checked: the assistant part (pinned mirrors, read-only tools called, the writer seen writing).

## Blend yarn price tools (3 Dec 2026, branch claude/sleepy-dirac-dknzrp-blends; not merged)

`mcp_blends.py`, registered from `mcp_server.py` with one line (`foundation.parts.tools(tool, ASSISTANT, "mcp_blends")`), so each tool goes
through the same decorator: `blend_yarn_rates` (GET /api/blend-yarns), `set_blend_yarn_rate` (POST /api/blend-yarns) and
`upload_blend_yarn_prices` (POST /api/blend-yarns/upload), the two writing ones with the rate rule. Checked in the assistant part:
pinned mirrors, called for real and seen writing (`checks/check_blends.py` assistant_calls).

## MCP server (26 Nov, pull request 21)

`mcp_server.py`: ten tools over the same functions the screens use (list_choices, cost_fabric, find_fabrics,
fabric_brief, supplier_summary, negotiation_pack, tracker_steps, record_tracker_step, remove_my_tracker_step, quote_alerts). Two write:
record_tracker_step (marked "AI assistant"; the tracker's refusals apply, plus: the first quote must be recorded first, no step twice, no counter on an agreed fabric) and remove_my_tracker_step (only a step the assistant itself recorded). Tools say whether a figure is on the sheet's price or the tracker's; cost_fabric refuses a field it does not know. Two ways in:

- `/mcp` on the web app (`McpGate` in `server.py`): 404 unless the app setting `RIGHTPRICE_MCP_TOKEN` (24
  characters or more) is set; then every request needs `Authorization: Bearer <token>` (401 otherwise).
  `/mcp/health` tells a caller holding the token that the site is up and which code runs. One JSON answer per
  request, no sessions. If the `mcp` package cannot be loaded the site still starts, with MCP off.
- `python mcp_server.py` (stdio) on a laptop, on that machine's own data.
- What the writing tool will not do, beyond the tracker's own refusals: a revised quote or an agreement before any
  mill quote (it gives the sheet's price to record first), a step dated before the first quote, the same step
  twice, a counter or a second agreement on an agreed fabric, an agreement above the mill's latest price; the
  assistant cannot remove a person's step, nor the first quote while later steps rest on it. `/mcp` takes POST only.
- Two reviews by fresh agents using only the tools and probing the gate from outside: no data without the exact
  token in either. The second confirmed 7 of 10 fixes and found more on the writing tool; those were fixed after
  it and checked by `check_server.py` and with the package's own client, not by a third reviewer.
- Left as they are: tool errors come back as `{"error": ...}` text, not as protocol errors; every assistant step
  is named "AI assistant" (one token, no person); `cost_fabric` does not warn about choices that make no sense
  together (a print method on a yarn-dyed fabric); answers are large (a pack about 50 KB).
- **GP still has to do the Azure part** (docs/AZURE_DEPLOY.md, "Letting an AI assistant in"): add the token and
  let `/mcp` through Microsoft sign-in with `globalValidation.excludedPaths`. **The build session could not try
  those Azure commands, nor Claude Desktop through `mcp-remote`.** Tried here: the endpoint with the `mcp` package's
  own client over HTTP and over stdio, and a wrong token refused. `mcp` is 2.x (`MCPServer`, not `FastMCP`).
- Until GP does the Azure part nothing new is reachable: `/mcp` sits behind Microsoft sign-in like every other
  address, and answers 404 without the token setting anyway.

## Also in other notes and the history

Sections that mention this block's files (`mcp_server.py`):

- [UI package D: plain words, one style, Create cost's checks (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-uiD)](FE-Kit.md#ui-package-d-plain-words-one-style-create-costs-checks-30-nov-2026-branch-claudesleepy-dirac-dknzrp-uid) (FE-Kit)
- [UI package A: Right cost made readable (30 Nov, branch claude/sleepy-dirac-dknzrp-uiA)](FE-RightCost-List.md#ui-package-a-right-cost-made-readable-30-nov-branch-claudesleepy-dirac-dknzrp-uia) (FE-RightCost-List)
- [PostgreSQL the only store (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-pgonly; GP approved)](DB-Store.md#postgresql-the-only-store-1-dec-2026-branch-claudesleepy-dirac-dknzrp-pgonly-gp-approved) (DB-Store)
- [Stage 1 as built (27 Nov, pull request 24)](DB-Store.md#stage-1-as-built-27-nov-pull-request-24) (DB-Store)
