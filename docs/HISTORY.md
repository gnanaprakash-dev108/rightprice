# RightPrice: history

The record of how the tool got here, as PROGRESS.md held it until 1 Dec 2026 (when PROGRESS.md became a short status page,
GP's clean-up, blocks step 3). Nothing was dropped: every section that belongs to one block is now in that block's note,
`docs/blocks/<BLOCK>.md` (newest first), and a line below says where; what belongs to no one block (the handovers' "where
things stand" logs, the six-stage plan, GP's asks and decisions, the early pilot and roadmap) stays here, in its old order
(the newest handover first, its sections roughly newest first; the 25 Nov handover and the first days after it).

The block map: [BLOCKS.md](BLOCKS.md). The current state: [PROGRESS.md](../PROGRESS.md).

---

# RightPrice: progress and handover

As of 1 December 2026 (named blocks, step 1: the map in docs/BLOCKS.md, below; PostgreSQL the only store, below; GitHub's checks side by side, below; the front-end split: web/rightcost.js in seven files, nothing on screen changed, below), 30 November 2026 (UI package D: plain words, one style, Create cost's checks, below; UI package E: the phone app follows Mailhub's, below; UI package C: phones and offline). As of 27 November 2026 (evening). **Start with "Handover, 26 November 2026" below; its first section is the rebuild agreed on 27 November, and stage 1 is built.** The earlier handover
(25 November) and the sections after it are the record of how the tool got here, oldest first.

## Handover, 26 November 2026

### Named blocks, step 1: the map (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-blocks1; GP approved)

Moved to [docs/blocks/DOCS.md](blocks/DOCS.md#named-blocks-step-1-the-map-1-dec-2026-branch-claudesleepy-dirac-dknzrp-blocks1-gp-approved) (DOCS's note), word for word.

### Front-end split (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-split; GP approved)

Moved to [docs/blocks/FE-Shell.md](blocks/FE-Shell.md#front-end-split-1-dec-2026-branch-claudesleepy-dirac-dknzrp-split-gp-approved) (FE-Shell's note), word for word.

### PostgreSQL the only store (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-pgonly; GP approved)

Moved to [docs/blocks/DB-Store.md](blocks/DB-Store.md#postgresql-the-only-store-1-dec-2026-branch-claudesleepy-dirac-dknzrp-pgonly-gp-approved) (DB-Store's note), word for word.

### Print patterns costed with printing (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-print; GP's decisions)

Moved to [docs/blocks/BE-Purchases.md](blocks/BE-Purchases.md#print-patterns-costed-with-printing-30-nov-2026-branch-claudesleepy-dirac-dknzrp-print-gps-decisions) (BE-Purchases's note), word for word.

### GitHub's checks side by side (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-ci; GP approved)

Moved to [docs/blocks/CHECKS.md](blocks/CHECKS.md#githubs-checks-side-by-side-1-dec-2026-branch-claudesleepy-dirac-dknzrp-ci-gp-approved) (CHECKS's note), word for word.

### UI package E: the phone app follows Mailhub's (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-uiE)

Moved to [docs/blocks/FE-Shell.md](blocks/FE-Shell.md#ui-package-e-the-phone-app-follows-mailhubs-30-nov-2026-branch-claudesleepy-dirac-dknzrp-uie) (FE-Shell's note), word for word.

### UI package B: numbers that could mislead a buyer (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-uiB)

Moved to [docs/blocks/BE-RightCost.md](blocks/BE-RightCost.md#ui-package-b-numbers-that-could-mislead-a-buyer-30-nov-2026-branch-claudesleepy-dirac-dknzrp-uib) (BE-RightCost's note), word for word.

### NEXT: the rebuild in six stages (agreed with GP on 27 Nov; stage 1 built, pull request 24)

GP asked what should have been done differently, then asked for it to be done. The agreed plan is a new foundation
under the existing app, stage by stage, each one live before the next; **not** a new app from zero (the engine and
rules carry about 135 reviewed fixes). GP said "go ahead", including for several agents working at once.

| Stage | What | GP's part |
|---|---|---|
| 1 | Database (PostgreSQL) and the back end split into three layers (costing engine, business rules, web requests). Costings stored with their rate version. Files copied in, never altered; figures equal to the paisa before and after; a setting to go back | Create the Azure database, add the app setting `DATABASE_URL` |
| 2 | Purchase history with dates; **Fab groups** (same construction, any colour: column "Fab group name", codes Fab-0001 onward, permanent); a popup with price over time per fabric code; a Fab group page with summary and analysis; an admin upload for purchase files (background job) | Send the 10,000 invoices and the PLM specifications for their codes; look over the first group names |
| 3 | Users, roles and page-wise permissions with an admin page (default: no access until added; enforced on the server) | The 10 names and roles; invite them to Microsoft sign-in |
| 4 | One front end: the earlier screens moved into the shell page by page, the framed screens and Streamlit retired, browser tests in the checks. Stays plain JavaScript with no build step (GP edits it himself; his side panel stays) | Confirm each moved page by eye |
| 5 | Dated rates (an order costed on the rates of its month); the calibration test re-run split by Fab group and by time | Yarn prices July to November, mill cost sheets, as they come |
| 6 | A learned benchmark of "what we usually pay", switched on per fabric type only where it beats the Fab-group-median baseline; never changes a rate or a verdict | Read the first disagreement report |

Decisions and ground rules GP agreed:
- **Where:** GitHub (code, checks, deploy); the Azure web app (Python and the one front end, behind Microsoft sign-in); Azure
  Database for PostgreSQL (all shared data). Hostinger is not used (GP had asked about a PHP login there; advised against).
- **Fab groups span mills** (the mill is a breakdown inside a group); matching is exact after tidying, with an admin merge.
- **Data does not hold up the build.** GP will enter data through the app (price tab, upload screens). Build on the real
  data in hand (the yarn file has dated prices to June 2026; the purchase file has a date on every line, 1 Aug to 23 Nov).
  Made-up sample data stays on the test server or is marked Placeholder; no accuracy claims from samples.
- **Secrets stay in Azure app settings** (`ANTHROPIC_API_KEY`, `RIGHTPRICE_MCP_TOKEN`, and now `DATABASE_URL`), never in the app.
- **Parallel agents:** stage 1 by one builder (reviewers alongside); stages 2 to 5 in parallel tracks on their own branches,
  merged one at a time with all checks re-run; stage 6 last. Estimate given to GP: one to two weeks this way.
- Decisions to bring to GP as select-an-option questions when their stage starts: the threshold for "priced well above
  its group" (stage 2); the roles and what each may do (stage 3); today's rates or order-date rates by default (stage 5).

Stage 1, where it stands (27 Nov, second session): **built, reviewed, pull request 24**. See "Stage 1 as built" below.
- **The Azure database exists: GP said on 27 Nov that the deployment of `rightprice-db` completed.** Azure Database for
  PostgreSQL flexible server, `rightprice-db.postgres.database.azure.com`, port 5432, SSL required, administrator login
  `rpadmin`, resource group `rightprice-rg`, India South Central, PostgreSQL 16, Dev/Test Burstable B1ms, 32 GiB, no high
  availability, backups 7 days, public access with "allow Azure services" on. The app uses the default database,
  `postgres`. GP holds the password; it must never be asked for in chat. A build session cannot reach this database.
- **`DATABASE_URL` is not set on the web app** (GP, 27 Nov: "I have not added DATABASE_URL to the web app and will not
  until you ask"). The steps GP follows are in docs/AZURE_DEPLOY.md, "The database". Its value:
  `postgresql://rpadmin:PASSWORD@rightprice-db.postgres.database.azure.com:5432/postgres?sslmode=require` (the password
  typed exactly as it is, never percent-encoded: the app finds where it ends; the rest is read by libpq).
- **Cost, as GP was told:** the form showed USD 22.08 a month (compute 17.89, storage 4.19) with "Free up to 750 hours"
  and "Free up to 32 GB"; GP's Free services page lists Azure Database for PostgreSQL among the services free for 12
  months. The subscription is Azure for Students (a fixed credit, which the web app plan also draws on). GP finds USD 17
  to 22 a month too much: if Cost analysis shows a charge for `rightprice-db`, or when the free period ends, the agreed
  fallback is a SQLite file (`DATABASE_URL=sqlite:////home/rightprice-data/rightprice.db`). The data layer runs on both
  and the checks prove both, but SQLite on App Service's `/home` (a network share, two processes) has not been tried:
  look at it before it is used.
- A test PostgreSQL runs in the build container: `initdb` and `pg_ctl` are in `/usr/lib/postgresql/16/bin`; the data
  folder must be one the `postgres` user can reach (`/var/lib/postgresql/...`), run with `su postgres -c`. This session
  used port 54329 with trust login: `RIGHTPRICE_TEST_DATABASE_URL=postgresql://postgres@127.0.0.1:54329/postgres`.

### Stage 1 as built (27 Nov, pull request 24)

Moved to [docs/blocks/DB-Store.md](blocks/DB-Store.md#stage-1-as-built-27-nov-pull-request-24) (DB-Store's note), word for word.

### Stage 5 as built (27 Nov, branch claude/sleepy-dirac-dknzrp-stage5, pull request 27)

Moved to [docs/blocks/BE-Rates.md](blocks/BE-Rates.md#stage-5-as-built-27-nov-branch-claudesleepy-dirac-dknzrp-stage5-pull-request-27) (BE-Rates's note), word for word.

### UI package D: plain words, one style, Create cost's checks (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-uiD)

Moved to [docs/blocks/FE-Kit.md](blocks/FE-Kit.md#ui-package-d-plain-words-one-style-create-costs-checks-30-nov-2026-branch-claudesleepy-dirac-dknzrp-uid) (FE-Kit's note), word for word.

### UI package C: phones and offline (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-uiC)

Moved to [docs/blocks/FE-Shell.md](blocks/FE-Shell.md#ui-package-c-phones-and-offline-30-nov-2026-branch-claudesleepy-dirac-dknzrp-uic) (FE-Shell's note), word for word.

### Stage 6 as built (29 Nov, branch claude/sleepy-dirac-dknzrp-stage6)

Moved to [docs/blocks/BE-Forecast.md](blocks/BE-Forecast.md#stage-6-as-built-29-nov-branch-claudesleepy-dirac-dknzrp-stage6) (BE-Forecast's note), word for word.

### UI package A: Right cost made readable (30 Nov, branch claude/sleepy-dirac-dknzrp-uiA)

Moved to [docs/blocks/FE-RightCost-List.md](blocks/FE-RightCost-List.md#ui-package-a-right-cost-made-readable-30-nov-branch-claudesleepy-dirac-dknzrp-uia) (FE-RightCost-List's note), word for word.

### Where things stand

- **29 Nov, 09:00 UTC: update. Start here, then read the 28 Nov 17:50 bullet below.**
  - **Stage 2b is live** (PR 35, merged 735c1eb, deploy green, `/mcp/health` 08:32 UTC, 63 tools). On the live site,
    by the AI assistant: "read again with every line" of the 7 stored uploads (114,350 lines held: INR 88,224, USD 25,887,
    EUR 236; per metre 102,830, per kg 11,075; counted 15,677 as before); GP's PLM list into the Fab library (418,877
    codes, 6 min read, regroup 21 s: 17,512 codes moved, 5,303 new groups, 21,833 costed again); the RBI rates (26, Nov 2025
    to Nov 2026). Right cost ready afterwards. The assistant's request limit is now 25 MB (no more splitting).
  - Also merged: PR 36 (Right cost never left stale). The 13.8 s Right cost wait after a rate edit seen once on GitHub
    was not reproducible here; check_browser now prints the app's slow requests when a timing check fails.
  - **Open small faults in stage 2b** (second review, none wrong in price): 4 Right cost rows (F326LRSH7808 to 7811)
    miss the "older lines" note; a supplier page caps imports at 300 lines in its heading; Purchase files offers
    "Load the shipped file" while a read-again runs; "Rs 0.00" for stock transfers in the popup and group page tables;
    import-only codes read "Price paid None"; `counts.lines_removed` now counts every line in no figure.
  - **Stage 6** (GP, 29 Nov): yarn price prediction a year ahead with ML, fabric cost from it and the mill cost inputs,
    budget and variance; four public sources (CAI and the Textile Commissioner off until GP has their permission);
    Settings per fibre: 1 combined dataset (cotton default), 2 a price site's data (PDF/Excel/manual/API), 3 our mills'
    prices (other fibres default). Builder on `claude/sleepy-dirac-dknzrp-stage6` (worktree /home/user/wt-stage6).
  - GP: SAP's unit `"` taken as inches (one sampling line); asked GP.

- **28 Nov, 17:50 UTC: where everything stood then.**
  - **Live (main 2602e35, `/mcp/health` code 17:40 UTC, postgres, 52 tools):** stage 2 (PR 28, merged df2a9d2,
    deploy green) and stage 4 (PR 29, merged 2602e35, deploy green). Streamlit and the framed screens are retired.
  - **GP's year of purchases is loaded on the live site** (by the AI assistant, 28 Nov 16:4x UTC): the shipped
    4-month file first (upload 1, 6,265 lines), then Fabric_Inward_Me2M_2 and _1, each split by order date into three
    parts (uploads 2 to 7; rows unchanged) because the MCP transport refuses a request over 4 MB (the `mcp` package's
    limit, not RightPrice's 25 MB). Totals as in the tests: 23,778 lines held (15,678 counted, 8,100 ZLOI), 6 changed,
    6 removed, 0 for an admin. Right cost on the live site was up to date afterwards (verdicts ready).
  - **Next, in order:**
    1. **Ask GP to confirm each moved page by eye** on the live site (stage 4), and stage 2's pages (Fab groups,
       Purchase files, the Fab group column, the price popup). He may delete the app setting `RIGHTPRICE_UI`.
    2. **Stage 2 stall fix**: a fresh builder is on branch `claude/sleepy-dirac-dknzrp-stage2-fix` (worktree
       `/home/user/wt-stage2fix`, from main). Fault: Right cost's purchase-order rows can be left "ready False, updating
       False" (seen once on a quiet machine in stage 4's run, on PG; it heals at the next page's ask). Suspects from the
       review of 201d084: `_passes` ends without re-checking the key (rules/purchases.py ~1480-1503); `kick_right_cost`
       racing the first `_work_rows` without `_first_lock`; the verdict worker finishing on an older key. Open a PR
       when pushed; merge on green.
    3. **Stage 2b** (PR 35, now based on main, branch `claude/sleepy-dirac-dknzrp-stage2b`, head 054c69e; worktree
       `/home/user/wt-stage2b-new`): merge main (stages 2 and 4 are in it now; keep stage 2's Purchase files upload fix,
       drop 2b's duplicate), raise the MCP transport's 4 MB request limit (or let the Fab library tool take the zip in
       parts) so the PLM zip (3.7 MB, 4.9 MB as base64) can go through the assistant, three checks, a cold review, merge.
       Then load on the live site: the PLM list (`/home/user/plm-input/PLM_fabric_list_slim.zip`) and the RBI rates
       (scratchpad `fx/rbi_reference_monthly.csv`). Open items found there: pages wait up to 13 s during a regroup of
       ~42k fabrics (stage 2's fix moved regroup to short transactions; check 2b after the merge); Purchase lines' Fab
       group filter 2.4 s at a million lines (an index).
    4. **Stage 6**, the learned benchmark, last.
  - Smaller, from the review of 201d084 (not urgent): a new code's Fab group placement can be recorded under another
    upload, and group numbers come out of order, when two uploads interleave; recost gives up silently after 5 rounds of
    another writer's changes.
  - The scheduled task "resume every 5 hours" was deleted after stages 2 and 4 merged, as GP asked.
  - GP's files exist only in this container (`/home/user/po-input`, `/home/user/plm-input`): a new container will not
    have them; the purchase files are already in the live database.

- **28 Nov, morning (UTC, second session of the day): where things stood then.** (The "early morning"
  bullet below is the state this session started from.)
  - **Live site: unchanged** (main a497405, `/mcp/health` ok, postgres, 45 tools). Nothing was merged this session yet.
  - **GP's decisions today** (all to be recorded in docs/QUESTIONS_FOR_GP.md by the branch that builds them):
    - Fab group widths: chain within half an inch, as built.
    - Purchase files: what two files cover decides first; where it cannot tell, **the file saved later wins**; only what
      still cannot be told (same saved moment, or no usable saved date) is listed for an admin. The simplified rule given
      to the stage 2 builder (orchestrator's wording, data validity): from = latest usable document date (India days) or
      a usable report date's start; to = usable saved date, else the upload time; certain when A.from > B.to; else saved
      later wins when both have usable saved dates; else admin. A row dated after its file was saved (or the upload) is
      left out and listed "check it in SAP".
    - A line simply absent from a newer file is **kept** (never taken as cancelled). Unique line = (PO, item): GP said
      "fabric & PO"; the 4-month file has 49 bulk (PO, fabric) pairs on two items each (e.g. 840 m + 1,400 m), so the
      item number stays in the key and both count.
    - The history always starts from the purchase file that came with the code (the first upload of any file loads it
      first). Every PO is loaded whatever its construction (blanks).
    - Right cost's purchase-order costings **follow the rates in use** (or the order month's dated rate).
    - Usual range / median / "above its group": **the last 12 months, rolling, ending today**, with a time slider on the
      Fab group page and the price popup (a view only).
    - **Fab library** tab: GP's PLM list uploaded by an admin, stored in the database, the source of construction; a
      code missing from a later list keeps its last specification.
    - **Store every PO line**; only domestic bulk per-metre lines count. Each line: order type category (Bulk, Letter of
      intent, Sampling, Stock transfer, Return, Other; editable table), mode of sourcing (Domestic INR / Import other
      currencies), unit (per metre or per kg, both kept; knits' per-kg should-cost logic later from GP), price in the
      PO's currency and unit, the month's exchange rate, price in Rs. Imports kept apart, shown converted. Exchange rates:
      **RBI reference rate by default, editable where the rate paid differs** (a task collected RBI/FBIL monthly averages
      Nov 2025 to Nov 2026 with sources into the scratchpad, `fx/rbi_reference_monthly.csv`; check it before loading).
    - GP: the Claude API key **is set** on the web app (read a few real drafts on the live site after stage 2 merges).
    - GP sent: the full PLM list (418,877 codes, CSV in a zip, 26 KEEP columns; identical to the deployed 19,669) and a
      one-year PO dump (SAP ME2M, Nov 2025 to Nov 2026, two files, no saved date in either). Kept **outside the
      repository** in this container only: `/home/user/plm-input/PLM_fabric_list_slim.zip`,
      `/home/user/po-input/Fabric_Inward_Me2M_1.xlsx`, `_2.xlsx` (a new container will not have them: ask GP to send them
      again). GP asked the build session to load them on the live site once the code is live (through the assistant's
      upload tools: the shipped file first, then file 2, then file 1; the PLM zip once the Fab library is live). A deep
      analysis of the year was sent to GP (summary: Rs 661.5 crore of domestic bulk per-metre buying; about 43% of bulk
      spend in USD/EUR/kg; a typing slip PO 3310092944/10 at Rs 71,158.75 a metre = Rs 12.5 crore; a price-slip guard
      was given to stage 2).
  - **Update, 13:20 UTC.** Stage 2 pushed at 4e1f6f0 (CI race fixed: freshness per caller; the simplified dating
    rule; price-slip guard holding exactly PO 3310092944/10 in GP's files, admin can count it; Purchase files upload
    fixed (file box kept across redraws); ZLOI-only mill page; search by every word; light print of the group chart;
    wording "PO costings follow the rates in use"). Full local check ALL OK (1,164). **GitHub's checks job FAILED on
    4e1f6f0** (log in the scratchpad `ci_4e1f6f0.txt`): Right cost's PO rows "ready False, updating False" for 23 min in
    the assistant section on sqlite and postgres (a liveness fault in the background pass: stale and nothing running), and
    a 503 on Yarn prices for a Buyer (users and roles, postgres). A fresh builder is fixing it in `/home/user/wt-stage2b`
    (reproduce under `taskset -c 0,1` with load, like GitHub's 2-CPU runner). GP's real files through the app on PG:
    shipped 6,265 lines (10 s); file 2: 3,547 new, 6 changed, 6,253 already in, 6 removed (22 s); file 1: 13,972 new
    (16 s); either order the same history: 15,678 lines (15,677 counted after the guard), 8,100 ZLOI, 0 for an admin,
    12,123 codes, 2,225 groups, 86 mills; Right cost settles in 1 to 4 minutes after an upload or rate save (said on the
    page). Stage 4 pushed b3440e6 (print in light colours, no popup for someone not let in, tables start on page 1, a
    browser check uploading through Purchase files); merging stage 2's head next. Stage 2b: Fab library, the 12-month
    window, every PO line, exchange rates (RBI monthly averages of daily FBIL rates, Nov 2025 to Nov 2026, collected with
    sources in the scratchpad `fx/rbi_reference_monthly.csv`; Nov 2026 partial), Purchase lines page: built, checks
    running. Handover PR 34 (this file) is a draft, green.
  - **Stage 2** (PR 28, branch `claude/sleepy-dirac-dknzrp-stage2`, pushed head d438c21; builder's worktree
    `/home/user/wt-stage2b`, local branch `stage2-work`). Confirmed fixed by running (three reviews): N1 to N6, width
    tolerance, saved later wins on plain SAP exports, two processes at once, restarts mid-upload, the rate-save wait
    (58 s to 1.7 s). GitHub's checks job FAILED on d438c21 once (postgres, assistant section: Right cost rows for
    F327PRS811038 and F327PCS810616 after an own export first), suspected race with the background working-out; it passed
    in stage 4's job on the same code. Being fixed: that race; the simplified dating rule; the price-slip guard (over 10x
    or under a tenth of the code's other lines: held apart "price to check in SAP"); **the Purchase files page drops the
    chosen file (cannot upload from the page)**; wording after "rates in use"; Fab groups search by every word; dark print
    of the group chart; "Rs 208.00 to 208.00". Then: full check, a last short re-review, merge on green, confirm deploy.
  - **Stage 4** (PR 29, branch `...-stage4`, head d59422a green; worktree `/home/user/wt-stage4`). Cold review in
    Chromium against live main: everything moved matches figure for figure, side panel geometry identical; fixes asked:
    dark print black frame (pack, Create cost), a person not let in opening the New cost popup by address, Yarn prices
    print page 1, a browser check uploading through Purchase files. Merge after stage 2, then GP confirms pages by eye.
  - **Stage 2b** (new; branch `claude/sleepy-dirac-dknzrp-stage2b` from stage 4 d59422a, head 01dc57d WIP, no PR yet;
    worktree `/home/user/wt-stage2b-new`): Fab library (db/006, rules/fab_library.py, web/library.js), the 12-month window
    and slider, every PO line stored (db/007, order types, sourcing, units, exchange rates page web/pages/fx.js, Purchase
    lines page). Measured on the real files: PLM list 94 to 102 s, pages under 2 s meanwhile; 12,123 codes, 11,295
    grouped, 5,043 costed, 3,625 groups. **Checks not yet ALL OK.** Merge after stage 4.
  - **Stage 6**: not started (after 2b).
  - **Scheduled task** "RightPrice stages 2 and 4: resume every 5 hours" (trig_015Yt2FBUfpCXipE2oZBSs2A) fires into
    this session; delete it once stages 2 and 4 are merged.
  - Review worktrees `/home/user/wt-review3`, `wt-review4`, `wt-main` are read-only copies; remove them when done.

- **28 Nov, early morning (UTC): where everything stood at the start of the second session.**
  - **Live and checked on the live site (through `/mcp/health` and the read-only MCP tools):** stage 1 (database,
    PostgreSQL since 27 Nov 12:13 UTC), stage 3 (users and roles, merged PR 26, off until `RIGHTPRICE_ADMINS`), stage 5
    (dated yarn rates, PR 27), and the **Admin-level AI assistant** (PR 31, merge aabd614: 46 tools; `/mcp/health` showed
    `"tools": 46`, store postgres, ok). PR 32 removes the price-service tool (45 tools) and records GP's 28 Nov decisions;
    merge it on green if this handover lands first.
  - **GP's decisions, 28 Nov:** the assistant may NOT switch off or demote an admin (a person does that on Users and
    roles); no assistant tool for a price service (its key would pass through the chat); both tracker remove tools stay.
  - **Stage 2** (PR 28, branch `claude/sleepy-dirac-dknzrp-stage2`): built; cold review and second review done. The second
    review confirmed the ZLOI Right cost changes are exact (374 of 1,696 rows: 252 price paid, 184 now "No price", 366
    metres, 233 should-cost, 217 verdicts; plus range/"why unsure" wording on ~1,100 rows from the fabric-type range move)
    and found faults its builder was fixing when this was written: **N1** a newer file's deleted/dropped lines come back
    if an older file is loaded after it; **N2** "newer" was taken from the workbook's saved date, not what the file covers;
    **N3** specification corrections leave should-costs stale and the popup and Right cost can disagree; **N4** ZLOI-only
    codes still counted on supplier pages and the group Mills tile; N5/N6 wording and counts; the width rule must be a
    half-inch tolerance (not rounding); progress writes must use the purchases kind's own lock key; then merge main (the
    assistant) and add assistant tools for stage 2's actions (main's check requires a tool for every `do:*` address).
    **Next session: read the branch's last commits; if the fixes are in and pushed, run both checks, confirm N1 to N4 by
    running them (a short targeted review), then merge on a green "checks" job and confirm the deploy.**
  - **Stage 4** (PR 29, `...-stage4`, head b435b11, green): one front end; cold and second reviews done and fixed; stage
    5's screens carried into the pages; `check_browser.py` 105 checks. **Merge it last:** after stage 2 (and PR 32) merge,
    merge main into it, carry stage 2's screens (Fab group page, price popup, purchase files page, the Fab group column)
    and the assistant's changes into the pages, run all three checks, then merge; then ask GP to confirm each moved page
    by eye on the live site. After it is deployed GP may delete the unused app setting `RIGHTPRICE_UI`.
  - **Then stage 6** (the learned benchmark), last, as agreed.
  - **Scheduled tasks:** this session had "RightPrice stages 2-5: check every 5 hours" (resumes stopped builders after a
    usage limit). It is deleted at this handover; the next session should create its own if GP wants it.
  - **Test PostgreSQL in the build container** stops when the container restarts: start it with
    `rm -f /var/lib/postgresql/rp16/data/postmaster.pid; su postgres -c "/usr/lib/postgresql/16/bin/pg_ctl -D
    /var/lib/postgresql/rp16/data -o '-p 54329 -k /tmp' -l /var/lib/postgresql/rp16/log.txt start"` (if the folder is
    gone, `initdb` it as described above).
  - **Live access for a build session:** the MCP token is saved as a network secret of the cloud environment "rightprice"
    (host of the live site, path prefix `/mcp`). `curl https://<site>/mcp/health`; JSON-RPC `tools/call` on POST `/mcp`
    (header `Accept: application/json, text/event-stream`). Use reading tools only unless GP asks.
  - **Waiting on GP:** `ANTHROPIC_API_KEY` on the web app (real drafts; then read the first drafts against the rules);
    when ready, `RIGHTPRICE_ADMINS` (first open `/api/me`: own e-mail and `sign_in: on`); the 10 names; stage 5
    questions S5-1 to S5-9 (the calibration draft: recommend not applying, no measurable gain); July to November yarn
    prices; mill cost sheets; the invoices and PLM specs for stage 2.

- **27 Nov, evening (latest): where every track stands.** GP agreed (27 Nov) to keep building stages 2 to 5 in parallel
  and to resume automatically after usage limits: a scheduled task "RightPrice stages 2-5: check every 5 hours" wakes this
  session and resumes stopped builders; it deletes itself once stages 2 to 5 are merged and deployed.
  - **Stage 3 (users and roles) merged: pull request 26, merge 7c402f4, deployed green 15:45 UTC.** Permissions stay off
    until GP adds `RIGHTPRICE_ADMINS` (first open `/api/me`: own e-mail and `sign_in: on`; steps in docs/AZURE_DEPLOY.md).
    Cold review (no way in or around roles; 10 behaviour faults), second reviewer (confirmed; 9 more): all fixed; the last
    round checked by `check_server.py` (729 checks), not by a third reviewer.
  - **Stage 2** (pull request 28, branch `claude/sleepy-dirac-dknzrp-stage2`): built; cold review done; builder fixing its
    findings and **GP's decisions (27 Nov): ZLOI order lines (letters of intent; 402 at a placeholder Rs 550) are left out of
    every calculation everywhere, Right cost included, and shown as "Outliers (ZLOI)" beside the item and the supplier;
    widths within half an inch are one Fab group; a usual range needs 5 separate purchase orders.** Then merge main and map
    its addresses in `rules/access.py`. Second reviewer still to run.
  - **Stage 5** (pull request 27, `...-stage5`): built; cold review and second reviewer done; builder fixing the second
    reviewer's faults (Bring in prices dates and GST) and merging main. Re-run held-back test: the calibration draft shows
    **no measurable gain on any fair split** (docs/HELD_BACK_SPLITS.md); recommend GP does not apply it (question S5-8).
  - **Stage 4** (pull request 29, `...-stage4`): every page moved into the shell, frame and Streamlit retired,
    `check_browser.py`; cold review found 2 regressions (Open in Create cost on a fresh tab; Ctrl+F) and weak browser
    checks; builder fixing and merging main. **Merge it last**, after carrying stages 2, 3 and 5's screen hooks into its
    pages; GP then confirms each moved page by eye.
  - **New track, GP's decision (27 Nov): the AI assistant (MCP token) may do everything an Admin can.** Builder on
    `claude/sleepy-dirac-dknzrp-mcp-admin`: tools for every Admin action, the assistant's fixed role = Admin, every change
    recorded as "AI assistant", changing tools marked so a client asks first. Reviews still to run.
  - Merge order: 2 and 5 (each after its second review), then the MCP-admin track, then 4.
- **The build session can now reach the live app (27 Nov).** GP added `RIGHTPRICE_MCP_TOKEN`, let `/mcp` and `/mcp/health`
  through sign-in (`az rest` on `authsettingsV2`, because `az webapp auth update --excluded-paths` mangles paths; the commands
  are in this session's record and docs/AZURE_DEPLOY.md should be updated to them), and saved the token as a network secret
  of the cloud environment "rightprice" for the site's host, path prefix `/mcp` (the credential form refuses hostnames over
  64 characters). `curl https://<site>/mcp/health` and JSON-RPC `tools/call` on `/mcp` then work from a build session; first
  check: ok, store postgres, code 15:38 UTC, 10 tools, the live list's 2 rows read. Use only reading tools unless GP asks.
- GP may add `ANTHROPIC_API_KEY` to the web app (told not to paste it anywhere else); then read the first real drafts against
  the rules through the live site.

- **27 Nov, second session: stage 1 merged (pull request 24, merge commit 98756be) and deployed: the deploy run was green
  (finished 11:38 UTC).** Without `DATABASE_URL` the site runs on the files as before. The build session cannot sign in:
  **the live site has not been confirmed by eye since this deploy.** After the deploy the site answered Microsoft
  sign-in's 401 to a request without sign-in (the front door is up; that does not show the app started).
- **27 Nov, 12:13:47 UTC: the live site moved to the database.** GP added `DATABASE_URL`. The first try timed out
  (ConnectionTimeout): on `rightprice-db` > Networking, public access was on but "Allow public access from any Azure
  service within Azure to this server" was not ticked and there were no firewall rules. GP ticked it and saved; the app,
  retrying every 15 s, got through with no restart and copied the files in. `/api/store` showed `"ok": true`: 4 rate
  versions (the 3 dated copies in `/home/rightprice-data` as earlier versions, then `Rate_Master.xlsx`), 2 fabric list
  rows ("the same; 1 costed on both, equal to the paisa"; the other row has no costing choices to cost), tracker,
  alerts seen and mill cost sheets empty on the live site and in the database. The files were only read;
  `moved_to_database.json` was left beside them.
- A tighter firewall for later (GP may choose it): instead of the "any Azure service" box, one rule per outbound address
  of the web app (web app > Networking > Outbound IPv4 addresses, about 40 of them). Never "0.0.0.0 - 255.255.255.255".
- This handover was merged after the move (its redeploy restarted the site on the database: `/api/store` should still
  show `copied_in` started 2026-11-27T12:13:47, so nothing was copied twice). **The next session should ask GP to confirm
  that, and that the pages look as before; the live site has not been seen by eye on the database by the build session.**
- **Next: stages 2 to 5**, in parallel tracks on their own branches, merged one at a time with all checks re-run (GP
  agreed); then stage 6. Each track builds its tables as `db/00N_<stage>.sql` (the full draft is `db/schema.sql`; its
  `quote`, `negotiation_step`, `rate_version`, `alert_seen` and `cost_sheet_row` differ from the tables in use, so a
  track that needs them changes them with `ALTER TABLE` in its own numbered file) and its rules in `rules/`. **GP's
  decisions for them (27 Nov, docs/QUESTIONS_FOR_GP.md):** "priced well above its group" = above the group's usual range,
  the brief's own rule (stage 2); roles Admin, Rates editor, Buyer, Viewer (stage 3); purchase orders costed on their
  order month's rates, quotes and Cost a fabric on today's (stage 5). What GP
  sends: the 10,000 invoices and the PLM specifications for their codes (stage 2); the 10 names and roles (stage 3);
  yarn prices July to November and mill cost sheets as they come (stage 5).

- Merged and deployed (deploy runs green): pull requests 10 to 16.
  - 10: negotiation brief fixes (usual range per fabric type, mirror opening price, placeholders weighed).
  - 11: negotiation pack (one printable page per mill sheet).
  - 12: Right cost (every costing in one list; "+" popup).
  - 13: mill sheet terms per mill in the rate master (`Mill_Sheet_Terms`); poly cotton and linen rows.
  - 14: should-cost pinned beside the fabric code on a phone.
  - 15: **one shell for every screen, in RightPrice's own look** (see Architecture below).
  - 16: mill cost sheets (Prices > Mill cost sheets; drafts GP applies).
- **Second session of 26 Nov: all five builds are merged (pull requests 17 to 21); deploy runs green.**
  - 17: negotiation tracker. 18: supplier page. 19: quote alerts. 20: e-mail drafting. 21: MCP server.
  - Each had a cold review, fixes, and a second reviewer who confirmed most fixes and found more. In each, the last
    round of fixes (those on money, and the cheap ones) was checked by `check_server.py` and by the build session in
    the browser or through the API, **not by a third reviewer**. What was left is listed in each section below.
  - Main also carries GP's own commit `a5b9229` (the side panel that floats and folds to icons, in
    `web/rightcost.js` and `web/rightcost.css`). **GP asked for it to be kept as it is.** With the panel folded
    the red quote-alert count sits on the corner of the Right cost icon; GP was told and has not asked for a change.
- **Not yet seen working, and why:**
  - A real e-mail draft written by Claude: no API key in the build session, none yet on Azure.
  - `/mcp` on the live site, and Claude Desktop through `mcp-remote`: the Azure part is GP's to do
    (docs/AZURE_DEPLOY.md, "Letting an AI assistant in"); the build session has no Azure access.
  - The live site by eye since pull request 15.
- **Waiting on GP for these two:** add the app settings `ANTHROPIC_API_KEY` and `RIGHTPRICE_MCP_TOKEN`, and run the
  Azure commands that let `/mcp` through Microsoft sign-in. GP suggested removing the sign-in while building; he was
  advised not to (the site holds purchase prices and supplier names), and nothing built needs it.
- **When a key or token exists, the next session should:** read several real drafts against the rules in the
  e-mail section and tighten the prompt in `draft.py` if any is broken; call `/mcp/health` on the live site
  (token through the secure credential form for the site's host) and correct the Azure steps in the document if
  GP had to do something different.

### Negotiation tracker: how it behaves now

Moved to [docs/blocks/BE-RightCost.md](blocks/BE-RightCost.md#negotiation-tracker-how-it-behaves-now) (BE-RightCost's note), word for word.

### Supplier page (26 Nov, pull request 18)

Moved to [docs/blocks/BE-Suppliers.md](blocks/BE-Suppliers.md#supplier-page-26-nov-pull-request-18) (BE-Suppliers's note), word for word.

### Quote alerts (26 Nov, pull request 19)

Moved to [docs/blocks/BE-RightCost.md](blocks/BE-RightCost.md#quote-alerts-26-nov-pull-request-19) (BE-RightCost's note), word for word.

### E-mail drafting (26 Nov, pull request 20)

Moved to [docs/blocks/BE-Suppliers.md](blocks/BE-Suppliers.md#e-mail-drafting-26-nov-pull-request-20) (BE-Suppliers's note), word for word.

### MCP server (26 Nov, pull request 21)

Moved to [docs/blocks/BE-Assistant.md](blocks/BE-Assistant.md#mcp-server-26-nov-pull-request-21) (BE-Assistant's note), word for word.

### Rules (unchanged; all nine hold)

1. Work on a branch (`claude/sleepy-dirac-dknzrp`) and open a pull request. Never push to `main`:
   every push there redeploys the live Azure site.
2. `data/Rate_Master.xlsx` is the source of truth. Never run `build_masters.py --force`. Save a dated
   backup before any script changes it. Never change a rate unless GP asks (a rate changed by GP's own
   Apply on Mill cost sheets is GP's action).
3. Run `python check_engine.py` and `python check_server.py` after changes; both must print ALL OK (`check_server.py`
   and `check_browser.py` need a test PostgreSQL: `RIGHTPRICE_TEST_DATABASE_URL`, since 1 Dec 2026).
4. A rate with no data behind it gets the Basis "Placeholder".
5. Calibration proposals stay drafts. Do not apply them.
6. Merge when the pull request's "checks" job passes; confirm the deploy run is green; if the live site
   goes down, revert the merge.
7. After building screens, run a cold review (a fresh reviewer that has not seen the code uses the
   running app). Fix what it finds; a second reviewer confirms. Every round so far found real faults.
8. The live server's rate master lives in its PostgreSQL database, as rate versions (`rate_version`, every saved
   version kept); `masters.load()` reads the newest. New tables reach it only through `masters.load()`
   (`_add_missing_tables`), and every save (`masters.save()`) writes a new version, the old one kept as it was.
   (`/home/rightprice-data` held it until 27 Nov 2026; its files there are no longer read.)
9. Report plainly: what was checked, what was not, what did not improve. Ask GP before decisions that
   are his (use the select-an-option question form; GP prefers that). The build session cannot sign in
   to the live site: ask GP to confirm by eye.

### What GP asked for on 26 Nov: five builds, one by one (all five are built)

1. **Negotiation tracker** (pull request 17, done). On each fabric's Negotiation tab in Right
   cost: record the mill's quote, our counter, revised quotes and the agreed price (date, note); what
   was won against the first quote and against should-cost; Negotiation column and filter in Right
   cost; "Won in negotiation" panel by mill on the Dashboard. Stored in `negotiations.json` beside the
   rate master. Endpoints `/api/negotiations*`.
2. **Supplier page** (pull request 18, done). One page per mill: every fabric bought (purchase orders) and quoted (fabric list),
   its verdict (Push / Fair / Below / Ask break-up), money above should-cost, mill sums that were off,
   tracker status and money won, and a combined question list for the next meeting with that mill
   (reuse the pack's question logic in `server.py` `_questions`). Reach it from Right cost's Suppliers
   tab and the Dashboard's supplier panel. Printable.
3. **Quote alerts** (pull request 19, done). When a mill sheet is uploaded (Bulk upload), flag at once every row priced above
   its usual range, with sums off, a repeated order, or a quote far below should-cost; show them first
   on the Dashboard and as a count on the Right cost rail item. No e-mail or push yet.
4. **E-mail drafting with the Claude API** (pull request 20, done; no real draft seen yet), "humanised, a fresh draft every time". From a fabric's
   brief, a negotiation pack, or a supplier page: a short, polite e-mail (and a WhatsApp-length text)
   to the mill asking for the break-up or a revised price, with the figures from the tool, in GP's
   voice (plain, courteous, firm; Indian business English; no jargon). Editable before copying; never
   sent by the tool.
   - Use the official `anthropic` Python SDK on the server (add to `requirements.txt`); model
     `claude-opus-5-5`, thinking left adaptive (it cannot be disabled), `output_config.effort` "low"
     or "medium"; stream or keep `max_tokens` around 4000; handle `stop_reason == "refusal"`; opt into
     server-side fallbacks (`betas=["server-side-fallback-2026-07-01"]`, `fallbacks="default"`) and
     tell GP. Load the `claude-api` skill before writing the code.
   - The key. **The secure credential form refuses Anthropic's own hosts** (tried 26 Nov), so it cannot hold
     this key. For a build session to test real drafts, GP must add `ANTHROPIC_API_KEY` as an environment
     variable of the cloud environment "rightprice" (environment menu in the session's title bar > Edit); anyone
     using that environment and any command in its sessions can read it, and only a new session picks it up.
     GP was told this on 26 Nov and had not yet said whether he will. Check `[ -n "$ANTHROPIC_API_KEY" ]` first
     (never print it). Without it: build the feature and its no-key path, test only the request that is built,
     and say plainly that no real draft was seen. On Azure the key is the app setting `ANTHROPIC_API_KEY` (GP
     sets it in the portal: Web app > Settings > Environment variables). Without a key the feature says so
     and offers a plain template instead.
   - The `anthropic` package is not installed in the build container (the `mcp` package is, 2.3.0).
   - Send only the figures needed; no supplier price lists beyond the fabric in question.
5. **MCP server** (pull request 21, done; the Azure part is GP's to do), so an AI assistant (for example Claude Desktop) can use RightPrice: tools to cost a
   fabric, read Right cost rows, read a brief, make a negotiation pack, read and record tracker steps.
   Python `mcp` package; streamable HTTP mounted on the app (for example `/mcp`) plus a stdio entry
   for local use. **GP's decision, 26 Nov: a secret token on the live site.** So: `/mcp` (and a small read-only
   health check, so a build session can confirm a deploy) accepts a long token from the app setting
   `RIGHTPRICE_MCP_TOKEN` and is switched off when that setting is absent; everything else still needs
   Microsoft sign-in. Azure's sign-in sits in front of the app, so GP must let `/mcp` through: read Microsoft's
   current documentation on App Service authentication before writing the steps (either "excluded paths" in the
   authentication settings, or "allow unauthenticated requests" with the app itself refusing anyone not signed
   in, which is riskier: if the app's check has a fault the site is open). Write the exact portal steps into
   `docs/AZURE_DEPLOY.md`. GP also asked how to give a build session access to the live site: the same token,
   entered in the secure credential form for the live site's host (that form works for non-Anthropic hosts),
   lets a session call the health check. Recording tracker steps through MCP changes shared data: keep the
   tracker's own refusals (they are on the server) and name the assistant as the one who recorded the step.

### Waiting on GP

1. Yarn prices for July to November 2026 (GP chose to wait for them before dating the yarn rates;
   the history in `inputs/Yarn_Inteliigence_Master.xlsx` stops in June 2026).
2. Mill cost sheets back from one or two mills (template on Prices > Mill cost sheets). Placeholder
   wastage, overhead and margin are why 67% of purchase-order costings come out "Ask break-up".
3. Real yarn rates for poly cotton and linen (six placeholders).
4. A current quote for Amsler 24s yarn (yarn-dyed plain is over-costed by about 10%).
5. A decision on the calibration draft; print method and a mill cost sheet for one print.
6. Price sheets from mills other than Arvind (add a row to `Mill_Sheet_Terms` for each mill).
7. For build 4: the Anthropic API key (secure form; app setting on Azure). For build 5 GP chose, on 26 Nov,
   **a secret token on the live site** (so `/mcp` must be let through Microsoft sign-in and checked by the app).

### Decisions GP has made (26 Nov)

- Right cost lists the 1,696 purchase-order costings plus the fabric list; stays its own page.
- Status and Remarks in Right cost, saved searches and Library lists are kept per browser.
- Usual-range floor 5%, cap 10%; mirror rule for the opening price; placeholder blocks above 10%.
- The 265 uncosted purchase-order fabrics stay out; the pilot is not re-run.
- Every screen in the new shell and look (not a copy of the company PLM): Home (Dashboard | Pilot
  results), Right cost, Prices (market prices, rate master, mill cost sheets, settings, costing and
  sourcing setup lists); "New cost" popup with Create cost, Bulk upload, Compare, Negotiation pack;
  ⋮ menu: Download Excel and those four; settings under the user icon; dark mode; initials from the
  Microsoft sign-in.

### Architecture since 26 Nov (read before touching the front end)

Moved to [docs/blocks/FE-Shell.md](blocks/FE-Shell.md#architecture-since-26-nov-read-before-touching-the-front-end) (FE-Shell's note), word for word.

## Earlier handover, 25 November 2026 (superseded)

**The aim of the tool is a better negotiation with the vendor.** Every screen is judged by whether
it helps a fabric buyer walk into a meeting with a mill better prepared.

### Where things stand

- Everything built is merged to `main` (pull requests 1 to 8) and deployed; the last deploy run was
  green. Nothing is waiting to be merged except this handover note.
- Live site: `https://rightprice-bnf2bwbga8bga6eb.indiasouthcentral-01.azurewebsites.net`, behind
  Microsoft sign-in. A build session cannot sign in, so the owner confirms the live site by eye.
  The owner last confirmed it working before pull requests 5 to 8.
- `python check_engine.py` and `python check_server.py` both print ALL OK. The seven V1 qualities
  match to the paisa (Qlty-1 = Rs 181.40).

### What the tool is now

| Part | What it does |
|---|---|
| `engine.py`, `masters.py` | The costing. Unchanged method; the rate master workbook is the source of every rate |
| `server.py` (FastAPI) + `web/` | The screens: hand-built HTML, CSS and JavaScript, no build step, no database |
| `app.py` (Streamlit) | The earlier screens, kept at `/classic` as a fallback |
| `mill_sheet.py` | Reads a mill's price sheet (base price plus upcharges), costs each row, checks the mill's sums |
| `rate_card.py`, `yarn_seed.py` | The mill rate card tables; placeholder yarns for poly cotton and linen |
| `pilot.py`, `calibrate.py` | Should-cost against purchase orders; a calibration draft that is never applied automatically |

Screens: Dashboard (yarn what-if, five panels from own data), Cost a fabric (numbered steps, live
cost, five chart views, yarn what-if, negotiation brief, print), Bulk upload and list (mill sheet or
template, one list with should-cost, gap, money at stake, what to do, mill's sums), Compare, Yarn
prices, Cotton prices, Bring in prices, Rate tables, Mill rate card, Settings, Pilot results.

### Rules that have held throughout

1. Work on a branch and open a pull request. Never push to `main`: every push there redeploys.
2. `data/Rate_Master.xlsx` is the source of truth for rates. Never run `build_masters.py --force`.
   Save a dated backup before any script changes it. **Never change a rate without being asked.**
3. Run `python check_engine.py` and `python check_server.py` after changes; both must print ALL OK (`check_server.py`
   and `check_browser.py` need a test PostgreSQL: `RIGHTPRICE_TEST_DATABASE_URL`, since 1 Dec 2026).
4. A rate with no data behind it gets the Basis "Placeholder" so the app warns.
5. Calibration proposals are drafts for review; nothing from `pilot/Proposed_Rate_Changes.xlsx` is
   applied without the owner's word.
6. Merge when the pull request's "checks" job passes; then confirm the deploy run is green. If the
   live site goes down, revert the merge (or set the Azure app setting `RIGHTPRICE_UI` = `classic`).
7. After building screens, run a cold review ("elephant and goldfish", the project skill `/elephant-goldfish` in `.claude/skills/`): a fresh reviewer that has
   not seen the code uses the running app and reports what would trip up or mislead a buyer. Fix
   what it finds before, or straight after, merging. Eight rounds so far (two on the fixes of the sixth); each found real problems.
8. The live server keeps its own rate master in `/home/rightprice-data`. New tables reach it only
   through `masters.load()` (`_add_missing_tables`), which saves a dated copy first. (So until 27 Nov 2026; since then
   the rate master lives in the database as rate versions: see rule 8 of the current rules.)
9. Report plainly: what was checked, what was not, and anything that did not improve.

### Sixth cold review: the negotiation brief (fixed 25 Nov, pull request 10)

Moved to [docs/blocks/BE-Engine.md](blocks/BE-Engine.md#sixth-cold-review-the-negotiation-brief-fixed-25-nov-pull-request-10) (BE-Engine's note), word for word.

### Negotiation pack (25 Nov, pull request 11)

Moved to [docs/blocks/BE-Pack.md](blocks/BE-Pack.md#negotiation-pack-25-nov-pull-request-11) (BE-Pack's note), word for word.

### Right cost (25 Nov, night, pull request 12)

Moved to [docs/blocks/FE-RightCost-List.md](blocks/FE-RightCost-List.md#right-cost-25-nov-night-pull-request-12) (FE-RightCost-List's note), word for word.

### One shell for every screen (26 Nov, asked by GP)

Moved to [docs/blocks/FE-Shell.md](blocks/FE-Shell.md#one-shell-for-every-screen-26-nov-asked-by-gp) (FE-Shell's note), word for word.

### Mill cost sheets (26 Nov, pull request 16)

Moved to [docs/blocks/BE-Rates.md](blocks/BE-Rates.md#mill-cost-sheets-26-nov-pull-request-16) (BE-Rates's note), word for word.

### Negotiation tracker (26 Nov)

Moved to [docs/blocks/BE-RightCost.md](blocks/BE-RightCost.md#negotiation-tracker-26-nov) (BE-RightCost's note), word for word.

### Waiting on the owner

1. Real yarn rates for poly cotton and linen (six placeholders are in the yarn master).
2. A current quote for Amsler 24s yarn, to settle why yarn-dyed plain is over-costed by 10%.
3. A decision on the calibration draft (order size below 1,000 m +5.5 points on top of the card's
   bands; piece-dyed twill Rs 0.18 to 0.25 a pick; piece-dyed satin Rs 0.22 to 0.29; printing
   Rs 390 to 410 a kilo).
4. Print method for printed fabrics, and a mill cost sheet for one print.
5. The Scribd fabric costing document as pasted text or a PDF (the site could not be opened).
6. Mill cost sheets for real wastage, overhead and margin (GP will send them, 25 Nov): 67% of the
   purchase-order costings are "ask break-up" mostly because those rates are placeholders.
7. Price sheets from mills other than Arvind: `mill_sheet.py` checks sums against Arvind's
   Rs 0.60 an end and Rs 0.90 a pick.

### Next to build, in the owner's order unless told otherwise

1. Done 25 Nov: the ten findings of the sixth cold review (pull request 10).
2. Done 25 Nov: the negotiation pack (pull request 11).
3. Done 25 Nov (pull request 13): mill sheet rows in poly cotton and linen are read (on the
   placeholder yarns, and said so); the per-end, per-pick and C2FO figures are per mill in the rate
   master sheet `Mill_Sheet_Terms` (Arvind's from the card; a sheet from a mill not in it is checked on
   its additions only, and says so). Base price stays per row: it is on each row of the mill's sheet.
4. Date the yarn rates, so an order is costed on the rates of its month and panel 3 of the
   dashboard can show fabric cost by year.
5. The 265 purchase-order fabrics still not costed (two yarns in one direction).
6. Should-cost pinned beside the fabric code on a phone in the list.

### Where the tool is weak (do not push a vendor on these)

- Yarn-dyed plain in Amsler or slub yarn: over-costed by about 10%.
- Printed twill and plain: over-costed by 7% and 22%. Yarn-dyed jacquard: under-costed by 47%.
- Poly cotton and linen: placeholder yarn rates and cotton's process rates.
- 48 placeholder rates, mostly finishes.
- Overall fit on 1,696 purchases: median gap 1.0%; 31% / 54% / 79% within 5% / 10% / 20%.

## Summary before the handover

Version 1 is built, calibrated once against purchase orders, and running. The mill rate card is
built in as optional upcharges. It is not yet inside the 3–5% accuracy target.

## Decisions taken

| Decision | Choice |
|---|---|
| Price basis | SAP net price is ex-mill, so the should-cost stops at the mill gate (no freight) |
| Weft method | Corrected: wastage on reed space, plus 4% finishing shrinkage |
| Inputs | Every cost driver is a drop-down; only EPI, PPI, width and reed space are typed |
| Input routes | One fabric on screen, or many through an Excel upload with the same lists |
| Output | Rs per metre and Rs per kg, with buckets and second-level lines |
| Scope of version 1 | 100% cotton woven, rupee purchases per metre |
| Yarn master in the V1 workbook | Left untouched. The tool has its own copy in `data/Rate_Master.xlsx` |
| Platform | Streamlit until 24 Nov 2026; from then a hand-built front end over the same engine, still no database |
| Yarn price intake | Excel/CSV, PDF, image, web link or API, all ending in a review table |

## What is built

- Costing engine that reproduces all seven V1 qualities exactly (Qlty-1 = Rs 181.40/m).
- Seven-screen app, bulk upload template, cost sheet download.
- Rate master with 20 sheets; every rate carries its basis. 48 are placeholders, six of them the new blend yarns.
- PLM link: 19,669 of 19,770 purchase-order material codes have specs.
- Content grouping: 8,446 blend spellings folded into 17 groups; stretch tracked separately.
- 68 PLM woven weave types mapped to 7 weave groups.
- Pilot, calibration draft with a held-back test, and an apply step with backup.

## Data in hand

| Source | Size | What it gave |
|---|---|---|
| Purchase orders, 1 Aug–23 Nov 2026 | 32,322 lines | 4,495 priced rupee-per-metre bulk fabrics |
| PLM fabric code list | 418,877 codes | Blend, dye method, weave, EPI, PPI, counts, width, finish |
| Master data workbook | 8,446 blends, 60 weaves | Lists for grouping |
| V1 workbook | 7 qualities, 24 yarns | Method, yarn master, reference rates |
| Ichalkaranji circular, 21 Nov 2026 | 15 pages | Market yarn rates |
| Sourcing platform yarn file | 2022–Jun 2026 | Shankar-6 cotton history |
| Published accounts, 7 suppliers | FY 2025-26 | Material, employee, power, margin as % of sales |

## Pilot result, first calibration (23 Nov, before the rate card)

Moved to [docs/blocks/TOOLS.md](blocks/TOOLS.md#pilot-result-first-calibration-23-nov-before-the-rate-card) (TOOLS's note), word for word.

## Known gaps

1. **Yarn-dyed plain is over-costed**, by 14% before the rate card and 10% after (220 fabrics, mostly
   Amsler and slub). The undyed-weft explanation does not hold: checks are over-costed as much as stripes.
2. **Printed twill and plain are over-costed** (−7% and −22%) on the rate per kg. The card's rotary
   and digital charges are optional and do not fix it. See "What did not improve".
3. **Yarn-dyed jacquard is under-costed by 42%**; too few fabrics to set a rate.
4. **Fabrics in 2/100 yarn are bought at about double the should-cost** (23 fabrics); the spec is
   probably missing a premium cotton or finish.
5. **Rajapalayam sits 8% below should-cost** across 289 fabrics while Arvind, NSL and Vardhman are within 4%.
   Mill tier is still set to zero.
6. **48 placeholder rates remain**, mostly finishes; six are the poly cotton and linen yarns added on 24 Nov. Four yarn rates are placeholders: Cotton 20S and
   Slub 20S, 24S, 30S.
7. **44 fabrics have a finish the tool does not recognise** (303 at the start) and are costed as Normal.
8. **265 cotton fabrics are not costed** because one direction mixes yarns ("40s + 40s melange") or
   the count cannot be read. 328 before the count fix of 24 Nov.
9. **2,428 woven fabrics are blends** and outside version 1. Largest groups by purchase-order codes:
   polyester viscose 2,866, cotton with stretch 1,206, CVC 1,163.
10. **Dollar purchases, per-kg purchases and knits** are not covered.
11. **Cotton price history stops at 24 June 2026.**
12. **Pictures are not read automatically** in the price intake; rates are typed beside the image.
13. **Yarn rates are one date.** Orders span August to November, costed on November rates. (Stage 5: dated yarn rates can now be entered and orders are costed on their month where one exists; none exists yet for August to November 2026.)

## Mill rate card, built in 24 Nov 2026

Moved to [docs/blocks/BE-Rates.md](blocks/BE-Rates.md#mill-rate-card-built-in-24-nov-2026) (BE-Rates's note), word for word.

## Open

1. Print method for the 219 prints, and a mill cost sheet for one print, before Rotary or Digital
   is used as a matter of course.
2. Whether stripes and solids are woven with an undyed weft: 560 fabrics.
3. Dobby shaft counts and top beam: not in PLM. The yarn-dyed dobby weaving rate (Rs 0.45 against
   0.32 for twill) may already hold part of the shaft charge.
4. Settled 25 Nov: the card is Arvind's, and per-end and per-pick are the price change for one end or pick.
5. Whether a combination finish is the sum of its parts (six placeholder rows).
6. 66 finishes still not recognised: Others 17, ETI Clat 14, ETI + Baby Skin 9, Stain Repellent 8.
7. "Not applicable for 40s quality" is read as warp and weft both 40s single.
8. The draft above awaits a decision.

## Pilot coverage, 24 Nov 2026 (after the rate card)

Moved to [docs/blocks/TOOLS.md](blocks/TOOLS.md#pilot-coverage-24-nov-2026-after-the-rate-card) (TOOLS's note), word for word.

## New front end (started 24 Nov 2026)

Moved to [docs/blocks/FE-Shell.md](blocks/FE-Shell.md#new-front-end-started-24-nov-2026) (FE-Shell's note), word for word.

## Next steps, in order

1. Done 24 Nov: rate card built in as upcharges; `pilot.py` and `calibrate.py` rerun.
2. Done 24 Nov: weft dyed or undyed input. PLM cannot fill it for stripes and solids.
3. Settle the print method and the cost of the cloth under a print.
4. Check the Amsler and slub 24s yarn rates and the yarn-dyed plain defaults.
5. Map the 66 unrecognised finishes and the "Solid" dye method.
6. Get one or two mill cost sheets (a piece-dyed poplin first) to settle weaving against dyeing.
7. Set mill tier adjustments from the by-supplier gaps.
8. Extend to cotton with stretch, then polyester viscose: yarn rates for blends are the main need.
9. Date the yarn rates so an order is costed on the rates of its month.
10. Dollar purchases and knits.

## Earlier roadmap

1. Calibration set (PO price + spec) — done through PLM.
2. Price basis — confirmed ex-mill.
3. Rate masters — built; partly calibrated.
4. Batch calculator — built (bulk upload, `pilot.py`).
5. Calibrate to within 3–5% — first pass done, not yet at target.
6. Flag gaps by supplier — first view in `pilot/Pilot_Results.xlsx`.
7. Put it in the sourcing platform — not started.
