# FE-CreateCost: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-createcost). New cost > Create cost: one fabric costed step by step, with what may be typed, its rates, the waterfall, "Paid for similar cloth", Print and Add to list.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

No section of the old PROGRESS.md was about this block alone. Its history is in the sections listed below (they mention its files).

## No explanation text (17 Dec 2026, branch claude/project-thread-a0atyo; GP's 17 Dec 2026 plan "Market prices like a trading app", stage 1; not merged)

If yarn prices move and Paid for similar cloth: their line behind an ⓘ beside the heading (not printed).

## Plain words on Right cost and New cost (16 Dec 2026, branch claude/plain-words; GP's "Stage 4"; not merged)

GP: "the build needs to be bridged to humans in a simple way without compromising the result". Only the words a person reads change: no stored value, API field, filter or saved-view key, upload template column, assistant answer or figure. The cost break-up's head says Today's rates (the server's "Standard rates"; a mill's card keeps its name) and the hero's rates line "Today's rates"; each yarn line's weight chain is folded behind "Show maths" (the first line stays), its factors named from the engine's steps ("x 0.00059 yarn constant", "x 1.05 crimp", "x 1.03 wastage"; .nc-mxmore in cost.css); a rate's pop-up and the print's rates name the rate table as the rate card titles it (Warp crimp, not Warp_Crimp). Dyed coverage breakup opens on what is costed (a side whose yarn dyeing the costing gives at Rs 0, e.g. a stripe's weft, opens unticked, Undyed) and shows the dye rate the costing used for the shade; one not costed yet says "after you press Apply and recost" (was "on recost"). Checked: the browser checks of these blocks.

## "PPI is" dropped (16 Dec 2026, branch claude/newcost-elements; GP's card "Drop the setting, keep today"; not merged)

New cost: the "Construction is" (Finished / Grey) row is gone; the print's constants are always 7 tiles. S1 (in E1) is set by EPI and PPI.

## Elements and three columns (16 Dec 2026, branch claude/newcost-elements; GP's plan of 16 Dec; not merged)

E1 to E24 in place of S1 to S64 wherever a person reads them (E-chips, the break-up's E column, the path maths, the pop-ups);
the Path map tab's chip "E1–E24", its 24 in order with "Edit for this fabric" and Admin's "Use for all fabrics" (asked
first, then Calculation settings), the ones not in this fabric folded. Under the head and the tabs, three columns: Elements
25% · Inputs 25% · Right price 50%; the strip and its legend gone. An element clicked goes to its input (or pop-up, rate,
setting; Coming soon when not built) and lights it in the other columns. The six steps all open; a step's name goes to it,
its caret folds it. A phone: Right price, then Inputs, then Elements folded, the Save bar at the bottom; "See the cost" gone.
Checked: check_browser 2-create ("New cost: three columns...", "the Elements column and the Path map...").

## Saving from New cost updates the same line (16 Dec 2026, branch claude/newcost-save-same-line; GP's "Stage 1"; not merged)

Save on a line opened from Right cost: the toast says "Saved: should-cost Rs X → Rs Y" (the server's before and after).

## GP's cost table, stage 2 (14 Dec 2026, branch rc14-tables; FE-Rates-Ratecard brief parts T, M; GP's answers Q1-Q6; not merged)

Warp dyed % and Weft dyed % on a yarn dyed fabric (blank: 100, a stripe's weft 0); Print ground (White / Dyed, with the
piece shade) on a printed one; "Print over the cloth" defaults to No print; Dobby shafts and Top beam on the two dobby weave
types.

## Yarn prices in GP's yarn list format; a yarn with no price yet (12 Dec 2026, GP, part K; track 6, branch dec11-t6-yarn; not merged)

Part K: a yarn with no price yet stays in Create cost's yarn lists as "<yarn key> · no price yet"; costing it says why it is not costed (`web/pages/cost.js`).

## No finishing shrinkage on the warp (12 Dec 2026, GP; track 6, branch dec11-t6-yarn; not merged)

GP, 12 Dec 2026: no finishing shrinkage on the warp. Create cost's constants are 7 tiles (8 with PPI Greige, when Finishing shrinkage is used); the print's warp steps are a-e. Words only in `web/pages/cost.js`; the figures are the server's. Checked: check_browser's print check (no "/ (1 - finishing shrinkage)" on the warp, 7 tiles).

## Look v2, step 2, group "home" (10 Dec 2026, branch look-g1 from claude/look-1796912143; GP approved after the cold UI/UX review; not merged)

The active step's number reads white on navy (`--on-accent`). On a phone, Paid for similar cloth, the table of every
line and what changed since a fabric was added are one card a row (`stackable()` in cost.js, `.cc-stack` in cost.css; the
computer and the print are unchanged). Type: the waterfall's 11 px and the field error's 12.5 px are 12 px.

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

Every date and time on this page now goes through FE-Kit's `RP.kit.day` ("09 Dec 26") or `RP.kit.when` ("09 Dec 26 9:05 PM"), India time whatever the device's zone; a time kept without a zone is UTC. The Print / PDF footer's "printed" time is India time. Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## Print / PDF laid out as GP's reference (9 Dec 2026, branch builder-print-ref on claude/method-v2; GP's reference; not merged)

GP's reference, docs/reference/create-cost-print.pdf, and GP's decisions of 9 Dec 2026 (CLAUDE.md section 12). The
report has no card boxes: a header (grey title and rates line, the figure large with "/ m" small and grey, three stats
between thin rules, a rule below); Inputs as two Choice | Value tables side by side; Constants it uses as 8 grey tiles,
value and name only (K, warp crimp, warp wastage, weft wastage, process wastage, overhead, margin, finishing shrinkage,
picked by name; the order-size overhead, reed space factor, "PPI is" and "Overhead on" are not tiles); Yarn weight per
metre (calculation grey, result bold); Cost lines with the share strip and its legend always on top, then Group | # |
Line | Calculation | Rs/m | Running total | Share (the group named on its first line, its sum and share under it when
it has more than one line; the base row shaded; the should-cost under a heavy rule, its figure large in blue); Rates
used in 5 columns (no Basis / date), a warp rate and its weft rate on one row ("Warp and weft yarn") when they have the
same choice, value, unit, rate table and placeholder mark. A new tick box "with paid for similar" beside Print (default
unticked) prints "Paid for similar cloth" after the rates; "with chart" still adds the bar chart at the end. Footer:
grey, under a thin rule (@page margin boxes). Qlty-1: 2 pages; 3 with the chart. Checked: check_browser part 2-create.

## Print / PDF rebuilt as the should-cost report (8 Dec 2026, branch builder-b-print on claude/method-v2; GP's spec; not merged)

GP's spec: Print gives a should-cost report on A4 portrait (12 mm margins, 10 pt type, tables 9 pt), two pages for a
normal fabric, in this order: the header card (as before), Inputs (the choices, two pairs a row), Constants it uses,
Yarn weight per metre (warp a to f, weft a to d, the total, and why PPI x reed space is metres of weft), Cost lines
(# | Line | Calculation | Rs/m | Running total | Share: the base after the direct costs, then process wastage,
overhead, margin, upcharges and the should-cost; lines at Rs 0 left out, GP's decision), Rates used (with each rate's
table and a red "Placeholder" badge), Paid for similar cloth, and the bar chart. A section moves whole to the next page;
only a table longer than a page splits, its header row repeated and no row cut; a cost group never splits. Footer on
every page from @page margin boxes (Chromium supports them: checked in Chromium 158): the fabric code, "Should-cost
Rs X/m", when it was printed, "Page n of N".

`web/pages/cost.js`: `printReport()` builds the report from the cost as drawn, only while it prints (from the Print button
or the browser's own menu); the screen view is unchanged. It reads Method v2's fields of `POST /api/cost`
(`yarn_steps`, `constants`, each line's `calc`, `base`, `process_wastage`, `overhead`, `margin`, each rate's `table`
and `placeholder`); a field missing leaves its section or detail out. The old stamp line and the opened tables are gone.
`web/pages/cost.css`: the report's own rules. Checked: check_browser part 2-create (Method v2's answer for Qlty-1 stubbed
in the check, `method_v2_answer`, until the engine lands: Rs 177.43, sections in order, the page set-up, no "Losses",
lines at Rs 0 hidden, two A4 pages).

## Repo clean-up (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "Repo clean-up"; not merged)

GP: no real supplier or mill name, vendor number or business figure stays in the repository, so that a later history rewrite can scrub old commits with one fixed list; real mill names were replaced by made-up ones ("MU ...") throughout. `web/pages/cost.js`: comments only (made-up fabric codes).

## Part P2, the gap study's rows 7 to 16 (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-p2; not merged)

An optional "GSM on the spec sheet (g/m²)" in the step Name and compare (20 to 1,000; never costed): the result shows it beside the worked-out weight, with a warning past 5% either way to check the EPI, PPI and counts (`gsm_check` from `POST /api/cost`). Add to list keeps it, so the fabric's page shows it too. Checked: check_server part p2.

## Also in other notes and the history

Sections that mention this block's files (`cost.js`, `cost.css`):

- [Front-end split (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-split; GP approved)](FE-Shell.md#front-end-split-1-dec-2026-branch-claudesleepy-dirac-dknzrp-split-gp-approved) (FE-Shell)
- [UI package E: the phone app follows Mailhub's (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-uiE)](FE-Shell.md#ui-package-e-the-phone-app-follows-mailhubs-30-nov-2026-branch-claudesleepy-dirac-dknzrp-uie) (FE-Shell)
- [UI package C: phones and offline (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-uiC)](FE-Shell.md#ui-package-c-phones-and-offline-30-nov-2026-branch-claudesleepy-dirac-dknzrp-uic) (FE-Shell)
- [Architecture since 26 Nov (read before touching the front end)](FE-Shell.md#architecture-since-26-nov-read-before-touching-the-front-end) (FE-Shell)
- [UI package A: Right cost made readable (30 Nov, branch claude/sleepy-dirac-dknzrp-uiA)](FE-RightCost-List.md#ui-package-a-right-cost-made-readable-30-nov-branch-claudesleepy-dirac-dknzrp-uia) (FE-RightCost-List)
- [UI package B: numbers that could mislead a buyer (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-uiB)](BE-RightCost.md#ui-package-b-numbers-that-could-mislead-a-buyer-30-nov-2026-branch-claudesleepy-dirac-dknzrp-uib) (BE-RightCost)
- [Where things stand](../HISTORY.md#where-things-stand) (history)
