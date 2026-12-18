# FE-Shell: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-shell). The frame round every page: the side panel (on a phone the bar of tabs at the foot), its menus and sheets, which page an address opens, the New cost popup's frame, the quote alerts' count, offline and the home-screen app.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Phone bar for every role, the page below the status bar (18 Dec 2026, branch claude/project-thread-8h80mm; GP's OK of 18 Dec 2026; not merged)

A Viewer (no Rates and settings) saw 4 tabs on a phone, Right cost off centre: the bar's "keep the empty place" rule lost to the
shared `[hidden] { display: none !important }`; it is `!important` now and the tab shows greyed out, not tappable (GP: an empty place looked bare) (`web/phone.css`). An app added to the home screen draws
under the status bar (iPhone, `viewport-fit=cover`): the page starts at the safe area's foot, a strip of the page colour covers
the status bar while scrolling, and Right cost's toolbar and list header stick below it. Desktop unchanged (pixel-equal).
Checked: check_browser section 3 (a Viewer's phone bar: Rates greyed out, Right cost centred).

## Market prices like a trading app, stage 3 (17 Dec 2026, branch dash17; GP's request of 17 Dec 2026; not merged)

- Market prices' sections share one tab row (Dashboard · Yarn prices · Cotton prices · Exchange rates); a section's own tabs show as chips under it. The phone's Prices opens the Dashboard straight away (no sheet); the side panel's Market prices menu lists Dashboard first.

Checked: ruff; check_server (BE-Notifications blocks: part market_today, notifications); check_browser market ("Market prices (GP 17 Dec 2026)"); blocks_check.

## Side panel menus beside their item, a safe triangle, a click keeps them (17 Dec 2026, branch claude/project-thread-a0atyo; GP's 17 Dec 2026 plan "Market prices like a trading app", stage 1; not merged)

GP: "Side panel menus open beside their item with no gap, wait 0.4 s with a safe triangle toward the menu, and a click keeps a menu open until a click elsewhere." `web/rightcost.js` openFly / railWire / railAim / railPin, `web/rightcost.css` .flyout: the menu's top level with the item that opened it (kept on the screen), its left on the open panel's edge (no 8 px gap; its corners on the panel's side square); the pointer off the panel and menu waits 400 ms (was 180); on the way from an item to its menu an item crossed waits 300 ms and swaps only if the pointer stops there; a pointer's click on Market prices, Rates and settings or Purchases pins its menu until a click elsewhere or Esc. Keyboard, the 180 ms pause before the panel opens, the 48 px rail and the phone's bar unchanged. Checked: check_browser's side panel part (a new check).

## Plain words on Right cost and New cost (16 Dec 2026, branch claude/plain-words; GP's "Stage 4"; not merged)

GP: "the build needs to be bridged to humans in a simple way without compromising the result". Only the words a person reads change: no stored value, API field, filter or saved-view key, upload template column, assistant answer or figure. Right cost's columns and Filters (web/shell-base.js CONFIG): Route reads Process (Process tag), Weave group Weave type, Items group Upload group, "Tool sure?" "How sure is the figure" (Sure, or Not sure and why), the cost group Process wastage reads Wastage (it holds the weaving and the final process wastage), the sorts "Push on sure verdicts first" and "Gap Rs (total, sure first)", the saved view "Firm verdicts only" shown as "Sure verdicts only" (viewLabel; its name stays its key). New helpers here, before CONFIG: plainTrust (Firm → Sure, Tool unsure → Not sure, display only), plainUpload ("Added from Create cost" → "Added from New cost", display only; the Upload column's fmt) and alertKindWord (the quote alert "Mill's sums off" reads "Mill's figures don't add up"). trustBadge takes a fourth argument plain: Right cost's callers pass it; the supplier page keeps the old words. web/rightcost.js: the alerts badge's hover says "the mill's figures don't add up". Checked: the browser checks of these blocks.

## GP's cost table, stage 2 (14 Dec 2026, branch rc14-tables; FE-Rates-Ratecard brief parts T, M; GP's answers Q1-Q6; not merged)

The Rate card's tables for old addresses: the new tables.

## Wording after package B (13 Dec 2026, GP's yes)

Mill rate card's browser tab reads "Mill rate card · Rates and settings" (a tab's `{ doc }` option, read by rightcost.js pageTitle; the tab row still says Rate card). "the Dashboard" is "Home" in three hover texts (shell-base.js's price column, purchases-shared.js's period note, settings.js's Tool unsure hint).

## The avatar's initials (13 Dec 2026, branch look14-de, look review package D3; GP approved)

- The avatar showed "RP" for everyone. It now shows the signed-in person's initials: their name on Users and roles (/api/me), else the sign-in's own name, else their e-mail's part before @ ("bea.buyer" gives BB); "RP" only while nobody is known. Only the letters change: the side panel's look is as it was. The account sheet's name and address are unchanged.
- Checked: check_browser.py `look14_de` (package_e section), on a computer and an iPhone 13.

## Fixes after the cold review (13 Dec 2026, branch look14-b; not merged)

- The shell's tab row is named by its section (Yarn prices, Mill rate card), not by the page's title, so on Yarn forecast and Mill cost sheets the shell's tab row and the page's own chips no longer share one name.
- Checked: checks/ordergroups_browser.py (Yarn forecast on a phone: the two names); check_browser.py 2-classic now expects Home as the title /classic opens.

## Page names and frame (13 Dec 2026, branch look14-b, look review package B; not merged)

- GP approved: Yarn forecast titled "Yarn forecast" (crumb Market prices › Yarn forecast), Mill cost sheets titled "Mill cost
  sheets", Home's page titled "Home" (its tab and the browser's tab too; the address stays `#dashboard`).
- CONFIG.sections (web/shell-base.js): a tab with `{ own: true }` titles its page with its own label; web/rightcost.js
  placeOf and renderPage use it, the crumb then Menu › Tab (› the page under it, if another). Purchases keeps "Purchases".
- Purchases' chips (`.purchchips`) go through `RP.kit.chipRow`: one sliding row on a phone.
- Right cost's crumb now shows on a phone too (web/rightcost.css no longer hides `.main.listpage .crumb`).
- Checked: check_browser sections smoke, 1, 1c, package_d, phones, market, 2-forecast, g-rc, ordergroups.

## "Loading RightPrice…" that stayed: the cause, and a Reload line (13 Dec 2026, branch fix-loading; GP approved; not merged)

- Cause, reproduced (a throwaway script, 60-80 loads a run, a page file changed every other load as a deploy does): a new
  version's service worker took over at once (skipWaiting) while a page was being opened under the one before; the browser
  then cut the scripts that one was still answering (net::ERR_ABORTED), so web/pages/common.js or rightcost.js never ran and
  the page stayed on "Loading RightPrice…" ("RP is not defined", "render is not defined"). 3, 1 and 1 such loads in three runs
  before; none in 180 loads with skipWaiting taken out of install, one in a fourth run of 70 under a busy machine (the browser
  started the waiting worker as the last page closed while the next one opened: a narrow window the Reload line covers).
- web/sw.js: no skipWaiting. A new version waits until no page of the app is open on the old worker; until then the old one
  serves the new page (the page and each new ?v= file from the network). A first visit starts its worker at once, as before.
- web/offline.js (first script): when a script of the app's own failed to load or to run during the start, or RP.kit is
  missing when the scripts are done, or the scripts have not all come in 60 s, the loading screen becomes one line,
  "RightPrice did not finish loading." with Reload. A shell that has drawn is left alone. web/rightcost.html: its look in the
  page's own early style (FE-Kit's variables, with the palette's values when no style file came): body 14 px (15 on a phone),
  the aqua button with navy words, radius 8.
- Not proven: the two stalls seen in the checks (12 and 13 Dec) ran with one version throughout; the same cut scripts are the
  likely cause, not shown there.
- Checked: checks/speed_browser.py (section speed) 3a, a worker of another version registered while the app is open waits
  (fails with skipWaiting back), 3b, common.js refused: the line with Reload, and Reload opens the app; the smoke test; ruff;
  blocks_check.

## A phone's main button back in the tab row (13 Dec 2026, branch claude/project-thread-uk0rgw, stage 1, PR 95; GitHub's browser 5/6)

- **web/rightcost.css (phone only):** on a phone held upright, Right cost's + New cost and Purchases' Upload purchase file are
  in the tab row at its right again (IA v3 Q4: New cost has its place on the tab row), replacing track 6's "under the tab row"
  (it cost Package E's fourth card in view). Only the tabs slide sideways in the room left beside the button (min-width 0,
  overflow-x auto, overflow-y hidden, the picked tab in view), so no tab hides behind it and the row never wraps; the button
  stays 44 px high with its name. Yarn prices' tabs in one sliding row are kept. A computer is as before.

Checked: check_browser 1, 1c, phones, package_e ALL OK, with new checks "Right cost on <phone>: + New cost in the tab row at
its right" (four phones) and, in section 1's Purchases check, Upload purchase file in the tab row on a phone; Package E's check unchanged.

## The cold review's fixes (13 Dec 2026, branch claude/project-thread-uk0rgw, stage 1; the cold review of stage 1; not merged)

- A phone's tab row: overflow-y hidden beside overflow-x auto (web/rightcost.css), so the sliding row never scrolls up and down.

Checked: check_browser phones.

## A phone's tab row (13 Dec 2026, branch look13-track6-fixes; GP's fix 4)

- **web/rightcost.css (phone only, a block at its end):** a tab row slides sideways in one row (Yarn prices' third tab no
  longer drops to a second line); on a phone held upright Right cost's + New cost and Purchases' Upload purchase file sit under the tab row, at the
  page's left edge, never in it (they hid Items and Supplier). A landscape phone keeps the button at the row's right (IA v3 C10). A computer, the side panel and the bottom bar are as
  before. check_browser's phone check of Right cost names the new place.
- **web/rightcost.css (the Supplier list's cells):** a mill's name is one line capped with "…", the whole name in its hover
  (GP's fix 1); the note under it and the band's words still wrap. Page: Purchases > Supplier > Suppliers.

## Right cost's Compare tab seen again (13 Dec 2026, branch look13-track3-rightcost; not merged)

`web/rightcost.css`, the rule for the Compare tab's box (`.pgbox.rc-compare`) only: an inline-size container as tall as
what it holds (FE-Kit's `.pgbox` is a size container, 0 px tall in the tab's body: the live tab was blank), and the tab's
body (`.calc-body` holding it) scrolls under the tabs on a computer. Nothing else in the shell changed. See FE-Compare.md.

## Ask before leaving: Stay steps back (12 Dec 2026, branch dec11-integration, after merging stage 1; not merged)

- web/rightcost.js: on Stay the router goes back to the page's own step (a new step taken back, Back or Forward undone, by
  the Navigation API where the browser has it; else the address put back in place as before), so the history holds no
  second copy of the page and the next Back asks again (stage 1's check in checks/rates_browser.py). With RP.beforeLeave
  there, RP.holdRoute and holdFor do nothing.

## The Supplier list on AG Grid's table (12 Dec 2026, branch dec11-integration; Dec 11 C15, track 1's second step; not merged)

- rightcost.css: the supplier's name and the band's words wrap in their cell on AG Grid's table, as on today's (never cut).

## Stage 1 review fixes (12 Dec 2026, branch dec11-stage1; the cold review of stage 1; not merged)

Confirm review: the phone's menu sheet (rail item and menu link) asks before it puts the page picked in the history (holdFor): with unsaved boxes the menu sheet closes, its step given back, the address left as it is.

web/rightcost.js route(): one line first: when RP.beforeLeave is not there and RP.holdRoute() (FE-Rates-Shared) says hold, nothing is drawn (a sheet with unsaved boxes asks first). Track 1's RP.beforeLeave replaces it: with it there the line does nothing.

## Dec 11 job, part J (12 Dec 2026, branch dec11-t5-purchases; GP's Purchases as Order / Fabric / Supplier, J4 and J9-J13)

- Track 5's lines only: web/access.js PAGE_NEEDS "order-groups" (page:purchase_lines), web/sw.js LIST_PATHS /api/purchases/orders (checks/f3b_checks.py), web/rightcost.html the Order group page's script and style lines, web/pages/blocks.js its block. The tab row's "Order group" chip is track 1's (shell-base.js PURCH_TABS).

Checked: check_server ordergroups and access, check_browser ordergroups (and the title and crumb checks moved to the new names), blocks_check, ruff, node --check.

## The shared pieces in Web Awesome, the side panel's look, Purchases' menu, tabs and chips, ask before leaving, Uploaded by (12 Dec 2026, branch dec11-t1-step1; GP's Dec 11 job, prompt C, J1-J3, J5-J8, E15, H11, track 1's first step; not merged)

- **Shared pieces (C11):** web/shell-base.js menu(), dialog(), confirmBox(), bottomSheet() and toast() draw wa-dropdown, wa-dialog
  (title in its label slot, an h2), wa-drawer (from the bottom) and wa-toast once Web Awesome is in (RP_WA.on()), with the same names,
  arguments and results, and the same class names (.menu, .scrim .dialog, .scrim.confirm, .bsheet, #toast); today's markup until then.
  A confirm box keeps Cancel focused and its role alertdialog.
- **Side panel (C14, picture 02):** ink navy, 48 px folded as before; the picked menu an aqua-tinted pill with a short aqua bar at its
  left and an aqua icon; the initials ringed in aqua; the phone's bottom bar in the same colours.
- **Purchases (J1-J3, J5-J8):** the menu offers Order, Fabric, Supplier only (each to its tab's first chip this person may open);
  every Purchases page has the tabs Order · Fabric · Supplier and under them the picked tab's chips (Order, Order group once its page
  is registered; Fabric list, Fabric group; Suppliers); a code's, a group's and a mill's page light their chip; Purchase files, Plan
  purchases and Samples vs bulk light their tab and no chip (they open by address only). A chip shows only with its page's
  permission; a tab with none goes, the menu item too. "Upload purchase file" right of the tabs on Order › Order (do:upload_purchases
  and page:purchase_files) opens Purchase files. Phone: the tabs slide, the chips wrap.
- **Ask before leaving (E15):** RP.beforeLeave(fn) adds a guard (returns its remover); fn() gives null, or { label, save }. Every
  change of address asks the guards first; anything unsaved: one box, Save (stays if a save answers false), Discard, Stay (the old
  address put back with replaceState). RP.confirmLeave() asks the same for a page's own switches (a promise of true to go on).
  Closing the tab asks as before, and also when a guard reports unsaved changes.
- **Uploaded by (H11):** Right cost's hidden column "Uploaded by" (the owner's name, else e-mail, else Nobody's) and the filter
  "Uploaded by" (Mine, each person, Nobody's), both only for do:see_everyone; no server change here.
- web/sw.js: /vendor/ saved first like the fonts and icons; a page's loaded /vendor/ and /icons/ files kept on its word ("keep").
- Checked: node --check; the browser shards; the Purchases tab check rewritten for J (check_browser.py).

## Look v2 frame pass: the leftovers between the shared files and the pages (10 Dec 2026, branch look-frame; GP's "Look v2" in CLAUDE.md rule 5, after the cold UI/UX review; not merged)

- **Purchases' one tab row** (`purchTabs`): the segmented Order/Fabric/Supplier/Plan bar and its row of pills are one tab row, a tab a
  page (Purchase lines · Purchase files · Fab library · Fab groups · Samples vs bulk · Supplier list · Plan purchases, the side panel's order),
  under the page's title as on every page; a Fab group's page lights Fab groups, a supplier's page Supplier list. FE-Kit's tab row: on a
  phone it slides sideways with the tab picked in view.
- The crumb's home icon on a phone (44 px to tap) is drawn where it sits on a computer, " › " a space away (it stood off by 6 px).
- `rightcost.html` links the six new page style files; the Coming soon tab's cursor moved to FE-Kit's one rule.

Checked: blocks_check ALL OK, ruff, node --check; check_browser (RIGHTPRICE_CHECK_BLOCKS=FE-Shell,FE-Kit, three shards), with section 1's new checks "Look v2 frame pass:" (one left edge, Purchases' one tab row, the offline wording).

## Look v2, step 1: GP's side panel of 10 Dec 2026, the phone bar, the frame on FE-Kit's scale (10 Dec 2026, branch look-step1; GP's "Side panel (GP, 10 Dec 2026)" and "Look v2" in CLAUDE.md rule 5; not merged)

The side panel on a computer (`web/rightcost.css`, `web/rightcost.js` railWire): flush to the screen's edge (x 0, the full
height, no gap, no rounded corners), 48 px folded, items 36 x 36 with 18 px icons 4 px apart, a 32 px logo, a 1 px line on its
right instead of a shadow (a shadow only while it lies open over the page); it opens to 232 px after the pointer rests on it
180 ms (`RAIL_PAUSE`; a quick pass opens nothing; the menu under the pointer then opens its pop-up); the keyboard opens it at
once, as before. The page starts at 72 px (48 + a 24 px gutter); the selection bar and toasts line up with it. In dark the
panel is one step lighter than the page (`--rp-rail`, FE-Kit). Downloads' "Coming soon" note opens to the right of the open
panel, so it covers neither the panel's names nor Notifications. On a tablet (a touch screen 700 px or wider) the items are
44 px to tap, the panel still 48 px.

The phone's bar (`web/phone.css`): names 12 px on a 16 px line at 500, never cut (Right cost's was clipped at the bottom);
the raised centre 44 px (was 54), 8 px over the bar (was 19); the bar's padding and height keep the iPhone's home bar
(`env(safe-area-inset-bottom)`, viewport-fit=cover, as before). Toasts, the offline line and Create cost's "See the cost" sit
16 px above the bar.

The frame: the breadcrumb, the title and the tab rows are FE-Kit's pieces (`RP.kit.crumb`, `RP.kit.titleRow`,
`RP.kit.tabRow`): " › " keeps a space each side (the crumb was a flex row that dropped them, on every page that wrote its
own); Right cost's, the sections' and Purchases' tab rows keep the tab picked in view on a phone with an edge fade. The
shell's look (`web/rightcost.css`, `web/phone.css`, `web/pages/grid.css`) on FE-Kit's type scale and shapes: titles 24/600
(22 on a phone), table headers 12/500 in sentence case (were 11 px, 800, capitals), cells 14 px, no 800 weight, nothing
under 12 px (the sort mark, the route tag, the alert badge, the pop-up's group names), buttons 36 / 32 px with 8 px corners,
cards and the toolbar 12 px corners, aqua ticks and sliders, menus and pop-ups with the one popup shadow. No page's own style
file was restyled here (step 2 does the pages), except Home's money tiles, whose figures are the key figure (FE-Home).

Checked: blocks_check ALL OK, ruff, node --check; check_browser (RIGHTPRICE_CHECK_BLOCKS=FE-Shell,FE-Kit, three shards):
the side panel's check (section package_e) now measures the panel at x 0, 48 px, 36 px items, 18 px icons, a 32 px logo, a
1 px line, 232 px open, the page at 72 px or more, the pause (nothing at 90 ms nor on a quick pass, open by 390 ms), the
Downloads note right of the open panel, no 800 weight on Home or Right cost and nothing under 12 px on Home; the bottom bar's
check on four phones the 44 px circle 6-10 px over the bar, the names 16 px at 500, the safe area in the bar's padding and
height, a toast 16 px or more above the bar; an iPad Mini's items 44 px.

## Track 5, lighter pages: fewer looks, gzip, files kept a year (10 Dec 2026, improvement round, branch of track 5; GP: build without asking; not merged)

The costings list (`/api/costs`, the whole list) was asked every 8 s on every page while the costings were being
worked out, Home included, and the service worker wrote a copy of it each time. Now (`web/rightcost.js` costsLater /
costsLook): the looks back off 8 s, 30 s, then every 60 s; with Right cost's own views on screen (the list, a fabric's
page, a mill's page: rcOnScreen) they read the rows; on any other page only `GET /api/costs/status` (a few bytes), and the
rows are read again when Right cost is opened (state.costsStale). A look that fails while rows are shown keeps them. The
30 s look at steps and statuses (catchUp) runs only on Right cost's list and a fabric's page. The page's own timed looks
carry the header X-RP-Poll; `web/sw.js` answers them from the network and never keeps them (offline, a kept copy still
answers). The alerts: one ask for the shell and Home together (RP.shell.alerts, the event "rp-alerts").
`web/sw.js`: every kept API answer counts towards MAX_API = 200 (the oldest go; the lists' own MAX_LISTS = 40 stays);
install keeps the Latin Extended Poppins files too. Measured (empty made-up data, Home, Chromium, the worker off so the browser's own cache is what counts): first visit 1541 KB on the wire before, 618 KB after; a repeat visit 150 KB before (every file asked again, 304s), 32 KB after (the scripts and stylesheets not asked at all). After the cold review: marking alerts seen updates what Home is handed (RP.shell.alerts); a failed alerts ask is asked
afresh; the status look stops on 401/403; the worker keeps a stamped script or stylesheet (install or first ask) only
when the server calls it immutable, so a deploy-window mismatch is never pinned under the new stamp; Home holds one
"rp-alerts" listener at most, added before its first answer. Checked: checks/speed_browser.py (section "speed": Home
asks /api/costs once and the alerts once in 20 s; Right cost's list at once and after 8 s; the worker's cap, fonts, a poll
never kept, offline answer), sections smoke, phones (offline), f3b (the worker's lists) and home_money.

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

`web/offline.js`: "showing data from" says the time as `RP.kit.when` (India time). Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## IA v3, track 7: the bell for page:prices only, and "push-check" when the app opens (9 Dec 2026, branch claude/peaceful-gates-22pf80-t7-screen; part I4 and I7; not merged)

The Notifications sheet itself is FE-Notifications. Here: the foot item may name a permission (`need` in
`web/shell-base.js` CONFIG.foot; the bell's is page:prices, GP's answer 52), hidden in the side panel (`web/rightcost.js`
renderRail, `web/access.js` applyMenus once /api/me answers) and left out of a phone's account sheet; `web/offline.js`
posts `{type: "push-check"}` to the service worker once it is ready, so a subscription made with a server key that has
since changed is made again (web/sw.js). Checked: check_browser section notify (a Viewer without page:prices has no bell).

## IA v3, track 1: the cold review's fixes (9 Dec 2026, branch claude/peaceful-gates-22pf80-t1-fix; not merged)

The panel folds when the pointer leaves it even after a click (only the keyboard's focus, `:focus-visible`, keeps it
open; the clicked item is let go); after a click folds it, moving the pointer on it opens it again; hovering an item
with no pop-up closes the open one. Home and Right cost show only to whoever may open their page (part B9), on the
phone's bar too; a role Home is closed to opens on its first menu (`landing()`). Account pages (Change record, Error log,
Feature switches, Database health, Claude connections, Users and roles) light no menu. `?new=<tab>` for a screen the role
may not open opens nothing (no other screen in its place); New cost opens the first screen the role has. Between 700 and
900 px the pop-up sits beside the open panel. The trust badge's amber, the column mark and two red figures on the page
read 4.5:1. The offline copy keeps every Poppins weight. Checked: the side panel check (mouse) and the roles walk (Home
and Right cost in the panel, closed popup screens), sections package_d, package_e and 3.

## IA v3 part E, Rates and settings (9 Dec 2026, branch claude/peaceful-gates-22pf80-t3-rates; GP's spec docs/specs/ia-v3.md part E and the check round's answers; not merged)

Track 3 (IA v3 E7): web/access.js PAGE_NEEDS opens rates, ratecard, freight and settings with page:rates; web/rightcost.html loads FE-Rates-Shared (`web/pages/rates-shared.js`, `.css`) in place of the old Rate tables page. web/pages/blocks.js labels Calculation settings' Create cost checks chip (`#settings/checks`) FE-Rates-CostChecks, the block that draws it.

## IA v3, track 1: the new side panel, menus and addresses (9 Dec 2026, branch claude/peaceful-gates-22pf80-t1-shell; GP's spec docs/specs/ia-v3.md parts B and C; not merged)

The side panel is ink navy, 56 px folded, and opens to 224 px over the page while the pointer or the keyboard is on it
(no toggle; a tablet's first tap opens it). Menus, in GP's order: Home, Right cost, Market prices (Yarn prices, Cotton
prices, Exchange rates), Rates and settings (Mill rate card, Freight charges, Calculation settings), Purchases; at its foot
Uploads (`#all-uploads`, Coming soon until part H; a ring turns while an upload is read, `RP.shell.uploadsBusy`),
Downloads (Coming soon, one line when clicked), Notifications (part I's sheet through `window.RP_NOTIFY.open`, else one
line), then the initials (the account menu: name and e-mail, role, Colours, the admin pages, Show block names, Log out).
`CONFIG.sections` (web/shell-base.js) holds each section's menu, title and tabs (Q16 sub-addresses); `CONFIG.moved` sends
each old address to its new place once that place's page says `v3: true` or the old page is gone (B6). Right cost's tabs:
Items · Group items (Coming soon) · Compare · Negotiation desk · What-if; the Mills tab is gone (its files stay for part
G); the tabs after Items follow the Calculator switch (Q3). New cost's popup: New cost · Bulk upload (today Upload quotes,
until part H). The New cost button is on Right cost only, on a phone too (Q4, Q8). On a phone the bar reads Home · Prices ·
Right cost (raised, centre, also when Rates is hidden: Q21) · Rates · Purchases; the initials open the account sheet, with
Uploads, Downloads and Notifications in it. A menu that offers a person nothing is hidden (B9, web/access.js). The
browser bar is navy and the icon an aqua square with a navy R (Q19); the home-screen app starts on Home (Q5). Block
names follow (B10): FE-Prices-* became FE-Market-* and FE-Rates-*, FE-Forecast FE-Market-YarnForecast, FE-Budget
FE-Market-CostAhead (docs/PAGES.md says where each page opens now). Every "Prices > ..." path in the app, its help, the
docs and the connector's tools names its new place (C9). Checked: check_engine, blocks_check, ruff, check_browser's side
panel check (rewritten per C10) and the sections of FE-Shell.

## Claude connections in the account menu (8 Dec 2026, branch claude/claude-connector-179670146619623; not merged)

`web/access.js`: the account menu offers Claude connections (FE-Connections) to anyone let in with Users and roles on;
`OPEN_PAGES` names the pages open to anyone let in (no permission of their own). `web/rightcost.html` loads its script and style; `web/pages/blocks.js` names FE-Connections.

## One block per page (7 Dec 2026, branch split-rc; GP's decision "one block per page"; not merged)

GP: each page its own front-end block, its code moved as is. `web/rightcost.js`: render() hands the Right cost page to `renderRightCost(main)` (FE-RightCost-Shared, `web/pages/rightcost-shared.js`), its head and tabs moved there as they were. `web/rightcost.html` loads `rightcost-shared.js`, `rightcost-mills.js`, `rightcost-whatif.js` where `rightcost-calc.js` was and `rightcost-meeting.js`, `rightcost-club.js` where `rightcost-nego.js` was (the same order).

## Repo clean-up (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "Repo clean-up"; not merged)

GP: no real supplier or mill name, vendor number or business figure stays in the repository, so that a later history rewrite can scrub old commits with one fixed list; real mill names were replaced by made-up ones ("MU ...") throughout. `web/shell-base.js`: comments only (made-up names).

## Part P1, the cold review of PR 68 (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "P1"; not merged)

`web/shell-base.js`: the column "Should-cost + freight Rs/m" 136 px wide (it was cut short at 110 px: CI's browser shard 4 on 2bbb0ba, section 1b).
Checked: check_browser section 1b.

## Part P1, figures a buyer can trust in a meeting (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "P1"; not merged)

GP approved: Meeting sheet and Club orders light Right cost in the side panel and the phone bar (`railActive` reads the page's own `rail`, as RP.page gives it). Nothing else in the side panel changed. `shell-base.js`: trustBadge's note, the column and filter above.
Checked: check_server's new part p1 (19 checks) and the parts of BE-NegoDesk (calculator, walkaway, meeting, quote_history, club, p1, with stage2, brain, costsheets) and BE-Engine (saved, list, brief, blends, p2 ...), the suite only; its assistant part (BE-Assistant); check_browser's new section p1 (desktop and iPhone 13), and f25 and p2; check_engine; tools/blocks_check.py; ruff. The one mismatch in the BE-NegoDesk run (the brain's Fab library download, run without the library part) is the same on origin/main.

## Part F3-B, the table tool on the small lists (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

The service worker (the fourth review of F3-A): a list's further page (offset above 0) goes to the network only: never kept, never answered from a kept copy (an older page added under fresh rows would repeat or skip rows); of a list's first pages only the latest 40 are kept. Checked: check_browser section f3b (offline: the further page fails, the first page answers from the copy, marked).

The first cold review of F3-B: the service worker counts as lists only the big lists' answers (LIST_PATHS: /api/groups, /api/purchases/lines, /api/suppliers, /api/fab-library/search, the addresses of every RP.grid.server; check_server part f3b keeps them in step), so another answer with a limit (the change record's) is kept as any other and not trimmed with them; a further page (offset above 0) is still the network's alone.

## Part F2.5, two new pages (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-f25)

`web/access.js` (PAGE_NEEDS: `meeting` and `club` need page:rightcost) and `web/pages/blocks.js` (both drawn by
FE-NegoDesk); rightcost.html loads rightcost-nego.js and nego.css. Checked: check_browser smoke, blocks.

## Part P2, the gap study's rows 7 to 16 (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-p2; not merged)

One confirm box for every action that removes, clears or changes for everyone: `confirmBox(title, body, yes, {danger})` in web/shell-base.js, a promise of true or false; Cancel has the focus (Enter does not confirm by accident), Escape and a tap beside it cancel; the action's button red when it removes; 44 px on a phone. A skip link, "Skip to the page", is the first thing Tab reaches; it puts the keyboard on the page (`#main`) and leaves the address alone. The cost-group columns' definitions (FE-RightCost-List). Checked: check_browser section p2.

## Blocks step 3: clean-ups (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-blocks3; GP approved)

GP: delete the eight setup lists the costing never read (Rating scale types, Rating scales, Cost sheet
types, Material cost configuration, Seasonal exchange rates, Payment terms, Delivery terms, Sample type). They were kept
in each browser only (`localStorage` "libs"), had no table, no `/api` address and no reader; hidden since package D
behind an admin's "Show unused setup lists". Deleted: the two groups of the Prices menu (`web/shell-base.js`),
`unusedGroups`, the link, the `#lib/<name>` page (`renderLibrary`, `libSeed`, `state.library`, `state.libs`) and every
test of it in `web/rightcost.js`, `web/access.js`, `web/pages/rightcost-item.js`, `-list.js`, the block label
(`web/pages/blocks.js`). An old `#lib/...` address opens the Dashboard. What a person typed into one stays unread in
their own browser. check_browser: package D now checks none is offered and an old address opens the Dashboard; the
"A setup list opens" check and the setup list addresses of the walks are gone; the phones' tap-size check measures the
side panel on the Dashboard instead of on a setup list.

## Front-end split (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-split; GP approved)

A pure move, so that parallel work stops colliding: **no wording, styling, number or behaviour changed.** `web/rightcost.js`
(1,845 lines) is now seven plain scripts sharing one global scope (no build step, no new library), loaded in this order by
`web/rightcost.html` after `library.js`: `web/shell-base.js` (CONFIG, icons, state, DOM helpers, toasts, tooltips, bottom
sheets, menus, dialogs, colours), `web/pages/rightcost-filters.js`, `-table.js`, `-list.js`, `-suppliers.js`, `-item.js`,
then `web/rightcost.js` (the shell: side panel / bottom bar, routing, page frame, quote alerts, New cost popup, setup lists,
events and the start, which runs last so every function exists). The side panel's code moved unchanged. The page files hold
only declarations and listeners at load time, so their order among themselves does not matter; each new file is stamped
with its version by `server.py` (`shell-base.js` named there; `web/pages/` is read whole) and so precached by `web/sw.js`.
`check_server.py` reads Right cost's addresses from all seven files, the Suppliers tab's counting from `rightcost-suppliers.js`.
No other file in web/ is over 1,000 lines (purchases.js 780, pages/cost.js 685); `rightcost.css` (660) is left whole.
Desktop (1440, light and dark) and iPhone 13 screenshots against main: pixel-identical. PR 49's printing changes to
rightcost.js were merged into the files that now hold those lines (table: the route marker; list: routeMark/routeShort, the
compact rows' and cards' reason line; item: Route and Pattern fields, the printing line in the costing tab).

**Timing-sensitive checks to watch** (check_browser.py, not changed): on a loaded machine (other sessions' checks running) each
of these failed once in four runs and passed on the others: (1) package B's phone card read 800 ms after a search's Enter
(the first card was still the unfiltered one); (2) package B's "status and remark saved on the Item tab": it waits for "Last
changed by buyer.b", which the moved-in record already shows, so the server is read before the save lands; (3) package B with
C, offline "Edit status and remarks" / Calculation settings' Save: the toast text read before it said "Nothing was changed".

**The aim of the tool is a better negotiation with the vendor.** Every screen is judged by whether it
helps a fabric buyer walk into a meeting with a mill better prepared. The owner is GP.

## UI package E: the phone app follows Mailhub's (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-uiE)

GP's choice of 30 Nov 2026 (all four groups approved), from the comparison of RightPrice's phone app with his Mailhub app.
**No costing number, rate, verdict, trust rule or figure changed. The computer's side panel is as it was**: desktop
screenshots before (main 6160c14) and after at 1440 x 900 and 1280 x 800, folded, open, the Prices menu (clicked and hovered),
the account's menu and a rail tooltip, light and dark, are pixel-identical except the account menu's colours entry (rows
85 to 117 px), now the three-way choice; it is the height of the link it replaced, so nothing under it moves.
- **Bottom bar (phones: under 700 px wide or under 500 px high).** `#rail` is laid out as a bar of tabs at the foot (Home,
  Right cost, New cost, Prices, Account; 56 px, a 12 px name under each icon, the current one marked by a saffron line and
  words), padded for the iPhone's home bar (`viewport-fit=cover`, `env(safe-area-inset-*)`). New cost and Account are two
  tabs that exist only on a phone (`.item.ponly`, never displayed on a computer); the logo, arrow and avatar are not shown.
  The page takes the whole width with room under it for the bar; the selection bar, toasts and the offline line sit above
  the bar. Account is lit on the account's pages and on a page whose own item is not on the bar (D's Purchases: in the Account
  sheet on a phone, six tabs do not fit 320 px). The page heading's New cost button is hidden on a phone (it is a tab).
- **One bottom sheet** (`web/rightcost.js` `bottomSheet`, `sheetOpened`, `shutSheet`; `web/phone.css` `.bsheet`): the Prices
  and Account menus (`#flyout`), Right cost's Sort and filter and every ⋮ menu (`menu()` on a phone) open from the bottom edge,
  full width: handle, title, 44 px ×, 52 px rows, at most 90% high with their own scroll, the page dimmed and held still
  (`html.sheet-open`). A tap beside a sheet is decided by the finger's position (package C's `under()`), Back closes only the
  sheet (package C's history step), a page picked in a sheet takes its step; a choice in a ⋮ sheet runs once the step is given
  back. Right cost's Filters drawer also rises from the bottom on a phone.
- **Compact Right cost rows** (`compactView`): flush rows with dividers, about 100 px: code · supplier; Paid · Should · Gap %
  and Rs; the verdict and Firm / Tool unsure (grey). Four whole rows show on an iPhone 13 (two cards before). Tap anywhere opens the fabric, the tick is its
  own 44 px. ⋮ > Compact rows / Detailed cards (and Sort and filter > Rows), kept per browser (`rc-density`); Detailed is
  package A's cards.
- **Everywhere:** page-shaped grey outlines while a page comes (`RP.kit.skeleton` for the Dashboard and every page of
  web/pages; Right cost's `skeletonRows`), busy for a screen reader; one empty and error state (`RP.kit.emptyState`: icon,
  title, line, one button, detail behind "Details"; page load errors, Right cost's "No records to view" and load failure);
  toasts of 10 s that wait under a finger, the pointer or the focus, with × and Undo (status and remarks put back on the
  server; the columns' Reset to default); colours System (default, follows the device as it changes) / Light / Dark where
  the two-way switch was (`rp-theme` holds light or dark, nothing for System; `theme-color` follows).
- **Checks:** `check_browser.py` `package_e` (the bar on iPhone SE, 13, Pixel 7 and a phone on its side, the iPad Mini as a
  computer; compact rows, four or more in view; the sheet; colours on a phone and a computer; toasts and Undo; outlines; the
  error and empty states; the computer's side panel measured against main's geometry). Package C's phone checks now drive
  the bar and sheets (a tap above a sheet, ×, Back, Account lit; the offline line above the bar); package A's card checks
  run with Detailed set; `DRAWN` waits past a page's grey outline.
- **Not done / left:** Purchases' own tab on a phone (in the Account sheet instead); a weave-merge Undo waits for package D;
  rule 7's cold review of these screens. In a phone on its side the 56 px bar leaves about 1.5 compact rows in view.

### UI package E after its cold review of 3cdd01e ("fix the 2 highs, then merge"), fixed the same day
- **High:** Filters on a phone is the shared bottom sheet (handle, a dialog, a history step: Back or a tap above it closes only it
  and keeps a pick not yet applied for the next opening; Apply applies). A costs request that fails with nothing kept shows the
  error state with Try again (`loadFailed`), never grey rows for ever, and no "0 of 0 records" count while loading or failed
  (the Dashboard and Prices pages already showed the error state; its title is in sentence case: "Prices could not be loaded").
- **Medium:** compact rows are three lines on an iPhone 13 and a Pixel 7 (Paid · Should · Gap % on one line; the gap in rupees
  said short, "Rs 4.9 lakh" as the tiles say it, on the verdict's line, the full figure in its title): five rows in view on an
  iPhone 13. An iPhone SE (320 px) still puts Gap % on a line of its own. 44 px on Right cost's title, a fabric's tabs, its
  status and remarks, the crumb's links and the Filters rows; a page opened from the list starts at its top; choosing colours
  shows no toast.
- **Low:** `aria-current="page"` on the current tab; every sheet a dialog (`aria-modal`, labelled) that takes the focus, keeps
  it (Tab goes round) and gives it back; no tooltips on a touch screen; one Rows control in ⋮ (Compact / Detailed / Table; Sort
  and filter no longer has a View switch on a phone); the Account sheet titled "Account" (the name under it when signed in) with
  "Colours" over its switch; New cost's popup leaves the bar in view with New cost marked; table headers 12 px on a touch
  screen (iPad); a first status change undone says "Not set yet" again. Desktop click-opened flyouts staying open: as main, left.
- Checks: `package_e` gains the Filters sheet, the failed load, the targets, the top of a fabric, focus, Account, New cost, the
  iPad's headers and "Not set yet"; package A's walk to the table uses ⋮ > Table. The computer's side panel: still
  pixel-identical to main apart from the colours entry (its "Colours" words are shown on a phone only).

### UI package E follow-up (after the final review of 4abcd6c; branch claude/sleepy-dirac-dknzrp-uiE2)
- Phones: the Filters sheet's ×, Clear, Apply, its search boxes and "Costed only" 44 px (search boxes 16 px, no zoom); an
  applied filter's ✕ and "Save this search" 44 px; Sort and filter says "(n picked, not applied)" for picks kept in the
  Filters sheet; the table's frozen code 132 px wide, so codes read whole; its sort marks 12 px; a fabric's tabs are a
  tablist with `aria-selected`.
- The whole app unanswered (/api/me failing): the shared error design ("The database is slow or unreachable", Try again),
  still asking again every few seconds and at once when the connection comes back; before /api/me answers, the page's grey
  outline (`waitShape` in web/access.js). A fabric's link opened first: its outline while the costings come. The boot
  screen's "Loading RightPrice…" is for a screen reader only; Rate tables' chip switch shows an outline too.
- A page that failed offline (RP.show) draws itself again on `online`; so do Right cost's costings.
- Left: the iPhone SE (320 px) puts Gap % on a fourth line of a compact row (shortening the labels further would not read
  cleanly).
- Checks: `package_e` 3c (the sizes, the unapplied count, the table's codes and marks, the tabs, the whole-app failure and its
  recovery, outlines on first load and at boot, an offline error clearing itself); package A's frozen-code check asks for
  whole codes (at most 140 px).

### Package E, two phone fixes from the combined review of 1 Dec 2026 (branch claude/sleepy-dirac-dknzrp-uiE3)
- A compact Right cost row the tool is unsure of says why on a line of its own ("Tool unsure: placeholder rates", as the
  computer's list says it; a phone shows no tooltips); firm rows keep three lines. The verdict wraps rather than being cut
  ("Ask break-up, above range").
- The side panel's sheets on a phone keep each heading with its links (`phoneGroups`); on a phone on its side, where the
  columns would run off the screen sideways (the Account sheet at 664 x 390), the sheet is one column that scrolls up and down
  (`.onecol`). Prices keeps its columns where they fit (844 x 390, 750 x 342).
- Checks: `package_e` 3d (the reason and a whole verdict on an iPhone SE and 13; the Account sheet at 664 x 390 and 844 x 390:
  nothing sideways, headings with their links, Log out reached).

## UI package C: phones and offline (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-uiC)

From the cold phone review (iPhone SE, iPhone 13, Pixel 7, iPad Mini). No costing number changed. Right cost's own list
(package A) is not touched; the side panel's **phone behaviour only** was changed, as GP allowed on 30 Nov (its look,
entries and desktop behaviour are as they were: desktop screenshots of it before and after, folded, open, the Prices
menu and the account menu, light and dark, are pixel-identical).
- **Offline:** `web/sw.js` (the service worker, scope `/`), registered by `web/offline.js` as `/sw.js?v=<version>`;
  the version is written into `<html data-v>` by `server.py` `_web_version()` (the code version and the newest file time
  in `web/`), so a deploy is a new worker whose caches start afresh (old ones are deleted on activate). The page and
  the `?v=` scripts and styles (whose address changes with each file) are kept; the page itself is fetched network-first,
  so nobody sees old code while online. GET `/api/...` answers are network-first, kept with the time, and shown offline with
  "You're offline – showing data from <time>" and Retry. Never kept: anything but GET, `/mcp`, `/.auth`, `/classic`,
  downloads, requests with an Authorization header, redirects, refusals. The kept answers are one person's: deleted when
  another person signs in on that browser (from `/api/me`) and at Log out. A request that cannot reach the server says so
  in words; a change "needs a connection. Nothing was changed". The Dashboard shows offline without its fabric-list part
  (`/api/list` is a POST, never kept).
- **Slow network:** the scripts are `defer`red and the page shows a loading line and outline at once; Manrope is served by
  the app (`web/fonts/`, OFL 1.1, `web/fonts.css`, `font-display: swap`); Google Fonts is no longer used.
- **Manifest and icons:** theme `#1B4D3E`, background `#F6F4EE`; icons (192, 512, maskable 192 and 512, the iPhone's 180)
  drawn from the in-app mark (dark green, amber R); `apple-mobile-web-app-*` meta. `start_url` unchanged (`./#cost`).
- **Phones** (`web/phone.css`, `web/phone.js`; under 700 px wide, or under 500 px tall since the merge with package A): the side panel starts folded,
  folds after a page is picked and at a tap beside it, its menus are a sheet across the screen, 44 px to tap; the rail lights
  no item on Purchase lines, Purchase files, the Fab library and Users and roles (was Home). The Dashboard's and Prices
  pages' heading is one compact bar that scrolls away, the section's tabs a drop-down with whole names. Long explanations
  (every `pageHead`, Fab groups, Purchase lines) fold behind "About this page"; Purchase lines' filters behind "Filters (n)"
  (wording untouched: package D). Big figures in tiles say "Rs 45.7 lakh" / "Rs 12.3 cr" (full figure in the title and on a
  tap); "Rs" never parts from its figure anywhere; tiles one column under 360 px. The price popup: heading and × pinned,
  a point's value on a tap, piles of points marked "×n", tables scrolling in their own box, closed when the address changes
  (Back too). Create cost: the four tabs one row; "See the cost ↓" once there is a cost; on touch no field takes the focus
  by itself. Touch: 44 px areas for the small buttons, code links, mill links, chips, steps, popup ×; a fabric's page
  icon buttons carry their words; a tick-box's whole cell ticks it. Text at least 12 px on phones.
- **Checks:** `check_browser.py` section 4 (manifest, phone side panel, popup heading, no sideways scroll on SE and a phone
  on its side, offline after one visit).
- **Merged with package A (main at 17bb8f9, 30 Nov):** one meaning of "a phone" for the shell and Right cost, package A's
  `PHONE_Q` (under 700 px wide or under 500 px high): the side panel's phone behaviour (`onPhone` in `web/rightcost.js`),
  `web/phone.css` and `web/phone.js` all use it, so a landscape phone and a 600 to 700 px screen get Right cost's cards
  and the phone side panel together (before, the panel's folding in JavaScript was under 600 px wide only). A fabric's
  page icons carry their words once, package A's `.lbl2` (package C's `::after` label is gone; C keeps only the frame
  round them); the price-over-time button on a card is A's 44 px (C's larger tap area for it is gone). `ib` is A's (its
  name comes from `tipOn`). The worker's version changes with the merge (new code version and file times). The desktop
  side panel: folded, open, the Prices menu and the account menu, light and dark, at 1440 x 900, pixel-identical to main.
- **After the cold review of 4442ecf ("not yet"), fixed the same day** (each in `check_browser.py` section 4):
  - A tap beside the open side panel or its sheet folds it and only that: the click it makes is swallowed, so no fabric
    opens beneath; the sheets have a scrim like the open panel.
  - The Prices and Settings sheets have a 44 px × and are a step in the history: Back closes the sheet and stays on the
    page; a page picked in a sheet takes that step, so Back from it returns to the page before.
  - The price popup is a step in the history: Back closes only the popup (Android's home-screen app no longer closes);
    × and a tap beside it give the step back; a link out of it takes its place. No "Close" tip on a touch screen.
  - Offline: Edit, Add, Save, Delete, Upload, Apply, Import ... anywhere say at once "this change needs a connection.
    Nothing was changed" and open nothing (`web/offline.js`); the page leaves 112 px under it for the offline line; a
    first visit that loses its connection before the worker keeps anything says "You're offline", not that the database
    is slow (`web/access.js`).
  - Tables wider than a phone (the Dashboard's, the popup's purchases, every `.table-wrap`): "Swipe sideways for the
    figures →" above, the right edge fades while there is more, long names end in "…" with the whole name in their title.
  - Create cost on a phone held upright: the four tabs two by two, none behind the ×; the form's card keeps its right
    padding (`web/pages/cost.css`, any narrow width).
  - 44 px to tap (hit areas, the look unchanged): the folded panel's items, buttons (setup lists' Save, Add, Delete and
    pager, Fab groups' and the Fab library's Search), search boxes, New cost, a chart's points.
  - Text: the Dashboard's bar percentages and the setup lists' note 12 px or more on phones.
  - "About this page" on the Fab library and Purchase files; Pilot results' note on how it was run is inside the fold.
  - On a phone the account's pages (Fab library, Purchase lines, Purchase files, Users and roles) and its open menu light
    "Settings and account"; on a computer the highlighting is as it was (lighting it there would change the desktop panel).
  - The popup chart's "×n" counts sit inside the chart and clear of the lines' labels.
- **After the second cold review of 6a8c1a2 ("merge after one more small fix"), fixed the same day** (section 4 checks each):
  Right cost's selection bar sits above the offline line (`--offbar-h`, set by `web/offline.js`); the purchase-history
  grids (Fab groups, the Fab library, Purchase lines, Purchase files) get the swipe line and fade; what a first visit read
  before the worker took charge is asked for again once it has, so the Dashboard opened first is kept too; a page with
  nothing kept says only "You're offline" (no time); no rail tooltip on a phone; 44 px on the crumb's home icon, Right
  cost's title, pickers, filter boxes and sliders; the chart's "×n" 12 px; on a phone Fab groups lights "Settings and
  account"; on a phone on its side the Prices sheet's links are in columns (all 16 in view) and the dimmed edge closes it.
  A desktop flyout opened by a click stays open when the pointer leaves or the page is clicked: main (17bb8f9) does the
  same (the owner's design), so it is unchanged.
- Not done: wording (package D); the From/To sliders' thumbs are the browser's own
  (their tracks are now one width).

## Architecture since 26 Nov (read before touching the front end)

- **Since stage 1 (27 Nov), the functions the sections above and below place in `server.py` (`_questions`, `FAR`,
  `_list_duplicates`, `mill_key`, `_state_key` ...) live in `rules/`; `grep -n "def <name>" rules/*.py` finds them.**
  `server.py` is only the web requests.

- `/` serves `web/rightcost.html` + `rightcost.js` + `rightcost.css`: the **shell** (rail, Right cost
  list and detail pages, Library lists, the popup). Hash routes: `#dashboard`, `#pilot`, `#rightcost`,
  `#item/<source|code>`, `#lib/<name>`, the Prices pages (`#yarn`, `#cotton`, `#intake`, `#rates`,
  `#ratecard`, `#costsheets`, `#settings`); `?new=<tab>` after a route is the popup
  (`cost`, `bulk`, `compare`, `pack`).
- **Since stage 4 (27 Nov) there is one front end.** Every other page is its own file in `web/pages/`
  (`dashboard.js`, `pilot.js`, `yarn.js`, `cotton.js`, `intake.js`, `rates.js`, `ratecard.js`, `settings.js`,
  `costsheets.js`; the popup's `cost.js`, `bulk.js`, `compare.js`, `pack.js`), with a stylesheet where it has one.
  A page registers itself with `RP.page("<address>", { title, section, popup, look }, render)` and is loaded by one
  `<script>` line in `rightcost.html` (before `rightcost.js`); `web/pages/common.js` explains it and holds what the
  pages share (`RP.kit` helpers and tables, `RP.state`: the fabric open in Create cost, the list's ticks).
  The shell draws a page under its heading in a box that scrolls by itself (`renderPage`), or as a popup tab;
  a page asks the shell for things through `RP.shell` (`go`, `toast`, `showAlerts`, `alertsChanged`,
  `listChanged`, `popup`). The pages keep the look they had in the frame: `web/pages/common.css` is scoped
  to a page's box (`.pg`), sets back the few shell rules that would reach in, and lays out by the box's own
  width (container queries), as the frame did by its width. The iframe, `/?embed=1`, `web/index.html`,
  `app.js`, `app.css`, `app.py` (Streamlit, `/classic`) and `RIGHTPRICE_UI=classic` are gone; a bookmark of `/classic`
  leads to the app. With users and roles (stage 3) a page offers only what the role may do (`RP.kit.can`), and
  `web/access.js` `PAGE_NEEDS` / `TAB_NEEDS` must name every page (check_server.py checks it, and reads each page's
  calls from `web/pages/*.js` for `PAGE_USES`). The rate master's lists are read afresh for each page and each popup.
  Stage 5's screen parts live in the pages too: the dated yarn rates card on Yarn prices (`RPDated.card`, without its
  form for a role that may not edit rates), "Add as dated yarn rates…" on Bring in prices, and the "rates of" line
  under Create cost's figure; the shell loads `web/dated.js` and `dated.css` (a few of its rules are restated in
  `common.css` so they still win inside a page). Printing Create cost or the pack turns only the printed page light
  (`.pg.paper`), not the shell.
- `check_browser.py` opens every page in Chromium (Playwright) and walks the main paths, stage 5's dated rates, the
  printed type size, and every address for each role (and for a Buyer with each page unticked); it runs in the
  checks job. A crash fails it and keeps the data folder and the servers' logs.
- Lessons that cost time: `replaceChildren` turns arrays and nulls into text (use `fill()` in
  rightcost.js and `RP.kit.fill` in the pages); moving an iframe in the DOM reloads it; numpy numbers break
  JSON responses (convert); edit scripts must match the file's real characters (· — −), not escapes;
  a lost CSS brace silently swallows later rules (`check_server.py` now checks braces).
- Test data for local runs is not in the repository: make a mill sheet with `mill_sheet.COLUMNS` and
  upload it, as the checks do; run the server with a temporary `RIGHTPRICE_DATA` folder so `data/` is
  never touched.

## One shell for every screen (26 Nov, asked by GP)

The app now opens in the shell first built for Right cost, restyled in its own look (forest-green
rail with labelled icons, warm paper background, saffron for the one button to press, Manrope, pill
tabs), deliberately unlike the PLM it was modelled on. Rail: Home (Dashboard | Pilot results), Right
cost, Prices (market prices, rate master and settings, costing and sourcing setup lists). "New cost"
opens a popup with Create cost, Bulk upload, Compare and Negotiation pack as tabs; the list's ⋮ menu
has Download Excel and those four. Light or dark and settings sit under the user icon. The earlier
screens are shown inside the shell in an embedded frame with the shell's palette; a page there that
asks for a costing screen opens the popup instead. `/rightcost` now leads to `/#rightcost`.

## New front end (started 24 Nov 2026)

The "no new web stack" rule was lifted by decision on 24 Nov 2026. The costing engine, the rate
master and every rate are untouched; only the screens changed.

**Stage 1, built:**

- `server.py` (FastAPI) serves a hand-built front end in `web/`, styled after the FarmTicker site:
  dark navy with a green accent, plus a light version, switched in the header.
- Left panel grouped under Costing, Prices, Rates, Analysis; each page has its own address
  (`#cost`, `#rates/Weaving_Rates`, and so on).
- Cost a fabric: live costing as choices change, and a waterfall from yarn to the final price with
  a switch between cost groups and every sub-cost. A group opens into its sub-costs on a click.
- Dashboard cards, header search, phone layout, bulk upload, read-only prices, rate tables, mill
  rate card, settings and pilot results.
- The earlier Streamlit screens run beside it at `/classic`, so rates can still be edited.
- `check_server.py` confirms the server returns the engine's numbers.
- Reviewed cold by a separate reviewer that saw only the running screens (the "elephant and
  goldfish" method); its findings and what was done about each are in the pull request.

**Stage 1 is live** (confirmed on the Azure site, 24 Nov 2026).

**Stage 2, built and merged 24 Nov 2026:**

- Every rate table, the mill rate card tables, the yarn master, the market reference and the
  settings are edited in place. The server refuses text in a number column, a duplicate key, and
  any change after which the example fabric can no longer be costed. The first change of each day
  keeps `Rate_Master backup <date>.xlsx` beside the rate master.
- Cotton prices can be added. "Bring in prices" rebuilds the yarn price intake: Excel, CSV, PDF,
  picture, web page or price service, ending in a review table.
- `/classic` is kept as a fallback only.

**Cost a fabric, redesigned 24 Nov 2026:**

- Numbered steps on the left: fabric content, how it is coloured, yarn, dyeing, weave and
  construction, finish, name and compare. Each step shows only what the earlier choices call for:
  yarn dyeing shades for yarn dyed, a piece shade for piece dyed, a print method for printed,
  nothing for bleached. Finished steps fold to a one-line summary. The cost is on the right and
  updates as choices change; on a desktop the page fits one screen.
- Chart views: bars (the default, one bar per group from zero), waterfall, pie, treemap and line,
  each by cost group or by every sub-cost.
- Fabric content is 100% cotton, poly cotton or linen and filters the yarn list. It is not a cost
  driver in the engine.

**Poly cotton and linen are provisional.** Six yarn rates were added as placeholders
(`yarn_seed.py`): poly cotton 65/35 30s, 40s, 45s at Rs 215, 235, 245 per kg; linen 25, 40, 60 lea at
Rs 750, 900, 1,200. They are guesses, not market figures. Weaving, sizing, dyeing and finishing
rates for those fabrics are the ones measured on 100% cotton. None of this has been checked against
a purchase price.

**Added 24 Nov 2026, evening:**

- A saved costing keeps the choices behind it. From the dashboard it can be opened again in Cost a
  fabric, where it is re-costed on the rates of the day, or deleted.
- The cost view warns when what was typed looks like a slip: width outside 30 to 130 inches, EPI or
  PPI outside 20 to 400, reed space narrower than the cloth or more than 35% wider, weight outside
  40 to 600 g/m2. The cost is still shown.
- `.github/workflows/checks.yml` runs `check_engine.py`, `check_server.py` and a parse of the front
  end script on every pull request. It deploys nothing.

**Room on the screen, and use from a phone (24 Nov 2026, night):**

- The left panel folds to a strip of icons and opens when the pointer or the keyboard reaches it. A
  pin keeps it open. The header and headings are compact. Both are switches under Settings >
  Display and are remembered per device. Pages use the full width.
- On Cost a fabric the heading row is gone; "New fabric" and "Load the example" sit at the top of
  the steps. The example now fits one screen at 1440x900 with nothing scrolled.
- Bars and pie list costs largest first, with a switch back to the order the price is built in.
  Waterfall and line always keep the build order.
- The site can be added to a phone's home screen (web app manifest and icons) and then opens full
  screen from its own icon. It still needs the internet and the sign-in; nothing is kept offline.
- After a deploy the browser now fetches the new screens by itself; no hard refresh.

**Four additions asked for on 24 Nov 2026 (night):**

- **Count systems.** In the yarn step a count can be typed in Ne, Nm, tex, denier, linen lea or
  worsted count. It changes the weight of yarn in the cloth; the rate per kg stays the yarn's. The
  bulk template has the same three columns. This is a typed input beyond EPI, PPI, width and reed
  space, added on request.
- **Compare**, a page of its own under Costing: two saved costings (or the fabric open on Cost a
  fabric) side by side on today's rates, with every group and sub-cost, the difference, a sentence
  naming the three largest differences, and the choices that differ.
- **What has moved.** A saved costing keeps its cost and the rates it used. Opened again, it shows
  what it cost then, what it costs now, and each rate that changed.
- **Print.** A Print button lays the result out for paper or PDF: light colours, inputs and menus
  left off, every table opened, dated.

The four additions had their own cold review after they went live; seven problems were found and
fixed the same night. The ones that could have misled a buyer: Compare kept showing the previous
pair when the same costing was chosen on both sides; a typed count showed nowhere near the price;
changing the count system re-read "40" as 40 tex; and Compare's number columns were off-screen on a
phone. Compare now also warns when the two costings are different fabrics, and shows the two quotes
on their own rows.

**Dashboard, fabric list and yarn what-if (25 Nov 2026):**

- **The mill rate card is MU Arc's, and the reading of it is confirmed.** The price sheet sent on
  25 Nov ("MU Sheet A": MU Brand orders with an MU Arc reference) prices 40s yarn-dyed twill at a
  base price for a standard EPI x PPI, plus a charge for each extra end and each extra pick. That
  is the card's section 1, read as the price change for one end or pick. The sheet also shows no
  volume discount on 40s quality, as the card says.
- **Bulk upload takes a mill's price sheet as it comes** (41 headings, `mill_sheet.py`), as well as
  the RightPrice template. Each row is turned into the tool's choices and costed. On the six rows
  sent, the mill's price is 4.8% to 7.0% above should-cost.
- **One fabric list** replaces saved costings. It sits under Bulk upload, in the mill sheet's
  headings, with should-cost, the mill's price, the gap, and a check that the mill's own sums add up
  (base plus upcharges equals price; upcharge equals difference times the rate; quantity terms;
  C2FO). Rows are ticked to open, compare (two) or remove; the header box selects every row shown.
  "Add to list" on Cost a fabric adds one fabric; opening a row and pressing "Update in list" changes
  it in place. Compare and "what has moved" now work from the list.
- **NYD rows are not guessed.** They are listed with the reason and costed once opened and given a
  route.
- **Yarn what-if.** On Cost a fabric, two sliders move the warp and weft yarn rate and show the new
  price. On the list, a yarn and a percentage re-cost every row. On the dashboard, the same for the
  reference fabric and the list average. Nothing is saved and no rate changes. The cost view also
  states the rupees per metre for each Rs 10 a kilo on warp and weft.
- **Dashboard rebuilt from own data**: (1) price paid and should-cost by fabric type, (2) share of
  each cost group by route, (3) cotton price by year 2022 to 2026, (4) nine questions to ask before a
  negotiation, answered with the buyer's own figures, (5) supplier cost ratios and each supplier's
  gap to should-cost. Saved-costing cards are gone.
- **Not used:** the figures on the web page sent as a reference (a software vendor's article, in
  dollars, unsourced: 100% cotton at $5.40 a metre, more than double the prices paid here). Its three
  panel ideas and its question list were the pattern; the numbers are the buyer's own.
- **Panel 3 is cotton only.** Yarn rates in the tool are of one date, so a fabric cost per metre for
  earlier years cannot be drawn. Dating the yarn rates (next steps) would allow it.
- **Left panel:** the name at the top no longer scrolls out of view in a short window.

**The aim of the tool is a better negotiation with the vendor** (stated 25 Nov 2026). Added for that:

- **A negotiation brief** on Cost a fabric whenever a quote is entered, and one word per row in the
  list (Push, Fair, Below, Ask break-up). It gives the price to open at (the should-cost), the level
  up to which the difference is within the tool's 5% margin of error, and what would have to be true
  for the quote to be right: the yarn rate, the weaving rate per pick, or the mill's margin that
  alone would close the gap. With an order quantity it gives the money at stake.
- **No target where the tool is weak.** If placeholder rates are used, or the tool fits fewer than
  half of past purchases of that fabric type within 10% (or its middle gap is over 6%), the brief
  says to ask for the break-up first and gives the reason. The same rule decides colour everywhere:
  a gap on such a group is marked "tool unsure", never red or green.
- **Money at stake in the list**: gap per metre times order quantity for each row, a total for the
  sheet, and "most at stake first".

A fifth cold review covered the dashboard and the list; fourteen findings, all acted on. The ones
that could have misled a buyer: a yarn move changed the should-cost but left the old gap on screen;
panel 1 showed a gap that did not follow from the two prices beside it (now all three are averages
over the metres bought); green and red sat on fabric types where the tool is known to be weak; a
should-cost carried a small-lot upcharge the mill's sheet did not charge; and the same sheet could
be uploaded twice.

`PER_END`, `PER_PICK` and the C2FO factor in `mill_sheet.py` are the card's figures, used only to
check a mill's sheet. They are not costing rates and are not in the rate master.

**Read but not built: `inputs/Fabric Costing_Final.xlsx`** (the earlier prototype, sent again on
24 Nov). Its rates are placeholders (most cells are 1 or 10), so only its logic is of use. What it
has that RightPrice does not:

| In the workbook | In RightPrice today | Worth building? |
|---|---|---|
| Yarn price from a fibre blend (% of each fibre x fibre price) plus spinning stages | Yarn rate looked up per yarn | Only if fibre prices are tracked; a bought-yarn rate is firmer |
| Count systems: Ne, Nm, Tex, Denier, Worsted, Lea | Built 24 Nov: all six can be typed | Done |
| Weaving cost from the loom: speed x weave speed factor x efficiency, against loom cost per hour | A rate per pick by weave and route, calibrated on purchase orders | As a cross-check beside the calibrated rate, once real loom costs per hour are known |
| Shaft count as a multiplier on weaving | Rate card shaft charge in Rs per metre | Already covered |
| Sizing as pick-up % x size cost per kg | A rate per kg of warp | Same result; no change needed |
| Process loss % on dyeing and on finishing separately | One process wastage % | Not without data |
| Overheads as named lines (electricity, rent, utilities, maintenance), packing, shipping, marketing | One overhead % and one margin % | Not for an ex-mill should-cost |
| GSM = (EPI / warp count + PPI / weft count) x 25.64 | Weight worked out from the yarn in the cloth | Same idea; the tool's is the fuller version |
| Minimum order quantity noted, not calculated | Order size slabs and rate card quantity bands | Already covered |

The Scribd document linked from that workbook could not be opened from the build session.

**Open on the front end:**

1. Real yarn rates for poly cotton and linen, and process rates for those fabrics.
2. The web page and price service routes of the intake were not tried against a real site.
3. Several people editing rates at the same moment: the last save wins.

## Also in other notes and the history

Sections that mention this block's files (`rightcost.html`, `shell-base.js`, `phone.js`, `phone.css`, `offline.js`, `sw.js`, `manifest.webmanifest`, `icons`, `blocks.js`):

- [UI package D: plain words, one style, Create cost's checks (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-uiD)](FE-Kit.md#ui-package-d-plain-words-one-style-create-costs-checks-30-nov-2026-branch-claudesleepy-dirac-dknzrp-uid) (FE-Kit)
- [UI package A: Right cost made readable (30 Nov, branch claude/sleepy-dirac-dknzrp-uiA)](FE-RightCost-List.md#ui-package-a-right-cost-made-readable-30-nov-branch-claudesleepy-dirac-dknzrp-uia) (FE-RightCost-List)
- [Named blocks, step 1: the map (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-blocks1; GP approved)](DOCS.md#named-blocks-step-1-the-map-1-dec-2026-branch-claudesleepy-dirac-dknzrp-blocks1-gp-approved) (DOCS)
- [Where things stand](../HISTORY.md#where-things-stand) (history)
