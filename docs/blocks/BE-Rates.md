# BE-Rates: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#be-rates). The rate master and everything that changes a rate: the rate tables, yarn and cotton prices, bringing prices in, dated yarn rates (a yarn's rate for a month), exchange rates, the mill rate card, mill cost sheets and their drafts, the bulk costing template.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Past yarn months from web indices (19 Dec 2026, branch claude/project-thread-8vm3c5; GP, 18 Dec 2026: "past yarn months come from the web readings, each kept on a person's OK"; not merged)

- `rules/yarn_backfill.py` (B1-B6): for a past month and each yarn with no dated rate in it, the latest month with prices that no
  backfill made (the anchor) x index(month) / index(anchor), to Rs 1; index(anchor) is the series' latest kept reading at or
  before the anchor (indices lag). Series: cotton -> the Textile Commissioner's Coimbatore combed count nearest (when on and
  kept) else WPI cotton yarn; polyester -> WPI synthetic yarn; viscose/modal -> WPI viscose yarn; wool -> WPI woollen yarn;
  PC/CVC -> WPI polyester cotton blended yarn, PV -> WPI polyester viscose blended yarn (both from April 2023 only); linen,
  other fibres and blends -> none, with the reason. Rs 1 at the anchor skipped. Months 2017-01 up to the month before the anchor.
- `GET /api/yarn-backfill?from=&to=` (dry run, writes nothing) and `POST /api/yarn-backfill {months}` (do:edit_rates): one
  transaction under the dated rates' lock, source "web backfill", Basis "⚠ From web: <series>, index ... x <anchor> price";
  a price held is never overwritten, a backfill only by a newer one with a changed figure; one change log line per month.
  Never Yarn_Rates. `yarn_prices.page` gains `web_fill` (an Admin, a month before the anchor) and each row `from_web`.
- Assistant: `yarn_backfill_preview` (read only) and `yarn_backfill_save` (a rate tool, [RATE RULE]).

Checked: ruff; check_server part yarnbackfill (checks/yarn_backfill_checks.py, made-up prices and readings) with FE-Market-Yarn's parts; blocks_check.

## The 1:31 PM rate and big yarn moves (18 Dec 2026, branch rate-push; GP's plan "Messages, @mentions and the 1:31 PM rate", sections 1 and 2b; not merged)

- `rules/fx_daily.py`: the afternoon's fetch starts at 1:30 PM (was 1:45) and tries every 5 minutes until 3 PM, then every 30 minutes until 6 PM, until today's FBIL rate is in (`pm_slot`); FBIL publishes at about 1:00 PM (docstrings fixed). A third switch, "1:31 PM notification: USD and EUR" (`fx_notify`, on, an Admin's).
- `rules/yarn_prices.py`: a Save, an upload or a message's Apply (`_commit(push=True)`; not Migrate, the first fill or a costing's yarn) into the month in use (R2) that moves a yarn 3% or more against its price in use before the save pushes "Yarn prices changed" once, in the background after the commit (`_push`, rules/notify.yarn_moved); a failure never blocks the save. Rs 1 on either side is never a move.

Checked: ruff; check_server parts fx_daily, notifications, market_today (BE-Notifications) and yarnlist, yarnsheets, messages (BE-Messages, FE-Market-Yarn); blocks_check.

## Market prices like a trading app, stage 3 (17 Dec 2026, branch dash17; GP's request of 17 Dec 2026; not merged)

- `rules/market.py`: one list of yarn (the month's Standard price vs last month), cotton (vs the previous reading) and exchange-rate (FBIL daily vs the previous working day) prices with history, for GET /api/market.
- `rules/cotton_sites.py`: the cotton sites read every day; CAI's Upcountry Spot Rates PDF read for Shankar-6 (from 4 PM, Monday to Saturday) through the safe fetch; a reading waits for a person's OK until that site's first reading is kept. GET /api/cotton-sites, POST /api/cotton-sites/switch, /read, /decide (do:edit_rates).
- `rules/rates.py` add_cotton: an optional variety.

Checked: ruff; check_server (BE-Notifications blocks: part market_today, notifications); check_browser market ("Market prices (GP 17 Dec 2026)"); blocks_check.

## Exchange rates fetched every working day (17 Dec 2026, branch fx17; GP's "Market prices like a trading app", stage 2, approved A-E; not merged)

`rules/fx_daily.py` (new): FBIL's reference rate for USD and EUR read every working day (its JSON, /wasdm/refrates/fetchfiltered, first day of last month to today) through `price_import._get`; ECB's (api.frankfurter.dev) kept as "ECB (backup)" when FBIL cannot be read, and FBIL's rate of the same day later takes its place. Each month's rate in fx_rate is the average of its daily FBIL rates ("RBI reference rate (average of N daily FBIL rates)", entered as "FBIL daily fetch", updated in place); a rate paid is never touched. On the notifications' timer: from 1:45 PM (every 30 minutes until today's rate is in, until 6 PM) and once from 6:30 AM, Monday to Friday, each try claimed by its slot. Switches "Fetch USD and EUR every working day" and "7 AM notification: USD and EUR" (both on), an Admin's (do:edit_rates). `GET /api/fx-daily`, `POST /api/fx-daily/settings`, `POST /api/fx-daily/fetch` (server.py). Checked: check_server part fx_daily (checks/fx_daily_checks.py), a fake web.

## "PPI is" dropped (16 Dec 2026, branch claude/newcost-elements; GP's card "Drop the setting, keep today"; not merged)

`masters.py`: "PPI is" is no longer a method setting (only "Overhead on" is added at its default); the costing reads neither "PPI is" nor "Finishing shrinkage"; a Settings table that still holds them keeps the rows (nothing deleted), never read. `rules/mill_cards.py`: a mill's card holds no setting (its Finishing shrinkage, answer 35, is gone from the Finishing chip; a Settings row sent is refused; a card's stored row is ignored). Checked: checks/millcards_checks.py, checks/fast_resolve.py, checks/sheets_save_checks.py.

## GP's cost table, stage 2 (14 Dec 2026, branch rc14-tables; FE-Rates-Ratecard brief parts T, M; GP's answers Q1-Q6; not merged)

New `cost_table.py`: the cost table's tables (Warp_Crimp, Dye_Wastage, Reed_Width, Weaving_Types in Rs a pick, Warp_Sizing,
Piece_Dye_Shades, Dye_Process, Finishing_Base), the seven weave types (Q1, Q2) and the rules. `apply` runs once in
masters.up_to_date (one rate version): Weaving_Rates, Sizing_Rates and Piece_Dyeing go (kept in earlier versions); Yarn_Dyeing's
Bleaching and Heavy dark become Scouring / bleaching and Extra dark; Print_Methods is Rs a metre on the ground (Normal, Pigment,
Reactive, Discharge; "Not selected" goes); Finishing_Rates holds the finish top-ups; the Dobby shafts rows go and Corduroy pile
cutting comes blank (a Placeholder, D5); Weaves gets the new groups and a Crimp line column. `masters.resolve` reads them all
(crimp line, wastage by dye type, reed width, weaving by type x Greige / YD stripe / YD checks, sizing by band and ply, yarn
dyeing with Warp / Weft dyed %, piece dyeing by shade x the fibres' process, a print's ground, finishing by GSM band and
mercerising plus the top-up); Class_Defaults gives process wastage, overhead and margin only. Pattern and loom uplifts are no
longer read. Mill cards (`rules/mill_cards.py`, M9): KEYS and chips on the new tables; a card holding figures on a replaced table
is moved once (one version, reason listing each drop); `cost_table_moves()` / `cost_table_moves_text()` list it, read-only.
`costsheet.py` drafts point at the new tables (Q5). Class_Defaults (GP, 14 Dec 2026, "Move today's rows to new types"): its rows
move to the weave types in the same one-time move, same figures and Basis (Dobby/Matt to both dobby lines; a clash keeps the
first, listed in the version's reason); masters.resolve reads the row of the costing's weave type (a dobby on 9+ shafts: Dobby
above 8 shafts); a card's rows move the same way and `cost_table_moves()` lists them (and the rate master's moves). `rules/rates.py`: labels, save checks, Dye_Process and Crimp line words.
Qlty-1: Rs 199.34 on the made-up rates. Checked: check_engine ALL OK (checks/cost_table_checks.py, the golden set updated with
the reason "GP's cost table, 14 Dec 2026"), check_server suite on BE-Rates, ruff.

## Yarn prices by month, the shared rules R1-R6 (14 Dec 2026, branch yarn-month-rules; GP's prompt of 14 Dec 2026; not merged)

GP: one yarn list, a price per month; Rs 1 means no price yet; a yarn a costing names that is not on the list is added at Rs 1;
Similar names. New `rules/yarn_prices.py` and its addresses on `rules/blend_routes.py`: GET /api/yarn-prices?month=, POST
/api/yarn-prices/{month} (one Save; the current month also writes Yarn_Rates, one rate version; 409 on an old stamp), POST
.../migrate, GET .../template, POST .../upload (Uploads page kind "Yarn prices"). Yarn_Rates gains Similar names and Dye charge
(`yarn_seed.yarn_columns`, through masters.up_to_date; `tools/make_up_masters.py` and the made-up `data/Rate_Master.xlsx` carry them).
`masters`: RS1 and its basis, `is_rs1`, `priced` (a count's, a fibre's or a scope's pick never lands on a Rs 1 yarn: no costing
moves), `find_yarn` (key or Similar name, case and spaces ignored) and `name_clashes`; resolve names each yarn by its key and puts a
yarn no name finds on a copy of the list (AUTO_YARN, R4). A month's price may be Rs 1 to Rs 20,000 (RATE_LIMITS stay for the market
file). The first fill fills the current month once at start (RIGHTPRICE_YARN_FIRST_FILL=off in the checks). The old addresses, the
dated rates' history, Market_Yarn and the MCP tools are unchanged. Checked: checks/yarn_month_checks.py (part "yarnlist"),
check_engine (Qlty-1 Rs 173.30).
Cold review fixes (14 Dec 2026): a yarn a costing added (source "costing") never makes a month one with prices (has_prices,
nearest months, the first fill); Migrate fills only the yarns with no dated rate in the month (Rs 1 where the source month has
none) and never overwrites one; R2 is one rule for Save, Upload and Migrate (`follows_today`: the month written is the latest with
prices up to this month, so Yarn_Rates follows it); a Save that changes nothing writes nothing; the page's counts add `no_price`.
A blank Rs/kg is Rs 1 on every old route too (the yarn table's Save, Bring in a yarn list); D14's refusal stays only for an old
blank row. R4 fires only inside `masters.costing_run()`: /api/bulk, Add to list, a file checked or its lines added (quote_job,
calculator.check, keep_passed) and the brain's background run; never on /api/cost (Create cost's live figures) or a page read.
A clash of Similar names is refused only when the change makes it (save, upload, the yarn table, a blend yarn added). A flush
that keeps failing waits (5 s x 2^n) and after 5 tries lets the yarns go with an error logged. TYPED_FIRM (True) keeps typed and
uploaded prices firm until GP answers.
After the page's real-server run (14 Dec 2026): an upload into a past month writes a rate version only when the yarn list
changes (a yarn added, or its Similar names, Composition, Count, Ne or Dye charge); a past month's prices alone are its dated
rates only (R2), as a Save of a past month already was. Server check added (yarn_month_checks).

## Names, not e-mails, track 14 package C (13 Dec 2026, branch look14-c; GP approved, with the server change; not merged)

GET /api/fx-rates: each rate's `entered_by_name` (rules/access.py add_names). The e-mail stays. Checked: check_server for this block; check_browser market (fx_names).

## Who saved it, by name (13 Dec 2026, branch look13-track6-fixes; GP's fix 2)

- GET /api/rates/versions and /api/mill-cards/{key}/versions: each version also has by_name; GET /api/freight-rates: each
  rate and each Default rate also has updated_by_name (the name in Users and roles, "" when none). Nothing else changes.

## Stage 1 review fixes (12 Dec 2026, branch dec11-stage1; the cold review of stage 1; not merged)

rules/mill_cards.py: a card figure is read by the one rule (rates.typed_number) on the card's Save and the chip's Save ("1,45", "0x10", "1e2" refused). GET /api/mill-cards/{key} gives rates_version; the card's Save takes base_version and refuses with 409 (STD_MOVED) when Standard rates were saved since, checked again inside the write. A row not sent keeps what the card holds (as before; now said and checked). rules/freight.py batch: a supplier code with rates kept under its factory location keeps that location: a change or a clear is refused, naming the code and the location (docs/specs/dec11-decisions.md). Checks: checks/sheets_save_checks.py (part "sheets").

## Dec 11 review: one number rule for a typed figure (track 3, branch dec11-t3-sheets) (12 Dec 2026, branch dec11-t3-sheets; the lead's cold review; not merged)

rules/rates.py typed_number (TYPED_NUMBER): a plain decimal, commas only as real grouping (Indian or Western); "1,45", "0x10", "1e2", Infinity, NaN and spaced figures are refused. It reads every table figure of PUT /api/tables and a mill card's save, the freight rates (rules/freight.py rate_number: "3,25" is no longer Rs 325/kg) and Tool unsure (BE-Settings). Checks: checks/sheets_save_checks.py (part "sheets"). Confirm review: the pattern is ASCII-only (re.ASCII; no other script's digits, as on the page). A Settings row stored as a number (K, a tolerance) refuses words or "1,45" through PUT /api/tables (the API and the assistant's path too), naming the row. checks/sheets_save_checks.py runs the page's typedNumber (node) and typed_number on one table of inputs so the two rules cannot drift.

## One Save, one version: the three sheets' server side (12 Dec 2026, Dec 11 track 2, branch dec11-t2-save; not merged)

GP's prompt part D with the answers 2a, 3a, 4a and 5a (docs/specs/dec11-questions.md). New: `PUT /api/tables` (`rules/rates.py` save_tables): several Standard tables in one rate version, all or none, each checked as `PUT /api/table/{sheet}` checks it (`_checked`, shared); a table sent unchanged is skipped; the `source` is written as Basis (Supplier cost ratios: Source) on changed and new rows only and is needed only then; the reason "Tables edited: <sheets>"; the example fabric costed on each changed table alone, then all together, so a refusal names its table; refusals name the table (its label) and the row ("row 7 (Plain / Check route)"). A changed Placeholder row takes the source as Basis and the answer lists it (`placeholders_cleared`, answer 2a); `"check": true` checks everything, saves nothing and lists every refusal. A Standard row a mill's card holds figures for cannot be removed, naming the mills (answer 4a; also on `PUT /api/table/{sheet}`). Supplier cost ratios' repeats are keyed on Supplier + Year (answer 5a). Typed figures may carry Indian commas (both addresses). `POST /api/mill-cards/{key}/save` (`rules/mill_cards.py` save): every changed card table, and Finishing shrinkage, in one card version (reason "Card saved for <mill>: <sheets>", chip ""); a figure changed from what the card held needs the source; a blank names the table and the row; check: true as above. `POST /api/mill-cards` takes `copy_from` (a card's figures still differing from Standard, each row "Copied from <mill>"). `POST /api/freight-rates/batch` (`rules/freight.py` batch): lanes, the Default and factory locations in one transaction; From blank is today; a rate equal to the lane's own in force on that date is not added again; a location is per supplier code and two in one Save are refused (answer 3a); one costing again after. Kept: every address and tool of today.

After the cold review: freight takes only a finite Rs per kg everywhere (`rate_number`: NaN and infinity refused, also on POST /api/freight-rates and /default). `rate_for` (now `lane_rate`): a factory location's lane counts only from its first rate's day; before it the code's own lane keeps its rate, so a rate added for a location never changes purchases the code's own lane already priced; a day before every code lane's first rate takes the earliest-starting one (GP's 2 Dec rule kept). The batch skips a rate as "equal to the rate in force" only when the rate in force on its From day (that same lookup) is of the very lane it would be stored under (same code and location, or same mill group); the same lane twice in one Save is refused; the stored locations are read again inside the write (409 if changed). PUT /api/tables takes only the three sheets' tables (rate card tables, Settings, Weaves, Supplier_Benchmarks), each as {columns, rows}. A mill's sheet's Save keeps the card's figures for columns not sent. copy_from "Standard" in any case.

Checked: check_server's new part "sheets" (checks/sheets_save_checks.py, on the made-up master and purchases): two tables in one version with the source as Basis and the Placeholder row listed; 409 from an older version; a blank figure refused naming the table and the row; Settings + Weaves in one version without a source; Indian commas; Supplier + Year; a card from Standard 0 differ, one change 1 differ, a copy "Copied from <mill>"; × refused with card figures; freight two lanes + Default = three dated rates, none overwritten, the same Save again adds nothing; Qlty-1 = made_up.QLTY1 on Standard and on a made-up card. Parts rates and millcards, access and assistant pass.
## Plain before Siro; dated rows left out (12 Dec 2026, part K after the second review; track 6, branch dec11-t6-yarn; not merged)

`rules/dated.py` intake: a row on a yarn with no price yet is left out with its reason (`no_price`), the other rows go on.

## A yarn with no price yet after the cold review (12 Dec 2026, part K; track 6, branch dec11-t6-yarn; not merged)

After the cold review: a dated rate (typed, brought in, or from the market history) for a yarn with no price yet is refused in words (`rules/dated.py`); setting a price on a yarn that had none is recorded as "price set", not "yarn added" (`rules/blend_rates.py`). Checked: checks/yarn_list_checks.py (the dated rate refused; a made-up Buyer and Viewer get 403 on the yarn list with user roles on); checks/millcards_checks.py (a card's shrinkage still moves the weft with PPI Greige).

## Yarn prices in GP's yarn list format; a yarn with no price yet (12 Dec 2026, GP, part K; track 6, branch dec11-t6-yarn; not merged)

Part K (GP, 12 Dec 2026). A yarn with no price yet (D14, K11-K15): Yarn_Rates' Rate Rs/kg may be blank (`rules/rates.py`, only that column; a word or 0 still refused), its Basis then "No price yet" and no Rate date; `masters.py` refuses to cost on it unless an override is typed; it goes out as null, never NaN (`costsheet.py`, `rules/blend_rates.py`: not confirmed). Bringing in GP's yarn list (K16-K17, GP's answer Q13a): `rules/yarn_list.py`, `POST /api/yarn-list/upload` (do:edit_rates, on `rules/blend_routes.py`): the yarns the master has not got are added (key = Composition + Count, the resultant count the file's or read from the count), with no price yet where the file has none; a Rs/kg in the file is kept with the source typed as its Basis, or "Placeholder: from <file name>" when none is typed; one rate version for the file, a row on the Uploads page (Yarn prices), the rows not added named with the reason. Checked: checks/yarn_list_checks.py (check_server's part "yarnlist").

## No finishing shrinkage on the warp (12 Dec 2026, GP; track 6, branch dec11-t6-yarn; not merged)

GP, 12 Dec 2026: no finishing shrinkage on the warp. `masters.py`: the "PPI is" note reworded (a Settings row holding the old words is read with the new ones, no rate version written); the shrinkage line of a costing's sources and notes appears only with PPI Greige. `rules/mill_cards.py`: a comment. A mill card's shrinkage figure now moves a costing only with PPI Greige (checks/millcards_checks.py checks that, and moves a Finishing rate instead).

## The template's example row names a made-up supplier (12 Dec 2026, dec11-t4-server; GP's Dec 11 job, part I)

A Bulk upload line needs a Supplier (part I), so the upload template's example row (Qlty-1) now names a made-up supplier
("MU Example Mills", `masters.TEMPLATE_EXAMPLE`) and passes as it is. `EXAMPLE_ROW` itself (Create cost, Qlty-1's cost,
the checks) is unchanged; no rate changed. Checked: the RightPrice template check in check_server.py (as it is: added; with
the Supplier blanked: "Not added: Supplier missing").

## Two saves of the rates at once: one refused, no change lost (10 Dec 2026, improvement round track 1; not merged)

Two people saving the rates at nearly the same moment lost one change without a word: each save read the rate master, changed one sheet and wrote the whole master back as a new version. Now every save of the rate master (`rules/rates.py` save_table, add_cotton, intake_add; `rules/costsheets.py` costsheet_apply) goes through `save_masters(m, base=...)`, which writes inside the rates' write transaction only if the latest rate_version id is still the one `m` was read at (`common.get_masters_at`); otherwise 409 and nothing is written. A page may send `base_version` (the rate_version it read; GET /api/table/{sheet} gives it): a save since is refused at once with "Someone saved the rates since you opened this page. Reload to see their change, then enter yours again." Without it (cotton prices, Bring in prices, cost sheet drafts, older pages, the assistant) the save is still refused if the rates change between its own read and its write. Each save answers with its new `rate_version`. Blend yarn prices (stamp, checked in the transaction) and Go back (in_use_id) were already guarded; freight, exchange rates, dated yarn rates, the app settings and Create cost checks do not write the rate master.

After the cold review: PUT /api/table/{sheet} (a page) without base_version is refused once the table is sound (409, "This page is out of date: reload it, then enter your change again."); a save with no base_version given (the assistant, cotton prices, Bring in prices, drafts) that meets a save made while it worked gets "The rates changed while this was being saved: try again." `masters.load_at()` reads the version id and the workbook in one statement (`load()` is its tables).

Checked: check_server's part "rates" (checks/rate_conflict_checks.py: two saves from the same version give one success and one 409 with the first change kept, also inside the write itself; a stale cotton price refused; six requests after a change read the rate master once), check_browser's section "rates" (checks/rate_conflict_browser.py: the 409 shown on a Rate card chip, every typed figure kept, nothing saved).

## Faster costing: lookups kept per table (10 Dec 2026, track 3 of the improvement round, branch worktree-agent-aaaea7718d749df23 for claude/improve-1796887453; not merged)

`masters.resolve` read its rate tables with pandas on every costing (`set_index` on eight tables, `setting()` filtering
Settings six times, `lists()` rebuilt each call): 98% of a costing's time. Each lookup is now the very same pandas
expression, worked out once per table object and kept (`masters._once`, `_loc`, `setting`, `_lists`). A table is never
changed in place (every change copies it and puts the copy in: mill cards, what-if copies, drafts, saves), so a table
object kept is the table as read; a new rate master, a mill's card (`rules/mill_cards.py` makes new tables for the ones
it changes) or a what-if copy brings new table objects and new lookups, and the tables a copy shares keep theirs.
`masters.lists()` now gives a copy (its callers may change it); `masters.FAST = False` works everything out each time
as before; `masters.forget()` drops what is kept. No figure moves: every answer is the same to the last digit.
Measured on the made-up rate master: Qlty-1 10.1 ms a costing before, 0.16 ms now; the made-up mix (golden set, the
made-up PLM fabrics, 400 variations, Standard, a card, a what-if copy, dated rates; 2,301 costings) 8.7 ms before,
0.66 ms now; a synthetic load of 10,000 constructions as the brain's costing step runs them (cost, shown, compact, JSON;
a quarter on a mill's card, half on a month's dated rates) 148.4 s before, 3.9 s now (14.8 ms to 0.39 ms each).
The brain's whole run on the full-size database was not timed here (made-up data only, rule 3): its costing step is what the synthetic load measures; the live run (about 57 s for 10,828 codes, 98% of it in resolve) should drop to a few seconds.
Checked: check_engine.py ALL OK (Qlty-1 on GP's method, the golden set) with the new `checks/fast_resolve.py` (824
costings both ways, each repr the same; a table put in place of another is followed at once; a broken memo key fails
it); the 2,301 costings above compared with origin/main's code: none differs; ruff; blocks_check; check_server suite for
BE-Rates, BE-Engine, BE-RightCost, BE-Calculator.
After the cold review: the lookups are kept for up to 1,024 table sets, the oldest dropped first (no more wiping all
at 256), and each table is held weakly, so a superseded rate master or what-if copy is freed and its lookups go with it
(checked: the tables of a loaded master and of a card, let go, are freed and their lookups dropped). The cache's steps run under a lock (checked: 8 threads on a 3-entry cache, every answer the same); a table that cannot be held weakly is worked out each time. The 10,000-construction
load: 4.8 s with this (0.48 ms each); the 2,301 costings still all the same as origin/main's.

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

Cotton price, exchange rate, dated rates, blend rates, freight and the yarn sources take India's today; `rate_versions.when_words` ("last saved") is India time in the one style; `app_settings._day` is `common._day`. Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## IA v3 part F: a rate card per mill (9 Dec 2026, branch claude/peaceful-gates-22pf80-t4-millcards; GP's spec part F and answers 24 to 40; not merged)

`rules/mill_cards.py`, the one rule: a costing for a mill uses its card (Standard's tables with the card's changed figures
over them, `masters_for(mill)`), else Standard rates. A card holds only changed figures (answer 24), each with its own Basis
(answer 25), on the 14 Rate card tables and Finishing shrinkage (answers 33, 35); every other setting stays one for all.
A card is keyed by the mill key (`rules/mills.py`, answer 40). One chip's save is one version (answer 38); remove and Go back
(do:restore_rates) are versions too (answer 39). `masters.cost` says which rates (`rates_card`). Every costing path follows
the mill on the row: Create cost, quotes (Supplier, else the upload's Mill), purchases (brain: one card's code as before,
a code from mills on different cards costed per mill and metre-weighted, answer 26), What-if, break-ups, meeting sheet,
club orders, supplier page, fabric page, Fab group pages, Fabric cost ahead, Compare, the bulk template, Claude's tools,
the pack and the quote alerts. Mill cost sheets of a mill with a card are set beside and applied to that card (answer 28).
`rules/freight.py`: Standard rates' dated default Rs per kg (F4), empty at first, used where a lane has no rate.
`rules/mill_card_routes.py`: the addresses, each with its permission. With no card every figure is as before.
Checked: check_server part millcards (GP's F8 on made-up data), check_engine.

Cold review fixes (same branch): the cards are read once per run or list and at most once a second by a row's costing (a
brain run with no card no longer asks the store once a purchase line); a card's own key is never keyed again
(`mill_cards.to_key`: `mills.mill_key` is not idempotent, "express" to "expres" to "expre"); a save or removal built on a
card read before another save is refused (409) even without in_use_id; the brain costs a code bought from mills on
different cards per mill, the row's own mill first (its verdict, alt_cost and rates_mill on one card); Fabric cost ahead's
"with sheets" puts the sheets' drafts on the row's mill's card; the Calculator's rate card check reads the mill's card's
terms; Mill cost sheet drafts are all checked before any is written (Standard's and each card's, one transaction for the
cards). Known, not changed: a card is keyed by the mill key of the day it was added; should `mills.mill_key` later learn an
alias for that name (names cut at 24 characters), the mill's rows would key differently from its card until the card is
added again under the new key.

## IA v3 part E, Rates and settings (9 Dec 2026, branch claude/peaceful-gates-22pf80-t3-rates; GP's spec docs/specs/ia-v3.md part E and the check round's answers; not merged)

`GET /api/rates/versions` opens with page:rates (Rates and settings; IA v3 E7) instead of page:prices. Nothing else changed.

## Repo clean-up, PR 69 review (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "Repo clean-up"; not merged)

`rules/dated.py`: the market file's path is found at each preview, load and page (`market_path()`), so a real file
copied into /home/rightprice-data/inputs is used at once, no restart. `paths.py`: `$RIGHTPRICE_DATA/inputs` is searched
first even when SHOULD_COST_INPUTS is set (a server's real file always wins); `made_up(path)` is kept per path, size and
modification time, so a page does not open the zip again. `rules/rate_versions.py`, `masters.up_to_date`,
`mill_sheet.apply`: going back to a rate version without Mill_Sheet_Terms carries the newest version's table forward
(and says so), never an empty table. Checked: check_server part layer (made_up_data_checks), suite BE-Rates.

## Repo clean-up, follow-up (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "Repo clean-up"; not merged)

`rules/dated.py`: SURE no longer names a spinner. `sure_spinner()` is the one supplier of the market-history dated
rates the database already holds (live keeps matching its own spinner after a deploy, with nothing to set), else the one
spinner of the file's 100% linen standard rows, else none (the load says so). `market_file_usable()`: a made-up market
file is not offered (page `market_file` None) and its load is refused with 409. Live reads the market file only on an
admin's "See what it holds" / Load (and the assistant's dated_market tools), never at startup or on a page.
`docs/Mill_Rate_Card.md`: every figure is now the made-up card of rate_card.py and Mill_Sheet_Terms; real rate-card
figures in other notes went too. Checked: check_server part layer (made_up_data_checks), suite BE-Rates, check_engine.

## Repo clean-up (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "Repo clean-up"; not merged)

GP: no real supplier or mill name, vendor number or business figure stays in the repository, so that a later history rewrite can scrub old commits with one fixed list; real mill names were replaced by made-up ones ("MU ...") throughout. `data/Rate_Master.xlsx` is now fully made up (tools/make_up_masters.py, same sheets and columns; its Mill_Sheet_Terms row is
the made-up mill "MU Arc" at Rs 0.70 an end, Rs 1.05 a pick, Rs 1.15 above 90 picks). `rate_card.py`: the card's figures are
made up (Rotary 14, Digital 36, dobby 6/9, top beam 12, chambray 8, small lot 9/6/3 %, discounts 3/4/5, made-up finish
upcharges). `masters.load`: the rate master that comes with the code reaches a database only through the new
`store.begin_rates`, which writes inside one transaction only when the database has no rate version at all, so a deploy
never adds to, changes or replaces a server's rates (live is at rate_master_version 3). `paths.py`: `find` looks first in
`$RIGHTPRICE_DATA/inputs` (on Azure `/home/rightprice-data/inputs`, where the real market file now goes); `made_up`,
`made_up_refusal`: a workbook marked "RightPrice made-up data" is refused as data unless RIGHTPRICE_MADE_UP_DATA=allow
(the checks). `rules/dated.py`: `market_load` refuses the made-up market file (409); the surely matched spinner
is data, not a name in the code (see the follow-up below).
Checked: check_engine.py (expectations moved to the made-up figures; golden set updated with a reason line), check_server
part layer (made_up_data_checks), focused suite parts.

## Part P1, the cold review of PR 68 (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "P1"; not merged)

`rules/freight.py`: split_supplier uses mills.split_vendor (SAP's shape only, stripped once; one rule with mill_key).
Checked: check_server part p1.

## Part P2, the review of 3394deb (4 Dec 2026, PR 62, branch claude/sleepy-dirac-dknzrp-p2; not merged)

Going back to a version older than the code stored that version as it was; the rates' next read (a GET) then brought it up to date and saved one more version itself, with no change record, and the next go-back was refused as stale. Now `rate_versions.restore` keeps the version brought up to date (`masters.up_to_date`, split out of `_add_missing_tables`, saving nothing; `masters.workbook`), says so in the answer, the version's reason and the change record (`brought_up_to_date`), so no read saves a version after it. A version holding the same rates as the one in use is refused (400) by the address and the assistant's tool alike, not only on the page. The earlier versions' fold says "the AI assistant can list them all" (no tool name). Checked: check_server part p2 (a made-up version without Fibre_Factors gone back to; six reads after it save nothing; the same rates refused) and the assistant part; check_browser section p2.

## Part P2, the gap study's rows 7 to 16 (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-p2; not merged)

`rules/rate_versions.py`, a part's Router: `GET /api/rates/versions` (the version in use, who saved it, when and why, and the ones before it) and `POST /api/rates/restore` (do:restore_rates, an admin's alone, refused while user roles are off): an earlier version's workbook copied in as a new version, the one in use kept; refused if it no longer costs the example fabric (400), if the rates were saved since the person looked (409), for the version in use (400) or one not there (404); the change record written in the same transaction. No new table: rate_version already holds every version. A reason the app wrote itself is shown in plain words ("The rates the app started with"). The assistant's `rate_versions` and `go_back_to_rate_version` (confirm="GO BACK"). Checked: check_server part p2 and the assistant part; check_browser section p2.

## Blends: the cold review of PR 59 (3 Dec 2026, branch claude/sleepy-dirac-dknzrp-blends)

- Ply metric counts read either way round ('48/2 Nm', '60/2 NM', '100/4 Nm': two-, two- and four-ply), not as Nm 2 or 4.
- 'Polyurethane' is elastane (grouping.FIBRE), never polyester through "poly".
- Two yarns of one count: the one on a confirmed rate is used, not the placeholder (`_nearest`'s tie-break).
- A blend yarn typed with its count in another spelling ('polyester' '40s') is the master's yarn (Polyester 40S): matched on
  family, Ne, kind and ply-ness; a new one is written as the master writes counts (`blends.norm_count`).
- Prices > Blend yarns: an upload with a large move not confirmed saves nothing, so its confirmed pass saves every good row at
  once (it was refused for a changed stamp). A save writes the rate version, the entry (db/040) and the change record in one
  transaction under the rate master's lock, checking the stamp there: two editors cannot overwrite each other, and the rate
  version named is the one made.
- Lea stays 300 yards a pound (Ne x 840/300: 40 lea is Ne 14.2857), as the reviewer confirmed.

## Blend yarn prices (3 Dec 2026, branch claude/sleepy-dirac-dknzrp-blends; not merged)

The fibre yarns a blend is costed on are rows of `Yarn_Rates` with a fibre family as their Blend (`blends.apply`, from
`masters._add_missing_tables`, once: ten placeholder yarns, each at its reference ratio x the cotton yarn of the nearest count,
its Basis saying so; the sheet `Fibre_Factors`; the Settings row "Blend yarn count tolerance", 0.15). No existing rate
changed. `rules/blend_rates.py`: Prices > Blend yarns (`GET/POST /api/blend-yarns`, the template and its upload): a price
needs its source (rule 4) and the page's stamp (409 when the blend yarns changed since), a move to more than twice or under
half the rate in use needs confirming; every save is a new rate version, and every change (typed, template, assistant) is
recorded with the rows taken and the rows turned down by number (db/040). MCP: `blend_yarn_rates`, `set_blend_yarn_rate`,
`upload_blend_yarn_prices`. The four addresses are in `rules/blend_routes.py`, a Router of foundation/parts.py put on the app by one line of `server.py`, each with its permission (none in access.py ROUTES); every price saved is also kept in the change record (audit_log, entity blend_yarn_rate)
(merge safety: the three builders' parts each in their own modules). `Fibre_Factors` is edited on Rate tables like every rate table (no factor below zero).

## Part F1, "the brain" (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-f1; GP's decisions of 1 Dec 2026): freight rates by lane

GP: prices paid (invoice prices) include freight and exclude GST; freight is a table by lane, not one number, in Rs a kg.
`rules/freight.py`: a lane is the mill's factory (the purchase line's SAP supplier code; a factory location where one code
serves several: `supplier_location` gives a code its default location) to the receiving plant (the line's SAP Plant, now
kept on each line). Lookup for a line, the rate in force on its order date (latest valid_from on or before it): supplier code
and location, plant → supplier code, plant → mill group, plant → none ("Freight not set: the difference includes freight").
Rates are never overwritten. A fabric's freight a metre = rate x kg a metre (GSM x finished width in m / 1000, from its
costing); a code's rate over its lines is metre-weighted, not set if any line has none. Lines bought per kg compare per kg.
Page Prices > Freight rates (edit per row and the suppliers' locations: Admin and Rates editor, `do:edit_rates`; Excel
template of every lane seen in the bulk purchases, filled and uploaded, each row checked: a number 0 or more, a lane of the
purchases, a date; rejects listed). MCP: `freight_rates`, `set_freight_rate`, `set_supplier_location`.

## Stage 5 as built (27 Nov, branch claude/sleepy-dirac-dknzrp-stage5, pull request 27)

GP's decision: purchase orders on the rates of their order month; quotes and Cost a fabric on today's rates; each costing
says which. **Built so; no rate in the rate master changed, no calibration proposal applied.** A cold review found seven
faults; all were fixed the same day (below, "After the cold review").
- **Dated yarn rates** (`db/005_dated_rates.sql`, `data_dated.py`, `rules/dated.py`): one rate per yarn per month, in the
  database only (on the files every dated endpoint answers 503 saying it needs a database, and every costing falls back).
  Three ways in, each kept with its source: typed on Prices > Yarn prices (saying what it rests on: a circular, a price
  list, a quote, an invoice, another document, or no source, which keeps it a Placeholder); "Add as dated yarn rates" on
  Bring in prices; "Load" of the market history in hand. A replaced or removed rate is kept, marked. The rule for the
  rate of a month is on the Yarn prices page and in `rules/dated.py` (RULE).
- **The market history** (`inputs/Yarn_Inteliigence_Master.xlsx`, Yarn_Master, 5,275 prices, every date read; the Year
  column is wrong on 227 rows and the date text is used): only MU Linen Co 100% linen 40 and 60 lea, standard (June 2026)
  surely match a yarn of the master (fibre, blend, count, kind and spinner checked, rupees a kilo, Rs 50 to 5,000). Left
  out with the reason shown: raw cotton 3,312, polyester filament 806, semi-combed cotton 613 (the master does not say
  semi-combed: question S5-1), viscose and modal 463, cotton/viscose 78, linen 44 lea 1. **Nothing is loaded until
  someone presses Load** (the live database has none yet).
- **Costing on a date**: `masters.cost(sel, m, on=<date>)`; without `on` nothing changes (check_engine.py proves it,
  with the seven V1 qualities). With it each yarn is on its month's dated rate, else today's, and `rates_of` says so per
  yarn. Right cost's 1,696 purchase-order verdicts, the supplier page's purchase questions and the MCP brief use the
  order month (the month holding most of a code's metres, from the purchase file; the earlier on a tie, which 60 codes
  have, said on the row); `/api/cost` takes `_rates_on` only from a purchase order's Negotiation tab. Cost a fabric shows
  "Today's rates: the rate master in use". The negotiation pack holds fabric-list rows only (quotes), on today's rates.
- **What shows a different figure: nothing today.** There is no dated rate for Aug to Nov 2026, so all 1,696
  purchase-order costings (Aug 200, Sep 1,047, Oct 336, Nov 113 by order month) fall back to today's rates, equal to the
  paisa, line by line (check_server.py proves all 1,696 on files). What is new on screen: each purchase order says its
  order month and that today's rate was used ("Rates of" column in Right cost and its spreadsheet, the detail page); the
  supplier page says which rates its purchases are on. Once a dated rate with a source is entered, the purchase orders of
  that month on that yarn follow it (should-cost, gap, verdict, placeholder column), and say so.
- **After the cold review** (27 Nov): (1) a dated rate entered with no source stays a Placeholder: on Cotton Slub 20S at
  today's figure it had flipped 117 verdicts; now none moves (checked on all 1,696 rows). (2) Bring in prices reads the
  document's own date (its name or its text) and says where from; with no date read, "Add as dated yarn rates" makes the
  person choose the month, and asks once whether the prices include GST. (3) The brief says when its usual range is on
  today's rates and its should-cost on a dated month; the dashboard says panels 1, 2 and 4 are on today's rates and how
  many orders Right cost costs on a dated rate. (4) The split test was re-run (below). (5) A market rate a person
  removed is not brought back by Load, and a Load that changes nothing writes nothing (no verdicts worked out again).
  (6) The market match checks blend, material, kind and spinner, the unit and the Rs 50 to 5,000 range. (7) A typed
  range is its midpoint (a different rate typed with it is refused); ties are said; Right cost's help, list and spreadsheet name the rates.
- **The calibration test re-run** (`calibrate_splits.py`, `pilot/Held_Back_Splits.xlsx`, `docs/HELD_BACK_SPLITS.md`):
  by construction (a stand-in for stage 2's Fab groups, `construction.py`) and by time with each order line on the side of
  its own date. **No measurable gain from the draft on any fair split**: on unseen constructions 29 fabrics come within
  10% and 23 drop out (+1.1 points, 95% interval −4.7 to +8.4); by time +1.3 (−2.1 to +4.9). Within 5% falls on the
  construction split; piece-dyed satin gets clearly worse; the printing and order-size proposals change with the split.
  Today's rates fit later months worse (median gap −4.8% in Aug to +3.9% in Nov).
- Left as they are: the tracker card on a purchase order still says "today's should-cost" (true until a dated rate
  exists for its month); `python store.py export` does not write dated rates (the files have no place for them); the
  usual ranges stay on today's rates (said on the brief and the dashboard, not worked out again on dated rates); dashboard
  panel 3 is still cotton only; Right cost's purchase-order rows not on a dated rate show the pilot's stored figures, which
  predate any later rate edit (as before stage 5); a side-panel entry was not added (question S5-6).

## Mill cost sheets (26 Nov, pull request 16)

Prices > Mill cost sheets. A mill fills one row per fabric in the template (its yarn, sizing, weaving,
dyeing and finishing rates, wastage, overhead, margin and price). Each row is set beside the rate
master with each rate's basis, and the should-cost is worked again on the mill's own figures against
its price. Where the figures differ from the rate master, a draft change is made (the median of the
mills' figures for that rate, with the sheets behind it). Nothing changes until GP ticks drafts and
presses Apply (asked twice); the rate master is copied with the date first, and the new rate's Basis
names the mills. A wastage, overhead or margin for a route and weave the rate master has no row for
adds that row (today such fabrics fall back to the placeholder Default row). `costsheet.py`.

## Mill rate card, built in 24 Nov 2026

The card is in [docs/Mill_Rate_Card.md](docs/Mill_Rate_Card.md), with a table of how each section is used.
Two things about it are unconfirmed: which mill it is from, and that its per-end and per-pick
figures are the price change for one extra end or pick.

### What changed

- New drop-downs, on screen and in the bulk upload template: Print method, Dobby shafts, Top beam,
  Weft (yarn dyed), Rate card quantity. Finishes carry the card's Rs per metre.
- New rate master sheets: `Print_Methods`, `Dobby_Charges`, `Weft_Options`, `Quantity_Terms`; a new
  column in `Finishing_Rates`; one new row in `Settings`. Added by `python rate_card.py`.
  Backup: `data/Rate_Master before rate card 20261124-0914.xlsx`.
- **Printing keeps the calibrated Rs 390 per kg by default.** Print method is optional: only when
  Rotary or Digital is chosen does the card's Rs per metre take the place of the per-kg rate, and
  the cloth then carries preparation at the RFD rate (Rs 60 per kg, a placeholder). A first version
  made rotary the default; that under-costed every print by 10% to 35% and was withdrawn.
- Every card item is added to the price and not marked up. Each is its own second-level line in a new
  bucket, "Upcharges and quantity terms".
- Defaults charge nothing. `check_engine.py` prints ALL OK: the seven V1 qualities match to the paisa,
  and 22 further checks confirm each card item adds what the card says.
- Order size and the card's quantity terms are reconciled by using one or the other, never both
  (see "Quantity" below).
- The live server keeps its own rate master. The app adds the rate card tables to it the first time
  it opens after the merge, after saving a dated backup beside it; every rate on the server,
  including the printing rate, is kept. Tested against a copy of the pre-rate-card master with one
  edited rate.

### What the pilot could and could not set from PLM

| Input | Set from data? | How |
|---|---|---|
| Finish | Yes | PLM finish name. Unrecognised finishes fell from 303 to 66 |
| Rate card quantity | Yes | Metres of the fabric code across all orders, 1 Aug to 23 Nov. Not the size of one order, and split deliveries cannot be told apart |
| Weft (yarn dyed) | Partly | 357 checks and horizontal stripes: dyed. 5 chambrays: undyed, by definition. **560 stripes, solids and textures: PLM does not say; left as dyed** |
| Print method | **No** | Not in PLM. None is set, so all 219 prints stay on the printing rate per kg |
| Dobby shafts, top beam | **No** | Not in PLM. All 394 dobbies left at no charge |

### Results

1,582 fabrics, held-back third 517. Gap is purchase price above should-cost.

| | Before | After |
|---|---|---|
| All: median gap | −0.5% | 1.5% |
| All: within 5% / 10% / 20% | 28% / 48% / 79% | 30% / 53% / 79% |
| Held-back: median gap | −1.5% | 0.7% |
| Held-back: within 5% / 10% / 20% | 27% / 47% / 78% | 27% / 51% / 77% |

The known over-costed groups:

| Type | Fabrics | Median gap before → after | Within 5% | Within 10% | Within 20% |
|---|---|---|---|---|---|
| Yarn-dyed plain | 220 | −13.9% → −10.4% | 7% → 14% | 19% → 38% | 86% → 90% |
| Yarn-dyed plain, held-back | 71 | −13.9% → −10.4% | 6% → 16% | 20% → 35% | 86% → 90% |
| Printed twill | 64 | −6.1% → −7.0% | 0% → 0% | 9% → 13% | 50% → 53% |
| Printed twill, held-back | 20 | −10.4% → −10.5% | 0% → 0% | 5% → 5% | 55% → 55% |
| Printed plain | 23 | −22.3% → −22.3% | 39% → 26% | 39% → 39% | 43% → 43% |
| Printed plain, held-back | 10 | −25.6% → −25.0% | 20% → 10% | 20% → 20% | 30% → 30% |

Other types, all fabrics, median gap and share within 10%: yarn-dyed dobby −1.7% → 1.4%, 47% → 58%;
yarn-dyed twill −0.2% → 3.1%, 70% → 70%; yarn-dyed oxford −2.6% → −0.7%, 46% → 39%;
piece-dyed plain 0.2% → 2.0%, 67% → 72%; piece-dyed twill 4.3% → 5.2%, 52% → 52%;
piece-dyed satin 3.1% → 5.1%, 57% → 57%; printed satin 0.1% → 0.1%, 75% → 70%.

Step by step (sheet "Rate card steps" in `pilot/Pilot_Results.xlsx`), all fabrics:

| Inputs | Median gap | Within 10% | Within 20% |
|---|---|---|---|
| Before | −0.5% | 48% | 79% |
| Finishes from the card | −0.5% | 50% | 80% |
| ...and weft from the PLM pattern | −0.5% | 50% | 80% |
| ...and rate card quantity in place of slabs (the result) | 1.5% | 53% | 79% |
| What if every print were rotary | 3.1% | 49% | 72% |
| What if every print were digital | 2.3% | 50% | 79% |
| What if weft were undyed wherever PLM does not say | 3.5% | 52% | 75% |

### What did not improve

1. **Printed twill and plain are still over-costed** (−7% and −22%), as before the rate card. The
   card's print charges are not the fix as they stand: with every print on rotary all print types
   become under-costed by 10% to 35% (twill 27%, satin 35%), and with every print on digital twill
   fits (3.2%) but satin does not. Either the cloth under a print is costed too low when the card's
   method is used (preparation is a Rs 60 per kg placeholder), or these prints are priced above the card.
2. **Yarn-dyed plain is still over-costed by 10%.** The weft input did almost nothing, because the
   over-costing is the same on checks, where the weft is certainly dyed, as on stripes. Of the 220
   fabrics, 175 are Amsler 24s or slub 24s from two mills. The gain that did come was from quantity
   bands and finishes. The Amsler and slub yarn rates, and the higher wastage, overhead and margin
   given to yarn-dyed plain (5%, 5%, 8% against 3%, 4%, 7% for twill), are the next places to look.
3. **Yarn-dyed oxford** within 10% fell from 46% to 39% although its median improved.
4. **Yarn-dyed twill** median moved from −0.2% to 3.1% and its share within 5% fell from 46% to 35%.
5. **The whole level moved up about 2 points** because the card's quantity terms price a mid-size
   order lower than the slabs did. The weaving rates were calibrated with the slabs in place.

### Quantity: how order size and the card are reconciled

The order size slabs (+9 points below 1,000 m, +2 from 1,000 to 3,000 m) were measured from purchase
orders before the card. They already hold whatever small-lot premium and volume discount the mills
gave, so adding the card's terms on top would count quantity twice.

- **Now:** one or the other. When a rate card quantity band is chosen, the order size slab is not
  charged (Settings: "Order size slabs with rate card quantity" = Replaced). The pilot uses the card
  wherever it has a figure and the slab elsewhere (yarn dyed below 500 m, prints and piece dyed below
  1,000 m, where the card takes no orders).
- **Proposed, in the draft, not applied:** keep the card's bands and re-set the slabs to what the
  card leaves unexplained, then switch the setting to Added. `calibrate.py` measures that remainder
  as 0 points from 1,000 to 3,000 m (the card's discounts explain it) and 7 points below 1,000 m
  (small orders cost more than the card says).

### Calibration draft (`pilot/Proposed_Rate_Changes.xlsx`), not applied

- Order size, added to the card's bands: below 1,000 m +7 points; 1,000 to 3,000 m +0; 3,000 m and above +0.
- Weaving, piece-dyed twill: Rs 0.18 → 0.25 per pick. Piece-dyed satin: Rs 0.22 → 0.29.
- Printing: Rs 390 → 395 per kg, in effect no change.
- No change proposed for yarn-dyed plain: closing the gap through weaving would need Rs 0.04 per pick.
- Held-back third with the draft: median 0.7% → −1.6%, within 5% / 10% / 20% 27% / 51% / 77% → 29% / 51% / 78%.

## Also in other notes and the history

Sections that mention this block's files (`masters.py`, `rate_card.py`, `yarn_seed.py`, `paths.py`, `costsheet.py`, `price_import.py`, `rates.py`, `dated.py`, `costsheets.py`, `fx.py`):

- [New front end (started 24 Nov 2026)](FE-Shell.md#new-front-end-started-24-nov-2026) (FE-Shell)
- [PostgreSQL the only store (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-pgonly; GP approved)](DB-Store.md#postgresql-the-only-store-1-dec-2026-branch-claudesleepy-dirac-dknzrp-pgonly-gp-approved) (DB-Store)
- [Stage 1 as built (27 Nov, pull request 24)](DB-Store.md#stage-1-as-built-27-nov-pull-request-24) (DB-Store)
- [Named blocks, step 1: the map (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-blocks1; GP approved)](DOCS.md#named-blocks-step-1-the-map-1-dec-2026-branch-claudesleepy-dirac-dknzrp-blocks1-gp-approved) (DOCS)
- [Rules (unchanged; all nine hold)](../HISTORY.md#rules-unchanged-all-nine-hold) (history)
- [What the tool is now](../HISTORY.md#what-the-tool-is-now) (history)
- [Rules that have held throughout](../HISTORY.md#rules-that-have-held-throughout) (history)
