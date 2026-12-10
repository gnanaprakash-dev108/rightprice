"""The Uploads page's tables (db/100_uploads.sql, DB-Uploads): the log of every file brought in, and each batch's lines. Only
SQL: what is decided about them is in rules/uploads.py (the log, who sees what) and rules/quote_job.py (a quote file costed
line by line). Every function takes the cursor of a transaction opened with store.get().tx()."""
import json

WRITE = "uploads"           # store.LOCKS_WITH: a row of the log is one statement on its own row; no version moves, no writer waits
ALIVE = "uploads_alive"     # a quote job's sign of life: no lock either (it must land while the job writes its lines)
LOG = ("id, object, filename, status, uploaded_by, owner_email, uploaded_at, started_at, completed_at, alive_at, runner, step, "
       "lines_total, lines_done, failed, passed, error, summary, ref_kind, ref_id, sha256, payload, held_until, imported_at, imported_by, "
       "file IS NOT NULL AS has_file, failed_file IS NOT NULL AS has_failed_file")
LINE = "n, line, fabric, should, status, why, seen_key"
FIELDS = {"status", "started_at", "completed_at", "alive_at", "runner", "step", "lines_total", "lines_done", "failed", "passed", "error",
          "summary", "payload", "held_until", "imported_at", "imported_by", "sha256"}


def _dicts(c, sql, params=()):
    cur = c.run(sql, params).cur
    names = [d[0] for d in cur.description]
    return [dict(zip(names, r)) for r in cur.fetchall()]


def _row(r):
    r = dict(r)
    for k in ("summary", "payload"):
        try:
            r[k] = json.loads(r[k]) if r.get(k) else {}
        except ValueError:
            r[k] = {}
    return r


def add(c, row):
    """A new batch: {object, filename, status, uploaded_by, owner_email, uploaded_at, ...any of FIELDS, ref_kind, ref_id, file}.
    Its number."""
    cols = {k: v for k, v in row.items() if k in FIELDS | {"object", "filename", "uploaded_by", "owner_email", "uploaded_at", "ref_kind",
                                                           "ref_id", "file"}}
    for k in ("summary", "payload"):
        if k in cols and not isinstance(cols[k], str):
            cols[k] = json.dumps(cols[k], default=str)
    names = ", ".join(cols)
    marks = ", ".join(["%s"] * len(cols))
    return c.one(f"INSERT INTO upload_log ({names}) VALUES ({marks}) RETURNING id", list(cols.values()))[0]


def set(c, log_id, when=None, **fields):
    """Change some of a batch's fields (FIELDS; summary and payload as dicts), and file=None lets its file go; failed_file: the
    failed rows' Excel (bytes) or None. when: {field: value} the batch must still have (else nothing changes). Answers how
    many batches changed (0 or 1)."""
    sets, vals = [], []
    for k, v in fields.items():
        if k in ("file", "failed_file") and v is None:
            sets.append(f"{k} = NULL")
            continue
        if k == "failed_file":
            sets.append("failed_file = %s")
            vals.append(v)
            continue
        if k not in FIELDS:
            raise ValueError(f"upload_log has no field {k}")
        sets.append(f"{k} = %s")
        vals.append(json.dumps(v, default=str) if k in ("summary", "payload") and not isinstance(v, str) else v)
    where, wvals = ["id = %s"], [log_id]
    for k, v in (when or {}).items():
        if k not in FIELDS:
            raise ValueError(f"upload_log has no field {k}")
        where.append(f"{k} = %s")
        wvals.append(v)
    if not sets:
        return 0
    return c.run(f"UPDATE upload_log SET {', '.join(sets)} WHERE {' AND '.join(where)}", vals + wvals).rowcount


def claim(c, log_id, at, runner):
    """A queued batch taken by this process to cost (1), or already taken by another (0)."""
    return c.run("UPDATE upload_log SET status = 'working', started_at = coalesce(started_at, %s), alive_at = %s, runner = %s, "
                 "step = %s WHERE id = %s AND status = 'queued'", (at, at, runner, "Costing each line", log_id)).rowcount


def requeue(c, log_id, step):
    c.run("UPDATE upload_log SET status = 'queued', runner = NULL, step = %s WHERE id = %s AND status = 'working'", (step, log_id))


def one(c, log_id):
    rows = _dicts(c, f"SELECT {LOG} FROM upload_log WHERE id = %s", (log_id,))
    return _row(rows[0]) if rows else None


def rows(c, owner=None):
    """Every batch, newest first (owner: only that person's)."""
    if owner is None:
        return [_row(r) for r in _dicts(c, f"SELECT {LOG} FROM upload_log ORDER BY id DESC")]
    return [_row(r) for r in _dicts(c, f"SELECT {LOG} FROM upload_log WHERE owner_email = %s ORDER BY id DESC", (owner,))]


def waiting(c):
    """The quote batches not finished costing: (id, status, alive_at, runner), oldest first."""
    return c.all("SELECT id, status, alive_at, runner FROM upload_log WHERE status IN ('queued', 'working') AND ref_kind IS NULL "
                 "AND object = 'Right cost quotes' ORDER BY id")


def file(c, log_id):
    r = c.one("SELECT file FROM upload_log WHERE id = %s", (log_id,))
    return None if r is None or r[0] is None else bytes(r[0])


def failed_file(c, log_id):
    """The failed rows' Excel kept for a batch (bytes), or None."""
    r = c.one("SELECT failed_file FROM upload_log WHERE id = %s", (log_id,))
    return None if r is None or r[0] is None else bytes(r[0])


def failed_lines(c, log_id, limit=None):
    """A batch's lines that failed (not costed, left out), in the file's order (limit: the first ones only)."""
    sql = f"SELECT {LINE} FROM upload_log_line WHERE log_id = %s AND status IN ('not_costed', 'left_out') ORDER BY n"
    if limit is not None:
        sql += f" LIMIT {int(limit)}"
    return _dicts(c, sql, (log_id,))


def open_count(c, owner, by):
    """How many quote batches one person has queued, being costed or waiting for Import (their e-mail, else their name)."""
    if owner:
        r = c.one("SELECT COUNT(*) FROM upload_log WHERE status IN ('queued', 'working', 'ready') AND ref_kind IS NULL "
                  "AND object = 'Right cost quotes' AND owner_email = %s", (owner,))
    else:
        r = c.one("SELECT COUNT(*) FROM upload_log WHERE status IN ('queued', 'working', 'ready') AND ref_kind IS NULL "
                  "AND object = 'Right cost quotes' AND owner_email = '' AND uploaded_by = %s", (by,))
    return int(r[0] if r else 0)


def ready_past(c, at):
    """The batches waiting for Import whose hold ended before `at`."""
    return [i for (i,) in c.all("SELECT id FROM upload_log WHERE status = 'ready' AND held_until IS NOT NULL AND held_until < %s", (at,))]


def add_lines(c, log_id, lines):
    """lines: [{n, line, fabric, should, status, why, seen_key}] (a line already there is left as it is)."""
    rows_ = [(log_id, x["n"], x.get("line"), str(x.get("fabric") or "")[:200], x.get("should"), x.get("status") or "waiting",
              str(x.get("why") or "")[:2000], x.get("seen_key")) for x in lines]
    if rows_:
        c.many("INSERT INTO upload_log_line (log_id, n, line, fabric, should, status, why, seen_key) VALUES (%s, %s, %s, %s, %s, %s, %s, %s) "
               "ON CONFLICT (log_id, n) DO NOTHING", rows_)


def set_line(c, log_id, n, **fields):
    sets = [f"{k} = %s" for k in fields if k in ("fabric", "should", "status", "why", "seen_key", "line")]
    vals = [fields[k] for k in fields if k in ("fabric", "should", "status", "why", "seen_key", "line")]
    c.run(f"UPDATE upload_log_line SET {', '.join(sets)} WHERE log_id = %s AND n = %s", vals + [log_id, n])


def lines(c, log_id):
    return _dicts(c, f"SELECT {LINE} FROM upload_log_line WHERE log_id = %s ORDER BY n", (log_id,))


def line_counts(c, log_id):
    """{status: lines} of a batch."""
    return dict(c.all("SELECT status, count(*) FROM upload_log_line WHERE log_id = %s GROUP BY status", (log_id,)))


def purchase_jobs(c, ids):
    """The purchase files' own uploads (data_purchases' upload table) these batches name: {id: {...}}."""
    if not ids:
        return {}
    marks = ", ".join(["%s"] * len(ids))
    got = _dicts(c, f"SELECT id, status, step, started_at, finished_at, error, rows_total, rows_skipped FROM upload WHERE id IN ({marks})",
                 sorted(ids))
    return {r["id"]: r for r in got}


def library_jobs(c, ids):
    """The Fab library's own uploads (fab_library_upload) these batches name: {id: {...}}."""
    if not ids:
        return {}
    marks = ", ".join(["%s"] * len(ids))
    got = _dicts(c, f"SELECT id, status, step, started_at, finished_at, error, rows_total, rows_no_code FROM fab_library_upload "
                    f"WHERE id IN ({marks})", sorted(ids))
    return {r["id"]: r for r in got}


def skipped_of_purchase(c, upload_id):
    """A purchase file's lines not read, with why (data_purchases keeps them on its upload)."""
    r = c.one("SELECT skipped FROM upload WHERE id = %s", (upload_id,))
    try:
        return json.loads(r[0]) if r and r[0] else []
    except ValueError:
        return []
