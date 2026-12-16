"""Rate master access, drop-down resolution, upload template and bulk costing."""
import collections
import contextlib
import contextvars
import io
import os
import re
import sys
import threading
import weakref

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

import blends
import cost_table
import engine
import rate_card
import store
import yarn_seed

HERE = os.path.dirname(os.path.abspath(__file__))
SHIPPED_MASTER = os.path.join(HERE, "data", "Rate_Master.xlsx")
# On a server, set RIGHTPRICE_DATA to a folder that survives redeploys (Azure: /home/rightprice-data). What people
# add and change is kept in the PostgreSQL database (store.py); the folder holds imported price files, and the data files
# a fresh install's first start copies in.
DATA_DIR = store.data_dir()

_said = {"offline": False}     # the offline scripts' one line saying which rate master they use, said once
ROUTES = ["Yarn Dyed", "Piece Dyed", "RFD / Bleached", "Printed"]
STANDARD_RATES = "Standard rates"       # the rate master itself, as a costing names it (a mill's card: rules/mill_cards.py)


def load():
    """The rate master in use, as its tables: the database's latest version. With no PostgreSQL named (store.missing():
    a laptop running the offline scripts, tools/refresh_groups.py, check_engine.py),
    the rate master that comes with the code, data/Rate_Master.xlsx, which those scripts read and change."""
    return load_at()[1]


def _latest(c):
    r = c.one("SELECT id, workbook FROM rate_version ORDER BY id DESC LIMIT 1")
    return None if r is None else (int(r[0]), bytes(r[1]))


def load_at():
    """(the rate_version id, the rate master): both of one version, read in one statement, so a save can be refused when
    someone saved since (rules/rates.py save_masters). The id is None with no database (the rate master in the code folder)."""
    if store.missing():
        if not _said["offline"]:
            _said["offline"] = True
            print(f"RightPrice: no DATABASE_URL: using the rate master in the code folder ({SHIPPED_MASTER}), "
                  "not a database; the live data is never touched", file=sys.stderr)
        if not os.path.exists(SHIPPED_MASTER):
            _build_starting_master()
        with open(SHIPPED_MASTER, "rb") as f:
            return None, _add_missing_tables(pd.read_excel(io.BytesIO(f.read()), sheet_name=None))
    s = store.get()
    got = s._read(_latest)
    if got is None:
        # first start, a database with no rate master at all: begin from the rate master that came with the code (made up:
        # tools/make_up_masters.py). A database that holds any rate version never takes it (store.begin_rates), so a deploy
        # never adds to, changes or replaces a server's rates (GP, 4 Dec 2026, "Repo clean-up").
        if not os.path.exists(SHIPPED_MASTER):
            _build_starting_master()
        with open(SHIPPED_MASTER, "rb") as f:
            s.begin_rates(f.read(), reason="Begun from the rate master that came with the code")
        got = s._read(_latest)
    m = pd.read_excel(io.BytesIO(got[1]), sheet_name=None)
    return got[0], _add_missing_tables(m)


def _build_starting_master():
    """No rate master at all (data/Rate_Master.xlsx missing): make the starting one, as `python tools/build_masters.py`
    does (the script moved to tools/ on 1 Dec 2026; the app still calls it only in this case)."""
    sys.path.insert(0, os.path.join(HERE, "tools"))
    import build_masters
    build_masters.build()


def _add_missing_tables(m):
    """Bring an older rate master up to date, once: the mill rate card tables, then the blend yarns.

    A server keeps its own rate master, which a new version of the code does not replace. The
    rate card tables are added to it here; every other rate, and every edit made in the app,
    stays as it is. A dated copy is kept first (a file beside it, or the earlier version in the database).
    """
    def newest_terms():         # a rate master in use without the terms table (one gone back to before it): the newest kept
        from rules import rate_versions
        return rate_versions.newest_terms(store.get())
    log, card, terms = up_to_date(m, None if store.missing() else newest_terms)
    if log:
        import datetime as dt
        what = "rate card" if card else ("mill sheet terms" if terms else "blend yarns")
        kept = save(m, reason="Brought up to date: " + "; ".join(log), backup=f" before {what} {dt.datetime.now():%Y%m%d-%H%M}")
        print("Rate master brought up to date:", "; ".join(log), "| Backup:", kept)
    return m


def up_to_date(m, terms_from=None):
    """Bring a rate master held in memory up to date, saving nothing: (the changes made, those of the rate card, those of the
    mill sheet terms). Each step is done once, so a second call changes nothing. _add_missing_tables saves what it changed;
    going back to an earlier version (rules/rate_versions.py) keeps the version brought up to date as the one it makes."""
    import mill_sheet
    card = rate_card.apply(m)
    card += cost_table.apply(m)          # GP's cost table (14 Dec 2026): its tables, once (one rate version for the whole change)
    log = card + yarn_seed.apply(m)       # placeholder yarns for poly cotton and linen, added once
    log += blends.apply(m)                # fibre factors and placeholder fibre yarns for blends (blends.py), added once
    log += yarn_seed.yarn_columns(m)      # Yarn prices by month (R1, 14 Dec 2026): Similar names and Dye charge, added once
    # per-mill sheet terms; an older version taken back carries the newest table forward (terms_from: () -> (table, where))
    terms = mill_sheet.apply(m, terms_from() if terms_from is not None and mill_sheet.TERMS_SHEET not in m else None)
    log += terms
    # GP's two method settings (CLAUDE.md section 12): put in the table read, at their defaults, where missing, and never
    # saved on their own (no new rate version, nothing written on a read); an admin's save of Settings keeps them
    method_settings(m)
    return log, card, terms


def workbook(masters):
    """The rate master as the bytes of an Excel workbook."""
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        for name, df in masters.items():
            df.to_excel(xw, sheet_name=name, index=False)
            xw.sheets[name].freeze_panes = "A2"
    return buf.getvalue()


def save(masters, reason="Rate master saved", who="", backup=None, backup_if_absent=False):
    """Save the rate master through the store: a new version, the one before kept as it was (named in what comes back
    when `backup` is asked for). With no PostgreSQL named (the offline scripts, see load()), data/Rate_Master.xlsx that
    comes with the code is written, a dated copy beside it first when `backup` names one; returns the copy's name."""
    if store.missing():
        import shutil
        kept = None
        if backup and os.path.exists(SHIPPED_MASTER):
            copy = SHIPPED_MASTER.replace(".xlsx", f"{backup}.xlsx")
            if not (backup_if_absent and os.path.exists(copy)):
                shutil.copyfile(SHIPPED_MASTER, copy)
                kept = os.path.basename(copy)
        store._write_atomic(SHIPPED_MASTER, workbook(masters))
        return kept
    return store.get().write_rates(workbook(masters), reason=reason, who=who, backup=backup, backup_if_absent=backup_if_absent)


PPI_SETTING, OVERHEAD_SETTING = "PPI is", "Overhead on"      # GP's two method settings (CLAUDE.md section 12)
METHOD_SETTINGS = [
    (PPI_SETTING, engine.PPI_IS[0], "Finished = EPI and PPI are counts of the finished fabric; finishing shrinkage is not used. "
                                    "Greige = the PPI is the loom's: the weft kg and weaving are divided by (1 - finishing shrinkage)"),
    (OVERHEAD_SETTING, engine.OVERHEAD_ON[0], "Base = mill overhead is a share of the base (yarn, dyeing, sizing, weaving, "
                                              "finishing). Base + wastage = a share of the base and the process wastage"),
]
# the PPI is Note as it was written before 12 Dec 2026 (no finishing shrinkage on the warp): shown with the new words in the
# table read (method_settings), nothing written on a read; an admin's next Save of Settings keeps the new words
OLD_PPI_NOTE = ("Finished = EPI and PPI are counts of the finished fabric: finishing shrinkage divides the warp kg only. "
                "Greige = the PPI is the loom's: the weft kg and weaving are divided by it too")
# the rate master table each rate of a costing comes from (rates_used 'table'), by its item
ITEM_TABLE = {"Finishing shrinkage": "Settings", "Reed space": "Reed_Width", "Warp yarn": "Yarn_Rates", "Weft yarn": "Yarn_Rates",
              "Warp yarn dyeing": "Yarn_Dyeing", "Weft yarn dyeing": "Yarn_Dyeing", "Weft dyeing, flat charge": "Weft_Options",
              "Weaving": "Weaving_Types", "Sizing": "Warp_Sizing", "Piece dyeing": "Piece_Dye_Shades", "Printing ground": "Piece_Dye_Shades",
              "Bleaching": "Piece_Dye_Shades", "Dyeing process": "Dye_Process", "Print method": "Print_Methods",
              "Corduroy pile cutting": "Dobby_Charges", "Top beam": "Dobby_Charges", "Finishing": "Finishing_Base",
              "Finish top-up": "Finishing_Rates", "Finish upcharge": "Finishing_Rates", "Warp crimp": "Warp_Crimp",
              "Yarn and process wastage": "Dye_Wastage", "Overhead, margin, process wastage": "Class_Defaults",
              "Mill tier": "Mill_Tier", "Order size": "Order_Slab", "Small-lot upcharge": "Quantity_Terms",
              "Volume discount": "Quantity_Terms", "Fibre wastage add": "Fibre_Factors", "Fibre dyeing add": "Fibre_Factors"}


def has_price(v):
    """A yarn's Rs/kg is there (a number): a yarn with no price yet (D14, 12 Dec 2026) has it blank, read as NaN."""
    try:
        return v is not None and str(v).strip() != "" and float(v) == float(v)
    except (TypeError, ValueError):
        return False


# Rs 1 means no price yet (GP, 14 Dec 2026, R3; replaces D14): a blank Rs/kg is saved as Rs 1 with a Placeholder basis, so every
# costing on it says Ask break-up. A yarn added by a costing (R4) is Rs 1 the same way, its basis saying so.
RS1 = 1.0
RS1_BASIS = "Placeholder: no price yet (Rs 1)"


def is_rs1(rate, basis=None):
    """A Rs 1 placeholder: no price yet (R3, R4). Rs 1/kg means no price yet whatever its Basis says (dec15 P3, GP 15 Dec 2026):
    a file that held the number 1 saved it with a firm basis, and a count match then landed on it. basis is kept for callers."""
    try:
        return abs(float(rate) - RS1) < 1e-9
    except (TypeError, ValueError):
        return False


def priced(row):
    """A yarn with a price a count may be matched to (a PLM count, a mill sheet's count, a blend's fibre, a price scope): a
    number, and not a Rs 1 placeholder (R3): those are picked by name only, as a yarn with no price was (D14)."""
    return has_price(row.get("Rate Rs/kg")) and not is_rs1(row.get("Rate Rs/kg"), row.get("Basis"))


def name_key(v):
    """A yarn name as names are matched (R5): case and spaces ignored."""
    return re.sub(r"\s+", "", str(v or "")).lower()


def similar_names(v):
    """A yarn's Similar names (R5): the names between ';', spaces trimmed, blanks left out."""
    if v is None or (isinstance(v, float) and v != v):
        return []
    return [x for x in (re.sub(r"\s+", " ", p).strip() for p in str(v).split(";")) if x]


def _yarn_names_now(yr):
    out = {}
    sim = yr["Similar names"] if "Similar names" in yr.columns else [None] * len(yr)
    for key, s in zip(yr["Yarn key"], sim):
        out.setdefault(name_key(key), str(key))
    for key, s in zip(yr["Yarn key"], sim):
        for n in similar_names(s):
            out.setdefault(name_key(n), str(key))
    return out


def find_yarn(masters, name):
    """The Yarn key a name finds (R5): the key itself, or a key or Similar name matched ignoring case and spaces; None."""
    if _blank(name):
        return None
    yr = masters["Yarn_Rates"]
    names = _once((yr,), "yarn names", None, lambda: _yarn_names_now(yr))
    keys = _once((yr,), "yarn keys", None, lambda: {str(k) for k in yr["Yarn key"]})
    v = str(name).strip()
    return v if v in keys else names.get(name_key(v))


def name_clashes(yr):
    """R5: each name that would find two yarns: a Similar name that is another yarn's key, or one given to two yarns (case and
    spaces ignored). ["'40MEL' is a Similar name of 40C Mel and of 40S Melange", ...]; [] when none."""
    owner, out = {}, []
    keys = {name_key(k): str(k) for k in yr["Yarn key"]}
    sim = yr["Similar names"] if "Similar names" in yr.columns else [None] * len(yr)
    for key, s in zip(yr["Yarn key"], sim):
        for n in similar_names(s):
            nk, key = name_key(n), str(key)
            if nk in keys and keys[nk] != key:
                out.append(f"'{n}' is the Yarn of {keys[nk]}, so it cannot be a Similar name of {key}")
            elif nk in owner and owner[nk] != key:
                out.append(f"'{n}' is a Similar name of {owner[nk]} and of {key}")
            owner.setdefault(nk, key)
    return list(dict.fromkeys(out))


# R4 (GP, 14 Dec 2026): a warp or weft yarn a costing names that is neither a Yarn key nor a Similar name. Set by
# rules/yarn_prices.py: (name) -> a Yarn_Rates row (dict) to cost it on (Rs 1, a placeholder) and to be added to the list, or
# None when its count cannot be read (the costing then says "not on the list", as before). None here (the engine on its own,
# check_engine.py): refused as before.
AUTO_YARN = None
# R4 fires only inside a real costing run (the cold review, 14 Dec 2026): Create cost's "Add to list", a bulk upload, a file
# checked or its lines added, and the background costing of purchase and PLM lines (rules/brain.py). Everywhere else (a page
# read, Create cost's live figures as the choices are typed, a what-if) a yarn no name finds is refused as before, and
# nothing is added. Off by default; costing_run() switches it on for the code inside it (this thread or task only).
AUTO_ON = contextvars.ContextVar("rightprice_auto_yarns", default=False)


@contextlib.contextmanager
def costing_run():
    """The costings inside it are a real costing run: a warp or weft yarn no name finds is added at Rs 1 (R4, AUTO_YARN)."""
    token = AUTO_ON.set(True)
    try:
        yield
    finally:
        AUTO_ON.reset(token)


def _named_yarns(sel, masters):
    """(sel, masters) with each Warp and Weft yarn named by its Yarn key (a Similar name or another spelling finds it, R5), and
    a yarn no name finds put on a copy of the yarn list for this costing (R4, AUTO_YARN)."""
    out, extra = None, {}
    for side in ("Warp", "Weft"):
        v = sel.get(f"{side} yarn")
        if _blank(v):
            continue
        key = find_yarn(masters, v)
        if key is None and AUTO_YARN is not None and AUTO_ON.get():
            nk = name_key(v)
            row = extra.get(nk) or AUTO_YARN(str(v).strip())
            if row is not None:
                extra[nk] = row
                key = row["Yarn key"]
        if key is not None and key != v:
            out = dict(sel) if out is None else out
            out[f"{side} yarn"] = key
    if extra:
        import copy
        yr = masters["Yarn_Rates"]
        masters = copy.copy(masters)
        masters["Yarn_Rates"] = pd.concat([yr, pd.DataFrame(list(extra.values())).reindex(columns=yr.columns)], ignore_index=True)
    return (sel if out is None else out), masters


def no_price_words(key):
    return f"No price yet for {key}: add its Rs/kg on Market prices › Yarn prices"


def no_price(row, key):
    """Refuse a costing on a yarn with no price yet (D14): nothing is costed on a guessed or zero figure."""
    if not has_price(row["Rate Rs/kg"]):
        raise ValueError(no_price_words(key))


def method_settings(m):
    """GP's two method settings (PPI is, Overhead on) in the Settings table read, at their defaults, where they are missing.
    Their defaults are the method itself, so adding them changes no figure; they are saved only with an admin's own save.
    A PPI is Note word for word the old one (OLD_PPI_NOTE) reads with the new words, the same way: no version, no write."""
    st = m["Settings"]
    if "Note" in st.columns:
        old = (st["Setting"].astype(str) == PPI_SETTING) & (st["Note"].astype(str) == OLD_PPI_NOTE)
        if old.any():
            st = st.copy()
            st.loc[old, "Note"] = METHOD_SETTINGS[0][2]
            m["Settings"] = st
    have = set(st["Setting"].astype(str))
    new = [{"Setting": n, "Value": v, "Note": note} for n, v, note in METHOD_SETTINGS if n not in have]
    if not new:
        return []
    m["Settings"] = pd.concat([st, pd.DataFrame(new)[st.columns]], ignore_index=True)
    return ["Settings: " + ", ".join(r["Setting"] for r in new) + " added at the default"]


# ---------------------------------------------------------------- lookups worked out once per table (track 3, 10 Dec 2026)
# A costing reads the same rows of the same tables again and again (the brain costs thousands of constructions on one rate
# master). Each lookup below is the very pandas expression a costing always used, worked out once per table object and kept:
# a table is never changed in place here (every change copies it and puts the copy in: mill cards, what-if, drafts, saves),
# so a table object kept is the table as it was read. A copy of the masters (dict(m), a mill's card) shares the tables it did
# not change, and their lookups with them. FAST = False works every lookup out again each time, as before (the check
# checks/fast_resolve.py costs both ways and compares every figure).
FAST = True
_MISS = object()
# (what, id of each table) -> (a weak reference to each table, {args: value}); the oldest set dropped first past
# _DERIVED_MAX. Tables are held weakly: a superseded rate master (or a what-if copy) is freed as usual, and its lookups are
# dropped with it (its key is put on _dead when a table goes, and taken out at the next lookup).
_derived = collections.OrderedDict()
_dead = []
_lock = threading.Lock()        # the cache's own steps only; a weakref's callback never takes it
_DERIVED_MAX, _ARGS_MAX = 1024, 50000


def _once(tables, what, args, make):
    """make()'s value for these table objects and args, worked out once and kept while the tables are the same objects.
    The cache's own steps are under _lock (requests and the brain's thread look up at once); make() runs outside it."""
    if not FAST:
        return make()
    k = (what,) + tuple(id(t) for t in tables)
    try:
        with _lock:
            while _dead:
                _derived.pop(_dead.pop(), None)
            hit = _derived.get(k)
            if hit is None or any(w() is not t for w, t in zip(hit[0], tables)):
                gone = lambda _, k=k: _dead.append(k)        # noqa: E731 (a table freed: its lookups go at the next one)
                hit = _derived[k] = (tuple(weakref.ref(t, gone) for t in tables), {})
                while len(_derived) > _DERIVED_MAX:
                    _derived.popitem(last=False)
            else:
                _derived.move_to_end(k)
            got = hit[1].get(args, _MISS)
    except TypeError:               # args that cannot be kept (a list), or a table that cannot be held weakly: worked out each time
        return make()
    if got is _MISS:
        got = make()                # an error is raised each time, never kept
        with _lock:
            if len(hit[1]) >= _ARGS_MAX:
                hit[1].clear()
            hit[1][args] = got
    return got


def forget():
    """Drop every lookup kept (a test that changes a table in place, which the app never does)."""
    with _lock:
        _derived.clear()


def _loc(df, index, key, col=_MISS):
    """df.set_index(index).loc[key] (or .loc[key, col]); index a column, or a tuple of columns for a two-level index."""
    def make():
        ix = _once((df,), "index", index, lambda: df.set_index(list(index) if isinstance(index, tuple) else index))
        return ix.loc[key] if col is _MISS else ix.loc[key, col]
    return _once((df,), "loc", (index, key, col), make)


def _first(hit, cols):
    """The first row's values of these columns of a filtered table (hit[col].iloc[0] each); None when nothing is left."""
    return None if hit.empty else tuple(hit[c].iloc[0] for c in cols)


def setting(masters, name, default=None):
    s = masters["Settings"]

    def make():
        hit = s[s["Setting"] == name]
        return hit["Value"].iloc[0] if len(hit) else _MISS
    got = _once((s,), "setting", name, make)
    return default if got is _MISS else got


_LIST_TABLES = ("Weaving_Uplifts", "Dobby_Charges", "Weaves", "Finishing_Rates", "Yarn_Rates", "Yarn_Dyeing", "Mill_Tier",
                "Order_Slab", "Print_Methods", "Weft_Options", "Quantity_Terms", "Piece_Dye_Shades")


def _lists(masters):
    """lists(masters), kept per table (resolve reads it and never changes it)."""
    return _once(tuple(masters[n] for n in _LIST_TABLES), "lists", None, lambda: _lists_now(masters))


def lists(masters):
    """Allowed values for every drop-down, taken from the rate tables (a copy: the caller may change it)."""
    return {k: list(v) for k, v in _lists(masters).items()}


def _lists_now(masters):
    up = masters["Weaving_Uplifts"]
    dc = masters["Dobby_Charges"]
    return {
        "Route": ROUTES,
        "Weave": masters["Weaves"]["Weave"].tolist(),
        "Pattern": up[up["Type"] == "Pattern"]["Value"].tolist(),
        "Loom type": up[up["Type"] == "Loom type"]["Value"].tolist(),
        "Finish": masters["Finishing_Rates"]["Finish"].tolist(),
        "Yarn": masters["Yarn_Rates"]["Yarn key"].tolist(),
        "Yarn shade": masters["Yarn_Dyeing"]["Shade"].tolist(),
        "Piece shade": [x for x in masters["Piece_Dye_Shades"]["Shade"].tolist() if x != cost_table.SCOUR],
        "Mill tier": masters["Mill_Tier"]["Mill tier"].tolist(),
        "Order size": masters["Order_Slab"]["Order size"].tolist(),
        "Count system": list(engine.COUNT_SYSTEMS),
        "Print method": masters["Print_Methods"]["Print method"].tolist(),
        "Dobby shafts": list(cost_table.SHAFTS),
        "Print ground": list(cost_table.PRINT_GROUNDS),
        "Top beam": dc[dc["Type"] == "Top beam"]["Value"].tolist(),
        "Weft (yarn dyed)": masters["Weft_Options"]["Weft (yarn dyed)"].tolist(),
        "Rate card quantity": masters["Quantity_Terms"]["Quantity band"].tolist(),
    }


def _blank(v):
    return v is None or (isinstance(v, float) and v != v) or str(v).strip() == ""


def _num(v):
    return None if _blank(v) else float(v)


MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def month_of(on):
    """The month a date falls in, as 'YYYY-MM': from a date, a 'YYYY-MM-DD' or a 'YYYY-MM'. ValueError otherwise."""
    if hasattr(on, "year") and hasattr(on, "month"):
        return f"{on.year:04d}-{on.month:02d}"
    s = str(on).strip()[:10]
    hit = re.fullmatch(r"(\d{4})-(\d{2})(?:-(\d{2}))?", s)
    if not hit or not 1 <= int(hit.group(2)) <= 12:
        raise ValueError(f"'{on}' is not a date (give YYYY-MM-DD or YYYY-MM)")
    return f"{hit.group(1)}-{hit.group(2)}"


def month_label(month):
    """'2026-09' -> 'Sep 2026'."""
    return f"{MONTH_NAMES[int(month[5:7]) - 1]} {month[:4]}"


def _dated_note(month, yarns):
    """What a costing on a date says about each yarn it used: the dated rate, a typed price, or today's rate."""
    notes, seen = [], set()
    for y in yarns:
        if y["yarn"] in seen:
            continue
        seen.add(y["yarn"])
        if y.get("typed"):
            notes.append(f"{y['yarn']}: a typed price (Rs {y['rate']:g}) is used, not a dated rate")
        elif y["dated"]:
            notes.append(f"{y['yarn']}: the dated rate for {month_label(month)} is used (Rs {y['rate']:g}; today's is Rs {y['today']:g})"
                         + (": a placeholder, entered with no source" if y.get("placeholder") else ""))
        else:
            notes.append(f"No dated rate for {y['yarn']} in {month_label(month)}: today's rate used (Rs {y['today']:g})")
    return notes


# Stage 6 (GP, 29 Nov 2026: "should cost to be linked to setting selection"): today's yarn rate follows the scope chosen
# for the yarn's fibre where that scope holds a price in rupees a kilo (our mills' prices, a price site's), else the rate
# master's. Set by rules/common.py to rules.yarn_data.today_rates: () -> {yarn key: {'rate', 'basis'}}. None (the engine
# on its own, check_engine.py): the rate master's rates, as before. The rate master itself is never changed by it.
TODAY_YARN = None


def resolve(sel, masters, on=None, dated=None):
    """Turn drop-down choices into numeric engine inputs.

    Returns (inputs, rates_used). rates_used is a list of
    {item, choice, value, unit, basis} so every number can be traced.
    Raises ValueError naming the first choice that is not on a list.

    on: a date (stage 5). Without it nothing changes: every rate is the rate master's, today's. With it, each yarn rate
    is the dated rate of that month (dated: {yarn key: {'YYYY-MM': {'rate', 'basis'}}}, read from the store when not
    given), and where there is none, today's rate, said per yarn in inputs['rates_of'] (cost() moves it to the result).
    Only yarn rates are dated; every other rate is today's.
    """
    sel = cost_table.shades_on_table(sel)            # an old shade word (Heavy dark, Bleaching) costs as its new name
    sel, masters = _named_yarns(sel, masters)        # R4, R5 (14 Dec 2026): a Similar name finds its yarn; a yarn no name finds, added
    L = _lists(masters)
    used = []
    month = None if on is None else month_of(on)
    if month is not None and dated is None:
        import data_dated
        dated = data_dated.table()
    dated_yarns = []

    def pick(field, allowed, default=None):
        v = sel.get(field)
        if _blank(v):
            if default is None:
                raise ValueError(f"'{field}' is required")
            return default
        v = str(v).strip()
        if v not in allowed:
            raise ValueError(f"'{field}' value '{v}' is not on the list")
        return v

    def note(item, choice, value, unit, basis, table=None):
        # table: the rate master table the rate came from (ITEM_TABLE by item when not given); a typed figure is none
        table = "Typed in the costing" if str(basis).startswith("Typed override") else (table or ITEM_TABLE.get(item, ""))
        used.append({"Item": item, "Choice": choice, "Value": value, "Unit": unit, "Basis": basis,
                     "table": table, "placeholder": str(basis).startswith("Placeholder")})

    route = pick("Route", L["Route"])
    weave = pick("Weave", L["Weave"])
    finish = pick("Finish", L["Finish"], "Normal")
    pick("Pattern", L["Pattern"], "Solid")          # a stripe pattern takes the YD stripe weaving (cost_table.is_stripe)
    pick("Loom type", L["Loom type"], L["Loom type"][0])         # a list only: loom uplifts are no longer read (cost table, 14 Dec 2026)
    tier = pick("Mill tier", L["Mill tier"], L["Mill tier"][0])
    slab = pick("Order size", L["Order size"], L["Order size"][0])
    yd = route == "Yarn Dyed"
    warp_shade = pick("Warp yarn dyeing", L["Yarn shade"], "Medium" if yd else "Undyed")
    weft_shade = pick("Weft yarn dyeing", L["Yarn shade"], "Medium" if yd else "Undyed")
    piece_shade = pick("Piece shade", L["Piece shade"], "Medium")
    printed = route == "Printed"
    # a print is always Rs a metre on top of the ground (T11): Normal when no method is said; on another route only when chosen
    method_typed = sel.get("Print method")
    method_typed = None if _blank(method_typed) or str(method_typed).strip() == rate_card.NO_PRINT_METHOD else str(method_typed).strip()
    if method_typed is not None and method_typed not in L["Print method"]:
        raise ValueError(f"'Print method' value '{method_typed}' is not on the list")
    method = method_typed or (cost_table.PRINT_DEFAULT if printed else None)
    ground = pick("Print ground", L["Print ground"], cost_table.PRINT_GROUNDS[0])
    shafts = pick("Dobby shafts", L["Dobby shafts"], L["Dobby shafts"][0])
    beam = pick("Top beam", L["Top beam"], L["Top beam"][0])
    weft_opt = pick("Weft (yarn dyed)", L["Weft (yarn dyed)"], L["Weft (yarn dyed)"][0])
    qband = pick("Rate card quantity", L["Rate card quantity"], rate_card.NO_QTY)
    labels = {}

    wv = masters["Weaves"]
    group = _once((wv,), "group", weave, lambda: wv.set_index("Weave")["Weave group"][weave])
    # the weave's type on the cost table (GP's Q1/Q2, 14 Dec 2026): its Weave group; a dobby of 9 shafts or more moves up a line
    wtype, type_words = cost_table.type_of(weave, group)
    if shafts != L["Dobby shafts"][0] and wtype not in cost_table.DOBBY_TYPES:
        raise ValueError(f"'Dobby shafts' applies to dobby weaves only; leave it blank for {weave}")
    if beam != L["Top beam"][0] and wtype not in cost_table.DOBBY_TYPES:
        raise ValueError(f"'Top beam' applies to dobby weaves only; leave it blank for {weave}")
    shaft_words = f" (Dobby shafts {shafts})" if shafts != L["Dobby shafts"][0] else ""
    if shaft_words and wtype == cost_table.SATIN:
        if str(weave).strip() in cost_table.SATIN_NAMES:        # a satin / sateen keeps its line: only a dobby moves up
            shaft_words = f" (Dobby shafts {shafts}: a satin or sateen keeps this line; only a dobby moves to {cost_table.DOBBY9})"
        else:
            wtype = cost_table.DOBBY9
    stripe = yd and cost_table.is_stripe(sel)
    inp = {"k": float(setting(masters, "Yarn weight constant K", engine.K_DEFAULT)),
           "shrinkage": float(setting(masters, "Finishing shrinkage", 0.04)),
           "weft_method": str(setting(masters, "Weft method", "Corrected")),
           # GP's method (CLAUDE.md section 12): two settings, each refused when it is not one of its choices
           "ppi_is": setting(masters, PPI_SETTING, engine.PPI_IS[0]),
           "overhead_on": setting(masters, OVERHEAD_SETTING, engine.OVERHEAD_ON[0])}
    inp["ppi_is"] = engine.PPI_IS[1] if engine.ppi_greige(inp["ppi_is"]) else engine.PPI_IS[0]
    inp["overhead_on"] = engine.OVERHEAD_ON[1] if engine.overhead_with_wastage(inp["overhead_on"]) else engine.OVERHEAD_ON[0]
    # where each constant of the costing came from: the table and its row (engine.compute's 'constants')
    sources = {"k": "Settings: Yarn weight constant K", "shrinkage": "Settings: Finishing shrinkage (used only when PPI is Greige)",
               "ppi_is": f"Settings: {PPI_SETTING}", "overhead_on": f"Settings: {OVERHEAD_SETTING}"}
    # each rate's table, row and column, for a mill cost sheet's drafts (costsheet.py): {input key: (table, {column: row key}, column)}
    lookups = {}
    if engine.ppi_greige(inp["ppi_is"]):    # not on the warp (GP, 12 Dec 2026): only the Greige PPI uses it
        note("Finishing shrinkage", "Setting", inp["shrinkage"], "share", "Settings")

    for f in ("EPI", "PPI", "Finished width (in)"):
        if _num(sel.get(f)) is None or _num(sel.get(f)) <= 0:
            raise ValueError(f"'{f}' must be a number above zero")
    inp["epi"], inp["ppi"] = _num(sel["EPI"]), _num(sel["PPI"])
    inp["width_in"] = _num(sel["Finished width (in)"])
    yarn_of = {}
    # Yarn
    ytab = masters["Yarn_Rates"]
    yr = _once((ytab,), "index", "Yarn key", lambda: ytab.set_index("Yarn key"))
    scoped = TODAY_YARN() if TODAY_YARN is not None else {}
    system = pick("Count system", L["Count system"], L["Count system"][0])
    blend = blends.of_sel(sel)          # a blend (blends.py) costs its sides there; None: a cotton costing, exactly as before
    fibres = blends.resolve_sides(sel, blend, L, yr, system, scoped, dated, month, dated_yarns, inp, note, masters) if blend else None
    for side in (("Warp", "Weft") if blend is None else ()):
        key = pick(f"{side} yarn", L["Yarn"])
        row = _loc(ytab, "Yarn key", key)
        rate = _num(sel.get(f"{side} yarn price override"))
        basis = "Typed override"
        if rate is None:
            no_price(row, key)      # a yarn with no price yet: Not costed, unless an override is typed (D14, K13)
            rate, basis = float(row["Rate Rs/kg"]), f"{row['Basis']}, {row['Rate date']}"
            if is_rs1(rate) and not str(row["Basis"]).startswith("Placeholder"):
                basis = f"{RS1_BASIS}, {row['Basis']}"      # dec15 P3: a Rs 1 saved with a firm basis is still no price yet
            hit = scoped.get(key)
            # today's rate from the scope chosen for the yarn's fibre (stage 6), on the rate master as it is: a copy whose
            # rate for this yarn was changed (a what-if, a mill cost sheet's draft) is costed on its own figure
            if hit and abs(rate - float(hit["master_rate"])) < 1e-9:
                if hit.get("rate") is not None:
                    rate, basis = float(hit["rate"]), hit["basis"]
                else:
                    basis = f"{basis}; {hit['note']}"
            today_rate = rate
            if month is not None:           # a costing on a date: the dated rate of that month, where there is one
                hit = (dated.get(key) or {}).get(month)
                if hit is not None:
                    # rule 4: a dated rate with no data behind it stays a Placeholder, so the brief, the list's placeholder
                    # column and every verdict treat it as today's placeholder was treated
                    rate = float(hit["rate"])
                    basis = (f"Placeholder: dated rate for {month_label(month)} with no source ({hit['basis']})"
                             if str(hit["basis"]).startswith("Placeholder") else f"Dated rate for {month_label(month)}: {hit['basis']}")
                dated_yarns.append({"side": side, "yarn": key, "dated": hit is not None, "rate": rate, "today": today_rate,
                                    "placeholder": basis.startswith("Placeholder")})
        elif month is not None:
            dated_yarns.append({"side": side, "yarn": key, "dated": False, "typed": True, "rate": rate})
        count = _num(sel.get(f"{side} count override (Ne)")) or float(row["Count Ne (resultant)"])
        typed = _num(sel.get(f"{side} count"))      # a count typed in the chosen system takes the place of the yarn's own
        label = f"{key} (Ne {count:g})"
        if typed is not None:
            if typed <= 0:
                raise ValueError(f"'{side} count' must be a number above zero")
            count = engine.to_ne(typed, system)
            label = f"{key}, count typed as {typed:g} {system} = Ne {count:.2f}"
        inp[f"{side.lower()}_rate"], inp[f"{side.lower()}_ne"] = rate, count
        note(f"{side} yarn", label, rate, "Rs/kg", basis)
        yarn_of[side.lower()] = (key, row)


    # Reed width (T3, M2): a typed reed space wins; else the finished width x (reed / finished) of the Reed_Width row for the
    # fabric's stretch (elastane in its content) and product (bottom / chino / trouser, else shirting), nearest by width
    stretchy = bool(blend and blend.get("Elastane", 0) > 0)
    reed = _num(sel.get("Reed space (in)"))
    if reed is None:
        rw = masters["Reed_Width"]
        kind = cost_table.STRETCH if stretchy else cost_table.NON_STRETCH
        rows = rw[rw["Fabric"].astype(str) == kind]
        bottom = cost_table.is_bottom(sel)
        col = "Bottom (in)" if bottom else "Shirting (in)"
        if rows.empty:          # no row for this fabric: the Reed space factor setting, the fallback (said in the working)
            factor = float(setting(masters, "Reed space factor", 1.155))
            reed = inp["width_in"] * factor
            note("Reed space", f"width x {factor} (no {kind} row on Reed width)", round(reed, 2), "inch", "Settings", table="Settings")
            sources["reed_space_factor"] = f"Settings: Reed space factor (no {kind} row on Reed width)"
        else:
            r = rows.iloc[(rows["Finished (in)"].astype(float) - inp["width_in"]).abs().argsort().iloc[0]]
            ratio = float(r[col]) / float(r["Finished (in)"])
            reed = inp["width_in"] * ratio
            words = f"{kind}, {'bottom' if bottom else 'shirting'}: {float(r['Finished (in)']):g} -> {float(r[col]):g} in"
            note("Reed space", f"{words}, width x {ratio:.4f}", round(reed, 2), "inch", r["Basis"])
            sources["reed_space"] = f"Reed_Width: {words}"
    inp["reed_in"] = reed

    # Warp crimp (T1, M1): the weave's crimp line; Bi-stretch when warp and weft both carry elastane
    bi = stretchy and str(sel.get("Stretch side") or "").strip().capitalize() == "Both"
    line = cost_table.CRIMP_STRETCH if bi else (str(wv.set_index("Weave")["Crimp line"].get(weave, "") or "").strip()
                                                 if "Crimp line" in wv.columns else "")
    if line not in cost_table.CRIMP_LINES:
        line = cost_table.crimp_line(weave, wtype)
    wc = masters["Warp_Crimp"]
    crow = _loc(wc, "Crimp line", line)
    inp["warp_crimp"] = float(crow["Warp crimp"])
    note("Warp crimp", line, inp["warp_crimp"], "share", crow["Basis"])
    sources["warp_crimp"] = f"Warp_Crimp: {line}"

    # Yarn and process wastage (T2, M1): by dye type
    dt = cost_table.DYE_TYPES[route]
    wrow = _loc(masters["Dye_Wastage"], "Dye type", dt)
    inp["warp_wastage"], inp["weft_wastage"] = float(wrow["Warp wastage"]), float(wrow["Weft wastage"])
    note("Yarn and process wastage", dt, f"warp {inp['warp_wastage']:.1%}, weft {inp['weft_wastage']:.1%}", "", wrow["Basis"])
    sources["warp_wastage"] = sources["weft_wastage"] = f"Dye_Wastage: {dt}"

    # Yarn dyeing (T8, T8a, D4): each side's shade on its dyed share, the rest scouring / bleaching; a side 0% dyed takes none;
    # a yarn whose Dye charge is "Dyed yarn" (indigo, melange, grindle) none at all. YD checks: both sides dyed (100 / 100); a
    # YD stripe: the warp (100 / 0) unless its dyed % say otherwise.
    ydt = masters["Yarn_Dyeing"]
    scour = float(_loc(ydt, "Shade", cost_table.SCOUR, "Rs per kg yarn")) if cost_table.SCOUR in L["Yarn shade"] else 0.0
    for side, shade in (("warp", warp_shade), ("weft", weft_shade)):
        Side = side.capitalize()
        p = _num(sel.get(f"{Side} dyed %"))
        if p is None:
            p = 0.0 if (stripe and side == "weft") else 100.0
        if not 0 <= p <= 100:
            raise ValueError(f"'{Side} dyed %' is a share from 0 to 100")
        rate_shade = float(_loc(ydt, "Shade", shade, "Rs per kg yarn"))
        key, yrow = yarn_of.get(side, (None, None))
        dyed_yarn = yrow is not None and str(yrow.get("Dye charge") or "").strip().lower() == "dyed yarn"
        if dyed_yarn:
            inp[f"{side}_dye"] = 0.0
            note(f"{Side} yarn dyeing", f"{key}: a dyed yarn (its Dye charge on Yarn prices), no yarn dyeing", 0.0, "Rs/kg", "Yarn prices", table="Yarn_Rates")
            continue
        if p <= 0 or shade == "Undyed":
            inp[f"{side}_dye"] = 0.0
            words = "Undyed" if shade == "Undyed" else f"{shade} on 0% of the {side}: not dyed"
        elif p >= 100 or shade == cost_table.SCOUR:
            inp[f"{side}_dye"] = rate_shade
            words = shade
        else:
            inp[f"{side}_dye"] = p / 100 * rate_shade + (1 - p / 100) * scour
            words = f"{shade} on {p:g}% ({rate_shade:g}), {cost_table.SCOUR.lower()} on {100 - p:g}% ({scour:g})"
        note(f"{Side} yarn dyeing", words, round(inp[f"{side}_dye"], 4), "Rs/kg", _loc(ydt, "Shade", shade, "Basis"))
        lookups[f"{side}_dye"] = ("Yarn_Dyeing", {"Shade": shade}, "Rs per kg yarn")
    if yd:      # dyed or undyed weft; anything but 'Dyed' takes the Rs per kg weft dyeing away
        wo = _loc(masters["Weft_Options"], "Weft (yarn dyed)", weft_opt)
        if str(wo["Rs per kg weft dyeing applies"]).strip().lower() != "yes":
            inp["weft_dye"] = 0.0
            used.pop()
            labels["weft_dye"] = f"{weft_opt}: no Rs per kg weft dyeing"
            note("Weft yarn dyeing", weft_opt, 0.0, "Rs/kg", wo["Basis"], table="Weft_Options")
        inp["weft_dye_per_m"] = float(wo["Rs per metre"])
        if inp["weft_dye_per_m"]:
            labels["weft_dye_per_m"] = weft_opt
            note("Weft dyeing, flat charge", weft_opt, inp["weft_dye_per_m"], "Rs/m", wo["Basis"])

    # Weaving (T4, M3): the weave type's line, Greige (every route but Yarn Dyed), YD stripe or YD checks; no uplifts
    col = cost_table.GREIGE if not yd else (cost_table.YD_STRIPE if stripe else cost_table.YD_CHECKS)
    line_of = cost_table.SATIN if wtype == cost_table.CORDUROY else wtype
    wt = masters["Weaving_Types"]
    hit = _once((wt,), "weaving", (line_of, col),
                lambda: _first(wt[wt["Weave type"] == line_of], (col, "Basis")))
    if hit is None:
        raise ValueError(f"No weaving rate for {line_of}")
    rate = _num(sel.get("Weaving rate override (Rs/pick)"))
    basis = "Typed override"
    if rate is None:
        rate, basis = float(hit[0]), hit[1]
    inp["weaving_rate"] = rate
    lookups["weaving_rate"] = ("Weaving_Types", {"Weave type": line_of}, col)
    extra = f"; {type_words}" if type_words else ""
    note("Weaving", f"{weave}: {line_of}, {col}, {rate * 100:g} paise" + shaft_words + extra,
         rate, "Rs/pick", basis)

    # Warping and sizing (T7, M4): greige or yarn dyed, the warp's single count up to or above 30s, single or 2 ply
    # A warp yarn mix of two or more yarns (GP, 14 Dec 2026): the yarn with the largest share (the first on a tie) sets the band
    # and the ply by its own single count; the warp's yarn, price and count stay the warp yarn's
    lead = cost_table.warp_mix_lead(cost_table.read_warp_mix(sel.get(cost_table.WARP_MIX), sel.get("Blend")))
    ply = 1
    wkey, wrow_y = yarn_of.get("warp", (None, None))
    if lead is not None:
        ply, single = lead["plies"], lead["single"]
    else:
        if wrow_y is not None:
            got = blends.read_count(wrow_y.get("Count")) or blends.read_count(wkey)
            ply = int(got.get("plies") or 1) if got else 1
        elif blend is not None:
            ply = 2 if str(sel.get("Warp yarn ply") or "").strip().lower() in ("yes", "true", "1") else 1
        single = inp["warp_ne"] * ply
    band = cost_table.UP_TO_30 if single <= 30.05 else cost_table.ABOVE_30
    fabric = cost_table.YD_FABRIC if yd else cost_table.GREIGE_FABRIC
    pcol = cost_table.SINGLE_PLY if ply < 2 else cost_table.TWO_PLY
    szrow = _loc(masters["Warp_Sizing"], ("Fabric", "Warp count"), (fabric, band))
    inp["sizing_rate"] = float(szrow[pcol])
    lookups["sizing_rate"] = ("Warp_Sizing", {"Fabric": fabric, "Warp count": band}, pcol)
    by = f"; set by the warp mix's largest share, {lead['yarn']} {lead['share']:g}%" if lead is not None else ""
    note("Sizing", f"{fabric}, {band.lower()} (single Ne {single:g}), {pcol.lower()}{by}", inp["sizing_rate"], "Rs/kg warp", szrow["Basis"])

    # Piece dyeing (T9, T10, M5): the shade's row, the column the content's dyeing process names. Piece Dyed: its shade; RFD /
    # bleached: scouring / bleaching; Printed: the ground's (white: scouring / bleaching; dyed: its shade). Yarn Dyed: none.
    inp["piece_dye_rate"] = 0.0
    process = None
    if not yd:
        prow_key = cost_table.process_row(blend)
        dp = masters["Dye_Process"]
        if prow_key is not None and (dp["Fibres"] == prow_key).any():
            process = str(_loc(dp, "Fibres", prow_key, "Process")).strip()
            note("Dyeing process", prow_key, process, "", _loc(dp, "Fibres", prow_key, "Basis"))
        else:
            process = cost_table.PROCESSES[0]
            note("Dyeing process", "no row of Dyeing process by fibre fits this content: Single", process, "", "Placeholder: no row fits")
        if process not in cost_table.PROCESSES:
            raise ValueError(f"Dyeing process by fibre: '{process}' is not one of {', '.join(cost_table.PROCESSES)}")
        if route == "Piece Dyed":
            shade, item = piece_shade, "Piece dyeing"
        elif printed:
            shade, item = (piece_shade if ground == "Dyed" else cost_table.SCOUR), "Printing ground"
        else:
            shade, item = cost_table.SCOUR, "Bleaching"
        pds = masters["Piece_Dye_Shades"]
        inp["piece_dye_rate"] = float(_loc(pds, "Shade", shade, process))
        lookups["piece_dye_rate"] = ("Piece_Dye_Shades", {"Shade": shade}, process)
        labels["piece_dye_name"] = item
        note(item, f"{shade}, {process}" + (f" ({ground.lower()} ground)" if printed else ""), inp["piece_dye_rate"], "Rs/kg greige",
             _loc(pds, "Shade", shade, "Basis"))

    # Printing (T11, M6): Rs a metre on top of the ground's charge
    inp["print_per_m"] = 0.0
    if method is not None:
        pm = _loc(masters["Print_Methods"], "Print method", method)
        inp["print_per_m"] = float(pm["Rs per metre"])
        labels["print_per_m"] = method
        note("Print method", method, inp["print_per_m"], "Rs/m", pm["Basis"])

    # Corduroy pile cutting and top beam, Rs a metre (T6): pile cutting on every corduroy; blank = no figure yet (a placeholder)
    dch = masters["Dobby_Charges"]
    inp["dobby_shaft_per_m"] = 0.0
    if wtype == cost_table.CORDUROY:
        prow = _loc(dch, ("Type", "Value"), cost_table.PILE)
        v = _num(prow["Rs per metre"])
        inp["dobby_shaft_per_m"] = v or 0.0
        labels["dobby_shaft_per_m"] = "Corduroy" if v is not None else "Corduroy: no figure yet (0 used)"
        pb = str(prow["Basis"])
        note("Corduroy pile cutting", "Corduroy", inp["dobby_shaft_per_m"], "Rs/m",
             pb if v is not None or pb.startswith("Placeholder") else f"Placeholder: no figure yet ({pb})")
    inp["top_beam_per_m"] = float(_loc(dch, ("Type", "Value"), ("Top beam", beam), "Rs per metre"))
    if beam != L["Top beam"][0]:
        labels["top_beam_per_m"] = beam
        note("Top beam", beam, inp["top_beam_per_m"], "Rs/m", _loc(dch, ("Type", "Value"), ("Top beam", beam), "Basis"))

    # Overhead, margin, process wastage (T14): Class_Defaults by weave type and route (its rows moved onto the weave types, GP,
    # 14 Dec 2026: the type the costing is on, a dobby of 9 shafts or more on Dobby above 8 shafts); falls to its Default row
    cd = masters["Class_Defaults"]

    def class_row():
        hit = cd[(cd["Weave group"] == wtype) & (cd["Route"] == route)]
        if hit.empty:
            hit = cd[cd["Weave group"] == cost_table.CLASS_DEFAULT]
        return hit.iloc[0]
    row = _once((cd,), "class", (wtype, route), class_row)
    lookups["class_key"] = (wtype, route)          # the row a costsheet draft of these figures goes to (costsheet._class_target)
    label = f"{row['Weave group']} / {row['Route']}"
    inp["weft_crimp"] = float(row["Weft crimp (old method only)"])
    for key, colname in (("process_wastage", "Process wastage"), ("overhead", "Overhead"), ("margin", "Margin")):
        inp[key] = float(row[colname])
    note("Overhead, margin, process wastage", label,
         f"wastage {inp['process_wastage']:.1%}, overhead {inp['overhead']:.1%}, margin {inp['margin']:.1%}",
         "", row["Basis"])
    cd_src = f"Class_Defaults: {row['Weave group']}, {row['Route']}"
    sources.update({key: cd_src for key in ("weft_crimp", "process_wastage", "overhead", "margin")})
    lookups.update({key: ("Class_Defaults", {"Weave group": row["Weave group"], "Route": row["Route"]}, colname)
                    for key, colname in (("process_wastage", "Process wastage"), ("overhead", "Overhead"), ("margin", "Margin"))})

    if blend is not None:       # the fibres' process factors (Fibre_Factors), weighted by the blend
        was = (inp["warp_wastage"], inp["weft_wastage"])
        blends.add_process(masters, blend, fibres, inp, note, route == "Piece Dyed" or printed, None if yd else process)
        for key, w in zip(("warp_wastage", "weft_wastage"), was):
            if abs(inp[key] - w) > 1e-12:
                sources[key] = f"Dye_Wastage: {dt} + Fibre_Factors: {fibres['blend']} (wastage add)"

    # Finishing (T12, T13, M6): the band of the costing's own finished GSM (worked out first: the engine's weight, which no
    # rate moves), without or with mercerising, plus the finish's top-up Rs/kg; the finish's Rs a metre stays after margin
    gsm = engine.compute(dict(inp))["gsm"]
    fb = masters["Finishing_Base"]
    bands = _once((fb,), "bands", None, lambda: sorted(((cost_table.gsm_upper(g), i) for i, g in enumerate(fb["GSM"])),
                                                       key=lambda x: (x[0] is None, x[0] or 0)))
    pos = next((i for up, i in bands if up is None or gsm <= up), bands[-1][1])
    brow = fb.iloc[pos]
    merc = cost_table.is_merc(finish)
    mcol = cost_table.WITH_MERC if merc else cost_table.WITHOUT_MERC
    fr = masters["Finishing_Rates"]
    top = _num(_loc(fr, "Finish", finish).get(cost_table.TOP_UP)) or 0.0
    inp["finishing_rate"] = float(brow[mcol]) + top
    lookups["finishing_rate"] = ("Finishing_Base", {"Weight": brow["Weight"]}, mcol, top)
    note("Finishing", f"{brow['Weight']} (GSM {gsm:.0f}), {'with' if merc else 'without'} mercerising, {float(brow[mcol]):g}"
         + (f" + top-up {top:g}" if top else ""), inp["finishing_rate"], "Rs/kg greige", brow["Basis"])
    if top:
        note("Finish top-up", finish, top, "Rs/kg greige", _loc(fr, "Finish", finish, "Basis"))
    inp["finish_upcharge_per_m"] = _num(_loc(fr, "Finish", finish).get(rate_card.FIN_UP)) or 0.0
    if inp["finish_upcharge_per_m"]:
        labels["finish_upcharge_per_m"] = finish
        note("Finish upcharge", finish, inp["finish_upcharge_per_m"], "Rs/m", _loc(fr, "Finish", finish, "Basis"))
    # Mill tier and order size
    mt = _loc(masters["Mill_Tier"], "Mill tier", tier)
    sl = _loc(masters["Order_Slab"], "Order size", slab)
    # Quantity: a rate card band and the order size slab price the same thing, so by default only
    # one is charged. See rate_card.QTY_SETTING.
    slab_pts = float(sl["Overhead add (points)"])
    stack = str(setting(masters, rate_card.QTY_SETTING, "Replaced")).strip().lower() == "added"
    slab_used = qband == rate_card.NO_QTY or stack
    oh_add = float(mt["Overhead add (points)"])
    m_add = float(mt["Margin add (points)"])
    inp["overhead"] += oh_add / 100
    # the order size slab's points are on the conversion lines only, never on yarn (GP, 3 Dec 2026)
    inp["small_lot_oh"] = (slab_pts if slab_used else 0.0) / 100
    labels["small_lot_oh"] = slab if slab_used and slab_pts else "None"

    inp["margin"] += m_add / 100
    if oh_add:
        sources["overhead"] = f"{cd_src} + Mill_Tier: {tier} (+{oh_add:g} points)"
    if m_add:
        sources["margin"] = f"{cd_src} + Mill_Tier: {tier} (+{m_add:g} points)"
    if inp["small_lot_oh"]:
        sources["small_lot_oh"] = f"Order_Slab: {slab}"
    note("Mill tier", tier, f"overhead +{float(mt['Overhead add (points)']):g}, margin +{m_add:g}", "points", mt["Basis"])
    if slab_used:
        note("Order size", slab, f"overhead +{slab_pts:g} on conversion (not yarn)", "points", sl["Basis"])
    else:
        note("Order size", slab, "not applied: the rate card quantity band is used instead", "", "Settings")
    if qband != rate_card.NO_QTY:
        qt = _loc(masters["Quantity_Terms"], "Quantity band", qband)
        pct, disc = float(qt["Small-lot upcharge %"]), float(qt["Volume discount Rs per metre"])
        if pct and not yd:
            raise ValueError(f"'Rate card quantity' {qband}: the rate card has small-lot terms for yarn dyed "
                             "fabrics only. Leave it blank and use 'Order size'")
        counts = _once((ytab,), "counts", None, lambda: ytab.set_index("Yarn key")["Count"].astype(str).str.strip().str.lower())
        if disc and all(str(sel.get(f"{s} yarn") or "").strip() in counts.index and counts[str(sel[f"{s} yarn"]).strip()] == "40s"
                        for s in ("Warp", "Weft")):
            disc = 0.0      # the card: volume discount is not applicable for 40s quality
            labels["volume_discount_per_m"] = f"{qband}: no discount for 40s quality"
            note("Volume discount", qband, 0.0, "Rs/m", f"{qt['Basis']}: not applicable for 40s quality")
        inp["small_lot_pct"], inp["volume_discount_per_m"] = pct / 100, disc
        labels["small_lot_pct"] = qband if pct else f"{qband}: none"
        labels.setdefault("volume_discount_per_m", qband if disc else f"{qband}: none")
        if pct:
            note("Small-lot upcharge", qband, pct, "% of conversion (not yarn)", qt["Basis"])
        if disc:
            note("Volume discount", qband, disc, "Rs/m", qt["Basis"])
    inp["labels"] = labels
    inp["sources"] = sources
    inp["lookups"] = lookups          # for costsheet.py's drafts only: cost() takes it off before the arithmetic

    inp["extra_per_m"] = _num(sel.get("Extra charge (Rs/m)")) or 0.0
    if fibres is not None:
        inp["fibres"] = fibres
    if month is not None:
        used_dated = any(y["dated"] for y in dated_yarns)
        inp["rates_of"] = {"month": month, "label": month_label(month), "dated": used_dated, "yarns": dated_yarns,
                           "notes": _dated_note(month, dated_yarns),
                           "text": (f"Yarn on the dated rates of {month_label(month)} where there is one" if used_dated else
                                    f"The rates of {month_label(month)} were asked for: there is no dated rate for its yarn in that month, "
                                    "so today's yarn rates are used") + "; every other rate is today's"}
    return inp, used


def cost(sel, masters, on=None, dated=None):
    """One fabric costed. on: a date, to cost the yarn on the dated rates of its month (see resolve); the result then
    says in 'rates_of' which month's rates it used, yarn by yarn. Without on, today's rates, exactly as before."""
    inp, used = resolve(sel, masters, on=on, dated=dated)
    rates_of = inp.pop("rates_of", None)
    fibres = inp.pop("fibres", None)
    inp.pop("lookups", None)
    res = engine.compute(inp)
    if fibres is not None:      # a blend: its fibres, each on a confirmed rate or not (blends.fibres_summary)
        res["fibres"] = dict(fibres, summary=blends.fibres_summary(fibres))
    if rates_of is not None:
        res["rates_of"] = rates_of
    res["rates_used"] = used
    res["inputs"] = inp
    # which rates (IA v3 F5): a mill's card (rules/mill_cards.py gives a CardMasters) or Standard rates, said in the answer
    res["rates_card"] = getattr(masters, "card_label", STANDARD_RATES)
    quote = _num(sel.get("Quoted price (Rs/m)"))
    quote = quote if quote and quote > 0 else None      # a quote of zero or less is no quote
    res["quote"] = quote
    res["gap"] = None if quote is None else quote - res["total_per_m"]
    res["gap_pct"] = None if quote is None else quote / res["total_per_m"] - 1
    res["placeholders"] = [u["Item"] for u in used if str(u["Basis"]).startswith("Placeholder")]
    return res


# ---------------------------------------------------------------- upload template
TEMPLATE_COLUMNS = [  # (column, list name or None, required)
    ("Fabric code", None, True), ("Description", None, False), ("Supplier", None, False),
    ("Route", "Route", True), ("Weave", "Weave", True), ("Pattern", "Pattern", False),
    ("Finish", "Finish", False), ("Warp yarn", "Yarn", True), ("Weft yarn", "Yarn", True),
    ("Count system", "Count system", False), ("Warp count", None, False), ("Weft count", None, False), ("Warp yarn mix", None, False),
    ("Warp yarn dyeing", "Yarn shade", False), ("Weft yarn dyeing", "Yarn shade", False),
    ("Warp dyed %", None, False), ("Weft dyed %", None, False),
    ("Piece shade", "Piece shade", False), ("EPI", None, True), ("PPI", None, True),
    ("Finished width (in)", None, True), ("Reed space (in)", None, False),
    ("Loom type", "Loom type", False), ("Mill tier", "Mill tier", False), ("Order size", "Order size", False),
    ("Print method", "Print method", False), ("Print ground", "Print ground", False), ("Dobby shafts", "Dobby shafts", False), ("Top beam", "Top beam", False),
    ("Weft (yarn dyed)", "Weft (yarn dyed)", False), ("Rate card quantity", "Rate card quantity", False),
    ("Quoted price (Rs/m)", None, False), ("Warp yarn price override", None, False),
    ("Weft yarn price override", None, False), ("Weaving rate override (Rs/pick)", None, False),
    ("Extra charge (Rs/m)", None, False),
]
EXAMPLE_ROW = {"Fabric code": "Qlty-1", "Description": "100% Cotton 40x40 / 132x84 Dobby YD shirting",
               "Route": "Yarn Dyed", "Weave": "Dobby", "Pattern": "Check", "Finish": "Normal",
               "Warp yarn": "Cotton 40S", "Weft yarn": "Cotton 40S", "Warp yarn dyeing": "Medium",
               "Weft yarn dyeing": "Medium", "EPI": 132, "PPI": 84, "Finished width (in)": 58,
               "Reed space (in)": 67}

# the template's example row: Qlty-1 with a made-up supplier, so the example passes Bulk upload as it is (a line needs a
# Supplier: GP's Dec 11 job, part I; 12 Dec 2026). EXAMPLE_ROW itself (Create cost, the checks) stays as it was.
TEMPLATE_EXAMPLE = dict(EXAMPLE_ROW, Supplier="MU Example Mills")


def make_template(masters):
    """Excel upload template whose drop-downs match the current rate master."""
    L = lists(masters)
    wb = Workbook()
    ws = wb.active
    ws.title = "Fabrics"
    ls = wb.create_sheet("Lists")
    list_cols = {}
    for i, (name, values) in enumerate(L.items(), start=1):
        ls.cell(row=1, column=i, value=name).font = Font(bold=True)
        for r, v in enumerate(values, start=2):
            ls.cell(row=r, column=i, value=v)
        letter = get_column_letter(i)
        list_cols[name] = f"=Lists!${letter}$2:${letter}${len(values) + 1}"
        ls.column_dimensions[letter].width = 28
    req_fill = PatternFill("solid", fgColor="5B4FC7")
    opt_fill = PatternFill("solid", fgColor="A7A1E6")
    for c, (col, lst, required) in enumerate(TEMPLATE_COLUMNS, start=1):
        cell = ws.cell(row=1, column=c, value=col)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = req_fill if required else opt_fill
        letter = get_column_letter(c)
        ws.column_dimensions[letter].width = max(14, len(col) + 2)
        if lst:
            dv = DataValidation(type="list", formula1=list_cols[lst], allow_blank=not required)
            dv.error = "Pick a value from the list"
            dv.showErrorMessage = True
            ws.add_data_validation(dv)
            dv.add(f"{letter}2:{letter}2000")
        if col in TEMPLATE_EXAMPLE:
            ws.cell(row=2, column=c, value=TEMPLATE_EXAMPLE[col])
    ws.freeze_panes = "B2"
    notes = wb.create_sheet("Read me")
    for r, t in enumerate([
        "One row per fabric. Dark purple columns are required; light purple are optional.",
        "Columns with a drop-down accept only values from the Lists sheet.",
        "Yarn dyeing shades default to Medium for yarn dyed fabrics and Undyed for the rest.",
        "Warp dyed % and Weft dyed %: the share of each side's yarn that is dyed (the rest scouring / bleaching; 0 = not dyed). "
        "Blank: 100 / 100 for yarn dyed checks, 100 / 0 for a yarn dyed stripe (a Stripe pattern, or 'stripe' or 'YDS' in the description).",
        "Leave reed space blank to work it out from the finished width on the rate card's Reed width table "
        "(bottom when the description says bottom, chino or trouser; else shirting).",
        "Warp count and Weft count are optional. Blank: the count of the yarn chosen. Filled: that count, in the "
        "Count system chosen (English Ne when blank), is used for the weight; the yarn's rate per kg is unchanged.",
        "Warp yarn mix is optional: a warp of two or more yarns with their shares, e.g. 30s 50% + 2/70 50% (or 40+2/80 (98/2)). "
        "The yarn with the largest share (the first on a tie) sets the warping and sizing band and ply; the warp yarn's price "
        "and count stay. Blank: the warp yarn sets them.",
        "Mill rate card columns are optional. Left blank: up to 8 shafts, no top beam, weft dyed, the Normal print "
        "on a white ground for a printed fabric, and the order size slab for quantity.",
        "Print method is Rs a metre on top of the ground's dyeing (Print ground White: scouring / bleaching; Dyed: the piece "
        "shade); it can also be set for a print over yarn dyed cloth.",
        "Dobby shafts and Top beam are for dobby weaves only (9 shafts or more take the Dobby above 8 shafts weaving). "
        "Weft (yarn dyed) is read only for yarn dyed fabrics.",
        "Rate card quantity, when filled, takes the place of Order size, so quantity is never charged twice. "
        "Bands below 800 m are for yarn dyed fabrics only.",
        "Row 2 is an example (Qlty-1). Overwrite or delete it.",
        "Download a fresh template after changing lists in the tool, so the drop-downs match.",
    ], start=1):
        notes.cell(row=r, column=1, value=t)
    notes.column_dimensions["A"].width = 100
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def cost_many(df, masters, rates_for=None):
    """Cost every row of an uploaded sheet. Bad rows get an Error, not a cost. rates_for(supplier) gives the rates a row is
    costed on (its mill's rate card, IA v3 F); with it each row also says which rates it was costed on."""
    out = []
    names = engine.BUCKETS
    for _, row in df.iterrows():
        sel = row.to_dict()
        rec = {"Fabric code": sel.get("Fabric code"), "Description": sel.get("Description"),
               "Supplier": sel.get("Supplier")}
        mm = masters if rates_for is None else rates_for(sel.get("Supplier"))
        if rates_for is not None:
            rec["Rates"] = getattr(mm, "card_label", STANDARD_RATES)
        try:
            r = cost(sel, mm)
            rec["Should-cost Rs/m"] = round(r["total_per_m"], 2)
            rec["Should-cost Rs/kg"] = round(r["per_kg"], 1)
            rec["GSM"] = round(r["gsm"], 1)
            for b in r["buckets"]:
                rec[f"{b['name']} Rs/m"] = round(b["amount"], 2)
            rec["Quoted Rs/m"] = r["quote"]
            rec["Gap Rs/m"] = None if r["gap"] is None else round(r["gap"], 2)
            rec["Gap %"] = None if r["gap_pct"] is None else round(r["gap_pct"] * 100, 1)
            rec["Placeholder rates used"] = ", ".join(r["placeholders"])
            rec["Error"] = ""
        except Exception as e:
            for n in names:
                rec[f"{n} Rs/m"] = None
            rec["Error"] = str(e)
        out.append(rec)
    return pd.DataFrame(out)
