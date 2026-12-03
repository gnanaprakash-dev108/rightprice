# BE-Engine: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#be-engine). The costing maths: what a woven fabric should cost ex-mill from its construction and the rates, and the brief that goes with one costing (the range, the verdict, the opening figure).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Sixth cold review: the negotiation brief (fixed 25 Nov, pull request 10)

All ten findings were fixed and two further cold reviews were run on the fixes; each found more,
and those were fixed too. What the brief does now:

- **"In line" comes from the fabric type's fit**, not a fixed 5%: the middle half of past purchases
  of that type against should-cost (dashboard panel 1 shows it), kept between 5% and 10% either way.
  Without purchase history, 5% either way. Constants `BAND_MIN`, `BAND_MAX` in `server.py`.
  **The 5% floor and 10% cap are the build session's choice; the owner may want other figures.**
- **Opening figure** for a Push: as far below the top of the range as the quote is above it, never
  below the should-cost, so it moves smoothly with the quote. Aim: the top of the range.
- A placeholder blocks the target only when more than 10% of the price rests on it
  (`PLACEHOLDER_SHARE_LIMIT`); otherwise a caveat says whether it could change the advice.
- Placeholders are never quoted as "not X". Weaving to 3 decimals, margin to 1, each "about".
- Quotes below the range are "a saving, if the specification holds"; more than 30% below is
  "Check the quote first" and counts no saving; a quote of zero is ignored with a warning.
- At stake = printed gap x quantity; negative quantity refused; yarn moves limited to 50%.
- Quantity outside the band the cost uses: "Set the quantity first", with a button, but only when
  the band would change the cost.
- A list row's notes travel into its brief; a list yarn move travels onto the sliders, and the
  brief and headline follow them.
- Comparisons on printed figures; the list total is split by stance and never nets savings off.

Not fixed: the description does not follow a weave change (the title still says "Dobby" after
the weave is changed); the list and panel 1 still scroll sideways on a phone (see "Next to build" 6).

## Also in other notes and the history

Sections that mention this block's files (`engine.py`, `costing.py`):

- [New front end (started 24 Nov 2026)](FE-Shell.md#new-front-end-started-24-nov-2026) (FE-Shell)
- [Stage 5 as built (27 Nov, branch claude/sleepy-dirac-dknzrp-stage5, pull request 27)](BE-Rates.md#stage-5-as-built-27-nov-branch-claudesleepy-dirac-dknzrp-stage5-pull-request-27) (BE-Rates)
- [Mill rate card, built in 24 Nov 2026](BE-Rates.md#mill-rate-card-built-in-24-nov-2026) (BE-Rates)
- [Negotiation tracker: how it behaves now](BE-RightCost.md#negotiation-tracker-how-it-behaves-now) (BE-RightCost)
- [PostgreSQL the only store (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-pgonly; GP approved)](DB-Store.md#postgresql-the-only-store-1-dec-2026-branch-claudesleepy-dirac-dknzrp-pgonly-gp-approved) (DB-Store)
- [Stage 1 as built (27 Nov, pull request 24)](DB-Store.md#stage-1-as-built-27-nov-pull-request-24) (DB-Store)
- [GitHub's checks side by side (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-ci; GP approved)](CHECKS.md#githubs-checks-side-by-side-1-dec-2026-branch-claudesleepy-dirac-dknzrp-ci-gp-approved) (CHECKS)
- [Rules (unchanged; all nine hold)](../HISTORY.md#rules-unchanged-all-nine-hold) (history)
- [Where things stand](../HISTORY.md#where-things-stand) (history)
- [What the tool is now](../HISTORY.md#what-the-tool-is-now) (history)
- [Rules that have held throughout](../HISTORY.md#rules-that-have-held-throughout) (history)

## The small-lot terms on conversion only (GP, 3 Dec 2026)

The rate card's small-lot upcharge % is a share of the conversion price: the price less the yarn in it (the warp and weft yarn
lines through finishing shrinkage, process wastage, overhead and margin), never of the whole price. The order size slab's
overhead points (`small_lot_oh`, set by masters.resolve from Order_Slab) are charged on the conversion subtotal only (the
subtotal less the yarn lines through shrinkage), on their own line "Order size overhead" in the Overhead group, and marked up
by the margin; the mill tier's points stay on the whole subtotal. A yarn move therefore moves the price by the same rupees
whatever the order size. Checked in check_engine.py (the rate card items) and checks/calculator_v2_checks.py.
