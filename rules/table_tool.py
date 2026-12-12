"""Part F3, one table tool on every big list (GP, 4 Dec 2026: "grow Right cost's table into one table for every list page").
The server half of the shared table (web/pages/grid.js): what every big list's address reads the same way, and the
downloads "as shown".

- A list asks with `q` (the search), `sort` and `dir` (asc or desc), `offset` and `limit` (rows come in pages), and the
  page's own filters. `query()` reads those the same way everywhere and refuses anything else in words.
- In-memory lists (the Supplier list, the Fab groups: worked out whole by their rules) are searched, filtered, sorted and
  cut to a page here (`window`); the SQL lists (Purchase lines, the Fab library) do it in their own query.
- A download is the rows as filtered and sorted (every matching row, not only the page loaded), the columns as chosen
  (`cols`, in the order shown), as `fmt` csv or xlsx (`write`). A text cell starting like a formula (= + - @ tab CR) is
  never run: an .xlsx writes it as text, a CSV puts a ' before it (rules/calculator.py's rule). At most MAX_ROWS rows.
- A list held in the browser (Right cost's, and the small lists of a later part) sends what it shows, its headings and
  rows (`shown_file`), to its page's own download address: the server writes the file with the same guards.

The new addresses here are the three lists that had no download (each with its page's permission); the lists' own
addresses stay in server.py, reading `query()` here. Nothing here changes a figure, a rule or a permission, and every
address here reads only."""
import csv
import datetime as dt
import math
import os
import re
import stat
import tempfile
import threading
import time

from fastapi import Body, Request

from foundation.parts import Router
from rules import common

router = Router("F3 table tool")
PAGE, MAX_PAGE = 100, 500
MAX_ROWS = 200_000                  # a download's rows at most (Excel holds 1,048,575; a CSV of this many is about 40 MB)
MAX_COLS = 100
FORMULA_START = ("=", "+", "-", "@", "\t", "\r")
SHOWN_BODY_MAX = 24 * 1024 * 1024          # POST /api/costs/download {shown}: the most its body may be
FORMATS = {"csv": "text/csv; charset=utf-8", "xlsx": common.Download.XLSX}
# part F3-B: the small lists held in the browser (the Negotiation desk, Mills, Uploads, the meeting sheets, Yarn forecast's
# lists) send what they show to their own page's address, which writes it (shown_file): one per page, its permission the
# page's own, so no one downloads a list from a page they cannot open, and nothing leaves that the page did not show
# part F3-C (7 Dec 2026): the ticked rows of Purchase lines and the Fab library, exported from the selection (the Supplier
# list's go to Right cost's address: its page's permission is page:rightcost); the Fab groups' too (7 Dec 2026)
SHOWN_LISTS = {"/api/lists/rightcost/download": "page:rightcost", "/api/lists/uploads/download": "page:list",
               "/api/lists/forecast/download": "page:forecast", "/api/lists/purchase-lines/download": "page:purchase_lines",
               "/api/lists/fab-library/download": "page:fab_library", "/api/lists/fab-groups/download": "page:groups"}
SHOWN_LISTS["/api/lists/yarn-prices/download"] = "page:prices"          # Yarn prices' Export as shown (GP, 12 Dec 2026, K5)
READS = {"page:rightcost": ["GET /api/suppliers/download", "POST /api/lists/rightcost/download"], "page:groups": ["GET /api/groups/download", "POST /api/lists/fab-groups/download"],
         "page:fab_library": ["GET /api/fab-library/download", "POST /api/lists/fab-library/download"], "page:list": ["POST /api/lists/uploads/download"],
         "page:forecast": ["POST /api/lists/forecast/download"], "page:purchase_lines": ["POST /api/lists/purchase-lines/download"]}
READS["page:prices"] = ["POST /api/lists/yarn-prices/download"]          # Yarn prices' Export as shown (K5)


def install(app):
    """The pages that read the new downloads (web/pages/rightcost-suppliers.js, web/purchases.js, web/library.js), so the
    check that access.PAGE_USES is what each page's code calls holds."""
    import foundation.web
    from rules import access
    # Right cost's download as shown carries the list in its body: refused with 413, in words, before it is read when
    # larger than a list of MAX_ROWS rows takes (foundation/web.py BodyLimit)
    foundation.web.BODY_LIMITS.setdefault("/api/costs/download", SHOWN_BODY_MAX)
    for path in SHOWN_LISTS:
        foundation.web.BODY_LIMITS.setdefault(path, SHOWN_BODY_MAX)
    for page, reads in READS.items():
        uses = access.PAGE_USES.setdefault(page, [])
        for r in reads:
            if r not in uses:
                uses.append(r)


class Col:
    """One column of a list: its id (the browser's), its heading (as shown), its value in a download, and how it sorts
    (None: not sortable)."""

    def __init__(self, id, head, get, sort="same"):
        self.id, self.head, self.get = id, head, get
        self.sort = get if sort == "same" else sort


def _int(v, name, lo, hi, default):
    if v in (None, ""):
        return default
    try:
        n = int(str(v))
    except ValueError:
        raise common.Refused(400, f"{name} is a whole number.")
    if not lo <= n <= hi:
        raise common.Refused(400, f"{name} is from {lo:,} to {hi:,}.")
    return n


def query(params, cols=None, sort="", dir="desc"):
    """The search, sort, direction, offset and limit asked for, read the same way on every list: {q, sort, dir, offset,
    limit}. `cols`: the list's columns ({id: Col}), whose sortable ones `sort` may name."""
    p = dict(params or {})
    s = str(p.get("sort") or "").strip() or sort
    if s and cols is not None and (s not in cols or cols[s].sort is None):
        raise common.Refused(400, f"The list cannot be sorted by {s!r}.")
    d = str(p.get("dir") or "").strip().lower() or dir
    if d not in ("asc", "desc"):
        raise common.Refused(400, "dir is asc or desc.")
    return {"q": str(p.get("q") or "").strip()[:Q_MAX], "match": match_of(p), "sort": s, "dir": d, "offset": _int(p.get("offset"), "offset", 0, 10_000_000, 0),
            "limit": _int(p.get("limit"), "limit", 1, MAX_PAGE, PAGE)}


# part F3-C (GP, 7 Dec 2026, "One table: Right cost's"): the search of every list on Right cost's table works as Right
# cost's own (web/pages/rightcost-filters.js terms and filtered): "like" (the default) finds a row containing every word
# typed, or any entry of a pasted list (commas, tabs or new lines); "exact" finds the rows whose code (a supplier: its name)
# is one of the entries exactly, case aside. A pasted list of codes can be long: the search is read up to Q_MAX characters.
Q_MAX = 4000
TERMS_MAX = 500


def match_of(params):
    m = str((params or {}).get("match") or "").strip().lower() or "like"
    if m not in ("like", "exact"):
        raise common.Refused(400, "match is like or exact.")
    return m


def terms(text):
    """The entries of a search as Right cost reads them: a list (commas, tabs or new lines) split on those, else the words."""
    t = str(text or "")
    parts = re.split(r"[\n,\t]+", t) if re.search(r"[\n,\t]", t) else t.split(" ")
    return [x.strip() for x in parts if x.strip()][:TERMS_MAX]


def is_list(text):
    return bool(re.search(r"[\n,\t]", str(text or "")))


def matcher(q, hay, key, words=True):
    """A row test for the search asked (q from query()): `hay(row)` the text a like search looks in, `key(row)` the code
    an exact search compares. None when nothing is searched."""
    if not q.get("q"):
        return None
    ts = [t.casefold() for t in terms(q["q"])]
    if q.get("match") == "exact":
        want = exact_set(q["q"], words)
        return lambda r: str(key(r) or "").strip().casefold() in want
    if is_list(q["q"]):
        return lambda r: any(t in str(hay(r) or "").casefold() for t in ts)
    return lambda r: all(t in str(hay(r) or "").casefold() for t in ts)


def exact_set(text, words=True):
    """What an exact search compares, case aside: each entry of a pasted list; else each word (codes typed with spaces
    between them, as Right cost's), or with `words` False the whole text typed (a supplier's name has spaces in it)."""
    if is_list(text) or words:
        return {t.casefold() for t in terms(text)}
    return {re.sub(r"\s+", " ", str(text or "")).strip().casefold()}


def exact_missing(text, found, read=None, words=True):
    """The entries of an exact search, exactly as typed, that found no row (after the list's own reading of an entry, `read`:
    F12 as F0012, and its filters): `found` the matching rows' codes (or names), case aside. Every list doing exact search
    sends it as `exact_missing` (an empty list: every entry found something), so the page can say which found nothing."""
    read = read or (lambda t: t.casefold())
    have = {str(x).casefold() for x in found if x is not None}
    typed = terms(text) if is_list(text) or words else [re.sub(r"\s+", " ", str(text or "")).strip()]
    return [t for t in dict.fromkeys(typed) if t and read(t) not in have]


def values(v):
    """A filter's values: one, or several sent with new lines between them (the Filters panel's ticks), blanks left out."""
    return list(dict.fromkeys(x.strip() for x in str(v or "").split("\n") if x.strip()))


def asked(params):
    """Whether the list was asked for as the table tool asks (a page of it), not whole as before."""
    return any(k in (params or {}) for k in ("offset", "limit", "sort", "q", "match"))


def _key(v):
    """A sort key for any value: numbers as numbers, texts as a person reads them (case aside, 9 before 10)."""
    if isinstance(v, bool):
        return (0, int(v), "")
    if isinstance(v, (int, float)):
        return (0, v, "")
    return (1, 0, [(0, int(t), "") if t.isdigit() else (1, 0, t) for t in re.split(r"(\d+)", str(v).casefold()) if t])


def ordered(rows, col, desc):
    """The rows sorted by a column, a blank last whichever way (as Right cost's table does); the order they had otherwise."""
    if col is None or col.sort is None:
        return list(rows)
    have, blank = [], []
    for r in rows:
        v = col.sort(r)
        (blank if v is None or v == "" or (isinstance(v, float) and not math.isfinite(v)) else have).append((r, v))
    have.sort(key=lambda x: _key(x[1]), reverse=desc)
    return [r for r, _ in have] + [r for r, _ in blank]


def window(rows, q, cols, search=None):
    """An in-memory list searched, sorted and cut to the page asked for: (the page's rows, every matching row, their count)."""
    if q["q"] and search is not None:
        rows = [r for r in rows if search(r, q["q"])]
    rows = ordered(rows, cols.get(q["sort"]), q["dir"] == "desc")
    return rows[q["offset"]:q["offset"] + q["limit"]], rows, len(rows)


def chosen(params, cols, default=None):
    """The columns a download is asked for, in that order (`cols`: ids with commas); none named: `default` (or all)."""
    raw = str((params or {}).get("cols") or "").strip()
    if not raw:
        return [cols[c] for c in (default or list(cols))]
    ids = [x.strip() for x in raw.split(",") if x.strip()]
    bad = [x for x in ids if x not in cols]
    if bad:
        raise common.Refused(400, f"No such column: {', '.join(bad[:5])}.")
    if len(ids) > MAX_COLS:
        raise common.Refused(400, f"At most {MAX_COLS} columns.")
    return [cols[x] for x in dict.fromkeys(ids)]


def fmt_of(params):
    f = str((params or {}).get("fmt") or "xlsx").strip().lower()
    if f not in FORMATS:
        raise common.Refused(400, "fmt is csv or xlsx.")
    return f


# a text starting with a minus that is safe as it is: a plain number ("-12.5", "-1,234.5"), or a number and a % followed
# by words holding nothing a formula is made of ("-3.2% against 1.0% to 4.0%"); "-1 -2", "-1 *A1", "-5 / 2" are not
_MINUS_NUMBER = re.compile(r"-(?:[0-9][0-9,]*(?:\.[0-9]+)?|\.[0-9]+)")
_MINUS_PERCENT = re.compile(r"-(?:[0-9][0-9,]*(?:\.[0-9]+)?|\.[0-9]+)%(.*)", re.S)
_OPERATORS = re.compile(r"[-+*/^&=@(|!\t\r]")


def risky(v):
    """Whether a spreadsheet could take this text for a formula: it starts with = + @, a tab or a carriage return; or with
    a minus, unless it is a plain number, or a number and a % followed by words with no operator in them."""
    if not isinstance(v, str) or not v.startswith(FORMULA_START):
        return False
    if v[0] != "-":
        return True
    if _MINUS_NUMBER.fullmatch(v):
        return False
    m = _MINUS_PERCENT.fullmatch(v)
    return not (m and not _OPERATORS.search(m.group(1)))


def safe_text(v):
    """A text cell as a CSV takes it: one a spreadsheet could take for a formula gets a ' before it, so it is shown as
    typed, never run."""
    return "'" + v if risky(v) else v


def _plain(v):
    if v is None:
        return None
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, (int, float)):
        return v if math.isfinite(v) else None
    if isinstance(v, (dt.date, dt.datetime)):
        return v.isoformat()[:10]
    if hasattr(v, "item"):
        return _plain(v.item())
    return str(v)


def _too_many(n, most):
    return common.Refused(413, f"{n:,} rows are more than one download holds ({most:,}): filter the list first.")


class FileDownload(common.Download):
    """A download written to a file on disk (CSV or Excel, row by row: a large one never sits in memory whole), sent from
    the file and the file removed once sent (`respond`)."""

    def __init__(self, path, filename, media_type):
        super().__init__(None, filename, media_type)
        self.path = path

    @property
    def data(self):
        with open(self.path, "rb") as f:
            return f.read()

    @data.setter
    def data(self, _):
        pass


# downloads are written here, each under its own name, and removed once sent; any left behind (a worker stopped while
# sending one, a caller gone midway) are removed by the next download once an hour old
TEMP_DIR = os.path.join(tempfile.gettempdir(), "rightprice-downloads")
TEMP_PREFIX = "rp-dl-"
TEMP_STALE = 3600


_DIR_LOCK = threading.Lock()          # two downloads at once settle the folder once (the 4th review of F3-A)


def _dir():
    """The downloads' folder: <temp>/rightprice-downloads, made for this user only (0700), used only when it is a real
    folder (not a link) of this user's; else (that, or making it, fails in any way) a fresh private folder of this
    process's own."""
    global TEMP_DIR
    with _DIR_LOCK:
        shared = os.path.join(tempfile.gettempdir(), "rightprice-downloads")
        if TEMP_DIR != shared:
            if os.path.isdir(TEMP_DIR) and not os.path.islink(TEMP_DIR):
                return TEMP_DIR
            TEMP_DIR = shared
        try:
            try:
                os.mkdir(shared, 0o700)
            except FileExistsError:
                pass
            st = os.lstat(shared)
            mine = not hasattr(os, "getuid") or st.st_uid == os.getuid()
            if stat.S_ISDIR(st.st_mode) and mine:
                if hasattr(os, "getuid") and st.st_mode & 0o077:
                    os.chmod(shared, 0o700)
                return shared
        except OSError:
            pass
        TEMP_DIR = tempfile.mkdtemp(prefix="rightprice-downloads-")
        return TEMP_DIR


def _temp(fmt):
    """A new file for a download, in the downloads' folder, open for writing (the stale ones swept first): (file, path)."""
    folder = _dir()
    sweep()
    fd, path = tempfile.mkstemp(prefix=TEMP_PREFIX, suffix="." + fmt, dir=folder)
    return fd, path


def sweep(older=TEMP_STALE):
    """Remove the download files older than `older` seconds (left by a send that never finished)."""
    now = time.time()
    try:
        names = os.listdir(TEMP_DIR)
    except OSError:
        return
    for n in names:
        p = os.path.join(TEMP_DIR, n)
        try:
            if n.startswith(TEMP_PREFIX) and now - os.path.getmtime(p) > older:
                os.remove(p)
        except OSError:
            pass


def _chunks(path, size=1 << 16):
    """A file's bytes, a piece at a time; the file removed when they are all sent, or the sending stops."""
    try:
        with open(path, "rb") as f:
            while True:
                b = f.read(size)
                if not b:
                    break
                yield b
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


def respond(d):
    """A download as the browser receives it: from its file, streamed (no ranges: a Range header changes nothing) and
    the file removed as the sending ends; or from its bytes."""
    from fastapi.responses import Response, StreamingResponse
    head = {"Content-Disposition": f'attachment; filename="{d.filename}"'}
    if getattr(d, "path", None):
        head["Content-Length"] = str(os.path.getsize(d.path))
        return StreamingResponse(_chunks(d.path), media_type=d.media_type, headers=head)
    return Response(d.data, media_type=d.media_type, headers=head)


def write(heads, rows, fmt, name, sheet="Rows", most=MAX_ROWS):
    """A download: `heads` (the headings) and `rows` (lists of plain values, any iterable: written as it is read) as CSV or
    .xlsx, written to a file on disk row by row, the formula guard on every text cell; refused above `most` rows."""
    if hasattr(rows, "__len__") and len(rows) > most:
        raise _too_many(len(rows), most)
    if fmt != "csv":
        import xlsxwriter
    fd, path = _temp(fmt)
    try:
        # the file mkstemp made, taken over at once (never opened again by name; closed whatever happens below)
        f = os.fdopen(fd, "w", encoding="utf-8-sig", newline="") if fmt == "csv" else os.fdopen(fd, "wb")
    except BaseException:
        try:
            os.close(fd)
        except OSError:
            pass
        _gone(path)
        raise
    try:
        if fmt == "csv":
            with f:
                w = csv.writer(f, lineterminator="\r\n")
                w.writerow([safe_text(str(h)) for h in heads])
                for i, r in enumerate(rows, start=1):
                    if i > most:
                        raise _too_many(i, most)
                    w.writerow(["" if v is None else safe_text(v) for v in map(_plain, r)])
            return FileDownload(path, name + ".csv", FORMATS["csv"])
        # written row by row to the file (constant memory: a million rows do not sit in memory); no text taken for a
        # formula, a link or a number
        with f:
            wb = xlsxwriter.Workbook(f, {"constant_memory": True, "strings_to_formulas": False, "strings_to_urls": False, "strings_to_numbers": False})
            try:
                ws = wb.add_worksheet(re.sub(r"[\[\]:*?/\\]", " ", sheet)[:31] or "Rows")
                bold = wb.add_format({"bold": True})
                for j, h in enumerate(heads):
                    ws.write_string(0, j, str(h), bold)
                for i, r in enumerate(rows, start=1):
                    if i > most:
                        raise _too_many(i, most)
                    for j, v in enumerate(map(_plain, r)):
                        if v is None:
                            continue
                        if isinstance(v, str):
                            ws.write_string(i, j, v)
                        else:
                            ws.write_number(i, j, v)
            finally:
                wb.close()          # closed whatever happened, so its file is let go (and removed below if refused)
        return FileDownload(path, name + ".xlsx", FORMATS["xlsx"])
    except BaseException:
        _gone(path)                 # never masks what went wrong
        raise


def _gone(path):
    try:
        os.remove(path)
    except OSError:
        pass


def file(rows, cols, fmt, name, sheet=None, most=MAX_ROWS):
    """Rows (dicts, any iterable) as a download, in these columns (Col) and this order."""
    if hasattr(rows, "__len__") and len(rows) > most:
        raise _too_many(len(rows), most)
    return write([c.head for c in cols], ([c.get(r) for c in cols] for r in rows), fmt, name, sheet or name, most)


def file_name(v, default="List"):
    """A file's name as a page gives it ("Negotiation desk"): letters, figures, spaces and plain marks only, at most 80."""
    t = re.sub(r"\s+", " ", re.sub(r"[^A-Za-z0-9 '().,_-]", " ", str(v or ""))).strip(" .")[:80].strip()
    return t or default


def shown_file(shown, name):
    """What a list held in the browser shows (Right cost's; the small lists', part F3-B), sent by the page: {fmt, heads:
    [the headings], rows: [[the values, in the headings' order]]}. Checked before it is written: texts, numbers or blanks
    only; the formula guard and MAX_ROWS as every download."""
    if not isinstance(shown, dict):
        raise common.Refused(400, "shown is {fmt, heads, rows}.")
    fmt = fmt_of({"fmt": shown.get("fmt")})
    heads, rows = shown.get("heads"), shown.get("rows")
    if not isinstance(heads, list) or not heads or len(heads) > MAX_COLS or not all(isinstance(h, str) and len(h) <= 200 for h in heads):
        raise common.Refused(400, f"heads is a list of 1 to {MAX_COLS} headings.")
    if not isinstance(rows, list):
        raise common.Refused(400, "rows is a list of rows.")
    if len(rows) > MAX_ROWS:
        raise _too_many(len(rows), MAX_ROWS)
    ok = lambda v: v is None or isinstance(v, bool) or (isinstance(v, (int, float)) and math.isfinite(v)) or (isinstance(v, str) and len(v) <= 5000)
    for r in rows:
        if not isinstance(r, list) or len(r) != len(heads) or not all(ok(v) for v in r):
            raise common.Refused(400, "Each row has one plain value (a text, a number or nothing) for each heading.")
    return write(heads, rows, fmt, name)


def _shown_route(path, page):
    def route(payload: dict = Body(default={})):
        shown = (payload or {}).get("shown")
        return _file(shown_file(shown, file_name(shown.get("name") if isinstance(shown, dict) else None)))
    route.__name__ = "shown_" + path.split("/")[3].replace("-", "_")
    route.__doc__ = f"A list of the page ({page}) as it shows it, written as CSV or Excel: POST {{shown: {{fmt, name, heads, rows}}}}."
    router.post(path, page)(route)


for _path, _page in SHOWN_LISTS.items():
    _shown_route(_path, _page)


# ------------------------------------------------------------------ Purchases > Supplier (rules/supplier.py's list)
def _band_key(x):
    """How far above its own band a mill's gap is (part P2's sort); none without a band."""
    if x.get("gap") is None or x.get("band_hi") is None:
        return None
    return x["gap"] - x["band_hi"]


def _band_words(x):
    if x.get("gap") is None:
        return None
    if x.get("band_lo") is None or x.get("band_hi") is None:
        return "band still being worked out"
    side = {"above": "above its band", "inside": "inside its band", "below": "below its band"}.get(x.get("against"), "")
    return f"{x['gap']:.1f}% against {x['band_lo']:.1f}% to {x['band_hi']:.1f}%" + (f": {side}" if side else "")


SUPPLIER_COLS = {c.id: c for c in [
    Col("name", "Supplier (opens its page)", lambda x: x.get("name")),
    Col("bought", "Fabrics bought", lambda x: x.get("bought")),
    Col("metres", "Metres costed", lambda x: x.get("metres")),
    Col("paid", "Paid Rs/m, on those metres", lambda x: x.get("paid")),
    Col("should", "Should-cost Rs/m, same metres", lambda x: x.get("should")),
    Col("gap", "Average gap %", lambda x: x.get("gap")),
    Col("band", "Gap against its own band", _band_words, sort=_band_key),
    Col("metres_uncosted", "Not costed: metres, paid Rs/m", lambda x: x.get("metres_uncosted")),
    Col("bought_above_range", "Rs paid above range (Push, firm)", lambda x: x.get("bought_above_range")),
    Col("bought_push", "Push, firm", lambda x: x.get("bought_push")),
    Col("bought_above_range_unsure", "Push, tool unsure: fabrics, Rs above range (not in the totals)", lambda x: x.get("bought_above_range_unsure")),
    Col("bought_high", "Ask break-up, above range", lambda x: x.get("bought_high")),
    Col("bought_unsure", "Ask break-up", lambda x: x.get("bought_unsure")),
    Col("bought_not_costed", "Not costed", lambda x: x.get("bought_not_costed")),
    Col("returned", "Returned to supplier (lines)", lambda x: x.get("returned")),
    Col("quoted", "Quoted (fabric list)", lambda x: x.get("quoted")),
]}
AGAINST = ("above", "inside", "below")


def _suppliers(params):
    from rules import supplier
    d = supplier.suppliers()
    q = query(params, SUPPLIER_COLS, "bought", "desc")
    rows = [x for x in d["suppliers"] if x.get("bought") or x.get("quoted")]
    a = values((params or {}).get("against"))
    if a:
        if any(v not in AGAINST for v in a):
            raise common.Refused(400, "against is above, inside or below.")
        rows = [x for x in rows if x.get("against") in a]
    hit = matcher(q, lambda x: x.get("name"), lambda x: x.get("name"), words=False)
    exact = (lambda x: hit(x) or str(x.get("key") or "").casefold() in exact_set(q["q"], False)) if hit and q["match"] == "exact" else hit
    page, every, total = window(rows, q, SUPPLIER_COLS, (lambda x, _: exact(x)) if exact else None)
    return d, q, page, every, total


def suppliers_view(params):
    """GET /api/suppliers: as before (every mill), or as the table tool asks (a page, searched by name, filtered by where
    the gap sits against the mill's own band, sorted on the server), with `total`."""
    from rules import supplier
    if not asked(params) and not (params or {}).get("against"):
        return supplier.suppliers()
    d, q, page, every, total = _suppliers(params)
    rows = [x for x in d["suppliers"] if x.get("bought") or x.get("quoted")]
    # the bars of the list share one scale over every mill (the largest gap or band edge, 5% to 40%), so a page of them
    # compares with the next; a column empty for every mill is said, so the page leaves it out (recheck 2, 2 Dec 2026)
    edges = [abs(v) for x in rows for v in (x.get("gap"), x.get("band_lo"), x.get("band_hi")) if v is not None]
    span = min(40, max([5, *edges]))
    empty = [k for k in ("quoted", "returned", "metres_uncosted") if not any(x.get(k) for x in rows)]
    out = dict(d, suppliers=page, total=total, offset=q["offset"], limit=q["limit"], sort=q["sort"], dir=q["dir"], span=span, empty_cols=empty)
    if q["match"] == "exact":                 # a mill found by its whole name or its key (exact_set's reading)
        out["exact_missing"] = exact_missing(q["q"], [v for x in every for v in (x.get("name"), x.get("key"))],
                                             lambda t: re.sub(r"\s+", " ", t).strip().casefold(), words=False)
    return out


@router.get("/api/suppliers/download", "page:rightcost")
def suppliers_download(request: Request):
    """The Supplier list as shown: searched, filtered and sorted as on the page, the columns chosen, CSV or Excel."""
    p = dict(request.query_params)
    _, _, _, every, _ = _suppliers(p)
    return _file(file(every, chosen(p, SUPPLIER_COLS), fmt_of(p), "Suppliers"))


# ------------------------------------------------------------------ Purchases > Fab groups (rules/fab_groups.py listing)
GROUP_COLS = {c.id: c for c in [
    Col("code", "Fab group", lambda g: g.get("code")),
    Col("name", "Construction", lambda g: g.get("name")),
    Col("codes", "Codes", lambda g: g.get("codes")),
    Col("purchases", "Purchases (all dates)", lambda g: g.get("purchases")),
    Col("metres", "Metres (all dates)", lambda g: g.get("metres")),
    Col("median", "Median Rs/m, last 12 months", lambda g: g.get("median")),
    Col("last", "Last bought", lambda g: g.get("last")),
    Col("orders", "Orders (all dates)", lambda g: g.get("orders")),
]}


def group_word(w):
    """A group number typed the old way (Fab-0012, fab-12) or short (F12) as the number shown, F0012 (web/purchases.js
    groupWord, the same rule)."""
    m = re.fullmatch(r"(?:fab-?|f)0*(\d{1,6})", w)
    return "f" + m.group(1).zfill(4) if m else w


def group_matches(g, q):
    """Every word of the search, anywhere in the code or the name (web/purchases.js groupMatches, the same rule)."""
    t = (str(g.get("code") or "") + " " + str(g.get("name") or "")).lower()
    return all(group_word(w) in t for w in str(q or "").lower().split())


def _groups(params):
    from rules import fab_groups
    d = fab_groups.listing()
    q = query(params, GROUP_COLS, "purchases", "desc")
    rows = d["groups"]
    recent = values((params or {}).get("recent"))           # part F3-C: one, or both (the Filters panel's ticks)
    if recent:
        if any(v not in ("yes", "no") for v in recent):
            raise common.Refused(400, "recent is yes or no.")
        rows = [g for g in rows if ("yes" if g.get("median") is not None else "no") in recent]
    code = str((params or {}).get("code") or "").strip().lower()
    if code:                                # one group by its code exactly (the merge box's names), F12 as F0012
        rows = [g for g in rows if str(g.get("code") or "").lower() == group_word(code)]
    if q["sort"] == "purchases":            # as before: the most bought first, then by code
        rows = sorted(rows, key=lambda g: _key(g.get("code")))
    page, every, total = window(rows, q, GROUP_COLS, group_search(q))
    return d, q, page, every, total


def group_search(q):
    """The Fab groups' search (part F3-C, Right cost's two): like, every word anywhere in the code or the construction (a
    pasted list: any entry); exact, the group codes typed (F12 as F0012), case aside. None when nothing is searched."""
    if not q.get("q"):
        return None
    if q.get("match") == "exact":
        want = {group_word(t.casefold()) for t in terms(q["q"])}
        return lambda g, _: str(g.get("code") or "").casefold() in want
    if is_list(q["q"]):
        entries = terms(q["q"])
        return lambda g, _: any(group_matches(g, t) for t in entries)
    return group_matches


def groups_view(params):
    """GET /api/groups: as before (every group), or as the table tool asks (a page, searched like or exact, filtered by bought
    in the last 12 months, sorted on the server), with `total`."""
    from rules import fab_groups
    if not asked(params) and not (params or {}).get("recent") and not (params or {}).get("code"):
        return fab_groups.listing()
    d, q, page, every, total = _groups(params)
    out = dict(d, groups=page, total=total, offset=q["offset"], limit=q["limit"], sort=q["sort"], dir=q["dir"])
    if q["match"] == "exact":                 # a group code typed the old way or short (F12) read as F0012
        out["exact_missing"] = exact_missing(q["q"], [g.get("code") for g in every], lambda t: group_word(t.casefold()))
    return out


@router.get("/api/groups/download", "page:groups")
def groups_download(request: Request):
    """The Fab groups as shown: searched, filtered and sorted as on the page, the columns chosen, CSV or Excel."""
    p = dict(request.query_params)
    _, _, _, every, _ = _groups(p)
    return _file(file(every, chosen(p, GROUP_COLS, [c for c in GROUP_COLS if c != "orders"]), fmt_of(p), "Fab groups"))


# ------------------------------------------------------------------ Purchases > Fab library (rules/fab_library.py)
def _bought_words(b):
    if not b:
        return "Not bought"
    out = f"{b['lines']:,} {'line' if b['lines'] == 1 else 'lines'}, {b['metres']:,.0f} m"
    if b.get("last_price") is not None:
        out += f"; last Rs {b['last_price']:,.2f} on {str(b['last'])[:10]}"
    if b.get("other_lines"):
        out += f"; {b['other_lines']:,} other order {'line' if b['other_lines'] == 1 else 'lines'} in no figure"
    return out


def _group_words(g):
    if not g:
        return None
    if g.get("code"):
        return g["code"]
    return "No group yet" if g.get("how") == "none yet" else "Not grouped: " + re.sub(r"^PLM specification ", "", str(g.get("why") or ""))


LIBRARY_COLS = {c.id: c for c in [
    Col("code", "Fabric code", lambda r: r.get("code")),
    Col("construction", "Construction", lambda r: r.get("construction") or None, sort=None),
    Col("product", "Product", lambda r: r.get("product") or None, sort=None),
    Col("group", "Fab group", lambda r: _group_words(r.get("group")), sort=None),
    Col("bought", "Purchases", lambda r: _bought_words(r.get("bought")), sort=lambda r: 1 if r.get("bought") else 0),
    Col("lines", "Lines bought", lambda r: (r.get("bought") or {}).get("lines"), sort=None),
    Col("bought_metres", "Metres bought", lambda r: (r.get("bought") or {}).get("metres"), sort=None),
    Col("last_price", "Last price Rs/m", lambda r: (r.get("bought") or {}).get("last_price"), sort=None),
    Col("last", "Last bought", lambda r: (r.get("bought") or {}).get("last"), sort=None),
]}


@router.get("/api/fab-library/download", "page:fab_library")
def library_download(request: Request):
    """The Fab library as shown: the codes the search finds (every one, not the page loaded), filtered and sorted as on
    the page, the columns chosen, CSV or Excel."""
    from rules import fab_library
    p = dict(request.query_params)
    q = query(p, LIBRARY_COLS, "bought", "desc")
    found = fab_library.search(q["q"], MAX_ROWS + 1, offset=0, sort=q["sort"], dir=q["dir"], bought=p.get("bought"), whole=True, match=q["match"])
    return _file(file(found["results"], chosen(p, LIBRARY_COLS, ["code", "construction", "product", "group", "bought"]), fmt_of(p), "Fab library"))


def _file(d):
    return respond(d)
