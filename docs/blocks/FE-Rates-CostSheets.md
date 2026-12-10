# FE-Rates-CostSheets: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-rates-costsheets). Prices > Mill cost sheets (`#costsheets`, `web/pages/costsheets.js`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## IA v3 part F's screens: a rate card per mill (9 Dec 2026, branch claude/peaceful-gates-22pf80-t4-screens; GP's spec docs/specs/ia-v3.md part F, picture 03, answers 24 to 40 with GP's 26, 33 and 35, GP's answer 2 before the build; not merged)

A row from a mill with a card (the server sets it beside that card, GP's answer 28) says so: "should-cost Rs … on Mill A's card", and its figures' column is headed with the card. Checked: check_browser rates (opens).

## IA v3 part E, Rates and settings (9 Dec 2026, branch claude/peaceful-gates-22pf80-t3-rates; GP's spec docs/specs/ia-v3.md part E and the check round's answers; not merged)

The Mill cost sheets tab of Mill rate card as before (E3); its explanations behind ⓘs (CLAUDE.md rule 5). Still page:costsheets; a Viewer no longer has it by default (GP's answer 34). Checked: check_browser rates.

## One block per page (7 Dec 2026, branch split-prc; GP: "one block per page"; not merged)

A block of its own since 7 Dec 2026 (one block per page), its code moved as is. Its history before then is in [FE-Prices-Shared](FE-Prices-Shared.md).
