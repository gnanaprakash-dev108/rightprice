# FE-RightCost-List: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-rightcost-list). Right cost's list: every fabric costed with its verdict, searched, filtered, sorted, as a table, cards or compact rows, ticked, downloaded; status and remarks.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Share with… and Stop sharing… (17 Dec 2026, branch claude/share-lines; not merged)

The selection's ⋮ menu (computer and phone sheet) has, for whoever holds do:share_lines (Admin), "Share with…" (tick people
on Users and roles, Admins left out: they see every line) and "Stop sharing…" (who the ticked lines are shared with, untick to
stop). A line shared with the person shows a "Shared by <Admin>" chip beside its code (table), on its card and on the phone's
card (rightcost-list.css). Checked: check_browser section share.

## The refresh button (17 Dec 2026, branch claude/own-figure-recalc)

GP's picture: a refresh icon beside the count (desktop toolbar and the phone's count line). Hover: "Figures are up to date.
Click to recalculate now", or "Recalculating…" while a run goes (the icon turns). Click: recalculate, read the rows again, a toast.

## Plain words on Right cost and New cost (16 Dec 2026, branch claude/plain-words; GP's "Stage 4"; not merged)

GP: "the build needs to be bridged to humans in a simple way without compromising the result". Only the words a person reads change: no stored value, API field, filter or saved-view key, upload template column, assistant answer or figure. The list's words: the Costing view's cost group heading Wastage; Sure / Not sure under the verdict and "Not sure: why" on an unsure card; Upload group on a card; the Fabric column's help says process; the Filters drawer and its chips show Sure / Not sure and "Added from New cost" for the kept values Firm, Tool unsure and "Added from Create cost ..."; the view menu and the phone's sheet show a built-in view's viewLabel. List view keeps the quote template's own column names (Route stays: it is the upload template's column). Checked: the browser checks of these blocks.

## Check first and the To check view (16 Dec 2026, branch claude/check-inputs; GP's "Stage 2"; not merged)

A line whose quote is more than 10% above or below should-cost, and not closed, shows a small "Check first" tag in its
Verdict cell (and on the phone's card and the desktop card); a built-in view "To check" (never pruned) and a filter "Check
the inputs" show them alone, "Showing X of Y records" as before. The ticked rows' actions get "Check the inputs" (tick one).
The marks are the server's (GET /api/check-inputs), asked once per reading of the list and again after a close. Checked:
check_browser section check-inputs.

## GP's cost table, stage 2 (14 Dec 2026, branch rc14-tables; FE-Rates-Ratecard brief parts T, M; GP's answers Q1-Q6; not merged)

The template columns gain Warp dyed %, Weft dyed % and Print ground.

## AG Grid's table, columns fitted (12 Dec 2026, branch dec11-integration; Dec 11 C15-C27, track 1's second step; not merged)

- Right cost's list draws through RP.ag (FE-Kit) on a computer. Verdict capped at 132 px (its pill on two lines) and
  Costing view's price at 100 px, so the Costing view's 15 columns fit 1440 px; rightcost-list.css carries the aqua band,
  the Should-cost band and the two views' padding onto AG Grid's cells.

## Part H: Right cost per person (12 Dec 2026, dec11-t4-screens; pictures 13, 14; GP's answers 9a, D4)

- H12: with no line of theirs, the empty state reads "No lines of yours yet"; the upload line and the Bulk upload button only
  for whoever may upload (do:upload).
- H11: the "Uploaded by" filter's values (FE-Shell's attribute uploaded_by_who, web/shell-base.js) are listed Mine first,
  each person by name, Nobody's last, each with its count of the rows the other filters keep (Mine and Nobody's even at 0).
  The rows are the server's as sent (owner_email, owner_name pass through untouched); the column is FE-Shell's CONFIG.
  A person is their e-mail (the attribute's value, lower case), shown by name; two people of one name stay two, each
  name then followed by its e-mail (cold review, 12 Dec 2026).
- H13: counts and totals are the server's (only the person's lines are sent).
Checked: checks/all_uploads_browser.py (Right cost for a Buyer, a Viewer and the admin), check_browser.py's empty-state words.

## Look v2, step 2, group "home" (10 Dec 2026, branch look-g1 from claude/look-1796912143; GP approved after the cold UI/UX review; not merged)

An empty list draws the ⋮ alone at the right (`.rctool.rc-bare`), not an empty bar. Type: the title takes the shared
size and weight; the Costing and List views' headers 12 px (were 10.5), cells 13 px (were 12.5), second lines 12 px (were 11).

## Track 5, lighter pages: fewer looks, gzip, files kept a year (10 Dec 2026, improvement round, branch of track 5; GP: build without asking; not merged)

`loadItems(init)` takes the fetch options, so the shell's own 30 s look marks its request as a poll (X-RP-Poll: the
service worker does not keep it). Nothing on the page changed. Checked: checks/speed_browser.py, sections smoke and phones.

## IA v3, part G: Right cost (9 Dec 2026, branch claude/peaceful-gates-22pf80-t5-rightcost; GP's spec docs/specs/ia-v3.md part G and answers 2, 3, 6, 7, 11-14, 17, 18, 41; not merged)

Two views in the view menu (picture 05), each with its own column choices kept in the browser (`rc-colOrder:costing`, `rc-colOrder:list` …; the choices kept before dropped once, GP's answer 13): the Costing view (picture 04: Fabric with the construction line, the 8 cost groups on one aqua band, Should-cost with "… with freight" when freight is set (GP's answer 12) and the price basis behind its ⓘ, Quoted with the mill, Gap %, Gap Rs, Verdict with Firm or Tool unsure; whole at 1366 x 900, 13 rows, no sideways scroll) and the List view (the fabric code, the quote template's columns from `GET /api/costs/template`, asked only while it is shown, then the cost groups and the figures). On a phone one card per fabric (picture 08) with the colour key once above the cards and "Tool unsure: why" on an unsure card (GP's answer 11). The ⋮: Quote uploads (n) and Download Excel (today's menu, GP's answer 2); the ticked rows' bar: Compare the two ticked, the Negotiation pack only while the Calculator's switch shows it (GP's answers 3 and 6); "being brought up to date" a small chip by the count (GP's answer 7). New file `web/pages/rightcost-list.css`. Figures and verdicts unchanged. Checked: check_browser 1b, g-rc (`checks/rcviews_browser.py`).

## One block per page (7 Dec 2026, branch split-rc; GP's decision "one block per page"; not merged)

GP: each page its own front-end block, its code moved as is. `web/pages/rightcost-table.js` (the one table design) is FE-Kit's now; the page's head and tabs are FE-RightCost-Shared's (`renderRightCost`, moved from the shell's render()). This block keeps `rightcost-filters.js` and `rightcost-list.js`, unchanged.

## The cold review of the one table (7 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "One table: Right cost's"; not merged)

RP.table: `exactKey` (the Supplier list) — an exact search that the server also matches by the row's key shows no "No Results For" chip for a key typed. Checked: check_browser suppliers.

## GP's decision "One table: Right cost's" (7 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

GP: "as per WFX toolbar and item column header with same functionality; FE Right cost list is having the same, so I want exactly as it is" (Purchase lines, the Fab library and the Supplier list on Right cost's table). Right cost's table made the one table (`RP.table`, in `web/pages/rightcost-table.js`, so no file was added): its toolbar (`RP.table.toolbar`), its table with the tick column, the pinned columns, two-line headers, sort by a header click and widths dragged (`RP.table.grid`), the right-edge Columns rail and panel (`RP.table.columnsPanel`), the Filters panel (`RP.table.filterDrawer`, Right cost's "Costed only" as its own switch) and a phone's Sort and filter sheet (`RP.table.sortSheet`) moved there as they were; Right cost's list hands them its own state, so it looks and behaves as before. `RP.table(cfg)` is the same table for a list on the server, a page at a time (the big lists of Purchases: Purchase lines, the Fab library, the Supplier list, wired by their own blocks): like and exact search, saved views (Default and the page's presets, searches saved under a name), sort, the Filters panel, ⋮ with Columns…, Export CSV/Excel as shown and the ticked rows' export, cards and a phone's compact rows, the selection bar, the next page only on the reader's own scroll; its view kept per list in `rp-table:<id>:v1` (the table tool's `rp-grid:<id>:v1` read once into it and removed). Checked: check_browser with RIGHTPRICE_CHECK_BLOCKS=FE-RightCost-List (Right cost's sections unchanged).

## Repo clean-up (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "Repo clean-up"; not merged)

GP: no real supplier or mill name, vendor number or business figure stays in the repository, so that a later history rewrite can scrub old commits with one fixed list; real mill names were replaced by made-up ones ("MU ...") throughout. `web/pages/rightcost-filters.js`: the placeholder example names no mill.

## Part P1, figures a buyer can trust in a meeting (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "P1"; not merged)

Cards and compact rows show the basis (Should-cost + freight / Should+fr); an older quote says "Older quote, replaced by Rs X on <date>"; Firm beside a placeholder says "Firm · 1 placeholder rate, does not change the advice". New column Should-cost + freight Rs/m and the filter "In the totals".
Checked: check_server's new part p1 (19 checks) and the parts of BE-NegoDesk (calculator, walkaway, meeting, quote_history, club, p1, with stage2, brain, costsheets) and BE-Engine (saved, list, brief, blends, p2 ...), the suite only; its assistant part (BE-Assistant); check_browser's new section p1 (desktop and iPhone 13), and f25 and p2; check_engine; tools/blocks_check.py; ruff. The one mismatch in the BE-NegoDesk run (the brain's Fab library download, run without the library part) is the same on origin/main.

## Part F3-A, one table tool on the big lists (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

GP's decision: grow Right cost's table into one shared table tool and use it on the five big lists (Right cost's list, the Supplier list, the Fab groups, Purchase lines, the Fab library). No figure, rule or permission changed; the desktop side panel is as it was. Right cost keeps its rows, sort and filters in the page (all its rows are loaded), its table and its side panel as they were. New: Export CSV and Export Excel, as shown, in the More menu (a computer and a phone): every row the search and filters keep, in the order shown, the columns shown in their order, posted to `POST /api/costs/download` as `{shown: {fmt, heads, rows}}` (the server writes the file with the formula guard). Its columns stay kept under the keys it already used (`rc-colOrder`, `rc-colHidden`, `rc-colShown`, `rc-colWidth`, so no one loses the columns they set), now read as written or not at all: a damaged value (it used to stop the page) gives the default without a word (`web/shell-base.js keptIds`, `keptWidths`). Checked: check_browser section f3 (sort, a filter, a column kept over a reload, both exports against the list shown, the phone's cards, damaged stored columns), and the sections 1, 1b, 1c, package_e as before.

## Part P2, the gap study's rows 7 to 16 (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-p2; not merged)

Eight optional cost-group columns (Yarn Rs/m ... Upcharges Rs/m), hidden at first; `GET /api/costs/groups` is asked for only once one is ticked and again after the list is read again (`costGroup` in web/shell-base.js), so the list loads as quickly as before. Download Excel gains the sheets Cost lines, Rate card and Notes (BE-RightCost). Checked: check_browser section p2.

## UI package A: Right cost made readable (30 Nov, branch claude/sleepy-dirac-dknzrp-uiA)

From two cold UI reviews of the running app on GP's real data (114k purchase lines). **No costing number changed; the side
panel (GP's commit a5b9229) is untouched**: its rules in `web/rightcost.css` and its code in `web/rightcost.js` are as they
were (the new CSS is appended at the end of the file and reaches only Right cost's list, cards, toolbar and Suppliers tab).
- **Columns, money first.** CONFIG's column order is the default: Fabric code, Supplier, Paid (Quoted on the fabric list;
  "Paid or quoted" on all costings) Rs/m, Should-cost Rs/m, Gap %, Gap Rs, Verdict: against range, Metres, Description,
  then the rest. The select box, the code and the supplier are frozen (the Image column is no longer frozen, and is hidden
  at first). A column empty for every row in view (all filtered rows, not just the 100 drawn) is hidden until ticked under
  Columns, where it says "(empty here)"; the editable Status and Remarks never hide themselves. Headers wrap onto two lines.
  A saved column order or a hidden column is kept (the frozen columns lead a saved order; the keys `rc-colOrder`,
  `rc-colHidden`, `rc-colWidth` are as before, plus `rc-colShown` for a column ticked while empty); Columns > "Reset to
  default". The column ids did not change. The sort and filter labels follow the headers ("Gap Rs (to should-cost)").
- **Phones (under 600 px at first; since the cold reviews under 700 px wide or 500 px high).** Cards are the first view (kept apart from the desktop's choice,
  `rc-viewPhone`): code, supplier and description, Paid, Should-cost, the gap (% and Rs) and the verdict with its usual
  range. The toolbar is one row: the search and "Sort and filter" (a sheet with the view, how the search matches, the saved
  search, the sort and its order, and Filters); the count goes below it; Columns is in the ⋮ menu (on the desktop too, in
  the list). The whole page scrolls (the title and tabs go off the top); the list freezes only the code, never shows Image,
  and its header row is a table of its own pinned at the top of the screen and moved sideways with the rows (sticky
  needs `.main` and the grid to clip, not hide, what overflows). More rows come in as the page nears its end.
- **Suppliers tab.** Its own columns, each with a header (the list button's is "In the list", the button "Its fabrics"),
  wrapping on two lines; names have room (230 px at least, wrapping) and the ZLOI note sits under the name, whole. Its
  sort control offers exactly its columns (no "Above should-cost, Rs"), and a header sorts too. On a phone a card per
  supplier: name, fabrics and metres, average paid against should-cost with the gap, Push and the unsure counts.
- **Figures never wrap mid-figure** in these tables and cards (`white-space: nowrap` on every figure).
- **Checked:** `check_browser.py` gained section 1b (money-first columns, Paid and Should-cost in view at 1280 x 800, the
  frozen columns after scrolling right, no header cut, no empty column shown, a ticked column and a saved order kept and
  reset; the Suppliers tab's headers and sort; on an iPhone SE, iPhone 13 and Pixel 7: cards, the one-row toolbar, the
  list's frozen code, Columns in the menu, the page scrolling with the header row pinned, supplier cards, nothing
  sideways); at 390 px its Right cost check now expects cards, and the stage 2 walk picks the list through Sort and filter.
  By eye with Playwright on a copy of GP's database at 1280, 1440 and 1920 and on the three phones. **Not yet seen by
  GP or a cold reviewer** (rule 7).
- **After the cold reviews of e064349 (desktop and phones, 30 Nov), fixed the same day:**
  - The phone layout now applies up to 700 px wide **or** under 500 px high (landscape phones got the desktop table).
  - **Two ranges, two names, nothing worked out differently.** The verdict's range is "range against should-cost" (a band of
    percentages round should-cost for the fabric type); cards and the fabric's page give it in rupees ("fair up to Rs
    176.69"). The Fab group's range of prices paid is "Fab group price range" (price popup, group page, and now the
    fabric's page beside the verdict, read through the price popup's own address so no new permission is needed). The
    Negotiation tab's brief says "range against should-cost" too.
  - Cards: the whole card opens the fabric (its tick box a 44 px target of its own); the supplier (linked), a two-line
    description, Paid, Should-cost, Gap % and "Overpaid, Rs total" (or "Gap Rs, total"), metres and the order month, the
    verdict with its range in rupees, the Fab group link and its price-over-time button.
  - Phones: New cost is in the ⋮ menu (Create cost), the crumb and subtitle are gone and the tabs sit beside the title, so
    the first card starts at 199 of 568 on an SE; the one-row toolbar is pinned while scrolling (the list's header row
    pins under it); the search is 16 px (no iOS zoom) with the placeholder "Search"; 44 px targets on the toolbar,
    tabs, card ticks, "Its fabrics", filter values and the Columns tab on touch screens; the frozen code is 96 px.
  - The selection bar: Clear is a tick in a 44 px target; on a phone Edit and Share fold into its ⋮ and it stays inside
    the screen; on the desktop it shows the selection's total Gap Rs and metres, and the page leaves room under the list.
  - Filters' Apply no longer asks to save the search; "Save this search" is a link beside the chips (and in Sort and filter).
  - A search that finds nothing offers the filters whose values hold its words ("Route = Printed (219)").
  - Suppliers tab: "Rs paid above range (Push)" (the supplier list's own rupee figure, sortable), "Average gap %", and
    the verdicts named as in the Items tab (Push; Ask break-up, above range; Ask break-up); the ZLOI note says "letters of
    intent"; a phone shows what it is sorted by; the supplier card's gap is no longer red.
  - The supplier is a link to its page in the list, on cards and on the fabric's page (the Fab group too). Header sorts
    name their column in the sort control and start largest first on figures. The desktop toolbar wraps instead of
    spilling. "Gap Rs (total)"; one name for the price ("Paid Rs/m" in the column, sort and filter). The fabric's page
    puts Paid and Should-cost first and labels its icons on touch screens. Description, Order size, Source and Rates of
    wrap to two lines; Rates of is hidden at first. The Columns panel keeps its title and Reset in view. "1 record".
    The class of costings is in the address (`#rightcost/fabric-list`, `#rightcost/all`) and an empty fabric list points
    to New cost > Bulk upload. "Verdicts are being worked out" is said once above the list, not on every row.
  - `check_browser.py` section 1c checks each of these (1280 x 720 and 1280 x 800; iPhone SE, iPhone 13, iPhone 13
    landscape, Pixel 7 landscape).
- **After the second cold review of a8af155 ("would merge, with follow-ups"), fixed the same day:**
  - "Usual range" is gone from the supplier page, its questions (`rules/supplier.py`, `rules/pack.py`: also the negotiation
    pack's questions) and the Fab group page and price popup (`web/purchases.js`, the imports note in
    `rules/fab_groups.py`): "range against should-cost" for the verdict's range, "Fab group price range" for the group's.
    Wording only. The assistant's tool descriptions (`mcp_server.py`), the e-mail drafts' reasons and other pages
    (Dashboard, Create cost, Bulk upload, the pack page) still say "usual range": a later package.
  - The Fab group price range is described as what it is: its median and the percentages either side (e.g. "the median,
    Rs 251.00, −5.0% to +5.0%"), with "one mill only: no cross-mill check" where the group was bought from one mill.
  - A price below the range says "below range (fair from Rs a): check the spec or the should-cost", whatever the verdict
    (e.g. an "Ask break-up" paid 20.8% under should-cost); the verdict itself is unchanged.
  - **The supplier page's rupees above the range are now summed unrounded and rounded once**, as the supplier list and
    the Suppliers tab do (MU Arc: Rs 45,67,896 on both, was 45,67,891 on the page; a sum of per-row roundings). No row's
    figure, verdict or range changed.
  - The search also looks in the Fab group ("Fab-1784"). "Save this search" is not offered over no results. The
    selection bar shows the Gap Rs total on a phone (and metres from 420 px). A card's supplier, Fab group and chart
    button have 44 px targets; the supplier is coloured as a link in the list; a verdict's fair range sits on its own
    line; the supplier cards wrap "Its fabrics" under a long name; the ZLOI note and the "Fab group" label are 12 px; the
    Suppliers table fits at 1280 px. On a landscape phone the toolbar scrolls away (the list's header row alone stays)
    and the selection bar is 48 px.
- **Left for later packages:** the side panel on phones (it takes 64 px of an iPhone SE's 320); dragging columns to reorder
  does not work by touch (as before); a card shows the order month (the month its costing's rates are of), not the date of
  the last order, which Right cost's rows do not carry.

## Right cost (25 Nov, night, pull request 12)

`/rightcost`: every costing in one list page laid out after the company PLM list screens (design
tokens measured at 1366x768), asked for by GP on 25 Nov. Lists the 1,696 purchase-order costings and
the fabric list; "Against Range" is the brief's verdict on today's rates for every row (worked out in
the background, about 20 s, kept until the rate master changes). The "+" opens Cost a fabric in a
popup. Search, filters, saved searches, sort, list and card views, column chooser, selection bar,
detail pages with their own address, Library setup lists, light and dark. Status, Remarks, saved
searches and Library lists are kept in each browser (GP's choice). GP's answers to the questions are
in `docs/QUESTIONS_FOR_GP.md`. Two cold reviews; the second's findings were fixed after it and checked
in the browser by the build session, not by a third reviewer.

Known and left: Cost a fabric calls a purchase-order price a "quote" when one is opened from Right
cost; supplier names are cut short in the purchase-order data itself ("MU Ridgeway Mills Limite").

## Also in other notes and the history

Sections that mention this block's files (`rightcost-filters.js`, `rightcost-table.js`, `rightcost-list.js`):

- [Front-end split (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-split; GP approved)](FE-Shell.md#front-end-split-1-dec-2026-branch-claudesleepy-dirac-dknzrp-split-gp-approved) (FE-Shell)
