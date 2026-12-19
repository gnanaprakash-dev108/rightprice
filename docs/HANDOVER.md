# Handover for the next build session

Written 4 December 2026, updated 13 December 2026 (end of the Dec 11-13 chat; `main` holds stages 1-4). Read
[CLAUDE.md](../CLAUDE.md) first (GP's standing instructions), then this file, then [PROGRESS.md](../PROGRESS.md) (what
is live, GP's open decisions, the nine rules) and [BLOCKS.md](BLOCKS.md).

## Start here (a new chat, 13 Dec 2026)

GP moves the work to a new project. A new chat remembers nothing of the old ones; this file, CLAUDE.md and PROGRESS.md
are the memory. Where an attached old chat disagrees with these files, these files win.

1. **First reply:** read CLAUDE.md, this file and PROGRESS.md, then tell GP in five short lines what is live, what is
   open and what waits on GP. Then ask GP the questions in "Waiting on GP" below as select-an-option questions, the
   recommended option first.
2. **Nothing lives only on the old chat's machine:** every branch was pushed to GitHub on 13 Dec. `main` holds all
   merged work. The other branches (`dec11-*`, `claude/peaceful-gates-22pf80-*`, `worktree-agent-*`, `look-*`,
   `docs84`) are records only: never build on them, start from `main`.
3. **No open pull requests** were left at the end of the old chat.
4. **Before any build:** CLAUDE.md sections 1, 3 and 8 (say the plan back, split the work across agents from the start,
   re-check the split every time an agent finishes, staged merges on GP's word).
5. **Local test database:** the old chat used a local PostgreSQL 16 (port 54329) with made-up data only
   (`RIGHTPRICE_TEST_DATABASE_URL`; checks: `check_engine.py`, `check_server.py`, `check_browser.py`,
   `tools/blocks_check.py`). A new machine needs its own. Never the live database.

## 18 Dec 2026: yarn counts '40C' matched nothing
- The yarn list of 14 Dec (Book1.xlsx) writes cotton counts '40C', '12c', '2/60C'; four places matched the Count text against
  '40s' / '2/60': pilot.yarn_lookup (a purchase line's yarn: only Cotton 24S was found, so most plain cotton was Not costed),
  blends.cotton_ref (every blend's cotton reference fell on 24S), mill_sheet._yarn (a mill sheet's 100% cotton count) and the
  '40s quality' volume-discount check (masters, rules/pack.py). Now one reader: masters.count_of / cotton_count / is_40s, on
  counts.read_yarn. Words beside the count other than C/Co/Cotton (KD, CMPT, Mel, MC, Grindle) keep a yarn apart; Siro apart.
  Check: count_reader_checks.c_counts (a 'C' master maps, prices and costs as an 'S' one).

## 18 Dec 2026: rate card by month
- Calculation settings' "Rates for older costings": Today's standard (default, as before) or By month. By month, a costing on a
  date (a purchase line, a purchase-order page's month) reads Standard's rate card tables of the last rate version saved before
  that month ended (India time) and each mill card's version then; before the oldest kept, the oldest; Remarks "Rate card of
  Nov 2026". New cost, what-ifs, drafts and undated costings stay on today's. rules/rate_month.py; check part rate_month.
- While off it makes no database call; the brain reads the switch once a run. Deleting an old rate version re-reads the months.

## 18 Dec 2026: Android / iPhone app look

GP's Android "Right cost tab off centre" was a Viewer's account (no Rates): fixed: the phone bar shows a tab the role may not open greyed out (GP), Right cost always the centre. Also the installed iPhone app
drew under the clock, and Home's Price change wrapped on narrow phones. Android itself showed no difference of its own; dark mode
follows the phone on both. Sticky table headings inside pages (New cost's pane heads, `.pg th`) still stick at the very top in
the installed app, under the status-bar strip: not changed, tell GP if it shows.

## 18 Dec 2026: messages between people, the bell's tabs, the 1:31 PM push (PR 135)

- Plan GP approved: https://claude.ai/artifact/2fnm5dgC4JUwY6Hqz7evc5 (pictures /mnt/project-files/dec18/notifications/).
- BE-Messages / FE-Messages (new): @ messages, Everyone (Admin only), messages on a Right cost line (only people who can see
  it; hidden again if they lose sight), an Excel table (heading + 200 rows x 15 columns), push to devices (words + "Table:
  N rows"), Admin delete forever, Admin's Apply to Yarn prices (review, the message's own prices, one save, once a month).
- The bell (FE-Notifications): Today (Market today + Market changes) · Messages · Settings; unread count on the bell.
- fx_daily: fetch from 1:30 PM every 5 min to 3 PM, then 30 min to 6 PM; "Exchange rate today" push once FBIL's rate is in
  (never ECB, weekends, after 6 PM); "Yarn prices changed" push for a move of 3% or more in the month in use.
- fx_daily (19 Dec 2026): FBIL's site stopped at 11 Dec for a week (NSE still showed FBIL's rates). The afternoon's last try, the 6:30 AM catch-up and Fetch now now keep ECB's rate (by day) for each working day after FBIL's newest, marked backup, never averaged; FBIL's rate replaces it when its site has it. Tiles show the newest day, whatever its source.
- Open for GP: a role without Market prices has no bell, so cannot read messages (today all default roles but the Viewer
  may have it: check).

## 18 Dec 2026: a line's change log (PR 132)

GP: a Right cost line is one line forever; corrected inputs only add to its Log. The fabric page's Log tab is a WFX-style
table (When · Action · Changed by · Field · From · To · Where; All · Inputs · Status · Negotiation), each save logs the
should-cost was → now, the oldest row is Created; a line shared to look at never names who owns or changed it. Own figures
(PR 125) and owner-or-Admin save (PR 126) were already live. Should-cost moves from a rate change are not logged.

## 17-18 Dec 2026: Market prices like a trading app

Built in 4 stages plus a page-space pass, each cold-reviewed, merged on GP's "ok make it live" (PRs 127-130 and the
page-space PR). Rules are in CLAUDE.md section 5 ("Market prices like a trading app"). Timers: exchange-rate fetch and
cotton site reads run in the notifications wake (RIGHTPRICE_FX_TIMER); weekly yarn web reads on their own timer
(RIGHTPRICE_YARN_WEB_TIMER). Cotton and yarn web readings always wait for a person's Keep. Only CAI cotton and the built-in
yarn readers really read; a person-added address is stored as "reader to be built".

**19 Dec 2026, Shankar-6 follows Gujcot (GP, "Ok follow gujcot"):** rules/cotton_sites.py reads Gujcot's spot rate card
(www.gujcot.com, ?date=YYYY-MM-DD for a past day; a no-market day shows the day before's card, so the card's own date is
checked). Gujcot's average replaces any other Shankar-6 row of its day (rates.add_cottons replace); CAI goes in only for a
day with no price. fill() with Gujcot on walks the last 400 days newest first, 30 a wake, and asks Gujcot for every day not
already Gujcot's. Switched on by db/221_gujcot_on.sql. The day-by-day comparison that led to it:
/mnt/project-files/dec19/cotton-check/ (project files).

**18 Dec 2026 (GP's two items):** (1) the weekly WPI read failed on live with "certificate verify failed: unable to get local
issuer certificate": eaindustry.nic.in sends only its own certificate (Let's Encrypt YR1), and YR1's issuer ISRG Root YR is not in
certifi yet. Fixed with verification on: `certs/letsencrypt_yr1_chain.pem` (YR1 + Root YR cross-signed by ISRG Root X1) added to
the roots for that host only (`price_import.EXTRA_CA`), and the issuer walk now follows up to 3 levels. A failed reading shows on
Bring in prices > Web sites as "Failed: certificate". (2) Cotton readers: CCI's daily floor price PDF (a series per branch and
variety, Rs/candy) and Cotlook's A Index (home page, US cents/lb, its own series) now read; MCX (403 to programs, licensed data) and
ICE (terms forbid robots) stay a link and a switch. Every reading still waits for a person's Keep.

## Who and what

- **GP** owns RightPrice and is a fabric buyer. He uses it to know the fair ex-mill price (Rs/m) of woven fabric and to
  negotiate with mills.
- **How he wants to work:**
  - Act as a senior engineer: a strong foundation and no rework.
  - Ask his decisions as select-an-option questions.
  - Keep his desktop side panel as it is. Phone behaviour, menu entries and the phone bottom bar may change.
  - Report in plain words.
- **Security he has asked for:**
  - Never paste secrets in chat.
  - Never commit his purchase, PLM or quote data or real mill names; checks use made-up data (`checks/fixtures/made_up.py`).
  - On the live site use read-only assistant tools unless he asks.
  - Never change the seed database `rp_seed`. Copy it with `CREATE DATABASE x TEMPLATE rp_seed` and drop the copy after.

## State: everything built is merged and live (7 Dec 2026)

- **Look v2 live (10 Dec 2026, PR 86, build 4c9a145):**
  - Background: GP asked for a UI/UX review, then approved all six packages.
  - What changed:
    - one type scale (title 24/600, body 14, 15 on a phone; no 800 weight; nothing under 12 px);
    - the side panel flush at 48 px, opening after a 180 ms pause, with the page starting at 72 px;
    - the phone bar's safe area and a 44 px centre;
    - one line under each title, with the rest behind the ⓘ;
    - one page frame and left edge, and no card inside a card;
    - Purchases on one tab row;
    - Freight as a read table with an Edit form per row.
  - Each page with no style file of its own got one.
  - How it was built: step 1 (shared files) and four page groups ran in parallel, then a frame pass.
  - The cold code review found no figure changed.
  - CI lesson: the 14 px body font cut two narrow columns on GitHub's runner (Gap % and Suppliers' Not costed), so they were widened.
  - Left for later: small phone buttons 35-41 px wide; the rate card's "Last saved" line wraps; Create cost checks has some 13 px text; Fab group has no style file.
- **Improvement round live (10 Dec 2026, PR 85, build ff0f357):** GP picked five areas from the 34-item improvement
  list and waived further input. Seven tracks, each with a cold review:
  - rate saves refuse a stale version (409);
  - one India clock (foundation/clock.py; RP.kit.day/when);
  - costing lookups kept (Qlty-1 10 ms to 0.2 ms);
  - a DB connection pool (RIGHTPRICE_DB_POOL, default 4);
  - lighter pages (gzip, content-stamped files);
  - Bulk upload imports only passed rows (failed rows downloadable, migration 170);
  - steadier checks (rate put-back guard, forecast server job, rebalanced shards, deploy cache).

  Live check: deep health OK, 0 errors, brain 78 s. The builders' choices were reported to GP. Open question: refuse a
  rate save only when the same table changed? Lesson: two CI failures were a What-if check racing a re-render, and a
  client export text changed by the date work while the server file kept ISO.
- PR 70 merged: Fab library, Purchase lines and Suppliers use Right cost's table (WFX toolbar, item column header,
  Columns panel), each page with its own data; per-page checks; CLAUDE.md.
- PR 72 merged and live (7 Dec 2026): Fab groups, the Negotiation desk and Uploads on Right cost's table; the
  one-block-per-page split ([PAGES.md](PAGES.md)); like search as you type, exact search on Enter; "Showing X of Y
  records"; stale saved filters dropped silently, built-in views never pruned. Live deep health OK.
- GP's answers on the builders' choices (7 Dec 2026): access.js stays in FE-Shell; the number helpers (paisa, isFirm,
  rsShort, lakh) live once in FE-Kit; each Right cost page has its own style file (calculator.css and nego.css cut per
  page; rules several pages use stay in rightcost-shared.css). Done in PR 74.
- Questions for GP from PR 74 (ask when GP is back): bandPill (in supplier-page.js, used by two other pages) to FE-Kit?
  home-money.js `money` and plan.js `lakhs` are near-copies of `lakh` (differ only on a tiny negative): use FE-Kit's?
  `.rpt .crow .ck` (phone cards of every table page) to FE-Kit's table style? Unused rules `.calc-risebox`, `.upl-list`:
  delete? `checks/fablib_browser.py` uses Playwright `drag_and_drop`, which can pick the wrong row in a scrolling
  Columns list (fixed for Fab groups only).
- First fast deploy confirmed (about 5 minutes); live deep health OK, 24 migrations, 129 tools.
- History rewrite done and force-pushed (PROGRESS.md, open decision 5). Only `main` remains; old clones must be replaced.
- Sign-in: setup A, guest invites (GP, 7 Dec 2026).
- "Protect main" ruleset is Active (pull request + green `checks`, no force push or deletion, admin bypass). A
  history rewrite needs it paused first.
- **One block per page (GP, 7 Dec 2026):** the front end is one block per page, each page's code in its own file (moved
  as is); what several pages of an area share is its `FE-<Area>-Shared` block. [PAGES.md](PAGES.md) is GP's copy-ready
  list of the pages and their block names. **Every new page gets its own block and its own file from the start**, a line
  in PAGES.md, a row in BLOCKS.md's "Pages and their blocks" and in `web/pages/blocks.js` (`tools/blocks_check.py` fails
  when two pages share a block or a page names no block).

- **Claude connector live (8 Dec 2026, PRs 75-79):** RightPrice's own sign-in for Claude (BE-Connect), as MailHub.
  GP connected on claude.ai and a read-only call through it worked. The Azure excluded paths are set (the az rest steps
  in AZURE_DEPLOY.md). Fixes found on the first live connect: the health count lists every tool (the deploy's start
  check); claude.ai refuses Python's default User-Agent, so the client fetch names RightPrice; the consent pages must
  not say `no-referrer` (header or `<meta>`), or Allow posts `Origin: null` and Azure's front layer answers a blank 403.

- **Costing method v2 and the new Print / PDF: merged and live (9 Dec 2026, PR 81).** GP's corrected method
  (CLAUDE.md §12): EPI and PPI are finished counts; no finishing shrinkage on the warp (12 Dec 2026); process wastage and overhead are %
  of base; margin is % of (base + wastage + overhead). Qlty-1 = Rs 203.47/m on GP's rates (version 22). Settings "PPI is" (Finished / Greige) and
  "Overhead on" (Base / Base + wastage). Create cost's Print / PDF follows GP's reference
  (docs/reference/create-cost-print.pdf); "with chart" and "with paid for similar" are off by default, giving 2 A4 pages.
  Live `/mcp/health` 9 Dec: code 2026-12-09 04:00 UTC, 129 tools.
- **IA v3 merged and live (10 Dec 2026, PR 83; spec docs/specs/ia-v3.md, GP's Q1-Q53 answers in it):** the new side
  panel (Home, Right cost, Market prices, Rates and settings, Purchases; Uploads, Downloads, Notifications at the foot),
  Market prices and Rates and settings as their own areas (new permission `page:rates`; a role with no saved choice
  follows `page:prices`, Viewer excluded), mill rate cards with the Mill picker, Right cost's Costing and List views and
  phone cards, Bulk upload batches (U-0001...) and the Uploads page, the Notifications sheet and the 7 AM yarn-price Web
  Push. Built as seven tracks (builder, cold review, fixes), then one whole-branch review (nothing serious). Live check 10
  Dec: build header f927ddb, deep health OK, 29 migrations (newest 110_notifications.sql), 131 tools, the brain re-costed
  in 57 s, no errors in 24 hours. **GP chose "merge, then look on live" (no preview site on B1).**
- **Open after IA v3 (ask GP once GP has looked at the live site):**
  - The 68 questions in the session's GP-choices list: 61 builder choices, 1 from the final fixes, 6 seen on the final
    screenshots (Home still titled "Dashboard" with formula text; the phone's alert badge over the page above the bar;
    UTC vs India time on a mill card's "last saved"; "with no one signed in" on Standard rates; Right cost's toolbar
    wrapping and its phone tabs cut). GP's first pass (10 Dec) ticked whole groups without having seen the build; ask
    again with the live site open. They are copied in docs/QUESTIONS_FOR_GP.md, "IA v3 builder choices".
  - Azure "Always on" (the 7 AM message needs it) and GP's iPhone test (home-screen app > Notifications > Turn on > Send
    a test).
- **Check lessons from PR 83:** never compare with a fixed figure such as 177.16 in a check that shares its database
  with others (an older check sets the made-up Overhead to 7 %): compare with the server's own live figure. Text widths
  differ a point or two between GitHub's runner and this container: leave room or let the word show whole.
- **Open for GP (ask one topic at a time):**
  1. A mill break-up saved before 9 Dec with a figure on the old "Finishing shrinkage" line no longer shows it: keep, or
     put it under "Process wastage"?
  2. Right cost's "Losses Rs/m" column is now "Process wastage Rs/m"; saved views using the old column lose it: OK?
  3. Print share strip: with a volume discount, the strip widths and the legend % don't quite agree: fix?
  4. GP's queued Create cost improvements (ask before each): quote vs should-cost line by line; a sensitivity line
     (Rs 10/kg yarn = Rs X/m; Rs 0.05/pick = Rs Y/m); a GSM warning above 5% off the spec sheet; Download Excel with live
     formulas; a method-change log page.
  5. The PR 74 questions above.
  6. Which page GP rebuilds next (docs/PAGES.md).

## Dec 11-13 job (spec docs/specs/dec11.md, parts A-L)

- **Merged and live:**
  - Part A (GP's standing instructions in CLAUDE.md): PR 87.
  - Stage 1, the rate sheets (parts D, E, F, G: one Save writes one rate version): PR 88 (5dcd0c0). Live 12 Dec.
  - Notes: PR 84 (10 Dec docs) and PR 89 (Dec 11-12 notes, the "split work" rule in CLAUDE.md section 8).
  - Stage 3, yarn prices (part K) and no finishing shrinkage on the warp (part L): PR 90 (596b451). Live 12 Dec: build
    596b451, deep_health ok, recent errors 0. Made-up Qlty-1 173.30; on GP's rates expected 174.36: GP to
    confirm on the live site.
  - Stage 2, look step 1 (Web Awesome + AG Grid loaded after idle), Purchases' Order group (J4, J9-J13), Right cost per
    person and Bulk upload (parts H, I): PR 91 (200dd7c). Live 12 Dec: build 200dd7c, migration 180_line_owner.sql
    applied (31 applied, newest 180), deep_health ok, recent errors 0.
  - Stage 4, the table step (AG Grid inside the one table, columns fitted to content): PR 92 (625c51c), merged 13 Dec
    on GP's OK with the choices below. Cold review: 2 serious (stale row/cell highlight after a redraw; List view cut
    the verdict), fixed; confirm review: nothing serious; its minors fixed. The 6,000-row list draws in 3.7-4.2 s
    (limit 4.5 s: thin margin). CI's server suite failed once on Uploads H12 (a job stopped halfway, then resumed) at
    19:53 UTC and passed on the next run; the check now says which part differs if it fails again.
- **Stage 4's choices (GP said OK, 13 Dec 2026):** words columns capped at 240 px with "…" (figures never); Verdict 132 px on
  two lines; only Right cost's Fabric/Description column gives way to 160 px, other wide tables scroll sideways;
  Suppliers' band column never capped; dragged widths kept per list, Reset to default on every list; a long list shows
  24 rows first, then the rest; phones keep cards; printing shows every row; while "Unsaved changes" asks, the address
  bar shows the page picked and Stay puts it back.
- **The other pages in the new look (13 Dec 2026, GP: 5 page tracks in 3 stages + a 6th track of fixes):** a live
  page-by-page review first (Claude Doc https://claude.ai/artifact/6tpsCsVsqAJvBEzpizxxjz, which also holds the
  builders' choices and the goldfish packages). Stage 1, Home, Market prices and the fixes on pages already in the new
  look (cut figures, names not e-mails, no inner scroll bars, phone tab rows): PR 95, live 13 Dec. Stage 2, Right cost's
  and Purchases' other pages: PR 96, live 13 Dec (build 09:42 UTC, deep_health ok, 0 errors). Stage 3, admin pages,
  Users and roles, Mill cost sheets, Create cost checks, Claude connections: the next PR, merged only on GP's word.
  Each track had a builder and a cold review; serious findings fixed (a cleared FX source saved under a real one;
  Web Awesome boxes without a name for screen readers; the supplier page counting rupees per question).
  Fixed on the way: main's red browser 5/6 (Right cost threw away an open Columns panel on a redraw) and a racy phone
  search check (`search_cards`).
- **Elephant-goldfish look review (13 Dec 2026, made-up data):** findings grouped into packages A-E in the review doc,
  A numbers that disagree, B page titles and frame, C names not e-mails everywhere, D phone inputs and tap targets, E a
  fabric's page on a phone. B, D+E and C are live (13 Dec, PRs 100, 101, 102, one PR per package, each built, cold-reviewed
  and merged on GP's word); the small follow-up (Home wording, Mill rate card's tab title, AG Grid's headings) is PR 103.
  **A waits: GP reviews its logic first.** GP's answers (13 Dec): touch tablets get 16 px boxes too; a Buyer may keep
  seeing who changed a plan row's history.
- **Loading race still seen (13 Dec, after PR 97):** local check runs hit "Cannot destructure property 'h'" / "RP_RC is
  not defined" / "window.RP_PUR undefined" on first load now and then (a page script running before the shared one);
  on GitHub once in D+E's first run. Worth its own fix.
- **Speed check margin:** "6,000 rows within" passed at 2.5-2.9 s on GitHub and failed once at 4.6 s (limit 4.5 s).
- **Known, not fixed (older):** a Right cost cell edit closed with Enter throws "node to be removed is no longer a
  child" (blur fires twice). A check's browser-block filter can pick 2-supplier without the 2-calc section it needs.
- **"Loading RightPrice…" that stayed (fixed 13 Dec 2026, PR 97):** a new service worker took over mid-load (skipWaiting)
  and cut the page's scripts; reproduced locally, skipWaiting removed. A failed or late start now shows "RightPrice did not
  finish loading." with Reload (60 s limit, no automatic retry; GP kept these choices, 13 Dec). A new worker now waits until
  the app's tabs are closed. The two earlier stalls in checks most likely had the same cause (not proven).
- **Checks made steady (12 Dec):** the toast check waits for Web Awesome before freezing the clock; the offline check
  waits for the browser's own offline event; Uploads' "newest first" compares in India time.
- **Branches:** every local branch was pushed to GitHub on 13 Dec (the dec11-* tracks, dec11-integration, the old
  claude/peaceful-gates-22pf80-* and worktree-agent-* branches). They are records only; main holds the merged work.
- **Migrations:** 180 is used; the next free number is 190.
- **Waiting on GP (ask these first in a new chat):**
  1. The live check of stages 2, 3 and 4: Qlty-1 on GP's rates reads Rs 203.47 (version 22); Right cost shows
     only GP's own lines; Order group; Bulk upload says why a line is not added; a rate sheet asks Stay / Discard /
     Save on leaving; tables fit their content on Right cost, Order, Suppliers, Yarn prices, Freight, Uploads.
  2. Package A (numbers that disagree) after GP reviews its logic; the old Qlty-1 line with no inputs (remove it and
     cost again); the pages still showing e-mails that package C listed (cost checks, rates settings, blends, dated
     rates, Our mills' prices, Order types, Fab group merges, What-if readings, a fabric's page).
  3. The iPhone notification test; the meeting sheet; the 68 IA v3 questions (docs, PR 84).
  4. One test restore of the backup (CLAUDE.md sections 9 and 11). The second Admin is done (GP, 13 Dec).
  5. PROGRESS.md "Open decisions for GP".

## GP's cost table (14 Dec 2026, branch rc14-tables, stage 2; not merged)

`cost_table.py` holds the cost table's tables, the seven weave types and the rules; `cost_table.apply` brings a rate master
onto it once (masters.up_to_date, one rate version; in it Class_Defaults' rows move to the weave types with the same figures,
GP 14 Dec 2026: Twill to Oxford, twill up to 4; Dobby/Matt to both dobby lines; a clash keeps the first row) and a mill card
holding figures on a replaced table or an old weave group's Class_Defaults row is moved once
(`rules/mill_cards.py`; GP's list of what was dropped: `python -c "from rules import mill_cards; print(mill_cards.cost_table_moves_text())"`
with DATABASE_URL set, read-only). Checks: `checks/cost_table_checks.py` (run by check_engine.py). The Excel check of the 74
rows (C6) is a script kept outside the repo: GP's figures never enter it.

## Next work

The ranked to-do list is in PROGRESS.md ("To-do, ranked"). Take the top item, one at a time; GP sets the order.

Notes the to-do items need:
- **Yarn prices by month (14 Dec 2026).** There is one yarn list with a price for each month (dated rates). Today's rates are the latest month with prices. A blank price is Rs 1 (a placeholder, so Ask break-up). A costing run adds an unknown yarn at Rs 1. Similar names are separated by ";". GP's choices: December 2026 was filled once at deploy from the yarn list, and typed or uploaded prices are firm. Rules in rules/yarn_prices.py; the page is web/pages/yarn.js.
- **Market file.** Live reads `inputs/Yarn_Inteliigence_Master.xlsx` only when an admin asks (Market prices > Yarn prices "See
  what it holds" / Load, the yarn data source "market_file", or their assistant tools), never at startup or for a forecast
  or yarn-data page; those read the database. The code's copy is made up and refused as data (409), so a new load needs
  GP's real file in `/home/rightprice-data/inputs/` (found at each load: no restart). The spinner the dated rates surely
  match is data (`rules/dated.sure_spinner`), never a name in the code. The code's rate master is written only into a
  database with no rate version (`store.begin_rates`).
- **Zip guard:** the purchase-year upload reader needs its own, ratio only (a year's file can open up past 60 MB).
- **Rates at startup:** the rate master is still brought up to date, and a version saved, on the first read after a code
  upgrade (`masters._add_missing_tables` via `up_to_date`). Move that to startup so no GET ever saves.
- A runbook is optional; GP deferred it.

## How this session worked (keep doing it)

**Tracks.** Each piece of work is a track:
- a builder agent in its own worktree, on branch `claude/sleepy-dirac-dknzrp-<track>` from `origin/main`;
- then a fresh cold reviewer who reads only the diff;
- fixes go back to the same builder, rounds repeat until the reviewer finds nothing serious;
- a draft PR is opened, then it is merged on a green CI `checks` job.

Every round so far found real bugs, such as wrong-mill writes, NaN through guards, and an unaudited rates version. Do not
skip the review.

**Merge.** Use `gh api` REST only (no GraphQL, no `gh pr`).
- Mark the PR ready: `gh api -X POST repos/gnanaprakash-dev108/rightprice/pulls/N/ccr/ready_for_review`.
- Squash-merge, pinning the head commit: `gh api -X PUT .../pulls/N/merge -f merge_method=squash -f sha=<head>`.
- Check runs: `gh api .../commits/<sha>/check-runs`.

**Confirm the deploy.** After the "Build and deploy" run is green:
- `/mcp/health` shows the new `code` time and the tool count;
- the assistant's `deep_health` shows the migrations applied and the errors.

Right after a deploy the old instance may answer for a minute or two, so check again before concluding anything is broken.

**Migrations.** Additive only. Used so far: 020-025 (F2), 030-031 (F0), 040 (Blends), 060 (F2.5). Next free range: 070+.

**Parts plug-in** (docs/adr/0017):
- A new feature is a module with `install`, a `parts.Router` and `tools`.
- It is wired with one line each in server.py, mcp_server.py and check_server.py.
- Every route gets a pinned assistant tool in check_server's `PINNED`, or a `NOT_MIRRORED` entry with a reason.

**CI.** `.github/workflows/checks.yml` runs lint, the server suite in four groups (the yarn forecast's checks in a job of
their own since 10 Dec 2026) and the browser checks in six shards (4 Dec 2026; a run of a few blocks uses up to three).
- Isolation (10 Dec 2026): the suite's parts share one database. A part that changes the made-up rates on purpose is listed
  in `RATES_PUT_BACK` (check_server's parts, check_browser's sections) and has them put back when it ends; after every part (check_server) and every section
  (check_browser) Qlty-1 must cost what it did before, or the check names the part that leaked. Compare with `/api/cost`'s
  figure (`qlty1_now`), never with 177.16; the one fixed copy, `checks/fixtures/made_up.py` `QLTY1`, is for golden checks
  on a fresh database only.
- Waits (10 Dec 2026): wait for a condition (`wait_for_selector`, `wait_for_function`, check_browser's `until` and
  `settle`), or move the page's clock (`page.clock.install()` then `fast_forward`) for a timer, never a fixed second.
- The six shards are a fixed table, `SHARDS` in check_browser.py; `tools/blocks_check.py` fails unless they hold every
  section exactly once. A new browser section goes in `SECTIONS`, `CHECK_TAGS`, `DEALT_LAST` (for the runs of a few
  blocks, dealt by time) and the shortest shard of `SHARDS`.
- Some sections depend on what an earlier one in their shard did: "2-supplier" needs "2-calc" (once "2-bulk") first, and
  "2-packageb" must not come after "1", "2-calc" or "2-prices". `SHARDS` keeps both; keep them when you move a section.
- A page's checks run for that page (7 Dec 2026): a pull request that changes a check file of `checks/` runs the blocks
  of the parts that call it (worked out by `tools/blocks_check.py`; `--plan FILE` shows it). A new check file must be
  called in a part, or blocks_check fails. Fixtures, the harness and `SHARDS` still run everything.
- Packages (7 Dec 2026): every job installs `requirements-ci.lock` with uv, from a cache. After changing
  `requirements.txt` or `requirements-ci.in`, run `python tools/blocks_check.py --lock` and commit the lock; blocks_check
  fails until you do. Playwright's version is pinned in `requirements-ci.in` and the image tag in checks.yml: change both.

**Deploy.** Since 4 Dec 2026 GitHub builds the packages (antenv, in the App Service's own Python image) once the app setting
`SCM_DO_BUILD_DURING_DEPLOYMENT` is false; while it is true Azure builds them as before. docs/AZURE_DEPLOY.md, "How a
deploy works".

**Local setup.**
- Python: `/home/user/.venv311/bin/python`. Install packages with `VIRTUAL_ENV=/home/user/.venv311 uv pip install X`.
- PostgreSQL: on port 54329. The command to start it after a container restart is in PROGRESS.md.
- Lint: `uvx ruff check .`.
- Checks:
  - `check_engine.py`;
  - `tools/blocks_check.py`;
  - `check_server.py` (about 9 minutes);
  - `check_browser.py` with `RIGHTPRICE_CHECK_SHARD=i/3`, run one at a time.

  Set `RIGHTPRICE_TEST_DATABASE_URL=postgresql://postgres@127.0.0.1:54329/postgres` for check_server and check_browser.

**Live assistant access.** The `/mcp` token is a network secret of the cloud environment "rightprice". Plain HTTPS calls
to `/mcp` are authenticated by the proxy. The site's pages are behind Microsoft sign-in, which the build session cannot
pass: ask GP to confirm screens by eye.

## Gotchas met this session

- **Azure's pip resolver can fail** with ResolutionTooDeep and leave the old code live. The OpenTelemetry packages are
  pinned in requirements.txt for this reason. Test a dependency change with a fresh venv and pip before merging.
- **A 5-hour usage limit or a container restart stops all agents.** Resume them with SendMessage; their worktrees and
  commits survive. Restart PostgreSQL afterwards.
- **Don't kill other agents' processes** (pkill on check scripts), and don't commit a builder's in-progress work.
- **The stop hook flags uncommitted changes in builders' worktrees.** That is their work in progress, not yours to commit.
