"""GET /api/health/deep (part F0): is everything behind the site well, in one answer, for an admin or the AI assistant
after a deploy. /mcp/health stays the quick "is it up" (no database work); this one asks the database.

What it says: the database (reached, how long a query took, its version), the tables (every db/ file applied, and
which not), the database's own rules (foundation/integrity.py: validated, pending, broken), the brain (its job: working,
pending, last run, error), the error log (errors in the last 24 hours, the latest), Application Insights (on or why
not), the feature switches. "ok" is false when the database cannot be reached, a db/ file is not applied, or the brain
says an error. Nothing here changes anything."""
import glob
import os
import time

import store
from foundation import errors, flags, integrity, telemetry

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def deep():
    out, ok = {"app": "RightPrice"}, True
    t0 = time.monotonic()
    st = store.get()
    try:
        with st.tx() as c:
            c.one("SELECT 1")
            version = c.one("SHOW server_version")[0]
            applied = {r[0] for r in c.all("SELECT name FROM schema_migration")}
        out["database"] = {"ok": True, "ms": round((time.monotonic() - t0) * 1000, 1), "server_version": version, "where": st.where()}
    except Exception as e:
        out["database"] = {"ok": False, "error": str(e)[:300], "where": st.where()}
        return dict(out, ok=False)
    files = sorted(os.path.basename(p) for p in glob.glob(os.path.join(HERE, "db", "[0-9][0-9][0-9]_*.sql")))
    missing = [f for f in files if f not in applied]
    out["tables"] = {"ok": not missing, "files": len(files), "applied": len(applied), "not_applied": missing,
                     "newest": files[-1] if files else None}
    from rules import mill_rekey               # the one data step in Python (part P1): not done yet = it failed at start (see the errors)
    out["tables"]["steps_not_applied"] = [] if mill_rekey.STEP in applied else [mill_rekey.STEP]
    ok &= not missing
    try:
        pend = integrity.pending()
    except Exception as e:
        pend = [("?", f"(could not be read: {type(e).__name__})")]
    ist = integrity.state()
    out["rules"] = {"ok": not ist["problems"], "pending": [n for _, n in pend], "last_check": ist["ran_at"],
                    "validated_last_check": ist["validated"], "unique_added_last_check": ist["added"], "problems": ist["problems"]}
    try:
        from rules import brain
        b = brain.status()
        last = b.get("last_done") or {}
        out["brain"] = {"ok": not b.get("error"), "working": b.get("working"), "pending": b.get("pending"), "error": b.get("error"),
                        "last_done": {k: last.get(k) for k in ("id", "finished_at", "codes", "costs_total", "seconds")} if last else None,
                        "counts": b.get("counts")}
        ok &= not b.get("error")
    except Exception as e:
        out["brain"] = {"ok": False, "error": f"{type(e).__name__}: {e}"[:300]}
        ok = False
    try:
        e = errors.recent(limit=5)
        out["errors"] = {"last_24_hours": e["last_24_hours"], "latest": e["latest"],
                         "newest": [{k: r[k] for k in ("at", "source", "path", "status", "error_type", "message")} for r in e["rows"]]}
    except Exception as ex:
        out["errors"] = {"error": f"{type(ex).__name__}: {ex}"[:300]}
    out["application_insights"] = telemetry.state()
    out["feature_switches"] = flags.values()
    out["ms"] = round((time.monotonic() - t0) * 1000, 1)
    return dict(out, ok=bool(ok))
