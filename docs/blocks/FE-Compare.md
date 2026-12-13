# FE-Compare: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-compare). New cost > Compare: two fabrics side by side.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

No section of the old PROGRESS.md was about this block alone. Its history is in the sections listed below (they mention its files).

## The new look (13 Dec 2026, branch look13-track3-rightcost; not merged)

One line under the tabs with an ⓘ beside it (in place of the "How this is worked out" fold); the A and B pickers are Web
Awesome selects with their labels, Swap A and B and Create cost Web Awesome buttons, once its components are in (the page
waits a moment for them while the list comes, else today's plain controls). What is picked is kept on each picker too, as
Web Awesome's select reads its value only once it is on the page. Figures and requests unchanged. calculator_browser reads
the picked words of either kind of select (PICKED).

## The Compare tab was blank (13 Dec 2026, branch look13-track3-rightcost; GP's live review; not merged)

On the live site Right cost's Compare tab showed nothing (compare.js loaded, no console error). Cause: the box the shell
draws the tab in (`.pgbox.rc-compare`, web/rightcost.js rcTabBody) takes FE-Kit's `.pgbox { container-type: size }`, whose
height comes from the frame, never from what it holds; in the tab's body, a plain block, it was 0 px tall, so everything
compare.js drew was there but clipped away. Fix (FE-Shell, web/rightcost.css, the one rule for that box): an inline-size
container there, as tall as what it holds, and the tab's body scrolls under the tabs. compare.js itself was not the cause.
Checked: a new browser check (checks/rcviews_browser.py `compare_tab`, section g-rc) asks the browser what is on screen at
the empty words (0 and 1 lines) and at A's card and the table's last row (2 lines), on 1366 x 900 and an iPhone 13; it
fails on main's CSS and passes with the fix.

## Look v2, step 2, group "home" (10 Dec 2026, branch look-g1 from claude/look-1796912143; GP approved after the cold UI/UX review; not merged)

One line under the title; "two suppliers' quotes for one fabric, or one fabric built two ways" folds under it (a tab of
Right cost has no ⓘ of its own).

## Also in other notes and the history

Sections that mention this block's files (`compare.js`):

- [Architecture since 26 Nov (read before touching the front end)](FE-Shell.md#architecture-since-26-nov-read-before-touching-the-front-end) (FE-Shell)
