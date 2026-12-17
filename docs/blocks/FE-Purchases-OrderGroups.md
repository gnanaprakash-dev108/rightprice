# FE-Purchases-OrderGroups: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-purchases-ordergroups). Purchases > Order > Order group: one row per purchase order (#order-groups).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## A return order's figures in brackets (17 Dec 2026, branch claude/project-thread-a0atyo; GP's 17 Dec 2026 plan "Market prices like a trading app", stage 1; not merged)

Metres and Value Rs below 0 (an order of returns) in brackets and red (FE-Kit's bracketNeg). The line under the tabs is behind the ⓘ (FE-Purchases-Shared's head).

## One scroll (13 Dec 2026, branch look13-track6-fixes; GP's fix 3)

- The table asks for `grow: true` (FE-Kit's ag-table.js): its box is as tall as its rows, the page the one scroll; the next
  hundred come as the page's own scroll reaches the last row. Avg Rs/m no longer cut (FE-Kit's scroll bars counted).

## A row's click on AG Grid's table (12 Dec 2026, branch dec11-integration; Dec 11 C15, track 1's second step; not merged)

- A row's click reads AG Grid's row as well as today's; the pointer cursor on AG Grid's rows (purchases-order-groups.css).

## The block is made (12 Dec 2026, branch dec11-t5-purchases; GP's Dec 11 job, part J9-J13, answer D7)

- New page Purchases › Order › Order group (`#order-groups`, page:purchase_lines): one row per purchase order number over the
  lines Order › Order's view and filters keep (the same Filters panel, saved views and search, shared in
  purchases-shared.js). Columns: Order (in full), Date (its earliest line), Mill (of most metres, "+N" for the others),
  Lines, Fabric codes (the first and "+N", all of them in the hover), Metres, Value Rs, Avg Rs/m; an ⓘ on Metres for the
  lines in kg or pieces left out, and on Value Rs for the lines with no rupee value (no exchange rate for their month, or
  no price). Sorted on the server by Order, Date, Mill, Lines, Metres; 100 at a time; Export as shown; cards on a phone.
- A row's click opens Order › Order on that order's lines only (the exact "po" filter, in the address), with this page's
  other filters.
- Its own style file (purchases-order-groups.css). The tab row and its "Order group" chip are FE-Shell's (track 1).

Review fixes (11 Dec 2026): a row's click carries the search too; exact search matches the order number or a fabric code;
the Mill words come from the server (as the download writes them); the Metres ⓘ counts lines not in metres apart from
lines with no quantity.

Checked: check_server ordergroups (checks/ordergroups_checks.py), check_browser ordergroups (checks/ordergroups_browser.py),
blocks_check, ruff, node --check.
