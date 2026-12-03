# 0011 Ten years of history: indexes now, partitions later

Status: Accepted, part F0, 3 Dec 2026. Indexes: `db/030_integrity.sql`.

**Context.** One year is 114,350 purchase lines; ten years about 1.1 million. Query plans were taken on a copy of the seed
grown tenfold (1,143,500 lines), before and after the new indexes.

| Query | Before | After |
|---|---|---|
| Purchase lines, first page | 0.87 ms | 0.13 ms |
| Purchase lines, page 200 (offset 20,000) | 19.2 ms | 10.6 ms |
| Count of prices held to check | 67.7 ms | 0.05 ms |
| Prices held to check, the list | 64.7 ms | 0.01 ms |
| One month's lines | 0.58 ms | 0.14 ms |
| Whole-history totals (count, removed, mill lines, freight lanes) | 90 to 240 ms | unchanged |
| A period's lines (12 months) | 40 to 50 ms | unchanged |

**Decision.** Add the indexes now (`f0_purchase_line_listing`, `_held`, `_removed`, `f0_fabric_regroup_fabric`,
`f0_upload_sha256`, `f0_yarn_point_fetch`). Do not partition yet: at ten years every page query stays well under a quarter
of a second, and the brain reads only the last 12 months.

**When to partition.** When `purchase_line` passes about 3 million rows, or a whole-history total passes 1 second:
partition `purchase_line` by `doc_date` year (range), with a default partition for undated lines; `po_costing` by month
alongside. The deep page offsets (page 200) are better served by keyset paging (after the last row's date, PO and item)
than by partitions; that is a front-end change for FE-Purchases when it is needed. `error_log` is trimmed (90 days, 50,000
rows) and `audit_log` grows by hundreds of rows a year: neither needs it.
