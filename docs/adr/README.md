# Architecture decisions

One short page per decision that shapes RightPrice for years: what was decided, why, and what follows. Written down in
part F0 (3 Dec 2026); the first eight record decisions GP made earlier, the rest are part F0's own. A decision that
changes gets a new page that says which one it replaces (the old page stays, marked "Replaced by").

| No. | Decision | Status |
|---|---|---|
| [0001](0001-postgresql-only.md) | PostgreSQL is the only store | Accepted (1 Dec 2026) |
| [0002](0002-named-blocks.md) | The code is split into named blocks | Accepted (1 Dec 2026) |
| [0003](0003-brain-background-costing.md) | The brain costs every purchase in the background | Accepted (1 Dec 2026) |
| [0004](0004-purchase-series-rule.md) | Only purchase series 331/M33, 321/M70 and 930 are kept | Accepted (1 Dec 2026) |
| [0005](0005-freight-lanes.md) | Freight is a rate a kilo per lane | Accepted (1 Dec 2026) |
| [0006](0006-single-classifier.md) | One classifier for every verdict | Accepted (2 Dec 2026) |
| [0007](0007-not-reliable-rule.md) | Unreliable should-costs are never set against a price | Accepted (2 Dec 2026) |
| [0008](0008-python-311.md) | Python 3.11 everywhere | Accepted |
| [0009](0009-database-rules-not-valid.md) | Database rules are added NOT VALID and checked in the background | Accepted (3 Dec 2026, F0) |
| [0010](0010-one-change-record.md) | One change record (audit_log) for every admin change | Accepted (3 Dec 2026, F0) |
| [0011](0011-ten-year-readiness.md) | Ten years of history: indexes now, partitions later | Accepted (3 Dec 2026, F0) |
| [0012](0012-monitoring-and-error-log.md) | Request logs, an in-app error log, optional Application Insights | Accepted (3 Dec 2026, F0) |
| [0013](0013-feature-switches.md) | Feature switches in the database | Accepted (3 Dec 2026, F0) |
| [0014](0014-lint-gate.md) | A lint gate at pyflakes level, never style | Accepted (3 Dec 2026, F0) |
| [0015](0015-security-headers-and-limits.md) | Security headers, body limits and rate limits in the app | Accepted (3 Dec 2026, F0) |
| [0016](0016-golden-costing-set.md) | A golden costing set guards every costing | Accepted (3 Dec 2026, F0) |
| [0017](0017-parts-plug-in.md) | A new part plugs in with one line per shared file | Accepted (3 Dec 2026, F0) |
