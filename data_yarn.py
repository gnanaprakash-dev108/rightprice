"""Stage 6: the tables of the yarn forecast (db/008_yarn_forecast.sql), read and written through the data layer. Only in
a database: on the files store there are none, and the forecast pages say so.

What is kept, read, trained and shown is decided in rules/yarn_data.py and rules/forecast.py; this module only keeps the
rows. Writers of the data take the 'yarndata' kind's lock, writers of a training the 'forecast' kind's; a reading's or a
training's progress moves no version (no page needs working out again for it).
"""
import datetime as dt
import json

import store

POINT_COLS = ["id", "series", "month", "value", "unit", "source", "fetch_id", "detail", "entered_by", "entered_at",
              "removed_at", "removed_by", "removed_why"]
FETCH_COLS = ["id", "source", "how", "status", "asked_by", "asked_at", "beat_at", "progress", "finished_at", "result",
              "error", "decided_by", "decided_at"]
RUN_COLS = ["id", "status", "why", "asked_by", "started_at", "beat_at", "progress", "finished_at", "data_through",
            "data_key", "settings", "result", "error"]


def available():
    return store.get().kind != "files"


def now():
    return dt.datetime.now().isoformat(timespec="seconds")


def version(kind="yarndata"):
    s = store.get()
    return None if s.kind == "files" else s.version(kind)


def _j(text, default):
    try:
        return json.loads(text) if text else default
    except ValueError:
        return default


def _point(r):
    d = dict(zip(POINT_COLS, r))
    d["value"] = float(d["value"])
    d["detail"] = _j(d["detail"], {})
    return d


# ------------------------------------------------------------------ points
def points(series=None, sources=None, include_removed=False):
    """The monthly figures kept (in force unless asked), optionally of some series or sources."""
    where, args = [], []
    if not include_removed:
        where.append("removed_at IS NULL")
    if series is not None:
        series = list(series)
        if not series:
            return []
        where.append("series IN (" + ", ".join(["%s"] * len(series)) + ")")
        args += series
    if sources is not None:
        sources = list(sources)
        if not sources:
            return []
        where.append("source IN (" + ", ".join(["%s"] * len(sources)) + ")")
        args += sources
    sql = f"SELECT {', '.join(POINT_COLS)} FROM yarn_point" + (" WHERE " + " AND ".join(where) if where else "") + " ORDER BY series, month, id"
    with store.get().tx() as c:
        return [_point(r) for r in c.all(sql, tuple(args))]


def series_meta():
    with store.get().tx() as c:
        return {s: dict(_j(m, {}), source=src) for s, src, m in c.all("SELECT series, source, meta FROM yarn_series")}


def keep_points(source, pts, meta, who, fetch_id=None, replace_series=True):
    """Keep a reading's points in one transaction: for each series and month it gives, the figure in force from the same
    source is marked replaced (kept); months it does not give stay as they were. With fetch_id, the reading is marked
    kept in the same transaction, and only if it is still waiting for review (else nothing is written: None). Returns
    (added, replaced, unchanged). The figures go in batches (one statement for many rows)."""
    added = replaced = same = 0
    at = now()
    with store.get().tx(write="yarndata") as c:
        if fetch_id is not None:
            if c.run("UPDATE yarn_fetch SET status = 'kept', decided_by = %s, decided_at = %s WHERE id = %s AND status = 'review'",
                     (who, at, int(fetch_id))).rowcount != 1:
                return None
        known = {r[0] for r in c.all("SELECT series FROM yarn_series")}
        c.many("UPDATE yarn_series SET source = %s, meta = %s WHERE series = %s",
               [(source, json.dumps(m, default=str), s) for s, m in meta.items() if s in known])
        c.many("INSERT INTO yarn_series (series, source, meta) VALUES (%s, %s, %s)",
               [(s, source, json.dumps(m, default=str)) for s, m in meta.items() if s not in known])
        held = {}
        for r in c.all("SELECT id, series, month, value FROM yarn_point WHERE source = %s AND removed_at IS NULL", (source,)):
            held.setdefault((r[1], r[2]), []).append((r[0], float(r[3])))
        gone, rows = [], []
        for p in pts:
            old = held.get((p["series"], p["month"]), [])
            if len(old) == 1 and abs(old[0][1] - float(p["value"])) < 1e-9:
                same += 1
                continue
            gone += [(at, who, oid) for oid, _ in old]
            rows.append((p["series"], p["month"], float(p["value"]), p.get("unit") or meta.get(p["series"], {}).get("unit", ""), source,
                         fetch_id, json.dumps(p.get("detail") or {}, default=str), who, at))
        c.many("UPDATE yarn_point SET removed_at = %s, removed_by = %s, removed_why = 'replaced' WHERE id = %s", gone)
        c.many("INSERT INTO yarn_point (series, month, value, unit, source, fetch_id, detail, entered_by, entered_at) "
               "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)", rows)
        added, replaced = len(rows), len(gone)
    return added, replaced, same


def add_point(p, who):
    """One figure typed (our mills' prices, a price site's): kept beside any other of that series and month."""
    with store.get().tx(write="yarndata") as c:
        if p.get("meta") and not c.one("SELECT series FROM yarn_series WHERE series = %s", (p["series"],)):
            c.run("INSERT INTO yarn_series (series, source, meta) VALUES (%s, %s, %s)", (p["series"], p["source"], json.dumps(p["meta"])))
        c.run("INSERT INTO yarn_point (series, month, value, unit, source, detail, entered_by, entered_at) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
              (p["series"], p["month"], float(p["value"]), p["unit"], p["source"], json.dumps(p.get("detail") or {}, default=str), who, now()))


def remove_point(pid, who, sources):
    """Take one typed figure out (kept, marked removed). Only a figure of the sources given (a person's own)."""
    with store.get().tx(write="yarndata") as c:
        return c.run("UPDATE yarn_point SET removed_at = %s, removed_by = %s, removed_why = 'removed' WHERE id = %s AND removed_at IS NULL "
                     "AND source IN (" + ", ".join(["%s"] * len(sources)) + ")", (now(), who, int(pid), *sources)).rowcount


# ------------------------------------------------------------------ readings of a source
def _fetch(r, full=True):
    d = dict(zip(FETCH_COLS, r))
    d["result"] = _j(d["result"], {}) if full else None
    return d


def new_fetch(source, how, who):
    with store.get().tx(write="yarndata") as c:
        c.run("INSERT INTO yarn_fetch (source, how, status, asked_by, asked_at, beat_at) VALUES (%s, %s, 'reading', %s, %s, %s)",
              (source, how, who, now(), now()))
        return c.one("SELECT MAX(id) FROM yarn_fetch")[0]


def set_fetch(fid, **fields):
    """A reading's progress or its end. Progress takes the data's lock without moving its version."""
    if "result" in fields:
        fields["result"] = json.dumps(fields["result"], default=str)
    keys = list(fields)
    with store.get().tx(write="yarn_progress") as c:
        c.run("UPDATE yarn_fetch SET " + ", ".join(f"{k} = %s" for k in keys) + " WHERE id = %s", (*[fields[k] for k in keys], fid))


def fetch(fid, full=True):
    with store.get().tx() as c:
        r = c.one(f"SELECT {', '.join(FETCH_COLS)} FROM yarn_fetch WHERE id = %s", (int(fid),))
    return _fetch(r, full) if r else None


def fetches(limit=40):
    cols = [c for c in FETCH_COLS if c != "result"]
    with store.get().tx() as c:
        rows = c.all(f"SELECT {', '.join(cols)} FROM yarn_fetch ORDER BY id DESC LIMIT {int(limit)}")
    return [dict(zip(cols, r)) for r in rows]


def decide_fetch(fid, status, who, expect="review"):
    """Mark a reading kept or discarded, once: returns False when it was not waiting for that."""
    with store.get().tx(write="yarndata") as c:
        return c.run("UPDATE yarn_fetch SET status = %s, decided_by = %s, decided_at = %s WHERE id = %s AND status = %s",
                     (status, who, now(), int(fid), expect)).rowcount == 1


# ------------------------------------------------------------------ trainings
def _run(r, full=True):
    d = dict(zip(RUN_COLS, r))
    d["settings"] = _j(d["settings"], {})
    d["result"] = _j(d["result"], {}) if full else None
    return d


def new_run(why, who, data_key, settings):
    with store.get().tx(write="forecast") as c:
        c.run("INSERT INTO yarn_forecast_run (status, why, asked_by, started_at, beat_at, data_key, settings) VALUES ('training', %s, %s, %s, %s, %s, %s)",
              (why, who, now(), now(), data_key, json.dumps(settings, default=str)))
        return c.one("SELECT MAX(id) FROM yarn_forecast_run")[0]


def set_run(rid, done=False, **fields):
    if "result" in fields:
        fields["result"] = json.dumps(fields["result"], default=str)
    keys = list(fields)
    with store.get().tx(write="forecast" if done else "forecast_progress") as c:
        c.run("UPDATE yarn_forecast_run SET " + ", ".join(f"{k} = %s" for k in keys) + " WHERE id = %s", (*[fields[k] for k in keys], rid))


def run(rid=None, full=True):
    """One training (the latest finished one when no id is given)."""
    with store.get().tx() as c:
        if rid is None:
            r = c.one(f"SELECT {', '.join(RUN_COLS)} FROM yarn_forecast_run WHERE status = 'done' ORDER BY id DESC LIMIT 1")
        else:
            r = c.one(f"SELECT {', '.join(RUN_COLS)} FROM yarn_forecast_run WHERE id = %s", (int(rid),))
    return _run(r, full) if r else None


def runs(limit=20):
    cols = [c for c in RUN_COLS if c not in ("result", "settings")]
    with store.get().tx() as c:
        rows = c.all(f"SELECT {', '.join(cols)} FROM yarn_forecast_run ORDER BY id DESC LIMIT {int(limit)}")
    return [dict(zip(cols, r)) for r in rows]


# ------------------------------------------------------------------ settings
def settings():
    with store.get().tx() as c:
        return {n: _j(v, None) for n, v in c.all("SELECT name, value FROM yarn_setting")}


def set_setting(name, value, who):
    text = json.dumps(value, sort_keys=True)
    with store.get().tx(write="yarndata") as c:
        old = c.one("SELECT value FROM yarn_setting WHERE name = %s", (name,))
        if old and old[0] == text:
            return False
        if old:
            c.run("UPDATE yarn_setting SET value = %s, changed_by = %s, changed_at = %s WHERE name = %s", (text, who, now(), name))
        else:
            c.run("INSERT INTO yarn_setting (name, value, changed_by, changed_at) VALUES (%s, %s, %s, %s)", (name, text, who, now()))
        c.run("INSERT INTO yarn_setting_log (name, old_value, new_value, changed_by, changed_at) VALUES (%s, %s, %s, %s, %s)",
              (name, old[0] if old else None, text, who, now()))
    return True


def setting_log(limit=30):
    with store.get().tx() as c:
        rows = c.all(f"SELECT name, old_value, new_value, changed_by, changed_at FROM yarn_setting_log ORDER BY id DESC LIMIT {int(limit)}")
    return [{"name": n, "old": _j(o, None), "new": _j(v, None), "by": b, "at": a} for n, o, v, b, a in rows]
