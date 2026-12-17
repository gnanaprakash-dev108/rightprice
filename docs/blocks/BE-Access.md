# BE-Access: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#be-access). Who may use RightPrice and what each role may do; the one gate every request passes.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Market prices like a trading app, stage 3 (17 Dec 2026, branch dash17; GP's request of 17 Dec 2026; not merged)

- GET /api/market and GET /api/cotton-sites need page:prices; the cotton sites' three POSTs do:edit_rates.

Checked: ruff; check_server (BE-Notifications blocks: part market_today, notifications); check_browser market ("Market prices (GP 17 Dec 2026)"); blocks_check.

## Exchange rates fetched every working day (17 Dec 2026, branch fx17; GP's "Market prices like a trading app", stage 2, approved A-E; not merged)

ROUTES: `GET /api/fx-daily` (page:prices, in PAGE_USES), `POST /api/fx-daily/settings` and `POST /api/fx-daily/fetch` (do:edit_rates: an Admin's alone, GP 17 Dec 2026). Checked: check_server access, fx_daily (a Buyer and a Viewer refused).

## Every rate edit is an Admin's alone; only a line's owner or an Admin saves it in New cost (17 Dec 2026, branch claude/share-lines; not merged)

GP, 17 Dec 2026: "Every rate edit is an Admin's alone". `do:edit_rates` and `do:apply_drafts` join FIXED: Admin only, never
given to another role on Users and roles (a tick is refused 400, a saved one ignored). The Rates editor keeps its name, but has
neither now: rate tables, every mill's rate card, yarn and cotton prices, Bring in prices, exchange rates, freight, order types,
dated rates, app settings and indexes, and applying mill cost sheet drafts, are refused to it (403) and its pages show them read
only. The labels say "(an admin's alone)". GP, 17 Dec 2026: only a line's owner or an Admin saves it in New cost, even for a
role that sees everyone's lines (BE-RightCost). Checked: check_server parts access (the roles' matrix, every rate edit refused
to a Rates editor, a Buyer and a Viewer, and the tick refused), p2, share, yarn_list; check_browser 3, rates and market.

## do:share_lines; Delete forever takes shares (17 Dec 2026, branch claude/share-lines; not merged)

New permission do:share_lines ("Share Right cost lines with people, to look at"), fixed to Admin (added to FIXED on a line of
its own). rules/delete_forever.py: a line deleted forever takes its line_share rows and its Log's share entries; a person deleted
forever takes the lines shared with them. Checked: check_server parts share and delete_forever, access.

## Saving from New cost updates the same line (16 Dec 2026, branch claude/newcost-save-same-line; GP's "Stage 1"; not merged)

`rules/delete_forever.py`: deleting a Right cost line forever also deletes its Log's entries of choices changed in New
cost (change record entity `list_line`).

## Admin may delete anything forever (16 Dec 2026, branch claude/admin-delete-forever; GP's cards of 15-16 Dec 2026; not merged)

New `rules/delete_forever.py`: one address, `POST /api/delete-forever {kind, ids}`, for every kind GP named (Right cost
lines, mills' rate cards with their versions, uploads, tracker steps, purchase files, people, old rate versions). New
permission `do:delete_forever`, fixed to Admin; refused while user roles are off. One click, no record kept. Never the rate
version in use, never the last active admin. Each page shows Delete forever only to an admin (RP.kit.mayDeleteForever).
Checked: check_server part "delete_forever" (checks/delete_forever_checks.py), the access and assistant parts.

## Names, not e-mails, track 14 package C (13 Dec 2026, branch look14-c; GP approved, with the server change; not merged)

New `add_names(rows, *fields)` beside `names_of`: puts `<field>_name` beside each field of each row (the name in Users and roles, "" when none), the address kept as it was. Only the addresses the rows already carry are named, so it is called on the rows exactly as the viewer gets them (after any blanking): no one is shown who was not already shown. Used by the pages below. Checked: check_server access, assistant, connector; the suite's p2 check of add_names.

## names_of (13 Dec 2026, branch look13-track6-fixes; GP's fix 2)

- rules/access.py names_of(addresses): {address: name} for the addresses given that have a name in Users and roles, so a
  page shows who saved something by name. Only for addresses the page already shows; nothing new is let out.

## PUT /api/tables needs do:edit_rates (12 Dec 2026, Dec 11 track 2, branch dec11-t2-save; not merged)

`rules/access.py` ROUTES: `PUT /api/tables` is do:edit_rates, as `PUT /api/table/{sheet}`. `POST /api/mill-cards/{key}/save` and `POST /api/freight-rates/batch` take do:edit_rates from their own Router (`rules/mill_card_routes.py`). Checked by check_server's part "sheets" and the access part.

## Dec 11 job, part J (12 Dec 2026, branch dec11-t5-purchases; GP's Purchases as Order / Fabric / Supplier, J4 and J9-J13)

- rules/access.py: GET /api/purchases/orders and /download under page:purchase_lines (ROUTES and PAGE_USES).

Checked: check_server ordergroups and access, check_browser ordergroups (and the title and crumb checks moved to the new names), blocks_check, ruff, node --check.

## do:see_everyone (12 Dec 2026, dec11-t4-server; GP's Dec 11 job, parts H and I)

New permission "See everyone's Right cost: every person's lines and uploads, the desk rows that mix people's lines, and the
'Uploaded by' filter". Admin has it; not in FIXED (GP can tick it for any role); removed by name from Rates editor's
defaults; Buyer and Viewer not. rules/uploads.py viewer() reads it in place of do:manage_users.

## Track 5, lighter pages: fewer looks, gzip, files kept a year (10 Dec 2026, improvement round, branch of track 5; GP: build without asking; not merged)

`GET /api/costs/status` on page:rightcost (ROUTES), and in PAGE_USES for page:rightcost (web/rightcost.js asks it).
Read-only. Checked: check_server.py's access part (PAGE_USES both ways), checks/speed_checks.py.

No section of the old PROGRESS.md was about this block alone. Its history is in the sections listed below (they mention its files).

## The people's look-up kept 30 s (10 Dec 2026, improvement round track 4; not merged)

Every request from someone not named in `RIGHTPRICE_ADMINS` read the users table (`_person_of`), on the pages' one
connection. Now `_looked_up(email)` keeps (the person's record, the roles' changed permissions) for `PEOPLE_TTL` = 30 s per
address and store; a failure is never kept (the database away still refuses with 503, never a guess). Any committed write
of kind "users" (`add_person`, `change_person`, `set_permissions`, or anything else writing it) forgets every look-up at once
(`store.after_write`), and a look-up read while a change was made is not kept. **Only in this process:** a change made by
another process (a laptop's MCP on stdio writing the same database, or a second web process) reaches this one's look-ups
within 30 s, not at once; in that window someone switched off elsewhere can still use the live site, and a role changed
elsewhere counts up to 30 s late. Live runs one web process, and Users and roles is changed on the site, so there it is at
once. Checked: check_server access (`checks/pool_checks.py`: five requests, one read; a role changed counts at the next
request; a person switched off is refused at the next request; read again after the time is over; and the existing "A role changed takes effect at once", "switched off" checks);
the hung-database check forgets the look-ups first, so it still proves the refusal.

## IA v3, part G: Right cost (9 Dec 2026, branch claude/peaceful-gates-22pf80-t5-rightcost; GP's spec docs/specs/ia-v3.md part G and answers 2, 3, 6, 7, 11-14, 17, 18, 41; not merged)

PAGE_USES of page:rightcost: `GET /api/costs/template` added, `GET /api/calculator/conversion` left out (the Mills tab is gone; the Claude tool and the Mills Excel keep it). Checked: check_server access.

## IA v3 part E, Rates and settings (9 Dec 2026, branch claude/peaceful-gates-22pf80-t3-rates; GP's spec docs/specs/ia-v3.md part E and the check round's answers; not merged)

A new permission, page:rates, "Rates and settings: mill rate card, freight charges, calculation settings (to look at)" (E7); page:prices becomes "Market prices: yarn, cotton and exchange rates (to look at)"; the labels and notes of page:costsheets, page:forecast and page:dashboard name the new places. Defaults: Admin, Rates editor and Buyer have page:rates; the Viewer has neither page:rates nor page:costsheets (GP's answer 34). A role with no saved choice of its own for page:rates follows its saved page:prices choice, the Viewer left out, worked out in code with nothing written (GP's answer 37, FOLLOWS); when an admin later changes page:prices, page:rates is written down first as it stands, so ticking one never moves the other, and such a row goes again once it says only what the role would have without it. Routes: `GET /api/table/{sheet}` opens with either (a ROUTES tuple), `GET /api/app-settings`, `GET /api/freight-rates`, `GET /api/freight-rates/template` and `GET /api/rates/versions` with page:rates; PAGE_USES has page:rates. Checked: check_server access (the roles' matrix with the new addresses, the Viewer's defaults, GP's answer 37 and either page unticked), check_browser rates and 3.

## Claude sign-in: no caller is no permission; switched off withdraws (8 Dec 2026, branch claude/claude-connector-179670146619623; the cold security review, GP's answers; not merged)

`assistant_caller()` no longer falls back to the fixed key when nobody is named: it gives NO_CALLER (no permission), and
`assistant_refusal` refuses then. The fixed key is named outright: server.py's McpGate, the laptop's stdio
(`mcp_server.py` run directly) and check_server. `change_person` switching someone off withdraws their Claude
connections (BE-Connect `withdraw_person`). Checked: check_server connector, access and assistant parts.

## Claude's own sign-in: the caller (8 Dec 2026, branch claude/claude-connector-179670146619623; GP's approved plan; not merged)

The AI assistant's tools now act for a caller kept per request (`assistant_caller`, a context variable set by server.py's
McpGate): the fixed key keeps the AI assistant's role and name; a person signed in through Claude (BE-Connect) gets their
own role's permissions, read again on every request (`person_caller`, `person_by_email`), and is recorded as
"<name> via Claude". `assistant_refusal` and the users tools read the caller. Checked: check_server access and connector parts.

## Part P1, figures a buyer can trust in a meeting (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "P1"; not merged)

PAGE_USES: Right cost reads `GET /api/costs/brief` (its permission page:rightcost, as the fabric's other addresses).
Checked: check_server's new part p1 (19 checks) and the parts of BE-NegoDesk (calculator, walkaway, meeting, quote_history, club, p1, with stage2, brain, costsheets) and BE-Engine (saved, list, brief, blends, p2 ...), the suite only; its assistant part (BE-Assistant); check_browser's new section p1 (desktop and iPhone 13), and f25 and p2; check_engine; tools/blocks_check.py; ruff. The one mismatch in the BE-NegoDesk run (the brain's Fab library download, run without the library part) is the same on origin/main.

## Part P2, the gap study's rows 7 to 16 (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-p2; not merged)

A new permission, `do:restore_rates` (go back to an earlier version of the rates), fixed to admins (FIXED). PAGE_USES: Right cost reads `GET /api/costs/lines`, `/quotes`, `/groups`; Prices reads `GET /api/rates/versions`. Checked: check_server's access part and part p2.

## Also in other notes and the history

Sections that mention this block's files (`access.py`):

- [Where things stand](../HISTORY.md#where-things-stand) (history)
