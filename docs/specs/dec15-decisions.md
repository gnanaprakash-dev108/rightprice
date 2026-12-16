# RP-15Dec: defaults taken instead of asking (15 Dec 2026)

Rule 8: only what changes a should-cost or a rate, who may see or do something, or deletes data goes to GP as a question (dec15-questions.md). Everything else was decided as below. GP can overturn any of these.

## GP's answers of 15 Dec 2026 this round builds on (from GP's chat, recorded here)

- **Several yarns on a side:** a yarn's share is its share of ends (warp) or picks (weft). Add a Weft yarn mix like the warp's. Each yarn has its own content and its own shade, which replaces dyed %. Yarn wastage is one % by route. These replace CLAUDE.md's 14 Dec "Warp mix" rule.
- **Wastage in three stages:** yarn wastage as today, × (1 + %). Weaving wastage is today's process wastage figures, renamed, on the woven cloth only, × (1 + %). Final process wastage: Dyeing 8%, Printing 10%, RFD and bleached 6%, none on yarn dyed. It is cost ÷ (1 − %) on everything before it, with the print charge inside the base.
- **Not now:** both are built later, together, on GP's go.

**D-0. CLAUDE.md still owes these answers (rule 2).** This round writes only the four dec15 files, as GP asked. The answers above go into CLAUDE.md in the first build PR, before any code.

## How this round was done

**D-1. Real data stays out.** The repo docs name test and golden IDs instead of GP's strings, say "mill A" instead of the mill's name in TC-C, and give costing figures (Rs/m) but no yarn rates or fabric codes. The brief is saved as written, except one fabric code and one person's name, which are replaced with words.

**D-2. Live was read only.** Tools used: rate_versions, deep_health, calculator_settings, cost_fabric (nothing saved) and fabric_cost_lines. Every file 02 figure was re-run and matches to the paisa.

**D-3. The docs' Qlty-1 becomes ₹203.89 in the first build PR, not now.** CLAUDE.md §6 and §12, PROGRESS.md and HANDOVER.md still say Rs 200.31. Under "one figure, the latest" they change to 203.89 (GP's rates, version 17). This round writes only the four dec15 files.

**D-4. The golden costing set gets no new reason line for version 17.** It runs on the made-up master, which did not move after #108 (199.34). A build that moves a made-up figure (per-yarn lines, the stripe rule) adds its own reason line.

**D-5. The fab library's own count texts are measured at the start of the count-reader track.** They are only in the live database, and no read-only tool lists them in bulk. The track will read them read only and report the same table as R4 before any rule is built.

**D-6. When two helpers disagreed on TC-F3, live decided.** One helper put the Rs 1 down to an order-month dated rate. Live says "no dated rate for its yarn in that month, so today's yarn rates are used". So the cause is the Rs 1 row with a firm basis (P3), as the other helper found.

## How the build would be shaped (all within GP's settled answers)

**D-7. No new "FabricSpec" object yet.** The smallest correct step is a yarn-lines list per side inside today's flat costing fields. Every path fills it, and the flat fields are kept as totals, so the 16 modules that read them keep working. A full spec object (widths with units, source and confidence per field, order and price terms) grows from there as each path needs it.

**D-8. One count reader for every path.** Create cost keeps choosing yarns from the list. The PLM path, mill sheets, the Calculator and the yarn-list import all use the one reader. This also ends the mill sheet's "a bare count on linen is lea" exception (mill_sheet.py:168). On linen, "L" after a number still reads as lea.

**D-9. The core-spun limit.** A `+<denier>` part is a core only at 70 D or finer, or with a stretch word, and only on a stretch content. D11's 140 D stays the limit for the stretch flag. A denier in brackets is never the count, which fixes the 47 wrong reads.

**D-10. The checks test a true per-line split, not the mean.** A mix whose yarns fall in different finishing GSM bands differs from the mean by up to 0.8%, legitimately. TC-B (₹229.48) and TC-C (₹182.22) stay as live acceptance figures, because there the mean and the split agree.

**D-11. Per-yarn lines and the three-stage wastage build together,** as GP said on 15 Dec. Sizing is banded per yarn line. This replaces the 14 Dec "largest share sets the sizing" rule, which GP's 15 Dec answers already replace.

**D-12. "PPI is" stays one global setting (D15).** A per-line or per-mill setting waits until GP needs loom-state mill sheets costed line by line.

**D-13. GP's cost-table figures in cost_table.py:248-292 stay where they are.** GP put them there for the 14 Dec build. This is noted, not changed.

**D-14. Width units, "TBC" and P9's words need no question.** A width is read with its unit wherever a sheet gives one, and a figure with no unit keeps today's reading. A "TBC" price is costed with no verdict. "Placeholder class" is said in words on any costing that uses the Default / Any class row. None of these changes a should-cost.

**D-15. Imports stay "not compared"** (settled in the brief). USD is not converted into any verdict.

**D-16. The 1:1 stored as an Excel time** (0.042361, which is 1:01) reads as 1:1.

**D-17. The track order follows file 01's suggested order,** with one change: the Rs 1 fix (P3) goes first and alone, because it changes verdicts on live today. GP picks the order on the decision card.

## GP's answers to the questions (15 Dec 2026, evening; cards and GP's own words)

Every assumption is costed and said in the line's Remarks, with a link to change it (GP's rule).

| Q | GP's answer |
|---|---|
| 1 | 14 Dec defaults; remark "Assumed 100% dyed" when no coverage is given; a "Dyed coverage breakup" link opens a pop-up of each warp and weft yarn with its shade (light, medium, dark …) |
| 2 | Same yarn both sides; remark "One count for both sides"; a "Count breakup" link opens a pop-up to type the counts |
| 3 | Rs 1 = no price yet whatever its basis (recommended, built in track 1) |
| 4 | Coverage, then composition, else hold; remark "Ask ratio"; plus GP's reverse check: the fibres' weight shares from the costing against the blend's stated %, said in the remark |
| 5 | Hold a bare 2/xx on wool for now. **GP pending:** GP confirms Ne or Nm |
| 6 | Default: warp dyed only, remark "Assumed warp yarn dyed" with the dye; the pop-up has a warp toggle and a weft toggle for a yarn-dyed stripe |
| 7 | Only Pattern decides; remark asks back when the description says otherwise |
| 8 | A linen yarn sets the linen content |
| 9 | Cost on weight, marked |
| 10 | The count's ratio wins, with a remark and a link to change it (GP's words replace the card's "hold") |
| 11 | Printing stays Rs a metre; GP turns a mill's Rs/kg into a per-metre row on the rate card |
| 12 | GP, 16 Dec 2026: on linen FFT, M and ML are grades: the number is the count (lea when no system is written), the grade's own price if the yarn list has one, else the plain lea price with a remark. **GP pending:** a lone M on a content with no linen stays held |
| 13 | Overhead on Base + wastage, as live (recommended) |
| 14 | A partly read count fails with its reason, and every line shows "Understood as" |
| 15 | A dash between two full counts: hold for review |
| 16 | A separate yarn (it may be a denier polyester, a double yarn), with a remark |
| 17 | Woven only: knits are skipped (a knit module comes later) |
| 18 | One finish alias list for every mill |
| 19 | Claude fills the rates from research, each marked (colour and ⚠) for GP to relook on the rate card |
