# FE-Market-Yarn: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-market-yarn). Prices > Yarn prices (`#yarn`, `web/pages/yarn.js`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Fill from web indices (19 Dec 2026, branch claude/project-thread-8vm3c5; GP, 18 Dec 2026; not merged)

- A past month with no prices shows, beside Migrate yarn price data, "Fill from web indices" for an Admin (the page's `web_fill`):
  a popup with From / To months, the dry run as one table (Month when a range · Yarn · Rs/kg proposed · Series · Index then →
  anchor, or why none), "N proposed · from <anchor> prices", the rule behind ⓘ, and one Save. A price filled this way shows ⚠
  in aqua before its Rs/kg, its Basis on hover. Styles in `web/pages/yarn.css`.

## Yarn prices by year and month (14 Dec 2026, branch yarn-month-page, track 2 of "Yarn prices by month"; not merged)

- GP (14 Dec 2026): one table per month, Year (from 2010) and Month at the top with the month as the sub-heading; prices
  edited in the table; a month with no prices offers "Migrate yarn price data"; the upload in the table's format; Rs 1 =
  no price yet (Ask break-up); a Similar names column; Dye charge for later; no chips, no unused space.
- Built Y1-Y9 of the spec: the chips, Edit, both editors and the folded cards are gone (no data deleted; the MCP tools and
  `/api/blend-yarns` stay); one bar (Year · Month · "December 2026" · "N yarns · M at Rs 1 (ask price)"; for an editor
  "N changed · Undo · Save", Upload, Template); RP.table with Yarn (pinned) · Similar names · Composition · Count ·
  Resultant count in Ne · Rs/kg · Dye charge (Rate date, Basis, Confirmed gone), a ⚠ before a placeholder's Rs/kg;
  search over Yarn, Similar names, Composition and Count (an exact search by any similar name too); filters Composition and
  "Rs 1 (no price yet)"; boxes for Rs/kg, Dye charge and Similar names (aqua once changed), one Save; leaving with unsaved
  boxes asks first (the shell's RP.beforeLeave); Migrate popup (opens by itself for an editor); Upload popup; ⋮ Fibre
  factors and Change history popups; ⓘ one line; a phone's card per yarn with its Rs/kg box.
- The table spans the page's width (GP: no unused room): the room left in the card goes to Yarn, Similar names,
  Composition and Count, from their fitted widths, at each drawing and resize; the heading row is sticky while the columns
  fit the card.
- D6: `#yarn/blends`, `#yarn/cotton` and `#blendyarns` open this month (`#yarn`); `#yarn/<YYYY-MM>` keeps the month.
- The month's API (`/api/yarn-prices...`) is the server track's (R1-R6); the page was built and checked against it answered
  in the browser (checks/market_browser.py YarnMock).
- check_browser: the offline check presses Upload (was Edit); the dated rate is entered through `POST /api/dated-rates`
  (the card is gone from this page); the print check reads the first Yarn; the roles check reads Upload as "edit rates".
- Checked: market section alone 14 of 14 OK (on the mock); blocks_check ALL OK; ruff; node --check. Pictures:
  reviews/yarn-month-dec14/before and after.
- After yarn-month-rules was merged in (14 Dec 2026): run on the real server. Fixed: after a search or filter FE-Kit puts
  the columns back to their fitted widths, and the stretch to the card's width was lost until a resize; it now stretches
  again after each of FE-Kit's resizes. Added `yarn_real`, the page end to end with no mock (this month's first-filled rows,
  one Rs/kg saved and put back, an empty past month migrated, a made-up upload with one bad row listed by number). Market
  section 21 of 21 OK. Pictures retaken against the real server.

## Chips in one row on a phone (13 Dec 2026, branch look14-b, look review package B; not merged)

- GP: the chips All · Cotton · ... wrapped on a phone; they go through `RP.kit.chipRow`: one sliding row, the picked one in view.

## One scroll (13 Dec 2026, branch look13-track6-fixes; GP's fix 3)

- The table asks for `grow: true` (FE-Kit's ag-table.js): its box is as tall as its rows, the page the one scroll, no small
  scroll box inside the card. Rs/kg no longer cut (FE-Kit: AG Grid's scroll bars counted, columns measured again once the
  fonts are in).

## Plain before Siro; dated rows left out (12 Dec 2026, part K after the second review; track 6, branch dec11-t6-yarn; not merged)

The "prices will be removed" question also covers a priced row deleted, or renamed and blanked.

## A yarn with no price yet after the cold review (12 Dec 2026, part K; track 6, branch dec11-t6-yarn; not merged)

Edit › Save of the yarn master that blanks a priced yarn's Rs/kg asks first: "N prices will be removed: <yarns>. Go on?"

## Yarn prices in GP's yarn list format; a yarn with no price yet (12 Dec 2026, GP, part K; track 6, branch dec11-t6-yarn; not merged)

Part K (GP, 12 Dec 2026): the table reads Composition (pinned) · Count · Resultant count in Ne · Rs/kg, in that order (Yarn, Rate date, Basis and Confirmed in Columns, hidden at first); a placeholder's rate has a ⚠ before it (its Basis on hover); a yarn with no price yet has Rs/kg blank, sorted last, and "No price yet" in grey on a phone's card; ⋮ Export as shown (POST /api/lists/yarn-prices/download). Edit on All: Bring in a yarn list (a file, and the source of its prices), and after it one line of what it did and the rows not added. Checked: checks/market_browser.py (check 14 and check 16 on the screen).

## Look v2 frame pass: the leftovers between the shared files and the pages (10 Dec 2026, branch look-frame; GP's "Look v2" in CLAUDE.md rule 5, after the cold UI/UX review; not merged)

- Its one-left-edge workaround is gone (FE-Kit's shared rule does it for every page).

Checked: blocks_check ALL OK, ruff, node --check; check_browser (RIGHTPRICE_CHECK_BLOCKS=FE-Shell,FE-Kit, three shards), with section 1's new checks "Look v2 frame pass:" (one left edge, Purchases' one tab row, the offline wording).

## Look v2, step 2: Market prices (10 Dec 2026, branch look-g2; GP's approval after the cold UI/UX review; not merged)

The table sits straight on the page, no longer in a card of its own (no card inside a card), and the page's box adds no left or right inset, so chips, toolbar and table share the title's left edge (`.pg:has(> .yarnp)`). The table's own 12.5 px and 13 px sizes and the 800 weight of its headers removed (the shared scale holds). On a phone a row's tick box has a 44 px hit area. Checked: blocks_check ALL OK, ruff, node --check, check_browser for the Market blocks; screenshots before and after at 1440 and on an iPhone 13 (made-up data).

## IA v3 part D, Market prices (9 Dec 2026, branch claude/peaceful-gates-22pf80-t2-market; docs/specs/ia-v3.md D1-D11, picture 02, check round 36; not merged)

Yarn prices is one table of the yarn master on Right cost's table (RP.table with the rows in the browser: the WFX toolbar, saved views, the Columns panel; Confirmed and Ne hidden there), with the chips All · Cotton · Blends and other fibres (cotton: a blend starting with Cotton or Organic Cotton; the made-up master 45 = 27 + 18) and Edit above it (GP's answer 1). Edit on All or Cotton is the yarn master's editor as before; on Blends it is the Blend yarns page's functions, moved as they were (a rate confirmed with its source, Add a yarn, the template, the fibre factors), saving through the same addresses. Dated yarn rates, the market reference, master against market, the prices asked for and every change are folded cards under the table, drawn when opened. `web/pages/blendyarns.js` removed (`#blendyarns` opens `#yarn/blends`); the page's own look in `web/pages/yarn.css`. The explanations moved behind the ⓘ beside the title. Checked: check_browser market (45/27/18, a blend rate confirmed in Edit saved as the Blend yarns page saved it).

## One block per page (7 Dec 2026, branch split-prc; GP: "one block per page"; not merged)

A block of its own since 7 Dec 2026 (one block per page), its code moved as is. Its history before then is in [FE-Prices-Shared](FE-Prices-Shared.md).

# Merged in: FE-Prices-BlendYarns (its history as written)

### One block per page (7 Dec 2026, branch split-prc; GP: "one block per page"; not merged)

A block of its own since 7 Dec 2026 (one block per page), its code moved as is. Its history before then is in [FE-Prices-Shared](FE-Prices-Shared.md).
