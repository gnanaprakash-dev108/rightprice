# DB-Uploads: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#db-uploads). The Uploads page's tables (`db/100_uploads.sql`, `data_uploads.py`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## The failed rows' Excel kept with the batch (10 Dec 2026, improvement round track 6; GP's walk-through on made-up data: a failed row was imported as "Not costed" with no way to fix it)

`db/170_upload_failed_rows.sql` adds `upload_log.failed_file` (bytea; additive, idempotent): the lines of a quote batch that
failed, as an Excel in the file's layout with a Reason column, kept when the last line is done (after Import too, when the held
file itself is let go), let go at Discard and Expired. `data_uploads.py`: `has_failed_file` in the batch's row, `set(failed_file=)`,
`failed_file()`, `failed_lines()`.

Checked: check_server uploads part.

## IA v3 part H, the server side (9 Dec 2026, branch claude/peaceful-gates-22pf80-t6-uploads; GP's spec docs/specs/ia-v3.md H; not merged)

New block. `upload_log` (one row per file brought in from this release on: a batch, U-0001 on; its object, file name,
status, who uploaded it and whose it is, times in UTC, Records Processed, Summary, why it failed, the purchase file's or Fab
library's own upload it follows, a quote file held until Import with its SHA-256, terms and column mapping, its hold's end)
and `upload_log_line` (each line of a batch: its row, fabric, should-cost, status, why, and its key for a restart). New
tables only, safe to run twice. Its writes take no lock of a kind and move no version (`store.LOCKS_WITH` "uploads",
"uploads_alive"): no page's figures rest on it. Checked: check_server uploads part.
