# BE-Calculator: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#be-calculator). Right cost as the Calculator: quotes checked and kept, costed by the brain, put on GP's terms, grouped, and the page's figures and files.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Part F2, GP's additions: mill price sheets, the price basis, templates (3 Dec 2026, branch claude/sleepy-dirac-dknzrp-f2)

GP sent a mill's price sheet (41 columns, the Arvind layout) and approved the spec. A mill's own sheet: its sums checked
(`mill_sheet.check_sums`), the rate card it was priced on worked back from its rows (`implied_card`, `sheet_card`: base at the
standard EPI x PPI, Rs an extra end and an extra pick) and kept per mill (`mill_rate_card`); each row whose rate differs from
the rest of the sheet or from the mill's earlier sheets says so ("this row's EPI upcharge uses Rs 0.50 an end vs Rs 0.60 on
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
