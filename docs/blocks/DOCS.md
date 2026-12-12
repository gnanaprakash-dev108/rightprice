# DOCS: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#docs). What the tool is, where it stands, the questions for GP, and the history (one note per block).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## README: third-party code (12 Dec 2026, branch dec11-t1-step1; GP's Dec 11 job, prompt C, track 1's first step; not merged)

- README.md "Third-party code": Web Awesome 3.15.0 (MIT), AG Grid Community 36.3.0 (MIT) under web/vendor/, Font Awesome Free's
  system icons (CC BY 4.0) under web/icons/wa/system/, the app's own icons; how web/vendor/ is served, versioned and kept offline.
## Plain before Siro; dated rows left out (12 Dec 2026, part K after the second review; track 6, branch dec11-t6-yarn; not merged)

docs/specs/dec11-decisions.md: the plain-before-Siro rule.

## A yarn with no price yet after the cold review (12 Dec 2026, part K; track 6, branch dec11-t6-yarn; not merged)

docs/specs/dec11-decisions.md: part L as built (the checks changed, the made-up purchase price cut and the figures it moved, Q11a's side effects with the golden set's figures).

## No finishing shrinkage on the warp (12 Dec 2026, GP; track 6, branch dec11-t6-yarn; not merged)

GP, 12 Dec 2026: no finishing shrinkage on the warp. README's formula and Qlty-1 (Rs 174.36 on GP's rates, Rs 173.30 made-up); HANDOVER's note on shrinkage.

## The checks' isolation and speed (10 Dec 2026, branch worktree-agent-af40b0108aad76da5; improvement round, Track 7; not merged)

HANDOVER's CI section: four server jobs (the yarn forecast on its own), the isolation guard, and the condition waits.
AZURE_DEPLOY: the deploy's package cache.

## Repo clean-up, follow-up (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "Repo clean-up"; not merged)

Real business figures went from the docs: per-mill rupee totals (BE-RightCost, BE-Purchases, FE-RightCost-List),
the year's buying totals and a real PO number (HISTORY, QUESTIONS_FOR_GP), the linen market prices, the real rate-card
figures (Mill_Rate_Card.md now holds the made-up card), Qlty-1's real cost; README and comments in web/phone.js use
made-up sums. HANDOVER: deploying needs no manual step.

## Repo clean-up (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "Repo clean-up"; not merged)

GP: no real supplier or mill name, vendor number or business figure stays in the repository, so that a later history rewrite can scrub old commits with one fixed list; real mill names were replaced by made-up ones ("MU ...") throughout. Docs, PROGRESS.md and HANDOVER.md carry the made-up names; docs/INPUT_FILES.md says the two data files are made up.

## Part P1, figures a buyer can trust in a meeting (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "P1"; not merged)

docs/BLOCKS.md: rules/quote_totals.py (BE-Calculator), rules/mill_rekey.py (DB-Calculator; it replaced db/070_one_mill_key.sql after the cold review of PR 68), checks/p1_checks.py and checks/p1_browser.py (CHECKS), `GET /api/costs/brief` (BE-RightCost, FE-Fabric-Page), and the Check tags lines for p1.
Checked: check_server's new part p1 (19 checks) and the parts of BE-NegoDesk (calculator, walkaway, meeting, quote_history, club, p1, with stage2, brain, costsheets) and BE-Engine (saved, list, brief, blends, p2 ...), the suite only; its assistant part (BE-Assistant); check_browser's new section p1 (desktop and iPhone 13), and f25 and p2; check_engine; tools/blocks_check.py; ruff. The one mismatch in the BE-NegoDesk run (the brain's Fab library download, run without the library part) is the same on origin/main.

## Blocks step 3: clean-ups (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-blocks3; GP approved)

GP: a short status page. PROGRESS.md (2,112 lines) is now a page of under 150 lines: what is live, GP's
open decisions, the nine rules, how to work by blocks, where things are. Every section of the old one was moved word for
word: a section about one block into that block's note here in `docs/blocks/` (newest first), the rest into
`docs/HISTORY.md`, which keeps the old order and says where each moved section went. `tools/blocks_check.py` now also
checks that every block has its note and every note is a block's. README, `docs/INPUT_FILES.md` and
`docs/HELD_BACK_SPLITS.md` updated for the moved and deleted files.

## Named blocks, step 1: the map (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-blocks1; GP approved)

GP approved rebuilding the app as named blocks, so a change is asked for by name ("FE-Fabric-Page: ...") and touches and
is checked only in that block. Step 1 is the map; no behaviour, no figure and nothing a non-admin sees changed.
- **docs/BLOCKS.md:** 42 blocks (15 FE, 14 BE, 8 DB; TOOLS, CHECKS, DEPLOY, DOCS, DATA), each with its purpose, files,
  `/api` requests, tables, what it depends on and its checks; a table of pages and their blocks, of tables and their
  blocks, and the changes from the proposal (FE-FabGroups is in FE-Purchases and FE-Market-CostAhead/BE-Budget in FE-/BE-Forecast,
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

## Also in other notes and the history

Sections that mention this block's files (`BLOCKS.md`, `HELD_BACK_SPLITS.md`, `INPUT_FILES.md`, `Mill_Rate_Card.md`, `QUESTIONS_FOR_GP.md`):

- [Right cost (25 Nov, night, pull request 12)](FE-RightCost-List.md#right-cost-25-nov-night-pull-request-12) (FE-RightCost-List)
- [Stage 5 as built (27 Nov, branch claude/sleepy-dirac-dknzrp-stage5, pull request 27)](BE-Rates.md#stage-5-as-built-27-nov-branch-claudesleepy-dirac-dknzrp-stage5-pull-request-27) (BE-Rates)
- [Mill rate card, built in 24 Nov 2026](BE-Rates.md#mill-rate-card-built-in-24-nov-2026) (BE-Rates)
- [Stage 6 as built (29 Nov, branch claude/sleepy-dirac-dknzrp-stage6)](BE-Forecast.md#stage-6-as-built-29-nov-branch-claudesleepy-dirac-dknzrp-stage6) (BE-Forecast)
- [Where things stand](../HISTORY.md#where-things-stand) (history)
