"""The error log (part F0, GP 3 Dec 2026: "live error monitoring"): every server error (an answer of 500 or more, or an
error no route caught) and every background job that failed, kept in the database (error_log, db/031) so that GP, an
admin, or the AI assistant after a deploy (its tool recent_errors) sees them without the Azure portal. Settings and
account > Error log; GET /api/admin/errors.

What a row holds: the time, the request's id (the X-Request-ID the answer carried, also in the server's log line), the
method and address (never the query, never the body), the status, the error's type, its message (500 characters, the
database password taken out) and the last frames of the traceback (2,000 characters), and the signed-in address if
there was one. Nothing else: no figures, no file, no payload.

Kept: 90 days and at most 50,000 rows (trimmed at start and every 200 rows written). Switched off by the feature
switch "error_log" (on by default). Writing a row never raises: an error log that fails says so on stderr only.

Background jobs: the brain's loop notes its own failure (rules/brain.py), and watch_jobs() copies each failed purchase
file, Fab library upload, brain run, forecast training and price-source reading into the log once (by its table and id),
so a job that failed while nobody looked is still seen."""
import datetime as dt
import sys
import threading
import re
import time
import traceback

import store
import data_foundation as dfd
from foundation import clock, context

KEEP_DAYS, KEEP_ROWS, TRIM_EVERY = 90, 50000, 200
_written = {"n": 0}
_lock = threading.Lock()


_DATA = re.compile(r"(DETAIL:[^\n]*|Failing row contains \(.*?\)(?=\.?\s|$)|Key \(.*?\)=\(.*?\)[^\n]*)", re.S)


def _scrub(text):
    """No figures kept: the database's DETAIL lines ("Failing row contains (...)", "Key (code)=(...)") hold whole rows of
    prices and rates, so they are cut; then the password and the database address go."""
    text = _DATA.sub("[row not kept]", text or "")
    try:
        return store.get().scrub(text)
    except Exception:
        return text


def _trace(exc):
    if exc is None or exc.__traceback__ is None:
        return ""
    return "".join(traceback.format_exception(type(exc), exc, exc.__traceback__, limit=-6))[-2000:]


def note(exc=None, *, source="request", path="", method="", status=None, message="", request_id=None, who=None, trace=None):
    """Keep one error. exc: the exception (its type, message and traceback), or None with message. Never raises."""
    try:
        from foundation import flags
        if not flags.on("error_log"):
            return False
        row = {"at": store._now(), "request_id": (context.request_id.get() if request_id is None else request_id)[:80],
               "source": source[:80], "method": (method or "")[:10], "path": (path or "").split("?", 1)[0][:300],
               "status": status, "error_type": (type(exc).__name__ if exc is not None else "")[:80],
               "message": _scrub(message or (str(exc) if exc is not None else ""))[:500],
               "trace": _scrub(trace if trace is not None else _trace(exc))[:2000],
               "who": (context.who.get() if who is None else who)[:120]}
        with store.get().tx(write=dfd.ERRORS) as c:
            dfd.add_error(c, row)
        with _lock:
            _written["n"] += 1
            due = _written["n"] % TRIM_EVERY == 0
        if due:
            trim()
        return True
    except Exception as e:
        print(f"RightPrice: the error log could not be written ({type(e).__name__}: {e})", file=sys.stderr, flush=True)
        return False


def trim():
    try:
        cut = (clock.utc_naive() - dt.timedelta(days=KEEP_DAYS)).isoformat(timespec="seconds")
        with store.get().tx(write=dfd.ERRORS) as c:
            return dfd.trim_errors(c, cut, KEEP_ROWS)
    except Exception:
        return 0


def recent(limit=50, since=""):
    """The newest errors (at most 500), and how many in the last 24 hours."""
    limit = max(1, min(500, int(limit or 50)))
    since = str(since or "").strip()
    if since and len(since) == 10:
        since += "T00:00:00"
    day = (clock.utc_naive() - dt.timedelta(days=1)).isoformat(timespec="seconds")
    with store.get().tx() as c:
        rows = dfd.errors(c, limit, since)
        n24, last = dfd.error_counts(c, day)
    return {"rows": rows, "last_24_hours": n24, "latest": last, "kept": f"{KEEP_DAYS} days, at most {KEEP_ROWS:,} rows",
            "note": "Server errors and background jobs that failed, newest first. No request body or figures are kept."}


# ------------------------------------------------------------------ background jobs that failed
# (table, the error's source, when it failed, what it was) - each failed row copied in once
JOBS = [("upload", "background: a purchase file", "coalesce(finished_at, uploaded_at)", "filename"),
        ("fab_library_upload", "background: a Fab library upload", "coalesce(finished_at, uploaded_at)", "filename"),
        ("po_costing_run", "background: the brain", "coalesce(finished_at, started_at)", "reason"),
        ("yarn_forecast_run", "background: the yarn forecast", "coalesce(finished_at, started_at)", "why"),
        ("yarn_fetch", "background: a yarn price source", "coalesce(finished_at, asked_at)", "source")]


def copy_failed_jobs(since_days=7):
    """Each failed job of the last `since_days` not yet in the log, written once (its request id is "<table>:<id>")."""
    added = 0
    cut = (clock.utc_naive() - dt.timedelta(days=since_days)).isoformat(timespec="seconds")
    for table, source, when, what_col in JOBS:
        try:
            with store.get().tx() as c:
                got = c.all(f"SELECT id, {when}, error, {what_col} FROM {table} WHERE status = 'failed' AND coalesce({when}, '') >= %s", (cut,))
                have = {r[0] for r in c.all("SELECT request_id FROM error_log WHERE request_id LIKE %s", (table + ":%",))}
            for i, at, err, what in got:
                if f"{table}:{i}" in have:
                    continue
                note(None, source=source, path=f"{table}/{i}", message=f"{what or ''}: {err or 'failed'}"[:500],
                     request_id=f"{table}:{i}", who="", trace="")
                added += 1
        except Exception:
            continue            # a table not there yet (an older database) or the database away: the next look tries again
    return added


def watch_jobs(every=60.0):
    """A daemon thread: trims the log at start, then copies failed jobs in every `every` seconds."""
    def loop():
        time.sleep(5)
        trim()
        while True:
            copy_failed_jobs()
            time.sleep(every)
    t = threading.Thread(target=loop, name="rightprice-error-watch", daemon=True)
    t.start()
    return t


def thread_hook():
    """Errors that end a thread nobody catches go to the log too (and to stderr, as before)."""
    old = threading.excepthook

    def hook(args):
        if args.exc_type is not SystemExit:
            note(args.exc_value, source=f"background: thread {getattr(args.thread, 'name', '')}"[:80], request_id="", who="")
        old(args)
    threading.excepthook = hook
