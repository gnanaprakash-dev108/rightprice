# TOOLS: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#tools). Scripts run by hand on a laptop to build or study the rate master and the pilot, all in `tools/` (moved there on 1 Dec 2026; each runs from the project folder as `python tools/<script>.py`, says what it does with `--help`, and with no `DATABASE_URL` reads and writes only `data/Rate_Master.xlsx`). The app never runs them, except `tools/build_masters.py`'s `build` when no rate master exists at all (`masters._build_starting_master`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Two saves of the rates at once: one refused, no change lost (10 Dec 2026, improvement round track 1; not merged)

`tools/refresh_groups.py` saves through `rules/rates.py` save_masters with the version it read at the start (`masters.load_at`): with a database, a save made meanwhile is refused (409) instead of overwritten. Checked: ruff, blocks_check.

## The cold review of the one table (7 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "One table: Right cost's"; not merged)

tools/blocks_check.py: requirements-ci.lock records the hash of its own pins (`# pins: sha256 ...`): a pin edited by hand fails the check until the lock is made again with --lock (a self-check proves it).

## Repo clean-up (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "Repo clean-up"; not merged)

GP: no real supplier or mill name, vendor number or business figure stays in the repository, so that a later history rewrite can scrub old commits with one fixed list; real mill names were replaced by made-up ones ("MU ...") throughout. New `tools/make_up_masters.py`: writes the made-up `data/Rate_Master.xlsx` and `inputs/Yarn_Inteliigence_Master.xlsx`
the same, byte for byte, every time (fixed seed and times; `--check` compares). One made-up level (LEVEL) scales its rupee rates so that the example fabric, Qlty-1, costs Rs 181.47, the level the checks' made-up quotes were set against, so the checks' made-up quotes keep their places against should-cost. `tools/build_masters.py` builds from it
(still only when no rate master exists; never with --force on GP's).

## Blocks step 3: clean-ups (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-blocks3; GP approved)

GP: one-off scripts out of the project's top folder. Moved into `tools/`, unchanged except for where they look:
`build_masters.py`, `calibrate.py`, `calibrate_splits.py`, `apply_proposals.py`, `plm_extract.py`, `refresh_groups.py` and
`construction.py` (none is imported by the running app). Each finds the app's modules and `data/`, `pilot/`, `inputs/` one
folder up, so `python tools/<script>.py` from the project folder does what `python <script>.py` did, and `--help` prints
what it does. The app keeps one call: with no rate master at all it makes the starting one with `tools/build_masters.py`
(`masters._build_starting_master`). `pilot.py`, `rate_card.py`, `yarn_seed.py`, `paths.py`, `grouping.py` stay: the app
imports them. check_server imports `plm_extract` from `tools/` (its KEEP list against the Fab library's columns).
Tried: `tools/calibrate.py` on a copy of the project writes the same draft workbook as `calibrate.py` did on main;
`tools/apply_proposals.py` and `tools/build_masters.py` ran on that copy (no database); `tools/calibrate_splits.py` ran on it;
`plm_extract.py` and `refresh_groups.py` need GP's large PLM workbooks (not in the repository): `--help` and their imports only.
What they write and is no longer kept in the repository (`.gitignore`): the dated rate master copies, `data/plm_value_counts.xlsx`,
`pilot/Held_Back_Splits.xlsx`.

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

223 fabrics, 175 of them Amsler 24s or slub 24s, from MU Arc (−9.8%) and MU Ridgeway (−12.3%).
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

## Also in other notes and the history

Sections that mention this block's files (`build_masters.py`, `calibrate.py`, `calibrate_splits.py`, `construction.py`, `apply_proposals.py`, `plm_extract.py`, `refresh_groups.py`):

- [UI package D: plain words, one style, Create cost's checks (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-uiD)](FE-Kit.md#ui-package-d-plain-words-one-style-create-costs-checks-30-nov-2026-branch-claudesleepy-dirac-dknzrp-uid) (FE-Kit)
- [Stage 5 as built (27 Nov, branch claude/sleepy-dirac-dknzrp-stage5, pull request 27)](BE-Rates.md#stage-5-as-built-27-nov-branch-claudesleepy-dirac-dknzrp-stage5-pull-request-27) (BE-Rates)
- [Mill rate card, built in 24 Nov 2026](BE-Rates.md#mill-rate-card-built-in-24-nov-2026) (BE-Rates)
- [Print patterns costed with printing (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-print; GP's decisions)](BE-Purchases.md#print-patterns-costed-with-printing-30-nov-2026-branch-claudesleepy-dirac-dknzrp-print-gps-decisions) (BE-Purchases)
- [PostgreSQL the only store (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-pgonly; GP approved)](DB-Store.md#postgresql-the-only-store-1-dec-2026-branch-claudesleepy-dirac-dknzrp-pgonly-gp-approved) (DB-Store)
- [Stage 1 as built (27 Nov, pull request 24)](DB-Store.md#stage-1-as-built-27-nov-pull-request-24) (DB-Store)
- [Rules (unchanged; all nine hold)](../HISTORY.md#rules-unchanged-all-nine-hold) (history)
- [What the tool is now](../HISTORY.md#what-the-tool-is-now) (history)
- [Rules that have held throughout](../HISTORY.md#rules-that-have-held-throughout) (history)
- [Next steps, in order](../HISTORY.md#next-steps-in-order) (history)
