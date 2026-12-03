# 0002 The code is split into named blocks

Status: Accepted, GP, 1 Dec 2026 (pull requests 52 to 54). Map: [docs/BLOCKS.md](../BLOCKS.md).

**Decision.** Every file belongs to exactly one named block (FE- front end, BE- rules, DB- tables, and CHECKS, DEPLOY,
DATA, TOOLS, DOCS). Each block lists its files, `/api` addresses, tables and check tags, and keeps a dated note in
`docs/blocks/<BLOCK>.md`. `tools/blocks_check.py` fails when a file is in no block or two, or a check is untagged.

**Consequences.** Work is asked for and reviewed by block. A pull request touching only FE- and BE- blocks runs only their
checks and a smoke test; a DB- block, CHECKS, DEPLOY or the map runs everything. New parts add new blocks (F0: FE-Admin,
BE-Platform, DB-Platform) rather than growing old ones.
