FE-Shell, FE-Kit, FE-Market-*, FE-Rates-*, FE-RightCost-*, FE-BulkUpload, FE-Uploads, FE-Notifications, BE-Rates, BE-Access, BE-Calculator, BE-Uploads, BE-Notifications, DB-Rates, DB-Uploads and DB-Notifications: Market prices and Rates and settings, a rate card per mill, the slim side panel, Right cost's Costing view, the Uploads page and the 7 AM yarn alert (IA v3, 9 Dec 2026), screens move and no rate changes, Qlty-1 = Rs 177.43/m

Read CLAUDE.md first. Do part A first (rule 2). Then say the plan back in 3-5 lines: the tracks, what changes, what stays, and a time range per track (rules 1 and 8). Build only after my OK. Any choice an agent makes comes to me as a select-an-option question before merge.

Pictures 01-08 (attached) are the final look, on made-up data and made-up mill names: 01 side panel, 02 Market prices, 03 Mill rate card, 04 Right cost's Costing view, 05 the view menu and List view, 06 the New cost pop-up, 07 the Uploads page, 08 phone. Where a picture and a rule below differ, ask me.

Names: Menu (side panel) › Section (a page) › Tab (the strip under the title) › Chip (small buttons inside a tab).

Tracks (rule 3: each in its own worktree and branch, with a builder and a cold reviewer; at the end, all together: one cold review of the whole, GitHub checks, one merge, one deploy, the live check):
- Track 1 = B and C (side panel, menus, look). It owns web/shell-base.js, web/rightcost.js and web/rightcost.css and makes every change to them asked below, for every part.
- Track 2 = D (Market prices). Track 3 = E (Rates and settings). Track 4 = F (a rate card per mill). Track 5 = G (Right cost). Track 6 = H (Bulk upload and the Uploads page). Track 7 = I (the 7 AM yarn alert).
- Start together: track 1, and the server side of tracks 4, 6 and 7. Once track 1's shell is in: tracks 2, 3 and 5, and the screens of tracks 6 and 7. The Mill picker's mills (track 4) after track 3.
- Each page, when built: desktop 1366 x 900 and phone 390 x 844 screenshots to me.

A. CLAUDE.md first (DOCS; my standing instructions, saved before any build)
1. Rule 5, "Keep GP's desktop side panel as it is", becomes: "Side panel (GP, 9 Dec 2026): menus Home, Right cost, Market prices, Rates and settings, Purchases; ink navy, 56 px folded, opens over the page on hover, no toggle; at the bottom Uploads, Downloads, Notifications and the initials. Phone: a bottom bar Home · Prices · Right cost (raised centre) · Rates · Purchases."
2. Add to rule 5: "Look (GP, 9 Dec 2026): Poppins; page #f2f0eb (Cloud Dancer), accent aqua #2bb9bd (Aqua Splash), ink navy #0f172a; every colour a CSS variable in FE-Kit."
3. Add to rule 5: "Coming soon is never a badge: a feature not built yet says Coming soon only when it is hovered or clicked."
4. Add to rule 5: "No explanation paragraphs on a page: one line at most, the rest behind an ⓘ beside the title."
5. Add to rule 5: "New cost only on Right cost: the New cost button never shows on Market prices or Rates and settings."
6. Add to rule 5: "Right cost's views: Costing view (the cost break-up) and List view (the quote template's columns with the break-up); on a phone, one card per fabric."
7. Check: these six lines are in CLAUDE.md, in the same pull request, before any track starts.

B. Side panel, menus and addresses (FE-Shell; every page's frame, the phone's bottom bar and the account menu change with it; picture 01)
1. Menus, in this order: Home, Right cost, Market prices, Rates and settings, Purchases.
2. Market prices pop-up: Yarn prices, Cotton prices, Exchange rates. Nothing else, and no heading inside it.
3. Rates and settings pop-up: Mill rate card, Freight charges, Calculation settings. Nothing else.
4. Purchases pop-up: as today.
5. Each page's section line and browser title name its new menu ("Market prices", "Rates and settings").
6. Old addresses open their new place: #yarn → Market prices › Yarn prices; #blendyarns → Yarn prices on the Blends chip; #intake → Yarn prices › Bring in prices; #forecast → Yarn prices › Yarn forecast; #budget → Yarn forecast › Fabric cost ahead; #rates and #ratecard (with their /<table>) → Mill rate card › Rate card on that table's chip; #costsheets → Mill rate card › Mill cost sheets; #freight → Freight charges; #settings → Calculation settings; #cost-checks → Calculation settings › Create cost checks; ?new=cost → New cost › New cost; ?new=bulk and #bulk → New cost › Bulk upload; ?new=compare → Right cost › Compare; ?new=pack → Right cost › Negotiation desk with the Negotiation pack open; a kept Mills tab → Items. #cotton, #fx and every other address as today.
7. Account menu (the initials): name and e-mail, role, Colours, Users and roles, Claude connections, the admin pages, Show block names, Log out, each for whoever has it today. Calculation settings, Rate tables and the Purchases links go: they are in the menus. Nothing shows twice.
8. Phone: bottom bar Home · Prices · Right cost · Rates · Purchases, Right cost in the centre; Prices and Rates open their pop-ups as sheets. Today's New cost and Account tabs leave the bar: New cost stays on Right cost's page; the initials at the top right open the account sheet, which also holds Uploads, Downloads and Notifications.
9. A menu a role cannot open is hidden, on the phone bar too.
10. Block names, in docs/PAGES.md, docs/BLOCKS.md, docs/blocks/<NAME>.md, CHECK_TAGS and Show block names: FE-Prices-Yarn and FE-Prices-BlendYarns → FE-Market-Yarn; FE-Forecast → FE-Market-YarnForecast; FE-Budget → FE-Market-CostAhead; FE-Prices-Intake → FE-Market-BringIn; FE-Prices-Cotton → FE-Market-Cotton; FE-Prices-FX → FE-Market-FX; FE-Prices-Shared → FE-Market-Shared; FE-Prices-RateTables and FE-Prices-RateCard → FE-Rates-RateCard; FE-Prices-CostSheets → FE-Rates-CostSheets; FE-Prices-Freight → FE-Rates-Freight; FE-Prices-Settings → FE-Rates-Settings; FE-Prices-CostChecks → FE-Rates-CostChecks. New: FE-Market-CottonIn, FE-Market-FXIn, FE-Rates-Shared (the Mill picker), FE-BulkUpload, FE-Uploads, FE-Notifications, BE-Uploads, BE-Notifications, DB-Uploads, DB-Notifications. FE-RightCost-Mills goes. FE-RightCost-Uploads, FE-Compare, FE-Pack and FE-CreateCost keep their names; PAGES.md says where each now opens.
11. Check: every address in 6 opens its new place; tools/blocks_check.py passes; the smoke test opens every page from its menu on a computer and on an iPhone 13.
12. Safeguard: screens only; no rate, data or migration change.

C. Look (FE-Kit and FE-Shell; every page; pictures 01-08)
1. Side panel: ink navy #0f172a, 14 px corners, floating 10 px from the edges. Folded 56 px (icons), open 224 px (icon and name).
2. No toggle button. The mouse over the folded panel opens it over the page (the page does not move); leaving folds it. Tab into it opens it, Esc folds it; on a touch screen a tap opens it.
3. A small ▸ after Market prices, Rates and settings and Purchases. The page you are on: an aqua pill with navy icon and text. Hover: a light pill. Folded: the name shows on hover.
4. Top: the R logo on an aqua square and "RightPrice". Bottom, above a thin line: Uploads (opens the Uploads page, part H; a ring fills while one of your uploads is In Progress), Downloads (a click shows one line: "Coming soon: every Excel and PDF you make, kept here to download again."), Notifications (part I), then the initials.
5. Colours: page #f2f0eb; cards white, border #e4e1da; accent aqua #2bb9bd; dark aqua #0b7f83 for links; light aqua #dff5f5 for a chip picked; the tab you are on, primary buttons and New cost in navy #0f172a with white text. Placeholder badges stay amber; verdict colours stay as they are.
6. Dark theme: panel navy; page #0b1120; cards #151d2e; accent aqua.
7. Poppins 400, 500, 600 and 700 in web/fonts with its licence, as Manrope is today; no call to Google.
8. Every colour a CSS variable in FE-Kit.
9. Words: every "Prices > ..." path in the app, its help, the docs and the Claude connector's tool descriptions (mcp_server.py, mcp_calculator.py, mcp_blends.py) reads its new path, e.g. "Market prices > Yarn prices > Bring in prices", "Rates and settings > Mill rate card". "Right cost > Uploads" reads "Right cost > Quote uploads". Every other mention of the Prices menu (section names, permission labels and notes, code comments) names the new place too. Count with git grep -nE "Prices ?(>|›|&gt;|»)" -- . ':!*.lock' ':!docs/HISTORY.md' ':!docs/blocks/' ':!docs/adr/' ':!db/': today 140 lines in 46 files, after 0. The same for "Right cost ?(>|›|&gt;|») ?Uploads": today 13 lines in 11 files, after 0. History (docs/HISTORY.md, the block notes' past entries, docs/adr/) and migrations (db/) stay as written.
10. Check: the browser check "Package E: the computer's side panel is as it was" becomes a check of the new panel (folded 56 px, opens on hover and by keyboard, no toggle); text on navy, on aqua and on the page passes 4.5:1 contrast, light and dark; no "Soon" shows until hovered or clicked; no request goes to fonts.googleapis.com; screenshots of the panel folded, open and on a phone, light and dark.
11. Safeguard: look and words only.

D. Market prices (FE-Market-*; BE-Rates, BE-Forecast and BE-Dashboard unchanged; picture 02)
1. Yarn prices tabs: Yarn prices · Yarn forecast · Bring in prices.
2. Yarn prices tab: one table of every yarn in Yarn_Rates, blend yarns included; chips All · Cotton · Blends and other fibres; columns Yarn, Fibre, Count, Rs per kg, Rate date, Basis. The Blend yarns page's functions (confirm a rate, fibre factors, its template upload) move into this table's Edit; the Blend yarns page goes. Market reference, master against market and dated yarn rates sit below as folded cards.
3. Yarn forecast tab: chips Forecast · Fabric cost ahead (today's Budget page) · How well it predicted the past · Settings.
4. Bring in prices tab: three cards, Upload a file (Excel, CSV, PDF, picture) · From a web page · From a price service; below them Data sources and Our mills' prices, moved from Yarn forecast.
5. Cotton prices tabs: Cotton prices (today's page without the "Add a cotton price" form) · Cotton forecast · Bring in prices (that form).
6. Exchange rates tabs: Exchange rates (today's page without its two forms) · Exchange rate forecast · Bring in exchange rates ("Bring in a table of rates" and "Enter a rate").
7. Cotton forecast and Exchange rate forecast are not built: a click says "Coming soon".
8. A tab opens for the roles that open its page today: Yarn prices, Cotton prices and Exchange rates page:prices; Yarn forecast page:forecast; the Bring in tabs do:edit_rates. Data sources and Our mills' prices keep today's permission (page:forecast): a role with page:forecast and no do:edit_rates sees Bring in prices with those two only.
9. No New cost button on these pages.
10. Check: on the made-up data the Yarn prices tab shows 45 rows (27 cotton, 18 blends and other fibres); a blend rate confirmed in Edit is saved the same as on today's Blend yarns page; Fabric cost ahead shows today's Budget figures; a Viewer sees Data sources and Our mills' prices but none of the three cards, and no Bring in tab under Cotton prices or Exchange rates.
11. Safeguard: screens move; no rate changes.

E. Rates and settings (FE-Rates-*; BE-Access for page:rates; rates, tables and logic unchanged; picture 03)
1. Mill rate card tabs: Rate card · Mill cost sheets. Today's Rate tables and Mill rate card pages become the Rate card tab.
2. Rate card chips, in costing order, each table once: Yarn dyeing (Yarn_Dyeing) · Sizing (Sizing_Rates) · Weaving (Weaving_Rates, Weaving_Uplifts, Dobby_Charges, Weft_Options) · Dyeing and printing (Piece_Dyeing, Print_Methods) · Finishing (Finishing_Rates) · Wastage, overhead and margin (Class_Defaults, Mill_Tier) · Order quantity (Quantity_Terms, Order_Slab) · Mill sheet terms (Mill_Sheet_Terms). Several tables show one under the other, each with a small heading; one Edit per chip. Versions and Go back as today.
3. Mill cost sheets tab: today's page (page:costsheets).
4. Freight charges: today's Freight rates page, renamed.
5. Calculation settings chips: General (Settings) · Supplier cost ratios (Supplier_Benchmarks) · Weave list (Weaves) · Content groups (Content_Groups) · Create cost checks · Tool unsure. Mill tiers and Order size slabs leave this page: they are in the Rate card.
6. A Mill picker at the top right of Rate card, Freight charges and Calculation settings (not on Mill cost sheets). Until part F it holds "Standard rates" only.
7. New permission page:rates, "Rates and settings: mill rate card, freight charges, calculation settings (to look at)", opens these sections; page:prices becomes "Market prices: yarn, cotton and exchange rates (to look at)". Defaults: Admin and Rates editor have it (Edit through do:edit_rates, as today); Buyer has it (no Edit); Viewer does not. Saved role permissions get page:rates where they hold page:prices today, Viewer left out. An address that pages of both read opens with either (a ROUTES tuple, as GRID_NOTE says). The labels and notes of page:costsheets, page:forecast and page:dashboard name the new places.
8. No New cost button on these pages.
9. Check: the rate master's 22 sheets each show once: 4 in Market prices (Yarn_Rates, Market_Yarn, Cotton_Prices, and Fibre_Factors in the blend Edit) and 18 in Rates and settings (14 in the Rate card, 4 in Calculation settings); Admin and Rates editor see Edit; a Buyer sees these pages without Edit; a Viewer has no Rates and settings menu and gets 403 from an address only page:rates opens; unticking page:rates or page:prices never breaks the other's pages; Qlty-1 = 177.16 ± 0.01 on the made-up master before and after.
10. Safeguard: screens move; no rate changes.

F. A rate card per mill (BE-Rates decides which card; every costing path that takes rates follows it: BE-RightCost, BE-Calculator, BE-Purchases' costing; the engine unchanged; new tables in DB-Rates; every page showing should-cost can change with it: list them in the plan first; picture 03)
1. "Standard rates" is today's rate master, unchanged.
2. "+ Add a mill's card" on the picker (do:edit_rates): the mill, chosen from the supplier list, gets a full card copied from Standard rates that day, then edited on its own. Today's mill_rate_card table (read from mill cost sheets) stays as it is: it is a different thing.
3. A mill's card holds every Rate card table (the 14 of E2) and, from Calculation settings, Finishing shrinkage only. K, reed space factor, weft method, order size slabs with rate card quantity, the blend and fibre placeholder settings, PPI is and Overhead on stay one for all mills.
4. Freight: a mill's lanes are its own already (Freight charges with the mill picked shows and edits them). Standard rates gets a "Default Rs per kg", empty at first, used for a mill with no lane of its own; while it is empty, freight works as today.
5. Which card a costing uses: the mill named on it (Create cost's Supplier; a quote row's Supplier, else its upload's Mill; a purchase line's supplier), matched by mill key as mill cost sheets are matched today. A mill with a card: its card. Otherwise: Standard rates. Each costing says which ("Mill A's card" or "Standard rates") where it shows its rates.
6. Picker (picture 03): Standard rates first ("every other mill"), then each mill with a card, then "+ Add a mill's card". With a mill picked, each figure shows beside Standard's; a figure equal to Standard shows a grey "same"; one line on top: "Mill A's card: 3 rates differ from Standard."
7. Edit with a mill picked changes that mill's card only. The mill cards join what the brain watches (its inputs, as the rate master and freight do today), so a change re-costs the purchases as a rate master change does. Every card keeps versions like the rate master (who, when, Go back with do:restore_rates).
8. Check: (1) Mill A's new card, copied from Standard: Qlty-1 with Supplier "Mill A" = 177.16 ± 0.01, the same as with no mill. (2) On Mill A's card, Weaving_Rates Dobby/Matt, Yarn Dyed 0.37 → 0.40 Rs/pick: Qlty-1 with Mill A = 180.19 ± 0.01 (Sizing and weaving 33.84 → 36.36, Process wastage 9.73, Overhead 8.98, Margin 11.79); with no mill or with Mill B = 177.16. (3) Only rows naming Mill A move, in Right cost, Purchases and Home; every other row stays the same. (4) Go back on Mill A's card gives 177.16 again. (5) Standard with my rates (check_engine) = 177.43 ± 0.01.
9. Safeguard: new tables only; Standard rates and their versions untouched; the test changes are on made-up data. No before/after file (rule 12).

G. Right cost (FE-RightCost-List, FE-RightCost-Shared, FE-Compare, FE-Pack, FE-NegoDesk; track 1 makes the CONFIG changes; figures, verdicts and BE- logic unchanged; pictures 04, 05, 06 and 08)
1. Tabs: Items · Group items · Compare · Negotiation desk · What-if. Group items is not built: hover or click says "Coming soon" (picture 04). Compare is today's Compare (page:cost), as a tab. The Negotiation pack (page:pack) opens from the Negotiation desk tab's ⋮, in a pop-up of its own (today's pack, unchanged). The Mills tab and its block go (delete its files only where nothing else uses them; say which in the plan). Each tab shows for the roles that see it today.
2. "+ New cost" (top right, navy) opens today's pop-up straight away, no menu. The pop-up's tabs: New cost (today's Create cost, unchanged; the tab reads "New cost", the words "Create cost" elsewhere stay) · Bulk upload (part H; do:upload). Compare and Negotiation pack leave the pop-up.
3. Items: the table starts right under the tabs. The 4 tiles and the price basis line go, on every tab; the basis line goes into the ⓘ of the Should-cost header. The buttons over the list go (Upload quotes, Uploads (n), Download Excel ▾): they are in the toolbar's ⋮ already. In the ⋮, "Uploads" reads "Quote uploads (n)", Download Excel stays (its menu as today), and Upload quotes, Create cost, Compare and Negotiation pack go.
4. Table and toolbar exactly as today: search, Showing X of Y records, grid and list icons, the view menu, sort, filters, ⋮, the Columns panel, tick boxes. One header row. No row hover pop-ups on a computer. Default sort as today: Push on firm verdicts first.
5. View menu (picture 05): Costing view (today's "Default", renamed on Right cost only), List view, a line, then today's saved views and the person's own. Costing view and List view set the columns, with no filter. A saved view keeps its filters and shows the columns of the last of the two used (Costing view at first). Each of the two keeps its own column choices. Saving a search works on either, as on Default today.
6. Costing view columns (picture 04): Fabric (pinned: the code in aqua and the name; a grey second line: warp × weft counts · EPI × PPI · route) | today's 8 cost-group columns (COST_GROUPS, from GET /api/costs/groups), headed Yarn, Yarn dyeing, Sizing & weaving, Dyeing & finishing, Process wastage, Overhead, Margin, Upcharges | Should-cost Rs/m (bold on a light aqua column; second line "<should-cost + freight> with freight") | Quoted Rs/m (today's price column; the mill under it) | Gap % | Gap Rs (total) | Verdict (today's pill; second line Firm or Tool unsure). Every other column stays in the Columns panel, unticked in this view.
7. The 8 cost-group headers share one light aqua band (#e6f6f6); hovering any of them shows "Cost break-up, Rs per metre".
8. Fit: at 1366 x 900 with the panel folded, every Costing view column shows in full, with no sideways scroll and 13 rows on screen. Headers wrap only at a space; a figure is never cut; only the Fabric column's two lines may end in "…".
9. List view (picture 05): Fabric code (pinned), then the quote template's columns in the template's order, one cell each: Description, Supplier, Route, Weave, Pattern, Finish, Warp yarn, Weft yarn, Count system, Warp count, Weft count, Warp yarn dyeing, Weft yarn dyeing, Piece shade, EPI, PPI, Finished width (in), Reed space (in), Loom type, Mill tier, Order size, Print method, Dobby shafts, Top beam, Weft (yarn dyed), Rate card quantity, Warp yarn price override, Weft yarn price override, Weaving rate override (Rs/pick), Extra charge (Rs/m), Order quantity (m), Receiving plant, Price unit, GST included, Freight included; then the 8 cost groups, Should-cost Rs/m, Should-cost + freight Rs/m, Quoted Rs/m (the template's Quoted price, shown once, here), Gap %, Gap Rs (total), Verdict. A column empty on every row shown is hidden, as today. The template values are asked from the server only when List view is shown, as the cost groups are today. It scrolls sideways; Fabric code stays.
10. Grid (cards): as today.
11. Only the layout changes: figures, the price basis and the verdict words stay. A row's 8 cost groups add up to its should-cost ± 0.01.
12. Phone, under 700 px (picture 08): Compact rows become one card per fabric: the code and name with the should-cost on the right; construction · mill with "<should-cost + freight> with freight"; Quoted, the gap in Rs and % and the verdict pill; a thin bar of the 8 cost groups. A tap opens the fabric. Detailed and Table in ⋮ stay. The tabs scroll in one row. No sideways scroll.
13. Right cost › Uploads becomes "Quote uploads": the same page, the same address (#uploads).
14. Check: on the made-up data Qlty-1's row reads 74.10, 30.95, 33.84, 8.28, 9.57, 8.83, 11.59, 0.00 and should-cost 177.16; GET /api/calculator and GET /api/costs answer the same figures before and after; the Excel downloads hold the same figures; at 1366 x 900, 13 rows with no sideways scroll and no "…" in a figure or header; at 390 x 844, cards with no sideways scroll; Group items says "Coming soon" on hover and on click and opens nothing; ?new=compare and ?new=pack open their new places.
15. Safeguard: layout only; no rate changes.

H. Bulk upload and the Uploads page (FE-BulkUpload and FE-Uploads, new pages; BE-Uploads and DB-Uploads, new blocks; BE-Calculator's check runs as a job, its costing unchanged; pictures 06 and 07)
1. New cost › Bulk upload is today's Upload quotes (picture 06): drop the file (the RightPrice template or a mill's own price sheet, as today), Download the template, the ticks Freight included, GST included (its % box shows when ticked) and Priced a kilo, then Check the file. Freight included and GST included start unticked. Mill and Plant show only when Freight included is ticked (that file is then one mill's; the plant names its lane), or when the dropped file names no mill on its rows (a mill's own price sheet): the file is read when dropped (its layout and lines, no costing) to know this. Otherwise each row's lane comes from its own Supplier and Receiving plant columns, as today when Mill and Plant are blank. A row's own Freight included, GST included and Price unit columns still win over the ticks.
2. Only the pop-up's starting ticks change: TERMS_DEFAULT, the uploads already kept, rows added from Create cost and the Claude connector's calculator_upload stay as they are. The template's Read me line follows the pop-up (prices are taken without freight and GST unless ticked). Say this in the plan.
3. Check the file starts a job, and the pop-up says "Each line is costed in the background: see Uploads." It may be closed; left open, it shows the same count and, when ready, Import N rows. The job reads the file, then costs it line by line with today's check (rules/calculator.py check and brain.quote_costings: no second costing path), keeping each line's result as it goes. It runs like the purchase-file and Fab library jobs (queued, working, alive_at) and goes on from the next line after a restart.
4. The Uploads page (the Uploads icon at the bottom of the side panel; #all-uploads; picture 07) lists every file brought in, from every place that takes one, on the screens and through the Claude connector: Right cost quotes, Purchase file, Fab library, Mill cost sheet, Yarn prices (Bring in prices), Blend yarn template, Freight charges, Exchange rates, and any other (count the upload points with a command and list them in the plan). It opens for anyone let in. Rows start from this release; earlier uploads stay on their own pages.
5. Columns, as my PLM's Import Data (WFX), in this order: status icon (✓ done; ⚠ some lines failed or the file failed; a turning ring while working; ◉ waiting for Import), Batch ID (U-0001 on), Status (Queued, In Progress, Ready to import, Completed, Validation Failed), File Name, Object, Imported On, Completed On (when the last line was done), Records Processed ("done | total", a thin bar under it while In Progress), Summary ("failed | passed", failed in red, passed in green).
6. Toolbar: today's RP.table: Search by ID or Name, Showing X of Y records, sort by Imported On (newest first), filters Object and Status, Columns, tick boxes.
7. A quote file goes Queued → In Progress (Records Processed counts the lines done and moves while you work on other pages) → Ready to import → Import → Completed. Every other object goes Queued → In Progress → Completed or Validation Failed, counting its lines as its own job does today.
8. A click on a batch opens a side panel "<Batch ID> · line by line": the file and the object; "86 of 86 lines · 84 costed · 1 not costed · 1 left out" over a bar; one row per line: Line, Fabric, Should-cost Rs/m, Status (Costed; Not costed: <why>; Left out: <why>; Already kept: not added twice; Working out…; Waiting). At Ready to import: "Import N rows" (N as today's Import counts: costed plus not costed) and "Nothing is kept until you import." Import is today's upload of the same file (sha256 checked); the batch then shows Completed, and Right cost shows the rows costed as today.
9. Summary: failed = not costed + left out; passed = costed + already kept. Validation Failed = the file itself could not be read (wrong columns, not a quote sheet): nothing kept, the reason in the side panel.
10. Each person sees their own uploads; Admin sees everyone's. The Uploads icon's ring fills while one of yours is In Progress.
11. The standard quote template and method come later (from me).
12. Check: a made-up 120-line quote file goes In Progress and Records Processed counts to 120 | 120 while another page is open; a line without PPI shows "Not costed: <why>"; a line without a fabric code shows "Left out: no fabric code"; Summary 2 | 118; Ready to import; "Import 119 rows"; Completed; each costed line equals Create cost for the same fabric (the Qlty-1 line 177.16 on the made-up master); a file with wrong columns shows Validation Failed and keeps nothing; a restart halfway goes on and ends with the same counts; a Buyer sees only their own rows; a purchase file and a Fab library upload each add a row.
13. Safeguard: the costing is today's; nothing is kept before Import; no rate changes.

I. Yarn prices at 7 AM (BE-Notifications and DB-Notifications, new blocks; FE-Notifications, a new sheet; FE-Shell's web/sw.js; as MailHub's morning summary: Web Push, no paid service; picture 08)
1. Every day, Sunday too, at 7:00 India time: one notification on each device that turned it on. Title "Yarn prices today"; text as picture 08: "Cotton 40S Rs 342 (+2) · 30S Rs 302 · 60S Rs 440 · Shankar-6 Rs 66,134 a candy · USD Rs 84.20". Figures from the yarn master, the latest cotton price and the latest USD rate; the change since the day before in brackets, none when the same.
2. When nothing changed since the day before: "No new yarn prices since <date>", with the same figures.
3. A tap opens Market prices › Yarn prices.
4. The bell (bottom of the side panel; on a phone, in the account sheet) opens Notifications: "Yarn prices at 7 AM" with Turn on (asks the browser's permission on this device), Send a test (says one of three: the push service refused it, the push service took it, this device showed it; one test per 10 seconds), Turn off (removes this device), and which yarns: Cotton 30S, 40S and 60S, Shankar-6 and USD at first; each person may change them.
5. iPhone: only the home-screen app (iOS 16.4 or later) can get it; in a Safari tab, Notifications says so and shows the Add to Home Screen steps.
6. Web Push inside the app (RFC 8291 encryption, RFC 8292 VAPID) with the cryptography package (pinned in requirements-ci.lock; add it to requirements.txt, then run python tools/blocks_check.py --lock). Prove the encryption with RFC 8291's Appendix A example.
7. Keys: the server makes its VAPID key pair on first use and keeps the private half in the database, encrypted with a key the app makes in RIGHTPRICE_DATA (never in the database, the code or a log). If that key is lost, a new pair is made and each device turns on again by itself when next opened.
8. Sending: a timer inside the app wakes every 5 minutes. Each device's send first claims "yarn-alert-<date>-<device>" in the database; a run from 7:00 to 10:00 sends what is not yet claimed; after 10:00 that day's is dropped. The push service refusing for now (429, 5xx) or a network error before sending frees the claim for the next run; a timeout after sending keeps it (never two); 404 or 410 removes the device; any other refusal keeps the claim and goes to the error log.
9. Lock-screen text: yarn names and figures only; no mill names, no quotes.
10. Azure: the timer needs Always On (docs/AZURE_DEPLOY.md lists it On). Before merge, ask me to confirm it in the Azure portal (the web app › Configuration › General settings › Always on).
11. Check: on a made-up clock, 06:59 sends nothing, 07:00 one per device, 07:05 none; after a 503 it is sent at the next run; after a timeout it is not sent again; a device turned off gets nothing; a 410 removes the device; the RFC 8291 example passes; Send a test works on my iPhone (home-screen app) before merge.
12. Safeguard: it reads prices only; no rate changes; no secret in code, logs or chat.

Check and safeguard
1. Qlty-1: check_engine with my rates = 177.43 ± 0.01 (base 154.98, Rs/kg 859.14, GSM 140.19); Create cost's example on the made-up master = 177.16 ± 0.01 (Rs/kg 855.14, GSM 140.63); before and after every track.
2. No rate changes. Tracks 1, 2, 3 and 5 move screens only (no rate, data or migration change); track 4 adds tables for mill cards and leaves Standard rates as they are; track 6 adds the uploads log and its job; track 7 adds its own tables. Standard's default freight starts empty.
3. GET /api/calculator, GET /api/costs, Home's money row and the Suppliers totals answer the same figures before and after (no mill card exists yet).
4. check_server.py and check_browser.py ALL OK; GitHub "checks" green (every check runs: DB- blocks and more than six blocks).
5. Screenshots of every new or moved page, desktop 1366 x 900 and phone 390 x 844, light and dark, to me before merge.
6. Made-up data and made-up mill names only (rule 4). Never a key or password in chat.
7. Docs: CLAUDE.md (part A), docs/PAGES.md, docs/BLOCKS.md, docs/blocks/*.md (new entries), README, PROGRESS.md and docs/HANDOVER.md use the new names.
8. After merge: the live check (/mcp/health, the build header, deep_health), read-only.

Later, asked one at a time: more notifications (a yarn price move beyond a band, a quote to re-quote) and a list of past ones under the bell; Cotton forecast and Exchange rate forecast; Group items; Downloads; the standard quote template and method; the Claude connector's rate tools for a mill's card; Calculation settings shows K 0.00059 as 0.001; sub-table alignment.

## GP's answers before the build (9 Dec 2026)

1. Yarn prices: Right cost's standard table (toolbar, views, Columns) with the All / Cotton / Blends chips and Edit above it, not picture 02's plain table.
2. Mill rate card with a mill picked: a third column with the difference (+0.02) beside the mill's figure, as picture 03; "same" in grey where equal.
3. Uploads page: the Fabric list upload gets a row (object "Fabric list").
4. Uploads page: Claude's cost-a-template-file tool (POST /api/bulk) gets a row too (object "Cost template"), though it keeps nothing.

## GP's answers to the check round (9 Dec 2026; the questions are in ia-v3-questions.md)

Recommended (R) taken on every question except these:
- **3:** every Right cost tab after Items follows the Calculator switch (Compare, Group items, Desk, What-if); while it is on
  "admins", a Buyer has no Negotiation pack.
- **4:** on a phone, New cost is the "+ New cost" on Right cost's page (it stays there on the phone too).
- **12:** when a row's freight is not set, the Should-cost cell has no second line.
- **26:** a fabric code bought from several mills is costed per mill, each mill's lines on that mill's card (Standard if it
  has none); its one Purchases row shows the metre-weighted should-cost, and the price paid is compared with that; the
  fabric's page shows each mill's line.
- **33:** Mill sheet terms are on each mill's card (a card holds all 14 Rate card tables).
- **35:** no Mill picker on Calculation settings; a mill's Finishing shrinkage is edited on its Rate card (Finishing chip).
- **43:** a waiting quote batch is held 30 days ("Expired" after), Import by the uploader or Admin, and a Discard button.
- **48:** the batch side panel is exactly picture 07 (Line, Fabric, Should-cost, Status); today's extra check detail goes.
- **49:** Bulk upload keeps each row's Supplier as the file has it. The Mill box fills rows only when the whole file names
  no mill (a mill's own price sheet); in a file that names mills, a row with no Supplier is "Left out: no mill". With
  Freight included ticked, Mill and Plant give the freight lane.
