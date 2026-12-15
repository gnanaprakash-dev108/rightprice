"""Bulk upload's quote file, costed line by line in the background (IA v3 part H3, H7-H9, H12; GP's answers 42, 43, 45, 49;
BE-Uploads). Check the file starts a job: the file is held on the server (upload_log.file) and nothing of it is kept anywhere
else until Import.

The job reads the file as today's check does (rules/calculator.py read_book, the mill's rate card on a mill sheet), then goes
through it one line at a time with today's check (calculator._check_rows on that line, the repeats of the sheet told by the
same key) and today's costing (rules/brain.py quote_costings, as the check's preview: no second costing path), writing each
line's result as it goes: Costed, Not costed: why, Left out: why, Already kept. It runs like the purchase-file and Fab
library jobs (queued, working, a sign of life every BEAT seconds), and after a restart it goes on from the first line not
done. When every line is done, the lines that passed are added to the uploader's Right cost at once (part I1, GP 12 Dec
2026: no Import click, no "Ready to import" for a new batch), as the batch's owner (upload_log.owner_email, passed in: the
job runs with no one signed in); the batch is Completed, and the Uploads page reads it Added, Partly added or Not added.
A line passes when it has every input and is costed (I2); a line already in the owner's own Right cost is "Already in your
Right cost" and is not added twice (I4); a failed line is never added, with its reason in plain words (calculator.plain_reason).

A batch still Ready to import from before (I8) keeps Import and Discard until imported, discarded or expired: Import adds
its passed lines as the batch owner's (GP's answer 6a). Import and Discard: the uploader or whoever sees everyone.

A file in a layout RightPrice does not know is read when it is dropped (read_on_drop): the column form is answered then, and
the job starts once the columns are chosen (answer 42)."""
import datetime as dt
import hashlib
import json
import os
import socket
import threading
import time

import data_uploads as du
import store
from rules import common, uploads

LIMIT = 10 * 1024 * 1024            # a quote sheet is a small file (as Right cost's upload today)
HOLD_DAYS = 30                      # answer 43: a batch waiting for Import is held this long, then Expired
BEAT, STALE = 15, 90                # seconds between a job's signs of life; without one this long, a restart stopped it
IMPORT_STALE = 300                  # seconds: an Import a restart stopped ('Importing' this old) is free to run again
TEND_EVERY = 30                     # seconds between the checks for stopped jobs, stale Imports and expired holds
OPEN_CAP = 20                       # batches one person may have waiting for Import at once
TOO_MANY = (f"You have {OPEN_CAP} batches waiting for Import or Discard on the Uploads page: import or discard some of them "
            "first. Nothing was kept.")
GIVE_WAY = 0.01                     # seconds the job leaves the store free after each line
RUNNER = f"{socket.gethostname()}:{os.getpid()}"
FORM = ("freight_included", "gst_included", "gst_pct", "per_kg", "mill", "plant", "mapping", "remap", "template")
TOO_BIG = "A quote sheet is a small file: this one is over 10 MB. Nothing was kept."
_jobs = {"thread": None}
_jobs_lock = threading.Lock()
_running = set()


def form_payload(form):
    """The pop-up's ticks, mill, plant and columns as the job keeps them. Freight included and GST included start unticked
    on Bulk upload (H1, H2): a form without them reads as unticked (TERMS_DEFAULT, for every other way in, is unchanged)."""
    p = {k: form.get(k) for k in FORM if form.get(k) not in (None, "")}
    p.setdefault("freight_included", "0")
    p.setdefault("gst_included", "0")
    return {k: (v if isinstance(v, (str, int, float, bool, dict)) else str(v)) for k, v in p.items()}


# ------------------------------------------------------------------ when the file is dropped (H1, answer 42)
def read_on_drop(filename, data, form=None, who=""):
    """The file read when it is dropped, before anything is costed or kept: its layout and lines, whether its rows name a
    mill (Mill and Plant show only when they do not, or when Freight included is ticked), and, for a layout RightPrice does
    not know, today's column form (headings, fields, the guess, the template remembered)."""
    from rules import calculator
    if len(data) > LIMIT:
        raise common.Refused(413, TOO_BIG)
    payload = form_payload(form or {})
    calculator.terms_of(payload)
    m = common.get_masters()
    calculator._used_template.v = None          # the thread is a pooled one: never another sheet's template
    try:
        kind, rows, sheet, mapping = calculator.read_book(filename, data, m, payload, who)
    except calculator.NeedsMapping as e:
        return dict(e.answer(filename, payload), needs_columns=True, names_mill=None, show_mill=True)
    if not rows:
        raise common.Refused(400, "The sheet has the right headings but no fabric rows")
    named = [r for r in rows if not calculator._blank(r["sel"].get("Supplier"))]
    mills_named = sorted({str(r["sel"]["Supplier"]).strip() for r in named})
    return {"needs_columns": False, "filename": filename, "kind": kind, "sheet": sheet, "lines": len(rows),
            "names_mill": bool(named), "rows_naming_a_mill": len(named), "rows_without_mill": len(rows) - len(named),
            "mills": mills_named[:20], "show_mill": not named, "mapping": mapping, "sha256": hashlib.sha256(data).hexdigest(),
            "template_used": calculator._used_template.v}


# ------------------------------------------------------------------ Check the file: the batch, queued (H3)
def start(filename, data, form=None, who=""):
    """Check the file: a batch held on the server and costed in the background. Answers at once with the batch."""
    from rules import calculator
    payload = form_payload(form or {})
    filename = calculator.clean_name(filename) or "quotes.xlsx"
    if len(data) > LIMIT:
        uploads.refused(uploads.QUOTES, filename, who, common.Refused(413, TOO_BIG))
        raise common.Refused(413, TOO_BIG)
    if not data:
        uploads.refused(uploads.QUOTES, filename, who, common.Refused(400, "The file is empty."))
        raise common.Refused(400, "The file is empty. Nothing was kept.")
    calculator.terms_of(payload)                # a GST rate that is not one is refused before anything is held
    by, owner = uploads.uploader(who)
    payload["_who"] = owner or by               # whose column template read_book may use (the uploader's own)
    expire()
    with store.get().tx(write=du.WRITE) as c:
        if (owner or by) and du.open_count(c, owner, by) >= OPEN_CAP:     # with no one signed in (permissions off) no cap: it would be everyone's
            raise common.Refused(409, TOO_MANY)
        i = du.add(c, {"object": uploads.QUOTES, "filename": filename[:300], "status": "queued", "uploaded_by": by, "owner_email": owner,
                       "uploaded_at": uploads.now(), "file": data, "sha256": hashlib.sha256(data).hexdigest(), "payload": payload,
                       "step": "Waiting to be costed"})
    _kick()
    return dict(_shown(i), message="Each line is costed in the background: see Uploads.")


def _shown(i):
    with store.get().tx() as c:
        r = du.one(c, i)
    return uploads.shown(r)


# ------------------------------------------------------------------ the job
def _kick():
    with _jobs_lock:
        t = _jobs["thread"]
        if t is None or not t.is_alive():
            t = threading.Thread(target=store.in_own("quote-job", _worker), daemon=True, name="rightprice-quote-job")
            _jobs["thread"] = t
            t.start()


def _queued():
    """The batches queued; None while the database is away."""
    try:
        with store.get().tx() as c:
            return [i for i, status, _, _ in du.waiting(c) if status == "queued"]
    except store.StoreUnavailable:
        return None


AWAY_WAIT = 5


def _worker():
    while True:
        waiting = _queued()
        if waiting is None:                     # the database away (a deploy, a restart of it): wait and try again
            time.sleep(AWAY_WAIT)
            continue
        if not waiting:
            with _jobs_lock:
                if _queued() == []:
                    _jobs["thread"] = None
                    return
            continue
        run(waiting[0])


class _Lost(Exception):
    """This runner no longer has the batch (another took it up, or it was discarded): it stops writing to it."""


def _mine_now(c, i, **fields):
    """The batch's fields changed only while this runner is costing it; _Lost when it is not."""
    if du.set(c, i, when={"status": "working", "runner": RUNNER}, **fields) != 1:
        raise _Lost(i)


def _set(i, write=du.WRITE, **fields):
    with store.get().tx(write=write) as c:
        du.set(c, i, **fields)


class _Beat(threading.Thread):
    """A running job's sign of life every BEAT seconds, on a connection of its own, with no lock (as the Fab library's)."""

    def __init__(self, i):
        super().__init__(daemon=True, name=f"rightprice-quote-job-{i}-alive")
        self.i, self.stop = i, threading.Event()

    def run(self):
        with store.own_connection("uploads-alive"):
            while not self.stop.wait(BEAT):
                try:
                    _set(self.i, write=du.ALIVE, alive_at=uploads.now())
                except Exception:
                    pass


BUSY_TRIES = 3
_busy_tries = {}


def run(i):
    """Cost one queued batch (claimed first, so two processes never cost the same one)."""
    st = store.get()
    _running.add(i)
    try:
        with st.tx(write=du.WRITE) as c:
            claimed = du.claim(c, i, uploads.now(), RUNNER)
    except store.StoreUnavailable:
        _running.discard(i)                     # the database away: the worker waits and tries again
        return
    except Exception:
        _running.discard(i)
        raise
    if claimed != 1:
        _running.discard(i)
        return
    beat = _Beat(i)
    beat.start()
    try:
        import masters
        with masters.costing_run():         # the file checked: its lines costed, a yarn no name finds added at Rs 1 (R4)
            _cost(i)
        _busy_tries.pop(i, None)
    except store.Busy as e:
        tries = _busy_tries[i] = _busy_tries.get(i, 0) + 1
        try:
            if tries > BUSY_TRIES:
                _busy_tries.pop(i, None)
                _fail(i, f"The database stayed busy with other work; check the file again. ({e})")
            else:
                time.sleep(2)
                with st.tx(write=du.WRITE) as c:
                    du.requeue(c, i, "The database was busy with other work: it goes on from the next line")
        except store.StoreUnavailable:
            pass
    except (store.StoreUnavailable, _Lost):
        pass                                    # the database away: the batch stays working, and resume() takes it up again;
        #                                         or another runner has it now (this one was thought stopped): leave it to that one
    except Exception as e:
        text = e.detail if isinstance(e, common.Refused) else f"The file could not be costed ({type(e).__name__}: {e})"
        if not isinstance(e, common.Refused):
            uploads._note(e, uploads.batch_id(i))
        try:
            _fail(i, st.scrub(text) if hasattr(st, "scrub") else text)
        except store.StoreUnavailable:
            pass
    finally:
        beat.stop.set()
        _running.discard(i)
        from rules import yarn_prices        # R4: the yarns this batch's lines named that were not on the list, in one rate version
        yarn_prices.flush_quietly()
        yarn_prices.costing_by.set("")


def _fail(i, why):
    """Validation Failed: the file itself could not be taken (answer 45); nothing was kept, the file let go."""
    at = uploads.now()
    with store.get().tx(write=du.WRITE) as c:
        du.set(c, i, when={"status": "working", "runner": RUNNER}, status="failed", error=str(why)[:2000], step="", completed_at=at,
               alive_at=at, file=None)


def _key(text):
    return hashlib.sha256(str(text).encode("utf8")).hexdigest()


def _code_of(r):
    return str(r["sel"].get("Fabric code") or (r.get("mill") or {}).get("Fab Code") or "").strip()


def _read(r, data, m):
    """The held file read as today's check reads it: (kind, rows, sheet, mapping, terms), with answer 49's mill rule and a
    mill sheet's rate card check on its rows. A file it cannot read: Refused (Validation Failed)."""
    from rules import calculator
    p = dict(r["payload"] or {})
    t = calculator.terms_of(p)
    try:
        kind, rows, sheet, mapping = calculator.read_book(r["filename"], data, m, p, p.get("_who") or "")
    except calculator.NeedsMapping as e:
        raise common.Refused(400, "This sheet is not in the RightPrice template or a mill price sheet's layout, and its columns were not "
                                  "chosen. Drop it on Bulk upload again and say which column is which. Its headings: " + ", ".join(e.headings[:40]))
    if not rows:
        raise common.Refused(400, "The sheet has the right headings but no fabric rows")
    t = calculator.basis_of_kind(t, kind, mapping)
    mill = str(p.get("mill") or "").strip()
    calculator.mill_rule(rows, mill)
    card = calculator.rate_card_check(rows, m, mill) if kind == "mill sheet" else None
    return kind, rows, sheet, mapping, t, card


def _line_result(r, m):
    """One line's status, why and should-cost: today's check on that line, then today's costing (the check's preview).
    The rule of what passes (I2, 12 Dec 2026): a line with every input (calculator.REQUIRED) that is costed, or one already
    in the owner's own Right cost; every other line fails and is never added, its reason in plain words
    (calculator.line_reason, plain_reason)."""
    from rules import brain, calculator
    st = r["status"]
    first = calculator.line_reason(r)
    if first or st == "left out":
        return "left_out", first or calculator.plain_reason("; ".join(r["messages"]), r.get("sel")), None
    if st == "already":
        return "already", "", None
    if r["problems"]:
        return "not_costed", calculator.plain_reason("; ".join(r["problems"]), r.get("sel")), None
    try:
        got = brain.quote_costings({r["n"]: (r["code"], r["sel"])}, m).get(r["n"]) or {}
    except Exception as e:
        return "not_costed", f"could not be costed ({type(e).__name__})", None
    st_, why, should = _verdict(got)
    return st_, calculator.plain_reason(why, r.get("sel")) if why else why, should


# ------------------------------------------------------------------ "Understood as" (GP's answer Q14 of 15 Dec 2026, I3)
def understood_as(r):
    """What a checked line (calculator._check_rows' row) was understood as: each side's yarns (the count reader's lines,
    counts.py; or the yarn the template names), the width in inches, the route, weave, finish and pattern as mapped, and
    what was assumed (the reader's remarks and the sheet's notes)."""
    import counts
    sel = r.get("sel") or {}
    lines = {"warp": sel.get("Warp yarn lines") or [], "weft": sel.get("Weft yarn lines") or []}
    sides = counts.words(lines)
    for side in ("warp", "weft"):
        if not sides[side] and sel.get(f"{side.capitalize()} yarn"):
            sides[side] = str(sel[f"{side.capitalize()} yarn"])
    width = sel.get("Finished width (in)")
    try:
        width = None if width in (None, "") else round(float(width), 1)
    except (TypeError, ValueError):
        width = str(width)
    assumed = list(dict.fromkeys([str(x) for x in (sel.get("Count remarks") or [])] + [str(x) for x in (r.get("notes") or [])]))
    return {"warp": sides["warp"], "weft": sides["weft"], "width_in": width,
            **{k.lower(): (None if sel.get(k) in (None, "") else str(sel.get(k))) for k in ("Route", "Weave", "Finish", "Pattern")},
            "assumed": assumed}


UNDERSTOOD_MAX = 4000          # the line's "understood" column holds valid JSON up to this many characters


def understood_json(u, limit=UNDERSTOOD_MAX):
    """understood_as's answer as JSON of at most `limit` characters, never cut mid-string: the assumed list is shortened
    first (its last item cut short with '…' when long, else dropped, until it fits), then a long side's words."""
    u = dict(u, assumed=list(u.get("assumed") or []))
    dump = lambda: json.dumps(u, default=str)          # noqa: E731
    while len(dump()) > limit and u["assumed"]:
        over = len(dump()) - limit
        last = str(u["assumed"][-1])
        if len(last) > over + 40:       # '…' is 6 characters in the JSON (\u2026)
            u["assumed"][-1] = last[:len(last) - over - 6] + "…"
        else:
            u["assumed"].pop()
    for k in ("warp", "weft", "route", "weave", "finish", "pattern"):
        over = len(dump()) - limit
        if over > 0 and isinstance(u.get(k), str):
            u[k] = u[k][:max(0, len(u[k]) - over - 6)] + "…"
    return dump()


def understood_words(u):
    """'Warp 40s (65%) + 2/80s (35%) · Weft 40s · 58 in · Yarn Dyed · Plain · Normal · Solid · Assumed: …' ('' for none)."""
    if isinstance(u, str):
        try:
            u = json.loads(u) if u.strip() else None
        except ValueError:
            return ""
    if not u:
        return ""
    parts = [f"Warp {u['warp']}" if u.get("warp") else None, f"Weft {u['weft']}" if u.get("weft") else None,
             f"{u['width_in']:g} in" if isinstance(u.get("width_in"), (int, float)) else None,
             u.get("route"), u.get("weave"), u.get("finish"), u.get("pattern")]
    out = " · ".join(x for x in parts if x)
    if u.get("assumed"):
        out += (" · " if out else "") + "Assumed: " + "; ".join(u["assumed"])
    return out


def _verdict(got):
    """A line's (status, why, should-cost) from its costing (brain.quote_costings' answer for it)."""
    sh = got.get("shown") or {}
    if got.get("error") or got.get("shown") is None:
        return "not_costed", str(got.get("error") or "not costed"), None
    if got.get("route_note"):
        from rules import calculator
        return "not_costed", f"{calculator.NOT_RELIABLE.lower()}: {got['route_note']}", None
    if sh.get("should") is None:
        return "not_costed", "no should-cost", None
    return "costed", "", round(float(sh["should"]), 2)


def _cost(i):
    from rules import calculator
    st = store.get()
    with st.tx() as c:
        r = du.one(c, i)
        data = du.file(c, i)
        have = du.lines(c, i)
    if r is None or data is None:
        raise common.Refused(400, "The file is no longer held: check it again.")
    from rules import yarn_prices        # R4 (14 Dec 2026): a yarn this batch names that is not on the list, added in its uploader's name
    yarn_prices.costing_by.set(str(r.get("uploaded_by") or r.get("owner_email") or ""))
    m = common.get_masters()
    kind, rows, sheet, mapping, t, card = _read(r, data, m)
    p = dict(r["payload"] or {})
    mill = str(p.get("mill") or "").strip()
    if not have:                                # the first time: every line, waiting, and what the file holds
        p["mapping"] = mapping if mapping is None else json.dumps(mapping)      # Import reads it the same way
        reading = f"{kind}: {len(rows):,} fabric {'row' if len(rows) == 1 else 'rows'} read from the sheet {sheet}"
        summ = {"reading": reading, "kind": kind, "sheet": sheet, "terms_words": calculator.terms_words(t),
                "rate_card": (card or {}).get("words") or None}
        with st.tx(write=du.WRITE) as c:
            _mine_now(c, i, lines_total=len(rows), lines_done=0, summary=summ, payload=p, alive_at=uploads.now())
            du.add_lines(c, i, [{"n": k, "line": x["n"], "fabric": _code_of(x), "status": "waiting"} for k, x in enumerate(rows, start=1)])
        with st.tx() as c:
            have = du.lines(c, i)
    if len(have) != len(rows):
        raise common.Refused(400, f"The file read differently this time ({len(rows):,} lines, {len(have):,} before): check it again.")
    known = calculator._known(r["owner_email"] or "")     # I4: "already" against the batch owner's own lines only
    seen = {x["seen_key"]: x["line"] for x in have if x["seen_key"]}
    done = sum(1 for x in have if x["status"] != "waiting")
    for k, (row, held) in enumerate(zip(rows, have), start=1):
        if held["status"] != "waiting":
            continue
        calculator._check_rows([row], m, known, mill)          # today's check, on this one line
        key = _key(row["_key"])
        if row["status"] != "left out" and key in seen:          # a repeat of an earlier line of this sheet (as the check says)
            row["status"], row["messages"] = "left out", [f"the same as row {seen[key]} of this sheet"]
        seen.setdefault(key, row["n"])
        row["code"] = row.get("code") or _code_of(row)
        status, why, should = _line_result(row, m)
        done += 1
        with st.tx(write=du.WRITE) as c:
            _mine_now(c, i, lines_done=done, step=f"Costing line {k:,} of {len(rows):,}")
            du.set_line(c, i, k, status=status, why=why[:2000], should=should, seen_key=key, fabric=row["code"],
                        understood=understood_json(understood_as(row)))
        time.sleep(GIVE_WAY)
    _finish(i, data, sheet, kind)


def _book_of(i, data, sheet, kind, failed):
    """The failed rows' Excel (failed_book), or None: the download is a help, a file it cannot be made from never stops it."""
    if not failed:
        return None
    try:
        return failed_book(data, sheet, kind, failed)
    except Exception as e:
        uploads._note(e, uploads.batch_id(i))
        return None


def _batch_time(r):
    """The batch's upload time (UTC, naive), the label of the upload its lines are added under (the same on every try)."""
    import datetime as _dt
    try:
        return _dt.datetime.fromisoformat(str(r.get("uploaded_at"))).replace(tzinfo=None)
    except (TypeError, ValueError):
        return None


def _add_passed(r, data, held, who, template_by):
    """The batch's lines that passed (costed), added to the batch owner's Right cost at once (calculator.accept, its SHA-256
    checked, answer 49's mill rule), quietly (the batch is the one row on Uploads). Returns (accept's answer, {line: (status,
    why)} for a line costed at the check that was not added: in the owner's Right cost meanwhile, or no longer costed)."""
    from rules import calculator
    passed = {x["line"] for x in held if x["status"] == "costed" and x["line"] is not None}
    p = {k: v for k, v in (r["payload"] or {}).items() if k != "_who"}
    p.update(sha256=r["sha256"], bulk=True)
    with uploads.quiet():
        out = calculator.accept(r["filename"], data, p, who, template_by=template_by, only=passed, owner=r["owner_email"] or "",
                                label_at=_batch_time(r), label_tag=uploads.batch_id(r["id"]))
    again = {n for n in out.get("again_rows") or [] if n in passed}     # added by this batch before a restart: Added
    out["added"] = out.get("added", 0) + len(again)
    moved = {n: ("already", "") for n in out.get("already_rows") or [] if n in passed and n not in again}
    moved.update({x["n"]: ("not_costed", calculator.plain_reason(x.get("why") or "")) for x in out.get("not_imported") or [] if x["n"] in passed})
    moved.update({x["n"]: ("left_out", calculator.plain_reason(x.get("why") or "")) for x in out.get("left_out") or [] if x["n"] in passed})
    return out, moved


def _finish(i, data=None, sheet=None, kind=None):
    """Every line done (I1): the lines that passed are added to the batch owner's Right cost at once, as the owner (never as
    whoever's request is running); the batch is Completed (the page reads it Added, Partly added or Not added from its counts;
    the stored status stays 'completed'). The lines that failed are kept as an Excel of their own to download. Only the runner
    costing the batch finishes it (_Lost for a late one, before anything is added)."""
    with store.get().tx() as c:
        n = du.line_counts(c, i)
        r = du.one(c, i)
        held = du.lines(c, i)
        if r is None or r.get("status") != "working" or r.get("runner") != RUNNER:
            raise _Lost(i)
        if data is None:
            data = du.file(c, i)
    summ0 = (r.get("summary") or {}) if r else {}
    sheet, kind = sheet if sheet is not None else summ0.get("sheet"), kind if kind is not None else summ0.get("kind")
    out, moved = ({}, {})
    if n.get("costed", 0):
        out, moved = _add_passed(r, data, held, r["uploaded_by"] or "", (r["payload"] or {}).get("_who") or "")
    at = uploads.now()
    with store.get().tx(write=du.WRITE) as c:
        for x in held:
            if x["line"] in moved:
                du.set_line(c, i, x["n"], status=moved[x["line"]][0], why=str(moved[x["line"]][1])[:2000], should=None)
        n = du.line_counts(c, i)
        failed = du.failed_lines(c, i)
    book = _book_of(i, data, sheet, kind, failed)
    with store.get().tx(write=du.WRITE) as c:
        summ = dict(r["summary"] or {}, importable=0, counts=n, added_at_once=True, added=out.get("added", 0), upload_id=out.get("upload_id"))
        fields = dict(failed=n.get("not_costed", 0) + n.get("left_out", 0), passed=n.get("costed", 0) + n.get("already", 0),
                      lines_done=sum(n.values()), completed_at=at, alive_at=at, step="", summary=summ)
        if book is not None:
            fields["failed_file"] = book
        _mine_now(c, i, status="completed", file=None, **fields)


# ------------------------------------------------------------------ the failed rows, to fix and upload again (10 Dec 2026)
def failed_book(data, sheet, kind, failed):
    """The lines that failed, as an Excel in the file's own layout (the sheet read, its headings, only the failed rows, in
    the file's order) with a Reason column at the end ("Not costed: why", "Left out: why"): the buyer fixes them and drops
    the file on Bulk upload again (the Reason column is set aside when it is read back: calculator.REASON_COLUMN)."""
    from rules import calculator
    book = calculator.open_book(data)
    df = book.get(sheet)
    if df is None:
        raise common.Refused(409, "The sheet read is no longer in the file.")
    df = calculator._headed(df) if kind == "mapped sheet" else df.rename(columns=lambda c: str(c).strip())
    why = {int(x["line"]) - 2: calculator.plain_reason(x.get("why")) or uploads.line_words(x) for x in failed if x.get("line") is not None}
    pick = [k for k in df.index if k in why]
    out = df.loc[pick].copy()
    out = out[[c for c in out.columns if not str(c).startswith("Unnamed") and not str(c).startswith("Column ")]]
    said = {int(x["line"]) - 2: understood_words(x.get("understood")) for x in failed if x.get("line") is not None}
    out[calculator.UNDERSTOOD_COLUMN] = [said.get(k, "") for k in pick]
    out[calculator.REASON_COLUMN] = [why[k] for k in pick]
    return calculator.excel_bytes({str(sheet)[:31] or "Quotes": out})


def failed_download(batch, headers=None):
    """Download the failed rows: the batch's Excel of them (kept when its lines were all done)."""
    i = uploads.id_of(batch)
    _mine(i, headers)                           # the uploader's or an admin's only, as the batch itself
    with store.get().tx() as c:
        data = du.failed_file(c, i)
    if data is None:
        raise common.Refused(404, f"{uploads.batch_id(i)} has no failed rows to download.")
    return common.Download(data, f"{uploads.batch_id(i)} failed rows.xlsx")


@common.one_at_a_time          # the same lock as accept (re-entrant): the rows checked are the rows kept
def keep_passed(filename, data, payload=None, who="", owner=None):
    """Every way a file's lines are added at once (I9): the assistant's calculator_upload and upload_to_fabric_list, and the
    addresses POST /api/list/upload and POST /api/calculator/upload. The quote file kept as Bulk upload's job keeps one: only
    the lines that pass (each checked and costed as the job does: _line_result), as the caller's own (owner; None: the
    caller's, rightcost.owner_of); "already" against their own lines only. The lines that fail are not added, and are said with
    why in "not_imported" (and "left_out"), as "Not added: <reason>" in plain words."""
    from rules import calculator, rightcost
    try:
        if owner is None:
            owner = rightcost.owner_of(who)
        import masters
        with masters.costing_run():         # the lines costed and added: a yarn no name finds added at Rs 1 (R4)
            return _keep_passed(filename, data, payload, who, str(owner or "").lower())
    finally:
        calculator.forget_book()


def _keep_passed(filename, data, payload=None, who="", owner=""):
    from rules import calculator
    m = common.get_masters()
    p = dict(payload or {})
    calculator._used_template.v = None
    try:
        calculator.terms_of(p)
        kind, rows, _, _ = calculator.read_book(filename, data, m, p, who)
    except (calculator.NeedsMapping, common.Refused):
        rows = None
    if not rows:            # a file it cannot read: accept refuses it in its own words (and the Uploads page has its row)
        return calculator.accept(filename, data, p, who, only=set(), owner=owner)
    mill = str(p.get("mill") or "").strip()
    calculator.mill_rule(rows, mill)                # answer 49: the Mill box fills a file that names no mill (I2)
    if kind == "mill sheet":
        calculator.rate_card_check(rows, m, mill)
    calculator._check_rows(rows, m, calculator._known(owner), mill)
    verdict = {r["n"]: _line_result(r, m) for r in rows}
    passed = {n for n, v in verdict.items() if v[0] == "costed"}
    out = calculator.accept(filename, data, p, who, only=passed, reasons={n: v[1] for n, v in verdict.items() if v[0] != "costed"},
                            owner=owner)
    # a line left out for a missing input (I2) that accept would have kept: said as not added, with its reason
    left = {x["n"] for x in out.get("left_out") or []}
    held = {x["n"] for x in out.get("not_imported") or []}
    for n, v in verdict.items():
        if v[0] == "left_out" and n not in left and n not in held and n not in set(out.get("already_rows") or []):
            code = next((r["code"] for r in rows if r["n"] == n), "") or "(no code)"
            out.setdefault("left_out", []).append({"n": n, "code": code, "why": v[1]})
    for x in out.get("not_imported") or []:
        x["why"] = uploads.line_words({"status": "not_costed", "why": verdict.get(x["n"], (None, x.get("why")))[1] or x.get("why")}, added=True)
    for x in out.get("left_out") or []:
        x["why"] = uploads.line_words({"status": "left_out", "why": verdict.get(x["n"], (None, x.get("why")))[1] or x.get("why")}, added=True)
    return out


# ------------------------------------------------------------------ Import, Discard, Expired (answer 43)
def _mine(i, headers):
    me, all_ = uploads.viewer(headers)
    with store.get().tx() as c:
        r = du.one(c, i)
    if r is None or not uploads.mine(r, me, all_):
        raise common.Refused(404, f"No upload {uploads.batch_id(i)} that you may see.")
    return r


def import_batch(batch, headers=None, who=""):
    """Import: today's upload of the same held file (calculator.accept, its SHA-256 checked); the batch is then Completed and
    says "Imported: N added". By the uploader or an admin, while it is ready (not expired)."""
    from rules import calculator
    i = uploads.id_of(batch)
    expire()
    r = _mine(i, headers)
    if r["status"] != "ready":
        raise common.Refused(409, f"{uploads.batch_id(i)} is {uploads.STATUS_WORDS[r['status']]}: only a batch ready to import can be imported.")
    with store.get().tx() as c:
        held = du.lines(c, i)
    passed = {x["line"] for x in held if x["status"] == "costed" and x["line"] is not None}      # the lines that passed, costed
    if not passed:
        raise common.Refused(409, f"{uploads.batch_id(i)} has nothing to import: no row passed the check.")
    # GP's answer 6a (12 Dec 2026): a batch still Ready to import from before: its lines are the batch owner's when imported
    at = uploads.now()
    with store.get().tx(write=du.WRITE) as c:
        took = c.run("UPDATE upload_log SET step = 'Importing', alive_at = %s WHERE id = %s AND status = 'ready' "
                     "AND (step <> 'Importing' OR alive_at IS NULL OR alive_at < %s)", (at, i, _ago(IMPORT_STALE))).rowcount
        data = du.file(c, i)
    if took != 1:
        raise common.Refused(409, f"{uploads.batch_id(i)} is being imported already.")
    beat = _Beat(i)                             # Import's sign of life while it runs: never taken as one a restart stopped
    beat.start()
    try:
        if data is None:
            raise common.Refused(409, f"{uploads.batch_id(i)}'s file is no longer held: drop it on Bulk upload again.")
        p = {k: v for k, v in (r["payload"] or {}).items() if k != "_who"}
        p.update(sha256=r["sha256"], bulk=True)
        by, _ = uploads.uploader(who)
        with uploads.quiet():           # kept as the one who imports it; read with, and its columns kept under, the uploader's template
            out = calculator.accept(r["filename"], data, p, by or who, template_by=(r["payload"] or {}).get("_who") or "", only=passed,
                                    owner=r["owner_email"] or "")
    except BaseException:
        beat.stop.set()
        with store.get().tx(write=du.WRITE) as c:
            du.set(c, i, when={"status": "ready", "step": "Importing"}, step="")
        raise
    beat.stop.set()
    # a line costed at the check that Import did not keep (kept already meanwhile, or no longer costed): never "Costed"
    moved = {n: ("already", "") for n in out.get("already_rows") or [] if n in passed}
    moved.update({x["n"]: ("not_costed", x.get("why") or "") for x in out.get("not_imported") or [] if x["n"] in passed})
    moved.update({x["n"]: ("left_out", x.get("why") or "") for x in out.get("left_out") or [] if x["n"] in passed})
    book = None
    if any(st != "already" for st, _ in moved.values()):
        try:
            book = failed_book(data, (r["summary"] or {}).get("sheet"), (r["summary"] or {}).get("kind"),
                               [dict(x, status=moved[x["line"]][0], why=moved[x["line"]][1]) if x["line"] in moved else x
                                for x in held if x["status"] in ("not_costed", "left_out") or x["line"] in moved and moved[x["line"]][0] != "already"])
        except Exception as e:
            uploads._note(e, uploads.batch_id(i))
    at = uploads.now()
    with store.get().tx(write=du.WRITE) as c:
        for x in held:
            if x["line"] in moved:
                du.set_line(c, i, x["n"], status=moved[x["line"]][0], why=str(moved[x["line"]][1])[:2000], should=None)
        n = du.line_counts(c, i)
        cur = du.one(c, i)
        summ = dict(cur["summary"] or {}, imported_added=out.get("added", 0), imported_already=out.get("already", 0),
                    imported_left_out=len(out.get("left_out") or []), not_imported=len(out.get("not_imported") or []),
                    upload_id=out.get("upload_id"), counts=n)
        extra = {"failed_file": book} if book is not None else {}
        du.set(c, i, when={"status": "ready", "step": "Importing"}, status="completed", step="", imported_at=at, imported_by=by or who,
               summary=summ, file=None, failed=n.get("not_costed", 0) + n.get("left_out", 0),
               passed=n.get("costed", 0) + n.get("already", 0), **extra)
    return dict(_shown(i), imported=out.get("added", 0), words=f"Imported: {out.get('added', 0):,} added", result=out)


def discard(batch, headers=None, who=""):
    """Discard a batch waiting for Import: its file let go, nothing kept."""
    i = uploads.id_of(batch)
    r = _mine(i, headers)
    if r["status"] != "ready":
        raise common.Refused(409, f"{uploads.batch_id(i)} is {uploads.STATUS_WORDS[r['status']]}: only a batch ready to import can be discarded.")
    by, _ = uploads.uploader(who)
    with store.get().tx(write=du.WRITE) as c:
        took = c.run("UPDATE upload_log SET status = 'discarded', step = '', file = NULL, failed_file = NULL, summary = %s WHERE id = %s AND status = 'ready' "
                     "AND (step <> 'Importing' OR alive_at IS NULL OR alive_at < %s)",
                     (json.dumps(dict(r["summary"] or {}, discarded_by=by or who, discarded_at=uploads.now())), i, _ago(IMPORT_STALE))).rowcount
    if took != 1:
        raise common.Refused(409, f"{uploads.batch_id(i)} is being imported: it cannot be discarded now.")
    return _shown(i)


def _ago(seconds):
    return (dt.datetime.now(dt.timezone.utc) - dt.timedelta(seconds=seconds)).isoformat(timespec="seconds")


def expire():
    """The batches past their hold: Expired, their files let go (answer 43). An Import a restart stopped ('Importing' with
    no sign of it for IMPORT_STALE seconds) is let go, so the batch can be imported or discarded again (Import counts the
    rows it kept before as already kept). A batch still not costed HOLD_DAYS after it came, with no job on it, is Expired
    too. Never raises."""
    try:
        now = uploads.now()
        with store.get().tx(write=du.WRITE) as c:
            c.run("UPDATE upload_log SET step = '' WHERE status = 'ready' AND step = 'Importing' AND (alive_at IS NULL OR alive_at < %s)",
                  (_ago(IMPORT_STALE),))
            for i in du.ready_past(c, now):
                c.run("UPDATE upload_log SET status = 'expired', file = NULL, failed_file = NULL, step = '' WHERE id = %s AND status = 'ready' "
                      "AND step <> 'Importing'", (i,))
            c.run("UPDATE upload_log SET status = 'expired', file = NULL, failed_file = NULL, step = '', completed_at = %s WHERE status IN ('queued', 'working') "
                  "AND ref_kind IS NULL AND object = %s AND uploaded_at < %s AND (alive_at IS NULL OR alive_at < %s)",
                  (now, uploads.QUOTES, _ago(HOLD_DAYS * 86400), _ago(STALE)))
            # the failed rows' Excel of a finished batch is kept HOLD_DAYS after it completed (or was imported), then let go
            c.run("UPDATE upload_log SET failed_file = NULL WHERE failed_file IS NOT NULL AND status NOT IN ('queued', 'working', 'ready') "
                  "AND coalesce(imported_at, completed_at, uploaded_at) < %s", (_ago(HOLD_DAYS * 86400),))
    except Exception:
        pass


# ------------------------------------------------------------------ after a restart
def _pid_alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except (PermissionError, OSError):
        return True
    return True


def resume():
    """Batches left half-costed by a restart go on from the first line not done; batches waiting are picked up."""
    try:
        with store.get().tx() as c:
            waiting = du.waiting(c)
    except store.StoreUnavailable:
        return
    host, at = socket.gethostname(), dt.datetime.now(dt.timezone.utc)
    again = []
    for i, status, alive, runner in waiting:
        if status != "working" or i in _running:
            continue
        h, _, pid = (runner or "").rpartition(":")
        gone_here = h == host and pid.isdigit() and int(pid) != os.getpid() and not _pid_alive(int(pid))
        seen = uploads._instant(alive)
        quiet = seen is None or (at - seen).total_seconds() > STALE
        if gone_here or quiet or (h == host and pid == str(os.getpid())):
            again.append(i)
    if again:
        with store.get().tx(write=du.WRITE) as c:
            for i in again:
                du.requeue(c, i, "The server restarted while it was being costed: it goes on from the next line")
    if again or any(status == "queued" for _, status, _, _ in waiting):
        _kick()


def _quietly(fn):
    def run():
        try:
            fn()
        except Exception:
            pass
    return run


_tended = {"at": None}
_tend_lock = threading.Lock()


def tend(force=False):
    """Expired holds and stale Imports let go, and jobs a restart or a database outage stopped taken up again: from the
    Uploads page's reads (as the purchase-file and Fab library jobs are) and from a timer, at most every TEND_EVERY seconds."""
    with _tend_lock:
        last = _tended["at"]
        if not force and last is not None and time.monotonic() - last < TEND_EVERY:
            return
        _tended["at"] = time.monotonic()
    _quietly(expire)()
    _quietly(resume)()


_timer_handle = {"t": None, "stopped": False}


def _timer():
    tend(force=True)
    with _tend_lock:
        if _timer_handle["stopped"]:
            return
        old = _timer_handle["t"]
        if old is not None and old is not threading.current_thread():
            old.cancel()
        t = threading.Timer(STALE + 10, _quietly(_timer))  # re-arms itself (one at a time): a stranded job is taken up within minutes
        t.daemon = True
        _timer_handle["t"] = t
        t.start()


def resume_at_start():
    _timer_handle["stopped"] = False
    _quietly(_timer)()


def stop():
    """At shutdown: the timer cancelled."""
    with _tend_lock:
        _timer_handle["stopped"] = True
        t, _timer_handle["t"] = _timer_handle["t"], None
    if t is not None:
        t.cancel()
