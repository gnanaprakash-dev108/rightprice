# BE-Purchases: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#be-purchases). The purchase history: purchase-order files read in the background, every order line, every mill, each fabric code with its PLM specification and the costing choices worked out from it (`pilot.py`: route, printing, order size), Purchase lines, order types.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Saving from New cost updates the same line (16 Dec 2026, branch claude/newcost-save-same-line; GP's "Stage 1"; not merged)

`rules/brain.py quote_costings`: a row marked own (a line changed and saved again in New cost; `rules/calculator.py
price_items` marks it; lines never saved again keep the brain's costing until GP says so) of a code the brain holds is costed on its own choices on
today's rates ("today") when they are not the purchase costing's (`same_costing`); its freight stays its code's lanes'. A line
on the purchase's own choices, and every uploaded quote, stay on the brain's costing as before.

## GP's cost table, stage 2 (14 Dec 2026, branch rc14-tables; FE-Rates-Ratecard brief parts T, M; GP's answers Q1-Q6; not merged)

`pilot.py`: a purchase's weave by `grouping.weave_of`; a printed purchase on a white ground with the Normal print.

## Names, not e-mails, track 14 package C (13 Dec 2026, branch look14-c; GP approved, with the server change; not merged)

GET /api/purchases/uploads: each upload's `uploaded_by_name`; GET /api/purchases/uploads/{id}: each disagreement's `settled_by_name` (rules/access.py add_names). The e-mails stay. Checked: check_server for this block.

## Stage 2 review fix: the blank order (12 Dec 2026, branch claude/dec12-stage2; not merged)

rules/order_groups.py: one rule for an order's number (`coalesce(po_number, '')`) in _groups, the count and _details, so a line with no order number is one row and "Showing X of Y" counts it; that row's details are read by its blank number (never IN (NULL)). Checked: check_server ordergroups (a made-up blank-order line).

## Dec 11 job, part J (12 Dec 2026, branch dec11-t5-purchases; GP's Purchases as Order / Fabric / Supplier, J4 and J9-J13)

- rules/order_groups.py (new): GET /api/purchases/orders and its download, one row per purchase order over purchase_lines._where's filters (Order group, J9-J12). rules/purchase_lines.py: the exact order filter po (l.po_number IN ...) and rupees(), the one rule for a line's price and value in rupees, now used by Order › Order and Order group alike (no figure changed).
- Review fixes: exact search (match=exact) matches an order number as well as a fabric code, on Order and Order group (purchase_lines.exact_found says which were found); Order group's rows carry mill_words (the page's and the download's Mill) and no_qty (metre lines with no quantity).

Checked: check_server ordergroups and access, check_browser ordergroups (and the title and crumb checks moved to the new names), blocks_check, ruff, node --check.
## Plain before Siro; dated rows left out (12 Dec 2026, part K after the second review; track 6, branch dec11-t6-yarn; not merged)

`pilot.yarn_lookup`: a two-ply count maps to the plain priced row (Cotton 60/2) before a Siro row of the same count, priced or not; a Siro row only where no plain priced row is (today's Cotton 82/2 Siro). Same yarn for every count as before on data/Rate_Master.xlsx.

## A yarn with no price yet after the cold review (12 Dec 2026, part K; track 6, branch dec11-t6-yarn; not merged)

`pilot.yarn_lookup` (a PLM or purchase count to its cotton yarn) skips a yarn with no price yet: a yarn list that adds "Cotton 60/2 Siro" with no price no longer takes 2/60 away from the priced Cotton 60/2 (it was the last match). Among priced yarns the choice is as before. Checked: checks/yarn_list_checks.py (a 2/60 line maps to Cotton 60/2 and costs as before).

## The brain's watch on its own connection (10 Dec 2026, improvement round track 4; not merged)

`rules/brain.py` `watch()`: the look every 20 s at whether the costings' inputs moved ran on the pages' connection; it now
runs within `store.own_connection("brain-watch")` (each look, so a watch begun before the database answered moves to its
own connection once it does). Checked: check_server layer (`checks/pool_checks.py`: "the brain's watch looks on a connection
of its own").

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

`rules/purchases.py`: IST from the clock; times in a file's notes are India time (they said UTC); stale-job checks count in UTC. Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## The cold review of the one table (7 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "One table: Right cost's"; not merged)

`GET /api/purchases/lines`: a like search reads the first 8 words typed (as the Fab library's), an exact search or a pasted list the first 200 entries; what was left out is said in `search_note`. Checked: check_server f3 ("F3-C Purchase lines: a like search reads the first 8 words").

## GP's decision "One table: Right cost's" (7 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

GP: "as per WFX toolbar and item column header with same functionality; FE Right cost list is having the same, so I want exactly as it is" (Purchase lines, the Fab library and the Supplier list on Right cost's table). `rules/purchase_lines.py`: Purchase lines are searched on the server as Right cost's list is: `q` like (every word in the fabric code, the mill or the order; a pasted list: any entry) or `match=exact` (the lines of the fabric codes typed, exactly). Each filter (order type, sourcing, unit, currency, mill, month, counts) takes several values sent with new lines between them (any of them; both Counts or both sourcing ticked: every line). The download as shown follows the search and the filters (the same `_where`). Checked: check_server part f3 (F3-C checks).

## Repo clean-up, follow-up (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "Repo clean-up"; not merged)

`rules/freight.py`: the example vendor number is the obviously fake 1999999. Per-mill rupee totals in this note
are now made-up figures.

## Repo clean-up (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "Repo clean-up"; not merged)

GP: no real supplier or mill name, vendor number or business figure stays in the repository, so that a later history rewrite can scrub old commits with one fixed list; real mill names were replaced by made-up ones ("MU ...") throughout. `rules/brain.py`, `rules/rightcost.py` docstrings: made-up names and vendor numbers.

## Part P1, the cold review of PR 68 (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "P1"; not merged)

`rules/purchases.py`, `rules/brain.py`: the vendor number taken off by mills.plain_name (SAP's shape only, once), so a purchase's mill key is the quote side's.
Checked: check_server BE-NegoDesk's parts (stage2, brain).

## Part F3-A, the cold review of 3239262 (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

Purchase lines' download as shown is written to a file and sent from it; above 1,048,575 lines (what an Excel sheet holds, for a CSV too) a 413 that says so. Checked: check_server part f3.

## Part F3-A, one table tool on the big lists (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

GP's decision: grow Right cost's table into one shared table tool and use it on the five big lists (Right cost's list, the Supplier list, the Fab groups, Purchase lines, the Fab library). No figure, rule or permission changed; the desktop side panel is as it was. `rules/purchase_lines.py`: the lines sorted on the server by any sortable column (`sort`, `dir`; blanks last, then the old order), paged by `offset` and `limit` as well as page and size. `GET /api/purchases/lines/download` with `cols`, `fmt` or `sort` writes the lines as shown (every line the filters keep, the columns chosen, CSV or Excel, the formula guard) through `rules/table_tool.py`; without them the workbook as before, now with formulas off. Checked: check_server part f3, every_line.

## Blends: the cold review of PR 59 (3 Dec 2026, branch claude/sleepy-dirac-dknzrp-blends)

A blend on rates not confirmed yet (a fibre on a placeholder yarn, or a fibre factor still a placeholder: `blends.unconfirmed`)
sets no bar anywhere: it is left out of the fit by fabric type (`brain.stats_rows`, so the usual range every cotton verdict
uses is the cotton's own; on the seed copy every cotton code's band and trust are the same before and after the branch), out of
a Fab group's reliable should-costs (`fab_groups.not_reliable`: classify's bar, the codes relied on, the weighted should-cost),
and out of a mill's should-cost and gap (`supplier._bought_line`, with `rightcost.blend_unsure`; the list, the mill's page and
Home agree). A blend joins all of them once all its fibres and factors are confirmed. Cotton is unchanged. Checked:
checks/check_blends.py reliability_checks.

## Blends in the brain (3 Dec 2026, branch claude/sleepy-dirac-dknzrp-blends; not merged)

`pilot.fabric_inputs` no longer stops at "Not 100% cotton": a blend whose composition reads (every fibre named, adding to
100) and whose two counts read (`blends.read_count`: lea, Nm, denier, ply, singles, a stretch yarn) is given its blend
choices (`pilot.BLEND_KEYS`; `rules/purchases.costing_choices` carries them), and the brain costs it like every purchase.
`BLEND_RULE` is in `inputs_context`, so every stored purchase's choices are worked out again once. Right cost's rows of a
blend carry `blend`, the counts as costed, and `fibres` (which fibres are on confirmed rates; `rightcost.blends_row`); the
brain keeps the fibres' summary with each costing. Every blend is "Tool unsure: rates not confirmed yet" until its yarns are
priced (out of every firm total).

## Part F1, "the brain" (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-f1; GP's decisions of 1 Dec 2026)

GP: Purchases, Prices and Rates are the brain (real data and what is learned from it); Right cost becomes a calculator (part
F2); the Home dashboard is general knowledge. Then, the same evening: only the purchase-order series 331/M33 (bulk) and 321/M70
(sample) are kept, then also 930 (return to supplier); the others are deleted for good by an admin after a dry run and an Excel
backup; prices paid include freight and exclude GST (freight by lane in Rs a kg: BE-Rates); samples against bulk shown apart
(Purchases > Samples vs bulk); the purchase codes the Fab library lacks as an Excel.
- **Every purchase costed** (`rules/brain.py`, tables in DB-RightCost `db/011_po_costing.sql`): every fabric code with a line
  that counts (bulk series, domestic, per metre, priced, live; ZLOI, samples, returns, imports and per-kg apart) is costed
  once on the yarn rates of its order month, from its choices (Fab library spec, `pilot.py` rules incl. printing). Codes of one
  construction on one month share one costing (`po_cost`, keyed by a SHA-256 of choices, month, the rate master's costing
  sheets and today's yarn prices, and that month's dated yarn rates). A background job on its own connection
  (`store.in_own("brain", ...)`) costs what is not held, writes a few hundred per transaction with its progress
  (`po_costing_run`), works out the fit by fabric type (`dashboard.fit_stats`) and the verdicts (`costing.brief`, given the
  new fit and a memo for its other-quantity costing), then moves the version once. It starts at start-up (carrying on where a
  restart left it) and DEBOUNCE (5 s) after any change of the purchases, rates, dated rates, lists, settings (freight) or the
  12 months; a watch looks every 20 s. Price paid and verdicts rest on the last 12 months; a code bought only before has a row
  with no price. Purchase files shows the job's progress; `GET /api/purchases/costing`, MCP `purchase_costing_status`.
- **Series** (`purchases.series_of`): 331/M33 Bulk, 321/M70 Sample, 930 Return to supplier; the order type comes from the series,
  not the SAP type; rows of other series are skipped and counted on the upload's report (`series_skipped`). Only bulk lines
  count in prices (`data_purchases._NOT_OUTLIER`). The mill is the "Name of Supplier" column's name part (one mill however
  many vendor numbers: MU Weft Co's two are one mill, as before; the "F011 ..." plants came from stock transfers).
- **Deleting the other series** (`purchases.purge_plan` / `purge_other_series`, `GET|POST /api/purchases/purge`, MCP
  `purge_other_series_dry_run` / `purge_other_series`): the dry run counts lines per series and per table (lines,
  disagreements, mills and their spellings no kept line names, fabric codes bought only on them); with `confirm: "DELETE"` the
  lines go into an Excel backup kept in `purge_backup` (`db/012`, download `/api/purchases/purge/backup/<id>`) and are deleted
  in the same transaction. Never at start. On GP's data: 62,797 lines (530: 32,672; 570: 12,634; 371: 12,288; 590: 5,101;
  441: 42; 311: 39; 501, 800, 511, 604, 486: 21), 19 mills (the plants), 9,089 fabric codes bought only on them; 18 s.
- **Codes to complete** (`purchases.plm_missing`, `GET /api/purchases/plm-missing`, on Fab library): codes bought or sampled
  not in the Fab library, incomplete (which fields), not woven, or not costed and why.
- **Retired:** the 1,696 pilot rows as a data source (`pilot_rows`, `bought_lines`, the shipped file and "Load the shipped
  file", `data/plm_specs_for_po.csv` as a fallback: the Fab library is the only source of specifications). `pilot.py`'s
  command line and tools/calibrate*.py need the retired files from git history.
- **On GP's data** (a copy of his files loaded with main's upload tools): 10,828 codes, 1,923 constructions, 4,696 codes costed
  (the rest not 100% cotton (4,600+), no width (216), EPI/PPI missing, knits, counts not in the yarn master); the full run
  51 s here (4 CPUs; one used), a change of purchases 1 s; on the same 1,513 codes the pilot had priced, the should-costs and
  prices are equal to main's to the paisa. The fit's median gap moves from −1.4% (1,513 fabrics) to −10.4% (4,577): the year's
  other purchases were paid 15.6% below should-cost at the median.
- Checks: check_server `brain` part (new), stage 2 and the purchase parts on `checks/fixtures/made_up.py`; check_browser on
  the same data.

## Print patterns costed with printing (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-print; GP's decisions)

GP, 30 Nov 2026, on package B's "printed cloth costed without printing": **"Cost them as Printed"**; then, on the Yarn Dyed
ones: **costed as Yarn Dyed PLUS printing** (the yarn dyeing kept, the printing on top). No rate was changed; GP reviews the
Rs 390/kg printing rate himself.
- **The rule** (`pilot.print_costing`, applied in `pilot.fabric_inputs`, so the purchase history's choices, Right cost's
  purchase-order rows, the price popup, Fab group should-costs and supplier pages all follow): a purchase-order fabric whose
  **PLM pattern** names print (`\bprint`: "Print", "Engineered Print", "Yarn Dyed Checks With Print", "Yarn Dyed Stripes
  With Print") and whose PLM dye method maps to
  - Piece Dyed: is costed on the **Printed** route, with the rate master's printing rate per kg (Piece_Dyeing, Printed / Any:
    Rs 390/kg greige, "Pilot calibration 23 Nov 2026"; print method "Not selected", as the PLM names none): exactly how the
    214 PLM-Printed purchase orders were already costed. "Costed as Printed: the order's pattern is Print (PLM route Piece Dyed)".
  - Yarn Dyed: stays **Yarn Dyed** (yarn dyeing kept) with the mill rate card's **Rotary** print method added (Print_Methods:
    Rs 14 a metre in the made-up card, "Mill rate card 23 Nov 2026"; the engine already allows a print method over yarn dyed cloth). The PLM
    names no method, so Rotary (`pilot.YD_PRINT_METHOD`, the card's lower charge; Digital is Rs 36 in the made-up card) was the build's choice:
    GP's word wanted. "Costed as Yarn Dyed with printing: the order's pattern is ... (the yarn dyeing kept, the printing
    added at the mill rate card's Rotary charge per metre, as the PLM names no print method)".
  Not read: the pattern details (four jacquard/textured codes say "Statement Print"), the description (a purchase order's is
  built from blend, counts and weave and never says print). A dye method the tool does not map (Solid: 18 PLM codes with a
  print pattern, Fibre Dyed: 2) stays not costed, as before. Create cost and the fabric list keep the person's route.
- **Says why:** the row's page (Route), "Worked out again", the price popup's should-cost tile, the Fab group page's codes
  ("(as Printed)" / "(with printing)" with the reason). `pilot.PRINT_RULE` is in `purchases.lists_fingerprint`, so stored
  choices are worked out again at the first start.
- **Package B's reason** "printed cloth costed without printing" is now on no purchase-order row (149 before); it stays for a
  fabric-list row costed without printing, saying the route was chosen there.
- **On GP's data** (copies of `rp.db`, this branch on port 8070 against main on 8071): **205 rows change costing** (190
  Piece Dyed to Printed; 15 Yarn Dyed with a Rotary print added; 149 of them priced, 56 "No price"). Piece Dyed ones: should-
  cost median Rs 157.36 to Rs 207.88 (+Rs 48 to 64, median +32%); their gap to the price paid median +6.1% to −18.8%. The
  15 Yarn Dyed: each exactly +Rs 18.00, median Rs 187.74 to **Rs 205.74** (Rs 169.56 to 269.64); gap median −1.7% to −10.1%.
  Verdicts of the 149: Push 16 → 1 (a Yarn Dyed one, now firm); Ask break-up above range 54 → 9; Fair 7 → 0; one to Below,
  one to Check quote. **Knock-on (no costing change):** moving the print rows changes the fabric-type statistics: Piece Dyed
  plain loses its well-fitting print rows (within 10%: 57% to 49%) and becomes "fits this fabric type poorly", so **60 other
  rows** (54 Piece Dyed plain, 4 Piece Dyed satin, 2 Yarn Dyed dobby by moved ranges) change verdict or trust, mostly firm
  to unsure; Printed plain is now 78 fabrics at median −24.3%. MU Arc: firm Push Rs 19,84,326 on 39 → **Rs 14,08,753 on
  34**; unsure Push apart Rs 12,34,567 on 30 → **Rs 11,72,935 on 15**. MU Ridgeway and MU Jade unchanged (firm Rs 7,25,904
  on 20 / unsure Rs 29,63,418 on 16; firm Rs 21,340 on 1 / unsure Rs 3,16,446 on 4). MUFAB0002: should-cost Rs 171.31 to
  **Rs 233.42**, paid Rs 254, +48.3% Push to +8.8% "Ask break-up, above range" (unsure: placeholder rates; printed plain
  fits poorly).
- **The cold review of 9aa559a, fixed (1 Dec 2026):** (HIGH) a row's Pattern showed the costing's pattern, "Solid" for a PLM
  pattern not on the rate master's list (Yarn Dyed Checks/Stripes With Print, Engineered Print, Yarn Dyed Chambray), beside a
  reason naming the print. A row now carries the PLM's pattern and the one costed (`pattern_costed`); where they differ the
  page says both and the row is "Tool unsure: the fabric's pattern fields disagree (Solid vs ...)" (`rightcost.pattern_clash`):
  **12 purchase-order rows** (5 Yarn Dyed Chambray, 4 Engineered Print, 2 Yarn Dyed Stripes With Print, 1 Yarn Dyed Checks
  With Print; 10 priced). Only MUFAB0001 changes verdict trust (Push, firm to unsure): **Mu Nile Textiles firm Push Rs 48,260
  on 1 → none; unsure Push Rs 2,87,614 on 3**. MU Arc, MU Ridgeway, MU Jade unchanged. (MEDIUM) the list's Route cell reads
  "Printed*" / "Yarn Dyed + print" with the reason on hover or a tap; a phone's row and card a line; a Fab group page a note
  under its heading; the Costing tab "Printing (Rotary)" as its own line (`print_line`, the rate card's charge; the engine
  unchanged); "Worked out again" says "not set", not "blank", and "the first test", not "the pilot" (also "letters of intent
  (ZLOI) left out"; the jargon scan now looks for those). (LOW) a true minus in "paid −18.3% against should-cost on average";
  Create cost's "Paid for similar cloth" names a group of the same construction filed on another dye method (MUFAB0002:
  Fab-2078, Piece Dyed) instead of "No Fab group has this construction yet"; the Dashboard no longer says "Rs 0 on 0 Push
  fabrics" for a mill with only unsure Push rows (MU Sunrise Fashion India).
- **For GP:** (1) the Piece Dyed print rows were close to their price as Piece Dyed (median +6%) and are 19% below it as
  Printed: the printing rate (Rs 390/kg) looks high for these cloths, as the pilot found for printed plain and twill (GP
  reviews it). (2) Rotary for the Yarn Dyed prints. (3) The 60 knock-on rows. (4) Rerunning `pilot.py`/`calibrate.py` now
  costs these with printing too.
- Checks: `check_server.py` package B (the rule on MUFAB0002's specification, a Solid pattern unchanged, the Yarn Dyed
  one with its yarn dyeing and exactly the Rotary charge added, Create cost unchanged, the trust reasons, on the data every
  such row costed so with its reason); stage 2's "the pilot's choices" and "no row worked out again" expect them;
  `check_browser.py` (the row's page says why). Dashboard: with more Printed fabrics the route split's 7% labels were cut off
  on a phone (check_browser caught it); a segment's label shows on a phone only above 9% (6% elsewhere). Not run: a cold
  review (rule 7), PostgreSQL (GitHub's job).

## Also in other notes and the history

Sections that mention this block's files (`purchases.py`, `purchase_lines.py`, `pilot.py`):

- [UI package D: plain words, one style, Create cost's checks (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-uiD)](FE-Kit.md#ui-package-d-plain-words-one-style-create-costs-checks-30-nov-2026-branch-claudesleepy-dirac-dknzrp-uid) (FE-Kit)
- [PostgreSQL the only store (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-pgonly; GP approved)](DB-Store.md#postgresql-the-only-store-1-dec-2026-branch-claudesleepy-dirac-dknzrp-pgonly-gp-approved) (DB-Store)
- [Stage 1 as built (27 Nov, pull request 24)](DB-Store.md#stage-1-as-built-27-nov-pull-request-24) (DB-Store)
- [Pilot coverage, 24 Nov 2026 (after the rate card)](TOOLS.md#pilot-coverage-24-nov-2026-after-the-rate-card) (TOOLS)
- [Named blocks, step 1: the map (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-blocks1; GP approved)](DOCS.md#named-blocks-step-1-the-map-1-dec-2026-branch-claudesleepy-dirac-dknzrp-blocks1-gp-approved) (DOCS)
- [Where things stand](../HISTORY.md#where-things-stand) (history)
- [What the tool is now](../HISTORY.md#what-the-tool-is-now) (history)
- [Next steps, in order](../HISTORY.md#next-steps-in-order) (history)
- [Earlier roadmap](../HISTORY.md#earlier-roadmap) (history)
