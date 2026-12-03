# 0001 PostgreSQL is the only store

Status: Accepted, GP, 1 Dec 2026 (pull request 50). Details: [DB-Store](../blocks/DB-Store.md).

**Context.** RightPrice began on files, then had three stores (files, SQLite, PostgreSQL), each with its own branches in
the code and its own checks. The live site has run on Azure PostgreSQL since 27 Nov 2026.

**Decision.** PostgreSQL 16 (the Azure Flexible Server version) is the only store. With no `DATABASE_URL` the app starts and
every page says the database is not in use; it never falls back to files. Tables are made and changed only by the numbered
files in `db/`, applied once each at start (store.py).

**Consequences.** One SQL dialect, one set of checks (on a throwaway PostgreSQL 16 in CI). Database features (constraints,
partial indexes, partitions, `CONCURRENTLY`) can be relied on. The engine still reads `data/Rate_Master.xlsx` offline for
check_engine.py and the golden set.
