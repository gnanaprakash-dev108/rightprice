# FE-Rates-Freight: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-rates-freight). Prices > Freight rates (`#freight`, `web/pages/freight.js`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## History's By column by name (13 Dec 2026, branch look13-track6-fixes; GP's fix 2)

- History's By shows the person's name, the address in the hover (else the address).
- freight.css: the columns start from their least width; the right column goes under the lanes when they do not fit side
  by side, never a sideways scroll of the page (the mill names were cut by the page's edge, GP's fix 1).

## Stage 1 review fixes (12 Dec 2026, branch dec11-stage1; the cold review of stage 1; not merged)

Bring in asks first when boxes are unsaved (its reload would drop them). History names a lane with its factory location: "<mill> (<location>) to <plant>". A location change refused by the server (a code with rates kept under its location) shows its words on Save.

## Dec 11 review fixes: factory locations (12 Dec 2026, branch dec11-t3-sheets; the lead's cold review; not merged)

A lane with no supplier code has no location box. A location typed on one lane fills its code's other lanes as one change (they follow it, not counted again); Esc on that lane puts them all back. A rate such as "3,25" is marked and refused naming the lane.

## Dec 11 part F: Freight charges as one sheet for every mill (12 Dec 2026, branch dec11-t3-sheets; GP's spec docs/specs/dec11.md part F, picture 08, answer 3a; not merged)

No Mill picker. Left: the lanes (Mill, Supplier code, Factory location, Plant, Rs/kg, From) with a search box; Factory location, Rs/kg and From are boxes (From blank: today; a rate typed with From untouched holds from today). A lane on the Default shows an empty box and "Default" in grey. A factory location typed on one lane fills every lane of that supplier code before Save (answer 3a). Right: Default Rs/kg, Excel template (Download, Bring in), History (Lane, Rs/kg, From, By; newest first). One Save: POST /api/freight-rates/batch (the changed lanes, the locations, the Default), first sent as a check; no source line, no Versions. The per-lane Edit pop-up and the Found by, Lines, Metres and Last ordered columns go. On a phone each lane is a short card.

Checked: blocks_check ALL OK, node --check, ruff; check_browser with RIGHTPRICE_CHECK_BLOCKS=FE-Rates-RateCard,FE-Rates-Shared,FE-Rates-Freight,FE-Rates-Settings (three shards), its sections "rates" (checks/rates_browser.py, rewritten for the sheets: items 2, 5, 6, check 17's column fit at 1366 x 900, the old addresses, an iPhone 13; checks/rate_conflict_browser.py: two tables typed, someone saving meanwhile, neither saved, both kept) and "millcards" (checks/millcards_browser.py, rewritten: items 3 and 4); Qlty-1 177.16 before and after on the made-up rates.

## Look v2 frame pass: the leftovers between the shared files and the pages (10 Dec 2026, branch look-frame; GP's "Look v2" in CLAUDE.md rule 5, after the cold UI/UX review; not merged)

- No change to the page: section 1 of check_browser now checks its one left edge (Check tags: 1 added).

Checked: blocks_check ALL OK.

## Look v2, step 2, the rates group (10 Dec 2026, branch look-g3; GP's approval of the cold UI/UX review of 10 Dec 2026; not merged)

The lanes are a read table that fits the width (it was cut off at 1280 with 14 boxes and 14 Saves on its rows): an editor's Edit on a row opens one small form for that lane, its rate with the day it holds from and its factory location, each with its own Save (the same requests, the same rules and the same toasts as before). A date box shows the day it holds in the app's style beside it ("dd Mon yy", blank: today), on the form and on the Default line. On a phone each lane is a card (each figure under its heading's name), Edit 44 px. The page's line kept to 80 characters ("No lane has a rate yet (0 of 7)."): the rest of the warning, and the lanes' caption, moved behind the ⓘ. Its own 15 px and 14 px font sizes dropped. Screens only: no request, rate, rule or figure changes. Checked: blocks_check, ruff, node --check, check_browser for the Rates blocks; screenshots before and after at 1280, 1440, 1920 and on an iPhone 13 on a throwaway app with made-up data.

## IA v3 part F's screens: a rate card per mill (9 Dec 2026, branch claude/peaceful-gates-22pf80-t4-screens; GP's spec docs/specs/ia-v3.md part F, picture 03, answers 24 to 40 with GP's 26, 33 and 35, GP's answer 2 before the build; not merged)

The Mill picker lists every mill with a lane (answer 30; its pick kept apart from the Rate card's); a mill picked shows its lanes and rates only (`GET /api/freight-rates?mill=`). Standard rates show every lane and Standard's Default Rs per kg line (F4, answers 31 and 32): not set at first, else the rate in force and since when, an editor's boxes (`POST /api/freight-rates/default`, dated, never over an earlier one) and its history. Its own style file `web/pages/freight.css`. No rate changes. Checked: check_browser millcards, rates.

## IA v3 part E, Rates and settings (9 Dec 2026, branch claude/peaceful-gates-22pf80-t3-rates; GP's spec docs/specs/ia-v3.md part E and the check round's answers; not merged)

Today's Freight rates page renamed Freight charges (E4), with the Mill picker at the top right (E6; Standard rates until part F). The page says one line (a warning while no lane has a rate); the basis and how a rate a kilo becomes rupees a metre, and the template's instructions, are behind ⓘs. Opens with page:rates (E7). Rates and lanes unchanged. Checked: check_browser rates.

## One block per page (7 Dec 2026, branch split-prc; GP: "one block per page"; not merged)

A block of its own since 7 Dec 2026 (one block per page), its code moved as is. Its history before then is in [FE-Prices-Shared](FE-Prices-Shared.md).
