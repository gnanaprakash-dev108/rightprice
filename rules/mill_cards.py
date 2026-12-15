"""A rate card per mill (IA v3 part F, GP 9 Dec 2026): the one rule of which rates a costing uses.

"Standard rates" is the rate master in use, unchanged. A mill may have a card of its own: the 14 Rate card tables (E2) and,
from Calculation settings, Finishing shrinkage only (F3; every other setting stays one for all mills). A card holds only the
figures changed on it (GP's answer 24): every other figure, and any row Standard adds later, follows Standard; "N rates
differ" counts the figures that differ from Standard now. A figure changed on a card carries its own source (answer 25),
shown as that row's Basis (so a placeholder source still makes the tool unsure). Rows are Standard's: a card changes
figures, it never adds or drops a row.

Which card a costing uses (F5, answers 27 and 40): the mill named on it, matched by mill key (rules/mills.py) as mill cost
sheets are matched: a mill with a card, its card; any other mill, or none named, Standard rates. Every costing path asks
here (masters_for) and nowhere else; masters.cost then says in its answer which card it used ("rates_card").

Every save of a chip is one version of the card, all its tables or none (answer 38); removing a card is a version too
(answer 39: the mill goes back to Standard, the card stays in its versions); Go back copies an earlier version in as a new one
(do:restore_rates, as the rate master's). A change is written under the rates' kind, so every page and the brain take it as a
change of rates (the purchases are costed again where a card moved them). Standard rates and their versions are never
written here."""
import json
import threading
import time

import pandas as pd

import cost_table
import data_mill_cards as dmc
import masters as masters_mod
import store
from foundation import clock
from rules import common, mills

STANDARD = masters_mod.STANDARD_RATES
STANDARD_KEY = "standard"
SHRINK = "Finishing shrinkage"          # the one Calculation setting a card holds (F3); used only when PPI is Greige (GP, 12 Dec 2026)
AUDIT = "mill_card"

# the Rate card's chips in costing order (E2), each table once; Finishing also holds the card's Finishing shrinkage (answer 35)
CHIPS = [
    ("crimp-wastage", "Warp crimp, wastage and reed width", ["Warp_Crimp", "Dye_Wastage", "Reed_Width"]),
    ("weaving", "Weaving and sizing", ["Weaving_Types", "Warp_Sizing", "Dobby_Charges", "Weft_Options"]),
    ("yarn-dyeing", "Yarn dyeing", ["Yarn_Dyeing"]),
    ("dyeing-printing", "Dyeing and printing", ["Piece_Dye_Shades", "Dye_Process", "Print_Methods"]),
    ("finishing", "Finishing", ["Finishing_Base", "Finishing_Rates", "Settings"]),
    ("wastage-overhead-margin", "Wastage, overhead and margin", ["Class_Defaults", "Final_Wastage", "Mill_Tier"]),
    ("order-quantity", "Order quantity", ["Quantity_Terms", "Order_Slab"]),
    ("mill-sheet-terms", "Mill sheet terms", ["Mill_Sheet_Terms"]),
]
CHIP_OF = {t: key for key, _, tables in CHIPS for t in tables}
# each table's row key (the columns that name a row; as Rate tables' own save checks repeats)
KEYS = {"Warp_Crimp": ["Crimp line"], "Dye_Wastage": ["Dye type"], "Reed_Width": ["Fabric", "Finished (in)"],
        "Weaving_Types": ["Weave type"], "Warp_Sizing": ["Fabric", "Warp count"], "Yarn_Dyeing": ["Shade"],
        "Piece_Dye_Shades": ["Shade"], "Dye_Process": ["Fibres"], "Print_Methods": ["Print method"], "Finishing_Base": ["Weight"],
        "Finishing_Rates": ["Finish"], "Dobby_Charges": ["Type", "Value"], "Weft_Options": ["Weft (yarn dyed)"],
        "Class_Defaults": ["Weave group", "Route"], "Final_Wastage": ["Process"], "Mill_Tier": ["Mill tier"], "Quantity_Terms": ["Quantity band"],
        "Order_Slab": ["Order size"], "Mill_Sheet_Terms": ["Mill"], "Settings": ["Setting"]}
TABLES = [t for t in KEYS if t != "Settings"]       # the Rate card tables (E2; the cost table, 14 Dec 2026)
NOT_FIGURES = {"Basis", "Note"}                    # a row's words: never a figure of a card (its Basis is the figure's source)
ROLES_OFF = "Turn on user roles to go back to an earlier version of a mill's card: until then anyone could. Nothing was changed."


def _now():
    return store._now()


# ------------------------------------------------------------------ the cards in use
_lock = threading.Lock()
_state = {"key": None, "cards": {}, "latest": {}, "at": 0.0}
FRESH = 1.0         # seconds the cards read are taken as current without asking the store (a costing asks per row)


def _version():
    return store.get().version("rates")


def _read_all():
    if store.missing():
        return {}
    with store.get().tx() as c:
        return dmc.latest(c)


def _held():
    """{mill key: its newest version} (removed ones too), read again only when the rates move (a card's change moves them)."""
    if store.missing():
        return {}
    now = time.monotonic()
    with _lock:                 # asked per row by every costing: the store is asked at most once a second (a change here forgets)
        if _state["key"] is not None and now - _state["at"] < FRESH:
            return _state["latest"]
    try:
        key = _version()
    except store.StoreUnavailable:
        return _state["latest"]
    with _lock:
        if _state["key"] == key:
            _state["at"] = now
            return _state["latest"]
    got = _read_all()       # read only: the cards' move onto the cost table is run_once's, at start (cold review, 14 Dec 2026)
    with _lock:
        _state.update(key=key, latest=got, cards={k: v for k, v in got.items() if not v["removed"]}, at=now)
    return got


def cards():
    """{mill key: its card in use (its newest version)}: every mill with a card now."""
    _held()
    return _state["cards"]


def forget():
    with _lock:
        _state["key"] = None
    _memo.clear()


def to_key(x, have=None):
    """A mill's card key from a key or a name: a card's own key as it is (mills.mill_key is not idempotent: "express" keys
    to "expres"), else the mill key of the name. `have`: the cards to look in (default every card, removed ones too)."""
    x = str(x or "").strip()
    have = _held() if have is None else have
    return x if x in have else mills.mill_key(x)


def card_key(mill, have=None):
    """The key of the card a costing for this mill uses, or None (Standard rates). `mill`: a supplier as written (a
    vendor number in front, any spelling), or a card key. `have`: cards() read once by a caller costing many rows."""
    if mill is None or str(mill).strip() == "":
        return None
    have = cards() if have is None else have
    if not have:
        return None
    k = to_key(mill, have)
    return k if k in have else None


def label_of(key):
    """'Mill A's card' or 'Standard rates'."""
    c = cards().get(key) if key else None
    return f"{c['mill_name']}'s card" if c else STANDARD


def label_for(mill):
    return label_of(card_key(mill))


# ------------------------------------------------------------------ a card read into a costing
def _k(v):
    """A row-key value as compared: a figure by its value (40 and 40.0 are one), words as written."""
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return f"{float(v):g}"
    s = str(v if v is not None else "").strip()
    try:
        return f"{float(s):g}" if s and s.replace(".", "", 1).replace("-", "", 1).isdigit() else s
    except ValueError:
        return s


def row_key(sheet, row):
    return json.dumps([_k(row.get(c) if isinstance(row, dict) else row[c]) for c in KEYS[sheet]])


def _rows_of(sheet, df):
    """Standard's rows a card may change: every row (Settings: Finishing shrinkage only)."""
    return df[df["Setting"].astype(str).str.strip() == SHRINK] if sheet == "Settings" else df


def figure_columns(sheet, df):
    """The columns of a table a card may change: every column but the row's key and its words (Settings: Value only)."""
    if sheet == "Settings":
        return ["Value"]
    return [c for c in df.columns if c not in KEYS[sheet] and c not in NOT_FIGURES]


def _num_col(df, col):
    return pd.api.types.is_numeric_dtype(df[col])


def _same(a, b):
    try:
        if a is None or b is None or (isinstance(a, float) and a != a) or (isinstance(b, float) and b != b):
            return common.clean(a) == common.clean(b)
        return abs(float(a) - float(b)) < 1e-9
    except (TypeError, ValueError):
        return str(a).strip() == str(b).strip()


class CardMasters(dict):
    """The rate master as one mill's card reads it: Standard's tables with the card's figures over them. card_key and
    card_label say whose (masters.cost puts the label in its answer)."""
    card_key = None
    card_label = STANDARD


def apply(m, figures, key=None, label=None):
    """Standard's tables `m` with a card's figures over them (a new dict; `m` is not changed). A figure whose Standard
    row is gone is left out (the row follows Standard: it is not there)."""
    out = CardMasters(m)
    out.card_key, out.card_label = key, label or STANDARD
    for sheet, rows in (figures or {}).items():
        if sheet not in m or sheet not in KEYS or not rows:
            continue
        df = m[sheet].copy()
        at = {row_key(sheet, r): i for i, r in df.iterrows()}
        for k, ov in rows.items():
            i = at.get(k)
            if i is None:
                continue
            for col, v in (ov.get("values") or {}).items():
                if col not in df.columns:
                    continue
                if _num_col(df, col) and not pd.api.types.is_float_dtype(df[col]) and isinstance(v, float) and not float(v).is_integer():
                    df[col] = df[col].astype(float)
                if sheet == "Settings" or not _num_col(df, col):
                    df[col] = df[col].astype(object)
                df.at[i, col] = v
            if ov.get("basis") and "Basis" in df.columns:
                df["Basis"] = df["Basis"].astype(object)
                df.at[i, "Basis"] = ov["basis"]
        out[sheet] = df
    return out


_memo = {}


def masters_for_key(key, m=None):
    """The rates a costing for the mill with this card key uses: Standard (m, or the rate master in use) when key is None or
    has no card; else Standard with the card's figures over it, kept while neither changes."""
    m = m if m is not None else common.get_masters()
    c = cards().get(key) if key else None
    if c is None:
        return m
    mk = (id(m), c["id"])
    hit = _memo.get(mk)
    if hit is not None and hit[0] is m:
        return hit[1]
    got = apply(m, c["figures"], key, f"{c['mill_name']}'s card")
    if len(_memo) > 64:
        _memo.clear()
    _memo[mk] = (m, got)
    return got


def masters_for(mill, m=None, have=None):
    """The rates a costing for this mill uses (F5): its card when it has one, else Standard rates (m, or the rate master in
    use). The one rule every costing path follows. `have`: cards() read once by a caller costing many rows."""
    return masters_for_key(card_key(mill, have), m)


def label_of_masters(m):
    return getattr(m, "card_label", STANDARD)


def mill_of_row(r):
    """The mill a Right cost row's costing is for (F5): a quote's Supplier, else its upload's Mill (rates_mill); a purchase's
    mill named on its row (the one most of its metres came from)."""
    return (r or {}).get("rates_mill") or (r or {}).get("supplier") or ""


def masters_for_row(r, m=None):
    """The rates a Right cost row is costed on again (What-if, a break-up, a brief on another price): its mill's card or
    Standard rates, as its should-cost was worked out."""
    return masters_for(mill_of_row(r), m)


# ------------------------------------------------------------------ what a card differs in
def differ(figures, m=None):
    """{"total": figures that differ from Standard now, "by_chip": {chip: n}, "by_table": {table: n}} (answer 38)."""
    m = m if m is not None else common.get_masters()
    by_table = {}
    for sheet, rows in (figures or {}).items():
        if sheet not in m or sheet not in KEYS:
            continue
        std = _rows_of(sheet, m[sheet])
        at = {row_key(sheet, r): r for _, r in std.iterrows()}
        n = 0
        for k, ov in rows.items():
            r = at.get(k)
            if r is None:
                continue
            n += sum(1 for col, v in (ov.get("values") or {}).items() if col in r.index and not _same(v, r[col]))
        if n:
            by_table[sheet] = n
    by_chip = {}
    for t, n in by_table.items():
        by_chip[CHIP_OF[t]] = by_chip.get(CHIP_OF[t], 0) + n
    return {"total": sum(by_table.values()), "by_chip": by_chip, "by_table": by_table}


def differ_words(name, n):
    return f"{name}'s card: {n} {'rate differs' if n == 1 else 'rates differ'} from Standard."


# ------------------------------------------------------------------ the screens' views
def _chips():
    return [{"key": k, "label": label, "tables": tables} for k, label, tables in CHIPS]


def _summary(c, m):
    d = differ(c["figures"], m)
    return {"key": c["mill_key"], "name": c["mill_name"], "label": f"{c['mill_name']}'s card", "version": c["id"],
            "saved_by": c["saved_by"], "saved_at": c["saved_at"], "differ": d["total"], "by_chip": d["by_chip"],
            "words": differ_words(c["mill_name"], d["total"])}


def list_cards():
    """The Mill picker (picture 03): Standard rates first ("every other mill"), then each mill with a card, with its count of
    rates that differ; the chips."""
    m = common.get_masters()
    have = sorted(cards().values(), key=lambda c: c["mill_name"].lower())
    return {"standard": {"key": STANDARD_KEY, "label": STANDARD, "note": "every other mill"},
            "cards": [_summary(c, m) for c in have], "chips": _chips(), "tables": TABLES, "setting": SHRINK,
            "rule": "A mill's card holds only the figures changed on it; every other figure, and any new row, follows Standard rates."}


def _table_view(sheet, std, card_df, ov_rows):
    """One table of a chip: Standard's rows, the card's, and each figure's difference ("same" where equal)."""
    std = _rows_of(sheet, std).reset_index(drop=True)
    card_df = _rows_of(sheet, card_df).reset_index(drop=True)
    figs = figure_columns(sheet, std)
    cols = [str(c) for c in std.columns]
    if sheet == "Settings":
        cols = ["Setting", "Value", "Basis", "Note"]
    rows, n = [], 0
    for i, r in std.iterrows():
        k = row_key(sheet, r)
        cr = card_df.iloc[i]
        cells = {}
        for col in figs:
            a, b = common.clean(r[col]), common.clean(cr[col])
            same = _same(b, a)
            diff = None
            if not same:
                n += 1
                try:
                    diff = round(float(b) - float(a), 6)
                except (TypeError, ValueError):
                    diff = None
            cells[col] = {"standard": a, "card": b, "same": same, "diff": diff}
        ov = ov_rows.get(k)
        std_basis = str(r["Basis"]) if "Basis" in std.columns else "Settings"
        rows.append({"key": json.loads(k), "cells": cells, "changed": any(not x["same"] for x in cells.values()),
                     "standard_basis": std_basis, "basis": (ov or {}).get("basis") or std_basis,
                     "standard": [common.clean(r[c]) if c in std.columns else (std_basis if c == "Basis" else None) for c in cols],
                     "card": [common.clean(cr[c]) if c in card_df.columns else ((ov or {}).get("basis") or std_basis if c == "Basis" else None) for c in cols]})
    return {"table": sheet, "label": "Finishing shrinkage" if sheet == "Settings" else _label(sheet), "columns": cols, "keys": KEYS[sheet],
            "figures": figs, "rows": rows, "differ": n}


def _label(sheet):
    from rules import rates
    return rates.TABLES.get(sheet, sheet)


def view(key, chip=None):
    """A card's tables, chip by chip, each figure with Standard's beside it and the difference (answer 2 of GP's before the
    build: a third column, "same" in grey where equal); key "standard": Standard's own tables. rates_version: the rate
    version Standard's figures were read at (a mill's sheet sends it back on Save: a Standard saved meanwhile is a 409)."""
    at, m = common.get_masters_at()
    if key in (None, "", STANDARD_KEY):
        c, cm, name = None, m, STANDARD
    else:
        c = cards().get(to_key(key))
        if c is None:
            raise common.Refused(404, f"{key} has no card of its own: its costings use Standard rates")
        cm, name = masters_for_key(c["mill_key"], m), c["mill_name"]
    want = [x for x in CHIPS if chip in (None, "", x[0])]
    if not want:
        raise common.Refused(404, f"There is no chip {chip!r} on the Rate card")
    figs = (c or {}).get("figures") or {}
    chips = []
    for ck, label, tables in want:
        tv = [_table_view(t, m[t], cm[t], figs.get(t) or {}) for t in tables if t in m]
        chips.append({"key": ck, "label": label, "tables": tv, "differ": sum(t["differ"] for t in tv)})
    d = differ(figs, m)
    out = {"key": c["mill_key"] if c else STANDARD_KEY, "label": f"{name}'s card" if c else STANDARD, "name": name, "chips": chips,
           "differ": d["total"], "by_chip": d["by_chip"], "words": differ_words(name, d["total"]) if c else None,
           "version": c["id"] if c else None, "saved_by": (c or {}).get("saved_by"), "saved_at": (c or {}).get("saved_at"),
           "rates_version": at}
    return out


def supplier_list():
    """The mills a card may be added for (answer 40: the supplier list): every mill of the purchase history and every mill
    named on a quote, one line a mill (by mill key), with whether it has a card."""
    import data_purchases as dp
    names = {}
    with store.get().tx() as c:
        for r in dp.mills(c).values():
            names.setdefault(mills.mill_key(r["name"]), []).append(mills.display_name(r["name"]))
        for (s,) in c.all("SELECT DISTINCT supplier FROM quote WHERE removed_at IS NULL AND supplier IS NOT NULL AND supplier <> ''"):
            names.setdefault(mills.mill_key(s), []).append(mills.display_name(s))
    have = cards()
    out = []
    for k, ns in names.items():
        if not k:
            continue
        name = max(set(ns), key=lambda n: (ns.count(n), len(n)))
        out.append({"key": k, "name": name, "has_card": k in have})
    return sorted(out, key=lambda x: x["name"].lower())


# ------------------------------------------------------------------ changes
def _rates_version(c):
    got = c.one("SELECT max(id) FROM rate_version")
    return int(got[0]) if got and got[0] is not None else None


def _after(reason):
    forget()
    common._cache.pop("#rates", None)
    try:
        from rules import brain
        brain.ensure(reason)            # the purchases costed again where a card moved them (F7)
    except Exception:
        pass


def _audit_label():
    from foundation import audit
    audit.ENTITIES.setdefault(AUDIT, "Mill rate cards")


_audit_label()


def _seen_or_409(cur, in_use_id):
    if in_use_id in (None, ""):
        return
    try:
        seen = int(in_use_id)
    except (TypeError, ValueError):
        raise common.Refused(400, "Say which version of the card you saw by its number")
    if cur is None or cur["id"] != seen:
        raise common.Refused(409, "The card was saved again since you looked" + (f" (by {cur['saved_by'] or 'someone'}, {cur['saved_at']})" if cur else "")
                             + ". Look again before saving. Nothing was changed.")


def copied_figures(figures, src_name, m=None):
    """A card's figures to copy onto a new card (D3, GP 11 Dec 2026): only those that differ from Standard now (a figure
    Standard has since come to equal, or a row Standard no longer has, is left out: the card rule), each copied row's
    source "Copied from <mill>". Finishing shrinkage too."""
    m = m if m is not None else common.get_masters()
    out = {}
    for sheet, rows in (figures or {}).items():
        if sheet not in m or sheet not in KEYS:
            continue
        at = {row_key(sheet, r): r for _, r in _rows_of(sheet, m[sheet]).iterrows()}
        mine = {}
        for k, ov in (rows or {}).items():
            r = at.get(k)
            if r is None:
                continue
            values = {col: v for col, v in (ov.get("values") or {}).items() if col in r.index and not _same(v, common.clean(r[col]))}
            if values:
                mine[k] = {"values": values, "basis": f"Copied from {src_name}"}
        if mine:
            out[sheet] = mine
    return out


def add(payload, who=""):
    """+ Create new (F2; D3, GP 11 Dec 2026): the mill, chosen from the supplier list, gets a card. copy_from empty (or
    "standard"): copied from Standard rates that day, holding no figure of its own yet, so every costing for it stays the
    same until a figure is changed on it. copy_from a mill with a card: that card's figures that differ from Standard,
    its Finishing shrinkage too, as the new card's first version, each row's source "Copied from <mill>"."""
    from foundation import audit
    payload = payload or {}
    mill = str(payload.get("mill") or "").strip()
    if not mill:
        raise common.Refused(400, "Choose the mill from the supplier list")
    known = {x["key"]: x for x in supplier_list()}
    key = mill if mill in known else mills.mill_key(mill)          # a supplier key as it is (mill_key is not idempotent)
    if key not in known:
        raise common.Refused(400, f"{mill} is not on the supplier list (a mill bought from or quoted by). Nothing was added.")
    name = known[key]["name"]
    src = str(payload.get("copy_from") or "").strip()
    figures, words, src_id = {}, "Standard rates", None
    if src and src.lower() not in (STANDARD_KEY, STANDARD.lower()):
        have = cards()
        sk = to_key(src, have)
        sc = have.get(sk)
        if sc is None:
            raise common.Refused(400, f"{src} has no card to copy from. Nothing was added.")
        if sk == key:
            raise common.Refused(400, f"{name} cannot be copied from its own card. Nothing was added.")
        m = common.get_masters()
        figures, words, src_id = copied_figures(sc["figures"], sc["mill_name"], m), f"{sc['mill_name']}'s card", sc["id"]
        try:
            masters_mod.cost(dict(masters_mod.EXAMPLE_ROW), apply(m, figures, key))
        except Exception as e:
            raise common.Refused(400, f"Not added: {words} can no longer cost a fabric on today's Standard rates ({str(e)[:200]})")
    with store.get().tx(write=dmc.KIND) as c:
        latest = dmc.latest(c)
        cur = latest.get(key)
        if cur is not None and not cur["removed"]:
            raise common.Refused(409, f"{name} has a card already. Nothing was added.")
        if src_id is not None:
            now = latest.get(to_key(src, latest))
            if now is None or now["removed"] or now["id"] != src_id:
                raise common.Refused(409, f"{words} was saved again meanwhile: try again. Nothing was added.")
        vid = dmc.add(c, key, name, figures, False, "added", "", f"Card added for {name}, copied from {words}", _rates_version(c), who, _now())
        audit.record(AUDIT, key, "card added", None, {"mill": name, "version": vid, "copied_from": words}, who=who, c=c)
    _after(f"a rate card added for {name}")
    return dict(view(key), added=True)


def _rows_payload(t):
    """A table as sent: {"rows": [{column: value}]} or {"columns": [...], "rows": [[...]]}."""
    rows = (t or {}).get("rows") or []
    cols = (t or {}).get("columns")
    if cols is not None:
        return [dict(zip([str(c) for c in cols], r)) for r in rows]
    if not all(isinstance(r, dict) for r in rows):
        raise common.Refused(400, "Send each table's rows with their columns")
    return rows


def _value(sheet, std, col, v, n):
    """A figure sent for a card, checked (Indian commas allowed). n: the row as named in a refusal (its number, or
    "row 3 (Plain / Yarn Dyed)")."""
    from rules import rates
    n = n if isinstance(n, str) else f"row {n}"
    if v is None or str(v).strip() == "":
        raise common.Refused(400, f"{_label(sheet)}: '{col}' is blank in {n}: a mill's card changes figures, it leaves none out")
    numeric = (sheet == "Settings") or _num_col(std, col)
    if not numeric:
        return str(v).strip()
    x = rates.typed_number(v)          # the one rule for a typed figure (commas only as real Indian or Western grouping)
    if x is None:
        raise common.Refused(400, f"{_label(sheet)}: '{col}' needs a number in {n}")
    x = float(x)
    if sheet == "Settings":
        if not 0 <= x < 0.5:
            raise common.Refused(400, "Finishing shrinkage is a share of the length: 0 or more and under 0.5 (0.045 is 4.5%)")
        return x
    if col in rates.NOT_BELOW_ZERO.get(sheet, ()) and x < 0:
        raise common.Refused(400, f"{_label(sheet)}: '{col}' cannot be below zero ({n})")
    if col in rates.ABOVE_ZERO.get(sheet, ()) and x <= 0:
        raise common.Refused(400, f"{_label(sheet)}: '{col}' must be above zero ({n}): a rate of 0 cannot be right")
    return int(x) if x.is_integer() and pd.api.types.is_integer_dtype(std[col]) else x


def save_chip(key, chip, payload, who=""):
    """Edit with a mill picked (F7): one chip's tables on that mill's card, saved as one version, all its tables or none
    (answer 38). Each row is Standard's row by its key; a figure equal to Standard's follows Standard (it is not kept); a
    changed figure needs its source (answer 25: the row's Basis as sent, else payload.source). payload.in_use_id: the
    version the person saw (a newer save meanwhile is refused, 409)."""
    from foundation import audit
    payload = payload or {}
    spec = next((x for x in CHIPS if x[0] == chip), None)
    if spec is None:
        raise common.Refused(404, f"There is no chip {chip!r} on the Rate card")
    if key in (None, "", STANDARD_KEY):
        raise common.Refused(400, "Standard rates are edited on the Rate card with Standard picked (each table's own Edit)")
    mk = to_key(key)
    cur = cards().get(mk)
    if cur is None:
        raise common.Refused(404, f"{key} has no card of its own. Add the mill's card first.")
    tables = payload.get("tables") or {}
    if not isinstance(tables, dict) or not tables:
        raise common.Refused(400, "Send the chip's tables")
    extra = [t for t in tables if t not in spec[2]]
    if extra:
        raise common.Refused(400, f"{', '.join(map(str, extra))} {'is' if len(extra) == 1 else 'are'} not on the {spec[1]} chip")
    source = str(payload.get("source") or "").strip()[:300]
    m = common.get_masters()
    figures = json.loads(json.dumps(cur["figures"]))
    changed_rows = []
    for sheet, t in tables.items():
        std = m[sheet]
        rows_std = _rows_of(sheet, std)
        at = {row_key(sheet, r): r for _, r in rows_std.iterrows()}
        figs = figure_columns(sheet, std)
        mine = dict(figures.get(sheet) or {})
        for n, row in enumerate(_rows_payload(t), start=1):
            if not isinstance(row, dict):
                raise common.Refused(400, "Send each table's rows with their columns")
            if any(c not in row for c in KEYS[sheet]):
                raise common.Refused(400, f"{_label(sheet)}: row {n} does not say which row it is ({' / '.join(KEYS[sheet])})")
            k = row_key(sheet, row)
            r = at.get(k)
            if r is None:
                raise common.Refused(400, f"{_label(sheet)}: '{' / '.join(json.loads(k))}' is not a row of Standard rates. A mill's card "
                                          "changes Standard's figures; a new row is added to Standard rates.")
            values = {}
            for col in figs:
                if col not in row:
                    continue
                v = _value(sheet, std, col, row[col], n)
                if not _same(v, common.clean(r[col])):
                    values[col] = v
            if not values:
                mine.pop(k, None)           # every figure as Standard's: the row follows Standard
                continue
            std_basis = str(r["Basis"]).strip() if "Basis" in r.index else ""
            sent = str(row.get("Basis") or "").strip()[:300]
            was = mine.get(k)
            if sent and sent != std_basis:
                basis = sent
            elif source:
                basis = source
            elif was and was.get("values") == values and was.get("basis"):
                basis = was["basis"]
            else:
                raise common.Refused(400, f"Say where the new figure for {_label(sheet)}, '{' / '.join(json.loads(k))}' comes from "
                                          "(its source: the mill's letter, a cost sheet, a meeting). Nothing was saved.")
            mine[k] = {"values": values, "basis": basis}
            changed_rows.append(f"{sheet}: {' / '.join(json.loads(k))}")
        if mine:
            figures[sheet] = mine
        else:
            figures.pop(sheet, None)
    if figures == cur["figures"]:
        return dict(view(mk, chip), saved=False, words="Nothing on this chip differs from what the card holds: nothing was saved.")
    trial = apply(m, figures, mk)
    try:
        masters_mod.lists(trial)
        masters_mod.cost(dict(masters_mod.EXAMPLE_ROW), trial)
    except Exception as e:
        raise common.Refused(400, f"Not saved: with this change the example fabric can no longer be costed on the card ({e})")
    with store.get().tx(write=dmc.KIND) as c:
        now = dmc.latest(c).get(mk)
        _seen_or_409(now, payload.get("in_use_id"))
        if now is None or now["removed"]:
            raise common.Refused(409, "The card was removed since you looked. Nothing was changed.")
        _seen_or_409(now, cur["id"])          # saved meanwhile (since this save read the card): refused, never written over
        reason = f"{spec[1]} saved on {cur['mill_name']}'s card"
        vid = dmc.add(c, mk, cur["mill_name"], figures, False, "chip saved", chip, reason, _rates_version(c), who, _now())
        audit.record(AUDIT, mk, "chip saved", {"version": now["id"], "tables": {t: now["figures"].get(t) for t in tables}},
                     {"version": vid, "chip": chip, "tables": {t: figures.get(t) for t in tables}}, who=who, c=c)
    _after(f"{cur['mill_name']}'s rate card")
    return dict(view(mk, chip), saved=True, version=vid)


SAVE_TABLES = TABLES + ["Settings"]        # the sheet's Save (D2): every card table, and Finishing shrinkage


def _row_words(k):
    return " / ".join(json.loads(k))


STD_MOVED = "Standard rates were saved meanwhile: reload the sheet, then enter your change again. Nothing was saved."


def save(key, payload, who=""):
    """The mill's sheet saved (D2, GP 11 Dec 2026; POST /api/mill-cards/{key}/save): every changed table in one card
    version, all or none. payload: {tables: {sheet: rows}, source, in_use_id, check}; rows: [{column: value}] or {columns,
    rows}. Settings: the Finishing shrinkage row only. Each row is Standard's row by its key; a figure equal to Standard's
    is not kept (the row follows Standard); a figure changed from what the card held needs the source, written as the
    row's Basis (a Basis typed on the row, other than Standard's and the card's, is its own source); a row not changed
    keeps its source. A Placeholder row so changed is no longer one (GP's answer 2a): the answer lists those rows
    (placeholders_cleared). A row not sent keeps what the card holds (the page sends only rows with a changed figure).
    A newer save of the card since in_use_id: 409, as today; base_version (the rate version the sheet read, GET's
    rates_version): Standard rates saved since then is a 409 too (STD_MOVED). check: true: everything checked,
    nothing saved; the answer lists every refusal."""
    from foundation import audit
    payload = payload or {}
    check = bool(payload.get("check"))
    if key in (None, "", STANDARD_KEY):
        raise common.Refused(400, "Standard rates are saved with PUT /api/tables")
    mk = to_key(key)
    cur = cards().get(mk)
    if cur is None:
        raise common.Refused(404, f"{key} has no card of its own. Add the mill's card first.")
    tables = payload.get("tables") or {}
    if not isinstance(tables, dict) or not tables:
        raise common.Refused(400, "Send the sheet's tables: {tables: {sheet: rows}}")
    source = str(payload.get("source") or "").strip()[:300]
    from rules import rates
    seen = rates.base_seen(payload)         # the rate version the sheet read Standard's figures at
    at, m = common.get_masters_at()
    rates.check_base(seen, at, STD_MOVED)
    figures = json.loads(json.dumps(cur["figures"]))
    refusals, cleared, changed = [], [], []

    def refuse(sheet, words):
        refusals.append({"table": sheet, "label": _label(sheet) if sheet else "", "detail": words})

    for sheet, t in tables.items():
        if sheet not in SAVE_TABLES or sheet not in m:
            refuse(sheet, f"{sheet} is not a table of a mill's card")
            continue
        try:
            rows = _rows_payload(t if isinstance(t, dict) else {"rows": t})
            std = m[sheet]
            at = {row_key(sheet, r): r for _, r in _rows_of(sheet, std).iterrows()}
            figs = figure_columns(sheet, std)
            mine = dict(figures.get(sheet) or {})
            for n, row in enumerate(rows, start=1):
                if not isinstance(row, dict):
                    raise common.Refused(400, "Send each table's rows with their columns")
                if any(c not in row for c in KEYS[sheet]):
                    raise common.Refused(400, f"{_label(sheet)}: row {n} does not say which row it is ({' / '.join(KEYS[sheet])})")
                k = row_key(sheet, row)
                r = at.get(k)
                if r is None:
                    if sheet == "Settings":
                        raise common.Refused(400, f"A mill's card holds one setting, {SHRINK}: '{_row_words(k)}' stays one for every mill")
                    raise common.Refused(400, f"{_label(sheet)}: '{_row_words(k)}' is not a row of Standard rates. A mill's card "
                                              "changes Standard's figures; a new row is added to Standard rates.")
                name = f"row {n} ({_row_words(k)})"
                was = mine.get(k)
                values = {}
                for col in figs:
                    if col not in row:              # a column not sent keeps what the card holds (merged, not replaced)
                        if col in ((was or {}).get("values") or {}):
                            values[col] = was["values"][col]
                        continue
                    v = _value(sheet, std, col, row[col], name)
                    if not _same(v, common.clean(r[col])):
                        values[col] = v
                if not values:
                    mine.pop(k, None)           # every figure as Standard's: the row follows Standard
                    continue
                std_basis = str(r["Basis"]).strip() if "Basis" in r.index else ""
                was_basis = (was or {}).get("basis") or ""
                if was and was.get("values") == values:
                    continue                    # as the card holds it: its source kept
                sent = str(row.get("Basis") or "").strip()[:300]
                if sent and sent not in (std_basis, was_basis):
                    basis = sent
                elif source:
                    basis = source
                else:
                    raise common.Refused(400, f"Say where the new figure for {_label(sheet)}, '{_row_words(k)}' comes from "
                                              "(its source: the mill's letter, a cost sheet, a meeting). Nothing was saved.")
                if (was_basis or std_basis).startswith("Placeholder") and not basis.startswith("Placeholder"):
                    cleared.append({"table": sheet, "label": _label(sheet), "row": _row_words(k), "basis_was": was_basis or std_basis})
                mine[k] = {"values": values, "basis": basis}
            if mine:
                figures[sheet] = mine
            else:
                figures.pop(sheet, None)
            if figures.get(sheet) != cur["figures"].get(sheet):
                changed.append(sheet)
        except common.Refused as e:
            refuse(sheet, e.detail)
    for sheet in changed:                       # each changed table alone on the card, then all together
        if any(r["table"] == sheet for r in refusals):
            continue
        alone = dict(cur["figures"])
        if figures.get(sheet):
            alone[sheet] = figures[sheet]
        else:
            alone.pop(sheet, None)
        try:
            trial = apply(m, alone, mk)
            masters_mod.lists(trial)
            masters_mod.cost(dict(masters_mod.EXAMPLE_ROW), trial)
        except Exception as e:
            refuse(sheet, f"{_label(sheet)}: with this change the example fabric can no longer be costed on the card ({e})")
    if not refusals and len(changed) > 1:
        try:
            trial = apply(m, figures, mk)
            masters_mod.lists(trial)
            masters_mod.cost(dict(masters_mod.EXAMPLE_ROW), trial)
        except Exception as e:
            refuse(None, f"{', '.join(_label(t) for t in changed)} together: the example fabric can no longer be costed on the card ({e})")
    if check:
        return {"ok": not refusals, "refusals": refusals, "placeholders_cleared": cleared, "changed": changed,
                "in_use_id": cur["id"], "differ": differ(figures, m)["total"]}
    if refusals:
        raise common.Refused(400, "Not saved: " + " ".join(r["detail"].replace(" Nothing was saved.", "").rstrip(".") + "." for r in refusals)
                             + " Nothing was saved.")
    if not changed:
        return dict(view(mk), saved=False, placeholders_cleared=[], words="Nothing differs from what the card holds: nothing was saved.")
    with store.get().tx(write=dmc.KIND) as c:
        now = dmc.latest(c).get(mk)
        _seen_or_409(now, payload.get("in_use_id"))
        if now is None or now["removed"]:
            raise common.Refused(409, "The card was removed since you looked. Nothing was changed.")
        _seen_or_409(now, cur["id"])          # saved meanwhile (since this save read the card): refused, never written over
        if seen is not None and _rates_version(c) != seen:
            raise common.Refused(409, STD_MOVED)
        reason = f"Card saved for {cur['mill_name']}: {', '.join(changed)}"
        vid = dmc.add(c, mk, cur["mill_name"], figures, False, "card saved", "", reason, _rates_version(c), who, _now())
        audit.record(AUDIT, mk, "card saved", {"version": now["id"], "tables": {t: now["figures"].get(t) for t in changed}},
                     {"version": vid, "tables": {t: figures.get(t) for t in changed}}, who=who, c=c)
    _after(f"{cur['mill_name']}'s rate card")
    return dict(view(mk), saved=True, version=vid, tables=changed, placeholders_cleared=cleared)


def card_drafts_ok(d):
    """A mill cost sheet draft a card can take: a figure of a row Standard rates hold, on a card table (answer 28; a yarn rate
    is Standard's for every mill, and a card does not add a row)."""
    return d.get("table") in TABLES and not d.get("new_row")


def plan_drafts(key, drafts):
    """Mill cost sheet drafts ticked for a mill with a card (answer 28), checked and nothing written: the card's figures with
    them, and what changes (as words); write_drafts writes it as one version, never into Standard rates. Each draft: table,
    match {key column: value}, col, proposed, mills. Refused (400) when the card could no longer cost a fabric."""
    mk = to_key(key)
    cur = cards().get(mk)
    if cur is None:
        raise common.Refused(409, f"{key} has no card now: look at the drafts again. Nothing was applied.")
    m = common.get_masters()
    figures = json.loads(json.dumps(cur["figures"]))
    today = f"{clock.today_india():%d %b %Y}"          # kept in the card's Basis: its form as before
    log, chips = [], set()
    for d in drafts:
        sheet = d["table"]
        if not card_drafts_ok(d):
            continue
        std = m[sheet]
        hit = std
        for c, v in d["match"].items():
            hit = hit[hit[c].map(_k) == _k(v)]
        if hit.empty:
            continue
        r = hit.iloc[0]
        k = row_key(sheet, r)
        mine = figures.setdefault(sheet, {})
        was = mine.get(k) or {"values": {}, "basis": ""}
        values = dict(was["values"])
        v = float(d["proposed"])
        if _same(v, common.clean(r[d["col"]])):
            values.pop(d["col"], None)
        else:
            values[d["col"]] = v
        who_mills = ", ".join(sorted(set(d.get("mills") or ["unnamed mill"])))
        if values:
            mine[k] = {"values": values, "basis": f"Mill cost sheet ({who_mills}), {today}"}
        else:
            mine.pop(k, None)
        if not mine:
            figures.pop(sheet, None)
        chips.add(CHIP_OF.get(sheet, ""))
        show = (lambda x: f"{x * 100:.1f}%") if d.get("pct") else (lambda x: f"Rs {x:g}")
        log.append(f"{d['label']}: {show(float(d['now']))} to {show(v)} on {cur['mill_name']}'s card")
    if not log or figures == cur["figures"]:
        return {"key": mk, "cur": cur, "figures": None, "log": [], "chips": chips}
    try:
        masters_mod.cost(dict(masters_mod.EXAMPLE_ROW), apply(m, figures, mk))     # the card must still cost a fabric
    except Exception as e:
        raise common.Refused(400, f"Not applied, nothing changed: with these drafts {cur['mill_name']}'s card can no longer cost a fabric ({e})")
    return {"key": mk, "cur": cur, "figures": figures, "log": log, "chips": chips}


def write_drafts(plans, who=""):
    """plan_drafts plans (each with its "reason") written in one transaction, one version a card: all or none (refused,
    409, when a card was saved since its plan read it). What changed, as words."""
    from foundation import audit
    plans = [p for p in plans if p["figures"]]
    if not plans:
        return []
    log = []
    with store.get().tx(write=dmc.KIND) as c:
        latest = dmc.latest(c)
        for p in plans:
            now, cur = latest.get(p["key"]), p["cur"]
            if now is None or now["removed"] or now["id"] != cur["id"]:
                raise common.Refused(409, f"{cur['mill_name']}'s card was saved again meanwhile: look at the drafts again. Nothing was applied.")
        for p in plans:
            cur = p["cur"]
            vid = dmc.add(c, p["key"], cur["mill_name"], p["figures"], False, "cost sheet drafts", ",".join(sorted(x for x in p["chips"] if x)),
                          (p.get("reason") or "Mill cost sheet drafts applied")[:500], _rates_version(c), who, _now())
            audit.record(AUDIT, p["key"], "cost sheet drafts", {"version": cur["id"]}, {"version": vid, "applied": p["log"]}, who=who, c=c)
            log += p["log"]
    _after("mill cost sheet drafts on a mill's rate card")
    return log


def remove(key, payload=None, who=""):
    """Remove a mill's card (answer 39, do:edit_rates): the mill goes back to Standard rates; the card stays in its versions."""
    from foundation import audit
    mk = to_key(key)
    cur = cards().get(mk)
    if cur is None:
        raise common.Refused(404, f"{key} has no card to remove")
    with store.get().tx(write=dmc.KIND) as c:
        now = dmc.latest(c).get(mk)
        _seen_or_409(now, (payload or {}).get("in_use_id"))
        if now is None or now["removed"]:
            raise common.Refused(409, "The card was removed already. Nothing was changed.")
        _seen_or_409(now, cur["id"])          # saved meanwhile (since this removal read the card): refused
        vid = dmc.add(c, mk, cur["mill_name"], cur["figures"], True, "removed", "", f"{cur['mill_name']}'s card removed: back to Standard rates",
                      _rates_version(c), who, _now())
        audit.record(AUDIT, mk, "card removed", {"version": now["id"]}, {"version": vid, "removed": True}, who=who, c=c)
    _after(f"{cur['mill_name']}'s rate card removed")
    return {"removed": True, "version": vid, "key": mk,
            "words": f"{cur['mill_name']}'s costings use Standard rates again. Its card is kept in its versions."}


def versions(key, limit=50, headers=None):
    """A mill's card versions, newest first (who, when, what), and whether this person may go back."""
    from rules import access, rate_versions
    mk = to_key(key)
    limit = max(1, min(200, int(limit or 50)))
    with store.get().tx() as c:
        got, n = dmc.versions(c, mk, limit), dmc.count(c, mk)
    if not got:
        raise common.Refused(404, f"{key} has never had a card")
    m = common.get_masters()
    p = access.person(headers or {}) if headers is not None else None
    can = bool(p and p["on"] and p["let_in"] and "do:restore_rates" in p["allowed"])
    names = access.names_of(v["saved_by"] for v in got)          # who saved it: by name on screen, the address in its hover (GP, 13 Dec 2026)
    rows = [{"id": v["id"], "saved_at": v["saved_at"], "saved_words": rate_versions.when_words(v["saved_at"]), "by": v["saved_by"],
             "by_name": names.get((v["saved_by"] or "").lower(), ""),
             "action": v["action"], "chip": v["chip"], "reason": v["reason"], "removed": v["removed"], "differ": differ(v["figures"], m)["total"],
             "same_as_in_use": v["figures"] == got[0]["figures"] and v["removed"] == got[0]["removed"]} for v in got]
    return {"key": mk, "name": got[0]["mill_name"], "in_use": rows[0], "earlier": rows[1:], "count": n, "more": n > len(rows),
            "removed": got[0]["removed"], "can_go_back": can, "roles_on": access.enforced()}


def restore(key, payload, who=""):
    """Go back on a mill's card (do:restore_rates): an earlier version's figures copied in as a new version (a removed card
    comes back). payload: version_id, in_use_id (the version the person saw in use; a newer save meanwhile is refused)."""
    from foundation import audit
    from rules import rate_versions
    payload = payload or {}
    mk = to_key(key)
    try:
        vid = int(payload.get("version_id"))
        seen = int(payload.get("in_use_id"))
    except (TypeError, ValueError):
        raise common.Refused(400, "Say which version to go back to, and the one in use you saw, by their numbers")
    m = common.get_masters()
    with store.get().tx(write=dmc.KIND) as c:
        old = dmc.version(c, vid)
        if old is None or old["mill_key"] != mk:
            raise common.Refused(404, f"There is no version {vid} of this card")
        cur = dmc.latest(c).get(mk)
        if cur is None or cur["id"] != seen:
            raise common.Refused(409, "The card was saved again since you looked. Look again before going back. Nothing was changed.")
        if vid == cur["id"]:
            raise common.Refused(400, "That version is the one in use already. Nothing was changed.")
        if old["removed"]:
            raise common.Refused(400, "That version removed the card: remove it instead. Nothing was changed.")
        if old["figures"] == cur["figures"] and not cur["removed"]:
            raise common.Refused(400, "That version holds the same figures as the one in use. Nothing was changed.")
        try:
            masters_mod.cost(dict(masters_mod.EXAMPLE_ROW), apply(m, old["figures"], mk))
        except Exception as e:
            raise common.Refused(400, f"That version cannot cost a fabric on today's Standard rates ({str(e)[:200]}). Nothing was changed.")
        reason = f"Gone back to version {vid} (saved {rate_versions.when_words(old['saved_at'])}{' by ' + old['saved_by'] if old['saved_by'] else ''})"
        new = dmc.add(c, mk, cur["mill_name"], old["figures"], False, "gone back", old["chip"], reason, _rates_version(c), who, _now())
        audit.record(AUDIT, mk, "gone back", {"version": cur["id"], "removed": cur["removed"]}, {"version": new, "copy_of": vid}, who=who, c=c)
    _after(f"{cur['mill_name']}'s rate card gone back to an earlier version")
    return {"done": True, "version": new, "copy_of": vid, "was": cur["id"], "reason": reason,
            "words": f"{cur['mill_name']}'s card is now version {vid}'s figures, kept as version {new}. Version {cur['id']} is kept too."}


# ------------------------------------------------------------------ the cost table (GP, 14 Dec 2026; brief M9)
MOVE_ACTION = "cost table"
MOVE_WHO = "RightPrice (cost table, 14 Dec 2026)"


def _move_reason(name, carried, dropped, rekeyed=()):
    words = [f"{name}'s card moved onto GP's cost table (14 Dec 2026): {len(carried)} figure(s) carried over"]
    if rekeyed:
        words.append("rows moved to the weave types: " + "; ".join(f"{mv['table']} {mv['row']} -> {' and '.join(mv['to'])}"
                                                                  + (" (clash: another row kept)" if mv["clash"] else "") for mv in rekeyed))
    if dropped:
        words.append(f"{len(dropped)} dropped (their tables or columns are no longer read): "
                     + "; ".join(f"{d['table']} {d['row']} {d['column']} {d['figure']}" for d in dropped))
    else:
        words.append("none dropped")
    return ", ".join(words)


MOVE_STEP = "091_mill_cards_cost_table.py"        # recorded in schema_migration once done (as rules/mill_rekey.py's step)


def _move(c, who):
    """Within the rates' write transaction: each card holding a figure the cost table drops or re-keys gets one new version."""
    moved = []
    rv = _rates_version(c)
    for key, cur in dmc.latest(c).items():
        if cur["removed"] or not cost_table.needs_card_move(cur["figures"]):
            continue
        rekeyed = []
        new, carried, dropped = cost_table.card_figures(cur["figures"], rekeyed)
        dmc.add(c, key, cur["mill_name"], new, False, MOVE_ACTION, "", _move_reason(cur["mill_name"], carried, dropped, rekeyed), rv,
                who, _now())
        moved.append(cur["mill_name"])
    return moved


def move_to_cost_table(who=MOVE_WHO):
    """The one-time move of the mill cards onto GP's cost table (brief M9), at start beside the rate master's own move
    (server.py's lifespan; masters.up_to_date moves the rate master on its first read): each card holding a figure the cost
    table drops or re-keys (cost_table.card_figures) gets one new version, the figures whose rows keep their key carried over
    (Yarn_Dyeing's renamed shades under their new names), the rest dropped and named in the version's reason. Never on a read
    of the cards. Done once: recorded as MOVE_STEP in schema_migration under the rates' lock, so a second run (another start,
    another process at the same time) writes nothing. Returns the cards moved ([] when done already)."""
    if store.missing():
        return []
    with store.get().tx(write=dmc.KIND) as c:
        if c.one("SELECT name FROM schema_migration WHERE name = %s", (MOVE_STEP,)):
            return []
        moved = _move(c, who)
        c.run("INSERT INTO schema_migration (name, applied_at) VALUES (%s, %s)", (MOVE_STEP, store._now()))
    if moved:
        with _lock:
            _state["key"] = None
        _memo.clear()
    return moved


def run_once(who=MOVE_WHO):
    """At start: move_to_cost_table, never raising (an error is logged; the cards are read as they are, apply skipping what
    is gone, and the move is tried again at the next start)."""
    try:
        return move_to_cost_table(who)
    except Exception as e:
        try:
            from foundation import errors
            errors.note(e, source="startup: mill cards onto the cost table (rules/mill_cards.py)",
                        message="The mill cards were not moved onto the cost table: tried again at the next start. " + str(e)[:300])
        except Exception:
            pass
        return {"error": f"{type(e).__name__}: {e}"}


def cost_table_moves():
    """Read-only, for GP (brief M9): what the cost table does to each mill's card, figure by figure. For a card moved already,
    the version before the move against the move; for one not moved yet, what the move will do. {"cards": [{mill, key,
    status: "moved" | "to move", version, carried: [{table, row, column, figure (, to)}], dropped: [... + why], moved:
    [{table, row, to, clash}] (Class_Defaults rows re-keyed to the weave types)}], "rate_master": {version, words} | None
    (the rate master's Class_Defaults rows moved to the weave types, from the reason of the rate version that moved them)};
    an empty list when no card held a figure the cost table drops or re-keys."""
    out = []
    if store.missing():
        return {"cards": out, "rate_master": None}

    def entry(cur, key, status, version, figures):
        moved = []
        _, carried, dropped = cost_table.card_figures(figures, moved)
        return {"mill": cur["mill_name"], "key": key, "status": status, "version": version, "carried": carried,
                "dropped": dropped, "moved": moved}
    with store.get().tx() as c:
        for key, cur in sorted(dmc.latest(c).items(), key=lambda kv: kv[1]["mill_name"].lower()):
            vers = dmc.versions(c, key, limit=1000)
            done = next((i for i, v in enumerate(vers) if v["action"] == MOVE_ACTION), None)
            if done is not None and done + 1 < len(vers):
                out.append(entry(cur, key, "moved", vers[done]["id"], vers[done + 1]["figures"]))
            elif not cur["removed"] and cost_table.needs_card_move(cur["figures"]):
                out.append(entry(cur, key, "to move", cur["id"], cur["figures"]))
        rv = c.one("SELECT id, reason FROM rate_version WHERE reason LIKE %s ORDER BY id LIMIT 1", ("%" + cost_table.CLASS_MOVED + "%",))
    master = None
    if rv:
        r = str(rv[1] or "")
        master = {"version": int(rv[0]), "words": r[r.index(cost_table.CLASS_MOVED):].split("]")[0] + "]"}
    return {"cards": out, "rate_master": master}


def cost_table_moves_text():
    """cost_table_moves() as lines to print or paste for GP: the rate master's Class_Defaults moves, then per card one line
    per figure dropped and per row moved, then the count carried."""
    got = cost_table_moves()
    lines = [f"Rate master (version {got['rate_master']['version']}): {got['rate_master']['words']}"] if got.get("rate_master") else []
    for card in got["cards"]:
        lines.append(f"{card['mill']} ({card['status']}, version {card['version']}): {len(card['carried'])} carried, "
                     f"{len(card['dropped'])} dropped")
        lines += [f"  moved: {mv['table']} · {mv['row']} -> {', '.join(mv['to']) or 'nothing'}"
                  + (f" (clash, the first row kept: {', '.join(mv['clash'])})" if mv["clash"] else "") for mv in card.get("moved") or []]
        lines += [f"  dropped: {d['table']} · {d['row']} · {d['column']} = {d['figure']} ({d['why']})" for d in card["dropped"]]
    return "\n".join(lines) or "No mill card held a figure the cost table drops or re-keys."
