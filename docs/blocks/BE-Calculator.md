# BE-Calculator: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#be-calculator). Right cost as the Calculator: quotes checked and kept, costed by the brain, put on GP's terms, grouped, and the page's figures and files.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Part F2, the Calculator (3 Dec 2026, branch claude/sleepy-dirac-dknzrp-f2)

No second costing path: `rules/brain.py` `quote_costings` gives a code the brain holds its held costing (the same should-cost as its purchase), any other code today's costing by the brain's function. Quotes are put on GP's terms: delivered (freight included), GST excluded; an upload says otherwise and its quotes are adjusted (GST taken out; a freight-less quote given the lane's freight). Freight: Prices > Freight rates, Rs/kg x the fabric's kg a metre (GSM x width / 1000); no lane: "Freight not set: the difference includes freight". Items group: the code's own Fab group, else a group of the same construction (the brain's signature, width tolerance), else a new F-number. A not-reliable code (the brain's data conflict) has no should-cost, gap or verdict anywhere. Column mappings per mill (`calc_mapping`). Clear is an admin's only (fixed), refused while user roles are off. Rows from before F2 are given an upload once at start (idempotent). Checked: check_server calculator_checks (property checks: the brain's should-cost to the paisa; a not-reliable should-cost in no table, draft or Excel).
