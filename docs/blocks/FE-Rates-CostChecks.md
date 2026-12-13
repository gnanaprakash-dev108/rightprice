# FE-Rates-CostChecks: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-rates-costchecks). Prices > Calculation settings > Create cost checks (`#cost-checks`, `web/pages/costchecks.js`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## New look, track 5 (13 Dec 2026, branch look13-track5-admin; GP approved the build on 13 Dec 2026; not merged)

Create cost checks: Web Awesome's buttons (Keep separate, Merge, Undo, Save) and drop-down (the name kept); the 13 px text of the cost differences to Look v2's 14 px body; each pair's names body 14/600 (it was the 12 px label style). The limits' figure boxes stay plain, as every sheet's.

Look only: no figure, rate or rule changed. Checked: ruff, node --check, tools/blocks_check.py, check_browser for these blocks; screenshots at 1366 x 800 and an iPhone 13.

## Look v2 frame pass: the leftovers between the shared files and the pages (10 Dec 2026, branch look-frame; GP's "Look v2" in CLAUDE.md rule 5, after the cold UI/UX review; not merged)

- Its own style file, `web/pages/costchecks.css`: its rules moved as they were from FE-Kit (web/pages/common.css) and FE-Rates-Shared, merged (the pairs: a line between, no card).

Checked: blocks_check ALL OK, ruff, node --check; check_browser (RIGHTPRICE_CHECK_BLOCKS=FE-Shell,FE-Kit, three shards), with section 1's new checks "Look v2 frame pass:" (one left edge, Purchases' one tab row, the offline wording).

## Look v2, step 2, the rates group (10 Dec 2026, branch look-g3; GP's approval of the cold UI/UX review of 10 Dec 2026; not merged)

No card in a card: drawn inside Calculation settings' chip card, its weave pairs and its folds (Decided, Record of decisions) are blocks with a line between them, not cards. The page's line kept to 80 characters: "Nothing here changes a rate." moved behind the ⓘ. On a phone Create cost's limits are one card a figure, boxes and buttons 44 px. Its rules sit in web/pages/rates-shared.css (cc-pair, cc-fold, cc-limits) as it has no style file of its own. Screens only: no request, rate, rule or figure changes. Checked: blocks_check, ruff, node --check, check_browser for the Rates blocks; screenshots before and after at 1280, 1440, 1920 and on an iPhone 13 on a throwaway app with made-up data.

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

Every date and time on this page now goes through FE-Kit's `RP.kit.day` ("09 Dec 26") or `RP.kit.when` ("09 Dec 26 9:05 PM"), India time whatever the device's zone; a time kept without a zone is UTC. Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## IA v3 part E, Rates and settings (9 Dec 2026, branch claude/peaceful-gates-22pf80-t3-rates; GP's spec docs/specs/ia-v3.md part E and the check round's answers; not merged)

Drawn in Calculation settings' Create cost checks chip (`#settings/checks`; `#cost-checks` opens it there). Its method and the limits' rule behind ⓘs (CLAUDE.md rule 5). Nothing else changed. Checked: check_browser rates, package_d.

## One block per page (7 Dec 2026, branch split-prc; GP: "one block per page"; not merged)

A block of its own since 7 Dec 2026 (one block per page), its code moved as is. Its history before then is in [FE-Prices-Shared](FE-Prices-Shared.md).
