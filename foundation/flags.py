"""Feature switches (part F0, 3 Dec 2026): a new part ships to the live site switched off, is switched on by an admin
(Settings and account > Feature switches, or POST /api/admin/flags) when GP has seen it, and switched off again at once
if it misbehaves: no deploy, no revert. docs/adr/0013-feature-switches.md.

How a part uses one:
1. Add it to FLAGS below: its name, its default (normally False: dark), and one plain line for the admin page.
2. In the code: `from foundation import flags` then `if flags.on("rightcost_v2"): ...` (Python), or in a page
   `RP.flags["rightcost_v2"]` after `GET /api/flags` (web/pages/admin.js loads them into RP.flags).
3. When the part is settled for good, remove the switch and its `if` in one change (a switch is not a setting).
A switch's value is its row in feature_flag if an admin set it, else its default here. Read at most every TTL seconds per
process (a switch flipped reaches every page within that), and at once in the process that flipped it. Every flip is in
the change record (foundation/audit.py)."""
import threading
import time

import store
import data_foundation as dfd

# name: (default, what it does, in plain words)
FLAGS = {
    "security_headers_strict": (False, "Stop inline scripts too (the stricter Content-Security-Policy, now only reported in the "
                                       "browser's console). Switch on only once no page has an inline script."),
    "error_log": (True, "Keep server errors in the error log (Settings and account > Error log)."),
    "rate_limits": (True, "Limit how often the AI assistant's address and the uploads may be called (protects the site from a runaway script)."),
}
TTL = 15.0
_cache = {"at": 0.0, "rows": None}
_lock = threading.Lock()


def _rows():
    now = time.monotonic()
    with _lock:
        if _cache["rows"] is not None and now - _cache["at"] < TTL:
            return _cache["rows"]
    try:
        with store.get().tx() as c:
            rows = dfd.flags(c)
    except Exception:
        rows = _cache["rows"] or {}         # the database away: what was last read, else the defaults
    with _lock:
        _cache.update(at=now, rows=rows)
    return rows


def on(name):
    """Whether a switch is on: an admin's setting, else its default. An unknown name is off."""
    if name not in FLAGS:
        return False
    row = _rows().get(name)
    return bool(row["enabled"]) if row else bool(FLAGS[name][0])


def peek(name):
    """on(name) from what was read within the last TTL seconds, without the database; None when that is stale."""
    with _lock:
        rows = _cache["rows"] if _cache["rows"] is not None and time.monotonic() - _cache["at"] < TTL else None
    if rows is None:
        return None
    if name not in FLAGS:
        return False
    return bool(rows[name]["enabled"]) if name in rows else bool(FLAGS[name][0])


def view():
    rows = _rows()
    return {"flags": [{"name": k, "default": d, "about": about, "enabled": bool(rows[k]["enabled"]) if k in rows else d,
                       "set": k in rows, "changed_at": rows[k]["changed_at"] if k in rows else None,
                       "changed_by": rows[k]["changed_by"] if k in rows else None} for k, (d, about) in FLAGS.items()],
            "note": "A switch at its default follows the code; one an admin set stays as set until set again or reset. "
                    "Every change is in the change record."}


def values():
    """{name: on} for the pages (GET /api/flags)."""
    return {k: on(k) for k in FLAGS}


def change(payload, who=""):
    """{"name", "enabled": true|false|null (null: back to its default), "note"}: an admin's action, recorded."""
    from rules import common
    from foundation import audit
    p = payload or {}
    name = str(p.get("name") or "")
    if name not in FLAGS:
        raise common.Refused(400, f"There is no feature switch called {name[:60]!r}.")
    enabled = p.get("enabled")
    if enabled is not None and not isinstance(enabled, bool):
        raise common.Refused(400, "Say on (true), off (false), or back to its default (null).")
    before = on(name)
    with store.get().tx(write=dfd.FLAGS) as c:
        if enabled is None:
            dfd.clear_flag(c, name)
        else:
            dfd.set_flag(c, name, enabled, store._now(), who, str(p.get("note") or "")[:200])
        audit.record("feature_flag", name, "back to its default" if enabled is None else ("switched on" if enabled else "switched off"),
                     before={"enabled": before}, after={"enabled": FLAGS[name][0] if enabled is None else enabled}, who=who, c=c)
    with _lock:
        _cache.update(at=0.0, rows=None)
    return view()
