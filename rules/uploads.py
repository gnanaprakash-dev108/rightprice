"""The Uploads page's log (IA v3 part H, GP 9 Dec 2026; BE-Uploads): every file brought in, from every place that takes one,
on the screens and through the Claude connector, one row (a batch, U-0001 on) each, from this release on.

- Each place that takes a file is marked with `logs(...)` (the rules function both the screen's address and the Claude tool
  call): the row is made when it answers, Completed with its counts (GP's answer 46), or Validation Failed when nothing was
  saved because of the file (answer 45: unreadable, wrong or out-of-date template, every line refused), with the reason. A
  call inside another logged call (the Fabric list's upload keeps through the quotes' accept) makes one row only, the outer's.
- A purchase file and a Fab library list are read by their own jobs: their row names that job's upload, and its status and
  counts are read from there each time the log is read (nothing is written on a read). "Read again" puts the same row back
  to In Progress.
- A quote file from Bulk upload is costed line by line in the background (rules/quote_job.py): Queued, In Progress, Ready to
  import, then Completed at Import (or Expired after 30 days, or Discarded).
- Who sees what (H10): each person their own uploads, an admin everyone's. A change through Claude's sign-in is the
  person's; through RightPrice's fixed key (the "AI assistant") it is nobody's: admins only. With permissions off, everyone
  sees every row (nothing is private then).
- Times are kept in UTC and given back as UTC and as India time, 12-hour (answer 53: "09 Dec 26 10:22 PM").

Nothing here changes a figure, a rate or a costing: the log only says what each upload did."""
import contextvars
import datetime as dt
import functools
import inspect
import re

import data_uploads as du
import store
from foundation import clock
from rules import common

OBJECTS = ["Right cost quotes", "Fabric list", "Cost template", "Purchase file", "Fab library", "Mill cost sheet", "Yarn prices",
           "Blend yarn template", "Freight charges", "Exchange rates"]
QUOTES = "Right cost quotes"
STATUS_WORDS = {"queued": "Queued", "working": "In Progress", "ready": "Ready to import", "completed": "Completed",
                "failed": "Validation Failed", "expired": "Expired", "discarded": "Discarded"}
LINE_WORDS = {"costed": "Costed", "not_costed": "Not costed", "left_out": "Left out", "already": "Already kept: not added twice",
              "waiting": "Waiting"}
# part I (GP, 12 Dec 2026): a quote batch's lines are added when its check ends. The screen's words for a finished batch and its
# lines, worked out from the counts (the stored statuses stay as they are: upload_log's CHECK constraints are not touched)
ADDED, PARTLY, NOT_ADDED = "Added", "Partly added", "Not added"
LINE_ADDED = {"costed": "Added", "already": "Already in your Right cost"}
ADDED_OBJECTS = (QUOTES, "Fabric list")
WORKING_LINE = "Working out…"
_inside = contextvars.ContextVar("rightprice_upload_logged", default=False)


def now():
    """The time now, UTC, as the log keeps it."""
    return clock.now_utc().isoformat(timespec="seconds")


def _instant(text):
    """A time as kept (with its zone, or without one: UTC, as every table keeps it) as an aware datetime, or None."""
    return clock.instant(text)


def utc(text):
    t = _instant(text)
    return t.astimezone(dt.timezone.utc).isoformat(timespec="seconds") if t else None


def india(text):
    """'09 Dec 26 10:22 PM' in India time, as picture 07 writes it (the app's one style, foundation/clock.py)."""
    return clock.when(text) if _instant(text) else ""


def batch_id(i):
    return f"U-{int(i):04d}"


def id_of(text):
    """A batch's number from 'U-0042', 'u42' or 42; refused when it is none."""
    s = str(text or "").strip().upper().removeprefix("U-").removeprefix("U")
    if not s.isdigit():
        raise common.Refused(404, f"No upload {text}: a batch is named U-0001, U-0002 ...")
    return int(s)


# ------------------------------------------------------------------ who
def uploader(who=""):
    """(uploaded_by, owner_email) of an upload made now: through Claude's sign-in the person ("<name> via Claude", their
    e-mail); through the fixed key "AI assistant" and nobody's (admins only); on the screens the signed-in e-mail."""
    from rules import access
    c = access.assistant_caller()
    if c["kind"] == "person":
        return c["name"], str(c.get("email") or "").lower()
    if c["kind"] == "token":
        return c["name"], ""
    who = str(who or "").strip()[:120]
    return who, who.lower() if "@" in who else ""


def viewer(headers=None):
    """(the viewer's e-mail, whether they see every row): whoever sees everyone's Right cost sees every row (do:see_everyone,
    Right cost per person H4, 12 Dec 2026; before, do:manage_users), and with permissions off everyone does; through Claude
    the person who allowed it, through the fixed key everyone's."""
    from rules import access
    c = access.assistant_caller()
    if headers is None:
        if c["kind"] == "person":
            return str(c["email"] or "").lower(), "do:see_everyone" in c["allowed"]
        return "", c["kind"] == "token" or not access.enforced()
    p = access.person(headers)
    if p["on"] and not p["let_in"]:
        return "", False
    return str(p.get("email") or "").lower(), (not p["on"]) or "do:see_everyone" in (p.get("allowed") or [])


def mine(row, me, sees_all):
    return sees_all or (bool(me) and row["owner_email"] == me)


# ------------------------------------------------------------------ the row an upload makes
def _note(e, what):
    try:
        from foundation import errors
        errors.note(e, source="uploads log", message=f"The Uploads page's row for {what} could not be written: {type(e).__name__}: {e}")
    except Exception:
        pass


def add_row(obj, filename, who="", **fields):
    """A batch for an upload made now; its number, or None when the log cannot be written (the upload itself stands)."""
    by, owner = uploader(who)
    lines = fields.pop("lines", None) or []
    try:
        with store.get().tx(write=du.WRITE) as c:
            i = du.add(c, dict({"object": obj, "filename": str(filename or "")[:300], "uploaded_by": by, "owner_email": owner,
                                "uploaded_at": now()}, **fields))
            du.add_lines(c, i, [dict(x, n=k) for k, x in enumerate(lines[:5000], start=1)])
        return i
    except Exception as e:
        _note(e, f"{obj} {filename}")
        return None


def finished(obj, filename, who="", total=None, failed=0, passed=0, saved=True, lines=None, summary=None, reason=""):
    """The row of an upload that has finished: Completed with its counts, or Validation Failed (nothing saved because of
    the file) with why."""
    at = now()
    ok = bool(saved)
    return add_row(obj, filename, who, status="completed" if ok else "failed", started_at=at, completed_at=at,
                   lines_total=total, lines_done=total or 0, failed=failed, passed=passed, summary=summary or {},
                   error=None if ok else (reason or "Nothing was saved: every line was refused (the lines below say why)."), lines=lines)


def refused(obj, filename, who, e):
    return finished(obj, filename, who, total=None, failed=None, passed=None, saved=False, reason=str(getattr(e, "detail", e))[:2000])


def logs(obj, counts=None, name=None, skip=None, linked=None):
    """Mark a rules function that takes a file (its screen address and its Claude tool both call it): its row in the log.
    counts(out, args) -> {total, failed, passed, saved, lines, summary}; name(args) -> the file name (else args['filename']);
    skip(out, args) -> True when the call made nothing to log (a preview; a blend file waiting for "confirm large changes");
    linked(out) -> (ref_kind, ref_id) of a job of its own that reads it (purchase file, Fab library)."""
    def wrap(fn):
        sig = inspect.signature(fn)

        @functools.wraps(fn)
        def run(*a, **k):
            if _inside.get():
                return fn(*a, **k)
            try:
                args = sig.bind_partial(*a, **k).arguments
            except TypeError:
                args = {}
            filename = (name(args) if name else args.get("filename")) or "(no name)"
            who = args.get("who") or ""
            mark = _inside.set(True)
            try:
                out = fn(*a, **k)
            except common.Refused as e:
                if not (skip and skip(None, args)):
                    refused(obj, filename, who, e)
                raise
            finally:
                _inside.reset(mark)
            try:
                if skip and skip(out, args):
                    return out
                if linked is not None:
                    kind, ref = linked(out)
                    add_row(obj, filename, who, status="queued", ref_kind=kind, ref_id=ref)
                else:
                    n = counts(out, args) if counts else {}
                    finished(obj, filename, who, **n)
            except Exception as e:          # the log never stops an upload
                _note(e, f"{obj} {filename}")
            return out
        run.logged_as = obj
        return run
    return wrap


class quiet:
    """Meanwhile, a logged call makes no row of its own (a quote batch's Import: its row is the batch's)."""

    def __enter__(self):
        self.mark = _inside.set(True)
        return self

    def __exit__(self, *exc):
        _inside.reset(self.mark)
        return False


# ------------------------------------------------------------------ each object's counts (GP's answer 46)
def quote_counts(out, args=None):
    """A quote file kept at once (Claude's calculator_upload, the Fabric list's upload; answer 47): lines = rows read,
    failed = not costed + left out (+ not imported: calculator_upload keeps only the rows that pass, 10 Dec 2026), passed =
    costed + already kept; nothing saved (every line refused) = Validation Failed."""
    added, already, nc = int(out.get("added") or 0), int(out.get("already") or 0), int(out.get("not_costed") or 0)
    left, skipped = out.get("left_out") or [], out.get("not_imported") or []
    lines = [{"line": x.get("n"), "fabric": "" if x.get("code") == "(no code)" else x.get("code"), "status": "left_out", "why": x.get("why")}
             for x in left]
    lines += [{"line": x.get("n"), "fabric": "" if x.get("code") == "(no code)" else x.get("code"), "status": "not_costed", "why": x.get("why")}
              for x in skipped]
    return {"total": added + already + len(left) + len(skipped), "failed": nc + len(left) + len(skipped), "passed": added - nc + already,
            # I6 (12 Dec 2026): a file that was read is Completed (Added, Partly added or Not added); only a file that cannot be
            # read is Validation Failed (accept refuses it, and refused() writes that row)
            "saved": added + already + len(left) + len(skipped) > 0, "lines": lines,
            "summary": {"added": added, "already": already, "not_costed": nc, "left_out": len(left), "not_imported": len(skipped),
                        "kind": out.get("kind"), "upload_id": out.get("upload_id")}}


def bulk_counts(out, args=None):
    """Cost template (POST /api/bulk; keeps nothing): rows / error / costed."""
    res = out.get("results") or {}
    cols = res.get("columns") or []
    rows = [dict(zip(cols, r)) for r in res.get("rows") or []]
    bad = [(k, r) for k, r in enumerate(rows, start=2) if str(r.get("Error") or "").strip()]
    lines = [{"line": k, "fabric": str(r.get("Fabric code") or ""), "status": "left_out", "why": str(r.get("Error"))} for k, r in bad]
    total = len(rows)
    return {"total": total, "failed": len(bad), "passed": total - len(bad), "saved": total - len(bad) > 0, "lines": lines,
            "summary": {"keeps_nothing": True}}


def costsheet_counts(out, args=None):
    """Mill cost sheet: rows / could not be read / rest."""
    total, bad = int(out.get("added") or 0), int(out.get("not_read") or 0)
    return {"total": total, "failed": bad, "passed": total - bad, "saved": total > 0, "summary": {"replaced": out.get("replaced")}}


def yarn_counts(out, args):
    """Yarn prices (Bring in prices, Add; answer 44): lines = rows sent, passed = added, failed = left out."""
    sent = len((args.get("payload") or {}).get("rows") or [])
    added = int(out.get("added") or 0)
    return {"total": max(sent, added), "failed": max(sent - added, 0), "passed": added, "saved": added > 0}


def dated_counts(out, args):
    """Yarn prices added as dated rates: lines = rows sent (given a yarn or left out), passed = the rows used, failed = left out."""
    used, left = int(out.get("rows") or 0), out.get("left_out") or []
    lines = [{"line": x.get("row"), "fabric": str(x.get("yarn") or x.get("count") or ""), "status": "left_out", "why": x.get("why") or "no yarn chosen"}
             for x in left if isinstance(x, dict)]
    return {"total": used + len(left), "failed": len(left), "passed": used, "saved": int(out.get("added") or 0) > 0 or used > 0,
            "lines": lines, "summary": {"dated_rates": out.get("added")}}


def yarn_name(args):
    p = args.get("payload") or {}
    src = str(p.get("source") or "").strip()
    if not src:
        srcs = [str((r or {}).get("Source") or "").strip() for r in (p.get("rows") or []) if isinstance(r, dict)]
        srcs = [s for s in srcs if s]
        src = max(set(srcs), key=srcs.count) if srcs else ""
    return src or "Bring in prices"


def blend_counts(out, args=None):
    """Blend yarn template: rows / refused / taken."""
    taken, ref = int(out.get("taken") or 0), out.get("refused") or []
    lines = [{"line": x.get("row"), "status": "left_out", "why": x.get("why")} for x in ref]
    return {"total": taken + len(ref), "failed": len(ref), "passed": taken, "saved": bool(out.get("saved")), "lines": lines}


def blend_waiting(out, args):
    """A blend file waiting for "confirm large changes" makes no row until confirmed (answer 45)."""
    return out is not None and not out.get("saved") and any(x.get("large") for x in out.get("refused") or [])


def freight_counts(out, args=None):
    """Freight charges: rows / rejected / added."""
    added, rej = int(out.get("added") or 0), out.get("rejected") or []
    lines = [{"line": x.get("row"), "status": "left_out", "why": x.get("why")} for x in rej]
    return {"total": added + len(rej), "failed": len(rej), "passed": added, "saved": added > 0 or int(out.get("locations") or 0) > 0,
            "lines": lines, "summary": {"locations": out.get("locations")}}


def fx_counts(out, args=None):
    """Exchange rates: rows / 0 / entered (one bad row refuses the whole file: Validation Failed)."""
    n = int(out.get("entered") or 0)
    return {"total": n, "failed": 0, "passed": n, "saved": n > 0, "summary": {"in_force": out.get("in_force"), "replaced": out.get("replaced")}}


def dated_preview(out, args):
    return bool((args.get("payload") or {}).get("preview"))


# ------------------------------------------------------------------ reading the log
def _linked(c, rows):
    """Each purchase file's and Fab library list's row, with its status and counts as its own job has them now."""
    p = du.purchase_jobs(c, {r["ref_id"] for r in rows if r["ref_kind"] == "purchase" and r["ref_id"]})
    lib = du.library_jobs(c, {r["ref_id"] for r in rows if r["ref_kind"] == "library" and r["ref_id"]})
    for r in rows:
        j = (p if r["ref_kind"] == "purchase" else lib if r["ref_kind"] == "library" else {}).get(r["ref_id"])
        if j is None:
            continue
        total = j.get("rows_total")
        bad = j.get("rows_skipped") if r["ref_kind"] == "purchase" else j.get("rows_no_code")
        done = j["status"] == "done" and (r["ref_kind"] == "purchase" or j.get("finished_at"))
        r["status"] = "completed" if done else "failed" if j["status"] == "failed" else "working" if j["status"] in ("working", "done") else "queued"
        r["step"] = j.get("step") or ""
        r["started_at"] = utc(j.get("started_at"))
        r["completed_at"] = utc(j.get("finished_at")) if r["status"] in ("completed", "failed") else None
        r["lines_total"] = total
        r["lines_done"] = total if done else 0
        r["failed"] = (bad or 0) if done else None
        r["passed"] = (total - (bad or 0)) if done and total is not None else None
        r["error"] = j.get("error") if j["status"] == "failed" else None
    return rows


def shown(r, at=None):
    """One batch as the page shows it."""
    at = at or now()
    status = r["status"]
    if status == "ready" and r.get("held_until") and r["held_until"] < at:
        status = "expired"                      # past its hold: Expired, whether or not the hold's end has been written yet
    failed, passed = r.get("failed"), r.get("passed")
    icon = {"queued": "queued", "working": "working", "ready": "waiting", "expired": "warn", "failed": "warn", "discarded": "none"}.get(status)
    if status == "completed":
        icon = "warn" if (failed or 0) > 0 else "done"
    s = r.get("summary") or {}
    importable = s.get("importable")
    if r["object"] == QUOTES and isinstance(s.get("counts"), dict) and not s.get("added_at_once"):
        importable = int(s["counts"].get("costed") or 0)       # only the costed lines are imported (10 Dec 2026), a batch from before too
    words = STATUS_WORDS[status]
    if status == "completed" and r["object"] in ADDED_OBJECTS and failed is not None:
        words = added_words(failed, passed)
    return {"id": r["id"], "batch": batch_id(r["id"]), "status": status, "status_words": words, "icon": icon,
            "filename": r["filename"], "object": r["object"], "uploaded_by": r["uploaded_by"],
            "imported_on": utc(r["uploaded_at"]), "imported_on_shown": india(r["uploaded_at"]),
            "completed_on": utc(r.get("completed_at")), "completed_on_shown": india(r.get("completed_at")),
            "lines_done": r.get("lines_done") or 0, "lines_total": r.get("lines_total"),
            "records_shown": f"{(r.get('lines_done') or 0):,} | " + (f"{r['lines_total']:,}" if r.get("lines_total") is not None else "—"),
            "failed": failed, "passed": passed,
            "summary_shown": "" if failed is None and passed is None else summary_words(failed, passed),
            "step": r.get("step") or "", "error": r.get("error"),
            "importable": importable, "can_import": status == "ready" and bool(importable) and bool(r.get("has_file")),
            "can_discard": status == "ready",
            "held_until": utc(r.get("held_until")), "held_until_shown": india(r.get("held_until")),
            "imported_at": utc(r.get("imported_at")), "imported_at_shown": india(r.get("imported_at")), "imported_by": r.get("imported_by"),
            "imported_added": s.get("imported_added"),
            "has_failed_rows": bool(r.get("has_failed_file")),
            "failed_rows_url": f"/api/uploads/{batch_id(r['id'])}/failed-rows" if r.get("has_failed_file") else None}


def added_words(failed, passed):
    """A finished quote batch, as the Uploads page reads it (I6): Added (every line added or already in), Partly added (some not
    added), Not added (none added, though the file could be read)."""
    if not (failed or 0):
        return ADDED
    return PARTLY if (passed or 0) > 0 else NOT_ADDED


def summary_words(failed, passed):
    """The Summary as the page, the pop-up and the assistant say it: "1 failed · 3 passed" (the page's Failed and Passed)."""
    return f"{(failed or 0):,} failed · {(passed or 0):,} passed"


def import_words(n):
    return f"Import {n:,} {'row' if n == 1 else 'rows'}"


COLS = None


def _cols():
    global COLS
    if COLS is None:
        from rules import table_tool as tt
        COLS = {"batch": tt.Col("batch", "Batch ID", lambda r: r["id"]),
                "status": tt.Col("status", "Status", lambda r: r["status_words"]),
                "filename": tt.Col("filename", "File Name", lambda r: r["filename"]),
                "object": tt.Col("object", "Object", lambda r: r["object"]),
                "imported_on": tt.Col("imported_on", "Imported On", lambda r: r["imported_on"]),
                "completed_on": tt.Col("completed_on", "Completed On", lambda r: r["completed_on"]),
                "records": tt.Col("records", "Records Processed", lambda r: r["lines_total"]),
                "failed": tt.Col("failed", "Failed", lambda r: r["failed"]),
                "passed": tt.Col("passed", "Passed", lambda r: r["passed"]),
                "uploaded_by": tt.Col("uploaded_by", "Uploaded by", lambda r: r.get("owner_name") or r["uploaded_by"])}
    return COLS


def _visible(headers=None):
    me, all_ = viewer(headers)
    with store.get().tx() as c:
        rows = du.rows(c) if all_ else du.rows(c, me) if me else []
        rows = _linked(c, rows)
    at = now()
    out = []
    names = None
    for r in rows:
        x = shown(r, at)
        if all_:            # the owner, only to whoever sees everyone (H11, GP's answer 9a)
            if names is None:
                from rules import rightcost
                names = rightcost.people_names()
            x["owner_email"] = r["owner_email"] or ""
            x["owner_name"] = (names.get(r["owner_email"]) or r["owner_email"]) if r["owner_email"] else NOBODYS
        out.append(x)
    return out, me, all_


NOBODYS = "Nobody's"
MINE = "Mine"


def owner_filter(rows, wanted, me):
    """The "Uploaded by" filter (H11): rows whose owner is one of these values: "Mine" (the viewer's own), "Nobody's", or an
    e-mail or a name as owner_name gives it."""
    want = {str(w).strip().casefold() for w in wanted if str(w).strip()}
    if not want:
        return rows
    out = []
    for r in rows:
        o = str(r.get("owner_email") or "")
        hit = (MINE.casefold() in want and bool(me) and o == me) or (NOBODYS.casefold() in want and not o) \
            or (o and o.casefold() in want) or (o and str(r.get("owner_name") or "").casefold() in want)
        if hit:
            out.append(r)
    return out


def owner_choices(rows, me):
    """The "Uploaded by" filter's values with their counts (H11): Mine, each other person with rows, Nobody's (the viewer only
    as Mine, never again by e-mail)."""
    counts = {}
    for r in rows:
        o = r.get("owner_email") or ""
        counts.setdefault(o, [r.get("owner_name") or o or NOBODYS, 0])[1] += 1
    out = [{"value": MINE, "label": MINE, "count": counts.get(me, ["", 0])[1] if me else 0}]
    out += [{"value": o, "label": n, "count": k} for o, (n, k) in sorted(counts.items(), key=lambda kv: kv[1][0].casefold()) if o and o != me]
    out.append({"value": NOBODYS, "label": NOBODYS, "count": counts.get("", ["", 0])[1]})
    return out


def page(params=None, headers=None):
    """The Uploads page's list: search by ID or name (like as you type, exact on Enter), filters Object and Status (several
    values each, one per line), sorted (Imported On, newest first, at first), a page of it. {rows, total (matching), all
    (every row this person sees), objects, statuses, sees_all, offset, limit}."""
    from rules import table_tool as tt
    p = dict(params or {})
    cols = _cols()
    q = tt.query(p, cols, sort="imported_on", dir="desc")
    rows, me, all_ = _visible(headers)
    every = len(rows)
    objs, stats = tt.values(p.get("object")), tt.values(p.get("status"))
    if objs:
        rows = [r for r in rows if r["object"] in objs]
    if stats:
        rows = [r for r in rows if r["status_words"] in stats or r["status"] in stats]
    owners_ = owner_choices(rows, me) if all_ else None
    if all_ and tt.values(p.get("uploaded_by")):       # H11: the "Uploaded by" filter, for whoever sees everyone only
        rows = owner_filter(rows, tt.values(p.get("uploaded_by")), me)
    hit = tt.matcher(q, lambda r: f"{r['batch']} {r['filename']}", lambda r: r["batch"])
    if hit is not None:
        if q["match"] == "exact":           # an exact search finds a batch by its ID (U-0042, 42) or a file by its whole name
            want = {x.casefold() for x in tt.terms(q["q"])} | {re.sub(r"\s+", " ", q["q"]).strip().casefold()}
            want |= {batch_id(x.removeprefix("u-").removeprefix("u")).casefold() for x in want
                     if x.removeprefix("u-").removeprefix("u").isdigit()}
            rows = [r for r in rows if r["batch"].casefold() in want or r["filename"].casefold() in want]
        else:
            rows = [r for r in rows if hit(r)]
    win, _, n = tt.window(rows, dict(q, q=""), cols)
    return {"rows": win, "total": n, "all": every, "offset": q["offset"], "limit": q["limit"], "sort": q["sort"], "dir": q["dir"],
            "objects": OBJECTS, "statuses": list(STATUS_WORDS.values()) + [ADDED, PARTLY, NOT_ADDED], "sees_all": all_, "now": now(),
            "uploaded_by": owners_,
            "columns": [{"id": k, "head": v.head} for k, v in cols.items()]}


def _batch_row(log_id, headers=None):
    me, all_ = viewer(headers)
    with store.get().tx() as c:
        r = du.one(c, log_id)
        if r is None or not mine(r, me, all_):
            raise common.Refused(404, f"No upload {batch_id(log_id)} that you may see.")
        _linked(c, [r])
        lines = du.lines(c, log_id)
        skipped = du.skipped_of_purchase(c, r["ref_id"]) if r["ref_kind"] == "purchase" and r["ref_id"] else []
    return r, lines, skipped


def line_words(x, current=False, imported=False, added=False):
    """A line's Status: Costed; Not costed: why; Left out: why; Already kept; once the batch is imported, a line that failed
    is "Not imported: <why>" (never written to the fabric list, 10 Dec 2026). Once its lines were added (part I, 12 Dec 2026:
    a batch the job finished, one imported, or a file kept at once): "Added", "Already in your Right cost" or "Not added:
    <reason>" in plain words (calculator.plain_reason)."""
    st = x["status"]
    if st == "waiting":
        return WORKING_LINE if current else "Waiting"
    if added:
        if st in LINE_ADDED:
            return LINE_ADDED[st]
        from rules import calculator
        why = calculator.plain_reason(x.get("why"))
        return f"{NOT_ADDED}: {why}" if why else NOT_ADDED
    if st in ("not_costed", "left_out"):
        if imported:
            return f"Not imported: {x['why']}" if x.get("why") else f"Not imported: {LINE_WORDS[st].lower()}"
        return f"{LINE_WORDS[st]}: {x['why']}" if x.get("why") else LINE_WORDS[st]
    return LINE_WORDS[st]


FAILED_SHOWN = 10           # the failed lines Bulk upload's pop-up lists; the rest are on the Uploads page


def _plain(why):
    from rules import calculator
    return calculator.plain_reason(why)


def _understood(x):
    """A quote line's "Understood as" in words (GP's answer Q14, 15 Dec 2026; rules/quote_job.understood_words), or None."""
    from rules import quote_job
    return quote_job.understood_words(x.get("understood") or "") or None


def batch(log_id, headers=None, offset=0, limit=500):
    """One batch, line by line (the side panel, picture 07): the file and the object, "86 of 86 lines · 84 costed · 1 not
    costed · 1 left out", each line (Line, Fabric, Should-cost Rs/m, Status), and Import while it is ready."""
    log_id = id_of(log_id)
    r, lines, skipped = _batch_row(log_id, headers)
    s = shown(r)
    if skipped and not lines:            # a purchase file's lines not read, from its own job
        lines = [{"n": k, "line": x.get("row"), "fabric": str(x.get("material") or ""), "should": None, "status": "left_out",
                  "why": "not read: " + str(x.get("why") or "")} for k, x in enumerate(skipped, start=1)]
    by = {}
    for x in lines:
        by[x["status"]] = by.get(x["status"], 0) + 1
    current = next((x["n"] for x in lines if x["status"] == "waiting"), None) if s["status"] == "working" else None
    done = sum(v for k, v in by.items() if k != "waiting")
    total = s["lines_total"]
    words = []
    if r["object"] == QUOTES and lines:
        words = [f"{done:,} of {total:,} lines" if total is not None else f"{done:,} lines",
                 f"{by.get('costed', 0):,} costed", f"{by.get('not_costed', 0):,} not costed", f"{by.get('left_out', 0):,} left out"]
        if by.get("already"):
            words.append(f"{by['already']:,} already kept")
    elif total is not None:
        words = [f"{total:,} lines", f"{(s['passed'] or 0):,} passed", f"{(s['failed'] or 0):,} failed"]
    try:
        offset, limit = max(0, int(offset)), max(1, min(5000, int(limit)))
    except (TypeError, ValueError):
        raise common.Refused(400, "offset and limit are whole numbers.")
    summ = r.get("summary") or {}
    job = r["object"] == QUOTES and isinstance(summ.get("counts"), dict)        # a quote batch Bulk upload's job costed
    kept_at_once = "added" in summ and not job       # a quote file kept at once (calculator_upload, the Fabric list's upload)
    at_once = bool(summ.get("added_at_once"))       # part I (12 Dec 2026): the job added its passed lines when the check ended
    imported = bool(r.get("imported_at")) or kept_at_once
    added = imported or at_once                     # its lines were added: "Added", "Already in your Right cost", "Not added: why"
    out_lines = [{"n": x["n"], "line": x["line"], "fabric": x["fabric"], "should": None if x["should"] is None else round(float(x["should"]), 2),
                  "status": x["status"], "status_words": line_words(x, x["n"] == current, imported, added),
                  "understood": _understood(x)} for x in lines[offset:offset + limit]]
    bad = [x for x in lines if x["status"] in ("not_costed", "left_out")] if r["object"] in ADDED_OBJECTS and s["status"] != "working" else []
    failed_lines = [{"n": x["n"], "line": x["line"], "fabric": x["fabric"], "status": x["status"], "why": x["why"],
                     "reason": _plain(x["why"]) if added else x["why"],
                     "status_words": line_words(x, imported=imported, added=added), "understood": _understood(x)} for x in bad[:FAILED_SHOWN]]
    no_pass = job and s["status"] == "completed" and not imported and not at_once and bool(lines) and not s["importable"]
    n_added = by.get("costed", 0) if added else 0
    n_not = by.get("not_costed", 0) + by.get("left_out", 0)
    if added and r["object"] in ADDED_OBJECTS and s["status"] == "completed":
        # picture 10: "9 lines · 2 not added · 7 added to Right cost"
        words = [f"{len(lines):,} {'line' if len(lines) == 1 else 'lines'}"] + ([f"{n_not:,} not added"] if n_not else []) \
            + ([f"{n_added:,} added to Right cost"] if n_added else [] if by.get("already") else ["Nothing added"]) \
            + ([f"{by['already']:,} already in your Right cost"] if by.get("already") else [])
    result = None
    if added and s["status"] == "completed":
        result = {"lines": len(lines), "added": n_added, "already": by.get("already", 0), "not_added": n_not,
                  "words": " · ".join(words), "right_cost": "#rightcost", "uploads": f"#all-uploads/{s['batch']}"}
    return dict(s, words=" · ".join(words), counts={"done": done, "total": total, **{k: by.get(k, 0) for k in LINE_WORDS}},
                added=n_added if added else None, already=by.get("already", 0) if added else None, not_added=n_not if added else None,
                result=result,
                lines=out_lines, lines_count=len(lines), offset=offset, limit=limit,
                reading=summ.get("reading"), terms_words=summ.get("terms_words"),
                failed_lines=failed_lines, failed_count=len(bad), failed_more=max(0, len(bad) - FAILED_SHOWN),
                no_import_words=(("No row passed the check" if not (s["passed"] or 0) else "Nothing new to import: every row that passed is kept already")
                                 if no_pass else None),
                import_words=(import_words(s["importable"]) if s["can_import"] else None),
                nothing_kept=(("Nothing is kept until you import." if s["status"] == "ready" else
                               "The lines that pass are added to Right cost when the check ends.")
                              if s["status"] in ("queued", "working", "ready") and r["object"] == QUOTES else None),
                imported_words=(f"Imported: {summ.get('imported_added', 0):,} added" if r.get("imported_at") else None))


def working_mine(headers=None):
    """Whether one of this person's uploads is In Progress (the Uploads icon's ring), and how many."""
    me, _ = viewer(headers)
    if not me:
        return {"working": False, "count": 0}
    rows, _, _ = _visible_mine(me)
    n = sum(1 for r in rows if r["status"] in ("queued", "working"))
    return {"working": n > 0, "count": n}


def _visible_mine(me):
    with store.get().tx() as c:
        rows = _linked(c, du.rows(c, me))
    return [shown(r) for r in rows], me, False


