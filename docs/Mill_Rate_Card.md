# Mill rate card

Received 23 November 2026, pasted as text. The mill is MU Arc (confirmed 25 November 2026).
All figures are rupees; the "$" signs in the original were cell formatting.

Built into the tool on 24 November 2026 as optional upcharges (sections 2 to 7); see the end of this
page for how each section is used. Section 1 is not used in the calculation.

Confirmed on 25 November 2026 by a price sheet carrying the mill's reference: the per-end and
per-pick figures are the price change for one extra end or pick over a standard construction.

The figures on this page are MADE UP (GP, 4 Dec 2026, "Repo clean-up"): a mill's real card is data and
stays in the server's rate master. They match the starting tables in rate_card.py and the made-up
rate master (tools/make_up_masters.py, sheet Mill_Sheet_Terms for section 1).

## 1. End and pick

| Item | Rs |
|---|---|
| Cost per end | 0.70 |
| Cost per pick, up to 90 picks | 1.05 |
| Cost per pick, above 90 picks | 1.15 |

## 2. Dobby (Rs per metre)

| Item | Rs |
|---|---|
| Dobby up to 8 shafts | 0 |
| Dobby 9 to 12 shafts | 6 |
| Dobby 13 shafts and above | 9 |
| Dobby top beam, up to 8 shafts | 12 |
| Dobby top beam, 9 to 12 shafts | 18 |
| Dobby top beam, 13 shafts and above | 21 |

## 3. Finish (Rs per metre)

| Finish | Rs |
|---|---|
| ETI | 6 |
| Easy Care | 5 |
| LA | 12 |
| LA + MC | 26 |
| LA + MXL | 28 |
| Immaculate | 30 |
| Peach | 6 |
| Aero | 4 |
| Carbonium | 7 |
| Diamond Peach | 6 |
| Diamer | 4 |
| Apricot Touch | 7 |
| Emerised | 6 |
| Cool Touch | 12 |
| MU Silk | 6 |
| Silk Protein / Silk touch | 7 |
| Evershine | 8 |
| Prepress | 28 |
| Liquid Cotton | 6 |
| Teflon | 25 (branded and non-branded) |

## 4. Minimum order upcharge

Yarn dyed: minimum 800 m per colour per design.

| Quantity | Upcharge |
|---|---|
| 700 to 799 m | 3% |
| 600 to 699 m | 6% |
| 500 to 599 m | 9% |

Prints: minimum 1,000 m per design; no orders below it.
Piece dyed (solid): minimum 1,000 m per colour; no orders below it.

## 5. Chambray

Dyed weft: Rs 8 per metre.

## 6. Volume discount, at fabric code level

| Quantity | Discount |
|---|---|
| 2,000 to 3,999 m | Rs 3 per metre |
| 4,000 to 6,000 m | Rs 4 per metre |
| Above 6,000 m | Rs 5 per metre |

Not applicable for 40s quality, split deliveries or EOSS.

## 7. Print upcharges

| Method | Rs per metre |
|---|---|
| Rotary print | 14 |
| Digital print | 36 |

## How the tool uses the card

| Section | In the tool | Rate master sheet |
|---|---|---|
| 1. End and pick | Not in the costing. Used to check a mill's price sheet (EPI and PPI upcharges); kept per mill in the rate master since 25 Nov 2026 | `Mill_Sheet_Terms` |
| 2. Dobby | Drop-downs "Dobby shafts" and "Top beam". The six figures are shafts (0, 6, 9) plus top beam (12) | `Dobby_Charges` |
| 3. Finish | The "Finish" drop-down. Finishing per kg stays at the Normal rate; the named finish adds the card's Rs per metre | `Finishing_Rates`, column "Upcharge Rs per metre" |
| 4. Minimum order upcharge | Drop-down "Rate card quantity", bands 500 to 799 m, yarn dyed only | `Quantity_Terms` |
| 5. Chambray | Drop-down "Weft (yarn dyed)": Dyed, Undyed, or "Chambray, dyed weft" at Rs 8 per metre in place of the per-kg dyeing | `Weft_Options` |
| 6. Volume discount | Drop-down "Rate card quantity", bands from 2,000 m. No discount when warp and weft are both 40s | `Quantity_Terms` |
| 7. Print upcharges | Drop-down "Print method", optional. Not selected: a printed fabric stays on the calibrated printing rate per kg. Rotary or Digital: the card's Rs per metre is used instead, and the cloth carries preparation at the RFD rate (a placeholder) | `Print_Methods`, `Piece_Dyeing` |

Rules that follow from the card:

- Every item is rupees per metre on the price and is not marked up. The small-lot percentage is taken
  on the whole price.
- A rate card quantity band takes the place of the order size slab (Settings: "Order size slabs with
  rate card quantity" = Replaced). The slabs were measured from purchase orders without the card and
  already hold whatever small-lot premium and volume discount the mills gave, so charging both would
  count quantity twice.
- Combinations the card does not price as one item (LA + ETI, LA + Easy Care, LA + MU Silk,
  LA + Peach, LA + Silk Protein, LA + MC + Silk Protein) are the sum of their parts and are marked
  Placeholder.
- "Not applicable for 40s quality" is read as warp and weft both 40s single. Split deliveries and
  EOSS cannot be seen by the tool; leave the band at 800 to 1,999 m for those.
- The card takes no print or piece-dyed order below 1,000 m, so it has no price for one. Use the
  order size slab for those.
