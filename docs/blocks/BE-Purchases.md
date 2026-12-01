# BE-Purchases: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#be-purchases). The purchase history: purchase-order files read in the background, every order line, every mill, each fabric code with its PLM specification and the costing choices worked out from it (`pilot.py`: route, printing, order size), Purchase lines, order types.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Print patterns costed with printing (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-print; GP's decisions)

GP, 30 Nov 2026, on package B's "printed cloth costed without printing": **"Cost them as Printed"**; then, on the Yarn Dyed
ones: **costed as Yarn Dyed PLUS printing** (the yarn dyeing kept, the printing on top). No rate was changed; GP reviews the
Rs 390/kg printing rate himself.
- **The rule** (`pilot.print_costing`, applied in `pilot.fabric_inputs`, so the purchase history's choices, Right cost's
  purchase-order rows, the price popup, Fab group should-costs and supplier pages all follow): a purchase-order fabric whose
  **PLM pattern** names print (`\bprint`: "Print", "Engineered Print", "Yarn Dyed Checks With Print", "Yarn Dyed Stripes
  With Print") and whose PLM dye method maps to
  - Piece Dyed: is costed on the **Printed** route, with the rate master's printing rate per kg (Piece_Dyeing, Printed / Any:
    Rs 390/kg greige, "Pilot calibration 23 Nov 2026"; print method "Not selected", as the PLM names none): exactly how the
    214 PLM-Printed purchase orders were already costed. "Costed as Printed: the order's pattern is Print (PLM route Piece Dyed)".
  - Yarn Dyed: stays **Yarn Dyed** (yarn dyeing kept) with the mill rate card's **Rotary** print method added (Print_Methods:
    Rs 18 a metre, "Mill rate card 23 Nov 2026"; the engine already allows a print method over yarn dyed cloth). The PLM
    names no method, so Rotary (`pilot.YD_PRINT_METHOD`, the card's lower charge; Digital is Rs 55) was the build's choice:
    GP's word wanted. "Costed as Yarn Dyed with printing: the order's pattern is ... (the yarn dyeing kept, the printing
    added at the mill rate card's Rotary charge per metre, as the PLM names no print method)".
  Not read: the pattern details (four jacquard/textured codes say "Statement Print"), the description (a purchase order's is
  built from blend, counts and weave and never says print). A dye method the tool does not map (Solid: 18 PLM codes with a
  print pattern, Fibre Dyed: 2) stays not costed, as before. Create cost and the fabric list keep the person's route.
- **Says why:** the row's page (Route), "Worked out again", the price popup's should-cost tile, the Fab group page's codes
  ("(as Printed)" / "(with printing)" with the reason). `pilot.PRINT_RULE` is in `purchases.lists_fingerprint`, so stored
  choices are worked out again at the first start.
- **Package B's reason** "printed cloth costed without printing" is now on no purchase-order row (149 before); it stays for a
  fabric-list row costed without printing, saying the route was chosen there.
- **On GP's data** (copies of `rp.db`, this branch on port 8070 against main on 8071): **205 rows change costing** (190
  Piece Dyed to Printed; 15 Yarn Dyed with a Rotary print added; 149 of them priced, 56 "No price"). Piece Dyed ones: should-
  cost median Rs 157.36 to Rs 207.88 (+Rs 48 to 64, median +32%); their gap to the price paid median +6.1% to −18.8%. The
  15 Yarn Dyed: each exactly +Rs 18.00, median Rs 187.74 to **Rs 205.74** (Rs 169.56 to 269.64); gap median −1.7% to −10.1%.
  Verdicts of the 149: Push 16 → 1 (a Yarn Dyed one, now firm); Ask break-up above range 54 → 9; Fair 7 → 0; one to Below,
  one to Check quote. **Knock-on (no costing change):** moving the print rows changes the fabric-type statistics: Piece Dyed
  plain loses its well-fitting print rows (within 10%: 57% to 49%) and becomes "fits this fabric type poorly", so **60 other
  rows** (54 Piece Dyed plain, 4 Piece Dyed satin, 2 Yarn Dyed dobby by moved ranges) change verdict or trust, mostly firm
  to unsure; Printed plain is now 78 fabrics at median −24.3%. Arvind: firm Push Rs 23,62,754 on 39 → **Rs 17,66,329 on
  34**; unsure Push apart Rs 28,48,166 on 30 → **Rs 15,10,884 on 15**. Rajapalayam and Jaydee unchanged (firm Rs 6,14,283
  on 20 / unsure Rs 35,45,535 on 16; firm Rs 15,780 on 1 / unsure Rs 2,48,783 on 4). F327ASS810945: should-cost Rs 171.31 to
  **Rs 233.42**, paid Rs 254, +48.3% Push to +8.8% "Ask break-up, above range" (unsure: placeholder rates; printed plain
  fits poorly).
- **The cold review of 9aa559a, fixed (1 Dec 2026):** (HIGH) a row's Pattern showed the costing's pattern, "Solid" for a PLM
  pattern not on the rate master's list (Yarn Dyed Checks/Stripes With Print, Engineered Print, Yarn Dyed Chambray), beside a
  reason naming the print. A row now carries the PLM's pattern and the one costed (`pattern_costed`); where they differ the
  page says both and the row is "Tool unsure: the fabric's pattern fields disagree (Solid vs ...)" (`rightcost.pattern_clash`):
  **12 purchase-order rows** (5 Yarn Dyed Chambray, 4 Engineered Print, 2 Yarn Dyed Stripes With Print, 1 Yarn Dyed Checks
  With Print; 10 priced). Only F327ALS810348 changes verdict trust (Push, firm to unsure): **Nsl Textiles firm Push Rs 56,951
  on 1 → none; unsure Push Rs 2,15,379 on 3**. Arvind, Rajapalayam, Jaydee unchanged. (MEDIUM) the list's Route cell reads
  "Printed*" / "Yarn Dyed + print" with the reason on hover or a tap; a phone's row and card a line; a Fab group page a note
  under its heading; the Costing tab "Printing (Rotary)" as its own line (`print_line`, the rate card's charge; the engine
  unchanged); "Worked out again" says "not set", not "blank", and "the first test", not "the pilot" (also "letters of intent
  (ZLOI) left out"; the jargon scan now looks for those). (LOW) a true minus in "paid −18.3% against should-cost on average";
  Create cost's "Paid for similar cloth" names a group of the same construction filed on another dye method (F327ASS810945:
  Fab-2078, Piece Dyed) instead of "No Fab group has this construction yet"; the Dashboard no longer says "Rs 0 on 0 Push
  fabrics" for a mill with only unsure Push rows (Sri Shyam Fashion India).
- **For GP:** (1) the Piece Dyed print rows were close to their price as Piece Dyed (median +6%) and are 19% below it as
  Printed: the printing rate (Rs 390/kg) looks high for these cloths, as the pilot found for printed plain and twill (GP
  reviews it). (2) Rotary for the Yarn Dyed prints. (3) The 60 knock-on rows. (4) Rerunning `pilot.py`/`calibrate.py` now
  costs these with printing too.
- Checks: `check_server.py` package B (the rule on F327ASS810945's specification, a Solid pattern unchanged, the Yarn Dyed
  one with its yarn dyeing and exactly the Rotary charge added, Create cost unchanged, the trust reasons, on the data every
  such row costed so with its reason); stage 2's "the pilot's choices" and "no row worked out again" expect them;
  `check_browser.py` (the row's page says why). Dashboard: with more Printed fabrics the route split's 7% labels were cut off
  on a phone (check_browser caught it); a segment's label shows on a phone only above 9% (6% elsewhere). Not run: a cold
  review (rule 7), PostgreSQL (GitHub's job).

## Also in other notes and the history

Sections that mention this block's files (`purchases.py`, `purchase_lines.py`, `pilot.py`):

- [UI package D: plain words, one style, Create cost's checks (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-uiD)](FE-Kit.md#ui-package-d-plain-words-one-style-create-costs-checks-30-nov-2026-branch-claudesleepy-dirac-dknzrp-uid) (FE-Kit)
- [PostgreSQL the only store (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-pgonly; GP approved)](DB-Store.md#postgresql-the-only-store-1-dec-2026-branch-claudesleepy-dirac-dknzrp-pgonly-gp-approved) (DB-Store)
- [Stage 1 as built (27 Nov, pull request 24)](DB-Store.md#stage-1-as-built-27-nov-pull-request-24) (DB-Store)
- [Pilot coverage, 24 Nov 2026 (after the rate card)](TOOLS.md#pilot-coverage-24-nov-2026-after-the-rate-card) (TOOLS)
- [Named blocks, step 1: the map (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-blocks1; GP approved)](DOCS.md#named-blocks-step-1-the-map-1-dec-2026-branch-claudesleepy-dirac-dknzrp-blocks1-gp-approved) (DOCS)
- [Where things stand](../HISTORY.md#where-things-stand) (history)
- [What the tool is now](../HISTORY.md#what-the-tool-is-now) (history)
- [Next steps, in order](../HISTORY.md#next-steps-in-order) (history)
- [Earlier roadmap](../HISTORY.md#earlier-roadmap) (history)
