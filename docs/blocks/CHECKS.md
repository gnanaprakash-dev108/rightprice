# CHECKS: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#checks). The checks that must print ALL OK before a merge, and the cold UI review.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Blocks step 3: clean-ups (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-blocks3; GP approved)

`checks/fixtures/` holds the two public certificates check_server's certificate check reads (moved from
`inputs/public_sources/`). check_server imports `plm_extract` from `tools/`; check_browser no longer opens the deleted
setup lists (FE-Shell's note). `tools/blocks_check.py` also checks the notes in `docs/blocks/`.

## GitHub's checks side by side (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-ci; GP approved)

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

## Also in other notes and the history

Sections that mention this block's files (`check_engine.py`, `check_server.py`, `check_browser.py`, `blocks_check.py`, `checks.yml`, `SKILL.md`):

- [Front-end split (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-split; GP approved)](FE-Shell.md#front-end-split-1-dec-2026-branch-claudesleepy-dirac-dknzrp-split-gp-approved) (FE-Shell)
- [UI package E: the phone app follows Mailhub's (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-uiE)](FE-Shell.md#ui-package-e-the-phone-app-follows-mailhubs-30-nov-2026-branch-claudesleepy-dirac-dknzrp-uie) (FE-Shell)
- [UI package C: phones and offline (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-uiC)](FE-Shell.md#ui-package-c-phones-and-offline-30-nov-2026-branch-claudesleepy-dirac-dknzrp-uic) (FE-Shell)
- [Architecture since 26 Nov (read before touching the front end)](FE-Shell.md#architecture-since-26-nov-read-before-touching-the-front-end) (FE-Shell)
- [New front end (started 24 Nov 2026)](FE-Shell.md#new-front-end-started-24-nov-2026) (FE-Shell)
- [UI package D: plain words, one style, Create cost's checks (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-uiD)](FE-Kit.md#ui-package-d-plain-words-one-style-create-costs-checks-30-nov-2026-branch-claudesleepy-dirac-dknzrp-uid) (FE-Kit)
- [UI package A: Right cost made readable (30 Nov, branch claude/sleepy-dirac-dknzrp-uiA)](FE-RightCost-List.md#ui-package-a-right-cost-made-readable-30-nov-branch-claudesleepy-dirac-dknzrp-uia) (FE-RightCost-List)
- [Stage 5 as built (27 Nov, branch claude/sleepy-dirac-dknzrp-stage5, pull request 27)](BE-Rates.md#stage-5-as-built-27-nov-branch-claudesleepy-dirac-dknzrp-stage5-pull-request-27) (BE-Rates)
- [Mill rate card, built in 24 Nov 2026](BE-Rates.md#mill-rate-card-built-in-24-nov-2026) (BE-Rates)
- [UI package B: numbers that could mislead a buyer (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-uiB)](BE-RightCost.md#ui-package-b-numbers-that-could-mislead-a-buyer-30-nov-2026-branch-claudesleepy-dirac-dknzrp-uib) (BE-RightCost)
- [Negotiation tracker: how it behaves now](BE-RightCost.md#negotiation-tracker-how-it-behaves-now) (BE-RightCost)
- [Negotiation pack (25 Nov, pull request 11)](BE-Pack.md#negotiation-pack-25-nov-pull-request-11) (BE-Pack)
- [Supplier page (26 Nov, pull request 18)](BE-Suppliers.md#supplier-page-26-nov-pull-request-18) (BE-Suppliers)
- [E-mail drafting (26 Nov, pull request 20)](BE-Suppliers.md#e-mail-drafting-26-nov-pull-request-20) (BE-Suppliers)
- [Print patterns costed with printing (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-print; GP's decisions)](BE-Purchases.md#print-patterns-costed-with-printing-30-nov-2026-branch-claudesleepy-dirac-dknzrp-print-gps-decisions) (BE-Purchases)
- [MCP server (26 Nov, pull request 21)](BE-Assistant.md#mcp-server-26-nov-pull-request-21) (BE-Assistant)
- [PostgreSQL the only store (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-pgonly; GP approved)](DB-Store.md#postgresql-the-only-store-1-dec-2026-branch-claudesleepy-dirac-dknzrp-pgonly-gp-approved) (DB-Store)
- [Stage 1 as built (27 Nov, pull request 24)](DB-Store.md#stage-1-as-built-27-nov-pull-request-24) (DB-Store)
- [Named blocks, step 1: the map (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-blocks1; GP approved)](DOCS.md#named-blocks-step-1-the-map-1-dec-2026-branch-claudesleepy-dirac-dknzrp-blocks1-gp-approved) (DOCS)
- [Where things stand](../HISTORY.md#where-things-stand) (history)
- [Rules (unchanged; all nine hold)](../HISTORY.md#rules-unchanged-all-nine-hold) (history)
- [Rules that have held throughout](../HISTORY.md#rules-that-have-held-throughout) (history)
