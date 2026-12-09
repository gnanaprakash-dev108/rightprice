# FE-Uploads: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-uploads). The Uploads page (`#all-uploads`, `web/pages/all-uploads.js`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## IA v3 part H: the Uploads page (9 Dec 2026, branch claude/peaceful-gates-22pf80-t6-screens; GP's spec docs/specs/ia-v3.md part H; not merged)

New block (picture 07). Every upload's batch on Right cost's table: the status icon, Batch ID, Status, File Name, Object,
Imported On, Completed On (India time, 12-hour, from the server), Records Processed (a thin bar while In Progress), Summary
(failed | passed); search by ID or name, Imported On newest first, the filters Object and Status, Columns, tick boxes; no
Export (the server has no download for this list). A batch's side panel "<Batch ID> · line by line" (answer 48): the count
over a bar, one row a line (Line, Fabric, Should-cost Rs/m, Status), the next page when asked; at Ready "Import N rows",
"Nothing is kept until you import." and Discard (answer 43, with a confirm box); Expired and Discarded said there;
`#all-uploads/<batch>` opens it. The Uploads icon's ring while one of the person's uploads is working (asked every 10 s, only
then). Checked: check_browser uploads (`checks/all_uploads_browser.py`: the page, paging with a page of 3, the side panel,
Discard, a Buyer's own rows, an iPhone 13).
