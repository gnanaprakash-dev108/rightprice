# DB-Store: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#db-store). Where everything is kept: the PostgreSQL database (`SqlStore`, the only store), the tables applied at start, the data files copied into an empty database at its first start (`DataFiles`, which only reads them), `export` back to files, locks, and the store's own bookkeeping.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Saving from New cost updates the same line (16 Dec 2026, branch claude/newcost-save-same-line; GP's "Stage 1"; not merged)

`SqlStore.update_list_row`: a fabric-list line's columns changed in place (same Id, same row), inside the caller's list
transaction; the list's columns extended as `_append` does. No new table.

## A pool of connections for the pages (10 Dec 2026, improvement round track 4; not merged)

The review found every page sharing one database connection against 120 worker threads: one slow query held up the rest,
which failed "busy" after 20 s (this fits the live StoreUnavailable of 3-4 Dec), and a save on a connection that had died
while idle failed at once (only reads were tried again).
- **`SqlStore` holds a small pool:** each `tx()` takes a connection for its length and gives it back. Size: the app setting
  `RIGHTPRICE_DB_POOL` (1 to 20), default 4. The budget on B1ms (50 connections, ~35 for the app): the pages' 4 plus at most
  12 background roles' own = 16 per process, 32 while a deploy overlaps the old process. Idle connections are closed: the
  pages' after 60 s (`IDLE_CLOSE`, keeping 1 open), a background worker's own after 5 minutes (`IDLE_CLOSE_OWN`, keeping
  none; made again at its next use; safe for every role, as an idle connection holds no transaction and no session state),
  by a reaper thread every 30 s and at each checkout. A background worker's store (`own_connection`) keeps one connection
  of its own, as before. In-house (`threading.Condition`), no new package.
- **A liveness check on checkout:** before a write, and before a read after 5 s idle (`PING`), one `SELECT 1` outside a
  transaction, sent and read without blocking and given up after 3 s (`PING_LIMIT`); skipped for a connection given back
  under 1 s ago (`PING_FRESH`: a writer's SLICE retries). A dead connection is replaced before the save. A broken connection
  found mid-transaction lets every idle one go (a restart or a network drop took them all); a read is still tried once more.
- **A deadlock or a clash is not a broken connection:** DeadlockDetected and SerializationFailure (not any other TransactionRollback: 40003, a commit outcome unknown) answer
  Busy (try again), and no connection is let go.
- **A read's lock waits are bounded too:** `SET LOCAL lock_timeout` to what is left of its wait (at most WAIT) in the same
  round trip as `SET TRANSACTION`; before, a read waited up to the session's 20 s for a locked table.
- **Kept as it was:** writers of a kind wait for each other through the kind's advisory lock (`pg_advisory_xact_lock`), now
  across the pool's connections as across processes; `SLICE` still gives the connection back while another writer holds
  the kind; one transaction per change with its version moved; reads `REPEATABLE READ, READ ONLY`; `WAIT` bounds the wait
  for a free connection too (Busy after).
- **A `tx()` within a transaction of the same thread joins it** (same connection, committed with it): with one connection it
  ran on the same connection and committed the outer one early; with a pool it would have waited on its own lock. A read
  joins anything; a write joins only a write holding its kind's lock already (or one taking no lock); a write needing another
  kind's lock is refused with an error (waiting for it while holding one could deadlock, and SLICE cannot give the connection
  back mid-transaction). The marker carries the thread, the store and the connection, checked on joining. No nesting was
  found in a full run of the checks; the join is a guard.
- `store.after_write(kind, fn)`: run after a committed write of that kind in this process (BE-Access forgets its people).
- `describe()` (`GET /api/store`, `store_status`) says how the pool stands: size, open, in use.

Checked: check_server layer (`checks/pool_checks.py` "Pool:": 30 requests at once beside a long transaction answered at once
on at most the pool; every connection in use: Busy at the wait, served when one is free; same-kind writers serialised,
another kind not; a nested transaction committed and undone with its outer one, a nested write of another kind refused; the
pool back to 0 in use after an error, a KeyboardInterrupt and a Busy in SLICE; a writer waiting for its kind while every
connection is busy writes once both are free; a row deadlock answers Busy and lets no connection go; idle connections closed
(pages' pool keeps 1, a worker's own 0, reopened at next use); every idle connection killed with `pg_terminate_backend`, the
next save works with no failed attempt; the brain's watch on its own connection), the existing store_checks and
background_lock_checks, and the access part's hung-database check, now hung on the database's side (the people's table
locked by another connection) rather than on the pool's lock.

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

`store._now()` writes UTC from `foundation/clock.py` (it wrote the server's local time, UTC on Azure; nothing stored rewritten). Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## Repo clean-up (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "Repo clean-up"; not merged)

GP: no real supplier or mill name, vendor number or business figure stays in the repository, so that a later history rewrite can scrub old commits with one fixed list; real mill names were replaced by made-up ones ("MU ...") throughout. `store.py`: `begin_rates(data, reason)`, the first rate version of an empty database only (inside one transaction,
nothing written when any rate version exists); `masters.load` uses it. `db/schema.sql`: comments only.
Checked: check_server part layer (made_up_data_checks: a database with three rate versions keeps its count and newest sha256
through begin_rates, copy_files_in, a restart and masters.load with a changed shipped rate master).

## PostgreSQL the only store (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-pgonly; GP approved)

GP's decision of 1 Dec 2026: RightPrice keeps PostgreSQL as its only store; the files store and the SQLite store are gone.
**Nothing in the live database is changed**: no table file is added, changed or removed (`db/` untouched), nothing is
dropped or migrated. At each start the live app does what it did: applies table files not yet applied (none), finds the
database holding the data and copies nothing. The one start-time step removed is the files' guard (the app refused to
start when the data files had changed after the move); with the files never used again it can no longer protect anything,
and it only ever refused, so the live app starts in every case it started before.
- **Removed:** `FileStore` as a store, every SQLite branch of `SqlStore` (connection, locking, `?` parameters, types),
  every `kind == "files"` path in `rules/`, `data_*.py`, `masters.py`, `mcp_server.py` (the "needs a database" refusals and
  their words), the files' guard and `keep-database` (it now says it is not needed), the SQLite fallback in the docs.
- **Kept:** the first-start copy of the data files into an **empty** database, with its checks (every file read back
  exactly, every list fabric costed equal to the paisa, nothing kept otherwise) and `moved_to_database.json` (an empty
  database named for files already copied in is refused): a fresh install is begun from `RIGHTPRICE_DATA`'s files, or
  from `data/Rate_Master.xlsx`. The files are read by `store.DataFiles`, never a live store. `python store.py export
  <folder>` is kept (`DataFiles` writes the files; nothing of `FileStore` was needed). The offline scripts (`pilot.py`,
  `calibrate.py`, `apply_proposals.py`, `refresh_groups.py`, `rate_card.py`, `check_engine.py`) still run with no
  database, on `data/Rate_Master.xlsx` (`masters.load()`/`save()` when `store.missing()`).
- **No `DATABASE_URL`** (or an old `sqlite:///` one): the app starts; `server.py` `NeedsDatabase` answers every page with
  one plain page "RightPrice needs a PostgreSQL database: set DATABASE_URL (see README)" (503), every `/api` and `/mcp`
  address with the same words; `/mcp/health` still answers, `store_unavailable` saying so. No background job starts.
- **Checks:** `check_server.py` runs on PostgreSQL only (`RIGHTPRICE_TEST_DATABASE_URL` required; without it the run fails
  saying so); `RIGHTPRICE_CHECK_PARTS` as before. The move proof is now: a database filled through the app, written out
  with `export`, the folder (with a dated rate master copy beside it) copied into an empty database at its first start:
  every answer equal (all 1,708 costings to the paisa), the files only read, and the new database written out again gives
  the same files byte for byte. New: no `DATABASE_URL` and an old `sqlite:///` one (the plain page, `/mcp/health`), an
  empty database for files already copied in. Checks that ran only on the files leg but test no store (package D's text
  checks, the dated-rates proof over every purchase order) now run on PostgreSQL. `check_browser.py` runs the app on a
  throwaway database on the test server. GitHub: six jobs (server postgres suite | assistant | access,move,layer; browser
  1 to 3 of 3), each with its own PostgreSQL 16; `checks` unchanged.
- **Check counts (server):** before (GitHub run of a65574e, six jobs) 1,510 check lines, 980 names: files,sqlite 908
  lines (676 names), postgres 602. After (one local full run) 606 lines, 606 names, all OK. Of the 602 postgres names,
  591 are unchanged; 11 are gone or reworded: reworded for the new proof (the move's "exactly as on the files", "written
  back out ... same answers", "a data folder filled ... on the files", the unreachable database's advice, the non-PostgreSQL
  setting), removed as only about the files or SQLite (the files' guard and keep-database twice, the export while the guard
  stops the app, the advice after the move, the relative SQLite path), and "Bring in prices reads a real public page"
  (needs direct internet: GitHub only, as before). The files,sqlite legs' checks removed as files/SQLite only: every
  "[files]/[sqlite]" duplicate of a postgres check, the files store's "needs the database" answers (stage 2, every line,
  Fab library, dated rates, forecast, Paid for similar cloth, users and the admin page, the assistant's four files checks),
  the dated backup file beside the rate master, the moves into SQLite, the SQLite heartbeats. Checks that ran only on the
  files leg but test no store now run on PostgreSQL. New: 10 (the new move proof and export, no DATABASE_URL, an old
  sqlite:/// one, an empty database for files already copied in, data files changed after the move).
- **Local timings** (4 CPUs, shared with other sessions' checks): check_server.py all parts 31 min (suite 26, assistant
  28, access 1.5, side by side); check_browser.py's three shards side by side about 12 min each (294 check lines, 274 names, as
  before; one renamed: the app starts on a database of its own on the test PostgreSQL, not SQLite); check_engine.py 1 s.
- **After merging PR 49 (print costing):** its new check ("the same construction asked on another dye method names the
  group as filed on its route") runs on PostgreSQL; check_server.py 614 lines, ALL OK (29 min); the browser shards ALL OK.
  GitHub's first run of this branch failed in browser 2 of 3 on two races of the check, not the app: the Item tab's save
  was read from the server before it had landed (the moved values already said "Last changed by" the same person; now
  the check waits for the saved status on the server), and a Fab library search typed while the page drew itself again
  showed no rows (now typed again up to three times, saying what the page showed). Locally a third race showed once, in
  package E's boot screen (its words not parsed yet): the check now waits for them.
- **Offline scripts** say on start which rate master they use ("no DATABASE_URL: using the rate master in the code
  folder ..., not a database; the live data is never touched"). The review skill keeps one seeded copy of GP's data
  (`rp_seed`) and a database per review made from it, dropped once the review is merged (GP, 1 Dec 2026).

## Stage 1 as built (27 Nov, pull request 24)

- **Three layers.** Costing engine: `engine.py`, `masters.py` (unchanged arithmetic). Business rules: `rules/`, one module
  per area (`common`, `costing`, `fabric_list`, `pack`, `rightcost`, `costsheets`, `mills`, `tracker`, `supplier`,
  `alerts`, `drafts`, `dashboard`, `rates`), moved out of `server.py` function by function with a script that used
  Python's own parser, changing only references between modules (`tracker.nego_summary`); a module refers to another by
  its name, so there are no circular-import traps. Web requests: `server.py`, one thin route per address (the same paths,
  methods and parameters as before), `common.Refused` turned into the old `{"detail": ...}` answers, `common.Download`
  into files, `store.StoreUnavailable` into 503. The signed-in person is read from Azure's header and passed down; it can
  no longer come from the address. `mcp_server.py` and the checks call the rules directly.
- **Data layer: `store.py`.** `FileStore` (the five files, exactly the reads and writes the app made before) or
  `SqlStore` (PostgreSQL through psycopg 3, or SQLite), chosen once by `DATABASE_URL`. Tables: `db/001_files_moved_in.sql`
  (numbered files applied once at start, recorded in `schema_migration`; `@ID@ @BLOB@ @REAL@` are the only words that
  differ between the two). The rate master is kept whole, each save a new `rate_version` (the earlier ones are the dated
  copies); the fabric list's cells are kept as the text the CSV held and read through the same CSV reading, so every row
  reads back exactly; each list row's saved costing records its `rate_version_id` (empty for rows copied in). Caches key
  on `store.version(kind)` (file times, or a counter per kind). Writers of a kind wait for each other across processes
  (advisory locks / `BEGIN IMMEDIATE`); reads on PostgreSQL see one moment (repeatable read); keepalives, a user timeout,
  statement and lock timeouts, and a 45 s wait limit stop a dead connection freezing the site.
- **The move.** With `DATABASE_URL` set and the database empty, the app copies the files in at its first start, in one
  transaction: the dated rate master copies first as earlier versions, then the one in use, the list, the tracker, the
  alerts seen, the cost sheets. Inside the transaction it checks each reads back as the file does and costs every list
  row on both; anything different and nothing is kept (`Refusal`). It then writes `moved_to_database.json` beside the
  files (the only file it adds; the files themselves are only read). Afterwards: an empty database with that note
  present is refused (a wrong database name does not silently refill from old files); if the files are worked on after
  the move the app will not start on the database (deleted or moved-away files and a rate master that is only the shipped
  one do not count), until `python store.py keep-database` sets them aside; a database down at start is tried again
  every 15 s. `python store.py export <new folder>` writes the database out as files (works even when the guard stopped
  the app). `/api/store` shows the store, its counts, the copying in and its check, or the error with advice.
- **GP's decision, 27 Nov: the placeholder share is worked out every time.** `rules/costing.py` `_placeholder_share` gave a
  line resting on two placeholders (a finish's upcharge: Finishing and Finish upcharge) to whichever came first in Python's
  set order, which changes at each start: 9 of the 1,696 purchase-order verdicts flipped at restarts (Push or Fair against
  Ask break-up). Now the line counts for both; the 9 read Push (5) and Fair (4) every time. Found while proving the move.
- **Checks.** `check_engine.py` ALL OK. `check_server.py` ALL OK (611 checks, about 2.5 minutes): the 191 server checks
  on files, SQLite and PostgreSQL side by side; then a data folder filled through the app on the files (two mill sheets,
  fabrics added, a rate edit, a cotton price, negotiations with every kind of step and one removed, an alert seen, a row
  removed, cost sheets) is copied into PostgreSQL and SQLite as the live app does it, and every page's answer must be
  exactly equal (all 1,708 costings of Right cost and the list with and without a yarn move, the pack, alerts, tracker,
  supplier pages, drafts, dashboard, tables, downloads); the files byte for byte unchanged; the export round trip giving
  the same answers; the guards, an unreachable database (503, no password anywhere), a restart after an outage, the
  data layer's locking and reconnecting. Every run uses one `PYTHONHASHSEED` so runs compare like with like. It never
  uses `DATABASE_URL`: PostgreSQL comes from `RIGHTPRICE_TEST_DATABASE_URL` (refused if it names an azure.com host), with a
  throwaway database per run, dropped at the end. The "checks" job brings PostgreSQL 16 and requires it
  (`RIGHTPRICE_CHECK_REQUIRE_POSTGRES=1`).
- **Reviews.** Two cold reviews ran side by side (one on the running app across the stores, one reading the change):
  11 and 8 findings, most confirmed by running them (a dropped connection freezing the site, an outage at start lasting
  until a restart, the files' guard locking GP out when nothing was worked on, export failing when needed, older tracker
  steps blocking the move, a tracker read failing during another process's write, uploads overlapping, the day's backup
  skipped on applying drafts, a password leaking in error text, an empty database refilled from stale files). All were
  fixed. **A second reviewer confirmed most fixes by running them** (and the placeholder fix across two seeds) and found
  more: a refused setting used anyway on the first request (serious), `/mcp/health` touching the database on the web
  server's own loop, the app's own URL reading differing from libpq (now only where the password ends is decided by the
  app; libpq reads the rest; the password is always taken as typed), waits of up to 90 s, a rate save waiting on another
  dropping its connection, the guard still refusing in the usual archive case. Those were fixed after it and checked by
  `check_server.py` (613 checks), **not by a third reviewer**.
- **Left as they are (told to GP):** two people saving rate tables at the same moment can lose one edit (as on the files);
  on the database, an old fabric code with leading zeros keeps them ("00123"), where the files dropped them on their
  first rewrite; offline scripts (`pilot.py`, `calibrate.py`, `rate_card.py`, `build_masters.py`) work on the files;
  `apply_proposals.py` now keeps its copy through the store; the `python store.py` commands in Azure's SSH window have not
  been tried; a URL with several hosts is refused; a file-mode start with newer code that adds tables to an old rate master
  writes a master the guard counts as changed (`keep-database` clears it); while the database is slow, pages wait up to
  about 20 to 30 seconds before a 503 (120 worker threads, so pages and static files keep answering).

Found while measuring on 27 Nov, and told to GP:
- **The calibration's "held-back third" is not a fair test.** It splits by fabric code (`pilot.held_back`), and the 1,696
  costed fabrics are only 455 distinct constructions per mill (433 across mills): 193 constructions (1,296 fabrics) sit on
  both sides. The reported held-back improvement is optimistic. No rate changed because of this. Stage 5 fixes the split.
- 1,482 of the 1,696 rest on at least one placeholder rate; 8 of 19 fabric types have under 30 fabrics; the pilot keeps no dates.
- Most fabric codes were ordered once (378 of 4,495 priced codes have three or more orders), so a per-code price chart is
  thin until more months are loaded; the Fab group chart is where the history shows.

## Also in other notes and the history

Sections that mention this block's files (`store.py`, `schema.sql`):

- [Stage 5 as built (27 Nov, branch claude/sleepy-dirac-dknzrp-stage5, pull request 27)](BE-Rates.md#stage-5-as-built-27-nov-branch-claudesleepy-dirac-dknzrp-stage5-pull-request-27) (BE-Rates)
- [UI package B: numbers that could mislead a buyer (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-uiB)](BE-RightCost.md#ui-package-b-numbers-that-could-mislead-a-buyer-30-nov-2026-branch-claudesleepy-dirac-dknzrp-uib) (BE-RightCost)
- [Named blocks, step 1: the map (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-blocks1; GP approved)](DOCS.md#named-blocks-step-1-the-map-1-dec-2026-branch-claudesleepy-dirac-dknzrp-blocks1-gp-approved) (DOCS)
- [Where things stand](../HISTORY.md#where-things-stand) (history)
