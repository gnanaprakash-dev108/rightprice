# FE-Purchases-Lines: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-purchases-lines). Purchases > Purchase lines: every stored line, filtered (#purchase-lines).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Returns tagged, Bulk / Sample / Return chips, opens on Bulk (17 Dec 2026, branch claude/project-thread-a0atyo; GP's 17 Dec 2026 plan "Market prices like a trading app", stage 1; not merged)

GP: "Return lines (series 930) show a red Return tag and their figures in brackets; Purchases › Order opens on Bulk, with Bulk / Sample / Return chips." A line of order type Return has a red Return tag in Order type, its quantity and Value Rs in brackets and red (FE-Kit's bracketNeg). The page's Default view is order type Bulk (it was the lines that count, still a view); the chips beside "Showing …" set the order type in one click (the other filters kept, but Counts), the chip on clicked again takes it off. A browser kept on "Lines that count" by the old default opens on Bulk once (`rp-plines-bulk`). The line under the tabs is behind the ⓘ. Checked: plines_browser (views, chips, a return line).

## Dec 11 job, part J (12 Dec 2026, branch dec11-t5-purchases; GP's Purchases as Order / Fabric / Supplier, J4 and J9-J13)

- Purchases › Order › Order: the title Purchases, the crumb "Purchases › Order", the browser tab "Order · Purchases" (the code, address and table id keep their names). A new exact filter "Order" (po=<order>, in the address and the Filters panel: the chip "Order: <number>"): an Order group row opens this page on that order's lines only, with the group's other filters. The filters, views and the words above the table now come from purchases-shared.js (one copy with Order group).
- Review fixes: the order (po) lives in the address only, never in the view kept in this browser (the tab row's Order opens the kept view without it); an order opened from Order group takes the search it carries, or none, in place of Order's own earlier search. Exact search matches an order number too ("Exact").

Checked: check_server ordergroups and access, check_browser ordergroups (and the title and crumb checks moved to the new names), blocks_check, ruff, node --check.

## Look v2 frame pass: the leftovers between the shared files and the pages (10 Dec 2026, branch look-frame; GP's "Look v2" in CLAUDE.md rule 5, after the cold UI/UX review; not merged)

- The ⓘ of "Showing the lines that count in prices" is named "About the lines shown".

Checked: blocks_check ALL OK, ruff, node --check; check_browser (RIGHTPRICE_CHECK_BLOCKS=FE-Shell,FE-Kit, three shards), with section 1's new checks "Look v2 frame pass:" (one left edge, Purchases' one tab row, the offline wording).

## Look v2, step 2: less text, clean type (10 Dec 2026, branch look-g4)

One line under the title; the rest and the "lines that count" sentence behind an ⓘ. On a phone the table keeps its own paging ("Scroll for the next…"); a card shows one price (Rs added only for a foreign currency) and the mill with the Fab group. Price and Price Rs are two fields (as ordered, and in rupees): both columns stay on the desktop list. The Order types note moved into an ⓘ.

No figure, rule or calculation changed. Checked: blocks_check, ruff, node --check, check_browser for the Purchases, Suppliers, Uploads, Users, Notifications and admin blocks; screenshots at 1440 and iPhone 13.

## The block split (7 Dec 2026, branch split-pur; GP approved: one front-end block a page)

Made from FE-Purchases (web/purchases.js), moved as is: nothing a person sees or does changed. Its earlier history is in [FE-Purchases-Shared](FE-Purchases-Shared.md).
