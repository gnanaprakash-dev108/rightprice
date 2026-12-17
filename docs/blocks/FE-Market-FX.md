# FE-Market-FX: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-market-fx). Prices > Exchange rates (`#fx`, `web/pages/fx.js`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Exchange rates fetched every working day (17 Dec 2026, branch fx17; GP's "Market prices like a trading app", stage 2, approved A-E; not merged)

Picture 2: the whole width in two columns. Left: a tile each for USD and EUR (the last FBIL rate, its change and % 1D, the palette's green or red; the month's rate where no daily rate is in), and one hand-drawn line chart of both with 1M / 6M / 1Y / 5Y / All (the daily rates; the months' rates before the first of them). Right: the month table (Month, USD, Change, EUR, Change, Import lines), the newest first. "Rates in force, with their source" and "Kept, not in force" folded under it (the Entered-by names kept). One line "FBIL reference rate · fetched <when>"; the rest behind the ⓘ. One column on a phone. Checked: check_browser market (fx_pages, desktop and phone; fx_names waits for its folded table); screenshots in dec17/stage2.

## Names, not e-mails, track 14 package C (13 Dec 2026, branch look14-c; GP approved, with the server change; not merged)

Entered by: the person's name, the e-mail in its hover (RP.kit.byWho), put into the dataTable's cells once drawn (dataTable's cells are words only). Checked: check_browser market (new check fx_names: a Viewer and an admin). Look only on the pages: no figure, rate or costing rule changed.

## The new look (13 Dec 2026, branch look13-track2-market; GP's approval of the new look for the remaining pages, after the live review of 13 Dec 2026; not merged)

- The two tables hug their columns and the page scrolls (no box of their own), the live review.

Checked: check_browser (the Market blocks); screenshots.

## Look v2 frame pass: the leftovers between the shared files and the pages (10 Dec 2026, branch look-frame; GP's "Look v2" in CLAUDE.md rule 5, after the cold UI/UX review; not merged)

- Its own style file, `web/pages/fx.css`: the line beside "What the purchase history needs" sits on its heading's line (it hung 10 px high). The 16 px side inset gone (FE-Kit's one left edge).

Checked: blocks_check ALL OK, ruff, node --check; check_browser (RIGHTPRICE_CHECK_BLOCKS=FE-Shell,FE-Kit, three shards), with section 1's new checks "Look v2 frame pass:" (one left edge, Purchases' one tab row, the offline wording).

## IA v3 part D, Market prices (9 Dec 2026, branch claude/peaceful-gates-22pf80-t2-market; docs/specs/ia-v3.md D1-D11, picture 02, check round 36; not merged)

Exchange rates keeps the list; its two forms (Enter a rate, Bring in a table of rates) moved to Bring in exchange rates (FE-Market-FXIn, `#fx-in`). The explanation behind the ⓘ. Checked: check_browser market, 3 (exchange rate entry on `#fx-in`).

## One block per page (7 Dec 2026, branch split-prc; GP: "one block per page"; not merged)

A block of its own since 7 Dec 2026 (one block per page), its code moved as is. Its history before then is in [FE-Prices-Shared](FE-Prices-Shared.md).
