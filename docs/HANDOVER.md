# Handover for the next build session

Written 4 December 2026, updated 10 December 2026 (`main` at f927ddb). Read [CLAUDE.md](../CLAUDE.md) first (GP's
standing instructions), then this file, then
[PROGRESS.md](../PROGRESS.md) (what is live, GP's open decisions, the nine rules) and [BLOCKS.md](BLOCKS.md).

## Who and what

- **GP** owns RightPrice and is a fabric buyer. He uses it to know the fair ex-mill price (Rs/m) of woven fabric and to
  negotiate with mills.
- **How he wants to work:**
  - Act as a senior engineer: a strong foundation and no rework.
  - Ask his decisions as select-an-option questions.
  - Keep his desktop side panel as it is. Phone behaviour, menu entries and the phone bottom bar may change.
  - Report in plain words.
- **Security he has asked for:**
  - Never paste secrets in chat.
  - Never commit his purchase, PLM or quote data or real mill names; checks use made-up data (`checks/fixtures/made_up.py`).
  - On the live site use read-only assistant tools unless he asks.
  - Never change the seed database `rp_seed`. Copy it with `CREATE DATABASE x TEMPLATE rp_seed` and drop the copy after.

## State: everything built is merged and live (7 Dec 2026)

- **Look v2 live (10 Dec 2026, PR 86, build 4c9a145):**
  - Background: GP asked for a UI/UX review, then approved all six packages.
  - What changed:
    - one type scale (title 24/600, body 14, 15 on a phone; no 800 weight; nothing under 12 px);
    - the side panel flush at 48 px, opening after a 180 ms pause, with the page starting at 72 px;
    - the phone bar's safe area and a 44 px centre;
    - one line under each title, with the rest behind the ⓘ;
    - one page frame and left edge, and no card inside a card;
    - Purchases on one tab row;
    - Freight as a read table with an Edit form per row.
  - Each page with no style file of its own got one.
  - How it was built: step 1 (shared files) and four page groups ran in parallel, then a frame pass.
  - The cold code review found no figure changed.
  - CI lesson: the 14 px body font cut two narrow columns on GitHub's runner (Gap % and Suppliers' Not costed), so they were widened.
  - Left for later: small phone buttons 35-41 px wide; the rate card's "Last saved" line wraps; Create cost checks has some 13 px text; Fab group has no style file.
- **Improvement round live (10 Dec 2026, PR 85, build ff0f357):** GP picked five areas from the 34-item improvement
  list and waived further input. Seven tracks, each with a cold review:
  - rate saves refuse a stale version (409);
  - one India clock (foundation/clock.py; RP.kit.day/when);
  - costing lookups kept (Qlty-1 10 ms to 0.2 ms);
  - a DB connection pool (RIGHTPRICE_DB_POOL, default 4);
  - lighter pages (gzip, content-stamped files);
  - Bulk upload imports only passed rows (failed rows downloadable, migration 170);
  - steadier checks (rate put-back guard, forecast server job, rebalanced shards, deploy cache).

  Live check: deep health OK, 0 errors, brain 78 s. The builders' choices were reported to GP. Open question: refuse a
  rate save only when the same table changed? Lesson: two CI failures were a What-if check racing a re-render, and a
  client export text changed by the date work while the server file kept ISO.
- PR 70 merged: Fab library, Purchase lines and Suppliers use Right cost's table (WFX toolbar, item column header,
  Columns panel), each page with its own data; per-page checks; CLAUDE.md.
- PR 72 merged and live (7 Dec 2026): Fab groups, the Negotiation desk and Uploads on Right cost's table; the
  one-block-per-page split ([PAGES.md](PAGES.md)); like search as you type, exact search on Enter; "Showing X of Y
  records"; stale saved filters dropped silently, built-in views never pruned. Live deep health OK.
- GP's answers on the builders' choices (7 Dec 2026): access.js stays in FE-Shell; the number helpers (paisa, isFirm,
  rsShort, lakh) live once in FE-Kit; each Right cost page has its own style file (calculator.css and nego.css cut per
  page; rules several pages use stay in rightcost-shared.css). Done in PR 74.
- Questions for GP from PR 74 (ask when GP is back): bandPill (in supplier-page.js, used by two other pages) to FE-Kit?
  home-money.js `money` and plan.js `lakhs` are near-copies of `lakh` (differ only on a tiny negative): use FE-Kit's?
  `.rpt .crow .ck` (phone cards of every table page) to FE-Kit's table style? Unused rules `.calc-risebox`, `.upl-list`:
  delete? `checks/fablib_browser.py` uses Playwright `drag_and_drop`, which can pick the wrong row in a scrolling
  Columns list (fixed for Fab groups only).
- First fast deploy confirmed (about 5 minutes); live deep health OK, 24 migrations, 129 tools.
- History rewrite done and force-pushed (PROGRESS.md, open decision 5). Only `main` remains; old clones must be replaced.
- Sign-in: setup A, guest invites (GP, 7 Dec 2026).
- "Protect main" ruleset is Active (pull request + green `checks`, no force push or deletion, admin bypass). A
  history rewrite needs it paused first.
- **One block per page (GP, 7 Dec 2026):** the front end is one block per page, each page's code in its own file (moved
  as is); what several pages of an area share is its `FE-<Area>-Shared` block. [PAGES.md](PAGES.md) is GP's copy-ready
  list of the pages and their block names. **Every new page gets its own block and its own file from the start**, a line
  in PAGES.md, a row in BLOCKS.md's "Pages and their blocks" and in `web/pages/blocks.js` (`tools/blocks_check.py` fails
  when two pages share a block or a page names no block).

- **Claude connector live (8 Dec 2026, PRs 75-79):** RightPrice's own sign-in for Claude (BE-Connect), as MailHub.
  GP connected on claude.ai and a read-only call through it worked. The Azure excluded paths are set (the az rest steps
  in AZURE_DEPLOY.md). Fixes found on the first live connect: the health count lists every tool (the deploy's start
  check); claude.ai refuses Python's default User-Agent, so the client fetch names RightPrice; the consent pages must
  not say `no-referrer` (header or `<meta>`), or Allow posts `Origin: null` and Azure's front layer answers a blank 403.

- **Costing method v2 and the new Print / PDF: merged and live (9 Dec 2026, PR 81).** GP's corrected method
  (CLAUDE.md §12): EPI and PPI are finished counts; shrinkage divides the warp kg only (no longer: no finishing shrinkage on the warp, 12 Dec 2026); process wastage and overhead are %
  of base; margin is % of (base + wastage + overhead). Qlty-1 = Rs 177.43/m then (Rs 174.36 since 12 Dec). Settings "PPI is" (Finished / Greige) and
  "Overhead on" (Base / Base + wastage). Create cost's Print / PDF follows GP's reference
  (docs/reference/create-cost-print.pdf); "with chart" and "with paid for similar" are off by default, giving 2 A4 pages.
  Live `/mcp/health` 9 Dec: code 2026-12-09 04:00 UTC, 129 tools.
- **IA v3 merged and live (10 Dec 2026, PR 83; spec docs/specs/ia-v3.md, GP's Q1-Q53 answers in it):** the new side
  panel (Home, Right cost, Market prices, Rates and settings, Purchases; Uploads, Downloads, Notifications at the foot),
  Market prices and Rates and settings as their own areas (new permission `page:rates`; a role with no saved choice
  follows `page:prices`, Viewer excluded), mill rate cards with the Mill picker, Right cost's Costing and List views and
  phone cards, Bulk upload batches (U-0001...) and the Uploads page, the Notifications sheet and the 7 AM yarn-price Web
  Push. Built as seven tracks (builder, cold review, fixes), then one whole-branch review (nothing serious). Live check 10
  Dec: build header f927ddb, deep health OK, 29 migrations (newest 110_notifications.sql), 131 tools, the brain re-costed
  in 57 s, no errors in 24 hours. **GP chose "merge, then look on live" (no preview site on B1).**
- **Open after IA v3 (ask GP once GP has looked at the live site):**
  - The 68 questions in the session's GP-choices list: 61 builder choices, 1 from the final fixes, 6 seen on the final
    screenshots (Home still titled "Dashboard" with formula text; the phone's alert badge over the page above the bar;
    UTC vs India time on a mill card's "last saved"; "with no one signed in" on Standard rates; Right cost's toolbar
    wrapping and its phone tabs cut). GP's first pass (10 Dec) ticked whole groups without having seen the build; ask
    again with the live site open. They are copied in docs/QUESTIONS_FOR_GP.md, "IA v3 builder choices".
  - Azure "Always on" (the 7 AM message needs it) and GP's iPhone test (home-screen app > Notifications > Turn on > Send
    a test).
- **Check lessons from PR 83:** never compare with a fixed figure such as 177.16 in a check that shares its database
  with others (an older check sets the made-up Overhead to 7 %): compare with the server's own live figure. Text widths
  differ a point or two between GitHub's runner and this container: leave room or let the word show whole.
- **Open for GP (ask one topic at a time):**
  1. A mill break-up saved before 9 Dec with a figure on the old "Finishing shrinkage" line no longer shows it: keep, or
     put it under "Process wastage"?
  2. Right cost's "Losses Rs/m" column is now "Process wastage Rs/m"; saved views using the old column lose it: OK?
  3. Print share strip: with a volume discount, the strip widths and the legend % don't quite agree: fix?
  4. GP's queued Create cost improvements (ask before each): quote vs should-cost line by line; a sensitivity line
     (Rs 10/kg yarn = Rs X/m; Rs 0.05/pick = Rs Y/m); a GSM warning above 5% off the spec sheet; Download Excel with live
     formulas; a method-change log page.
  5. The PR 74 questions above.
  6. Which page GP rebuilds next (docs/PAGES.md).

## Dec 11-12 job (spec docs/specs/dec11.md, parts A-L)

- **Merged and live:**
  - Part A (GP's standing instructions in CLAUDE.md): PR 87.
  - Stage 1, the rate sheets (parts D, E, F, G: one Save writes one rate version; edit and save a rate): PR 88, squash
    5dcd0c0. Live check 12 Dec: build header 5dcd0c0, `/mcp/health` ok with 131 tools, `deep_health` ok with 30
    migrations (newest 170), recent errors 0.
- **Staged merges (GP, 12 Dec 2026):** each stage merges only on GP's go-ahead.
  - Stage 2: look step 1, Purchases and the Order group (J4, J9-J13), Right cost per person and Bulk upload (parts H, I;
    migration `180_line_owner.sql`).
  - Stage 3: yarn prices (part K) and part L (no finishing shrinkage on the warp: made-up Qlty-1 177.16 to 173.30).
  - Stage 4: tables fitted to their content (AG Grid inside `RP.table` / `RP.grid`), the other pages in the new look,
    and an elephant-goldfish look review.
- **Built, not merged:** local branches `dec11-t1-step1`, `dec11-t2-save`, `dec11-t3-sheets`, `dec11-t4-server`,
  `dec11-t4-screens`, `dec11-t5-purchases` and `dec11-t6-yarn`, combined in `dec11-integration`. The table step (track 1
  step 2) is being built now.
- **Migrations:** 180 is used (stage 2); the next free number is 190.
- **New third-party code (stage 2):** Web Awesome and AG Grid Community, both loaded once the page is idle (README, "Third-party code").
- **Waiting on GP:**
  - OK to merge PR 84 (the docs of 10 Dec);
  - the iPhone notification test;
  - the meeting sheet;
  - the 68 IA v3 questions;
  - GP's OK for stages 2, 3 and 4, and the choices their agents made.

## Next work

The ranked to-do list is in PROGRESS.md ("To-do, ranked"). Take the top item, one at a time; GP sets the order.

Notes the to-do items need:
- **Market file.** Live reads `inputs/Yarn_Inteliigence_Master.xlsx` only when an admin asks (Market prices > Yarn prices "See
  what it holds" / Load, the yarn data source "market_file", or their assistant tools), never at startup or for a forecast
  or yarn-data page; those read the database. The code's copy is made up and refused as data (409), so a new load needs
  GP's real file in `/home/rightprice-data/inputs/` (found at each load: no restart). The spinner the dated rates surely
  match is data (`rules/dated.sure_spinner`), never a name in the code. The code's rate master is written only into a
  database with no rate version (`store.begin_rates`).
- **Zip guard:** the purchase-year upload reader needs its own, ratio only (a year's file can open up past 60 MB).
- **Rates at startup:** the rate master is still brought up to date, and a version saved, on the first read after a code
  upgrade (`masters._add_missing_tables` via `up_to_date`). Move that to startup so no GET ever saves.
- A runbook is optional; GP deferred it.

## How this session worked (keep doing it)

**Tracks.** Each piece of work is a track:
- a builder agent in its own worktree, on branch `claude/sleepy-dirac-dknzrp-<track>` from `origin/main`;
- then a fresh cold reviewer who reads only the diff;
- fixes go back to the same builder, rounds repeat until the reviewer finds nothing serious;
- a draft PR is opened, then it is merged on a green CI `checks` job.

Every round so far found real bugs, such as wrong-mill writes, NaN through guards, and an unaudited rates version. Do not
skip the review.

**Merge.** Use `gh api` REST only (no GraphQL, no `gh pr`).
- Mark the PR ready: `gh api -X POST repos/gnanaprakash-dev108/rightprice/pulls/N/ccr/ready_for_review`.
- Squash-merge, pinning the head commit: `gh api -X PUT .../pulls/N/merge -f merge_method=squash -f sha=<head>`.
- Check runs: `gh api .../commits/<sha>/check-runs`.

**Confirm the deploy.** After the "Build and deploy" run is green:
- `/mcp/health` shows the new `code` time and the tool count;
- the assistant's `deep_health` shows the migrations applied and the errors.

Right after a deploy the old instance may answer for a minute or two, so check again before concluding anything is broken.

**Migrations.** Additive only. Used so far: 020-025 (F2), 030-031 (F0), 040 (Blends), 060 (F2.5). Next free range: 070+.

**Parts plug-in** (docs/adr/0017):
- A new feature is a module with `install`, a `parts.Router` and `tools`.
- It is wired with one line each in server.py, mcp_server.py and check_server.py.
- Every route gets a pinned assistant tool in check_server's `PINNED`, or a `NOT_MIRRORED` entry with a reason.

**CI.** `.github/workflows/checks.yml` runs lint, the server suite in four groups (the yarn forecast's checks in a job of
their own since 10 Dec 2026) and the browser checks in six shards (4 Dec 2026; a run of a few blocks uses up to three).
- Isolation (10 Dec 2026): the suite's parts share one database. A part that changes the made-up rates on purpose is listed
  in `RATES_PUT_BACK` (check_server's parts, check_browser's sections) and has them put back when it ends; after every part (check_server) and every section
  (check_browser) Qlty-1 must cost what it did before, or the check names the part that leaked. Compare with `/api/cost`'s
  figure (`qlty1_now`), never with 177.16; the one fixed copy, `checks/fixtures/made_up.py` `QLTY1`, is for golden checks
  on a fresh database only.
- Waits (10 Dec 2026): wait for a condition (`wait_for_selector`, `wait_for_function`, check_browser's `until` and
  `settle`), or move the page's clock (`page.clock.install()` then `fast_forward`) for a timer, never a fixed second.
- The six shards are a fixed table, `SHARDS` in check_browser.py; `tools/blocks_check.py` fails unless they hold every
  section exactly once. A new browser section goes in `SECTIONS`, `CHECK_TAGS`, `DEALT_LAST` (for the runs of a few
  blocks, dealt by time) and the shortest shard of `SHARDS`.
- Some sections depend on what an earlier one in their shard did: "2-supplier" needs "2-calc" (once "2-bulk") first, and
  "2-packageb" must not come after "1", "2-calc" or "2-prices". `SHARDS` keeps both; keep them when you move a section.
- A page's checks run for that page (7 Dec 2026): a pull request that changes a check file of `checks/` runs the blocks
  of the parts that call it (worked out by `tools/blocks_check.py`; `--plan FILE` shows it). A new check file must be
  called in a part, or blocks_check fails. Fixtures, the harness and `SHARDS` still run everything.
- Packages (7 Dec 2026): every job installs `requirements-ci.lock` with uv, from a cache. After changing
  `requirements.txt` or `requirements-ci.in`, run `python tools/blocks_check.py --lock` and commit the lock; blocks_check
  fails until you do. Playwright's version is pinned in `requirements-ci.in` and the image tag in checks.yml: change both.

**Deploy.** Since 4 Dec 2026 GitHub builds the packages (antenv, in the App Service's own Python image) once the app setting
`SCM_DO_BUILD_DURING_DEPLOYMENT` is false; while it is true Azure builds them as before. docs/AZURE_DEPLOY.md, "How a
deploy works".

**Local setup.**
- Python: `/home/user/.venv311/bin/python`. Install packages with `VIRTUAL_ENV=/home/user/.venv311 uv pip install X`.
- PostgreSQL: on port 54329. The command to start it after a container restart is in PROGRESS.md.
- Lint: `uvx ruff check .`.
- Checks:
  - `check_engine.py`;
  - `tools/blocks_check.py`;
  - `check_server.py` (about 9 minutes);
  - `check_browser.py` with `RIGHTPRICE_CHECK_SHARD=i/3`, run one at a time.

  Set `RIGHTPRICE_TEST_DATABASE_URL=postgresql://postgres@127.0.0.1:54329/postgres` for check_server and check_browser.

**Live assistant access.** The `/mcp` token is a network secret of the cloud environment "rightprice". Plain HTTPS calls
to `/mcp` are authenticated by the proxy. The site's pages are behind Microsoft sign-in, which the build session cannot
pass: ask GP to confirm screens by eye.

## Gotchas met this session

- **Azure's pip resolver can fail** with ResolutionTooDeep and leave the old code live. The OpenTelemetry packages are
  pinned in requirements.txt for this reason. Test a dependency change with a fresh venv and pip before merging.
- **A 5-hour usage limit or a container restart stops all agents.** Resume them with SendMessage; their worktrees and
  commits survive. Restart PostgreSQL afterwards.
- **Don't kill other agents' processes** (pkill on check scripts), and don't commit a builder's in-progress work.
- **The stop hook flags uncommitted changes in builders' worktrees.** That is their work in progress, not yours to commit.
