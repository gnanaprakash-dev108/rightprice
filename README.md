# RightPrice: Fabric Should-Cost Tool

Works out what a woven fabric should cost ex-mill, in Rs per metre and Rs per kg, from its
construction and a set of rate tables, and compares that with a quote or a purchase order price.

Version 1 is calibrated for 100% cotton woven fabrics. Blends and linen (PV, PC, cotton-elastane, polyester, viscose, wool,
linen and their blends) are costed from their composition (`blends.py`: each fibre's yarn by its share, at the side's count in
Ne, lea, Nm or denier, with the fibre factors of the rate table Fibre_Factors), but on placeholder yarn rates until GP enters
blend yarn prices (Market prices > Yarn prices) and on cotton's process rates, so every such costing says "Tool unsure: rates not
confirmed yet". What is live, GP's open decisions and
the rules for working on it are in [PROGRESS.md](PROGRESS.md) (a short status page); how each part got here is in its
block's note, `docs/blocks/<BLOCK>.md`, and in [docs/HISTORY.md](docs/HISTORY.md).

> **Keep this repository private.** `inputs/` holds the market yarn history. Since part F1 (1 Dec 2026) GP's purchase file,
> PLM extract and the pilot's workbooks are no longer in it (they stay in git history); the checks run on made-up data. Since 1 Dec 2026 only the data files the app or the checks
> read are kept (docs/BLOCKS.md, DATA); the rest were deleted from the repository but stay in its git history.

## Run it

RightPrice keeps its data in PostgreSQL (16, the version of the Azure database), named by the setting `DATABASE_URL`.
A PostgreSQL of your own on a laptop, either way:

```
# Docker
docker run -d --name rightprice-pg -e POSTGRES_PASSWORD=local -p 5432:5432 postgres:16
export DATABASE_URL=postgresql://postgres:local@127.0.0.1:5432/postgres

# or apt (Debian, Ubuntu)
sudo apt install postgresql
sudo -u postgres psql -c "ALTER USER postgres PASSWORD 'local'"
export DATABASE_URL=postgresql://postgres:local@127.0.0.1:5432/postgres
```

Then:

```
pip install -r requirements.txt
python -m uvicorn server:app --port 8000
```

and open `http://localhost:8000`. At its first start on an empty database the app adds its tables and begins from
`data/Rate_Master.xlsx` (see "Where the data is kept"). None of the source workbooks are needed to cost a fabric.
On Windows, `Start RightPrice.bat` does the same on port 8502 (set `DATABASE_URL` first). Without `DATABASE_URL` the
app still starts, and every page says "RightPrice needs a PostgreSQL database: set DATABASE_URL (see README)".

The front end is hand-built (`web/`, plain HTML, CSS and JavaScript, no build step) and reads its
numbers from `server.py`. The back end has three layers (since 27 Nov 2026): the costing engine
(`engine.py`, `masters.py`: every number, every rate from the rate master), the business rules
(`rules/`: briefs, the fabric list, the pack, Right cost, the tracker, supplier pages, alerts, drafts,
the dashboard, rate edits) and the web requests (`server.py`, which reads a request, calls one rule
and shapes the answer). The rules read and write only through the data layer, `store.py`. Since
27 Nov 2026 there is one front end: the shell, with every page drawn in it (the earlier framed screens and the
Streamlit screens at `/classic` are retired).

Where the data is kept: in the PostgreSQL database `DATABASE_URL` names
(`postgresql://user:password@host:5432/postgres?sslmode=require`), the only store since 1 Dec 2026 (GP's decision: the
files store and the SQLite store are gone; the live site has run on Azure PostgreSQL since 27 Nov 2026). `/mcp/health`
still answers without one, saying why in `store_unavailable`.

A fresh install (an empty database) is begun from the data files in the data folder (`RIGHTPRICE_DATA`, or `data/`):
at its first start the app copies `Rate_Master.xlsx` (and any dated copies beside it, as earlier versions; the
repository keeps none since 1 Dec 2026),
`costing_log.csv`, `negotiations.json`, `alerts_seen.json`, `cost_sheets.json`, `item_status.json` and
`app_settings.json` in, in one transaction, checks that each reads back exactly as from its file and that every fabric
on the list costs the same to the paisa, and keeps nothing if anything differs. With none of them, it begins from the
rate master that came with the code. The files are only read, never changed and never used again; a note beside them,
`moved_to_database.json`, makes an empty database named for files already copied in refuse to start (a `DATABASE_URL`
naming the wrong database). A database that holds the data already copies nothing. `/api/store` says what the database
holds. `python store.py export <new folder>` writes the database out in those files' own form: a backup readable without
RightPrice, and a folder another install can be begun from. The tables are in `db/` (numbered files, applied once at
start); the full design for the later stages is `db/schema.sql`. The offline scripts (`rate_card.py`, `tools/refresh_groups.py`, `check_engine.py`), run without
`DATABASE_URL`, read and change only `data/Rate_Master.xlsx` in the code folder, and say so in one line when they start;
they never touch the live data (which is in the live database alone).

To host it on Azure, follow [docs/AZURE_DEPLOY.md](docs/AZURE_DEPLOY.md). The environment variable
`RIGHTPRICE_DATA` moves the data folder (imported price files, and the data files a first start copies in) to a folder
that survives redeploys.

## The checks

The server and browser checks need a test PostgreSQL, named by `RIGHTPRICE_TEST_DATABASE_URL` (never
`DATABASE_URL`, which they ignore; a setting naming an Azure server is refused). They make a throwaway database on it
for each part and drop it after; without the setting they fail, saying so. A test PostgreSQL as under "Run it" will do
(`postgresql://postgres:local@127.0.0.1:5432/postgres`).

```
export RIGHTPRICE_TEST_DATABASE_URL=postgresql://postgres@127.0.0.1:54329/postgres
python check_engine.py      # the engine on seven made-up example fabrics (no database needed)
python check_server.py      # the server on PostgreSQL; data files copied into an empty database proved; the guards
python check_browser.py     # every page in a browser (needs: pip install playwright; python -m playwright install chromium)
```

Each must print `ALL OK`. Run as above, each runs everything. One part at a time, as GitHub's checks do it:

```
RIGHTPRICE_CHECK_PARTS=suite python check_server.py               # parts: suite, access, assistant, move, layer
RIGHTPRICE_CHECK_SHARD=1/6 python check_browser.py                # the first of GitHub's six browser shards (2/6 ... 6/6)
```

One block or the smoke test only (named blocks, step 2): every check of `check_server.py` and `check_browser.py` is
tagged with the blocks of [docs/BLOCKS.md](docs/BLOCKS.md) it covers (their tables `CHECK_TAGS`), and

```
RIGHTPRICE_CHECK_BLOCKS=FE-Fabric-Page,BE-RightCost python check_server.py   # only those blocks' checks, and the smoke test
RIGHTPRICE_CHECK_BLOCKS=SMOKE python check_browser.py                        # the smoke test alone
python tools/blocks_check.py --changed                                       # the blocks this branch touches (against origin/main)
python tools/blocks_check.py --plan                                          # what GitHub would run for it
```

The smoke test always runs: every page and every tab of the New cost popup opened once on a computer (1440 x 900) and
an iPhone 13 (drawn, no error in the console, nothing scrolling sideways), every GET address asked once (no server
error), the example fabric costed (Rs 181.47 on the made-up rate master). A check outside any tagged part fails the run.

On GitHub (`.github/workflows/checks.yml`), each with a throwaway PostgreSQL 16:
- **A pull request that touches only FE- and BE- blocks (at most six)** runs the smoke test and those blocks' checks
  (the suite's parts and the browser's sections tagged with them, in up to three browser shards; users and roles and the
  AI assistant only if tagged), and for an FE- block **the screens against main**: every page's screenshot on main and
  on the change (same data, clock and seed), listing every page outside the blocks changed that differs by more than 0.2%
  of its pixels, with pictures (the run's artifact "screens"); a report for now, it fails nothing (one page differed
  between two runs of the same code). About 5 minutes for most FE- blocks, 8 for BE-RightCost.
- **Everything else runs everything, as before** (about 16 minutes): a DB- block, CHECKS, DEPLOY (`requirements.txt`),
  DATA, TOOLS, `docs/BLOCKS.md` itself, a file in no block, more than six blocks, the label `full-checks` on the pull
  request, every push to main, the nightly run (02:11 in India) and a run by hand. A full run is nine jobs: the server in
  three (`suite` with the engine, the map and the scripts; `assistant`; `access,connector,move,layer`) and the browser in six shards
  (`SHARDS` in check_browser.py, since 4 Dec 2026; the longest about 6 min of checks, so the server's `suite` is now the
  longest job).

A short job, **lint**, runs on every run (part F0): `ruff check .` (pyflakes level only: names never defined, imports and
variables never used; `ruff.toml`; never style), `node --check` on every front-end script, the golden costing set
(`python checks/golden_costing.py`: 32 made-up constructions, every figure within 0.5%; a change on purpose is written
with `--update --reason "..."`), and `pip-audit` on the packages (a report, it fails nothing).

The job named `checks` passes only if every job that ran passed; it is the check a merge waits for. A newer push to the
same pull request cancels the run it replaces. A failed nightly run shows red under Actions > Checks (filter by the event
"schedule") and GitHub e-mails it to whoever last changed the schedule.

## Blocks

Since 1 Dec 2026 the app is mapped into named blocks: [docs/BLOCKS.md](docs/BLOCKS.md) (FE-... the screens, BE-... the
rules, DB-... the tables, and TOOLS, CHECKS, DEPLOY, DOCS, DATA). Ask for a change by a block's name ("FE-Fabric-Page:
..."); the change then touches and is checked only in that block. Every file is in exactly one block
(`python tools/blocks_check.py`, run in GitHub's checks). An admin can see the names on the screens: user icon > Show
block names (off at first, kept in that browser). Each block lists its checks ("Check tags"), and a pull request that touches only FE- and BE-
blocks runs only theirs and the smoke test (above, "The checks"). Each block's history (what changed and why, newest first) is its note
in `docs/blocks/`; the scripts run by hand (TOOLS) are in `tools/`.

## Third-party code

Copied into the repository, served by the app itself (no CDN, no request to another site; the Content-Security-Policy is
unchanged), each exactly as released in a folder named with its version (a new version is a new folder):
- **Web Awesome 3.15.0** (MIT, npm `@awesome.me/webawesome`): its `dist-cdn` folder, without `react/`, `ssr/`, `types/`,
  `skills/`, the `.ts`, `.json` and `.html` files and `llms.txt`, with its `LICENSE.md`, in `web/vendor/webawesome-3.15.0/`.
  Loaded by `web/pages/wa-kit.js` (the components the app uses, not the autoloader); the theme is
  `styles/themes/default.css`. Free parts only, no licence key.
- **AG Grid Community 36.3.0** (MIT, npm `ag-grid-community`): `dist/ag-grid-community.min.js` and its `LICENSE.txt`, in
  `web/vendor/ag-grid-community-36.3.0/`. Community features only, no licence key.
- **Font Awesome Free** icons (CC BY 4.0): the few system icons Web Awesome's components draw (a tick, a chevron, a close
  ×), as SVG files in `web/icons/wa/system/`, each keeping its licence comment. The app's own icons in `web/icons/wa/` are
  ours.

Both libraries load once the page has drawn and the browser is idle, so a page's first draw is no later than before.
`web/vendor/` is served as never changing (immutable), skipped by the version walk on each load and by CI's parse step
(its files are ES modules), and kept by the service worker for offline use. These files arrive with stage 2 of the Dec 11
job (docs/HANDOVER.md).

## The foundation (part F0)

For admins (those who may see Users and roles), under the user icon: **Change record** (every admin change: who, when,
what it was and became), **Error log** (server errors and failed background jobs, kept 90 days, no request bodies or
figures), **Feature switches** (a new part can ship switched off and be switched on here without a deploy) and
**Database health** (`GET /api/health/deep`, also for the AI assistant's token: the database, its tables and rules, the
brain, the errors). The AI assistant has `recent_errors(limit, since)`, `change_record`, `deep_health`,
`feature_switches` and `set_feature_switch`. Every answer carries an `X-Request-ID` and the security headers; bodies over
30 MB (uploads: their own limits) get 413, more than 600 calls a minute to `/mcp` or 30 uploads a minute get 429. Logs are
one JSON line per request on stdout (`RIGHTPRICE_REQUEST_LOG=off` to silence). Application Insights is used only when
`APPLICATIONINSIGHTS_CONNECTION_STRING` is set and `requirements-monitoring.txt` is installed. The decisions behind all
this, and the earlier ones: [docs/adr/](docs/adr/README.md). Code: `foundation/`, `data_foundation.py`, `db/030`, `db/031`.

## Users and roles

Off until the app setting `RIGHTPRICE_ADMINS` (the first admins' sign-in addresses) is added; until then everyone
signed in may use everything, as before. With it, nobody gets in until an admin adds them under the user icon >
Users and roles, with a role: Admin, Rates editor, Buyer or Viewer (what each may see and do can be changed there; every
change is recorded). Every address the server answers needs a permission (`rules/access.py`, `ROUTES`), checked in
one place before the request reaches it (`server.py`, `AccessGate`); `check_server.py` fails if an address has none.
Actions (edit rates, upload, record steps ...) are strict; a page's tick decides which pages a role can open, not which
figures it can read (data several pages read stays open to a role with any of them).
The people are kept in the database (`db/003_users_and_roles.sql`). Steps: [docs/AZURE_DEPLOY.md](docs/AZURE_DEPLOY.md),
"Users and roles".

## Screens

Since 26 Nov 2026 the app opens in one shell: a left rail with Home (the Dashboard; Pilot results retired on 1 Dec 2026),
Right cost (the fabric list until part F2), Prices (market prices and exchange rates, the yarn forecast and the budget, the rate
master tables and settings) and Purchases (the purchase history: Purchase files, Purchase lines, the Fab library and
the Fab groups; also under the user icon, and on a phone in the Account sheet), and a "New cost" button that opens
Create cost, Compare and Negotiation pack as tabs in a popup (Bulk upload is Right cost's Upload quotes since part F2). (The eight costing and sourcing setup lists
that were kept in a browser and never read by any costing were deleted on 1 Dec 2026.) Colours (System, the default, follows the device;
or Light, or Dark), and settings, are under the user icon. The left panel floats and folds to icons; its arrow opens it to icons with their names. On a
phone, "Add to Home screen" in the browser gives it its own icon and a full-screen view.

**On a phone and offline (30 Nov 2026).** A service worker (`web/sw.js`, registered by `web/offline.js` with the
deployed version, so a deploy replaces it and clears its caches) keeps the app and the last answers seen: with no
connection the app still opens, shows the data last seen with "You're offline – showing data from <time>" and Retry,
and anything that would change data says it needs a connection. It never keeps anything but GET answers of this site
(not /mcp, sign-in, downloads, uploads or anything sent with an Authorization header), and the kept answers are
deleted when another person signs in on that browser and at Log out. Poppins is served by the app (`web/fonts/`, OFL).
On a phone (`web/phone.css`, `web/phone.js`; under 700 px wide or under 500 px high, the same as Right cost's cards): since package E
(30 Nov 2026, as GP's Mailhub app) the side panel is a bar of tabs at the foot of the screen (Home, Right cost, New cost,
Prices, Account; the purchase history is in the Account sheet), clear of the iPhone's home bar; the Prices and Account menus,
Right cost's Sort and filter and every ⋮ menu are one bottom sheet (handle, title, ×, Back closes only the sheet); Right cost
shows compact three-line rows (⋮ > Rows: Compact, Detailed or Table, kept in the browser); the Dashboard's and Prices pages' heading scrolls away, their tabs a
drop-down; long explanations fold behind "About this page" and Purchase lines' filters behind "Filters (n)"; big
figures in tiles are said short (Rs 45.7 lakh, Rs 12.3 cr; a tap shows the full figure); "Rs" never parts from its
figure; things to tap are 44 px on a touch screen; the price popup keeps its heading and × in view, shows a point's
value on a tap and says how many purchases a pile of points holds ("×9"), and closes when the address changes.
Everywhere: a page shows its shape in grey while it comes, one empty and error state (an icon, a title, a line, a button,
the detail behind "Details"), and messages that stay about 10 seconds (longer under a finger or the pointer) with Undo
where a change can be undone (status and remarks, the columns' Reset to default).

**Plain words, one style (package D, 30 Nov 2026).** A page and each Dashboard panel open with one plain line; how a
figure is worked out is folded under "How this is worked out" (on a phone the line and the fold sit behind "About
this page"). Figures are written one way everywhere: Indian grouping (1,14,350), a true minus sign (−), Rs a metre with
2 decimals, a percentage with 1, metres with none; dates as "23 Nov 2026" (the page is `lang="en-IN"`, so a date box
reads dd/mm/yyyy). The verdict's band is "the range against should-cost" (a band of percentages round should-cost for
the fabric type) and a Fab group's is "the Fab group price range" (the median of its purchases, ±5% to ±10%), on every
page, in the e-mail drafts' reasons and in the AI assistant's tools. A price older than 60 days is flagged (the
Dashboard's cotton trend, Cotton prices). Purchase lines opens on the lines that count in prices (domestic bulk orders
per metre), says so above the list, and "All lines" shows every line (`#purchase-lines/all`).

**Create cost: what may be typed.** Each typed figure is checked as it is typed and a message under its box says what
it may be; the cost waits until they are put right (nothing out of range is costed in Create cost; Bulk upload is as
before). The ranges are the costing's own limits where it has them (`rules/costing.py` `sanity`), else a range a woven
fabric's figures sit in:

| Field | Range |
|---|---|
| EPI, PPI | 20 to 400 (the costing's own) |
| Finished width | 30 to 130 inches (the costing's own) |
| Reed space | blank (from the width), or 30 to 176 inches, not narrower than the finished width and at most 35% wider (the costing's own) |
| A typed warp or weft count | Ne 4 to 200, in whatever count system is chosen (the costing's own) |
| Supplier's quote | Rs 1 to Rs 5,000 a metre |
| Order quantity | 1 to 10,00,000 metres |
| Extra charge | −Rs 500 to Rs 500 a metre |
| Weaving rate override | Rs 0.05 to Rs 2.00 a pick |

Quantity is charged once, and the step says which way: by the order size (overhead by order size) unless a quantity
band of the mill rate card is chosen, which takes its place. A printed fabric's pattern starts as "Print". The yarns
are listed by count. The limits in the table are the defaults: an admin or a rates editor changes them on **Create cost
checks** (Rates and settings › Calculation settings › Open Create cost checks, `#cost-checks`), which also lists the weave names of
the rate master that look like one weave written two ways, each pair with what the two cost on every route, to keep
separate or merge (choosing the name that stays: Create cost then offers that one only, and costs a fabric with the other
name as it). Every decision is kept with who and when as one of the app's own settings (`app_setting`, `db/010_app_settings.sql`)
and can be undone. A knit in the weave list ("Rib Seamless Tubular") is not offered. The rate master is never
changed by any of this. Dates are typed dd/mm/yyyy whatever the browser's language (`RP.kit.dateBox`). Under the cost, "Paid for similar
cloth" (read only, `GET /api/groups/similar`) lists the Fab groups of the construction costed (the same content,
route, weave, counts, EPI and PPI, a width within an inch; any finish) with their purchases of the last 12 months:
median, lowest to highest and the Fab group price range, each linked to its group.

Each page is its own file in `web/pages/` (with its stylesheet where it has one), loaded by the shell
(`web/rightcost.html`). A page registers itself with one call, `RP.page("<address>", { title, section },
render)`, and one line in `rightcost.html` loads it; `web/pages/common.js` says how, and holds what the pages
share.

| Screen | What it does |
|---|---|
| Dashboard | Yarn price what-if; price paid against should-cost by fabric type; share of each cost group by route; cotton price by year; questions to ask before a negotiation; supplier cost ratios. All from the buyer's own data |
| Cost a fabric | Numbered steps on the left (fabric content, route, yarn, dyeing, construction, finish), each deciding what the next asks; live cost on the right; chart switchable between bars, waterfall, pie, treemap and line, by cost group or every sub-cost |
| Right cost | `/rightcost`: the fabric list (purchases are costed by the brain since part F1; Right cost covers them again in part F2) in one PLM-style list with search, filters, saved searches, card and list views and detail pages; "+" opens Cost a fabric in a popup. The list puts money first (fabric code, supplier, paid or quoted, should-cost, gap %, gap Rs, the verdict against the range; then the rest), keeps the code and the supplier in place when scrolled sideways, wraps headers onto two lines, and hides a column empty for every row in view until it is ticked under Columns (a user's own column choices are kept; Columns > Reset to default). On a phone (under 700 px wide, or under 500 px high) cards come first (paid, should-cost, gap, metres, the verdict with its range against should-cost in rupees, the Fab group; a tap opens the fabric), the toolbar is one row and stays pinned (search and Sort and filter; Columns and New cost are in the ⋮ menu), the whole page scrolls, and the list freezes only the code with its header row pinned. The verdict's "range against should-cost" and the "Fab group price range" (what was paid for the group) are named apart and both shown on a fabric's page. The Suppliers tab sorts by its own columns, shows the rupees paid above the range, and a card per supplier on a phone. **A purchase order whose PLM pattern says print is costed with printing (GP, 30 Nov 2026):** where the PLM pattern names print ("Print", "Engineered Print", "Yarn Dyed Checks With Print", "Yarn Dyed Stripes With Print"; the pattern details and the description are not read), the row, the price popup and the Fab group page cost a Piece Dyed one on the Printed route with the rate master's printing rate per kg (Piece_Dyeing, Printed / Any; the PLM gives no print method), and a Yarn Dyed one as Yarn Dyed with its yarn dyeing kept and the mill rate card's Rotary print added per metre (Print_Methods; the PLM names no method), and say so: "Costed as Printed: the order's pattern is Print (PLM route Piece Dyed)", "Costed as Yarn Dyed with printing: the order's pattern is Yarn Dyed Checks With Print (...)" (`pilot.print_costing`); the list marks such a row's Route ("Printed*", "Yarn Dyed + print", the reason on hover or a tap), a phone's row and card say it in a line, a Fab group page says under its heading how many of its codes are costed so, and a Yarn Dyed print's Costing tab shows "Printing (Rotary)" as its own line. A row's Pattern is the PLM's; where it is not on the tool's list of patterns it is costed as Solid, the page says both and the row is "Tool unsure: the fabric's pattern fields disagree (Solid vs ...)"; a dye method the tool does not map (Solid, Fibre Dyed) is left as it was, and Create cost and the fabric list keep the route the person chose. Each row and card says whether the tool is sure of its verdict ("Firm", or "Tool unsure: placeholder rates" and the like: placeholder rates, a fabric type it fits poorly, a placeholder that could change the advice, a quote far below should-cost, a Fab group whose every purchase in the last 12 months was 1.5 times the should-cost or more, a price more than 30% above should-cost with fewer than 3 purchases of its Fab group behind it, a cloth whose pattern or description says print costed with no printing (a fabric-list row whose route was chosen without printing); those four thresholds are settings an admin or a rates editor changes on Rates and settings > Calculation settings, kept with who and when); the default sort is Push on firm verdicts first, and the rupee sort keeps the unsure rows after the firm ones (a "firm and unsure together" sort and a "Firm verdicts only" search are offered). Supplier pages, the Suppliers tab ("Push, firm" and its rupees, the unsure Push rows in a column apart) and the Dashboard's "Which suppliers are above should-cost?" count money above the range only on firm verdicts and show the unsure Push rows apart, with the same figures; the Dashboard's quote alerts likewise. A Fab group page and the price popup name the cheapest regular mill as a benchmark, and warn when it is 15% or more below the tool's should-cost. Status and Remarks are kept on the server (everyone sees the same, with who and when, "unknown user" where the sign-in names no one; each change once on the Log tab; a browser's own earlier values are moved in once, never over the server's) |
| Negotiation pack | One printable page for a whole mill sheet (or the rows ticked on the list): totals, the rows to lead with, every row with its stance and money at stake, the mill's sums that are off and what its own sums give, the questions to ask, and the rows not costed |
| Compare | Two costings side by side on today's rates: every group and sub-cost, the difference, and the choices that differ |
| Right cost: the Calculator (part F2, 3 Dec 2026) | Upload quotes on Right cost: a mill's price sheet as it comes, the RightPrice template (with metres and receiving plant), or any layout through a column mapping remembered per mill; Check the file shows each row (kept, not costed, left out, and why) before anything is kept. Each upload is kept with its file and terms until an admin clears it (`#uploads`). Quotes are put on one footing, delivered (freight included) and before GST, as ticked on the upload; freight comes from Rates and settings > Freight charges (Rs/kg x GSM x width / 1000), else "Freight not set: the difference includes freight". Should-costs come from the brain (`rules/brain.py` `quote_costings`: a code bought before has its purchase's should-cost); a not-reliable code shows none anywhere. Every row gets an Items group (its Fab group, or one of the same construction, or an Items group of its own, N0001 ..., for a construction no purchase has). A mill's own price sheet: its sums and the rate card it was priced on are checked (the card kept per mill; a later sheet set against it), its ex-mill prices are given the lane's freight, its C2FO price is a column of its own; the price basis (Ex-mill + freight, or C2FO + freight) and the C2FO % are an admin's settings on Right cost > Quote uploads, and every page says which is in use. A count no one can read is "construction unclear", with no should-cost. Any other layout is read through a named template (per mill, else per uploader), its other columns kept as information; the sheet's status and comments go into the desk's remarks. The Negotiation desk, Mills, What-if, Uploads and Plan purchases are shown to admins first (a setting). Tiles, Negotiate first (Rs gap x metres), Mills, What-if (yarn and conversion), Excel downloads in fixed formats. The Negotiation desk: one row per Items group and mill (step Sourcing leads > Negotiate > Confirm; status Open > Negotiation completed; Agreed by an admin only), remarks, history, a draft mail and WhatsApp in GP's voice; agreed rows go to Purchases > Plan purchases (one per fabric code and mill). Stage two (iFactory v2): What-if in five steps (a yarn move by % or Rs a kilo with "Overhead and margin stay the same in rupees" on by default, the same rule as Home's and Create cost's yarn figures; the mill's flat % claim and the rupees it asks beyond the justified rise; the table with Yarn kg/m, CSV and Excel; a rise asked; an index-linked price clause on a reference index, published or RightPrice's own yarn rates, moving only the part beyond its band unless an admin sets the whole move), a fabric's mill break-up line by line, Mills' conversion price by construction, a quote's own terms (Rs/kg, GST, freight), Check the file marking each row new, update, repeat or error before Import, and the small-lot upcharge on conversion only. Tables in db/020_calculator.sql, db/021_mill_sheets.sql, db/022_yarn_claim.sql, db/023_quote_terms.sql and db/024_calc_clear_backup.sql (a backup of every upload cleared) and db/025_card_pick90.sql (a rate card's rate a pick above 90 picks) |
| Yarn prices | Yarn master and market reference, both editable; master against market; dated yarn rates (each yarn by month, gaps left as gaps, entered, brought in or loaded from the market history; database only) |
| Bring in prices | Yarn prices from Excel, CSV, PDF, a picture, a web page or a price service, into a review table and then the market reference, or as dated yarn rates, or as a price site's data (stage 6) |
| Yarn forecast (stage 6, a database only) | Until a training has run: "No forecast yet — no model has been trained" (with Train now for an admin) and no figure ahead. Then each yarn's price a year ahead with its 95% interval (a yarn no model beat "price stays as today" for is labelled "No better than today's price: shown flat"), the model used (only where it beats "price stays as today" by GP's rule), its backtest, and the series it rests on; tabs: Data sources (the public sources read into a review table and kept), Our mills' prices, Backtest report (and as Excel), Settings (each source's switch, each fibre's scope, the price sites). A forecast never changes a rate or a verdict; a fibre's scope that holds a price in rupees a kilo (our mills' prices, a price site's) gives today's yarn rate for its yarns (GP, 29 Nov 2026), the rate master itself unchanged |
| Budget (stage 6) | Fabrics (Right cost codes, a Fab group, fabric-list rows) on a previous month's, today's and a month ahead's yarn prices, and with the latest mill cost sheets' inputs; the change and how much of it is yarn; what each figure rests on. With no training it says "No forecast yet — no model has been trained" and gives no predicted figure; a fabric whose yarns no model beat "price stays as today" for is marked flat; a previous month costed on today's rates only because no dated yarn rate exists says so |
| Cotton prices | Shankar-6 history and chart |
| Rate tables | Weaving, sizing, dyeing, finishing, print method, dobby, weft, rate card quantity, defaults, weave list, content groups |
| Mill rate card | The rate card tables: print method, dobby, weft, quantity terms, finish upcharges |
| Settings | Shrinkage, reed space factor, mill tiers, order size slabs |
| Purchases: the brain (part F1, 1 Dec 2026) | Every purchase (bulk series 331/M33) costed once in the background on its order month's yarn rates and kept (`rules/brain.py`, db/011): verdicts, supplier pages, the Dashboard and the fit by fabric type rest on every purchase. Tabs Order (Purchase lines, Purchase files), Fabric (Fab library, Fab groups F0001..., Samples vs bulk) and Supplier (the supplier list and pages, with returns to the supplier). Only the series 331/M33 bulk, 321/M70 sample and 930 return to supplier are kept; others are skipped at upload and deleted by an admin (`/api/purchases/purge`: a dry run, an Excel backup, then for good). Prices paid include freight and exclude GST: Rates and settings > Freight charges by lane (supplier code and factory location, or mill group, to the receiving plant), Rs a kg times each fabric's kg a metre |
| Purchase history and Fab groups (stage 2) | Purchase-order files uploaded and read in the background (Purchases > Purchase files, or user icon > Purchase history); every fabric code in a Fab group (the same construction in any colour, across mills: Fab-0001 onward); a Fab group column in Right cost; price over time per fabric code (a popup from the row or its detail page); a page per Fab group (`#group/Fab-0001`) with its median, Fab group price range, should-cost, price over time by mill and the purchases priced above the range, and beside the Fab group price range the cheapest regular mill (purchases on 3 or more orders) as a benchmark: each mill's median against it and what the other mills' metres would have cost less at its median (an upper bound: capacity, colour, timing and order size ignored), also on the price popup; the list of groups and an admin merge (user icon > Purchase history). The newest file's figures win, newer read first from what a file covers (its latest document date, or a report date it carries); where that cannot tell (a correction of the same orders, a file saved again), the file saved later wins (GP, 28 Nov 2026), and the upload's page says which won, with both saved times; a row dated after its file was saved is left out (check it in SAP) and a saved date after the upload is not used; a line simply not in a newer file is kept (GP, 28 Nov 2026); the first upload loads the purchase file that came with the code first; only where nothing can tell (the same saved moment, or a file without a saved date that can be used, which never wins by one) and a file disagrees, the history stands and the disagreement is listed for an admin to settle; ZLOI order lines are kept but left out of every figure, Right cost's purchase-order rows and their order months (stage 5) included, and listed apart as outliers (GP, 27 Nov 2026). The popup and the group pages cost a code as Right cost does, on its order month's yarn rates; once the history holds a file, Right cost's purchase-order rows read it alone, as the popup does (before, the pilot's purchases as the file that came with the code has them). Uploading and merging are admin actions. **Every row of a purchase file is stored (GP, 28 Nov 2026):** each line carries its SAP type and its order type (Bulk, Letter of intent, Sampling, Stock transfer, Return, Other: the table of order types, seeded from the data, corrected on Purchase lines by a rates editor or an admin, the lines counted again at once), its mode of sourcing (Domestic in rupees, Import in any other currency), its unit (a yard or a centimetre converted to metres exactly; per kg and other units kept apart) and its price in three columns (in the PO's currency per its unit; the order month's exchange rate, Market prices > Exchange rates: the RBI reference rate, or the rate paid in its place; in rupees, blank with why where no rate is entered). Only domestic bulk orders per metre count in prices, ranges and verdicts; ZLOI stays apart; imports are shown converted, apart, on the price popup, the group page and the mill's page; lines per kg have their own per-kg figures (no should-cost per kg yet). **Purchase lines** (user icon > Purchase history) lists every stored line, filtered and paged on the server, with an Excel download of what is filtered. **What we usually pay over time (GP, 28 Nov 2026):** a Fab group's and a fabric type's usual range, median and "priced above its group / its range" rest by default on the purchases of the last 12 months, ending today; the Fab group page and the price popup have a time slider over the months the history holds to choose another period (a view only: Right cost, the brief, alerts, supplier pages and the Dashboard stay on the last 12 months); older purchases stay on the price-over-time chart (faded outside the period) |
| Exchange rates (Prices; GP, 28 Nov 2026; database only) | Rupees per unit of each currency, by month, so import purchase lines are shown in rupees: the RBI (FBIL) reference rate, the month's average, by default; the rate actually paid, entered for a month, takes its place (the RBI rate kept, marked replaced); a rate with no source is a Placeholder; nothing seeded (`rules/fx.py`, `web/pages/fx.js`) |
| Fab library (GP, 28 Nov 2026; database only) | The PLM fabric code list (user icon > Purchase history > Fab library): every code with its construction, its Fab group (the one it is in, or for a code never bought the group its construction is) and its purchases; a code's page with its 26 values, which list gave them and what later lists corrected; the admin upload (Admin and Rates editor), read in the background. Once it holds a list it is where the purchase history takes each code's PLM specification from |

## The calculation

GP's method (CLAUDE.md section 12, 8 Dec 2026). EPI and PPI are finished-fabric counts:

```
warp kg/m = EPI x finished width x K / warp Ne x (1 + warp crimp) x (1 + warp wastage) / (1 - shrinkage)
weft kg/m = PPI x reed space x K / weft Ne x (1 + weft wastage)
base      = yarn + yarn dyeing + sizing + weaving (PPI x Rs/pick) + finishing and piece dyeing ((warp + weft kg) x Rs/kg)
price     = base + process wastage (% of base) + overhead (% of base) + margin (% of base + wastage + overhead) + extra
price     = (price + rate card upcharges in Rs/m) + small-lot upcharge on conversion - volume discount
```

Shrinkage divides the warp kg only (each end runs the greige length); there is no shrinkage line. Two settings (Calculation
settings): "PPI is" Finished (default) or Greige (the weft kg and weaving are divided by (1 - shrinkage) too), and "Overhead
on" Base (default) or Base + wastage. The order size slab's overhead points are on the conversion lines only.

The second price line is the mill rate card ([docs/Mill_Rate_Card.md](docs/Mill_Rate_Card.md)): print
method, dobby shafts, top beam, chambray dyed weft and finish upcharges in Rs per metre, then the
quantity terms. Every one is optional and zero by default, so the V1 arithmetic is untouched. They
are charged on the price and are not marked up. A rate card quantity band takes the place of the
order size slab, so quantity is never charged twice.

K = 0.00059, shrinkage = 4%. `python check_engine.py` checks the engine on GP's Qlty-1 (Rs 177.43) and seven made-up example
fabrics and that each rate card item adds what the card says; run
it after any change to `engine.py` or `masters.py`. It must print `ALL OK`.

## Files

| File | Purpose |
|---|---|
| `engine.py` | The calculation. Numbers in, numbers out. |
| `masters.py` | Reads and saves the rate master, turns drop-down choices into rates, upload template, bulk costing |
| `server.py` | The web requests: serves `web/` (the shell and its pages) and turns each request into one call to `rules/` |
| `rules/` | The business rules, one module per area (`costing`, `fabric_list`, `pack`, `rightcost`, `tracker`, `supplier`, `alerts`, `drafts`, `dashboard`, `rates`, `costsheets`, `mills`, `common`) |
| `store.py` | The data layer: the PostgreSQL database `DATABASE_URL` names; copies the data files in at a fresh install's first start; `python store.py status`, `export <folder>` |
| `db/` | The tables in use: `001_files_moved_in.sql` (stage 1), `002_purchases_and_fab_groups.sql` (stage 2: mills and their spellings, fabrics, Fab groups, uploads, purchase lines), `006_fab_library.sql` (the Fab library: the PLM fabric code list and its uploads); and `schema.sql` (the full design for stages 2 to 6) |
| `rules/fab_library.py`, `data_fab_library.py` | The Fab library (GP, 28 Nov 2026): the PLM fabric code list uploaded by an admin (a .csv, a .zip holding one, or an .xlsx; up to 200 MB for the list itself), read in the background, kept with every upload (`db/006_fab_library.sql`); every code found with its construction, Fab group and purchases; once it holds a list, the purchase history takes every code's PLM specification from it (before, from `data/plm_specs_for_po.csv`), and a list that gives a code a specification or corrects one groups and costs it again at once; `web/library.js` draws its page |
| `data_purchases.py` | The SQL of the purchase history; `rules/purchases.py` (purchase files read in the background, the price popup) and `rules/fab_groups.py` (Fab groups, their page, the merge) decide what is done with it; `web/purchases.js` and `purchases.css` draw its pages |
| `web/` | The front end: the shell (`rightcost.html`, `rightcost.js`, `rightcost.css`: the left panel, Right cost, the New cost popup) and its pages, one file each in `web/pages/` |
| `web/rightcost.js`, `web/shell-base.js` | The shell, split on 1 Dec 2026 (moved as it was): `rightcost.js` the side panel and phone bottom bar, routing, the page frame, quote alerts, the New cost popup and the start; `shell-base.js` CONFIG, icons, state, DOM helpers, toasts, tooltips, bottom sheets, menus, dialogs and colours |
| `web/pages/rightcost-*.js` | Right cost's screens, split from `rightcost.js` on 1 Dec 2026: `-filters` (search, filters, sort, saved searches, the Filters drawer), `-table` (columns and the table), `-list` (toolbar, compact rows and cards, the selection bar, status and remarks), `-suppliers` (the Suppliers tab and a supplier's page), `-item` (a fabric's page, the negotiation tracker, drafts). Plain scripts sharing one global scope, loaded after `shell-base.js` and before `rightcost.js` |
| `mill_sheet.py` | Reads a mill's price sheet (base price plus upcharges), turns each row into the tool's choices, and checks the mill's arithmetic |
| `yarn_seed.py` | Placeholder yarn rates for poly cotton and linen, added once to the rate master |
| `draft.py` | E-mail and WhatsApp drafts to a mill, written by Claude (app setting `ANTHROPIC_API_KEY`), with a fixed template when there is no key |
| `mcp_server.py` | RightPrice as an MCP server for an AI assistant: at `/mcp` on the web app behind the token `RIGHTPRICE_MCP_TOKEN`, or `python mcp_server.py` on a laptop. The token is an admin key (GP, 27 Nov 2026): a tool for every change an Admin can make, each recorded as "AI assistant". See [docs/AZURE_DEPLOY.md](docs/AZURE_DEPLOY.md) |
| `check_browser.py` | Opens every page of the shell in a browser (Chromium, through Playwright) on a temporary data folder and database, in light and dark and at phone width, and walks the main paths: cost a fabric (Qlty-1 = Rs 181.47 on the made-up rate master), upload a mill sheet, open a Right cost row, the popup's tabs, print, the dated yarn rates; stage 2's Fab group page (from Right cost's Fab group column), price popup, list of Fab groups and Purchase files, with the purchase file that came with the code loaded; Right cost's money-first columns at 1280 px and its compact rows, cards, list and Suppliers tab on an iPhone SE, an iPhone 13 and a Pixel 7; package E's bottom bar, sheets, colours, toasts with Undo, grey outlines, empty state, and the computer's side panel measured as it was; with users and roles on, walks every address as each role. Must print `ALL OK` |
| `rules/access.py`, `data_users.py` | Users and roles: who is signed in (Azure's sign-in headers), the four roles and their default permissions, which permission each address needs, the admin page's changes and their record (the SQL is in `data_users.py`) |
| `web/access.js`, `web/access.css` | The Users and roles page, and what the shell hides from a role that may not use it |
| `check_server.py` | Checks the server gives the engine's numbers and refuses bad input, on PostgreSQL (`RIGHTPRICE_TEST_DATABASE_URL`, never `DATABASE_URL`), and proves that data files copied into an empty database change no answer. Must print `ALL OK` |
| `grouping.py` | Folds blend spellings into 17 content groups and weave names into 7 weave groups |
| `price_import.py` | Yarn price intake from Excel, PDF, image, link or API |
| `paths.py` | Finds the source workbooks (`inputs/`, or the env variable `SHOULD_COST_INPUTS`) |
| `check_engine.py` | Regression check on seven made-up example fabrics |
| `rate_card.py` | The mill rate card tables. `python rate_card.py` adds them to the rate master, the one before kept; safe to run twice |
| `pilot.py` | How a purchase-order fabric's PLM specification becomes costing choices (the app imports it; its command-line run retired in part F1) |
| `tools/` | Scripts run by hand, never by the app (TOOLS in docs/BLOCKS.md); each says what it does with `--help`: `build_masters.py` creates a starting rate master (**`--force` overwrites `data/Rate_Master.xlsx` and loses the calibration; do not use it on a calibrated master**); `refresh_groups.py` adds content groups and PLM weave types to the rate master; `blocks_check.py` checks the block map (the pilot's calibration scripts were deleted with the files they read, part F1; they are in git history) |
| `forecast.py`, `forecast_job.py`, `rules/forecast.py` | Stage 6: the models and their backtest (numbers in, numbers out), a training in its own process, each yarn's reference series and months ahead, the budget view, the backtest report |
| `yarn_sources.py`, `rules/yarn_data.py`, `data_yarn.py` | Stage 6: the public sources' readers (copies saved in `inputs/public_sources/`), reading into review and keeping, the settings, our mills' prices; the tables (`db/008_yarn_forecast.sql`) |
| `rules/dated.py`, `data_dated.py` | Dated yarn rates (stage 5): the rate of a month, the purchase orders' months, the market history in hand; the table `yarn_rate_dated` (`db/005_dated_rates.sql`) |
| `data/Rate_Master.xlsx` | **The source of truth for every rate.** Edited through the app or in Excel. |
| `inputs/` | The market yarn history and the public sources' saved copies (read by the app; see [docs/INPUT_FILES.md](docs/INPUT_FILES.md)) |
| `checks/fixtures/` | Small files the checks read: two public certificates, and `made_up.py` (a made-up PLM list and purchase file) |
| `rules/brain.py` | Every purchase costed (part F1): the background job, its runs, what the pages read; tables `db/011_po_costing.sql` (`data_po_costing.py`) |
| `rules/freight.py` | Freight rates by lane (part F1): `db/013_freight_rates.sql` (`data_freight.py`) |
| `docs/` | The block map, each block's note (`docs/blocks/`), the history, the input file list, the mill rate card, the questions for GP |

## Rerunning the analysis

```
python tools/refresh_groups.py   # needs the master data workbook (not in the repository)
# the pilot and its calibration (pilot.py's run, tools/calibrate.py, calibrate_splits.py, apply_proposals.py, plm_extract.py)
# were retired with their files in part F1 (1-2 Dec 2026): git history has them
```

See [docs/INPUT_FILES.md](docs/INPUT_FILES.md) for what each source file is and which script reads it.

## Rates and their basis

Every rate carries a Basis: `V1 workbook`, `Pilot calibration <date>`, `Pilot-checked`,
`Market circular`, `Mill rate card <date>`, `Placeholder` (a starting guess with no data behind it) or `Not set`.
The app warns whenever a costing uses a placeholder.

## Dated yarn rates (stage 5)

GP's decision (27 Nov 2026): a purchase order is costed on the yarn rates of its order month; quotes and Cost a fabric
on today's rates (the yarn master); every costing says which rates it used. A dated rate is a yarn's rate for one month,
kept in the database only (`yarn_rate_dated`); the rate master's Yarn_Rates are never changed by it. It comes in three
ways, each kept with its source: typed on Yarn prices, brought in through Bring in prices ("Add as dated yarn rates"),
or loaded from the market history in hand (`inputs/Yarn_Inteliigence_Master.xlsx`), only where the yarn surely is one
of the yarn master (today: Linen 40 and 60 lea, June 2026; the rest is listed with why it is left out).

The rule for the rate of a month (also on the Yarn prices page, `rules/dated.py` RULE): one rate per yarn per month,
not carried into the next month; a month without one uses today's rate and says so for that yarn; a rate says what it
rests on, and one typed with no source is a Placeholder (rule 4); a range counts as its midpoint, typed or brought in;
several prices in a month as their average, never mixing prices with and without GST (each price says which), and a
rate with GST never replaces one without; the month comes from the document's own date where the server can read it
(a month in words before a day; not a phone's file name; asked when the dates disagree), otherwise the person chooses
it, never today's; a person's rate
takes the place of an earlier one for that yarn and month (kept, marked replaced); the market history never replaces a
person's rate, never brings back a rate a person removed, and a load that changes nothing writes nothing; a fabric code
ordered in several months is costed on the month holding most of its metres (the earlier on a tie, said). Only yarn
rates are dated; the usual ranges are on today's rates and the brief says so. `masters.cost(sel, m, on=<date>)` costs
on a date; without `on` nothing changes.
