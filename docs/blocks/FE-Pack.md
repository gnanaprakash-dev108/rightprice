# FE-Pack: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-pack). New cost > Negotiation pack: one printable page for a mill sheet, an upload or the rows ticked, with the questions to ask.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

No section of the old PROGRESS.md was about this block alone. Its history is in the sections listed below (they mention its files).

## Plain words on Right cost and New cost (16 Dec 2026, branch claude/plain-words; GP's "Stage 4"; not merged)

GP: "the build needs to be bridged to humans in a simple way without compromising the result". Only the words a person reads change: no stored value, API field, filter or saved-view key, upload template column, assistant answer or figure. The tile "Mill's sums off" reads "Mill's figures don't add up". Checked: the browser checks of these blocks.

## Fixes after the cold review (13 Dec 2026, branch look13-stage2)

- "Rows in the pack" is the select's own label (out of sight; "Rows:" is seen), so a screen reader reads it. checks/rcviews_browser.py (g-rc) reads it.

Checked: the browser sections 1c, 2-calc, 2-supplier, 2-groups, 2-library, 2-files, f25 and g-rc; blocks_check; ruff; node --check.

## The new look (13 Dec 2026, branch look13-track3-rightcost; not merged)

Rows is a Web Awesome select, Print (the primary) and Back to Right cost Web Awesome buttons, once its components are in
(the pack waits a moment for them while it comes). The long note at the pack's foot (how the ranges, Open, aim and At
stake read) is behind an ⓘ by the pack's title on screen and still prints at the foot (`printonly`), so the paper is as
before. Tile figures 600, not 700. Figures unchanged; the table stays a plain table (the pack is a document for paper).
calculator_browser clicks Print and Back whichever kind they are.

## Look v2, step 2, group "home" (10 Dec 2026, branch look-g1 from claude/look-1796912143; GP approved after the cold UI/UX review; not merged)

Type on screen only: the title 600 (was 700), the questions 14 px (were 13.5). The printed pack is unchanged.

## Also in other notes and the history

Sections that mention this block's files (`pack.js`, `pack.css`):

- [Architecture since 26 Nov (read before touching the front end)](FE-Shell.md#architecture-since-26-nov-read-before-touching-the-front-end) (FE-Shell)
