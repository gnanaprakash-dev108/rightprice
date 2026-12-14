# BE-FabGroups: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#be-fabgroups). Fab groups: the same construction in any colour across mills, their price range over a period, merges, and "Paid for similar cloth".

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## GP's cost table, stage 2 (14 Dec 2026, branch rc14-tables; FE-Rates-Ratecard brief parts T, M; GP's answers Q1-Q6; not merged)

`grouping.weave_group` gives the seven weave types, the Weaves table first where it is passed; `weave_of` the weave a spelling
is costed as.

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

`fab_groups.today()` is the clock's India day (RIGHTPRICE_TODAY still fixes it for the checks); a period's label is in the one style. Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## Part F3-A, one table tool on the big lists (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

GP's decision: grow Right cost's table into one shared table tool and use it on the five big lists (Right cost's list, the Supplier list, the Fab groups, Purchase lines, the Fab library). No figure, rule or permission changed; the desktop side panel is as it was. `GET /api/groups` goes through `rules/table_tool.py groups_view`: as before when no window is asked; else a page, searched as the page searched (a code, F12 for F0012, or words of the construction), filtered by `recent`, sorted on the server, with `total`. New `GET /api/groups/download` (page:groups). The groups themselves (`rules/fab_groups.py`) are untouched. Checked: check_server part f3.

## Blends: the cold review of PR 59 (3 Dec 2026, branch claude/sleepy-dirac-dknzrp-blends)

A blend on rates not confirmed yet (a fibre on a placeholder yarn, or a fibre factor still a placeholder: `blends.unconfirmed`)
sets no bar anywhere: it is left out of the fit by fabric type (`brain.stats_rows`, so the usual range every cotton verdict
uses is the cotton's own; on the seed copy every cotton code's band and trust are the same before and after the branch), out of
a Fab group's reliable should-costs (`fab_groups.not_reliable`: classify's bar, the codes relied on, the weighted should-cost),
and out of a mill's should-cost and gap (`supplier._bought_line`, with `rightcost.blend_unsure`; the list, the mill's page and
Home agree). A blend joins all of them once all its fibres and factors are confirmed. Cotton is unchanged. Checked:
checks/check_blends.py reliability_checks.

## Part Home money (3 Dec 2026, branch claude/sleepy-dirac-dknzrp-home)

`history()`'s judging of a group's purchases moved, unchanged, into `judged(got, p)` (the period's lines, the implausible
ones held apart, the range, the should-costs, the reliable codes, `classify`'s buckets and bars) and `well_above(j)` (the
"Priced well above the group" rows), so Home's money row (rules/home_money.py) takes its rupees from the same code as the
group page. No figure of the group page changed (check_server's group checks).

## Part F1, "the brain" (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-f1; GP's decisions of 1 Dec 2026)

Group numbers are shown **F0001** onward (`data_purchases.shown_code`); the stored `Fab-0001` never changes (the same
construction keeps its number, a new one takes the next, none renumbered); `fab_groups.norm` reads F0001, Fab-0001, f1 in
addresses, merges and searches (`purchase_lines` filters by the stored code). A group page says what was returned to the
supplier (series 930: "Returned to supplier: n lines, these constructions", `returns_summary`) and the freight basis.

No section of the old PROGRESS.md was about this block alone. Its history is in the sections listed below (they mention its files).

## Also in other notes and the history

Sections that mention this block's files (`fab_groups.py`, `grouping.py`):

- [UI package A: Right cost made readable (30 Nov, branch claude/sleepy-dirac-dknzrp-uiA)](FE-RightCost-List.md#ui-package-a-right-cost-made-readable-30-nov-branch-claudesleepy-dirac-dknzrp-uia) (FE-RightCost-List)
- [UI package B: numbers that could mislead a buyer (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-uiB)](BE-RightCost.md#ui-package-b-numbers-that-could-mislead-a-buyer-30-nov-2026-branch-claudesleepy-dirac-dknzrp-uib) (BE-RightCost)
- [Named blocks, step 1: the map (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-blocks1; GP approved)](DOCS.md#named-blocks-step-1-the-map-1-dec-2026-branch-claudesleepy-dirac-dknzrp-blocks1-gp-approved) (DOCS)
