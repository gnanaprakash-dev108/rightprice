# RightPrice pages and their block names

Every page has its own block name (since 7 Dec 2026). Copy the name from this list to ask for a change:

- `FE-Purchases-FabGroups: <what you want>` changes the look and flow of that page only.
- A logic change names the BE- block (after "Uses:"). Claude first lists every page that uses it.
- A shared block (`FE-Kit`, `FE-Shell` or an `FE-<Area>-Shared`) changes several pages at once.

Each line: block · page name · address · Uses: the logic blocks the page calls.

## Home

- `FE-Home` · Home (the Dashboard; titled "Home" since 13 Dec 2026) · `#dashboard` · Uses: BE-Dashboard, BE-Suppliers, BE-RightCost

## Right cost

- `FE-RightCost-List` · Right cost › Items · `#rightcost` · Uses: BE-RightCost
- Right cost › Group items: not built (Coming soon, on hover or click)
- `FE-Compare` · Right cost › Compare · `#rightcost?new=compare` (opens the Compare tab) · Uses: BE-Engine, BE-RightCost
- `FE-NegoDesk` · Right cost › Negotiation desk · `#rightcost` · Uses: BE-NegoDesk
- `FE-RightCost-WhatIf` · Right cost › What-if · `#rightcost` · Uses: BE-Calculator
- `FE-RightCost-Uploads` · Right cost › Quote uploads (⋮) · `#uploads` · Uses: BE-Calculator
- `FE-Meeting` · Meeting sheets · `#meeting` · Uses: BE-NegoDesk
- `FE-Club` · Club orders · `#club` · Uses: BE-NegoDesk
- `FE-Fabric-Page` · A fabric's page · `#item/<a fabric>` · Uses: BE-Engine, BE-RightCost, BE-Suppliers, BE-Purchases, BE-NegoDesk, BE-Calculator

## New cost (Right cost's button)

- `FE-CreateCost` · New cost › New cost · `#rightcost?new=cost` (`#cost` too) · Uses: BE-Engine (the path finder's S1 to S64, `situations.py`), BE-RightCost, BE-FabGroups, BE-Settings, BE-Rates (the cost table's rules, `cost_table.py`: weave types, Warp / Weft dyed %, Print ground)
- `FE-BulkUpload` · New cost › Bulk upload · `#rightcost?new=bulk` (`#bulk` too; Right cost's Upload quotes opens it) · Uses: BE-Uploads
- `FE-Pack` · Negotiation pack (a popup over Right cost › Negotiation desk) · `#rightcost?new=pack` · Uses: BE-Pack

## Market prices

- `FE-Market-Dashboard` · Market prices › Dashboard (the first tab; a phone's Prices opens it) · `#market` (a phone's price view: `#market/<id>`, e.g. `#market/fx:USD`) · Uses: BE-Rates (rules/market.py: the yarn, cotton and exchange-rate prices with their change, the same figures as the bell's Market today and the 7 AM message)
- `FE-Market-Yarn` · Market prices › Yarn prices › Yarn prices · `#yarn` (this month), `#yarn/<YYYY-MM>` (a month; `#yarn/blends`, `#yarn/cotton` and `#blendyarns` open this month), `#yarn/mill/<id>[/<YYYY-MM>]` (In-house: a mill's sheet), `#yarn/web[/<YYYY-MM>]` (From the web), `#yarn/suggestions[/<YYYY-MM>]` (Suggestions) · Uses: BE-Rates (the month's yarn prices: `/api/yarn-prices`, the Rs 1 placeholder, similar names, migrate, upload; Fibre_Factors; Change history from the blend yarn prices' log; stage 4, GP 17 Dec 2026, rules/yarn_sheets.py M1-M6: the mill sheets (never read by a costing), the change % vs last month and 12 months, the web prices matched by Yarn or a Similar name, Suggestions and Keep into a mill's sheet; rules/yarn_backfill.py: Fill from web indices, past months from the kept web indices, GP 18 Dec 2026)
- `FE-Market-YarnForecast` · Market prices › Yarn prices › Yarn forecast (titled "Yarn forecast", crumb Market prices › Yarn forecast, 13 Dec 2026) · `#forecast` (its chips: `#forecast/report`, `#forecast/settings`) · Uses: BE-Forecast
- `FE-Market-CostAhead` · Market prices › Yarn prices › Yarn forecast › Fabric cost ahead · `#forecast/ahead` (`#budget` opens it) · Uses: BE-Forecast
- `FE-Market-BringIn` · Market prices › Yarn prices › Bring in prices · `#intake` (Upload: the yarn prices file into Standard or a mill's sheet, other files, Our mills' prices; `#intake/mills`), `#intake/web` (Web sites, with Data sources folded; `#intake/sources`; `#forecast/sources` and `#forecast/mills` open them); API: Coming soon when clicked · Uses: BE-Rates (rules/yarn_prices.py and rules/yarn_sheets.py: the upload into a target), BE-Forecast (rules/yarn_web.py W1-W5: the web sites, on/off, the weekly reading into review, Keep / Skip)
- `FE-Market-Cotton` · Market prices › Cotton prices › Cotton prices · `#cotton` · Uses: BE-Rates (rules/market.py: the cottons' prices and change; rules/cotton_sites.py: the sites read every day)
- Market prices › Cotton prices › Cotton forecast: not built (Coming soon)
- `FE-Market-CottonIn` · Market prices › Cotton prices › Bring in prices · `#cotton-in` · Uses: BE-Rates (rules/cotton_sites.py: the sites read every day (CAI, CCI, Cotlook; MCX and ICE a link and a switch), their switches, the readings kept or dropped; rules/rates.py: a price added)
- `FE-Market-FX` · Market prices › Exchange rates › Exchange rates · `#fx` · Uses: BE-Rates (rules/fx.py, rules/fx_daily.py: the daily FBIL rates and their month averages)
- Market prices › Exchange rates › Exchange rate forecast: not built (Coming soon)
- `FE-Market-FXIn` · Market prices › Exchange rates › Bring in exchange rates · `#fx-in` · Uses: BE-Rates (rules/fx.py, rules/fx_daily.py: the fetch, its two switches, the last 7 fetches)

## Rates and settings

- `FE-Rates-RateCard` · Rates and settings › Mill rate card › Rate card: one sheet, a sheet tab per mill (Standard, each mill's sheet with "N differ", + Create new) · `#ratecard` (Standard), `#ratecard/mill/<mill key>` (a mill's sheet); `#ratecard/<table or old chip>`, `#rates`, `#rates/<table>`, `#settings/<rate card table>` open Standard scrolled to that table · Uses: BE-Rates (the cost table's tables and the mill cards' move onto them, `cost_table.py`)
- `FE-Rates-CostSheets` · Rates and settings › Mill rate card › Mill cost sheets (titled "Mill cost sheets", crumb Rates and settings › Mill cost sheets, 13 Dec 2026) · `#costsheets` · Uses: BE-Rates
- `FE-Rates-Freight` · Rates and settings › Freight charges: one sheet for every mill (lanes; Default Rs/kg, Excel template, History) · `#freight` · Uses: BE-Rates
- `FE-Rates-Settings` · Rates and settings › Calculation settings: one sheet (General, Tool unsure, Create cost checks' line; Weave list; Content groups; Supplier cost ratios below) · `#settings`, `#settings/<table or old chip>` scrolled to that card (`#rates/<Settings, Supplier_Benchmarks, Weaves or Content_Groups>` too) · Uses: BE-Rates, BE-Settings
- `FE-Rates-CostChecks` · Rates and settings › Calculation settings › Create cost checks · `#settings/checks` (`#cost-checks` opens it) · Uses: BE-Settings

## Purchases

Purchases › Order, Fabric, Supplier (GP, 11-12 Dec 2026): each page is titled Purchases, with the tab row and its chips; the
crumb reads "Purchases › <chip>".

- `FE-Purchases-Lines` · Purchases › Order › Order · `#purchase-lines`, `#purchase-lines/<filters>` (an order's own lines: `po=<order>`) · opens on Bulk, chips Bulk / Sample / Return; a return's Return tag and bracketed figures (FE-Kit's bracketNeg; GP, 17 Dec 2026) · Uses: BE-Purchases
- `FE-Purchases-OrderGroups` · Purchases › Order › Order group · `#order-groups` · Uses: BE-Purchases (the purchase lines' filters, one row per order)
- `FE-Purchases-FabLibrary` · Purchases › Fabric › Fabric list, a code's page · `#fab-library`, `#fab-library/<a code>` · Uses: BE-FabLibrary
- `FE-Purchases-FabGroups` · Purchases › Fabric › Fabric group · `#groups` · Uses: BE-FabGroups
- `FE-Purchases-FabGroup` · A Fab group's page (under Fabric › Fabric group) · `#group/<a Fab group>` · Uses: BE-FabGroups
- `FE-Suppliers` · Purchases › Supplier › Suppliers · `#suppliers` · Uses: BE-Suppliers, BE-RightCost
- `FE-Supplier-Page` · A supplier's page (under Supplier › Suppliers) · `#supplier/<a mill>` · Uses: BE-Suppliers, BE-RightCost
- `FE-Purchases-Files` · Purchase files (by address, and Order › Order's "Upload purchase file") · `#purchase-files` · Uses: BE-Purchases
- `FE-Purchases-SamplesBulk` · Samples vs bulk (by address) · `#samples` · Uses: BE-Purchases, BE-FabGroups
- `FE-Purchases-Plan` · Plan purchases (by address) · `#plan` · Uses: BE-NegoDesk

## The side panel's foot

- `FE-Uploads` · Uploads (every upload's batch; a batch's side panel, line by line) · `#all-uploads` · Uses: BE-Uploads

## The account menu (the initials)

- `FE-Users` · Users and roles · `#users` · Uses: BE-Access
- `FE-Admin-ChangeRecord` · Change record · `#audit` · Uses: BE-Platform, BE-Access (the names)
- `FE-Admin-ErrorLog` · Error log · `#errors` · Uses: BE-Platform, BE-Access (the names)
- `FE-Admin-Switches` · Feature switches · `#switches` · Uses: BE-Platform, BE-Access (the names)
- `FE-Admin-Health` · Database health · `#health` · Uses: BE-Platform
- `FE-Connections` · Claude connections · `#connections` · Uses: BE-Connect, BE-Access (an admin's names)
- `FE-Connect-Allow` · "Allow Claude?" (Claude's sign-in, outside the app's screens) · `/oauth/authorize` · Uses: BE-Connect

## Panels (over a page)

- `FE-Purchases-PricePopup` · The price popup (price over time) · opens from a fabric code · Uses: BE-Purchases, BE-FabGroups
- `FE-Fabric-Page` · Right cost's quick view · opens from a Right cost row · Uses: as a fabric's page
- `FE-RightCost-List` · Right cost's Filters drawer · opens from Right cost's Filters · Uses: BE-RightCost
- `FE-Notifications` · Notifications (yarn prices at 7 AM: Turn on, Send a test, Turn off, which yarns, your devices) · opens from the bell at the side panel's foot; on a phone from the account sheet; Market today at its top, 17 Dec 2026; Market changes under it and a dot on the bell, 18 Dec 2026 · Uses: BE-Notifications, BE-Rates (rules/market.py)
- `FE-Messages` · Messages (the inbox list, New message with a pasted Excel table and the @ picker, Apply to Yarn prices; the fabric page's "Messages on this line" card) · opens from the bell (wiring later) and a Right cost line's Item tab · Uses: BE-Messages, BE-Rates (the month's yarn prices, saved through the Yarn prices page's rule)

## Shell and shared parts (not pages: a change here changes several pages)

- `FE-Shell` · The side panel, its menus and pop-ups, the account menu, the phone's bottom bar, Uploads, Downloads and Notifications at the panel's foot (the Uploads page itself: FE-Uploads) · every page · Uses: BE-RightCost, BE-Access
- `FE-Kit` · What every page shares: tables, buttons, figures, dates · every page · Uses: BE-Engine, BE-Dashboard
- `FE-RightCost-Shared` · Right cost's head and tabs, Download Excel's menu, Upload quotes · Right cost's pages · Uses: BE-Calculator
- `FE-Rates-Shared` · The page's one line and its ⓘ; the sheets' one editing engine (every figure a box for do:edit_rates, yellow when changed, amber edge and ⚠ on a Placeholder, "Save · N changes", Undo changes, the source line, the keys, the leaving question) and its small button, link, drop-down, box and pop-up helpers · Rate card, Freight charges, Calculation settings (the line and ⓘ also Mill cost sheets, Create cost checks) · Uses: BE-Rates (one Save: PUT /api/tables, a card's save, the freight batch)
- `FE-Market-Shared` · The dated yarn rates card; Yarn forecast's and Fabric cost ahead's helpers · Yarn prices, Bring in prices, Yarn forecast, Fabric cost ahead · Uses: BE-Rates, BE-Forecast
- `FE-Purchases-Shared` · Purchases' tabs, tiles, chart and helpers · Purchases' pages and the supplier pages · Uses: BE-Purchases
- `FE-Admin-Shared` · What the four admin pages share · the admin pages · Uses: none
