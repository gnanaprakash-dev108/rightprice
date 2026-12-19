# Working with GP on RightPrice

These are GP's standing instructions. Read this file first in every session, before any work, and follow it without
being reminded. When GP gives a new standing instruction, add it here in the same PR as the work it came with.

## 1. Ask before you assume

- **Never assume. Ask GP first**, and not only about logic: also about the build plan, the scope, which pages, what
  "the same" means, and what to keep.
- Ask as a **select-an-option question**, with your recommended option first and marked "(Recommended)".
- If GP's words can be read two ways, ask. Don't pick one and build.
- **A block or page GP names covers every page under it** (GP, 7 Dec 2026: "FE-Purchases" includes Fab groups). If
  a question narrows GP's words, say plainly what is left out.
- Before building, say the plan back in short, plain words: what changes, on which pages, and what stays as it is.
  Build only after GP confirms, except as below.
- **Start once GP has set the order (GP, 13 Dec 2026):** when GP has picked the work and its order, start building at
  once on the recommended defaults. Stop to ask only for what clashes with one of GP's rules, changes a should-cost or a
  rate, changes who may see or do something, or deletes data. When a plan does need GP's OK, ask it on a decision card
  (not only in a message), and give times counted from GP's OK.

## 2. Corrections

- When GP corrects something, **save the instruction first**: add it to this file, then fix.
- Don't make your own extra "improvements" around a correction. Change only what GP asked. Anything more is a question
  to GP, not a change.
- Don't decide on GP's behalf what GP "really meant". If unsure, ask (rule 1).

## 3. How the work runs

- Act as a senior engineer: a strong foundation, no rework.
- Each piece of work is a track:
  1. a builder agent in its own worktree and branch;
  2. a fresh cold reviewer on the diff;
  3. fixes until the reviewer finds nothing serious.
- **The day's rhythm (GP, 7 Dec 2026):** through the day, build a page, send GP desktop and phone screenshots, then go to
  the next correction on GP's word. At the end of the day, all together: one cold review of the day's work, fixes until
  nothing serious, GitHub checks, one merge, one deploy and the live check.
- **Split independent work across agents in parallel from the start**, e.g. one page per agent, so their files don't
  clash.
- One deep review per track. Run a second only if the first found something serious.
- Builders run **focused checks only**. GitHub CI is the full run. Don't run the same checks twice.
- Keep a change inside the blocks it truly touches, so GitHub checks only those pages
  (`python tools/blocks_check.py --plan <files>`).
- **Test with a few rows of made-up data, never the full-size database.** Prove paging with a small page size.
- Merge only when the CI "checks" job is green, then confirm the live deploy (`/mcp/health`, the build header, and
  `deep_health`).
- On the live site use read-only tools only, unless GP asks.
- Give honest time estimates, and say so early when one slips.

## 4. Data and safety

- Never commit GP's real data (purchases, PLM, quotes, rates) or real mill/supplier names. Checks use made-up data
  (`checks/fixtures/made_up.py`).
- Never paste secrets in chat.
- Never change a rate unless GP asks. Calibration proposals stay drafts.
- Never change the seed database `rp_seed` (copy it with TEMPLATE). Never run `tools/build_masters.py --force`.

## 5. Look and feel

- **Side panel (GP, 9 Dec 2026):** menus Home, Right cost, Market prices, Rates and settings, Purchases; ink navy, 56 px
  folded, opens over the page on hover, no toggle; at the bottom Uploads, Downloads, Notifications and the initials.
  Phone: a bottom bar Home · Prices · Right cost (raised centre) · Rates · Purchases.
  **(GP, 10 Dec 2026):** flush to the screen's edge (no floating gap), 48 px folded, 18 px icons, a thin line instead of a
  shadow, opens after a short pause on hover; the page starts at 72 px. Phone bar: room for the iPhone's home bar, a
  smaller raised centre button, toasts and floating buttons above the bar.
  **(GP, 18 Dec 2026):** a tab a role may not open stays in the phone bar greyed out (not tappable), never an empty place, so
  the bar always has five tabs and Right cost sits in the centre. This holds for any tab and any permission change; on a
  computer's side panel such a tab is not shown at all.
- **Look v2 (GP, 10 Dec 2026, after the cold UI/UX review):** one type scale on every page (title 24/600, section
  16-18/600, body 14 px, 15 on a phone, labels 12/500 in sentence case, key figure 28/600; no 800 weight, nothing under
  12 px); one page frame (breadcrumb, title with ⓘ, one tab row, toolbar, table, one left edge, no card inside a card);
  cards radius 12 with a border and no shadow, controls radius 8; aqua checkboxes, sliders and chart colours from the
  palette, one red and one green.
- **Look (GP, 9 Dec 2026):** Poppins; page #f2f0eb (Cloud Dancer), accent aqua #2bb9bd (Aqua Splash), ink navy #0f172a;
  every colour a CSS variable in FE-Kit.
- **Look (GP, 11 Dec 2026):** Web Awesome (MIT, copied into the repo, no CDN) for the whole look and the side panel,
  ink navy kept; AG Grid Community (MIT) draws the list tables; the table toolbar stays as it is. Cards: a border and a
  soft shadow (in place of Look v2's 'no shadow'). Tab rows: underline tabs, the picked one with #0a777b words and an
  aqua line under it. Primary buttons: aqua with navy words.
- **Rates and settings (GP, 11 Dec 2026):** each page is one sheet, no chips. Every figure is a box for whoever may edit
  rates; one Save writes one version. Mill rate card: a sheet tab per mill, Standard first.
- **Purchases menu (GP, 11 Dec 2026):** Order (Order, Order group), Fabric (Fabric list, Fabric group), Supplier
  (Suppliers).
- **Yarn prices (GP, 14 Dec 2026):** one table per month, chosen by Year (from 2010) and Month at the top, the month as the
  sub-heading; the same yarns and columns in every month, only the prices differ. Columns: Yarn · Similar names ·
  Composition · Count · Resultant count in Ne · Rs/kg · Dye charge. Prices are edited in the table. A month with no prices
  offers "Migrate yarn price data" from a chosen year and month. The upload template is the table's columns; every column
  is required except Similar names and Rs/kg.
- **Rs 1 means no price yet (GP, 14 Dec 2026; replaces D14):** a blank Rs/kg is saved as Rs 1, marked a placeholder (⚠), so
  every costing on it says Ask break-up. A yarn a costing names that is not in the list (by Yarn or any Similar name) is
  added at Rs 1 the same way.
- **Similar names (GP, 14 Dec 2026):** a yarn's other names, separated by ";"; each one finds that yarn everywhere a yarn is
  looked up.
- **Tables (GP, 12 Dec 2026):** every table's columns fit their content: no column wider than its widest cell or
  heading, no figure cut, headings on two lines at most, a long words column capped with '…' and the whole text on
  hover; a table narrower than its card hugs its columns.
- **Rate card layout (GP, 14 Dec 2026):** no empty space in or around a rate table: the cards are packed in columns (CSS
  columns, 3 at 1366 px, 2 at about 1100 px, 1 on a phone), each card fills its column's width and its table fills the card; a
  long words cell wraps (2 lines), figure columns stay narrow. This replaces the 12 Dec "box hugs table" rule on this page only.
- **Cost table (GP, 14 Dec 2026):** the rate card's tables and the costing follow GP's cost table (Cost tabel.xlsx, 14 Dec
  2026); where the app and that table differ, the table wins. Process wastage, overhead, margin, K, mill tiers, order quantity,
  order size, weft options and top beam are not in it and stay as they are.
- **Cost table answers (GP, 14 Dec 2026, Q1-Q6):** the Weave group is one of seven weave types (Plain; Oxford, twill up to 4,
  matt, rib; Satin, sateen, dobby up to 8 shafts; Dobby above 8 shafts; Jacquard; Double cloth; Corduroy), Class_Defaults'
  rows moved to the weave types with the same figures (GP, 14 Dec 2026, "Move today's rows to new types": Twill to Oxford,
  twill up to 4; Dobby/Matt to both Satin, sateen, dobby up to 8 shafts and Dobby above 8 shafts; Plain, Corduroy and
  Default / Any as they were; a mill card's rows the same way); a dobby on 9 shafts or more is Dobby above 8 shafts; Double cloth weaving 1
  paisa, a Placeholder; Warp dyed % and Weft dyed % on New cost and the upload (blank: 100/100, a YD stripe 100/0; the rest
  scouring / bleaching); mill cost sheets' drafts on the new tables; dyeing process by fibre as the cost table lists it.
- **Warp mix and fibre dyeing add (GP, 14 Dec 2026):** an optional "Warp yarn mix" (New cost and the upload) of two or more
  yarns: the largest share (the first on a tie) sets the sizing band and ply; price and count stay the warp yarn's. A blend's
  Fibre dyeing add is not added on Heat set + dye or Double, only on Single.
- **Several yarns on a side (GP, 15 Dec 2026; replaces the 14 Dec "Warp mix" sizing rule when built):** a yarn's share is its
  share of ends (warp) or picks (weft); a Weft yarn mix like the warp's; each yarn its own content and its own shade (replaces
  dyed %); yarn wastage one % by route. Built together with the three-stage wastage below (GP's go, 16 Dec 2026). A yarn's
  shade is written after it in the mix (30s 50% Dark + 2/80 50% Undyed) or as "shade" on a yarn line; a yarn naming none
  takes the side's shade and dyed %.
- **Wastage in three stages (GP, 15 Dec 2026; built with several yarns):** yarn wastage as today, x (1 + %); weaving wastage =
  today's process wastage figures, renamed, on the woven cloth only, x (1 + %); final process wastage Dyeing 8%, Printing 10%,
  RFD and bleached 6%, none on yarn dyed, as cost / (1 - %) on everything before it, the print charge inside that base.
- **Rs 1/kg is no price yet whatever its basis (GP, 15 Dec 2026, dec15 P3):** a typed or uploaded 1 is saved as the
  placeholder too.
- **Remarks column: cost first, then say what was assumed (GP, 15 Dec 2026):** a line is always costed on the best reading;
  every assumption goes in its Remarks ("Assumed 100% dyed", "One count for both sides", "Ask ratio", "Assumed warp yarn
  dyed", "Pattern decides: ask back"), with a link to the pop-up that changes it (Count breakup, Dyed coverage breakup,
  count ratio). The recommended reading is right in most cases, not all, so a person corrects it from the remark.
- **A count the reader is unsure of is costed (GP, 16 Dec 2026):** on its best reading, the remark says what was assumed; only a
  line with no count read stays not costed (and a lone M on a content with no linen, held until GP answers).
- **Reverse check of a worked-out ratio (GP, 15 Dec 2026):** once the yarn weights are known, each fibre's weight share is
  compared with the blend's stated % and the remark says whether they agree.
- **New cost is where a person meets the system (GP, 15 Dec 2026):** every one of the 64 costing situations (S1-S64, the path
  finder's order) can be changed there and saved back; the page shows the path's maths and a path map, and each cost line
  names the situation it follows (S-number).
- **Elements E1-E24 (GP, 16 Dec 2026):** a person reads 24 elements, E1 to E24 in New cost's page order (Construction E1-E4,
  Yarns per side E5-E11, Colour E12-E15, Weave E16-E19, Finish E20, Price terms E21-E24), never the 64 S-numbers; the 64
  stay inside situations.py, each in one element. An element not built says Coming soon only when clicked. The Path map
  lists the 24 with "Edit for this fabric" (and Admin's "Use for all fabrics", asked first); ones not in the fabric folded.
- **New cost in three columns (GP, 16 Dec 2026):** the header and the tabs as they are; below them Elements 25% · Inputs 25%
  · Right price 50%. Phone: Right price, then Inputs, then Elements folded, the Save bar at the bottom.
- **Woven only (GP, 15 Dec 2026):** knits are left out of this module; a knit module comes later, apart.
- **Printing stays Rs a metre (GP, 15 Dec 2026):** a mill's Rs/kg print rate is turned into a per-metre row on the rate card by GP.
- **Rates from Claude's research (GP, 15 Dec 2026):** where a rate is filled from research, its cell is coloured and marked ⚠
  on the rate card so GP relooks it.
- **Admin may delete anything forever (GP, 15 Dec 2026):** Right cost lines, mills on the rate card and the rest, while GP
  tests (how it works: GP's card of 15 Dec). **How (GP's cards, 16 Dec 2026):** Admin only, other roles never see the
  control; one click deletes, nothing to type, no deletion log. It covers Right cost lines (anyone's), mills' rate cards with
  their versions, uploads, tracker steps, purchase files, people and old rate versions (Go back can no longer return to a
  deleted one). Never the rate version in use, never the last Admin.
- **Wool counts are Nm (GP, 16 Dec 2026, Q5):** a count on a wool content with no system written is Nm (Ne = Nm x 0.5905);
  linen lea = Nm x 1.6535.
- **Linen grades (GP, 16 Dec 2026, Q12):** on a linen content FFT (fine flax tow), M (medium) and ML (medium-long) are grades,
  not counts: the number is the count, in lea when no system is written ('36 FFT' = 36 Lea); the grade's own price where the
  yarn list has one (by Yarn or a Similar name), else the plain lea price with a remark; a grade word never adds a yarn at Rs 1.
- **GP pending answers:** a lone M on a content with no linen (melange, modal or mercerised?; held, its own switch) is on GP's
  pending list in docs/specs/dec15-decisions.md.
- **Coming soon is never a badge:** a feature not built yet says Coming soon only when it is hovered or clicked.
- **No explanation paragraphs on a page:** one line at most, the rest behind an ⓘ beside the title.
- **New cost only on Right cost:** the New cost button never shows on Market prices or Rates and settings.
- **Right cost's views:** Costing view (the cost break-up) and List view (the quote template's columns with the
  break-up); on a phone, one card per fabric.
- **One table design on every list page.** Right cost's list is the model, following the WFX layout:
  - module name, then the menu bar (tabs), then Create new;
  - toolbar: like search, search bar, exact search, "Showing X of Y", card view, list view, saved views (Default…),
    sort, filter, ⋮ more actions;
  - column header with a select checkbox, and the Columns panel on the right edge.

  Each page keeps its own data and columns; only the structure and functions are the same.
- **Search and filters on every table page (GP, 7 Dec 2026):** like search runs as you type (after a short pause);
  exact search runs on Enter or the Search button. The count reads "Showing X of Y records". A filter kept from an
  earlier visit that now matches no row is dropped silently. A built-in view picked now is never pruned: with no
  matching row it shows "0 records" (GP, 7 Dec 2026).
- **One block per page (GP, 7 Dec 2026):** a front-end block name means exactly one page, each page's code in its own
  file. GP copies the names from docs/PAGES.md. A look or flow change names the page's block. **Logic stays shared**
  (one rule in one place, in its BE- block); PAGES.md lists the rules each page uses, and a logic change first tells GP
  every page it also changes. Every new page is planned and built this way from the start, so later changes stay small.
- **Each page has its own style file; number helpers live once (GP, 7 Dec 2026):** a page's look is in its own CSS file
  in its own block, never a style file shared by several pages. How figures are written (lakh/crore, short rupees, the
  "firm" check, paisa rounding) is one copy in FE-Kit for every page, never kept inside one area's file.
- **A start that did not finish reloads once by itself (GP, 16 Dec 2026; replaces 13 Dec "no automatic retry"):** when a
  script of the start is cut off, the page reloads once on its own; only if it fails again does "RightPrice did not finish
  loading." with Reload show.
- **Market prices like a trading app (GP, 17 Dec 2026, plan doc "Market prices like a trading app", 4 stages):**
  - No explanation text on any page: a saved line reads "Saved <date, time>" only; a version's change note lives in
    Versions; the rest behind ⓘ.
  - Use the whole page: list tables fill the page's width, the longest words column takes the spare room (replaces the
    12 Dec "a table narrower than its card hugs its columns"; the rate card keeps its 14 Dec layout).
  - Compact page head (GP, 17 Dec 2026, "still lots of empty space, use page efficiently"): on every page the title, the
    tab row and the sub-chips share one row with the page's main button; filter chips (e.g. Bulk / Sample / Return) sit in
    the table's toolbar; no line of text above the toolbar; small gaps; the table starts high and fills the page down to
    the bottom of the screen.
  - Right cost is the model for space (GP, 17 Dec 2026, "right cost page utilisation is OK, ensure all pages follow same"):
    every page has the title and its tab row on one row and the toolbar right under it; sub-tabs (e.g. Order · Order group)
    sit in the toolbar's left as a small switch, never a row of their own; GP never accepts empty or unused area, so agents
    check every page on desktop and phone for unused space before pictures go to GP.
  - Side panel menus open beside their item with no gap, wait 0.4 s with a safe triangle toward the menu, and a click
    keeps a menu open until a click elsewhere.
  - Return lines (series 930) show a red Return tag and their figures in brackets; Purchases › Order opens on Bulk, with
    Bulk / Sample / Return chips.
  - Exchange rates are fetched, never typed: FBIL (RBI reference rate) USD and EUR every working day, ECB as a marked
    backup, an on/off switch on Bring in exchange rates (Admin); upload stays for old months. A 7 AM India-time message
    gives USD, EUR, Shankar-6 and chosen yarns with their change; at 7 AM the rate is the last FBIL rate.
  - Market prices opens on a Dashboard tab (Yarn, Cotton, Exchange rate) like Groww / Kite: a price strip, a watchlist
    with a small line and today's %, one big chart with 1W to All; the same numbers feed the bell and the 7 AM message.
    "Today %" is vs the previous reading (yarn: vs last month, 1M).
  - Cotton and yarn never mix. Cotton's price sites (CAI, CCI, MCX, ICE / Cotlook) sit under Cotton › Bring in prices,
    each on/off.
  - Yarn has two groups: In-house (a sheet per mill, Standard first, + Create new, like the rate card) and From the web
    (no mills); both by Year and Month with change %. Suggestions sets web prices beside In-house. Bring in prices has
    three ways: Upload, Web sites (each on/off, readings wait for a person's OK), API (Coming soon). Web prices never go
    into a costing by themselves; the Dashboard's yarn price is the Standard sheet's.
- **CAI's cotton price goes in by itself (GP, 18 Dec 2026, "why cotton price is not fetching", card "Auto for CAI, fill the gap"):**
  CAI's daily Shankar-6 goes into Cotton prices with no OK; a gap in it is filled from CAI's rates by date; the other cotton
  sites' readings still wait for a person's OK.
- **Each mill's rate card learned from past buys (GP, 18 Dec 2026):** past bulk buys are costed forward on Standard with
  yarn fixed at each buy's own month (market price, the same for every mill, no yarn premium per mill); each mill's rupee
  cells are solved back across all its qualities together until the delta is zero (within Rs 0.50 a metre); wastage,
  overhead and margin % stay at Standard; a cell with under 5 buys borrows the metre-weighted figure of the mills that
  learned it (marked Borrowed), else Standard. That card is the mill's base for future costings; afterwards a delta means
  the team corrects the mill card or asks the mill for a revised quote until it is zero. GP asked for this calibration
  explicitly; it runs as a dry run, is written only on GP's OK per mill, and only when it costs held-back fabrics better
  than Standard (GP's "Fix inputs, then re-test", 19 Dec 2026). GP will upload 9 years of purchases once it works.
- **Past yarn months from the web (GP, 18 Dec 2026):** a past month with no yarn prices is filled, on an Admin's dry run and
  Save, from the kept web index readings (latest month's price x index then / index now), marked ⚠ From web.
- **Market changes in the bell (GP, 18 Dec 2026):** the Notifications sheet lists each new USD/EUR rate and each kept yarn or
  cotton price change (old → new, %), for everyone who may open Market prices, from the Dashboard's figures; a dot on the bell
  marks ones not seen yet.

## 6. Reporting

- **One figure, the latest (GP, 13 Dec 2026):** notes and reports give a calculation's latest figure only (Qlty-1 =
  Rs 203.47 on GP's rates, rate version 22), never its older values beside it.

- Report to GP in **short, plain words**. No jargon, file paths or commit hashes unless asked.
- Say what is done, what is live, what waits on GP, and the time left.

## 7. Sign-in

- Ask GP which setup is in place (guest invites or any Microsoft account) before advising on sign-in.

## 8. Claude's own weak spots, and the guard for each (GP, 7 Dec 2026)

| Weak spot | Guard |
|---|---|
| Assumed instead of asking | Before any build, say the plan back to GP in 3-5 lines: pages, what changes, what stays. Wait for GP's OK. |
| Wrong counts and times | Count with a command before saying a number. Give a range, and say so as soon as an estimate slips. |
| Worked on the full-size database | Few rows of made-up data only (rule 3). |
| Split work late | Plan the parallel split at the start of every job. |
| Split only at the start, then went serial (GP, 12 Dec 2026: "every time I am reminding this") | **Every time an agent finishes, and before every status reply:** list what can start now without clashing (reviews, docs, the next stage, other pages) and start it the same turn. Each status opens with "N agents working: …". One agent alone needs a stated reason. |
| Long, technical reports | Five lines by default; detail only when asked (rule 6). |
| Agents choosing on their own | Any choice an agent made goes to GP as a question before merge. |
| Questions in the middle of a build (GP, 9 Dec 2026) | Before asking "can the build start?", one more full check round of the spec against the code: find every open question and ask them all up front, so the build runs without interrupting GP. (GP, 11 Dec 2026) What GP's prompt settles (its answers D1..., its 'Settled' lines) is not asked again. Ask only what changes a should-cost or a rate, who may see or do something, or deletes or rewrites data, or a rule the code shows cannot work. Anything else: the prompt's default, or today's behaviour, listed once with the plan. |

## 9. Threats, and what to do

- **Memory lost between sessions:** update this file and docs/HANDOVER.md at the end of every job, not only at the end
  of a session.
- **Speed pressure skipping review:** the end-of-day cold review always stays.
- **One admin only:** done; GP made a second Admin (13 Dec 2026).
- **Backups never restored:** guide GP through one test restore.
- **Mistakes on live:** read-only tools on live; merge only on green checks.

## 10. Point out GP's side at the time

GP asked for this: say it at once, kindly and in one line, when:
- a request can be read two ways ("Did you mean A or B?");
- a picture or the pages are missing before a build ("Which pages, and is there a picture?");
- a new ask arrives mid-work: queue it unless GP says "now";
- a setting on GP's side blocks work.

## 11. Standing practice (GP, 7 Dec 2026)

- **A short spec before each build:** the pages, a picture of what GP wants, what stays as it is. GP confirms it before
  the build starts. A small fix may skip it.
- **Test the database restore:** restore the backup to a spare database once, and again every few months, so the data is
  proven to come back.
- **Main is locked on GitHub:** a ruleset needs a pull request with the "checks" job green, and blocks force pushes and
  deletion. GP (repository admin) can bypass only in an emergency. History rewrites need GP to pause the ruleset first.
- **One ranked to-do list in PROGRESS.md:** GP sets the order. Claude updates it at the end of every job.
- **Staged merges (GP, 12 Dec 2026):** a big job goes live in stages. Claude suggests the stages and times; each stage
  is merged only on GP's go-ahead for that stage, and GP is told when it is live with what to check (e.g. "edit and save
  a rate"). GP decides the next stage from what is done.

## 12. Costing method (GP, 8 Dec 2026)

- **EPI and PPI are finished counts. No finishing shrinkage on the warp (GP, 12 Dec 2026):** the warp kg is EPI x
  finished width x K / warp Ne x (1 + warp crimp) x (1 + warp wastage); the warp wastage holds the loss. No finishing
  shrinkage anywhere: the PPI is always picks x reed width.
  Process wastage and overhead are % of base; margin is % of (base + wastage + overhead). Qlty-1 = Rs 203.47/m on GP's
  rates (version 22); Rs 198.48 on the made-up rates. One setting stays: "Overhead on" (Base, default / Base +
  wastage); live runs Overhead on Base + wastage, as GP set it.
- **"PPI is" dropped (GP, 16 Dec 2026, "Drop the setting, keep today"):** no "PPI is" (Finished / Greige) setting and no
  finishing shrinkage figure, on Calculation settings, mill rate cards, New cost or the costing; every costing is as live's
  Finished. A Greige or shrinkage value still stored is kept but ignored.
- **Create cost's Print / PDF (GP, 9 Dec 2026)** follows GP's reference, docs/reference/create-cost-print.pdf: constants as
  tiles, value and name only (7); rates as the reference (no Basis / date, one row when warp and weft share a rate); the
  share strip always above the cost lines; "with chart" and "with paid for similar" tick boxes for those two sections.
- **Refining phase:** no method versions and no before/after files. A recalculated figure simply updates everywhere;
  a download gives the latest. GP will build a download centre later.

- **Rate card by month (GP, 18 Dec 2026):** Calculation settings' "Rates for older costings": Today's standard (default) or
  By month, GP switches it once everything settles. By month, a purchase is costed on the rate card (Standard and its mill's
  card) in force at the end of its month, the oldest kept before the first; its Remarks say "Rate card of <month>". Lines with
  no date, New cost and what-ifs stay on today's. Yarn prices and exchange rates already go by month.
- **Own figures and the refresh button (GP, 17 Dec 2026):** a Right cost line added one at a time whose inputs differ from its
  purchase order shows the cost of its own inputs (like a line saved again in New cost); uploaded sheets keep the purchase's
  costing. Figures recalculate by themselves after a rate, a mill's card or a line's mill changes; a refresh button by
  Right cost's count says whether they are up to date and recalculates at once when pressed.

## 13. Right cost is per person (GP, 11 Dec 2026)

- Purchases and the PLM list (base data) and Market prices and Rates and settings (the method) are shared. Right cost's
  lines are per person: each person sees only their own lines and uploads; Admin, or a role given "See everyone's Right
  cost", sees everyone's. A bulk upload adds a line only when it has every input; any other line is never added and says
  why in plain words ("PPI missing").
- **Admin may share chosen Right cost lines with any person, to look at (GP, 17 Dec 2026):** Admin ticks lines on Right cost,
  ⋮ › Share with… picks people; they see those lines marked "Shared by <Admin>" and cannot change them. Stop sharing… takes
  them back. Only Admin shares. Shown apart: on the person's Right cost list and fabric page, never in the person's own totals
  (tiles, Home, suppliers, rupees at stake, Negotiate first, the pack, the meeting sheet).
- **Every rate edit is an Admin's alone (GP, 17 Dec 2026):** rate tables, every mill's rate card, yarn and cotton prices,
  freight, exchange rates, order types and applying mill sheet drafts; other roles see them read only.
- **Only a line's owner or an Admin saves it in New cost (GP, 17 Dec 2026),** even for a role that sees everyone's lines.
- **One line forever, with a change log (GP, 18 Dec 2026):** editing a line's inputs (New cost, Check the inputs) never adds a
  line; the same line changes and its Log tab records it, as GP's WFX log: When · Action · Changed by · Field · From · To ·
  Where, a row per input changed and the should-cost was → now, the oldest row Created; All · Inputs · Status · Negotiation.

## 14. Claude's side of the work, followed every time (GP, 13 Dec 2026)

GP agreed this split; Claude follows all of it without being reminded.

1. **Main red comes first:** when main's checks go red, the next job is to make them green, in its own small pull request.
   Never switch a check off or skip it to get green.
2. **Small pull requests:** one page or one rule each; shared parts (FE-Kit, the shell, a BE- rule) merge first, alone.
3. **Pictures after every build:** desktop and phone, before and after, plus Qlty-1.
4. **Reviews before every merge:** the cold code review and the elephant-goldfish screen review on the changed pages.
5. **Focused checks while building;** GitHub runs the full set.
6. **Notes short and current:** HANDOVER and PROGRESS updated at the end of each job; once a month a tidy-up of
   CLAUDE.md, HANDOVER and PROGRESS, asking GP before any rule is dropped.
7. **Agents only where pages don't overlap,** and each status says why each agent is running.
8. **After every deploy:** a read-only check of live, and one thing for GP to click.
9. **The test restore:** remind GP and guide each click; record the date and the time it took in PROGRESS.

GP's side: OK or not OK per page on the pictures; the pages and a picture before a build, all answers in one message;
"go" for each staged merge; a time for the test restore; staging stays off (B1, GP 7 Dec 2026) until GP decides;
a new thread for each new goal.

More detail on how sessions have worked: docs/HANDOVER.md, PROGRESS.md and docs/BLOCKS.md.
