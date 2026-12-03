# 0016 A golden costing set guards every costing

Status: Accepted, part F0, 3 Dec 2026. Files: `checks/golden_costing.py`, `checks/fixtures/golden_costing.json`.

**Decision.** 32 made-up constructions (no GP data) across every route (RFD/bleached, piece dyed, yarn dyed, printed,
yarn-dyed print) are costed on `data/Rate_Master.xlsx` offline, and every figure (total a metre, per kg, GSM, each cost
group and each line) must stay within 0.5% (or Rs 0.05) of the file. A change that moves costings on purpose updates the
file with `--update --reason "..."`; the check fails when the file differs from main's without a new reason line. It runs
in check_engine.py and in the lint job.

**Consequences.** No costing moves silently; every move has a dated reason in the file's history.
