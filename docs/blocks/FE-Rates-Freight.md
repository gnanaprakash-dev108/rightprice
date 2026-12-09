# FE-Rates-Freight: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-rates-freight). Prices > Freight rates (`#freight`, `web/pages/freight.js`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## IA v3 part F's screens: a rate card per mill (9 Dec 2026, branch claude/peaceful-gates-22pf80-t4-screens; GP's spec docs/specs/ia-v3.md part F, picture 03, answers 24 to 40 with GP's 26, 33 and 35, GP's answer 2 before the build; not merged)

The Mill picker lists every mill with a lane (answer 30; its pick kept apart from the Rate card's); a mill picked shows its lanes and rates only (`GET /api/freight-rates?mill=`). Standard rates show every lane and Standard's Default Rs per kg line (F4, answers 31 and 32): not set at first, else the rate in force and since when, an editor's boxes (`POST /api/freight-rates/default`, dated, never over an earlier one) and its history. Its own style file `web/pages/freight.css`. No rate changes. Checked: check_browser millcards, rates.

## IA v3 part E, Rates and settings (9 Dec 2026, branch claude/peaceful-gates-22pf80-t3-rates; GP's spec docs/specs/ia-v3.md part E and the check round's answers; not merged)

Today's Freight rates page renamed Freight charges (E4), with the Mill picker at the top right (E6; Standard rates until part F). The page says one line (a warning while no lane has a rate); the basis and how a rate a kilo becomes rupees a metre, and the template's instructions, are behind ⓘs. Opens with page:rates (E7). Rates and lanes unchanged. Checked: check_browser rates.

## One block per page (7 Dec 2026, branch split-prc; GP: "one block per page"; not merged)

A block of its own since 7 Dec 2026 (one block per page), its code moved as is. Its history before then is in [FE-Prices-Shared](FE-Prices-Shared.md).
