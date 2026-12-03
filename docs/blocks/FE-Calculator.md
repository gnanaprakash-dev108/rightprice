# FE-Calculator: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-calculator). Right cost as the Calculator: tiles, Upload quotes (checked, then kept; any layout mapped), Download Excel, Mills, What-if, the Uploads page.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Part F2, GP's additions (3 Dec 2026, branch claude/sleepy-dirac-dknzrp-f2)

Upload quotes: "Priced a kilo" tick; on the check, the mill's rate card (and its earlier sheets'), the freight added to ex-mill
prices, the basis, the template used, each row's sheet notes; the mapping asks for a template name. Right cost: the basis over
the list; columns "C2FO price Rs/m" and "From the mill's sheet" (hidden while empty). Uploads: the mills' rate cards, the
layouts kept, and an admin's settings (price basis, C2FO %, who sees the new tabs). The Negotiation desk, Mills, What-if and
Uploads wait for the feature switch (admins first). What-if opens at yarn +5% and has "A new price for one count" (each
count in use, its placeholder today's price x the move); Download Excel has "One workbook: Range, Cost lines, Quotes, Rate
card". Checked: check_browser 2-calc, computer and iPhone 13.

## Part F2, the Calculator (3 Dec 2026, branch claude/sleepy-dirac-dknzrp-f2)

GP: Right cost becomes the bulk-upload calculator; the old Bulk upload page and the saved fabric list are retired into it. Upload quotes over every Right cost tab: the file, the mill, the receiving plant, the terms ticked (freight included, GST excluded by default; GST % when included), Check the file (each row kept, not costed or left out, and why), then Keep. A sheet in neither layout shows one drop-down per field (the tool's guess chosen; YD/NYD and 100% cotton can be a whole sheet's), and the choice is remembered for the mill (GP: missing inputs must not block). Tiles: fabrics costed, quotes above the range, Rs at stake (tool sure / unsure, lakh and crore), the average gap. Download Excel: range, Negotiate first, mills, what-if, the desk, in fixed formats. Mills and What-if tabs (yarn -25..+40%, conversion -20..+30%, a rise asked tested). `#uploads`: every upload with its terms, its file and the rows as uploaded; Clear and Clear all for an admin. `?new=bulk` and `#bulk` open Upload quotes. Checked: check_browser 1 and 2-calc (computer and iPhone 13), check_server calculator_checks.

## Before: FE-Bulk

This note was FE-Bulk's (New cost > Bulk upload: a mill sheet or the RightPrice template added to the fabric list, its rows, alerts and removal; `web/pages/bulk.js`, `web/pages/bulk.css`, deleted in part F2). No section of the old PROGRESS.md was about that block alone: see [Architecture since 26 Nov](FE-Shell.md#architecture-since-26-nov-read-before-touching-the-front-end) (FE-Shell).
