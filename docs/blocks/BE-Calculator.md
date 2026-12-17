# BE-Calculator: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#be-calculator). Right cost as the Calculator: quotes checked and kept, costed by the brain, put on GP's terms, grouped, and the page's figures and files.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## A shared line's mill break-up is not saved (17 Dec 2026, branch claude/share-lines; not merged)

rules/whatif.py breakup_save asks rightcost.owned_or_404 first: a line an Admin shared with someone to look at is read
(breakup_view) but its break-up is saved only by its owner or an Admin.

## One-at-a-time lines on their own choices (17 Dec 2026, branch claude/own-figure-recalc)

GP's answer of 17 Dec: a line added one at a time (upload kind "Added from Create cost") whose choices are not its code's
purchases' is costed on its own choices, as a line saved again in New cost (`price_items` own_line). Uploaded sheets keep
the brain's costing. The flag rides on Right cost's row so the cost lines (`fabric_detail.costing_of`) follow the same costing.

## Saving from New cost updates the same line (16 Dec 2026, branch claude/newcost-save-same-line; GP's "Stage 1"; not merged)

`price_items` passes each row's "own" mark to the brain (a line marked "Own choices" by an update from New cost; lines
never saved again keep the brain's costing, so no figure already shown moves until GP says so); new change-record entity `list_line` (each choice changed on a Right cost line).

## Names, not e-mails, track 14 package C (13 Dec 2026, branch look14-c; GP approved, with the server change; not merged)

GET /api/calculator: each upload's `uploaded_by_name` (after the per-person blanking) and each layout's `saved_by_name`; GET /api/calculator/settings: each change's `by_name` (rules/access.py add_names). The e-mails stay. Checked: check_server for this block.

## Stage 2 review fixes (12 Dec 2026, branch claude/dec12-stage2; not merged)

rules/calculator.py: add_one takes keep(), the fabric-list write, inside its own transaction (the line and its owner row together). upload_file: an upload number that is not a whole number above zero (a word, a blank, out of range) is 404, not 500. Checked: check_server per_person.

## Right cost per person; one plain-words reason (12 Dec 2026, dec11-t4-server; GP's Dec 11 job, parts H and I)

Confirm review fixes (12 Dec 2026): an upload's `uploaded_by` is compared with the viewer by e-mail (rightcost.by_viewer);
a Bulk upload's label ends with its batch number (" · U-0042").

Cold review fixes (12 Dec 2026): GET /api/calculator gives an upload's `uploaded_by` to someone who does not see everyone
only when it is them (their e-mail, or "<name> via Claude"); else blank (the shared "Added from Create cost" upload).
accept(label_at=): Bulk upload keeps a batch's lines under a label made from the batch's upload time, so a batch finished
again after a restart tells its own lines ("again_rows") from lines kept earlier.

`calculator._rows(viewer)`, `view`, `upload_file` (an upload holding one of the person's lines, else 404), `conversion`,
`whatif` and `download` read the viewer's lines; `accept(owner=...)` writes each line's owner (the caller's, or the batch
owner's for the job), its "already" test against the owner's own lines (`_known(owner)`, `_preview`); the alerts it returns
are over the owner's lines. One helper for why a line is not added (I3): `missing_inputs`, `plain_reason`, `line_reason`
("PPI missing", "EPI is not a number: abc", "Weave 'X' is not on the list", "<yarn> has no market price", "Same as line N",
else today's words without "kept, not costed:"). POST /api/calculator/upload goes through `quote_job.keep_passed`.
`quote_totals.view(viewer)` and `whatif.breakup_view` (404 for another's line) follow. Checks: per_person part.
## Yarn prices in GP's yarn list format; a yarn with no price yet (12 Dec 2026, GP, part K; track 6, branch dec11-t6-yarn; not merged)

Part K: a yarn rate read as NaN (a yarn with no price yet) no longer passes `if v` in `rules/calculator.py`.

## No finishing shrinkage on the warp (12 Dec 2026, GP; track 6, branch dec11-t6-yarn; not merged)

GP, 12 Dec 2026: no finishing shrinkage on the warp. `rules/calculator.py`: the note on a line's carry no longer says the shrinkage is in the warp kg. Checked: checks/calculator_v2_checks.py figures moved with the reason.

## accept(only=...): Bulk upload keeps only the rows that passed (10 Dec 2026, improvement round track 6; GP's walk-through on made-up data: a failed row was imported as "Not costed" with no way to fix it)

`calculator.accept` takes `only` (the Excel row numbers that passed Bulk upload's check, BE-Uploads' rule): only those rows are
kept, and only when costed; every other row is said in `not_imported` and never written to the fabric list. Without `only`
(Right cost's address, the Fabric list's upload and its tool) nothing changes. `reasons` ({row: why}) gives the why of a row
not imported; `already_rows` names the rows kept already. `open_book` sets aside a column named `Reason` (`REASON_COLUMN`)
when it is the sheet's last column (as the failed rows downloaded from Bulk upload carry it; a mill's own Reason column
elsewhere stays), so they are read back as the template. The
assistant's calculator_upload now keeps only the rows that pass, through `quote_job.keep_passed` (BE-Uploads), as Bulk
upload's Import does; its address `POST /api/calculator/upload` is unchanged (no screen calls it).

Checked: check_server uploads part (`checks/uploads_checks.py`), calculator part's assistant check (one row, unchanged); ruff.

## Faster costing: lookups kept per table (10 Dec 2026, track 3 of the improvement round, branch worktree-agent-aaaea7718d749df23 for claude/improve-1796887453; not merged)

What-if (`rules/whatif.py` compute): each row's costing now was worked out again on every move asked. It is kept
(`kept_costed`, around `costed`, whose signature is unchanged) per the rates object it was costed on (Standard or its mill's card), its choices and month, the
dated rates' version and today's yarn prices from the Settings' scope (`memo_key`); a new rate master, a card's change,
dated rates or today's prices forget all of it. The costing kept is shared and read only. The move itself is costed each
time (it is the engine alone, `moved_costing`). Checked: check_server suite for BE-Calculator (its What-if checks).
After the cold review: a kept costing is cut to what compute reads (`_slim`: the inputs' figures, base, total, greige
kg, process wastage, the cost groups' amounts and the Warp yarn, Weft yarn and Process wastage lines): 5.4 KB a row instead of
22.6 KB. At most 15,000 are kept (`NOW_KEEP`, about 80 MB; more than What-if's rows, so a scan in the same order still hits), the oldest
dropped first, its steps under a lock (two requests at once never drop a row). The card or Standard is found once per row and passed to `_cost_row`. Checked: checks/fast_resolve.py's
What-if part (What-if worked out twice the same as with nothing kept, after a dated-rates move, a card move, and on a Standard
with "PPI is" Greige; a key that never forgets fails it); check_server suite for BE-Calculator.

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

Every "today" here is India's (`foundation/clock.py` `today_india`/`today_iso`), times kept stay UTC (`store._now`, now `clock.stamp`), and a time or day said in words is in the one style (`clock.when`/`clock.day`, `common._day`). Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## The feature switch for Claude's tools (8 Dec 2026, branch claude/claude-connector-179670146619623; the cold security review, GP's answers; not merged)

`FEATURE_ROUTES` names the addresses the switch holds back (each calls `feature_or_403`; a connector check holds the list
to the routes), `feature_shown_to(caller)` and `feature_refusal(route, caller)` decide it for the AI assistant's caller as
`feature_for` does for a person on the screens. Nothing changes on the screens. Checked: check_server connector, access and assistant parts.

## Repo clean-up (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "Repo clean-up"; not merged)

GP: no real supplier or mill name, vendor number or business figure stays in the repository, so that a later history rewrite can scrub old commits with one fixed list; real mill names were replaced by made-up ones ("MU ...") throughout. `rules/calculator.py`: the mill-sheet columns are `mill_sheet.columns(m)` (the rate master's reference column), and
`clean_row` is given the rate master. Checked: checks/calculator_checks.py and calculator_v2_checks.py (made-up card: Rs 0.70, 1.05, 1.15).

## Part P1, the cold review of PR 68 (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "P1"; not merged)

`rules/quote_totals.py`: a blend costed on rates not confirmed yet (rightcost.blend_unsure) is in no sum, sure or unsure: tally "Blend on rates not confirmed yet (in no total)", counted apart as blend_unsure (it was in the unsure sums). The quotes above the range with no metres counted apart too (above_sure_no_metres, above_unsure_no_metres).
Checked: check_server part p1 and calculator_v2's blends check (its wording changed deliberately: the blend's rupees were in the unsure sum, now in none).

## Part P1, figures a buyer can trust in a meeting (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "P1"; not merged)

New `rules/quote_totals.py`: one definition each for Right cost's totals of quotes (current quotes, above the range sure and unsure, Rs above the top of the range and Rs above should-cost + freight on them, older quotes in none). `kpis` and `by_mill` count from it (so the tiles, Mills, Home, the desk and the meeting sheet agree), with `words` and each tile's "In the totals" filter; Negotiate first leaves older quotes out; the Mills download's columns named for what they are against. Values that change: "Current quotes" counts each mill's latest quote of each code (was one per code across mills); the stake on the tiles and Mills is on current quotes only.
Checked: check_server's new part p1 (19 checks) and the parts of BE-NegoDesk (calculator, walkaway, meeting, quote_history, club, p1, with stage2, brain, costsheets) and BE-Engine (saved, list, brief, blends, p2 ...), the suite only; its assistant part (BE-Assistant); check_browser's new section p1 (desktop and iPhone 13), and f25 and p2; check_engine; tools/blocks_check.py; ruff. The one mismatch in the BE-NegoDesk run (the brain's Fab library download, run without the library part) is the same on origin/main.

## Part F2.5, the cold review of PR 63 (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-f25)

Clear keeps the quote history of the quotes it removes in its own transaction (`quote_history.keep_in`): a keep that
fails refuses the Clear and nothing is removed. `calculator_routes.at_start` keeps the quotes from before quote history once
(`quote_history.backfill`, idempotent). Checked: check_server quote_history.

## Part F2.5, the re-quote settings (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-f25)

Two settings (Right cost > Uploads > Settings, and the assistant's change_calculator_settings): calc_requote_days (90; a
whole number of days, 1 to 3,650) and calc_requote_band_pct (3%; 0.5 to 25), read by `rules/quote_history.py`. The desk's
sync keeps each new quote in quote_history. Checked: check_server quote_history.

## Part F2, GP's additions: mill price sheets, the price basis, templates (3 Dec 2026, branch claude/sleepy-dirac-dknzrp-f2)

GP sent a mill's price sheet (41 columns, the MU Arc layout) and approved the spec. A mill's own sheet: its sums checked
(`mill_sheet.check_sums`), the rate card it was priced on worked back from its rows (`implied_card`, `sheet_card`: base at the
standard EPI x PPI, Rs an extra end and an extra pick) and kept per mill (`mill_rate_card`); each row whose rate differs from
the rest of the sheet or from the mill's earlier sheets says so ("this row's EPI upcharge uses Rs 0.60 an end vs Rs 0.70 on
earlier sheets"). Its prices are ex-mill: the lane's freight is added. The price basis is an admin's setting (GP decision 1):
Ex-mill + freight (default) or C2FO (ex-mill x (1 + C2FO %, 2.84 by default)) + freight; the C2FO price is its own column,
never in the gap under the default; every page states the basis. A count the engine's count reading
(`fab_groups._count_part`, through `mill_sheet.count_parts`) cannot read: "construction unclear", no should-cost; a mixed count
"40+2/80 (98/2)" is costed on its main yarn, said. Column mapping: GP's synonyms; a named template per mill, else per uploader,
else any template whose columns are all on the sheet, used again without asking; columns no field takes kept with the row as
information (`calc_row.info`). The sheet's status and comments shown as information and carried into the desk's remarks.
A quote per kilo (the iFactory blueprint's unit) is put per metre. The tiles' average gap and each mill's average are over the
latest quote per fabric (the blueprint's). New constructions get Items groups of their own (N0001 ...): the purchase history's
Fab group numbering is no longer taken by a quote (the suite's stage 2 numbering checks failed while it was). The feature
switch: the Negotiation desk, Mills, What-if, Uploads and Plan purchases are shown to admins first (a setting, until part F0's
feature flag table). Merge safety: routes in `rules/calculator_routes.py`, assistant tools in `mcp_calculator.py`, checks in
`checks/calculator_checks.py` and `checks/calculator_browser.py`, each joined by one line. From the iFactory blueprint
(GP: "take the iFactory spec as it is"): What-if takes a new price for one count (`yarn_prices`, Rs a kilo; a count left
empty moves with the yarn slider; more than 50% from today's refused) and opens at yarn +5%; one workbook to download
(kind "workbook": sheets Range, Cost lines, Quotes, Rate card) beside the five single files. Checked: calculator_checks (the
mill price sheet part; every count at today's x 1.10 equals yarn +10% to the paisa; the workbook's cost lines add up to the
should-cost), the assistant part, check_browser 2-calc.

## Part F2, the Calculator (3 Dec 2026, branch claude/sleepy-dirac-dknzrp-f2)

No second costing path: `rules/brain.py` `quote_costings` gives a code the brain holds its held costing (the same should-cost as its purchase), any other code today's costing by the brain's function. Quotes are put on GP's terms: delivered (freight included), GST excluded; an upload says otherwise and its quotes are adjusted (GST taken out; a freight-less quote given the lane's freight). Freight: Prices > Freight rates, Rs/kg x the fabric's kg a metre (GSM x width / 1000); no lane: "Freight not set: the difference includes freight". Items group: the code's own Fab group, else a group of the same construction (the brain's signature, width tolerance), else a new F-number. A not-reliable code (the brain's data conflict) has no should-cost, gap or verdict anywhere. Column mappings per mill (`calc_mapping`). Clear is an admin's only (fixed), refused while user roles are off. Rows from before F2 are given an upload once at start (idempotent). Checked: check_server calculator_checks (property checks: the brain's should-cost to the paisa; a not-reliable should-cost in no table, draft or Excel).

## Part F2 stage two: iFactory v2 (GP's order of 3 Dec 2026) and the gap study

"Adopt everything iFactory has." `rules/yarn_claim.py` is the arithmetic (iFactory's costEngine.js whatIf, claimCheck,
claimSummary, indexLinked, conversionByConstruction, millBreakupGap), on the engine's own costing; `rules/whatif.py` runs it
over Right cost's rows (`calculator.whatif`), keeps the reference indexes, their readings and the mills' break-ups
(`data_yarn_claim.py`, `db/022_yarn_claim.sql`).

- **The line carry**: 1 / (1 - shrinkage) x (1 + process wastage), the construction's own (read off its costing:
  (subtotal + process wastage) / base). With iFactory's sample it is 1.0625.
- **Step 1**: the switch "Overhead and margin stay the same in rupees" (`keep`, on by default): justified = the change of the
  cost lines (yarn and conversion) x the carry; off: a full re-cost (x (marked-up less the extra charge) / base). A move by %
  (`yarn_pct`), + Rs a kilo on every count (`yarn_rs_kg`), a count's new price (`yarn_prices`), conversion by % (`conv_pct`).
- **One yarn-move rule everywhere** (gap study item 4): `rules/costing.py` `yarn_sensitivity(res, keep=True)` uses the same
  carry (Home's "If yarn prices move", the Ask card, Create cost's figures); the list's yarn move (`/api/list` yarn_pct,
  Home's "Your listed fabrics") is the justified rise too. Checked: they agree to the paisa.
- **Step 2**: claim = latest quote x %; extra = claim - justified; extra on the order = extra x metres; the red line adds the
  positive extras ("asks Rs X more than the yarn change justifies, on n of N fabrics").
- **Step 3**: the table with Yarn kg/m and the justified rise; download as CSV (`format: "csv"`) or Excel.
- **Step 5**: move = now / base - 1; inside the band (inclusive) no change; beyond it yarn Rs/m x the part applied x carry.
  The part applied is a setting (`calc_index_band`): "beyond" (GP's default: only the part beyond the band, no jump at the
  edge; +3.1% at ±3% applies 0.1%, -5% applies -2%) or "whole" (iFactory's). A reference index is published (readings typed
  in with their date, source note, who and when) or RightPrice's own dated yarn rates (yarn_rate_dated, a count or a basket,
  weighted by each fabric's warp and weft yarn Rs a metre). The base reading is the one on or before the order date (or a
  base date typed), the latest on or before the index date. `whatif.audit` is the hook for part F0's audit log.
- **Mill break-up**: the should-cost's lines beside the mill's Rs a metre; gap per line given; the totals over those lines
  only; saved with who and when (`mill_breakup`).
- **Conversion by construction**: each mill's latest quote per Items group; ex-mill = quote less the lane's freight ("incl.
  freight" where no lane is set); conversion = ex-mill - yarn x carry; against the should-cost's (should-cost - yarn x carry).
- **A quote's own terms** (gap study item 5): the template's and a mapped sheet's columns Price unit (Rs/m, Rs/kg), GST
  included and Freight included (Yes / No) over the upload's ticks, said in the row's notes; an upload's Rs/kg tick is kept
  now (`calc_upload.per_kg`, `db/023_quote_terms.sql`; it was ticked but not kept before).
- **The import check before saving** (gap study item 6): Check the file says what the workbook holds, sheet by sheet, and
  marks each row new, update (a code held from this mill: its latest quote), repeat or error, with its should-cost (the
  brain's, `quote_costings`); nothing is saved until Import.
- **The small-lot upcharge on conversion only** (GP, 3 Dec 2026; `engine.py`): small-lot % x (the price less the yarn in it,
  with its losses, overhead and margin), never on yarn; the order size slab's overhead points (the overhead-points form, kept)
  likewise on the conversion subtotal only (its own line, "Order size overhead"); `rules/costing.py` brief's levers follow (a
  yarn lever without them, the weaving lever with them).

Differences from iFactory, by GP's decision or because RightPrice's cost lines differ: the carry is each construction's (its
own shrinkage and wastage), not one 1.0625; the index clause's default applies only the part beyond the band; the claim
uses the quote on GP's terms (delivered, ex-GST, on the price basis in use); conversion's "ex-mill" takes the lane's freight
out. With iFactory's own inputs every number of verify.js's new block is matched (`checks/calculator_v2_checks.py`).

After part F0 merged (main 18e1f8d, 3 Dec 2026): `whatif.audit` writes each reference index, reading and mill break-up kept
to F0's change record (`foundation/audit.py`, audit_log: kinds yarn_index, yarn_index_reading, mill_breakup), after its own
row; the Calculator's settings (price basis, C2FO %, who sees the new pages, the band rule) were already in it through
`store.change_settings`. F2's own switch "Who sees the Negotiation desk, Mills, What-if, Uploads and Plan purchases" is kept
(a three-way setting: admins first, everyone, or no one; not an on/off feature_flag), so F0's Feature switches list is left
alone. The golden costing set was updated for the small-lot change (`--reason "GP 3 Dec: small-lot on conversion only"`):
only G23-YD-small-order moved (Rs 191.39 to Rs 184.05 a metre, -3.8%: its 9 order-size points now on conversion only);
every construction gained the line "Order size overhead" (Rs 0.00 where no order size is set).

## PR 61's reviews (3 Dec 2026): security and calculation

**Security.**
- Every F2 download (range, negotiate first, mills, what-if as Excel and CSV, the desk, the workbook, Plan purchases) goes
  through `calculator.excel_bytes` / `csv_bytes`: a text cell starting with = + - @ or a tab / return is written with a ' in
  front, and the writer takes no text for a formula or a link (`strings_to_formulas=False`).
- A quote sheet is opened once (`calculator.open_book`), after `guard_book`: refused (413, in plain words) when it opens up to
  more than 60 MB or any part over 1 MB is packed more than 100x. It is the reader of the web routes and of the assistant's
  upload alike. `/api/calculator/check` is in the uploads' rate limit (foundation/web.py).
- Clear: `{dry_run: true}` counts; a clear first writes every row it removes (quote, calc_row, calc_upload, and the upload's
  file) into a .zip of CSVs in `calc_clear_backup` (db/024), then removes them and writes one change record a upload, all in
  one transaction. GET /api/calculator/clear/backups (and /{id}, the file) are an admin's, shut while roles are off.
- F0's change record (`calculator.record`, entities calc_upload, desk_row, plan_row, yarn_index, yarn_index_reading,
  mill_breakup), always inside the change's own transaction: an upload kept or cleared, a desk change, Agreed and opened
  again, a Plan purchases row added or changed, an index, a reading added or removed, a break-up.
- A reading is a real number above zero; a break-up line a real number, zero or more (NaN and infinity refused).
  `POST /api/calculator/indexes/reading/remove` (do:edit_rates; the assistant's remove_index_reading) marks one removed.
- Downloads are named twice (`filename=` ASCII, `filename*=UTF-8''...`); an upload's file name is kept clean (`clean_name`).
- GETs write nothing: `migrate()` runs at start and after the writes that add rows (accept, add_one), never from
  /api/calculator, /api/desk or Right cost's list. A desk change carries the row's `stamp` (the page and the assistant send
  it): a stale one is refused (409) with who changed the row and when. Agreed reads the figures under the desk's lock.

**Calculation.**
- The red line: each fabric code once (its latest quote by id; a `duplicate_of` row left out), the rupees the tool is sure
  of (rightcost.firm) apart from the unsure, said on the line. The claim is a % of the quote as the mill wrote it (put a
  metre when it was a kilo).
- The switch off is the engine's real re-cost of the moved case (`whatif.moved_costing`: each yarn's rate moved by the same
  rupees as on today's rate, the conversion rates scaled), so order-size points and the small lot are exact;
  `yarn_claim.full_factor` is the yarn's (1 + wastage + overhead)(1 + margin)/(1 - shrinkage), `costing.yarn_carry(keep=False)`.
- What-if, the clause and Mills cost exactly what the should-cost was costed on (`whatif.costed`: the brain's choices and
  order month for a code it holds, carried on the row as `cost_choices` / `cost_month`), so Home and What-if agree on
  held codes too. A Rs a kilo move that takes a rate to zero or below is refused.
- The mill card's pick rate is the one for the row's picks (Actual PPI up to 90: Rs 0.90; above: Rs 1.00), never the nearer.
- Mills: each mill's latest quote by id, the mill as normalised (r["mill"]), the ex-mill price on any basis, "(incl. freight)"
  only for a quote with freight in and no lane; an unsure row is never marked lowest.
- `yarn_claim.index_linked` defaults to "beyond" (GP's).

## After main's Blends and Home money (4 Dec 2026)

- A blend costed on rates not confirmed yet (`rightcost.blend_unsure`) is in no sum of should-costs: `calculator.sure(r)` (firm
  and not blend_unsure) splits the tiles', Mills' and the red line's rupees, the average gaps leave it out, and the desk treats
  it as a not-reliable code (named, no figure). A blend quoted in the Calculator carries its blend fields (`rightcost.blends_row`).
- "The row added last" is by the id as a number (`calculator.id_order`): id 10 after id 9.

## PR 61's third review (4 Dec 2026)

- What-if: every typed number goes through `whatif._num` (NaN and infinity refused in plain words) or `whatif.positive` (a
  yarn's new price, the clause's base index and index now, step 4's prices: a real number above zero); an index now more than
  100 times the base (or under a hundredth) is refused as a slip.
- + Rs a kilo moves a yarn with no rate today by the same rupees (`moves["_rs"]`); a yarn with no rate anywhere is listed in
  the answer's `not_moved` ("not moved: no rate") and on the page.
- The red line: `claim.total_firm` is the headline, `total_unsure` beside it ("not added in"); no `total` adding the two.
- The desk: `blend_unsure` codes apart from `not_reliable` (data conflict), each in its own words (desk.BLEND_WORDS).
- The mill's card: `per_pick90` is in the sheet's card, the card kept (db/025) and `card_differs`; a row above 90 picks is
  compared with the sheet's other rows above 90 picks and the earlier card, or says there is no rate to compare it with.
- `open_book`: under a lock, kept 60 s at most and only under 20 MB; `accept` lets it go (`forget_book`).
- desk.sync's remarks set updated_by "Calculator" and updated_at (a stale change's 409 names it).
- `calculator.start_placing`: the start-up placing (migrate, migrate_tracker) until it has worked once; a failure is in the
  error log and tried again by the next upload kept and the brain's next run.
- `excel_bytes` writes text as text (strings_to_formulas off) with no ' in front; `csv_bytes` keeps the '; a Clear's backup
  CSVs keep the raw values.
