# RP-15Dec findings: inputs and costing paths, checked against main and live (15 Dec 2026)

Checked on main **26dbd4f** ("Rate card and costing on GP's cost table (stage 2)", #108). Live checked read only on 15 Dec 2026: `rate_versions`, `deep_health`, `calculator_settings`, `cost_fabric` (nothing saved) and `fabric_cost_lines`. Nothing was changed in code, rates or data.

GP's evidence files (RP-15Dec 01-08) hold real data and stay outside the repo (rule 4). This file names test and golden IDs (TC-A1, G13, Q04 …) instead of copying their strings, uses "mill A" for the mill in TC-C, and gives costing figures (Rs/m) but no yarn rates. Line numbers are main's at 26dbd4f.

## The four things that matter most

1. **Two of GP's review's gaps are GP's own 14 Dec rules, working as written.** Today the "Warp yarn mix" only sets the sizing band and ply, by the largest share (CLAUDE.md "Warp mix", cost_table.py:129-131, 180-183). In TC-B1 and TC-C1 the lead yarn *is* the warp yarn, so nothing moves. A blank weft dyed % on a yarn-dyed stripe = 0 (CLAUDE.md "Cost table answers"). GP's 15 Dec multi-yarn answers (share of ends/picks, a weft mix, each yarn its own content and shade) replace the first rule. Those answers are settled and are not asked again.
2. **The Rs 1 rule is not working for 16 yarns.** On live, 16 yarns at Rs 1/kg carry the firm basis of the December upload, not "Placeholder: no price yet". So they count as priced, and count matching can land on them. That, plus "60 L" read as Ne 60, is the whole of TC-F3.
3. **Every figure in file 02 reproduces on live to the paisa**, and the expected figures after a fix (TC-B ₹229.48, TC-C ₹182.22, TC-D ₹168.35) are what the engine's own formula gives. One caveat: a mix whose yarns fall in different finishing GSM bands is not exactly the mean (up to 0.8% on made-up rates).
4. **The count reader can reach about 82% of woven rows on rules alone**, with nothing read wrong against the golden set. Reaching 95% needs GP's answer on '+' with no ratio (question 4).

## R0. Where we stand

- **Main:** 26dbd4f (#108, 14 Dec 2026).
- **Migration 180:** merged (#91, db/180_line_owner.sql) and live (`deep_health`: newest applied 180_line_owner.sql, 0 not applied).
- **K8 (D11 count spellings):** merged (#90, blends.py:114-117, 145-155) and live.
- **K11-K15 (D14 "No price yet → Not costed"):** merged in #90, then **replaced** by GP's 14 Dec "Rs 1 means no price yet" (#105, #106: masters.py:180-197, rules/yarn_prices.py:119-126, 517). D14's refusal survives only as a guard for old blank rows (masters.no_price :303).
- **L (D15, no shrinkage on the warp):** merged (#90, engine.py:164) and live.
- **Live rate master:** version **17**, "Cost table 14 Dec 2026", saved 14 Dec 19:09 UTC.
- **Live setting found:** "Overhead on" = **Base + wastage** (TC-F3's line reads "4.0% of base + wastage"). CLAUDE.md §12 gives Base as the default (question 13).

## R1. Baseline: Qlty-1 ₹174.36 → ₹203.89

The made-up master moves only once: 173.30 at dec11 (after L), unchanged through #105 and #106, then **199.34 at #108**. On GP's rates the step-by-step run below starts from check_engine.py's `GP_QLTY1` with its K set to 0.000591 for the run (the file holds 0.00059), which gives exactly 174.36 and lands on every one of file 02's groups. "GP's edit" rows are rate changes inferred from the figures, not code.

| Step | Table now feeding it (where) | Qlty-1 | Change |
|---|---|---|---|
| dec11 | GP's 8 Dec example rates | 174.36 | |
| Weft yarn wastage 2% → 3% | **Dye_Wastage** "Yarn dyed" replaces Class_Defaults' wastage columns (cost_table.py:255-258; masters.py:680-685) | 174.87 | +0.51 |
| Sizing up to the YD band above 30s | **Warp_Sizing** replaces Sizing_Rates (cost_table.py:273-276; masters.py:747-769) | 188.18 | **+13.31** |
| Finishing by GSM band | **Finishing_Base**, medium shirting band, replaces per-finish Rs/kg (cost_table.py:289-292; masters.py:853-868) | 192.94 | +4.76 |
| Weaving | **Weaving_Types**, "Satin, sateen, dobby up to 8 shafts" × YD checks, replaces Weaving_Rates and uplifts (cost_table.py:266-270; masters.py:729-745) | 192.94 | 0 |
| Medium yarn dyeing rate | **Yarn_Dyeing** (#108 only renamed shades; the figure is GP's edit) | 200.09 | +7.15 |
| Overhead on Base + wastage | Settings "Overhead on" (masters.py:577-580; engine.py:209-211) | 200.31 | +0.22 |
| Cotton 40S, December 2026 month | **Yarn_Rates**, GP's upload of 14 Dec (rate version 16) | **203.89** | +3.58 |

End groups (= file 02): Yarn 74.87 · Yarn dyeing 37.44 · Sizing and weaving 53.09 · Dyeing and finishing 12.48 · Process wastage 5.34 · Overhead 7.33 · Margin 13.34. Unchanged: crimp (Dobby 5%), warp wastage 3%, K, reed 67.

**Golden set and QLTY1.** `made_up.QLTY1` = 199.34 (checks/fixtures/made_up.py:24-27). checks/golden_costing.py's file already holds three reason lines dated 14 Dec for #108. **No new reason line is needed**: the move from 200.31 to 203.89 is GP's live rate data, which the golden set never sees. What is out of date is the docs: CLAUDE.md §6 and §12, PROGRESS.md and HANDOVER.md still say Qlty-1 = Rs 200.31 (decision D-3).

## R2. Each gap

Status vs dec11: **new**, **partly** (dec11 covers part of it), **decided** (dec11 or a later GP rule settles it), **replaced** (a later GP rule replaced dec11's).

| ID | vs dec11 | Verdict | Where (26dbd4f) | Root cause | Smallest correct change | Track | Size | Figures that move |
|---|---|---|---|---|---|---|---|---|
| B0 | new | Confirmed | see R1 | Cost table of 14 Dec (#108) + GP's rate edits + Dec yarn month | Update the docs' Qlty-1 to 203.89. No code | DOCS | S | none |
| I1 | new | Confirmed: no FabricSpec | masters.TEMPLATE_COLUMNS :963-978 is the de facto spec; masters.cost :938 → resolve :494 → engine.compute :945 | Every path builds one flat `sel` dict of one yarn per side | A small `yarn lines per side` list inside `sel`, filled by every path, with the flat fields kept as totals. Not a whole new spec object yet (decision D-7) | BE-Engine, BE-Calculator | M (engine + resolve), L (every path) | none until a path fills it |
| I2 | partly (D11, D13) | Confirmed | Five readers: blends.read_count :120 (first yarn only :132-135; lea needs "lea" :141; fallback "first number = Ne" :171-174), pilot.plm_count :198, mill_sheet._yarn :146, fab_groups._count_part :80, and Create cost's yarn row Ne (masters.py:631) | Four text readers, none returns more than one yarn a side, each with its own rules | One reader returning yarn lines with a confidence and a "not read" list, used by every path (rules in R4) | BE-Engine (blends), BE-Purchases (pilot), BE-Calculator (mill_sheet) | L | every PLM/PO costing whose count text reads differently: the '+' and lea rows above all |
| I3 | conflicts with nothing (D1, D2 kept) | Confirmed | quote_job.py:355 stores only status, reason and should-cost; reading notes are kept on the Right cost row (rules/fabric_list.py:49) but shown nowhere | No "understood as" field | Add it to the batch line, Uploads panel and failed-rows file; a partly-read count fails with its reason (question 14) | BE-Uploads, BE-Calculator, FE-BulkUpload, FE-Uploads | M | none |
| I4 | new | **Partly** (not "missing") | PLM width uses its unit (pilot.py:232); mill sheets guess "over 100 = cm" (mill_sheet.py:250), so 90 cm reads as inches; Create cost and the template are inches only; non-INR purchases set aside (purchases.py:441); "TBC" fails "Quoted price is not a number" | No unit or currency field on the quote paths | Width with its unit on every path; "TBC" = costed, no verdict. USD stays "not compared" (settled) | BE-Calculator, BE-Uploads | M | none |
| I5 | decided for Create cost (GP 14 Dec: blank 100/100, YD stripe 100/0); new for PLM/PO | Confirmed as GP's rule | masters.py:694-696 (blank → 100, or 0 for a stripe's weft); rules/purchases.py:1524 (PLM path carries no dyed %) | PLM has no coverage | Read coverage from the sheets (R5). GP's 15 Dec answer "each yarn its own shade" replaces dyed % in the multi-yarn build | BE-Engine, BE-Purchases | M | YD PLM costings, once coverage is read |
| I6 | new | Confirmed | nothing costs by GSM; GSM is only worked out and checked | No path | A "costed on weight" path, out of firm totals, no Push (question 9) | BE-Engine, BE-Calculator | M | none today |
| I7 | partly (part I3's "not on the list", masters.py:524, blends.py:498/502) | Confirmed | weave: grouping.weave_of / mill_sheet._weave :179; finish: FINISH_ALIASES (pilot.py:149), unknown → Normal **silently** on PLM (:281), with a note on mill sheets; dye type: PLM_ROUTE (Fibre dyed not mapped); pattern: mill sheet C/S suffix, PLM word else Solid | Alias lists are hard-coded and per path | One alias table per field that admins extend; unknown fails with its text | BE-Rates, BE-Calculator | M | PLM finishes that now fall to Normal silently |
| I8 | new | Confirmed | mill cards key on our finish names only (rules/mill_cards.py:53) | No per-mill alias | A per-mill finish alias list on the mill's card (question 18) | BE-Rates | S | none |
| P1 | **decided** (GP 14 Dec "Warp mix"); GP's 15 Dec answers replace it | Wrong as a bug, right as a gap | cost.js:217 → server.py:629 → rules/costing.py:340 → masters.cost → cost_table.read_warp_mix :136-177 (count and plies only, no yarn key or price) → used only at masters.py:750-769 for the sizing band | Built to GP's 14 Dec rule | Per-yarn lines (yarn, dyeing, sizing per line), a weft mix, each yarn its own content and shade: GP's 15 Dec answers. Replaces checks/cost_table_checks.py:186-187 | BE-Engine, FE-CreateCost | L | every costing with a mix; today none in the golden set |
| P2 | partly decided (GP 14 Dec stripe default) | Partly | masters.py:554 (the list's first value "Dyed" is also its default), :696 (stripe weft → 0 when dyed % is blank), :717-723 (Weft_Options can only take dyeing away) | An explicit "Dyed" can't be told from blank | Give "Weft (yarn dyed)" a blank first value; an explicit "Dyed" (or a typed weft dyed %) dyes the weft, the weaving stays at the stripe rate (question 6). Typing Weft dyed % = 100 already does this today: live ₹168.35 | BE-Engine | S | YD stripes with an explicit "Dyed" weft (golden costing cases G17, G33 (not the count golden set) not moved if the raw value is read) |
| P3 | **replaced** (D14 → GP's 14 Dec Rs 1 rule) | Confirmed, with a different cause | 16 live Rs 1 rows have the firm basis (rules/yarn_prices.py:279-281, TYPED_FIRM :64): the upload file held the number 1. masters.is_rs1 :186 needs a basis that starts "Placeholder", so they count as priced (:194) | The file held 1, not a blank; the app took 1 as a typed firm price | Treat Rs 1/kg as "no price yet" whatever its basis, and re-mark the 16 rows (question 3). Two yarns whose price cell carried a word after the figure: no importer on main reads that as a bare figure (both upload routes refuse a non-number), so the word was lost while the file was being prepared.py:492; masters.find_yarn :223) | BE-Rates | S | Every costing that names one of the 16 rows (Create cost, uploads): today a firm Rs 1 with no flag, after the fix a placeholder and Ask break-up. TC-F3 is already Ask break-up (the count scaling flags it); it is fixed by I2 (60 lea read right, about ₹642 once its linen row has a price) |
| P4 | new | Confirmed (report) | masters.class_row :825-844; YD Plain 5/5/8 has basis "V1 workbook" (not flagged), YD twill and dobby lower (class figures are GP's rates). The 3.9% holds only with Overhead on Base + wastage | Rates | Report the fit with coverage after I5. GP sets the rates | BE-Engine (report) | S | none (report only) |
| P5 | new | **Stronger than stated** | Loom type and pattern uplifts are **not read at all** since #108 (masters.py:537; cost_table.py:19, 435, 441). Mill tier is read (masters.py:876-897). Marginal cost is linear: no count band or picks factor in engine.compute. Live: ₹1.22 a pick, ₹0.77 an end (TC-E) | No fineness factor | Report a weaving factor by count band and picks, calibrated on quotes and mill sheets. GP sets the rates | BE-Engine, BE-Rates (report) | M | none (report only) |
| P6 | new | Confirmed | Print_Methods is Rs a metre only, added after the markup (masters.py:801-806; engine.py:198) | One basis | Offer per kg of greige beside per metre, with the fit both ways (question 11) | BE-Rates | S-M | printed costings, only if GP picks per kg |
| P7 | new | Partly | Blends **are** costed (pilot.fabric_inputs :258-259; blends.resolve_sides). Every non-cotton fibre factor is a placeholder (blends.py:48-64), so `rightcost.blend_unsure` (:202) keeps them out of every sum and fit. Several blend yarn families sit at Rs 1 with a firm basis on live (see P3) | Placeholder factors and Rs 1 yarns | Per content group: list the missing yarn rows and fibre factors, then switch on one group at a time with a fit check (report first) | BE-Engine, BE-Rates | M | blends, once switched on |
| P8 | new | Confirmed | Reed_Width has only "Stretch 2-3% spandex" and Non-stretch (cost_table.py:261-263); a cotton "+40D" with no Blend is non-stretch (masters.py:646); corduroy pile cutting blank, flagged (cost_table.py:192-193, 347); double cloth ₹0.01/pick, Placeholder (cost_table.py:267-268); top beam a flat Rs/m, no yarn (masters.py:818-821); no extra-weft fields | Rates and fields missing | Follow situations 4.4-4.8; rates are GP's | BE-Engine | L | stretch, corduroy, double cloth |
| P9 | new | **Already flagged** | A class row whose basis starts "Placeholder" is marked (masters.py:531, 959; rules/costing.py:206-213); PD twill/dobby, RFD, Printed fall to "Default / Any" (Placeholder), so they already go Ask break-up | Only the words are missing | Say "placeholder class" in words on the costing; list the classes GP must fill | BE-Rates | S | none |
| P10 | **decided** (D15 keeps one global setting) | Confirmed | masters.py:577-579; a mill card may change only finishing shrinkage (rules/mill_cards.py:163-164) | By design | Nothing now (decision D-12) | BE-Engine | S later | none |

**Risks, per gap.**

| ID | Risk |
|---|---|
| I1, P1 | The `ARITHMETIC` key bump re-costs every saved costing; about 16 modules read the flat yarn fields, so each must keep reading totals |
| I2 | A new reader moves PLM/PO should-costs on the brain's next run; holding more lines shrinks the costed share until GP's answers come |
| I3 | Lines that pass today may fail (question 14), so a re-upload of an old file adds fewer lines |
| I5, P2 | Yarn-dyed verdicts move on live; P2 may move golden costing cases G17 and G33 |
| P3 | Costings that name one of the 16 yarns turn Ask break-up; buyers lose a figure they could see before |
| P4-P8 | Calibrating on the same purchases the fit is judged on is circular; GP's rates only |
| I4, I6 | A wrong unit guess on a sheet gives a confident wrong weight; costed-on-weight figures must never reach firm totals |

**Side findings.**
- A Solid pattern whose Description holds "YDS" is costed as a stripe (cost_table.py:220-225) (question 7).
- A linen picked on Create cost without a Blend goes down the cotton path: no linen wastage or dyeing add. On made-up rates, the same 60-lea fabric is Rs 317.79 on Create cost and Rs 332.33 on the PLM path (question 8).
- Mill sheets read a bare count on Linen as lea (mill_sheet.py:168), against D13. One reader fixes this.
- Today, `40s 10% + 2/80 90%` costs less than an all-40s warp (made-up 195.67 vs 199.34), because the 2-ply sizing band is cheaper. The 15 Dec per-line build ends this.
- rules/calculator.py:541 reads a "cuttable" column as the finished width.
- cost_table.py:248-292 holds GP's own cost-table figures, put there by GP on 14 Dec. That sits awkwardly with rule 4 (decision D-13).

## R3. File 02 on live (read only, 15 Dec 2026) and on made-up rates

| Test | Live today | File 02 | Made-up behaviour | Note |
|---|---|---|---|---|
| Qlty-1 / TC-A1 | **203.89** | 203.89 | 199.34 | |
| TC-A2 (dyed 50/50) | **191.97**, yarn dyeing 27.04 | 191.97 | 191.60 | blank dyed % = 100% (masters.py:695) |
| TC-B1 (+ warp mix 50/50) | **203.89** | 203.89 | 199.34 | the tie goes to 40s, the warp yarn itself |
| TC-B2 (warp 2/80) | **255.07** | 255.07 | 259.03 | |
| TC-B expected | mean 229.48 | 229.48 | true per-line split = mean, 229.19 | exact: same GSM band |
| TC-C1 (+ warp mix 65/35) | **174.50** | 174.50 | | the lead yarn (65%) is the warp yarn itself |
| TC-C2 | (= C1) | 174.50 | | |
| TC-C3 (32s dyed warp) | **196.56** | 196.56 | | |
| TC-C expected | mean 182.22 | 182.22 | look-alike: split is 0.78% above the mean | exact on live (both in one GSM band), if the melange row's Dye charge is "Dyed yarn" |
| TC-D1 (stripe, weft "Dyed") | **150.46**, yarn dyeing 18.35 | 150.46 | 147.48, weft dye 0 | stripe drops weft dyeing |
| TC-D1 with Weft dyed % = 100 | **168.35** | expected 168.35 | 162.28 | the override exists today |
| TC-D2 (check) | **173.97** | 173.97 | 168.18 | |
| TC-E1 (PPI 94) | **216.06** | 216.06 | 1.21 a pick | |
| TC-E2 (EPI 142) | **211.59** | 211.59 | 0.74 an end | |
| TC-F1 (Linen 60 Lea, Create cost) | **642.64**, GSM 131.8 | 642.64 | | Create cost reads the yarn row's Ne 21.43 |
| TC-F2 (count system blank) | **642.64** (same as F1) | 642.64 | | the yarn row carries the lea |
| TC-F3 (PO, PLM "60 L") | **35.26**, GSM 47 vs spec 110, both yarn lines "Rs 1/kg" placeholder | 35.26 | 46.9 GSM | see below |

**TC-F3, how it happens.**
1. The PLM content is linen, so the line goes down the blend path. pilot.fabric_inputs :259 → blends.choices :580 → `read_count("60 L")` gives **Ne 60**: lea needs the word "lea" (blends.py:141), and the fallback reads the first number as Ne (:171-174).
2. blends.fibre_rate (:352) picks the nearest *priced* linen row. One of the 16 Rs 1 rows counts as priced, because of its firm basis (P3). Live confirms that today's yarn rates were used ("no dated rate for its yarn in that month").
3. That row is outside the 15% count tolerance, so its rate is scaled (blends._priced :342-350). The scaling is why the line is marked placeholder, not the Rs 1 itself.

Create cost gets it right because it reads no count text: the picked row carries Ne 21.43 (masters.py:631).

**The ends-weighted mean, on the engine's own formula.** Yarn, yarn dyeing and sizing are linear in the share of ends. Weaving, crimp and wastage are common, and wastage, overhead and margin are % of base. So the mean is exact when three things hold:
- sizing is banded per yarn line;
- the "Dyed yarn" (melange) rule is applied per line;
- every line falls in one Finishing_Base GSM band.

When the lines straddle a band, a true split differs by up to +0.8% (made-up TC-C look-alike), so a "±0.5% of the mean" test can fail legitimately. The checks should test against a true split, not the mean (decision D-10).

## R4. Count reader coverage (file 04: 558 strings, 4,053 rows)

Each side was handed to today's readers already split, so today's figures are generous.

| Reader | Read fully | Partly | Not read | **Read wrong** | Guessed where it should hold |
|---|---|---|---|---|---|
| PO path as routed (cotton → pilot.plm_count, else blends.read_count) | 68.6% (261 strings) | 3.1% | 5.2% | 1.2% (47 rows) | 17.6% |
| blends.read_count alone | 72.8% | 4.1% | | 1.2% | 20.8% |
| pilot.plm_count alone | 46.0% | | 25.9% | | |
| mill_sheet (Calculator) | 44.8% | | 27.1% | | |

**Golden set on the PO path:** 17 of 29 fully; 5 partly (G13, G17, G26, G28, G29); 5 not read (G05, G07, G14, G18, G19). G16 is read **wrong**. G11 ("60 L") is wrong on the PLM path.

**Failure groups (PO path, rows · distinct strings):**

| Pattern | Rows | Partly | Not read | Wrong | Guessed |
|---|---|---|---|---|---|
| Several yarns with '+' | 481 · 142 | 99 | 55 | 0 | 327 |
| Yarn-type tokens on cotton (CM, CPT, MLG, ind, ams, C prefix, TNC …) | 144 · 40 | 12 | 127 | 0 | 5 |
| Bare ply count on wool / PV suiting (Q04 type) | 124 · 18 | 0 | 29 | 0 | 95 |
| Knits | 119 · 23 | | | | 119 |
| Core-spun denier in brackets or after '/' | 82 · 23 | 12 | 0 | **47** | 23 |
| No warp/weft separator | 65 · 12 | | | | 65 |
| No count, or a weight in the count column | 39 · 3 | | | | 39 |
| Denier both sides, knit-like | 31 · 1 | | | | 31 |
| Nm with no separator | 10 · 2 | | | | 10 |
| Dash as ply (G28) | 2 · 1 | 2 | | | |

All 47 wrong reads are one pattern: a core-spun denier in brackets is read as the count (for example a "(70D)" core read as Ne 75.9 instead of the base Ne 30).

**Proposed rules** (prototyped outside the repo; golden 29 of 29 plus G11; all 18 "ask GP" strings held):
1. Split warp from weft at `*`, `x`, `X` or `×`, never inside spx, spdx, spandex or similar words. Keep the split where both sides read.
2. On a side with '+', a trailing bracket is the share of ends or picks, but only when it has one number per yarn and they sum to 98-102. Without '+', a bracket is the fibre blend (GP's rule).
3. A yarn is an optional type token, then `a/b`, `a-b` or `a/b/c`, then its system: s, NE or /NE is Ne; Nm, /NM or NML is Nm; Lea is lea; **"L" alone is lea only on a linen or flax content**, otherwise held; D, DN or Den is denier (from 10 D). No system means Ne (D13). The ply is the number ≤4 beside one >4.
4. Core-spun (D12): a `+<denier>` part is the core of the yarn before it only on a stretch content, and only when it is 70 D or finer or carries a stretch word. A denier in brackets or after '/' is the core, never the count. a heavier filament after '+' is a separate yarn (G29).
5. Type and fibre tokens are kept as written for the price key. FFT (Q09), a lone M (Q17) and ML on linen (Q12) are held.
6. '+' with no ratio: take the shares from the coverage notes (R5), otherwise hold. If a count ratio and the coverage disagree, hold.
7. Hold knits, no count, no separator, a dash between two full counts, and a bare ply count on wool content.

| Scenario | All rows | Woven rows with a count |
|---|---|---|
| Today, PO path | 68.6% | 72.2% |
| S1: rules 1-7, every GP question held | 78.1% (reads or names a hold reason for 99.8%) | 82.1% |
| S2: + Q04 as Ne (D13), Q05 dash as separator, Q06 one count both sides | 81.7% | 86.0% |
| S3: + '+' ratio worked out from the composition where each yarn is another fibre | 87.1% | 91.6% |
| S4: + '+' with no ratio split equally, marked "assumed" | 92.0% | **96.8%** |

**95% of woven rows needs GP's answer on '+' with no ratio (question 4).** Rules alone stop at about 82-86%.

**Gap against R4.1, not measured: the fab library's own count texts.** They live in the live database, and no read-only tool lists them in bulk. They will be measured at the start of the count reader track, read only (decision D-5).

**Conflicts:**

| Conflict | Today | Rows in file 04 | Proposed |
|---|---|---|---|
| "L" (lea) vs "LY" (Lycra) | "ly" is a stretch word (blends.py:114); "L" falls to Ne | 0 bare "L" (that is the PLM's spelling); "LY" 10 | "L" as its own token right after the number, on linen only, is lea. "LY" stays stretch; SL = slub, NML = Nm, PVL = PV-Lycra |
| Bare 2/xx on wool | D13: Ne | 65 rows held in S1 | Question 5 (reopens D13: as Nm the weight is ×1.69) |
| "-" separator vs "2-50" ply | read_count("2-50 PV") gives nothing | separator 5, ply 2 | A digit-dash-digit with the first ≤4 is ply; a dash between two full counts is the separator |
| Ratio order vs coverage | not read | 10 (Q15, Q16 and look-alikes) | Question 10 |
| "M": melange, modal or mercerised | dropped | 27 | Hold (question 12) |
| "ML" | dropped | 31 | Melange on 100% cotton; hold on linen (question 12) |
| Core-spun limit | ≤140 D after '+' = stretch (blends.py:136) | 358 '+<denier>' parts | Core at ≤70 D or with a stretch word, on stretch content. D11's 140 D stays for the stretch flag |
| Coverage "1:1": fibres or ends | | 7 | A ratio from coverage only when two yarns are named |
| Count and construction swapped | | 3 | Flag |
| Mill sheet bare count = lea on linen | mill_sheet.py:168 | | One reader for all paths |

## R5. Coverage notes (file 05: 110 notes, 281 uses)

| Class | Notes | Uses | Feeds |
|---|---|---|---|
| Dyed share of a side ("20% dyed / 80% white", a bare 60) | 33 | 133 (47%) | Warp/Weft dyed % (masters.py:694). A bare number taken as dyed % is assumed (9 notes, 39 uses) |
| Share by yarn type or count ("N mel / M dyed", grindle %) | 30 | 65 (23%) | The share per yarn line and its dyed state. Melange and grindle carry the "Dyed yarn" Dye charge, so no yarn dyeing (masters.py:700-704) |
| Arrangement (End on End, Pick on Pick, 1x1, 1/1, "a - 1 & b - 2", 2/1) | 22 | 43 (15%) | The share per yarn line, only on a '+' side. Includes 1:1 stored as an Excel time (0.042361 = 1:01, so 1:1; 2 notes, 4 uses) |
| Ratios (three or two figures in a bracket) | 14 | 17 (6%) | Must equal the count's bracket; otherwise hold |
| Yarn or fibre descriptions ("cotton linen 1:1") | 9 | 18 (6%) | Not a ratio; check against the composition; "white" or "dyed" words feed dyed % |
| Noise (Imported, Brushed) | 2 | 5 (2%) | Nothing |

With GP's 15 Dec answer (each yarn its own shade, replacing dyed %), the coverage sets each yarn line's shade (dyed or undyed) and, on a '+' side, its share.

## R6. Inputs map

Every path builds one flat `sel` of template fields (masters.TEMPLATE_COLUMNS :963-978) → masters.cost :938 → resolve :494 → engine.compute :945. Purchases are costed on their order month (rules/brain.py:450).

| FabricSpec group | Create cost | Calculator template / bulk upload | Mill quote or mapped sheet (mill_sheet.to_inputs :200) | PLM fab library → PO costing (pilot.fabric_inputs :236) | Mill cost sheet (costsheet.py:25) |
|---|---|---|---|---|---|
| Yarn lines per side | one yarn a side from the list; optional count and system; Warp yarn mix (sizing only); no weft mix | same columns | one count a side; a second yarn after '+' dropped with a note (:152) | free-text count; cotton → plm_count, else read_count (first yarn only) | yarn by name |
| Share, dyed %, type | Warp/Weft dyed %; shade per side; type only through the yarn row | same | none (bracket read only for a check, :379) | none; shade fixed Medium (rightcost.py:164); weft dyed from the pattern (pilot.weft_from_plm :184) | one shade |
| Construction | EPI, PPI; "PPI is" global | same | same | same (pilot.plm_numbers :225) | same |
| Widths and unit | inches only | inches only | over 100 = cm (:250) | the PLM's unit (pilot.py:232) | inches |
| Weave, shafts, special | Weave, Dobby shafts, Top beam | same | weave by regex (:179); shafts and double beam from sheet columns | weave name, else grouping.weave_of | Weave |
| Route, pattern, finish | Route, Pattern, Finish, Weft (yarn dyed), Print method/ground, Piece shade | same | YD only (NYD refused, :214); C/S suffix; finish alias else Normal with a note | PLM_ROUTE (pilot.py:98); pattern if on the list else Solid; finish alias else Normal silently (:283) | Route, Finish |
| Stretch | only via Blend (Elastane) | Blend if present | content picks the yarn family only; no Blend set | Blend from the blend name | none |
| GSM, content, origin | spec GSM check only; no content field; no origin | none | material type | spec GSM check, blend name | none |
| Price, currency, per kg | Rs/m, extra charge | Rs/m or Rs/kg, GST, freight per row (calculator.ROW_TERMS :72) | ex-mill, C2FO kept, per kg/GST/freight per upload | PO price; non-INR set aside (purchases.py:441) | the mill's build-up |
| Order | quantity, order size, rate card quantity | quantity | total order → band and slab | PO metres → band and slab | none |
| Source, confidence | none | none | notes kept on the Right cost row, shown nowhere | "Route read from", "Weft read from", "Finish as written" (pilot.py:274-287) | none |

`upload_to_fabric_list` and calculator_upload use the mill-sheet column (mill sheet or mapped sheet). Intake is not a fabric input: it brings in market yarn prices. Mill cost sheets carry a fabric only to draft rate changes.

**FabricSpec today:** none. The nearest pieces are cost_table.read_warp_mix (warp lines, used for the sizing lead only), blends.choices (fibre shares inside one yarn) and the PLM's "read from" fields.

**Engine distance:** engine.compute takes one Ne, rate, dye and sizing rate a side (engine.py:142, 190-200, 239-242, 257-266).
- **Smallest exact change (S/M):** fold the yarn lines into one equivalent count per side, Ne = 1/Σ(share/Ne), plus kg-weighted rate and dye, in resolve. The engine is unchanged.
- **Showing each yarn on the Costing tab and the print (M):** per-line lists in the engine. GP's answer asks for this.
- **The whole path (L):** about 16 modules read the flat keys, plus a weft mix, the print, the front end, the checks and the `ARITHMETIC` key (engine.py:32), which re-costs every saved costing.

## R7. Situations register (file 06): rows that change

72 rows checked: 69 confirmed as stated, 3 changed.

| ID | Stated | Correct | Proof |
|---|---|---|---|
| 5.2 Loom type and pattern surcharges | Partly there | **Missing** | masters.py:537 (loom type is a list only); cost_table.py:435, 441 (Weaving_Uplifts dropped). Pattern now only picks the YD stripe column (cost_table.is_stripe :220) |
| In.4 Width units, currency, TBC | Missing | **Partly there** | pilot.py:231-232; mill_sheet.py:250; rules/calculator.py:541; rules/fx.py:71. Create cost is inches only; no "TBC" |
| In.5 Colour coverage per side | Missing | **Partly there** | masters.py:689-711 and :970: dyed % per side on Create cost and the bulk upload, with a stripe default; nothing fills it from mill sheets or the PLM |

Wording to correct, with the status kept:
- **1.7 and 4.4:** blends are costed, not only 100% cotton (pilot.py:258).
- **3.8:** a typed Weft dyed % already overrides the stripe default.
- **3.10:** dyeing process by fibre exists (cost_table.process_row).
- **5.3:** the 90-pick tier checks mill sheets only (mill_sheet.pick_rate :294).
- **1.1:** the code's K default 0.00059 is 0.1% under 0.0005905, not over.
- **Starting figures:** the code's chambray (Rs 8) and top beam (Rs 12) differ from the row text (rate_card.py).

## R8. GP's path finder (64 situations) after tracks 1-4

Added 15 Dec 2026 at GP's ask, read only. It assumes the recommended answer to every question in dec15-questions.md.


### 1. Counts

- Today (page): Already there 19 · Partly 27 · Missing 18.
- After tracks 1-4: **Handled 21 · Partly 25 (of which 14 'rates are GP's') · Not handled 18**.
- Move up a level: 3 (1.3, 1.6, 3.8). Move down: 1 (5.2: the code shows it is Missing today already; no track adds it).
- Same level but improved by a track: 26 (0.3, 1.5, 1.7, 1.11, 2.1, 2.2, 2.4, 2.5, 2.6, 3.1, 3.2, 3.4, 3.6, 3.7, 3.10, 4.3, 4.4, 4.11, 5.1, 5.3, 5.4, 6.1, 6.3, 6.4, 7.1, 8.4).

### 2. All 64

| ID | Situation | Today (page) | After T1-4 | Track | Reason |
|---|---|---|---|---|---|
| 0.1 | Grey or finished construction | Partly there | Partly | none | 'PPI is' stays one global setting (D-12, D15); no per-quote or per-mill grey route; basis not shown per costing. |
| 0.2 | Full width vs cuttable width | Partly there | Partly | none | T2 reads width with its unit, but a 'cuttable' column is still read as the finished width (rules/calculator.py:541); no cuttable field. |
| 0.3 | Price terms: ex-mill, freight, GST, credit | Already there | Handled | T2 | Ex-mill/C2FO/freight as today (rules/calculator.py:107-117); T2 adds 'TBC' = costed, no verdict. Credit days beyond C2FO still not modelled (low). |
| 1.1 | One yarn in warp and weft | Already there | Handled | none | engine.compute as today; K_DEFAULT 0.00059 (engine.py:29). |
| 1.2 | Different counts in warp and weft | Already there | Handled | none | Each side its own count and price, as today. |
| 1.3 | Several yarns on one side ('+' with a ratio) | Partly there | Handled | T2+T3 | T2 reads '+' sides into yarn lines with share; T3 costs each line (own count, price, shade, sizing band) and adds a Weft yarn mix. '+' with no ratio: coverage notes, else composition, else held (Q4a). |
| 1.4 | Ratio by ends or by weight | Missing | Not handled | none | GP settled share = share of ends/picks; a mill's weight ratio is not converted and there is no 'ratio basis' field. |
| 1.5 | '+' that is one yarn: +40D, T400, 2/60+40D, 150D+40D | Already there | Handled | T1+T2 | Named core-spun rows as today; T2 core rule (+denier core at 70 D or finer or with a stretch word, never a bracket as the count: fixes 47 wrong reads); T1 turns their Rs 1 prices into 'no price yet'. |
| 1.6 | '+ 20 Lycra' with no denier | Missing | Partly | T2 | Not costed silently as one yarn any more: '+' with no ratio is held or split from composition (Q4a, Q16a). No explicit 'ask the mill: core or alternate weft' flag. |
| 1.7 | Fibre blend in one yarn (no '+') | Partly there | Partly (rates are GP's) | T2+T3+T4 | T2 reads blend yarns on every path; T3 costs linen on Create cost as linen (Q8a); T4 reports per content group. Fibre factors stay placeholders (blends.py:48-64) so blends stay unsure until GP sets them. |
| 1.8 | Pick multiplier (e.g. 175×56×2) | Missing | Not handled | none | No pick-multiplier field or parse; T2 splits warp/weft at 'x', so '175x56x2' is not read as 112 picks. |
| 1.9 | Density stripes, empty dents, mock leno | Missing | Not handled | none | No 'total ends' input; ends = EPI x width. |
| 1.10 | Oxford, matt, basket (paired ends) | Partly there | Partly | none | Still the 'Oxford, twill up to 4' type and twill crimp; how specs count paired ends is unconfirmed. T2 weave aliases only map the name. |
| 1.11 | Pick-and-pick or several weft colours | Partly there | Partly | T3 | T3 Weft yarn mix gives each weft yarn its own count, price and shade (Pick-on-Pick coverage feeds the share). No weft-colour factor on weaving (loom/pattern uplifts are outside every track). |
| 2.1 | Other count systems (Nm, lea, denier, tex, worsted) | Already there | Handled | T2 | Count-system field and resultant Ne as today; T2 reads Ne/Nm/lea/denier on every text path, 'L' as lea on linen only, and holds a bare 2/xx on wool (Q5a). |
| 2.2 | Ply yarn resultant count (2/80 → 40) | Already there | Handled | T2 | Resultant counts as today; T2 reads ply ('2/80', '2-50' as ply) on every path. |
| 2.3 | Ply twist shortening | Missing | Not handled | none | No ply twist factor. |
| 2.4 | Siro / Elli-twist written 2/xx | Already there | Handled | T2 | Weighed at resultant as today; T2 keeps 'siro' as a type token for the price key. The duplicate Siro rows are price data for GP. |
| 2.5 | Slub yarn | Missing | Not handled | T2 | T2 keeps 'slub/ams/SL' as a type token for the price key, but the yarn is still weighed at the base count; no slub factor. |
| 2.6 | Core-spun count convention and spandex draft | Partly there | Partly | T2 | T2's core-spun rules read base count and denier core the same way on every path. No per-mill convention record, no fabric spandex %. |
| 2.7 | Dyed-yarn weight loss | Missing | Not handled | none | Not modelled. |
| 2.8 | High-twist, crepe, voile | Missing | Not handled | none | Crepe/Voile are weaves only; no extra shrinkage or mill reed space input. |
| 3.1 | Yarn price table | Partly there | Partly (rates are GP's) | T1+T2 | T1: Rs 1/kg is 'no price yet' whatever its basis (masters.py:186 is_rs1), so the linen case says Ask break-up instead of Rs 32; T2 reads '60 L' as lea on linen. The 16 rows still need real prices; duplicate rows and lost '+Ind'/'+Spx' add-ons are GP's data. |
| 3.2 | Fine counts (60s, 80s, 2/80, 2/100) | Partly there | Partly (rates are GP's) | T2 | Fine-count rows exist; T2 keeps type tokens (compact, Ultima...) for the price key. Grade rows (ELS/Giza/compact) are yarn-list data GP adds. |
| 3.3 | Ply yarn price | Already there | Handled | none | Direct ply quotes as today. |
| 3.4 | Stretch yarn price | Partly there | Partly (rates are GP's) | T1+T4 | Rs 1 stretch rows become 'no price yet' (T1); elastane factor and core premium stay placeholders; T4 blends report only. |
| 3.5 | Certified fibre (organic, BCI, Supima, GRS) | Partly there | Partly (rates are GP's) | none | Organic 40s/50s only; GP adds dated rows. T2's token list does not carry organic/BCI/Supima/GRS as type tokens (count.md rule 5). |
| 3.6 | Yarn dyeing by shade | Already there | Handled | T3+T4 | Shade rates as today; T3 gives each yarn its own shade and lets coverage notes set dyed/undyed and share, so white grounds stop being dyed; T4 re-runs the yarn-dyed fit with coverage for GP's rate call. |
| 3.7 | Already-coloured yarn: melange, grindle, indigo | Already there | Handled | T3 | 'Dyed yarn' flag as today (masters.py:689-704), applied per yarn line in T3 (melange part of a '+' side gets no dyeing). |
| 3.8 | Stripe vs check: is the weft dyed? | Partly there | Handled | T3 | An explicit 'Dyed' weft dyes the weft, weaving stays at the stripe rate (Q6a; list gets a blank first value); only Pattern decides stripe (Q7a, ends cost_table.is_stripe:220 reading the description). |
| 3.9 | Chambray (dyed warp, white weft) | Already there | Handled | none | 'Chambray, dyed weft' option as today (rate_card.py:50; seed figure Rs 8, page says Rs 10: live value). |
| 3.10 | Dyeing add-ons for other fibres | Partly there | Partly (rates are GP's) | T4 | Dye route by fibre exists (cost_table.process_row:206); fibre add-ons are placeholders; T4 blends report only. |
| 4.1 | Selvedge and catch-cord ends | Missing | Not handled | none | EPI x finished width only; no selvedge ends. |
| 4.2 | Warp crimp | Partly there | Partly (rates are GP's) | none | Crimp table as today (cost_table.warp_crimp:248); no track calibrates crimp; GP's figures. |
| 4.3 | Weft length per pick (reed space + fringe) | Partly there | Partly | T3 | Reed width table as today; T3 makes yarn wastage one % by route (x(1+%)). No fringe per pick by loom. |
| 4.4 | Stretch fabrics | Partly there | Partly (rates are GP's) | T2+T4 | T2 reads core-spun stretch counts right; T4 blends report. Reed rows beyond 2-3% spandex and warp-stretch shrinkage are outside every track; cotton-stretch stays unsure until GP sets factors. |
| 4.5 | Second warp beam (seersucker, piqué, bedford) | Partly there | Partly | none | Top beam stays a flat Rs/m (masters.py:819); second-beam yarn is outside every track. |
| 4.6 | Extra weft or warp figures (clip spot, fil coupé) | Missing | Not handled | none | Only 'Extra charge (Rs/m)'; extra-weft fields are outside every track. |
| 4.7 | Pile: corduroy, velveteen | Partly there | Partly (rates are GP's) | none | Corduroy type exists; pile-cutting rate blank and flagged (cost_table._dobby_charges:344); real rate is GP's. |
| 4.8 | Double cloth | Partly there | Partly (rates are GP's) | none | Double cloth type exists at 1 paisa, Placeholder (cost_table.weaving_types:266); two-layer yarn not modelled; rate is GP's. |
| 4.9 | Leno / gauze | Missing | Not handled | none | Gauze maps to plain; T2 weave aliases can name it but there is no leno costing. |
| 4.10 | Jacquard / mixed weaves | Partly there | Partly | none | Jacquard crimp 7% and weaving Rs 0.55-0.80/pick as today; no refinement planned. |
| 4.11 | Weight check against the spec (GSM) | Already there | Handled | T3 | GSM check as today; T3 adds the cost-by-weight path for GSM-only fabrics (marked, never Push). |
| 5.1 | Weaving rate by weave and pattern | Already there | Handled | T4 | Weaving by type x greige/stripe/check as today (cost_table.weaving_types:266); T4 reports the per-pick/per-end slope by count band for GP's rate call. |
| 5.2 | Loom type and pattern surcharges | Partly there | Not handled | none | Code says Missing today, not Partly: loom type is a list only (masters.py:538) and the uplift table is dropped (cost_table.py:435). Loom/pattern uplifts are outside every track. |
| 5.3 | Fine counts and high picks | Missing | Not handled | T4 | T4 gives a report (weaving factor by count band and picks) only; no fineness factor is built and no rate changes. |
| 5.4 | Sizing and warping | Already there | Handled | T3 | Sizing table as today (cost_table.warp_sizing:273); T3 bands sizing per yarn line, ending the cheaper-than-all-40s mix. |
| 5.5 | Mill tier | Partly there | Partly (rates are GP's) | none | Mill tier is read (masters.py:876) but every tier is 0 points; figures are GP's. |
| 5.6 | Set-ups per warp, beam and design | Partly there | Partly | none | Only order slabs and quantity bands; colourway set-ups outside every track. |
| 5.7 | What a mill's per-pick rate includes | Partly there | Partly | none | Mill card terms check mill sheets as today; what each mill's rate includes is not recorded. |
| 6.1 | Piece dyeing by shade and fibre | Already there | Handled | T3 | Piece-dye rates as today. Note: T3's final process wastage (Dyeing 8%, cost/(1-8%)) raises piece-dyed should-cost, so this best-fitting group's -1.4% median will move and must be re-checked. |
| 6.2 | Finishing by weight band | Already there | Handled | none | Finishing by GSM band as today (cost_table.finishing_base:289). |
| 6.3 | Finish upcharges | Partly there | Partly (rates are GP's) | T2 | T2 alias tables plus per-mill finish aliases stop unknown finishes falling silently to Normal (pilot.py:281); about 14 placeholder upcharges stay GP's rates. |
| 6.4 | Printing | Partly there | Partly (rates are GP's) | T3+T4 | T3 adds final process wastage 10% with print inside the base; T4 reports per kg vs per m fit. Print rates and basis are GP's call. |
| 6.5 | Grey-to-finished weight loss | Missing | Not handled | none | Finishing on greige kg; no weight-loss line (T3's final wastage is a cost uplift, not a weight basis). |
| 7.1 | Process wastage, overhead and margin by class | Partly there | Partly (rates are GP's) | T1+T3+T4 | T3 splits wastage into yarn / weaving / final (Dyeing 8, Printing 10, RFD 6, YD none), which fills the route gap for wastage; overhead and margin for PD twill/dobby, RFD and prints still fall to the Default / Any placeholder (masters.py:828-832), now said in words (T1 notes, P9); T4 yarn-dyed fit. |
| 7.2 | Seconds and value loss | Missing | Not handled | none | No separate seconds line (inside process wastage, as page). |
| 7.3 | Reprocessing and tighter acceptance | Missing | Not handled | none | Not modelled. |
| 8.1 | Order size | Already there | Handled | none | Order slabs and quantity bands as today (masters.py:877). |
| 8.2 | Colourways | Missing | Not handled | none | Colourways not modelled. |
| 8.3 | Development: lab dips, handlooms, strike-offs | Missing | Not handled | none | Development costs not modelled. |
| 8.4 | Yarn price date | Already there | Handled | T1 | Dated rates by order month as today (rules/brain.py:450); T1 stops a Rs 1 row counting as priced. |
| 8.5 | Fair range per fabric family | Already there | Handled | none | Range by route x weave group as today (rules/costing.py:73); no count-band or stripe/check split planned. |
| 8.6 | Packing, testing, commission | Missing | Not handled | none | Inside overhead. |

### 3. Gaps left (25 partly + 18 not handled), by what would close them

**A. GP's rates only (logic built; 14 rows): fill the figures, no code.**
1.7 blend fibre factors · 3.1 real prices for the 16 Rs 1 yarns (and fix duplicate rows, lost '+Ind'/'+Spx' add-ons) · 3.2 grade rows (ELS/Giza/compact) · 3.4 elastane price and core premium · 3.5 certified yarn rows · 3.10 fibre dyeing add-ons · 4.2 crimp figures · 4.4 cotton-stretch factors · 4.7 pile-cutting rate · 4.8 double-cloth rate · 5.5 mill tier points · 6.3 ~14 placeholder finish upcharges · 6.4 print rates and basis (after T4's report) · 7.1 overhead and margin for PD twill/dobby, RFD, prints (after T4).

**B. Rates after a T4 report, but the factor itself is not built (code needed too).**
5.3 fineness / high-picks factor on weaving (report only; no field to put the figure in).

**C. Small new input or rule (outside tracks 1-4), each a short build.**
0.2 cuttable vs full width (and stop reading 'cuttable' as F.W.) · 1.4 ratio by ends / by weight · 1.6 explicit "ask the mill: core or alternate weft" hold for '+ NN Lycra' · 1.8 pick multiplier (×2) · 1.9 total ends override · 4.1 selvedge ends · 2.3 ply twist factor · 2.5 slub factor · 4.3 fringe per pick · 2.6 per-mill core-spun convention and fabric spandex %.

**D. Already listed as outside every track (needs GP to schedule).**
0.1 per-quote / per-mill "PPI is" (D-12) · 1.11 and 5.2 loom-type / pattern / weft-colour uplifts · 4.4 stretch reed rows beyond 2-3% and warp-stretch shrinkage · 4.5 second-beam yarn · 4.6 extra-weft (clip, fil coupé) fields · 4.8 two-layer yarn.

**E. Bigger new features (commercial / set-up).**
5.6 set-ups per warp and design · 8.2 colourways · 8.3 development (lab dips, strike-offs) · 5.7 what each mill's per-pick rate includes.

**F. Low priority, likely leave (page marks Low; mills rarely show them).**
1.10 paired-end convention (confirm only) · 2.7 dyed-yarn weight loss · 2.8 crepe/voile shrinkage · 4.9 leno · 4.10 jacquard refinement · 6.5 grey-to-finished weight loss · 7.2 seconds · 7.3 reprocessing · 8.6 packing/testing/commission.

### 4. Things to tell GP

- **Only 3 situations move up a level** (1.3 several yarns, 3.8 stripe weft, 1.6 '+ Lycra'), but 26 more get more accurate inside their level; the biggest are 3.1 (Rs 1 linen), 3.6 (yarn-dyed with coverage), 1.5/2.1 (47 wrong core-spun reads end), 7.1 and 6.4 (wastage by route).
- **5.2 is already Missing, not Partly:** loom and pattern uplifts have not been read since the 14 Dec cost table.
- **T3 moves piece-dyed figures:** final process wastage Dyeing 8% as cost/(1-8%) lifts piece-dyed should-cost by up to about 8.7%, less a little because weaving wastage leaves the dyeing part. Piece-dyed plain is today the best fit (-1.4% median, 92% within ±10%), so re-run that fit before GP calls T3 done. Prints gain 10% the same way (they are paid 37% above today); yarn-dyed is unchanged by that stage.
- **Covered by the tracks but not on the page:** width units, "TBC" costed with no verdict, knits skipped, "Understood as" on uploads, partly-read counts failing with a reason, GSM-only fabrics costed on weight, imports staying "not compared".
