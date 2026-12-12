# BE-Uploads: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#be-uploads). The Uploads page's log and Bulk upload's background check (`rules/uploads.py`, `rules/quote_job.py`, `rules/uploads_routes.py`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Bulk upload adds only complete lines, at once (12 Dec 2026, dec11-t4-server; GP's Dec 11 job, parts H and I)

Screens fixes (12 Dec 2026): the result's link is `#all-uploads/<batch>`; the "Uploaded by" choices list the viewer once,
as Mine; a file where nothing passed reads "Nothing added", never "0 added to Right cost".

Cold review fix (12 Dec 2026): a batch that added its lines and stopped before it was marked done is finished again with
those lines Added (told apart by the batch's own upload), not "Already in your Right cost".

GP, part I: when the background check ends, every line that passed is added at once to the batch owner's Right cost
(`quote_job._finish` → `_add_passed`, quietly, as the owner, never as whoever's request is running; a late runner is stopped
before anything is added). No Import and no Ready to import for a new batch; a batch left Ready to import keeps Import and
Discard (I8; Import adds as the batch's owner, Q6a). The page reads a finished quote batch Added, Partly added or Not added
from its counts (`uploads.added_words`; the stored status stays 'completed'); lines "Added", "Already in your Right cost",
"Not added: <plain reason>"; `batch()` gives `added`, `already`, `not_added` and `result` (picture 10's words). The failed
rows' Reason column is in plain words. `quote_job.keep_passed` takes an owner and is the one way a file's lines are added
(the job, Claude's tools, POST /api/list/upload and /api/calculator/upload). Uploads' "Uploaded by" (H11): `owner_email`,
`owner_name` and the `uploaded_by` filter and choices for whoever sees everyone only. Checks: uploads part (changed for
part I, reason "GP, 12 Dec 2026: part I"), per_person part.

## Only the rows that passed are imported; the failed rows listed and downloaded (10 Dec 2026, improvement round track 6; GP's walk-through on made-up data: a failed row was imported as "Not costed" with no way to fix it)

GP saw "1 failed | 3 passed" and a button "Import 4 rows" that imported the failed row too. The rule now (one place:
`quote_job._line_result`): Costed and Already kept pass; Not costed and Left out fail and are never written to the fabric
list. `_finish` counts only the costed lines as importable (`Import 3 rows`, `1 row` singular; none: Completed, "No row passed
the check", or "Nothing new to import" when every passed row is kept already); a batch checked before this change reads its
importable from its counts (`uploads.shown`). Import passes the costed lines to `calculator.accept(only=...)`, which keeps
only those rows when costed: the server refuses failed rows whatever the screen shows, and Import with no costed line is
refused (409). After Import the failed lines say "Not imported: <why>". When the last line is done the failed lines are kept
as an Excel in the file's own layout (the sheet read, its headings, only the failed rows) with a Reason column
(`quote_job.failed_book`, upload_log.failed_file, db/170), served by `GET /api/uploads/{batch}/failed-rows` (the uploader or an
admin); let go at Discard and Expired. `uploads.batch` gives the first 10 failed lines (`failed_lines`, `failed_count`,
`failed_more`) and `no_import_words`. The Summary reads "1 failed · 3 passed" (`uploads.summary_words`) everywhere. The
assistant's calculator_upload keeps only the rows that pass too (`quote_job.keep_passed`: each line checked and costed as the
job does, then `accept(only=...)`; the rest returned in `not_imported` with why), and `uploads.quote_counts` counts them as
failed. The Purchases page's "Rows left out" download was looked at for reuse: it lists PO lines in its own columns, so the
quote file's own layout is written here instead.

Fixes from the cold review (same day): one numbering for a line everywhere, its place in the file (1..N, as the side panel),
in the pop-up's failed list too; "No row passed the check" / "Nothing new to import" only for a batch Bulk upload's job costed
(never one logged by calculator_upload); a batch kept at once says its rows not kept as "Not imported: why", and
calculator_upload's answer says them so; a line costed at the check that Import does not keep (kept already meanwhile, or no
longer costed) takes its true status and why (never "Costed"), and the failed rows' Excel is made again when one now fails;
the Excel is let go 30 days after the batch completed (`expire`); `keep_passed` runs under the uploads' lock and lets the book
go; Import on a ready batch with no costed line is refused (checked). `calculator.accept` takes `reasons` ({row: why}) and
answers `already_rows`; the Reason column is set aside only when it is the sheet's last column.

Checked: check_server uploads part and its assistant part (`checks/uploads_checks.py`: Summary "2 failed · 118 passed", Import
118 rows, the line without PPI never kept, "Not imported: why", the failed rows' Excel in the template's columns + Reason read
back as the template, a file of only not-costed rows refused at Import, calculator_upload keeping 1 of 2); ruff; blocks_check.

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

`rules/uploads.py`: its own IST and local-time reading go; `india()` and `now()` use the one clock (the same words). Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## IA v3 part H, the server side (9 Dec 2026, branch claude/peaceful-gates-22pf80-t6-uploads; GP's spec docs/specs/ia-v3.md H and answers 42-49, 53; not merged)

New block. Every upload point's rules function is marked `@upload_log.logs(<object>, ...)` (one line each, so the screen's
address and the Claude tool both make the row): Right cost quotes (`calculator.accept`: Claude's calculator_upload and
today's upload, straight to Completed, answer 47), Fabric list (`fabric_list.list_upload`, one row only, not a second for the
accept it keeps through), Cost template (`rates.bulk`, keeps nothing; its address now passes the uploader), Purchase file and
Fab library (their jobs' rows followed on each read, "read again" puts the row back to In Progress), Mill cost sheet, Yarn
prices (`rates.intake_add` and `dated.intake_add`, made when Add is pressed; the file name is the source, a web page's or a
price service's address too; a preview makes none, answer 44), Blend yarn template (none while waiting for "confirm large
changes", answer 45), Freight charges, Exchange rates; counts as answer 46. Bring in prices' file read
(`POST /api/intake/file`) makes no row (answer 44): the row's uploader is the person who presses Add, whose address takes the
request already.

The quote job (H3, H7-H9, H12): Check the file holds the file in upload_log and costs it line by line in a background thread
(queued, working, a sign of life every 15 s, `resume` after a restart going on from the first line not done), with today's
check on each line (`calculator._check_rows` on that one line; a repeat of an earlier line told by its key, kept per line so
a restart never checks the earlier lines again) and today's costing (`brain.quote_costings`, as the check's preview).
Ready to import is held 30 days (then Expired), Import (`calculator.accept` with the held file, its SHA-256, answer 49's mill
rule) by the uploader or an admin, then Completed with "Imported: N added"; Discard; nothing to import: Completed ⚠.
An admin's Import reads the file with, and keeps its columns under, the uploader's template (`accept(template_by=)`).
`quote_job.tend` (from the Uploads reads, at most every 30 s, and a timer that re-arms itself) takes up jobs a restart or a
database outage stopped, lets go an Import a restart stopped (no sign for 5 minutes) and ends the 30-day holds; the worker
waits for the database rather than stopping. One person may have at most 20 batches queued, being costed or waiting.
Answer 49 is `calculator.mill_rule` (BE-Calculator), used by the job and by Import alike; with Freight included ticked the
upload's Mill and Plant give the lane (`calc_upload.lane_from_upload`, db/101, read by `price_items`). H2: Bulk upload's
form reads unticked when Freight included or GST included is not sent; `TERMS_DEFAULT`, the uploads kept, Create cost's rows
and calculator_upload are unchanged; the template's Read me line says prices are taken without freight and GST unless
ticked. Times kept in UTC, given back in UTC and in India time, 12-hour (answer 53).

Checked: check_server uploads part (`checks/uploads_checks.py`: the 120-line made-up file, the restart halfway, Import,
Expired, Discard, Validation Failed, answer 49, each upload point's row, a Buyer's own rows, paging with a page of 2) and
its assistant part; check_engine; tools/blocks_check.py.
