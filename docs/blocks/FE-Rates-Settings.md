# FE-Rates-Settings: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-rates-settings). Prices > Calculation settings (`#settings`, `web/pages/settings.js`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## No finishing shrinkage on the warp (12 Dec 2026, GP; track 6, branch dec11-t6-yarn; not merged)

GP, 12 Dec 2026: no finishing shrinkage on the warp. A header comment only (`web/pages/settings.js`).

## Look v2, step 2, the rates group (10 Dec 2026, branch look-g3; GP's approval of the cold UI/UX review of 10 Dec 2026; not merged)

Readable text kept to about 960 px on a wide screen (the page's line, the General chip's settings and notes, Tool unsure's thresholds; the other chips' wide tables keep the card's width). On a phone the General chip's settings are stacked: the setting's name above its value, the note as a caption, a line between them (no card in the chip's card). The table headers' own text-transform override was dropped (in FE-Rates-Shared): the header style is step 1's shared rule. Screens only: no request, rate, rule or figure changes. Checked: blocks_check, ruff, node --check, check_browser for the Rates blocks; screenshots before and after at 1280, 1440, 1920 and on an iPhone 13 on a throwaway app with made-up data.

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

Every date and time on this page now goes through FE-Kit's `RP.kit.day` ("09 Dec 26") or `RP.kit.when` ("09 Dec 26 9:05 PM"), India time whatever the device's zone; a time kept without a zone is UTC. Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## IA v3 part E, Rates and settings (9 Dec 2026, branch claude/peaceful-gates-22pf80-t3-rates; GP's spec docs/specs/ia-v3.md part E and the check round's answers; not merged)

Calculation settings in chips (E5): General (Settings) · Supplier cost ratios · Weave list · Content groups · Create cost checks (the Create cost checks page drawn in its chip, for an admin or a rates editor, as before) · Tool unsure (Right cost's thresholds). Mill tiers and Order size slabs moved to the Rate card. No Mill picker (GP's answer 35: a mill's Finishing shrinkage is edited on its Rate card's Finishing chip, part F). `#rates/Weaves`, `#rates/Content_Groups` and `#cost-checks` open their chips here. The explanations went behind an ⓘ. Opens with page:rates (E7). Checked: check_browser rates, p2, 2-packageb, package_d.

## One block per page (7 Dec 2026, branch split-prc; GP: "one block per page"; not merged)

A block of its own since 7 Dec 2026 (one block per page), its code moved as is. Its history before then is in [FE-Prices-Shared](FE-Prices-Shared.md).
