# FE-Purchases-FabLibrary: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-purchases-fablibrary). Purchases > Fab library: every PLM fabric code, found by its code, with its construction, Fab group and purchases; a new list uploaded.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Names, not e-mails, track 14 package C (13 Dec 2026, branch look14-c; GP approved, with the server change; not merged)

Who uploaded a list (the Latest list tile, each upload's line, Specification from, Corrected by later lists): the name, the e-mail in its hover (RP.kit.byWho); in an ⓘ's words, the name (else the e-mail). Look only on the pages: no figure, rate or costing rule changed.

## Fixes after the cold review (13 Dec 2026, branch look13-stage2)

- A code's page on paper: "Fabric list · PLM fabric code" (behind the ⓘ on screen) printed under the title again, and each tile's detail under the tile. Buttons plain until Web Awesome is in (RP_PUR.waBtn).

Checked: the browser sections 1c, 2-calc, 2-supplier, 2-groups, 2-library, 2-files, f25 and g-rc; blocks_check; ruff; node --check.

## The new look of a code's page (13 Dec 2026, branch look13-track4-purchases; the list itself unchanged)

- #fab-library/<code>: the title first (Fabric list · PLM fabric code behind its ⓘ), its construction the one line under it; Price over time, Open Fab group and print in the header as Web Awesome buttons; each tile one key figure and one short line, the rest behind its ⓘ.

Checked: check_browser.py on these blocks (RIGHTPRICE_CHECK_BLOCKS), blocks_check, ruff, node --check; screenshots on made-up data at 1366 x 800 and an iPhone 13.

## Dec 11 job, part J (12 Dec 2026, branch dec11-t5-purchases; GP's Purchases as Order / Fabric / Supplier, J4 and J9-J13)

- Purchases › Fabric › Fabric list: the title Purchases, the crumb "Purchases › Fabric list" (a code's page: "Purchases › Fabric list › <code>", its own title kept), the browser tab "Fabric list · Purchases"; a code page's small line "Fabric list · PLM fabric code".

Checked: check_server ordergroups and access, check_browser ordergroups (and the title and crumb checks moved to the new names), blocks_check, ruff, node --check.

## Look v2 frame pass: the leftovers between the shared files and the pages (10 Dec 2026, branch look-frame; GP's "Look v2" in CLAUDE.md rule 5, after the cold UI/UX review; not merged)

- Its own copy of the crumb gives way to FE-Purchases-Shared's; a code's page has the tab row under its title block.

Checked: blocks_check ALL OK, ruff, node --check; check_browser (RIGHTPRICE_CHECK_BLOCKS=FE-Shell,FE-Kit, three shards), with section 1's new checks "Look v2 frame pass:" (one left edge, Purchases' one tab row, the offline wording).

## Look v2, step 2: less text, clean type (10 Dec 2026, branch look-g4)

One line under the title; the lead and the PLM how-text behind the ⓘ; the section notes into ⓘ. Crumb spaces fixed.

No figure, rule or calculation changed. Checked: blocks_check, ruff, node --check, check_browser for the Purchases, Suppliers, Uploads, Users, Notifications and admin blocks; screenshots at 1440 and iPhone 13.

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

Every date and time on this page now goes through FE-Kit's `RP.kit.day` ("09 Dec 26") or `RP.kit.when` ("09 Dec 26 9:05 PM"), India time whatever the device's zone; a time kept without a zone is UTC. Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## The block split (7 Dec 2026, branch split-pur; GP approved: one front-end block a page)

FE-FabLibrary is now FE-Purchases-FabLibrary: web/library.js moved to web/pages/purchases-fab-library.js. Moved as is: nothing a person sees or does changed (the same HTML, CSS, behaviour, addresses and server calls). Checked: node --check of every moved file, ruff, tools/blocks_check.py; check_browser sections 1, 2-groups, 2-files, plines, fablib, suppliers, fabgroups; check_server's stage 2, library and access checks read the new files.

## One table: Right cost's (7 Dec 2026, branch tbl-fablib; GP's decision "One table: Right cost's")

GP: the Fab library's table is to have exactly the Right cost list's structure and functions, as WFX lays them out; only
its data and columns are its own. The codes under Find a code are now on Right cost's table, `RP.table(cfg)` (web/pages/
rightcost-table.js, server-paged list mode), in place of the table tool's toolbar and table (RP.grid): the toolbar is Right
cost's (like search, exact search, the box, Search, "Showing X of Y records", cards, list, the saved views Default / Bought /
Not bought and searches saved under a name, the sort and its direction, the Filters funnel, ⋮), the column header starts
with the select tick box, the Columns panel is the rail at the right edge (tick, drag, Reset to default), kept in this
browser under `rp-table:fab-library:v1` (the old `rp-grid:fab-library:v1` is read once and removed). "Bought or not" moved
from the toolbar's drop-down into the Filters panel; Export (CSV and Excel as shown, and the ticked rows,
`POST /api/lists/fab-library/download`) is in ⋮ and the selection bar. Cards and a phone's compact rows show short figures
(Fab group, Lines bought, Metres, Last Rs/m) with the purchases' sentence and its price chart under them. The title, tabs,
sub-tabs, intro, tiles, Purchase codes to complete, Upload and Uploads are as they were; no figure, rule or permission
changed. Checked: check_browser section fablib (checks/fablib_browser.py, a page of 20 on the made-up codes), f3 (the Fab
library's entry moved to the new table), 1 and 2-library.

## Part F3-A, one table tool on the big lists (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

GP's decision: grow Right cost's table into one shared table tool and use it on the five big lists (Right cost's list, the Supplier list, the Fab groups, Purchase lines, the Fab library). No figure, rule or permission changed; the desktop side panel is as it was. The Fab library's codes are the shared table (`web/library.js`), under Find a code: every code from the start (it used to wait for a search), searched, filtered (bought or not), sorted by code or by purchases on the server, paged, the purchases' figures as columns to tick (lines, metres, last price, last bought), Export as shown (`GET /api/fab-library/download`). The code typed exactly still comes first. A phone shows cards. Checked: check_browser section f3 and sections 1, 2-library.

## Part F1, "the brain" (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-f1; GP's decisions of 1 Dec 2026)

Fab library: Purchases' tabs under the crumb, and "Purchase codes to complete" with the Excel download
(`/api/purchases/plm-missing`).

No section of the old PROGRESS.md was about this block alone. Its history is in the sections listed below (they mention its files).

## Also in other notes and the history

Sections that mention this block's files (`library.js`):

- [Front-end split (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-split; GP approved)](FE-Shell.md#front-end-split-1-dec-2026-branch-claudesleepy-dirac-dknzrp-split-gp-approved) (FE-Shell)
- [Where things stand](../HISTORY.md#where-things-stand) (history)
