# FE-Rates-RateCard: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-rates-ratecard). Prices > Mill rate card (`#ratecard`, `web/pages/ratecard.js`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## The saved line (17 Dec 2026, branch claude/project-thread-a0atyo; GP's 17 Dec 2026 plan "Market prices like a trading app", stage 1; not merged)

The line reads "Saved 15 Dec 2026, 12:39 AM" (and "by <name>" when known); the change note shows only in Versions (FE-Kit's savedLine; a mill's card the same in its ⓘ). The packed-columns layout unchanged.

## "PPI is" dropped (16 Dec 2026, branch claude/newcost-elements; GP's card "Drop the setting, keep today"; not merged)

A mill's Finishing card no longer holds the mill's Finishing shrinkage box (`shrinkLine` and `.rc-shrink` gone). Checked: checks/millcards_browser.py.

## GP's cost table, stage 2 (14 Dec 2026, branch rc14-tables; FE-Rates-Ratecard brief parts T, M; GP's answers Q1-Q6; not merged)

The cards in GP's order: Warp crimp, Yarn and process wastage, Reed width, Weaving (shown in paise, kept in Rs a pick),
Warping and sizing, Yarn dyeing, Piece dyeing, Dyeing process by fibre, Printing, Finishing, Finish top-ups, Corduroy and top
beam, Overhead margin process wastage (one card), then Weft options, Mill tiers, Order quantity, Order size slab, Mill sheet
terms. Pattern and loom uplifts are off the screen. A mill's Finishing shrinkage sits under Finishing. Old addresses open the
new tables.

## Rate card: no empty space (14 Dec 2026, branch rc14-layout; GP's brief part L, layout only)

- The three flex columns replaced by one packed container (`columns: 3 330px`): 3 columns at 1366 px, 2 at about 1100 px, 1 on a
  phone; the browser balances them; the cards keep E2's order. Each card fills its column (padding 10px 12px) and its table fills
  the card: words columns take the room and wrap (never "…" here), figure columns `width: 1%` with the box at the right; rows
  2 px top and bottom. A grey line under the title gives the unit where today's headings name it (Finishing's repeated
  "Rs/kg" moved there). A mill's sheet the same (aqua "differs" and "Std" kept). Freight charges and Calculation settings
  unchanged (rules scoped to `.rc-cols` in ratecard.css; rates-shared untouched).
- checks/rates_browser.py: the cards read in order from `.rc-cols`, 3 columns at 1366 x 900; check 17 on the Rate card checks
  each table fills its card (C8: 24 px at most) instead of its column widths.

## Who saved it, by name (13 Dec 2026, branch look13-track6-fixes; GP's fix 2)

- A mill card's "last saved ... by" and its versions show the person's name, the address in the hover (else the address).
- ratecard.css: the columns start from their least width, so at 1366 px with scroll bars that take room the third column goes
  under the others instead of a sideways scroll at the page's foot (GP's fix 3).

## Stage 1 review fixes (12 Dec 2026, branch dec11-stage1; the cold review of stage 1; not merged)

Confirm review: + Create new asks about unsaved boxes when Create is pressed, before the card is made (Stay: nothing made), and then goes to the new card without asking again.

A mill's sheet's Save sends only the rows with a changed figure, and the rate version it read Standard at (base_version, GET's rates_version): Standard saved meanwhile is refused (409, "Standard rates were saved meanwhile"), nothing saved. The sheet tabs ask through RPRates.leaveTo. Checked: check_server part "sheets"; check_browser sections "rates" and "millcards".

## Dec 11 part E: Mill rate card as one sheet, a sheet tab per mill (12 Dec 2026, branch dec11-t3-sheets; GP's spec docs/specs/dec11.md part E, pictures 03-07, answers 2a and 4a; not merged)

The 14 tables on one sheet in 3 columns (E2's order and screen headings; Class_Defaults as Crimp & wastage, Overhead and margin and Process wastage), Basis, Note, Weft crimp (old method) and the Reference column off the screen (a new Mill sheet terms row shows its Reference column). Sheet tabs: Standard, each mill with a card A to Z with "N differ", + Create new (a pop-up: the supplier list searched, a mill with a card not pickable, Copy from Standard or a card). A mill's sheet at `#ratecard/mill/<key>`: the same sheet, a figure that differs shaded aqua with "Std <figure>", no + Row or ×, its Finishing shrinkage on its Finishing card, the line "<Mill> · N rates differ from Standard ⓘ", Remove card before Versions. One Save on Standard: PUT /api/tables (one rate version, the source as the changed rows' Basis); on a mill's sheet: the card's save. A new Class_Defaults row copies its off-screen Weft crimp from the first row of its Weave group. Old addresses: `#ratecard/<table or old chip>` opens Standard scrolled to that table.

Checked: blocks_check ALL OK, node --check, ruff; check_browser with RIGHTPRICE_CHECK_BLOCKS=FE-Rates-RateCard,FE-Rates-Shared,FE-Rates-Freight,FE-Rates-Settings (three shards), its sections "rates" (checks/rates_browser.py, rewritten for the sheets: items 2, 5, 6, check 17's column fit at 1366 x 900, the old addresses, an iPhone 13; checks/rate_conflict_browser.py: two tables typed, someone saving meanwhile, neither saved, both kept) and "millcards" (checks/millcards_browser.py, rewritten: items 3 and 4); Qlty-1 177.16 before and after on the made-up rates.
## No finishing shrinkage on the warp (12 Dec 2026, GP; track 6, branch dec11-t6-yarn; not merged)

GP, 12 Dec 2026: no finishing shrinkage on the warp. A header comment only (`web/pages/ratecard.js`).

## Look v2, step 2, the rates group (10 Dec 2026, branch look-g3; GP's approval of the cold UI/UX review of 10 Dec 2026; not merged)

One left edge (the page's line and its card start where the title starts: FE-Rates-Shared); its own 13 px sizes dropped (the line over a mill's chip, the source box's label). Screens only: no request, rate, rule or figure changes. Checked: blocks_check, ruff, node --check, check_browser for the Rates blocks; screenshots before and after at 1280, 1440, 1920 and on an iPhone 13 on a throwaway app with made-up data.

## IA v3 part F's screens: a rate card per mill (9 Dec 2026, branch claude/peaceful-gates-22pf80-t4-screens; GP's spec docs/specs/ia-v3.md part F, picture 03, answers 24 to 40 with GP's 26, 33 and 35, GP's answer 2 before the build; not merged)

The Mill picker's mills come from here (`RPRates.cards.list` and `.add`): Standard rates, each mill with a card ("own card · N differ", the whole card's count, answer 38) and "+ Add a mill's card" for whoever may edit rates (the mill chosen from the supplier list in a small dialog, answer 40; the card copied from Standard and picked at once). With a mill picked (`GET /api/mill-cards/{key}`) each chip shows its tables with Standard's figure, the mill's and a Difference column; a figure the same as Standard reads a grey "same" (GP's answer 2); a line on top counts the chip's rates that differ (answer 38); Basis shows a changed figure's source. Edit on a mill's chip: each figure as an input beside Standard's, each row's Basis and one "Where the new figures come from" box; Save sends the chip's changed tables in one request (one version; the server keeps only the figures that differ from Standard, answer 24, each with its source, answer 25); nothing changed keeps no version. The Finishing chip holds the mill's Finishing shrinkage (GP's answer 35). Remove card (do:edit_rates, answer 39); who saved the card and its earlier versions with Go back (do:restore_rates, as the rate master's). Its own style file `web/pages/ratecard.css`. With no card the page is as before. Checked: check_browser millcards, rates.

## IA v3 part E, Rates and settings (9 Dec 2026, branch claude/peaceful-gates-22pf80-t3-rates; GP's spec docs/specs/ia-v3.md part E and the check round's answers; not merged)

Today's Rate tables and Mill rate card pages are one tab, Rate card (E1, E2; picture 03): chips in costing order, Yarn dyeing · Sizing · Weaving (Weaving_Rates, Weaving_Uplifts, Dobby_Charges, Weft_Options) · Dyeing and printing (Piece_Dyeing, Print_Methods) · Finishing · Wastage, overhead and margin (Class_Defaults, Mill_Tier) · Order quantity (Quantity_Terms, Order_Slab) · Mill sheet terms; each of the 14 tables once, several to a chip one under the other with a small heading, one Edit a chip (one Save; only the tables changed are saved, each its own version as before). Who last saved the rates and Go back as before. The Mill picker at the top right holds Standard rates until the mill cards (part F). `web/pages/rates.js` (the old Rate tables page) is gone; `#rates`, `#rates/<table>`, `#ratecard/<table>`, `#settings/Mill_Tier` and `#settings/Order_Slab` open the chip that holds the table (GP's answer 16). The explanations went behind an ⓘ (CLAUDE.md rule 5). Opens with page:rates (E7). Rates, tables and how they are saved unchanged. Checked: check_browser rates, p2, 2-prices; check_server access.

## One block per page (7 Dec 2026, branch split-prc; GP: "one block per page"; not merged)

A block of its own since 7 Dec 2026 (one block per page), its code moved as is. Its history before then is in [FE-Prices-Shared](FE-Prices-Shared.md).

# Merged in: FE-Prices-RateTables (its history as written)

### One block per page (7 Dec 2026, branch split-prc; GP: "one block per page"; not merged)

A block of its own since 7 Dec 2026 (one block per page), its code moved as is. Its history before then is in [FE-Prices-Shared](FE-Prices-Shared.md).
