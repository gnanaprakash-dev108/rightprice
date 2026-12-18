"""What every rule shares: the rate master in use (read again only when it changes), the fabric list, the
answers kept while nothing has changed, and the small conversions (numbers, dates, rupees) the rules use."""
import datetime as dt
import functools
import json
import math
import os
import re
import threading
import time
import pandas as pd
import masters
import store
from foundation import clock


class Refused(Exception):
    """A request the rules turn down, with the words to show the person. The web layer answers with this status and
    {"detail": <words>}, as before; the MCP tools pass the words on."""

    def __init__(self, status_code, detail):
        super().__init__(detail)
        self.status_code, self.detail = status_code, detail


_one = threading.RLock()


class GiveWay:
    """A background working-out's pauses (Right cost's rows and verdicts): after every SLICE seconds of its work it sleeps
    PAUSE, so a page's request in the same process gets the interpreter. Pure-Python work in a background thread
    otherwise takes half of it or more, and a page asking just after a change of rates waited 13.8 s, then 17.5 s, on GitHub's runner
    (runs 46217098565 and 46244727472); with the pauses the work takes about a fifth longer when nothing else asks."""
    SLICE, PAUSE = 0.025, 0.005

    def __init__(self):
        self.since = time.monotonic()

    def __call__(self):
        if time.monotonic() - self.since >= self.SLICE:
            time.sleep(self.PAUSE)
            self.since = time.monotonic()


def one_at_a_time(fn):
    """Uploads and the mill cost sheets' read-merge-write run one at a time, as they did when they ran on the web
    server's own loop: two at once could otherwise both pass the repeat check, or one mill's rows could be lost."""
    @functools.wraps(fn)
    def run(*args, **kwargs):
        with _one:
            return fn(*args, **kwargs)
    return run


class Download:
    """A file to hand to the browser: its bytes and its name. The web layer turns it into the download."""
    XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

    def __init__(self, data, filename, media_type=XLSX):
        self.data, self.filename, self.media_type = data, filename, media_type


HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))      # the project folder
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


LOG_COLS = store.LOG_COLS


_cache = {}


def cached(path, loader):
    """Reload a workbook only when the file on disk has changed (the classic screens can edit it)."""
    mtime = os.path.getmtime(path) if os.path.exists(path) else None
    hit = _cache.get(path)
    if not hit or hit[0] != mtime:
        _cache[path] = (mtime, loader())
    return _cache[path][1]


_masters_lock = threading.RLock()        # an RLock: a load that comes back here on the same thread does not hang


def get_masters_at():
    """(the rate_version id, the rate master in use): the master read again only when it has changed. The id is the one
    its workbook was read at, so a save can be refused when someone saved since (rules/rates.py save_masters). One request
    reads it again after a change, under a lock; the others at the same moment wait for that read instead of each making
    their own."""
    st = store.get()
    key = st.version("rates")
    hit = _cache.get("#rates")
    if hit and key is not None and hit[0] == key:
        return hit[2], hit[1]
    with _masters_lock:
        key = st.version("rates")
        if key is None:                 # no rate master yet: the first load makes one
            masters.load_at()
            key = st.version("rates")
        hit = _cache.get("#rates")
        if not hit or hit[0] != key:
            at, m = masters.load_at()   # the id and the workbook of one version, in one statement
            _cache["#rates"] = hit = (key, m, at)
    return hit[2], hit[1]


def get_masters():
    """The rate master in use, read again only when it has changed (the classic screens can change it too)."""
    return get_masters_at()[1]


SHANKAR6 = "Shankar-6"


def cotton_variety(v):
    """A cotton price row's variety as one name: blank, or Shankar-6 written any way, is "Shankar-6"; any other as written."""
    s = "" if v is None or (isinstance(v, float) and math.isnan(v)) else str(v).strip()
    return SHANKAR6 if re.sub(r"[^a-z0-9]", "", s.lower()) in ("", "nan", "none", "shankar6") else s


def shankar6_prices(cot):
    """The rate master's Shankar-6 cotton prices alone (a blank variety is Shankar-6), dated and priced, oldest first. Every
    reader of "the cotton price" (Home's tile, Insights, /api/cotton, add_cotton_price's check) goes through this, so a CCI
    floor price or Cotlook's A Index (US cents/lb) kept beside them is never taken for Shankar-6."""
    cot = cot.copy()
    if "Variety" in cot.columns:
        cot = cot[cot["Variety"].map(cotton_variety) == SHANKAR6]
    cot = cot.assign(Date=pd.to_datetime(cot["Date"], errors="coerce"), Price=pd.to_numeric(cot["Price"], errors="coerce"))
    return cot.dropna(subset=["Date", "Price"]).sort_values("Date", kind="stable")


def clean(v):
    """A value JSON can carry: no NaN, no numpy or pandas types."""
    if v is None:
        return None
    if isinstance(v, (pd.Timestamp, dt.datetime, dt.date)):
        return v.isoformat()[:10]
    if hasattr(v, "item"):
        v = v.item()
    if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
        return None
    return v


def records(df, limit=None):
    df = df if limit is None else df.tail(limit)
    return {"columns": [str(c) for c in df.columns],
            "rows": [[clean(v) for v in row] for row in df.itertuples(index=False, name=None)]}


def read_log():
    return store.get().read_list()


def _num_or_none(v):
    try:
        return None if v is None or v == "" else float(v)
    except (TypeError, ValueError):
        return None


def _qty(v):
    """A quantity as mills type it: 5000, "3,333", "5000 mtr", "4,200 m"."""
    n = _num_or_none(v)
    if n is None and isinstance(v, str):
        hit = re.fullmatch(r"\s*([\d,]+(?:\.\d+)?)\s*(m|mt|mtr|mtrs|mts|metre|metres|meter|meters)?\.?\s*", v.lower())
        n = float(hit.group(1).replace(",", "")) if hit and hit.group(1).strip(",") else None
    return n


def _loads(v, default):
    try:
        return json.loads(v) if isinstance(v, str) and v else default
    except ValueError:
        return default


def _mtime(path):
    try:
        return os.path.getmtime(path)
    except OSError:
        return None


def rates_key():
    """What today's rates are: the rate master's version and, since stage 6, the yarn prices the Settings' scope gives
    today (a fingerprint of them: keeping public data that changes no yarn's price today moves nothing)."""
    from rules import yarn_data
    return (store.get().version("rates"), yarn_data.today_digest())


def _state_key():
    """What the list and Right cost are worked out from: the fabric list, the rate master, and the brain's costings (the fit
    by fabric type every range rests on: rules/brain.py). While none of them changes, the answer is kept (the pages ask
    every half minute)."""
    st = store.get()
    return (st.version("list"), rates_key(), st.version("costings"))


def _inr(v, d=2):
    """Rupees with Indian grouping: 9,99,99,999.00."""
    neg, v = v < 0, abs(float(v))
    whole, frac = f"{v:.{d}f}".split(".") if d else (f"{v:.0f}", "")
    head, tail = whole[:-3], whole[-3:]
    head = re.sub(r"(\d)(?=(\d\d)+$)", r"\1,", head)
    return ("−" if neg else "") + (head + "," if head else "") + tail + ("." + frac if d else "")


def _day(iso):
    """A day as the app writes it ('09 Dec 26', foundation/clock.py): the first ten characters are the day."""
    return clock.day(str(iso)[:10]) if iso not in (None, "") else ""


def _today_yarn():
    from rules import yarn_data
    return yarn_data.today_rates()


masters.TODAY_YARN = _today_yarn        # stage 6: today's yarn rate follows the Settings' scope (masters.resolve)



def inr(v, decimals=0):
    """A figure as the app writes it everywhere (package D): Indian grouping (1,14,350), a true minus, the decimals asked for."""
    return _inr(v, decimals)
