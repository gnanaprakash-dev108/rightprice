# RightPrice: status

As of 1 December 2026 (blocks step 3: the clean-ups). Owner: GP. **The aim of the tool is a better negotiation with the
vendor:** every screen is judged by whether it helps a fabric buyer walk into a meeting with a mill better prepared.

This page is kept short (under 150 lines). How each part got here is in its block's note, `docs/blocks/<BLOCK>.md` (newest
first), and in [docs/HISTORY.md](docs/HISTORY.md) (the old PROGRESS.md, word for word, with each block's sections moved to
its note). The map of blocks is [docs/BLOCKS.md](docs/BLOCKS.md); the questions asked of GP and his answers are in
[docs/QUESTIONS_FOR_GP.md](docs/QUESTIONS_FOR_GP.md).

## What is live

The Azure web app `rightprice`, deployed from `main` by `.github/workflows/main_rightprice.yml` on every merge, behind
Microsoft sign-in, on Azure PostgreSQL (the only store since 1 Dec 2026; [DB-Store](docs/blocks/DB-Store.md)).
- **Screens** (one shell; [FE-Shell](docs/blocks/FE-Shell.md)): Home (Dashboard), Right cost (the fabric list until part F2;
  a fabric's page with its brief and negotiation tracker), Prices (yarn, cotton and exchange rates, Bring in prices, the yarn
  forecast and Budget, rate tables, mill rate card, mill cost sheets, Freight rates, Calculation settings), Purchases, the
  brain (Order: Purchase lines, Purchase files; Fabric: Fab library, Fab groups F0001..., Samples vs bulk; Supplier: the
  supplier list and supplier pages; the price popup), the New cost popup (Create cost, Compare, Negotiation pack; Bulk upload until part F2). Phones: a bottom bar,
  sheets, offline reading, "Add to Home screen". Admins can show the block names on the screens (user icon).
- **Data in the live database:** the rate master (every saved version), GP's year of purchase orders (7 uploads, 114,350
  lines held; ZLOI left out of every figure), the PLM fabric list in the Fab library (418,877 codes), the RBI reference
  exchange rates, quotes, negotiations, alerts, status and remarks, settings.
- **The AI assistant** (MCP at `/mcp`, behind the token `RIGHTPRICE_MCP_TOKEN`; [BE-Assistant](docs/blocks/BE-Assistant.md)).
  `/mcp/health` answers without sign-in and says the code's time, the store and the tools.
- **Last merged:** pull request 52 (blocks step 1, the map), after 51 (front-end split), 50 (PostgreSQL only), 49 (print
  patterns costed with printing), 48 (checks side by side), 42 to 47 (UI packages D and E and their follow-ups).
- **Part F1, the brain** (branch `claude/sleepy-dirac-dknzrp-f1`, not merged): every purchase costed once in the background
  and kept (`rules/brain.py`, db/011); verdicts, supplier pages, the Dashboard and the fit by fabric type on every purchase
  (the 1,696 pilot rows and GP's files retired from the repository); group numbers F0001; Purchases' Supplier tab; only the
  series 331/M33 bulk, 321/M70 sample, 930 return to supplier kept (the others deleted by an admin after a dry run and an
  Excel backup); freight rates by lane; Samples vs bulk. Details: [BE-Purchases](docs/blocks/BE-Purchases.md).
- **Blends and linen** (branch `claude/sleepy-dirac-dknzrp-blends`, not merged): PV, PC, cotton-elastane, polyester,
  viscose, wool, linen and their blends costed from their composition through the one engine (`blends.py`; fibre factors on
  Rate tables > Fibre factors; blend yarn prices on Prices > Blend yarns, typed or by Excel template, db/040). Until GP's
  prices every such costing is "Tool unsure: rates not confirmed yet". After the cold review (3 Dec 2026) such a blend sets
  no bar and is in no sum: it stays out of the fit by fabric type (on the seed copy no cotton verdict, band or range moved,
  7,224 codes) and counts as not reliable on Fab groups, Suppliers and Home. Details: [BE-Engine](docs/blocks/BE-Engine.md).
- **Part F0, the foundation** (branch `claude/sleepy-dirac-dknzrp-f0`, not merged): database rules (db/030, added NOT
  VALID and checked in the background; every one held on the seed), the change record, the error log (Settings and account
  > Error log; the assistant's `recent_errors`), feature switches, deep health, security headers and limits, JSON request
  logs, the golden costing set, the lint job, and the decisions in [docs/adr/](docs/adr/README.md). Details:
  [BE-Platform](docs/blocks/BE-Platform.md), [DB-Platform](docs/blocks/DB-Platform.md).
- **Part F2 stage two (iFactory v2, GP 3 Dec 2026)**, on the same branch: What-if as iFactory's steps 1-5 (the switch "Overhead and margin stay the same in rupees" on by default, one yarn-move rule everywhere, the claim and its red line, the index-linked clause with reference indexes: only the part beyond the band by default), a fabric's mill break-up, Mills' conversion by construction, a quote's own terms (Rs/kg, GST, freight), the import check before saving, the small-lot upcharge on conversion only. See [BE-Calculator](docs/blocks/BE-Calculator.md#part-f2-stage-two-ifactory-v2-gps-order-of-3-dec-2026-and-the-gap-study).
- **Part F2, PR 61's reviews (3 Dec 2026)**: the security review (every F2 download writes text as text, never a formula;
  a quote sheet that opens up past 60 MB or packs a part over 100x is refused before it is read, read once, and Check the
  file is rate-limited as an upload; Clear has a dry run, keeps a backup of every row (calc_clear_backup) and writes the
  change record in the same transaction, as do uploads kept, desk changes, Agreed and Plan purchases; index readings and
  break-ups take only real numbers, and a reading typed wrong can be removed; download names are RFC 5987; GETs write
  nothing; a desk change carries the row's stamp; Agreed reads its figures under the desk's lock) and the calculation review
  (the red line counts each code's latest quote once, sure and unsure apart; the switch off is the engine's real re-cost;
  What-if and Mills cost exactly what the should-cost was costed on, the brain's choices and order month for a held code;
  the mill card's pick rate by the row's picks; Mills by id and the normalised mill, the unsure never "lowest").
  After main's Blends: a blend on rates not confirmed yet (rightcost.blend_unsure) is in no F2 sum of should-costs
  (tiles, Mills, the red line, the desk); each code's latest quote is by the id as a number.
  PR 61's third review (4 Dec 2026): every typed What-if number is a real number (a price and an index above zero; NaN,
  infinity refused); a yarn with no rate today moves by + Rs a kilo all the same, one with no rate at all is named "not
  moved: no rate"; the red line's headline is the sure rupees, the unsure beside it, never added; a blend on unconfirmed
  rates has its own words on the desk and in the draft; a row above 90 picks is compared with the card's rate above 90
  picks (db/025), or says there is none; the book read is kept under a lock, a minute at most, let go after an upload;
  the Calculator's desk remarks set who and when; a start-up placing that fails is logged and tried again on the next
  upload or brain run; Excel downloads write text as text with no ' (the ' only in CSV), a Clear's backup the raw values.
  **Follow-up (not F2)**: the purchase-year upload reader needs its own zip guard, ratio only (no total cap: a year's
  file can open up past 60 MB).
- **Part F2, the Calculator** (branch `claude/sleepy-dirac-dknzrp-f2`, not merged): Right cost becomes the bulk-upload
  calculator (Bulk upload and the saved fabric list retired into it, their rows moved in once): Upload quotes checked row
  by row then kept with their terms (delivered, freight in, GST out; any mill layout mapped and remembered per mill), costed
  by the brain (no second costing path), freight by lane, an Items group per row (the Fab grouping), tiles, Negotiate first,
  Mills, What-if, fixed Excel files, `#uploads` (Clear: an admin's); the Negotiation desk (Items group x mill: step, status,
  remarks, history, drafts in GP's voice; Agreed by an admin) and Purchases > Plan purchases. db/020. GP's additions (spec
  approved 3 Dec 2026): a mill's own price sheet has its sums and rate card checked (the card kept per mill, later sheets set
  against it), its ex-mill prices given the lane's freight; the price basis is an admin's setting (Ex-mill + freight, or
  C2FO + freight), the C2FO price its own column; "construction unclear" for a count no one can read; named column-mapping
  templates (per mill or uploader) with GP's synonyms, unmapped columns kept as information; the sheet's status and comments
  into the desk's remarks; new constructions in Items groups N0001 ... (the Fab group numbering is the purchase history's);
  shown to admins first (a feature switch). db/021. Its code joins the shared files by one line each (routes, assistant tools,
  checks). Details: [BE-Calculator](docs/blocks/BE-Calculator.md), [BE-NegoDesk](docs/blocks/BE-NegoDesk.md).
- **Part Home money** (branch `claude/sleepy-dirac-dknzrp-home`, not merged; GP's decision of 3 Dec 2026): Home's money
  row (above the range, firm; n of m codes above; paid against should-cost; every 1% on price, its base said) and
  "Negotiate first" with Open the brief and Draft a message. Details: [BE-Dashboard](docs/blocks/BE-Dashboard.md).
- **Part P2** (branch `claude/sleepy-dirac-dknzrp-p2`, not merged; the gap study's rows 7 to 16): every cost line with how
  it is worked out and its share, every mill's quote side by side, each mill's gap against its own band (Supplier list,
  Home), optional cost-group columns, Cost lines and Rate card sheets in Download Excel, spec GSM against worked-out GSM
  (warning past 5%), who last saved the rates and an admin's Go back to a version, allowance hints, one confirm box, a skip
  link. No migration. Details: [BE-RightCost](docs/blocks/BE-RightCost.md), [BE-Rates](docs/blocks/BE-Rates.md).
- **Blocks step 3** (merged, `claude/sleepy-dirac-dknzrp-blocks3`): scripts into `tools/`, unread data files deleted,
  the eight browser-only setup lists deleted, this page. Nothing a buyer sees or any figure changed, apart from the setup
  lists no longer being offered to an admin.
- **Blocks step 2** (pull request 54, `claude/sleepy-dirac-dknzrp-blocks2`, merged with step 3): every check tagged with
  its blocks; a pull request touching only FE- and BE- blocks runs only their checks and a smoke test (about 6 min instead
  of 16). Details: [CHECKS](docs/blocks/CHECKS.md).

## Open decisions for GP

1. **GP's data files still in GitHub.** Part F1 deletes the purchase file, the PLM extract and the pilot's two workbooks
   (the checks run on made-up data, `checks/fixtures/made_up.py`). Still in the repository: `inputs/Yarn_Inteliigence_Master.xlsx`
   and `data/Rate_Master.xlsx` (read by the app). After F1's merge: run the deletion of the series not kept on the live site
   (Purchases, dry run first: `GET /api/purchases/purge`; the Excel backup is kept), fill the freight template (Prices >
   Freight rates), and complete the codes the Fab library lacks (Purchases > Fabric, the Excel).
2. **Git history.** Deleted files stay in the repository's history (every old commit keeps them). Removing them from the
   history too means rewriting it and force-pushing `main`: every clone and open branch must then be redone. Only on GP's
   explicit approval, as a separate step.
3. **Printing:** the Rs 390/kg printing rate looks high for printed plain and twill (GP reviews it); Rotary for the Yarn
   Dyed prints; the 60 knock-on rows ([BE-Purchases](docs/blocks/BE-Purchases.md)).
4. **The calibration draft** (stage 5 questions S5-1 to S5-9): the build recommends not applying it (no measurable gain on
   cloth it was not fitted on; docs/HELD_BACK_SPLITS.md).
5. **App settings on Azure:** `ANTHROPIC_API_KEY` (real e-mail drafts; without it a fixed template is offered) and
   `RIGHTPRICE_ADMINS` (switches on users and roles), as last recorded.
6. **Data to send:** yarn prices for July to November 2026; mill cost sheets back from one or two mills (placeholder
   wastage, overhead and margin are why most purchase-order costings say "Ask break-up"); real yarn rates for poly cotton
   and linen (six placeholders); a current quote for Amsler 24s (yarn-dyed plain is over-costed by about 10%); price sheets
   from mills other than MU Arc.
7. **Blend yarn prices** (after the blends branch): Prices > Blend yarns lists the fibre yarns to price (polyester spun and
   filament, viscose, PV, PC, linen, elastane, modal, lyocell, wool, nylon); until then every blend is "Tool unsure". And: cost
   the dye method "Fibre Dyed" (about 800 PV purchase codes on the seed) as Yarn Dyed?
8. **Public sources:** CAI and the Textile Commissioner stay off until GP has their permission (Settings says why).
9. SAP's unit `"` is taken as inches on one sampling line (asked).
10. **Part F0:** Application Insights (add `requirements-monitoring.txt`'s package to the deploy and set
   `APPLICATIONINSIGHTS_CONNECTION_STRING`, or keep the in-app error log alone); the strict Content-Security-Policy (switch
   `security_headers_strict` once the pages' inline script is moved out); the rate limits (600 a minute on `/mcp`, 30
   uploads a minute); `pg_trgm` for a faster Fab library search (needs Azure's extension allow-list).

## The rules (all nine hold)

1. Work on a branch (`claude/sleepy-dirac-dknzrp-...`) and open a pull request. Never push to `main`: every push there
   redeploys the live Azure site.
2. `data/Rate_Master.xlsx` is the source of truth. Never run `tools/build_masters.py --force`. Save a dated backup before
   any script changes it. Never change a rate unless GP asks (a rate changed by GP's own Apply on Mill cost sheets is GP's
   action).
3. Run `python check_engine.py`, `python tools/blocks_check.py`, `python check_server.py` and `python check_browser.py`
   after changes; each must print ALL OK (`check_server.py` and `check_browser.py` need a test PostgreSQL:
   `RIGHTPRICE_TEST_DATABASE_URL`).
4. A rate with no data behind it gets the Basis "Placeholder".
5. Calibration proposals stay drafts. Do not apply them (`tools/apply_proposals.py` only if GP asks).
6. Merge when the pull request's "checks" job passes; confirm the deploy run is green; if the live site goes down, revert
   the merge.
7. After building screens, run a cold review (a fresh reviewer that has not seen the code uses the running app; the
   `elephant-goldfish` skill). Fix what it finds; a second reviewer confirms. Every round so far found real faults.
8. The live server's rate master lives in its PostgreSQL database, as rate versions (`rate_version`, every saved version
   kept); `masters.load()` reads the newest. New tables reach it only through `masters.load()` (`_add_missing_tables`),
   and every save (`masters.save()`) writes a new version, the old one kept as it was.
9. Report plainly: what was checked, what was not, what did not improve. Ask GP before decisions that are his (use the
   select-an-option question form; GP prefers that). The build session cannot sign in to the live site: ask GP to confirm
   by eye.

## How to work by blocks

- **Ask by name:** "FE-Fabric-Page: ..." or "BE-RightCost: ...". docs/BLOCKS.md says which files, `/api` requests,
  tables and checks each block has; its table "Pages and their blocks" says which block draws a page.
- **Touch only that block's files.** If the change needs another block too (a new figure on a page usually needs the BE
  block that works it out), say so first.
- **Check that block:** its "Check tags" in docs/BLOCKS.md; `RIGHTPRICE_CHECK_BLOCKS=FE-Fabric-Page python
  check_browser.py` (or check_server.py) runs only that block's checks and the smoke test, and `python tools/blocks_check.py
  --changed` / `--plan` say which blocks a branch touches and what GitHub will run (FE-/BE- only: those blocks' checks;
  anything else: everything). The full checks still run before the merge (rule 3) and on every push to main and nightly.
  Every new check goes in a tagged part (`CHECK_TAGS`); an untagged check fails the run.
- **Write it down in the block's note**, `docs/blocks/<BLOCK>.md`, newest first: the date, branch or pull request, GP's
  words or decision, what changed and why, what was checked. Something that is no one block's goes in docs/HISTORY.md.
  Keep this page short: change "What is live" and "Open decisions" only.
- **A file added, moved or deleted** goes into its block in docs/BLOCKS.md in the same change; `tools/blocks_check.py`
  fails otherwise (every file in exactly one block; every block with its note).

## Where things are

| What | Where |
|---|---|
| Run it, the checks, the files | [README.md](README.md) |
| The blocks: files, requests, tables, checks | [docs/BLOCKS.md](docs/BLOCKS.md) |
| Each block's history | `docs/blocks/<BLOCK>.md`, e.g. [FE-Shell](docs/blocks/FE-Shell.md), [BE-RightCost](docs/blocks/BE-RightCost.md), [BE-Rates](docs/blocks/BE-Rates.md), [DB-Store](docs/blocks/DB-Store.md) |
| Everything else that happened (handovers, the six stages' plan, GP's asks and decisions, the early pilot) | [docs/HISTORY.md](docs/HISTORY.md) |
| Questions asked of GP, and his answers | [docs/QUESTIONS_FOR_GP.md](docs/QUESTIONS_FOR_GP.md) |
| Azure: deploy, app settings, sign-in, `/mcp` | [docs/AZURE_DEPLOY.md](docs/AZURE_DEPLOY.md) |
| The data files kept, what reads each, what was deleted | [docs/INPUT_FILES.md](docs/INPUT_FILES.md) |
| The mill rate card; the calibration's held-back test | [docs/Mill_Rate_Card.md](docs/Mill_Rate_Card.md), [docs/HELD_BACK_SPLITS.md](docs/HELD_BACK_SPLITS.md) |
| Scripts run by hand (never by the app) | `tools/` (`python tools/<script>.py --help`) |
| The cold UI review | `.claude/skills/elephant-goldfish/SKILL.md` |

**For a build session:** the test PostgreSQL in the build container stops when the container restarts; start it with
`rm -f /var/lib/postgresql/rp16/data/postmaster.pid; su postgres -c "/usr/lib/postgresql/16/bin/pg_ctl -D
/var/lib/postgresql/rp16/data -o '-p 54329 -k /tmp' -l /var/lib/postgresql/rp16/log.txt start"` and use
`RIGHTPRICE_TEST_DATABASE_URL=postgresql://postgres@127.0.0.1:54329/postgres`. Live access: the MCP token is a network
secret of the cloud environment "rightprice" (`/mcp/health`; reading tools only unless GP asks). Timing-sensitive browser
checks to watch on a loaded machine: [FE-Shell's note](docs/blocks/FE-Shell.md) ("Front-end split").
