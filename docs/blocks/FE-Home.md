# FE-Home: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-home). Home (`#dashboard`): the Dashboard, with the money row and Negotiate first. Was FE-Dashboard until 7 Dec 2026; its history before that is below.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Phone: tighter head, Price change on one line (18 Dec 2026, branch claude/project-thread-8h80mm; GP's OK of 18 Dec 2026; not merged)

On a phone Money at stake starts straight under the title and its tiles close under its heading (`home-money.css`); If yarn prices
move keeps −20% · slider · +20% · number · % on one line (`dashboard.css`), at 360 px too.

## No explanation text (17 Dec 2026, branch claude/project-thread-a0atyo; GP's 17 Dec 2026 plan "Market prices like a trading app", stage 1; not merged)

Each card's line under its heading (Mills against their own band, If yarn prices move, the quote alerts, panels 1-5, Won in negotiation, Ask before you negotiate, and Home money's lists) is behind an ⓘ beside its heading (RP.kit.cardHead); the freight basis, when set, is in the page's ⓘ (a warning when not set); Ask before you negotiate opens with every answer folded. The page's one line stays.

## GP's cost table, stage 2 (14 Dec 2026, branch rc14-tables; FE-Rates-Ratecard brief parts T, M; GP's answers Q1-Q6; not merged)

The dashboard's line on charges names the normal and discharge print and corduroy pile cutting (no dobby shafts figures).

## Titled Home (13 Dec 2026, branch look14-b, look review package B; not merged)

- GP: Home's page read "Dashboard"; it is titled "Home", as its menu (the section's title and tab in FE-Shell's
  CONFIG.sections; `RP.page("dashboard")`'s title here). The address stays `#dashboard`.

## The cold review's fixes (13 Dec 2026, branch claude/project-thread-uk0rgw, stage 1; the cold review of stage 1; not merged)

- Negotiate first on a computer: the rows' Mill: and Right cost: labels are visually hidden (held in their line), no longer display:none, so a screen reader hears them; the column names stay hidden from it. The look unchanged.

Checked: check_browser home_money (the labels kept, no second scroll).

## New look, track 1: Home after the live review (13 Dec 2026, branch look13-track1-home; GP approved the build; not merged)

What the live review of 13 Dec 2026 found on Home, look and layout only (no figure changed):
- No sideways scroll at 1366 px: panel 1's table (its headers stay in view, so it has no scroll box of its own) was 1,395 px
  wide and pushed the page's own box sideways. Its column names, and panel 5's, now wrap at their words
  (`web/pages/dashboard.css`), so each column is as wide as its figures.
- Money at stake: its second line ("Bulk orders in rupees a metre, ...") and its "How this is worked out" are behind an ⓘ
  beside its heading; Negotiate first's fold likewise. The page keeps its one line under the title.
- The money tiles: each is its key figure (28/600) and one short line; what else the tile said (the unsure rupees, the Push
  only on should-cost, the metres, the period) is in its hover and behind an ⓘ in its top-right corner (a phone has no
  hover), with the tile's line and how it is worked out. Same figures, same words.
- Negotiate first: one line a purchase in columns on a computer (Fabric, Mill, Paid and against, Right cost, Above the
  range, the two buttons) under their names; the fabric's words and the mill's name capped with "…", the whole text in the
  hover. A narrow computer and a phone: each row a card as before (the code beside its figure, "label: value" lines). Same
  rows, same order, same buttons; the buttons are Web Awesome's (wa-button, small, outlined).
- Phone: the tiles' ⓘ sits in their corner without widening the page; shorter tiles.
Checked: checks/home_money_browser.py (a new check: nothing sideways at 1366, a tile's ⓘ, Negotiate first in columns; the
fold check now reads Money at stake's ⓘ), check_browser sections 1, 2-calc, 2-supplier, package_d, phones, package_e, p2, speed.

## Yarn prices in GP's yarn list format; a yarn with no price yet (12 Dec 2026, GP, part K; track 6, branch dec11-t6-yarn; not merged)

Part K: a yarn with no price yet reads "no price yet" in the Home yarn list (`web/pages/dashboard.js`).

## Look v2, step 1: the money tiles' figures on the key figure (10 Dec 2026, branch look-step1; GP's "Look v2" in CLAUDE.md rule 5; not merged)

`web/pages/home-money.css`: a tile's figure takes FE-Kit's key figure (`--rp-fs-key`: 28/34 at 600, `clamp(22px, 7vw, 28px)`
so it is not cut on an iPhone SE; was 26 px at 800), and the tile's foot line and a phone's column names FE-Kit's caption
(12 px; were 11.5 and 11 px). Nothing else on Home changed here (step 2 does the page). Checked: check_browser's side panel
check (no 800 weight, nothing under 12 px on Home).

## Look v2, step 2, group "home" (10 Dec 2026, branch look-g1 from claude/look-1796912143; GP approved after the cold UI/UX review; not merged)

One line under the title (79 characters); the lead in full and the method behind the ⓘ beside the title (`ctx.info`), so
"How this is worked out" no longer shows twice (page and Money at stake; seen on an iPad). The money tiles sit on the page
and the list behind a tile is its own card (no card inside a card); each tile's formula caption is its tooltip and is in
Money at stake's fold, never on the tile. Below 360 px one tile a row (an iPhone SE cut "Rs 15.17 lak"). Negotiate first's
rows: the key figure top-right (on a phone too), the two prose lines now short "label: value" lines (Mill, Paid, Against,
Right cost: the same facts, no new figure). Second sentences of panel leads and the footnotes under panels 1 and 3, the
alerts and panel 5 moved into each panel's "How this is worked out". The questions of panel 4 are lines of its card, not
boxes. Type: no 800, no half-pixel or sub-12 px sizes; labels 12/500, the key figure 28/600. Checked: check_browser package
D (the Dashboard's line and its ⓘ, on a computer and an iPhone SE), checks/home_money_browser.py (the tooltip, the figure
top-right on an iPhone 13, one tile a row on an iPhone SE).

## Track 5, lighter pages: fewer looks, gzip, files kept a year (10 Dec 2026, improvement round, branch of track 5; GP: build without asking; not merged)

Home no longer asks for the quote alerts itself every 30 s: it shows the shell's answer (`RP.shell.alerts()`, the
same ask as the rail's count) and repaints on the shell's event "rp-alerts" when it changes (`web/pages/dashboard.js`). It
also no longer gets the whole costings list every 8 s while they are worked out (FE-Shell). Checked: checks/speed_browser.py
(Home: /api/alerts once and /api/costs once in 20 s), section home_money.

## IA v3 part E, Rates and settings (9 Dec 2026, branch claude/peaceful-gates-22pf80-t3-rates; GP's spec docs/specs/ia-v3.md part E and the check round's answers; not merged)

The Dashboard's "Freight charges" link (when freight is not set) shows with page:rates, and is named after the page's new name (IA v3 E4, E7).

## One block per page (7 Dec 2026, branch split-rc; GP's decision "one block per page"; not merged)

GP: each page its own front-end block, its code moved as is. FE-Dashboard is renamed FE-Home (the page `#dashboard`); its files are unchanged (`dashboard.js`, `dashboard.css`, `home-money.js`, `home-money.css`). Nothing a person sees or does changed.

## Repo clean-up (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "Repo clean-up"; not merged)

GP: no real supplier or mill name, vendor number or business figure stays in the repository, so that a later history rewrite can scrub old commits with one fixed list; real mill names were replaced by made-up ones ("MU ...") throughout. `web/pages/dashboard.js`: the three rate-card answers are built from the card the server sends (no figure or mill
written in the page; the worked base-price example went). Checked: check_browser dashboard sections.

## Part P1, the cold review of PR 68 (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "P1"; not merged)

`web/pages/dashboard.js`: the quote alerts' money sentence and its caveats come from the reconciled totals ("N current quotes (M without metres, not in the Rs)", the older quotes and the blends on rates not confirmed in no figure), no longer from the alerts' own counts.
Checked: by reading; check_browser p1.

## Part P1, figures a buyer can trust in a meeting (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "P1"; not merged)

Home's quote-alert money sentence is Right cost's own figure (`totals` of `/api/alerts`).
Checked: check_server's new part p1 (19 checks) and the parts of BE-NegoDesk (calculator, walkaway, meeting, quote_history, club, p1, with stage2, brain, costsheets) and BE-Engine (saved, list, brief, blends, p2 ...), the suite only; its assistant part (BE-Assistant); check_browser's new section p1 (desktop and iPhone 13), and f25 and p2; check_engine; tools/blocks_check.py; ruff. The one mismatch in the BE-NegoDesk run (the brain's Fab library download, run without the library part) is the same on origin/main.

## Part P2, the review of 3394deb (4 Dec 2026, PR 62, branch claude/sleepy-dirac-dknzrp-p2; not merged)

The mills' band card (and the firm rupees by supplier in What to ask) stop asking for /api/suppliers once Home is left (they asked every 3 s for up to 3 minutes). Checked: check_browser section p2 (the suppliers' answer held "not ready": asked again on Home, nothing after another page opened).

## Part P2, the gap study's rows 7 to 16 (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-p2; not merged)

Home has a card "Mills against their own band": the five mills furthest above their own band as bars (`RP.kit.bandBar`), each with the rupees paid above range, and All mills (the Supplier list). The side panel is as it was. Checked: check_browser section p2.

## Part Home money (3 Dec 2026, branch claude/sleepy-dirac-dknzrp-home; GP's decision of 3 Dec 2026)

`web/pages/home-money.js` and `.css`: the first card on Home, "Money at stake": four tiles (Above the range, firm; Codes
above the range; Paid against should-cost; Every 1% on price), each with its one-line how (the full words on hover and
folded under the heading), pressed to show the list behind it under the tiles: Negotiate first (the ten with the most
rupees, See all; each row Open the brief, on the fabric's Negotiation tab, and Draft a message, the existing draft to the
mill, offered on the row of the mill most of the fabric was bought from), the codes, paid against should-cost by mill,
what was bought by mill. `dashboard.js` gets one line (it hands the card `getJSON("/api/home/money")`); the yarn card is
untouched. Desktop: four tiles in a row beside the side panel, as before; a phone: two by two, rows and tables as cards.

## Part F1, "the brain" (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-f1; GP's decisions of 1 Dec 2026)

Pilot results (`web/pages/pilot.js`, `#pilot`) retired; the Dashboard reads `ins.fit` (every purchase costed) and says the
freight basis.

No section of the old PROGRESS.md was about this block alone. Its history is in the sections listed below (they mention its files).

## Also in other notes and the history

Sections that mention this block's files (`dashboard.js`, `dashboard.css`, `pilot.js`):

- [Architecture since 26 Nov (read before touching the front end)](FE-Shell.md#architecture-since-26-nov-read-before-touching-the-front-end) (FE-Shell)
