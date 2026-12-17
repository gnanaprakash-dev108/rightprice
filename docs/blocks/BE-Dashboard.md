# BE-Dashboard: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#be-dashboard). The Dashboard's figures and insights, the rate tables shown read-only, cotton prices, the pilot results, and the fabric-type statistics (the range against should-cost) the verdicts rest on.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Lines shared to look at count as seen (17 Dec 2026, branch claude/share-lines; not merged)

rules/dashboard.py reads the viewer's lines with Viewer.sees_line: the lines an Admin shared with them count with their own.

## Saved costings per person (12 Dec 2026, dec11-t4-server; GP's Dec 11 job, parts H and I)

`dashboard.dashboard(viewer)`: saved, saved_items and the average gap over the person's own lines. Home's money tiles stay on
the purchases (shared); a mill's name read from the rows the person sees. `_judged_memo` is on purchases only: shared.
## Yarn prices in GP's yarn list format; a yarn with no price yet (12 Dec 2026, GP, part K; track 6, branch dec11-t6-yarn; not merged)

Part K: a yarn with no price yet is left out of the master-against-market rows (`rules/dashboard.py`), never NaN.

## Two saves of the rates at once: one refused, no change lost (10 Dec 2026, improvement round track 1; not merged)

`table(sheet)` (GET /api/table/{sheet}) also gives `rate_version`, the rate version the table was read at, which the pages send back with a save (BE-Rates).

Checked: check_server's part "rates" (checks/rate_conflict_checks.py: two saves from the same version give one success and one 409 with the first change kept, also inside the write itself; a stale cotton price refused; six requests after a change read the rate master once), check_browser's section "rates" (checks/rate_conflict_browser.py: the 409 shown on a Rate card chip, every typed figure kept, nothing saved).

## Repo clean-up (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "Repo clean-up"; not merged)

GP: no real supplier or mill name, vendor number or business figure stays in the repository, so that a later history rewrite can scrub old commits with one fixed list; real mill names were replaced by made-up ones ("MU ...") throughout. `rules/dashboard.py`: the card carries the dobby and finish upcharges and the first Mill_Sheet_Terms row from the rate
master, so the page's answers name no mill and no figure of their own. Checked: check_server smoke and rates parts.

## Part Home money (3 Dec 2026, branch claude/sleepy-dirac-dknzrp-home; GP's decision of 3 Dec 2026)

Home gets a money row and "Negotiate first", like iFactory's Overview, on RightPrice's own rules (the iFactory gap study,
the Dashboard's P1 rows). `rules/home_money.py`, plugged in through `foundation/parts.py` (one line in server.py and in
mcp_server.py; docs/adr/0017): `GET /api/home/money` (page:dashboard; `limit`, 10 by default, 0 for all) and the
assistant's read-only `home_money_tiles`. No formula of its own:

- **Above the range, firm**: the purchases of the last 12 months (bulk 331/M33) of a code whose Right cost verdict is Push
  and firm (the supplier page's verdict), each judged by the group page's classifier (`fab_groups.judged`, `classify`,
  `well_above`, split out of `history()` for this): bar = the higher of the Fab group's range top and the code's own reliable
  should-cost + freight; (price − bar) × metres on the "well above" ones. The same rupees as the group pages' "Priced well
  above the group" for those codes. Firm Push codes with no such purchase (above the range against should-cost, inside what
  the group usually pays; or no group range yet) and the unsure Push ones are listed apart, never added. The supplier pages'
  own figure (against should-cost alone) is said under "How this is worked out".
- **n of m codes above the range**: n the codes counted; m the accuracy tile's "fabrics costed and bought".
- **Paid against should-cost**: `supplier._bought_line` over every purchase row (the Supplier list's own figure, all mills).
- **Every 1% on price**: 1% of Σ price × metres over `brain.lines()` in the period (bulk, rupees a metre; samples, ZLOI,
  imports, per-kilo lines and held prices out); the base, metres and period are said.

On the made-up purchases (checks/fixtures/made_up.py, today fixed at 28 Nov 2026): Rs 21.83 lakh on 12 codes (24
purchases), 12 of 180 codes, +3.4% (Rs 224.59 against Rs 217.21 a metre over 5,39,928 m), every 1% = Rs 12.37 lakh on
Rs 12.37 crore bought (5,53,878 m, 407 lines). Against should-cost alone the supplier pages say Rs 23.41 lakh on 13 codes.

Checks: check_server part `home_money` (checks/home_money_checks.py: over every Fab group and every mill, each row is its
group page's well-above purchases, its verdict and gap its supplier page's, the mills' line the Supplier list's, m the
accuracy tile's, the 1% base Right cost's rows' value and bulk lines only, the draft, the permission, the assistant);
check_browser section `home_money` (checks/home_money_browser.py: a computer and an iPhone 13).

## Part F1, "the brain" (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-f1; GP's decisions of 1 Dec 2026)

The fit by fabric type and the Dashboard's panels are `dashboard.fit_stats(rows, period)` over every purchase costed, worked
out by the brain's job and kept with its run (`dashboard.fit()` reads the last); `/api/insights` answers `fit` (was
`pilot`) and `fit_rates`, and `freight`. `/api/pilot`, `dashboard.pilot()`, `_pilot_insights` and `in_period` are gone.

**The first test's learnings, kept here** (pilot/Pilot_Results.xlsx and Proposed_Rate_Changes.xlsx, deleted on 1 Dec 2026;
in git history): funnel 4,495 priced bulk materials, 4,465 woven, 2,037 100% cotton, 1,696 costed; median gap +1.0%, 54%
within 10%, 79% within 20%; held-back third −0.4% / 52% within 10%. Fit by type: Yarn Dyed dobby +1.6% (331), twill +2.2%
(270), plain −10.4% (223, over-costed: the Amsler 24s quote), oxford −0.7%; Piece Dyed plain +2.0%, twill +4.4%, satin
+4.7%; Printed satin +0.1%, twill −7.0%, plain −22.3% (the Rs 390/kg printing rate looks high); Yarn Dyed jacquard +46.6%
(33). The calibration draft gained nothing on held-back cloth (−0.4% to −1.6%, within 10% 52.4% to 53.6%): not applied
(docs/HELD_BACK_SPLITS.md).

No section of the old PROGRESS.md was about this block alone, and none names its files; see [docs/HISTORY.md](../HISTORY.md).
