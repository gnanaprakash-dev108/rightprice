# BE-Server: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#be-server). The web requests layer: reads a request, checks who may make it, calls one rule and shapes the answer; serves the front end; what every rule shares (the rate master in use, kept answers, small conversions).

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

No section of the old PROGRESS.md was about this block alone, and none names its files; see [docs/HISTORY.md](../HISTORY.md).

## Part P2, the gap study's rows 7 to 16 (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-p2; not merged)

Two lines put part P2's routes on the app: `foundation.parts.include(app, "rules.fabric_detail")` and `(app, "rules.rate_versions")`.
