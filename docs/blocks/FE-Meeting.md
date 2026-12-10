# FE-Meeting: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-meeting). The meeting sheets (`#meeting`, `#meeting/<a mill>`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Look v2, step 2, group "home" (10 Dec 2026, branch look-g1 from claude/look-1796912143; GP approved after the cold UI/UX review; not merged)

The mills' list: one line under the title, the lead in full and the method behind the ⓘ. The printed sheet is unchanged.

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

Every date and time on this page now goes through FE-Kit's `RP.kit.day` ("09 Dec 26") or `RP.kit.when` ("09 Dec 26 9:05 PM"), India time whatever the device's zone; a time kept without a zone is UTC. The meeting's date box starts on India's today. Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## One block per page (7 Dec 2026, branch split-rc; GP's decision "one block per page"; not merged)

Split from FE-NegoDesk (GP: each page its own front-end block, its code moved as is): the page's code, moved as it was from `web/pages/rightcost-nego.js` to `web/pages/rightcost-meeting.js`; the helpers it shares with #club (`shown`, `notYet`) are `RP_RC` in `rightcost-shared.js`. Its history before this is [FE-NegoDesk.md](FE-NegoDesk.md).
