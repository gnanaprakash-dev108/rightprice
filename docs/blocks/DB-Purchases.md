# DB-Purchases: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#db-purchases). Mills and their spellings, fabric codes, Fab groups, purchase files and every order line, order types.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Repo clean-up (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "Repo clean-up"; not merged)

GP: no real supplier or mill name, vendor number or business figure stays in the repository, so that a later history rewrite can scrub old commits with one fixed list; real mill names were replaced by made-up ones ("MU ...") throughout. `db/002_purchases_and_fab_groups.sql` and `data_purchases.py`: comments only (migrations are tracked by file name,
so a comment change is safe).

## Part F1, "the brain" (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-f1; GP's decisions of 1 Dec 2026)

`db/012_purge_backup.sql`: the Excel backup of the purchase lines of other series deleted for good. `data_purchases`:
`counted_lines`, `costing_inputs`, `specs_of_codes` (the brain), `shown_code`/`stored_code` (F0001), the series SQL
(`BULK_SERIES`, `SAMPLE_SERIES`, `RETURN_SERIES`; only bulk counts), `other_series_counts`/`other_series_lines`/
`delete_other_series`, `returns`.

No section of the old PROGRESS.md was about this block alone, and none names its files; see [docs/HISTORY.md](../HISTORY.md).
