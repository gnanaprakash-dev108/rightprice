# FE-Market-CostAhead: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-market-costahead). Prices > Budget (`#budget`, `web/pages/budget.js`, `web/pages/budget.css`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## The cold review's fixes (13 Dec 2026, branch claude/project-thread-uk0rgw, stage 1; the cold review of stage 1; not merged)

- Screen readers: the fabric codes, Fab group, fabric list rows, month ahead and previous month carry their label attribute (the label above each box unchanged).

Checked: check_browser 2-forecast.

## The new look (13 Dec 2026, branch look13-track2-market; GP's approval of the new look for the remaining pages, after the live review of 13 Dec 2026; not merged)

- Web Awesome's controls: the fabric codes (wa-textarea), the Fab group, the fabric list's rows (a multiple wa-select), the months (wa-select), Work out (wa-button). The same choices and defaults (6th month ahead, 12th back), the same request.

Checked: check_browser (the Market blocks; the checks fill `#bg-codes textarea` and click the wa-button); screenshots desktop and iPhone 13.

## Look v2, step 2: Market prices (10 Dec 2026, branch look-g2; GP's approval after the cold UI/UX review; not merged)

The result's two method notes (only the yarn moves; the mill cost sheets' inputs) moved from the page to the ⓘ beside the title. On a phone the fields' selects and button at 44 px. Checked: blocks_check ALL OK, ruff, node --check, check_browser for the Market blocks; screenshots before and after at 1440 and on an iPhone 13 (made-up data).

## IA v3 part D, Market prices (9 Dec 2026, branch claude/peaceful-gates-22pf80-t2-market; docs/specs/ia-v3.md D1-D11, picture 02, check round 36; not merged)

Fabric cost ahead: the Budget page drawn as it is under the Yarn forecast's chips (`#forecast/ahead`; `#budget` opens there). Its explanation moved behind the ⓘ beside the title; nothing else changed. Checked: check_browser market (the same request and answer as the Budget's), 2-forecast.

## One block per page (7 Dec 2026, branch split-prc; GP: "one block per page"; not merged)

A block of its own since 7 Dec 2026 (one block per page), its code moved as is. Its history before then is in [FE-Forecast](FE-Forecast.md).
