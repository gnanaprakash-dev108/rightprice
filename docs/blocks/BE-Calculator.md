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
