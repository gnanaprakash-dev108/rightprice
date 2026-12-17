# FE-Purchases-Shared: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-purchases-shared). The purchase history: Purchase files, Purchase lines, the list of Fab groups and a Fab group's page, and the price popup (price over time for a code) opened from anywhere.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Words behind the ⓘ, returns, the whole width (17 Dec 2026, branch claude/project-thread-a0atyo; GP's 17 Dec 2026 plan "Market prices like a trading app", stage 1; not merged)

- `head()`: a page's line of words goes behind the ⓘ (GP: no explanation text on any page); a count given as a node (Fab groups) stays.
- `qtyWords` and the new `rs0`: a return's quantity and value in brackets, red (FE-Kit's bracketNeg); `orderTypeCell`: a red Return tag (Order, the other order lines of a Fab group, a code). `ORDER_DEFAULT`, `orderChips`, `lineViews(order)`, `linesShown(L, order)` for Purchases › Order's Bulk default and chips; Order group keeps the lines that count.
- purchases-shared.css: `.note` and `.pbar` lose their 900 px cap; `.rettag`, `.plchips`.

## Fixes after the cold review (13 Dec 2026, branch look13-stage2)

- RP_PUR.waBtn and waIcon draw today's plain button until Web Awesome's components are in, or for good if they never come (offline, refused); once they are in, the plain one is swapped in place for Web Awesome's (RP_PUR.waLater: no redraw, nothing asked again), unless it has left the page or is in use. Size "s" (as track 3; Web Awesome 3.15 warns on "small"). o.pressed: a toggle's picked state put on the inner button a screen reader reads.
- keyTile: on paper the detail behind the ⓘ is printed under the tile (it was before the new look).

Checked: the browser sections 1c, 2-calc, 2-supplier, 2-groups, 2-library, 2-files, f25 and g-rc; blocks_check; ruff; node --check.

## Track 4's look pieces (13 Dec 2026, branch look13-track4-purchases)

- RP_PUR.waBtn, waIcon and keyTile (a Web Awesome button, an icon button, a key-figure tile with its ⓘ), and their CSS (.wab, .ktile, the header's buttons 44 px on a phone): used only by a supplier's page, a Fab group's, a code's, Purchase files, Samples vs bulk and the price popup. Nothing else in the block changed.

Checked: check_browser.py on these blocks (RIGHTPRICE_CHECK_BLOCKS), blocks_check, ruff, node --check; screenshots on made-up data at 1366 x 800 and an iPhone 13.

## The tick box's cell on AG Grid's table (12 Dec 2026, branch dec11-integration; Dec 11 C15, track 1's second step; not merged)

- A click beside a row's tick box, in its cell, ticks it on AG Grid's table too (`ticks`).

## Dec 11 job, part J (12 Dec 2026, branch dec11-t5-purchases; GP's Purchases as Order / Fabric / Supplier, J4 and J9-J13)

- The purchase lines' filters, their address, the saved views (Lines that count, All lines) and the words above the table ("Showing the lines that count in prices") moved here from purchases-lines.js (as they were), so Order › Order and Order › Order group share one copy; the filters gain "Order" (po, an exact order number).

Checked: check_server ordergroups and access, check_browser ordergroups (and the title and crumb checks moved to the new names), blocks_check, ruff, node --check.

## Look v2 frame pass: the leftovers between the shared files and the pages (10 Dec 2026, branch look-frame; GP's "Look v2" in CLAUDE.md rule 5, after the cold UI/UX review; not merged)

- The crumb is FE-Kit's (`RP.kit.crumb`, given the class noprint so it stays off paper as the old crumb did); `head()` puts Purchases' one tab row (FE-Shell) under the title; a section's ⓘ is named
  "About <the section>". A section inside a section (a Fab group's Returned to supplier) is a block with a line above it, not a card in a
  card. On a phone a button, a file's Choose button and a code's price-over-time icon are 44 px.

Checked: blocks_check ALL OK, ruff, node --check; check_browser (RIGHTPRICE_CHECK_BLOCKS=FE-Shell,FE-Kit, three shards), with section 1's new checks "Look v2 frame pass:" (one left edge, Purchases' one tab row, the offline wording).

## Look v2, step 2: less text, clean type (10 Dec 2026, branch look-g4)

Purchases pages share a title row: the title, an ⓘ with the longer words, and one line of 80 characters at most (`head`, `secHead`, `info`). Crumb separators are no-break spaces so "Purchases › Purchase lines" keeps its spaces. The period bar's note and the footnotes under the other-series, imports, to-check and outlier tables moved into an ⓘ. Type: titles 24 px 600, chart labels 12 px, no weight 800. On a phone a tick box's cell is a 44 px tap area (`ticks`). The segmented bar and pills above the title come from FE-Shell (purchTabs): left to step 1.

No figure, rule or calculation changed. Checked: blocks_check, ruff, node --check, check_browser for the Purchases, Suppliers, Uploads, Users, Notifications and admin blocks; screenshots at 1440 and iPhone 13.

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

Every date and time on this page now goes through FE-Kit's `RP.kit.day` ("09 Dec 26") or `RP.kit.when` ("09 Dec 26 9:05 PM"), India time whatever the device's zone; a time kept without a zone is UTC. Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## IA v3 part E, Rates and settings (9 Dec 2026, branch claude/peaceful-gates-22pf80-t3-rates; GP's spec docs/specs/ia-v3.md part E and the check round's answers; not merged)

The freight note's "Freight charges" link shows with page:rates, and is named after the page's new name (IA v3 E4, E7).

## The block split (7 Dec 2026, branch split-pur; GP approved: one front-end block a page)

FE-Purchases (web/purchases.js and web/purchases.css) became one block a page: FE-Purchases-Shared (web/pages/purchases-shared.js and .css: what the pages share, on `window.RP_PUR`), FE-Purchases-PricePopup, FE-Purchases-FabGroup, FE-Purchases-FabGroups, FE-Purchases-Files, FE-Purchases-Lines and FE-Purchases-SamplesBulk (web/pages/purchases-*.js). The helpers at the top of web/pages/rightcost-suppliers.js (paisa, isFirm, rsShort, lakh) and the two the supplier pages and a Fab group's page share (freightNote, returnedSection) moved here too, still global. This note keeps FE-Purchases' history (below) for every one of those blocks. Moved as is: nothing a person sees or does changed (the same HTML, CSS, behaviour, addresses and server calls). Checked: node --check of every moved file, ruff, tools/blocks_check.py; check_browser sections 1, 2-groups, 2-files, plines, fablib, suppliers, fabgroups; check_server's stage 2, library and access checks read the new files.

## The cold review of the one table (7 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "One table: Right cost's"; not merged)

Purchase lines: a view the earlier table tool kept with every line chosen (`rp-grid:purchase-lines:v1`, "all") opens All lines, not the default (its columns and sort kept, the old key removed); a search the server cut short says so above the table (`search_note`). Checked: check_browser plines ("the earlier table tool's view").

## Part F3-C, Purchase lines on Right cost's table (7 Dec 2026, branch tbl-plines; not merged)

GP's decision "One table: Right cost's": Purchase lines' table has exactly the Right cost list's structure and functions (the WFX layout); only its data and columns are its own. The page is `RP.table(cfg)` (web/pages/rightcost-table.js, server-paged list mode): the toolbar (like search, exact search, the search box, "Showing X of Y records", card view, list view, the saved views, the sort and its direction, the Filters funnel, ⋮), the select box in the column header, the Columns panel at the right edge (tick, drag, Reset to default), the selection bar, cards, a phone's compact rows, the next page on the reader's own scroll. The old table tool (RP.grid) and its folded filters are gone from this page (`.plfilters` and its styles removed). Its filters (Order type, Mode of sourcing, Unit, Currency, Month, Mill, Counts in the figures, Fab group, Fabric code) are in the Filters panel, several values each; "Counts in the figures" says Yes / No: kept apart. The saved views are Default, Lines that count and All lines (Default and Lines that count are the same lines: RP.table's first view is always "Default", the one a hand-made filter falls back to); the page still opens on the lines that count, says so above the table ("All lines" / "Only the lines that count" there choose those views), and the address still follows the filters (`#purchase-lines`, `#purchase-lines/all`, `#purchase-lines/<filters>`; a filter with several values is that key repeated). Export (CSV and Excel as shown, and the ticked rows: `POST /api/lists/purchase-lines/download`) is under ⋮. The page's title, tabs, intro and Order types are as they were; Purchase files and Fab groups are unchanged. Checked: check_browser section plines (new: checks/plines_browser.py, pages of 20 rows), f3 (Purchase lines and its next-page checks moved to plines), f3b, package_d, 1 and 3 (selectors moved to the new table); check_server stage2, every_line, f3.

## Part F3-A, the cold review of 3239262 (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

Purchase lines: a filter chosen or typed but not yet applied is kept while the table draws itself again; "Clear filters" when the server refuses the filters. Fab groups: the merge box finds each group by its code exactly (`GET /api/groups?code=`). The count still says "1 group" (check_server's text check follows the new code; check_browser section f3 sees it). Checked: check_browser section f3, check_server part f3 and stage2.

## Part F3-A, one table tool on the big lists (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

GP's decision: grow Right cost's table into one shared table tool and use it on the five big lists (Right cost's list, the Supplier list, the Fab groups, Purchase lines, the Fab library). No figure, rule or permission changed; the desktop side panel is as it was. The Fab groups and Purchase lines lists are the shared table (`web/purchases.js`). Fab groups: searched, filtered (bought in the last 12 months or not), sorted and paged on the server, Orders a column to tick, Export as shown (`GET /api/groups/download`); the merge box asks the server for the two names. Purchase lines: sorted by any heading on the server, paged by offset and limit, its own filters (folded) under the toolbar and kept in the address and in the saved view, Export as shown (`GET /api/purchases/lines/download` with the columns and the sort). Previous, Next and the "Download Excel (what is filtered)" link are gone: the table's paging and Export replace them. A phone shows both as cards. Checked: check_browser section f3, and sections 1, 2-groups, 2-files, phones, package_d (some selectors changed: see the CHECKS note).

## Part F2.5, club orders from a group's page (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-f25)

A Fab group's page has a "Club orders" button (to `#club/<the group>`) for those who may see Right cost. Checked:
check_server club (the route behind it).

## Part P2, the gap study's rows 7 to 16 (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-p2; not merged)

The page's own confirm box is now the shell's one (`confirmBox`, its words in the page's styles); taking a file's figures or keeping the history's asks in it too (was a native confirm()).

## Part F1, "the brain" (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-f1; GP's decisions of 1 Dec 2026): Samples vs bulk

GP: samples (321, M70) never in prices, but shown to learn from. Purchases > Fabric > **Samples vs bulk** (`#samples`, in
`web/purchases.js`): a Fab group (the most sampled first) and a mill: sample and bulk lines over time on the price popup's own
chart, the should-cost and the bulk median as lines; tiles (medians, samples against bulk); a table by mill
(`GET /api/purchases/samples`, `purchases.samples_vs_bulk`; MCP `samples_vs_bulk`).

## Part F1, "the brain" (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-f1; GP's decisions of 1 Dec 2026)

Purchases has tabs **Order** (Purchase lines, Purchase files) · **Fabric** (Fab library, Fab groups) · **Supplier** (the
supplier list), drawn under every Purchases page's crumb (`purchTabs`, FE-Shell). Group numbers F0001; the search reads
Fab-0001 too; merge boxes say F0012. Purchase files shows the brain's progress and the series kept; an upload's page says how
many rows of other series were not kept. "Load the purchase orders that came with RightPrice" is gone. A mill's name links to
its page whenever the role may see it. The group page and the price popup state the freight basis and compare medians with
should-cost plus freight; the group page shows returns to the supplier.

No section of the old PROGRESS.md was about this block alone. Its history is in the sections listed below (they mention its files).

## Also in other notes and the history

Sections that mention this block's files (`purchases.js`, `purchases.css`):

- [Front-end split (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-split; GP approved)](FE-Shell.md#front-end-split-1-dec-2026-branch-claudesleepy-dirac-dknzrp-split-gp-approved) (FE-Shell)
- [UI package A: Right cost made readable (30 Nov, branch claude/sleepy-dirac-dknzrp-uiA)](FE-RightCost-List.md#ui-package-a-right-cost-made-readable-30-nov-branch-claudesleepy-dirac-dknzrp-uia) (FE-RightCost-List)
