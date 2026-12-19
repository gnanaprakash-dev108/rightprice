# BE-Engine: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#be-engine). The costing maths: what a woven fabric should cost ex-mill from its construction and the rates, and the brief that goes with one costing (the range, the verdict, the opening figure).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## "PPI is" dropped (16 Dec 2026, branch claude/newcost-elements; GP's card "Drop the setting, keep today"; not merged)

`engine.compute` reads no `ppi_is` and no `shrinkage`: the PPI is always picks x reed space, no finishing shrinkage on the weft, the weaving picks or the GSM; no "PPI is" or "Finishing shrinkage" constant. `rules/costing.py`: the brief's weaving picks the same. No should-cost on Finished moves (Qlty-1 Rs 198.48 on made-up rates; the golden set unchanged). Checked: check_engine.py (a stored Greige and a shrinkage are ignored).

## The 24 elements (16 Dec 2026, branch claude/newcost-elements; GP's plan of 16 Dec; not merged)

GP, 16 Dec 2026: a person reads 24 elements, E1 to E24 in New cost's page order, in place of the 64 situations. `situations.py`
keeps the 64 as the inner detail and holds the one map from them to the elements (`ELEMENTS`, `element_of`); an element's
fields, pop-ups, rates and settings are its situations' together; built when all are handled, not built when none, else partly.
/api/meta serves the elements; /api/cost says which elements a costing follows (`elements`), each line's (`e`) and each
remark's (`element`); an old S-number reads as its element. No figure moves (Qlty-1 Rs 198.48 on made-up rates). Checked:
checks/situations_checks.py (check_engine.py), check_server's "New cost's elements through the server".

## GP's cost table, stage 2 (14 Dec 2026, branch rc14-tables; FE-Rates-Ratecard brief parts T, M; GP's answers Q1-Q6; not merged)

`ARITHMETIC` moved (every kept costing is worked out again); `engine.compute`'s arithmetic unchanged. The "Dobby shafts"
upcharge line is now "Corduroy pile cutting" (shafts are priced by the weaving line: Dobby above 8 shafts).

## Yarn prices in GP's yarn list format; a yarn with no price yet (12 Dec 2026, GP, part K; track 6, branch dec11-t6-yarn; not merged)

Part K8: counts as GP's yarn list writes them are read (`blends.py`): 2/80/NM, 1/48SNM, "20 D" (a space before the D), "15D LY" (a stretch yarn), N40D/30D (a covered stretch yarn: its second denier 140 or under); below 10 denier (8D) is not read. A yarn with no price yet (D14) is never costed on nothing: a blend side naming it, a cotton reference and a fibre's family rate leave it out or refuse, "No price yet for <yarn key>: add its Rs/kg on Market prices > Yarn prices", unless a price override is typed. Checked: check_engine.py's new check of those counts; checks/yarn_list_checks.py.

## No finishing shrinkage on the warp (12 Dec 2026, GP; track 6, branch dec11-t6-yarn; not merged)

GP, 12 Dec 2026: no finishing shrinkage on the warp. EPI and PPI are finished counts; the warp's process wastage holds the loss, so the warp kg is no longer divided by (1 - finishing shrinkage) (`engine.py`: warp steps a-e, step f gone; the fabric weight's warp likewise). Finishing shrinkage is used only when "PPI is" says Greige (the weft kg and the weaving picks), and the constants list it only then. `ARITHMETIC` moved, so every kept costing is worked out again. Qlty-1 on the made-up rates: Rs 173.30 (was 177.16); GP's Qlty-1 on GP's rates: Rs 174.36 expected live (was 177.43; check_engine's hand-worked figure at K 0.00059 is Rs 174.14). Checked: check_engine.py ALL OK (figures moved with the reason), the golden set updated with the reason (every should-cost 1.4% to 2.6% lower).

## Faster costing: lookups kept per table (10 Dec 2026, track 3 of the improvement round, branch worktree-agent-aaaea7718d749df23 for claude/improve-1796887453; not merged)

`blends.py`: a blend's lookups (the fibre factors, the blended yarns, the cotton singles, each family's yarns, the
tolerance) worked out once per table through `masters._once` (see BE-Rates' entry of today), read only by every caller.
A blend costing 5.6 ms before, 1.0 ms now on the made-up rate master; every figure the same (checks/fast_resolve.py,
and 2,301 costings compared with origin/main's code).

## GP's costing method (8 Dec 2026, branch builder-a-method-v2 for claude/method-v2; not merged)

GP: EPI and PPI are finished-fabric counts; finishing shrinkage was applied to the whole base (a "Losses" line) and process
wastage and overhead were taken on base / (1 - s): wrong. CLAUDE.md section 12. `engine.compute` now: warp kg (finished) =
EPI x width x K / Ne x (1 + crimp) x (1 + wastage), then / (1 - s) (each end runs the greige length); weft kg = PPI x reed x K
/ Ne x (1 + weft wastage), not divided (the Old weft method keeps its crimp); sizing and warp dyeing on the warp kg; weaving
PPI x Rs/pick; finishing and piece dyeing on warp + weft kg; process wastage and overhead % of base; margin % of (base +
wastage + overhead + order size overhead). GSM and Rs/kg on the same rule. GP's Qlty-1 = Rs 177.43 (was 181.40). No "Losses"
group: its place is a "Process wastage" group (one line); `subtotal` = base. Two settings, rows of the Settings table added
once at their defaults (`masters.method_settings`, in `up_to_date`): "PPI is" Finished / Greige (Greige: weft kg and weaving
divided by (1 - s) too, which gives 181.40 again) and "Overhead on" Base / Base + wastage; any other value is refused, so a
typo cannot be saved. One rule for a line's mark-up, `engine.markup`, read by `rules/costing.py` (yarn carry, the brief's
"would need", the placeholder share) and `rules/yarn_claim.py` (full factor). The line carry is now 1 + process wastage (it
was 1 / (1 - s) x (1 + wastage)): the shrinkage is inside the warp line already. `/api/cost` answers each line's `calc`,
`yarn_steps`, `constants` (each with the table and row it came from), `warp_kg_finished`, the base, wastage, overhead and
margin amounts, and `rates_used[].table` / `.placeholder`. Checked: check_engine.py (GP's Qlty-1 step by step, both settings),
the golden set updated with a reason line, calculator_v2_checks' iFactory figures moved to RightPrice's own on the method.

## Part P2, the gap study's rows 7 to 16 (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-p2; not merged)

`rules/costing.py` `cost` answers `gsm_check` (the spec sheet's GSM, "GSM on the spec sheet", beside the worked-out one; a warning past 5% either way; NaN, infinity, zero and below refused). Nothing in the costing changed. Checked: check_server part p2.

## Blends: the cold review of PR 59 (3 Dec 2026, branch claude/sleepy-dirac-dknzrp-blends)

- Ply metric counts read either way round ('48/2 Nm', '60/2 NM', '100/4 Nm': two-, two- and four-ply), not as Nm 2 or 4.
- 'Polyurethane' is elastane (grouping.FIBRE), never polyester through "poly".
- Two yarns of one count: the one on a confirmed rate is used, not the placeholder (`_nearest`'s tie-break).
- A blend yarn typed with its count in another spelling ('polyester' '40s') is the master's yarn (Polyester 40S): matched on
  family, Ne, kind and ply-ness; a new one is written as the master writes counts (`blends.norm_count`).
- Prices > Blend yarns: an upload with a large move not confirmed saves nothing, so its confirmed pass saves every good row at
  once (it was refused for a changed stamp). A save writes the rate version, the entry (db/040) and the change record in one
  transaction under the rate master's lock, checking the stamp there: two editors cannot overwrite each other, and the rate
  version named is the one made.
- Lea stays 300 yards a pound (Ne x 840/300: 40 lea is Ne 14.2857), as the reviewer confirmed.

## Blends and linen (3 Dec 2026, branch claude/sleepy-dirac-dknzrp-blends; not merged)

GP's ask: cost the purchases that are not cotton (PV, cotton-elastane, polyester, viscose, wool, linen and their blends;
about 15,600 complete purchase codes on his data), with the structure working now and improving when he enters blend yarn
prices. `blends.py` (new, called by `masters.resolve`; no second costing path): a composition is read into a blend (fibre ->
per cent, `grouping.parse_blend`, normalised to 100); each side's yarn rate is the fibre-weighted rate at its count (a blended
yarn of the yarn master where the fabric's blend is its own, else each fibre's yarn family nearest the count within the
Settings tolerance, else scaled by the cotton count curve, else the fibre's reference ratio x cotton, each of the last two a
Placeholder); the stretch side carries the elastane core-spun premium; the fibre factors (wastage add, dyeing add: disperse for
polyester, acid for wool and nylon) are rows of `Fibre_Factors`. Counts in lea, Nm and denier are read (`blends.read_count`)
and converted to Ne by `engine.to_ne`. A costing of a blend says per fibre whether its rate is confirmed (`res["fibres"]`);
any placeholder makes the yarn line a placeholder, so the brief and Right cost say "Tool unsure: rates not confirmed yet" and
the row stays out of every firm total. A cotton costing is unchanged to the paisa (check_engine.py, `blend_checks`: exact
figures for PV 65/35, 100% linen, cotton-linen 55/45, cotton-elastane 97/3, PC 65/35 and 100% polyester filament).
`pilot.fabric_inputs` costs a blend whose composition and both counts read (`BLEND_RULE`, in the lists' fingerprint, so every
stored purchase's choices are worked out again once). Not done: a blend's own weaving, sizing and finishing rates (cotton's
are used); a Blend field in Create cost (a blend opened from Right cost carries its choices); the dye method "Fibre Dyed"
(many PV purchases) stays not mapped (a question for GP).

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

## Every element editable for one fabric (19 Dec 2026, branch claude/newcost-every-element)

GP: "all elements need to be editable at FE-create cost, if path not mapped, path can be added, if mapped path having error can
edit value". `own_figures.py` is the one list of figures a person may type for one line (each in its element E1 to E24: warp
crimp, yarn price, yarn dyeing, weft flat charge, piece dyeing, print, weaving and sizing, top beam and pile cutting, finishing
and finish upcharge, the wastages, overhead and margin, the order size and quantity terms). `masters.resolve` puts a typed one
in place of the rate card's after the lookup (the warp crimp before the weight), says it in the Remarks ("Typed for this fabric:
warp crimp 8% (rate card 5%)", link "own") and in its rates_used entry; blank is the rate card's; the rate card is never
changed. "Added costs" (JSON, several per element) are each their own line "E3 Unusual density: <note>" in the upcharges
group, on the price like the Extra charge. Their ranges are Create cost checks' (rules/choices.py LIMITS), refused in words in
rules/costing.py. /api/cost "own" gives each figure's used and rate card value for New cost's element panels. Qlty-1 unmoved.
Checked in checks/own_figures_checks.py (check_engine) and checks/same_line_checks.py (save, reopen, Log).
