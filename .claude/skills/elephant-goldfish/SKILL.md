---
name: elephant-goldfish
description: Run RightPrice's cold UI review ("elephant and goldfish", PROGRESS.md rule 7). Fresh reviewers who never read the code use the running app with real data, on desktop and phones, and report what would trip up or mislead a buyer. Use after building or changing screens, before or straight after a merge, or when asked to review the UI.
---

# Elephant and goldfish: a cold review of the running app

The goldfish is the reviewer: it has no memory of the code and sees only what a buyer sees. The
elephant is you: you remember the whole project, run the review, and turn what it finds into fixes.
A reviewer that has read the code explains faults away, so the goldfish never reads it.

## 1. Run the app to review
- Use a clean worktree of the branch under review, e.g. `git worktree add --detach /home/user/wt-review <ref>`.
- Run it on a PostgreSQL database of its own (RightPrice's only store), on the test server:
  `psql postgresql://postgres@127.0.0.1:54329/postgres -c 'CREATE DATABASE rp_review_<name> TEMPLATE rp_seed'` (see the next point; start it first if it is down:
  README, "The checks"), then
  `DATABASE_URL=postgresql://postgres@127.0.0.1:54329/rp_review_<name> RIGHTPRICE_DATA=<folder> RIGHTPRICE_MCP_TOKEN=<24+ chars> python3 -m uvicorn server:app --port 8000`.
  Copy `data/` into `<folder>` first. Never the live database.
- Copies of GP's data (GP's standing instruction, 1 Dec 2026; do this by default, without asking each time): keep ONE
  seeded copy, a database on the test server (`rp_seed`), loaded once from GP's files. Each review gets its own database
  made from it, `CREATE DATABASE rp_review_<name> TEMPLATE rp_seed`, and DROPPED (`DROP DATABASE rp_review_<name> WITH
  (FORCE)`) as soon as that review and its fixes are merged. Never leave per-review copies of GP's data behind, and never
  commit or upload them.
- Load real data through the local `/mcp` endpoint, using the bearer token:
  - `upload_fab_library`: the PLM list;
  - `import_exchange_rates`: the RBI rates;
  - `upload_purchase_file`: the purchase files.

  Wait until each upload status reads `done`. GP's files are kept outside the repository; never commit them.
- Do not use the live site for this; it has real users. Read-only checks of the live site are fine.

## 2. Brief the reviewers (fresh agents, run in parallel)
- **One reviewer for desktop**: 1280, 1440 and 1920 wide.
- **One reviewer for phones**: the Playwright devices "iPhone SE", "iPhone 13" and "Pixel 7", one tablet, and one phone in landscape.
  This reviewer also checks the home-screen app (manifest, icons, offline and slow-network behaviour).
- **Give each reviewer:**
  - what RightPrice is for, in buyers' terms: should-cost, Right cost, Fab groups, mills, budget, negotiation;
  - the address of the running app;
  - real buyer tasks to try, e.g. "is this mill charging me fairly on this fabric?", "what should this cloth cost?", "what will it cost next June?";
  - an explicit rule: do NOT read any source file;
  - an instruction to walk every page and to listen for console errors and page errors.
- **What to judge:**
  - for both: layout, table readability, money formats, wording a buyer understands, empty, loading and error states, consistency, accessibility, and anything that misleads about numbers;
  - for the phone reviewer, also: horizontal scroll (`scrollWidth` against `innerWidth`), tap targets under 44 px, and text under 12 px.
- **Side panel:** GP's side panel (`web/rightcost.js`, `web/rightcost.css`, commit a5b9229) is GP's design. Reviewers may report on it, but must label those findings "side panel (owner's design)".
  It is changed only with GP's word. GP allowed (30 Nov 2026) the phone behaviour, plus the menu entries: a Purchases entry, Yarn forecast, Budget and Exchange rates under Prices, and the unused lists hidden.
- **Report:** a 5-line verdict, then findings ranked by severity. Each finding gives the page and device, what is wrong, why it matters to a buyer, a suggested fix and a screenshot name.
  Screenshots go to the scratchpad. Reviewers change no data beyond a test costing, and they upload and delete nothing.

## 3. After the reports
- Merge the two reports into one ranked list, grouped into packages. Send GP the key screenshots.
- Ask GP which packages to build and anything touching the side panel, as select-an-option questions.
- Build each package on its own branch.
  - Run the three checks: `check_engine.py`, `check_server.py` (on PostgreSQL, `RIGHTPRICE_TEST_DATABASE_URL`), and `check_browser.py`. Add browser checks for each fix.
  - Run a fresh goldfish on the fixes before merging.
  - Merge on a green "checks" job, then confirm the deploy (`/mcp/health`).
- Report plainly what was checked, what was not, and what did not improve (rule 9).
