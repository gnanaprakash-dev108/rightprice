# 0014 A lint gate at pyflakes level, never style

Status: Accepted, part F0, 3 Dec 2026. Files: `ruff.toml`, the "lint" job in `.github/workflows/checks.yml`.

**Decision.** ruff with only pyflakes rules (F) and syntax errors (E9): names never defined, imports and variables never
used, duplicate definitions. No style or formatting rule, so no mass reformatting and no conflicts between builders. Every
front-end script must parse (`node --check`). The job is required by the final "checks" job. The faults already in files
other builders were changing that week are listed in `ruff.toml` per file, to clear on a quiet day; a new fault anywhere
else fails. `pip-audit` lists known advisories in the packages, report only.

**Consequences.** Dead imports and typos in names are caught before review. Raising the level (for example bugbear rules)
is a later, separate decision.
