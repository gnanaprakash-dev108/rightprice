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
import counts
import engine
import own_figures
import rate_card
import store
from situations import situation_of     # GP's path finder, S1 to S64: a remark names the situation it follows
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
    cost_table.final_wastage_table(m)     # GP's final process wastage (15 Dec 2026): at GP's figures where missing, never saved alone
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


OVERHEAD_SETTING = "Overhead on"      # GP's method setting (CLAUDE.md section 12)
# GP, 16 Dec 2026 ("Drop the setting, keep today"): "PPI is" and the Finishing shrinkage it used are no longer settings. A
# Settings table (or a mill's card) that still holds them keeps the rows; they are not shown (web/pages/settings.js) and never read.
# Rate card by month (GP, 18 Dec 2026; rules/rate_month.py): which rate card a costing on a date reads
MONTH_SETTING, MONTH_TODAY, MONTH_BY = "Rates for older costings", "Today's standard", "By month"
METHOD_SETTINGS = [
    (OVERHEAD_SETTING, engine.OVERHEAD_ON[0], "Base = mill overhead is a share of the base (yarn, dyeing, sizing, weaving, "
                                              "finishing). Base + wastage = a share of the base and the process wastage"),
    (MONTH_SETTING, MONTH_TODAY, "Today's standard = every costing on today's rate card. By month = a purchase is costed on the "
                                 "rate card (Standard and its mill's card) in force at the end of its month"),
]
_month_rates = None         # rules/rate_month.swap, put in by use_month_rates: the rates of a costing's month, By month


def use_month_rates(fn):
    global _month_rates
    _month_rates = fn
CLASS_ITEM = "Overhead, margin, weaving wastage"       # Class_Defaults' figures as a costing names them (GP, 15 Dec 2026)
# the rate master table each rate of a costing comes from (rates_used 'table'), by its item
ITEM_TABLE = {"Reed space": "Reed_Width", "Warp yarn": "Yarn_Rates", "Weft yarn": "Yarn_Rates",
              "Warp yarn dyeing": "Yarn_Dyeing", "Weft yarn dyeing": "Yarn_Dyeing", "Weft dyeing, flat charge": "Weft_Options",
              "Weaving": "Weaving_Types", "Sizing": "Warp_Sizing", "Piece dyeing": "Piece_Dye_Shades", "Printing ground": "Piece_Dye_Shades",
              "Bleaching": "Piece_Dye_Shades", "Dyeing process": "Dye_Process", "Print method": "Print_Methods",
              "Corduroy pile cutting": "Dobby_Charges", "Top beam": "Dobby_Charges", "Finishing": "Finishing_Base",
              "Finish top-up": "Finishing_Rates", "Finish upcharge": "Finishing_Rates", "Warp crimp": "Warp_Crimp",
              "Yarn and process wastage": "Dye_Wastage", "Overhead, margin, weaving wastage": "Class_Defaults",
              "Final process wastage": "Final_Wastage", "Cost on weight": "Typed in the costing",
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


# The words a plain cotton yarn's Count may carry beside the number: '40S', '40C', '12c', '2/60C', '2/80', '40 Cotton'. Any other
# word (KD, CMPT, Mel, Ultima, Grindle, MC ...) is a yarn of its own, never a plain count's yarn; 'Siro' is kept apart (count_of).
PLAIN_COTTON_WORDS = {"c", "co", "cot", "ctn", "cotton"}


def count_of(text):
    """A yarn master row's Count read by the one count reader (counts.py, D-8), as a key a count is matched on:
    ('single', 40) for '40S', '40s', '40C', '40'; ('ply', 60) for '2/60', '2/60C', '60/2'; ('siro', 82) for '82/2 Siro',
    '2/82C Siro'; ('ams', 24) / ('slub', 20) for '24S' / '20S' (the family is its Blend, see cotton_count). None for a count
    that is not a whole Ne count of one or two plies with only cotton words beside it. The yarn list of 14 Dec 2026 writes
    cotton counts as '40C' and '2/60C', the seed wrote '40S' and '2/60': both read the same here (found 18 Dec 2026, when
    every 'C' count stopped matching a purchase line's count)."""
    import counts
    text = str(text or "")
    siro = re.search(r"(?<![a-z])siro(?![a-z])", text, re.I)
    if siro:                    # the word read apart: the reader takes '82/2 Siro' as '82/2s' + 'iro'
        text = (text[:siro.start()] + " " + text[siro.end():]).strip()
    try:
        line = counts.read_yarn(text)
    except Exception:           # Held, NotRead, or anything a stray cell raises: not a count a purchase line maps to
        return None
    if (line["system"] != "Ne" or line.get("core_denier") or line["ply"] not in (1, 2)
            or float(line["count"]) != int(line["count"])):
        return None
    n, words = int(line["count"]), [str(w).lower() for w in line.get("types") or []]
    rest = [w for w in words if w not in PLAIN_COTTON_WORDS]
    if rest:
        return None
    if siro:
        return ("siro", n) if line["ply"] == 2 else None
    return ("single" if line["ply"] == 1 else "ply", n)


def cotton_count(row):
    """count_of for a yarn master row (Blend, Count), by family: ('single'|'ply'|'siro', n) for Blend Cotton, ('ams'|'slub', n)
    for a singles count of Cotton Amsler / Cotton Slub; None for every other row."""
    blend = str(row.get("Blend") or "")
    got = count_of(row.get("Count"))
    if got is None:
        return None
    if blend == "Cotton":
        return got
    special = {"Cotton Amsler": "ams", "Cotton Slub": "slub"}.get(blend)
    if special and got[0] == "single":
        return (special, got[1])
    return None


def is_40s(text):
    """A Count that is the rate card's '40s quality' (no volume discount): a singles Ne 40 with only cotton words beside it,
    '40s' as the seed wrote it or '40C' as the yarn list of 14 Dec 2026 does."""
    return count_of(text) == ("single", 40)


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


# Q12 (GP, 16 Dec 2026, "Number is the count, letters the grade"): a linen line with a grade (FFT, M, ML; counts.grade) is priced
# on the grade's own yarn where Yarn prices has one with a price (by Yarn key or Similar name: '36 FFT', '36 Lea FFT', 'Linen 36
# Lea FFT'), else on the plain lea yarn of its count, said in its Remarks; never added at Rs 1 for the grade word (R4)
def _yarn_row(masters, key):
    yr = masters["Yarn_Rates"]
    hit = yr[yr["Yarn key"].astype(str) == str(key)]
    return None if hit.empty else hit.iloc[0].to_dict()


def _grade_find(masters, line, names):
    for n in names:
        k = find_yarn(masters, n)
        row = None if k is None else _yarn_row(masters, k)
        if row is not None and priced(row) and (line.get("ne") is None or _close(row["Count Ne (resultant)"], line["ne"])):
            return k
    return None


def grade_yarn(masters, line):
    """A linen line's grade yarn on Yarn prices (a price, its count agreeing), or None (Q12)."""
    return _grade_find(masters, line, counts.grade_names(line)[0])


def plain_yarn(masters, line):
    """The plain lea yarn of a linen grade line's count on Yarn prices ('36 Lea', 'Linen 36 Lea'), or None (Q12)."""
    return _grade_find(masters, line, counts.grade_names(line)[1])


def grade_remark(where, line, plain_key=None, say_grade=False):
    """What a grade line priced on the plain lea yarn says (Q12). where: 'Warp 36 Lea FFT', "Warp yarn '36 FFT'"; say_grade: name
    the grade too (a yarn named, where the reader's own remark is not shown)."""
    g = counts.grade(line)
    what = f" ({g} is a linen grade, {counts.LINEN_GRADES[g.lower()]})" if say_grade else ""
    return (f"{where}{what}: no {g} yarn with a price on Yarn prices, costed on the plain {counts.name(line)} price"
            + (f" ({plain_key})" if plain_key else ""))


def is_grade_row(row):
    """A Yarn_Rates row of a linen grade (Q12): a linen yarn whose key names FFT, M or ML."""
    return counts.grade_in(row.get("Yarn key")) is not None and "Linen" in _row_content(row)


def _raw_lines(sel, side):
    raw = sel.get(f"{side} yarn lines")
    if isinstance(raw, str) and raw.strip():
        import json
        try:
            raw = json.loads(raw)
        except ValueError:
            return []
    return [dict(g or {}) for g in raw] if isinstance(raw, (list, tuple)) else []


def grade_line(sel, side):
    """A side of one yarn given as a linen grade line (Q12): that line, or None."""
    lines = _raw_lines(sel, side)
    return lines[0] if len(lines) == 1 and counts.grade(lines[0]) else None


def _grade_named(masters, v, blend):
    """A yarn named for a side that no name finds, read as a linen grade line (Q12): (the grade's yarn, None) or (the plain lea
    yarn, the line: said), or (None, None) when it is neither (R4 then, as for any name)."""
    if counts.grade_in(v) is None:
        return None, None
    content = blend if counts.has_linen(blend) else "Linen" if counts.has_linen(v) or re.search(r"lea", str(v), re.I) else None
    if content is None:
        return None, None
    got = counts.read_one(re.sub(r"(?i)\b(?:linen|flax)\b", " ", str(v)).strip(), content)
    line = got["lines"][0] if not got["held"] and len(got["lines"]) == 1 else None
    if line is None or counts.grade(line) is None:
        return None, None
    k = grade_yarn(masters, line)
    if k is not None:
        return k, None
    k = plain_yarn(masters, line)
    return (k, line) if k is not None else (None, None)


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
    out, extra, said = None, {}, []
    for side in ("Warp", "Weft"):
        v = sel.get(f"{side} yarn")
        if _blank(v):
            continue
        key = find_yarn(masters, v)
        if key is None:             # Q12: a linen grade no name finds is its plain lea yarn, said; never added for the grade word
            key, plain = _grade_named(masters, v, sel.get("Blend"))
            if plain is not None:
                said.append(grade_remark(f"{side} yarn '{str(v).strip()}'", plain, key, say_grade=True))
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
    return (sel if out is None else out), masters, said


def no_price_words(key):
    return f"No price yet for {key}: add its Rs/kg on Market prices › Yarn prices"


def no_price(row, key):
    """Refuse a costing on a yarn with no price yet (D14): nothing is costed on a guessed or zero figure."""
    if not has_price(row["Rate Rs/kg"]):
        raise ValueError(no_price_words(key))


def method_settings(m):
    """GP's method setting (Overhead on) in the Settings table read, at its default, where it is missing. Its default is the
    method itself, so adding it changes no figure; it is saved only with an admin's own save."""
    st = m["Settings"]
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


def _plies(row, key=None):
    """A yarn row's plies, read from its Count (else its key): 2 for 2/80, 1 for 40S."""
    got = blends.read_count(row.get("Count") if hasattr(row, "get") else None) or blends.read_count(key)
    return int(got.get("plies") or 1) if got else 1


def _fibre(text):
    """A fibre's name as Fibre_Factors writes it ('linen' -> 'Linen'); None when it does not read as one."""
    if _blank(text):
        return None
    import grouping
    return grouping.FIBRE.get(re.sub(r"[^a-z0-9]", "", str(text).lower()))


def _row_content(row):
    """A yarn row's content (GP, 15 Dec 2026: each yarn its own content; Q8: a linen yarn sets linen content): {fibre: %} from its
    Blend ('Linen' -> Linen 100; 'Polyester Cotton' with 65/35 in its key -> 65 / 35); words that name no fibre (melange,
    slub, Amsler) are cotton's."""
    words = list(dict.fromkeys(f for f in (_fibre(w) for w in str(row.get("Blend") or "").split()) if f))
    if len(words) == 2:
        sh = re.search(r"(\d+(?:\.\d+)?)/(\d+(?:\.\d+)?)", str(row.get("Yarn key") or ""))
        if sh and abs(float(sh.group(1)) + float(sh.group(2)) - 100) < 0.5:
            return {words[0]: float(sh.group(1)), words[1]: float(sh.group(2))}
        return {words[0]: 50.0, words[1]: 50.0}
    return {words[0]: 100.0} if len(words) == 1 else {"Cotton": 100.0}


def _share(v):
    v = _num(v)
    return None if v is None or v < 0 else v


def _yarn_lines_given(sel, side, shades=None):
    """A side's yarns as given: 'Warp yarn lines' (the count reader's lines: {text, yarn, count, system, ply, ne, types, fibre,
    share, core_denier, confidence, remark, shade}) or the side's mix text ('Warp yarn mix', 'Weft yarn mix'). [{yarn, share (a
    fraction), ne, plies, kind, fibre, remark, shade}], or None when neither is given. A line's shade must be on shades. Shares not known: refused, 'Ask ratio' (Q4)."""
    raw = sel.get(f"{side} yarn lines")
    if isinstance(raw, str) and raw.strip():
        import json
        try:
            raw = json.loads(raw)
        except ValueError:
            raise ValueError(f"'{side} yarn lines' cannot be read") from None
    if isinstance(raw, (list, tuple)) and raw:
        out = []
        for g in raw:
            g = dict(g or {})
            ne = _num(g.get("ne"))
            if ne is None and _num(g.get("count")) is not None:
                ne = engine.to_ne(_num(g["count"]), g.get("system") or "Ne")
            plies = int(_num(g.get("ply")) or 1)
            types = " ".join(str(t) for t in (g.get("types") or [])) if isinstance(g.get("types"), (list, tuple)) else str(g.get("types") or "")
            kind = "Filament" if ("filament" in types.lower() or str(g.get("system") or "").lower().startswith("denier")) else "Spun"
            shade = None if _blank(g.get("shade")) else str(g["shade"]).strip()
            if shade is not None:       # as the mix text reads it: any case, an old word as its new name
                known = {str(x).lower(): str(x) for x in (shades if shades is not None else cost_table.YARN_SHADES)}
                known.update({o.lower(): n for o, n in cost_table.SHADE_RENAMES.items() if n.lower() in known})
                if shade.lower() not in known:
                    raise ValueError(f"'{side} yarn lines': shade '{shade}' is not on the list")
                shade = known[shade.lower()]
            out.append({"yarn": g.get("yarn") or g.get("text"), "share": _share(g.get("share")), "ne": ne, "plies": plies, "kind": kind,
                        "fibre": g.get("fibre"), "remark": g.get("remark"), "situation": g.get("situation"), "link": g.get("link"),
                        "grade_line": g if counts.grade(g) else None, "shade": shade})
        if len(out) >= 2:
            if any(x["share"] is None for x in out):
                raise ValueError(f"'{side} yarn lines': the yarns' shares are not known: Ask ratio")
            tot = sum(x["share"] for x in out)
            scale = 100.0 if abs(tot - 100) <= 0.5 else 1.0 if abs(tot - 1) <= 0.005 else None
            if scale is None:
                raise ValueError(f"'{side} yarn lines': the shares add to {tot:g}, not 100%")
            for x in out:
                x["share"] = x["share"] / scale
        return out
    mix = cost_table.read_yarn_mix(sel.get(cost_table.MIX_FIELDS[side]), cost_table.MIX_FIELDS[side], sel.get("Blend"), shades)
    if not mix:
        return None
    return [{"yarn": x["yarn"], "share": x["share"] / 100.0, "ne": x["ne"], "plies": x["plies"], "kind": x["kind"], "fibre": None,
             "remark": x["line"].get("remark"), "link": x["line"].get("link"), "shade": x.get("shade")} for x in mix]     # what the reader assumed, said


def _close(a, b):
    return abs(float(a) - float(b)) <= 0.01 * float(b) + 0.05


def _line_yarn(g, side, side_key, side_row, masters, ytab, yr, yarn_rate, sel, remark):
    """One yarn line of a side, costed: its yarn row by name (or Similar name) when its count agrees; else the side's own yarn
    when the count and ply agree; else a priced row of the side's yarn family (or the line's fibre), same count and ply; else
    the fibre's yarn of the count (blends.fibre_rate: the nearest row, or scaled, a placeholder). Each line its own content."""
    ne, plies = g.get("ne"), int(g.get("plies") or 1)
    key = how = None
    gl = g.get("grade_line")
    if gl is not None:              # Q12: a linen grade's own yarn, else the plain lea yarn of its count, said
        key = grade_yarn(masters, gl)
        if key is None:
            key = plain_yarn(masters, gl)
            remark(grade_remark(f"{side} {counts.name(gl)} {counts.grade(gl)}", gl, key), situation_of("1.3" if side == "Warp" else "1.11"),
                   "count_breakup")
        if key is not None and key not in yr.index:
            key = None
        how = "named" if key is not None else None
    if key is None and not _blank(g.get("yarn")):
        k = find_yarn(masters, g["yarn"])
        if k is not None and k in yr.index and (ne is None or _close(yr.loc[k]["Count Ne (resultant)"], ne)):
            key, how = k, "named"
    if key is None and side_row is not None and ne is not None and _close(side_row["Count Ne (resultant)"], ne) \
            and _plies(side_row, side_key) == plies and (_fibre(g.get("fibre")) in (None, *_row_content(side_row))):
        key, how = side_key, "the side's yarn"
    fibre = _fibre(g.get("fibre"))
    if key is None and ne is not None:
        fams = []
        if side_row is not None and (fibre is None or fibre in _row_content(side_row)):
            fams.append(str(side_row["Blend"]))
        fac = blends.factors(masters)
        f_ = fibre or (next(iter(_row_content(side_row))) if side_row is not None else "Cotton")
        fams.append(str((fac.get(f_) or {}).get("Yarn family") or f_))
        if fibre is None:
            fams.append("Cotton")       # a count with no fibre said: a cotton yarn of the count before a guess
        for fam in dict.fromkeys(fams):
            hits = [r for r in ytab[ytab["Blend"].astype(str) == fam].to_dict("records")
                    if priced(r) and _close(r["Count Ne (resultant)"], ne) and _plies(r, r["Yarn key"]) == plies and not is_grade_row(r)]
            if hits:
                key, how = min(hits, key=lambda r: abs(float(r["Count Ne (resultant)"]) - ne))["Yarn key"], "count"
                break
    if key is not None:
        row = yr.loc[key]
        ne = float(row["Count Ne (resultant)"]) if ne is None else ne
        typed = _num(sel.get(f"{side} yarn price override")) if key == side_key else None
        rate, basis = (typed, "Typed override") if typed is not None else yarn_rate(key, row, side)
        content = _row_content(row)
        label = key
        if how == "count" and not _blank(g.get("yarn")):
            remark(f"{side} yarn '{g['yarn']}' understood as {key} (its count)", situation_of("1.3"), "count_breakup")
    else:
        if ne is None:
            raise ValueError(f"'{side}' yarn '{g.get('yarn') or ''}': no count to cost it on")
        f_ = fibre or (next(iter(_row_content(side_row))) if side_row is not None else "Cotton")
        got = blends.fibre_rate(masters, f_, ne, g.get("kind") or "Spun", plies > 1, lambda k: yarn_rate(k, yr.loc[k], side))
        rate, basis, row, content = got["rate"], got["basis"], None, {f_: 100.0}
        label = f"{f_} Ne {ne:.4g}" + (f" ({g['yarn']})" if not _blank(g.get("yarn")) else "")
        remark(f"{side} yarn '{g.get('yarn') or label}': no yarn of its count on Yarn prices, priced as {f_} of the count", situation_of("3.1"),
               "count_breakup")
    if g.get("remark"):
        remark(g["remark"], g.get("situation"), g.get("link") or "count_breakup")
    return {"share": float(g["share"]), "ne": float(ne), "rate": float(rate), "basis": basis, "key": key, "row": row, "plies": plies,
            "label": label, "content": content, "shade": g.get("shade")}


ON_WEIGHT = "Cost on weight"       # a choice Create cost alone sets (mark_on_weight); kept with the line by Add to list


def _weight_case(sel):
    """EPI and PPI blank and a GSM on the spec sheet above zero. A figure that is not a number is not this case: the costing
    then refuses it, naming the field."""
    try:
        spec = _num(sel.get("GSM on the spec sheet"))
        return _num(sel.get("EPI")) is None and _num(sel.get("PPI")) is None and spec is not None and spec > 0
    except (TypeError, ValueError):
        return False


def mark_on_weight(sel):
    """Create cost's choices (GP, 15 Dec 2026, Q9): EPI and PPI blank and a GSM on the spec sheet given: marked to be costed on
    weight. Only Create cost calls this; a bulk upload or a calculator line is never costed on weight (CLAUDE.md section 13).
    Any other case: the choices without the mark."""
    sel = {k: v for k, v in sel.items() if k != ON_WEIGHT}
    if _weight_case(sel):
        sel[ON_WEIGHT] = "Yes"
    return sel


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
    sel, masters, grade_said = _named_yarns(sel, masters)        # R4, R5 (14 Dec 2026): a Similar name finds its yarn; a yarn no name finds, added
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
    # blank (the list's first, Dyed, on a check; a stripe's weft undyed) told apart from a Dyed picked (GP, 15 Dec 2026, Q6)
    weft_typed = not _blank(sel.get("Weft (yarn dyed)"))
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
    # Remarks (GP, 15 Dec 2026): a line is costed on the best reading; each assumption is said, with the pop-up that changes it
    remarks = []

    def remark(text, situation=None, link=None):
        if text and not any(r["text"] == text for r in remarks):
            remarks.append({"text": str(text), "situation": situation, "link": link})
    for x in grade_said:
        remark(x, situation_of("1.3"), "count_breakup")
    if yd:
        disagree = cost_table.stripe_disagrees(sel)
        if disagree:
            remark(disagree, situation_of("3.8"))
    inp = {"k": float(setting(masters, "Yarn weight constant K", engine.K_DEFAULT)),
           "weft_method": str(setting(masters, "Weft method", "Corrected")),
           # GP's method (CLAUDE.md section 12): its setting, refused when it is not one of its choices ("PPI is" dropped, 16 Dec 2026)
           "overhead_on": setting(masters, OVERHEAD_SETTING, engine.OVERHEAD_ON[0])}
    inp["overhead_on"] = engine.OVERHEAD_ON[1] if engine.overhead_with_wastage(inp["overhead_on"]) else engine.OVERHEAD_ON[0]
    # where each constant of the costing came from: the table and its row (engine.compute's 'constants')
    sources = {"k": "Settings: Yarn weight constant K", "overhead_on": f"Settings: {OVERHEAD_SETTING}"}
    # each rate's table, row and column, for a mill cost sheet's drafts (costsheet.py): {input key: (table, {column: row key}, column)}
    lookups = {}

    # cost on weight (GP, 15 Dec 2026, Q9): a GSM and a width but no EPI or PPI: costed on the weight (GSM x width), marked
    # only a costing Create cost marked (mark_on_weight): a bulk upload or calculator line with no EPI or PPI stays "PPI missing"
    on_weight = str(sel.get(ON_WEIGHT) or "").strip().lower() == "yes" and _weight_case(sel)
    spec_gsm = _num(sel.get("GSM on the spec sheet")) if on_weight else None
    for f in (("Finished width (in)",) if on_weight else ("EPI", "PPI", "Finished width (in)")):
        if _num(sel.get(f)) is None or _num(sel.get(f)) <= 0:
            raise ValueError(f"'{f}' must be a number above zero")
    inp["epi"], inp["ppi"] = (1.0, 1.0) if on_weight else (_num(sel["EPI"]), _num(sel["PPI"]))   # on weight: set below
    inp["width_in"] = _num(sel["Finished width (in)"])
    yarn_of = {}
    # Yarn
    ytab = masters["Yarn_Rates"]
    yr = _once((ytab,), "index", "Yarn key", lambda: ytab.set_index("Yarn key"))
    scoped = TODAY_YARN() if TODAY_YARN is not None else {}
    system = pick("Count system", L["Count system"], L["Count system"][0])
    blend = blends.of_sel(sel)          # a blend (blends.py) costs its sides there; None: a cotton costing, exactly as before
    fibres = blends.resolve_sides(sel, blend, L, yr, system, scoped, dated, month, dated_yarns, inp, note, masters,
                                  remark=remark) if blend else None
    def yarn_rate(key, row, side):
        """A yarn's rate today (its scope's, stage 6) or on its month's dated rate, and its basis; said per yarn in dated_yarns."""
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
        return rate, basis

    own_card = {}         # the rate card's figure behind an override column typed (own_figures.apply's remark)
    for side in (("Warp", "Weft") if blend is None else ()):
        key = pick(f"{side} yarn", L["Yarn"])
        row = _loc(ytab, "Yarn key", key)
        rate = _num(sel.get(f"{side} yarn price override"))
        basis = "Typed override"
        if rate is None:
            rate, basis = yarn_rate(key, row, side)
        else:
            own_card[f"{side.lower()}_rate"] = float(row["Rate Rs/kg"]) if has_price(row["Rate Rs/kg"]) and not is_rs1(float(row["Rate Rs/kg"])) else None
            if month is not None:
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

    # Several yarns on a side (GP, 15 Dec 2026): each yarn its share of the ends (warp) or picks (weft), its own yarn row, count,
    # price, content, shade and (warp) sizing band. sides[side]: the side's yarn lines, one for a side of one yarn.
    sides = {}
    for side in ("Warp", "Weft"):
        s_ = side.lower()
        key, row = yarn_of.get(s_, (None, None))
        if key is None and not _blank(sel.get(f"{side} yarn")) and str(sel.get(f"{side} yarn")).strip() in yr.index:
            key = str(sel.get(f"{side} yarn")).strip()
            row = yr.loc[key]
        plies = _plies(row, key) if row is not None else (2 if str(sel.get(f"{side} yarn ply") or "").strip().lower() in ("yes", "true", "1") else 1)
        one = [{"share": 1.0, "ne": inp[f"{s_}_ne"], "rate": inp[f"{s_}_rate"], "key": key, "row": row, "plies": plies,
                "label": key or f"{side} yarn", "content": _row_content(row) if row is not None else (blend or {"Cotton": 100.0})}]
        given = _yarn_lines_given(sel, side, L["Yarn shade"])
        if given is None or len(given) < 2:
            if given and given[0].get("shade"):        # one yarn that names its shade: dyed in it, as in a mix
                one[0]["shade"] = given[0]["shade"]
            for g in given or []:
                if g.get("remark"):
                    remark(g["remark"], g.get("situation"), g.get("link") or "count_breakup")
            sides[s_] = one
            continue
        got = [_line_yarn(g, side, key, row, masters, ytab, yr, yarn_rate, sel, remark) for g in given]
        at = next((i for i, x in enumerate(used) if x["Item"] == f"{side} yarn"), len(used))
        used[at:at + 1] = []                # the side's one yarn note gives way to one note a line, in its place
        tail = used[at:]
        del used[at:]
        for x in got:
            note(f"{side} yarn", f"{x['label']}, {x['share'] * 100:g}% of the {'ends' if side == 'Warp' else 'picks'} (Ne {x['ne']:.4g})",
                 x["rate"], "Rs/kg", x["basis"])
        used.extend(tail)
        w = [x["share"] / x["ne"] for x in got]
        inp[f"{s_}_ne"] = 1.0 / sum(w)
        inp[f"{s_}_rate"] = sum(wi * x["rate"] for wi, x in zip(w, got)) / sum(w)
        if not _blank(sel.get(f"{side} count")):
            remark(f"{side} count {sel.get(f'{side} count')} is not used: the {side.lower()}'s yarns carry their own counts",
                   situation_of("1.3"), "count_breakup")
        remark(f"{side}: {len(got)} yarns, each costed on its share of the {'ends' if side == 'Warp' else 'picks'} ("
               + " + ".join(f"{x['label']} {x['share'] * 100:g}%" for x in got) + ")", situation_of("1.3" if side == "Warp" else "1.11"),
               "count_breakup")
        sides[s_] = got
    stretchy_lines = any(x["content"].get("Elastane", 0) > 0 for v in sides.values() for x in v)


    # Reed width (T3, M2): a typed reed space wins; else the finished width x (reed / finished) of the Reed_Width row for the
    # fabric's stretch (elastane in its content) and product (bottom / chino / trouser, else shirting), nearest by width
    stretchy = bool(blend and blend.get("Elastane", 0) > 0) or (blend is None and stretchy_lines)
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
    # GP, 19 Dec 2026: a warp crimp typed for this fabric (own_figures.py) before the weight is worked out from it
    own_done = own_figures.apply(sel, inp, used, sources, labels, remark, note, only=("warp_crimp",))

    # Yarn and process wastage (T2, M1): by dye type
    dt = cost_table.DYE_TYPES[route]
    wrow = _loc(masters["Dye_Wastage"], "Dye type", dt)
    inp["warp_wastage"], inp["weft_wastage"] = float(wrow["Warp wastage"]), float(wrow["Weft wastage"])
    note("Yarn and process wastage", dt, f"warp {inp['warp_wastage']:.1%}, weft {inp['weft_wastage']:.1%}", "", wrow["Basis"])
    sources["warp_wastage"] = sources["weft_wastage"] = f"Dye_Wastage: {dt}"

    # Cost on weight (GP, 15 Dec 2026, Q9): no EPI or PPI but a GSM: the cloth's kg a metre is GSM x width; the warp and the
    # weft are taken as half its weight each, and the ends and picks that weigh that are costed on the rate card as any cloth
    if on_weight:
        kg_m = spec_gsm * inp["width_in"] * 0.0254 / 1000
        k_ = inp["k"]
        inp["epi"] = 0.5 * kg_m * inp["warp_ne"] / (inp["width_in"] * k_ * (1 + inp["warp_crimp"]))
        inp["ppi"] = 0.5 * kg_m * inp["weft_ne"] / (inp["reed_in"] * k_)
        inp["costed_on_weight"] = True
        note("Cost on weight", f"GSM {spec_gsm:g} x {inp['width_in']:g} in = {kg_m * 1000:.1f} g a metre, warp and weft half each: "
             f"EPI {inp['epi']:.1f}, PPI {inp['ppi']:.1f} worked out", round(kg_m, 4), "kg/m", "Costed on weight: no EPI or PPI given")
        remark("Costed on weight: GSM x width (no EPI or PPI given); assumed the warp and the weft half the weight each "
               "(50 / 50); ask the construction", situation_of("4.11"))

    # Yarn dyeing (T8, T8a, D4): each yarn's shade on its side's dyed share, the rest scouring / bleaching; a side 0% dyed takes
    # none; a yarn whose Dye charge is "Dyed yarn" (indigo, melange, grindle) none at all, yarn by yarn (GP, 15 Dec 2026). YD
    # checks: both sides dyed (100 / 100); a YD stripe: the warp (100 / 0) unless its dyed % or an explicit "Dyed" weft say
    # otherwise (Q6). Each assumption is a remark (Q1, Q6).
    ydt = masters["Yarn_Dyeing"]
    scour = float(_loc(ydt, "Shade", cost_table.SCOUR, "Rs per kg yarn")) if cost_table.SCOUR in L["Yarn shade"] else 0.0
    weft_dyed_typed = weft_typed and weft_opt == L["Weft (yarn dyed)"][0]
    assumed_full = False
    for side, shade in (("warp", warp_shade), ("weft", weft_shade)):
        Side = side.capitalize()
        lines_s = sides[side]
        # a yarn that names its own shade (GP, 15 Dec 2026, in place of dyed %) is dyed in it on its own kg; the side's shade and
        # dyed % stay for the yarns that name none
        own = [x for x in lines_s if x.get("shade")]
        rest = len(own) < len(lines_s)
        p_typed = _num(sel.get(f"{Side} dyed %"))
        p = p_typed
        if p is None:
            p = 0.0 if (stripe and side == "weft" and not weft_dyed_typed) else 100.0
            assumed_full = assumed_full or (rest and yd and p >= 100 and shade not in ("Undyed", cost_table.SCOUR)
                                            and not (side == "weft" and weft_typed and not weft_dyed_typed))
        if not 0 <= p <= 100:
            raise ValueError(f"'{Side} dyed %' is a share from 0 to 100")
        weft_off = side == "weft" and yd and str(_loc(masters["Weft_Options"], "Weft (yarn dyed)", weft_opt,
                                                         "Rs per kg weft dyeing applies")).strip().lower() != "yes"
        if own and p_typed is not None and not rest and not weft_off:
            remark(f"{Side} dyed % {p_typed:g} is not used: each of the {side}'s yarns names its own shade", situation_of("3.6"),
                   "dyed_breakup")
        rate_shade = float(_loc(ydt, "Shade", shade, "Rs per kg yarn"))
        many = len(lines_s) > 1
        for x in lines_s:
            key, yrow = x["key"], x["row"]
            tag = f"{x['label']}: " if many else ""
            if yrow is not None and str(yrow.get("Dye charge") or "").strip().lower() == "dyed yarn":
                x["dye"] = 0.0
                note(f"{Side} yarn dyeing", f"{key}: a dyed yarn (its Dye charge on Yarn prices), no yarn dyeing", 0.0, "Rs/kg", "Yarn prices", table="Yarn_Rates")
                continue
            if x.get("shade"):
                x["dye"] = float(_loc(ydt, "Shade", x["shade"], "Rs per kg yarn"))
                note(f"{Side} yarn dyeing", f"{tag}{x['shade']} (its own shade)", round(x["dye"], 4), "Rs/kg", _loc(ydt, "Shade", x["shade"], "Basis"))
                continue
            if p <= 0 or shade == "Undyed":
                x["dye"] = 0.0
                words = "Undyed" if shade == "Undyed" else f"{shade} on 0% of the {side}: not dyed"
            elif p >= 100 or shade == cost_table.SCOUR:
                x["dye"] = rate_shade
                words = shade
            else:
                x["dye"] = p / 100 * rate_shade + (1 - p / 100) * scour
                words = f"{shade} on {p:g}% ({rate_shade:g}), {cost_table.SCOUR.lower()} on {100 - p:g}% ({scour:g})"
            note(f"{Side} yarn dyeing", tag + words, round(x["dye"], 4), "Rs/kg", _loc(ydt, "Shade", shade, "Basis"))
            lookups[f"{side}_dye"] = ("Yarn_Dyeing", {"Shade": shade}, "Rs per kg yarn")
        w = [x["share"] / x["ne"] for x in lines_s]
        inp[f"{side}_dye"] = sum(wi * x["dye"] for wi, x in zip(w, lines_s)) / sum(w)
    if yd:      # dyed or undyed weft; anything but 'Dyed' takes the Rs per kg weft dyeing away
        wo = _loc(masters["Weft_Options"], "Weft (yarn dyed)", weft_opt)
        if str(wo["Rs per kg weft dyeing applies"]).strip().lower() != "yes":
            inp["weft_dye"] = 0.0
            for x in sides["weft"]:
                x["dye"] = 0.0
            used[:] = [u for u in used if u["Item"] != "Weft yarn dyeing"]
            labels["weft_dye"] = f"{weft_opt}: no Rs per kg weft dyeing"
            note("Weft yarn dyeing", weft_opt, 0.0, "Rs/kg", wo["Basis"], table="Weft_Options")
        inp["weft_dye_per_m"] = float(wo["Rs per metre"])
        if inp["weft_dye_per_m"]:
            labels["weft_dye_per_m"] = weft_opt
            note("Weft dyeing, flat charge", weft_opt, inp["weft_dye_per_m"], "Rs/m", wo["Basis"])
        if stripe and not weft_dyed_typed and _num(sel.get("Weft dyed %")) is None and inp["warp_dye"] > 0 \
                and not any(x.get("shade") for x in sides["weft"]):
            remark("Assumed the weft not dyed: a stripe" if all(x.get("shade") for x in sides["warp"])
                   else f"Assumed warp yarn dyed ({warp_shade}), the weft not: a stripe", situation_of("3.8"), "dyed_breakup")
        elif assumed_full and inp["warp_dye"] + inp["weft_dye"] > 0:
            remark("Assumed 100% dyed", situation_of("3.6"), "dyed_breakup")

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
    else:
        own_card["weaving_rate"] = float(hit[0])
    inp["weaving_rate"] = rate
    lookups["weaving_rate"] = ("Weaving_Types", {"Weave type": line_of}, col)
    extra = f"; {type_words}" if type_words else ""
    note("Weaving", f"{weave}: {line_of}, {col}, {rate * 100:g} paise" + shaft_words + extra,
         rate, "Rs/pick", basis)

    # Warping and sizing (T7, M4): greige or yarn dyed, each warp yarn's single count up to or above 30s, single or 2 ply. Banded
    # yarn by yarn (GP, 15 Dec 2026: several yarns on a side; replaces the 14 Dec "largest share sets the sizing" rule)
    fabric = cost_table.YD_FABRIC if yd else cost_table.GREIGE_FABRIC
    wlines = sides["warp"]
    for x in wlines:
        ply = x["plies"]
        single = x["ne"] * ply
        band = cost_table.UP_TO_30 if single <= 30.05 else cost_table.ABOVE_30
        pcol = cost_table.SINGLE_PLY if ply < 2 else cost_table.TWO_PLY
        szrow = _loc(masters["Warp_Sizing"], ("Fabric", "Warp count"), (fabric, band))
        x["sizing"] = float(szrow[pcol])
        x["sizing_lookup"] = ("Warp_Sizing", {"Fabric": fabric, "Warp count": band}, pcol)
        tag = f"{x['label']}: " if len(wlines) > 1 else ""
        note("Sizing", f"{tag}{fabric}, {band.lower()} (single Ne {single:g}), {pcol.lower()}", x["sizing"], "Rs/kg warp", szrow["Basis"])
    # every warp line's band and ply is kept (on its line, below); a mill's one sizing figure (costsheet) drafts to a row only
    # when every line is costed on that same row, never to whichever line came last
    lookups["sizing_rate_lines"] = [x["sizing_lookup"] for x in wlines]
    if all(x["sizing_lookup"] == wlines[0]["sizing_lookup"] for x in wlines):
        lookups["sizing_rate"] = wlines[0]["sizing_lookup"]
    w = [x["share"] / x["ne"] for x in wlines]
    inp["sizing_rate"] = sum(wi * x["sizing"] for wi, x in zip(w, wlines)) / sum(w)
    for s_ in ("warp", "weft"):
        if len(sides[s_]) > 1:
            inp[f"{s_}_lines"] = [{"share": x["share"], "ne": x["ne"], "rate": x["rate"], "dye": x["dye"], "label": x["label"], "yarn": x["key"],
                                   "plies": x["plies"],
                                   **({"sizing": x["sizing"], "sizing_band": x["sizing_lookup"][1]["Warp count"], "sizing_ply": x["sizing_lookup"][2]}
                                      if s_ == "warp" else {})} for x in sides[s_]]

    # Content (GP, 15 Dec 2026: each yarn its own content; Q8: a linen yarn sets linen content): with no Blend given, the fabric's
    # content is its yarns' by weight; it picks the dyeing process and the fibre factors as a Blend would. All cotton: as before.
    fab_w = {"warp": inp["epi"] * inp["width_in"] * inp["k"] * (1 + inp["warp_crimp"]),
             "weft": inp["ppi"] * inp["reed_in"] * inp["k"]}
    weights = {}
    for s_, lines_s in sides.items():
        for x in lines_s:
            kg = fab_w[s_] * x["share"] / x["ne"]
            for f_, pct in x["content"].items():
                weights[f_] = weights.get(f_, 0.0) + kg * pct / 100
    tot_w = sum(weights.values()) or 1.0
    content = {f_: 100 * v / tot_w for f_, v in weights.items() if v > 0}
    proc_blend = blend if blend is not None else (None if set(content) <= {"Cotton"} else content)
    if blend is not None and any(len(v) > 1 for v in sides.values()):
        # GP's reverse check: the fibres' weight shares from the costing against the blend's stated %
        off = {f_: content.get(f_, 0.0) - blend.get(f_, 0.0) for f_ in set(content) | set(blend)}
        said = blends.label({f_: round(v, 1) for f_, v in content.items()})
        if max(abs(v) for v in off.values()) > 3:
            remark(f"The yarns weigh {said}; the composition says {blends.label(blend)}: check the ratio", situation_of("1.4"), "count_ratio")
        else:
            remark(f"The yarns weigh {said}: agrees with the composition {blends.label(blend)}", situation_of("1.4"), "count_ratio")
    elif blend is None and proc_blend is not None:
        remark(f"Content from the yarns: {blends.label({f_: round(v, 1) for f_, v in content.items()})}", situation_of("1.7"))

    # Piece dyeing (T9, T10, M5): the shade's row, the column the content's dyeing process names. Piece Dyed: its shade; RFD /
    # bleached: scouring / bleaching; Printed: the ground's (white: scouring / bleaching; dyed: its shade). Yarn Dyed: none.
    inp["piece_dye_rate"] = 0.0
    process = None
    if not yd:
        prow_key = cost_table.process_row(proc_blend)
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
    # its "Process wastage" figure is the weaving wastage since GP's three stages (15 Dec 2026): on the woven cloth only
    note(CLASS_ITEM, label,
         f"wastage {inp['process_wastage']:.1%}, overhead {inp['overhead']:.1%}, margin {inp['margin']:.1%}",
         "", row["Basis"])
    # Final process wastage (GP, 15 Dec 2026): by route, cost / (1 - %) on everything before it (engine.compute)
    ft = masters[cost_table.FINAL_SHEET] if cost_table.FINAL_SHEET in masters else cost_table.final_wastage()
    proc_name = cost_table.FINAL_ROUTE[route]
    frow = _loc(ft, "Process", proc_name)
    inp["final_wastage"] = float(frow["Final process wastage"])
    labels["final_wastage"] = proc_name
    sources["final_wastage"] = f"{cost_table.FINAL_SHEET}: {proc_name}"
    lookups["final_wastage"] = (cost_table.FINAL_SHEET, {"Process": proc_name}, "Final process wastage")
    if inp["final_wastage"]:      # none (yarn dyed: 0) is no rate used, so not listed among the rates (as a Rs 0 line is left out)
        note("Final process wastage", proc_name, inp["final_wastage"], "share", frow["Basis"])
    cd_src = f"Class_Defaults: {row['Weave group']}, {row['Route']}"
    sources.update({key: cd_src for key in ("weft_crimp", "process_wastage", "overhead", "margin")})
    lookups.update({key: ("Class_Defaults", {"Weave group": row["Weave group"], "Route": row["Route"]}, colname)
                    for key, colname in (("process_wastage", "Process wastage"), ("overhead", "Overhead"), ("margin", "Margin"))})

    if proc_blend is not None:       # the fibres' process factors (Fibre_Factors), weighted by the blend (or the yarns' content)
        was = (inp["warp_wastage"], inp["weft_wastage"])
        fib = fibres if fibres is not None else {"blend": blends.label(proc_blend)}
        blends.add_process(masters, proc_blend, fib, inp, note, route == "Piece Dyed" or printed, None if yd else process)
        for key, w in zip(("warp_wastage", "weft_wastage"), was):
            if abs(inp[key] - w) > 1e-12:
                sources[key] = f"Dye_Wastage: {dt} + Fibre_Factors: {fib['blend']} (wastage add)"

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
        if disc and all(str(sel.get(f"{s} yarn") or "").strip() in counts.index and is_40s(counts[str(sel[f"{s} yarn"]).strip()])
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
    # GP, 19 Dec 2026: every other figure typed for this fabric (own_figures.py) in place of the rate card's, said in the Remarks;
    # the costs added to it, each its own line on the price (not marked up)
    own_done.update(own_figures.apply(sel, inp, used, sources, labels, remark, note, card=own_card, skip=tuple(own_done)))
    adds = own_figures.added(sel)
    if adds:
        inp["added_costs"] = [{"name": x["name"], "amount": x["amount"]} for x in adds]
    inp["own"] = own_figures.report(inp, own_done, sources, used)        # cost() moves it to the result
    inp["labels"] = labels
    inp["sources"] = sources
    inp["remarks"] = remarks          # cost() moves them to the result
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
    says in 'rates_of' which month's rates it used, yarn by yarn. Without on, today's rates, exactly as before. With on and
    "Rates for older costings" By month, the rate card of on's month too (rules/rate_month.py), said in the Remarks."""
    if on is not None and _month_rates is not None:
        masters = _month_rates(masters, on)
    inp, used = resolve(sel, masters, on=on, dated=dated)
    rates_of = inp.pop("rates_of", None)
    fibres = inp.pop("fibres", None)
    inp.pop("lookups", None)
    remarks = inp.pop("remarks", [])
    own = inp.pop("own", None)
    res = engine.compute(inp)
    res["own"] = own
    # Remarks (GP, 15 Dec 2026): what the costing assumed, each with the pop-up that changes it ({text, situation, link})
    res["remarks"] = remarks
    if getattr(masters, "rate_month", None):
        remarks.append({"text": masters.rate_month, "situation": None, "link": None})
    res["costed_on_weight"] = bool(inp.get("costed_on_weight"))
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
    res["placeholders"] = list(dict.fromkeys(u["Item"] for u in used if str(u["Basis"]).startswith("Placeholder")))
    return res


# ---------------------------------------------------------------- upload template
TEMPLATE_COLUMNS = [  # (column, list name or None, required)
    ("Fabric code", None, True), ("Description", None, False), ("Supplier", None, False),
    ("Route", "Route", True), ("Weave", "Weave", True), ("Pattern", "Pattern", False),
    ("Finish", "Finish", False), ("Warp yarn", "Yarn", True), ("Weft yarn", "Yarn", True),
    ("Count system", "Count system", False), ("Warp count", None, False), ("Weft count", None, False), ("Warp yarn mix", None, False),
    ("Weft yarn mix", None, False),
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
        "Blank: 100 / 100 for yarn dyed checks, 100 / 0 for a yarn dyed stripe (only the Pattern decides a stripe; Weft (yarn dyed) "
        "= Dyed dyes a stripe's weft too, at the stripe's weaving rate).",
        "Leave reed space blank to work it out from the finished width on the rate card's Reed width table "
        "(bottom when the description says bottom, chino or trouser; else shirting).",
        "Warp count and Weft count are optional. Blank: the count of the yarn chosen. Filled: that count, in the "
        "Count system chosen (English Ne when blank), is used for the weight; the yarn's rate per kg is unchanged.",
        "Warp yarn mix and Weft yarn mix are optional: a side of two or more yarns with their shares of the ends (warp) or picks "
        "(weft), e.g. 30s 50% + 2/70 50% (or 40+2/80 (98/2)). Each yarn is costed as its own line: its own yarn on Yarn prices "
        "(the side's yarn when the count agrees, else a yarn of its count), price, dyeing and sizing band. Blank: the side's yarn. "
        "A yarn may name its own shade after it (30s 50% Dark + 2/70 50% Undyed): it is dyed in that shade on its own kg, in place "
        "of the side's shade and dyed %; a yarn that names none takes the side's shade and dyed %.",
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
