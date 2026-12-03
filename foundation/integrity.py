"""The database's own rules, checked on the rows already there (part F0, 3 Dec 2026). db/030_integrity.sql adds each
rule NOT VALID: PostgreSQL holds every row written from then on to it, without reading the old ones. Here, in the
background after start, each rule not yet validated is checked on the old rows (ALTER TABLE ... VALIDATE CONSTRAINT:
reads and writes go on meanwhile), and the unique rules are added (CREATE UNIQUE INDEX CONCURRENTLY: likewise). A rule
the old rows break is reported (GET /api/health/deep, Settings and account > Database health, the error log), never
"mended": the rows stay as they are, for a person to look at. Once every rule holds, a start finds nothing to do.

Runs on a connection of its own, outside any transaction (CONCURRENTLY needs that), with a statement timeout."""
import sys
import threading
import time

import store

# unique rules the code keeps, added CONCURRENTLY: (index name, table, the statement)
UNIQUE = [
    ("f0_yarn_rate_dated_live", "yarn_rate_dated",
     "CREATE UNIQUE INDEX CONCURRENTLY IF NOT EXISTS f0_yarn_rate_dated_live ON yarn_rate_dated (yarn_key, valid_from) WHERE removed_at IS NULL"),
]
_state = {"ran_at": None, "validated": [], "added": [], "problems": [], "running": False}
_lock = threading.Lock()
_run_lock = threading.Lock()        # one check at a time; a second caller waits for it, then finds what is left


def _connect():
    import psycopg
    s = store.get()
    params = dict(s._pg, connect_timeout=15, application_name="rightprice-integrity", autocommit=True,
                  options="-c statement_timeout=600000 -c lock_timeout=10000")
    return psycopg.connect(**params)


def pending(conn=None):
    """The F0 rules not yet validated: [(table, name)]."""
    own = conn is None
    conn = conn or _connect()
    try:
        return [(t, n) for t, n in conn.execute("SELECT conrelid::regclass::text, conname FROM pg_constraint "
                                                "WHERE NOT convalidated AND conname LIKE 'f0\\_%%' ORDER BY 2").fetchall()]
    finally:
        if own:
            conn.close()


def run():
    """Validate what is pending and add the unique rules. Returns the state (what was done, what the data breaks)."""
    with _run_lock:
        return _run()


def _run():
    with _lock:
        _state["running"] = True
    validated, added, problems = [], [], []
    try:
        with _connect() as conn:
            for table, name in pending(conn):
                try:
                    conn.execute(f'ALTER TABLE {table} VALIDATE CONSTRAINT "{name}"')
                    validated.append(name)
                except Exception as e:
                    problems.append({"rule": name, "table": table, "why": str(e).splitlines()[0][:300],
                                     "what_to_do": "Rows already stored break this rule; new rows are held to it. Ask the build to look; nothing was changed."})
            for name, table, sql in UNIQUE:
                try:
                    bad = conn.execute("SELECT indisvalid FROM pg_index WHERE indexrelid = to_regclass(%s)", (name,)).fetchone()
                    if bad is not None and not bad[0]:
                        conn.execute(f"DROP INDEX CONCURRENTLY IF EXISTS {name}")      # a build that failed before: try again
                    if bad is None or not bad[0]:
                        conn.execute(sql)
                        added.append(name)
                except Exception as e:
                    try:
                        conn.execute(f"DROP INDEX CONCURRENTLY IF EXISTS {name}")
                    except Exception:
                        pass
                    problems.append({"rule": name, "table": table, "why": str(e).splitlines()[0][:300],
                                     "what_to_do": "Rows already stored repeat what should be one; nothing was changed."})
    except Exception as e:
        problems.append({"rule": "(all)", "table": "", "why": f"{type(e).__name__}: {str(e).splitlines()[0][:300] if str(e) else ''}",
                         "what_to_do": "The database could not be reached for the check; the next start tries again."})
    finally:
        with _lock:
            _state.update(ran_at=store._now(), validated=validated, added=added, problems=problems, running=False)
    if problems:
        from foundation import errors
        for p in problems:
            errors.note(None, source="background: database rules", path=p["table"], message=f"{p['rule']}: {p['why']}", request_id="", who="")
        print(f"RightPrice: database rules not yet holding on the stored rows: {problems}", file=sys.stderr, flush=True)
    return dict(_state)


def state():
    with _lock:
        return {k: v for k, v in _state.items()}


def start(delay=20.0):
    """In a daemon thread, `delay` seconds after start (the pages first)."""
    def go():
        time.sleep(delay)
        run()
    t = threading.Thread(target=go, name="rightprice-integrity", daemon=True)
    t.start()
    return t
