# FE-Market-FXIn: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-market-fxin). Exchange rates > Bring in exchange rates (`#fx-in`, `web/pages/fx-in.js`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## The 1:31 PM rate and big yarn moves (18 Dec 2026, branch rate-push; GP's plan "Messages, @mentions and the 1:31 PM rate", sections 1 and 2b; not merged)

`web/pages/fx-in.js`: the third switch, "1:31 PM notification: USD and EUR", under the 7 AM one on "Fetch every day"; the ⓘ says "from 1:30 PM". Checked: check_browser market (not run by the builder).

## Exchange rates fetched every working day (17 Dec 2026, branch fx17; GP's "Market prices like a trading app", stage 2, approved A-E; not merged)

Picture 3: card "Fetch every day" (the two switches, Source, Fetch time, Last fetch; Fetch now and Upload a file; the page stays an Admin's, page:prices and do:edit_rates) beside "Last 7 fetches" (Date, USD, EUR, Status). Upload a file opens the earlier two forms (Enter a rate, Bring in a table of rates), kept for old months. One column on a phone. Checked: check_browser market (fx_pages: an Admin on a desktop and a phone), section 3 and the look review D1 (the forms opened first).

## The cold review's fixes (13 Dec 2026, branch claude/project-thread-uk0rgw, stage 1; the cold review of stage 1; not merged)

- The source cleared ("No source (a Placeholder)") is now saved as a Placeholder: once Web Awesome has defined the select and it is on the page, its value is read (empty when cleared), never its first source from the value attribute. Every box is named for a screen reader (its label attribute; Web Awesome's own label visually hidden in the flow, no longer display:none).

Checked: check_browser 2-prices (the source cleared, saved as Placeholder; fails on the old code; the boxes' names).

## The new look (13 Dec 2026, branch look13-track2-market; GP's approval of the new look for the remaining pages, after the live review of 13 Dec 2026; not merged)

- Web Awesome's boxes (wa-input), the source (wa-select: cleared means "No source (a Placeholder)"), the buttons (wa-button). The month and the file stay the browser's own boxes. Section titles at 16-18/600.

Checked: check_browser (the Market blocks); screenshots.

## Look v2 frame pass: the leftovers between the shared files and the pages (10 Dec 2026, branch look-frame; GP's "Look v2" in CLAUDE.md rule 5, after the cold UI/UX review; not merged)

- Its own style file, `web/pages/fx-in.css`: the two forms' columns moved out of the script. The 16 px side inset gone (FE-Kit's one left edge).

Checked: blocks_check ALL OK, ruff, node --check; check_browser (RIGHTPRICE_CHECK_BLOCKS=FE-Shell,FE-Kit, three shards), with section 1's new checks "Look v2 frame pass:" (one left edge, Purchases' one tab row, the offline wording).

## IA v3 part D, Market prices (9 Dec 2026, branch claude/peaceful-gates-22pf80-t2-market; docs/specs/ia-v3.md D1-D11, picture 02, check round 36; not merged)

A block of its own: Enter a rate and Bring in a table of rates moved here from Exchange rates as they were (POST /api/fx-rates, /api/fx-rates/import), for do:edit_rates; once saved, Exchange rates opens. Checked: check_browser 3 (exchange rate entry), market (a Viewer sees no Bring in tab).
