# FE-Rates-Shared: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-rates-shared). What the pages of Rates and settings share (`web/pages/rates-shared.js`, `web/pages/rates-shared.css`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## No sideways scroll of the page (13 Dec 2026, branch look13-track6-fixes; GP's fix 3)

- **web/pages/rates-shared.css:** the sheet's columns may wrap (a column with no room goes under the others) instead of
  widening the page: the rate card at 1366 px with Windows scroll bars, Freight charges. The rate card's sheet tabs slide
  sideways only (no small up-and-down scroll box). Pages: Mill rate card, Freight charges, Calculation settings.

## Stage 1 review fixes (12 Dec 2026, branch dec11-stage1; the cold review of stage 1; not merged)

Confirm review: the pass of an answered question is used up by the router (an in-page go to the same address no longer asks twice); the page already open picked again in the menu is not asked about at all: the shell keeps that page with its boxes. A question raised by Back goes Back again on Discard (the Navigation API's traverse), so the next Back does not return to the sheet. RP.holdRoute(to, replace) and RP.holdRoute.wants(to) for the phone's menu sheet; RPRates.go(address) goes on without asking again. Checked: check_browser section "rates" (same-page menu click, Discard and Save).

Leaving with unsaved boxes by an address change (the side menu, the phone's bottom bar, Back, an in-page link) now asks first, until the router's own RP.beforeLeave (track 1) is there: RP.holdRoute, called by the router before it draws a page, puts the sheet's address back as a step of its own (so the next Back asks again) without drawing anything, then asks Stay / Discard / Save; Discard or a Save that went through goes on to the address asked for. With RP.beforeLeave there, holdRoute does nothing. RPRates.leaveTo(address): an in-page link or tab asks once, then goes. A tap beside the question is Stay. A mill's sheet sends only the rows with a changed figure (cardRows): a row not touched is never written onto the card as Standard's figures were when the page was read. Checked: check_browser section "rates" (the menu-leave question: Stay keeps the figure, Back asks too, Discard leaves).

## Dec 11 review fixes: one number rule, a figure that is not a number named (12 Dec 2026, branch dec11-t3-sheets; the lead's cold review; not merged)

One number rule for a typed figure: RP.kit.typedNumber (FE-Kit), the twin of the server's rules/rates.py typed_number. A plain decimal, commas only as real grouping (Indian 1,23,456.50 or Western 123,456.50); never "1,45", "0x10", "1e2" or Infinity. A box holding such a figure is marked (red edge, aria-invalid) and Save refuses it, naming the card, the column and the row; nothing is sent. A mill sheet's % figure typed back to Standard's shown value counts as Standard's and sends Standard's exact stored figure. A % figure stored as text is read as a number before it shows. A column's readonly may be a function of the row.

## Dec 11 parts E, F, G: one editing engine for the three sheets (12 Dec 2026, branch dec11-t3-sheets; GP's spec docs/specs/dec11.md parts E, F, G, answers 2a, 3a, 4a, 5a; not merged)

The chips, the one Edit a chip and the Mill picker go. `RPRates.sheet()` holds a page's tables and draws each card (`view`): every figure a box for do:edit_rates (plain words for everyone else), each box as wide as the longest figure of its column, a changed box yellow (--rp-edited), a Placeholder a white box with an amber edge and ⚠ ("Placeholder: no data behind it" on hover), Class_Defaults' fractions shown as % (a figure not changed sent back exactly as read), Indian commas typed or shown, Tab / Shift+Tab, Enter down a column, Esc back to the last saved figure, + Row and × where a page allows, a mill's figures shaded aqua with "Std <figure>". `RPRates.actions()`: "Save · N changes", Undo changes, the one source line when a changed table needs one, a blank new figure refused naming the card and the row, the Save first sent as a check (answer 2a: "This row's other figures will count as checked too" when placeholders would clear), 409 shown with the boxes kept. `RPRates.guard()` / `confirmLeave()`: unsaved changes ask Save, Discard or Stay before another sheet tab or page (RP.beforeLeave when the router has it, else the browser's own warning). `RPRates.ui`: small button, link, drop-down, box and pop-up helpers (today's FE-Kit pieces, to swap to Web Awesome later). `info` and `bar` as before. On a phone: one column, wide tables scroll inside their card, long words wrap.

Checked: blocks_check ALL OK, node --check, ruff; check_browser with RIGHTPRICE_CHECK_BLOCKS=FE-Rates-RateCard,FE-Rates-Shared,FE-Rates-Freight,FE-Rates-Settings (three shards), its sections "rates" (checks/rates_browser.py, rewritten for the sheets: items 2, 5, 6, check 17's column fit at 1366 x 900, the old addresses, an iPhone 13; checks/rate_conflict_browser.py: two tables typed, someone saving meanwhile, neither saved, both kept) and "millcards" (checks/millcards_browser.py, rewritten: items 3 and 4); Qlty-1 177.16 before and after on the made-up rates.

## Look v2 frame pass: the leftovers between the shared files and the pages (10 Dec 2026, branch look-frame; GP's "Look v2" in CLAUDE.md rule 5, after the cold UI/UX review; not merged)

- The one-left-edge workaround for its pages is gone (FE-Kit's shared rule); Mill cost sheets' and Create cost checks' rules moved to their own files.

Checked: blocks_check ALL OK, ruff, node --check; check_browser (RIGHTPRICE_CHECK_BLOCKS=FE-Shell,FE-Kit, three shards), with section 1's new checks "Look v2 frame pass:" (one left edge, Purchases' one tab row, the offline wording).

## Look v2, step 2, the rates group (10 Dec 2026, branch look-g3; GP's approval of the cold UI/UX review of 10 Dec 2026; not merged)

One left edge for every Rates and settings page (the page's extra 16 px inset taken off, so the line and the cards start where the title starts). Its own 13 px font sizes and the table headings' text-transform and letter-spacing overrides dropped (the shared scale and step 1's header rule apply). Holds Mill cost sheets' and Create cost checks' few rules until they have style files of their own. The ⓘ's words keep their own case beside a heading shown in capitals; the ⓘ on a phone no longer reaches past the right edge. checks/rate_conflict_browser.py reads a table heading's words as written (text_content), as the heading may now be shown in capitals. Screens only: no request, rate, rule or figure changes. Checked: blocks_check, ruff, node --check, check_browser for the Rates blocks; screenshots before and after at 1280, 1440, 1920 and on an iPhone 13 on a throwaway app with made-up data.

## Two saves of the rates at once: one refused, no change lost (10 Dec 2026, improvement round track 1; not merged)

A chip's one Save sends the oldest rate version its tables were read at, moved on by each of its own saves, so someone else's save since is refused (409) with the plain words and what was typed stays on screen.

Checked: check_server's part "rates" (checks/rate_conflict_checks.py: two saves from the same version give one success and one 409 with the first change kept, also inside the write itself; a stale cotton price refused; six requests after a change read the rate master once), check_browser's section "rates" (checks/rate_conflict_browser.py: the 409 shown on a Rate card chip, every typed figure kept, nothing saved).

## IA v3 part F's screens: a rate card per mill (9 Dec 2026, branch claude/peaceful-gates-22pf80-t4-screens; GP's spec docs/specs/ia-v3.md part F, picture 03, answers 24 to 40 with GP's 26, 33 and 35, GP's answer 2 before the build; not merged)

`RPRates.picker(onPick, opts)`: a page with mills of its own passes `opts.list`, `opts.add`, `opts.store` (where the pick is kept this visit) and `opts.note`; `RPRates.setMill`. Each item carries `data-mill`. A picked mill no longer listed (a card removed) goes back to Standard rates and the page is drawn again. Checked: check_browser millcards, rates.

## IA v3 part E, Rates and settings (9 Dec 2026, branch claude/peaceful-gates-22pf80-t3-rates; GP's spec docs/specs/ia-v3.md part E and the check round's answers; not merged)

A new block (IA v3 part E, track 3): `RPRates.info` (the ⓘ that holds a page's or a table's explanation, CLAUDE.md rule 5), `RPRates.bar` (the page's one line, its ⓘ, and on the right the Mill picker), `RPRates.picker` (the Mill picker, E6: "Standard rates" only until the mill cards; track 4 plugs in through `RPRates.cards.list()` for the mills with a card and `RPRates.cards.add(anchor, done)` for "+ Add a mill's card", offered with do:edit_rates; the pick is `RPRates.mill()`), and `RPRates.chips` (chips each holding one or more rate tables one under the other with a small heading, one Edit a chip with one Save that saves only the tables changed, or a chip that draws its own part; the address names the chip, an old address naming a table opens the chip that holds it). Screens only: every table is read and saved through the same addresses as before. Checked: check_browser rates; check_server access.
