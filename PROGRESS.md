# RightPrice: progress and handover

As of 1 December 2026 (named blocks, step 2: a change checked by its blocks, below; named blocks, step 1: the map in docs/BLOCKS.md, below; PostgreSQL the only store, below; GitHub's checks side by side, below; the front-end split: web/rightcost.js in seven files, nothing on screen changed, below), 30 November 2026 (UI package D: plain words, one style, Create cost's checks, below; UI package E: the phone app follows Mailhub's, below; UI package C: phones and offline). As of 27 November 2026 (evening). **Start with "Handover, 26 November 2026" below; its first section is the rebuild agreed on 27 November, and stage 1 is built.** The earlier handover
(25 November) and the sections after it are the record of how the tool got here, oldest first.

## Handover, 26 November 2026

### Named blocks, step 2: a change checked by its blocks (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-blocks2; GP approved)

A pull request that touches only FE- and BE- blocks now runs only those blocks' checks and a smoke test: about 5 minutes
on GitHub for most FE- blocks instead of about 16. **No app file changed** (no behaviour, figure or wording); only the
checks, the workflow and the docs.
- **Every check is tagged** with the blocks it covers: `CHECK_TAGS` in `check_server.py` (the suite in 27 parts, e.g.
  `tracker`, `stage2`, `package_d`; and the parts access, assistant, move, layer) and `check_browser.py` (its sections;
  section 2 is now 12 parts, 2-create ... 2-files, each setting up its own data). A check made outside a tagged part fails
  the run ("Every check that ran is tagged ..."). `CHECK_NEEDS` says which parts set up data another rests on (the
  drafts and alerts on the supplier page's rows, the purchase-history parts on stage2, dated on the list's row).
- **`RIGHTPRICE_CHECK_BLOCKS=FE-Fabric-Page,BE-RightCost`** runs only the parts tagged with those blocks, what they need,
  and the smoke test; not set, everything as before. Section 1 then opens only those blocks' pages (all for FE-Shell/Kit).
- **The smoke test (SMOKE), always run:** check_browser opens every page and popup tab once at 1440 x 900 and on an iPhone
  13 (drawn, no console error, no sideways scroll: 64 checks, about 1.5 min); check_server costs the example fabric
  (181.40), serves the pages and files, and asks every GET address once (54; none answers 5xx).
- **`tools/blocks_check.py`** also checks the tables (every block named exists, every FE-/BE-/DB- block has checks, each
  block's "Check tags" line in docs/BLOCKS.md matches) and has `--changed` (the blocks of `git diff origin/main...HEAD`),
  `--plan` (what GitHub runs) and `--tags`.
- **GitHub (`checks.yml`):** a first job "which checks run" plans. FE-/BE- only (at most six blocks): the suite job (smoke
  and the blocks' parts, with the engine, the map and node --check), the access and assistant parts only if tagged, one
  to three browser shards of the tagged sections, and for an FE- block "screens against main". Everything as before for
  a DB- block, CHECKS, DEPLOY (requirements.txt), DATA, TOOLS, docs/BLOCKS.md itself, a file in no block, more than six
  blocks, the label `full-checks`, every push to main, the nightly run (cron 20:41 UTC, 02:11 IST) and a run by hand. The
  job "checks" passes only if every job that ran passed. **A failed nightly run** shows red under Actions > Checks
  (filter: event "schedule"; the run's page names the failing job) and GitHub e-mails it to whoever last edited the cron.
- **Screens against main** (`tools/screens_compare.py`): main's code in a worktree and the change side by side, each app on
  its own database with the same data (the purchase file and Fab library loaded through the app), RIGHTPRICE_TODAY, the
  browser clock fixed, the same hash seed, animations and caret off, times of day written 00:00, toasts hidden, verdicts
  settled before each picture; every page at 1440 x 900 and iPhone 13 (64 pictures, about 4 min). A page outside the
  blocks changed that differs by more than 0.2% of its pixels fails the job; the pictures and the differences (in red) are
  the artifact "screens". **Report only for now (never fails):** main against itself gave 64 of 64 the same in one run,
  but in a second run a supplier's page on a phone differed by 1.2% (its long tables), so it cannot gate yet; a deliberate
  change to dashboard.css was found (the Dashboard, and the popups over it, on a phone). Drop `--report-only` in
  checks.yml once it has been the same run after run.
- **Proof (local, on a machine shared with other sessions' checks):** every tagged part ran on its own or with few
  others and passed (server: FE-Fabric-Page; BE-RightCost; BE-Rates,BE-Settings; FE-FabLibrary,BE-Forecast. Browser:
  FE-Fabric-Page; BE-RightCost; FE-Dashboard,BE-Server,FE-Bulk; BE-Forecast,FE-FabLibrary,BE-Purchases; FE-Forecast). One
  hidden dependency found and declared: dated_checks reads the fabric-list row the list's checks leave. Full run: ALL OK
  everywhere; check_server 614 check lines as before (the same names; plus 1 smoke and 4 "tagged" checks), check_browser
  299 as before in three shards (the same names; plus 64 smoke and 3 "tagged"); check_engine, blocks_check ALL OK.
- **What a change runs** (`--plan`; GitHub times estimated from the run of 8aeb2ad): (a) FE-Fabric-Page only: the suite
  (smoke, rightcost, tracker, supplier, drafts, package_b_before; about 3 min), access (2 min), browser in 3 shards (smoke,
  1 for its pages, 2-fabric, 2-packageb, 2-groups, package_d, package_e; about 6 min), screens (about 5 min): about 6 min
  in all. (b) BE-RightCost: the suite with stage2 (about 7.5 min), assistant (4 min), browser in 2 shards (smoke, 2-create,
  2-bulk, 2-prices, 2-packageb; about 5 min): about 8 min. (c) DB-Purchases: everything, about 16 min as before. FE-Shell
  (section 3, 9 min) and the purchase history's BE blocks (stage2) are the slow ones.

### Named blocks, step 1: the map (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-blocks1; GP approved)

GP approved rebuilding the app as named blocks, so a change is asked for by name ("FE-Fabric-Page: ...") and touches and
is checked only in that block. Step 1 is the map; no behaviour, no figure and nothing a non-admin sees changed.
- **docs/BLOCKS.md:** 42 blocks (15 FE, 14 BE, 8 DB; TOOLS, CHECKS, DEPLOY, DOCS, DATA), each with its purpose, files,
  `/api` requests, tables, what it depends on and its checks; a table of pages and their blocks, of tables and their
  blocks, and the changes from the proposal (FE-FabGroups is in FE-Purchases and FE-Budget/BE-Budget in FE-/BE-Forecast,
  as one file draws each pair; new FE-Bulk, FE-Compare, FE-Pack, BE-Server, BE-Dashboard, BE-Pack, DB-Store,
  DB-RightCost; `pilot.py`, `rate_card.py`, `yarn_seed.py`, `paths.py`, `grouping.py` are app code, not TOOLS, because the
  app imports them). Written on main after PostgreSQL only (PR 50: no file moved; `store.py` keeps `DataFiles` for the first copy into an empty database) and the front-end split (PR 51).
- **`tools/blocks_check.py`** (GitHub's checks, with check_engine): every file git keeps in exactly one block, every file
  named there present, every name on the screens a block of the map.
- **Block names on the screens, admins only:** user icon > "Show block names" (off at first; kept in that browser;
  `web/pages/blocks.js`): a small label at the top right of each page and on the New cost popup's tabs, the price popup,
  the quick view and the Filters drawer. None in the side panel (its look unchanged; the one new entry is in the account
  menu). "Admin" is a person who may manage users; with permissions off (no `RIGHTPRICE_ADMINS`) that is everyone, as for
  "Show unused setup lists".
- Checks: check_browser's new section "blocks" (each page and panel of the table shows its label as an admin with it on,
  and blocks.js names the same; none with it off; the menu entry turns it on and off; a Buyer never sees it).

### Front-end split (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-split; GP approved)

A pure move, so that parallel work stops colliding: **no wording, styling, number or behaviour changed.** `web/rightcost.js`
(1,845 lines) is now seven plain scripts sharing one global scope (no build step, no new library), loaded in this order by
`web/rightcost.html` after `library.js`: `web/shell-base.js` (CONFIG, icons, state, DOM helpers, toasts, tooltips, bottom
sheets, menus, dialogs, colours), `web/pages/rightcost-filters.js`, `-table.js`, `-list.js`, `-suppliers.js`, `-item.js`,
then `web/rightcost.js` (the shell: side panel / bottom bar, routing, page frame, quote alerts, New cost popup, setup lists,
events and the start, which runs last so every function exists). The side panel's code moved unchanged. The page files hold
only declarations and listeners at load time, so their order among themselves does not matter; each new file is stamped
with its version by `server.py` (`shell-base.js` named there; `web/pages/` is read whole) and so precached by `web/sw.js`.
`check_server.py` reads Right cost's addresses from all seven files, the Suppliers tab's counting from `rightcost-suppliers.js`.
No other file in web/ is over 1,000 lines (purchases.js 780, pages/cost.js 685); `rightcost.css` (660) is left whole.
Desktop (1440, light and dark) and iPhone 13 screenshots against main: pixel-identical. PR 49's printing changes to
rightcost.js were merged into the files that now hold those lines (table: the route marker; list: routeMark/routeShort, the
compact rows' and cards' reason line; item: Route and Pattern fields, the printing line in the costing tab).

**Timing-sensitive checks to watch** (check_browser.py, not changed): on a loaded machine (other sessions' checks running) each
of these failed once in four runs and passed on the others: (1) package B's phone card read 800 ms after a search's Enter
(the first card was still the unfiltered one); (2) package B's "status and remark saved on the Item tab": it waits for "Last
changed by buyer.b", which the moved-in record already shows, so the server is read before the save lands; (3) package B with
C, offline "Edit status and remarks" / Calculation settings' Save: the toast text read before it said "Nothing was changed".

**The aim of the tool is a better negotiation with the vendor.** Every screen is judged by whether it
helps a fabric buyer walk into a meeting with a mill better prepared. The owner is GP.

### PostgreSQL the only store (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-pgonly; GP approved)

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

### Print patterns costed with printing (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-print; GP's decisions)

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
    Rs 18 a metre, "Mill rate card 23 Nov 2026"; the engine already allows a print method over yarn dyed cloth). The PLM
    names no method, so Rotary (`pilot.YD_PRINT_METHOD`, the card's lower charge; Digital is Rs 55) was the build's choice:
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
  to unsure; Printed plain is now 78 fabrics at median −24.3%. Arvind: firm Push Rs 23,62,754 on 39 → **Rs 17,66,329 on
  34**; unsure Push apart Rs 28,48,166 on 30 → **Rs 15,10,884 on 15**. Rajapalayam and Jaydee unchanged (firm Rs 6,14,283
  on 20 / unsure Rs 35,45,535 on 16; firm Rs 15,780 on 1 / unsure Rs 2,48,783 on 4). F327ASS810945: should-cost Rs 171.31 to
  **Rs 233.42**, paid Rs 254, +48.3% Push to +8.8% "Ask break-up, above range" (unsure: placeholder rates; printed plain
  fits poorly).
- **The cold review of 9aa559a, fixed (1 Dec 2026):** (HIGH) a row's Pattern showed the costing's pattern, "Solid" for a PLM
  pattern not on the rate master's list (Yarn Dyed Checks/Stripes With Print, Engineered Print, Yarn Dyed Chambray), beside a
  reason naming the print. A row now carries the PLM's pattern and the one costed (`pattern_costed`); where they differ the
  page says both and the row is "Tool unsure: the fabric's pattern fields disagree (Solid vs ...)" (`rightcost.pattern_clash`):
  **12 purchase-order rows** (5 Yarn Dyed Chambray, 4 Engineered Print, 2 Yarn Dyed Stripes With Print, 1 Yarn Dyed Checks
  With Print; 10 priced). Only F327ALS810348 changes verdict trust (Push, firm to unsure): **Nsl Textiles firm Push Rs 56,951
  on 1 → none; unsure Push Rs 2,15,379 on 3**. Arvind, Rajapalayam, Jaydee unchanged. (MEDIUM) the list's Route cell reads
  "Printed*" / "Yarn Dyed + print" with the reason on hover or a tap; a phone's row and card a line; a Fab group page a note
  under its heading; the Costing tab "Printing (Rotary)" as its own line (`print_line`, the rate card's charge; the engine
  unchanged); "Worked out again" says "not set", not "blank", and "the first test", not "the pilot" (also "letters of intent
  (ZLOI) left out"; the jargon scan now looks for those). (LOW) a true minus in "paid −18.3% against should-cost on average";
  Create cost's "Paid for similar cloth" names a group of the same construction filed on another dye method (F327ASS810945:
  Fab-2078, Piece Dyed) instead of "No Fab group has this construction yet"; the Dashboard no longer says "Rs 0 on 0 Push
  fabrics" for a mill with only unsure Push rows (Sri Shyam Fashion India).
- **For GP:** (1) the Piece Dyed print rows were close to their price as Piece Dyed (median +6%) and are 19% below it as
  Printed: the printing rate (Rs 390/kg) looks high for these cloths, as the pilot found for printed plain and twill (GP
  reviews it). (2) Rotary for the Yarn Dyed prints. (3) The 60 knock-on rows. (4) Rerunning `pilot.py`/`calibrate.py` now
  costs these with printing too.
- Checks: `check_server.py` package B (the rule on F327ASS810945's specification, a Solid pattern unchanged, the Yarn Dyed
  one with its yarn dyeing and exactly the Rotary charge added, Create cost unchanged, the trust reasons, on the data every
  such row costed so with its reason); stage 2's "the pilot's choices" and "no row worked out again" expect them;
  `check_browser.py` (the row's page says why). Dashboard: with more Printed fabrics the route split's 7% labels were cut off
  on a phone (check_browser caught it); a segment's label shows on a phone only above 9% (6% elsewhere). Not run: a cold
  review (rule 7), PostgreSQL (GitHub's job).

### GitHub's checks side by side (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-ci; GP approved)

The one "checks" job took about 43 min (check_server.py ~29, check_browser.py ~20, one after the other; 59 min with package D). Now nine jobs run
side by side, and the job named `checks` waits for them and passes only if all nine passed (still the check a merge waits
for); a newer push to a branch cancels the run it replaces. No check was removed and none changed what it checks.
- **Server, six jobs** (one matrix): `RIGHTPRICE_CHECK_STORES` files,sqlite or postgres, times `RIGHTPRICE_CHECK_PARTS`
  suite | assistant | access,move,layer (check_engine.py and `node --check` with the files,sqlite access job). The parts
  are independent: each runs in its own process on its own data folder and its own database (the move builds its own
  folder), so they need nothing from each other. The move is proved into SQLite in one job and into PostgreSQL in another
  (each with its export and guards). The postgres jobs keep `RIGHTPRICE_CHECK_REQUIRE_POSTGRES=1`. Neither setting given:
  everything, as before. When the files and SQLite are dropped, the three postgres jobs are all that is left.
- **Browser, three shards** (`RIGHTPRICE_CHECK_SHARD=i/3`): sections shared out by measured time (`SECTIONS` in
  check_browser.py): 1b, 3 | 1c, 2, package_d | 1, phones, package_e (about 11.5 min each here, including ~2 min loading the
  purchase file and the Fab library first). Section 3 without section 2 sends section 2's mill sheet and cost sheets through
  the API first (their quote alert and drafts are what gives a role "mark seen" and "apply drafts") and takes a fabric's and
  a supplier's address from the data. Each run prints each section's time, and each part of the server suite its time, so
  the shares can be measured again.
  Since 1 Dec 2026 the shards run in Playwright's own image (`mcr.microsoft.com/playwright/python:v1.65.2-noble`, Python 3.12,
  Chromium and its fonts installed; pip's playwright pinned to the same 1.65.2): `playwright install --with-deps` had to
  fetch fonts from the runner's apt mirrors, which timed out and failed every run on the new Ubuntu image. PostgreSQL is
  reached there as `postgres:5432` (the service's name). To move Playwright on, change the image tag and the pin together.
- **Coverage, measured 1 Dec:** browser: GitHub's full run of main's code (with package D) 287 check lines (273 names), the
  three shards 294 (274); no name missing (the extra lines are each shard's setup checks and the one above). Server:
  GitHub's full run (before package D) 1464 lines (948 names); the six jobs locally 1479 (951); missing only "Bring in
  prices reads a real public page", which runs only where the machine reaches the internet directly (GitHub does; this
  container does not).
- **Timing:** the long pole is each store's `suite` job: its checks run one after another in one process and share data
  in order (forecast ~8 min, stage 2 ~7, the Fab library ~4 on PostgreSQL), so they cannot simply be split across jobs.
  Here, under other sessions' load, the suite took 34–36 min (26 min earlier with less load); `assistant` 12 min,
  `access,move,layer` 13 min, browser shards 11.5 min. On GitHub's own runner the suite alone is expected at about 15–25 min,
  so the run at about that. Lower than that means splitting the suite itself (its order dependencies first).

### UI package E: the phone app follows Mailhub's (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-uiE)

GP's choice of 30 Nov 2026 (all four groups approved), from the comparison of RightPrice's phone app with his Mailhub app.
**No costing number, rate, verdict, trust rule or figure changed. The computer's side panel is as it was**: desktop
screenshots before (main 6160c14) and after at 1440 x 900 and 1280 x 800, folded, open, the Prices menu (clicked and hovered),
the account's menu and a rail tooltip, light and dark, are pixel-identical except the account menu's colours entry (rows
85 to 117 px), now the three-way choice; it is the height of the link it replaced, so nothing under it moves.
- **Bottom bar (phones: under 700 px wide or under 500 px high).** `#rail` is laid out as a bar of tabs at the foot (Home,
  Right cost, New cost, Prices, Account; 56 px, a 12 px name under each icon, the current one marked by a saffron line and
  words), padded for the iPhone's home bar (`viewport-fit=cover`, `env(safe-area-inset-*)`). New cost and Account are two
  tabs that exist only on a phone (`.item.ponly`, never displayed on a computer); the logo, arrow and avatar are not shown.
  The page takes the whole width with room under it for the bar; the selection bar, toasts and the offline line sit above
  the bar. Account is lit on the account's pages and on a page whose own item is not on the bar (D's Purchases: in the Account
  sheet on a phone, six tabs do not fit 320 px). The page heading's New cost button is hidden on a phone (it is a tab).
- **One bottom sheet** (`web/rightcost.js` `bottomSheet`, `sheetOpened`, `shutSheet`; `web/phone.css` `.bsheet`): the Prices
  and Account menus (`#flyout`), Right cost's Sort and filter and every ⋮ menu (`menu()` on a phone) open from the bottom edge,
  full width: handle, title, 44 px ×, 52 px rows, at most 90% high with their own scroll, the page dimmed and held still
  (`html.sheet-open`). A tap beside a sheet is decided by the finger's position (package C's `under()`), Back closes only the
  sheet (package C's history step), a page picked in a sheet takes its step; a choice in a ⋮ sheet runs once the step is given
  back. Right cost's Filters drawer also rises from the bottom on a phone.
- **Compact Right cost rows** (`compactView`): flush rows with dividers, about 100 px: code · supplier; Paid · Should · Gap %
  and Rs; the verdict and Firm / Tool unsure (grey). Four whole rows show on an iPhone 13 (two cards before). Tap anywhere opens the fabric, the tick is its
  own 44 px. ⋮ > Compact rows / Detailed cards (and Sort and filter > Rows), kept per browser (`rc-density`); Detailed is
  package A's cards.
- **Everywhere:** page-shaped grey outlines while a page comes (`RP.kit.skeleton` for the Dashboard and every page of
  web/pages; Right cost's `skeletonRows`), busy for a screen reader; one empty and error state (`RP.kit.emptyState`: icon,
  title, line, one button, detail behind "Details"; page load errors, Right cost's "No records to view" and load failure);
  toasts of 10 s that wait under a finger, the pointer or the focus, with × and Undo (status and remarks put back on the
  server; the columns' Reset to default); colours System (default, follows the device as it changes) / Light / Dark where
  the two-way switch was (`rp-theme` holds light or dark, nothing for System; `theme-color` follows).
- **Checks:** `check_browser.py` `package_e` (the bar on iPhone SE, 13, Pixel 7 and a phone on its side, the iPad Mini as a
  computer; compact rows, four or more in view; the sheet; colours on a phone and a computer; toasts and Undo; outlines; the
  error and empty states; the computer's side panel measured against main's geometry). Package C's phone checks now drive
  the bar and sheets (a tap above a sheet, ×, Back, Account lit; the offline line above the bar); package A's card checks
  run with Detailed set; `DRAWN` waits past a page's grey outline.
- **Not done / left:** Purchases' own tab on a phone (in the Account sheet instead); a weave-merge Undo waits for package D;
  rule 7's cold review of these screens. In a phone on its side the 56 px bar leaves about 1.5 compact rows in view.

#### UI package E after its cold review of 3cdd01e ("fix the 2 highs, then merge"), fixed the same day
- **High:** Filters on a phone is the shared bottom sheet (handle, a dialog, a history step: Back or a tap above it closes only it
  and keeps a pick not yet applied for the next opening; Apply applies). A costs request that fails with nothing kept shows the
  error state with Try again (`loadFailed`), never grey rows for ever, and no "0 of 0 records" count while loading or failed
  (the Dashboard and Prices pages already showed the error state; its title is in sentence case: "Prices could not be loaded").
- **Medium:** compact rows are three lines on an iPhone 13 and a Pixel 7 (Paid · Should · Gap % on one line; the gap in rupees
  said short, "Rs 4.9 lakh" as the tiles say it, on the verdict's line, the full figure in its title): five rows in view on an
  iPhone 13. An iPhone SE (320 px) still puts Gap % on a line of its own. 44 px on Right cost's title, a fabric's tabs, its
  status and remarks, the crumb's links and the Filters rows; a page opened from the list starts at its top; choosing colours
  shows no toast.
- **Low:** `aria-current="page"` on the current tab; every sheet a dialog (`aria-modal`, labelled) that takes the focus, keeps
  it (Tab goes round) and gives it back; no tooltips on a touch screen; one Rows control in ⋮ (Compact / Detailed / Table; Sort
  and filter no longer has a View switch on a phone); the Account sheet titled "Account" (the name under it when signed in) with
  "Colours" over its switch; New cost's popup leaves the bar in view with New cost marked; table headers 12 px on a touch
  screen (iPad); a first status change undone says "Not set yet" again. Desktop click-opened flyouts staying open: as main, left.
- Checks: `package_e` gains the Filters sheet, the failed load, the targets, the top of a fabric, focus, Account, New cost, the
  iPad's headers and "Not set yet"; package A's walk to the table uses ⋮ > Table. The computer's side panel: still
  pixel-identical to main apart from the colours entry (its "Colours" words are shown on a phone only).

#### UI package E follow-up (after the final review of 4abcd6c; branch claude/sleepy-dirac-dknzrp-uiE2)
- Phones: the Filters sheet's ×, Clear, Apply, its search boxes and "Costed only" 44 px (search boxes 16 px, no zoom); an
  applied filter's ✕ and "Save this search" 44 px; Sort and filter says "(n picked, not applied)" for picks kept in the
  Filters sheet; the table's frozen code 132 px wide, so codes read whole; its sort marks 12 px; a fabric's tabs are a
  tablist with `aria-selected`.
- The whole app unanswered (/api/me failing): the shared error design ("The database is slow or unreachable", Try again),
  still asking again every few seconds and at once when the connection comes back; before /api/me answers, the page's grey
  outline (`waitShape` in web/access.js). A fabric's link opened first: its outline while the costings come. The boot
  screen's "Loading RightPrice…" is for a screen reader only; Rate tables' chip switch shows an outline too.
- A page that failed offline (RP.show) draws itself again on `online`; so do Right cost's costings.
- Left: the iPhone SE (320 px) puts Gap % on a fourth line of a compact row (shortening the labels further would not read
  cleanly).
- Checks: `package_e` 3c (the sizes, the unapplied count, the table's codes and marks, the tabs, the whole-app failure and its
  recovery, outlines on first load and at boot, an offline error clearing itself); package A's frozen-code check asks for
  whole codes (at most 140 px).

#### Package E, two phone fixes from the combined review of 1 Dec 2026 (branch claude/sleepy-dirac-dknzrp-uiE3)
- A compact Right cost row the tool is unsure of says why on a line of its own ("Tool unsure: placeholder rates", as the
  computer's list says it; a phone shows no tooltips); firm rows keep three lines. The verdict wraps rather than being cut
  ("Ask break-up, above range").
- The side panel's sheets on a phone keep each heading with its links (`phoneGroups`); on a phone on its side, where the
  columns would run off the screen sideways (the Account sheet at 664 x 390), the sheet is one column that scrolls up and down
  (`.onecol`). Prices keeps its columns where they fit (844 x 390, 750 x 342).
- Checks: `package_e` 3d (the reason and a whole verdict on an iPhone SE and 13; the Account sheet at 664 x 390 and 844 x 390:
  nothing sideways, headings with their links, Log out reached).

### UI package B: numbers that could mislead a buyer (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-uiB)

From two cold UI reviews of the running app with GP's real data. No costing number or rate changed.
- **Trust flag on every Right cost row** (`rules/rightcost.py` `trust`): "Firm", or "Tool unsure: <why>" from the brief's
  own reasons (placeholder rates, a type it fits poorly or has too few purchases of, an order size outside the cost's band),
  a placeholder that could change the advice (`brief()["ask_first"]`), a quote far below should-cost, or a Fab group whose
  cheapest purchase in the last 12 months (on 3 or more orders) is at least `GROUP_FAR` = 1.5 times the should-cost
  (F326LRWB6961: should-cost Rs 135, its group's 12 purchases Rs 278 to 287). 1.5 was the build session's choice; GP
  asked to keep it as a setting (see the second round below). A "Tool sure?" column and the cards show it; the
  default sort is "Push on firm verdicts first"; the rupee sort puts unsure rows after firm ones ("firm and unsure
  together" is offered); a saved search "Firm verdicts only"; the Excel has the column. Supplier pages count money above
  the range and above should-cost on Push rows only where firm, the unsure Push rows apart (`push_unsure`,
  `above_range_unsure`); the suppliers' list ranks by the firm figure; the Dashboard's quote alerts keep a placeholder
  that could change the advice apart (`above_unsure_money`).
- **Cheapest regular mill** (`rules/fab_groups.py` `benchmark`): on the group page and the price popup, beside GP's usual
  range (unchanged): the cheapest mill with purchases on 3 or more orders in the period, each mill's median against it,
  and what the other mills' metres would have cost less at its median, said to be an upper bound (capacity, colour,
  timing, order size ignored). Fab-1993: Arama Tessile Rs 174; Krishna Alkali +38.5% against it (0.0% against the
  group); Rs 32,30,350 in all.
- **Forecast and Budget with no training**: "No forecast yet — no model has been trained", Train now for an admin, no
  figure ahead and no interval; Budget gives no predicted cost. After a training a yarn no model beat "price stays as
  today" for says "No better than today's price: shown flat" in the main text. Budget says when the previous month equals
  today only because no dated yarn rate (or series) reaches it.
- **Status and remarks on the server** (`db/009_item_status.sql`, `store.py` `read_items`/`change_items`/`read_item_log`,
  `rules/items.py`, `/api/item-status`): files (`item_status.json`, copied in at a move, exported back), SQLite and
  PostgreSQL; who and when kept, every change logged (the Log tab). Changing them needs "Record and remove negotiation
  steps" (Viewers no longer can). A browser's own earlier values are moved in once on opening Right cost, never over a
  value the server holds (those are listed and the browser keeps its copy as `rc-edits-moved`).
- Checks: `check_server.py` `package_b_checks` and an upgraded-database migration check in `store_checks`;
  `check_browser.py` "Package B" checks. **Not yet run: a cold review of these screens (rule 7), and the PostgreSQL
  checks (GitHub's job runs them).**

### UI package B, second round (30 Nov 2026, same branch, after main's UI package A was merged in)

- **Merged main (package A, pull request 39)** into the branch (a merge, no rebase). Conflicts kept both: "Tool sure?" sits in
  A's money-first default columns right after the verdict; the badge is on A's cards and beside the title of a fabric's
  page; the default sort "Push on firm verdicts first" is in A's sort control (with "Gap Rs (total, firm first)", "...firm and
  unsure together" and "Gap % (any verdict)"); the supplier page's rupees are summed unrounded (A) and split firm/unsure
  (B); the price popup keeps A's "Fab group price range" and B's cheapest-regular-mill tile. A's range names are in B's text.
- **GP's decisions of 30 Nov:** (a) the thresholds are settings ("keep all as in setting"): `rules/app_settings.py`,
  `store.py` `read_settings`/`change_settings`/`read_setting_log` (files: `app_settings.json`, copied in and exported like
  the rest; databases: `db/010_app_settings.sql`), `/api/app-settings` (read with Prices, changed with "Edit rates": an
  admin or a rates editor), shown and edited on Prices > Calculation settings with who and when and a log. Defaults as built:
  1.5 times on 3 orders; (b) the new rule "Over 30%, under 3 buys": more than `trust_gap_pct` (30) % above should-cost and
  its Fab group with fewer than `trust_gap_purchases` (3) purchases in the last 12 months -> "Tool unsure: few purchases
  behind a large gap" (the reasons name the figures and the settings). The rows of no Fab group are not judged by it. (c)
  Viewers still cannot change status and remarks.
- **On GP's data:** the rule marks 43 purchase-order rows (21 of them Push rows with no other reason), the review's
  Rajapalayam 2/80s and 2/100s rows among them. Rajapalayam: firm Rs 22,51,533 on 26 Push before, **Rs 6,14,283 on 20 Push**
  now, with Rs 35,45,535 on 16 unsure Push apart. Arvind: firm Rs 34,55,135 on 55 before, **Rs 28,70,671 on 51** now, Rs
  23,40,249 on 18 unsure apart; the same on the Suppliers tab, the supplier page and the Dashboard.
- **The cold review of 25aefd6, fixed:** the Dashboard's "Which suppliers are above should-cost?" gives the five mills'
  firm rupees above the range on purchases with the unsure apart (from `/api/suppliers`' new `bought_*` fields, now read
  with the Dashboard's permission), and the median sentence no longer contradicts it; the Suppliers tab shows "Push, firm",
  "Rs paid above range (Push, firm)" and "Push, tool unsure: fabrics, Rs above range (apart)", all sortable, equal to the
  supplier page; the Log tab shows each change once (the browser's own copy of a change is marked as one the server holds),
  "unknown user" where no one is named, times as "30 Nov 2026 at 06:13"; Fab group pages warn when the cheapest regular
  mill is 15% or more below the tool's should-cost (Fab-1993: Arama Tessile Rs 174, -25.3% against Rs 233.05; the popup
  too), the Outliers (ZLOI) cell is a count with "show", and the long ZLOI and other-lines lists are folded (Fab-1993's
  "By mill" from 10,566 px to 489 px); the Fab group search finds Fab-1993's rows (A's); Budget's "With the mill cost sheets"
  says the real reason, a change of either month works the figures out again; the forecast's caveat no longer says "none
  passes today"; the popup's grey dots name the codes actually bought.
- Checks added: `check_server.py` package B (the settings and their defaults, refusals, a change with who/when and the flag
  following it, the new rule on made-up rows and on the data, the suppliers' list bought figures equal to the supplier page,
  db/010 on an upgraded database); `check_browser.py` (the Log tab without duplicates and with the date form, the Suppliers
  tab's firm/unsure columns against the supplier page, the settings card); the assistant's tool `set_trust_settings` (mirrors POST /api/app-settings). **Not yet run: a cold review of this round
  (rule 7); PostgreSQL checks (GitHub's job).**

### UI package B, third round: the second cold review of 5a4fdf6 (30 Nov 2026)

- **HIGH, a new trust reason** (`rules/rightcost.py` `printed_unpriced`): a row whose pattern or description says print but
  whose costing has no printing (not the Printed route, no print method) is "Tool unsure: printed cloth costed without
  printing". The costing is left as it is (costing print-pattern rows on the Printed route would be a costing change: GP's
  word first). On GP's data 149 purchase-order rows carry the reason (134 Piece Dyed, 15 Yarn Dyed); 19 became unsure by it
  alone, 12 of them Arvind's Push rows (F327ASS810945, +48.3%, among them), so their questions leave the supplier page.
  **Arvind: firm Rs 23,62,754 on 39 Push, unsure apart Rs 28,48,166 on 30. Rajapalayam unchanged: firm Rs 6,14,283 on 20,
  unsure Rs 35,45,535 on 16.**
- Benchmark copy leads with "Up to Rs … (an upper bound)", the warnings above it; a group whose median paid is 15% or more
  below should-cost is warned whatever its number of mills (Fab-0456, one mill, −30.8%), on the group page and the popup.
- Phone cards: an unsure row's gap is "Gap Rs (total)", not "Overpaid" in red; the badge wraps.
- Who: off Azure there is no sign-in (`/api/me` says signed_in false), so the Log and the Item tab say "(not signed in)";
  on Azure the record uses `access.identity`, the same header as every other record and the permission check.
- Dashboard: every mill with firm or unsure rupees above the range is listed (not five); the median sentence says its
  "fits poorly" list is about the median, and that the mill's firm Push rows are still counted above (Geervani). While the
  verdicts are worked out after a start it says so, with the seconds waited.
- Supplier page: the second "unsure" is now "Ask break-up, above range". Group page: says Right cost lists only the pilot's
  1,696 purchase-order fabrics (why F326ASS810218 of Fab-1993 is not there); "Codes moved since" folded; the table by mill
  fits at 1280 px ("ZLOI lines"). Fab groups list: "Purchases (all dates)". Exchange rates' "Rates in force" fits at 1280.
  The duplicated "Default" saved search is gone (a merge slip, which had also dropped "Above the range against
  should-cost": restored). Plainer words for the group range's middle half and the order size slab.
- **GitHub's checks on 5a4fdf6 failed in the PostgreSQL move proof**: the SQLite and PostgreSQL moves ran side by side on
  one data folder; the app leaves a note of the move and by design refuses a second, empty database for a moved folder, so
  the two raced for the note and PostgreSQL lost (then everything after it, written out of an empty database, differed).
  Each database now takes its own copy of the folder (`check_server.py` 2b). The move proof now also sets two app settings
  and checks they come in with who and their log, and the write-out gives the same answers. Run here with PostgreSQL
  (port 54329, RIGHTPRICE_CHECK_REQUIRE_POSTGRES=1): ALL OK on files, SQLite and PostgreSQL.
- **Left:** the Prices section's row of page tabs is 41 px wider than 1280 px (it scrolls); it is the shell's navigation, left
  to its owner. Rule 7: this round not yet cold-reviewed.
- **On main (package C) merged in: a tap beside the phone's sheet decided by the finger's position** (GP approved on 30 Nov
  2026, as his Mailhub app does it). Chromium retargets a touch on the dimmed strip just outside the sheet onto the sheet,
  so `web/rightcost.js`'s phone `pointerdown` took it as inside and the sheet stayed open (B's card order exposed it on the
  iPhone SE). It now counts a touch as on the sheet, or on the side panel, only if `clientX`/`clientY` lies inside its box;
  phones only, the computer's side panel unchanged, the click still swallowed. `check_browser.py` taps the strip 4 px left
  of and below the sheet (Prices and the account's menu, iPhone SE and iPhone 13 on its side), for real and as a touch
  aimed at the sheet's own link: the sheet folds and nothing opens.

### UI package B, fourth round: the third cold review of 9c19945 (30 Nov 2026)

"Merge after one fix". All seen on GP's data at :8020; no costing number or rate changed, no server code changed.
- **A fabric's page on the iPhone SE** ran to x 379 on a 320 px screen (title, the "Tool unsure" badge, the Negotiation and
  Log tabs cut off): the header's text column shrinks (`min-width: 0`), the title wraps anywhere, the badge wraps, the four
  tabs wrap to a second row on a phone (44 px each).
- **Jaydee's unsure rupees**: Suppliers tab Rs 2,48,779, supplier page and Dashboard Rs 2,48,783. The tab rounded each row
  to the paisa with `Math.round` (174.35 x 1.1 = 191.785 went up), the server with Python's `round` (191.78). The tab's
  `paisa()` now rounds as Python does (the number's exact decimal value, a tie to even), summed unrounded and rounded once:
  Rs 2,48,783 everywhere.
- **Phone card of an unsure row**: gap % and rupees grey (`.mv.soft`), the band's stripe muted (`.bar.soft`).
- **Suppliers tab with "Tool sure?: Firm" on** (the saved search "Firm verdicts only"): the unsure column says "filtered out"
  and a line above says why, not 0.
- **Phone: Back with the side panel open** left the page. Opening the panel on a phone is now a history step (as the sheets
  are): Back folds it and stays; a sheet opened over it shares its step (one Back closes both); a page picked from the open
  panel takes its step, so Back returns to the page before it. Phones only; the computer's panel unchanged.
- **Phone supplier page**: the unsure rupees beside the tile's big figure are said short as the big figure is (Rs 2.5 lakh,
  the full figure a tap away).
- **Price chart (Fab-1993)**: "x45" sat on "Median paid 241.00". The lines' labels are now measured as drawn (not guessed
  from their letters), and a count tries eight places round its pile, else the one that covers least.
- Left as it is: the Log's "(not signed in)" locally (no sign-in here). Checks: `check_browser.py` "Package B, third
  review" and the phone Back check.
- **Found by the new strip check on a phone on its side** (now branch claude/sleepy-dirac-dknzrp-uiB2, after pull request 41
  merged package B): a tap on the dimmed strip just left of the Prices sheet folded it, but Chromium's touch adjustment
  moved the tap's click onto the side panel's Prices item 2 px away, which the swallowing let through, so the sheet opened
  again. The click of a tap beside is now swallowed wherever it lands; a new tap on the panel clears it (phones only).

### NEXT: the rebuild in six stages (agreed with GP on 27 Nov; stage 1 built, pull request 24)

GP asked what should have been done differently, then asked for it to be done. The agreed plan is a new foundation
under the existing app, stage by stage, each one live before the next; **not** a new app from zero (the engine and
rules carry about 135 reviewed fixes). GP said "go ahead", including for several agents working at once.

| Stage | What | GP's part |
|---|---|---|
| 1 | Database (PostgreSQL) and the back end split into three layers (costing engine, business rules, web requests). Costings stored with their rate version. Files copied in, never altered; figures equal to the paisa before and after; a setting to go back | Create the Azure database, add the app setting `DATABASE_URL` |
| 2 | Purchase history with dates; **Fab groups** (same construction, any colour: column "Fab group name", codes Fab-0001 onward, permanent); a popup with price over time per fabric code; a Fab group page with summary and analysis; an admin upload for purchase files (background job) | Send the 10,000 invoices and the PLM specifications for their codes; look over the first group names |
| 3 | Users, roles and page-wise permissions with an admin page (default: no access until added; enforced on the server) | The 10 names and roles; invite them to Microsoft sign-in |
| 4 | One front end: the earlier screens moved into the shell page by page, the framed screens and Streamlit retired, browser tests in the checks. Stays plain JavaScript with no build step (GP edits it himself; his side panel stays) | Confirm each moved page by eye |
| 5 | Dated rates (an order costed on the rates of its month); the calibration test re-run split by Fab group and by time | Yarn prices July to November, mill cost sheets, as they come |
| 6 | A learned benchmark of "what we usually pay", switched on per fabric type only where it beats the Fab-group-median baseline; never changes a rate or a verdict | Read the first disagreement report |

Decisions and ground rules GP agreed:
- **Where:** GitHub (code, checks, deploy); the Azure web app (Python and the one front end, behind Microsoft sign-in); Azure
  Database for PostgreSQL (all shared data). Hostinger is not used (GP had asked about a PHP login there; advised against).
- **Fab groups span mills** (the mill is a breakdown inside a group); matching is exact after tidying, with an admin merge.
- **Data does not hold up the build.** GP will enter data through the app (price tab, upload screens). Build on the real
  data in hand (the yarn file has dated prices to June 2026; the purchase file has a date on every line, 1 Aug to 23 Nov).
  Made-up sample data stays on the test server or is marked Placeholder; no accuracy claims from samples.
- **Secrets stay in Azure app settings** (`ANTHROPIC_API_KEY`, `RIGHTPRICE_MCP_TOKEN`, and now `DATABASE_URL`), never in the app.
- **Parallel agents:** stage 1 by one builder (reviewers alongside); stages 2 to 5 in parallel tracks on their own branches,
  merged one at a time with all checks re-run; stage 6 last. Estimate given to GP: one to two weeks this way.
- Decisions to bring to GP as select-an-option questions when their stage starts: the threshold for "priced well above
  its group" (stage 2); the roles and what each may do (stage 3); today's rates or order-date rates by default (stage 5).

Stage 1, where it stands (27 Nov, second session): **built, reviewed, pull request 24**. See "Stage 1 as built" below.
- **The Azure database exists: GP said on 27 Nov that the deployment of `rightprice-db` completed.** Azure Database for
  PostgreSQL flexible server, `rightprice-db.postgres.database.azure.com`, port 5432, SSL required, administrator login
  `rpadmin`, resource group `rightprice-rg`, India South Central, PostgreSQL 16, Dev/Test Burstable B1ms, 32 GiB, no high
  availability, backups 7 days, public access with "allow Azure services" on. The app uses the default database,
  `postgres`. GP holds the password; it must never be asked for in chat. A build session cannot reach this database.
- **`DATABASE_URL` is not set on the web app** (GP, 27 Nov: "I have not added DATABASE_URL to the web app and will not
  until you ask"). The steps GP follows are in docs/AZURE_DEPLOY.md, "The database". Its value:
  `postgresql://rpadmin:PASSWORD@rightprice-db.postgres.database.azure.com:5432/postgres?sslmode=require` (the password
  typed exactly as it is, never percent-encoded: the app finds where it ends; the rest is read by libpq).
- **Cost, as GP was told:** the form showed USD 22.08 a month (compute 17.89, storage 4.19) with "Free up to 750 hours"
  and "Free up to 32 GB"; GP's Free services page lists Azure Database for PostgreSQL among the services free for 12
  months. The subscription is Azure for Students (a fixed credit, which the web app plan also draws on). GP finds USD 17
  to 22 a month too much: if Cost analysis shows a charge for `rightprice-db`, or when the free period ends, the agreed
  fallback is a SQLite file (`DATABASE_URL=sqlite:////home/rightprice-data/rightprice.db`). The data layer runs on both
  and the checks prove both, but SQLite on App Service's `/home` (a network share, two processes) has not been tried:
  look at it before it is used.
- A test PostgreSQL runs in the build container: `initdb` and `pg_ctl` are in `/usr/lib/postgresql/16/bin`; the data
  folder must be one the `postgres` user can reach (`/var/lib/postgresql/...`), run with `su postgres -c`. This session
  used port 54329 with trust login: `RIGHTPRICE_TEST_DATABASE_URL=postgresql://postgres@127.0.0.1:54329/postgres`.

### Stage 1 as built (27 Nov, pull request 24)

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

### Stage 5 as built (27 Nov, branch claude/sleepy-dirac-dknzrp-stage5, pull request 27)

GP's decision: purchase orders on the rates of their order month; quotes and Cost a fabric on today's rates; each costing
says which. **Built so; no rate in the rate master changed, no calibration proposal applied.** A cold review found seven
faults; all were fixed the same day (below, "After the cold review").
- **Dated yarn rates** (`db/005_dated_rates.sql`, `data_dated.py`, `rules/dated.py`): one rate per yarn per month, in the
  database only (on the files every dated endpoint answers 503 saying it needs a database, and every costing falls back).
  Three ways in, each kept with its source: typed on Prices > Yarn prices (saying what it rests on: a circular, a price
  list, a quote, an invoice, another document, or no source, which keeps it a Placeholder); "Add as dated yarn rates" on
  Bring in prices; "Load" of the market history in hand. A replaced or removed rate is kept, marked. The rule for the
  rate of a month is on the Yarn prices page and in `rules/dated.py` (RULE).
- **The market history** (`inputs/Yarn_Inteliigence_Master.xlsx`, Yarn_Master, 5,275 prices, every date read; the Year
  column is wrong on 227 rows and the date text is used): only Raymond 100% linen 40 and 60 lea, standard (June 2026)
  surely match a yarn of the master (fibre, blend, count, kind and spinner checked, rupees a kilo, Rs 50 to 5,000). Left
  out with the reason shown: raw cotton 3,312, polyester filament 806, semi-combed cotton 613 (the master does not say
  semi-combed: question S5-1), viscose and modal 463, cotton/viscose 78, linen 44 lea 1. **Nothing is loaded until
  someone presses Load** (the live database has none yet).
- **Costing on a date**: `masters.cost(sel, m, on=<date>)`; without `on` nothing changes (check_engine.py proves it,
  with the seven V1 qualities). With it each yarn is on its month's dated rate, else today's, and `rates_of` says so per
  yarn. Right cost's 1,696 purchase-order verdicts, the supplier page's purchase questions and the MCP brief use the
  order month (the month holding most of a code's metres, from the purchase file; the earlier on a tie, which 60 codes
  have, said on the row); `/api/cost` takes `_rates_on` only from a purchase order's Negotiation tab. Cost a fabric shows
  "Today's rates: the rate master in use". The negotiation pack holds fabric-list rows only (quotes), on today's rates.
- **What shows a different figure: nothing today.** There is no dated rate for Aug to Nov 2026, so all 1,696
  purchase-order costings (Aug 200, Sep 1,047, Oct 336, Nov 113 by order month) fall back to today's rates, equal to the
  paisa, line by line (check_server.py proves all 1,696 on files). What is new on screen: each purchase order says its
  order month and that today's rate was used ("Rates of" column in Right cost and its spreadsheet, the detail page); the
  supplier page says which rates its purchases are on. Once a dated rate with a source is entered, the purchase orders of
  that month on that yarn follow it (should-cost, gap, verdict, placeholder column), and say so.
- **After the cold review** (27 Nov): (1) a dated rate entered with no source stays a Placeholder: on Cotton Slub 20S at
  today's figure it had flipped 117 verdicts; now none moves (checked on all 1,696 rows). (2) Bring in prices reads the
  document's own date (its name or its text) and says where from; with no date read, "Add as dated yarn rates" makes the
  person choose the month, and asks once whether the prices include GST. (3) The brief says when its usual range is on
  today's rates and its should-cost on a dated month; the dashboard says panels 1, 2 and 4 are on today's rates and how
  many orders Right cost costs on a dated rate. (4) The split test was re-run (below). (5) A market rate a person
  removed is not brought back by Load, and a Load that changes nothing writes nothing (no verdicts worked out again).
  (6) The market match checks blend, material, kind and spinner, the unit and the Rs 50 to 5,000 range. (7) A typed
  range is its midpoint (a different rate typed with it is refused); ties are said; Right cost's help, list and spreadsheet name the rates.
- **The calibration test re-run** (`calibrate_splits.py`, `pilot/Held_Back_Splits.xlsx`, `docs/HELD_BACK_SPLITS.md`):
  by construction (a stand-in for stage 2's Fab groups, `construction.py`) and by time with each order line on the side of
  its own date. **No measurable gain from the draft on any fair split**: on unseen constructions 29 fabrics come within
  10% and 23 drop out (+1.1 points, 95% interval −4.7 to +8.4); by time +1.3 (−2.1 to +4.9). Within 5% falls on the
  construction split; piece-dyed satin gets clearly worse; the printing and order-size proposals change with the split.
  Today's rates fit later months worse (median gap −4.8% in Aug to +3.9% in Nov).
- Left as they are: the tracker card on a purchase order still says "today's should-cost" (true until a dated rate
  exists for its month); `python store.py export` does not write dated rates (the files have no place for them); the
  usual ranges stay on today's rates (said on the brief and the dashboard, not worked out again on dated rates); dashboard
  panel 3 is still cotton only; Right cost's purchase-order rows not on a dated rate show the pilot's stored figures, which
  predate any later rate edit (as before stage 5); a side-panel entry was not added (question S5-6).

### UI package D: plain words, one style, Create cost's checks (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-uiD)

From the cold reviews of 30 Nov (desktop and phone) on GP's data. **No costing number, rate, route or range changed; the
rate master's data is not edited.** Package B (pull request 41, not merged when this was built) touches some of the same
pages: merge main again after it lands.
- **Side panel, its menu entries only (GP, 30 Nov):** a rail item "Purchases" (box icon; a flyout like Prices: Purchase
  files, Purchase lines, Fab library, Fab groups; hidden for a role with none of them; the account menu keeps them too);
  under Prices "Exchange rates" (Market prices) and "Yarn forecast" and "Budget" (a group "Forecast and budget"); the
  eight setup lists kept in a browser (Rating scale types, Rating scales, Cost sheet types, Material cost configuration,
  Seasonal exchange rates, Payment terms, Delivery terms, Sample type) hidden from the Prices menu, their pages and code
  kept, with "Show unused setup lists" at its foot for an admin (`page:users`; everyone while permissions are off). The
  rail lights Purchases on Purchase files, Purchase lines, the Fab library, Fab groups and a Fab group (was Right cost or
  nothing), Prices on Yarn forecast, Budget and Exchange rates; Users and roles lights none (on a phone the avatar, as C).
  The look is untouched: one rule added (`.rail .item[hidden]`); on a phone on its side (under 500 px high) the folded
  rail's head and gaps are a few px tighter (`web/phone.css`) so the fourth item and the avatar stay on screen. Desktop screenshots at 1440 x 900, folded, open, the
  Prices flyout (folded and open panel) and the account menu, light and dark, before and after: the only pixels that
  differ are the new Purchases item and the Prices flyout's entries.
- **Wording:** process words gone from the screens (GP's decisions and dates, "pilot slab", "(not used: the quantity band
  is)", "plm_extract.py", "Stage 2"); Users and roles says in plain words that it is switched off, with the app setting
  and docs/AZURE_DEPLOY.md behind "Details for an admin" (and with permissions off it no longer asks the server, so no 403
  in the console). Method prose folds under "How this is worked out" (`RP.kit.how`, `RPPhone.how`; `pageHead(title,
  lead, ...method)`): the Dashboard (one line, then each panel its own one-line lead and fold), Fab groups, Purchase lines,
  Purchase files (its long rules paragraph a fold of its own), Yarn forecast, Budget, Pilot results (the "as run" note
  rewritten in plain words). On a phone the lead and the fold sit behind C's "About this page". The rate Basis "V1
  workbook" is shown as "First costing workbook" (the value itself unchanged).
- **"Usual range" gone outside Right cost:** "range against should-cost" (the verdict's band) in the assistant's tool
  descriptions and answers (`mcp_server.py`; the JSON keys `usual_range_per_m` and `top_of_usual_range_per_m` are kept),
  the e-mail drafts' reasons, the quote alerts, Create cost's brief, Bulk upload, the pack, the Dashboard, Right cost's
  download header. Nothing worked out differently.
- **Create cost:** a message under each typed figure out of range (README, "Create cost: what may be typed"), the box
  marked, the list of what to put right where the cost would be; the cost waits. One quantity control said plainly
  ("Order quantity is charged once. This costing uses the order size …" / "… the quantity band …"; the band's first
  choice reads "Not chosen (use the order size)"); the costing is unchanged (the order size slab still adds its overhead
  when no band is chosen, so it is not labelled "for comparison only"). A printed fabric's pattern starts as Print (all
  pattern uplifts are 0 today, so no figure moves). Yarns listed by count (also the Dashboard's what-if). Zero groups and
  lines that do not apply (Yarn dyeing on a piece-dyed cloth) are hidden unless "Lines at zero" is ticked. "Paid for
  similar cloth" (read only): `GET /api/groups/similar` (`rules/fab_groups.similar`, permission page:cost)
  matches the construction to Fab groups (content, route, weave, counts, EPI, PPI, width within an inch, any finish).
- **Purchase lines** opens on the lines that count (`counts=counts`: domestic bulk per metre, priced), a line above the
  list says so, "All lines" is `#purchase-lines/all`. The price popup closing with the address (C) was verified.
- **One style:** `<html lang="en-IN">`; the pages' tables (`cellText`) write Rs a metre with 2 decimals, % with 1, metres
  with none, Indian grouping, "−", and ISO dates as "23 Nov 2026" (the yarn master's dates, the cotton table); the Log tab
  "23 Nov 2026, 14:05"; a purchase file's dates; `common.inr` on the server.
- **Polish:** "Image" column is "Route tag"; New cost stays at the right of the tabs on every page; crumbs: Dashboard
  "⌂ › Dashboard", purchase pages "⌂ › Purchases › …"; Dashboard panel 1's headers stay in view; the chart's line labels
  16 px apart; the cotton trend flags a price older than 60 days; an empty negotiation pack and an empty Budget say so
  without a 400 (`empty_ok` on `/api/pack`, asked by the pack's page only).
- **Contrast:** panel 2's labels black or white by colour (all ≥ 4.5:1), route tags darker (white text ≥ 5.2:1), Right
  cost's title caret `--muted`.
- **For GP (superseded by his decisions below):** the near-duplicate weaves were first shown once automatically; GP chose
  merge suggestions he decides instead (G1), the knit hidden (G2) and editable limits (G3).
- **Checks:** `check_browser.py` section 5 (`package_d`): the menu entries and the lit item on every page, the crumbs,
  Create cost's messages and the cost again after them, the quantity wording and the weave list, Print's pattern,
  Purchase lines' default and All lines, figures and dates on eight pages, the Dashboard's folds, contrast and sticky
  headers, Budget with nothing chosen, the phone's About fold. `check_server.py` `package_d_checks`: the weaves shown
  once cost the same on every route, similar cloth, the empty pack, `inr`, "usual range" and process words gone.
  Package C's phone checks now expect Purchases lit on the purchase history's pages. The offline line says only
  "You're offline" on a new page until that page shows a kept answer (`web/offline.js`, found by C's offline check).
- **After the cold review of f733785 ("not yet: wording left on four screens"), with GP's three decisions of 30 Nov:**
  - **G1, weave merge suggestions** (`rules/choices.py`, `web/pages/costchecks.js`, `#cost-checks`, reached from Prices ›
    Calculation settings, admin and rates editor only: `do:edit_rates`; Prices lit, not a tab). Each suspected pair (GP's
    named ones and the ones the matching finds: spelling evened out, "twill" dropped beside herringbone or broken) with
    what the two cost on every route (the example fabric, only the weave changed: all 17 pairs cost the same today, as
    the costing reads only the weave group) and Keep separate / Merge (choose the name that stays). A merge only changes
    Create cost's drop-down: the merged name is no longer offered and a fabric opened with it is costed as the kept name,
    said on the step. The automatic "shown once" grouping is gone: nothing is merged until decided. The rate master is
    never changed.
  - **G2:** "Rib Seamless Tubular" is not offered in Create cost (`rules/choices.NOT_WOVEN`); the rate master keeps it.
  - **G3, Create cost's limits** editable on the same page (EPI, PPI, finished width, reed space, yarn count in Ne, quote,
    quantity, extra charge, weaving override), the earlier values as defaults; Create cost reads them with the lists
    (`/api/meta` `cost_limits`, `weave_merged`, `weave_hidden`).
  - **Storage (since the merge with package B, 30 Nov):** every decision is one of the app's own settings in B's store
    (`app_setting` and its record `app_setting_change`, `db/010_app_settings.sql`; `app_settings.json` on the files):
    `weave_pair:<a>|<b>` holds {decision, keep}, `cost_limit:<field>` holds [lowest, highest]; who and when are kept by
    the store, and an undo sets it back to none (the pair not decided, the limit its default), the record keeping both.
    Package D's own table (`db/011_ui_choices.sql`, `ui_choice`, `ui_choices.json`) was dropped before it reached main:
    no duplicate table. The move to a database and the write-out are B's.
  - **Assistant:** `create_cost_checks`, `decide_weave_pair`, `set_create_cost_limit`, `undo_create_cost_check`
    (`mcp_server.py`), each mirroring its address, recorded as "AI assistant".
  - **Wording:** Yarn forecast's sources ("Off: not yet approved for use", no initials, "the market file in hand", dates
    "29 Nov 2026", plain words for MAPE and the baseline with the term in a tooltip, the rule reworded); Rate tables'
    Basis in words (display only: "Set from past purchases (23 Nov 2026)", "Checked against past purchases (…)", "First
    costing workbook"), also in Edit, where an ISO date is shown and typed as dd/mm/yyyy (the values saved are unchanged
    unless edited); Calculation settings and the Mill rate card's notes without "V1"; the app's switch row ("Blend yarn
    placeholders added") under "Details for an admin"; Purchase files: the bundled file offered only while the history is
    empty, "letters of intent (ZLOI)" then "letters of intent"; Pilot results in plain words, crumb "Dashboard › Pilot
    results"; "· rate not yet sourced" for a placeholder yarn; "rows marked not yet dyed (NYD)" on Bulk upload; the cotton
    source without the file name.
  - **Dates:** `RP.kit.dateBox`: dd/mm/yyyy typed whatever the browser's language, with a calendar button (Cotton prices
    › Add, the Negotiation tab). Month boxes (`type=month`) are left as the browser draws them.
  - **Purchase lines vs Purchase files:** the two counted different things: "counts" on Purchase lines took every line not
    removed (23,778: ZLOI's 8,100 and one price held to check in SAP included), Purchase files the lines that count in
    figures (15,677). Purchase lines' "counts" now leaves out ZLOI and held prices (`rules/purchase_lines.py`), each
    line's "Counts" says why not; both are labelled "Purchase lines that count".
  - **Smaller:** the Prices strip follows the side panel's order and wraps (no tab past the edge); inactive tabs at 4.5:1
    or more (`--muted`); Users and roles lights the account's entry on a computer too (the same outline as C's phone);
    "Paid for similar cloth" with nothing bought in the period is one sentence naming the groups; a yarn-dyed pattern
    becomes Print when the route turns Printed; the order size slab "1,000 to 3,000 m" is shown as "1,000 to 2,999 m" in
    Create cost and the Dashboard (an order of exactly 3,000 m is "3,000 m and above", as the purchase orders are put in a
    slab; the costing and the rate master's names are unchanged).
  - **Checks:** `check_server.py` `package_d_checks` (the pairs and their costs, a merge and a limit and their undo through
    the store, refusals), `build()`/`dump()` carry decisions through the move to a database and the write-out; the
    assistant's four tools beside their routes. `check_browser.py` section 5: the page, a merge and a limit reaching
    Create cost and undone, both names of an undecided pair offered, the knit hidden, the review's wording on Rate tables,
    Calculation settings, the Mill rate card, Purchase files, Pilot results and the forecast's tabs, the two counts
    alike, the account lit, the tab contrast and strip, the date box.
- **After the second cold review of bae3d61 ("merge after small text work"):** one display function for a rate's Basis
  (`RP.kit.plainBasis`) in every table, its hover title and Edit (Pilot results' "Current basis" too); one for the
  order size slabs (`RP.kit.sizeLabel`: "1,000 to 2,999 m") in Create cost, the Dashboard, Calculation settings, Pilot
  results and Right cost (column, filters, chips, a fabric's page); "letters of intent (ZLOI)" at the first mention on a
  page, then "letters of intent" (Pilot results, Yarn prices, Purchase files, Purchase lines, the Fab group pages; the
  SAP type cell keeps ZLOI); the PLM extract is "the fabric list that came with RightPrice"; Users and roles' admin
  details as steps, the setting's name in a code box, no file path; the weave record "(not signed in)" off Azure, and
  "Decided" open; the 8,100 on Purchase files is the letters of intent in force (Purchase lines' order-type filter
  counts all 12,288 stored, 4,188 of them deleted, blocked, imported or not per metre), said on the tile; the date and
  month formats of uploads in plain words first; the forecast's sources as named links; the Purchases flyout titled
  "Purchases" and the account menu's purchase history in its order. `check_browser.py` scans every page (its table
  tabs, folds and hover titles) for the jargon list.
- **Not yet seen by GP or a cold reviewer** (rule 7).

### UI package C: phones and offline (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-uiC)

From the cold phone review (iPhone SE, iPhone 13, Pixel 7, iPad Mini). No costing number changed. Right cost's own list
(package A) is not touched; the side panel's **phone behaviour only** was changed, as GP allowed on 30 Nov (its look,
entries and desktop behaviour are as they were: desktop screenshots of it before and after, folded, open, the Prices
menu and the account menu, light and dark, are pixel-identical).
- **Offline:** `web/sw.js` (the service worker, scope `/`), registered by `web/offline.js` as `/sw.js?v=<version>`;
  the version is written into `<html data-v>` by `server.py` `_web_version()` (the code version and the newest file time
  in `web/`), so a deploy is a new worker whose caches start afresh (old ones are deleted on activate). The page and
  the `?v=` scripts and styles (whose address changes with each file) are kept; the page itself is fetched network-first,
  so nobody sees old code while online. GET `/api/...` answers are network-first, kept with the time, and shown offline with
  "You're offline – showing data from <time>" and Retry. Never kept: anything but GET, `/mcp`, `/.auth`, `/classic`,
  downloads, requests with an Authorization header, redirects, refusals. The kept answers are one person's: deleted when
  another person signs in on that browser (from `/api/me`) and at Log out. A request that cannot reach the server says so
  in words; a change "needs a connection. Nothing was changed". The Dashboard shows offline without its fabric-list part
  (`/api/list` is a POST, never kept).
- **Slow network:** the scripts are `defer`red and the page shows a loading line and outline at once; Manrope is served by
  the app (`web/fonts/`, OFL 1.1, `web/fonts.css`, `font-display: swap`); Google Fonts is no longer used.
- **Manifest and icons:** theme `#1B4D3E`, background `#F6F4EE`; icons (192, 512, maskable 192 and 512, the iPhone's 180)
  drawn from the in-app mark (dark green, amber R); `apple-mobile-web-app-*` meta. `start_url` unchanged (`./#cost`).
- **Phones** (`web/phone.css`, `web/phone.js`; under 700 px wide, or under 500 px tall since the merge with package A): the side panel starts folded,
  folds after a page is picked and at a tap beside it, its menus are a sheet across the screen, 44 px to tap; the rail lights
  no item on Purchase lines, Purchase files, the Fab library and Users and roles (was Home). The Dashboard's and Prices
  pages' heading is one compact bar that scrolls away, the section's tabs a drop-down with whole names. Long explanations
  (every `pageHead`, Fab groups, Purchase lines) fold behind "About this page"; Purchase lines' filters behind "Filters (n)"
  (wording untouched: package D). Big figures in tiles say "Rs 52.1 lakh" / "Rs 28.6 cr" (full figure in the title and on a
  tap); "Rs" never parts from its figure anywhere; tiles one column under 360 px. The price popup: heading and × pinned,
  a point's value on a tap, piles of points marked "×n", tables scrolling in their own box, closed when the address changes
  (Back too). Create cost: the four tabs one row; "See the cost ↓" once there is a cost; on touch no field takes the focus
  by itself. Touch: 44 px areas for the small buttons, code links, mill links, chips, steps, popup ×; a fabric's page
  icon buttons carry their words; a tick-box's whole cell ticks it. Text at least 12 px on phones.
- **Checks:** `check_browser.py` section 4 (manifest, phone side panel, popup heading, no sideways scroll on SE and a phone
  on its side, offline after one visit).
- **Merged with package A (main at 17bb8f9, 30 Nov):** one meaning of "a phone" for the shell and Right cost, package A's
  `PHONE_Q` (under 700 px wide or under 500 px high): the side panel's phone behaviour (`onPhone` in `web/rightcost.js`),
  `web/phone.css` and `web/phone.js` all use it, so a landscape phone and a 600 to 700 px screen get Right cost's cards
  and the phone side panel together (before, the panel's folding in JavaScript was under 600 px wide only). A fabric's
  page icons carry their words once, package A's `.lbl2` (package C's `::after` label is gone; C keeps only the frame
  round them); the price-over-time button on a card is A's 44 px (C's larger tap area for it is gone). `ib` is A's (its
  name comes from `tipOn`). The worker's version changes with the merge (new code version and file times). The desktop
  side panel: folded, open, the Prices menu and the account menu, light and dark, at 1440 x 900, pixel-identical to main.
- **After the cold review of 4442ecf ("not yet"), fixed the same day** (each in `check_browser.py` section 4):
  - A tap beside the open side panel or its sheet folds it and only that: the click it makes is swallowed, so no fabric
    opens beneath; the sheets have a scrim like the open panel.
  - The Prices and Settings sheets have a 44 px × and are a step in the history: Back closes the sheet and stays on the
    page; a page picked in a sheet takes that step, so Back from it returns to the page before.
  - The price popup is a step in the history: Back closes only the popup (Android's home-screen app no longer closes);
    × and a tap beside it give the step back; a link out of it takes its place. No "Close" tip on a touch screen.
  - Offline: Edit, Add, Save, Delete, Upload, Apply, Import ... anywhere say at once "this change needs a connection.
    Nothing was changed" and open nothing (`web/offline.js`); the page leaves 112 px under it for the offline line; a
    first visit that loses its connection before the worker keeps anything says "You're offline", not that the database
    is slow (`web/access.js`).
  - Tables wider than a phone (the Dashboard's, the popup's purchases, every `.table-wrap`): "Swipe sideways for the
    figures →" above, the right edge fades while there is more, long names end in "…" with the whole name in their title.
  - Create cost on a phone held upright: the four tabs two by two, none behind the ×; the form's card keeps its right
    padding (`web/pages/cost.css`, any narrow width).
  - 44 px to tap (hit areas, the look unchanged): the folded panel's items, buttons (setup lists' Save, Add, Delete and
    pager, Fab groups' and the Fab library's Search), search boxes, New cost, a chart's points.
  - Text: the Dashboard's bar percentages and the setup lists' note 12 px or more on phones.
  - "About this page" on the Fab library and Purchase files; Pilot results' note on how it was run is inside the fold.
  - On a phone the account's pages (Fab library, Purchase lines, Purchase files, Users and roles) and its open menu light
    "Settings and account"; on a computer the highlighting is as it was (lighting it there would change the desktop panel).
  - The popup chart's "×n" counts sit inside the chart and clear of the lines' labels.
- **After the second cold review of 6a8c1a2 ("merge after one more small fix"), fixed the same day** (section 4 checks each):
  Right cost's selection bar sits above the offline line (`--offbar-h`, set by `web/offline.js`); the purchase-history
  grids (Fab groups, the Fab library, Purchase lines, Purchase files) get the swipe line and fade; what a first visit read
  before the worker took charge is asked for again once it has, so the Dashboard opened first is kept too; a page with
  nothing kept says only "You're offline" (no time); no rail tooltip on a phone; 44 px on the crumb's home icon, Right
  cost's title, pickers, filter boxes and sliders; the chart's "×n" 12 px; on a phone Fab groups lights "Settings and
  account"; on a phone on its side the Prices sheet's links are in columns (all 16 in view) and the dimmed edge closes it.
  A desktop flyout opened by a click stays open when the pointer leaves or the page is clicked: main (17bb8f9) does the
  same (the owner's design), so it is unchanged.
- Not done: wording (package D); the From/To sliders' thumbs are the browser's own
  (their tracks are now one width).

### Stage 6 as built (29 Nov, branch claude/sleepy-dirac-dknzrp-stage6)

GP's decision (29 Nov 2026): stage 6 is **yarn price prediction with real machine learning, a year ahead, for budgeting**,
and fabric costs worked out from the predicted yarn prices and the mill cost inputs. **Built so; the rate master is never
changed**; the forecast shows only on Prices > Yarn forecast and Prices > Budget (and the assistant's stage 6 tools); since
GP's answer S6-2 today's should-cost follows a fibre's scope where it holds a price in rupees a kilo (below).
- **Data** (`yarn_sources.py`, `rules/yarn_data.py`, `data_yarn.py`, `db/008_yarn_forecast.sql`; 006 and 007 are stage
  2b's): monthly from 2010 where it exists, each figure kept with its source and the reading it came from. Sources: World
  Bank Pink Sheet (Cotton A Index, Brent, Jan 2010 to Oct 2026), the WPI item indices (11 items, Apr 2012 to Oct 2026,
  the 2011-12 base linked into the 2022-23 base by each item's own average ratio over the 37 months both cover; the
  blended yarns and PSF from Apr 2023 only), the Textile Commissioner's note (19 series of cone and hosiery combed cotton
  yarn, Coimbatore 20s to 80s, Ahmedabad, Amritsar, Jan 2021 to Jun 2025) and lint workbook (5 varieties, Oct 2018 to Mar
  2025), CAI's spot rates (Shankar-6 = Gujarat ICS-105 29 mm, three days a month averaged, Oct 2021 to Nov 2026), the
  market file in hand (45 series; 29 with 24 months or more) and the rate master's Shankar-6 history (Jan 2022 to Jun
  2026). **CAI and the Textile Commissioner are off until GP turns them on** (Settings says why: CAI's terms allow
  personal, non-commercial use only; the Textile Commissioner asks for permission and a credit). Each source is read on
  the server (an admin action, `do:yarn_data`; or through the assistant) from the web or from the copy saved with the code
  (`inputs/public_sources/`, taken 29 Nov 2026), into a review table, and kept only when a person keeps it; keeping
  replaces that source's figure for each month it gives (the old one kept, marked replaced) and starts a training.
- **Hosts from this build machine:** thedocs.worldbank.org, txcindia.gov.in and caionline.in answered (through the
  session's proxy; the app's own fetch, which connects straight to the checked address, is refused here by the
  machine's network, so the checks read the saved copies). **eaindustry.nic.in sends its certificate without its
  issuer's** (Let's Encrypt YR1): curl worked once the issuer was added from the address the certificate names, so the
  app's fetch now completes such a chain the same way (`price_import._issuer_bundle`; checked on the saved certificate,
  not end to end from the app here). The app setting `RIGHTPRICE_CA_BUNDLE` can name a company proxy's bundle.
- **The prediction** (`forecast.py`, `forecast_job.py`, `rules/forecast.py`): naive ("price stays as today"), seasonal
  naive, ARIMA(2,1,0) on the log price (least squares) and gradient boosting (scikit-learn, one model across all series,
  on own changes over 1/3/6/12 months and the drivers a month late: Cotton A Index, Brent, Shankar-6, the fibre's WPI),
  backtested on rolling monthly origins from Jan 2014 (153 origins; each origin sees only what was known then), MAPE over
  the 12 months ahead, the gain's 95% interval by a moving-block bootstrap. **GP's rule** (2 points better, interval above
  zero, 12 origins at least) decides per series; otherwise "price stays as today", said with why. Each forecast has a 95%
  interval from the backtest's errors at that horizon. Training runs as a separate process (never holding pages), on
  demand, when data is kept, when a setting changes; each training is stored with when, why, data through which month,
  and its metrics. `requirements.txt` adds scikit-learn and xlrd (no GPU; about 70 s to 3 min a training).
- **Result on the data in hand: no model passes GP's rule for any series** (29 series with the default sources; 52 with
  CAI and the Textile Commissioner on). Every forecast is "price stays as today". The gradient boosting comes closest
  on raw cotton (MCX spot +0.5 points, 95% −1.1 to +1.9) and loses on most; the seasonal naive loses everywhere by 1 to
  9 points; the ARIMA is within a point of the baseline. Baseline MAPE a year ahead: WPI items 3 to 9%, polyester
  filament 7.5 to 10%, KPR cotton 9 to 10%, Shankar-6 about 5.5%, the Textile Commissioner's yarn 7 to 17%.
- **Where the forecast takes a yarn price** (Settings on the Yarn forecast page, per fibre; fibres can be added):
  1 RightPrice's combined dataset, 2 a price site's data, 3 our mills' prices. Defaults cotton 1, every other fibre 3.
  Each yarn rests on one series (its "reference": the closest by count and kind among the scope's series that are on,
  have 24 months or more, and run to within 6 months of the newest); its rate ahead is today's rate times that series'
  movement, so today's cost stays today's should-cost. Cotton counts rest on KPR semi-combed (to 50s) or the cotton yarn
  WPI; polyester, viscose, linen and poly cotton (scope 3) stay as today until our mills' prices hold 24 months. A price
  site's key is never kept (typed on Bring in prices for one call; refused in Settings and in the assistant's tool).
- **Screens** (`web/pages/forecast.js`, `forecast.css`; the side panel untouched, the pages are tabs of Prices): Yarn
  forecast (each yarn: today, 6 and 12 months ahead, the model or "price stays as today" and why, what it rests on and
  through which month, the chart with the interval band, the backtest against the baseline, the 12 months; tabs Data
  sources, Our mills' prices, Backtest report (and as Excel), Settings); Budget (Right cost codes, a Fab group or
  fabric-list rows: previous month, today, a month ahead, % change, how much is yarn, and with the latest mill cost
  sheets' inputs, their drafts without yarn applied in memory; every figure names its yarn prices). Bring in prices
  gains "Add as a price site's data". Permissions: `page:forecast`, `do:yarn_data` (Admin and Rates editor); our mills'
  prices need `do:edit_rates`. 17 assistant tools.
- **GP's answers (29 Nov, later):** S6-1 movement only (as built); **S6-2 today's should-cost follows the scope** (built:
  `masters.TODAY_YARN`, set by `rules/common.py` to `rules/yarn_data.today_rates`; a scope holding a price in rupees a kilo
  gives today's yarn rate, else the rate master's; every cache of today's costings keys on `common.rates_key()`, the rate
  master's version and a fingerprint of those prices; with the defaults nothing changes, checked row by row); S6-3 CAI and
  the Textile Commissioner kept, off (GP switches them on for his own learning); S6-4 both a monthly market file and
  mills' prices. Recorded in docs/QUESTIONS_FOR_GP.md.
- **Cold review of 78c816f (29 Nov), fixed with a check each:** a mills' price of any past month became today's rate
  (now only a month not earlier than the rate master's rate date; history never moves today's cost); GST-only months
  were used (now the rate master stands; the forecast's history prefers prices without GST too); the list's yarn
  what-if and a yarn draft were overridden by the scope (now the what-if moves today's rate, scoped or not, and a copy
  with its own figure keeps it); a fetched issuing certificate was trusted as a root (now used only if it is a CA's, in
  date, signed the site's certificate and is signed by a trusted root, and the temporary file is deleted: so
  eaindustry.nic.in, whose issuer YR1 hangs from ISRG Root YR, which certifi does not hold yet, is refused and the WPI is
  read from its saved copy); a label in the chart's markup and tooltip is escaped, and the Excel report writes text, never
  formulas; a keep is one transaction (a failed keep leaves the reading for review) and writes in batches; readings and
  the training's watcher run on connections of their own (store.own_connection); the budget tool's description.
- **Left as they are:** the budget's "previous" month uses a dated rate of that month where there is one, else today's
  rate moved back by the yarn's series; a yarn resting on the market file (data through Jun 2026) reaches only Jun
  2027; scope 2's API fetch goes through Bring in prices (its address is noted in Settings, not pre-filled there); the
  market file and the rate master's cotton are read again only when someone presses Read.

### UI package A: Right cost made readable (30 Nov, branch claude/sleepy-dirac-dknzrp-uiA)

From two cold UI reviews of the running app on GP's real data (114k purchase lines). **No costing number changed; the side
panel (GP's commit a5b9229) is untouched**: its rules in `web/rightcost.css` and its code in `web/rightcost.js` are as they
were (the new CSS is appended at the end of the file and reaches only Right cost's list, cards, toolbar and Suppliers tab).
- **Columns, money first.** CONFIG's column order is the default: Fabric code, Supplier, Paid (Quoted on the fabric list;
  "Paid or quoted" on all costings) Rs/m, Should-cost Rs/m, Gap %, Gap Rs, Verdict: against range, Metres, Description,
  then the rest. The select box, the code and the supplier are frozen (the Image column is no longer frozen, and is hidden
  at first). A column empty for every row in view (all filtered rows, not just the 100 drawn) is hidden until ticked under
  Columns, where it says "(empty here)"; the editable Status and Remarks never hide themselves. Headers wrap onto two lines.
  A saved column order or a hidden column is kept (the frozen columns lead a saved order; the keys `rc-colOrder`,
  `rc-colHidden`, `rc-colWidth` are as before, plus `rc-colShown` for a column ticked while empty); Columns > "Reset to
  default". The column ids did not change. The sort and filter labels follow the headers ("Gap Rs (to should-cost)").
- **Phones (under 600 px at first; since the cold reviews under 700 px wide or 500 px high).** Cards are the first view (kept apart from the desktop's choice,
  `rc-viewPhone`): code, supplier and description, Paid, Should-cost, the gap (% and Rs) and the verdict with its usual
  range. The toolbar is one row: the search and "Sort and filter" (a sheet with the view, how the search matches, the saved
  search, the sort and its order, and Filters); the count goes below it; Columns is in the ⋮ menu (on the desktop too, in
  the list). The whole page scrolls (the title and tabs go off the top); the list freezes only the code, never shows Image,
  and its header row is a table of its own pinned at the top of the screen and moved sideways with the rows (sticky
  needs `.main` and the grid to clip, not hide, what overflows). More rows come in as the page nears its end.
- **Suppliers tab.** Its own columns, each with a header (the list button's is "In the list", the button "Its fabrics"),
  wrapping on two lines; names have room (230 px at least, wrapping) and the ZLOI note sits under the name, whole. Its
  sort control offers exactly its columns (no "Above should-cost, Rs"), and a header sorts too. On a phone a card per
  supplier: name, fabrics and metres, average paid against should-cost with the gap, Push and the unsure counts.
- **Figures never wrap mid-figure** in these tables and cards (`white-space: nowrap` on every figure).
- **Checked:** `check_browser.py` gained section 1b (money-first columns, Paid and Should-cost in view at 1280 x 800, the
  frozen columns after scrolling right, no header cut, no empty column shown, a ticked column and a saved order kept and
  reset; the Suppliers tab's headers and sort; on an iPhone SE, iPhone 13 and Pixel 7: cards, the one-row toolbar, the
  list's frozen code, Columns in the menu, the page scrolling with the header row pinned, supplier cards, nothing
  sideways); at 390 px its Right cost check now expects cards, and the stage 2 walk picks the list through Sort and filter.
  By eye with Playwright on a copy of GP's database at 1280, 1440 and 1920 and on the three phones. **Not yet seen by
  GP or a cold reviewer** (rule 7).
- **After the cold reviews of e064349 (desktop and phones, 30 Nov), fixed the same day:**
  - The phone layout now applies up to 700 px wide **or** under 500 px high (landscape phones got the desktop table).
  - **Two ranges, two names, nothing worked out differently.** The verdict's range is "range against should-cost" (a band of
    percentages round should-cost for the fabric type); cards and the fabric's page give it in rupees ("fair up to Rs
    176.69"). The Fab group's range of prices paid is "Fab group price range" (price popup, group page, and now the
    fabric's page beside the verdict, read through the price popup's own address so no new permission is needed). The
    Negotiation tab's brief says "range against should-cost" too.
  - Cards: the whole card opens the fabric (its tick box a 44 px target of its own); the supplier (linked), a two-line
    description, Paid, Should-cost, Gap % and "Overpaid, Rs total" (or "Gap Rs, total"), metres and the order month, the
    verdict with its range in rupees, the Fab group link and its price-over-time button.
  - Phones: New cost is in the ⋮ menu (Create cost), the crumb and subtitle are gone and the tabs sit beside the title, so
    the first card starts at 199 of 568 on an SE; the one-row toolbar is pinned while scrolling (the list's header row
    pins under it); the search is 16 px (no iOS zoom) with the placeholder "Search"; 44 px targets on the toolbar,
    tabs, card ticks, "Its fabrics", filter values and the Columns tab on touch screens; the frozen code is 96 px.
  - The selection bar: Clear is a tick in a 44 px target; on a phone Edit and Share fold into its ⋮ and it stays inside
    the screen; on the desktop it shows the selection's total Gap Rs and metres, and the page leaves room under the list.
  - Filters' Apply no longer asks to save the search; "Save this search" is a link beside the chips (and in Sort and filter).
  - A search that finds nothing offers the filters whose values hold its words ("Route = Printed (219)").
  - Suppliers tab: "Rs paid above range (Push)" (the supplier list's own rupee figure, sortable), "Average gap %", and
    the verdicts named as in the Items tab (Push; Ask break-up, above range; Ask break-up); the ZLOI note says "letters of
    intent"; a phone shows what it is sorted by; the supplier card's gap is no longer red.
  - The supplier is a link to its page in the list, on cards and on the fabric's page (the Fab group too). Header sorts
    name their column in the sort control and start largest first on figures. The desktop toolbar wraps instead of
    spilling. "Gap Rs (total)"; one name for the price ("Paid Rs/m" in the column, sort and filter). The fabric's page
    puts Paid and Should-cost first and labels its icons on touch screens. Description, Order size, Source and Rates of
    wrap to two lines; Rates of is hidden at first. The Columns panel keeps its title and Reset in view. "1 record".
    The class of costings is in the address (`#rightcost/fabric-list`, `#rightcost/all`) and an empty fabric list points
    to New cost > Bulk upload. "Verdicts are being worked out" is said once above the list, not on every row.
  - `check_browser.py` section 1c checks each of these (1280 x 720 and 1280 x 800; iPhone SE, iPhone 13, iPhone 13
    landscape, Pixel 7 landscape).
- **After the second cold review of a8af155 ("would merge, with follow-ups"), fixed the same day:**
  - "Usual range" is gone from the supplier page, its questions (`rules/supplier.py`, `rules/pack.py`: also the negotiation
    pack's questions) and the Fab group page and price popup (`web/purchases.js`, the imports note in
    `rules/fab_groups.py`): "range against should-cost" for the verdict's range, "Fab group price range" for the group's.
    Wording only. The assistant's tool descriptions (`mcp_server.py`), the e-mail drafts' reasons and other pages
    (Dashboard, Create cost, Bulk upload, the pack page) still say "usual range": a later package.
  - The Fab group price range is described as what it is: its median and the percentages either side (e.g. "the median,
    Rs 251.00, −5.0% to +5.0%"), with "one mill only: no cross-mill check" where the group was bought from one mill.
  - A price below the range says "below range (fair from Rs a): check the spec or the should-cost", whatever the verdict
    (e.g. an "Ask break-up" paid 20.8% under should-cost); the verdict itself is unchanged.
  - **The supplier page's rupees above the range are now summed unrounded and rounded once**, as the supplier list and
    the Suppliers tab do (Arvind: Rs 52,10,920 on both, was 52,10,915 on the page; a sum of per-row roundings). No row's
    figure, verdict or range changed.
  - The search also looks in the Fab group ("Fab-1784"). "Save this search" is not offered over no results. The
    selection bar shows the Gap Rs total on a phone (and metres from 420 px). A card's supplier, Fab group and chart
    button have 44 px targets; the supplier is coloured as a link in the list; a verdict's fair range sits on its own
    line; the supplier cards wrap "Its fabrics" under a long name; the ZLOI note and the "Fab group" label are 12 px; the
    Suppliers table fits at 1280 px. On a landscape phone the toolbar scrolls away (the list's header row alone stays)
    and the selection bar is 48 px.
- **Left for later packages:** the side panel on phones (it takes 64 px of an iPhone SE's 320); dragging columns to reorder
  does not work by touch (as before); a card shows the order month (the month its costing's rates are of), not the date of
  the last order, which Right cost's rows do not carry.

### Where things stand

- **29 Nov, 09:00 UTC: update. Start here, then read the 28 Nov 17:50 bullet below.**
  - **Stage 2b is live** (PR 35, merged 735c1eb, deploy green, `/mcp/health` 08:32 UTC, 63 tools). On the live site,
    by the AI assistant: "read again with every line" of the 7 stored uploads (114,350 lines held: INR 88,224, USD 25,887,
    EUR 236; per metre 102,830, per kg 11,075; counted 15,677 as before); GP's PLM list into the Fab library (418,877
    codes, 6 min read, regroup 21 s: 17,512 codes moved, 5,303 new groups, 21,833 costed again); the RBI rates (26, Nov 2025
    to Nov 2026). Right cost ready afterwards. The assistant's request limit is now 25 MB (no more splitting).
  - Also merged: PR 36 (Right cost never left stale). The 13.8 s Right cost wait after a rate edit seen once on GitHub
    was not reproducible here; check_browser now prints the app's slow requests when a timing check fails.
  - **Open small faults in stage 2b** (second review, none wrong in price): 4 Right cost rows (F326LRSH7808 to 7811)
    miss the "older lines" note; a supplier page caps imports at 300 lines in its heading; Purchase files offers
    "Load the shipped file" while a read-again runs; "Rs 0.00" for stock transfers in the popup and group page tables;
    import-only codes read "Price paid None"; `counts.lines_removed` now counts every line in no figure.
  - **Stage 6** (GP, 29 Nov): yarn price prediction a year ahead with ML, fabric cost from it and the mill cost inputs,
    budget and variance; four public sources (CAI and the Textile Commissioner off until GP has their permission);
    Settings per fibre: 1 combined dataset (cotton default), 2 a price site's data (PDF/Excel/manual/API), 3 our mills'
    prices (other fibres default). Builder on `claude/sleepy-dirac-dknzrp-stage6` (worktree /home/user/wt-stage6).
  - GP: SAP's unit `"` taken as inches (one sampling line); asked GP.

- **28 Nov, 17:50 UTC: where everything stood then.**
  - **Live (main 2602e35, `/mcp/health` code 17:40 UTC, postgres, 52 tools):** stage 2 (PR 28, merged df2a9d2,
    deploy green) and stage 4 (PR 29, merged 2602e35, deploy green). Streamlit and the framed screens are retired.
  - **GP's year of purchases is loaded on the live site** (by the AI assistant, 28 Nov 16:4x UTC): the shipped
    4-month file first (upload 1, 6,265 lines), then Fabric_Inward_Me2M_2 and _1, each split by order date into three
    parts (uploads 2 to 7; rows unchanged) because the MCP transport refuses a request over 4 MB (the `mcp` package's
    limit, not RightPrice's 25 MB). Totals as in the tests: 23,778 lines held (15,678 counted, 8,100 ZLOI), 6 changed,
    6 removed, 0 for an admin. Right cost on the live site was up to date afterwards (verdicts ready).
  - **Next, in order:**
    1. **Ask GP to confirm each moved page by eye** on the live site (stage 4), and stage 2's pages (Fab groups,
       Purchase files, the Fab group column, the price popup). He may delete the app setting `RIGHTPRICE_UI`.
    2. **Stage 2 stall fix**: a fresh builder is on branch `claude/sleepy-dirac-dknzrp-stage2-fix` (worktree
       `/home/user/wt-stage2fix`, from main). Fault: Right cost's purchase-order rows can be left "ready False, updating
       False" (seen once on a quiet machine in stage 4's run, on PG; it heals at the next page's ask). Suspects from the
       review of 201d084: `_passes` ends without re-checking the key (rules/purchases.py ~1480-1503); `kick_right_cost`
       racing the first `_work_rows` without `_first_lock`; the verdict worker finishing on an older key. Open a PR
       when pushed; merge on green.
    3. **Stage 2b** (PR 35, now based on main, branch `claude/sleepy-dirac-dknzrp-stage2b`, head 054c69e; worktree
       `/home/user/wt-stage2b-new`): merge main (stages 2 and 4 are in it now; keep stage 2's Purchase files upload fix,
       drop 2b's duplicate), raise the MCP transport's 4 MB request limit (or let the Fab library tool take the zip in
       parts) so the PLM zip (3.7 MB, 4.9 MB as base64) can go through the assistant, three checks, a cold review, merge.
       Then load on the live site: the PLM list (`/home/user/plm-input/PLM_fabric_list_slim.zip`) and the RBI rates
       (scratchpad `fx/rbi_reference_monthly.csv`). Open items found there: pages wait up to 13 s during a regroup of
       ~42k fabrics (stage 2's fix moved regroup to short transactions; check 2b after the merge); Purchase lines' Fab
       group filter 2.4 s at a million lines (an index).
    4. **Stage 6**, the learned benchmark, last.
  - Smaller, from the review of 201d084 (not urgent): a new code's Fab group placement can be recorded under another
    upload, and group numbers come out of order, when two uploads interleave; recost gives up silently after 5 rounds of
    another writer's changes.
  - The scheduled task "resume every 5 hours" was deleted after stages 2 and 4 merged, as GP asked.
  - GP's files exist only in this container (`/home/user/po-input`, `/home/user/plm-input`): a new container will not
    have them; the purchase files are already in the live database.

- **28 Nov, morning (UTC, second session of the day): where things stood then.** (The "early morning"
  bullet below is the state this session started from.)
  - **Live site: unchanged** (main a497405, `/mcp/health` ok, postgres, 45 tools). Nothing was merged this session yet.
  - **GP's decisions today** (all to be recorded in docs/QUESTIONS_FOR_GP.md by the branch that builds them):
    - Fab group widths: chain within half an inch, as built.
    - Purchase files: what two files cover decides first; where it cannot tell, **the file saved later wins**; only what
      still cannot be told (same saved moment, or no usable saved date) is listed for an admin. The simplified rule given
      to the stage 2 builder (orchestrator's wording, data validity): from = latest usable document date (India days) or
      a usable report date's start; to = usable saved date, else the upload time; certain when A.from > B.to; else saved
      later wins when both have usable saved dates; else admin. A row dated after its file was saved (or the upload) is
      left out and listed "check it in SAP".
    - A line simply absent from a newer file is **kept** (never taken as cancelled). Unique line = (PO, item): GP said
      "fabric & PO"; the 4-month file has 49 bulk (PO, fabric) pairs on two items each (e.g. 840 m + 1,400 m), so the
      item number stays in the key and both count.
    - The history always starts from the purchase file that came with the code (the first upload of any file loads it
      first). Every PO is loaded whatever its construction (blanks).
    - Right cost's purchase-order costings **follow the rates in use** (or the order month's dated rate).
    - Usual range / median / "above its group": **the last 12 months, rolling, ending today**, with a time slider on the
      Fab group page and the price popup (a view only).
    - **Fab library** tab: GP's PLM list uploaded by an admin, stored in the database, the source of construction; a
      code missing from a later list keeps its last specification.
    - **Store every PO line**; only domestic bulk per-metre lines count. Each line: order type category (Bulk, Letter of
      intent, Sampling, Stock transfer, Return, Other; editable table), mode of sourcing (Domestic INR / Import other
      currencies), unit (per metre or per kg, both kept; knits' per-kg should-cost logic later from GP), price in the
      PO's currency and unit, the month's exchange rate, price in Rs. Imports kept apart, shown converted. Exchange rates:
      **RBI reference rate by default, editable where the rate paid differs** (a task collected RBI/FBIL monthly averages
      Nov 2025 to Nov 2026 with sources into the scratchpad, `fx/rbi_reference_monthly.csv`; check it before loading).
    - GP: the Claude API key **is set** on the web app (read a few real drafts on the live site after stage 2 merges).
    - GP sent: the full PLM list (418,877 codes, CSV in a zip, 26 KEEP columns; identical to the deployed 19,669) and a
      one-year PO dump (SAP ME2M, Nov 2025 to Nov 2026, two files, no saved date in either). Kept **outside the
      repository** in this container only: `/home/user/plm-input/PLM_fabric_list_slim.zip`,
      `/home/user/po-input/Fabric_Inward_Me2M_1.xlsx`, `_2.xlsx` (a new container will not have them: ask GP to send them
      again). GP asked the build session to load them on the live site once the code is live (through the assistant's
      upload tools: the shipped file first, then file 2, then file 1; the PLM zip once the Fab library is live). A deep
      analysis of the year was sent to GP (summary: Rs 661.5 crore of domestic bulk per-metre buying; about 43% of bulk
      spend in USD/EUR/kg; a typing slip PO 3310092944/10 at Rs 71,158.75 a metre = Rs 12.5 crore; a price-slip guard
      was given to stage 2).
  - **Update, 13:20 UTC.** Stage 2 pushed at 4e1f6f0 (CI race fixed: freshness per caller; the simplified dating
    rule; price-slip guard holding exactly PO 3310092944/10 in GP's files, admin can count it; Purchase files upload
    fixed (file box kept across redraws); ZLOI-only mill page; search by every word; light print of the group chart;
    wording "PO costings follow the rates in use"). Full local check ALL OK (1,164). **GitHub's checks job FAILED on
    4e1f6f0** (log in the scratchpad `ci_4e1f6f0.txt`): Right cost's PO rows "ready False, updating False" for 23 min in
    the assistant section on sqlite and postgres (a liveness fault in the background pass: stale and nothing running), and
    a 503 on Yarn prices for a Buyer (users and roles, postgres). A fresh builder is fixing it in `/home/user/wt-stage2b`
    (reproduce under `taskset -c 0,1` with load, like GitHub's 2-CPU runner). GP's real files through the app on PG:
    shipped 6,265 lines (10 s); file 2: 3,547 new, 6 changed, 6,253 already in, 6 removed (22 s); file 1: 13,972 new
    (16 s); either order the same history: 15,678 lines (15,677 counted after the guard), 8,100 ZLOI, 0 for an admin,
    12,123 codes, 2,225 groups, 86 mills; Right cost settles in 1 to 4 minutes after an upload or rate save (said on the
    page). Stage 4 pushed b3440e6 (print in light colours, no popup for someone not let in, tables start on page 1, a
    browser check uploading through Purchase files); merging stage 2's head next. Stage 2b: Fab library, the 12-month
    window, every PO line, exchange rates (RBI monthly averages of daily FBIL rates, Nov 2025 to Nov 2026, collected with
    sources in the scratchpad `fx/rbi_reference_monthly.csv`; Nov 2026 partial), Purchase lines page: built, checks
    running. Handover PR 34 (this file) is a draft, green.
  - **Stage 2** (PR 28, branch `claude/sleepy-dirac-dknzrp-stage2`, pushed head d438c21; builder's worktree
    `/home/user/wt-stage2b`, local branch `stage2-work`). Confirmed fixed by running (three reviews): N1 to N6, width
    tolerance, saved later wins on plain SAP exports, two processes at once, restarts mid-upload, the rate-save wait
    (58 s to 1.7 s). GitHub's checks job FAILED on d438c21 once (postgres, assistant section: Right cost rows for
    F327PRS811038 and F327PCS810616 after an own export first), suspected race with the background working-out; it passed
    in stage 4's job on the same code. Being fixed: that race; the simplified dating rule; the price-slip guard (over 10x
    or under a tenth of the code's other lines: held apart "price to check in SAP"); **the Purchase files page drops the
    chosen file (cannot upload from the page)**; wording after "rates in use"; Fab groups search by every word; dark print
    of the group chart; "Rs 208.00 to 208.00". Then: full check, a last short re-review, merge on green, confirm deploy.
  - **Stage 4** (PR 29, branch `...-stage4`, head d59422a green; worktree `/home/user/wt-stage4`). Cold review in
    Chromium against live main: everything moved matches figure for figure, side panel geometry identical; fixes asked:
    dark print black frame (pack, Create cost), a person not let in opening the New cost popup by address, Yarn prices
    print page 1, a browser check uploading through Purchase files. Merge after stage 2, then GP confirms pages by eye.
  - **Stage 2b** (new; branch `claude/sleepy-dirac-dknzrp-stage2b` from stage 4 d59422a, head 01dc57d WIP, no PR yet;
    worktree `/home/user/wt-stage2b-new`): Fab library (db/006, rules/fab_library.py, web/library.js), the 12-month window
    and slider, every PO line stored (db/007, order types, sourcing, units, exchange rates page web/pages/fx.js, Purchase
    lines page). Measured on the real files: PLM list 94 to 102 s, pages under 2 s meanwhile; 12,123 codes, 11,295
    grouped, 5,043 costed, 3,625 groups. **Checks not yet ALL OK.** Merge after stage 4.
  - **Stage 6**: not started (after 2b).
  - **Scheduled task** "RightPrice stages 2 and 4: resume every 5 hours" (trig_015Yt2FBUfpCXipE2oZBSs2A) fires into
    this session; delete it once stages 2 and 4 are merged.
  - Review worktrees `/home/user/wt-review3`, `wt-review4`, `wt-main` are read-only copies; remove them when done.

- **28 Nov, early morning (UTC): where everything stood at the start of the second session.**
  - **Live and checked on the live site (through `/mcp/health` and the read-only MCP tools):** stage 1 (database,
    PostgreSQL since 27 Nov 12:13 UTC), stage 3 (users and roles, merged PR 26, off until `RIGHTPRICE_ADMINS`), stage 5
    (dated yarn rates, PR 27), and the **Admin-level AI assistant** (PR 31, merge aabd614: 46 tools; `/mcp/health` showed
    `"tools": 46`, store postgres, ok). PR 32 removes the price-service tool (45 tools) and records GP's 28 Nov decisions;
    merge it on green if this handover lands first.
  - **GP's decisions, 28 Nov:** the assistant may NOT switch off or demote an admin (a person does that on Users and
    roles); no assistant tool for a price service (its key would pass through the chat); both tracker remove tools stay.
  - **Stage 2** (PR 28, branch `claude/sleepy-dirac-dknzrp-stage2`): built; cold review and second review done. The second
    review confirmed the ZLOI Right cost changes are exact (374 of 1,696 rows: 252 price paid, 184 now "No price", 366
    metres, 233 should-cost, 217 verdicts; plus range/"why unsure" wording on ~1,100 rows from the fabric-type range move)
    and found faults its builder was fixing when this was written: **N1** a newer file's deleted/dropped lines come back
    if an older file is loaded after it; **N2** "newer" was taken from the workbook's saved date, not what the file covers;
    **N3** specification corrections leave should-costs stale and the popup and Right cost can disagree; **N4** ZLOI-only
    codes still counted on supplier pages and the group Mills tile; N5/N6 wording and counts; the width rule must be a
    half-inch tolerance (not rounding); progress writes must use the purchases kind's own lock key; then merge main (the
    assistant) and add assistant tools for stage 2's actions (main's check requires a tool for every `do:*` address).
    **Next session: read the branch's last commits; if the fixes are in and pushed, run both checks, confirm N1 to N4 by
    running them (a short targeted review), then merge on a green "checks" job and confirm the deploy.**
  - **Stage 4** (PR 29, `...-stage4`, head b435b11, green): one front end; cold and second reviews done and fixed; stage
    5's screens carried into the pages; `check_browser.py` 105 checks. **Merge it last:** after stage 2 (and PR 32) merge,
    merge main into it, carry stage 2's screens (Fab group page, price popup, purchase files page, the Fab group column)
    and the assistant's changes into the pages, run all three checks, then merge; then ask GP to confirm each moved page
    by eye on the live site. After it is deployed GP may delete the unused app setting `RIGHTPRICE_UI`.
  - **Then stage 6** (the learned benchmark), last, as agreed.
  - **Scheduled tasks:** this session had "RightPrice stages 2-5: check every 5 hours" (resumes stopped builders after a
    usage limit). It is deleted at this handover; the next session should create its own if GP wants it.
  - **Test PostgreSQL in the build container** stops when the container restarts: start it with
    `rm -f /var/lib/postgresql/rp16/data/postmaster.pid; su postgres -c "/usr/lib/postgresql/16/bin/pg_ctl -D
    /var/lib/postgresql/rp16/data -o '-p 54329 -k /tmp' -l /var/lib/postgresql/rp16/log.txt start"` (if the folder is
    gone, `initdb` it as described above).
  - **Live access for a build session:** the MCP token is saved as a network secret of the cloud environment "rightprice"
    (host of the live site, path prefix `/mcp`). `curl https://<site>/mcp/health`; JSON-RPC `tools/call` on POST `/mcp`
    (header `Accept: application/json, text/event-stream`). Use reading tools only unless GP asks.
  - **Waiting on GP:** `ANTHROPIC_API_KEY` on the web app (real drafts; then read the first drafts against the rules);
    when ready, `RIGHTPRICE_ADMINS` (first open `/api/me`: own e-mail and `sign_in: on`); the 10 names; stage 5
    questions S5-1 to S5-9 (the calibration draft: recommend not applying, no measurable gain); July to November yarn
    prices; mill cost sheets; the invoices and PLM specs for stage 2.

- **27 Nov, evening (latest): where every track stands.** GP agreed (27 Nov) to keep building stages 2 to 5 in parallel
  and to resume automatically after usage limits: a scheduled task "RightPrice stages 2-5: check every 5 hours" wakes this
  session and resumes stopped builders; it deletes itself once stages 2 to 5 are merged and deployed.
  - **Stage 3 (users and roles) merged: pull request 26, merge 7c402f4, deployed green 15:45 UTC.** Permissions stay off
    until GP adds `RIGHTPRICE_ADMINS` (first open `/api/me`: own e-mail and `sign_in: on`; steps in docs/AZURE_DEPLOY.md).
    Cold review (no way in or around roles; 10 behaviour faults), second reviewer (confirmed; 9 more): all fixed; the last
    round checked by `check_server.py` (729 checks), not by a third reviewer.
  - **Stage 2** (pull request 28, branch `claude/sleepy-dirac-dknzrp-stage2`): built; cold review done; builder fixing its
    findings and **GP's decisions (27 Nov): ZLOI order lines (letters of intent; 402 at a placeholder Rs 550) are left out of
    every calculation everywhere, Right cost included, and shown as "Outliers (ZLOI)" beside the item and the supplier;
    widths within half an inch are one Fab group; a usual range needs 5 separate purchase orders.** Then merge main and map
    its addresses in `rules/access.py`. Second reviewer still to run.
  - **Stage 5** (pull request 27, `...-stage5`): built; cold review and second reviewer done; builder fixing the second
    reviewer's faults (Bring in prices dates and GST) and merging main. Re-run held-back test: the calibration draft shows
    **no measurable gain on any fair split** (docs/HELD_BACK_SPLITS.md); recommend GP does not apply it (question S5-8).
  - **Stage 4** (pull request 29, `...-stage4`): every page moved into the shell, frame and Streamlit retired,
    `check_browser.py`; cold review found 2 regressions (Open in Create cost on a fresh tab; Ctrl+F) and weak browser
    checks; builder fixing and merging main. **Merge it last**, after carrying stages 2, 3 and 5's screen hooks into its
    pages; GP then confirms each moved page by eye.
  - **New track, GP's decision (27 Nov): the AI assistant (MCP token) may do everything an Admin can.** Builder on
    `claude/sleepy-dirac-dknzrp-mcp-admin`: tools for every Admin action, the assistant's fixed role = Admin, every change
    recorded as "AI assistant", changing tools marked so a client asks first. Reviews still to run.
  - Merge order: 2 and 5 (each after its second review), then the MCP-admin track, then 4.
- **The build session can now reach the live app (27 Nov).** GP added `RIGHTPRICE_MCP_TOKEN`, let `/mcp` and `/mcp/health`
  through sign-in (`az rest` on `authsettingsV2`, because `az webapp auth update --excluded-paths` mangles paths; the commands
  are in this session's record and docs/AZURE_DEPLOY.md should be updated to them), and saved the token as a network secret
  of the cloud environment "rightprice" for the site's host, path prefix `/mcp` (the credential form refuses hostnames over
  64 characters). `curl https://<site>/mcp/health` and JSON-RPC `tools/call` on `/mcp` then work from a build session; first
  check: ok, store postgres, code 15:38 UTC, 10 tools, the live list's 2 rows read. Use only reading tools unless GP asks.
- GP may add `ANTHROPIC_API_KEY` to the web app (told not to paste it anywhere else); then read the first real drafts against
  the rules through the live site.

- **27 Nov, second session: stage 1 merged (pull request 24, merge commit 98756be) and deployed: the deploy run was green
  (finished 11:38 UTC).** Without `DATABASE_URL` the site runs on the files as before. The build session cannot sign in:
  **the live site has not been confirmed by eye since this deploy.** After the deploy the site answered Microsoft
  sign-in's 401 to a request without sign-in (the front door is up; that does not show the app started).
- **27 Nov, 12:13:47 UTC: the live site moved to the database.** GP added `DATABASE_URL`. The first try timed out
  (ConnectionTimeout): on `rightprice-db` > Networking, public access was on but "Allow public access from any Azure
  service within Azure to this server" was not ticked and there were no firewall rules. GP ticked it and saved; the app,
  retrying every 15 s, got through with no restart and copied the files in. `/api/store` showed `"ok": true`: 4 rate
  versions (the 3 dated copies in `/home/rightprice-data` as earlier versions, then `Rate_Master.xlsx`), 2 fabric list
  rows ("the same; 1 costed on both, equal to the paisa"; the other row has no costing choices to cost), tracker,
  alerts seen and mill cost sheets empty on the live site and in the database. The files were only read;
  `moved_to_database.json` was left beside them.
- A tighter firewall for later (GP may choose it): instead of the "any Azure service" box, one rule per outbound address
  of the web app (web app > Networking > Outbound IPv4 addresses, about 40 of them). Never "0.0.0.0 - 255.255.255.255".
- This handover was merged after the move (its redeploy restarted the site on the database: `/api/store` should still
  show `copied_in` started 2026-11-27T12:13:47, so nothing was copied twice). **The next session should ask GP to confirm
  that, and that the pages look as before; the live site has not been seen by eye on the database by the build session.**
- **Next: stages 2 to 5**, in parallel tracks on their own branches, merged one at a time with all checks re-run (GP
  agreed); then stage 6. Each track builds its tables as `db/00N_<stage>.sql` (the full draft is `db/schema.sql`; its
  `quote`, `negotiation_step`, `rate_version`, `alert_seen` and `cost_sheet_row` differ from the tables in use, so a
  track that needs them changes them with `ALTER TABLE` in its own numbered file) and its rules in `rules/`. **GP's
  decisions for them (27 Nov, docs/QUESTIONS_FOR_GP.md):** "priced well above its group" = above the group's usual range,
  the brief's own rule (stage 2); roles Admin, Rates editor, Buyer, Viewer (stage 3); purchase orders costed on their
  order month's rates, quotes and Cost a fabric on today's (stage 5). What GP
  sends: the 10,000 invoices and the PLM specifications for their codes (stage 2); the 10 names and roles (stage 3);
  yarn prices July to November and mill cost sheets as they come (stage 5).

- Merged and deployed (deploy runs green): pull requests 10 to 16.
  - 10: negotiation brief fixes (usual range per fabric type, mirror opening price, placeholders weighed).
  - 11: negotiation pack (one printable page per mill sheet).
  - 12: Right cost (every costing in one list; "+" popup).
  - 13: mill sheet terms per mill in the rate master (`Mill_Sheet_Terms`); poly cotton and linen rows.
  - 14: should-cost pinned beside the fabric code on a phone.
  - 15: **one shell for every screen, in RightPrice's own look** (see Architecture below).
  - 16: mill cost sheets (Prices > Mill cost sheets; drafts GP applies).
- **Second session of 26 Nov: all five builds are merged (pull requests 17 to 21); deploy runs green.**
  - 17: negotiation tracker. 18: supplier page. 19: quote alerts. 20: e-mail drafting. 21: MCP server.
  - Each had a cold review, fixes, and a second reviewer who confirmed most fixes and found more. In each, the last
    round of fixes (those on money, and the cheap ones) was checked by `check_server.py` and by the build session in
    the browser or through the API, **not by a third reviewer**. What was left is listed in each section below.
  - Main also carries GP's own commit `a5b9229` (the side panel that floats and folds to icons, in
    `web/rightcost.js` and `web/rightcost.css`). **GP asked for it to be kept as it is.** With the panel folded
    the red quote-alert count sits on the corner of the Right cost icon; GP was told and has not asked for a change.
- **Not yet seen working, and why:**
  - A real e-mail draft written by Claude: no API key in the build session, none yet on Azure.
  - `/mcp` on the live site, and Claude Desktop through `mcp-remote`: the Azure part is GP's to do
    (docs/AZURE_DEPLOY.md, "Letting an AI assistant in"); the build session has no Azure access.
  - The live site by eye since pull request 15.
- **Waiting on GP for these two:** add the app settings `ANTHROPIC_API_KEY` and `RIGHTPRICE_MCP_TOKEN`, and run the
  Azure commands that let `/mcp` through Microsoft sign-in. GP suggested removing the sign-in while building; he was
  advised not to (the site holds purchase prices and supplier names), and nothing built needs it.
- **When a key or token exists, the next session should:** read several real drafts against the rules in the
  e-mail section and tighten the prompt in `draft.py` if any is broken; call `/mcp/health` on the live site
  (token through the secure credential form for the site's host) and correct the Azure steps in the document if
  GP had to do something different.

### Negotiation tracker: how it behaves now

- The **first quote** is the mill's first "Mill's quote" or revised quote, never our counter or the agreed price.
  Steps run by date; on one day the mill's quote comes first and the agreed price last. A step after an
  agreement opens it again ("Open again").
- **Not counted as won**: open negotiations; an agreed price with no mill quote, or no metres; a fabric with a
  step to check (a price more than twice or under half the should-cost or the first quote, `FAR` in `server.py`;
  a counter above the mill's price; an agreed price dated before the first quote); a list row that repeats
  another order (its tracker sends the buyer to the other row). The Dashboard names the fabrics to check.
- Entry: prices outside Rs 1 to 50,000 and dates in the future or more than two years back are refused; a
  price more than 1.5 times or under two thirds of the should-cost, or a quarter away from the first quote, is
  asked about once ("press Record again"). A page that has not seen the latest step cannot record over it (409).
- A mill written two ways is one mill (`mill_key`). Losses inside a net gain are shown apart.
- The brief on the Negotiation tab follows the tracker's price (agreed, or the mill's latest) and says so; with
  a counter recorded it says "do not open above it". Removed steps are kept for the Log tab; on Azure each step
  carries the signed-in person's name.
- Pages re-read the shared steps every half minute and when the window is looked at again.
- GP's decision, 26 Nov: the per-browser Status column stays as it is (a personal label), though it can disagree
  with the tracker.

Left as they are (told to GP): the list's "Against range" verdict is on the row's own price, so a fabric agreed
lower still shows Push there (the Negotiation column beside it shows the agreement); the mirror rule for the
opening price can give an opening figure only paise below a quote that is just above the range; a plausible
typo inside the thresholds above is not caught; the Negotiation column needs a sideways scroll in the phone's
list view (cards show it); the Log timestamps are in the browser's format.
- `python check_engine.py` and `python check_server.py` both print ALL OK; Qlty-1 = Rs 181.40.
- GP confirmed the live site by eye after pull request 15 ("looking fine"). **Not confirmed by eye since.**

### Supplier page (26 Nov, pull request 18)

`#supplier/<mill>`, from Right cost's Suppliers tab and the mill names on the Dashboard; printable. One mill for
the meeting with it: every fabric bought and quoted with its verdict; the money above the top of the usual range
(Push rows only; "looks high but the tool is unsure", below-range and check-quote money each shown apart, never
netted); the mill's sheets' sums that are off; where each tracked negotiation stands; and one question list
(`/api/supplier`, `/api/suppliers` in `server.py`).

- A quoted fabric with a mill price in the tracker is judged on that price: an agreed one is closed and counted
  apart; an open one is asked about at the price the mill is at now, and with a counter recorded the question
  is "hold our counter", never a higher figure.
- Purchase questions: the five cloths (same price and should-cost, whatever the code) with the most money above
  the range. They are paid; the page says so and that the rates are today's.
- Mill identity (`mill_key`, `_learn_mill_names`): Ltd, Limited, Mills, Pvt and a final s are dropped; a
  purchase-order name cut at 24 characters joins the one fuller name it is the start of.
- Two cold reviews. The second confirmed 7 of 10 fixes and found more; the money ones were fixed after it and
  checked by `check_server.py` and through the API by the build session, not by a third reviewer.

Left as they are: a tracker kept on a purchase-order fabric shows as "won" while the Bought table still shows the
price paid; misspelt or abbreviated mill names stay apart ("Jain Cord Industires", "Reliance Inds"); the list's
verdict for a fabric is on its row price, the supplier page's on the tracker's price; the first load of a
supplier page waits about 20 seconds for the purchase-order verdicts after a server start.

### Quote alerts (26 Nov, pull request 19)

A row of the fabric list that needs a look before its price is accepted is flagged: above its usual range (by
at least half a per cent of should-cost, `ALERT_MIN_ABOVE`), the mill's own sums off, repeating an order already
on the list, or quoted more than 30% below should-cost. Shown on the Bulk upload screen as soon as the sheet is
read, first on the Dashboard (three uploads, three rows each, the rest folded), as a count on the Right cost
rail item, as a column, filter and chip in Right cost, and on the fabric's Negotiation tab. `/api/alerts`,
`/api/alerts/seen`; the seen list is `alerts_seen.json` beside the rate master. No e-mail or push.

- An alert goes when marked seen (shared; one or all can be brought back), when its row is removed, or when its
  price is agreed in the tracker. Recording the mill's quote alone does not clear it.
- Alerts are worked out afresh from the list as it stands, on today's rates: a corrected sheet makes the older
  row say "an older row ... a newer row is on the list at Rs ...".
- A repeated row keeps its price flags; its rupees are not added to the totals. The two totals (above the ranges;
  the mills' own sums) overlap and the heading says so.
- Both rows of a repeated order carry the warning: the older one ("repeats" or "an older row"), and the newer
  one ("the same order is already on the list as ...", saying if that row is agreed or seen), so a sheet just
  uploaded says so at once. A fabric agreed before a re-quote arrived keeps its gain in "Won"; a repeated row is
  left out only when the row it repeats has a negotiation of its own (`_list_duplicates(blocking=True)`).
- Quantities typed as text ("5000 mtr", "3,333") are read (`_qty`).
- Left as they are: the pack and Right cost still call the *older* of two identical rows the duplicate; a repeat
  row cannot have its own negotiation unless it had steps before the repeat arrived; a quote a paisa above its
  range shows Push in the list though it raises no alert; a negative quantity changes the should-cost; the upload
  notice does not say which older rows a corrected sheet has turned into "older row" alerts; removing a row on
  the Bulk upload screen moves the rail count only at the next half-minute look.
- **Speed**: `list_view` and `costs` keep their answer while the fabric list, the rate master and the purchase
  history are unchanged (`_state_key`, `_list_memo`, `_costs_memo` in `server.py`). Anything that changes rows it
  got from them must work on copies. Before this, pages polling every half minute cost 3 to 6 seconds each time.

### E-mail drafting (26 Nov, pull request 20)

"Draft a message to the mill" on a fabric's Negotiation tab, on a supplier page, and for the rows ticked in Right
cost (one mill at a time): a subject, an e-mail and a WhatsApp-length message, edited and copied in the dialog.
Nothing is sent by the tool. `draft.py` (the Claude call, the reply's layout, the fixed template) and
`_draft_facts`, `/api/draft` in `server.py`.

- Claude Opus 5.5 through the `anthropic` SDK (2.x), effort low, thinking left adaptive, the default server-side
  fallback on (`betas=["server-side-fallback-2026-07-01"]`, `fallbacks="default"`): if the model declines, the API
  re-runs the request on its fallback model. Only the fabrics asked about are sent, with their figures and points.
- **No real draft from Claude has been seen.** The build session had no API key. The request is checked against
  a stand-in for the SDK client; the first real call is on the live site once GP sets the app setting
  `ANTHROPIC_API_KEY`. Without a key, on a refusal, a reply out of layout or any failure, a fixed template is
  filled from the same figures and a note says why. **When a key exists, read several real drafts before trusting
  them**: the rules below are enforced in the template and only *instructed* in the prompt.
- What a message may tell the mill (`purpose` on each fabric): "revise" (too high: ask; name only a counter already
  made, or the mill's own build-up when lower; with neither, name no price of ours), "breakup_only" (tool unsure:
  only the break-up, no claim), "confirm_price" (far below should-cost), "correct_sheet" (in range, sums off),
  "confirm_spec" (below range), "next_order" (already bought). Never the top of our range, never the should-cost,
  never an opening figure.
- The buyer's working ("Your notes, not for the mill") is shown beside the draft and is never copied. A ticked
  fabric left out is named with the reason; a message carries at most 12 fabrics.
- Two cold reviews (template drafts only). The second confirmed 8 of 11 fixes and found more, four on money; they
  were fixed after it and checked by `check_server.py` and through the API by the build session, not by a third
  reviewer.

Left as they are: the Negotiation pack screen has no draft button (use the ticked rows in Right cost); two rows
with one code share their notes; closing the dialog discards the draft; the dialog's title uses the row's spelling
of the mill; agreed fabrics show no draft button and do not say why.

### MCP server (26 Nov, pull request 21)

`mcp_server.py`: ten tools over the same functions the screens use (list_choices, cost_fabric, find_fabrics,
fabric_brief, supplier_summary, negotiation_pack, tracker_steps, record_tracker_step, remove_my_tracker_step, quote_alerts). Two write:
record_tracker_step (marked "AI assistant"; the tracker's refusals apply, plus: the first quote must be recorded first, no step twice, no counter on an agreed fabric) and remove_my_tracker_step (only a step the assistant itself recorded). Tools say whether a figure is on the sheet's price or the tracker's; cost_fabric refuses a field it does not know. Two ways in:

- `/mcp` on the web app (`McpGate` in `server.py`): 404 unless the app setting `RIGHTPRICE_MCP_TOKEN` (24
  characters or more) is set; then every request needs `Authorization: Bearer <token>` (401 otherwise).
  `/mcp/health` tells a caller holding the token that the site is up and which code runs. One JSON answer per
  request, no sessions. If the `mcp` package cannot be loaded the site still starts, with MCP off.
- `python mcp_server.py` (stdio) on a laptop, on that machine's own data.
- What the writing tool will not do, beyond the tracker's own refusals: a revised quote or an agreement before any
  mill quote (it gives the sheet's price to record first), a step dated before the first quote, the same step
  twice, a counter or a second agreement on an agreed fabric, an agreement above the mill's latest price; the
  assistant cannot remove a person's step, nor the first quote while later steps rest on it. `/mcp` takes POST only.
- Two reviews by fresh agents using only the tools and probing the gate from outside: no data without the exact
  token in either. The second confirmed 7 of 10 fixes and found more on the writing tool; those were fixed after
  it and checked by `check_server.py` and with the package's own client, not by a third reviewer.
- Left as they are: tool errors come back as `{"error": ...}` text, not as protocol errors; every assistant step
  is named "AI assistant" (one token, no person); `cost_fabric` does not warn about choices that make no sense
  together (a print method on a yarn-dyed fabric); answers are large (a pack about 50 KB).
- **GP still has to do the Azure part** (docs/AZURE_DEPLOY.md, "Letting an AI assistant in"): add the token and
  let `/mcp` through Microsoft sign-in with `globalValidation.excludedPaths`. **The build session could not try
  those Azure commands, nor Claude Desktop through `mcp-remote`.** Tried here: the endpoint with the `mcp` package's
  own client over HTTP and over stdio, and a wrong token refused. `mcp` is 2.x (`MCPServer`, not `FastMCP`).
- Until GP does the Azure part nothing new is reachable: `/mcp` sits behind Microsoft sign-in like every other
  address, and answers 404 without the token setting anyway.

### Rules (unchanged; all nine hold)

1. Work on a branch (`claude/sleepy-dirac-dknzrp`) and open a pull request. Never push to `main`:
   every push there redeploys the live Azure site.
2. `data/Rate_Master.xlsx` is the source of truth. Never run `build_masters.py --force`. Save a dated
   backup before any script changes it. Never change a rate unless GP asks (a rate changed by GP's own
   Apply on Mill cost sheets is GP's action).
3. Run `python check_engine.py` and `python check_server.py` after changes; both must print ALL OK (`check_server.py`
   and `check_browser.py` need a test PostgreSQL: `RIGHTPRICE_TEST_DATABASE_URL`, since 1 Dec 2026).
4. A rate with no data behind it gets the Basis "Placeholder".
5. Calibration proposals stay drafts. Do not apply them.
6. Merge when the pull request's "checks" job passes; confirm the deploy run is green; if the live site
   goes down, revert the merge.
7. After building screens, run a cold review (a fresh reviewer that has not seen the code uses the
   running app). Fix what it finds; a second reviewer confirms. Every round so far found real faults.
8. The live server's rate master lives in its PostgreSQL database, as rate versions (`rate_version`, every saved
   version kept); `masters.load()` reads the newest. New tables reach it only through `masters.load()`
   (`_add_missing_tables`), and every save (`masters.save()`) writes a new version, the old one kept as it was.
   (`/home/rightprice-data` held it until 27 Nov 2026; its files there are no longer read.)
9. Report plainly: what was checked, what was not, what did not improve. Ask GP before decisions that
   are his (use the select-an-option question form; GP prefers that). The build session cannot sign in
   to the live site: ask GP to confirm by eye.

### What GP asked for on 26 Nov: five builds, one by one (all five are built)

1. **Negotiation tracker** (pull request 17, done). On each fabric's Negotiation tab in Right
   cost: record the mill's quote, our counter, revised quotes and the agreed price (date, note); what
   was won against the first quote and against should-cost; Negotiation column and filter in Right
   cost; "Won in negotiation" panel by mill on the Dashboard. Stored in `negotiations.json` beside the
   rate master. Endpoints `/api/negotiations*`.
2. **Supplier page** (pull request 18, done). One page per mill: every fabric bought (purchase orders) and quoted (fabric list),
   its verdict (Push / Fair / Below / Ask break-up), money above should-cost, mill sums that were off,
   tracker status and money won, and a combined question list for the next meeting with that mill
   (reuse the pack's question logic in `server.py` `_questions`). Reach it from Right cost's Suppliers
   tab and the Dashboard's supplier panel. Printable.
3. **Quote alerts** (pull request 19, done). When a mill sheet is uploaded (Bulk upload), flag at once every row priced above
   its usual range, with sums off, a repeated order, or a quote far below should-cost; show them first
   on the Dashboard and as a count on the Right cost rail item. No e-mail or push yet.
4. **E-mail drafting with the Claude API** (pull request 20, done; no real draft seen yet), "humanised, a fresh draft every time". From a fabric's
   brief, a negotiation pack, or a supplier page: a short, polite e-mail (and a WhatsApp-length text)
   to the mill asking for the break-up or a revised price, with the figures from the tool, in GP's
   voice (plain, courteous, firm; Indian business English; no jargon). Editable before copying; never
   sent by the tool.
   - Use the official `anthropic` Python SDK on the server (add to `requirements.txt`); model
     `claude-opus-5-5`, thinking left adaptive (it cannot be disabled), `output_config.effort` "low"
     or "medium"; stream or keep `max_tokens` around 4000; handle `stop_reason == "refusal"`; opt into
     server-side fallbacks (`betas=["server-side-fallback-2026-07-01"]`, `fallbacks="default"`) and
     tell GP. Load the `claude-api` skill before writing the code.
   - The key. **The secure credential form refuses Anthropic's own hosts** (tried 26 Nov), so it cannot hold
     this key. For a build session to test real drafts, GP must add `ANTHROPIC_API_KEY` as an environment
     variable of the cloud environment "rightprice" (environment menu in the session's title bar > Edit); anyone
     using that environment and any command in its sessions can read it, and only a new session picks it up.
     GP was told this on 26 Nov and had not yet said whether he will. Check `[ -n "$ANTHROPIC_API_KEY" ]` first
     (never print it). Without it: build the feature and its no-key path, test only the request that is built,
     and say plainly that no real draft was seen. On Azure the key is the app setting `ANTHROPIC_API_KEY` (GP
     sets it in the portal: Web app > Settings > Environment variables). Without a key the feature says so
     and offers a plain template instead.
   - The `anthropic` package is not installed in the build container (the `mcp` package is, 2.3.0).
   - Send only the figures needed; no supplier price lists beyond the fabric in question.
5. **MCP server** (pull request 21, done; the Azure part is GP's to do), so an AI assistant (for example Claude Desktop) can use RightPrice: tools to cost a
   fabric, read Right cost rows, read a brief, make a negotiation pack, read and record tracker steps.
   Python `mcp` package; streamable HTTP mounted on the app (for example `/mcp`) plus a stdio entry
   for local use. **GP's decision, 26 Nov: a secret token on the live site.** So: `/mcp` (and a small read-only
   health check, so a build session can confirm a deploy) accepts a long token from the app setting
   `RIGHTPRICE_MCP_TOKEN` and is switched off when that setting is absent; everything else still needs
   Microsoft sign-in. Azure's sign-in sits in front of the app, so GP must let `/mcp` through: read Microsoft's
   current documentation on App Service authentication before writing the steps (either "excluded paths" in the
   authentication settings, or "allow unauthenticated requests" with the app itself refusing anyone not signed
   in, which is riskier: if the app's check has a fault the site is open). Write the exact portal steps into
   `docs/AZURE_DEPLOY.md`. GP also asked how to give a build session access to the live site: the same token,
   entered in the secure credential form for the live site's host (that form works for non-Anthropic hosts),
   lets a session call the health check. Recording tracker steps through MCP changes shared data: keep the
   tracker's own refusals (they are on the server) and name the assistant as the one who recorded the step.

### Waiting on GP

1. Yarn prices for July to November 2026 (GP chose to wait for them before dating the yarn rates;
   the history in `inputs/Yarn_Inteliigence_Master.xlsx` stops in June 2026).
2. Mill cost sheets back from one or two mills (template on Prices > Mill cost sheets). Placeholder
   wastage, overhead and margin are why 67% of purchase-order costings come out "Ask break-up".
3. Real yarn rates for poly cotton and linen (six placeholders).
4. A current quote for Amsler 24s yarn (yarn-dyed plain is over-costed by about 10%).
5. A decision on the calibration draft; print method and a mill cost sheet for one print.
6. Price sheets from mills other than Arvind (add a row to `Mill_Sheet_Terms` for each mill).
7. For build 4: the Anthropic API key (secure form; app setting on Azure). For build 5 GP chose, on 26 Nov,
   **a secret token on the live site** (so `/mcp` must be let through Microsoft sign-in and checked by the app).

### Decisions GP has made (26 Nov)

- Right cost lists the 1,696 purchase-order costings plus the fabric list; stays its own page.
- Status and Remarks in Right cost, saved searches and Library lists are kept per browser.
- Usual-range floor 5%, cap 10%; mirror rule for the opening price; placeholder blocks above 10%.
- The 265 uncosted purchase-order fabrics stay out; the pilot is not re-run.
- Every screen in the new shell and look (not a copy of the company PLM): Home (Dashboard | Pilot
  results), Right cost, Prices (market prices, rate master, mill cost sheets, settings, costing and
  sourcing setup lists); "New cost" popup with Create cost, Bulk upload, Compare, Negotiation pack;
  ⋮ menu: Download Excel and those four; settings under the user icon; dark mode; initials from the
  Microsoft sign-in.

### Architecture since 26 Nov (read before touching the front end)

- **Since stage 1 (27 Nov), the functions the sections above and below place in `server.py` (`_questions`, `FAR`,
  `_list_duplicates`, `mill_key`, `_state_key` ...) live in `rules/`; `grep -n "def <name>" rules/*.py` finds them.**
  `server.py` is only the web requests.

- `/` serves `web/rightcost.html` + `rightcost.js` + `rightcost.css`: the **shell** (rail, Right cost
  list and detail pages, Library lists, the popup). Hash routes: `#dashboard`, `#pilot`, `#rightcost`,
  `#item/<source|code>`, `#lib/<name>`, the Prices pages (`#yarn`, `#cotton`, `#intake`, `#rates`,
  `#ratecard`, `#costsheets`, `#settings`); `?new=<tab>` after a route is the popup
  (`cost`, `bulk`, `compare`, `pack`).
- **Since stage 4 (27 Nov) there is one front end.** Every other page is its own file in `web/pages/`
  (`dashboard.js`, `pilot.js`, `yarn.js`, `cotton.js`, `intake.js`, `rates.js`, `ratecard.js`, `settings.js`,
  `costsheets.js`; the popup's `cost.js`, `bulk.js`, `compare.js`, `pack.js`), with a stylesheet where it has one.
  A page registers itself with `RP.page("<address>", { title, section, popup, look }, render)` and is loaded by one
  `<script>` line in `rightcost.html` (before `rightcost.js`); `web/pages/common.js` explains it and holds what the
  pages share (`RP.kit` helpers and tables, `RP.state`: the fabric open in Create cost, the list's ticks).
  The shell draws a page under its heading in a box that scrolls by itself (`renderPage`), or as a popup tab;
  a page asks the shell for things through `RP.shell` (`go`, `toast`, `showAlerts`, `alertsChanged`,
  `listChanged`, `popup`). The pages keep the look they had in the frame: `web/pages/common.css` is scoped
  to a page's box (`.pg`), sets back the few shell rules that would reach in, and lays out by the box's own
  width (container queries), as the frame did by its width. The iframe, `/?embed=1`, `web/index.html`,
  `app.js`, `app.css`, `app.py` (Streamlit, `/classic`) and `RIGHTPRICE_UI=classic` are gone; a bookmark of `/classic`
  leads to the app. With users and roles (stage 3) a page offers only what the role may do (`RP.kit.can`), and
  `web/access.js` `PAGE_NEEDS` / `TAB_NEEDS` must name every page (check_server.py checks it, and reads each page's
  calls from `web/pages/*.js` for `PAGE_USES`). The rate master's lists are read afresh for each page and each popup.
  Stage 5's screen parts live in the pages too: the dated yarn rates card on Yarn prices (`RPDated.card`, without its
  form for a role that may not edit rates), "Add as dated yarn rates…" on Bring in prices, and the "rates of" line
  under Create cost's figure; the shell loads `web/dated.js` and `dated.css` (a few of its rules are restated in
  `common.css` so they still win inside a page). Printing Create cost or the pack turns only the printed page light
  (`.pg.paper`), not the shell.
- `check_browser.py` opens every page in Chromium (Playwright) and walks the main paths, stage 5's dated rates, the
  printed type size, and every address for each role (and for a Buyer with each page unticked); it runs in the
  checks job. A crash fails it and keeps the data folder and the servers' logs.
- Lessons that cost time: `replaceChildren` turns arrays and nulls into text (use `fill()` in
  rightcost.js and `RP.kit.fill` in the pages); moving an iframe in the DOM reloads it; numpy numbers break
  JSON responses (convert); edit scripts must match the file's real characters (· — −), not escapes;
  a lost CSS brace silently swallows later rules (`check_server.py` now checks braces).
- Test data for local runs is not in the repository: make a mill sheet with `mill_sheet.COLUMNS` and
  upload it, as the checks do; run the server with a temporary `RIGHTPRICE_DATA` folder so `data/` is
  never touched.

## Earlier handover, 25 November 2026 (superseded)

**The aim of the tool is a better negotiation with the vendor.** Every screen is judged by whether
it helps a fabric buyer walk into a meeting with a mill better prepared.

### Where things stand

- Everything built is merged to `main` (pull requests 1 to 8) and deployed; the last deploy run was
  green. Nothing is waiting to be merged except this handover note.
- Live site: `https://rightprice-bnf2bwbga8bga6eb.indiasouthcentral-01.azurewebsites.net`, behind
  Microsoft sign-in. A build session cannot sign in, so the owner confirms the live site by eye.
  The owner last confirmed it working before pull requests 5 to 8.
- `python check_engine.py` and `python check_server.py` both print ALL OK. The seven V1 qualities
  match to the paisa (Qlty-1 = Rs 181.40).

### What the tool is now

| Part | What it does |
|---|---|
| `engine.py`, `masters.py` | The costing. Unchanged method; the rate master workbook is the source of every rate |
| `server.py` (FastAPI) + `web/` | The screens: hand-built HTML, CSS and JavaScript, no build step, no database |
| `app.py` (Streamlit) | The earlier screens, kept at `/classic` as a fallback |
| `mill_sheet.py` | Reads a mill's price sheet (base price plus upcharges), costs each row, checks the mill's sums |
| `rate_card.py`, `yarn_seed.py` | The mill rate card tables; placeholder yarns for poly cotton and linen |
| `pilot.py`, `calibrate.py` | Should-cost against purchase orders; a calibration draft that is never applied automatically |

Screens: Dashboard (yarn what-if, five panels from own data), Cost a fabric (numbered steps, live
cost, five chart views, yarn what-if, negotiation brief, print), Bulk upload and list (mill sheet or
template, one list with should-cost, gap, money at stake, what to do, mill's sums), Compare, Yarn
prices, Cotton prices, Bring in prices, Rate tables, Mill rate card, Settings, Pilot results.

### Rules that have held throughout

1. Work on a branch and open a pull request. Never push to `main`: every push there redeploys.
2. `data/Rate_Master.xlsx` is the source of truth for rates. Never run `build_masters.py --force`.
   Save a dated backup before any script changes it. **Never change a rate without being asked.**
3. Run `python check_engine.py` and `python check_server.py` after changes; both must print ALL OK (`check_server.py`
   and `check_browser.py` need a test PostgreSQL: `RIGHTPRICE_TEST_DATABASE_URL`, since 1 Dec 2026).
4. A rate with no data behind it gets the Basis "Placeholder" so the app warns.
5. Calibration proposals are drafts for review; nothing from `pilot/Proposed_Rate_Changes.xlsx` is
   applied without the owner's word.
6. Merge when the pull request's "checks" job passes; then confirm the deploy run is green. If the
   live site goes down, revert the merge (or set the Azure app setting `RIGHTPRICE_UI` = `classic`).
7. After building screens, run a cold review ("elephant and goldfish", the project skill `/elephant-goldfish` in `.claude/skills/`): a fresh reviewer that has
   not seen the code uses the running app and reports what would trip up or mislead a buyer. Fix
   what it finds before, or straight after, merging. Eight rounds so far (two on the fixes of the sixth); each found real problems.
8. The live server keeps its own rate master in `/home/rightprice-data`. New tables reach it only
   through `masters.load()` (`_add_missing_tables`), which saves a dated copy first. (So until 27 Nov 2026; since then
   the rate master lives in the database as rate versions: see rule 8 of the current rules.)
9. Report plainly: what was checked, what was not, and anything that did not improve.

### Sixth cold review: the negotiation brief (fixed 25 Nov, pull request 10)

All ten findings were fixed and two further cold reviews were run on the fixes; each found more,
and those were fixed too. What the brief does now:

- **"In line" comes from the fabric type's fit**, not a fixed 5%: the middle half of past purchases
  of that type against should-cost (dashboard panel 1 shows it), kept between 5% and 10% either way.
  Without purchase history, 5% either way. Constants `BAND_MIN`, `BAND_MAX` in `server.py`.
  **The 5% floor and 10% cap are the build session's choice; the owner may want other figures.**
- **Opening figure** for a Push: as far below the top of the range as the quote is above it, never
  below the should-cost, so it moves smoothly with the quote. Aim: the top of the range.
- A placeholder blocks the target only when more than 10% of the price rests on it
  (`PLACEHOLDER_SHARE_LIMIT`); otherwise a caveat says whether it could change the advice.
- Placeholders are never quoted as "not X". Weaving to 3 decimals, margin to 1, each "about".
- Quotes below the range are "a saving, if the specification holds"; more than 30% below is
  "Check the quote first" and counts no saving; a quote of zero is ignored with a warning.
- At stake = printed gap x quantity; negative quantity refused; yarn moves limited to 50%.
- Quantity outside the band the cost uses: "Set the quantity first", with a button, but only when
  the band would change the cost.
- A list row's notes travel into its brief; a list yarn move travels onto the sliders, and the
  brief and headline follow them.
- Comparisons on printed figures; the list total is split by stance and never nets savings off.

Not fixed: the description does not follow a weave change (the title still says "Dobby" after
the weave is changed); the list and panel 1 still scroll sideways on a phone (see "Next to build" 6).

### Negotiation pack (25 Nov, pull request 11)

One printable page (A4 landscape, about 20 rows) for a whole mill sheet, one upload, or the rows
ticked on the list: totals counted on Push and in-line rows only (rows the tool is unsure of shown
apart), "lead with" the money above the usual range, every row with open and aim prices, the mill's
own sums done again (`mill_sheet.own_sums`), questions per row (the whole gap and what would explain
it, a missing volume discount from 2,000 m except on 40s, the second yarn, an unknown finish), and
rows not costed. A row repeating an order is counted once. With a yarn move on the list every figure
follows it. Two cold reviews; the second's last three points (duplicates, uploads, a Push only paise
over its range) were fixed after it and checked by `check_server.py`, not by a third reviewer.

### Right cost (25 Nov, night, pull request 12)

`/rightcost`: every costing in one list page laid out after the company PLM list screens (design
tokens measured at 1366x768), asked for by GP on 25 Nov. Lists the 1,696 purchase-order costings and
the fabric list; "Against Range" is the brief's verdict on today's rates for every row (worked out in
the background, about 20 s, kept until the rate master changes). The "+" opens Cost a fabric in a
popup. Search, filters, saved searches, sort, list and card views, column chooser, selection bar,
detail pages with their own address, Library setup lists, light and dark. Status, Remarks, saved
searches and Library lists are kept in each browser (GP's choice). GP's answers to the questions are
in `docs/QUESTIONS_FOR_GP.md`. Two cold reviews; the second's findings were fixed after it and checked
in the browser by the build session, not by a third reviewer.

Known and left: Cost a fabric calls a purchase-order price a "quote" when one is opened from Right
cost; supplier names are cut short in the purchase-order data itself ("Rajapalayam Mills Limite").

### One shell for every screen (26 Nov, asked by GP)

The app now opens in the shell first built for Right cost, restyled in its own look (forest-green
rail with labelled icons, warm paper background, saffron for the one button to press, Manrope, pill
tabs), deliberately unlike the PLM it was modelled on. Rail: Home (Dashboard | Pilot results), Right
cost, Prices (market prices, rate master and settings, costing and sourcing setup lists). "New cost"
opens a popup with Create cost, Bulk upload, Compare and Negotiation pack as tabs; the list's ⋮ menu
has Download Excel and those four. Light or dark and settings sit under the user icon. The earlier
screens are shown inside the shell in an embedded frame with the shell's palette; a page there that
asks for a costing screen opens the popup instead. `/rightcost` now leads to `/#rightcost`.

### Mill cost sheets (26 Nov, pull request 16)

Prices > Mill cost sheets. A mill fills one row per fabric in the template (its yarn, sizing, weaving,
dyeing and finishing rates, wastage, overhead, margin and price). Each row is set beside the rate
master with each rate's basis, and the should-cost is worked again on the mill's own figures against
its price. Where the figures differ from the rate master, a draft change is made (the median of the
mills' figures for that rate, with the sheets behind it). Nothing changes until GP ticks drafts and
presses Apply (asked twice); the rate master is copied with the date first, and the new rate's Basis
names the mills. A wastage, overhead or margin for a route and weave the rate master has no row for
adds that row (today such fabrics fall back to the placeholder Default row). `costsheet.py`.

### Negotiation tracker (26 Nov)

GP asked on 26 Nov for five builds in order: the negotiation tracker, a supplier page, quote alerts, email
drafting with the Claude API, and an MCP server so an AI assistant can use RightPrice.

The tracker: on each fabric's Negotiation tab in Right cost, record each step (the mill's quote, our
counter, a revised quote, the agreed price) with date and note. It shows where it stands, what was won
against the first quote (per metre and on the metres), and where the price ended against should-cost.
A "Negotiation" column in Right cost, and a "Won in negotiation" panel on the Dashboard by mill. Kept on
the server (`negotiations.json` beside the rate master), so everyone sees the same steps.

### Waiting on the owner

1. Real yarn rates for poly cotton and linen (six placeholders are in the yarn master).
2. A current quote for Amsler 24s yarn, to settle why yarn-dyed plain is over-costed by 10%.
3. A decision on the calibration draft (order size below 1,000 m +5.5 points on top of the card's
   bands; piece-dyed twill Rs 0.18 to 0.25 a pick; piece-dyed satin Rs 0.22 to 0.29; printing
   Rs 390 to 410 a kilo).
4. Print method for printed fabrics, and a mill cost sheet for one print.
5. The Scribd fabric costing document as pasted text or a PDF (the site could not be opened).
6. Mill cost sheets for real wastage, overhead and margin (GP will send them, 25 Nov): 67% of the
   purchase-order costings are "ask break-up" mostly because those rates are placeholders.
7. Price sheets from mills other than Arvind: `mill_sheet.py` checks sums against Arvind's
   Rs 0.60 an end and Rs 0.90 a pick.

### Next to build, in the owner's order unless told otherwise

1. Done 25 Nov: the ten findings of the sixth cold review (pull request 10).
2. Done 25 Nov: the negotiation pack (pull request 11).
3. Done 25 Nov (pull request 13): mill sheet rows in poly cotton and linen are read (on the
   placeholder yarns, and said so); the per-end, per-pick and C2FO figures are per mill in the rate
   master sheet `Mill_Sheet_Terms` (Arvind's from the card; a sheet from a mill not in it is checked on
   its additions only, and says so). Base price stays per row: it is on each row of the mill's sheet.
4. Date the yarn rates, so an order is costed on the rates of its month and panel 3 of the
   dashboard can show fabric cost by year.
5. The 265 purchase-order fabrics still not costed (two yarns in one direction).
6. Should-cost pinned beside the fabric code on a phone in the list.

### Where the tool is weak (do not push a vendor on these)

- Yarn-dyed plain in Amsler or slub yarn: over-costed by about 10%.
- Printed twill and plain: over-costed by 7% and 22%. Yarn-dyed jacquard: under-costed by 47%.
- Poly cotton and linen: placeholder yarn rates and cotton's process rates.
- 48 placeholder rates, mostly finishes.
- Overall fit on 1,696 purchases: median gap 1.0%; 31% / 54% / 79% within 5% / 10% / 20%.

## Summary before the handover

Version 1 is built, calibrated once against purchase orders, and running. The mill rate card is
built in as optional upcharges. It is not yet inside the 3–5% accuracy target.

## Decisions taken

| Decision | Choice |
|---|---|
| Price basis | SAP net price is ex-mill, so the should-cost stops at the mill gate (no freight) |
| Weft method | Corrected: wastage on reed space, plus 4% finishing shrinkage |
| Inputs | Every cost driver is a drop-down; only EPI, PPI, width and reed space are typed |
| Input routes | One fabric on screen, or many through an Excel upload with the same lists |
| Output | Rs per metre and Rs per kg, with buckets and second-level lines |
| Scope of version 1 | 100% cotton woven, rupee purchases per metre |
| Yarn master in the V1 workbook | Left untouched. The tool has its own copy in `data/Rate_Master.xlsx` |
| Platform | Streamlit until 24 Nov 2026; from then a hand-built front end over the same engine, still no database |
| Yarn price intake | Excel/CSV, PDF, image, web link or API, all ending in a review table |

## What is built

- Costing engine that reproduces all seven V1 qualities exactly (Qlty-1 = Rs 181.40/m).
- Seven-screen app, bulk upload template, cost sheet download.
- Rate master with 20 sheets; every rate carries its basis. 48 are placeholders, six of them the new blend yarns.
- PLM link: 19,669 of 19,770 purchase-order material codes have specs.
- Content grouping: 8,446 blend spellings folded into 17 groups; stretch tracked separately.
- 68 PLM woven weave types mapped to 7 weave groups.
- Pilot, calibration draft with a held-back test, and an apply step with backup.

## Data in hand

| Source | Size | What it gave |
|---|---|---|
| Purchase orders, 1 Aug–23 Nov 2026 | 32,322 lines | 4,495 priced rupee-per-metre bulk fabrics |
| PLM fabric code list | 418,877 codes | Blend, dye method, weave, EPI, PPI, counts, width, finish |
| Master data workbook | 8,446 blends, 60 weaves | Lists for grouping |
| V1 workbook | 7 qualities, 24 yarns | Method, yarn master, reference rates |
| Ichalkaranji circular, 21 Nov 2026 | 15 pages | Market yarn rates |
| Sourcing platform yarn file | 2022–Jun 2026 | Shankar-6 cotton history |
| Published accounts, 7 suppliers | FY 2025-26 | Material, employee, power, margin as % of sales |

## Pilot result, first calibration (23 Nov, before the rate card)

Funnel: 4,495 priced fabrics → 4,465 woven → 2,037 100% cotton → 1,582 costed.

| | Before calibration | After calibration |
|---|---|---|
| Median PO price above should-cost | 7.5% | −0.5% |
| Within 5% | 20% | 28% |
| Within 10% | 40% | 48% |
| Within 20% | 69% | 79% |

Held-back third only (the fair test): median gap 7.9% → −1.5%, within 10% 38% → 47%.

Applied on 23 Nov 2026 (backup: `data/Rate_Master before calibration 20261123-2154.xlsx`):

- Order size: 3,000 m and above +0; 1,000 to 3,000 m +2 points of overhead; below 1,000 m +9 points.
- Weaving, piece-dyed plain: Rs 0.15 → 0.39 per pick. **Uncertain**: the same gap closes with piece
  dyeing at Rs 233/kg instead of Rs 160. A mill cost sheet for a piece-dyed poplin would settle it.
- Weaving, piece-dyed dobby: Rs 0.28 → 0.55 per pick.
- Printing: Rs 180 → 390 per kg greige.
- Confirmed unchanged: yarn-dyed dobby 0.45, twill 0.32, oxford 0.32; piece-dyed twill 0.18, satin 0.22.

Fit by type after calibration (median gap, share within 10%): yarn-dyed twill −0.2%, 70%;
printed satin 0.1%, 75%; piece-dyed plain 0.2%, 67%; yarn-dyed dobby −1.7%, 47%;
yarn-dyed oxford −2.7%, 46%; piece-dyed satin 3.1%, 57%; piece-dyed twill 4.3%, 52%.

## Known gaps

1. **Yarn-dyed plain is over-costed**, by 14% before the rate card and 10% after (220 fabrics, mostly
   Amsler and slub). The undyed-weft explanation does not hold: checks are over-costed as much as stripes.
2. **Printed twill and plain are over-costed** (−7% and −22%) on the rate per kg. The card's rotary
   and digital charges are optional and do not fix it. See "What did not improve".
3. **Yarn-dyed jacquard is under-costed by 42%**; too few fabrics to set a rate.
4. **Fabrics in 2/100 yarn are bought at about double the should-cost** (23 fabrics); the spec is
   probably missing a premium cotton or finish.
5. **Rajapalayam sits 8% below should-cost** across 289 fabrics while Arvind, NSL and Vardhman are within 4%.
   Mill tier is still set to zero.
6. **48 placeholder rates remain**, mostly finishes; six are the poly cotton and linen yarns added on 24 Nov. Four yarn rates are placeholders: Cotton 20S and
   Slub 20S, 24S, 30S.
7. **44 fabrics have a finish the tool does not recognise** (303 at the start) and are costed as Normal.
8. **265 cotton fabrics are not costed** because one direction mixes yarns ("40s + 40s melange") or
   the count cannot be read. 328 before the count fix of 24 Nov.
9. **2,428 woven fabrics are blends** and outside version 1. Largest groups by purchase-order codes:
   polyester viscose 2,866, cotton with stretch 1,206, CVC 1,163.
10. **Dollar purchases, per-kg purchases and knits** are not covered.
11. **Cotton price history stops at 24 June 2026.**
12. **Pictures are not read automatically** in the price intake; rates are typed beside the image.
13. **Yarn rates are one date.** Orders span August to November, costed on November rates. (Stage 5: dated yarn rates can now be entered and orders are costed on their month where one exists; none exists yet for August to November 2026.)

## Mill rate card, built in 24 Nov 2026

The card is in [docs/Mill_Rate_Card.md](docs/Mill_Rate_Card.md), with a table of how each section is used.
Two things about it are unconfirmed: which mill it is from, and that its per-end and per-pick
figures are the price change for one extra end or pick.

### What changed

- New drop-downs, on screen and in the bulk upload template: Print method, Dobby shafts, Top beam,
  Weft (yarn dyed), Rate card quantity. Finishes carry the card's Rs per metre.
- New rate master sheets: `Print_Methods`, `Dobby_Charges`, `Weft_Options`, `Quantity_Terms`; a new
  column in `Finishing_Rates`; one new row in `Settings`. Added by `python rate_card.py`.
  Backup: `data/Rate_Master before rate card 20261124-0914.xlsx`.
- **Printing keeps the calibrated Rs 390 per kg by default.** Print method is optional: only when
  Rotary or Digital is chosen does the card's Rs per metre take the place of the per-kg rate, and
  the cloth then carries preparation at the RFD rate (Rs 60 per kg, a placeholder). A first version
  made rotary the default; that under-costed every print by 10% to 35% and was withdrawn.
- Every card item is added to the price and not marked up. Each is its own second-level line in a new
  bucket, "Upcharges and quantity terms".
- Defaults charge nothing. `check_engine.py` prints ALL OK: the seven V1 qualities match to the paisa,
  and 22 further checks confirm each card item adds what the card says.
- Order size and the card's quantity terms are reconciled by using one or the other, never both
  (see "Quantity" below).
- The live server keeps its own rate master. The app adds the rate card tables to it the first time
  it opens after the merge, after saving a dated backup beside it; every rate on the server,
  including the printing rate, is kept. Tested against a copy of the pre-rate-card master with one
  edited rate.

### What the pilot could and could not set from PLM

| Input | Set from data? | How |
|---|---|---|
| Finish | Yes | PLM finish name. Unrecognised finishes fell from 303 to 66 |
| Rate card quantity | Yes | Metres of the fabric code across all orders, 1 Aug to 23 Nov. Not the size of one order, and split deliveries cannot be told apart |
| Weft (yarn dyed) | Partly | 357 checks and horizontal stripes: dyed. 5 chambrays: undyed, by definition. **560 stripes, solids and textures: PLM does not say; left as dyed** |
| Print method | **No** | Not in PLM. None is set, so all 219 prints stay on the printing rate per kg |
| Dobby shafts, top beam | **No** | Not in PLM. All 394 dobbies left at no charge |

### Results

1,582 fabrics, held-back third 517. Gap is purchase price above should-cost.

| | Before | After |
|---|---|---|
| All: median gap | −0.5% | 1.5% |
| All: within 5% / 10% / 20% | 28% / 48% / 79% | 30% / 53% / 79% |
| Held-back: median gap | −1.5% | 0.7% |
| Held-back: within 5% / 10% / 20% | 27% / 47% / 78% | 27% / 51% / 77% |

The known over-costed groups:

| Type | Fabrics | Median gap before → after | Within 5% | Within 10% | Within 20% |
|---|---|---|---|---|---|
| Yarn-dyed plain | 220 | −13.9% → −10.4% | 7% → 14% | 19% → 38% | 86% → 90% |
| Yarn-dyed plain, held-back | 71 | −13.9% → −10.4% | 6% → 16% | 20% → 35% | 86% → 90% |
| Printed twill | 64 | −6.1% → −7.0% | 0% → 0% | 9% → 13% | 50% → 53% |
| Printed twill, held-back | 20 | −10.4% → −10.5% | 0% → 0% | 5% → 5% | 55% → 55% |
| Printed plain | 23 | −22.3% → −22.3% | 39% → 26% | 39% → 39% | 43% → 43% |
| Printed plain, held-back | 10 | −25.6% → −25.0% | 20% → 10% | 20% → 20% | 30% → 30% |

Other types, all fabrics, median gap and share within 10%: yarn-dyed dobby −1.7% → 1.4%, 47% → 58%;
yarn-dyed twill −0.2% → 3.1%, 70% → 70%; yarn-dyed oxford −2.6% → −0.7%, 46% → 39%;
piece-dyed plain 0.2% → 2.0%, 67% → 72%; piece-dyed twill 4.3% → 5.2%, 52% → 52%;
piece-dyed satin 3.1% → 5.1%, 57% → 57%; printed satin 0.1% → 0.1%, 75% → 70%.

Step by step (sheet "Rate card steps" in `pilot/Pilot_Results.xlsx`), all fabrics:

| Inputs | Median gap | Within 10% | Within 20% |
|---|---|---|---|
| Before | −0.5% | 48% | 79% |
| Finishes from the card | −0.5% | 50% | 80% |
| ...and weft from the PLM pattern | −0.5% | 50% | 80% |
| ...and rate card quantity in place of slabs (the result) | 1.5% | 53% | 79% |
| What if every print were rotary | 3.1% | 49% | 72% |
| What if every print were digital | 2.3% | 50% | 79% |
| What if weft were undyed wherever PLM does not say | 3.5% | 52% | 75% |

### What did not improve

1. **Printed twill and plain are still over-costed** (−7% and −22%), as before the rate card. The
   card's print charges are not the fix as they stand: with every print on rotary all print types
   become under-costed by 10% to 35% (twill 27%, satin 35%), and with every print on digital twill
   fits (3.2%) but satin does not. Either the cloth under a print is costed too low when the card's
   method is used (preparation is a Rs 60 per kg placeholder), or these prints are priced above the card.
2. **Yarn-dyed plain is still over-costed by 10%.** The weft input did almost nothing, because the
   over-costing is the same on checks, where the weft is certainly dyed, as on stripes. Of the 220
   fabrics, 175 are Amsler 24s or slub 24s from two mills. The gain that did come was from quantity
   bands and finishes. The Amsler and slub yarn rates, and the higher wastage, overhead and margin
   given to yarn-dyed plain (5%, 5%, 8% against 3%, 4%, 7% for twill), are the next places to look.
3. **Yarn-dyed oxford** within 10% fell from 46% to 39% although its median improved.
4. **Yarn-dyed twill** median moved from −0.2% to 3.1% and its share within 5% fell from 46% to 35%.
5. **The whole level moved up about 2 points** because the card's quantity terms price a mid-size
   order lower than the slabs did. The weaving rates were calibrated with the slabs in place.

### Quantity: how order size and the card are reconciled

The order size slabs (+9 points below 1,000 m, +2 from 1,000 to 3,000 m) were measured from purchase
orders before the card. They already hold whatever small-lot premium and volume discount the mills
gave, so adding the card's terms on top would count quantity twice.

- **Now:** one or the other. When a rate card quantity band is chosen, the order size slab is not
  charged (Settings: "Order size slabs with rate card quantity" = Replaced). The pilot uses the card
  wherever it has a figure and the slab elsewhere (yarn dyed below 500 m, prints and piece dyed below
  1,000 m, where the card takes no orders).
- **Proposed, in the draft, not applied:** keep the card's bands and re-set the slabs to what the
  card leaves unexplained, then switch the setting to Added. `calibrate.py` measures that remainder
  as 0 points from 1,000 to 3,000 m (the card's discounts explain it) and 7 points below 1,000 m
  (small orders cost more than the card says).

### Calibration draft (`pilot/Proposed_Rate_Changes.xlsx`), not applied

- Order size, added to the card's bands: below 1,000 m +7 points; 1,000 to 3,000 m +0; 3,000 m and above +0.
- Weaving, piece-dyed twill: Rs 0.18 → 0.25 per pick. Piece-dyed satin: Rs 0.22 → 0.29.
- Printing: Rs 390 → 395 per kg, in effect no change.
- No change proposed for yarn-dyed plain: closing the gap through weaving would need Rs 0.04 per pick.
- Held-back third with the draft: median 0.7% → −1.6%, within 5% / 10% / 20% 27% / 51% / 77% → 29% / 51% / 78%.

## Open

1. Print method for the 219 prints, and a mill cost sheet for one print, before Rotary or Digital
   is used as a matter of course.
2. Whether stripes and solids are woven with an undyed weft: 560 fabrics.
3. Dobby shaft counts and top beam: not in PLM. The yarn-dyed dobby weaving rate (Rs 0.45 against
   0.32 for twill) may already hold part of the shaft charge.
4. Settled 25 Nov: the card is Arvind's, and per-end and per-pick are the price change for one end or pick.
5. Whether a combination finish is the sum of its parts (six placeholder rows).
6. 66 finishes still not recognised: Others 17, ETI Clat 14, ETI + Baby Skin 9, Stain Repellent 8.
7. "Not applicable for 40s quality" is read as warp and weft both 40s single.
8. The draft above awaits a decision.

## Pilot coverage, 24 Nov 2026 (after the rate card)

Three changes to how `pilot.py` reads PLM, none to any rate:

- **Yarn counts written "40/1", "(40/1)", "30/1s", "60comp" are now read.** A corrupted character in
  the script had been dropping every "40/1" fabric.
- **Dye method "Solid" with a solid pattern is read as piece dyed** (50 fabrics), as the mill rate
  card words it. This is an assumption. "Solid" with a print pattern (6) is still left out.
- **ETI Clat, ETI + Baby Skin and ETI + Silver Nano are costed as ETI.** Unrecognised finishes: 66 → 44.

Fabrics costed rose from 1,582 to 1,696. The 114 new fabrics had no part in any calibration, and
they fit better than the rest: median gap −1.8%, 54% within 5%, 70% within 10%, 91% within 20%.

| | 1,582 fabrics | 1,696 fabrics |
|---|---|---|
| All: median gap | 1.5% | 1.0% |
| All: within 5% / 10% / 20% | 30% / 53% / 79% | 31% / 54% / 79% |
| Held-back third: median gap | 0.7% | −0.4% |
| Held-back third: within 5% / 10% / 20% | 27% / 51% / 77% | 28% / 52% / 78% |

Still not costed: 265 with a yarn count the tool cannot read (mostly two yarns in one direction,
"40s + 40s melange"), 53 with no plausible width, 15 with no EPI or PPI, 8 with an unmapped dye method.

Calibration draft, rerun, not applied: order size below 1,000 m +5.5 points on top of the card's
bands (was +7); piece-dyed twill Rs 0.18 → 0.25 per pick and satin 0.22 → 0.29 as before; printing
Rs 390 → 410 per kg. Held-back third with the draft: median −1.6%, within 5% / 10% / 20% 30% / 54% / 79%.

### Yarn-dyed plain: what would close the 10% gap

223 fabrics, 175 of them Amsler 24s or slub 24s, from Arvind (−9.8%) and Rajapalayam (−12.3%).
Three what-ifs, each on its own, nothing applied:

| What if | Median gap | Within 10% |
|---|---|---|
| As it stands | −10.4% | 39% |
| Yarn-dyed plain given twill's wastage, overhead and margin (3%, 4%, 7% in place of 5%, 5%, 8%) | −6.1% | 78% |
| Amsler and slub 24s priced as plain 24s (Rs 315 in place of 372) | −2.7% | 77% |
| Both | 1.9% | 77% |
| Weaving at Rs 0.20 per pick in place of 0.32 | −6.2% | 77% |

With everything else held, the purchase prices imply an Amsler or slub 24s yarn rate of about
Rs 298 per kg (middle half Rs 285 to 316), against Rs 372 in the yarn master. The purchase data
cannot tell these explanations apart: each one alone lifts the share within 10% to about 78%. A
current quote for Amsler 24s yarn would settle it, and it is the cheapest thing to get.

## New front end (started 24 Nov 2026)

The "no new web stack" rule was lifted by decision on 24 Nov 2026. The costing engine, the rate
master and every rate are untouched; only the screens changed.

**Stage 1, built:**

- `server.py` (FastAPI) serves a hand-built front end in `web/`, styled after the FarmTicker site:
  dark navy with a green accent, plus a light version, switched in the header.
- Left panel grouped under Costing, Prices, Rates, Analysis; each page has its own address
  (`#cost`, `#rates/Weaving_Rates`, and so on).
- Cost a fabric: live costing as choices change, and a waterfall from yarn to the final price with
  a switch between cost groups and every sub-cost. A group opens into its sub-costs on a click.
- Dashboard cards, header search, phone layout, bulk upload, read-only prices, rate tables, mill
  rate card, settings and pilot results.
- The earlier Streamlit screens run beside it at `/classic`, so rates can still be edited.
- `check_server.py` confirms the server returns the engine's numbers (Qlty-1 = Rs 181.40).
- Reviewed cold by a separate reviewer that saw only the running screens (the "elephant and
  goldfish" method); its findings and what was done about each are in the pull request.

**Stage 1 is live** (confirmed on the Azure site, 24 Nov 2026).

**Stage 2, built and merged 24 Nov 2026:**

- Every rate table, the mill rate card tables, the yarn master, the market reference and the
  settings are edited in place. The server refuses text in a number column, a duplicate key, and
  any change after which the example fabric can no longer be costed. The first change of each day
  keeps `Rate_Master backup <date>.xlsx` beside the rate master.
- Cotton prices can be added. "Bring in prices" rebuilds the yarn price intake: Excel, CSV, PDF,
  picture, web page or price service, ending in a review table.
- `/classic` is kept as a fallback only.

**Cost a fabric, redesigned 24 Nov 2026:**

- Numbered steps on the left: fabric content, how it is coloured, yarn, dyeing, weave and
  construction, finish, name and compare. Each step shows only what the earlier choices call for:
  yarn dyeing shades for yarn dyed, a piece shade for piece dyed, a print method for printed,
  nothing for bleached. Finished steps fold to a one-line summary. The cost is on the right and
  updates as choices change; on a desktop the page fits one screen.
- Chart views: bars (the default, one bar per group from zero), waterfall, pie, treemap and line,
  each by cost group or by every sub-cost.
- Fabric content is 100% cotton, poly cotton or linen and filters the yarn list. It is not a cost
  driver in the engine.

**Poly cotton and linen are provisional.** Six yarn rates were added as placeholders
(`yarn_seed.py`): poly cotton 65/35 30s, 40s, 45s at Rs 215, 235, 245 per kg; linen 25, 40, 60 lea at
Rs 750, 900, 1,200. They are guesses, not market figures. Weaving, sizing, dyeing and finishing
rates for those fabrics are the ones measured on 100% cotton. None of this has been checked against
a purchase price.

**Added 24 Nov 2026, evening:**

- A saved costing keeps the choices behind it. From the dashboard it can be opened again in Cost a
  fabric, where it is re-costed on the rates of the day, or deleted.
- The cost view warns when what was typed looks like a slip: width outside 30 to 130 inches, EPI or
  PPI outside 20 to 400, reed space narrower than the cloth or more than 35% wider, weight outside
  40 to 600 g/m2. The cost is still shown.
- `.github/workflows/checks.yml` runs `check_engine.py`, `check_server.py` and a parse of the front
  end script on every pull request. It deploys nothing.

**Room on the screen, and use from a phone (24 Nov 2026, night):**

- The left panel folds to a strip of icons and opens when the pointer or the keyboard reaches it. A
  pin keeps it open. The header and headings are compact. Both are switches under Settings >
  Display and are remembered per device. Pages use the full width.
- On Cost a fabric the heading row is gone; "New fabric" and "Load the example" sit at the top of
  the steps. The example now fits one screen at 1440x900 with nothing scrolled.
- Bars and pie list costs largest first, with a switch back to the order the price is built in.
  Waterfall and line always keep the build order.
- The site can be added to a phone's home screen (web app manifest and icons) and then opens full
  screen from its own icon. It still needs the internet and the sign-in; nothing is kept offline.
- After a deploy the browser now fetches the new screens by itself; no hard refresh.

**Four additions asked for on 24 Nov 2026 (night):**

- **Count systems.** In the yarn step a count can be typed in Ne, Nm, tex, denier, linen lea or
  worsted count. It changes the weight of yarn in the cloth; the rate per kg stays the yarn's. The
  bulk template has the same three columns. This is a typed input beyond EPI, PPI, width and reed
  space, added on request.
- **Compare**, a page of its own under Costing: two saved costings (or the fabric open on Cost a
  fabric) side by side on today's rates, with every group and sub-cost, the difference, a sentence
  naming the three largest differences, and the choices that differ.
- **What has moved.** A saved costing keeps its cost and the rates it used. Opened again, it shows
  what it cost then, what it costs now, and each rate that changed.
- **Print.** A Print button lays the result out for paper or PDF: light colours, inputs and menus
  left off, every table opened, dated.

The four additions had their own cold review after they went live; seven problems were found and
fixed the same night. The ones that could have misled a buyer: Compare kept showing the previous
pair when the same costing was chosen on both sides; a typed count showed nowhere near the price;
changing the count system re-read "40" as 40 tex; and Compare's number columns were off-screen on a
phone. Compare now also warns when the two costings are different fabrics, and shows the two quotes
on their own rows.

**Dashboard, fabric list and yarn what-if (25 Nov 2026):**

- **The mill rate card is Arvind's, and the reading of it is confirmed.** The price sheet sent on
  25 Nov ("AS Sweetan": Allen Solly orders with an Arvind reference) prices 40s yarn-dyed twill at a
  base of Rs 164 for 122 x 76, plus Rs 0.60 for each extra end and Rs 0.90 for each extra pick. That
  is the card's section 1, read as the price change for one end or pick. The sheet also shows no
  volume discount on 40s quality at 2,255 to 3,244 m, as the card says.
- **Bulk upload takes a mill's price sheet as it comes** (41 headings, `mill_sheet.py`), as well as
  the RightPrice template. Each row is turned into the tool's choices and costed. On the six rows
  sent, the mill's price is 4.8% to 7.0% above should-cost.
- **One fabric list** replaces saved costings. It sits under Bulk upload, in the mill sheet's
  headings, with should-cost, the mill's price, the gap, and a check that the mill's own sums add up
  (base plus upcharges equals price; upcharge equals difference times the rate; quantity terms;
  C2FO). Rows are ticked to open, compare (two) or remove; the header box selects every row shown.
  "Add to list" on Cost a fabric adds one fabric; opening a row and pressing "Update in list" changes
  it in place. Compare and "what has moved" now work from the list.
- **NYD rows are not guessed.** They are listed with the reason and costed once opened and given a
  route.
- **Yarn what-if.** On Cost a fabric, two sliders move the warp and weft yarn rate and show the new
  price. On the list, a yarn and a percentage re-cost every row. On the dashboard, the same for the
  reference fabric and the list average. Nothing is saved and no rate changes. The cost view also
  states the rupees per metre for each Rs 10 a kilo on warp and weft.
- **Dashboard rebuilt from own data**: (1) price paid and should-cost by fabric type, (2) share of
  each cost group by route, (3) cotton price by year 2022 to 2026, (4) nine questions to ask before a
  negotiation, answered with the buyer's own figures, (5) supplier cost ratios and each supplier's
  gap to should-cost. Saved-costing cards are gone.
- **Not used:** the figures on the web page sent as a reference (a software vendor's article, in
  dollars, unsourced: 100% cotton at $5.40 a metre, more than double the prices paid here). Its three
  panel ideas and its question list were the pattern; the numbers are the buyer's own.
- **Panel 3 is cotton only.** Yarn rates in the tool are of one date, so a fabric cost per metre for
  earlier years cannot be drawn. Dating the yarn rates (next steps) would allow it.
- **Left panel:** the name at the top no longer scrolls out of view in a short window.

**The aim of the tool is a better negotiation with the vendor** (stated 25 Nov 2026). Added for that:

- **A negotiation brief** on Cost a fabric whenever a quote is entered, and one word per row in the
  list (Push, Fair, Below, Ask break-up). It gives the price to open at (the should-cost), the level
  up to which the difference is within the tool's 5% margin of error, and what would have to be true
  for the quote to be right: the yarn rate, the weaving rate per pick, or the mill's margin that
  alone would close the gap. With an order quantity it gives the money at stake.
- **No target where the tool is weak.** If placeholder rates are used, or the tool fits fewer than
  half of past purchases of that fabric type within 10% (or its middle gap is over 6%), the brief
  says to ask for the break-up first and gives the reason. The same rule decides colour everywhere:
  a gap on such a group is marked "tool unsure", never red or green.
- **Money at stake in the list**: gap per metre times order quantity for each row, a total for the
  sheet, and "most at stake first".

A fifth cold review covered the dashboard and the list; fourteen findings, all acted on. The ones
that could have misled a buyer: a yarn move changed the should-cost but left the old gap on screen;
panel 1 showed a gap that did not follow from the two prices beside it (now all three are averages
over the metres bought); green and red sat on fabric types where the tool is known to be weak; a
should-cost carried a small-lot upcharge the mill's sheet did not charge; and the same sheet could
be uploaded twice.

`PER_END`, `PER_PICK` and the C2FO factor in `mill_sheet.py` are the card's figures, used only to
check a mill's sheet. They are not costing rates and are not in the rate master.

**Read but not built: `inputs/Fabric Costing_Final.xlsx`** (the earlier prototype, sent again on
24 Nov). Its rates are placeholders (most cells are 1 or 10), so only its logic is of use. What it
has that RightPrice does not:

| In the workbook | In RightPrice today | Worth building? |
|---|---|---|
| Yarn price from a fibre blend (% of each fibre x fibre price) plus spinning stages | Yarn rate looked up per yarn | Only if fibre prices are tracked; a bought-yarn rate is firmer |
| Count systems: Ne, Nm, Tex, Denier, Worsted, Lea | Built 24 Nov: all six can be typed | Done |
| Weaving cost from the loom: speed x weave speed factor x efficiency, against loom cost per hour | A rate per pick by weave and route, calibrated on purchase orders | As a cross-check beside the calibrated rate, once real loom costs per hour are known |
| Shaft count as a multiplier on weaving | Rate card shaft charge in Rs per metre | Already covered |
| Sizing as pick-up % x size cost per kg | A rate per kg of warp | Same result; no change needed |
| Process loss % on dyeing and on finishing separately | One process wastage % | Not without data |
| Overheads as named lines (electricity, rent, utilities, maintenance), packing, shipping, marketing | One overhead % and one margin % | Not for an ex-mill should-cost |
| GSM = (EPI / warp count + PPI / weft count) x 25.64 | Weight worked out from the yarn in the cloth | Same idea; the tool's is the fuller version |
| Minimum order quantity noted, not calculated | Order size slabs and rate card quantity bands | Already covered |

The Scribd document linked from that workbook could not be opened from the build session.

**Open on the front end:**

1. Real yarn rates for poly cotton and linen, and process rates for those fabrics.
2. The web page and price service routes of the intake were not tried against a real site.
3. Several people editing rates at the same moment: the last save wins.

## Next steps, in order

1. Done 24 Nov: rate card built in as upcharges; `pilot.py` and `calibrate.py` rerun.
2. Done 24 Nov: weft dyed or undyed input. PLM cannot fill it for stripes and solids.
3. Settle the print method and the cost of the cloth under a print.
4. Check the Amsler and slub 24s yarn rates and the yarn-dyed plain defaults.
5. Map the 66 unrecognised finishes and the "Solid" dye method.
6. Get one or two mill cost sheets (a piece-dyed poplin first) to settle weaving against dyeing.
7. Set mill tier adjustments from the by-supplier gaps.
8. Extend to cotton with stretch, then polyester viscose: yarn rates for blends are the main need.
9. Date the yarn rates so an order is costed on the rates of its month.
10. Dollar purchases and knits.

## Earlier roadmap

1. Calibration set (PO price + spec) — done through PLM.
2. Price basis — confirmed ex-mill.
3. Rate masters — built; partly calibrated.
4. Batch calculator — built (bulk upload, `pilot.py`).
5. Calibrate to within 3–5% — first pass done, not yet at target.
6. Flag gaps by supplier — first view in `pilot/Pilot_Results.xlsx`.
7. Put it in the sourcing platform — not started.
