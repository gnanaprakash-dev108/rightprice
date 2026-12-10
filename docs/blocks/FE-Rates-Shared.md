# FE-Rates-Shared: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-rates-shared). What the pages of Rates and settings share (`web/pages/rates-shared.js`, `web/pages/rates-shared.css`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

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
