# FE-Market-YarnForecast: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-market-yarnforecast). Prices > Yarn forecast (its sources, our mills' prices, the report, its settings); Budget until 7 Dec 2026 (now FE-Market-CostAhead).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## No explanation text (17 Dec 2026, branch claude/project-thread-a0atyo; GP's 17 Dec 2026 plan "Market prices like a trading app", stage 1; not merged)

A yarn's method, why, and what it rests on are behind the ⓘ beside the card's heading (RP.kit.cardHead), as is "Click a row to see it above".

## Names, not e-mails, track 14 package C (13 Dec 2026, branch look14-c; GP approved, with the server change; not merged)

The forecast's "Why: …, <who>" line and Settings › Changes made's Who: the name, the e-mail in its hover (RP.kit.byWho). Changes made is drawn with RP.grid directly (dataGrid's columns, id, export and phone card as before) so its Who cell can hold the hover; after the review its phone card keeps the "Who: / Setting: / Now:" labels and leaves out the columns hidden in Columns, and Now is a wide column. Checked: screenshots. Look only on the pages: no figure, rate or costing rule changed.

## Its own title; chips in one row on a phone (13 Dec 2026, branch look14-b, look review package B; not merged)

- GP: the page was titled "Yarn prices"; it is now "Yarn forecast" (FE-Shell's CONFIG.sections), crumb Market prices › Yarn
  forecast. Its chips (Forecast · Fabric cost ahead · ...) go through `RP.kit.chipRow`: one sliding row on a phone.

## The cold review's fixes (13 Dec 2026, branch claude/project-thread-uk0rgw, stage 1; the cold review of stage 1; not merged)

- Screen readers: the yarn, each fibre's scope and price site, the spinner, the price site of Bring in's rows and Add a fibre carry their label attribute; a source's switch is named by its source ("World Bank Pink Sheet, monthly prices: On"). Web Awesome's labels visually hidden in the flow (never absolute: no second scroll), the look unchanged.

Checked: check_browser 2-forecast (names read by role, no second scroll).

## The new look (13 Dec 2026, branch look13-track2-market; GP's approval of the new look for the remaining pages, after the live review of 13 Dec 2026; not merged)

- The chips Forecast · Fabric cost ahead · How well it predicted the past · Settings drawn as Purchases' second-level chips (Order · Order group), under the area's one tab row; they still change the address.
- "No better than today's price: shown flat" said once (the card's heading) with one plain line under it; the tiles ahead say their month and "flat: today's rate" (a month beyond the forecast's reach says why); the 12 months' heading no longer repeats it. With no series: "Data through: No series" once, and the line under the heading names the scope only.
- Web Awesome's controls: the yarn picker, the scope, site and spinner selects (wa-select), the sources' switches (wa-switch), Add a fibre (wa-input), every button (wa-button). Price sites' boxes stay plain (a sheet).
- The plain tables (tested on past prices, the 12 months ahead, Settings' tables) hug their columns and the page scrolls (no box of their own).
- Not done (a shared or server change, asked of GP): "Why: new data, <e-mail>" still shows the e-mail (the server sends no name); the list tables (AG Grid) keep their own scroll box below the screen's height (FE-Kit's ag-table.js).

Checked: check_browser (RIGHTPRICE_CHECK_BLOCKS of the Market blocks), the flat check now proves the label is said once and the tiles say flat; screenshots desktop and iPhone 13.

## Look v2 frame pass: the leftovers between the shared files and the pages (10 Dec 2026, branch look-frame; GP's "Look v2" in CLAUDE.md rule 5, after the cold UI/UX review; not merged)

- Its one-left-edge workaround is gone (FE-Kit's shared rule). On a phone its lists' cards inside a card are rows (FE-Kit).

Checked: blocks_check ALL OK, ruff, node --check; check_browser (RIGHTPRICE_CHECK_BLOCKS=FE-Shell,FE-Kit, three shards), with section 1's new checks "Look v2 frame pass:" (one left edge, Purchases' one tab row, the offline wording).

## Look v2, step 2: Market prices (10 Dec 2026, branch look-g2; GP's approval after the cold UI/UX review; not merged)

No explanation paragraph on the page: the empty state's paragraph, the chart's caption, the backtest's rule, the months-ahead rule, the report's rule and Settings' note, scopes, today's-rates, price-sites and spinner paragraphs moved behind the ⓘ beside the title (the text unchanged; the four card paragraphs start with their card's name there). The forecast chart in the palette: history aqua (`--chart-1`, else `--rp-aqua`), forecast ink navy (`--chart-2`, else the text colour, so it reads in dark). One left edge with the title. Add as a price site's data is no card inside Bring in prices' review card. On a phone: the source switches and a price site's remove at 44 px, Price sites one card per site. Checked: blocks_check ALL OK, ruff, node --check, check_browser for the Market blocks; screenshots before and after at 1440 and on an iPhone 13 (made-up data).

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

Every date and time on this page now goes through FE-Kit's `RP.kit.day` ("09 Dec 26") or `RP.kit.when` ("09 Dec 26 9:05 PM"), India time whatever the device's zone; a time kept without a zone is UTC. The month box stops at India's month. Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## IA v3 part D, Market prices (9 Dec 2026, branch claude/peaceful-gates-22pf80-t2-market; docs/specs/ia-v3.md D1-D11, picture 02, check round 36; not merged)

Yarn forecast's chips: Forecast, Fabric cost ahead, How well it predicted the past, Settings; Data sources and Our mills' prices moved to Bring in prices (FE-Market-BringIn). The explanation behind the ⓘ beside the title. Checked: check_browser market (old addresses), 2-forecast.

## One block per page (7 Dec 2026, branch split-prc; GP: "one block per page"; not merged)

Budget moved out to its own block, FE-Budget (`web/pages/budget.js`, `web/pages/budget.css`), as is; the helpers both use (exp, sgn, err, note, stat) to `web/pages/forecast-shared.js` (FE-Prices-Shared).

## Repo clean-up, PR 69 review (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "Repo clean-up"; not merged)

`web/pages/forecast.js`: a notice on the Yarn forecast page when the data would pick another spinner for the cotton
forecasts than the one kept; Settings has "Spinner for the cotton forecasts" (a choice among the spinners the data holds).

## Part F3-B, the table tool on the small lists (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

Yarn forecast's lists in the shared table, held in the browser (`RP.kit.dataGrid`): every yarn (a click shows it above, as before), the readings, the series and figures read, our mills' and the price sites' prices (a click removes one, as before; the number column hidden at first), today's rates from the scope, the changes made, the report's lists, and Budget's fabrics and those not costed; Export as shown on `POST /api/lists/forecast/download`. Left as they are: a yarn's 12 months ahead (one yarn's fixed schedule), its backtest (the methods side by side), the series it could rest on (a few, with why), and the forms (prices to add, sources, fibres, price sites, rows brought in). Checked: check_browser sections f3b and 2-forecast (a phone's typed price found in its card).

No section of the old PROGRESS.md was about this block alone. Its history is in the sections listed below (they mention its files).

The first cold review of F3-B: Every yarn has two ids, forecast-yarns (trained, 9 columns) and forecast-yarns-untrained (6), as Budget's; Every series' columns are keyed by the method (gain-<model>), so a saved view survives a method added; months and days said in words sort in time order and figures said in words by their number (RP.kit.sortKey); a phone's cards leave off Number and any column hidden.

## Part P2, the gap study's rows 7 to 16 (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-p2; not merged)

Removing a mill's or price site's figure, turning a source on and changing a fibre's scope ask in the one confirm box (were native confirm()).

## Also in other notes and the history

Sections that mention this block's files (`forecast.js`, `forecast.css`):

- [Stage 6 as built (29 Nov, branch claude/sleepy-dirac-dknzrp-stage6)](BE-Forecast.md#stage-6-as-built-29-nov-branch-claudesleepy-dirac-dknzrp-stage6) (BE-Forecast)
