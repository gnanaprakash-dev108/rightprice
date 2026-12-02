# DB-RightCost: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#db-rightcost). The fabric list's quotes, negotiations and their steps, alerts marked seen, each fabric's status and remarks.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Part F1, "the brain" (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-f1; GP's decisions of 1 Dec 2026)

`db/011_po_costing.sql` (with `data_po_costing.py`): `po_cost` (one costing per distinct basis), `po_costing` (each code:
price, metres, lines, mill, basis, verdict), `po_costing_run` (each run: why, progress, counts, seconds, the fit), the
store kind `costings` (its version moves once per run; the job's writes take its lock without moving it:
`store.LOCKS_WITH` `costing_work`, `costing_status`). Nothing here is typed by a person: every row can be worked out again.

No section of the old PROGRESS.md was about this block alone. Its history is in the sections listed below (they mention its files).

## Also in other notes and the history

Sections that mention this block's files (`001_files_moved_in.sql`, `009_item_status.sql`):

- [UI package B: numbers that could mislead a buyer (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-uiB)](BE-RightCost.md#ui-package-b-numbers-that-could-mislead-a-buyer-30-nov-2026-branch-claudesleepy-dirac-dknzrp-uib) (BE-RightCost)
- [Stage 1 as built (27 Nov, pull request 24)](DB-Store.md#stage-1-as-built-27-nov-pull-request-24) (DB-Store)
