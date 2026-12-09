# FE-BulkUpload: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-bulkupload). New cost > Bulk upload (`?new=bulk`, `web/pages/bulk-upload.js`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## IA v3 part H: Bulk upload (9 Dec 2026, branch claude/peaceful-gates-22pf80-t6-screens; GP's spec docs/specs/ia-v3.md part H; not merged)

New block (picture 06). The drop zone and "Download the template"; Freight included, GST included (its % box) and Priced a
kilo, all unticked; Mill and Plant when Freight included is ticked or the dropped file's rows name no mill (the file is read
on drop); a layout RightPrice does not know shows the column form, and the check starts once the columns are chosen (GP's
answer 42); Check the file hands it to the server, which costs each line in the background ("see Uploads"); left open, the
count and, once ready, "Import N rows" and "Nothing is kept until you import." Rows keep their own Supplier (answer 49, the
server's). Right cost's Upload quotes opens this tab; its old dialog (the import check table) is gone. Checked: check_browser
uploads (`checks/all_uploads_browser.py`), 2-calc (`checks/calculator_browser.py`, moved to this tab).
