# RightPrice: status

As of 13 December 2026 (stages 1-4 of the Dec 11 job merged and live; no open PRs). **Where an older rule here
differs from CLAUDE.md, CLAUDE.md wins.** Owner: GP. **The aim of the tool is a
better negotiation with the vendor:** every screen is judged by whether it helps a fabric buyer walk into a meeting with a
mill better prepared. **A new build session starts with [docs/HANDOVER.md](docs/HANDOVER.md).**

This page is kept short. How each part got here is in its block's note, `docs/blocks/<BLOCK>.md` (newest first), and in
[docs/HISTORY.md](docs/HISTORY.md). The map of blocks is [docs/BLOCKS.md](docs/BLOCKS.md); the questions asked of GP and his
answers are in [docs/QUESTIONS_FOR_GP.md](docs/QUESTIONS_FOR_GP.md).

## What is live

The Azure web app `rightprice` (B1, India South Central), deployed from `main` by `.github/workflows/main_rightprice.yml`
on every merge, on Azure PostgreSQL 16 (the only store). Live on 7 Dec 2026: deep health OK, 24 migrations applied, 129
assistant tools, the brain holding 10,828 purchase codes (8,300 costed; a full re-cost about 47 s), Application Insights on.
- **Sign-in (GP, 4 Dec 2026):** App Service Authentication (Microsoft), require sign-in, 302 to the login page;
  `RIGHTPRICE_ADMINS` is set (GP), so **permissions are on**: only addresses an admin adds on Users and roles get in.
  Two setups were tried on 4 Dec; check which one is in place (web app > Authentication > the Microsoft provider):
  A. **Invites** (recommended for work e-mails): Issuer URL `https://login.microsoftonline.com/<GP's tenant id>/v2.0`,
  tenant requirement "issuer tenant only"; each person is invited as a guest in GP's Entra directory (work e-mail or Gmail)
  and added on Users and roles. B. **Any Microsoft account**: Issuer URL `.../common/v2.0`, tenant requirement "default
  restrictions based on issuer"; personal Microsoft accounts sign in without an invite, but a work e-mail from GP's company
  is stopped by that company's admin-consent rule until its IT approves the app (admin consent link with the app's client
  id). An invite does not help under B. Do not turn sign-in off: with `RIGHTPRICE_ADMINS` set nobody gets in.
- **Screens** (one shell; [FE-Shell](docs/blocks/FE-Shell.md)): Home (money row, Negotiate first, mills against their
  band), Right cost (the Calculator: Upload quotes, tiles, Mills, What-if, Uploads; a fabric's page with its brief, cost
  lines, every mill's quote side by side, counter ladder, tracker, quote history), the Negotiation desk, Meeting sheets per
  mill, Club orders, Prices (yarn, cotton, exchange rates, blend yarns, forecast and Budget, rate tables with "last saved"
  and Go back, mill rate card, mill cost sheets, freight), Purchases (lines, files, Fab library, Fab groups, Samples vs
  bulk, Suppliers, Plan purchases), Settings and account (Users and roles, error log, change record, feature switches).
  Phones: bottom bar, sheets, offline reading.
- **Merged this round (3-4 Dec 2026):** PR 57 F0 foundation, 58 requirements pins (Azure's pip resolver), 59 blends and
  linen, 60 Home money, 61 F2 Calculator (iFactory v2: What-if, index clause beyond the band only, small-lot on
  conversion only, quote terms, import check), 62 P2 (the gap study's rows 7-16), 63 F2.5 (walk-away price, meeting sheet
  per mill, quote history and re-quote, club orders). Each had a builder, a cold code review, fixes and green CI.
- **Rules every figure keeps:** a blend on unconfirmed rates (`rightcost.blend_unsure`) and a route-note code are in no sum
  of should-costs (`calculator.sure`, `fab_groups.not_reliable`); sure and unsure rupees are shown apart, never added; one
  rule for which quotes count (`walkaway.rival_test`: sure, costed, not over 30% below should-cost, not stale); a repeat
  order is the same mill's (`mills.order_keys`); latest quote by numeric id; typed numbers finite and above zero; every
  change audited in its own transaction; GETs write nothing (one older exception below).
- **Claude connector (8 Dec 2026, PRs 75-79):** each person connects Claude (web, phone, desktop) through RightPrice's own
  sign-in and Claude holds that person's role; changes are recorded as "<name> via Claude". GP connected on 8 Dec 2026.
  Withdraw it at the user icon > Claude connections. Setup: docs/AZURE_DEPLOY.md.
- **Costing method v2 (9 Dec 2026, PR 81):** GP's corrected method, CLAUDE.md §12 (finished EPI and PPI; shrinkage on the
  wastage and overhead % of base; Qlty-1 = Rs 203.47/m (rate version 22), the latest figure; settings "PPI is" and "Overhead on").
- **Create cost Print / PDF (9 Dec 2026, PR 81):** laid out as GP's reference (docs/reference/create-cost-print.pdf);
  "with chart" and "with paid for similar" off by default, 2 A4 pages.
- **IA v3 (10 Dec 2026, PR 83):** the new side panel and phone bar, Market prices and Rates and settings as their own
  areas, mill rate cards with the Mill picker, Right cost's Costing / List views, Bulk upload batches and the Uploads page,
  the Notifications sheet and the 7 AM yarn-price push. Live 10 Dec: 29 migrations, 131 tools. GP's 68 questions on it
  wait until GP has looked at the live site (docs/HANDOVER.md).
- **Empty until GP uses it:** no mill quotes are on the live site yet, so the desk, meeting sheets, walk-away, quote
  history and club orders show empty lists until quotes are uploaded (Right cost > Upload quotes).

## To-do, ranked (GP sets the order; Claude updates it at the end of every job)

- 19 Dec 2026: Shankar-6 follows Gujcot (GP, "Ok follow gujcot"): the chart was checked day by day against Gujcot (up to 25 Jun the same to the rupee; CAI's figures after it off by Rs 50-650 on 31 days; 9 Dec's typed Rs 66,134 wrong). Gujcot read daily, CAI the backup, the last 400 days refilled from Gujcot; PR waits for GP's go.
- 18 Dec 2026: Yarn counts written '40C' / '2/60C' (the 14 Dec yarn list) matched no purchase line's count: plain cotton showed "Yarn count missing from the rate list". Fixed: every Count is read by the one count reader (masters.count_of); PR waits for GP's go.
- 18 Dec 2026: Rate card by month: Calculation settings' "Rates for older costings" (Today's standard, the default / By month); GP switches it on later (rules/rate_month.py).
- 18 Dec 2026: Messages (@, line messages, Excel paste, Apply to Yarn prices), the bell's Today · Messages · Settings and the 1:31 PM push: PR 135 (see HANDOVER).

**Done 17-18 Dec 2026, "Market prices like a trading app" (GP's go; plan doc https://claude.ai/artifact/UHVtvbpFE5JPUTDDo57iCF):**
stage 1 PR 127 (no explanation text, side panel menus, full-width tables, compact head, sub-tabs as a toolbar switch,
returns in brackets), stage 2 PR 128 (FBIL USD/EUR fetched daily, ECB backup, 7 AM "Market today"), stage 3 PR 129
(Market prices Dashboard, Lightweight Charts, Cotton look and sites), stage 4 PR 130 (Yarn In-house by mill, From the web,
Suggestions, Bring in three ways), then every other page fitted to Right cost's space (this PR). Open for GP: replace
already-entered Nov/Dec month FX rates with FBIL daily averages? (REPLACE_PERSON_RBI = False until GP says);
New cost's tabs stay off the title row (16 Dec rule) unless GP says; CCI, MCX, ICE/Cotlook readers not built (link + switch).

Proposed order, 7 Dec 2026; GP to confirm or reorder. One item at a time.

000. **Dec 15 research, tracks in GP's order (GP's OK 15 Dec 2026; docs/specs/dec15-*.md):** 1. Rs 1 = no price yet whatever its
   basis, notes updated (this PR); 2. one count reader for every path + "Understood as"; 4. reports for GP's rates (yarn dyed,
   printing, fine counts, blends), beside 2; 3. yarn lines per side, Weft yarn mix, the stripe rule and the
   three-stage wastage (live 16 Dec, PR 111); a shade per yarn (GP's go 16 Dec, its own PR, waits on GP's go to merge).
   Tracks 2-4 wait on GP's answers to dec15-questions.md. Each merge on GP's go.
00. **Yarn prices by month (14 Dec 2026):** part 1, the shared rules, is live (PR 105). Part 2, the page, is the next pull request. After it is live, GP uploads "Yarn price - revised Dec 2026.xlsx" into December 2026 and checks the Rs 1 rows.
0e. **GP's cost table (14 Dec 2026):** stage 1 (Rate card layout) merged; stage 2 (the cost table's tables and rules, New
   cost's Warp / Weft dyed % and Print ground, the mill cards' move; Class_Defaults' rows moved to the weave types, GP's
   decision of 14 Dec 2026; the Warp yarn mix input and no fibre dyeing add on Heat set or Double, GP's two answers of
   14 Dec 2026) built on branch rc14-tables, waiting on review and GP's
   go. Made-up Qlty-1 Rs 198.48; on GP's rates Rs 203.47 live (version 22).
0a. **IA v3 follow-up:** GP looks at the live site, answers the 68 questions, confirms Azure "Always on" and runs the
   iPhone notification test; then the changes GP picks, as one track.
0c. **Look v2 (10 Dec 2026, live):** GP looks at the live site and says what to change next. The leftovers are small phone buttons, the rate card's "Last saved" line, Create cost checks' 13 px text, and a style file for Fab group.
0b. **Improvement round (10 Dec 2026, live):** rate edits, India date and time, speed, bulk upload and checks are done.
   Still on the 34-item list: the meeting sheet (A1) and the rest, in GP's order. GP's question: refuse a rate save only
   when the same table changed?
0d. **New look on the other pages (13 Dec 2026):** done and live (PRs 95, 96, 98); look review packages B, D+E and C live
   (PRs 100-102). Next: package A once GP has reviewed its logic; the loading race (docs/HANDOVER.md).
0. **Page-by-page rebuild (GP, 7 Dec 2026; in progress):** look, ease of use and some logic, one page at a time, GP
   names the next page from docs/PAGES.md. Done and live: Fab groups, Negotiation desk, Uploads (PR 72).

1. **Close the SWOT items on GP's side** (guided by Claude): a second Admin on Users and roles (done, GP confirmed 13 Dec 2026);
   two-step sign-in on GP's GitHub account (done); the "Protect main" ruleset is Active (done 7 Dec 2026). No preview site for now (GP, 7 Dec 2026: keep B1; GP looks by eye after each merge).
2. **First real quote round:** GP uploads one real round of mill quotes (Right cost > Upload quotes); Claude follows it end
   to end and fixes what trips him up. Until then the desk, meeting sheets, walk-away and quote history are empty.
3. **Fibre Dyed** (open decision 2): cost about 795 codes as Yarn Dyed, or leave them uncosted.
4. **Blend yarn prices** (open decision 3, GP's data): until then every blend is "Tool unsure".
5. **Test restore of the database backup, and e-mail alerts** (GP, 7 Dec 2026: both later, together; remind GP once the
   UX/UI and Right cost are set): restore to a spare server `rightprice-db-restoretest`, see the database listed, delete
   the spare server the same day; alerts by e-mail when the site is down (free Azure monitoring).
6. **A whole-app cold review** on desktop and phone (the `elephant-goldfish` skill), then fix the top findings.
7. **Next package:** P2 (marking unsure figures), P3 (speed and consistency) or P4 (wording and layout): GP chooses.
8. **Small follow-ups (on hold, GP's "1 to 10"):** why the brain's costed count went from 4,286 to 4,283; the
   purchase-year upload's own zip guard; bring the rate master up to date at startup, not on a GET; rename or keep the
   test supplier names; drop the leftover review databases.
9. **GitHub Support request** (optional, only if others are invited to the repository): remove the old pull request refs
   #1-#70 that still hold the pre-clean-up history.

**Dec 11-13 job, status (13 Dec 2026; spec docs/specs/dec11.md, details in docs/HANDOVER.md):**
- Live: part A (PR 87), stage 1 rate sheets (PR 88), stage 3 yarn prices and no warp shrinkage (PR 90), stage 2 look
  step 1, Order group, Right cost per person and Bulk upload (PR 91); notes PRs 84 and 89.
- Live: stage 4, the tables fitted to their content (PR 92), merged 13 Dec on GP's OK with its choices.
- Next: the other pages in the new look and the elephant-goldfish look review.
- Waiting on GP: the live check of stages 2, 3 and 4; the iPhone notification test; the meeting sheet; the 68 IA v3
  questions; one test restore.

## Open decisions for GP

1. **Users:** add yourself as Admin on Users and roles (so a change to the app setting never locks you out), then each
   buyer (their Microsoft sign-in address and a role).
2. **Fibre Dyed:** cost the dye method "Fibre Dyed" (about 795 PV codes) as Yarn Dyed, or leave it uncosted?
3. **Blend yarn prices:** Market prices > Yarn prices lists the fibre yarns to price; until then every blend is "Tool unsure" and
   in no sum.
4. **Data to send:** yarn prices July-November 2026; mill cost sheets from one or two mills; real poly cotton and linen
   rates; a current Amsler 24s quote; price sheets from more mills.
5. **Repository clean-up and history rewrite: done 7 Dec 2026.** `main` was rewritten with git-filter-repo (real data
   files, screenshots and mill names removed from every version) and force-pushed; only `main` remains. Re-clone any old
   copy; never push from one. The old pull request refs stay until GitHub Support removes them (to-do item 8).
6. **Faster deploy: on since 7 Dec 2026** (`SCM_DO_BUILD_DURING_DEPLOYMENT=false`); a deploy takes about 5 minutes.
7. **Older items still open:** the Rs 390/kg printing rate; the calibration draft (recommend not applying); CAI and Textile
   Commissioner sources (need permission); `ANTHROPIC_API_KEY` for real e-mail drafts; switching on
   `security_headers_strict` once inline scripts are moved out; `pg_trgm` for Fab library search; SAP's unit `"`.

## The rules (all nine hold)

1. Work on a branch (`claude/sleepy-dirac-dknzrp-...`) and open a pull request. Never push to `main`: every push there
   redeploys the live Azure site.
2. `data/Rate_Master.xlsx` is the source of truth. Never run `tools/build_masters.py --force`. Save a dated backup before
   any script changes it. Never change a rate unless GP asks (a rate changed by GP's own Apply on Mill cost sheets is GP's
   action).
3. Run `python check_engine.py`, `python tools/blocks_check.py`, `python check_server.py` and `python check_browser.py`
   after changes; each must print ALL OK (`check_server.py` and `check_browser.py` need a test PostgreSQL:
   `RIGHTPRICE_TEST_DATABASE_URL`).
4. A rate with no data behind it gets the Basis "Placeholder".
5. Calibration proposals stay drafts. Do not apply them (`tools/apply_proposals.py` only if GP asks).
6. Merge when the pull request's "checks" job passes; confirm the deploy run is green; if the live site goes down, revert
   the merge.
7. After building screens, run a cold review (a fresh reviewer that has not seen the code uses the running app; the
   `elephant-goldfish` skill). Fix what it finds; a second reviewer confirms. Every round so far found real faults.
8. The live server's rate master lives in its PostgreSQL database, as rate versions (`rate_version`, every saved version
   kept); `masters.load()` reads the newest. New tables reach it only through `masters.load()` (`_add_missing_tables`),
   and every save (`masters.save()`) writes a new version, the old one kept as it was.
9. Report plainly: what was checked, what was not, what did not improve. Ask GP before decisions that are his (use the
   select-an-option question form; GP prefers that). The build session cannot sign in to the live site: ask GP to confirm
   by eye.

## How to work by blocks

- **Ask by name:** "FE-Fabric-Page: ..." or "BE-RightCost: ...". docs/BLOCKS.md says which files, `/api` requests,
  tables and checks each block has; its table "Pages and their blocks" says which block draws a page.
- **Touch only that block's files.** If the change needs another block too (a new figure on a page usually needs the BE
  block that works it out), say so first.
- **Check that block:** its "Check tags" in docs/BLOCKS.md; `RIGHTPRICE_CHECK_BLOCKS=FE-Fabric-Page python
  check_browser.py` (or check_server.py) runs only that block's checks and the smoke test, and `python tools/blocks_check.py
  --changed` / `--plan` say which blocks a branch touches and what GitHub will run (FE-/BE- only: those blocks' checks;
  anything else: everything). The full checks still run before the merge (rule 3) and on every push to main and nightly.
  Every new check goes in a tagged part (`CHECK_TAGS`); an untagged check fails the run.
- **Write it down in the block's note**, `docs/blocks/<BLOCK>.md`, newest first: the date, branch or pull request, GP's
  words or decision, what changed and why, what was checked. Something that is no one block's goes in docs/HISTORY.md.
  Keep this page short: change "What is live" and "Open decisions" only.
- **A file added, moved or deleted** goes into its block in docs/BLOCKS.md in the same change; `tools/blocks_check.py`
  fails otherwise (every file in exactly one block; every block with its note).

## Where things are

| What | Where |
|---|---|
| Run it, the checks, the files | [README.md](README.md) |
| The blocks: files, requests, tables, checks | [docs/BLOCKS.md](docs/BLOCKS.md) |
| Each block's history | `docs/blocks/<BLOCK>.md`, e.g. [FE-Shell](docs/blocks/FE-Shell.md), [BE-RightCost](docs/blocks/BE-RightCost.md), [BE-Rates](docs/blocks/BE-Rates.md), [DB-Store](docs/blocks/DB-Store.md) |
| Everything else that happened (handovers, the six stages' plan, GP's asks and decisions, the early pilot) | [docs/HISTORY.md](docs/HISTORY.md) |
| Questions asked of GP, and his answers | [docs/QUESTIONS_FOR_GP.md](docs/QUESTIONS_FOR_GP.md) |
| Azure: deploy, app settings, sign-in, `/mcp` | [docs/AZURE_DEPLOY.md](docs/AZURE_DEPLOY.md) |
| The data files kept, what reads each, what was deleted | [docs/INPUT_FILES.md](docs/INPUT_FILES.md) |
| The mill rate card; the calibration's held-back test | [docs/Mill_Rate_Card.md](docs/Mill_Rate_Card.md), [docs/HELD_BACK_SPLITS.md](docs/HELD_BACK_SPLITS.md) |
| Scripts run by hand (never by the app) | `tools/` (`python tools/<script>.py --help`) |
| The cold UI review | `.claude/skills/elephant-goldfish/SKILL.md` |

**For a build session:** the test PostgreSQL in the build container stops when the container restarts; start it with
`rm -f /var/lib/postgresql/rp16/data/postmaster.pid; su postgres -c "/usr/lib/postgresql/16/bin/pg_ctl -D
/var/lib/postgresql/rp16/data -o '-p 54329 -k /tmp' -l /var/lib/postgresql/rp16/log.txt start"` and use
`RIGHTPRICE_TEST_DATABASE_URL=postgresql://postgres@127.0.0.1:54329/postgres`. Live access: the MCP token is a network
secret of the cloud environment "rightprice" (`/mcp/health`; reading tools only unless GP asks). Timing-sensitive browser
checks to watch on a loaded machine: [FE-Shell's note](docs/blocks/FE-Shell.md) ("Front-end split").
