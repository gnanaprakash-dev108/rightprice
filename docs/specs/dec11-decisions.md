# Dec 11 build: the choices taken without asking (check round, 12 Dec 2026)

The prompt's default or today's behaviour, as CLAUDE.md rule 8 allows. GP sees this list once, with the plan.
Builders add any later choice here, and in their PR.

## Corrections to the prompt's references (main 4c9a145)
- The mill sheet reader is mill_sheet.py at the repo root, not rules/mill_sheet.py (its blank Reference rule holds, :59).
- Mill-card and freight addresses take their permission from their own Router (foundation/parts.py:50-55), not from
  lines in rules/access.py ROUTES. The card save goes in rules/mill_card_routes.py. copy_from reuses POST
  /api/mill-cards, which already has its NOT_MIRRORED line.
- Weaving_Rates' first column is "Weave group" and Sizing's is "Route type": the sheet headings are the screen's own
  words, as E2 lists them.
- Right cost's own Items keeps its view under its rc-col* keys per view (rightcost-list.js:349), not rp-table: kept as is.
- Fixed widths are also set in web/shell-base.js CONFIG.modules.costs columns and rightcost-list.js RC_GROUP_WIDTHS;
  both give way to C20-C27 (track 1 asks track 4 for the second, which is track 4's file).
- C15's list also covers the Negotiation desk table, Yarn prices and Quote uploads' "rate-cards" and "layouts" tables.
- /icons/ is already kept saved-first by the service worker; only /vendor/ is new.
- Web Awesome's LICENSE.md is at the package root, copied beside dist-cdn's files. The folder is 3.5 MB of bytes.
- Home's money tiles are made only from purchase orders (home_money.py:165): they stay shared; check 7 does not test them.
- rules/club.py _memo holds engine costings only: it stays shared; clubs()'s walkaway list is filtered per viewer.
- Matching old lines to their Uploads batch uses the batch summary's upload_id, not sha256 (set only for job batches).
- "kept, not costed:" is the check pop-up's words (calculator.py:928); the job's words come from uploads.line_words.
- "Finishing shrinkage" also needs masters.py:408 (the source words) and :410 (in the rates used only with Greige).

## Rules the code cannot do as written, and how they will be done
- Indian commas in a typed figure: PUT /api/tables strips them before the number check (as the card save does).
- A refused multi-table save names the table: each changed table's example costing is tried alone, then all together.
- wa-dropdown has no anchor: menu() places a hidden trigger at the page's button. showTip(x, y) moves a hidden anchor.
- AG Grid's autosize measures a heading on one line: columns autosize on their cells, with the heading's longest word
  as the floor, so a long heading wraps instead of widening a figure column.
- Autosize measures only drawn rows and columns: column virtualisation is off on these lists, and a column only
  widens (the larger of its old and new width) as more rows arrive.
- Per-viewer repeats: each row keeps the order keys its repeat test used, so the step runs again on the viewer's rows.
- Re-quote flags are worked out over every line that is current for anyone, then filtered per viewer.
- The bulk job runs with no signed-in person: the batch's owner is passed in to every step.
- A no-price yarn row would read "Confirmed: Yes" (its Basis does not start "Placeholder"): it reads not confirmed.
- check 16's "Create cost on Tencel 50S": Create cost lists only yarns of the chosen content (cotton, poly cotton,
  linen), so the screen check uses "Cotton 40S Melange"; Tencel 50S is checked through a bulk line and the address.
- Readers of a yarn's Rs/kg beyond K15 also skip or blank a no-price row: blends.py :287-301, :311-322, :344-347;
  web/pages/cost.js:202, web/pages/dashboard.js:24, web/dated.js:98; calculator.py:1711 (NaN passes "if v").

## More readers of quote lines (H6), filtered for the viewer
- desk.py view, log, draft, plan_view, plan_download; Claude's plan_purchases.
- calculator.py download, conversion (Claude's conversion_by_construction), check and _preview (the person's own).
- walkaway.py view (Claude's walkaway_prices); quote_totals.view.
- tracker.py _list_duplicates, negotiations, negotiations_summary (Claude's dashboard tool).
- dashboard.py dashboard()'s saved and saved_items (GET /api/dashboard).
- By key, 404 when not the person's: whatif breakup_view and breakup_save (Claude's mill_breakup, save_mill_breakup),
  meeting agreed, tracker negotiation_event (record_tracker_step), items change and log (set_fabric_status),
  tracker_steps.
- Background or counts only, everyone's: store.describe, quote_history.backfill, mill_rekey.

## Small defaults
- Rate sheets: the page sends every column; the source is written as Basis only on rows that changed; a save that only
  removes rows needs no source.
- Card versions: chip "" and reason "Card saved for <mill>: <tables>"; the card save also takes Finishing shrinkage.
- Copy from a mill: figures equal to Standard are not copied (the card rule); each copied row's source "Copied from <mill>".
- Freight batch: one recost after the save; "equal to the rate in force" compares the lane's own rate, not the Default.
- A lane with no own rate shows grey "Default" (the page already fills it with the Default's figure).
- Weave merge count = pairs with no decision (GET /api/cost-checks costs each pair: the sheet loads a little slower).
- "PPI is" and "Overhead on" are written into Settings on its first Save, with no figure change.
- Weave group drop-down = the groups already in Weaves and Class_Defaults.
- Migration 180: joins quote on legacy_id with removed_at IS NULL; no ";" or "--" inside its strings.
- Fabric list counts in costs() worked out again per viewer. An upload's file is "own" when it holds a person's line.
- A replaced line keeps its owner. The bulk add runs quietly, so no second Uploads row.
- Web Awesome's base path set in wa-kit.js. A column with a width saved in the view is not autosized.
- Leaving with changes, "Stay" puts the old address back. "Mine" is its own filter value.
- Fabric pages opened from purchases (#item) show the Order tab picked, no chip. The flyout links follow permissions.
- Tooltips stay off on touch screens, as today. The theme's own root styles give way to the app's CSS.
- A resultant count given in the yarn-list file is taken as given (not checked against the count read).
- Order group's "no metres" and "no exchange rate" notes: the check adds a kg line and a no-rate line itself.

## Track 4, server side (12 Dec 2026): choices taken while building
- The request's viewer is held by a small middleware in server.py (ViewerContext) and read by rightcost.viewer_now();
  Claude's caller comes first; no request at all (a background job, start-up) is everyone's.
- costs_view by key answers 404 only for a line that exists and is not the person's; a key with no line answers as today
  (no rows).
- Club orders show the person's own lines (the club memo stays one for everyone); a meeting sheet links a desk row only
  when the person sees it.
- The re-quote flags are worked out over every owner's latest quote of each code and mill, then shown per viewer.
- Item status: a browser's one-time move of its own values drops the fabrics the person no longer sees; a typed change on
  another person's line is 404.
- "Bring every alert back" for someone who does not see everyone brings back their own seen alerts only.
- Home's money tiles stay on the purchases (shared); a mill's name is read from the rows the person sees.
- Through Claude, remove_fabric_list_rows lists another person's key as "not on the list" (nothing removed), and
  add_fabric_to_list with another's replaces_key answers "No fabric with that key".
- Uploads' "Uploaded by" column keeps the change record's words in `uploaded_by`; `owner_email` and `owner_name` are added
  beside it for whoever sees everyone (the screen builder shows owner_name in that column).
- A new batch keeps no file after its lines are added (as a completed batch today); its summary marks `added_at_once`.
- The checks that used a not-costed line kept on the list (the NYD row, a not-reliable code, a construction unclear) keep
  it the way rows were kept before part I (calculator.accept with every row, in-process), as such rows are on the site; the
  new rule for the addresses is checked in checks/per_person_checks.py. Reason in the checks: "GP, 12 Dec 2026: part I".
- The template from GET /api/template names no Supplier, so its example line is "Not added: Supplier missing" through
  POST /api/list/upload (which has no Mill box); the check now fills a Supplier for the line that is added.

## Track 4, screens (12 Dec 2026): choices taken while building
- Bulk upload's result line is the server's `result.words` after "<batch> · Done", coloured part by part; a file with no line
  added reads "12 lines · 12 not added · 0 added to Right cost" (the server's words). The old "No row passed the check" is gone.
- See on Uploads opens `#all-uploads/<batch>` (the Uploads page's side panel); the server's `result.uploads` ("#uploads/...")
  names Quote uploads' address and is not used.
- "Fix the N rows and drop the file again: only they are added." shows beside Open Right cost when lines were not added.
- Right cost's empty state "No lines of yours yet" for everyone with no line (an admin of an empty site too); its one line and
  Bulk upload only for whoever may upload.
- The "Uploaded by" filter lists Mine first, each person by name, Nobody's last, Mine and Nobody's even at 0 (as the Uploads
  page's server list does).
- The Uploads page's "Uploaded by" column and filter follow do:see_everyone and the server's answer (uploaded_by null: neither);
  a kept "Uploaded by" filter of someone who no longer sees everyone is dropped without a word.
- Quote uploads (FE-RightCost-Uploads) keeps its "Uploaded by" column as today (the calc upload's own words; behind the
  Calculator switch, admins first).

- Cold review fixes (12 Dec 2026): a desk row's history for someone who does not see everyone hides every change made
  up to the last time another person's quote came into the row (quote_history's time; when that line was removed is not
  kept) and every change naming another person's code; remarks naming such a code are shown blank; Plan purchases shows
  only the person's own codes. A Bulk upload's lines are kept under a label made from the batch's upload time (not the
  moment they are added), so a batch finished again after a restart knows its own lines.

- Confirm review fixes (12 Dec 2026): a Buyer's desk history shows only their own changes and the app's; "changed by"
  (desk rows, Plan purchases) is blank unless it is them; Plan purchases blanks the price and history of a code another
  person also quoted at that mill; a Bulk upload's label ends with its batch number.

## Check reasons (part L)
Every check whose figure or words move with L is changed with the reason "GP, 12 Dec 2026: no finishing shrinkage on
the warp" (checks listed in the prompt's L9). Verified in a scratch copy: the L7 figures all match; all 32 golden
should-costs go down (1.4% to 2.6%), none up; check_engine's other examples move to 139.92, 163.34, 170.77, 194.84,
315.37, 222.25, 225.28; checks/fast_resolve.py passes as it is.

## Track 2's choices (part D, 12 Dec 2026)
- The × guard (answer 4a) and Supplier + Year (5a) and Indian commas hold on PUT /api/table/{sheet} too (one rule, one place).
- A Placeholder row changed with a source that itself starts "Placeholder" stays a Placeholder (not listed as cleared).
- A mill's sheet's Save: a row the card already holds with the same figures keeps its source; a changed one takes the new
  source (a Basis typed on the row, other than Standard's and the card's, is its own source). Settings rows other than
  Finishing shrinkage are refused on a card.
- Copy from a mill whose card was saved between the read and the write: 409. Copying a card onto itself: refused.
- Freight batch: a lane with Rs/kg blank is refused; the Default with Rs/kg blank is no new Default. A lane's rate is kept
  under its supplier code's location (the one given in this Save, else the one stored).
- A pure reorder of rows is saved (no source needed). check: true on every Save returns 200 with the refusals listed.
- After the review (12 Dec 2026): a freight purchase dated before every rate of its code's lanes (location and no location)
  takes the first rate of the lane that starts earliest; a code with no rate at all, its mill group's lane (as before).

## Track 3's choices (parts E, F, G, 12 Dec 2026)
- A mill's sheet has its own address, `#ratecard/mill/<mill key>`; a key with no card opens Standard with a note.
- Save and Undo changes are greyed while nothing has changed; the source line shows as soon as a change needs one.
- Esc puts a box back to the last saved figure; figures of 1,000 or more show Indian commas in their boxes.
- Versions (Standard and a mill's sheet) opens today's versions fold with Go back; Remove card sits before it.
- + Create new sits at the end of the tab row, outside the tabs that scroll on a phone.
- Freight: a rate typed on a lane whose From was not touched holds from today (From cleared to "today"); a lane read on
  the Default shows an empty box and "Default" in grey, not the Default's figure.
- Calculation settings: Content groups' headings shortened to fit (Spellings, With stretch, PLM codes, Order codes);
  Tool unsure's units wrap under 8.5em; a setting's name is capped at 208 px with its ⓘ beside it (whole name on hover).
- Phone: a table wider than the phone (Freight's History, Supplier cost ratios) scrolls inside its card, never the page;
  Freight's lanes are short cards (mill; code and plant; location; Rs/kg, From and "Default").
- The browser check of Freight's Save sends the page's Save to the server as a check (nothing written): any freight rate,
  even a later-dated one, changes the purchase comparisons that later check sections read, and none can be taken back.
  The server checks save them for real.

## Stage 1 review fixes (12 Dec 2026)
- Freight: a supplier code with rates kept under its factory location keeps that location. Changing or clearing it on the
  sheet is refused, naming the code and the location ("put it back on its lanes"); otherwise those rates would silently stop
  counting. Only the sheet's Save (the batch) refuses; the template upload and the assistant's set_supplier_location are as before.
- Leaving a sheet with unsaved boxes by an address change asks Stay / Discard / Save (until the router's own question
  arrives with track 1). A tap beside the question is Stay. Clicking the page already open in the side menu does not ask: the shell keeps
  that page as it is (boxes and figures), so nothing is lost (confirm review: asking there looped). The sheet's address comes back as a step of its own (pushState, not replaceState), so after Stay the
  next Back asks again instead of doing nothing.
- A mill's sheet refuses its Save (409) when Standard rates were saved after the sheet was read: reload, then type again.
- After the confirm review: a question raised by Back goes Back again on Discard (where the browser has the Navigation
  API; elsewhere it goes on as a new step). From the phone's menu sheet the page takes the sheet's step on Discard, as before.

## Track 5 (Order group, the order filter, the Purchases words), choices while building
- Order group keeps its own view in this browser (rp-table:order-groups:v1) with the same filters and saved views as Order;
  its address is #order-groups alone (the filters are not in its address).
- The Order filter's chip reads "Order: <number> ×", as every other filter chip of the table ("<label>: <value>").
- The ticked orders' export goes through Order's own address (POST /api/lists/purchase-lines/download, page:purchase_lines):
  no new address. Export as shown writes every fabric code of an order (the cell shows the first and "+N").
- Exact search on Order group matches the order number or a fabric code (review fix). Order's exact search matches an
  order number too now (one shared rule in BE-Purchases), and both say "Exact".
- A row's click carries Order group's search into Order's address with the order; an order opened without one clears
  Order's own earlier search. The order (po) lives in the address only, never in Order's kept view: the tab row's
  Order opens the kept view without it (review fix).
- The Mill words ("<mill> +N") come from the server, the same for the page and the download (review fix).
- Metres: a line counts as metres when its unit is M, YD or CM (rules/purchases.py TO_METRES) and it has a quantity; the
  ⓘ counts lines not in metres (kg or pieces) apart from lines with no quantity. Value Rs's ⓘ also counts lines with no price, apart from those with no exchange rate.
- The Mill column's "+N" counts every other mill with a line on the order (the prompt's "+1" for one).
- The filters, views and the words above the table moved to purchases-shared.js, one copy for Order and Order group.
### Part L as built (track 6, 12 Dec 2026)
Checks changed with the reason "GP, 12 Dec 2026: no finishing shrinkage on the warp", the old figure kept beside each:
- check_engine.py: Qlty-1 by hand (174.14 on GP's rates; warp 0.1221, weft 0.0847, base 152.10), Greige 178.11, Overhead on
  Base + wastage 174.34, the seven examples (139.92, 163.34, 170.77, 194.84, 315.37, 222.25, 225.28), the six blends; the warp
  steps a-e; Finishing shrinkage among the constants only with Greige.
- checks/fixtures/golden_costing.json (`--update` with the reason) and checks/fixtures/made_up.py QLTY1 173.30 and its groups.
- check_server.py: Mill row T-1 164.67 (gap 20.33; was 168.46, 16.54); S-2's counter and Q-4's sheet price Rs 170 (Rs 175 is
  now above the top of the range, 172.90).
- checks/negotiate_checks.py EXPECT; checks/calculator_v2_checks.py (S-01 142.68 and the switch, claim, clause and conversion
  figures; + Rs 20 a kilo justifies 3.97, was 4.08); checks/millcards_checks.py (F8 176.34, was 180.19; a card's shrinkage
  moves nothing with PPI Finished, and still moves the weft with Greige; "only that mill's codes move" shown with Finishing
  rates).
- check_browser.py (the print: warp a-e, 7 tiles) and checks/p2_browser.py (the help words).

Made-up purchase prices cut about 2.2% (checks/fixtures/made_up.py TYPES: 177, 168, 177, 181, 173, 152, 156 became 173, 164,
173, 177, 169, 149, 153). Why: the fixture's prices are set "near the tool's should-cost"; with every should-cost about 2.2%
lower, the made-up purchases sat higher against it, the fit's middle gap went over 6% and every fabric type read "weak",
so every brief asked for the break-up and Package B and the brain found no firm row. The cut puts them back where they were
against should-cost. Check figures that moved because of it (besides L itself): negotiate_checks' tops of the range, a1
aim and walk-away 201.17 → 196.97, ba1 194.45 → 190.36, d1 168.66 → 165.08, sheet_a 32298 → 34818 and 24415 → 26515,
sheet_a_sure 56713 → 61333 (each figure here from before L to now). The checks that read the fit (Brief, Package B, the
brain's firm row, the walk-away) pass as they did.

Q11a, the side effects accepted (the golden set, 32 fabrics, before → after):
- Should-cost per metre down on all 32, 1.41% (G27 voile 166.49 → 164.13) to 2.63% (G12 dark twill 181.60 → 176.82); none up.
- Should-cost per kg up on all 32, +0.02% (G20 chambray 594.99 → 595.12) to +1.16% (G26 satin digital print 972.43 →
  983.68): the kg falls faster than the rupees.
- A mill's Rs/kg quote turned into Rs/m falls by the kg, about 2.3% to 2.9% (the same Rs/kg on a lighter metre).
- Worked-out GSM down 2.28% (G01) to 2.94% (G13): a spec sheet's GSM now reads up to about 3% above the tool's, so a fabric
  near the GSM check's limit may show the "spec GSM differs" warning where it did not.

### A count's cotton yarn: plain before Siro (lead's rule after the cold review, 12 Dec 2026)
A purchase or PLM count read as two-ply N (2/N, N/2) maps to the plain priced row "Cotton N/2" or "Cotton 2/N"; a "Cotton N/2
Siro" row is used only when that count has no plain priced row; a yarn with no price yet is never used (pilot.yarn_lookup). A
mill sheet's count (mill_sheet._yarn) matches plain rows only, priced first, as before. On data/Rate_Master.xlsx both give the
same yarn for every count as before this rule (2/60 → Cotton 60/2, 2/82 → Cotton 82/2 Siro on the purchase path, not found on
the mill sheet path, as today). checks/yarn_list_checks.py: with "Cotton 60/2 Siro" added with no price, and then priced at
Rs 300, a 2/60 line stays on Cotton 60/2 at the same figure, on both paths.

## Track 1 step 2 (AG Grid inside the one table, C15-C27), choices while building
- A page's own `<td>` is kept inside AG Grid's cell (`display: contents`), so every page's columns, cells, `td[data-col]`
  and `button.code` hooks stay; the checks read both today's table and AG Grid's.
- A column's width: measured from its header and cells every time rows are drawn, keeping the widest seen (a later page
  never narrows a column); the heading's floor is the narrowest width showing it on two lines with no word cut.
- Caps: a words column 240 px; on Right cost's Items only (C26) it gives way to 160 px when the table is wider than its card (elsewhere a wide table scrolls sideways, its names whole); figures uncapped;
  Right cost's Verdict 132 px (its pill on two lines) and the Costing view's Quoted price 100 px, so the Costing view
  fits 1440 px with every column shown.
- AG Grid is loaded as soon as a list asks for it (the grey outline meanwhile); if it cannot load (offline before a first
  visit) the list draws today's table. A phone keeps its cards (C16).
- Drag-resized widths are kept per list and cleared by Reset to default (now on RP.grid lists too); dragging a column
  to another place saves the order (the pinned columns stay put).
- A further page's rows are added to the grid drawn (rows and scroll kept), as today's table does.
- On paper the table shows every row, the box as tall as its rows.
- Speed (6,000 rows, check 1c): the grid is kept between drawings of the same columns; a new grid's own next drawings in
  its first 1.5 s (not one the person asked for with a click or key) are gathered into one, 300 ms later; a page of more
  than 34 rows shows its first 24 rows, then the rest a moment later at the measured widths (a column may widen a little
  then); columns measured in one pass by the app (not AG Grid's autosize); row heights measured only on words columns.
  Measured here on a busy shared machine 4.0-4.5 s, today's table 3.9-4.7 s at the same time, against the 4.5 s limit:
  as close to the limit as today's table, a thin margin on a slow machine.
- Right cost's Items at 1366: the Fabric column gives way to 160 px only there (C26); Suppliers' "Gap against its own
  band" is uncapped (a verdict's words are never cut).
- Re-measured after merging stage 1 (12 Dec 2026, 17:00, side by side on the same busy machine, 4 runs each): AG Grid's
  table 3.5-4.3 s, today's table 2.9-3.8 s (about 0.2-0.4 s more after the list's answer). check_browser shard 4: 5.9 s
  once at load 8 on 4 cores (failed), 4.2 s on the re-run (passed); limit 4.5 s unchanged.
- Merged with stage 1: with the router's own question (RP.beforeLeave) the router asks, holdRoute does nothing; the
  address asked for shows while the router asks and the sheet's is put back on Stay (stage 1's holdRoute kept the sheet's
  address while asking). checks/rates_browser.py's new leave check expects whichever of the two is in place.

