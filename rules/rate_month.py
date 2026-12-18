"""Rate card by month (GP, 18 Dec 2026, "Yes, rate card by month" and "rate card by month or today's standard need to be in
settings - once everything settles I switch the toggle"; plan card "Go, build it").

The switch is Calculation settings' "Rates for older costings" (the rate master's Settings table, masters.MONTH_SETTING):
"Today's standard" (the default: every costing on today's rate card, exactly as before) or "By month". By month, a costing
on a date (a purchase line costed on its month, masters.cost(..., on=<a date>)) is costed on the rate card that was in force
at the end of that month:
- Standard's rate card tables (the Rate card's chips, rules/mill_cards.CHIPS) as the last rate version saved before the
  month ended (India time); every other table (the yarn list, the settings, the lists a costing names) stays today's, and the
  yarn price stays the month's dated rate as before (masters.resolve);
- a mill's card as its last version saved before the month ended (none then, or removed then: Standard's);
- a month before the first rate version kept takes the oldest one kept.
The costing's Remarks say which card it used ("Rate card of Nov 2026"). A costing with no date, New cost and the what-ifs stay
on today's rates. Nothing here writes or changes a rate: old versions are read only."""
import datetime as dt
import io
import threading

import pandas as pd

import masters
import store
from foundation import clock
from rules import common

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
_lock = threading.Lock()
_tables = {}            # rate version id -> {table: DataFrame} (the rate card tables of that version, read once)
_made = {}              # (month, card key) -> the masters a costing of that month and card reads, over _made_on's master
_made_on = [None]       # the rate master object _made was built over: a new one (a save, a card, a delete) empties _made
MAX = 4096              # months x mill cards a purchase history reaches; each holds only shared tables


def card_tables():
    from rules import mill_cards
    return [t for _, _, tables in mill_cards.CHIPS for t in tables]


_on = [(None, False)]       # (the master object read, its answer): one tuple, swapped whole


def on(m=None):
    """Whether the switch says By month (read from today's rate master; kept for the master object it was read from, as a
    costing asks for every line)."""
    m = m if m is not None else common.get_masters()
    seen, v = _on[0]
    if seen is not m:
        v = str(masters.setting(m, masters.MONTH_SETTING, masters.MONTH_TODAY) or "").strip().lower() == masters.MONTH_BY.lower()
        _on[0] = (m, v)
    return v


def month_words(month):
    return f"{MONTHS[int(month[5:7]) - 1]} {month[:4]}"


def bound(month):
    """The end of the month (the first moment of the next), India time, as the database keeps a time (UTC, no zone)."""
    y, mo = int(month[:4]), int(month[5:7])
    nxt = dt.datetime(y + (mo == 12), mo % 12 + 1, 1, tzinfo=clock.IST)
    return nxt.astimezone(dt.timezone.utc).replace(tzinfo=None).isoformat(timespec="seconds")


def standard_version(month):
    """(rate version id, oldest) in force at the end of the month: the last saved before it ended, else the oldest kept."""
    b = bound(month)

    def read(c):
        r = c.one("SELECT id FROM rate_version WHERE created_at < %s ORDER BY id DESC LIMIT 1", (b,))
        if r is not None:
            return int(r[0]), False
        r = c.one("SELECT id FROM rate_version ORDER BY id ASC LIMIT 1")
        return (int(r[0]), True) if r is not None else (None, False)
    return store.get()._read(read)


def card_version(key, month):
    """A mill's card as it was at the end of the month (its last version saved before; None: none then, or removed)."""
    import data_mill_cards as dmc
    if not key:
        return None
    b = bound(month)
    got = store.get()._read(lambda c: c.one(f"SELECT {dmc.COLS} FROM mill_card_version WHERE mill_key = %s AND saved_at < %s "
                                            "ORDER BY id DESC LIMIT 1", (key, b)))
    if got is None:
        return None
    v = dmc._row(got)
    return None if v["removed"] else v


def _version_tables(vid):
    with _lock:
        hit = _tables.get(vid)
    if hit is not None:
        return hit
    wb = store.get()._read(lambda c: c.one("SELECT workbook FROM rate_version WHERE id = %s", (vid,)))
    want = card_tables()
    got = {}
    if wb is not None:
        book = pd.read_excel(io.BytesIO(bytes(wb[0])), sheet_name=None)
        got = {t: book[t] for t in want if t in book}
    with _lock:
        if len(_tables) > 256:
            _tables.clear()
        _tables[vid] = got
    return got


def masters_for(month, key, today=None):
    """The rates a costing of `month` for the mill with card `key` (None: Standard) reads, By month."""
    from rules import mill_cards
    today = today if today is not None else common.get_masters()
    k = (month, key)
    with _lock:
        if _made_on[0] is not today:
            _made.clear()
            _made_on[0] = today
        hit = _made.get(k)
    if hit is not None:
        return hit
    vid, oldest = standard_version(month)
    base = dict(today)
    for t, df in (_version_tables(vid) if vid is not None else {}).items():
        base[t] = df
    card = card_version(key, month)
    who = card["mill_name"] + "'s card" if card else mill_cards.STANDARD
    out = mill_cards.apply(base, card["figures"] if card else {}, key if card else None, who)
    out.base = today
    out.rate_month = (f"Rate card of {month_words(month)}" + (" (the oldest kept)" if oldest else "")
                      + (f": {who}" if card else ""))
    out.rate_month_fp = (vid, card["id"] if card else None)
    with _lock:
        if _made_on[0] is today:
            if len(_made) >= MAX:
                _made.pop(next(iter(_made)))        # the oldest made
            _made[k] = out
    return out


def held():
    """Today's rate master as last read (no database round trip): a costing's rates are today's only if they are this one."""
    hit = common._cache.get("#rates")
    return hit[1] if hit else None


def forget():
    """Read the months again (an old rate version deleted forever: a month may now fall to another one)."""
    with _lock:
        _made.clear()
        _made_on[0] = None
        _tables.clear()


def swap(m, on_date):
    """masters.cost's hook: the rates of `on_date`'s month for a costing on today's rate master (Standard, or a mill's card
    read over it) when the switch says By month; any other rates (a what-if, a draft) as given."""
    from rules import mill_cards
    if not on_date or getattr(m, "rate_month", None):
        return m
    base = getattr(m, "base", m) if isinstance(m, mill_cards.CardMasters) else m
    # the switch first, on the rates given (no database round trip while it says Today's standard, the default)
    if base is None or not on(base) or base is not held():
        return m
    month = str(on_date)[:7]
    if len(month) != 7 or month[4] != "-":
        return m
    return masters_for(month, getattr(m, "card_key", None), base)


def fingerprint(month, key=None, today=None):
    """What a costing of the month rests on, By month (the versions read), or None when the switch is off: the brain puts it
    in a costing's basis, so turning the switch, or saving a card, costs the purchases again. `today`: the rate master the
    caller already holds."""
    today = today if today is not None else common.get_masters()
    if not month or not on(today):
        return None
    return masters_for(month, key, today).rate_month_fp


masters.use_month_rates(swap)
