# FE-RightCost-Uploads: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-rightcost-uploads). Right cost > Uploads (`#uploads`): the uploads kept, the mills' rate cards, the templates, an admin's settings.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## No explanation text (17 Dec 2026, branch claude/project-thread-a0atyo; GP's 17 Dec 2026 plan "Market prices like a trading app", stage 1; not merged)

Mills' sheet terms read, Layouts kept and Settings: their line behind an ⓘ beside the heading.

## Plain words on Right cost and New cost (16 Dec 2026, branch claude/plain-words; GP's "Stage 4"; not merged)

GP: "the build needs to be bridged to humans in a simple way without compromising the result". Only the words a person reads change: no stored value, API field, filter or saved-view key, upload template column, assistant answer or figure. Quote uploads: "Rows now" reads "Lines added" (the column and the card); the kind and label "Added from Create cost" read "Added from New cost" (the Kind filter keeps the stored value). Checked: the browser checks of these blocks.

## Names, not e-mails, track 14 package C (13 Dec 2026, branch look14-c; GP approved, with the server change; not merged)

Uploaded by, Saved by (layouts kept), each upload's card and the settings' Last changed: the name, the e-mail in its hover (RP.kit.byWho); search, sort and export by the name. Look only on the pages: no figure, rate or costing rule changed.

## Look v2, step 2, group "home" (10 Dec 2026, branch look-g1 from claude/look-1796912143; GP approved after the cold UI/UX review; not merged)

One line under the title; the lead in full and the method behind the ⓘ. The lists' headers 600 (were 800), cells 13 px.

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

Every date and time on this page now goes through FE-Kit's `RP.kit.day` ("09 Dec 26") or `RP.kit.when` ("09 Dec 26 9:05 PM"), India time whatever the device's zone; a time kept without a zone is UTC. Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## IA v3, part G: Right cost (9 Dec 2026, branch claude/peaceful-gates-22pf80-t5-rightcost; GP's spec docs/specs/ia-v3.md part G and answers 2, 3, 6, 7, 11-14, 17, 18, 41; not merged)

The page is "Quote uploads" (part G13), at the same address (#uploads); its table "Mills' rate cards" reads "Mills' sheet terms read" (GP's answer 41). Checked: check_browser 2-calc.

## One block per page (7 Dec 2026, branch split-rc; GP's decision "one block per page"; not merged)

Split from FE-Calculator (GP: each page its own front-end block): `web/pages/uploads.js`, unchanged. Its history before this is FE-Calculator's, now [FE-RightCost-Shared.md](FE-RightCost-Shared.md).
