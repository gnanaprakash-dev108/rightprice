# FE-Uploads: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-uploads). The Uploads page (`#all-uploads`, `web/pages/all-uploads.js`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Plain words on Right cost and New cost (16 Dec 2026, branch claude/plain-words; GP's "Stage 4"; not merged)

GP: "the build needs to be bridged to humans in a simple way without compromising the result". Only the words a person reads change: no stored value, API field, filter or saved-view key, upload template column, assistant answer or figure. A batch's lines in the side panel: "Route missing" reads "Process missing: pick one", as on Bulk upload (display only). Checked: the browser checks of these blocks.

## AG Grid's table (12 Dec 2026, branch dec11-integration; Dec 11 C15, track 1's second step; not merged)

- A row's click and the open batch's highlight read AG Grid's rows too; all-uploads.css centres the icon column and
  colours the open batch's row on AG Grid's table.

## Parts I and H11: Added / Partly added / Not added; "Uploaded by" for whoever sees everyone (12 Dec 2026, dec11-t4-screens; pictures 11, 12; GP's answers 9a, 43, D4)

- I6: a finished quote batch reads the server's Added, Partly added or Not added; the Status filter offers them. Its side panel
  counts "9 of 9 lines · 7 added · 2 not added" (· N already in your Right cost) and each line reads "Added", "Already in
  your Right cost" or "Not added: <reason>"; no "Nothing to import." for such a batch. Summary stays "2 failed · 7 passed".
- I8: a batch left Ready to import from before keeps Import N rows, "Nothing is kept until you import." and Discard.
- H11: the hidden "Uploaded by" column (same id, uploaded_by, so saved views keep it) shows the owner's name (owner_name) and
  is offered only to whoever has do:see_everyone; for them the Filters panel has "Uploaded by" (Mine, each person, Nobody's,
  with the server's counts: GET /api/uploads?uploaded_by=). Anyone else has neither; a kept filter they can no longer use is
  dropped without a word. The toolbar picker of picture 12 is not built (D4).
Checked: checks/all_uploads_browser.py (I6, I8, H11 for an admin and a Buyer).

## Look v2, step 2: less text, clean type (10 Dec 2026, branch look-g4)

"0 failed" is grey, not red; the smallest text is 12 px (was 10 px); no weight 700/800 or half-pixel sizes. On a phone the tick cell is a 44 px tap area.

No figure, rule or calculation changed. Checked: blocks_check, ruff, node --check, check_browser for the Purchases, Suppliers, Uploads, Users, Notifications and admin blocks; screenshots at 1440 and iPhone 13.

## The Summary labelled; Download the failed rows in the side panel (10 Dec 2026, improvement round track 6; GP's walk-through on made-up data: a failed row was imported as "Not costed" with no way to fix it)

The Summary column reads "1 failed · 3 passed" (the words of the page's Failed and Passed columns, as Bulk upload's pop-up
says it), wider to fit. A batch's side panel: after Import the failed lines say "Not imported: why"; a batch with failed rows
has "Download the failed rows" in its foot (the same download as the pop-up's: where "and N more on Uploads" lands); a quote
batch where none passed says "No row passed the check".

Checked: check_browser uploads (`checks/all_uploads_browser.py`); node --check.

## IA v3 part H: the Uploads page (9 Dec 2026, branch claude/peaceful-gates-22pf80-t6-screens; GP's spec docs/specs/ia-v3.md part H; not merged)

New block (picture 07). Every upload's batch on Right cost's table: the status icon, Batch ID, Status, File Name, Object,
Imported On, Completed On (India time, 12-hour, from the server), Records Processed (a thin bar while In Progress), Summary
(failed | passed); search by ID or name, Imported On newest first, the filters Object and Status, Columns, tick boxes; no
Export (the server has no download for this list). A batch's side panel "<Batch ID> · line by line" (answer 48): the count
over a bar, one row a line (Line, Fabric, Should-cost Rs/m, Status), the next page when asked; at Ready "Import N rows",
"Nothing is kept until you import." and Discard (answer 43, with a confirm box); Expired and Discarded said there;
`#all-uploads/<batch>` opens it. The Uploads icon's ring while one of the person's uploads is working (asked every 10 s, only
then). Checked: check_browser uploads (`checks/all_uploads_browser.py`: the page, paging with a page of 5, the side panel,
Discard, a Buyer's own rows, an iPhone 13).
