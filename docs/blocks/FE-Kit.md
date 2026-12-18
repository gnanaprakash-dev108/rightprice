# FE-Kit: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-kit). What every page shares: how figures, rupees, dates and percentages are written, tables, buttons, the empty and error state, the grey outline while a page comes, the date box, the requests to the server, the font.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Market prices like a trading app, stage 3 (17 Dec 2026, branch dash17; GP's request of 17 Dec 2026; not merged)

- uPlot 1.6.32 (MIT) copied into `web/vendor/uplot-1.6.32/` with its LICENSE, no mark on the chart (GP, 18 Dec 2026: replaced TradingView Lightweight Charts, whose logo made the charts hard to read); `web/pages/price-chart.js`: RP.priceChart (area line, ranges 1W 1M 3M 6M 1Y 5Y All, crosshair, last price's tag, resize; loaded when first drawn), RP.kit.sparkline, changePill, upDown; their look in common.css (`--rp-green-soft`).

Checked: ruff; check_server (BE-Notifications blocks: part market_today, notifications); check_browser market ("Market prices (GP 17 Dec 2026)"); blocks_check.

## Stage 1: no explanation text, the whole page, returns in brackets (17 Dec 2026, branch claude/project-thread-a0atyo; GP's 17 Dec 2026 plan "Market prices like a trading app", stage 1; not merged)

- `web/pages/common.js`: `savedLine` (the rates' saved line, Rate card and Calculation settings) reads only "Saved 15 Dec 2026, 12:39 AM" (and "by <name>" when known; `RP.kit.savedAt`); the version's change note is in Versions, beside the version in use (`li.inuse`), with the earlier versions for an admin. `RP.kit.cardHead(title, info)`: a card's heading with its words behind an ⓘ (Home, Quote uploads, Yarn forecast, New cost use it). `bracketNeg(v, write)` (global and `RP.kit`): a figure below 0 in brackets and red, `(46 m)`, `(11,960)`, never a minus sign (`.negfig` in common.css). An ⓘ is not printed.
- `web/pages/ag-table.js`: a list table fills its card's width (it hugged its columns): the room left over goes to the longest words column (`o.stretch`, else the capped words column whose words run longest), the others at their content's width; a narrower window gives the room back first; give-way (Right cost's Items) unchanged.
- Checked: plines_browser (the table fills its card), p2_browser (the saved line), check_browser's forecast part.

## Plain words on Right cost and New cost (16 Dec 2026, branch claude/plain-words; GP's "Stage 4"; not merged)

GP: "the build needs to be bridged to humans in a simple way without compromising the result". Only the words a person reads change: no stored value, API field, filter or saved-view key, upload template column, assistant answer or figure. web/pages/rightcost-table.js: the trust cell (Right cost's only) asks trustBadge for the plain words (Sure / Not sure). Checked: the browser checks of these blocks.

## "PPI is" dropped (16 Dec 2026, branch claude/newcost-elements; GP's card "Drop the setting, keep today"; not merged)

`web/pages/common.js` HINTS: the ⓘ of Settings no longer explains "PPI is" and "Finishing shrinkage".

## AG Grid's sortable headings plain (13 Dec 2026, GP's yes)

web/pages/grid.css: a sortable heading in AG Grid's tables (`.rpag .rpg-sh`) is a plain button, as in the plain table; it was the browser's grey box on every RP.grid table drawn by AG Grid. Look only.

## Phone text boxes at 16 px and 44 px taps (13 Dec 2026, branch look14-de, look review package D1-D2; GP approved)

- D1: on a phone or a touch screen (max-width 699.98 px, max-height 499.98 px, or pointer coarse) every text box, number box, search box, drop-down and text area shows its words at 16 px, plain and Web Awesome alike, so iOS Safari does not zoom in on a tap. Once, in common.css, over each page's own 12-15 px (`!important` on the font size only).
- D2: on a phone the two control heights (`--rp-btn-h`, `--rp-btn-h2`) are 44 px, so Web Awesome's controls and the shared buttons follow; the pages' own buttons (not a code or link in a line of words), tabs, chips, summaries, icon buttons, boxes and drop-downs are at least 44 px; menu rows 44 px. A computer keeps every size (screenshots compared).
- Checked: check_browser.py `look14_de` (in the package_e section): 16 px boxes and 44 px taps on Calculation settings, Bring in exchange rates and Right cost on an iPhone 13; the computer's boxes unchanged.

## Fixes after the cold review (13 Dec 2026, branch look14-b; not merged)

- A phone's chip row keeps 4 px above and below (with a matching negative margin, so nothing moves): a chip's focus ring is no longer clipped by the row's sideways scroll.
- Checked: checks/ordergroups_browser.py (the room on each chip row).

## Chip rows slide on a phone (13 Dec 2026, branch look14-b, look review package B; not merged)

- GP: the pill chips under the tab row wrapped to 2-3 rows on a phone; make them one row that slides sideways, like the tab
  row, with the picked chip in view.
- New `RP.kit.chipRow(el)` (web/pages/common.js) shares the tab row's code (`slideRow`): class `rp-chiprow`; on a phone
  (common.css) one row, sliding sideways, no scrollbar, the edge fades; the chip picked (`.on`, aria-pressed, aria-selected,
  aria-current) kept in view. A computer wraps as before.
- `slideRow` (tabRow too) now finds the picked item's place from its box (the row's own position: relative made the old
  offsetLeft sum off by the row's offset) and waits up to a second for a row made before its page is on screen.
- Checked: ordergroups_browser.py's new phone check (Purchases', Yarn forecast's, Yarn prices' chips).

## tabRow beside a page's main button (13 Dec 2026, branch claude/project-thread-uk0rgw, stage 1, PR 95)

- No change to `RP.kit.tabRow`: on a phone the row it makes now shares its line with the page's main button (FE-Shell's
  web/rightcost.css), sliding in the room left; check_browser's `TABROW_BTN` proves every tab reachable and the picked one in view.

## The cold review's fixes (13 Dec 2026, branch claude/project-thread-uk0rgw, stage 1; the cold review of stage 1; not merged)

- ag-table.js: the grids measured again once the fonts are in are held one per grid (by its slot, the latest drawing), grids gone from the page dropped, and one wait for the fonts at a time: the list no longer grows with every redraw.

Checked: check_browser 1b, 1c, market, phones.

## The new look (13 Dec 2026, branch look13-track2-market; GP's approval of the new look for the remaining pages, after the live review of 13 Dec 2026; not merged)

- `web/pages/wa-kit.js`: "textarea" added to the components loaded (Fabric cost ahead's fabric codes box). Nothing else in FE-Kit changed.

## Fixes on the pages already in the new look (13 Dec 2026, branch look13-track6-fixes; GP's four approved fixes)

- **web/pages/ag-table.js:** a list that asks for it (`grow: true` in RP.table's settings: Yarn prices and Order group,
  the two GP named) has its table box grow with all its rows (AG Grid's autoHeight layout, class rpag-grow): the page is the
  one scroll, no small scroll box inside it. Every other list keeps its box up to the screen's foot, as before. AG Grid's own scroll bars (an element
  beside the rows, room-taking on Windows) are now counted in the box's width and height and in the room for C26: they
  covered the last column (Yarn prices' Rs/kg "302", Order group's Avg Rs/m) and the last row (Suppliers). The columns are
  measured again once the fonts are in (Poppins swaps in late), and each measured width has 2 px more room for another
  machine's text widths.
- **web/pages/rightcost-table.js (RP.table):** `grow` passed to the table; the next-page watch on a growing box watches the
  page (its last row in view, the page's scroll heard in the window's capture phase), as on a phone.
- **web/pages/common.js:** RP.kit.byWho(address, name): who did something by name, the address in the hover (else the
  address). The rates' "Last saved ... by" line and its versions use it (rate card, Calculation settings).
- Pages it changes: every AG Grid list on a computer (the scroll bars counted, the columns measured again once the fonts
  are in: Right cost's list, Suppliers, Order, Order group, Fab library, Fab groups, Uploads, Yarn prices, the desk, the
  RP.grid lists); the box growing with its rows on Yarn prices and Order group only; Mill rate card, Calculation settings
  (byWho).
- Checked: local made-up data at 1366x800 with room-taking scroll bars and on an iPhone 13; the focused browser sections.

## AG Grid inside the one table, columns fitted to their content (12 Dec 2026, branch dec11-integration; GP's Dec 11 job, prompt part C15-C27, track 1's second step; not merged)

- **web/pages/ag-table.js (new, RP.ag):** draws a list's table with AG Grid Community 36.3.0 on a computer (C16: a phone
  keeps its cards). RP.table.grid (Right cost and every page on it: Suppliers, Purchase lines, Order group, Fab library,
  Fab groups, Uploads, Yarn prices, the desk) and RP.grid (grid.js) hand it their columns, rows, heads and cells. A
  page's own `<td>` (its classes, `data-col`, `button.code`, listeners, edit cells) is kept inside AG Grid's cell with
  `display: contents`, so each column's `can` and `cell` and the page files stay as they were.
- **Column fit (C20-C27):** each column measured with AG Grid's autosize (header and cells) every time the rows are
  drawn, keeping the widest seen (a later page or late figure never narrows it); the floor is the heading's longest word
  (headings on two lines at most); a words column capped at 240 px (a column's `cap` overrides; figures uncapped) with
  "…" and the whole text on hover; on Right cost's Items, when the columns are wider than the card, the capped words columns give way first,
  down to 160 px (C26). The box hugs its columns and its rows (up to the screen's foot). A width dragged by the reader
  is kept; Reset to default forgets the measured and dragged widths. A column dragged to another place saves the order.
- **Loading:** RP_WA.needGrid() loads AG Grid at once when a list asks (the grey outline meanwhile); if it cannot load
  (offline before a first visit) the list draws today's table.
- **Paging:** a further page's rows are added to the grid drawn (RP.ag.append), the rows shown and the scroll kept.
- **Speed:** the grid is kept between drawings of the same columns (a tick, a sort, figures coming in): only its rows and
  headings are brought up to date; in a new grid's first 1.5 s the page's own next drawings (not a click or a key) are
  gathered into one (300 ms). A page of more than 34 rows shows its first 24 rows, measured, then adds the rest at those
  widths ("drawn" once all are in). Columns are measured in one pass with the cells let out to their content (AG Grid's
  own autosize clones every cell); only words columns measure their rows' height; a width already right is not set
  again. check_browser 1c (6,000 rows): 4.0-4.5 s here on a busy machine, where today's table took 3.9-4.7 s; limit 4.5 s
  unchanged.
- **On paper:** every row printed, the box as tall as its rows, the pinned cells first.
- grid.css: AG Grid's table in the theme's colours (light and dark), the same row heights (40 px, head 46 px).
- Checks: checks/rp_ui.py reads both tables; check_browser.py and checks/*_browser.py read today's table and AG Grid's
  (`:is(tbody tr, .ag-row)`, `:is(thead th, .ag-header-cell)`, the pinned columns by AG Grid's pinned part). No check dropped.

## Dec 11 review: RP.kit.typedNumber, the one number rule for a typed figure (12 Dec 2026, branch dec11-t3-sheets; the lead's cold review; not merged)

A plain decimal, commas only as real grouping (Indian 1,23,456.50 or Western 123,456.50), else null: never "1,45", "0x10", "1e2" or Infinity. The server's twin is rules/rates.py typed_number. Used by the Rates and settings sheets (FE-Rates-Shared, FE-Rates-Settings).
## A yarn with no price yet after the cold review (12 Dec 2026, part K; track 6, branch dec11-t6-yarn; not merged)

`editTable` takes `opts.beforeSave(rows)`: a page's own question before a save (Yarn prices uses it).

## No finishing shrinkage on the warp (12 Dec 2026, GP; track 6, branch dec11-t6-yarn; not merged)

GP, 12 Dec 2026: no finishing shrinkage on the warp. Settings' hints (`web/pages/common.js`): Finishing shrinkage "Used only when PPI is says Greige ... Not the warp: its wastage holds the loss"; PPI is reworded to match. Checked: checks/p2_browser.py reads the new words.

## Web Awesome and AG Grid in, the theme, the shared pieces drawn with Web Awesome (12 Dec 2026, branch dec11-t1-step1; GP's Dec 11 job, prompt part C 1-14 and 17, track 1's first step; not merged)

- **Libraries, the app's own files:** web/vendor/webawesome-3.15.0/ (the release's dist-cdn as released, less react/, ssr/, types/,
  skills/, .ts/.json/.html and llms.txt; its LICENSE.md) and web/vendor/ag-grid-community-36.3.0/ (the minified script and its
  licence). No request to another site; the CSP header unchanged. AG Grid is loaded and used by nothing yet. Both load once the page has loaded and is idle (RP_WA.ready, RP_WA.grid): asked
  with the page, Web Awesome's ~125 module files and AG Grid's 1.9 MB held up Right cost's first draw of 6,000 rows by about a second.
- **web/pages/wa-kit.js (new, RP_WA):** sets Web Awesome's base path, registers its icon libraries "default" and "system" on
  same-origin SVGs in web/icons/wa/ (the app's own icons; Font Awesome Free's chevron, check, xmark, minus, circle-xmark, eye,
  eye-slash under CC BY 4.0, their licence comments kept), loads the components the shared pieces use, marks html.wa-ready, and
  hands the service worker every /vendor/ and /icons/ file it loaded (offline after one visit).
- **Theme (C6, C9):** every --wa-* the pieces read set from the --rp-* variables (light and dark follow the theme: wa-light /
  wa-dark on html); cards a border and a soft shadow; the picked tab underlined in aqua with #0a777b words; primary buttons aqua
  with navy words (--rp-primary); verdict pills soft.
- **Shared pieces (C11):** RP.kit's showTip / hideTip (wa-tooltip on a hidden anchor at x, y) and infoBtn's pop-up (wa-tooltip on
  its button), same names and arguments; until the components are in, or where they fail, today's markup. Phone: form boxes 16 px.
- **Uploaded by (H11):** Right cost's columns may carry need (a permission): colOrder leaves such a column out for anyone without
  it (the list and the Columns panel).
- Checked: node --check, ruff, blocks_check; the browser shards (see CHECKS); check 12's new checks (smoke and look_c12).

## Look v2 frame pass: the leftovers between the shared files and the pages (10 Dec 2026, branch look-frame; GP's "Look v2" in CLAUDE.md rule 5, after the cold UI/UX review; not merged)

- **One left edge:** one shared rule, `.main .pgbox > .pg { padding-left: 0; padding-right: 0 }` (web/pages/common.css): a page in the
  shell adds no side inset of its own, so the title, tabs, toolbar and cards start at the shell's gutter (72 px on a computer, 12 on a
  phone); a page in a popup keeps its inset. The per-page workarounds (Yarn prices, Yarn forecast, Bring in prices, Rates and settings)
  are gone.
- **Coming soon tabs:** one look for every tab not built yet (`.tabs .tab.soon`: Right cost's Group items, Cotton forecast, Exchange
  rate forecast): lighter than a tab you can open (it was darker), never lit, the help cursor; it was FE-RightCost-Shared's and the shell's.
- **Offline:** a table (RP.table and RP.grid) whose list fails while the browser is offline says "You're offline: this list shows when
  you're back online" (no "the server refused a filter", no Clear filters) and asks again by itself once back online. Other errors as before.
- `RP.kit.infoBtn(parts, label)`: an optional name for the ⓘ ("About <the section>"); "About this page" when none.
- Create cost checks' rules moved to its own file (FE-Rates-CostChecks). On a phone a form's boxes and a file's Choose button are 44 px;
  a list's cards inside a page's card are rows with a line between (no card in a card: Yarn forecast).

Checked: blocks_check ALL OK, ruff, node --check; check_browser (RIGHTPRICE_CHECK_BLOCKS=FE-Shell,FE-Kit, three shards), with section 1's new checks "Look v2 frame pass:" (one left edge, Purchases' one tab row, the offline wording).

## Look v2, step 1: one type scale, one shape, the frame's pieces (10 Dec 2026, branch look-step1; GP's "Look v2" in CLAUDE.md rule 5, after the cold UI/UX review; not merged)

`web/pages/common.css`, the variables every page and the shell now take their look from (light and dark):
- **Type scale:** `--rp-fs-title` 24 px (22 on a phone) / `--rp-lh-title` 32 px / `--rp-fw-title` 600 / `--rp-ls-title` -0.01em;
  `--rp-fs-section` 16 px (18 on a phone), 600; `--rp-fs-body` 14/20 (15/22 on a phone); `--rp-fs-label` 12 px, 500, colour
  `--rp-label` (muted ink), sentence case; `--rp-fs-caption` 12 px; `--rp-fs-key` (the key figure, money tiles) 28/34 at 600,
  `clamp(22px, 7vw, 28px)` so it fits a narrow phone. Line heights are ratios, so text inside keeps its own. No 800 weight,
  nothing under 12 px. Figures in tables, tiles and counts use tabular figures.
- **Shape:** `--rp-radius-card` 12 px (cards, tables' boxes, the toolbar), `--rp-radius-ctl` 8 px (buttons, boxes, drop-downs,
  tabs); `--rp-btn-h` 36 px (a primary or filled button, New cost), `--rp-btn-h2` 32 px (every other button). Cards have a 1 px
  border and no shadow (`--rp-shadow` is none); popups and menus take `--rp-shadow-pop`.
- **Colour:** `--rp-red` is the one red for money (#c8442c and #c02b2b were two; `--rp-above` now names it), `--rp-green` the
  one green (#12703a, 5.4:1 on the page; dark #4ade80); `--rp-chart-1` aqua, `--rp-chart-2` navy (a light slate in dark),
  `--rp-chart-3` a warm tone, for the charts; checkboxes, radios and sliders are aqua (`accent-color`) everywhere; the side
  panel's own `--rp-rail` (one step lighter than the page in dark) and `--rp-rail-edge`.
- The page box (`.pg`): body, headings, labels, table headers (sentence case, 12/500), tiles (`.stat`), fields, buttons,
  notices and the line chart (`--rp-chart-1`, was browser blue) on these variables.

`web/pages/common.js`, the frame's pieces, for step 2's builders to put on each page in place of the page's own copy:
- `RP.kit.crumb(...parts)`: the one breadcrumb, Home's icon then each part (words, `[words, "#address"]` for a link, or a
  node), " › " with a space each side (`.crumb-sep`). The shell's frame uses it.
- `RP.kit.titleRow(title, ...info)`: the one title row (`.headrow` with `h1.title`), the ⓘ beside the title when `info` is
  given (the words behind it; rule 5: one line on the page at most).
- `RP.kit.tabRow(el)`: makes a `.tabs` element the one tab row: on a phone it slides sideways, keeps the tab picked (`.on` or
  `aria-selected="true"`) in view, and fades the edge with more tabs beyond it (`.rp-tabrow.fade-l` / `.fade-r`).
- `RP.kit.CHART` (the three variables' names) and `RP.kit.chartColor(i)` (their values now, light or dark), for a page's
  chart drawn in script.

Checked: blocks_check ALL OK, ruff, node --check; check_browser (RIGHTPRICE_CHECK_BLOCKS=FE-Shell,FE-Kit, three shards),
with the side panel's check (section package_e, "IA v3 C10 ...": no 800 weight on Home or Right cost, nothing under 12 px on
Home) and the phone bar's.

## Two saves of the rates at once: one refused, no change lost (10 Dec 2026, improvement round track 1; not merged)

`editTable` sends `base_version` (the rate_version its table was read at) with its save; a 409 shows the server's words in the table's message (marked data-stale) and every typed figure stays in its box. In parts mode it gives `base` to the chip's one Save (FE-Rates-Shared).

Checked: check_server's part "rates" (checks/rate_conflict_checks.py: two saves from the same version give one success and one 409 with the first change kept, also inside the write itself; a stale cotton price refused; six requests after a change read the rate master once), check_browser's section "rates" (checks/rate_conflict_browser.py: the 409 shown on a Rate card chip, every typed figure kept, nothing saved).

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

`web/pages/common.js`: the one copy of how a date and a time are written: `day` ("09 Dec 26"; a day alone is never moved, a time is said as its day in India), `when` ("09 Dec 26 9:05 PM", the Uploads page's style GP accepted), `todayIso` (India's today, for date boxes and month boxes' max), `dayIso`. `words` writes an ISO day in a note the same way; the table's sort key reads "09 Dec 26" and "09 Dec 26 9:05 PM" too. Every page that wrote its own date now calls these. Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## IA v3, part G: Right cost (9 Dec 2026, branch claude/peaceful-gates-22pf80-t5-rightcost; GP's spec docs/specs/ia-v3.md part G and answers 2, 3, 6, 7, 11-14, 17, 18, 41; not merged)

Hooks for Right cost's two views (part G): each view's own column choices (`rcColKey`), a view's own cells (`c.cell`) and headers (`rcHead`), a column kept while its figures come (`c.keep`), the table's class per view (`rcTableClass`); a phone freezes the Costing view's Fabric column as it freezes the code. `common.css`: the 8 cost groups' colours `--rp-cg0` … `--rp-cg7`, light and dark. Checked: check_browser 1b, g-rc.

## IA v3 part F's screens: figure helpers for a mill's card (9 Dec 2026, branch claude/peaceful-gates-22pf80-t4-screens; CLAUDE.md rule 5, number helpers live once; not merged)

`RP.kit.sameFigure(a, b)` (a figure as typed, thousands commas dropped as the server drops them, the same as another) and
`RP.kit.signedFigure(col, v)` (a difference with its sign, in the column's own way), used by the Rate card's mill view
(FE-Rates-RateCard). `api()`'s error now carries the answer's `status`, so a page can tell a stale save (409) from a failure;
the message is as before. Checked: check_browser millcards, rates.

## IA v3 part H: no Export without a download (9 Dec 2026, branch claude/peaceful-gates-22pf80-t6-screens; GP's spec docs/specs/ia-v3.md part H; not merged)

RP.table on the server's rows offered Export even when the page gave no download address (`cfg.download`), and the click
failed. Now Export shows only with a download (or `cfg.exportShown`); the Uploads page (FE-Uploads) has none. No other page
changes: every other server list has its download. Checked: check_browser uploads.

## IA v3 part E, Rates and settings (9 Dec 2026, branch claude/peaceful-gates-22pf80-t3-rates; GP's spec docs/specs/ia-v3.md part E and the check round's answers; not merged)

Rates and settings (IA v3 part E, track 3): `RP.kit.tabbed` is gone (its pages draw their chips through FE-Rates-Shared); `savedLine` and `allowanceHints` are given out; `editTable(t, sheet, done, { parts: true })` gives a table's inputs without a Save of its own, for a chip's one Save. Nothing else changed.

## IA v3, track 1: the new look's colours and Poppins (9 Dec 2026, branch claude/peaceful-gates-22pf80-t1-shell; GP's spec docs/specs/ia-v3.md part C; not merged)

Every colour is a variable here (`--rp-*` in web/pages/common.css), light and dark: page Cloud Dancer #f2f0eb, accent Aqua
Splash #2bb9bd, ink navy #0f172a; a link is #0a777b on the light page and aqua in dark (Q9). The shell's and the pages'
roles (`--bg`, `--panel`, `--link`, ...) are set from them. Words on the page, on the navy panel and on aqua are 4.5:1 or
more. Poppins 400, 500, 600 and 700 (Latin and Latin Extended) is served by the app (web/fonts/, with its OFL licence);
Manrope is gone. No request goes to Google's fonts.

## Number helpers in one place (7 Dec 2026, branch claude/page-styles-179666801320071; GP's rule "number helpers live once"; not merged)

`paisa`, `isFirm`, `rsShort` and `lakh` moved as they were from `web/pages/purchases-shared.js` (FE-Purchases-Shared) to
`web/pages/common.js`: global as before (Right cost's pages and the supplier pages call them by name) and in `RP.kit`. They
use the shell's `n0`, `h` and `phone` when they run (common.js loads before every file that calls them). Nothing on screen
changed.

## One block per page (7 Dec 2026, branch split-rc; GP's decision "one block per page"; not merged)

GP: each page its own front-end block. `web/pages/rightcost-table.js` (RP.table, the one table design of every list page) is listed here now (it was FE-RightCost-List's); the file is unchanged.

## Part F3-B, the table tool on the small lists (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

GP's decision (4 Dec 2026): the small lists get the same table tool as the big ones, so every list looks and works the same. RP.grid has a local mode (`local: { rows }`): the rows read once from the page's own answer, then sorted, filtered and searched in the browser (the search as it is typed), every row shown at once, no request for any of it and no paging; a column's `value` is what it sorts, searches and exports by; `export: { url, method, name }` posts what the table shows (the rows the search and filters keep, in their order, the columns shown in theirs, a column of buttons left out) to the list's own page's download address. `onRow` (a row or card that opens something) and `rowClass`. `RP.kit.dataGrid` is dataTable's list in the shared table. And the fourth review of F3-A: keys aimed at a control (a box, a drop-down, a button, a link, a sheet), a wheel over a box, a drop-down or a sheet (a wheel over a button still scrolls the list under it), and a swipe towards the start ask for no page; times by performance.now(); a further page answered from the offline copy (X-RP-Saved) is refused with Try again (asked with cache: no-store); a refusal's detail given as a list (a 422) is said in words, never [object Object]. Checked: check_browser section f3b.

The first cold review of F3-B: a local list's drop-down filter compares the row's own field of the same id (a test of its own where that is not the value), never the words a column shows for it (the desk's "Agreed at Rs …" kept nothing under Status: Agreed); a saved filter value the drop-down no longer offers is dropped when the rows are read, so nothing filters unseen behind "…: all"; a column may give `sortBy`, and a figure keeps before a word in a sort either way (blanks last). RP.kit.dataGrid sorts each cell by RP.kit.sortKey (a day or a month said in words or as ISO in time order; a figure said in words, with U+2212, Indian grouping, a sign or a range after it, by its number; a dash as blank), takes `ids` (the columns' own, where their places can change), and its phone cards leave off the columns hidden (at first, or under Columns…): RP.grid's card gets the columns shown.

## Part F3-A, the third cold review and the runs of 9acddcd (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

RP.grid: one input of the reader's (a wheel, a swipe, a key) asks for one page at most: a page needs an input made after the one that asked for the last (on a phone a single scroll ran on and asked for every page); a wheel, swipe or key towards the end with the end already in view asks too. A further page that fails keeps the rows shown and says so where the next page goes, with Try again for that page only. Checked: check_browser section f3 (one scroll: [2 requests, 200 rows] on a computer and an iPhone 13; the third page failing once, then Try again).

## Part F3-A, the second cold review of 3239262..0be19ab (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

RP.grid: only the reader's own scroll (a wheel, a touch, a key or a pointer just before it) can ask for the next page, never a scroll the page makes (a redraw putting the scroll back), each at most one page; once a page has come the end is looked at again (still in view after their scroll: the next). A page added under the rows counts as drawn, so the page drawing itself around the table no longer draws it again. `g.refresh()` asks for the rows shown in one request (up to 500). Checked: check_browser section f3 (the first row's element survives the next page; a scroll made by the page asks nothing).

## Part F3-A, the cold review of 3239262 (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

RP.grid: the next page comes only when the reader scrolls to the end of the rows (the last row watched inside the table's own scroll box on a computer, the page on a phone) and only after a scroll of theirs since the last page; before, the end was watched in the page while the table scrolled in its own box, so every page was asked for by itself. A further page is added under the rows shown (nothing redrawn, the scroll kept); a page drawn again around the table keeps the table's scroll; `g.refresh()` asks again in place. The kept filters are texts only (a damaged value cannot be sent); when the server refuses the list with a search or a filter on, "Clear filters" is offered. Checked: check_browser section f3 (a page left alone asks once; a scroll to the end asks once more).

## Part F3-A, one table tool on the big lists (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

GP's decision: grow Right cost's table into one shared table tool and use it on the five big lists (Right cost's list, the Supplier list, the Fab groups, Purchase lines, the Fab library). No figure, rule or permission changed; the desktop side panel is as it was. New `web/pages/grid.js` and `web/pages/grid.css`: `RP.grid(opts)`, the one table tool. A heading sorts (aria-sort), done by the list's source (the server, for the big lists); the page's search and its filters sit in the table's toolbar; Columns… shows, hides and orders the columns (the pinned first column stays first; arrows as well as dragging; Reset to default); Export gives CSV or Excel AS SHOWN from the page's own download address (every row the search and filters keep, sorted as shown, the columns shown in their order); a phone shows cards, with sort, filters, Rows (cards or table), Columns and Export in a Sort and filter sheet; the rows come a page at a time (offset and limit; Show the next 100, and on by themselves near the end). The view is kept in this browser under `rp-grid:<page>:v1` (columns, order, sort, filters, a phone's cards or table); a damaged or older value is dropped silently for the page's default. A source is `{ load(query) }`: `RP.grid.server(url, ...)` for the big lists; a list held in the browser plugs its own load in, nothing else changes (for the later part on the small lists). Shared pieces: `RP.grid.saved`, `RP.grid.picker`, `RP.grid.exportButton`, `RP.grid.save`. Checked: check_browser section f3; check_server suite (`front_end_calls`).

## Part P2, the review of 3394deb (4 Dec 2026, PR 62, branch claude/sleepy-dirac-dknzrp-p2; not merged)

`bandBar` says "band still being worked out" when a mill's band waits for its rows' ranges; its tooltip says the band is weighted as the gap is. Checked: check_browser section p2.

## Part P2, the gap study's rows 7 to 16 (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-p2; not merged)

`RP.kit.bandBar(x, span)`: a mill's average gap against its own band as a bar about 0, with the words beside it (the Supplier list, Home). `tabbed()` shows who last saved the rates and, for an admin, the earlier versions with Go back; and the allowance hints under their tables. Checked: check_browser section p2.

## UI package D: plain words, one style, Create cost's checks (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-uiD)

From the cold reviews of 30 Nov (desktop and phone) on GP's data. **No costing number, rate, route or range changed; the
rate master's data is not edited.** Package B (pull request 41, not merged when this was built) touches some of the same
pages: merge main again after it lands.
- **Side panel, its menu entries only (GP, 30 Nov):** a rail item "Purchases" (box icon; a flyout like Prices: Purchase
  files, Purchase lines, Fab library, Fab groups; hidden for a role with none of them; the account menu keeps them too);
  under Prices "Exchange rates" (Market prices) and "Yarn forecast" and "Budget" (a group "Forecast and budget"); the
  eight setup lists kept in a browser (Rating scale types, Rating scales, Cost sheet types, Material cost configuration,
  Seasonal exchange rates, Payment terms, Delivery terms, Sample type) hidden from the Prices menu, their pages and code
  kept, with "Show unused setup lists" at its foot for an admin (`page:users`; everyone while permissions are off). The
  rail lights Purchases on Purchase files, Purchase lines, the Fab library, Fab groups and a Fab group (was Right cost or
  nothing), Prices on Yarn forecast, Budget and Exchange rates; Users and roles lights none (on a phone the avatar, as C).
  The look is untouched: one rule added (`.rail .item[hidden]`); on a phone on its side (under 500 px high) the folded
  rail's head and gaps are a few px tighter (`web/phone.css`) so the fourth item and the avatar stay on screen. Desktop screenshots at 1440 x 900, folded, open, the
  Prices flyout (folded and open panel) and the account menu, light and dark, before and after: the only pixels that
  differ are the new Purchases item and the Prices flyout's entries.
- **Wording:** process words gone from the screens (GP's decisions and dates, "pilot slab", "(not used: the quantity band
  is)", "plm_extract.py", "Stage 2"); Users and roles says in plain words that it is switched off, with the app setting
  and docs/AZURE_DEPLOY.md behind "Details for an admin" (and with permissions off it no longer asks the server, so no 403
  in the console). Method prose folds under "How this is worked out" (`RP.kit.how`, `RPPhone.how`; `pageHead(title,
  lead, ...method)`): the Dashboard (one line, then each panel its own one-line lead and fold), Fab groups, Purchase lines,
  Purchase files (its long rules paragraph a fold of its own), Yarn forecast, Budget, Pilot results (the "as run" note
  rewritten in plain words). On a phone the lead and the fold sit behind C's "About this page". The rate Basis "V1
  workbook" is shown as "First costing workbook" (the value itself unchanged).
- **"Usual range" gone outside Right cost:** "range against should-cost" (the verdict's band) in the assistant's tool
  descriptions and answers (`mcp_server.py`; the JSON keys `usual_range_per_m` and `top_of_usual_range_per_m` are kept),
  the e-mail drafts' reasons, the quote alerts, Create cost's brief, Bulk upload, the pack, the Dashboard, Right cost's
  download header. Nothing worked out differently.
- **Create cost:** a message under each typed figure out of range (README, "Create cost: what may be typed"), the box
  marked, the list of what to put right where the cost would be; the cost waits. One quantity control said plainly
  ("Order quantity is charged once. This costing uses the order size …" / "… the quantity band …"; the band's first
  choice reads "Not chosen (use the order size)"); the costing is unchanged (the order size slab still adds its overhead
  when no band is chosen, so it is not labelled "for comparison only"). A printed fabric's pattern starts as Print (all
  pattern uplifts are 0 today, so no figure moves). Yarns listed by count (also the Dashboard's what-if). Zero groups and
  lines that do not apply (Yarn dyeing on a piece-dyed cloth) are hidden unless "Lines at zero" is ticked. "Paid for
  similar cloth" (read only): `GET /api/groups/similar` (`rules/fab_groups.similar`, permission page:cost)
  matches the construction to Fab groups (content, route, weave, counts, EPI, PPI, width within an inch, any finish).
- **Purchase lines** opens on the lines that count (`counts=counts`: domestic bulk per metre, priced), a line above the
  list says so, "All lines" is `#purchase-lines/all`. The price popup closing with the address (C) was verified.
- **One style:** `<html lang="en-IN">`; the pages' tables (`cellText`) write Rs a metre with 2 decimals, % with 1, metres
  with none, Indian grouping, "−", and ISO dates as "23 Nov 2026" (the yarn master's dates, the cotton table); the Log tab
  "23 Nov 2026, 14:05"; a purchase file's dates; `common.inr` on the server.
- **Polish:** "Image" column is "Route tag"; New cost stays at the right of the tabs on every page; crumbs: Dashboard
  "⌂ › Dashboard", purchase pages "⌂ › Purchases › …"; Dashboard panel 1's headers stay in view; the chart's line labels
  16 px apart; the cotton trend flags a price older than 60 days; an empty negotiation pack and an empty Budget say so
  without a 400 (`empty_ok` on `/api/pack`, asked by the pack's page only).
- **Contrast:** panel 2's labels black or white by colour (all ≥ 4.5:1), route tags darker (white text ≥ 5.2:1), Right
  cost's title caret `--muted`.
- **For GP (superseded by his decisions below):** the near-duplicate weaves were first shown once automatically; GP chose
  merge suggestions he decides instead (G1), the knit hidden (G2) and editable limits (G3).
- **Checks:** `check_browser.py` section 5 (`package_d`): the menu entries and the lit item on every page, the crumbs,
  Create cost's messages and the cost again after them, the quantity wording and the weave list, Print's pattern,
  Purchase lines' default and All lines, figures and dates on eight pages, the Dashboard's folds, contrast and sticky
  headers, Budget with nothing chosen, the phone's About fold. `check_server.py` `package_d_checks`: the weaves shown
  once cost the same on every route, similar cloth, the empty pack, `inr`, "usual range" and process words gone.
  Package C's phone checks now expect Purchases lit on the purchase history's pages. The offline line says only
  "You're offline" on a new page until that page shows a kept answer (`web/offline.js`, found by C's offline check).
- **After the cold review of f733785 ("not yet: wording left on four screens"), with GP's three decisions of 30 Nov:**
  - **G1, weave merge suggestions** (`rules/choices.py`, `web/pages/costchecks.js`, `#cost-checks`, reached from Prices ›
    Calculation settings, admin and rates editor only: `do:edit_rates`; Prices lit, not a tab). Each suspected pair (GP's
    named ones and the ones the matching finds: spelling evened out, "twill" dropped beside herringbone or broken) with
    what the two cost on every route (the example fabric, only the weave changed: all 17 pairs cost the same today, as
    the costing reads only the weave group) and Keep separate / Merge (choose the name that stays). A merge only changes
    Create cost's drop-down: the merged name is no longer offered and a fabric opened with it is costed as the kept name,
    said on the step. The automatic "shown once" grouping is gone: nothing is merged until decided. The rate master is
    never changed.
  - **G2:** "Rib Seamless Tubular" is not offered in Create cost (`rules/choices.NOT_WOVEN`); the rate master keeps it.
  - **G3, Create cost's limits** editable on the same page (EPI, PPI, finished width, reed space, yarn count in Ne, quote,
    quantity, extra charge, weaving override), the earlier values as defaults; Create cost reads them with the lists
    (`/api/meta` `cost_limits`, `weave_merged`, `weave_hidden`).
  - **Storage (since the merge with package B, 30 Nov):** every decision is one of the app's own settings in B's store
    (`app_setting` and its record `app_setting_change`, `db/010_app_settings.sql`; `app_settings.json` on the files):
    `weave_pair:<a>|<b>` holds {decision, keep}, `cost_limit:<field>` holds [lowest, highest]; who and when are kept by
    the store, and an undo sets it back to none (the pair not decided, the limit its default), the record keeping both.
    Package D's own table (`db/011_ui_choices.sql`, `ui_choice`, `ui_choices.json`) was dropped before it reached main:
    no duplicate table. The move to a database and the write-out are B's.
  - **Assistant:** `create_cost_checks`, `decide_weave_pair`, `set_create_cost_limit`, `undo_create_cost_check`
    (`mcp_server.py`), each mirroring its address, recorded as "AI assistant".
  - **Wording:** Yarn forecast's sources ("Off: not yet approved for use", no initials, "the market file in hand", dates
    "29 Nov 2026", plain words for MAPE and the baseline with the term in a tooltip, the rule reworded); Rate tables'
    Basis in words (display only: "Set from past purchases (23 Nov 2026)", "Checked against past purchases (…)", "First
    costing workbook"), also in Edit, where an ISO date is shown and typed as dd/mm/yyyy (the values saved are unchanged
    unless edited); Calculation settings and the Mill rate card's notes without "V1"; the app's switch row ("Blend yarn
    placeholders added") under "Details for an admin"; Purchase files: the bundled file offered only while the history is
    empty, "letters of intent (ZLOI)" then "letters of intent"; Pilot results in plain words, crumb "Dashboard › Pilot
    results"; "· rate not yet sourced" for a placeholder yarn; "rows marked not yet dyed (NYD)" on Bulk upload; the cotton
    source without the file name.
  - **Dates:** `RP.kit.dateBox`: dd/mm/yyyy typed whatever the browser's language, with a calendar button (Cotton prices
    › Add, the Negotiation tab). Month boxes (`type=month`) are left as the browser draws them.
  - **Purchase lines vs Purchase files:** the two counted different things: "counts" on Purchase lines took every line not
    removed (23,778: ZLOI's 8,100 and one price held to check in SAP included), Purchase files the lines that count in
    figures (15,677). Purchase lines' "counts" now leaves out ZLOI and held prices (`rules/purchase_lines.py`), each
    line's "Counts" says why not; both are labelled "Purchase lines that count".
  - **Smaller:** the Prices strip follows the side panel's order and wraps (no tab past the edge); inactive tabs at 4.5:1
    or more (`--muted`); Users and roles lights the account's entry on a computer too (the same outline as C's phone);
    "Paid for similar cloth" with nothing bought in the period is one sentence naming the groups; a yarn-dyed pattern
    becomes Print when the route turns Printed; the order size slab "1,000 to 3,000 m" is shown as "1,000 to 2,999 m" in
    Create cost and the Dashboard (an order of exactly 3,000 m is "3,000 m and above", as the purchase orders are put in a
    slab; the costing and the rate master's names are unchanged).
  - **Checks:** `check_server.py` `package_d_checks` (the pairs and their costs, a merge and a limit and their undo through
    the store, refusals), `build()`/`dump()` carry decisions through the move to a database and the write-out; the
    assistant's four tools beside their routes. `check_browser.py` section 5: the page, a merge and a limit reaching
    Create cost and undone, both names of an undecided pair offered, the knit hidden, the review's wording on Rate tables,
    Calculation settings, the Mill rate card, Purchase files, Pilot results and the forecast's tabs, the two counts
    alike, the account lit, the tab contrast and strip, the date box.
- **After the second cold review of bae3d61 ("merge after small text work"):** one display function for a rate's Basis
  (`RP.kit.plainBasis`) in every table, its hover title and Edit (Pilot results' "Current basis" too); one for the
  order size slabs (`RP.kit.sizeLabel`: "1,000 to 2,999 m") in Create cost, the Dashboard, Calculation settings, Pilot
  results and Right cost (column, filters, chips, a fabric's page); "letters of intent (ZLOI)" at the first mention on a
  page, then "letters of intent" (Pilot results, Yarn prices, Purchase files, Purchase lines, the Fab group pages; the
  SAP type cell keeps ZLOI); the PLM extract is "the fabric list that came with RightPrice"; Users and roles' admin
  details as steps, the setting's name in a code box, no file path; the weave record "(not signed in)" off Azure, and
  "Decided" open; the 8,100 on Purchase files is the letters of intent in force (Purchase lines' order-type filter
  counts all 12,288 stored, 4,188 of them deleted, blocked, imported or not per metre), said on the tile; the date and
  month formats of uploads in plain words first; the forecast's sources as named links; the Purchases flyout titled
  "Purchases" and the account menu's purchase history in its order. `check_browser.py` scans every page (its table
  tabs, folds and hover titles) for the jargon list.
- **Not yet seen by GP or a cold reviewer** (rule 7).

## Also in other notes and the history

Sections that mention this block's files (`common.css`, `fonts.css`, `fonts`):

- [UI package C: phones and offline (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-uiC)](FE-Shell.md#ui-package-c-phones-and-offline-30-nov-2026-branch-claudesleepy-dirac-dknzrp-uic) (FE-Shell)
- [Architecture since 26 Nov (read before touching the front end)](FE-Shell.md#architecture-since-26-nov-read-before-touching-the-front-end) (FE-Shell)
- [GitHub's checks side by side (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-ci; GP approved)](CHECKS.md#githubs-checks-side-by-side-1-dec-2026-branch-claudesleepy-dirac-dknzrp-ci-gp-approved) (CHECKS)
