"""Part F0, the foundation (3 Dec 2026): what every later part stands on, kept apart from the business rules.

- audit.py      one record of every admin change (audit_log): who, when, what, before and after
- flags.py      feature switches: ship a part dark, switch it on or off without a deploy
- errors.py     the error log (error_log): server errors and failed background jobs, seen without Azure
- integrity.py  the database's own rules checked on the stored rows, in the background (db/030)
- health.py     GET /api/health/deep: database, tables, rules, the brain, errors, in one answer
- telemetry.py  Azure Application Insights, only when its connection string is set
- web.py        the layers round every request (request id and JSON log, security headers, rate and size limits) and
                the addresses; install(app) puts it all on the app (server.py calls it once)
- mcp_tools.py  the AI assistant's read tools for these (change_record, recent_errors, deep_health, feature_switches)
The SQL is in data_foundation.py; the tables in db/030_integrity.sql and db/031_audit_flags_errors.sql. The block is
BE-Platform (docs/BLOCKS.md); the why of each choice is in docs/adr/."""


def install(app):
    from foundation import web
    web.install(app)
