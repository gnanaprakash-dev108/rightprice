# RightPrice pages and their block names

Every page has its own block name (since 7 Dec 2026). Copy the name from this list to ask for a change:

- `FE-Purchases-FabGroups: <what you want>` changes the look and flow of that page only.
- A logic change names the BE- block (after "Uses:"). Claude first lists every page that uses it.
- A shared block (`FE-Kit`, `FE-Shell` or an `FE-<Area>-Shared`) changes several pages at once.

Each line: block · page name · address · Uses: the logic blocks the page calls.

## Home

- `FE-Home` · Home (the Dashboard) · `#dashboard` · Uses: BE-Dashboard, BE-Suppliers, BE-RightCost

## Right cost

- `FE-RightCost-List` · Right cost, the Items tab · `#rightcost` · Uses: BE-RightCost
- `FE-NegoDesk` · Right cost > Negotiation desk tab · `#rightcost` · Uses: BE-NegoDesk
- `FE-RightCost-Mills` · Right cost > Mills tab · `#rightcost` · Uses: BE-Calculator
- `FE-RightCost-WhatIf` · Right cost > What-if tab · `#rightcost` · Uses: BE-Calculator
- `FE-RightCost-Uploads` · Right cost > Quote uploads · `#uploads` · Uses: BE-Calculator
- `FE-Meeting` · Meeting sheets · `#meeting` · Uses: BE-NegoDesk
- `FE-Club` · Club orders · `#club` · Uses: BE-NegoDesk
- `FE-Fabric-Page` · A fabric's page · `#item/<a fabric>` · Uses: BE-Engine, BE-RightCost, BE-Suppliers, BE-Purchases, BE-NegoDesk, BE-Calculator

## New cost

- `FE-CreateCost` · New cost > Create cost · `?new=cost` · Uses: BE-Engine, BE-RightCost, BE-FabGroups, BE-Settings
- `FE-Compare` · New cost > Compare · `?new=compare` · Uses: BE-Engine, BE-RightCost
- `FE-Pack` · New cost > Negotiation pack · `?new=pack` · Uses: BE-Pack

## Prices

- `FE-Prices-Yarn` · Yarn prices · `#yarn` · Uses: BE-Rates, BE-Dashboard
- `FE-Prices-Cotton` · Cotton prices · `#cotton` · Uses: BE-Dashboard
- `FE-Prices-FX` · Exchange rates · `#fx` · Uses: BE-Rates
- `FE-Prices-Intake` · Bring in prices · `#intake` · Uses: BE-Rates
- `FE-Forecast` · Yarn forecast · `#forecast` · Uses: BE-Forecast
- `FE-Budget` · Budget · `#budget` · Uses: BE-Forecast
- `FE-Prices-RateTables` · Rate tables · `#rates` · Uses: BE-Rates
- `FE-Prices-RateCard` · Mill rate card · `#ratecard` · Uses: BE-Rates
- `FE-Prices-CostSheets` · Mill cost sheets · `#costsheets` · Uses: BE-Rates
- `FE-Prices-Freight` · Freight rates · `#freight` · Uses: BE-Rates
- `FE-Prices-BlendYarns` · Blend yarns · `#blendyarns` · Uses: BE-Rates
- `FE-Prices-Settings` · Calculation settings · `#settings` · Uses: BE-Rates, BE-Settings
- `FE-Prices-CostChecks` · Calculation settings > Create cost checks · `#cost-checks` · Uses: BE-Settings

## Purchases

- `FE-Purchases-Lines` · Purchase lines · `#purchase-lines` · Uses: BE-Purchases
- `FE-Purchases-Files` · Purchase files · `#purchase-files` · Uses: BE-Purchases
- `FE-Purchases-FabLibrary` · Fab library · `#fab-library` · Uses: BE-FabLibrary
- `FE-Purchases-FabGroups` · Fab groups · `#groups` · Uses: BE-FabGroups
- `FE-Purchases-FabGroup` · A Fab group's page · `#group/<a Fab group>` · Uses: BE-FabGroups
- `FE-Purchases-SamplesBulk` · Samples vs bulk · `#samples` · Uses: BE-Purchases, BE-FabGroups
- `FE-Suppliers` · Supplier list · `#suppliers` · Uses: BE-Suppliers, BE-RightCost
- `FE-Supplier-Page` · A supplier's page · `#supplier/<a mill>` · Uses: BE-Suppliers, BE-RightCost
- `FE-Purchases-Plan` · Plan purchases · `#plan` · Uses: BE-NegoDesk

## Settings (the account menu)

- `FE-Users` · Users and roles · `#users` · Uses: BE-Access
- `FE-Admin-ChangeRecord` · Change record · `#audit` · Uses: BE-Platform
- `FE-Admin-ErrorLog` · Error log · `#errors` · Uses: BE-Platform
- `FE-Admin-Switches` · Feature switches · `#switches` · Uses: BE-Platform
- `FE-Admin-Health` · Database health · `#health` · Uses: BE-Platform
- `FE-Connections` · Claude connections · `#connections` · Uses: BE-Connect
- `FE-Connect-Allow` · "Allow Claude?" (Claude's sign-in, outside the app's screens) · `/oauth/authorize` · Uses: BE-Connect

## Panels (over a page)

- `FE-Purchases-PricePopup` · The price popup (price over time) · opens from a fabric code · Uses: BE-Purchases, BE-FabGroups
- `FE-Fabric-Page` · Right cost's quick view · opens from a Right cost row · Uses: as a fabric's page
- `FE-RightCost-List` · Right cost's Filters drawer · opens from Right cost's Filters · Uses: BE-RightCost

## Shell and shared parts (not pages: a change here changes several pages)

- `FE-Shell` · The side panel, its menus, the account menu · every page · Uses: BE-RightCost, BE-Access
- `FE-Kit` · What every page shares: tables, buttons, figures, dates · every page · Uses: BE-Engine, BE-Dashboard
- `FE-RightCost-Shared` · Right cost's head, tabs and tiles, Upload quotes · Right cost's pages · Uses: BE-Calculator
- `FE-Prices-Shared` · The dated yarn rates card; Yarn forecast's and Budget's helpers · Yarn prices, Bring in prices, Yarn forecast, Budget · Uses: BE-Rates, BE-Forecast
- `FE-Purchases-Shared` · Purchases' tabs, tiles, chart and helpers · Purchases' pages and the supplier pages · Uses: BE-Purchases
- `FE-Admin-Shared` · What the four admin pages share · the admin pages · Uses: none
