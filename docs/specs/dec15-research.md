# RP-15Dec: research round on inputs and costing paths (GP, 15 Dec 2026). No build.

GP's brief, saved as written (file 00 of the RP-15Dec set), except one fabric code and one person's name, replaced with words (dec15-decisions.md D-1). Its evidence files 01-08 hold real data and stay outside the repo (rule 4). Findings: dec15-findings.md. Questions: dec15-questions.md. Defaults taken: dec15-decisions.md.

---

Read CLAUDE.md first.

This is a **research round**. It checks GP's outside review against main and live, measures, and plans. Build nothing. At the end, say the plan back in 3–5 lines (rules 1 and 8), then stop and wait for GP's OK.

## The files

All files are in `D:\Should be costing\Prompt\`, flat, each named `RP-15Dec_…`. If you can't open a path, ask GP to attach the file.

| File | What it is | Read |
|---|---|---|
| 00 (this) | The ask | Fully |
| 01 gaps-inputs-and-paths.md | 8 input gaps (I1–I8), a baseline (B0) and 10 path gaps (P1–P10), each with evidence, status vs dec11, likely track and the ask | Fully |
| 02 test-cases.md | Exact inputs and live results (rate master v17, 15 Dec): TC-A to TC-F, plus Qlty-1 | Fully |
| 03 count-golden-set.md / .json | 29 count strings with the expected yarn lines, and 18 that must be held until GP answers | Fully |
| 04 count-strings-all.csv | All 558 distinct count strings (4,053 rows) from GP's sheets, with content, construction, coverage and a colleague's manual split | Data |
| 05 coverage-notes-all.csv | All 110 distinct warp/weft coverage notes | Data |
| 06 situations-register.md | 72 costing situations with GP-side status and feedback | Reference |
| 07 research-woven-costing-logic-paths.md | The research behind the situations (gates 0–8) | Reference |
| 08 rightprice-check-vs-research.md | GP's earlier check: purchase fits by route, quote conversion | Reference |

**Rule 4.** Files 02–05 hold real data: GP's rates, fabric codes and sheet text. Read them, but never copy them into the repo. Checks use made-up look-alikes that show the same behaviour.

## Rules for this round

1. **Change nothing.** No code, no migration, no rate, no data, no deploy. Write only the four docs files under "What you write".
2. **Live, read only.** If you can reach the live RightPrice (its Claude tools or API), use only reading tools. `cost_fabric` is fine, because nothing is saved. Never call a tool that changes something.
3. **Proof, not opinion.** Every "confirmed" or "wrong" needs a file, function and line on main, or a run. Write the commit you checked.
4. **dec11 first.** Before judging a gap, say whether dec11 already decides it (D1–D15, parts I, K and L) and whether that part is merged and live. Don't re-ask what dec11 or its "Settled" lines settle.
5. **Parallel helpers.** Use read-only helpers in parallel, one per area: engine, count reader, uploads, purchases/PLM, rates. Before you write the findings, have one cold reviewer check them against the evidence.

## The work

**R0. Where we stand.**
- Main's commit.
- What of dec11 is merged and live: check migration 180, K8, K11–K15 and L.
- The live rate master version (expected 17).
- One line each.

**R1. Baseline (B0).** Reconcile Qlty-1 from ₹174.36 (dec11) to ₹203.89 (live v17, file 02) line by line, naming the rate tables that moved each group. Say whether the golden costing set needs a new reason line. Change nothing.

**R2. Each gap in file 01 (I1–I8, P1–P10).** For each one, give:
- its status vs dec11;
- confirmed, partly or wrong, with the code reference;
- the root cause;
- the smallest correct change;
- the owning track;
- its size (S, M or L);
- the golden figures that would move;
- the risks.

Look specifically for these:
- **P1:** where "Warp yarn mix" is parsed and checked, and why no cost line reads it.
- **P2:** where Pattern = Stripe sets the weft to undyed after "Weft (yarn dyed)" has been read.
- **I5:** where a blank dyed % becomes 100%.
- **TC-F3:** which code reads the PLM count "60 L" for purchase-order costing, why it gives Ne 60, and how TC-F3's linen purchase matched a ₹1/kg row. Create cost gets the same fabric right (TC-F1).

**R3. Reproduce file 02.**
- If you can reach live, run TC-A1 to TC-F3 there and confirm each figure.
- If not, reproduce each *behaviour* on the made-up rates: mix ignored, stripe override, blank dyed % = 100%, "L" read as Ne.
- For TC-B and TC-C, show that the expected ends-weighted figures (₹229.48 and ₹182.22) are what a correct split gives on the engine's own formula, or say why not.

**R4. Count reader coverage.**
1. Run today's reader(s) over file 04, weighted by `times_seen`, and over every distinct warp/weft count text in the fab library. Use both the Create cost path and the purchase/PLM path, if they differ.
2. Report read fully / partly / not / read wrong against file 03's golden set.
3. Group failures by pattern, with counts.
4. Propose the rules that reach at least 95% of rows, consistent with D11–D13 and GP's rules (in "Settled" below).
5. List every conflict: "L" (lea) vs "LY" (Lycra); a bare 2/xx on wool; "-" as a separator vs "2-50"; ratio order vs coverage.

**R5. Coverage notes.** Classify file 05's 110 notes into percentages, arrangements, ratios, yarn descriptions and noise. Propose how each feeds the dyed % and the ratio per yarn line. Include `1:1` stored as an Excel time (0.0424).

**R6. Inputs map.** Make a table of every way a fabric gets into RightPrice:
- Create cost;
- the Calculator template;
- bulk upload;
- `upload_to_fabric_list`;
- PLM fab library → purchase-order costing;
- mill cost sheets;
- intake.

For each, list the fields it carries against I1's `FabricSpec`. Say whether something like `FabricSpec` already exists, and how far engine.py is from reading yarn lines per side.

**R7. Situations register (file 06).** Confirm or correct each status with a code reference. In the findings, list only the rows you change.

## What you write

1. `docs/specs/dec15-research.md`: this brief, as dec11.md was saved.
2. `docs/specs/dec15-findings.md`:
   - **R0** in one line each;
   - **R1** as a table;
   - **R2** as one row per gap: ID · status vs dec11 · verdict · where (file:function:line) · root cause · change · track · size · figures that move;
   - **R3** as one row per test;
   - **R4** coverage figures before and after the proposed rules, the failure groups and the conflicts;
   - **R5** and **R6** as tables;
   - **R7**, only the changed rows.
3. `docs/specs/dec15-questions.md`: all questions at once, numbered, each a select-an-option with "(Recommended)" first (rule 8). Include file 01's "Decisions only GP can make" and file 03's Q01–Q18, merged where they overlap.
4. `docs/specs/dec15-decisions.md`: every default you took instead of asking.

Then, in the chat, say the plan back in 3–5 lines: the tracks, what changes, what stays, and a time range per track. **Build only after GP's OK.**

## Settled: do not ask

- **GP's count rules (15 Dec 2026, his words in chat):**
  - `+` means separate yarns.
  - No `+` means one yarn: "Acrylic/Viscose (60/40)" is the fibre blend inside one yarn, not a split.
  - A ratio after a `+` group splits EPI or PPI by that ratio, so it is a share of ends or picks.
  - Spandex written "+40D", "+70D" or "40 D" is one core-spun yarn.
  - "2/40" is two-ply, resultant 20.
- **dec11:** D1–D15 and each part's "Settled" lines, unless a finding shows a rule cannot work. Then say why, with the file and line.
- **Scope of this round:** no build, no rate change, no data change. The ₹1/kg rows, the class percentages and the print rates are GP's to change; this round only reports on them.
- **Imports (USD):** "not compared" until GP decides on a landed cost.
