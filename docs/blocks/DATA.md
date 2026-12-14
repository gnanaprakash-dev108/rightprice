# DATA: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#data). The files the app or the checks still read from the code folder (keep the repository private). Since 1 Dec 2026 nothing else is kept: old analysis outputs, screenshots, reference workbooks and PDFs, the dated rate master copies and the upload template were deleted (they stay in git history). `docs/INPUT_FILES.md` says what each is.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## GP's cost table, stage 2 (14 Dec 2026, branch rc14-tables; FE-Rates-Ratecard brief parts T, M; GP's answers Q1-Q6; not merged)

`data/Rate_Master.xlsx` (made up) brought onto the cost table by masters.load (one step, as up_to_date does).

## Repo clean-up (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "Repo clean-up"; not merged)

GP: no real supplier or mill name, vendor number or business figure stays in the repository, so that a later history rewrite can scrub old commits with one fixed list; real mill names were replaced by made-up ones ("MU ...") throughout. Both data files are made up (tools/make_up_masters.py) and marked "RightPrice made-up data" in their properties. The
real market file belongs in the server's data folder (`/home/rightprice-data/inputs/`), never in the repository.

## Part F1, "the brain" (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-f1; GP's decisions of 1 Dec 2026)

Deleted: `pilot/Pilot_Results.xlsx`, `pilot/Proposed_Rate_Changes.xlsx`, `inputs/Fabric _ 3Months_4746.xlsx`,
`data/plm_specs_for_po.csv` (in git history; their learnings in docs/blocks/BE-Dashboard.md).

## Blocks step 3: clean-ups (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-blocks3; GP approved)

GP: data files out of GitHub, without breaking the live site or the checks. Deleted from the repository
(they stay in git history; taking them out of the history too would need a force-push GP must approve): the dated rate
master copies (4), `data/plm_value_counts.xlsx`, `pilot/Held_Back_Splits.xlsx`, the reference workbooks and the PDF in
`inputs/` (Should be Cost V1, Should be costing 11th Nov, Fabric Costing_Final, MU Town circular), the upload template
(`templates/`; the app makes it afresh) and `docs/screens/*.png`. Nothing read them. The two public certificates moved
to `checks/fixtures/`. Kept, because the running app or the checks read them: `data/Rate_Master.xlsx` (the seed rate
master), `data/plm_specs_for_po.csv`, `inputs/Fabric _ 3Months_4746.xlsx`, `inputs/Yarn_Inteliigence_Master.xlsx`,
`inputs/public_sources/` (public data), `pilot/Pilot_Results.xlsx`, `pilot/Proposed_Rate_Changes.xlsx`. The live app
could read the private ones from its database, but the checks use them as their test data: taking them out needs GP's
choice (PROGRESS.md, open decisions). `docs/INPUT_FILES.md` lists each file, what reads it, and what was deleted.

## Also in other notes and the history

Sections that mention this block's files (`Rate_Master.xlsx`, `plm_specs_for_po.csv`, `Fabric _ 3Months_4746.xlsx`, `Yarn_Inteliigence_Master.xlsx`, `public_sources`, `Pilot_Results.xlsx`, `Proposed_Rate_Changes.xlsx`):

- [Stage 5 as built (27 Nov, branch claude/sleepy-dirac-dknzrp-stage5, pull request 27)](BE-Rates.md#stage-5-as-built-27-nov-branch-claudesleepy-dirac-dknzrp-stage5-pull-request-27) (BE-Rates)
- [Mill rate card, built in 24 Nov 2026](BE-Rates.md#mill-rate-card-built-in-24-nov-2026) (BE-Rates)
- [Stage 6 as built (29 Nov, branch claude/sleepy-dirac-dknzrp-stage6)](BE-Forecast.md#stage-6-as-built-29-nov-branch-claudesleepy-dirac-dknzrp-stage6) (BE-Forecast)
- [PostgreSQL the only store (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-pgonly; GP approved)](DB-Store.md#postgresql-the-only-store-1-dec-2026-branch-claudesleepy-dirac-dknzrp-pgonly-gp-approved) (DB-Store)
- [Where things stand](../HISTORY.md#where-things-stand) (history)
- [Rules (unchanged; all nine hold)](../HISTORY.md#rules-unchanged-all-nine-hold) (history)
- [Waiting on GP](../HISTORY.md#waiting-on-gp) (history)
- [Rules that have held throughout](../HISTORY.md#rules-that-have-held-throughout) (history)
- [Decisions taken](../HISTORY.md#decisions-taken) (history)
- [Earlier roadmap](../HISTORY.md#earlier-roadmap) (history)
