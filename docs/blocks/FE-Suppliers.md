# FE-Suppliers: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-suppliers). Right cost's Suppliers tab (one line a mill) and a supplier's page (one mill, for the meeting with it).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## A mill's name on one line (13 Dec 2026, branch look13-track6-fixes; GP's fix 1)

- The Supplier column shows a mill's name on one line, capped with "…" at the column's 240 px, the whole name in its hover
  (ag-table.js's cut-cell hover); the letters-of-intent note still wraps under it. The CSS is in web/rightcost.css (FE-Shell),
  where the list's cells were already styled.

## AG Grid's table (12 Dec 2026, branch dec11-integration; Dec 11 C15/C24, track 1's second step; not merged)

- "Gap against its own band" is not capped (`cap: 0`): the band's words are a verdict, never cut (C24); the name and the
  band's words wrap in their cell (rightcost.css, FE-Shell).

## Dec 11 job, part J (12 Dec 2026, branch dec11-t5-purchases; GP's Purchases as Order / Fabric / Supplier, J4 and J9-J13)

- Purchases › Supplier › Suppliers: the title Purchases, the crumb "Purchases › Suppliers", the browser tab "Suppliers · Purchases".

Checked: check_server ordergroups and access, check_browser ordergroups (and the title and crumb checks moved to the new names), blocks_check, ruff, node --check.

## Look v2 frame pass: the leftovers between the shared files and the pages (10 Dec 2026, branch look-frame; GP's "Look v2" in CLAUDE.md rule 5, after the cold UI/UX review; not merged)

- The crumb is FE-Kit's; the tab row comes with the title. At 1440 px the columns up to "Not costed: metres, paid Rs/m" end inside the
  table, none cut at its edge: Fabrics bought 88 px (was 96), Metres costed 96 (104), Paid 112 (132), Should-cost 140 (160), Not costed
  132 (160); every header whole on two lines and the band words whole at 1280 and 1440.

Checked: blocks_check ALL OK, ruff, node --check; check_browser (RIGHTPRICE_CHECK_BLOCKS=FE-Shell,FE-Kit, three shards), with section 1's new checks "Look v2 frame pass:" (one left edge, Purchases' one tab row, the offline wording).

## Look v2, step 2: less text, clean type (10 Dec 2026, branch look-g4)

One line under the title; the lead and the Push-firm footnote behind the ⓘ. Crumb spaces fixed; tick cells are 44 px on a phone.

No figure, rule or calculation changed. Checked: blocks_check, ruff, node --check, check_browser for the Purchases, Suppliers, Uploads, Users, Notifications and admin blocks; screenshots at 1440 and iPhone 13.

## The block split (7 Dec 2026, branch split-pur; GP approved: one front-end block a page)

web/pages/rightcost-suppliers.js became two blocks: FE-Suppliers (the list, web/pages/suppliers.js) and FE-Supplier-Page (a supplier's page, web/pages/supplier-page.js); the helpers at its top (paisa, isFirm, rsShort, lakh) and freightNote and returnedSection moved to FE-Purchases-Shared (web/pages/purchases-shared.js), still global. This note keeps the history of both. Moved as is: nothing a person sees or does changed (the same HTML, CSS, behaviour, addresses and server calls). Checked: node --check of every moved file, ruff, tools/blocks_check.py; check_browser sections 1, 2-groups, 2-files, plines, fablib, suppliers, fabgroups; check_server's stage 2, library and access checks read the new files.

## Part F3-C, the Supplier list on Right cost's table (7 Dec 2026, branch tbl-suppliers; GP's decision "One table: Right cost's"; not merged)

GP: the Supplier list's table has exactly the Right cost list's structure and functions (the WFX layout); only its data and
columns are its own. `web/pages/rightcost-suppliers.js` now draws the list with `RP.table` (web/pages/rightcost-table.js), on
the server a page at a time as before (`GET /api/suppliers`): Right cost's toolbar (like search, exact search on the whole
supplier name, the search box, "Showing X of Y records", card and list views, the saved views Default / Above / Inside /
Below its own band, the sort and its direction, the Filters panel, ⋮ More), the header row with the tick box, the Columns
rail and panel (tick, drag, Reset to default, kept in this browser under `rp-table:suppliers:v1`; the old `rp-grid:suppliers:v1`
is read once), cards and a phone's compact rows, the selection bar. Its RP.grid toolbar and table are gone. "Against its
band" is in the Filters panel; Export CSV and Excel as shown are in ⋮ (`GET /api/suppliers/download`), the ticked rows'
export in ⋮ and the selection bar (`POST /api/lists/rightcost/download`). Kept: the band bar in "Gap against its own band"
(each column has its width, so every header reads on two lines and nothing is cut short at 1280 px), the supplier's name to
its page, the intro text, the ZLOI note, the 8-second refresh while the purchases are costed again, the freight note, the
columns empty for every mill left out. `web/rightcost.css`: the Supplier table's rules follow the new table (the old
`.supscroll`, `.supcards`, `.supcard` ones gone). Checked: check_browser section suppliers (new, `checks/suppliers_browser.py`,
pages of 5 on the made-up data) and the existing supplier checks moved to the new table (1b, 1c, 2-packageb, package_d, p2;
the Supplier list's entry of f3 moved into section suppliers).

## Repo clean-up, PR 69 review (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "Repo clean-up"; not merged)

`web/pages/common.js` bandBar, `web/rightcost.css`: a mill's "gap against its own band" words are two whole pieces (the
gap and where it sits; the band's range), and in the Supplier table they go under the bar when the column is narrow, so
"+12.3%: above its band (-5.0% to ...)" is never cut short. Checked: check_browser shard 4/6 (Purchases > Supplier at 1280 px).

## Part F3-A, the cold review of 3239262 (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

The 8-second refresh while the purchases are costed again asks in place (`g.refresh()`): the rows and the scroll stay. Checked: check_browser section f3.

## Part F3-A, one table tool on the big lists (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

GP's decision: grow Right cost's table into one shared table tool and use it on the five big lists (Right cost's list, the Supplier list, the Fab groups, Purchase lines, the Fab library). No figure, rule or permission changed; the desktop side panel is as it was. The Supplier list is the shared table (`web/pages/rightcost-suppliers.js`): asked of the server a page at a time, searched by name, filtered by where each mill's gap sits against its own band (above, inside, below), sorted on the server by any heading, Columns… and Export as shown (`GET /api/suppliers/download`). Its classes (`.suptab`, `.supscroll`, `.supcards`, `.supcard`) and its phone card are as they were; the bars share the server's scale over every mill (`span`), and a column empty for every mill is still left out (`empty_cols`). Checked: check_browser section f3 and sections 1b, 1c, 2-supplier, p2.

## Part F2.5, the meeting sheet link (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-f25)

A supplier's page has a "Meeting sheet" button (to `#meeting/<mill>`) while the Calculator's parts are shown. Checked:
check_browser f25.

## Part P2, the gap study's rows 7 to 16 (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-p2; not merged)

The Supplier list has a column "Gap against its own band": a bar about 0 with the mill's own band shaded (the metres-weighted range against should-cost of the purchases its gap is over), red above it and green otherwise, the same in words beside it; sortable by how far above the band; on a phone the bar is in the mill's card (`RP.kit.bandBar`). Checked: check_server part p2 (every mill's band against Right cost's own rows), check_browser section p2.

## Part F1, "the brain" (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-f1; GP's decisions of 1 Dec 2026)

The Suppliers tab moved to **Purchases > Supplier** (`#suppliers`, a page in RP_PAGES): the server's figures (no counting in
the browser any more: `supplierCounts`, `aboveRange` gone), sortable, cards on a phone, the ZLOI-only mills, returns to the
supplier. A supplier page's crumb is Purchases › Supplier list, with Purchases' tabs, the freight basis and "Returned to
supplier". A purchase's fabric opened from it loads its own row (`/api/costs?key=`).

No section of the old PROGRESS.md was about this block alone. Its history is in the sections listed below (they mention its files).

## Also in other notes and the history

Sections that mention this block's files (`rightcost-suppliers.js`):

- [Front-end split (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-split; GP approved)](FE-Shell.md#front-end-split-1-dec-2026-branch-claudesleepy-dirac-dknzrp-split-gp-approved) (FE-Shell)
