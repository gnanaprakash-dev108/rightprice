# RP-15Dec questions for GP (15 Dec 2026)

All the questions at once (rule 8). Each one gives the recommended option first. They merge file 01's "Decisions only GP can make" and file 03's Q01-Q18. Findings: dec15-findings.md.

**Not asked, because they are settled:**
- GP's count rules of 15 Dec;
- dec11 D1-D15 and its "Settled" lines, except question 5, where file 03 itself reopens D13;
- imports stay "not compared";
- GP's 15 Dec multi-yarn answers (share of ends or picks, a weft mix, each yarn its own content and shade, one yarn wastage % by route);
- GP's 15 Dec three-stage wastage plan, built together with multi-yarn;
- "Rs 1 means no price yet" (14 Dec).

## Costing: these change a should-cost

**1. A yarn-dyed fabric with no coverage given (the PLM never gives one; I5).** Today a blank is 100% dyed, and on a stripe the weft is 0% (GP, 14 Dec).
- a. (Recommended) Keep the 14 Dec defaults on every path, mark them "assumed" on the costing, and let GP fill a table by pattern later (solid, stripe, check, chambray, end-on-end).
- b. GP fills the table by pattern now, before the build.
- c. Hold every yarn-dyed PLM line with no coverage as Ask break-up.

**2. Only one count is written (Q06: a single count such as "40 melange").**
- a. (Recommended) The same yarn on both sides, marked "one count for both sides (assumed)".
- b. Hold for review.

**3. The 16 yarns at Rs 1/kg that carry a firm basis (P3).** The December file held the number 1, so the app took it as a real price. That is how TC-F3's linen was costed at Rs 1.
- a. (Recommended) Treat Rs 1/kg as "no price yet" whatever its basis, so these become placeholders and their costings say Ask break-up. No rate figure changes.
- b. GP re-uploads the 16 rows with the price blank. No code change.
- c. Leave them as firm prices.

**4. Several yarns joined by '+' with no ratio (Q01, Q02, Q13, Q14, Q18).** Rules alone reach about 82% of woven rows; this answer decides whether 95% is reached.
- a. (Recommended) Take the ratio from the coverage notes. Else work it out from the composition when only one answer fits (each yarn a different fibre). Else hold for review. Reaches about 92% of woven rows (about 90% if question 5 is "hold").
- b. As a, then split equally and mark it "assumed". Reaches about 97% (about 95% if question 5 is "hold").
- c. Always hold for review. About 86% (about 84% if question 5 is "hold").

**5. A bare ply count on a wool or poly-wool suiting (Q04: a bare 2/xx count).** D13 says Ne. Read as Nm, the weight is 1.69 times higher.
- a. (Recommended) Keep D13 for the yarn list. In a sheet or PLM count on wool content with no system written, hold for review: "count system not written on a wool yarn".
- b. Read Nm on wool content, marked "assumed Nm" (file 03's own suggestion).
- c. Keep D13 everywhere (Ne).

**6. A yarn-dyed stripe where the weft is chosen as "Dyed" (P2, TC-D1).** Today the stripe wins and the weft is not dyed (live ₹150.46). Typing Weft dyed % = 100 already dyes it (₹168.35).
- a. (Recommended) An explicit "Dyed" dyes the weft, and the weaving stays at the stripe rate (₹168.35). The list gets a blank first value, so blank still means the 14 Dec default.
- b. As a, but the weaving moves to the check rate (₹173.97).
- c. Keep today's rule; the user types Weft dyed % instead.

**7. A Solid fabric whose description holds "YDS" is costed as a stripe** (cost_table.py:220-225).
- a. (Recommended) Only the Pattern field decides stripe or check.
- b. Keep reading the description too.

**8. A linen chosen on Create cost without a Blend goes down the cotton path,** so it gets no linen wastage or dyeing add. The PLM path costs the same fabric as a blend (about 4.6% higher on made-up rates).
- a. (Recommended) Choosing a linen yarn sets the linen content, so both paths cost it alike.
- b. Keep today's behaviour.

**9. Fabrics with only a GSM and no construction (I6, Q10, Q11).** About 209 domestic bottom codes.
- a. (Recommended) Cost on weight (kg/m from GSM × width; yarn from content and count; conversion per kg by route), marked "costed on weight", kept out of firm totals, never "Push". A weight written in the count column moves to GSM. No GSM and no count: Not costed.
- b. Not costed until a construction is given.

**10. The count's ratio and the coverage disagree (Q15, Q16).** In all three look-alikes, the coverage puts the melange share on the first number.
- a. (Recommended) Hold for review and show both.
- b. The count's ratio wins; flag the conflict (file 03's own suggestion).
- c. The coverage wins; flag the conflict.

**11. Printing per kg of greige beside per metre (P6).** Today, printed plain is paid 37% above should-cost.
- a. (Recommended) Build a report first: the fit on printed purchases both ways. GP then picks the basis and sets the rates.
- b. Add the per-kg option now, with rates for GP to fill.
- c. Keep per metre only.

**12. Tokens the reader can't place: FFT (Q09), a lone "M" (Q17: melange, modal or mercerised?), "ML" on a linen content (Q12).**
- a. (Recommended) Hold each for review until GP names it. "ML" on 100% cotton reads as melange.
- b. GP answers each now: what FFT is, what M is, what ML is on linen.

**13. "Overhead on" is Base + wastage on live** (TC-F3's line reads "4.0% of base + wastage"). CLAUDE.md §12 gives Base as the default. Qlty-1 is ₹203.89 this way, and ₹203.66 on Base.
- a. (Recommended) Keep it as GP set it, and say in CLAUDE.md that live runs Base + wastage.
- b. Go back to Base.

## Reading counts: these change what a line is costed on

**14. A count that is only partly read (I3).** Today such a line passes on its first yarn.
- a. (Recommended) It fails with its reason ("Count not fully read: '…'"), and every line shows "Understood as": its yarn lines, width in inches, weave, finish and pattern as mapped, and what was assumed. D1 and D2 stay.
- b. It passes, marked "partly read", and stays out of firm totals.

**15. A dash between two full counts (Q05: two full PV counts joined by a dash).**
- a. (Recommended) The dash separates warp from weft. A digit-dash-digit with the first ≤4 (G28's "2-50") is ply.
- b. Hold for review.

**16. "+ (40D)" on a fabric with no stretch fibre (Q03, linen-nylon).**
- a. (Recommended) A separate yarn (GP's rule: only spandex "+D" is one yarn), held for its ratio (question 4 applies).
- b. One covered yarn.

**17. Knits, and strings with no warp/weft separator and several yarns (Q07, Q08).**
- a. (Recommended) Skip knits (by the "Woven or knit" column, or "knit" in the construction). Hold strings with no separator for review.
- b. Hold both for review.

## Rates and the order of work

**18. A mill's own finish names (I8: a mill's own finish names, not on our list).**
- a. (Recommended) A finish alias list on each mill's card (the mill's name → our finish), which GP or an admin fills. An unknown name fails with its text and can be added from the failure.
- b. One alias list for every mill.

**19. Real rates for fineness, printing, pile cutting, double cloth, blend yarns and elastane (P4-P8).** These are GP's rates.
- a. (Recommended) Reports first, each a fit against purchases and quotes (yarn-dyed with coverage, printing both ways, weaving by count band and picks, blends one content group at a time). GP sets the rates from them. No rate changes in any build.
- b. GP gives the rates now; the build adds the fields.
