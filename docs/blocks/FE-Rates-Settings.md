# FE-Rates-Settings: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-rates-settings). Prices > Calculation settings (`#settings`, `web/pages/settings.js`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## The saved line (17 Dec 2026, branch claude/project-thread-a0atyo; GP's 17 Dec 2026 plan, stage 1; not merged)

"Saved <date, time>" only (FE-Kit's savedLine); the change note in Versions, which the Versions button opens.

## "PPI is" dropped (16 Dec 2026, branch claude/newcost-elements; GP's card "Drop the setting, keep today"; not merged)

Calculation settings no longer shows "PPI is" or "Finishing shrinkage" (the rows stay in the table, out of sight; a Save keeps them). Checked: checks/p2_browser.py.

## Fixes on the page (13 Dec 2026, branch look13-track6-fixes; GP's fixes 2 and 3)

- "Last saved ... by" shows the person's name, the address in the hover (FE-Kit's savedLine). settings.css: the columns
  start from their least width (flex-basis min-content), so a column goes under the others only when the least widths do
  not fit: never a sideways scroll of the page.

## Stage 1 review fixes (12 Dec 2026, branch dec11-stage1; the cold review of stage 1; not merged)

Create cost checks' Open asks first when boxes are unsaved (RPRates.leaveTo).

## Dec 11 review fixes: after "Rates saved. Tool unsure not saved" (12 Dec 2026, branch dec11-t3-sheets; the lead's cold review; not merged)

The page is read again (the rate tables' figures and version as saved), and only Tool unsure's boxes come back as typed, with the message: the next Save sends Tool unsure alone, no conflict, no saved rate undone. Tool unsure sends only its changed values, as numbers by the one number rule. Confirm review: the kept Tool unsure boxes and message are taken and cleared at the top of the next draw, and used only on the same view, so a failed read or the checks view never brings back stale ones.

## Dec 11 part G: Calculation settings as one sheet (12 Dec 2026, branch dec11-t3-sheets; GP's spec docs/specs/dec11.md part G, picture 09, answer 5a; not merged)

The chips go. Three columns: General (a number a box, a choice a drop-down, each Note behind its row's ⓘ, every digit as stored; the two placeholder switches under "Details for an admin") and Tool unsure (all 7, each with its unit and ⓘ), then the Create cost checks line ("Weave merge suggestions: N to decide · Open", do:edit_rates only); Weave list (Weave group a drop-down, the first 16 then "Show all N", + Row); Content groups (read only, every column but "Costed in this version"). Supplier cost ratios across the full width below (figures as boxes, + Row, keyed Supplier + Year, Source off the screen and written by the Save's source line). One Save: PUT /api/tables for the rate tables, then Tool unsure through POST /api/app-settings; if that is refused: "Rates saved. Tool unsure not saved: <why>", its boxes kept. `#settings/checks` still draws the Create cost checks page.

Checked: blocks_check ALL OK, node --check, ruff; check_browser with RIGHTPRICE_CHECK_BLOCKS=FE-Rates-RateCard,FE-Rates-Shared,FE-Rates-Freight,FE-Rates-Settings (three shards), its sections "rates" (checks/rates_browser.py, rewritten for the sheets: items 2, 5, 6, check 17's column fit at 1366 x 900, the old addresses, an iPhone 13; checks/rate_conflict_browser.py: two tables typed, someone saving meanwhile, neither saved, both kept) and "millcards" (checks/millcards_browser.py, rewritten: items 3 and 4); Qlty-1 177.16 before and after on the made-up rates.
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
