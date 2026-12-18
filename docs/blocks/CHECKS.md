# CHECKS: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#checks). The checks that must print ALL OK before a merge, and the cold UI review.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## The 1:31 PM rate and big yarn moves (18 Dec 2026, branch rate-push; GP's plan "Messages, @mentions and the 1:31 PM rate", sections 1 and 2b; not merged)

`checks/fx_daily_checks.py`: the timer from 1:30 PM (every 5 minutes, after 3 PM every 30 minutes, `pm_slot`), the third switch; "Exchange rate today": no push on a Saturday or on ECB's backup, once per device after FBIL's rate lands, never twice across two runs, dropped from 6 PM, a 429 tried again, switch off = no push (a fake push service, notify.use). `checks/notify_checks.py`: big yarn moves (2.9% no, 3.1% once, Rs 1 either side never, several yarns one push), everything put back; the made-up devices removed at the part's end. `checks/market_browser.py`: Bring in exchange rates shows three switches.

## Market prices like a trading app, stage 3 (17 Dec 2026, branch dash17; GP's request of 17 Dec 2026; not merged)

- `checks/market_today_checks.py` (part market_today); notify_checks, ordergroups_browser and market_browser follow the new tab row and figures.

Checked: ruff; check_server (BE-Notifications blocks: part market_today, notifications); check_browser market ("Market prices (GP 17 Dec 2026)"); blocks_check.

## Exchange rates fetched every working day (17 Dec 2026, branch fx17; GP's "Market prices like a trading app", stage 2, approved A-E; not merged)

`checks/fx_daily_checks.py` (new, check_server part fx_daily): FBIL's and ECB's answers read, the month average, a rate paid untouched, a repeat writes nothing, ECB as backup and FBIL taking its place, the timer's slots (1:45 PM, its half-hour retries, 6:30 AM, Saturday), switch off = no fetch, Admin-only switches and Fetch now, the "Market today" words; any real web read fails it. `checks/notify_checks.py`: the message's new words. `checks/market_browser.py`: fx_pages (the two pages, desktop and phone, an Admin and a Viewer). check_server's assistant READ list: exchange_rates_daily.

## Share lines (17 Dec 2026, branch claude/share-lines; not merged)

New checks/share_checks.py (check_server part "share") and checks/share_browser.py (check_browser section "share", its own
app, desktop and iPhone 13, pictures with RIGHTPRICE_CHECK_SHOTS).

## Plain words on Right cost and New cost (16 Dec 2026, branch claude/plain-words; GP's "Stage 4"; not merged)

GP: "the build needs to be bridged to humans in a simple way without compromising the result". Only the words a person reads change: no stored value, API field, filter or saved-view key, upload template column, assistant answer or figure. check_browser.py, checks/rcviews_browser.py, checks/desk_browser.py and checks/negotiate_browser.py read the new words (Not sure, Sure, Push on sure verdicts first, Similar fabrics, Process, the desk's Upload group search, Counter offers, step by step, Highest you should pay). New checks: the fabric page's one line under its verdict (2-fabric); New cost's Today's rates, Show maths with its named factors, and Dyed coverage breakup opening a stripe's weft unticked with the warp's dye rate shown (2-create). No check dropped or loosened. Checked: the browser checks of these blocks.

## GP's cost table, stage 2 (14 Dec 2026, branch rc14-tables; FE-Rates-Ratecard brief parts T, M; GP's answers Q1-Q6; not merged)

New `checks/cost_table_checks.py` (run by check_engine.py): one check per rule and a mill card's move, on the made-up master.
Figures moved with the reason "GP's cost table, 14 Dec 2026": `checks/fixtures/made_up.py` (Qlty-1 199.34 and its groups), the
golden set (5 constructions added), check_engine.py, check_server.py, checks/millcards_checks.py (F8 202.38; the M9 move),
checks/sheets_save_checks.py, checks/fast_resolve.py and the browser checks of the Rate card. Class_Defaults' rows moved to the
weave types (GP, 14 Dec 2026): the made-up yarn dyed twill, oxford and dobby prices up with their should-costs (169, 178, 188),
Qlty-1 199.34, F8 202.38, the list's T-1 169.94, F2.5's EXPECT and the golden set (reason "Class_Defaults rows moved to the weave
types"); new checks of the move (master and card) in checks/cost_table_checks.py.

## Mill rate card's tab and AG Grid's headings (13 Dec 2026)

checks/ordergroups_browser.py, on a computer: Mill rate card's browser tab title, and every sortable AG Grid heading on Yarn forecast with no background and no border.

## Names, not e-mails, track 14 package C (13 Dec 2026, branch look14-c; GP approved, with the server change; not merged)

checks/connector_browser.py: an admin's Everyone else shows the name with the e-mail in its hover (was: the e-mail), and /api/connections sends the name beside the kept e-mail only for the connections the person sees. checks/market_browser.py: new fx_names (Exchange rates' Entered by by name, the e-mail in its hover, for a Viewer and an admin; a made-up CHF rate of Jan 2020 that no purchase line uses). checks/p2_checks.py: access.add_names. After the review: checks/per_person_checks.py checks /api/plan, /api/desk and /api/desk/log as Buyer A and as the Admin (each `<field>_name` blank where the address is blank, else the name on Users and roles); fx_names takes its made-up CHF rate and its made-up person out of the run's database at its end.

## Page names and frame (13 Dec 2026, branch look14-b, look review package B; not merged)

- check_browser.py PAGES: Home, Yarn forecast (forecast, budget, forecast/report, forecast/settings) and Mill cost sheets
  headings; package D's crumbs read "› Home", "› Market prices › Yarn forecast" and "› Right cost".
- rcviews_browser.py: Right cost's head has its crumb and ⓘ (no tiles still).
- ordergroups_browser.py: a new iPhone 13 check of the chip rows (one row, sliding, picked in view); the section is tagged
  FE-Market-YarnForecast and FE-Market-Yarn too.

## Right cost's phone search typed once the page is quiet (13 Dec 2026, PR 96, stage 2; GitHub's browser 6/6)

- The failure: "Package B, third review: on a phone an unsure row's gap % and rupees are grey ..." read the first card 800 ms
  after Enter and found a firm card, not the unsure code. The cause is not in stage 2's pages: on a fresh load Right cost's
  list draws its toolbar again (a new search box) as each first answer comes in (alerts, statuses, settings), after the
  cards are already drawn; a code filled in at that moment went with the old box, Enter searched for nothing, and the
  list's first, firm card was read. Shown locally with those answers a little late: 2 of 25 loads lost the code the old
  way, 0 of 25 the new way.
- check_browser.py `search_cards(page, code)`: waits for the cards and for the page to be quiet, types the code (again if a
  redraw took it), presses Enter and waits for the searched card itself. Used by Package B's second-review phone check and
  the third-review one (which now also checks the card read is the unsure code's). No check dropped or loosened.

## Cold review fixes, track 5 (13 Dec 2026, stage 3)

Fixes from the cold review: checks/foundation_browser.py adds a Users and roles check (the Web Awesome boxes, drop-downs, tick box and button found by their names for a screen reader; a rename keeps the focus on its box; Change record shows the new name straight after; it fails on the code before the fix); section "admin" is now also tagged FE-Users; package D finds Create cost checks' drop-down by its name ("Name that stays: Ribstop or Ripstop").

## New look, track 5 (13 Dec 2026, stage 3; GP approved the build on 13 Dec 2026)

Track 5 of the new look: the checks read the new markup, proving the same: the feature switch's row on the one table (rp_ui.ROW), Mill cost sheets' Apply by .cs-apply, Create cost checks' name kept picked from Web Awesome's drop-down and its Merge and Save by their role, Claude connections' "last used" in a heading or words, and the admin's list naming Bea Buyer with the e-mail in its hover.

Look only: no figure, rate or rule changed. Checked: ruff, node --check, tools/blocks_check.py, check_browser for these blocks; screenshots at 1366 x 800 and an iPhone 13.

## The browser checks read AG Grid's tables (12 Dec 2026, branch dec11-integration; Dec 11 C15/C17, track 1's second step; not merged)

- check_browser.py and checks/*_browser.py read today's table and AG Grid's both: `:is(tbody tr, .ag-row)`,
  `:is(thead th, .ag-header-cell)`, `:is(table, .rpag).grid`, `:is(.gridscroll, .ag-grid-viewport)`, a row's cells by
  `.ag-cell` where `tr.children` was read, the pinned columns by AG Grid's pinned part, a cell's box by `.rpag-in` (a page's
  `<td>` has no box inside AG Grid's cell). checks/rp_ui.py: the table readers for AG Grid v36 and FIT (a table's columns
  against their content). Waits added where AG Grid draws a moment after the list (a dataGrid probe's sorts, Uploads' open
  row, Home's own requests before the Supplier list counts its own). No check dropped or loosened.
- After merging stage 1: checks/rates_browser.py's leave check (side menu, Back, Discard) reads the router's question
  (`.scrim.leave`) too, and expects the address asked for while the router asks (stage 1's holdRoute: the sheet's);
  checks/millcards_browser.py keeps part L's 176.34 beside stage 1's sent-rows check.
- New check (market, Yarn prices): each column within 24 px of its widest heading or cell, no heading cut, the table
  narrower than its card (Dec 11 C20-C27).

## Part "sheets" (12 Dec 2026, Dec 11 track 2, branch dec11-t2-save; not merged)

`checks/sheets_save_checks.py`, check_server's part "sheets" (BE-Rates, DB-Rates; needs stage2): the three sheets' one Save each, on made-up data (see docs/blocks/BE-Rates.md).
## Plain before Siro; dated rows left out (12 Dec 2026, part K after the second review; track 6, branch dec11-t6-yarn; not merged)

checks/yarn_list_checks.py: the Siro row priced at Rs 300 keeps 2/60 on Cotton 60/2 on both paths; the dated intake leaves a no-price row out; the 403 check asserts the made-up users were added and uses a list that would add yarns. checks/market_browser.py: deleting a priced row and blanking another asks first, Cancel saves nothing.

## A yarn with no price yet after the cold review (12 Dec 2026, part K; track 6, branch dec11-t6-yarn; not merged)

The cold review's checks: the 2/60 lookup after "Cotton 60/2 Siro" with no price, a dated rate on a no-price yarn refused, the yarn list's 403 for a Buyer and a Viewer with user roles on (checks/yarn_list_checks.py); a card's Finishing shrinkage moving the weft with Greige (checks/millcards_checks.py).

## Yarn prices in GP's yarn list format; a yarn with no price yet (12 Dec 2026, GP, part K; track 6, branch dec11-t6-yarn; not merged)

Part K: `checks/yarn_list_checks.py` (check_server's part "yarnlist", check 16: a made-up yarn list in GP's format built in the check; a yarn with no price yet, Not costed, no NaN; the master put back after), check_engine.py's check of the counts GP's list writes (K8), checks/market_browser.py's yarn_format (check 14).

## No finishing shrinkage on the warp (12 Dec 2026, GP; track 6, branch dec11-t6-yarn; not merged)

GP, 12 Dec 2026: no finishing shrinkage on the warp. Every check figure that moved carries that reason, with the old figure beside it: check_engine.py, the golden set (`python checks/golden_costing.py --update --reason ...`), `checks/fixtures/made_up.py` (QLTY1 173.30 and its groups; the made-up purchases' base prices about 2.2% lower, as the should-costs went, so the fit and the verdicts on them stay as they were), check_server.py (Mill row T-1 164.67; S-2's counter Rs 170 and Q-4's sheet Rs 170, inside the range now), checks/negotiate_checks.py, checks/calculator_v2_checks.py, checks/millcards_checks.py (the shrinkage card moves nothing with PPI Finished; a Finishing rate card moves Mill A's codes up), check_browser.py and checks/p2_browser.py (words, 7 tiles).

## Parts H and I, the screens (12 Dec 2026, dec11-t4-screens)

- checks/all_uploads_browser.py (section "uploads") follows part I (reason "GP, 12 Dec 2026: part I"): the lines that pass are
  added when the check ends (no Import); new checks for I5 (picture 10's result, Open Right cost, the pop-up closed while the
  check runs), I6 (Partly added, the Status filter's words, the side panel's Added / Not added: reason), I8 (a batch set back to
  Ready to import in the run's database keeps Import and Discard), H11 (an admin's "Uploaded by" column and filter on Uploads
  and Right cost; a Buyer has neither), H12 (a Viewer's "No lines of yours yet", no upload button), H13 (a Buyer's own lines).
- checks/calculator_browser.py (section 2-calc): Bulk upload's result instead of Import (the same two rows added, B-3 not).
- check_browser.py: Right cost's empty state now reads "No lines of yours yet" (H12).
- After the cold review: the file closed early has 40 lines and the check asserts it is still Queued or In Progress when the
  pop-up closes; a second Buyer named "Bea Bulk" proves Right cost's filter keeps two people of one name apart; the phone pass
  checks the result (picture 10) for sideways scrolling and 44 px controls; the own-layout upload checks its line is added
  (in /api/list), the phone's sheet with a heading of its own so the column form is asked again.

## Parts H and I: Right cost per person, Bulk upload adding only complete lines (12 Dec 2026, dec11-t4-server)

Cold review checks (12 Dec 2026, per_person part): a nobody's line by key is 404 for a Buyer; a desk row's history,
remarks and Plan purchases once another person's line left it; who kept a shared upload; a batch finished again after a
restart.

- New `checks/per_person_checks.py`, check_server.py's part "per_person": made-up Buyer A, Buyer B, an Admin and a Viewer;
  Check and safeguard items 7, 8, 9 and 10, the old ways in (I9), the plain-words reasons (I3), Uploads' "Uploaded by" (H11),
  and db/180's backfill (H3) on made-up rows in a transaction rolled back. Qlty-1 read from Create cost.
- `checks/uploads_checks.py`, `checks/calculator_checks.py` and check_server.py's list part follow part I (reason "GP, 12 Dec
  2026: part I"): a new batch is added at once and reads Added / Partly added / Not added; Import is checked on a batch left
  Ready to import (`legacy_ready`); the words are the plain ones; the rows not costed that later checks need are kept the
  old way (calculator.accept), as on the site. No check dropped.

## The checks' readers for Web Awesome and AG Grid, and check 12 (12 Dec 2026, branch dec11-t1-step1; GP's Dec 11 job, prompt C17 and check 12, track 1's first step; not merged)

- **checks/rp_ui.py (new):** the shared pieces' selectors (today's markup and Web Awesome's: a desktop menu's rows are
  wa-dropdown-item), window.rpUI in every page the checks open (rp_ui.launch wraps new_context and new_page), and readers for any
  table's headings, rows and cells (today's or AG Grid's), a piece's visibility by its Web Awesome part, its role, the toast's words.
  Every browser check launches Chromium through it; every menu row read goes through rp_ui.MENU_ITEM (or its :is(button,
  wa-dropdown-item)); the tip's visibility and the confirm box's role through rp_ui.
- **Check 12:** the smoke test now also fails a page that asks another site for anything or has a blank icon; look_c12: the CSP
  header unchanged, every word 4.5:1 or more (3:1 large) on Right cost, Home, the list pages, the rate card and Yarn prices and in a
  menu, a pop-up and a toast, light and dark, 1366 x 900 and 390 x 844, Web Awesome in with no console error; offline after one visit
  the libraries open from the worker's store (/vendor/ kept, every icon drawn).
- The Purchases checks follow J (Order · Fabric · Supplier and their chips; the menu's three items).
- CI: the "every front-end script parses" step skips web/vendor/ (released code); f3b_checks' list paths skip it too.

## Look v2 frame pass: the leftovers between the shared files and the pages (10 Dec 2026, branch look-frame; GP's "Look v2" in CLAUDE.md rule 5, after the cold UI/UX review; not merged)

- check_browser section 1: `frame_pass` (one left edge on Home, Yarn prices, Freight charges and Purchase lines, computer and phone; Purchases' one tab row; a table's offline wording). Section 1's tags add FE-Rates-Freight and FE-Purchases-SamplesBulk.

Checked: blocks_check ALL OK, ruff, node --check; check_browser (RIGHTPRICE_CHECK_BLOCKS=FE-Shell,FE-Kit, three shards), with section 1's new checks "Look v2 frame pass:" (one left edge, Purchases' one tab row, the offline wording).

## Look v2, step 2, group "home" (10 Dec 2026, branch look-g1 from claude/look-1796912143; GP approved after the cold UI/UX review; not merged)

check_browser.py's package D Dashboard checks follow the moved text (the one line, the ⓘ; on a phone the ⓘ in place of
"About this page"); checks/home_money_browser.py: the tiles' formula in the tooltip and the fold, Negotiate first's figure
top-right and "label: value" lines on an iPhone 13, one tile a row on an iPhone SE.

## Two saves of the rates at once: one refused, no change lost (10 Dec 2026, improvement round track 1; not merged)

Added `checks/rate_conflict_checks.py` (from check_server's part "rates", one line) and `checks/rate_conflict_browser.py` (from checks/rates_browser.py, one line).

After the cold review: the checks' table saves send base_version; added a page save without one (409), stale Bring in prices and cost sheet drafts (409), the assistant's four rate tools with a stale base_version, and a chip's partial save (the first table saved, someone saves, the second refused, "(<first> saved)" shown).

Checked: check_server's part "rates" (checks/rate_conflict_checks.py: two saves from the same version give one success and one 409 with the first change kept, also inside the write itself; a stale cotton price refused; six requests after a change read the rate master once), check_browser's section "rates" (checks/rate_conflict_browser.py: the 409 shown on a Rate card chip, every typed figure kept, nothing saved).

## Faster costing: lookups kept per table (10 Dec 2026, track 3 of the improvement round, branch worktree-agent-aaaea7718d749df23 for claude/improve-1796887453; not merged)

`checks/fast_resolve.py`, run by check_engine.py: the same fabrics costed with masters' lookups kept and worked out each
time, every answer's repr the same (the golden set, Qlty-1, the made-up PLM fabrics through the purchase history's own
choices, 400 made-up variations of every route, weave, shade, rate card choice, count system, override and blend, wrong
choices too; on Standard, a made-up mill card, a what-if copy, and dated rates); and a table put in place of another on the
same masters dict is followed at once. Prints the time a costing takes both ways.
Its What-if part (after the cold review): What-if (rules/whatif.py compute, a % move and a Rs a kilo move with the switch
off) worked out twice with its kept costings, the same as with every row costed again, then again after the dated rates move,
after a mill's card moves, and on a Standard with "PPI is" Greige under the card (offline: the store's versions, dated rates,
scope prices and cards stood in for). checks/calculator_v2_checks.py: the fabric list with a yarn move kept and worked out
again when its key moves.

## Track 5, lighter pages: fewer looks, gzip, files kept a year (10 Dec 2026, improvement round, branch of track 5; GP: build without asking; not merged)

New: `checks/speed_checks.py` (check_server.py's part "speed": gzip on and off, the content stamp, immutable on a
stamped file only, GET /api/costs/status) and `checks/speed_browser.py` (check_browser.py's section "speed", its own app:
the looks while the costings are held "being worked out" by page.route, the service worker's cap of 200, its fonts, a poll
never kept, the offline answer). One line of wiring each, and the tag tables.

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

New `checks/clock_checks.py` (called from checks/foundation_checks.py): at 00:30 India time on a made-up clock today is India's day, a meeting dated today is taken and tomorrow's refused, a tracker step dated tomorrow is refused, the new month's exchange rate is not "still to come"; every time shown is India time in one style; "last saved" is India time. check_server.py takes India's today (`clock.today_india()`) where it used the machine's date; the asserted date texts (check_server, check_browser's Log tab, negotiate_checks, p2_checks, f3b_browser's day cell) follow the new style. After the cold review: the made-up clock holds for the check's own thread only (checked), and two uploads of one file name in one minute keep two labels (the label is the upload's key, kept in its old form, to the second). Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## The checks' isolation and speed (10 Dec 2026, branch worktree-agent-af40b0108aad76da5; improvement round, Track 7; not merged)

- **Isolation:** the cost-sheet part changed the made-up rates and never put them back, so later parts saw Qlty-1 at
  Rs 178.74 instead of 177.16 (CI run 256). check_server now keeps the rates at the start of each part and writes them
  back (a new rate version, history kept) after the parts in `RATES_PUT_BACK` ("costsheets"); after every part a guard
  compares Qlty-1 with the start and fails naming the part that leaked ("Isolation: the part X left ..."). check_browser
  does the same after each section (Qlty-1 costed from the database's newest rate master), naming the section; its
  `RATES_PUT_BACK` ("2-prices", which edits a rate table, applies a cost-sheet draft and adds a yarn) has the rates
  written back as a new version when it ends (`put_rates_back`; Go back is refused while roles are off).
- **One Qlty-1:** `QLTY1` lives once, in `checks/fixtures/made_up.py`, for golden checks on a fresh database only
  (smoke, check_engine, mill cards); every other check compares with `/api/cost`'s live figure at the same rounding.
  The mill cards' 180.19 assertions now always run (the base is clean, so they are strict). F2.5's expected figures
  (`checks/negotiate_checks.py`) are the clean master's; F2.5, P1 and their neighbours no longer need "costsheets".
- **CI balance:** the yarn forecast checks are a server part of their own ("forecast", with "list" as its need), a fourth
  server job in `tools/blocks_check.py`'s plan; "suite" skips them. Browser shards rebalanced on fresh GitHub timings
  (SECTIONS seconds updated); "2-supplier" is dealt with "2-calc" when sections are dealt by time.
- **Waits:** fixed waits of 1 s or more became condition waits (no request in flight for a short quiet time, the page
  drawn, a toast's text); timer tests use Playwright's clock (`page.clock.install`, `fast_forward`).
- The cold review's fixes: Package B's "shown flat" check moved into the forecast part, after its training (the suite no
  longer trains; untrained it fails); a section whose rates can be neither put back nor read fails the isolation check;
  the browser costs Qlty-1 with the app's own fill-in (`masters.up_to_date`, saving nothing); the admin's "nothing opens"
  checks wait 0.5 s of quiet; Create cost and the Costing view also assert the golden figures (`made_up.QLTY1`,
  `QLTY1_GROUPS`) while the rates in use are the made-up master the database began with.
- Checked: blocks_check ALL OK, ruff, node --check, check_engine ALL OK, check_server all parts, browser shards one at a
  time.

## IA v3 part H's screens (9 Dec 2026, branch claude/peaceful-gates-22pf80-t6-screens; GP's spec docs/specs/ia-v3.md part H; not merged)

check_browser's new section "uploads" (`checks/all_uploads_browser.py`, an app of its own with an admin and a Buyer): Bulk
upload's ticks, Mill and Plant, a made-up file to Ready and Import, the Uploads page with a page of 5, a batch's side panel
and Discard, a Buyer's own rows, an iPhone 13. Section 2-calc's Upload quotes now goes through Bulk upload
(`checks/calculator_browser.py`). check_server's reading of the pages' calls (`front_end_calls`) now picks the address by the
path after `${...}`: `/api/uploads/${b}` was read as `/api/uploads/{batch}/discard`, the longest address with that start.
 (7 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "One table: Right cost's"; not merged)

The three table sections (fablib, suppliers, plines) are tagged with FE-RightCost-List (RP.table), FE-Kit (RP.grid.server and save, web/pages/grid.js) and BE-Server (rules/table_tool.py), and each with its page's FE and BE blocks: a change to the shared table, grid.js, rules/table_tool.py or rules/supplier.py runs every section it affects. checks/f3_browser.py: the dead Purchase lines code (next_page, the .plfilters branch) removed; check_browser.py's SECTIONS comment put right.

## Checks: a page's checks run for that page; faster start (7 Dec 2026, branch tbl-ci; GP's decision "Checks: a page's checks run for that page; faster start"; not merged)

GP approved two changes to GitHub's checks. (1) A check file of `checks/` counts as the blocks it checks, not as CHECKS:
`tools/blocks_check.py` reads which parts of check_server.py and check_browser.py call it (directly or through another
check file) and takes their blocks from CHECK_TAGS, so a pull request that changes one page and its checks runs only that
page's checks and the smoke test. A check file no part calls fails blocks_check. A change to check_server.py's or
check_browser.py's tables alone (SECTIONS, CHECK_TAGS, CHECK_NEEDS, DEALT_LAST; the rest the same as Python reads it)
runs the blocks of the parts changed. Still every check: fixtures, golden_costing.py, the harness, SHARDS, check files
whose parts cover more than six blocks, the workflow, every push to main, the nightly run, a run by hand, `full-checks`.
(2) Faster start: `requirements-ci.lock` (every package pinned by `uv pip compile`, made by `python tools/blocks_check.py
--lock`) installed with uv from its cache in every job; blocks_check fails if requirements.txt or requirements-ci.in
changed and the lock was not made again, or if Playwright's version differs between the lock and the image. The deploy
is not touched. New self-checks in blocks_check (made-up check files: one page's check file plans its blocks; a fixture
or harness change plans everything; a check file no part calls fails).
Checked: tools/blocks_check.py (and its self-checks), `--plan` on sample changes, ruff, the workflow's YAML and actionlint.
Not checked: a run on GitHub (the cache and the image's venv are reasoned, not seen).
## GP's decision "One table: Right cost's" (7 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

GP: "as per WFX toolbar and item column header with same functionality; FE Right cost list is having the same, so I want exactly as it is" (Purchase lines, the Fab library and the Supplier list on Right cost's table). `checks/f3_checks.py`: F3-C's server checks (like and exact search on Purchase lines, the Fab library and the Supplier list; several values ticked in a filter; the downloads following the search). `checks/f3b_checks.py`: the two new addresses for the ticked rows' export checked as the others.

## Repo clean-up, PR 69 review (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "Repo clean-up"; not merged)

check_server `made_up_data_checks`: a real market file copied into the data folder is used with no restart (the data
folder first even with SHOULD_COST_INPUTS); the cotton forecasts' spinner is kept as data through a kept reading and
changed only by an admin; going back to a rate version without Mill_Sheet_Terms carries the newest terms forward.
Checked: check_server parts layer and suite (BE-Rates), check_browser shards 2/6 and 4/6, ruff, tools/blocks_check.py.

## Repo clean-up, follow-up (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "Repo clean-up"; not merged)

`check_engine.py`: the seven example fabrics' inputs and targets are made up (the V1 workbook's real ones went;
same 21 inputs and the same kinds of fabric: piece dyed, 40s and 50s yarn dyed, mixed counts, an extra charge a
metre); targets are the engine's figures of 4 Dec 2026. New check_server check in made_up_data_checks: forecast and
yarn-data answers are unchanged with the made-up market file in the code, and `sure_spinner` comes from the database.
check_browser: the short-figure check uses a made-up sum (Rs 12,34,567 -> Rs 12.3 lakh).
Checked: check_engine, check_server parts layer and suite (BE-Rates), ruff, tools/blocks_check.py.

## Repo clean-up (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "Repo clean-up"; not merged)

GP: no real supplier or mill name, vendor number or business figure stays in the repository, so that a later history rewrite can scrub old commits with one fixed list; real mill names were replaced by made-up ones ("MU ...") throughout. Expectations moved only where names or rates changed on purpose: check_engine.py (rate card items, blends, Qlty-1 on the
made-up master, Rs 181.47, still checked to be Qlty-1's fabric; check_server's QLTY1), golden costing set (reason line), the mill-sheet checks (Rs 0.70, 1.05,
1.15; the columns from the rate master), base rows, the F2.5 EXPECT figures (checks/negotiate_checks.py), purchase-side mill names shown in title case ("Mu Arc Limited"). New check_server `made_up_data_checks` (part layer). check_server and
check_browser set RIGHTPRICE_MADE_UP_DATA=allow for their throwaway databases.

## Part P1, the re-check of f83ea1c (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "P1"; not merged)

`checks/p1_checks.py`: the vendor-number check covers one space, a no-break space, a tab and two spaces, with made-up names only ("786 MU Weaves", "555 MU Mills Ltd" ...); a new check that the re-key keeps the Agreed desk row with its price over a fresh Open one.
Checked: check_server BE-NegoDesk's parts (25 P1 checks OK).

## Part P1, the cold review of PR 68 (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "P1"; not merged)

`checks/p1_checks.py`: the migration check replaced by rules/mill_rekey.py's (two vendor-numbered spellings and the plain one merged across nego_desk, plan_purchase, calc_mapping, quote_history, mill_rate_card with history and audit rows; punctuation and leading-number names left; a rerun changing nothing; a forced error changing nothing with the app up); new checks for SAP's shape ("786 Textiles", "999 Textiles", "555 Mills Ltd", "1290201    786 TEXTILES" both sides, a tab), a blend in no sum, the meeting sheet adding up, the brief's one rule and a blank price. `checks/p1_browser.py`: "Rival offers" once on the card. Changed on purpose: `check_browser.py` section 1b's money-first default now has should_delivered after should (part P1 shows the basis the gap is against; still money first), and `checks/calculator_v2_checks.py`'s blends check expects the blend's rupees in no unsure sum (0, was 20000).
Checked: check_server BE-NegoDesk's parts; check_browser 1b and p1.

## Part P1, figures a buyer can trust in a meeting (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "P1"; not merged)

New `checks/p1_checks.py` (check_server part "p1", CHECK_NEEDS stage2 and costsheets) and `checks/p1_browser.py` (check_browser section "p1", in DEALT_LAST and, after merging PR 67, in shard 3/6 with f3b (the shortest; p1 starts its own app); desktop and iPhone 13), on made-up mills only. Checks changed on purpose, each for a wording or figure P1 changed: negotiate_checks' EXPECT a1 (245.00 to 201.73) and ba1 (240.00 to 195.26) and their two checks (the over-range rival caps the walk-away), and the typing-slip check (MILL_E is now named, only as "Rival offers Rs 24.00 (not counted: ...)"); p2_checks' Lowest (only among two or more that count); check_browser's card labels (Should-cost + freight) and compact rows (Should+fr, Older quote).
Checked: check_server's new part p1 (19 checks) and the parts of BE-NegoDesk (calculator, walkaway, meeting, quote_history, club, p1, with stage2, brain, costsheets) and BE-Engine (saved, list, brief, blends, p2 ...), the suite only; its assistant part (BE-Assistant); check_browser's new section p1 (desktop and iPhone 13), and f25 and p2; check_engine; tools/blocks_check.py; ruff. The one mismatch in the BE-NegoDesk run (the brain's Fab library download, run without the library part) is the same on origin/main.

## Six shards: phones keeps every section before it (4 Dec 2026, PR 67)

PR 67's first run (d10a7db) failed in browser 2/6 ("1, phones"): on an iPhone SE, a price chart's counts of piled points
fell on a line's label. On main, "phones" ran after "1" and all of 2-create .. 2-files. The chart's lines and piles come
from the data those parts leave behind: the rates and yarn prices of 2-prices, the quotes of 2-calc, the purchase file
loaded again by 2-files. The chart's layout on an iPhone SE was only ever proved on that data. So 2/6 is now the old
shard's whole run up to "phones": 1, 2-create, 2-calc, 2-supplier, 2-prices, 2-classic, 2-files, phones (394 s). "f3b"
runs alone in 3/6 (239 s). The other sections that lost sections before them are listed in the SHARDS comment, with why
it is safe: each starts its own app or reads only the setup's data, and each was green on PR 67's run. Not settled: which
of the 2- parts the chart needs. The chart's own fallback (when every place is taken, the place that covers least) can
still put a count on a label for some data on a narrow phone; that is a front-end question, not one for the checks.
check_server's smoke test also has the build header's check (BE-Server, the faster deploy). Checked here, each ALL OK:
shards 2/6 (phones 252 s), 3/6 (f3b alone, 248 s) and 5/6. PR 67's run also had 1/6, 3/6, 4/6, 5/6 and 6/6 green.

## package_e's waits held, not slept (4 Dec 2026, branch claude/bold-goldberg-0v4g5t-speed; not merged)

Main's Checks on 0d69aad failed in "browser 3/3", package_e: `document.querySelector('.boot p')` was null, so the read of
the boot screen threw. The cause: the check slowed the app's scripts with a route handler that slept 3 s and then let the
request go, then read the boot screen. The release raced the read. In the sync API the handlers run on the check's own
thread, so a few of them, one after another, used up the window, and on a loaded runner the scripts ran and replaced the
boot screen before the read arrived. Package E's other "while it waits" reads had the same race: the first load's grey
outline on Home and a fabric's page, where /api/me, /api/costs and /api/meta were slept, and section 6's outlines on the
Dashboard, Yarn prices and Right cost, where /api/meta and /api/costs were slept. Now the requests those states wait on
are held: never answered until the state has been read and the tab is closed. The scripts are held for the boot screen;
the data requests are held for the outlines. The first-load check waits for the outline (`.main .skelpage`) instead of a
fixed 1.5 s. What the checks prove is unchanged: the boot screen shows its outline, and its words are only for a screen
reader; a page that is still waiting shows grey outlines, busy for a screen reader, with no "Loading...". The other reads
of the form `querySelector(...).getBoundingClientRect()` in the browser checks are of elements that stay: the side
panel, popups once opened, toolbars, the offline bar. Checked: shard 5/6 (package_e, blocks, f25, p2) ALL OK here,
`waits {'dashboard': [True, False], 'item': [True, False], 'boot': [True, False]}`.

## Six browser shards (4 Dec 2026, branch claude/bold-goldberg-0v4g5t-speed; not merged)

GP approved splitting the browser checks into six shards instead of three, to shorten the run. The three shards took
about 11.5 min each on GitHub; the longest job of a full run is now the server's `suite` (about 8.7 min).
`check_browser.py` has a fixed table `SHARDS` used for `RIGHTPRICE_CHECK_SHARD=i/6` (any other n is dealt by time as
before, so the runs of a few blocks, up to three shards, are unchanged). Each shard is cut from the three that ran green
on main, keeping their order, so no section has a section before it that it did not have then; only the sections dealt
last and section 3 (which runs alone for a BE-Access change) moved. Kept: "2-calc" before "2-supplier" (its quote alert),
"2-packageb" first in its shard. Sections' seconds on GitHub (runs 47303130215 and 47314415181), each shard plus about
20 s setup and 70 s job start: 1/6 3 (351) | 2/6 1, phones (327) | 3/6 2-create, 2-calc, 2-supplier, 2-prices,
2-classic, 2-files, f3b (306) | 4/6 smoke, 1b, 1c, 2-fabric, 2-library, package_d (293) | 5/6 package_e, blocks, f25, p2
(309) | 6/6 2-packageb, 2-forecast, 2-groups, 2-pilot, admin, home_money, f3 (249). `tools/blocks_check.py` fails unless
the six hold every section of `SECTIONS` exactly once (and check_browser.py refuses to run i/6 otherwise); `--plan`'s
full run lists 1/6 ... 6/6. The "checks" job still needs every job. Checked: blocks_check ALL OK, ruff, the six shards
listed (27 sections, none twice), the 3-shard dealing the same as before; shards 3/6, 6/6 and 1/6 run here, each ALL OK
(3/6: 2-calc then 2-supplier, f3b 252 s; 6/6: 2-packageb first, f3 202 s; 1/6: section 3 alone, 386 s). 2/6, 4/6 and 5/6
were left to GitHub.

## Part F3-B, the table tool on the small lists (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

Part f3b (checks/f3b_checks.py, check_server): the three downloads as shown (the rows as sent, the formula guard, the file name, a bad body refused, the row cap and the 24 MB cap, the permission of each page, a folder that cannot be made). Section f3b (checks/f3b_browser.py, check_browser): each small list on a computer and an iPhone 13 (every row, cards, a sort and a filter made in the browser, CSV and Excel as shown, a column hidden over a reload, a damaged saved view), and the fourth review's findings on Purchase lines (an offline copy of a further page refused, aimed keys and swipes, a 422's words) and the service worker. Updated where the UI changed on purpose: 2-calc's Uploads (rows on a computer), f25's meeting list (the mill's row), 2-forecast's phone price (its card).

The first cold review of F3-B (section f3b): the desk's Status: Agreed keeps a row agreed at a price (the desk's answer as read, changed in the browser only), a saved Mill gone from the rows is dropped while Status: Open stays, Our mills' prices sorted by Month in time order, a probe list's figures said in words by their number and days and months in time order, a phone's cards without Number or a column hidden; part f3b: the service worker's LIST_PATHS equal every RP.grid.server address. f25's meeting row is found exactly once (no `.first`).

## Part F3-A, the third cold review and the runs of 9acddcd (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

Part f3's Bought check changes and restores the purchase lines in the purchases' write transaction (`write=data_purchases.KIND`: its lock and version), the restore in `finally`. Section f3: the next page failing once keeps the rows, Try again asks for it only. Section f3's browser contexts block the app's service worker (its fetches would pass page.route by).

## Part F3-A, the second cold review of 3239262..0be19ab (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

Part f3: a Range header (bad, past the end, fine) leaves no download file behind and a stale one is swept; the Bought filter follows lines removed or moved at once; the narrower minus rule. Section f3: no full redraw on the next page; a scroll made by the page asks for nothing.

## Part F3-A, the cold review of 3239262 (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

check_server stage2's "one group in the singular" reads the table's count (`g.total === 1`) and check_browser section f3 sees "1 group" on the page; part f3 adds the 24 MB body cap, the narrower minus rule and `code=`; section f3 adds the next page only on a scroll (377 made-up lines).

## Part F3-A, one table tool on the big lists (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

GP's decision: grow Right cost's table into one shared table tool and use it on the five big lists (Right cost's list, the Supplier list, the Fab groups, Purchase lines, the Fab library). No figure, rule or permission changed; the desktop side panel is as it was. New `checks/f3_checks.py` (check_server part "f3", tagged with the blocks it covers): the big lists' paging, search, sort and filters on the server, and their downloads as shown (the columns as asked, the rows filtered, CSV and Excel, the formula guard on a made-up mill named to start with =, refused with words for a role without the page). New `checks/f3_browser.py` (check_browser section "f3", dealt last): on a computer and an iPhone 13, for each of the five lists, a sort, a filter, a column hidden and kept over a reload, Export CSV and Excel against what is shown, a phone's cards, a damaged saved view falling back. Existing browser checks changed only where the UI changed on purpose: the Fab library's search results on a phone are cards (section 1), and the others listed in the change's report.

## Part F2.5, the cold review of PR 63 (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-f25)

negotiate_checks.py: two more made-up mills (MU Fresh Weaves, MU Slip Fabrics) for the cold review's fixes, a check
each (same-mill duplicates, no fallback to another mill's tracker row, sure and recent rivals, the rival index's order, own
index needs every yarn's rate, the stamp, backfill, Clear refused on a failed keep, club same-order). calculator_browser.py
waits for Right cost's tiles before counting them (a race).

## Part F2.5, negotiate_checks.py and negotiate_browser.py (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-f25)

check_server.py's parts walkaway, meeting, quote_history and club (checks/negotiate_checks.py: made-up mills and codes,
exact expected figures) and the assistant's tools; check_browser.py's section f25 (checks/negotiate_browser.py), dealt
last (DEALT_LAST) like home_money.

## Part P2, the review of 3394deb (4 Dec 2026, PR 62, branch claude/sleepy-dirac-dknzrp-p2; not merged)

Part p2's checks for the review of 3394deb: a version older than the code gone back to (no read saves a version after), the same rates refused, quotes side by side on made-up rows (unsure not compared, unit and terms, basis labels), the band weighted as the gap, the Cost lines' budget, the template's columns; check_browser: the quote card's words, Home's polling stopping, the rates' words, Mill cost sheets' confirm box.

## Part P2, the gap study's rows 7 to 16 (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-p2; not merged)

check_server.py part "p2" (needs stage2; `checks/p2_checks.py`) and its assistant part's P2 tools; check_browser.py section "p2" (`checks/p2_browser.py`), in DEALT_LAST so no other section moves shard.

## Blends (3 Dec 2026, branch claude/sleepy-dirac-dknzrp-blends; not merged)

`checks/check_blends.py`: check_server's new part `blends` (needs `stage2`; the made-up PV fabric) and the assistant's blend
yarn tools, each called from check_server.py with one line; check_engine.py `blend_checks` with exact expected values (PV,
linen in lea, cotton-linen, cotton-elastane, PC, polyester filament). check_browser: the page `#blendyarns` added to NEEDS,
PAGE_BLOCK, the smoke pages and the menus, one line each. brain_checks: the made-up PV fabric is now costed, not listed missing.

## Part Home money (3 Dec 2026, branch claude/sleepy-dirac-dknzrp-home)

check_server part `home_money` (checks/home_money_checks.py) and check_browser section `home_money`
(checks/home_money_browser.py, weight 45, about 11 s). The section is dealt to a shard after all the others
(`DEALT_LAST` in check_browser.py): dealt like the rest it moved other sections between the three CI shards, and two of
them lean on what an earlier section in their shard did ("2-supplier" waits for the quote alert "2-bulk" raises;
"2-packageb" found no unsure rupees after "1", "2-bulk" and "2-prices"). The old shards are kept as they were; those
order dependencies are still there for whoever next re-weighs the sections. The assistant's checks pin
`home_money_tiles` (mirrors GET /api/home/money; called read-only). All three shards and the full check_server ran OK.

## Part F1, "the brain" (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-f1; GP's decisions of 1 Dec 2026)

The checks no longer read GP's files: `checks/fixtures/made_up.py` makes a PLM list (180 codes) and a purchase file (bulk,
sample, return and other series; 7 fabric types of 24) every purchase check runs on, loaded through the app. New
check_server part `brain`; `dated` and `brief` run after stage 2 (they need purchases costed); stage 2 loads the made-up
purchase file where it loaded the shipped one; specifications of codes not in a list are laid over the library by
`purchases.CHECK_SPECS` (checks only). `RIGHTPRICE_CHECK_PLM_LIST` (GP's real list) is read only when set.

## Blocks step 2: a change checked by its blocks (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-blocks2, pull request 54; GP approved)

A pull request that touches only FE- and BE- blocks now runs only those blocks' checks and a smoke test: about 5 minutes
on GitHub for most FE- blocks instead of about 16. **No app file changed** (no behaviour, figure or wording); only the
checks, the workflow and the docs.
- **Every check is tagged** with the blocks it covers: `CHECK_TAGS` in `check_server.py` (the suite in 27 parts, e.g.
  `tracker`, `stage2`, `package_d`; and the parts access, assistant, move, layer) and `check_browser.py` (its sections;
  section 2 is now 12 parts, 2-create ... 2-files, each setting up its own data). A check made outside a tagged part fails
  the run ("Every check that ran is tagged ..."). `CHECK_NEEDS` says which parts set up data another rests on (the
  drafts and alerts on the supplier page's rows, the purchase-history parts on stage2, dated on the list's row).
- **`RIGHTPRICE_CHECK_BLOCKS=FE-Fabric-Page,BE-RightCost`** runs only the parts tagged with those blocks, what they need,
  and the smoke test; not set, everything as before. Section 1 then opens only those blocks' pages (all for FE-Shell/Kit).
- **The smoke test (SMOKE), always run:** check_browser opens every page and popup tab once at 1440 x 900 and on an iPhone
  13 (drawn, no console error, no sideways scroll: 64 checks, about 1.5 min); check_server costs the example fabric
  (Rs 181.47 on the made-up rate master), serves the pages and files, and asks every GET address once (54; none answers 5xx).
- **`tools/blocks_check.py`** also checks the tables (every block named exists, every FE-/BE-/DB- block has checks, each
  block's "Check tags" line in docs/BLOCKS.md matches) and has `--changed` (the blocks of `git diff origin/main...HEAD`),
  `--plan` (what GitHub runs) and `--tags`.
- **GitHub (`checks.yml`):** a first job "which checks run" plans. FE-/BE- only (at most six blocks): the suite job (smoke
  and the blocks' parts, with the engine, the map and node --check), the access and assistant parts only if tagged, one
  to three browser shards of the tagged sections, and for an FE- block "screens against main". Everything as before for
  a DB- block, CHECKS, DEPLOY (requirements.txt), DATA, TOOLS, docs/BLOCKS.md itself, a file in no block, more than six
  blocks, the label `full-checks`, every push to main, the nightly run (cron 20:41 UTC, 02:11 IST) and a run by hand. The
  job "checks" passes only if every job that ran passed. **A failed nightly run** shows red under Actions > Checks
  (filter: event "schedule"; the run's page names the failing job) and GitHub e-mails it to whoever last edited the cron.
- **Screens against main** (`tools/screens_compare.py`): main's code in a worktree and the change side by side, each app on
  its own database with the same data (the purchase file and Fab library loaded through the app), RIGHTPRICE_TODAY, the
  browser clock fixed, the same hash seed, animations and caret off, times of day written 00:00, toasts hidden, verdicts
  settled before each picture; every page at 1440 x 900 and iPhone 13 (64 pictures, about 4 min). A page outside the
  blocks changed that differs by more than 0.2% of its pixels fails the job; the pictures and the differences (in red) are
  the artifact "screens". **Report only for now (never fails):** main against itself gave 64 of 64 the same in one run,
  but in a second run a supplier's page on a phone differed by 1.2% (its long tables), so it cannot gate yet; a deliberate
  change to dashboard.css was found (the Dashboard, and the popups over it, on a phone). Drop `--report-only` in
  checks.yml once it has been the same run after run.
- **Proof (local, on a machine shared with other sessions' checks):** every tagged part ran on its own or with few
  others and passed (server: FE-Fabric-Page; BE-RightCost; BE-Rates,BE-Settings; FE-FabLibrary,BE-Forecast. Browser:
  FE-Fabric-Page; BE-RightCost; FE-Dashboard,BE-Server,FE-Bulk; BE-Forecast,FE-FabLibrary,BE-Purchases; FE-Market-YarnForecast). One
  hidden dependency found and declared: dated_checks reads the fabric-list row the list's checks leave. Full run: ALL OK
  everywhere; check_server 614 check lines as before (the same names; plus 1 smoke and 4 "tagged" checks), check_browser
  299 as before in three shards (the same names; plus 64 smoke and 3 "tagged"); check_engine, blocks_check ALL OK.
- **What a change runs** (`--plan`; GitHub times estimated from the run of 8aeb2ad): (a) FE-Fabric-Page only: the suite
  (smoke, rightcost, tracker, supplier, drafts, package_b_before; about 3 min), access (2 min), browser in 3 shards (smoke,
  1 for its pages, 2-fabric, 2-packageb, 2-groups, package_d, package_e; about 6 min), screens (about 5 min): about 6 min
  in all. (b) BE-RightCost: the suite with stage2 (about 7.5 min), assistant (4 min), browser in 2 shards (smoke, 2-create,
  2-bulk, 2-prices, 2-packageb; about 5 min): about 8 min. (c) DB-Purchases: everything, about 16 min as before. FE-Shell
  (section 3, 9 min) and the purchase history's BE blocks (stage2) are the slow ones.
- **Merged with step 3** (main f181cfd): the checks of the eight setup lists deleted in step 3 ("A setup list opens", the
  `lib/...` page in section 1 and the smoke test, now 62 checks) are gone with them, and their page from the tag tables; check_server
  reads `plm_extract` from `tools/`; `tools/blocks_check.py` checks both the notes and the tags.

## Blocks step 3: clean-ups (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-blocks3; GP approved)

`checks/fixtures/` holds the two public certificates check_server's certificate check reads (moved from
`inputs/public_sources/`). check_server imports `plm_extract` from `tools/`; check_browser no longer opens the deleted
setup lists (FE-Shell's note). `tools/blocks_check.py` also checks the notes in `docs/blocks/`.

## GitHub's checks side by side (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-ci; GP approved)

The one "checks" job took about 43 min (check_server.py ~29, check_browser.py ~20, one after the other; 59 min with package D). Now nine jobs run
side by side, and the job named `checks` waits for them and passes only if all nine passed (still the check a merge waits
for); a newer push to a branch cancels the run it replaces. No check was removed and none changed what it checks.
- **Server, six jobs** (one matrix): `RIGHTPRICE_CHECK_STORES` files,sqlite or postgres, times `RIGHTPRICE_CHECK_PARTS`
  suite | assistant | access,move,layer (check_engine.py and `node --check` with the files,sqlite access job). The parts
  are independent: each runs in its own process on its own data folder and its own database (the move builds its own
  folder), so they need nothing from each other. The move is proved into SQLite in one job and into PostgreSQL in another
  (each with its export and guards). The postgres jobs keep `RIGHTPRICE_CHECK_REQUIRE_POSTGRES=1`. Neither setting given:
  everything, as before. When the files and SQLite are dropped, the three postgres jobs are all that is left.
- **Browser, three shards** (`RIGHTPRICE_CHECK_SHARD=i/3`): sections shared out by measured time (`SECTIONS` in
  check_browser.py): 1b, 3 | 1c, 2, package_d | 1, phones, package_e (about 11.5 min each here, including ~2 min loading the
  purchase file and the Fab library first). Section 3 without section 2 sends section 2's mill sheet and cost sheets through
  the API first (their quote alert and drafts are what gives a role "mark seen" and "apply drafts") and takes a fabric's and
  a supplier's address from the data. Each run prints each section's time, and each part of the server suite its time, so
  the shares can be measured again.
  Since 1 Dec 2026 the shards run in Playwright's own image (`mcr.microsoft.com/playwright/python:v1.65.2-noble`, Python 3.12,
  Chromium and its fonts installed; pip's playwright pinned to the same 1.65.2): `playwright install --with-deps` had to
  fetch fonts from the runner's apt mirrors, which timed out and failed every run on the new Ubuntu image. PostgreSQL is
  reached there as `postgres:5432` (the service's name). To move Playwright on, change the image tag and the pin together.
- **Coverage, measured 1 Dec:** browser: GitHub's full run of main's code (with package D) 287 check lines (273 names), the
  three shards 294 (274); no name missing (the extra lines are each shard's setup checks and the one above). Server:
  GitHub's full run (before package D) 1464 lines (948 names); the six jobs locally 1479 (951); missing only "Bring in
  prices reads a real public page", which runs only where the machine reaches the internet directly (GitHub does; this
  container does not).
- **Timing:** the long pole is each store's `suite` job: its checks run one after another in one process and share data
  in order (forecast ~8 min, stage 2 ~7, the Fab library ~4 on PostgreSQL), so they cannot simply be split across jobs.
  Here, under other sessions' load, the suite took 34–36 min (26 min earlier with less load); `assistant` 12 min,
  `access,move,layer` 13 min, browser shards 11.5 min. On GitHub's own runner the suite alone is expected at about 15–25 min,
  so the run at about that. Lower than that means splitting the suite itself (its order dependencies first).

## Also in other notes and the history

Sections that mention this block's files (`check_engine.py`, `check_server.py`, `check_browser.py`, `blocks_check.py`, `checks.yml`, `SKILL.md`):

- [Front-end split (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-split; GP approved)](FE-Shell.md#front-end-split-1-dec-2026-branch-claudesleepy-dirac-dknzrp-split-gp-approved) (FE-Shell)
- [UI package E: the phone app follows Mailhub's (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-uiE)](FE-Shell.md#ui-package-e-the-phone-app-follows-mailhubs-30-nov-2026-branch-claudesleepy-dirac-dknzrp-uie) (FE-Shell)
- [UI package C: phones and offline (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-uiC)](FE-Shell.md#ui-package-c-phones-and-offline-30-nov-2026-branch-claudesleepy-dirac-dknzrp-uic) (FE-Shell)
- [Architecture since 26 Nov (read before touching the front end)](FE-Shell.md#architecture-since-26-nov-read-before-touching-the-front-end) (FE-Shell)
- [New front end (started 24 Nov 2026)](FE-Shell.md#new-front-end-started-24-nov-2026) (FE-Shell)
- [UI package D: plain words, one style, Create cost's checks (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-uiD)](FE-Kit.md#ui-package-d-plain-words-one-style-create-costs-checks-30-nov-2026-branch-claudesleepy-dirac-dknzrp-uid) (FE-Kit)
- [UI package A: Right cost made readable (30 Nov, branch claude/sleepy-dirac-dknzrp-uiA)](FE-RightCost-List.md#ui-package-a-right-cost-made-readable-30-nov-branch-claudesleepy-dirac-dknzrp-uia) (FE-RightCost-List)
- [Stage 5 as built (27 Nov, branch claude/sleepy-dirac-dknzrp-stage5, pull request 27)](BE-Rates.md#stage-5-as-built-27-nov-branch-claudesleepy-dirac-dknzrp-stage5-pull-request-27) (BE-Rates)
- [Mill rate card, built in 24 Nov 2026](BE-Rates.md#mill-rate-card-built-in-24-nov-2026) (BE-Rates)
- [UI package B: numbers that could mislead a buyer (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-uiB)](BE-RightCost.md#ui-package-b-numbers-that-could-mislead-a-buyer-30-nov-2026-branch-claudesleepy-dirac-dknzrp-uib) (BE-RightCost)
- [Negotiation tracker: how it behaves now](BE-RightCost.md#negotiation-tracker-how-it-behaves-now) (BE-RightCost)
- [Negotiation pack (25 Nov, pull request 11)](BE-Pack.md#negotiation-pack-25-nov-pull-request-11) (BE-Pack)
- [Supplier page (26 Nov, pull request 18)](BE-Suppliers.md#supplier-page-26-nov-pull-request-18) (BE-Suppliers)
- [E-mail drafting (26 Nov, pull request 20)](BE-Suppliers.md#e-mail-drafting-26-nov-pull-request-20) (BE-Suppliers)
- [Print patterns costed with printing (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-print; GP's decisions)](BE-Purchases.md#print-patterns-costed-with-printing-30-nov-2026-branch-claudesleepy-dirac-dknzrp-print-gps-decisions) (BE-Purchases)
- [MCP server (26 Nov, pull request 21)](BE-Assistant.md#mcp-server-26-nov-pull-request-21) (BE-Assistant)
- [PostgreSQL the only store (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-pgonly; GP approved)](DB-Store.md#postgresql-the-only-store-1-dec-2026-branch-claudesleepy-dirac-dknzrp-pgonly-gp-approved) (DB-Store)
- [Stage 1 as built (27 Nov, pull request 24)](DB-Store.md#stage-1-as-built-27-nov-pull-request-24) (DB-Store)
- [Named blocks, step 1: the map (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-blocks1; GP approved)](DOCS.md#named-blocks-step-1-the-map-1-dec-2026-branch-claudesleepy-dirac-dknzrp-blocks1-gp-approved) (DOCS)
- [Where things stand](../HISTORY.md#where-things-stand) (history)
- [Rules (unchanged; all nine hold)](../HISTORY.md#rules-unchanged-all-nine-hold) (history)
- [Rules that have held throughout](../HISTORY.md#rules-that-have-held-throughout) (history)
