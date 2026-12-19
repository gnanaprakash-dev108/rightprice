# RightPrice in named blocks

GP approved on 1 Dec 2026 rebuilding the app as **named blocks**, so a change can be asked for by a block's name and
touches, and is checked in, only that block. This is step 1: the map. Every file of the repository belongs to exactly
one block below (`tools/blocks_check.py` fails the checks if a file is in none or in two, or a file named here is
missing), and an admin can see the block names on the screens (below). Nothing a buyer sees and no figure changed.

The map is of the code after PostgreSQL only (pull request 50: the files store and SQLite gone, no file added or
removed) and the front-end split (pull request 51: `web/rightcost.js` split into `web/shell-base.js` and
`web/pages/rightcost-{filters,table,list,suppliers,item}.js`), both merged on 1 Dec 2026. Step 3 (1 Dec 2026, GP
approved) tidied it: the one-off scripts moved into `tools/`, data files nothing reads deleted (the ones the app or the
checks read are listed under [DATA](#data), with what reads each), the eight setup lists kept in a browser deleted, and
PROGRESS.md cut to a short status page, each block's history moved to its own note in `docs/blocks/<NAME>.md`.

## How to ask for a change

Name the block, then say what you want, in your own words:

> **FE-Fabric-Page:** on the Costing tab, show the weaving rate per pick beside the weaving cost.
>
> **BE-RightCost:** call a verdict "Push" only above 15%.

The change is then made in that block's files and checked with that block's checks (each block lists them). If it
needs another block too (a new figure on a page usually needs the BE block that works it out), the build says so first.
Not sure which block? Name the page (Dashboard, a fabric's page, Yarn prices ...): the table "Pages and their blocks"
says which block draws it. Since 7 Dec 2026 every page is a block of its own; GP's copy-ready list of the pages, each with
its block and the logic (BE-) blocks it uses, is [PAGES.md](PAGES.md). A page's block changes that page only; a BE- block
changes every page that uses it (listed first, before the build); a shared block (FE-<Area>-Shared, FE-Kit, FE-Shell)
changes several pages at once. **To see the names on the screens:** the user icon (bottom of the side panel) >
**Show block names** (admins only; off at first; kept in that browser only). A small label then shows at the top right of
every page and on the big panels over it (the New cost popup, the price popup, the quick view, the Filters drawer).
The side panel and its menus are **FE-Shell**.

## Checks by block (step 2)

GP approved step 2 on 1 Dec 2026: a change to one block runs only that block's checks and a short smoke test. Every check
of `check_server.py` and `check_browser.py` is in a tagged part (`CHECK_TAGS` in each file: a part of the suite, or a
section of the browser checks, and the blocks it covers); each block below says which in its **Check tags** line
(`tools/blocks_check.py` fails if the line and the tables disagree, if a check runs outside a tagged part, or if an FE-,
BE- or DB- block has no check). `RIGHTPRICE_CHECK_BLOCKS=FE-Fabric-Page` runs only the parts tagged FE-Fabric-Page,
what they set their data up on (`CHECK_NEEDS`), and the smoke test (SMOKE: every page opened once on a computer and an
iPhone 13, every GET address asked once, the example fabric costed). On GitHub a pull request runs:

- **only its blocks' checks and the smoke test** when it touches only FE- and BE- blocks, at most six (DOCS files
  alongside are fine), and for an FE- block the screens against main (`tools/screens_compare.py`: the pages outside the
  blocks changed that look different, listed with pictures; a report for now, not a gate);
- **every check** otherwise: a DB- block, CHECKS, DEPLOY, DATA or TOOLS, this file, a file in no block, more than six
  blocks, or the label `full-checks`. Every push to main, the nightly run and a run by hand run every check too.

**A page's checks run for that page** (GP, 7 Dec 2026). A check file in `checks/` (`checks/<feature>_checks.py`,
`checks/<feature>_browser.py`, ...) counts as the blocks it checks, not as CHECKS: `tools/blocks_check.py` reads which
parts of `check_server.py` and `check_browser.py` call it (directly, or through another check file that imports it) and
takes those parts' blocks from `CHECK_TAGS`. So a change to a page and its check file runs that page's checks. Nothing is
kept by hand: a check file no part calls fails `tools/blocks_check.py`. Still every check: `checks/fixtures/`,
`checks/golden_costing.py`, `checks/fast_resolve.py`, `checks/cost_table_checks.py`, `checks/count_reader_checks.py`, `checks/situations_checks.py`, a check file used outside any part, a check file whose parts cover more than six blocks
(the AI assistant's part is left out when another part already runs it), and `check_server.py`, `check_browser.py`,
`check_engine.py`, `tools/`, the workflow. One exception: a change to `check_server.py` or `check_browser.py` that only
changes their tables `SECTIONS`, `CHECK_TAGS`, `CHECK_NEEDS` or `DEALT_LAST` (the rest of the file the same, as Python
reads it) runs the blocks of the parts changed; a change to `SHARDS` runs every check (only a full run uses it). A new
check file still runs every check the first time (it needs a line in `check_browser.py` or `check_server.py` and here).

**Faster start** (GP, 7 Dec 2026). Every job installs `requirements-ci.lock` (every package pinned, made from
`requirements.txt` and `requirements-ci.in`) with uv, from uv's cache on GitHub: nothing is resolved, little is downloaded.
After changing either file run `python tools/blocks_check.py --lock` (needs uv); it fails until then. The deploy still
reads `requirements.txt` alone.

`python tools/blocks_check.py --changed` names the blocks a branch touches, `--plan` what GitHub runs for it, `--tags`
each block's Check tags line.

## Contents

- Front end (one block per page since 7 Dec 2026; GP's list: [PAGES.md](PAGES.md)): [FE-Shell](#fe-shell), [FE-Kit](#fe-kit),
  [FE-Home](#fe-home), [FE-RightCost-List](#fe-rightcost-list), [FE-Suppliers](#fe-suppliers), [FE-Supplier-Page](#fe-supplier-page),
  [FE-Fabric-Page](#fe-fabric-page), [FE-CreateCost](#fe-createcost), [FE-RightCost-Shared](#fe-rightcost-shared),
  [FE-RightCost-WhatIf](#fe-rightcost-whatif), [FE-RightCost-Uploads](#fe-rightcost-uploads),
  [FE-NegoDesk](#fe-negodesk), [FE-Meeting](#fe-meeting), [FE-Club](#fe-club), [FE-Purchases-Plan](#fe-purchases-plan),
  [FE-Compare](#fe-compare), [FE-Pack](#fe-pack), [FE-Market-Shared](#fe-market-shared), [FE-Market-Dashboard](#fe-market-dashboard), [FE-Market-Yarn](#fe-market-yarn),
  [FE-Market-Cotton](#fe-market-cotton), [FE-Market-CottonIn](#fe-market-cottonin), [FE-Market-FX](#fe-market-fx), [FE-Market-FXIn](#fe-market-fxin), [FE-Rates-Freight](#fe-rates-freight),
  [FE-Market-Yarn](#fe-market-yarn), [FE-Market-BringIn](#fe-market-bringin), [FE-Rates-RateCard](#fe-rates-ratecard),
  [FE-Rates-RateCard](#fe-rates-ratecard), [FE-Rates-CostSheets](#fe-rates-costsheets), [FE-Rates-Settings](#fe-rates-settings),
  [FE-Rates-CostChecks](#fe-rates-costchecks), [FE-Rates-Shared](#fe-rates-shared), [FE-Market-YarnForecast](#fe-market-yarnforecast), [FE-Market-CostAhead](#fe-market-costahead),
  [FE-Purchases-Shared](#fe-purchases-shared), [FE-Purchases-PricePopup](#fe-purchases-pricepopup),
  [FE-Purchases-FabGroup](#fe-purchases-fabgroup), [FE-Purchases-FabGroups](#fe-purchases-fabgroups),
  [FE-Purchases-Files](#fe-purchases-files), [FE-Purchases-Lines](#fe-purchases-lines), [FE-Purchases-OrderGroups](#fe-purchases-ordergroups),
  [FE-Purchases-SamplesBulk](#fe-purchases-samplesbulk), [FE-Purchases-FabLibrary](#fe-purchases-fablibrary), [FE-Users](#fe-users),
  [FE-Admin-Shared](#fe-admin-shared), [FE-Admin-ChangeRecord](#fe-admin-changerecord), [FE-Admin-ErrorLog](#fe-admin-errorlog),
  [FE-Admin-Switches](#fe-admin-switches), [FE-Admin-Health](#fe-admin-health), [FE-Connections](#fe-connections),
  [FE-Notifications](#fe-notifications), [FE-Messages](#fe-messages), [FE-Connect-Allow](#fe-connect-allow), [FE-BulkUpload](#fe-bulkupload), [FE-Uploads](#fe-uploads)
- Back end: [BE-Server](#be-server), [BE-Engine](#be-engine), [BE-Rates](#be-rates), [BE-RightCost](#be-rightcost),
  [BE-Calculator](#be-calculator), [BE-NegoDesk](#be-negodesk), [BE-Pack](#be-pack), [BE-Dashboard](#be-dashboard), [BE-Suppliers](#be-suppliers), [BE-Purchases](#be-purchases),
  [BE-FabGroups](#be-fabgroups), [BE-FabLibrary](#be-fablibrary), [BE-Forecast](#be-forecast), [BE-Access](#be-access),
  [BE-Settings](#be-settings), [BE-Assistant](#be-assistant), [BE-Platform](#be-platform), [BE-Connect](#be-connect),
  [BE-Notifications](#be-notifications), [BE-Uploads](#be-uploads), [BE-Messages](#be-messages)
- Database: [DB-Store](#db-store), [DB-RightCost](#db-rightcost), [DB-Calculator](#db-calculator), [DB-Rates](#db-rates), [DB-Purchases](#db-purchases),
  [DB-Library](#db-library), [DB-Forecast](#db-forecast), [DB-Users](#db-users), [DB-Settings](#db-settings), [DB-Platform](#db-platform),
  [DB-Connect](#db-connect), [DB-Notifications](#db-notifications), [DB-Uploads](#db-uploads)
- Outside the app: [TOOLS](#tools), [CHECKS](#checks), [DEPLOY](#deploy), [DOCS](#docs), [DATA](#data)
- [Pages and their blocks](#pages-and-their-blocks), [Tables and their blocks](#tables-and-their-blocks),
  [Changes from the proposal](#changes-from-the-proposal), [Files not placed](#files-not-placed)

**Each block's history** (what changed and why, newest first) is its note, `docs/blocks/<NAME>.md` (for example
[docs/blocks/FE-Shell.md](blocks/FE-Shell.md)); what belongs to no one block is in [docs/HISTORY.md](HISTORY.md).
`tools/blocks_check.py` checks that every block has its note and every note is a block's.

How to read a block: **Files** it owns; **Requests** the `/api/...` addresses it serves (BE: the rule behind the address
in `server.py`) or calls (FE: from its scripts); **Tables** it owns; **Depends on** the blocks it uses; **Checks** the
checks that cover it: `check_server.py` by part (`RIGHTPRICE_CHECK_PARTS`: suite, access, assistant, connector, move, layer), function
or the first words of a check's name; `check_browser.py` by section (`RIGHTPRICE_CHECK_SHARD` shares them out: 1, 1b,
1c, 2, phones, package_d, package_e, 3, blocks) or the first words of a check's name; **Check tags** the tagged parts that run when the block is changed (above).

---

## Front end

### FE-Shell

**Purpose:** the frame round every page: the side panel (on a phone the bar of tabs at the foot), its menus and sheets,
which page an address opens, the New cost popup's frame, the quote alerts' count, offline and the home-screen app.

**Files:**
- `web/rightcost.html` (the one page; loads every script)
- `web/rightcost.js` (the side panel, routing, the page frame, quote alerts' count, the "+" popup, the start)
- `web/shell-base.js` (CONFIG: the side panel's menus and Right cost's columns; state, menus, sheets, dialogs, toasts, colours)
- `web/rightcost.css` (the shell's look, and Right cost's)
- `web/phone.js`
- `web/phone.css`
- `web/offline.js`
- `web/sw.js`
- `web/manifest.webmanifest`
- `web/icons/icon-180.png` (the app icons: 5 files; web/icons/wa/ is FE-Kit)
- `web/icons/icon-192.png`
- `web/icons/icon-512.png`
- `web/icons/icon-maskable-192.png`
- `web/icons/icon-maskable-512.png`
- `web/pages/blocks.js` (the admins' block labels and "Show block names")
- `web/access.js` (who this person is and what they may do: `/api/me`, `can`, the menus hidden by role, the account menu's entries; the Users and roles page itself is FE-Users, 7 Dec 2026)
- `web/access.css` (a page this person may not open)

**Requests:** calls `GET /api/costs` (polled only while Right cost's own views are on screen), `GET /api/costs/status` (elsewhere, while the costings are worked out), `GET /api/negotiations`, `GET /api/alerts`, `POST /api/alerts/seen`, `GET /api/me` (offline.js); the service worker keeps `GET /api/...` answers (the newest 200; never the page's own timed looks, header X-RP-Poll).

**Tables:** none.

**Depends on:** FE-Kit, every FE page block (it draws them), BE-RightCost, BE-Access.

**Checks:** check_browser 1 ("{page} opens"), phones ("Phones", "Offline", "Signed out"), package_e ("Package E, the bottom bar", "the shared bottom sheet", "toasts", "colours"), 3 ("Roles: ... the menus agree"), blocks; check_server suite ("The shell is the home page and loads every page file", "Phone home-screen files are served", "The old Right cost address").

**Check tags:** check_server: smoke, rightcost, alerts, speed, access; check_browser: smoke, 1, 1b, 1c, 2-create, 2-calc, 2-fabric, 2-supplier, 2-prices, 2-packageb, 2-forecast, 2-classic, 2-groups, 2-library, 2-pilot, 2-files, phones, package_d, package_e, 3, admin, home_money, f25, p2, p1, f3, f3b, blocks, fablib, suppliers, plines, ordergroups, localtable, fabgroups, connector, check-inputs, share, g-rc, notify, messages, uploads, rates, market, millcards, speed; a change here runs every check

### FE-Kit

**Purpose:** what every page shares: how figures, rupees, dates and percentages are written (since 7 Dec 2026 also the
one copy of lakh/crore, short rupees, the "firm" check and paisa rounding: `lakh`, `rsShort`, `isFirm`, `paisa`, moved from
FE-Purchases-Shared), tables, buttons, the empty and error state, the grey outline while a page comes, the date box, the
requests to the server, the font.

**Files:**
- `web/pages/common.js` (RP.page, RP.kit; `lakh`, `rsShort`, `isFirm`, `paisa`, global and in RP.kit; since 10 Dec 2026 the one copy of how a date and a time are written, India time: `day` "09 Dec 26", `when` "09 Dec 26 9:05 PM", `todayIso` India's today for date boxes, `dayIso`; since Look v2 (10 Dec 2026) the page frame's pieces `crumb`, `titleRow`, `tabRow` and the charts' palette `CHART`, `chartColor`)
- `web/pages/common.css` (every colour, and since Look v2 (10 Dec 2026) the type scale and shapes: `--rp-fs-*`, `--rp-radius-*`, `--rp-btn-h*`)
- `web/pages/rightcost-table.js` (RP.table, Right cost's table, the one table design of every list page; in FE-RightCost-List until 7 Dec 2026)
- `web/pages/grid.js` (part F3: RP.grid, the one table tool of the big lists: sort, filters, Columns…, Export as shown, a phone's cards, the view kept per page)
- `web/pages/grid.css` (part F3: the table tool's look)
- `web/pages/ag-table.js` (dec11 C15-C27: AG Grid Community draws RP.table and RP.grid tables on a computer, the columns fitted to their content, the box hugging them)
- `web/fonts.css`
- `web/fonts/` (Poppins 400, 500, 600 and 700, Latin and Latin Extended, and its licence: 9 files)
- `web/pages/wa-kit.js` (dec11 C4: loads Web Awesome with import(), registers its icon libraries against web/icons/wa/, then the components the app uses; hands the service worker the /vendor/ and /icons/ files a load used)
- `web/icons/wa/` (dec11 C5: the app's own icons as SVG files for Web Awesome's "default" library, and the Font Awesome Free system icons the components use, each with its licence comment)
- `web/vendor/` (dec11 C1-C3: Web Awesome 3.15.0 and AG Grid Community 36.3.0, both MIT, exactly as released, each in a folder named with its version, its licence beside it; since 18 Dec 2026 uPlot 1.6.32, MIT, with its LICENSE, no mark on the chart; it replaced TradingView Lightweight Charts)
- `web/pages/price-chart.js` (GP 17 Dec 2026, stage 3: RP.priceChart, the trading-app price chart on uPlot (18 Dec 2026), loaded when first drawn: ranges 1W 1M 3M 6M 1Y 5Y All, crosshair, resize; RP.kit.sparkline, changePill, upDown)

**Requests:** calls `GET /api/meta`, `GET /api/table/{sheet}` (the drop-down lists and rate tables every page reads); RP.grid asks the address each page gives it (its list and its download), never one of its own.

**Tables:** none.

**Depends on:** BE-Engine (`/api/meta`), BE-Dashboard (`/api/table`).

**Checks:** check_browser package_d (plain words, Indian grouping, the true minus, dates), package_e ("one empty and error state"); check_server suite (`front_end_calls`: every address a page calls exists and needs its page's permission).

**Check tags:** check_server: smoke, rightcost, package_d, f3, f3b, access; check_browser: smoke, 1, 1b, 1c, 2-create, 2-calc, 2-fabric, 2-supplier, 2-prices, 2-packageb, 2-forecast, 2-classic, 2-groups, 2-library, 2-pilot, 2-files, phones, package_d, package_e, 3, admin, home_money, f25, p2, p1, f3, f3b, blocks, fablib, suppliers, plines, ordergroups, localtable, fabgroups, connector, check-inputs, share, g-rc, notify, messages, uploads, rates, market, millcards, speed; a change here runs every check

### FE-Home

**Purpose:** Home (`#dashboard`): the Dashboard (general knowledge, part F1: what to look at first: money above the range,
mills, alerts, negotiations won; the fit by fabric type on every purchase costed), with the money row and Negotiate first
on top. Pilot results was retired on 1 Dec 2026 (part F1). Was FE-Dashboard until 7 Dec 2026 (one block per page).

**Files:**
- `web/pages/dashboard.js`
- `web/pages/dashboard.css`
- `web/pages/home-money.js` (the money row and Negotiate first, part Home money)
- `web/pages/home-money.css`

**Requests:** calls `GET /api/insights`, `GET /api/home/money`, `GET /api/suppliers`, `GET /api/alerts` (the shell's answer, RP.shell.alerts: no ask of its own), `POST /api/alerts/seen`, `GET /api/negotiations/summary`, `POST /api/list`.

**Tables:** none.

**Depends on:** FE-Kit, FE-Shell, BE-Dashboard, BE-Suppliers, BE-RightCost.

**Checks:** check_browser 1 ("Dashboard opens"), 2 ("Dashboard: a mill's name opens its supplier page"), package_d, package_e; check_server brain ("Part F1, the brain: the fit by fabric type").

**Check tags:** check_server: rightcost, alerts, package_d, brain, home_money, p1, per_person, access; check_browser: 1, 2-supplier, 2-pilot, phones, package_d, package_e, home_money, p2, speed

### FE-RightCost-List

**Purpose:** Right cost's list (`#rightcost`, the Items tab): every fabric costed with its verdict, searched, filtered,
sorted, as a table, cards or compact rows, ticked, downloaded; status and remarks; the Filters drawer. IA v3 (GP, 9 Dec
2026, part G, pictures 04, 05 and 08): two views in the view menu, each with its own column choices: the Costing view
(Fabric, the 8 cost groups, Should-cost, Quoted, Gap %, Gap Rs, Verdict; whole at 1366 x 900) and the List view (the
fabric code, the quote template's columns, the cost groups and the figures; it scrolls sideways); on a phone one card per
fabric with the colour key of the 8 groups; the ⋮ with Quote uploads and Download Excel.

**Files:**
- `web/pages/rightcost-filters.js` (the rows shown, the sort, search and saved searches, the Filters drawer)
- `web/pages/rightcost-list.js`
- `web/pages/rightcost-list.css` (the list's own look: the two views, the phone's cards; IA v3, 9 Dec 2026)

**Requests:** calls `POST /api/costs/download`, `GET /api/item-status`, `POST /api/item-status`, `GET /api/item-status/log`, `GET /api/costs/groups` (the 8 cost groups), `GET /api/costs/template` (List view's quote template values, asked only while it is shown) (the rows themselves come through FE-Shell's `GET /api/costs`).

**Tables:** none.

**Depends on:** FE-Shell (CONFIG's columns, state), FE-Kit (the shared table, `web/pages/rightcost-table.js`; the colours `--rp-*`), FE-RightCost-Shared (the page's head and tabs, Download Excel's menu), FE-Fabric-Page (opens a row), FE-Purchases-PricePopup (the Fab group cell and the price popup), BE-RightCost.

**Checks:** check_browser 1 ("Right cost lists the costings"), 1b ("Right cost's Costing view at 1366 x 900", "List view"), 1c ("Right cost on {dev}"), g-rc (`checks/rcviews_browser.py`: Qlty-1's row, the ⋮ menus, the phone's cards), package_e ("compact rows"), package_b ("Package B"); check_server suite ("Right cost:", "[kind] Stage 2, Right cost").

**Check tags:** check_server: rightcost, package_b_before, package_d, p2, p1, f3, per_person, check_inputs, share, access; check_browser: 1, 1b, 1c, 2-fabric, 2-packageb, phones, package_d, package_e, p2, p1, f3, fablib, suppliers, plines, ordergroups, localtable, fabgroups, check-inputs, share, g-rc, uploads, speed

### FE-Suppliers

**Purpose:** Purchases > Supplier (part F1, 1 Dec 2026: moved from Right cost's Suppliers tab): the supplier list (one line
a mill, the server's figures). A supplier's page is FE-Supplier-Page (the block split, GP, 7 Dec 2026).

**Files:**
- `web/pages/suppliers.js`

**Requests:** calls `GET /api/suppliers` (the list; part F3: a page at a time, searched, filtered and sorted), `GET /api/suppliers/download` (part F3: the list as shown, CSV or Excel), `POST /api/lists/rightcost/download` (part F3-C: the ticked rows).

**Tables:** none.

**Depends on:** FE-Shell, FE-Kit, FE-Purchases-Shared (freightNote), FE-RightCost-List (RP.table, Right cost's table), BE-Suppliers, BE-RightCost.

**Checks:** check_browser 1b ("Right cost's Suppliers tab"), package_d, suppliers ("Suppliers F3-C": the list on Right cost's table); check_server suite ("Suppliers:"; SUPPLIER COUNTS run on the server's rows).

**Check tags:** check_server: rightcost, supplier, package_b_before, stage2, package_d, brain, p2, f3, per_person, access; check_browser: 1b, 1c, 2-packageb, phones, package_d, p2, suppliers

### FE-Supplier-Page

**Purpose:** a supplier's page (`#supplier/<a mill>`; one mill, for the meeting with it: firm and unsure evidence, returns to
the supplier, questions for the next meeting). Split from FE-Suppliers (the block split, GP, 7 Dec 2026).

**Files:**
- `web/pages/supplier-page.js`
- `web/pages/supplier-page.css`

**Requests:** calls `GET /api/supplier` (a supplier's page).

**Tables:** none.

**Depends on:** FE-Shell, FE-Kit (lakh), FE-Purchases-Shared (freightNote, returnedSection), FE-Purchases-PricePopup (RP_PURCH: the outliers, the lines to check, the imports), FE-Fabric-Page (opens a fabric), BE-Suppliers, BE-RightCost.

**Checks:** check_browser 1 ("A supplier's page opens"), 2 ("The supplier page prints ..."), package_d; check_server suite ("Supplier page:").

**Check tags:** check_server: rightcost, supplier, package_b_before, stage2, package_d, brain, meeting, p2, per_person, access; check_browser: 1c, 2-supplier, package_d, f25, suppliers

### FE-Fabric-Page

**Purpose:** a fabric's page (`#item/<a fabric>`): its tabs (Item, Costing, Negotiation), the quick view from the list,
the negotiation tracker and the draft to the mill; on the Negotiation tab, shown to admins first (the Calculator's feature
switch), the counter ladder (part F2.5), the quote history (part F2.5) and the mill's own cost break-up (iFactory v2).

**Files:**
- `web/pages/rightcost-item.js` (since 7 Dec 2026 also the ladder, the quote history and the cost break-up, moved from `rightcost-nego.js` and `rightcost-calc.js`)
- `web/pages/rightcost-item.css` (the page's own look: the cost break-up, the quote history, every mill's quote; cut from calculator.css and nego.css, 7 Dec 2026)

**Requests:** calls `POST /api/cost`, `POST /api/negotiations/event`, `POST /api/negotiations/remove`, `POST /api/draft`, `GET /api/purchases/history`, `GET /api/costs`, `GET /api/costs/lines`, `GET /api/costs/quotes`, `GET /api/costs/brief`, `GET /api/walkaway`, `GET /api/quotes/history`, `GET /api/calculator/breakup`, `POST /api/calculator/breakup`, `POST /api/lists/rightcost/download` (part F3-B: the quote history as shown).

**Tables:** none.

**Depends on:** FE-Shell, FE-Kit, FE-RightCost-Shared (`calcJSON`, `calcShown`, `calcSign`, `negoWhenShown`, `negoRival`), FE-Purchases-PricePopup (the price popup), FE-Messages (the Item tab's "Messages on this line" card, `RP_MESSAGES.lineBox`, 18 Dec 2026), BE-Engine, BE-RightCost, BE-Suppliers (drafts), BE-Purchases, BE-NegoDesk, BE-Calculator.

**Checks:** check_browser 1 ("A fabric's page opens"), 2 ("a Right cost row opened in Create cost, from the fabric's page"), 2-calc ("the mill's own cost break-up"), f25 ("F2.5 ...": the ladder and the quote history), package_b ("A purchase order whose PLM pattern says print ... its page says why"), package_d ("A fabric's page: Paid and Should-cost come first"); check_server suite ("Tracker:", "Draft:"), calculator_checks, negotiate_checks.

**Check tags:** check_server: rightcost, tracker, drafts, package_b_before, package_d, calculator, walkaway, quote_history, p2, p1, f3b, per_person, same_line, check_inputs, share, access; check_browser: 1, 1c, 2-calc, 2-fabric, 2-packageb, 2-groups, package_d, package_e, home_money, f25, p2, p1, f3b, check-inputs, share, messages

### FE-CreateCost

**Purpose:** New cost > New cost (`?new=cost`, in the popup), on GP's 24 elements (E1 to E24, 16 Dec 2026): under the
head and the tabs three columns, Elements 25% (E1 to E24 by the six steps, green / amber / grey) · Inputs 25% (the six
steps open, each field with its E-chips) · Right price 50% (the key figures, the path maths, the cost break-up: E, line,
maths, Rs/m, remarks); the Count breakup and Dyed coverage breakup pop-ups, the Path map tab with "Edit for this fabric"
(and Admin's "Use for all fabrics"), "Paid for similar cloth", Print and Save. A phone: Right price, Inputs, Elements folded.

**Files:**
- `web/pages/cost.js`
- `web/pages/cost.css`
- `docs/reference/create-cost-print.pdf` (GP's reference for the Print / PDF, 9 Dec 2026; made-up rates)

**Requests:** calls `POST /api/cost`, `POST /api/cost-sheet`, `POST /api/list/add`, `GET /api/groups/similar`.

**Tables:** none.

**Depends on:** FE-Kit, FE-Shell (the popup), BE-Engine, BE-RightCost (the fabric list), BE-FabGroups, BE-Settings (Create cost checks' limits and weave merges, read through `/api/meta`).

**Checks:** check_browser 1 ("New cost > Create cost opens"), 2 ("Create cost:", "New cost:", "No error in the console in Create cost"), package_d (what may be typed); check_server suite ("Qlty-1 through the server", "New cost's situations through the server", "New cost's elements through the server", "Brief:"), package_d_checks.

**Check tags:** check_server: brief, rightcost, package_d, p2, same_line, access; check_browser: 1, 2-create, 2-fabric, 2-prices, package_d, share

### FE-RightCost-Shared

**Purpose:** not a page: what Right cost's pages share (one block per page, 7 Dec 2026). The page `#rightcost`'s head (IA
v3: the plain heading "Right cost", no tiles or buttons over any tab) and its tabs (FE-Shell's strip; the tabs after Items
shown to admins first, the feature switch) and the tab shown; the Calculator's data (`GET /api/calculator`); What-if's own
⋮ (Download Excel); Upload quotes (IA v3 part H: opens New cost > Bulk upload, FE-BulkUpload; the column form for a mill's
own layout, `calcColumnsForm`, and the template link, `calcTemplateLink`, which Bulk upload uses);
the Download Excel menu (the toolbar's ⋮ and each tab's); the helpers the negotiation parts share (`negoWhenShown`,
`negoRival`, the supplier page's link to its meeting sheet) and those of the pages #meeting and #club (`RP_RC`). The look
these share (`rightcost-shared.css`); each page's own look is in its own block's file (7 Dec 2026: calculator.css and
nego.css, which mixed the pages' rules, cut into one file per page).

**Files:**
- `web/pages/rightcost-shared.js`
- `web/pages/rightcost-shared.css` (the head and tabs, What-if's tiles and ⋮, Upload quotes, and the rules two or more of Right cost's pages use: the cards, the steps' boxes, the counter ladder, the figures above and below)

**Requests:** calls `GET /api/calculator`, `GET /api/calculator/template`, `POST /api/calculator/check`, `POST /api/calculator/upload`, `POST /api/calculator/download`.

**Tables:** none.

**Depends on:** FE-Kit, FE-Shell (its render() draws the page through `renderRightCost`), FE-RightCost-List (the Items tab), FE-RightCost-WhatIf, FE-NegoDesk (the other tabs), BE-Calculator.

**Checks:** check_browser 1 ("Right cost lists the costings"), 2-calc (`checks/calculator_browser.py`: "Upload quotes:", "Right cost: the price basis"), f25; check_server calculator_checks (`checks/calculator_checks.py`), negotiate_checks.

**Check tags:** check_server: list, rightcost, tracker, drafts, alerts, package_b_before, package_d, calculator, walkaway, meeting, quote_history, club, p2, p1, f3, f3b, access; check_browser: 1, 1b, 1c, 2-calc, 2-fabric, 2-packageb, 2-groups, phones, package_d, package_e, home_money, f25, p2, p1, f3, f3b, fablib, suppliers, plines, ordergroups, localtable, fabgroups, g-rc, uploads

### FE-RightCost-WhatIf

**Purpose:** Right cost's What-if tab (on `#rightcost`, shown to admins first), iFactory's steps 1-5: the switch, the move by
% or Rs a kilo, the claim and its red line, the table with CSV and Excel, a rise asked, the index-linked clause with its
reference indexes and readings.

**Files:**
- `web/pages/rightcost-whatif.js`
- `web/pages/rightcost-whatif.css` (the tab's own look, 7 Dec 2026)

**Requests:** calls `POST /api/calculator/whatif`, `POST /api/calculator/download`, `GET /api/calculator/indexes`, `POST /api/calculator/indexes`, `POST /api/calculator/indexes/reading`.

**Tables:** none.

**Depends on:** FE-Kit, FE-Shell, FE-RightCost-Shared (`CALC`, `calcJSON`, `calcWhatifBody`, `calcSign`, `calcTile`), BE-Calculator.

**Checks:** check_browser 2-calc (`checks/calculator_browser.py`: "What-if"); check_server calculator_checks.

**Check tags:** check_server: rightcost, package_d, calculator, access; check_browser: 2-calc, g-rc

### FE-RightCost-Uploads

**Purpose:** Right cost > Quote uploads (`#uploads`, shown to admins first): every upload kept, its file, Clear for an admin; the
mills' rate cards, the templates, and an admin's settings (the price basis, the C2FO %, who sees the new tabs), each list in
Right cost's table (GP, 7 Dec 2026).

**Files:**
- `web/pages/uploads.js`
- `web/pages/uploads.css` (the page's own look, 7 Dec 2026)

**Requests:** calls `GET /api/calculator`, `GET /api/calculator/template`, `GET /api/calculator/uploads/{upload_id}/file`, `POST /api/calculator/clear`, `GET /api/calculator/settings`, `POST /api/calculator/settings`, `POST /api/list/download`, `POST /api/lists/uploads/download` (the lists as shown).

**Tables:** none.

**Depends on:** FE-Kit (`RP.table`), FE-Shell, FE-RightCost-Shared (Upload quotes: `calcUpload`, which opens New cost > Bulk upload), BE-Calculator.

**Checks:** check_browser 1 ("Uploads opens"), 2-calc (`checks/calculator_browser.py`: "Uploads on"), f3b, localtable; check_server calculator_checks.

**Check tags:** check_server: list, rightcost, alerts, calculator, f3b, per_person, access; check_browser: 1, 2-calc, f3b

### FE-NegoDesk

**Purpose:** Right cost's Negotiation desk tab (on `#rightcost`, shown to admins first): one row per Items group and mill
(step, status, remarks, history, the draft mail and WhatsApp, Agree for an admin), with its links to the meeting sheets and
club orders, each row's ladders and the count of quotes to re-quote (part F2.5).

**Files:**
- `web/pages/rightcost-desk.js` (since 7 Dec 2026 also the desk's part F2.5, moved from `rightcost-nego.js`)
- `web/pages/rightcost-desk.css` (the tab's own look, 7 Dec 2026)

**Requests:** calls `GET /api/desk`, `GET /api/desk/log`, `POST /api/desk/change`, `POST /api/desk/draft`, `POST /api/desk/agree`, `GET /api/walkaway`, `GET /api/quotes/requote`, `POST /api/lists/rightcost/download` (part F3-B: the desk as shown).

**Tables:** none.

**Depends on:** FE-Kit, FE-Shell, FE-RightCost-Shared (`calcJSON`, `onRightCost`), FE-Fabric-Page (`draftDialog`), BE-NegoDesk.

**Checks:** check_browser 2-calc ("Negotiation desk"), f25 ("F2.5 ..."); check_server calculator_checks, negotiate_checks.

**Check tags:** check_server: rightcost, calculator, walkaway, meeting, quote_history, p1, f3b, per_person, access; check_browser: 2-calc, f25, p1, f3b, g-rc

### FE-Meeting

**Purpose:** the meeting sheets (`#meeting`, `#meeting/<a mill>`, part F2.5; shown to admins first): every mill and the
quotes to re-quote; one printable A4 page per mill (each fabric's quote, should-cost, the counter ladder and what to ask),
the agreed prices typed back after the meeting.

**Files:**
- `web/pages/rightcost-meeting.js`
- `web/pages/rightcost-meeting.css` (the sheets' own look, on screen and on paper, 7 Dec 2026)

**Requests:** calls `GET /api/meeting/mills`, `GET /api/meeting`, `GET /api/meeting/download`, `POST /api/meeting/agreed`, `GET /api/quotes/requote`, `GET /api/calculator` (the feature switch), `POST /api/lists/rightcost/download` (part F3-B: the lists as shown).

**Tables:** none.

**Depends on:** FE-Kit, FE-Shell, FE-RightCost-Shared (`RP_RC`, `negoRival`), BE-NegoDesk.

**Checks:** check_browser f25 ("F2.5 ...": the meeting sheet); check_server negotiate_checks.

**Check tags:** check_server: rightcost, walkaway, meeting, quote_history, p1, f3b, access; check_browser: f25, p1, f3b, share

### FE-Club

**Purpose:** club orders (`#club`, `#club/<an Items group>`, part F2.5; shown to admins first): fabrics of one Items group
from one mill whose metres together reach a better band, with the saving the tool is sure of and, apart, unsure.

**Files:**
- `web/pages/rightcost-club.js`
- `web/pages/rightcost-club.css` (the page's own look, 7 Dec 2026)

**Requests:** calls `GET /api/club`, `GET /api/calculator` (the feature switch).

**Tables:** none.

**Depends on:** FE-Kit, FE-Shell, FE-RightCost-Shared (`RP_RC`), BE-NegoDesk.

**Checks:** check_browser f25 ("F2.5 ...": club orders); check_server negotiate_checks.

**Check tags:** check_server: rightcost, club, p1, access; check_browser: f25, p1

### FE-Purchases-Plan

**Purpose:** Purchases > Plan purchases (`#plan`, shown to admins first): what was agreed on Right cost's Negotiation desk,
one row per fabric code and mill, with the agreed price, the metres, who agreed it and when, and every change since.

**Files:**
- `web/pages/plan.js`
- `web/pages/plan.css` (the page's own look, 7 Dec 2026)

**Requests:** calls `GET /api/calculator` (the feature switch), `GET /api/plan`, `GET /api/plan/download`.

**Tables:** none.

**Depends on:** FE-Kit, FE-Shell, FE-RightCost-Shared (the look it shares: `web/pages/rightcost-shared.css`), FE-RightCost-List (RP.table, Right cost's table, since 13 Dec 2026), BE-NegoDesk.

**Checks:** check_browser 1 ("Plan purchases opens"), 2-calc ("Plan purchases on"); check_server calculator_checks.

**Check tags:** check_server: rightcost, calculator, access; check_browser: 1, 2-calc

### FE-Compare

**Purpose:** New cost > Compare (`?new=compare`, in the popup): two fabrics side by side.

**Files:**
- `web/pages/compare.js`

**Requests:** calls `POST /api/cost`, `POST /api/list`.

**Tables:** none.

**Depends on:** FE-Kit, FE-Shell, BE-Engine, BE-RightCost.

**Checks:** check_browser 1 ("New cost > Compare opens"), 2 ("Compare:").

**Check tags:** check_server: rightcost, access; check_browser: 1, 2-calc, g-rc

### FE-Pack

**Purpose:** New cost > Negotiation pack (`?new=pack`, in the popup): one printable page for a mill sheet, an upload or the
rows ticked, with the questions to ask.

**Files:**
- `web/pages/pack.js`
- `web/pages/pack.css`

**Requests:** calls `POST /api/pack`.

**Tables:** none.

**Depends on:** FE-Kit, FE-Shell, BE-Pack.

**Checks:** check_browser 1 ("New cost > Negotiation pack opens"), 2 ("Negotiation pack:"); check_server suite ("Pack:").

**Check tags:** check_server: list, rightcost, package_d, per_person, access; check_browser: 1, 2-calc, g-rc

### FE-Market-Shared

**Purpose:** what several Prices pages share, not a page: the dated yarn rates card (Yarn prices) and Bring in prices' dated step; the small helpers Yarn forecast and Budget both use (`window.RP_FC`).

**Files:**
- `web/dated.js` (the dated yarn rates card and Bring in prices' dated step: `window.RPDated`)
- `web/dated.css`
- `web/pages/forecast-shared.js` (Yarn forecast's and Budget's helpers, 7 Dec 2026)

**Requests:** calls `GET /api/dated-rates`, `POST /api/dated-rates`, `POST /api/dated-rates/remove`, `GET /api/dated-rates/market`, `POST /api/dated-rates/market`, `POST /api/intake/add-dated`, `GET /api/meta` (dated.js); `POST /api/lists/forecast/download` (forecast-shared.js: Export as shown on Yarn forecast and Budget).

**Tables:** none.

**Depends on:** FE-Kit, FE-Shell, BE-Rates, BE-Forecast.

**Checks:** check_browser 2 ("Yarn prices:", "The dated rate moves the purchase orders"), 2-forecast, 2-packageb (Budget); check_server dated_checks.

**Check tags:** check_server: rates, rightcost, intake, package_b_before, dated, forecast, f3b, access; check_browser: 1, 2-supplier, 2-prices, 2-packageb, 2-forecast, phones, package_d, package_e, f3b, market

### FE-Market-Dashboard

**Purpose:** Market prices > Dashboard (`#market`, `#market/<id>` on a phone; GP 17 Dec 2026, "Market prices like a trading app"): four tiles (USD, EUR, Shankar-6, one yarn), a watchlist (its toolbar: the switch Yarn · Cotton · Exchange rate and the Updated line) beside the picked price's chart and key figures; a phone's list and a price's own view. The phone's Prices opens it.

**Files:**
- `web/pages/market.js`
- `web/pages/market.css`

**Requests:** calls `GET /api/market`.

**Tables:** none.

**Depends on:** FE-Kit (RP.priceChart, sparkline), FE-Shell (Market prices' tab row), BE-Rates (rules/market.py).

**Checks:** check_browser market ("Market prices (GP 17 Dec 2026)"); the figures it shows: check_server part market_today (BE-Rates).

**Check tags:** check_browser: market

### FE-Market-Yarn

**Purpose:** Market prices > Yarn prices > Yarn prices (`#yarn`, GP 14 Dec 2026: yarn prices by month): one table per month, chosen by Year (2010 to this year) and Month (no future month) in one bar with the month as its sub-heading and "N yarns · M at Rs 1 (ask price)"; on the right, for an editor, "N changed · Undo · Save", Upload and Template. Right cost's table (RP.table: the WFX toolbar, views, the Columns panel) with Yarn (pinned) · Similar names · Composition · Count · Resultant count in Ne · Rs/kg · Dye charge, across the page's width; an editor types Rs/kg, Dye charge and Similar names in the table and one Save writes the month. A month with no prices offers Migrate yarn price data (its popup opens by itself for an editor). Beside it, for an Admin on a month before the latest month with prices, Fill from web indices (GP, 18 Dec 2026): From / To months, the dry run as a table (Yarn · Rs/kg proposed · Series · Index then → anchor, or why none) and one Save; a price from it shows ⚠ (aqua) with its Basis on hover. ⋮: Export as shown, Fibre factors, Change history. `#yarn/<YYYY-MM>` keeps the month; `#yarn/blends`, `#yarn/cotton` and `#blendyarns` open this month; `#yarn/<yarn key>` opens this month found by that yarn. Stage 4 (GP, 17 Dec 2026): the chips In-house · From the web · Suggestions · Yarn forecast · Bring in prices; In-house's sheet tabs (Standard first, a tab per mill `#yarn/mill/<id>[/<YYYY-MM>]`, + Create new for an Admin); every sheet's "vs last month" pill and 12 months' small line; From the web (`#yarn/web[/<YYYY-MM>]`) and Suggestions (`#yarn/suggestions[/<YYYY-MM>]`, Keep into a mill's sheet).

**Files:**
- `web/pages/yarn.js`
- `web/pages/yarn.css`

**Requests:** calls `GET /api/yarn-prices?month=`, `POST /api/yarn-prices/{month}` (Save), `POST /api/yarn-prices/{month}/migrate`, `GET /api/yarn-prices/{month}/template`, `POST /api/yarn-prices/{month}/upload`, `GET /api/yarn-backfill` and `POST /api/yarn-backfill` (Fill from web indices, Admin), `GET /api/table/Fibre_Factors` and `PUT /api/table/Fibre_Factors` (⋮ Fibre factors, RP.kit.editTable), `GET /api/blend-yarns` (⋮ Change history), `POST /api/lists/yarn-prices/download` (Export as shown); stage 4: `GET /api/yarn-sheets`, `POST /api/yarn-sheets`, `GET /api/yarn-sheets/{sheet_id}`, `POST /api/yarn-sheets/{sheet_id}/{month}`, `POST /api/yarn-sheets/{sheet_id}/{month}/upload`, `GET /api/yarn-web`, `GET /api/yarn-suggestions`, `POST /api/yarn-suggestions/keep`.

**Tables:** none.

**Depends on:** FE-Kit, FE-Shell (`RP.beforeLeave`, `dialog`), FE-RightCost-Shared (RP.table), BE-Rates.

**Checks:** check_browser 1 ("Yarn prices opens"), 2 ("Yarn prices:", "After a change of rates every page answers at once"), phones ("Offline: Upload (Yarn prices) says at once..."), market ("Yarn prices by month": the month's API answered in the page by checks/market_browser.py YarnMock; "Yarn prices, stage 4": the chips and a mill's tab); check_server suite ("Yarn rate edit"), yarnsheets (checks/yarn_sheets_checks.py).

**Check tags:** check_server: rates, rightcost, dated, blends, yarnlist, yarnsheets, yarnbackfill, access; check_browser: 1, 2-supplier, 2-prices, phones, package_d, package_e, ordergroups, market

### FE-Market-Cotton

**Purpose:** Market prices > Cotton prices > Cotton prices (`#cotton`): since 17 Dec 2026 (stage 3) in the trading look: the picked cotton's price, change and chart beside a list of every cotton with its % and sparkline, and the sites read every day in short (the form to add a price is on Bring in prices, FE-Market-CottonIn).

**Files:**
- `web/pages/cotton.js`
- `web/pages/cotton.css`

**Requests:** calls `GET /api/market`, `GET /api/cotton-sites`.

**Tables:** none.

**Depends on:** FE-Kit (RP.priceChart, sparkline), FE-Shell, BE-Rates (rules/market.py, rules/cotton_sites.py).

**Checks:** check_browser 1 ("Cotton prices opens"), 2 ("Cotton prices:"); check_server suite ("Cotton price added").

**Check tags:** check_server: rates, rightcost, access; check_browser: 1, 2-prices, package_d, market

### FE-Market-CottonIn

**Purpose:** Market prices > Cotton prices > Bring in prices (`#cotton-in`, IA v3 part D5): since 17 Dec 2026 (stage 3) the sites read every day (CAI, CCI's floor prices and the Cotlook A Index read since 18 Dec 2026, the A Index its own series in US cents/lb; MCX and ICE a link and a switch), each reading kept or dropped by a person, and the form, folded under Add a price; do:edit_rates.

**Files:**
- `web/pages/cotton-in.js`
- `web/pages/cotton-in.css`

**Requests:** calls `POST /api/cotton`, `GET /api/cotton-sites`, `POST /api/cotton-sites/switch`, `POST /api/cotton-sites/read`, `POST /api/cotton-sites/decide`.

**Tables:** none.

**Depends on:** FE-Kit, FE-Shell, BE-Rates.

**Checks:** check_browser 2 ("Cotton prices:"), market ("a Viewer ... no Bring in tab").

**Check tags:** check_browser: 1, 2-prices, package_d, market

### FE-Market-FX

**Purpose:** Market prices > Exchange rates > Exchange rates (`#fx`): rupees per unit of each currency, by month (the two forms are on Bring in exchange rates, FE-Market-FXIn).

**Files:**
- `web/pages/fx.js`
- `web/pages/fx.css`

**Requests:** calls `GET /api/fx-rates`, `GET /api/fx-daily`.

**Tables:** none.

**Depends on:** FE-Kit, FE-Shell, BE-Rates.

**Checks:** check_browser 1 ("Exchange rates opens").

**Check tags:** check_server: rightcost, access; check_browser: 1, package_d, market

### FE-Market-FXIn

**Purpose:** Market prices > Exchange rates > Bring in exchange rates (`#fx-in`, IA v3 part D6): "Enter a rate" and "Bring in a table of rates", moved from Exchange rates; do:edit_rates.

**Files:**
- `web/pages/fx-in.js`
- `web/pages/fx-in.css`

**Requests:** calls `GET /api/fx-rates` (the sources a rate may name), `POST /api/fx-rates`, `POST /api/fx-rates/import`, `GET /api/fx-daily`, `POST /api/fx-daily/settings`, `POST /api/fx-daily/fetch`.

**Tables:** none.

**Depends on:** FE-Kit, FE-Shell, BE-Rates.

**Checks:** check_browser package_d ("exchange rate entry"), market ("a Viewer ... no Bring in tab").

**Check tags:** check_browser: 1, 2-prices, package_d, package_e, market

### FE-Rates-Freight

**Purpose:** Rates and settings > Freight charges (`#freight`; Dec 11 part F, 12 Dec 2026): one sheet for every mill (no Mill picker). Left, the lanes of the bulk purchases with a search box: Factory location, Rs/kg and From as boxes for do:edit_rates (a location typed on one lane fills every lane of its supplier code), "Default" in grey on a lane with no rate while a Default is set; right, Default Rs/kg, Excel template (Download, Bring in) and History. One Save (FE-Rates-Shared's engine).

**Files:**
- `web/pages/freight.js`
- `web/pages/freight.css`

**Requests:** calls `GET /api/freight-rates`, `POST /api/freight-rates/batch` (with `check` first), `POST /api/freight-rates/upload`, `GET /api/freight-rates/template`.

**Tables:** none.

**Depends on:** FE-Kit, FE-Shell, FE-Rates-Shared (`RPRates.bar`, `RPRates.picker`), BE-Rates.

**Checks:** check_browser 1 ("Freight rates opens"), rates ("IA v3"), millcards ("IA v3 F4").

**Check tags:** check_server: rightcost, package_d, p2, access; check_browser: 1, package_d, rates, millcards

### FE-Market-BringIn

**Purpose:** Market prices > Yarn prices > Bring in prices (`#intake`, IA v3 part D4): three cards, yarn prices from a file, a web page or a price service (do:edit_rates), reviewed before anything is added, the reviewed rows also as dated yarn rates (FE-Market-Shared) or a price site's data (FE-Market-YarnForecast); below them Data sources and Our mills' prices with Price sites' data, moved from Yarn forecast (page:forecast; `#intake/sources`, `#intake/mills`; `#forecast/sources` and `/mills` open them). Stage 4 (GP, 17 Dec 2026): Yarn prices' chips, then three sub-tabs: Upload (`#intake`: the yarn prices file into Standard or a mill's sheet by month (do:edit_rates), the file and web page ways, Our mills' prices), Web sites (`#intake/web`, `#intake/sources`: the yarn web sites with their switches, + Add a web address, Waiting for your OK; the forecast's every data source folded under it), API (Coming soon, said only when clicked). The price service card is no longer shown (its address stays).

**Files:**
- `web/pages/intake.js`
- `web/pages/intake-yarn-data.js`
- `web/pages/intake.css`

**Requests:** calls `POST /api/intake/file`, `POST /api/intake/link`, `POST /api/intake/api`, `POST /api/intake/map`, `POST /api/intake/add`; the dated step's (FE-Market-Shared); Data sources and Our mills' prices (page:forecast): `GET /api/yarn-data`, `POST /api/yarn-data/fetch`, `GET /api/yarn-data/fetch/{fetch_id}`, `POST /api/yarn-data/keep`, `POST /api/yarn-data/discard`, `GET /api/yarn-data/prices`, `POST /api/yarn-data/prices`, `POST /api/yarn-data/prices/remove`, `POST /api/lists/forecast/download`. Stage 4: `GET /api/yarn-upload-targets`, `POST /api/yarn-prices/{month}/upload`, `POST /api/yarn-sheets/{sheet_id}/{month}/upload` (Upload's target); `GET /api/yarn-web/sites`, `POST /api/yarn-web/sites`, `POST /api/yarn-web/sites/switch`, `POST /api/yarn-web/keep`, `POST /api/yarn-web/skip` (Web sites, intake-yarn-data.js).

**Tables:** none.

**Depends on:** FE-Kit, FE-Shell, FE-Market-Shared (`RPDated.fromIntake`, `RP_FC`), FE-Market-YarnForecast (`RPYarn.siteFromIntake`), BE-Rates, BE-Forecast.

**Checks:** check_browser 1 ("Bring in prices opens"), 2 ("Bring in prices:"), 2-forecast ("a source's saved copy", "Our mills' prices"), market ("a Viewer sees Data sources and Our mills' prices"); check_server suite ("Bring in prices:").

**Check tags:** check_server: rightcost, intake, dated, yarnsheets, access; check_browser: 1, 2-prices, package_d, market

### FE-Rates-RateCard

**Purpose:** Rates and settings > Mill rate card > Rate card (`#ratecard`; Dec 11 part E, 12 Dec 2026): the 14 rate tables on one sheet, packed in CSS columns (3 at 1366 px, 2 at about 1100 px, 1 on a phone; each table fills its card: part L, 14 Dec 2026) (Class_Defaults as three cards), every figure a box for do:edit_rates, one Save, Versions and Go back; sheet tabs Standard and each mill with a card ("N differ"), + Create new (the supplier list, Copy from). A mill's sheet (`#ratecard/mill/<key>`): the same sheet, differing figures shaded aqua with "Std <figure>" (no setting on a card since GP, 16 Dec 2026), Remove card. `#ratecard/<table or old chip>`, `#rates/<table>` and `#settings/<rate card table>` open Standard scrolled to that table.

**Files:**
- `web/pages/ratecard.js`
- `web/pages/ratecard.css`

**Requests:** calls `GET /api/table/{sheet}`, `PUT /api/tables` (with `check` first), `GET /api/rates/versions`, `POST /api/rates/restore` (through RP.kit.savedLine); `GET /api/mill-cards`, `POST /api/mill-cards`, `GET /api/mill-cards/{key}`, `POST /api/mill-cards/{key}/save` (with `check` first), `POST /api/mill-cards/{key}/remove`, `GET /api/mill-cards/{key}/versions`, `POST /api/mill-cards/{key}/restore`.

**Tables:** none.

**Depends on:** FE-Kit, FE-Shell, FE-Rates-Shared (`RPRates.chips`, `RPRates.bar`, `RPRates.picker`), BE-Rates.

**Checks:** check_browser 1 ("Mill rate card opens"), rates ("IA v3 E2"), p2, millcards ("IA v3 F").

**Check tags:** check_server: rates, rightcost, p2, access; check_browser: 1, 2-prices, package_d, package_e, p2, rates, millcards

### FE-Rates-CostSheets

**Purpose:** Rates and settings > Mill rate card > Mill cost sheets (`#costsheets`): a mill's own figures set beside the rate master, drafted into rate changes.

**Files:**
- `web/pages/costsheets.js`
- `web/pages/costsheets.css`

**Requests:** calls `GET /api/costsheet`, `GET /api/costsheet/template`, `POST /api/costsheet/upload`, `POST /api/costsheet/remove`, `POST /api/costsheet/apply`, `GET /api/meta`.

**Tables:** none.

**Depends on:** FE-Kit, FE-Shell, FE-Rates-Shared (`RPRates.bar`, `RPRates.info`), BE-Rates.

**Checks:** check_browser 1 ("Mill cost sheets opens"), 2 ("Mill cost sheets:"), p2, rates; check_server suite ("Cost sheet:").

**Check tags:** check_server: rightcost, costsheets, p2, access; check_browser: 1, 2-prices, package_d, rates

### FE-Rates-Settings

**Purpose:** Rates and settings > Calculation settings (`#settings`; Dec 11 part G, 12 Dec 2026): one sheet in 3 columns, General (choices as drop-downs, every digit as stored, the placeholder switches under "Details for an admin") and Tool unsure (Right cost's 7 thresholds) then the Create cost checks line (do:edit_rates); Weave list; Content groups (read only); Supplier cost ratios across the width below. One Save: the rate tables, then Tool unsure. No Mill picker (GP's answer 35). `#settings/<table or old chip>` and `#rates/<Settings, Supplier_Benchmarks, Weaves or Content_Groups>` open it scrolled to that card; `#settings/checks` (and `#cost-checks`) draw FE-Rates-CostChecks.

**Files:**
- `web/pages/settings.js`
- `web/pages/settings.css`

**Requests:** calls `GET /api/table/{sheet}`, `PUT /api/tables` (with `check` first), `GET /api/rates/versions` (through RP.kit.savedLine), `GET /api/app-settings`, `POST /api/app-settings`, `GET /api/cost-checks` (do:edit_rates).

**Tables:** none.

**Depends on:** FE-Kit, FE-Shell, FE-Rates-Shared (`RPRates.chips`, `RPRates.bar`, `RPRates.info`), FE-Rates-CostChecks (drawn in its chip), BE-Rates, BE-Settings.

**Checks:** check_browser 1 ("Calculation settings opens"), rates ("IA v3 E5"), p2.

**Check tags:** check_server: rates, rightcost, p2, access; check_browser: 1, 2-packageb, package_d, package_e, p2, rates

### FE-Rates-CostChecks

**Purpose:** Rates and settings > Calculation settings > Create cost checks (the chip `#settings/checks`; `#cost-checks` opens it; package D): weave merge suggestions and Create cost's limits.

**Files:**
- `web/pages/costchecks.js`
- `web/pages/costchecks.css`

**Requests:** calls `GET /api/cost-checks`, `POST /api/cost-checks/weave`, `POST /api/cost-checks/limits`, `POST /api/cost-checks/undo`.

**Tables:** none.

**Depends on:** FE-Kit, FE-Shell, FE-Rates-Shared (`RPRates.bar`, `RPRates.info`), BE-Settings.

**Checks:** check_browser package_d (Create cost checks), rates; check_server package_d_checks.

**Check tags:** check_server: rightcost, package_d, access; check_browser: package_d, rates

### FE-Rates-Shared

**Purpose:** What the pages of Rates and settings share (Dec 11 parts E, F, G): the page's one line with its ⓘ (CLAUDE.md rule 5); the sheets' one editing engine `RPRates.sheet` / `RPRates.actions` (every figure a box for do:edit_rates, yellow when changed, a Placeholder's amber edge and ⚠, "Save · N changes", Undo changes, the source line, the keys, a Save checked first, the leaving question through `RPRates.guard` / `confirmLeave`); `RPRates.ui`'s small button, link, drop-down, box and pop-up helpers. Not a page.

**Files:**
- `web/pages/rates-shared.js`
- `web/pages/rates-shared.css`

**Requests:** none of its own: each page's Save is sent by the page (`send`); `GET /api/rates/versions` and `POST /api/rates/restore` through RP.kit.savedLine.

**Tables:** none.

**Depends on:** FE-Kit, FE-Shell, BE-Rates.

**Checks:** check_browser rates ("IA v3"), millcards ("IA v3 F"); check_server access (what the pages of page:rates call).

**Check tags:** check_server: access; check_browser: 1, 2-prices, package_d, package_e, p2, rates, millcards

### FE-Market-YarnForecast

**Purpose:** Market prices > Yarn prices > Yarn forecast (`#forecast`): its sources, our mills' prices, the report, its settings; `window.RPYarn.siteFromIntake` (Bring in prices' rows as a price site's data).

**Files:**
- `web/pages/forecast.js`
- `web/pages/forecast.css`

**Requests:** calls `GET /api/forecast`, `GET /api/forecast/status`, `GET /api/forecast/series`, `POST /api/forecast/train`, `GET /api/forecast/report`, `GET /api/forecast/report/download`, `GET /api/yarn-data`, `GET /api/yarn-data/settings`, `POST /api/yarn-data/settings`, `POST /api/yarn-data/fetch`, `GET /api/yarn-data/fetch/{fetch_id}`, `POST /api/yarn-data/keep`, `POST /api/yarn-data/discard`, `GET /api/yarn-data/prices`, `POST /api/yarn-data/prices`, `POST /api/yarn-data/prices/remove`, `GET /api/meta`; `POST /api/lists/forecast/download` (part F3-B, through FE-Market-Shared).

**Tables:** none.

**Depends on:** FE-Kit, FE-Shell, FE-Market-Shared (`RP_FC`), BE-Forecast.

**Checks:** check_browser 1 ("Yarn forecast opens"), 2 ("Yarn forecast:", "Our mills' prices:"); check_server forecast_checks, package_b_checks ("the forecast ... before any training").

**Check tags:** check_server: rightcost, package_b_before, forecast, f3b, access; check_browser: 1, 2-packageb, 2-forecast, package_d, f3b, ordergroups, market

### FE-Market-CostAhead

**Purpose:** Market prices > Yarn prices > Yarn forecast > Fabric cost ahead (`#budget`): a fabric or a set of fabrics on a previous month's, today's and a coming month's yarn prices.

**Files:**
- `web/pages/budget.js`
- `web/pages/budget.css`

**Requests:** calls `GET /api/budget/choices`, `POST /api/budget`; `POST /api/lists/forecast/download` (part F3-B, through FE-Market-Shared).

**Tables:** none.

**Depends on:** FE-Kit, FE-Shell, FE-Market-Shared (`RP_FC`), BE-Forecast.

**Checks:** check_browser 1 ("Budget opens"), 2 ("Budget:"); check_server package_b_checks ("... Budget before any training").

**Check tags:** check_server: rightcost, package_b_before, forecast, f3b, access; check_browser: 1, 2-packageb, 2-forecast, package_d, market

### FE-Purchases-Shared

**Purpose:** what the pages of Purchases share (the block split, GP, 7 Dec 2026: FE-Purchases and FE-FabLibrary became one block a page): the crumb and Purchases' tabs, the tiles and tables, the price chart (plain SVG), the period bar, the lines kept apart (imports, letters of intent, other orders, the lines to check), the price popup's place in the history (Back closes it), the freight basis, `.rp-purch`'s look (`purchases-shared.css`), and the helpers the supplier pages use too (freightNote, returnedSection; paisa, isFirm, rsShort and lakh moved to FE-Kit on 7 Dec 2026). Not a page. The pages read it from `window.RP_PUR`.

**Files:**
- `web/pages/purchases-shared.js`
- `web/pages/purchases-shared.css`

**Requests:** calls `POST /api/purchases/price-check` (a line to check: counted, or held apart again).

**Tables:** none.

**Depends on:** FE-Kit, FE-Shell, FE-Purchases-PricePopup (a code's button opens it), BE-Purchases.

**Checks:** check_server stage2_checks (the Fab groups search, its CSS kept on `.rp-purch`, every Purchases file parses and loads before the shell's own); check_browser 1, 2 ("Stage 2:").

**Check tags:** check_server: rightcost, supplier, package_b_before, stage2, library, every_line, every_line_extra, upgrade, package_d, brain, meeting, p2, f3, access; check_browser: 1, 1b, 1c, 2-supplier, 2-packageb, 2-groups, 2-library, 2-files, phones, package_d, f25, p2, f3, f3b, fablib, suppliers, plines, ordergroups, fabgroups

### FE-Purchases-PricePopup

**Purpose:** the price popup (price over time for one fabric code), opened from anywhere (Right cost, a Fab group, Purchase lines, the Fab library, a supplier's page), and Right cost's Fab group cell (`RP_PURCH`).

**Files:**
- `web/pages/purchases-price-popup.js`

**Requests:** calls `GET /api/purchases/history`.

**Tables:** none.

**Depends on:** FE-Kit, FE-Shell, FE-Purchases-Shared, BE-Purchases, BE-FabGroups.

**Checks:** check_browser 1 ("Stage 2: the price popup opens"), 2 ("The usual range over time:"); check_server stage2_checks.

**Check tags:** check_server: rightcost, stage2, every_line, every_line_extra, upgrade, package_d, brain, access; check_browser: 1, 2-groups, phones

### FE-Purchases-FabGroup

**Purpose:** Purchases > Fab group, one Fab group's page (`#group/<code>`): its usual range over time, its mills, the cheapest regular mill, its codes and the lines kept apart.

**Files:**
- `web/pages/purchases-fab-group.js`
- `web/pages/purchases-fab-group.css`

**Requests:** calls `GET /api/groups/{code}`.

**Tables:** none.

**Depends on:** FE-Kit, FE-Shell, FE-Purchases-Shared, FE-Purchases-PricePopup, FE-Supplier-Page (a mill opens its page), BE-FabGroups.

**Checks:** check_browser 1 ("Stage 2: a Fab group opens"), 2 ("Stage 2:"); check_server stage2_checks.

**Check tags:** check_server: rightcost, stage2, every_line, every_line_extra, upgrade, package_d, brain, access; check_browser: 1, 1c, 2-packageb, 2-groups, 2-library, 2-files, package_d, fabgroups

### FE-Purchases-FabGroups

**Purpose:** Purchases > Fab groups (`#groups`): every Fab group (F0001 ...) on Right cost's table, and the admin merge.

**Files:**
- `web/pages/purchases-fab-groups.js`

**Requests:** calls `GET /api/groups`, `GET /api/groups/download` (part F3: the Fab groups as shown), `POST /api/lists/fab-groups/download` (part F3-C: the ticked groups), `POST /api/groups/merge`, `POST /api/groups/unmerge`.

**Tables:** none.

**Depends on:** FE-Kit, FE-Shell, FE-Purchases-Shared, FE-RightCost-List (RP.table, Right cost's table), BE-FabGroups.

**Checks:** check_browser 1 ("Stage 2: {title} opens"), fabgroups ("Fab groups (", part F3-C: checks/fabgroups_browser.py); check_server stage2_checks.

**Check tags:** check_server: rightcost, stage2, every_line, every_line_extra, upgrade, package_d, brain, f3, access; check_browser: 1, 2-files, phones, package_d, f3, fabgroups

### FE-Purchases-Files

**Purpose:** Purchases > Purchase files (`#purchase-files`): the admin upload of purchase-order files, read in the background, the disagreements, the lines skipped and the purge.

**Files:**
- `web/pages/purchases-files.js`
- `web/pages/purchases-files.css`

**Requests:** calls `GET /api/purchases/uploads`, `GET /api/purchases/uploads/{upload_id}`, `POST /api/purchases/upload`, `POST /api/purchases/read-again`, `POST /api/purchases/disagreements`, `GET /api/purchases/skipped/{upload_id}`, `GET /api/purchases/purge`, `POST /api/purchases/purge`.

**Tables:** none.

**Depends on:** FE-Kit, FE-Shell, FE-Purchases-Shared, BE-Purchases.

**Checks:** check_browser 1 ("Stage 2: {title} opens"), 2 ("Purchase files:"); check_server stage2_checks (the file box and TOO BIG run under node).

**Check tags:** check_server: rightcost, stage2, every_line, every_line_extra, upgrade, package_d, brain, access; check_browser: 1, 2-groups, 2-files, phones, package_d, plines

### FE-Purchases-Lines

**Purpose:** Purchases > Order > Order (`#purchase-lines`; "Purchase lines" until 12 Dec 2026): every stored purchase-order line on Right cost's table, filtered (the filters in the address, an order's exact filter among them: Order group opens it), and the table of order types.

**Files:**
- `web/pages/purchases-lines.js`

**Requests:** calls `GET /api/purchases/lines`, `GET /api/purchases/lines/download`, `POST /api/lists/purchase-lines/download` (part F3-C: the ticked lines), `GET /api/purchases/order-types`, `POST /api/purchases/order-types`.

**Tables:** none.

**Depends on:** FE-Kit, FE-Shell, FE-Purchases-Shared, FE-Purchases-PricePopup, FE-RightCost-List (RP.table, Right cost's table), BE-Purchases.

**Checks:** check_browser 1 ("Stage 2: {title} opens"), 2 ("Every purchase-order line stored"), plines ("Purchase lines", part F3-C: checks/plines_browser.py); check_server stage2_checks.

**Check tags:** check_server: rightcost, stage2, every_line, every_line_extra, upgrade, package_d, brain, f3, ordergroups, access; check_browser: 1, phones, package_d, f3b, plines, ordergroups

### FE-Purchases-OrderGroups

**Purpose:** Purchases > Order > Order group (`#order-groups`, GP's Dec 11 job, part J9-J13, 12 Dec 2026): one row per purchase
order number over the lines Order > Order's view and filters keep (Order in full, its earliest date, the mill of most metres
with "+N", Lines, Fabric codes, Metres, Value Rs, Avg Rs/m; an ⓘ on a cell for the lines left out), on Right cost's table;
a row opens Order > Order on that order's lines only.

**Files:**
- `web/pages/purchases-order-groups.js`
- `web/pages/purchases-order-groups.css`

**Requests:** calls `GET /api/purchases/orders`, `GET /api/purchases/orders/download`, `POST /api/lists/purchase-lines/download` (the ticked orders: Order > Order's own address, the same permission).

**Tables:** none.

**Depends on:** FE-Kit, FE-Shell, FE-Purchases-Shared (the line filters, views and words both Order pages share), FE-RightCost-List (RP.table, Right cost's table), FE-Purchases-Lines (a row opens it), BE-Purchases.

**Checks:** check_server ordergroups (checks/ordergroups_checks.py: the rows against the purchase lines for the same filters, the download, the order filter, paging, the sort); check_browser ordergroups (checks/ordergroups_browser.py: the page, paging on small pages, a row's click to Order > Order filtered by that order, the phone's cards).

**Check tags:** check_server: ordergroups, access; check_browser: ordergroups

### FE-Purchases-SamplesBulk

**Purpose:** Purchases > Samples vs bulk (`#samples`, GP, 1 Dec 2026): samples against the bulk purchases of a Fab group (or a mill) and should-cost, over time; samples are in no price, range or verdict.

**Files:**
- `web/pages/purchases-samples.js`
- `web/pages/purchases-samples.css`

**Requests:** calls `GET /api/purchases/samples`.

**Tables:** none.

**Depends on:** FE-Kit, FE-Shell, FE-Purchases-Shared, BE-Purchases, BE-FabGroups.

**Checks:** check_browser 1 ("Stage 2: {title} opens"); check_server stage2_checks.

**Check tags:** check_server: rightcost, stage2, every_line, every_line_extra, upgrade, package_d, brain, access; check_browser: 1, 1c

### FE-Purchases-FabLibrary

**Purpose:** Purchases > Fab library (`#fab-library`, `#fab-library/<code>`): every PLM fabric code, found by its code, with its construction, Fab group and purchases; a new list uploaded.

**Files:**
- `web/pages/purchases-fab-library.js`

**Requests:** calls `GET /api/fab-library`, `GET /api/fab-library/search`, `GET /api/fab-library/download` (part F3: the codes as shown), `POST /api/lists/fab-library/download` (the ticked codes), `GET /api/fab-library/code/{code}`, `GET /api/fab-library/uploads/{upload_id}`, `POST /api/fab-library/upload`, `GET /api/purchases/plm-missing` (the purchase codes to complete, an Excel).

**Tables:** none.

**Depends on:** FE-Kit, FE-Shell, FE-Purchases-Shared (`.rp-purch`'s look), FE-Purchases-PricePopup (the price popup), FE-Purchases-FabGroup (a group's page), FE-RightCost-List (RP.table, Right cost's table), BE-FabLibrary.

**Checks:** check_browser 1 ("The Fab library opens", "The Fab library: a code's page"), 2 ("The Fab library:"), fablib ("Fab library (", checks/fablib_browser.py: the one table); check_server library_checks.

**Check tags:** check_server: rightcost, library, package_d, brain, f3, access; check_browser: 1, 2-library, phones, package_d, f3, fablib

### FE-Users

**Purpose:** Users and roles (`#users`): who may use RightPrice and what each role may do; people added, roles changed, switched off, the record of changes. (Who this person is and the menus hidden by role are FE-Shell's `web/access.js`.)

**Files:**
- `web/pages/users.js` (moved from `web/access.js`, 7 Dec 2026)
- `web/pages/users.css` (moved from `web/access.css`)

**Requests:** calls `GET /api/users`, `POST /api/users/add`, `POST /api/users/change`, `POST /api/users/permissions`.

**Tables:** none.

**Depends on:** FE-Shell (`RPA`, `can`, render), FE-Kit, FE-Admin-Shared (`RP_ADM`: who did a change, by name), BE-Access.

**Checks:** check_browser 3 ("Roles:", "Someone not let in", "The profile's notes") and admin ("Users and roles: every Web Awesome control has its own name"); check_server access part (access_checks).

**Check tags:** check_server: rightcost, package_d, access; check_browser: package_d, 3, admin

### FE-Admin-Shared

**Purpose:** what the four admin pages (part F0) share, not a page: the time in words, the page that failed, the page shut while permissions are off, Web Awesome's button, and a person's name in place of an e-mail where Users and roles knows it (`window.RP_ADM`; 13 Dec 2026).

**Files:**
- `web/pages/admin-shared.js`

**Requests:** calls `GET /api/users` (the names, for the admin pages: whoever sees them may see Users and roles).

**Tables:** none.

**Depends on:** FE-Kit, FE-Shell.

**Checks:** check_browser admin ("F0 pages:"); check_server foundation ("F0:").

**Check tags:** check_server: rightcost, foundation; check_browser: admin

### FE-Admin-ChangeRecord

**Purpose:** Settings and account > Change record (`#audit`, part F0, admins): every change an admin, a rates editor or the AI assistant made, newest first.

**Files:**
- `web/pages/admin-audit.js`

**Requests:** calls `GET /api/admin/audit`.

**Tables:** none.

**Depends on:** FE-Kit, FE-Shell (the account menu's entries: `web/access.js`), FE-Admin-Shared (`RP_ADM`), BE-Platform.

**Checks:** check_browser admin ("F0 pages:"), blocks (the labels), smoke (each page opened); check_server foundation ("F0:").

**Check tags:** check_server: rightcost, foundation; check_browser: admin

### FE-Admin-ErrorLog

**Purpose:** Settings and account > Error log (`#errors`, part F0, admins): server errors and failed background jobs, newest first.

**Files:**
- `web/pages/admin-errors.js`

**Requests:** calls `GET /api/admin/errors`.

**Tables:** none.

**Depends on:** FE-Kit, FE-Shell (the account menu's entries: `web/access.js`), FE-Admin-Shared (`RP_ADM`), BE-Platform.

**Checks:** check_browser admin ("F0 pages:"), blocks (the labels), smoke (each page opened); check_server foundation ("F0:").

**Check tags:** check_server: rightcost, foundation; check_browser: admin

### FE-Admin-Switches

**Purpose:** Settings and account > Feature switches (`#switches`, part F0, admins): a part switched on or off without a deploy.

**Files:**
- `web/pages/admin-switches.js`

**Requests:** calls `GET /api/admin/flags`, `POST /api/admin/flags`.

**Tables:** none.

**Depends on:** FE-Kit, FE-Shell (the account menu's entries: `web/access.js`), FE-Admin-Shared (`RP_ADM`), BE-Platform.

**Checks:** check_browser admin ("F0 pages:"), blocks (the labels), smoke (each page opened); check_server foundation ("F0:").

**Check tags:** check_server: rightcost, foundation; check_browser: admin

### FE-Admin-Health

**Purpose:** Settings and account > Database health (`#health`, part F0, admins): the database, its tables and rules, the brain, the errors.

**Files:**
- `web/pages/admin-health.js`

**Requests:** calls `GET /api/health/deep`.

**Tables:** none.

**Depends on:** FE-Kit, FE-Shell (the account menu's entries: `web/access.js`), FE-Admin-Shared (`RP_ADM`), BE-Platform.

**Checks:** check_browser admin ("F0 pages:"), blocks (the labels), smoke (each page opened); check_server foundation ("F0:").

**Check tags:** check_server: rightcost, foundation; check_browser: admin

### FE-Connections

**Purpose:** Claude connections (`#connections`, in the account menu under the user icon, for anyone let in with Users
and roles on): the Claude apps a person allowed into RightPrice (web, phone, desktop, Claude Code), when each was allowed
and last used, and Withdraw for each; an admin sees everyone's and may withdraw any. Each list on the one table (13 Dec
2026), whom each works as by name where Users and roles knows it.

**Files:**
- `web/pages/connections.js`
- `web/pages/connections.css`

**Requests:** calls `GET /api/connections`, `POST /api/connections/withdraw`, `GET /api/users` (an admin's list: the names).

**Tables:** none.

**Depends on:** FE-Kit, FE-Shell (the account menu's entry and `OPEN_PAGES`: `web/access.js`), BE-Connect.

**Checks:** check_browser connector ("Claude connections"), blocks (the label), smoke (the page opened); check_server
connector part ("Claude sign-in:").

**Check tags:** check_server: connector; check_browser: connector

### FE-Notifications

**Purpose:** the Notifications sheet (IA v3 part I, 9 Dec 2026), opened by the bell at the foot of the side panel (on a
phone, from the account sheet), for a role with page:prices: "Yarn prices at 7 AM" with Turn on (this device: the
browser's permission and a push subscription with the server's key, `replaces` when made again), Send a test (one of
three words; then "This device showed it." once the service worker says so; one per 10 seconds), Turn off, the message
as it would go now, which figures it carries (saved per person) and the person's devices, each with Turn off. An iPhone
in a Safari tab gets the Add to Home Screen steps instead of Turn on (only the home-screen app, iOS 16.4+, can get it).
Not a page: no address; `window.RP_NOTIFY = {open(anchor)}`, which the shell calls.

**Files:**
- `web/pages/notify.js`
- `web/pages/notify.css`

**Requests:** calls `GET /api/notifications/key`, `GET /api/notifications/yarn`, `POST /api/notifications/yarn/on`,
`POST /api/notifications/yarn/off`, `POST /api/notifications/yarn/picks`, `POST /api/notifications/yarn/test`,
`GET /api/notifications/yarn/test/{token}`, `GET /api/market` (Market today, 17 Dec 2026).

**Tables:** none.

**Depends on:** FE-Kit, FE-Shell (the bell, `openNotifications`, the phone's bottom sheet, the foot item's `need` in
`web/shell-base.js` and `web/access.js`; `web/sw.js` shows the push and answers "shown"), BE-Notifications.

**Checks:** check_browser notify ("Notifications:"), blocks (the label).

**Check tags:** check_browser: notify

### FE-Messages

**Purpose:** person-to-person messages (GP's plan of 18 Dec 2026). Not a page: no address; `window.RP_MESSAGES =
{mountInbox(el), compose(opts), lineBox(el, lineKey), unread()}`. The inbox list (avatar, name, "to you" / "to everyone" /
"on <code>", time, unread dot, @Name marked, a table's first 4 rows then "+ N more rows", Apply to Yarn prices with "N found
· M new" for Admin, Reply, Open line, Admin's Delete forever behind ⋮, "More"); New message (To chips and the people picker,
Everyone only when the server offers it, Ctrl+V of Excel cells as a table (at most 200 rows kept, over 15 columns refused, a
picture ignored), a phone's Paste table, N of 2,000 letters, Send); the fabric page's "Messages on this line" card (its @
list greys out who cannot see the line); the Apply to Yarn prices pop-up (a phone's bottom sheet): tick rows, pick the
month, Pick a yarn / Add as new, Save N prices. The bell's wiring (where the inbox shows) is FE-Notifications', later.

**Files:**
- `web/pages/messages.js`
- `web/pages/messages.css`

**Requests:** calls `GET /api/messages`, `GET /api/messages/line/{line_key}`, `GET /api/messages/people`,
`POST /api/messages`, `POST /api/messages/read`, `DELETE /api/messages/{id}`, `GET /api/messages/{id}/yarn`,
`POST /api/messages/{id}/yarn`, `GET /api/yarn-prices` (the yarns for Pick a yarn).

**Tables:** none.

**Depends on:** FE-Kit, FE-Shell (`phone`, `bottomSheet`, `shutSheet`, `menu`, `toast`), BE-Messages.

**Checks:** check_browser messages ("Messages (desktop|phone):", `checks/messages_browser.py`: the real
server, made-up people of each role), blocks (the label).

**Check tags:** check_browser: messages

### FE-Connect-Allow

**Purpose:** the "Allow Claude?" page Claude's sign-in opens (`/oauth/authorize`, behind the site's Microsoft sign-in, outside
the shell): who is signed in, which app and where it sends back, what that person's role may do, Allow and Deny; and the
plain-words page when Claude cannot be allowed. No script; filled by BE-Connect.

**Files:**
- `web/connect/consent.html`
- `web/connect/message.html`
- `web/connect/consent.css`

**Requests:** posts the form to `POST /oauth/consent`.

**Tables:** none.

**Depends on:** BE-Connect.

**Checks:** check_browser connector ("Claude sign-in page:"); check_server connector part ("Claude sign-in:").

**Check tags:** check_server: connector; check_browser: connector

### FE-BulkUpload

**Purpose:** New cost > Bulk upload (`?new=bulk`, a tab of the New cost popup; IA v3 part H, picture 06): the drop zone and
"Download the template"; the ticks Freight included, GST included (its % box when ticked) and Priced a kilo, all unticked;
Mill and Plant shown when Freight included is ticked or when the dropped file's rows name no mill (the file is read on
drop); a layout RightPrice does not know shows the column form (FE-RightCost-Shared's `calcColumnsForm`) and the check
starts once the columns are chosen; Check the file hands the file to the server, which costs each line in the background
(see Uploads); left open, the pop-up shows the count ("1 failed · 3 passed") and, once ready, "Import N rows" (only the rows
that passed; none: "No row passed the check") with "Nothing is kept until you import."; under the result line the failed rows
(line, fabric, why; the first 10, "and N more on Uploads") and "Download the failed rows" (10 Dec 2026). Each row keeps its own
Supplier (the server's rule). Right cost's Upload quotes opens this tab.

**Files:**
- `web/pages/bulk-upload.js`
- `web/pages/bulk-upload.css` (the tab's own look)

**Requests:** calls `POST /api/uploads/quotes/read`, `POST /api/uploads/quotes`, `GET /api/uploads/{batch}`, `GET /api/uploads/{batch}/failed-rows`, `POST /api/uploads/{batch}/import`; the template link is FE-RightCost-Shared's (`GET /api/calculator/template`).

**Tables:** none.

**Depends on:** FE-Kit, FE-Shell (the New cost popup, `RP.shell.listChanged`), FE-RightCost-Shared (`calcColumnsForm`, `calcTemplateLink`), FE-Uploads (`RP_UPLOADS.ring`: the Uploads icon's ring), BE-Uploads.

**Checks:** check_browser uploads (`checks/all_uploads_browser.py`: "Bulk upload:"), 2-calc (`checks/calculator_browser.py`: "Upload quotes:"), 1 ("New cost > Bulk upload opens"), smoke; check_server uploads part.

**Check tags:** check_server: uploads, per_person, access; check_browser: 1, 2-calc, uploads

### FE-Uploads

**Purpose:** the Uploads page (`#all-uploads`, the Uploads icon at the side panel's foot; IA v3 part H, picture 07): every
upload's batch on Right cost's table (RP.table): the status icon, Batch ID, Status, File Name, Object, Imported On,
Completed On (India time, 12-hour), Records Processed ("done | total", a thin bar while In Progress), Summary ("1 failed" in
red · "3 passed" in green); search by ID or name, sort, the filters Object and Status, Columns, tick boxes. A batch's side panel
("<Batch ID> · line by line", `#all-uploads/<batch>`): the count over a bar and one row a line (Line, Fabric, Should-cost
Rs/m, Status; after Import a failed line is "Not imported: why"); at Ready, "Import N rows", "Nothing is kept until you
import." and Discard; "Download the failed rows"; Expired and Discarded said there.
The Uploads icon's ring (`RP.shell.uploadsBusy`) while one of the person's uploads is working, asked about every 10 s
only then. Each person sees their own uploads, an admin everyone's (the server's rule).

**Files:**
- `web/pages/all-uploads.js`
- `web/pages/all-uploads.css` (the page's and the side panel's own look)

**Requests:** calls `GET /api/uploads`, `GET /api/uploads/working`, `GET /api/uploads/{batch}`, `GET /api/uploads/{batch}/failed-rows`, `POST /api/uploads/{batch}/import`, `POST /api/uploads/{batch}/discard`.

**Tables:** none.

**Depends on:** FE-Kit (`RP.table`, `RP.grid.server`), FE-Shell (the Uploads icon, `RP.shell.uploadsBusy`, `RP.shell.listChanged`), BE-Uploads.

**Checks:** check_browser uploads (`checks/all_uploads_browser.py`: "The Uploads page", "A batch's side panel", "A Buyer sees only"), 1 ("Uploads opens"), smoke; check_server uploads part.

**Check tags:** check_server: uploads, per_person, access; check_browser: 1, uploads

---

## Back end

### BE-Server

**Purpose:** the web requests layer: reads a request, checks who may make it, calls one rule and shapes the answer;
serves the front end; what every rule shares (the rate master in use, kept answers, small conversions).

**Files:**
- `server.py`
- `rules/__init__.py`
- `rules/common.py`
- `rules/table_tool.py` (part F3: the big lists' paging, sort, filters and downloads as shown, CSV or Excel with the formula guard; a part's Router: `GET /api/suppliers/download`, `GET /api/groups/download`, `GET /api/fab-library/download`; part F3-B: the small lists' downloads as shown, one per page, `POST /api/lists/rightcost/download`, `POST /api/lists/uploads/download`, `POST /api/lists/forecast/download`)

**Requests:** serves `GET /` (the shell), `GET /rightcost` and `GET /classic` (old addresses), `GET /api/store` (from DB-Store), `GET /api/costs/status` (whether the costings are being worked out: rules/brain.py busy, track 5), the static files of `web/` (gzip over 1 KB; a script or stylesheet at its content's stamp `?v=` kept a year, immutable), and every `/api/...` below on behalf of its block (the gate before each: BE-Access).

**Tables:** none.

**Depends on:** every BE block, DB-Store, BE-Rates (`masters`).

**Checks:** check_server suite ("An /api/ address opened as a page goes to the app", "Downloads opened as a page", "POST and /.auth are untouched", "GET {path}"), access part (every address has a permission), layer part.

**Check tags:** check_server: smoke, rightcost, tracker, foundation, f3, f3b, per_person, millcards, yarnlist, speed, delete_forever, smoke_gets, access, connector; check_browser: 2-classic, f3, f3b, fablib, suppliers, plines, ordergroups, localtable, fabgroups, speed

### BE-Engine

**Purpose:** the costing maths: what a woven fabric should cost ex-mill from its construction and the rates, and the
brief that goes with one costing (the range, the verdict, the opening figure).

**Files:**
- `engine.py`
- `blends.py` (fibres and blends, 3 Dec 2026: a composition read into a blend, each fibre priced by its yarn family, the fibre factors; called by `masters.resolve`)
- `counts.py` (the one count reader, GP 15 Dec 2026, D-8: a count as written read into yarn lines per side, with what was assumed and what is held; used by the PLM / purchase-order costing, the Calculator's mill sheets, the yarn list import, the Warp yarn mix and `blends.read_count`; GP's reverse check of fibre weight shares)
- `situations.py` (GP's path finder, R8, 15-16 Dec 2026: the one map of the 64 costing situations S1 to S64 in six stages, what changes each, which ones a costing follows with its reading, and each cost line's situations and rates; GP's 24 elements E1 to E24 over them, 16 Dec 2026; names only, no figure)
- `rules/costing.py`

**Requests:** serves `GET /api/meta`, `POST /api/cost`, `POST /api/cost-sheet`.

**Tables:** none.

**Depends on:** BE-Rates (`masters`, `rate_card`, `yarn_seed`), BE-Dashboard (`rules/dashboard.py`'s fabric-type statistics), BE-Settings (`choices`).

**Checks:** check_engine.py (all); check_server suite ("Lists for every drop-down", "Qlty-1 through the server", "Eight cost groups", "Rate card upcharge", "Brief:", "Count typed in lea"), package_b_checks ("the trust flag").

**Check tags:** check_server: smoke, saved, list, brief, package_b_before, blends, p2, rate_month, millcards, yarnlist, assistant; check_browser: 2-create

### BE-Rates

**Purpose:** the rate master and everything that changes a rate: the rate tables, yarn and cotton prices, bringing
prices in, dated yarn rates (a yarn's rate for a month), exchange rates, the mill rate card, mill cost sheets and their
drafts, the bulk costing template.

**Files:**
- `masters.py`
- `rate_card.py` (also run by hand to rebuild the rate card tables; its `apply`, `NO_QTY` and `QTY_SETTING` are used at run time)
- `cost_table.py` (GP's cost table, 14 Dec 2026: the rate card's tables, the weave types and the rules masters.resolve reads them by; its `apply` brings a rate master onto it once, `card_figures` a mill card)
- `yarn_seed.py` (the placeholder yarns, put into the rate master as it loads)
- `paths.py`
- `costsheet.py`
- `price_import.py`
- `rules/rates.py`
- `rules/dated.py`
- `rules/costsheets.py`
- `rules/fx.py`
- `rules/fx_daily.py` (USD and EUR fetched every working day from FBIL, ECB as a marked backup; the month's average; the two switches; GP 17 Dec 2026)
- `rules/market.py` (GP 17 Dec 2026, stage 3: one list of yarn, cotton and exchange-rate prices with their history and change, for the Dashboard, the bell's Market today and the 7 AM message)
- `rules/cotton_sites.py` (GP 17 Dec 2026, stage 3: the cotton sites read every day; CAI's Upcountry Spot Rates sheet read for Shankar-6 after 4 PM, Monday to Saturday; since 18 Dec 2026 also CCI's floor price sheet (a series per branch and variety, Rs per candy) and Cotlook's A Index (US cents/lb, its own series); every reading waits for a person's OK)
- `certs/letsencrypt_yr1_chain.pem` (18 Dec 2026: the public issuing certificates price_import.EXTRA_CA adds to the trusted roots for eaindustry.nic.in only, the WPI's site, which sends its certificate without them; each named with its fingerprint and dates)
- `rules/freight.py` (freight rates by lane, part F1: the lookup, the page, the template and its upload)
- `rules/blend_rates.py` (blend yarn prices, 3 Dec 2026: Market prices > Yarn prices, its template and upload, the stamp and large-change guards)
- `rules/blend_routes.py` (Market prices > Yarn prices' addresses, a part's Router, put on the app by one line of `server.py` (`foundation.parts.include`), each with its permission)
- `rules/yarn_prices.py` (Yarn prices by month, GP 14 Dec 2026, R1-R6: one yarn list (Yarn_Rates, with Similar names and Dye charge), a price per month (the dated rates); a month's Save (the current month also writes Yarn_Rates, one rate version), Migrate, its template and upload; Rs 1 = no price yet; a yarn a costing names that is not on the list added at Rs 1 (`masters.AUTO_YARN`, added after the request in one rate version); the first fill at start; its addresses on `rules/blend_routes.py`)
- `rules/yarn_list.py` (part K, 12 Dec 2026: GP's yarn list in its own format brought in: the yarns the master has not got added, with no price yet where the file has none, one rate version; `POST /api/yarn-list/upload` on `rules/blend_routes.py`)
- `rules/yarn_backfill.py` (GP 18 Dec 2026, B1-B6: past months of Yarn prices from the kept web indices (WPI, the Textile Commissioner's note when on): the latest month's price x index then / index at that month, a dry run and an Admin's one Save, Basis "⚠ From web", never over a price held; its addresses on `rules/blend_routes.py`)
- `rules/yarn_sheets.py` (stage 4, GP 17 Dec 2026, M1-M6: Yarn prices' In-house mill sheets (a sheet per mill beside Standard, never read by a costing; create, save, upload, Our mills' prices copied in at creation), the change % vs last month and 12 months of every sheet (Standard's through `rules/yarn_prices.py`), From the web (kept price sites' readings matched by Yarn or a Similar name) and Suggestions with Keep into a mill's sheet)
- `rules/yarn_sheet_routes.py` (stage 4: the mill sheets', From the web's, Suggestions' and Bring in prices > Web sites' addresses, a part's Router, each with its permission)
- `rules/rate_versions.py` (part P2: the rates' versions, who saved the one in use and when, and an admin's going back to one, audited; a part's Router)
- `rules/rate_month.py` (GP, 18 Dec 2026: rate card by month; Rates for older costings, By month: a costing on a date reads the rate card tables and mill card in force at the end of its month, said in its Remarks; masters.cost's hook)
- `rules/mill_cards.py` (IA v3 part F: a rate card per mill, the one rule every costing follows for the rates of a mill: its card's figures over Standard rates, else Standard; its versions, going back, removing; Mill cost sheets' drafts onto a card)
- `rules/mill_card_routes.py` (IA v3 part F: the mill cards' addresses and Standard's default freight, a part's Router, each with its permission; Dec 11 part D: a mill's sheet's one Save, the freight batch)

**Requests:** serves `GET /api/blend-yarns`, `POST /api/blend-yarns`, `GET /api/blend-yarns/template`, `POST /api/blend-yarns/upload`, `POST /api/yarn-list/upload` (part K: GP's yarn list, rules/yarn_list.py), `GET /api/yarn-prices`, `POST /api/yarn-prices/{month}`, `POST /api/yarn-prices/{month}/migrate`, `GET /api/yarn-prices/{month}/template`, `POST /api/yarn-prices/{month}/upload` (Yarn prices by month, rules/yarn_prices.py), `GET /api/yarn-backfill`, `POST /api/yarn-backfill` (past months from web indices, rules/yarn_backfill.py), `GET /api/freight-rates`, `POST /api/freight-rates`, `POST /api/freight-rates/location`, `GET /api/freight-rates/template`, `POST /api/freight-rates/upload`, `GET /api/template`, `POST /api/bulk`, `POST /api/bulk-download`, `PUT /api/table/{sheet}`, `POST /api/cotton`, `POST /api/intake/file`, `POST /api/intake/link`, `POST /api/intake/api`, `POST /api/intake/map`, `POST /api/intake/add`, `GET /api/dated-rates`, `POST /api/dated-rates`, `POST /api/dated-rates/remove`, `GET /api/dated-rates/market`, `POST /api/dated-rates/market`, `POST /api/intake/add-dated`, `GET /api/costsheet/template`, `GET /api/costsheet`, `POST /api/costsheet/upload`, `POST /api/costsheet/remove`, `POST /api/costsheet/apply`, `GET /api/fx-rates`, `POST /api/fx-rates`, `POST /api/fx-rates/import`, `GET /api/fx-daily`, `POST /api/fx-daily/settings`, `POST /api/fx-daily/fetch` (rules/fx_daily.py), `GET /api/rates/versions`, `POST /api/rates/restore`, `GET /api/mill-cards`, `POST /api/mill-cards`, `GET /api/mill-cards/{key}`, `POST /api/mill-cards/{key}/chip/{chip}`, `POST /api/mill-cards/{key}/remove`, `GET /api/mill-cards/{key}/versions`, `POST /api/mill-cards/{key}/restore`, `POST /api/freight-rates/default`, `PUT /api/tables`, `POST /api/mill-cards/{key}/save`, `POST /api/freight-rates/batch`, `GET /api/market` (rules/market.py), `GET /api/cotton-sites`, `POST /api/cotton-sites/switch`, `POST /api/cotton-sites/read`, `POST /api/cotton-sites/decide` (rules/cotton_sites.py), `GET /api/yarn-sheets`, `POST /api/yarn-sheets`, `GET /api/yarn-sheets/{sheet_id}`, `POST /api/yarn-sheets/{sheet_id}/{month}`, `POST /api/yarn-sheets/{sheet_id}/{month}/upload`, `GET /api/yarn-upload-targets`, `GET /api/yarn-web`, `GET /api/yarn-suggestions`, `POST /api/yarn-suggestions/keep`, `GET /api/yarn-web/sites`, `POST /api/yarn-web/sites`, `POST /api/yarn-web/sites/switch`, `POST /api/yarn-web/keep`, `POST /api/yarn-web/skip` (stage 4, rules/yarn_sheet_routes.py).

**Tables:** DB-Rates' (rate_version, cost_sheet_row, yarn_rate_dated, fx_rate, fx_daily, fx_fetch, fx_daily_setting, mill_card_version, freight_default, cotton_site, cotton_reading, yarn_mill_sheet, yarn_mill_price, yarn_web_site, yarn_web_run).

**Depends on:** BE-Engine, DB-Store, DB-Rates, BE-Purchases (dated rates move the purchase orders of their month), TOOLS (`tools/build_masters.py`'s `build`, only when no rate master exists yet: `masters._build_starting_master`).

**Checks:** check_server suite ("Yarn rate edit saved and used", "Dated copy kept", "Rate restored", "Cotton price added", "Template round trip", "Cost sheet", "Bring in prices:", "Yarn prices by month:"), dated_checks, period_checks, every_line_checks ("{k} exchange rates"); check_browser 2 (the Prices paths).

**Check tags:** check_server: smoke, rates, costsheets, intake, dated, period, every_line_extra, blends, foundation, p2, fx_daily, market_today, rate_month, millcards, sheets, yarnlist, yarnsheets, yarnbackfill, messages, assistant, layer; check_browser: 2-prices, p2, rates, millcards

### BE-RightCost

**Purpose:** Right cost: every costing in one list with its verdict and whether the tool is sure of it (the trust flag): the
purchases as the brain costs them (part F1; Right cost's own page shows the fabric list until part F2), the fabric list (quotes from Create cost and Right cost's Upload quotes: the Calculator, BE-Calculator); quote alerts; the negotiation
tracker; each fabric's status and remarks.

**Files:**
- `rules/rightcost.py`
- `rules/fabric_list.py`
- `rules/alerts.py`
- `rules/tracker.py`
- `rules/items.py`
- `mill_sheet.py`
- `rules/check_inputs.py` (Check the inputs, GP 16 Dec 2026 Stage 2: the lines more than 10% off should-cost to check first, each line's panel facts, Close with a reason; a part's Router)
- `rules/line_share.py` (GP, 17 Dec 2026: an Admin shares chosen Right cost lines with people, to look at only; a part's Router)
- `rules/fabric_detail.py` (part P2: a fabric's cost lines, every mill's quote side by side, the list's cost-group columns, List view's quote template values (IA v3), Download Excel's Cost lines and Rate card sheets, the spec GSM check; a part's Router, put on the app by one line of `server.py`)

**Requests:** serves `GET /api/costs`, `POST /api/costs/download`, `POST /api/save`, `POST /api/list/add`, `POST /api/list/upload`, `POST /api/list`, `POST /api/list/remove`, `POST /api/list/download`, `DELETE /api/saved/{saved_id}`, `GET /api/alerts`, `POST /api/alerts/seen`, `GET /api/negotiations`, `POST /api/negotiations/event`, `POST /api/negotiations/remove`, `GET /api/negotiations/summary`, `GET /api/item-status`, `GET /api/item-status/log`, `POST /api/item-status`, `GET /api/costs/lines`, `GET /api/costs/quotes`, `GET /api/costs/brief`, `GET /api/costs/groups`, `GET /api/costs/template` (IA v3: List view's quote template values, read only), `GET /api/check-inputs`, `GET /api/check-inputs/line`, `POST /api/check-inputs/close` (Check the inputs, 16 Dec 2026), `POST /api/lines/share`, `POST /api/lines/unshare`, `GET /api/lines/shares` (do:share_lines, Admin's alone; 17 Dec 2026).

**Tables:** DB-RightCost's (quote, negotiation, negotiation_step, alert_seen, item_status, item_status_change).

**Depends on:** BE-Engine, BE-Rates, BE-Dashboard (fabric-type statistics), BE-Suppliers (`mills`), BE-Pack, BE-Purchases and BE-FabGroups (purchase-order rows), BE-Settings (the trust flag's thresholds), DB-Store, DB-RightCost.

**Checks:** check_server suite ("Right cost:", "Mill sheet", "Mixed warp", "Yarn move", "Tracker:", "Quote alerts:", "Saved costing"), package_b_checks (the trust flag, print costing), "[kind] Stage 2, Right cost"; check_browser 1, 1b, 1c, 2.

**Check tags:** check_server: saved, list, brief, rightcost, tracker, supplier, alerts, mcp, alerts_end, tracker_end, package_b_before, stage2, package_b_after, brain, calculator, blends, meeting, p2, p1, f3, per_person, millcards, yarnlist, same_line, check_inputs, share, assistant; check_browser: 2-create, 2-calc, 2-prices, 2-packageb, p2, p1, f3, check-inputs, share, g-rc

### BE-Calculator

**Purpose:** Right cost as the Calculator (part F2): a quote sheet checked and kept (the RightPrice template, a mill's
price sheet, or any layout through a column mapping remembered per mill), its rows costed by the brain (no second
costing path), their quotes put on GP's terms (delivered, freight included, GST excluded) with the lane's freight, each
row's Items group (the brain's Fab grouping; a construction no purchase has: an Items group of its own, N0001 ...), the
tiles, Negotiate first, the mills, what-if, the fixed Excel files, and Clear (an admin's). A mill's own price sheet: its
sums checked, its rate card worked back and kept per mill, later sheets set against it, its ex-mill prices given the lane's
freight, its C2FO price kept apart; a count no one can read: "construction unclear", no should-cost. The price basis (Ex-mill
+ freight, or C2FO + freight), the C2FO % and the feature switch are an admin's settings. Its routes are in their own module
(`rules/calculator_routes.py`, put on the app by one line of server.py), its assistant tools too (`mcp_calculator.py`).
Stage two (iFactory v2, GP 3 Dec 2026): What-if as iFactory's steps 1-5 (`rules/whatif.py`, the arithmetic in
`rules/yarn_claim.py`): the switch "Overhead and margin stay the same in rupees" (on by default; the one yarn-move rule, also
`rules/costing.py` yarn_sensitivity's), a move by % or + Rs a kilo, the mill's flat % claim and its red line, the table with
Yarn kg/m and the justified rise (CSV and Excel), and the index-linked clause on a reference index (published with readings
typed in, or RightPrice's own dated yarn rates; only the part beyond the band by default, the whole move a setting); a
fabric's mill break-up; Mills' conversion by construction; a quote's own terms (Rs/kg, GST, freight) and the import check
before saving (what the file holds, each row new, update, repeat or error, with its should-cost).

**Files:**
- `rules/calculator.py`
- `rules/calculator_routes.py`
- `rules/whatif.py`
- `rules/yarn_claim.py`
- `rules/quote_totals.py` (part P1: Right cost's totals of quotes, one definition each, older quotes in none: the tiles, Mills, Home, the desk and the meeting sheet count from it)
- `mcp_calculator.py`

**Requests:** serves `GET /api/calculator`, `GET /api/calculator/template`, `GET /api/calculator/uploads/{upload_id}/file`, `POST /api/calculator/check`, `POST /api/calculator/upload`, `POST /api/calculator/clear`, `POST /api/calculator/download`, `POST /api/calculator/whatif`, `GET /api/calculator/settings`, `POST /api/calculator/settings`, `GET /api/calculator/indexes`, `POST /api/calculator/indexes`, `POST /api/calculator/indexes/reading`, `GET /api/calculator/breakup`, `POST /api/calculator/breakup`, `GET /api/calculator/conversion`.

**Tables:** DB-Calculator's (calc_upload, calc_row, calc_mapping, mill_rate_card, calc_new_group, yarn_index, yarn_index_reading, mill_breakup); the fabric list's rows (DB-RightCost's quote); the app's settings table (app_setting: the price basis, the C2FO %, the feature switch, the index clause's band rule); the dated yarn rates (yarn_rate_dated, read for RightPrice's own index).

**Depends on:** BE-Purchases (`rules/brain.py`: `quote_costings`), BE-FabGroups, BE-Rates (freight), BE-Settings (the freight line), BE-RightCost, BE-Engine, DB-Calculator.

**Checks:** check_server calculator_checks ("Part F2, the Calculator:", "Part F2, the mill price sheet:"; `checks/calculator_checks.py`; stage two "Part F2 stage two" in `checks/calculator_v2_checks.py`: iFactory's verify.js ported); check_browser 2-calc.

**Check tags:** check_server: list, calculator, quote_history, p1, per_person, millcards, assistant; check_browser: 2-calc, p1, f3b, g-rc

### BE-NegoDesk

**Purpose:** the Negotiation desk (one row per Items group and mill, kept for good: step, status, remarks, every change
with who and when; drafts in GP's voice that never carry a not-reliable should-cost; Agreed by an admin only) and Plan
purchases (one row per fabric code and mill, with its history).

**Files:**
- `rules/desk.py`
- `rules/walkaway.py` (part F2.5: the counter ladder, opening, aim and walk-away, of each fabric)
- `rules/meeting.py` (part F2.5: the meeting sheet per mill, its download, and the agreed prices typed back)
- `rules/quote_history.py` (part F2.5: every quote kept, and which to re-quote and why)
- `rules/club.py` (part F2.5: fabrics of one Items group and mill to order together for a better band)
- `rules/negotiate_routes.py` (part F2.5: their addresses and assistant tools; plugs in through `foundation/parts.py`)

**Requests:** serves `GET /api/desk`, `GET /api/desk/log`, `POST /api/desk/change`, `POST /api/desk/draft`, `POST /api/desk/agree`, `GET /api/plan`, `GET /api/plan/download`, `GET /api/walkaway`, `GET /api/meeting/mills`, `GET /api/meeting`, `GET /api/meeting/download`, `POST /api/meeting/agreed`, `GET /api/quotes/history`, `GET /api/quotes/requote`, `GET /api/club`.

**Tables:** DB-Calculator's (nego_desk, nego_desk_change, plan_purchase, plan_purchase_change, quote_history); DB-RightCost's negotiation and negotiation_step (an agreed price typed back on a meeting sheet).

**Depends on:** BE-Calculator, BE-RightCost (the tracker moved in once), DB-Calculator.

**Checks:** check_server calculator_checks ("the Negotiation desk", "Agreed", "drafts"), negotiate_checks (parts walkaway, meeting, quote_history, club); check_browser 2-calc, f25.

**Check tags:** check_server: calculator, walkaway, meeting, quote_history, club, p1, per_person, millcards, share, assistant; check_browser: 2-calc, f25, p1, f3b

### BE-Pack

**Purpose:** the negotiation pack's figures and questions.

**Files:**
- `rules/pack.py`

**Requests:** serves `POST /api/pack`.

**Tables:** none.

**Depends on:** BE-RightCost (`fabric_list`, `mill_sheet`), BE-Server (`common`).

**Checks:** check_server suite ("Pack:"); check_browser 2 ("Negotiation pack:").

**Check tags:** check_server: list, package_d, per_person, millcards, assistant; check_browser: 2-calc

### BE-Dashboard

**Purpose:** the Dashboard's figures and insights, the rate tables shown read-only, cotton prices, and the fabric-type
statistics (the range against should-cost) the verdicts rest on, worked out from every purchase costed (part F1).

**Files:**
- `rules/dashboard.py`
- `rules/home_money.py` (Home's money row and Negotiate first, part Home money: plugs in through `foundation/parts.py`)

**Requests:** serves `GET /api/dashboard`, `GET /api/insights`, `GET /api/home/money`, `GET /api/table/{sheet}`, `GET /api/cotton`.

**Tables:** none.

**Depends on:** BE-Engine, BE-Rates, BE-Suppliers (`mills`), BE-Purchases, BE-FabGroups.

**Checks:** check_server suite ("Dashboard insights from own data", "Tracker: the dashboard total", "Unknown table refused", "Read-only table refused"); check_browser 1 ("Dashboard opens").

**Check tags:** check_server: smoke, saved, list, rates, stage2, period, brain, blends, home_money, p1, per_person, millcards, assistant; check_browser: home_money

### BE-Suppliers

**Purpose:** mills: one mill however it is written, the Suppliers list, a supplier's page for the meeting, and the
e-mail and WhatsApp drafts to a mill.

**Files:**
- `rules/supplier.py`
- `rules/mills.py`
- `rules/drafts.py`
- `draft.py`

**Requests:** serves `GET /api/suppliers`, `GET /api/supplier`, `POST /api/draft` (the list's paging and its download, `GET /api/suppliers/download`: BE-Server's `rules/table_tool.py`, part F3).

**Tables:** none (mill and mill_alias are DB-Purchases').

**Depends on:** BE-RightCost, BE-Engine, BE-Pack, BE-Purchases.

**Checks:** check_server suite ("Supplier page:", "Suppliers:", "Mill names:", "Draft:"), package_b_checks ("the supplier page: the money above the range counts only verdicts the tool is sure of"); check_browser 2 ("The supplier page").

**Check tags:** check_server: tracker, supplier, drafts, package_b_before, stage2, package_d, brain, blends, home_money, p2, p1, f3, per_person, millcards, assistant; check_browser: 2-supplier, 2-packageb, f3, suppliers

### BE-Purchases

**Purpose:** the purchase history and the brain (part F1, GP 1 Dec 2026): purchase-order files read in the background (only
the series 331/M33 bulk, 321/M70 sample, 930 return to supplier kept), every order line, every mill, each fabric code with
its PLM specification and the costing choices worked out from it (`pilot.py`: route, printing, order size), every purchase
costed once in the background and kept (`rules/brain.py`), Purchase lines, order types, the deletion of the series not kept
(an admin's, after a dry run and an Excel backup), the purchase codes the Fab library lacks.

**Files:**
- `rules/purchases.py`
- `rules/purchase_lines.py`
- `rules/order_groups.py` (Order > Order group, Dec 11 J12: one row per purchase order, on purchase_lines' filters)
- `rules/brain.py` (every purchase costed: the background job, its runs, what the pages read)
- `pilot.py` (its command-line run retired with its files in part F1; `fabric_inputs`, `print_costing`, `PRINT_RULE`, `plm_numbers`, `order_size` are used at run time)

**Requests:** serves `GET /api/purchases/status`, `GET /api/purchases/uploads`, `POST /api/purchases/upload`, `GET /api/purchases/costing`, `GET /api/purchases/purge`, `POST /api/purchases/purge`, `GET /api/purchases/purge/backup/{backup_id}`, `GET /api/purchases/plm-missing`, `POST /api/purchases/read-again`, `GET /api/purchases/uploads/{upload_id}`, `POST /api/purchases/disagreements`, `POST /api/purchases/price-check`, `GET /api/purchases/skipped/{upload_id}`, `GET /api/purchases/history`, `GET /api/purchases/lines`, `GET /api/purchases/lines/download`, `GET /api/purchases/order-types`, `POST /api/purchases/order-types`, `GET /api/purchases/orders`, `GET /api/purchases/orders/download`.

**Tables:** DB-Purchases' (mill, mill_alias, fabric, upload, purchase_line, line_disagreement, order_type, purge_backup); DB-RightCost's po_cost, po_costing, po_costing_run (the brain's).

**Depends on:** BE-FabGroups, BE-FabLibrary (PLM specifications), BE-Rates (fx, masters, yarn_seed), BE-RightCost, BE-Suppliers (`mills`), DB-Purchases, DB-Store.

**Checks:** check_server stage2_checks, every_line_checks, every_line_extra_checks, upgrade_checks, package_b_checks (print costing on the purchase orders); check_browser 2 ("Purchase files:", "Stage 2:").

**Check tags:** check_server: package_b_before, dated, stage2, period, library, every_line, every_line_extra, upgrade, package_b_after, brain, calculator, blends, foundation, f3, ordergroups, millcards, assistant; check_browser: setup, 2-prices, 2-groups, 2-files, f3, plines, ordergroups

### BE-FabGroups

**Purpose:** Fab groups: the same construction in any colour across mills, their price range over a period, merges,
and "Paid for similar cloth".

**Files:**
- `rules/fab_groups.py`
- `grouping.py` (blend and weave groups; also used by TOOLS' `tools/refresh_groups.py`)

**Requests:** serves `GET /api/groups`, `GET /api/groups/similar`, `GET /api/groups/{code}`, `POST /api/groups/merge`, `POST /api/groups/unmerge` (the list's paging and its download, `GET /api/groups/download`: BE-Server's `rules/table_tool.py`, part F3).

**Tables:** DB-Purchases' fab_group, fabric_regroup, fab_group_change.

**Depends on:** BE-Purchases, BE-Engine, BE-Rates (dated, fx), DB-Purchases.

**Checks:** check_server stage2_checks ("{k} the group page", "{k} priced well above the group"), period_checks; check_browser 2 ("Stage 2: the list of Fab groups", "The usual range over time:").

**Check tags:** check_server: stage2, period, every_line, package_d, package_b_after, brain, calculator, blends, home_money, f3, millcards, assistant; check_browser: 2-packageb, 2-groups, f3, fabgroups

### BE-FabLibrary

**Purpose:** the Fab library: the PLM fabric code list uploaded and read in the background, every code with its
construction.

**Files:**
- `rules/fab_library.py`

**Requests:** serves `GET /api/fab-library`, `GET /api/fab-library/search`, `GET /api/fab-library/code/{code}`, `GET /api/fab-library/uploads/{upload_id}`, `POST /api/fab-library/upload` (the codes' download, `GET /api/fab-library/download`: BE-Server's `rules/table_tool.py`, part F3).

**Tables:** DB-Library's.

**Depends on:** BE-FabGroups, BE-Purchases, DB-Library, DB-Purchases.

**Checks:** check_server library_checks; check_browser 2 ("The Fab library:").

**Check tags:** check_server: library, brain, f3, assistant; check_browser: setup, 2-library, f3, fablib

### BE-Forecast

**Purpose:** the yarn forecast (public price sources read and reviewed, models trained in the background, twelve months
ahead) and the Budget view.

**Files:**
- `rules/forecast.py`
- `rules/yarn_data.py`
- `forecast.py`
- `forecast_job.py`
- `yarn_sources.py`
- `rules/yarn_web.py` (stage 4, GP 17 Dec 2026, W1-W5: Bring in prices > Web sites: the built-in yarn readers and the web addresses added, each on/off, the readings waiting for an OK (Keep / Skip through `rules/yarn_data.py`), and each reader that is on read once a week on the server's own timer into review)

**Requests:** serves `GET /api/forecast`, `GET /api/forecast/status`, `GET /api/forecast/series`, `POST /api/forecast/train`, `GET /api/forecast/report`, `GET /api/forecast/report/download`, `GET /api/budget/choices`, `POST /api/budget`, `GET /api/yarn-data`, `GET /api/yarn-data/settings`, `POST /api/yarn-data/settings`, `POST /api/yarn-data/fetch`, `GET /api/yarn-data/fetch/{fetch_id}`, `POST /api/yarn-data/keep`, `POST /api/yarn-data/discard`, `GET /api/yarn-data/prices`, `POST /api/yarn-data/prices`, `POST /api/yarn-data/prices/remove`.

**Tables:** DB-Forecast's.

**Depends on:** BE-Rates (price_import, costsheet, masters), BE-RightCost, DB-Forecast, DB-Rates.

**Checks:** check_server forecast_checks ("Yarn forecast:"), package_b_checks (before any training); check_browser 2 ("Yarn forecast:", "Budget:").

**Check tags:** check_server: package_b_before, forecast, per_person, millcards, yarnsheets, assistant, layer; check_browser: 2-forecast, f3b

### BE-Access

**Purpose:** who may use RightPrice and what each role may do; the one gate every request passes.

**Files:**
- `rules/access.py`
- `rules/delete_forever.py` (GP, 15-16 Dec 2026: Admin may delete anything forever, every kind behind one address; put on the app with one line in `server.py`)

**Requests:** serves `GET /api/me`, `GET /api/users`, `POST /api/users/add`, `POST /api/users/change`, `POST /api/users/permissions`, `POST /api/delete-forever` (do:delete_forever, Admin's alone); decides every address's permission (`ROUTES`), checked in `server.py`'s AccessGate.

**Tables:** DB-Users'.

**Depends on:** DB-Users, DB-Store, BE-Assistant (the tools' permissions).

**Checks:** check_server delete_forever part (`checks/delete_forever_checks.py`), access part (access_checks, `front_end_calls`, `checks/pool_checks.py` people: "read from the database once per person for 30 s"); check_browser 3.

**Check tags:** check_server: calculator, p2, f3, f3b, notifications, fx_daily, market_today, per_person, speed, delete_forever, share, access, assistant, connector; check_browser: 3, rates, market

### BE-Settings

**Purpose:** the app's own settings that are not rates: the trust flag's thresholds, Create cost's limits and the weave
merges.

**Files:**
- `rules/app_settings.py`
- `rules/choices.py`

**Requests:** serves `GET /api/app-settings`, `POST /api/app-settings`, `GET /api/cost-checks`, `POST /api/cost-checks/weave`, `POST /api/cost-checks/limits`, `POST /api/cost-checks/undo`.

**Tables:** DB-Settings'.

**Depends on:** BE-Rates (`masters`), DB-Settings, DB-Store.

**Checks:** check_server package_d_checks, package_b_checks ("the thresholds are settings"); check_browser package_d.

**Check tags:** check_server: package_b_before, package_d, package_b_after, brain, foundation, assistant; check_browser: 2-packageb, package_d

### BE-Assistant

**Purpose:** RightPrice for an AI assistant (Claude Desktop and others): the MCP tools, on the web app at `/mcp` or on a
laptop.

**Files:**
- `mcp_server.py`
- `mcp_blends.py` (the blend yarn price tools, 3 Dec 2026: registered from `mcp_server.py` with one line (`foundation.parts.tools`))

**Requests:** serves `/mcp` and `/mcp/health` (mounted by `server.py`, behind its token); calls the rules directly, not `/api`.

**Tables:** none.

**Depends on:** BE-RightCost, BE-Engine, BE-Rates, BE-Suppliers, BE-Pack, BE-Dashboard, BE-Purchases, BE-FabGroups, BE-FabLibrary, BE-Forecast, BE-Settings, BE-Access, DB-Store.

**Checks:** check_server assistant part (assistant_checks, "MCP:").

**Check tags:** check_server: mcp, package_d, blends, foundation, home_money, walkaway, meeting, quote_history, club, p1, per_person, millcards, access, assistant, connector

### BE-Platform

**Purpose:** part F0, the foundation (3 Dec 2026): the layers round every request (request id and a JSON log line,
security headers, size and rate limits), the change record (one audit log), feature switches, the error log, the
database's own rules checked in the background, the deep health check, optional Application Insights, and the AI
assistant's tools for them. Kept apart from the business rules; `server.py` calls `foundation.install(app)` once.

**Files:**
- `foundation/` (`__init__.py`, `web.py`, `audit.py`, `flags.py`, `errors.py`, `integrity.py`, `health.py`, `telemetry.py`, `context.py`, `mcp_tools.py`, `parts.py`: how a later part plugs in with one line in server.py, mcp_server.py and each check file, docs/adr/0017; `clock.py` (10 Dec 2026): the app's one clock, India's today, the time kept in UTC, every time shown in India time in one style, a made-up clock for the checks)

**Requests:** serves `GET /api/admin/audit`, `GET /api/admin/errors`, `GET /api/admin/flags`, `POST /api/admin/flags`, `GET /api/flags`, `GET /api/health/deep`; the MCP tools `recent_errors`, `change_record`, `deep_health`, `feature_switches`, `set_feature_switch` (registered by `mcp_server.py`). Its addresses' permissions are added to rules/access.py ROUTES by `foundation.web.install`.

**Tables:** DB-Platform's; writes audit_log rows for DB-Settings (settings), DB-Rates (freight), DB-Purchases (order types, the deletion), DB-Users.

**Depends on:** DB-Platform, DB-Store, BE-Access (who is asking), BE-Assistant (`tool`), BE-Purchases (the brain's status).

**Checks:** check_server foundation part ("F0:", "One clock:"), checks/foundation_checks.py, checks/clock_checks.py; check_browser admin.

**Check tags:** check_server: foundation, connector, layer; check_browser: admin

### BE-Connect

**Purpose:** Claude's own sign-in to RightPrice (8 Dec 2026; MailHub's design, ported): an OAuth 2.1 sign-in for `/mcp`,
so a person adds RightPrice as a connector in Claude, allows it on the "Allow Claude?" page, and Claude then works as that
person with that person's role. Client documents only (CIMD: claude.ai, claude.com), PKCE S256, RFC 8707 resource, RFC 9207
iss, hashed tokens (an hour; refresh tokens used once, 30 days sliding, at most 180 days), RFC 7009 revoke; Claude
connections' list and withdraw. Everything answers 404 while the app setting RIGHTPRICE_MCP_TOKEN is not set (the one
switch for all of Claude's access).

**Files:**
- `rules/connector.py` (the rules)
- `rules/connector_routes.py` (the addresses, put on the app with one line in `server.py`)

**Requests:** serves `GET /.well-known/oauth-protected-resource`, `GET /.well-known/oauth-protected-resource/mcp`,
`GET /.well-known/oauth-authorization-server`, `POST /oauth/token`, `POST /oauth/revoke` (public: App Service sign-in's
excluded paths, docs/AZURE_DEPLOY.md), `GET /oauth/authorize`, `POST /oauth/consent`, `GET /api/connections`,
`POST /api/connections/withdraw` (anyone let in); `/mcp` reads an access token through `caller_for` (`server.py` McpGate).

**Tables:** DB-Connect's; writes audit_log rows (entity claude_connection) for DB-Platform.

**Depends on:** DB-Connect, DB-Store, BE-Access (who is asking, `person_caller`), BE-Assistant (`mcp_server.token()`, the
switch), BE-Platform (the change record, the rate limit).

**Checks:** check_server connector part (checks/connector_checks.py, "Claude sign-in:"); check_browser connector.

**Check tags:** check_server: connector; check_browser: connector

### BE-Notifications

**Purpose:** notifications by Web Push inside the app, first the yarn prices at 7 AM (IA v3 part I, 9 Dec 2026): RFC 8291
message encryption and RFC 8292 VAPID with the `cryptography` package (no paid service, no push library); the server's
VAPID key made on first use, its private half sealed with a key in the data folder (RIGHTPRICE_DATA); a timer inside the
app every 5 minutes that sends each device's morning message from 7:00 to 10:00 India time, once (a claim per device and
day); each person's devices, picks and Send a test. Reads prices only.

**Files:**
- `rules/webpush.py` (RFC 8291 encryption, RFC 8292 VAPID, the sealed key, the request to a push service)
- `rules/notify.py` (the rules: keys, figures, the message, the morning run and its timer, Turn on/off, picks, Send a test; since 17 Dec 2026 the figures are rules/market.py's, the Dashboard's, and the timer also reads the cotton sites, rules/cotton_sites.py)
- `rules/notify_routes.py` (the addresses, put on the app with one line in `server.py`; NOT_MIRRORED entries)

**Requests:** serves `GET /api/notifications/key`, `GET /api/notifications/yarn`, `POST /api/notifications/yarn/on`,
`POST /api/notifications/yarn/off`, `POST /api/notifications/yarn/picks`, `POST /api/notifications/yarn/test`,
`GET /api/notifications/yarn/test/{token}`, `POST /api/notifications/yarn/test/shown` (all page:prices); the timer starts
in `server.py`'s lifespan (the morning message off with RIGHTPRICE_NOTIFY_TIMER=off; the exchange rates' daily fetch,
`rules/fx_daily.tick`, on the same timer, off with RIGHTPRICE_FX_TIMER=off).

**Tables:** DB-Notifications'; reads DB-Rates' (the rate master's Yarn_Rates and Cotton_Prices, fx_rate) only.

**Depends on:** DB-Notifications, DB-Store, BE-Rates (the rate master, `rules/fx.py`), BE-Access (who may, a person switched
off), BE-Platform (the error log), FE-Shell's `web/sw.js` (the push and notificationclick handlers, the "shown" answer).

**Checks:** check_server suite, part notifications (checks/notify_checks.py, "Yarn alert:").

**Check tags:** check_server: notifications, fx_daily, market_today; check_browser: notify

### BE-Uploads

**Purpose:** the Uploads page's log and Bulk upload's background check (IA v3 part H, 9 Dec 2026). Every file brought in,
from every place that takes one, on the screens and through the Claude connector, gets one row (a batch, U-0001 on):
Right cost quotes, Fabric list, Cost template, Purchase file, Fab library, Mill cost sheet, Yarn prices (Bring in prices'
Add, dated rates too), Blend yarn template, Freight charges, Exchange rates. Each upload point's rules function is marked
`@upload_log.logs(...)` (its row Completed with its counts, or Validation Failed with why); a purchase file's and a Fab
library list's row follows their own job. A quote file from Bulk upload is held on the server and costed line by line in
the background with today's check and costing (`rules/calculator.py` `_check_rows`, `rules/brain.py` `quote_costings`),
going on after a restart; Import is today's upload of the same file (SHA-256 checked) keeping only the lines that passed
(costed; 10 Dec 2026: a failed line is never written to the fabric list, and the assistant's calculator_upload follows the
same rule), the failed lines kept as an Excel in the file's layout with a Reason column to download; Discard lets it go, 30
days unused and it is Expired. Each person sees their own uploads, an admin everyone's. Nothing here changes a figure or a rate.

**Files:**
- `rules/uploads.py` (the log: the row each upload makes, who sees what, the list, one batch line by line, India time)
- `rules/quote_job.py` (Bulk upload's quote file: read on drop, the background job, Import, Discard, Expired)
- `rules/uploads_routes.py` (the addresses, put on the app with one line in `server.py`; the AI assistant's read-only tools, one line in `mcp_server.py`)

**Requests:** serves `GET /api/uploads`, `GET /api/uploads/working`, `GET /api/uploads/{batch}`, `GET /api/uploads/{batch}/failed-rows` (anyone let in: each sees
their own rows, an admin all), `POST /api/uploads/quotes/read`, `POST /api/uploads/quotes`, `POST /api/uploads/{batch}/import`,
`POST /api/uploads/{batch}/discard` (do:upload). The upload points it logs keep their own addresses and blocks.

**Tables:** DB-Uploads'; through Import, DB-Calculator's and DB-RightCost's (calculator.accept, as Right cost's upload); reads
DB-Purchases' upload and DB-Library's fab_library_upload (their jobs' status and counts).

**Depends on:** BE-Calculator (read_book, `_check_rows`, `mill_rule`, accept), BE-Purchases (`brain.quote_costings`; the
purchase file's job), BE-FabLibrary (its job), BE-Access (who is asking, the assistant's caller), BE-Server (`table_tool`'s
search, sort and paging), DB-Uploads, DB-Store.

**Checks:** check_server uploads part (`checks/uploads_checks.py`, "IA v3 part H, Uploads:"), and its assistant part
(uploads_log, upload_batch).

**Check tags:** check_server: uploads, per_person, yarnlist, assistant; check_browser: uploads

### BE-Messages

**Purpose:** messages between the people on Users and roles (GP, 18 Dec 2026): to people named, to everyone (an Admin's
alone), or on a Right cost line (only people who can already see the line may be named; the line's messages are read by
everyone who sees it); words up to 2,000 letters and one table up to 200 rows x 15 columns; read marks and the unread count;
replies; a Web Push to each recipient's devices (rules/notify.py's devices and sending, never its 7 AM claims); a table of
yarn prices applied to Yarn prices by an Admin, through the Yarn prices page's own rule (`yarn_prices.save_rows`, the
upload's), in one save; an Admin's Delete forever. The rules are M1-M10 in `rules/messages.py`.

**Files:**
- `db/220_messages.sql` (message, message_to, message_applied)
- `data_messages.py` (their SQL)
- `rules/messages.py` (the rules: who may send and see, the limits, a line's people, the push, yarn tables, Apply, delete)
- `rules/messages_routes.py` (the addresses, put on the app with one line in `server.py`; NOT_MIRRORED entries, one line in `mcp_server.py`)

**Requests:** serves `GET /api/messages`, `GET /api/messages/line/{line_key}`, `GET /api/messages/people`,
`POST /api/messages`, `POST /api/messages/read` (anyone let in: each person's own), `DELETE /api/messages/{message_id}`
(do:delete_forever), `GET /api/messages/{message_id}/yarn`, `POST /api/messages/{message_id}/yarn` (do:edit_rates).

**Tables:** its own (message, message_to, message_applied); through Apply, DB-Rates' (a rate version, the month's dated yarn rates, the change
record); through the push, DB-Notifications' notify_device (a device a push service no longer knows is removed).

**Depends on:** BE-Access (who is asking, `person_by_email`), BE-RightCost (`rightcost.costs`, `_viewer`, `Viewer.sees_line`:
who sees a line; `people_names`), BE-Rates (`yarn_prices.save_rows`, `read_name`, `masters.find_yarn`), BE-Notifications
(`notify.server_key`, `notify._send`), DB-Users, DB-Store.

**Checks:** check_server messages part (`checks/messages_checks.py`, "Messages:"); check_browser messages (the screens on this
server, `checks/messages_browser.py`).

**Check tags:** check_server: messages; check_browser: messages

---

## Database

The SQL of the DB-RightCost, DB-Settings and DB-Store tables (and the parts of DB-Rates not in `data_dated.py`) is in
`store.py`; a block's other tables have their SQL in their own `data_*.py`. A `db/00N_*.sql` file is applied once, at
start, in its number's order.

### DB-Store

**Purpose:** where everything is kept: the PostgreSQL database (`SqlStore`, the only store), the tables applied at
start, the data files copied into an empty database at its first start (`DataFiles`, which only reads them), `export`
back to files, locks, and the store's own bookkeeping.

**Files:**
- `store.py`
- `db/schema.sql` (the full design for later stages; not applied)

**Requests:** `GET /api/store` (through BE-Server).

**Tables:** store_state, store_meta, import_run.

**Depends on:** BE-Rates (`masters`, `rate_card`, `yarn_seed`), BE-RightCost (`mill_sheet`).

**Checks:** check_server layer part (store_checks, background_lock_checks, `checks/pool_checks.py` "Pool:"), move part ("Moved into {kind}:", "Written back out", "The files were only read").

**Check tags:** check_server: move, layer; check_browser: setup; a change here runs every check

### DB-RightCost

**Purpose:** the fabric list's quotes, negotiations and their steps, alerts marked seen, each fabric's status and
remarks; the brain's costings (part F1: every purchase costed, kept).

**Files:**
- `db/001_files_moved_in.sql` (also creates DB-Rates' rate_version and cost_sheet_row and DB-Store's tables)
- `db/009_item_status.sql`
- `db/011_po_costing.sql` (the brain's costings: po_cost, po_costing, po_costing_run)
- `data_po_costing.py` (their SQL)

**Tables:** quote, negotiation, negotiation_step, alert_seen, item_status, item_status_change, po_cost, po_costing, po_costing_run.

**Depends on:** DB-Store.

**Checks:** check_server layer and move parts; suite ("Tracker:", "Quote alerts:", "each fabric's status and remarks").

**Check tags:** check_server: tracker, alerts, alerts_end, tracker_end, package_b_before, brain, millcards, move, layer; a change here runs every check

### DB-Calculator

**Purpose:** the Calculator's tables (part F2): the uploads kept until an admin clears them (their file, terms, who and
when), each fabric-list row's upload, Items group and the mill sheet's notes on it, the column-mapping templates (a mill's
or an uploader's, named), each mill's rate card worked back from its sheets, the Items groups of new constructions (N0001
...), the Negotiation desk with every change, and Plan purchases with every change.

**Files:**
- `db/020_calculator.sql`
- `db/021_mill_sheets.sql`
- `db/022_yarn_claim.sql`
- `db/023_quote_terms.sql`
- `db/024_calc_clear_backup.sql`
- `db/025_card_pick90.sql`
- `db/101_quote_lane.sql` (IA v3 part H, GP's answer 49: an upload from Bulk upload with Freight included ticked takes its lane from its Mill and Plant)
- `db/180_line_owner.sql` (part H, 12 Dec 2026: calc_row.owner_email and quote_history.owner_email, each quote line's owner; the lines already there given theirs once)
- `db/200_line_share.sql` (GP, 17 Dec 2026: line_share, the Right cost lines an Admin shared with a person to look at)
- `data_line_share.py` (its SQL)
- `data_calculator.py` (their SQL)
- `data_yarn_claim.py` (the reference indexes, their readings and the mills' break-ups: their SQL)
- `db/060_quote_history.sql` (part F2.5: every quote kept, with the figures it was made on)
- `data_quote_history.py` (its SQL)
- `rules/mill_rekey.py` (part P1: the stored mill keys and names re-keyed without SAP's vendor number by mills.mill_key itself, one mill under two vendor numbers merged into one row; a one-time step at start, recorded in schema_migration as `070_one_mill_key.py`, in one transaction, audited, never stopping the app)

**Tables:** calc_upload, calc_row, calc_mapping, mill_rate_card, calc_new_group, nego_desk, nego_desk_change, plan_purchase, plan_purchase_change, yarn_index, yarn_index_reading, mill_breakup, calc_clear_backup, quote_history, line_share.

**Depends on:** DB-Store, DB-RightCost (the fabric list's rows).

**Checks:** check_server calculator_checks; layer and move parts.

**Check tags:** check_server: list, calculator, quote_history, p1, per_person, share, move, layer; a change here runs every check

### DB-Rates

**Purpose:** the rate master's versions, mill cost sheet rows, dated yarn rates, exchange rates.

**Files:**
- `db/005_dated_rates.sql`
- `db/013_freight_rates.sql` (freight rates by lane, the suppliers' factory locations; each purchase line's receiving plant, part F1)
- `db/040_blend_yarn_uploads.sql` (the record of every blend yarn price change, typed or uploaded, 3 Dec 2026)
- `data_dated.py`
- `data_freight.py`
- `db/090_mill_cards.sql` (IA v3 part F: each mill's rate card, every version of it kept; Standard rates' default freight, dated)
- `data_mill_cards.py` (IA v3 part F: the mill card versions' reads and writes)
- `db/210_fx_daily.sql` (fx_daily, fx_fetch, fx_daily_setting: the daily FBIL rates, the fetch log, the two switches; GP 17 Dec 2026)
- `db/211_cotton_sites.sql` (cotton_site, cotton_reading: the cotton sites' switches and last read, the readings waiting for a person's OK; GP 17 Dec 2026)
- `db/212_yarn_sheets.sql` (yarn_mill_sheet, yarn_mill_price, yarn_web_site, yarn_web_run: Yarn prices' mill sheets, the web addresses added, the weekly reading's claim; stage 4, GP 17 Dec 2026)

**Tables:** rate_version, cost_sheet_row, yarn_rate_dated, fx_rate, fx_daily, fx_fetch, fx_daily_setting, cotton_site, cotton_reading, yarn_mill_sheet, yarn_mill_price, yarn_web_site, yarn_web_run, freight_rate, supplier_location, blend_yarn_entry, mill_card_version, freight_default.

**Depends on:** DB-Store.

**Checks:** check_server dated_checks, layer part.

**Check tags:** check_server: dated, every_line_extra, blends, p2, fx_daily, market_today, rate_month, millcards, sheets, yarnlist, yarnsheets, yarnbackfill, delete_forever, move, layer; a change here runs every check

### DB-Purchases

**Purpose:** mills and their spellings, fabric codes, Fab groups, purchase files and every order line, order types.

**Files:**
- `db/002_purchases_and_fab_groups.sql`
- `db/007_every_po_line.sql` (also creates DB-Rates' fx_rate)
- `db/012_purge_backup.sql` (the backup of the rows deleted for good, a .zip of CSV files, part F1)
- `db/014_plants_read.sql` (when each upload was read for its lines' receiving plants, part F1 review)
- `data_purchases.py`

**Tables:** mill, mill_alias, fab_group, fabric, fabric_regroup, fab_group_change, upload, purchase_line, line_disagreement, order_type, purge_backup.

**Depends on:** DB-Store.

**Checks:** check_server stage2_checks, every_line_checks, upgrade_checks, layer part.

**Check tags:** check_server: stage2, period, every_line, every_line_extra, upgrade, brain, move, layer; a change here runs every check

### DB-Library

**Purpose:** the Fab library's uploads and codes.

**Files:**
- `db/006_fab_library.sql`
- `data_fab_library.py`

**Tables:** fab_library_upload, fab_code, fab_code_change.

**Depends on:** DB-Store, DB-Purchases.

**Checks:** check_server library_checks.

**Check tags:** check_server: library, move, layer; a change here runs every check

### DB-Forecast

**Purpose:** the yarn forecast's prices, series, readings, trainings and settings.

**Files:**
- `db/008_yarn_forecast.sql`
- `data_yarn.py`

**Tables:** yarn_point, yarn_series, yarn_fetch, yarn_forecast_run, yarn_setting, yarn_setting_log.

**Depends on:** DB-Store.

**Checks:** check_server forecast_checks.

**Check tags:** check_server: forecast, move, layer; a change here runs every check

### DB-Users

**Purpose:** the people let in, what an admin changed in each role, and the record of changes.

**Files:**
- `db/003_users_and_roles.sql`
- `data_users.py`

**Tables:** app_user, role_permission, audit_log (made the one record of admin changes by DB-Platform's db/031).

**Depends on:** DB-Store.

**Checks:** check_server access part.

**Check tags:** check_server: foundation, access, move, layer; a change here runs every check

### DB-Settings

**Purpose:** the app's own settings (trust flag thresholds, Create cost checks) with who changed them and when.

**Files:**
- `db/010_app_settings.sql`

**Tables:** app_setting, app_setting_change.

**Depends on:** DB-Store.

**Checks:** check_server package_d_checks, package_b_checks.

**Check tags:** check_server: package_b_before, package_d, brain, foundation, move, layer; a change here runs every check

### DB-Platform

**Purpose:** part F0's tables and the database's own rules: the rules the code already keeps written into the database
(references, statuses, positive rates, ISO dates; added NOT VALID, checked on the stored rows in the background), the
indexes for ten years of purchase lines, the change record made generic, feature switches, the error log.

**Files:**
- `db/030_integrity.sql` (the rules and indexes, on tables of DB-Purchases, DB-Library, DB-Rates, DB-Forecast, DB-Users)
- `db/031_audit_flags_errors.sql` (audit_log made generic; feature_flag; error_log)
- `data_foundation.py`

**Tables:** feature_flag, error_log; audit_log's generic columns (entity, entity_id, before, after).

**Depends on:** DB-Store, DB-Users (audit_log).

**Checks:** check_server foundation part; layer and move parts (the tables applied once, copied in and out).

**Check tags:** check_server: foundation, move, layer; a change here runs every check

### DB-Connect

**Purpose:** Claude's own sign-in's tables (8 Dec 2026): an "Allow Claude?" page waiting for its answer, each connection
(withdrawn, never deleted), its sign-in codes and its tokens, kept only as SHA-256 hashes. Not copied out to files or back
in: a database begun from files has no connection.

**Files:**
- `db/080_claude_connections.sql`
- `data_connect.py`

**Tables:** claude_request, claude_grant, claude_code, claude_token.

**Depends on:** DB-Store.

**Checks:** check_server connector part.

**Check tags:** check_server: connector; a change here runs every check

### DB-Notifications

**Purpose:** the notifications' tables (IA v3 part I, 9 Dec 2026): the server's VAPID key (its private half sealed), each
device turned on, each person's picks, each morning's claim per device ("yarn-alert-<date>-<device>": never two), and
the figures each person's last morning message carried. Not copied out to files or back in.

**Files:**
- `db/110_notifications.sql`
- `data_notify.py`

**Tables:** notify_key, notify_device, notify_choice, notify_claim, notify_morning.

**Depends on:** DB-Store.

**Checks:** check_server suite, part notifications.

**Check tags:** check_server: notifications; a change here runs every check

### DB-Uploads

**Purpose:** the Uploads page's tables (IA v3 part H, 9 Dec 2026): one row per file brought in (a batch: its object, file
name, status, who and whose, when, Records Processed and Summary, why it failed, the job's own upload it follows), a quote
file held until Import (30 days at most), and each batch's lines (Line, Fabric, Should-cost, Status, why).

**Files:**
- `db/100_uploads.sql`
- `db/170_upload_failed_rows.sql` (10 Dec 2026: upload_log.failed_file, a quote batch's failed rows as an Excel to download)
- `db/190_line_understood.sql` (15 Dec 2026, GP's Q14: upload_log_line.understood, what each quote line was understood as)
- `data_uploads.py` (their SQL)

**Tables:** upload_log, upload_log_line.

**Depends on:** DB-Store (reads DB-Purchases' upload and DB-Library's fab_library_upload for their jobs' status).

**Checks:** check_server uploads part.

**Check tags:** check_server: uploads; a change here runs every check

---

## Outside the app

### TOOLS

**Purpose:** scripts run by hand on a laptop to build or study the rate master and the pilot, all in `tools/` (moved
there on 1 Dec 2026; each runs from the project folder as `python tools/<script>.py`, says what it does with `--help`,
and with no `DATABASE_URL` reads and writes only `data/Rate_Master.xlsx`). The app never runs them, except
`tools/build_masters.py`'s `build` when no rate master exists at all (`masters._build_starting_master`).

**Files:**
- `tools/build_masters.py` (never with `--force`)
- `tools/make_up_masters.py` (writes the made-up `data/Rate_Master.xlsx` and `inputs/Yarn_Inteliigence_Master.xlsx` the same every time; `--check` says whether the files are what it writes)
- `tools/refresh_groups.py` (needs GP's PLM master data, not in the repository)

**Depends on:** BE-Rates, BE-Engine, BE-Purchases (`pilot`), BE-FabGroups (`grouping`).

**Checks:** none of their own. (The pilot's calibration scripts, `calibrate.py`, `calibrate_splits.py`, `construction.py`,
`apply_proposals.py` and `plm_extract.py`, read the files retired in part F1 and were deleted with them on 2 Dec 2026; they are in
git history.)

**Check tags:** check_server: library; a change here runs every check

### CHECKS

**Purpose:** the checks that must print ALL OK before a merge, and the cold UI review. A change here runs every check,
except a check file of `checks/` (it runs the blocks it checks) and a change to the tables alone of `check_server.py` or
`check_browser.py` ("Checks by block" above).

**Files:**
- `check_engine.py`
- `check_server.py`
- `check_browser.py`
- `checks/calculator_checks.py` (part F2's server checks, called by check_server.py's part "calculator" and its assistant part)
- `checks/calculator_v2_checks.py` (part F2 stage two's server checks, iFactory's verify.js ported; called by calculator_checks.py)
- `checks/calculator_browser.py` (part F2's browser checks, check_browser.py's section 2-calc)
- `checks/check_blends.py` (blends' checks, 3 Dec 2026: called from check_server's "blends" and assistant parts, one line each)
- `tools/blocks_check.py` (every file in exactly one block of this map; every block has its note in `docs/blocks/`; every check tagged with blocks of it; which blocks a change touches; every check file of `checks/` called by a part; the CI lock made from requirements.txt as it is)
- `tools/screens_compare.py` (every page's screenshot on main and on a change: only the blocks changed may differ)
- `checks/golden_costing.py` (the golden costing set: 32 made-up constructions, no figure moves more than 0.5% unless `checks/fixtures/golden_costing.json` is updated with a reason; run by check_engine.py)
- `checks/fast_resolve.py` (track 3, 10 Dec 2026: the lookups masters.resolve keeps give every costing exactly as worked out each time: the golden set, the made-up fabrics and 400 made-up variations on Standard, a mill's card, a what-if copy and dated rates; run by check_engine.py)
- `checks/cost_table_checks.py` (GP's cost table, 14 Dec 2026: one check per rule (crimp line, wastage, reed width, weaving, sizing, yarn dyeing with the dyed share, piece dyeing, printing, finishing, corduroy, dobby above 8 shafts) and a mill card's move, on the made-up master; run by check_engine.py)
- `checks/count_reader_checks.py` (the one count reader, 15 Dec 2026: every golden-set pattern and every hold on made-up look-alikes, GP's answers Q2, Q4, Q5, Q10, Q12, Q14-Q17, and each path on it; run by check_engine.py)
- `checks/situations_checks.py` (GP's path finder, 16 Dec 2026: the map of S1 to S64 and the 24 elements over them, which a costing follows and each cost line's own, no figure moved; run by check_engine.py)
- `checks/foundation_checks.py` (check_server.py's part "foundation", part F0)
- `checks/clock_checks.py` (the app's one clock, foundation/clock.py: called from checks/foundation_checks.py, check_server.py's part "foundation")
- `checks/foundation_browser.py` (check_browser.py's section "admin", part F0)
- `checks/home_money_checks.py` (check_server.py's part "home_money", part Home money)
- `checks/millcards_checks.py` (check_server.py's part "millcards", IA v3 part F: a rate card per mill, GP's F8 on made-up data)
- `checks/sheets_save_checks.py` (check_server.py's part "sheets", Dec 11 part D: PUT /api/tables, a mill's sheet's one Save, copy_from, the freight batch, on made-up data)
- `checks/yarn_list_checks.py` (check_server.py's part "yarnlist", part K: a yarn with no price yet, a made-up yarn list in GP's format brought in)
- `checks/yarn_month_checks.py` (check_server.py's part "yarnlist", after yarn_list_checks: Yarn prices by month, R1-R6, the first fill, the template and upload, on made-up files)
- `checks/home_money_browser.py` (check_browser.py's section "home_money", part Home money)
- `checks/negotiate_checks.py` (check_server.py's parts "walkaway", "meeting", "quote_history" and "club", part F2.5)
- `checks/negotiate_browser.py` (check_browser.py's section "f25", part F2.5)
- `checks/p2_checks.py` (check_server.py's part "p2" and its assistant part's P2 tools, part P2)
- `checks/p2_browser.py` (check_browser.py's section "p2", part P2)
- `checks/rates_browser.py` (check_browser.py's section "rates", IA v3 part E: Rates and settings)
- `checks/rate_conflict_checks.py` (check_server.py's part "rates": two saves of the rates from the same version, one refused with 409, no change lost; 10 Dec 2026)
- `checks/rate_conflict_browser.py` (check_browser.py's section "rates", from checks/rates_browser.py: the 409 shown on a Rate card chip, what was typed kept; 10 Dec 2026)
- `checks/millcards_browser.py` (check_browser.py's section "millcards", IA v3 part F's screens: a rate card per mill, Freight charges' mills and default)
- `checks/p1_checks.py` (check_server.py's part "p1", part P1)
- `checks/p1_browser.py` (check_browser.py's section "p1", part P1)
- `checks/rcviews_browser.py` (check_browser.py's section "g-rc": Right cost's Costing and List views, phone cards and new places, IA v3 part G)
- `checks/check_inputs_browser.py` (check_browser.py's section "check-inputs", 16 Dec 2026: Check the inputs: the Check first marks, the panel's change, Save and Close, a Viewer read only, the pictures)
- `checks/share_browser.py` (check_browser.py's section "share", 17 Dec 2026: Admin's Share with…, the Viewer's list with the chip, the Viewer's fabric page read only, the pictures)
- `checks/f3_checks.py` (check_server.py's part "f3": the big lists' paging, sort, filters and downloads as shown, part F3)
- `checks/f3_browser.py` (check_browser.py's section "f3": the table tool on the five big lists, a computer and an iPhone 13, part F3)
- `checks/f3b_checks.py` (check_server.py's part "f3b": the small lists' downloads as shown, on each page's own address, part F3-B)
- `checks/f3b_browser.py` (check_browser.py's section "f3b": the table tool on the small lists, a computer and an iPhone 13, and the fourth review's findings, part F3-B)
- `checks/fablib_browser.py` (check_browser.py's section "fablib": the Fab library on the one table, RP.table, a computer and an iPhone 13, 7 Dec 2026)
- `checks/suppliers_browser.py` (check_browser.py's section "suppliers": the Supplier list on Right cost's table, a computer and an iPhone 13, part F3-C)
- `checks/plines_browser.py` (check_browser.py's section "plines": Purchase lines on Right cost's table, a computer and an iPhone 13, part F3-C)
- `checks/ordergroups_checks.py` (check_server.py's part "ordergroups": Order › Order group against the purchase lines, Dec 11 J9-J12)
- `checks/ordergroups_browser.py` (check_browser.py's section "ordergroups": Order › Order group's page, paging and a row's click to Order › Order, Dec 11 J9-J13)
- `checks/localtable_browser.py` (check_browser.py's section "localtable": Right cost's table with its rows in the browser, RP.table's local mode, on made-up rows)
- `checks/rp_ui.py` (dec11 C17, 12 Dec 2026: the browser checks' readers of the shared pieces, today's or Web Awesome's, and of any table, today's or AG Grid's; the browser every check launches with them; the look's readers for check 12: contrast and blank icons)
- `checks/desk_browser.py` (called from checks/f3b_browser.py, section "f3b": the Negotiation desk on Right cost's table, a computer and an iPhone 13)
- `checks/fabgroups_browser.py` (check_browser.py's section "fabgroups": the Fab groups on Right cost's table, a computer and an iPhone 13, part F3-C)
- `checks/market_browser.py` (check_browser.py's section "market": IA v3 part D, Market prices: Yarn prices' rows and chips, a blend rate confirmed in Edit, Fabric cost ahead, what a Viewer sees, the old addresses)
- `checks/connector_checks.py` (check_server.py's part "connector": Claude's own sign-in, made-up people and a fake client-document fetcher, 8 Dec 2026)
- `checks/pool_checks.py` (check_server.py's parts "layer" and "access": the pages' pool of database connections, a connection killed while idle, the brain's watch on its own connection; the people's look-up kept 30 s, 10 Dec 2026)
- `checks/fx_daily_checks.py` (check_server.py's part "fx_daily": USD and EUR fetched every working day on a fake web, the switches, the 7 AM "Market today", 17 Dec 2026)
- `checks/rate_month_checks.py` (check_server.py's part "rate_month": Today's standard vs By month, the month's card, the oldest kept, a what-if left alone; made-up rates dated by hand; 18 Dec 2026)
- `checks/market_today_checks.py` (check_server.py's part "market_today": the Dashboard's prices and changes, the 7 AM message from the same figures, CAI's sheet read on a fake web, the sites' switches, the timer and a person's OK; 17 Dec 2026)
- `checks/yarn_backfill_checks.py` (check_server.py's part "yarnbackfill": past yarn months from web indices on made-up prices and readings; GP 18 Dec 2026)
- `checks/yarn_sheets_checks.py` (check_server.py's part "yarnsheets": Yarn prices' mill sheets, From the web via a Similar name, Suggestions' Keep into a mill's sheet, the web sites' switch and added address, the readings waiting, the weekly claim; no network; stage 4, 17 Dec 2026)
- `checks/notify_checks.py` (check_server.py's part "notifications": the yarn prices at 7 AM on a made-up clock and a fake push service, 9 Dec 2026)
- `checks/connector_browser.py` (check_browser.py's section "connector": "Allow Claude?" and Claude connections, a computer and an iPhone 13)
- `checks/notify_browser.py` (check_browser.py's section "notify": the Notifications sheet the bell opens, a fake Push API in the page and a fake push service)
- `checks/messages_browser.py` (check_browser.py's section "messages": the Messages screens on the real server, made-up people of each role)
- `checks/uploads_checks.py` (check_server.py's part "uploads" and its assistant part's Uploads tools: the Uploads page's log and Bulk upload's background check, IA v3 part H)
- `checks/per_person_checks.py` (check_server.py's part "per_person", 12 Dec 2026: Right cost per person and Bulk upload adding only complete lines, parts H and I, on made-up people and files)
- `checks/delete_forever_checks.py` (check_server.py's part "delete_forever", 16 Dec 2026: Admin may delete anything forever, each kind, who may not, the rates in use and the last admin kept)
- `checks/same_line_checks.py` (check_server.py's part "same_line", 16 Dec 2026: a Right cost line saved again from New cost is that same line, on its own choices, its Log naming each choice changed)
- `checks/check_inputs_checks.py` (check_server.py's part "check_inputs", 16 Dec 2026: Check the inputs of a Right cost line: the marks, Save, Close with a reason, who may)
- `checks/share_checks.py` (check_server.py's part "share", 17 Dec 2026: Admin shares Right cost lines to look at: who sees them, every change refused, unshare, Delete forever, who may share)
- `checks/messages_checks.py` (check_server.py's part "messages", 18 Dec 2026: messages between people: inbox, privacy, Everyone, limits, read, reply, a line's @ list, the push, a yarn table's preview and Apply, Delete forever)
- `checks/uploads_browser.py` (called from section "f3b": Uploads' three lists on Right cost's table, a computer and an iPhone 13, 7 Dec 2026)
- `checks/all_uploads_browser.py` (check_browser.py's section "uploads": New cost > Bulk upload and the Uploads page with a batch's side panel, an admin and a Buyer, a computer and an iPhone 13, IA v3 part H)
- `checks/speed_checks.py` (check_server.py's part "speed", track 5: gzip, the content-stamped files kept for a year, GET /api/costs/status)
- `checks/speed_browser.py` (check_browser.py's section "speed", track 5: Home and Right cost's looks while the costings are worked out, the service worker's cap of 200 and its fonts)
- `ruff.toml` (the lint gate: pyflakes-level rules, in GitHub's checks)
- `checks/fixtures/` (public certificates for check_server's certificate check: eaindustry.nic.in's, Let's Encrypt YR1, ISRG Root YR cross-signed by ISRG Root X1; `made_up.py`, the made-up PLM list and purchase file every purchase check runs on since part F1)
- `.github/workflows/checks.yml` (GitHub's checks: the jobs side by side)
- `requirements-ci.in` (GitHub's checks' packages: requirements.txt, and Playwright, ruff and pip-audit pinned; never the deploy)
- `requirements-ci.lock` (every package of requirements-ci.in pinned, made by `python tools/blocks_check.py --lock`; every job installs it)
- `.claude/skills/elephant-goldfish/SKILL.md` (the cold review, rule 7)

**Check tags:** check_server: suite; a change here runs every check

### DEPLOY

**Purpose:** putting the app on Azure and running it on a laptop.

**Files:**
- `.github/workflows/main_rightprice.yml` (the deploy: packages built on GitHub into `antenv/` when the app setting `SCM_DO_BUILD_DURING_DEPLOYMENT` is false, since 4 Dec 2026; docs/AZURE_DEPLOY.md, "How a deploy works")
- `startup.sh` (uses `antenv/` when there; as before without it)
- `requirements.txt`
- `requirements-monitoring.txt` (optional: Azure Application Insights, part F0; not installed unless added to the deploy)
- `Start RightPrice.bat`
- `docs/AZURE_DEPLOY.md`
- `.gitattributes`
- `.gitignore`

**Check tags:** a change here runs every check

### DOCS

**Purpose:** what the tool is, where it stands, the questions for GP, and the history (one note per block).

**Files:**
- `CLAUDE.md` (GP's standing instructions, read first by every build session: ask before assuming, corrections, how the work runs)
- `README.md`
- `PROGRESS.md` (the short status page: what is live, GP's open decisions, the nine rules, how to work by blocks)
- `docs/BLOCKS.md`
- `docs/HISTORY.md` (the history that belongs to no one block, and the record of the handovers)
- `docs/HANDOVER.md` (the handover for the next build session: state, next work, how the tracks work, gotchas)
- `docs/specs/ia-v3.md` (GP's IA v3 build spec and his answers before the build, 9 Dec 2026)
- `docs/specs/ia-v3-questions.md` (the check round's questions for GP before the IA v3 build, with the recommended answers)
- `docs/specs/dec11.md` (GP's build prompt of 11-12 Dec 2026: Web Awesome and AG Grid, the rate sheets, Right cost per person, Purchases menu, Yarn prices, no shrinkage on the warp)
- `docs/specs/dec11-questions.md` (the check round's questions for GP before the Dec 11 build, with the recommended answers)
- `docs/specs/dec11-decisions.md` (the choices taken without asking for the Dec 11 build, shown to GP with the plan)
- `docs/specs/dec15-research.md` (GP's research brief of 15 Dec 2026: inputs and costing paths checked against main and live, no build)
- `docs/specs/dec15-findings.md` (the 15 Dec research's findings: R0-R7, each gap with its code reference, the live test cases, count-reader coverage)
- `docs/specs/dec15-questions.md` (the 15 Dec research's questions for GP, each with a recommended option)
- `docs/specs/dec15-decisions.md` (the defaults taken without asking in the 15 Dec research, and GP's 15 Dec answers it builds on)
- `docs/PAGES.md` (GP's copy-ready list of the pages: each page's block, name, address and the logic blocks it uses)
- `docs/blocks/` (one note per block: what changed and why, newest first)
- `docs/HELD_BACK_SPLITS.md`
- `docs/INPUT_FILES.md`
- `docs/Mill_Rate_Card.md`
- `docs/QUESTIONS_FOR_GP.md`
- `docs/adr/` (the decisions, one short record each: why it is so, part F0)

**Check tags:** none of its own (a change here runs the smoke test)

### DATA

**Purpose:** the files the app or the checks still read from the code folder (keep the repository private). Since
1 Dec 2026 nothing else is kept: old analysis outputs, screenshots, reference workbooks and PDFs, the dated rate master
copies and the upload template were deleted (they stay in git history). `docs/INPUT_FILES.md` says what each is.

**Files:**
- `data/Rate_Master.xlsx` (MADE UP since 4 Dec 2026, `tools/make_up_masters.py`: an empty database's first rate version, and the offline scripts' rate master; never written over a database that has a rate version)
- `inputs/Yarn_Inteliigence_Master.xlsx` (MADE UP since 4 Dec 2026, `tools/make_up_masters.py`: the market yarn history's shape for the checks; refused as real data, the real file goes in the data folder's `inputs/`)
- `inputs/public_sources/` (saved copies of the public price sources, read when a server cannot reach them: World Bank, WPI, Textile Commissioner, CAI)

**Check tags:** a change here runs every check

---

## Pages and their blocks

What the label at the top right of each page says, and the big panels over a page (check_browser's section "blocks"
opens each address below as an admin with the names on and compares the label with this table; `web/pages/blocks.js`
holds the same list). An old address (`#rates`, `#blendyarns`) opens its new place and shows that place's block.

| Address | Page | Block |
|---|---|---|
| `#dashboard` | Home (the Dashboard) | FE-Home |
| `#rightcost` | Right cost (Items) | FE-RightCost-List |
| `#rightcost`, its Negotiation desk tab | Right cost > Negotiation desk | FE-NegoDesk |
| `#rightcost`, its Compare tab | Right cost > Compare | FE-Compare |
| `#rightcost`, its What-if tab | Right cost > What-if | FE-RightCost-WhatIf |
| `#uploads` | Right cost > Quote uploads | FE-RightCost-Uploads |
| `#meeting`, `#meeting/<a mill>` | Meeting sheets, a mill's meeting sheet | FE-Meeting |
| `#club`, `#club/<an Items group>` | Club orders | FE-Club |
| `#item/<a fabric>` | a fabric's page | FE-Fabric-Page |
| `#market`, `#market/<a price>` (a phone's price view) | Market prices > Dashboard | FE-Market-Dashboard |
| `#yarn`, `#yarn/<YYYY-MM>` (`#yarn/blends`, `#yarn/cotton`: this month), `#yarn/mill/<id>[/<YYYY-MM>]`, `#yarn/web[/<YYYY-MM>]`, `#yarn/suggestions[/<YYYY-MM>]` | Market prices > Yarn prices | FE-Market-Yarn |
| `#cotton` | Market prices > Cotton prices | FE-Market-Cotton |
| `#cotton-in` | Market prices > Cotton prices > Bring in prices | FE-Market-CottonIn |
| `#fx` | Market prices > Exchange rates | FE-Market-FX |
| `#fx-in` | Market prices > Exchange rates > Bring in exchange rates | FE-Market-FXIn |
| `#intake`, `#intake/<web, sources or mills>` | Market prices > Yarn prices > Bring in prices | FE-Market-BringIn |
| `#forecast`, `#forecast/<report or settings>` | Market prices > Yarn prices > Yarn forecast | FE-Market-YarnForecast |
| `#forecast/ahead` (`#budget` opens it) | Market prices > Yarn prices > Yarn forecast > Fabric cost ahead | FE-Market-CostAhead |
| `#ratecard` | Rates and settings > Mill rate card | FE-Rates-RateCard |
| `#costsheets` | Rates and settings > Mill rate card > Mill cost sheets | FE-Rates-CostSheets |
| `#freight` | Rates and settings > Freight charges | FE-Rates-Freight |
| `#settings` | Rates and settings > Calculation settings | FE-Rates-Settings |
| `#cost-checks` | Rates and settings > Calculation settings > Create cost checks | FE-Rates-CostChecks |
| `#purchase-lines`, `#purchase-lines/<filters>` | Purchases > Order > Order | FE-Purchases-Lines |
| `#order-groups` | Purchases > Order > Order group | FE-Purchases-OrderGroups |
| `#purchase-files` | Purchases > Purchase files | FE-Purchases-Files |
| `#fab-library`, `#fab-library/<a code>` | Purchases > Fabric > Fabric list | FE-Purchases-FabLibrary |
| `#groups` | Purchases > Fabric > Fabric group | FE-Purchases-FabGroups |
| `#group/<a Fab group>` | a Fab group's page | FE-Purchases-FabGroup |
| `#samples` | Purchases > Samples vs bulk | FE-Purchases-SamplesBulk |
| `#suppliers` | Purchases > Supplier > Suppliers | FE-Suppliers |
| `#supplier/<a mill>` | a supplier's page | FE-Supplier-Page |
| `#plan` | Purchases > Plan purchases | FE-Purchases-Plan |
| `#users` | Settings and account > Users and roles | FE-Users |
| `#audit` | Settings and account > Change record | FE-Admin-ChangeRecord |
| `#errors` | Settings and account > Error log | FE-Admin-ErrorLog |
| `#switches` | Settings and account > Feature switches | FE-Admin-Switches |
| `#health` | Settings and account > Database health | FE-Admin-Health |
| `#connections` | Settings and account > Claude connections | FE-Connections |
| `#all-uploads`, `#all-uploads/<a batch>` | Uploads (the side panel's foot), a batch's side panel | FE-Uploads |
| `/oauth/authorize` (outside the shell) | "Allow Claude?" (Claude's sign-in) | FE-Connect-Allow |
| `?new=cost` (popup) | New cost > New cost | FE-CreateCost |
| `?new=bulk` (popup) | New cost > Bulk upload | FE-BulkUpload |
| `?new=pack` (popup) | Negotiation pack (over Right cost > Negotiation desk) | FE-Pack |
| (panel) | the price popup (price over time) | FE-Purchases-PricePopup |
| (panel) | Right cost's quick view | FE-Fabric-Page |
| (panel) | Right cost's Filters drawer | FE-RightCost-List |
| (panel) | the Notifications sheet (the bell) | FE-Notifications |
| (panel) | Messages: the inbox, New message, Apply to Yarn prices | FE-Messages |
| (menu) | the side panel, its menus, the account menu | FE-Shell |

Not pages, so no label: FE-Kit (what every page shares) and the shared parts of an area, FE-RightCost-Shared,
FE-Market-Shared, FE-Purchases-Shared and FE-Admin-Shared. GP's own copy-ready list of the pages: [PAGES.md](PAGES.md).

## Tables and their blocks

| File | Tables (block) |
|---|---|
| `db/001_files_moved_in.sql` | store_state, store_meta, import_run (DB-Store); rate_version, cost_sheet_row (DB-Rates); quote, negotiation, negotiation_step, alert_seen (DB-RightCost) |
| `db/002_purchases_and_fab_groups.sql` | mill, mill_alias, fab_group, fabric, fabric_regroup, fab_group_change, upload, purchase_line, line_disagreement (DB-Purchases) |
| `db/003_users_and_roles.sql` | app_user, role_permission, audit_log (DB-Users) |
| `db/005_dated_rates.sql` | yarn_rate_dated (DB-Rates) |
| `db/006_fab_library.sql` | fab_library_upload, fab_code, fab_code_change (DB-Library) |
| `db/007_every_po_line.sql` | order_type (DB-Purchases); fx_rate (DB-Rates) |
| `db/008_yarn_forecast.sql` | yarn_point, yarn_series, yarn_fetch, yarn_forecast_run, yarn_setting, yarn_setting_log (DB-Forecast) |
| `db/009_item_status.sql` | item_status, item_status_change (DB-RightCost) |
| `db/010_app_settings.sql` | app_setting, app_setting_change (DB-Settings) |
| `db/011_po_costing.sql` | po_cost, po_costing, po_costing_run (DB-RightCost) |
| `db/012_purge_backup.sql` | purge_backup (DB-Purchases) |
| `db/013_freight_rates.sql` | freight_rate, supplier_location (DB-Rates); purchase_line.plant (DB-Purchases) |
| `db/040_blend_yarn_uploads.sql` | blend_yarn_entry (DB-Rates) |
| `db/014_plants_read.sql` | upload.plants_read (DB-Purchases) |
| `db/020_calculator.sql` | calc_upload, calc_row, calc_mapping, nego_desk, nego_desk_change, plan_purchase, plan_purchase_change (DB-Calculator); store_state's 'desk' row (DB-Store) |
| `db/021_mill_sheets.sql` | calc_row.info, calc_mapping.name and .headings, mill_rate_card, calc_new_group (DB-Calculator) |
| `db/022_yarn_claim.sql` | yarn_index, yarn_index_reading, mill_breakup (DB-Calculator) |
| `db/023_quote_terms.sql` | calc_upload.per_kg (DB-Calculator) |
| `db/024_calc_clear_backup.sql` | calc_clear_backup (DB-Calculator) |
| `db/025_card_pick90.sql` | mill_rate_card.per_pick90 (DB-Calculator) |
| `db/030_integrity.sql` | no table: rules (f0_...) and indexes on DB-Purchases', DB-Library's, DB-Rates', DB-Forecast's and DB-Users' tables (DB-Platform) |
| `db/031_audit_flags_errors.sql` | feature_flag, error_log; audit_log's generic columns (DB-Platform) |
| `db/060_quote_history.sql` | quote_history (DB-Calculator) |
| `db/080_claude_connections.sql` | claude_request, claude_grant, claude_code, claude_token (DB-Connect) |
| `db/210_fx_daily.sql` | fx_daily, fx_fetch, fx_daily_setting (DB-Rates) |
| `db/110_notifications.sql` | notify_key, notify_device, notify_choice, notify_claim, notify_morning (DB-Notifications) |
| `db/100_uploads.sql` | upload_log, upload_log_line (DB-Uploads) |
| `db/170_upload_failed_rows.sql` | upload_log.failed_file (DB-Uploads) |
| `db/190_line_understood.sql` | upload_log_line.understood (DB-Uploads) |
| `db/200_line_share.sql` | line_share (DB-Calculator) |
| `db/220_messages.sql` | message, message_to, message_applied (BE-Messages) |
| `db/101_quote_lane.sql` | calc_upload.lane_from_upload (DB-Calculator) |
| `db/180_line_owner.sql` | calc_row.owner_email, quote_history.owner_email (DB-Calculator) |
| `070_one_mill_key.py` (not a file in db/: `rules/mill_rekey.py`, run once at start by server.py and recorded here like the SQL files) | no new table: nego_desk, plan_purchase, calc_mapping, mill_rate_card and quote_history re-keyed, collisions merged (DB-Calculator) |

## Changes from the proposal

- **One block per page (GP, 7 Dec 2026):** the front end's area blocks were split, their code moved as is into one file
  per page: FE-Purchases became FE-Purchases-Files, -Lines, -FabGroups, -FabGroup, -SamplesBulk and -PricePopup (and
  FE-Purchases-Plan, from FE-NegoDesk); FE-FabLibrary became FE-Purchases-FabLibrary; FE-Dashboard is FE-Home; FE-Calculator
  became FE-RightCost-Mills, -WhatIf and -Uploads; FE-NegoDesk gave FE-Meeting and FE-Club; FE-Suppliers gave
  FE-Supplier-Page; FE-Prices became one block per Prices page; FE-Market-YarnForecast gave FE-Market-CostAhead; FE-Admin became one block per
  admin page. What several pages of an area share is its FE-<Area>-Shared block. So **FE-FabGroups and FE-Market-CostAhead, which
  the proposal had, are pages of their own now** (FE-Purchases-FabGroups, FE-Market-CostAhead). **BE-Budget stays in BE-Forecast**
  (`rules/forecast.py` works out both): logic is not split per page.
- **New FE blocks for the other New cost tabs:** FE-Bulk (retired by part F2 into Right cost's Upload quotes), FE-Compare,
  FE-Pack (each its own file; Create cost stays FE-CreateCost). Pilot results was retired (part F1).
- **New BE blocks:** BE-Server (`server.py` and what every rule shares: no other block fits the request layer),
  BE-Dashboard (`rules/dashboard.py`: the Dashboard and the fabric-type statistics), BE-Pack (`rules/pack.py`).
- **New DB blocks:** DB-Store (`store.py` itself, its bookkeeping tables and `db/schema.sql`) and DB-RightCost (quotes,
  negotiations, alerts, status and remarks: none of the proposed DB blocks held them).
- **`data_*.py` belong to their DB block** (they are only SQL for those tables), not to the BE block that calls them.
- **From TOOLS into the app,** because the running app imports them: `pilot.py` (BE-Purchases: a purchase order's
  costing choices, printing included), `rate_card.py`, `yarn_seed.py` and `paths.py` (BE-Rates), `grouping.py`
  (BE-FabGroups). `tools/build_masters.py` stays in TOOLS: the app calls it only when no rate master exists.
- **FE-Shell owns `web/shell-base.js`** (the side panel's menus, sheets, menus and dialogs, toasts and colours, as the
  proposal gives FE-Shell); FE-Kit is what the pages share (`web/pages/common.js`). The proposal's "formats, buttons,
  sheets, toasts" are split so: number formats, tables, buttons and empty states in FE-Kit; sheets and toasts in FE-Shell.
- **Smaller homes:** `mill_sheet.py` (a mill's price sheet read and costed) in BE-RightCost; `costsheet.py` and
  `price_import.py` in BE-Rates; `draft.py` and `rules/mills.py` in BE-Suppliers; `rules/tracker.py`, `rules/alerts.py`
  and `rules/items.py` in BE-RightCost; `rules/choices.py` in BE-Settings; `rules/costing.py` in BE-Engine.
- **CHECKS holds `.github/workflows/checks.yml`;** DEPLOY the deploy workflow. Two more areas: DOCS and DATA.

## Files not placed

None: every file of the repository is in exactly one block above (`tools/blocks_check.py`). A file whose code serves two
blocks is listed under the one that owns most of it, and the other block depends on it: `web/rightcost.css` (the shell
and Right cost's look; FE-Shell), `rules/dashboard.py` (the Dashboard and the verdicts'
fabric-type statistics; BE-Dashboard), `db/001_files_moved_in.sql` (tables of three blocks; DB-RightCost).
