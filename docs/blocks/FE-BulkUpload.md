# FE-BulkUpload: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-bulkupload). New cost > Bulk upload (`?new=bulk`, `web/pages/bulk-upload.js`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Plain words on Right cost and New cost (16 Dec 2026, branch claude/plain-words; GP's "Stage 4"; not merged)

GP: "the build needs to be bridged to humans in a simple way without compromising the result". Only the words a person reads change: no stored value, API field, filter or saved-view key, upload template column, assistant answer or figure. The button "Check the file" reads "Add to Right cost" (it adds the lines that pass); a line's reason "Route missing" reads "Process missing: pick one" (and "Route '...'" reads "Process '...'"), display only: the failed rows' file and the assistant keep the server's words. Checked: the browser checks of these blocks.

## Part I: the lines that pass are added when the check ends (12 Dec 2026, dec11-t4-screens; GP's answers D1, D2; picture 10)

No Import for a new batch. Left open, the pop-up shows the live count, then picture 10's result: "U-0007 · Done · 9 lines ·
2 not added · 7 added to Right cost" (the server's `result.words`, coloured; "· 7 already in your Right cost" when some were
held already), the lines not added (Line, Fabric, Not added because: the plain reason), "and N more on Uploads", Download the
failed rows, Open Right cost (closes the pop-up on Right cost) and See on Uploads (the batch's side panel), with "Fix the 2
rows and drop the file again: only they are added." Right cost's list is read again once lines were added. While the check
runs: "This window may be closed" and "The lines that pass are added to Right cost when the check ends." Checked:
checks/all_uploads_browser.py (I5, the pop-up closed while the check runs) and checks/calculator_browser.py (section 2-calc).

## Look v2, step 2, group "home" (10 Dec 2026, branch look-g1 from claude/look-1796912143; GP approved after the cold UI/UX review; not merged)

Type only: 13.5 px and 12.5 px sizes moved to 14, 13 and 12 px.

## Only the rows that passed; the failed rows under the result line (10 Dec 2026, improvement round track 6; GP's walk-through on made-up data: a failed row was imported as "Not costed" with no way to fix it)

The Import button says the server's `import_words` ("Import 3 rows", "Import 1 row"): only the rows that passed. With none,
no button and "No row passed the check". The result line reads "1 failed · 3 passed". Under it, the failed rows (Line as the
file has it, Fabric, Why; the first 10) with "and N more on Uploads" (opens the batch on the Uploads page) and "Download the
failed rows" (`GET /api/uploads/{batch}/failed-rows`: the file's own layout with a Reason column, to fix and drop here again;
Bulk upload sets the Reason column aside when it reads the file back). After Import the batch is read again, so the failed
rows stay listed as "Not imported: why".

The failed list's Line is the line's place in the file (1..N), as the Uploads side panel numbers it (the cold review; a check
compares the two).

Checked: check_browser uploads (`checks/all_uploads_browser.py`: the failed rows and the download, Import 10 rows, a file whose
rows all fail) and 2-calc (`checks/calculator_browser.py`: Import 2 rows, B-3 not imported); node --check.

## IA v3 part H: Bulk upload (9 Dec 2026, branch claude/peaceful-gates-22pf80-t6-screens; GP's spec docs/specs/ia-v3.md part H; not merged)

New block (picture 06). The drop zone and "Download the template"; Freight included, GST included (its % box) and Priced a
kilo, all unticked; Mill and Plant when Freight included is ticked or the dropped file's rows name no mill (the file is read
on drop); a layout RightPrice does not know shows the column form, and the check starts once the columns are chosen (GP's
answer 42); Check the file hands it to the server, which costs each line in the background ("see Uploads"); left open, the
count and, once ready, "Import N rows" and "Nothing is kept until you import." Rows keep their own Supplier (answer 49, the
server's). Right cost's Upload quotes opens this tab; its old dialog (the import check table) is gone. Checked: check_browser
uploads (`checks/all_uploads_browser.py`), 2-calc (`checks/calculator_browser.py`, moved to this tab).
