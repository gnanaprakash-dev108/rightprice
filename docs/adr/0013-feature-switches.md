# 0013 Feature switches in the database

Status: Accepted, part F0, 3 Dec 2026. Files: `feature_flag` (db/031), `foundation/flags.py`, Settings and account >
Feature switches.

**Decision.** A switch's default is in the code (`foundation/flags.py` FLAGS, with a plain line about it); a row in
`feature_flag` overrides it. Admins switch it on, off or back to its default on the page (or the AI assistant with
`set_feature_switch`, when it may manage users); each change is in the change record. Values are read through a 15-second
cache, so a change reaches every worker within 15 seconds without a deploy.

**How to use it.** A new part ships with a switch defaulting to off, checks `flags.on("name")` on the server (and
`GET /api/flags` in the browser), and is switched on when GP is happy. Once it has been on for a release, remove the switch
and its row. First switches: `security_headers_strict` (off), `error_log` (on), `rate_limits` (on).
