# BE-Dashboard: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#be-dashboard). The Dashboard's figures and insights, the rate tables shown read-only, cotton prices, the pilot results, and the fabric-type statistics (the range against should-cost) the verdicts rest on.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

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
