# FE-Rates-Shared: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-rates-shared). What the pages of Rates and settings share (`web/pages/rates-shared.js`, `web/pages/rates-shared.css`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## IA v3 part F's screens: a rate card per mill (9 Dec 2026, branch claude/peaceful-gates-22pf80-t4-screens; GP's spec docs/specs/ia-v3.md part F, picture 03, answers 24 to 40 with GP's 26, 33 and 35, GP's answer 2 before the build; not merged)

`RPRates.picker(onPick, opts)`: a page with mills of its own passes `opts.list`, `opts.add`, `opts.store` (where the pick is kept this visit) and `opts.note`; `RPRates.setMill`. Each item carries `data-mill`. A picked mill no longer listed (a card removed) goes back to Standard rates and the page is drawn again. Checked: check_browser millcards, rates.

## IA v3 part E, Rates and settings (9 Dec 2026, branch claude/peaceful-gates-22pf80-t3-rates; GP's spec docs/specs/ia-v3.md part E and the check round's answers; not merged)

A new block (IA v3 part E, track 3): `RPRates.info` (the ⓘ that holds a page's or a table's explanation, CLAUDE.md rule 5), `RPRates.bar` (the page's one line, its ⓘ, and on the right the Mill picker), `RPRates.picker` (the Mill picker, E6: "Standard rates" only until the mill cards; track 4 plugs in through `RPRates.cards.list()` for the mills with a card and `RPRates.cards.add(anchor, done)` for "+ Add a mill's card", offered with do:edit_rates; the pick is `RPRates.mill()`), and `RPRates.chips` (chips each holding one or more rate tables one under the other with a small heading, one Edit a chip with one Save that saves only the tables changed, or a chip that draws its own part; the address names the chip, an old address naming a table opens the chip that holds it). Screens only: every table is read and saved through the same addresses as before. Checked: check_browser rates; check_server access.
