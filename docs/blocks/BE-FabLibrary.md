# BE-FabLibrary: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#be-fablibrary). The Fab library: the PLM fabric code list uploaded and read in the background, every code with its construction.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Names, not e-mails, track 14 package C (13 Dec 2026, branch look14-c; GP approved, with the server change; not merged)

GET /api/fab-library: each upload's `uploaded_by_name`; GET /api/fab-library/code/{code}: `by_name` on spec_from, first_in, last_in and each change (rules/access.py add_names). The e-mails stay. Checked: check_server for this block.

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

Every "today" here is India's (`foundation/clock.py` `today_india`/`today_iso`), times kept stay UTC (`store._now`, now `clock.stamp`), and a time or day said in words is in the one style (`clock.when`/`clock.day`, `common._day`). Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## GP's decision "One table: Right cost's" (7 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

GP: "as per WFX toolbar and item column header with same functionality; FE Right cost list is having the same, so I want exactly as it is" (Purchase lines, the Fab library and the Supplier list on Right cost's table). `search` takes `match`: exact finds the codes typed exactly (a pasted list too, case aside); like with a pasted list finds the codes holding any entry; the words typed work as before (the code typed first). `bought` takes both values (both ticked: every code). The download follows the same search. Checked: check_server part f3 (F3-C checks).

## Part F3-A, the second cold review of 3239262..0be19ab (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

The bought-codes cache is gone (its key missed lines moved to another code, removed and put back in one upload, and others). Whether a code is bought is asked afresh each time, exactly as before part F3 (a line of it not removed), as each fabric's own lines (a correlated EXISTS), joined only when the list is sorted or filtered by it: about 60 ms over 100,000 lines and 100,000 codes in a made-up test (the EXISTS written inside the list's ORDER BY was costed so high that PostgreSQL compiled it first: 2 s). Checked: check_server part f3 (a code's lines removed, then moved to another code: the Bought filter follows at once).

## Part F3-A, the cold review of 3239262 (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

`search`: the codes bought are read once and kept in this process until the purchase lines change (the newest line, the lines removed and the fabrics counted from indexes), then joined as a list: a page scrolled to no longer reads every purchase line twice. Nothing is written. Checked: check_server part f3, library.

## Part F3-A, one table tool on the big lists (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

GP's decision: grow Right cost's table into one shared table tool and use it on the five big lists (Right cost's list, the Supplier list, the Fab groups, Purchase lines, the Fab library). No figure, rule or permission changed; the desktop side panel is as it was. `rules/fab_library.py search` takes `offset`, `sort` (bought, the default, or code), `dir` and `bought` (yes or no), answers `total` (the codes matching), and reads the codes bought once with a join (not code by code); no words: every code. The exact code typed still comes first (the first page). New `GET /api/fab-library/download` (page:fab_library; BE-Server's table_tool) with `whole`. Checked: check_server part f3, library.

No section of the old PROGRESS.md was about this block alone. Its history is in the sections listed below (they mention its files).

## Also in other notes and the history

Sections that mention this block's files (`fab_library.py`):

- [Where things stand](../HISTORY.md#where-things-stand) (history)
