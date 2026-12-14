# FE-Rates-CostSheets: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-rates-costsheets). Prices > Mill cost sheets (`#costsheets`, `web/pages/costsheets.js`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## GP's cost table, stage 2 (14 Dec 2026, branch rc14-tables; FE-Rates-Ratecard brief parts T, M; GP's answers Q1-Q6; not merged)

A weaving draft is shown in paise.

## Its own title (13 Dec 2026, branch look14-b, look review package B; not merged)

- GP: the page was titled "Mill rate card"; it is now "Mill cost sheets" (FE-Shell's CONFIG.sections), crumb Rates and
  settings › Mill cost sheets. No change in this block's files.

## New look, track 5 (13 Dec 2026, branch look13-track5-admin; GP approved the build on 13 Dec 2026; not merged)

Mill cost sheets: the browser's own "Choose File" box replaced by Web Awesome's "Upload a mill's cost sheet" button (the file box #cs-file kept, hidden, so the upload works as before); Cost sheet template, Apply (.cs-apply) and the Remove buttons are Web Awesome's. The drafts' tick boxes stay the table's own.

Look only: no figure, rate or rule changed. Checked: ruff, node --check, tools/blocks_check.py, check_browser for these blocks; screenshots at 1366 x 800 and an iPhone 13.

## Look v2 frame pass: the leftovers between the shared files and the pages (10 Dec 2026, branch look-frame; GP's "Look v2" in CLAUDE.md rule 5, after the cold UI/UX review; not merged)

- Its own style file, `web/pages/costsheets.css`: its phone rules moved as they were from FE-Rates-Shared.

Checked: blocks_check ALL OK, ruff, node --check; check_browser (RIGHTPRICE_CHECK_BLOCKS=FE-Shell,FE-Kit, three shards), with section 1's new checks "Look v2 frame pass:" (one left edge, Purchases' one tab row, the offline wording).

## Look v2, step 2, the rates group (10 Dec 2026, branch look-g3; GP's approval of the cold UI/UX review of 10 Dec 2026; not merged)

One left edge (FE-Rates-Shared). On a phone each draft is a card (Now, Draft and Change side by side, the rest under their headings' names), its tick box a 44 px target; a row's summary reads as lines of text (it was squeezed into columns). The page has no style file of its own (a new one needs a line in the shell's web/rightcost.html): its phone rules sit in web/pages/rates-shared.css under its own classes (cs-drafts, cs-row) until then. Screens only: no request, rate, rule or figure changes. Checked: blocks_check, ruff, node --check, check_browser for the Rates blocks; screenshots before and after at 1280, 1440, 1920 and on an iPhone 13 on a throwaway app with made-up data.

## IA v3 part F's screens: a rate card per mill (9 Dec 2026, branch claude/peaceful-gates-22pf80-t4-screens; GP's spec docs/specs/ia-v3.md part F, picture 03, answers 24 to 40 with GP's 26, 33 and 35, GP's answer 2 before the build; not merged)

A row from a mill with a card (the server sets it beside that card, GP's answer 28) says so: "should-cost Rs … on Mill A's card", and its figures' column is headed with the card. Checked: check_browser rates (opens).

## IA v3 part E, Rates and settings (9 Dec 2026, branch claude/peaceful-gates-22pf80-t3-rates; GP's spec docs/specs/ia-v3.md part E and the check round's answers; not merged)

The Mill cost sheets tab of Mill rate card as before (E3); its explanations behind ⓘs (CLAUDE.md rule 5). Still page:costsheets; a Viewer no longer has it by default (GP's answer 34). Checked: check_browser rates.

## One block per page (7 Dec 2026, branch split-prc; GP: "one block per page"; not merged)

A block of its own since 7 Dec 2026 (one block per page), its code moved as is. Its history before then is in [FE-Prices-Shared](FE-Prices-Shared.md).
