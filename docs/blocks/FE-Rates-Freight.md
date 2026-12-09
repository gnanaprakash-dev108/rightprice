# FE-Rates-Freight: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-rates-freight). Prices > Freight rates (`#freight`, `web/pages/freight.js`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## IA v3 part E, Rates and settings (9 Dec 2026, branch claude/peaceful-gates-22pf80-t3-rates; GP's spec docs/specs/ia-v3.md part E and the check round's answers; not merged)

Today's Freight rates page renamed Freight charges (E4), with the Mill picker at the top right (E6; Standard rates until part F). The page says one line (a warning while no lane has a rate); the basis and how a rate a kilo becomes rupees a metre, and the template's instructions, are behind ⓘs. Opens with page:rates (E7). Rates and lanes unchanged. Checked: check_browser rates.

## One block per page (7 Dec 2026, branch split-prc; GP: "one block per page"; not merged)

A block of its own since 7 Dec 2026 (one block per page), its code moved as is. Its history before then is in [FE-Prices-Shared](FE-Prices-Shared.md).
