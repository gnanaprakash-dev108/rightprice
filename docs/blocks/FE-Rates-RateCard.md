# FE-Rates-RateCard: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#fe-rates-ratecard). Prices > Mill rate card (`#ratecard`, `web/pages/ratecard.js`).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## IA v3 part E, Rates and settings (9 Dec 2026, branch claude/peaceful-gates-22pf80-t3-rates; GP's spec docs/specs/ia-v3.md part E and the check round's answers; not merged)

Today's Rate tables and Mill rate card pages are one tab, Rate card (E1, E2; picture 03): chips in costing order, Yarn dyeing · Sizing · Weaving (Weaving_Rates, Weaving_Uplifts, Dobby_Charges, Weft_Options) · Dyeing and printing (Piece_Dyeing, Print_Methods) · Finishing · Wastage, overhead and margin (Class_Defaults, Mill_Tier) · Order quantity (Quantity_Terms, Order_Slab) · Mill sheet terms; each of the 14 tables once, several to a chip one under the other with a small heading, one Edit a chip (one Save; only the tables changed are saved, each its own version as before). Who last saved the rates and Go back as before. The Mill picker at the top right holds Standard rates until the mill cards (part F). `web/pages/rates.js` (the old Rate tables page) is gone; `#rates`, `#rates/<table>`, `#ratecard/<table>`, `#settings/Mill_Tier` and `#settings/Order_Slab` open the chip that holds the table (GP's answer 16). The explanations went behind an ⓘ (CLAUDE.md rule 5). Opens with page:rates (E7). Rates, tables and how they are saved unchanged. Checked: check_browser rates, p2, 2-prices; check_server access.

## One block per page (7 Dec 2026, branch split-prc; GP: "one block per page"; not merged)

A block of its own since 7 Dec 2026 (one block per page), its code moved as is. Its history before then is in [FE-Prices-Shared](FE-Prices-Shared.md).

# Merged in: FE-Prices-RateTables (its history as written)

### One block per page (7 Dec 2026, branch split-prc; GP: "one block per page"; not merged)

A block of its own since 7 Dec 2026 (one block per page), its code moved as is. Its history before then is in [FE-Prices-Shared](FE-Prices-Shared.md).
