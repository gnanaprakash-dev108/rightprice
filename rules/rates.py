"""Editing the rate master from the screens, the bulk costing template, and the yarn price intake."""
import datetime as dt
import json
import os
import io
import re
import pandas as pd
from rules import common
from foundation import clock
from rules import uploads as upload_log      # IA v3 part H: each file brought in gets its row on the Uploads page
import cost_table
import masters
import price_import as pi


# sheet -> (label, group) for the read-only table pages
TABLES = {
    "Yarn_Rates": "Yarn master", "Market_Yarn": "Market reference", "Cotton_Prices": "Cotton prices",
    # GP's cost table (14 Dec 2026, cost_table.py): the rate card's tables
    "Warp_Crimp": "Warp crimp", "Dye_Wastage": "Yarn and process wastage", "Reed_Width": "Reed width",
    "Weaving_Types": "Weaving", "Warp_Sizing": "Warping and sizing", "Yarn_Dyeing": "Yarn dyeing",
    "Piece_Dye_Shades": "Piece dyeing", "Dye_Process": "Dyeing process by fibre", "Print_Methods": "Printing",
    "Finishing_Base": "Finishing", "Finishing_Rates": "Finish top-ups", "Dobby_Charges": "Corduroy and top beam",
    "Weaving_Uplifts": "Pattern and loom lists", "Class_Defaults": "Overhead, margin, weaving wastage", "Weaves": "Weave list",
    "Content_Groups": "Content groups", "Weft_Options": "Weft (yarn dyed)",
    "Quantity_Terms": "Rate card quantity", "Settings": "Calculation settings", "Mill_Tier": "Mill tiers",
    "Order_Slab": "Order size slabs", "Supplier_Benchmarks": "Supplier cost ratios",
    "Mill_Sheet_Terms": "Mill sheet terms (per end, per pick)",
    "Fibre_Factors": "Fibre factors (blends)",      # blends.py: yarn families, reference ratios, wastage and dyeing adds
    "Final_Wastage": "Final process wastage",       # GP, 15 Dec 2026: by route, cost / (1 - %) (cost_table.FINAL_SHEET)
}


def template():
    return common.Download(masters.make_template(common.get_masters()), "Should_Cost_Upload_Template.xlsx")


@upload_log.logs("Cost template", counts=upload_log.bulk_counts)       # keeps nothing, but has its row (GP, 9 Dec 2026)
def bulk(filename, data, who=""):
    m = common.get_masters()
    try:
        df = pd.read_excel(io.BytesIO(data), sheet_name="Fabrics").dropna(how="all")
    except Exception as e:
        raise common.Refused(400, f"Could not read a 'Fabrics' sheet from this file: {e}")
    missing = [c for c, _, req in masters.TEMPLATE_COLUMNS if req and c not in df.columns]
    if missing:
        raise common.Refused(400, "Required columns are missing: " + ", ".join(missing))
    from rules import mill_cards
    # each row on its Supplier's rate card, else Standard rates (IA v3 F); the Rates column only once a mill has a card
    with masters.costing_run():         # a real costing run: a yarn no name finds is added at Rs 1 (R4)
        out = masters.cost_many(df, m, (lambda mill: mill_cards.masters_for(mill, m)) if mill_cards.cards() else None)
    inputs = [{k: common.clean(v) for k, v in r.items()} for r in df.to_dict("records")]
    return {"results": common.records(out), "inputs": inputs, "rejected": int((out["Error"] != "").sum())}


def bulk_download(payload: dict):
    buf = io.BytesIO()
    pd.DataFrame(payload["rows"], columns=payload["columns"]).to_excel(buf, index=False)
    return common.Download(buf.getvalue(), "Should_Cost_Results.xlsx")


# Every sheet a person may edit from the new screens. Cotton prices are added to, not edited in bulk.
EDITABLE = set(TABLES) - {"Cotton_Prices", "Content_Groups"}


_stash = {}       # tables read by the price intake, waiting for their columns to be chosen

# RULE: a rate is never below zero; the rates always paid for are above zero. Adds, uplifts, points, upcharges and
# discounts may be below zero (a cheaper mill tier, a lighter weave, a smaller order slab), as before.
NOT_BELOW_ZERO = {"Yarn_Rates": ["Rate Rs/kg", "Count Ne (resultant)"], "Market_Yarn": ["Low Rs/kg", "High Rs/kg"],
                  "Weaving_Types": ["Greige", "YD stripe", "YD checks"], "Warp_Sizing": ["Single ply", "2 ply"],
                  "Yarn_Dyeing": ["Rs per kg yarn"], "Piece_Dye_Shades": ["Single", "Heat set + dye", "Double"],
                  "Finishing_Base": ["Without merc.", "With merc."], "Finishing_Rates": ["Upcharge Rs per metre", "Top-up Rs per kg"],
                  "Warp_Crimp": ["Warp crimp"], "Dye_Wastage": ["Warp wastage", "Weft wastage"],
                  "Reed_Width": ["Finished (in)", "Shirting (in)", "Bottom (in)"],
                  "Print_Methods": ["Rs per metre"], "Dobby_Charges": ["Rs per metre"], "Weft_Options": ["Rs per metre"],
                  "Class_Defaults": ["Warp crimp", "Warp wastage", "Weft crimp (old method only)", "Weft wastage", "Process wastage",
                                     "Overhead", "Margin"],
                  "Mill_Sheet_Terms": ["Per end Rs", "Per pick up to 90 Rs", "Per pick above 90 Rs", "C2FO factor"],
                  "Final_Wastage": ["Final process wastage"],
                  "Fibre_Factors": ["Spun ratio to cotton", "Filament ratio to cotton", "Wastage add", "Core-spun premium Rs/kg",
                                    "Dyeing add Rs/kg"]}
# a cell that may be left blank (GP, 12 Dec 2026, D14): a yarn with no price yet is a row of the yarn master with Rs/kg blank
BLANK_ALLOWED = {("Yarn_Rates", "Rate Rs/kg"),
                 ("Dobby_Charges", "Rs per metre")}      # Corduroy pile cutting: blank until GP gives a figure (D5), read as 0 and a placeholder
NO_PRICE = "No price yet"
# the yarn list's text columns (Yarn prices by month, GP 14 Dec 2026, R1): words, though a column left blank reads as numbers
TEXT_COLUMNS = {("Yarn_Rates", "Similar names"), ("Yarn_Rates", "Dye charge")}
ABOVE_ZERO = {"Yarn_Rates": ["Rate Rs/kg", "Count Ne (resultant)"], "Market_Yarn": ["Low Rs/kg", "High Rs/kg"],
              "Weaving_Types": ["Greige", "YD stripe", "YD checks"], "Warp_Sizing": ["Single ply", "2 ply"],
              "Piece_Dye_Shades": ["Single", "Heat set + dye", "Double"], "Finishing_Base": ["Without merc.", "With merc."],
              "Reed_Width": ["Finished (in)", "Shirting (in)", "Bottom (in)"],
              "Mill_Sheet_Terms": ["Per end Rs", "Per pick up to 90 Rs", "Per pick above 90 Rs", "C2FO factor"],
              "Fibre_Factors": ["Spun ratio to cotton"]}


MOVED = "Someone saved the rates since you opened this page. Reload to see their change, then enter yours again."
MOVED_NOW = "The rates changed while this was being saved: try again. Nothing was saved."
OUT_OF_DATE = "This page is out of date: reload it, then enter your change again."


def base_seen(payload):
    """The rate version the page (or the assistant) read the rates at, as sent (base_version), or None when not sent."""
    v = (payload or {}).get("base_version")
    if v in (None, ""):
        return None
    try:
        return int(v)
    except (TypeError, ValueError):
        raise common.Refused(400, "base_version is the rate version the page read (a number). Nothing was saved.")


def check_base(seen, at, words=MOVED):
    """Refused (409) at once when the page read the rates at an older version than the one in use now."""
    if seen is not None and at is not None and seen != at:
        raise common.Refused(409, words)


def save_masters(m, reason="Rate master edited", who="", base=None, seen=None):
    """Write the rate master as a new version, only if the latest version is still `base` (the version `m` was read at,
    common.get_masters_at): checked inside the rates' write transaction, so two saves from the same version give one new
    version and one refusal (409), never a change lost without a word. seen: the version the page read, when it sent one
    (the words then say so). Returns the new version's id (None with no database: the offline scripts). In a database
    every version is kept, which is the dated copy."""
    import store
    if store.missing():
        masters.save(m, reason=reason, who=who, backup=f" backup {clock.today_india():%Y%m%d}", backup_if_absent=True)
        common._cache.pop("#rates", None)
        return None
    st = store.get()
    data = masters.workbook(m)
    with st.tx(write="rates") as c:
        cur = c.one("SELECT max(id) FROM rate_version")[0]
        if base is not None and (cur is None or int(cur) != int(base)):
            raise common.Refused(409, MOVED if seen is not None else MOVED_NOW)
        st._insert_rates(c, data, reason, who)
        new = int(c.one("SELECT max(id) FROM rate_version")[0])        # ours: written under the lock, in this transaction
    common._cache.pop("#rates", None)
    return new


# Each table's row key: the columns that name a row (a repeat of them is refused; a changed row is found by them).
TWO_KEYS = ("Weaving_Uplifts", "Class_Defaults", "Dobby_Charges", "Reed_Width", "Warp_Sizing")
BASIS_OF = {"Supplier_Benchmarks": "Source"}       # a table whose rows' source is not called Basis (D1)


def key_columns(sheet, columns):
    """The columns that name a row of this table. Supplier cost ratios: Supplier and Year (GP's answer 5a, 12 Dec 2026:
    one row per supplier and year). Market reference: the whole row but its source (a yarn has a row per date)."""
    cols = [str(c) for c in columns]
    if sheet == "Market_Yarn":
        return [c for c in cols if c != "Source"]
    if sheet == "Supplier_Benchmarks":
        return ["Supplier", "Year"]
    return cols[:2] if sheet in TWO_KEYS else cols[:1]


def basis_column(sheet, columns):
    """The column a row's source is written in (Basis; Supplier cost ratios: Source), or None (Settings, Weaves)."""
    b = BASIS_OF.get(sheet) or "Basis"
    return b if b in [str(c) for c in columns] else None


def _word(v):
    """A row-key value as the person reads it: 40.0 as 40."""
    v = common.clean(v)
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v).strip()


def _blank(v):
    return v is None or (isinstance(v, float) and v != v) or str(v).strip() == ""


def _setting(v):
    """A Settings value as typed: a figure as a number (Indian commas allowed), words as words."""
    if v is None or isinstance(v, (int, float)):
        return v
    s = str(v).strip()
    return _figure(s) if TYPED_NUMBER.fullmatch(s) else v


# a typed figure (Dec 11 review, 12 Dec 2026; the pages' twin is RP.kit.typedNumber in web/pages/common.js): a plain decimal,
# with commas only as real grouping, Indian (1,23,456.50) or Western (123,456.50); never "1,45", "0x10", "1e2" or Infinity
TYPED_NUMBER = re.compile(r"[+-]?(?:\d+(?:\.\d+)?|\.\d+|\d{1,2}(?:,\d{2})*,\d{3}(?:\.\d+)?|\d{1,3}(?:,\d{3})+(?:\.\d+)?)", re.ASCII)


def typed_number(v):
    """A typed figure as a finite number, or None (TYPED_NUMBER's rule; a number given as a number taken as it is)."""
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return v if v == v and v not in (float("inf"), float("-inf")) else None
    s = str(v).strip()
    if not TYPED_NUMBER.fullmatch(s):
        return None
    s = s.replace(",", "")
    x = float(s)
    return int(x) if x.is_integer() and re.fullmatch(r"[+-]?\d+", s) else x


_figure = typed_number          # the tables' figures


def _checked(sheet, t, m, label=""):
    """A table as sent ({columns, rows}), checked as every save of a table checks it: its columns, numbers where numbers
    belong (Indian commas allowed), no rate below zero (or zero, for a rate always paid), no blank or repeated key. The
    table cleaned (blank rows dropped), or Refused naming the row (and the table, `label`, when given)."""
    pre = f"{label}: " if label else ""
    if sheet not in EDITABLE or sheet not in m:
        raise common.Refused(404, f"{pre}This table cannot be edited here")
    old = m[sheet]
    if [str(c) for c in (t or {}).get("columns", [])] != [str(c) for c in old.columns]:
        raise common.Refused(400, f"{pre}The columns do not match the table; reload the page and try again")
    df = pd.DataFrame((t or {}).get("rows") or [], columns=old.columns)
    df = df[~df.apply(lambda r: all(_blank(v) for v in r), axis=1)].reset_index(drop=True)
    if df.empty:
        raise common.Refused(400, f"{pre}A table cannot be saved empty")
    keys = key_columns(sheet, old.columns)

    def row(i):
        words = " / ".join(w for w in (_word(df.at[i, k]) for k in keys if k in df.columns) if w)
        return f"row {i + 1}" + (f" ({words})" if words and sheet != "Market_Yarn" else "")

    for col in old.columns:
        text = df[col].map(lambda v: None if _blank(v) else v)
        if sheet == "Settings" and col == "Value":      # numbers stay numbers, words stay words
            df[col] = [_setting(v) for v in text]
            # a setting stored as a number (K, a tolerance) takes only a number: words there would break costing (review, 12 Dec 2026)
            was = {str(k).strip(): v for k, v in zip(old[key_columns(sheet, old.columns)[0]], old[col])}
            for i in df.index:
                stored = was.get(str(df.at[i, keys[0]]).strip())
                if typed_number(stored) is not None and not _blank(text[i]) and typed_number(df.at[i, col]) is None:
                    raise common.Refused(400, f"{pre}'{col}' needs a number in {row(i)}: \"{str(text[i]).strip()[:40]}\" is not one")
        elif pd.api.types.is_numeric_dtype(old[col]) and (sheet, col) not in TEXT_COLUMNS:
            num = pd.Series([_figure(v) for v in text], index=df.index, dtype=object)
            # a yarn with no price yet (D14, GP 12 Dec 2026): Yarn_Rates' Rate Rs/kg may be blank; a word typed is still refused
            blank = [] if (sheet, col) in BLANK_ALLOWED else [i for i in df.index if pd.isna(text[i])]
            bad = [i for i in df.index if not pd.isna(text[i]) and num[i] is None]
            if blank:
                raise common.Refused(400, f"{pre}'{col}' is blank in {row(blank[0])}: it needs a number")
            if bad:
                raise common.Refused(400, f"{pre}'{col}' needs a number in {row(bad[0])}")
            df[col] = pd.to_numeric(num)
        else:
            df[col] = text
    for col in NOT_BELOW_ZERO.get(sheet, ()):                 # RULE: no rate below zero, and none of zero where a rate is always paid
        if col in df.columns and pd.api.types.is_numeric_dtype(df[col]):
            below = df.index[df[col] < 0].tolist()
            if below:
                raise common.Refused(400, f"{pre}'{col}' cannot be below zero in {row(below[0])}")
    if sheet == "Yarn_Rates" and "Rate Rs/kg" in df.columns:
        # Rs 1 means no price yet (GP, 14 Dec 2026, R3; replaces D14): a blank Rs/kg is saved as Rs 1, a placeholder, with no date
        blank = df["Rate Rs/kg"].isna() | (pd.to_numeric(df["Rate Rs/kg"], errors="coerce") == masters.RS1)   # a typed 1 too (dec15 P3)
        if blank.any():
            df["Rate Rs/kg"] = df["Rate Rs/kg"].astype(float)
            df.loc[blank, "Rate Rs/kg"] = masters.RS1
            df["Basis"] = df["Basis"].astype(object)
            df.loc[blank, "Basis"] = masters.RS1_BASIS
            if "Rate date" in df.columns:
                df["Rate date"] = df["Rate date"].astype(object)
                df.loc[blank, "Rate date"] = None
    for col in ABOVE_ZERO.get(sheet, ()):
        if col in df.columns:
            zero = df.index[df[col] <= 0].tolist()
            if zero:
                raise common.Refused(400, f"{pre}'{col}' must be above zero in {row(zero[0])}: a rate of 0 cannot be right")
    key = old.columns[0]
    if sheet != "Market_Yarn":
        if df[key].isna().any():
            raise common.Refused(400, f"{pre}'{key}' is blank in row {int(df.index[df[key].isna()][0]) + 1}")
        dup = df[df.duplicated(keys)]
        if len(dup):
            raise common.Refused(400, f"{pre}'{' / '.join(_word(v) for v in dup.iloc[0][keys])}' appears twice")
    if sheet == "Yarn_Rates":           # R5: a name finds one yarn only (a clash the save makes; one held already is not this save's)
        held = set(masters.name_clashes(old))
        clash = [x for x in masters.name_clashes(df) if x not in held]
        if clash:
            raise common.Refused(400, f"{pre}A Similar name must find one yarn only: " + "; ".join(clash[:5]) + ". Nothing was saved.")
    # the cost table's words a costing reads (cost_table.py): a drop-down's value, never other words
    for col, allowed in WORDS_OF.get(sheet, {}).items():
        if col in df.columns:
            bad = [i for i in df.index if not _blank(df.at[i, col]) and str(df.at[i, col]).strip() not in allowed]
            if bad:
                raise common.Refused(400, f"{pre}'{col}' in {row(bad[0])} must be one of: {', '.join(allowed)}")
    return df


WORDS_OF = {"Dye_Process": {"Process": cost_table.PROCESSES}, "Weaves": {"Crimp line": cost_table.CRIMP_LINES}}


def _row_keys(sheet, df):
    keys = key_columns(sheet, df.columns)
    return [json.dumps([_word(r[k]) for k in keys]) for _, r in df.iterrows()]


def _same_cell(a, b):
    a, b = common.clean(a), common.clean(b)
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool) and not isinstance(b, bool):
        return abs(float(a) - float(b)) < 1e-12
    return a == b


def _diff(sheet, old, df):
    """What a table as sent changes: {"same": nothing at all (rows, order, figures), "changed": row keys whose cells
    differ, "new": row keys not in the table, "removed": row keys gone}. The row's source column is not compared."""
    basis = basis_column(sheet, old.columns)
    cols = [c for c in old.columns if c != basis]
    ok, nk = _row_keys(sheet, old), _row_keys(sheet, df)
    at = dict(zip(ok, range(len(ok))))
    changed, new = [], []
    for i, k in enumerate(nk):
        j = at.get(k)
        if j is None:
            new.append(k)
        elif any(not _same_cell(old.iloc[j][c], df.iloc[i][c]) for c in cols):
            changed.append(k)
    removed = [k for k in ok if k not in set(nk)]
    same = (len(old) == len(df) and all(_same_cell(old.iloc[i][c], df.iloc[i][c]) for i in range(len(df)) for c in old.columns))
    return {"same": same, "changed": changed, "new": new, "removed": removed}


def _held_by_cards(sheet, old, removed):
    """GP's answer 4a (12 Dec 2026): a Standard row a mill's card holds figures for is not removed. The refusal's words,
    naming the mills, or None."""
    from rules import mill_cards
    if not removed or sheet not in mill_cards.KEYS:
        return None
    gone = set(removed)
    hit = {}
    for i, k in enumerate(_row_keys(sheet, old)):
        if k not in gone:
            continue
        ck = mill_cards.row_key(sheet, old.iloc[i])
        names = sorted(c["mill_name"] for c in mill_cards.cards().values() if ck in ((c.get("figures") or {}).get(sheet) or {}))
        if names:
            hit[" / ".join(json.loads(k))] = names
    if not hit:
        return None
    row, names = next(iter(hit.items()))
    who = f"{names[0]}'s card holds" if len(names) == 1 else f"the cards of {', '.join(names[:-1])} and {names[-1]} hold"
    return (f"'{row}' cannot be removed: {who} figures for it. "
            f"Take them off {'those cards' if len(names) > 1 else 'that card'} first (type Standard's figures back), then remove the row.")


def _example(m):
    masters.lists(m)
    masters.cost(masters.EXAMPLE_ROW, m)        # the example must still cost with the edited tables


def save_table(sheet: str, payload: dict, who: str = "", require_base: bool = False, base: int | None = None):
    """A whole table saved. payload.base_version: the rate version the page read (GET /api/table/{sheet} gives it); a save
    since is refused (409) and the page keeps what was typed. require_base (PUT /api/table/{sheet}, a page): a save without
    it is refused (409, an out-of-date page), once the table itself is sound. base: the version the caller itself read
    (the assistant's edit_rate_table, which sends no base_version unless given one); else the version read here. Either
    way the save is refused if the rates change while it is being worked out. Takes no source (Market prices' Yarn
    prices and the assistant): PUT /api/tables writes one (save_tables)."""
    seen = base_seen(payload)
    at, m = common.get_masters_at()
    check_base(seen, at)
    if seen is None and base is not None:
        check_base(int(base), at, MOVED_NOW)
        at = int(base)
    m = dict(m)
    df = _checked(sheet, payload, m)
    held = _held_by_cards(sheet, m[sheet], _diff(sheet, m[sheet], df)["removed"])
    if held:
        raise common.Refused(400, f"{held} Nothing was saved.")
    m[sheet] = df
    try:
        _example(m)
    except Exception as e:
        raise common.Refused(400, f"Not saved: with this change the example fabric can no longer be costed ({e})")
    if require_base and seen is None:
        raise common.Refused(409, OUT_OF_DATE)
    new = save_masters(m, reason=f"Table edited: {sheet}", who=who, base=seen if seen is not None else at, seen=seen)
    return {"saved": True, "rows": len(df), "rate_version": new}


def _sheets_tables():
    """The tables PUT /api/tables takes: the three sheets' (rate card, Settings, Weaves, Supplier cost ratios). Yarn and
    market tables keep PUT /api/table/{sheet}."""
    from rules import mill_cards
    return set(mill_cards.TABLES) | {"Settings", "Weaves", "Supplier_Benchmarks"}


def save_tables(payload: dict, who: str = ""):
    """D1 (GP, 11 Dec 2026): several tables of Standard rates in one rate version, all or none (PUT /api/tables).
    payload: {tables: {sheet: {columns, rows}}, base_version, source, check}. Each table is checked as save_table checks
    it; a table sent unchanged is not saved. source: needed when a changed table has a Basis column (Supplier cost ratios:
    Source), written there on every changed or new row; a Placeholder row so changed takes it, and is no longer a
    Placeholder (GP's answer 2a): the answer lists those rows (placeholders_cleared). A row a mill's card holds figures for
    is not removed (answer 4a). The example fabric is costed on each changed table alone, then on all together, so a
    refusal names the table. check: true: everything checked, nothing saved; the answer lists every refusal.
    A newer save since the page read the rates (base_version): 409, as today."""
    payload = payload or {}
    check = bool(payload.get("check"))
    seen = base_seen(payload)
    at, m = common.get_masters_at()
    check_base(seen, at)
    tables = payload.get("tables")
    if not isinstance(tables, dict) or not tables:
        raise common.Refused(400, "Send the tables to save: {tables: {sheet: {columns, rows}}}. Nothing was saved.")
    source = str(payload.get("source") or "").strip()[:300]
    refusals, new, cleared = [], {}, []

    def refuse(sheet, words, status=400):
        refusals.append({"table": sheet, "label": TABLES.get(sheet, sheet), "detail": words, "status": status})

    for sheet, t in tables.items():
        label = TABLES.get(sheet, sheet)
        if sheet not in _sheets_tables():
            refuse(sheet, f"{label}: not a table of the three sheets (Mill rate card, Calculation settings): it is saved on its own page")
            continue
        if not isinstance(t, dict):
            refuse(sheet, f"{label}: send the table as {{columns, rows}}")
            continue
        try:
            df = _checked(sheet, t, m, label)
        except common.Refused as e:
            refuse(sheet, e.detail, e.status_code)
            continue
        old = m[sheet]
        d = _diff(sheet, old, df)
        if d["same"]:
            continue
        held = _held_by_cards(sheet, old, d["removed"])
        if held:
            refuse(sheet, f"{label}: {held}")
            continue
        basis = basis_column(sheet, old.columns)
        touched = set(d["changed"]) | set(d["new"])
        if basis and touched:
            if not source:
                refuse(sheet, f"{label}: say where the new figures come from (the source: a mill's letter, a cost sheet, a meeting). "
                              "It is written as the Basis of each changed row.")
                continue
            df[basis] = df[basis].astype(object)
            okeys = _row_keys(sheet, old)
            was = {k: old.iloc[i][basis] for i, k in enumerate(okeys)}
            for i, k in enumerate(_row_keys(sheet, df)):
                if k not in touched:
                    continue
                if k in d["changed"] and str(was.get(k) or "").startswith("Placeholder") and not source.startswith("Placeholder"):
                    cleared.append({"table": sheet, "label": label, "row": " / ".join(json.loads(k)), "basis_was": str(was[k])})
                df.at[i, basis] = source
        new[sheet] = df
    for sheet, df in new.items():               # each changed table's example costing alone: a refusal names its table
        if any(r["table"] == sheet for r in refusals):
            continue
        try:
            _example(dict(m, **{sheet: df}))
        except Exception as e:
            refuse(sheet, f"{TABLES.get(sheet, sheet)}: with this change the example fabric can no longer be costed ({e})")
    if not refusals and len(new) > 1:           # then all together
        try:
            _example(dict(m, **new))
        except Exception as e:
            refuse(None, f"{', '.join(TABLES.get(s, s) for s in new)} together: with these changes the example fabric can no longer be costed ({e})")
    if check:
        return {"ok": not refusals, "refusals": [{k: v for k, v in r.items() if k != "status"} for r in refusals],
                "placeholders_cleared": cleared, "changed": list(new), "rate_version": at}
    if refusals:
        status = 404 if all(r["status"] == 404 for r in refusals) else 400
        raise common.Refused(status, "Not saved: " + " ".join(r["detail"].rstrip(".") + "." for r in refusals) + " Nothing was saved.")
    if seen is None:
        raise common.Refused(409, OUT_OF_DATE)
    if not new:
        return {"saved": False, "rate_version": at, "tables": [], "placeholders_cleared": [],
                "words": "Nothing has changed since the rates were read: nothing was saved."}
    ver = save_masters(dict(m, **new), reason=f"Tables edited: {', '.join(new)}", who=who, base=seen, seen=seen)
    return {"saved": True, "rate_version": ver, "tables": list(new), "rows": {s: len(df) for s, df in new.items()},
            "placeholders_cleared": cleared}


def add_cotton(payload: dict, who: str = ""):
    seen = base_seen(payload)
    at, m = common.get_masters_at()
    check_base(seen, at)
    m = dict(m)
    cot = m["Cotton_Prices"]
    try:
        date, price = pd.Timestamp(payload["date"]).date().isoformat(), float(payload["price"])
    except Exception:
        raise common.Refused(400, "A date and a price in rupees per candy are both needed")
    if price <= 0:
        raise common.Refused(400, "The price must be above zero")
    if date > clock.today_iso():
        raise common.Refused(400, f"The date {date} is still to come: a cotton price is for a day that has been")
    # the variety named (a site's reading, rules/cotton_sites.py, GP 17 Dec 2026), Shankar-6 when none is (the form on Bring in
    # prices): written as its own rows write it, with their unit; a new variety with the unit its reading gives (18 Dec 2026: the
    # CCI floor prices, Rs per candy; Cotlook's A Index, US cents/lb, its own series). Never the last row's variety or unit.
    variety = common.cotton_variety(payload.get("variety"))      # blank, or Shankar-6 written any way: Shankar-6
    if len(cot) and "Variety" in cot.columns:
        mine = cot[cot["Variety"].map(common.cotton_variety) == variety]
    elif len(cot) and variety == common.SHANKAR6:
        mine = cot                      # an older master with no Variety column: every row is Shankar-6
    else:
        mine = cot.iloc[0:0]
    unit = str(payload.get("unit") or "").strip() or "Rs per candy"
    last = mine.iloc[-1] if len(mine) else {}
    held = lambda c, dflt: last[c] if c in last and pd.notna(last[c]) and str(last[c]).strip() else dflt  # noqa: E731
    row = {"Date": date, "Variety": held("Variety", variety), "Price": price, "Unit": held("Unit", unit),
           "Source": str(payload.get("source") or "").strip() or "Typed in the tool"}
    m["Cotton_Prices"] = pd.concat([cot, pd.DataFrame([row])[cot.columns]], ignore_index=True)
    from rules import cotton_sites
    words = cotton_sites.money(price, row["Unit"]) if variety == common.SHANKAR6 else f"{variety} {cotton_sites.money(price, row['Unit'])}"
    new = save_masters(m, reason=f"Cotton price added: {date}, {words}", who=who, base=seen if seen is not None else at, seen=seen)
    return {"saved": True, "rate_version": new}


def add_cottons(rows, who="", reason=""):
    """Many cotton prices as one rate version (Cotton > Bring in prices' gap fill, GP 18 Dec 2026): rows of {date, price,
    variety, unit, source, replace}; a day the variety already holds is left out, unless the row says replace (Gujcot's
    Shankar-6, GP 19 Dec 2026, "Ok follow gujcot"): then the day's rows of that variety are taken out and this one put in.
    Returns the new version, or None when nothing changed."""
    at, m = common.get_masters_at()
    m = dict(m)
    cot = m["Cotton_Prices"]
    var = cot["Variety"].map(common.cotton_variety) if len(cot) and "Variety" in cot.columns else pd.Series([common.SHANKAR6] * len(cot), index=cot.index)
    days = pd.to_datetime(cot["Date"], errors="coerce").dt.date.astype(str) if len(cot) else pd.Series([], dtype=str)
    have = set(zip(days, var)) if len(cot) else set()
    held, count = {}, {}            # (day, variety) -> (price, source) of the row held and how many: a replace that changes nothing
    for d, v, p, s in zip(days, var, cot["Price"] if len(cot) else [], cot["Source"] if len(cot) and "Source" in cot.columns else [""] * len(cot)):
        held[(d, v)], count[(d, v)] = (p, str(s or "")), count.get((d, v), 0) + 1
    new, out = [], set()
    for r in rows:
        date, variety = pd.Timestamp(r["date"]).date().isoformat(), common.cotton_variety(r.get("variety"))
        if date > clock.today_iso() or float(r["price"]) <= 0 or any(x["Date"] == date and x["Variety"] == variety for x in new):
            continue
        source = str(r.get("source") or "").strip() or "Typed in the tool"
        if (date, variety) in have:
            if not r.get("replace"):
                continue
            p, s = held.get((date, variety), (None, ""))
            if pd.notna(p) and float(p) == float(r["price"]) and s == source and count[(date, variety)] == 1:
                continue            # the same row already
            out.add((date, variety))
        have.add((date, variety))
        new.append({"Date": date, "Variety": variety, "Price": float(r["price"]), "Unit": str(r.get("unit") or "Rs per candy"), "Source": source})
    if not new:
        return None
    if out:
        cot = cot[[k not in out for k in zip(days, var)]]
    add = pd.DataFrame(new)
    for c in cot.columns:
        if c not in add.columns:
            add[c] = None
    m["Cotton_Prices"] = pd.concat([cot, add[cot.columns]], ignore_index=True)
    days = sorted(r["Date"] for r in new)
    words = reason or f"Cotton prices added: {len(new)} ({days[0]} to {days[-1]})"
    return save_masters(m, reason=words, who=who, base=at)


# What the server read from each document brought in (stage 5): read token -> the dates found in it and the month it
# decided on. "Add as dated yarn rates" trusts only these, never a flag the page sends (rules/dated.py intake_add).
_reads = {}


def _months_apart(a, b):
    return abs((int(a[:4]) * 12 + int(a[5:7])) - (int(b[:4]) * 12 + int(b[5:7])))


def _decide(*where):
    """The document's own date from (text or dates already read, what it is) pairs: a month named in words ("Oct 2026")
    before a day ("sent 03.11.2026"); a phone's or a screen's file name is not read. Sure only when every date of that
    kind falls in one month, none found is more than a year from it, and it is within a year of today; otherwise what was
    found is shown and the person is asked for the month."""
    found = []
    for got, what in where:
        if what == "the file name" and pi.PHONE_NAME.search(os.path.basename(str(got or ""))):
            continue
        for c in (got if isinstance(got, list) else pi.read_dates(got)):
            found.append(dict(c, where=what))
    if not found:
        return None
    pool = [c for c in found if c["kind"] == "month"] or found
    pick = pool[0]
    month = pick["value"][:7]
    sure = (len({c["value"][:7] for c in pool}) == 1 and all(_months_apart(c["value"], month) <= 12 for c in found)
            and _months_apart(month, clock.today_iso()) <= 12)
    return {"sure": sure, "value": pick["value"], "month": month, "from": pick["where"], "suggest": max(c["value"][:7] for c in pool),
            "found": [f"{c['text']} ({c['where']})" for c in found]}


def _stage(df, note="", decided=None, column=None):
    """Rows for the review table, and what the server read of the document's date, kept under a read token.
    column: the file's own date column (each row its date, read day first; a blank one has none). decided: the document's
    date from its name or text (_decide). With neither, or when not sure, the rows carry today's date for the market
    reference only, and a dated yarn rate needs the month chosen (stage 5: never today's)."""
    df = df.copy()
    info = {"dates": set(), "month": None, "from": None}
    if column:
        days = [pi.read_date(d) for d in df["Date"]]                # a blank cell (NaN) is no date
        df["Date"] = days
        info.update(dates={d for d in days if d}, **{"from": f"the file's column {column}"})
        blank = sum(1 for d in days if not d)
        note = (note + " " if note else "") + f"Dates read from the file's column {column}" + (
            f"; {blank} {'row has' if blank == 1 else 'rows have'} none." if blank else ".")
    elif decided and decided["sure"]:
        df["Date"] = decided["value"]
        info.update(dates={decided["value"]}, month=decided["month"], **{"from": decided["from"]})
        note = (note + " " if note else "") + f"Dated {decided['value']}, read from {decided['from']}."
    elif decided:
        note = (note + " " if note else "") + (f"Dates found: {'; '.join(decided['found'])}. Which is the date of these prices is not sure, "
                                               "so the month is asked before they are added as dated rates.")
    token = f"r{len(_reads) + 1}-{dt.datetime.now():%H%M%S%f}"
    _reads[token] = info
    while len(_reads) > 40:
        _reads.pop(next(iter(_reads)))
    read = bool(column) or bool(decided and decided["sure"])
    return {"kind": "rows", "note": note, **common.records(df[pi.STAGE_COLS]), "read_token": token,
            "date_read": read, "date_from": info["from"], "date_found": decided["value"] if decided and decided["sure"] else None,
            "dates_found": decided["found"] if decided else [], "month_suggested": (decided["month"] if decided["sure"] else decided["suggest"]) if decided else None}


def _tables(named, source):
    token = f"t{len(_stash) + 1}-{dt.datetime.now():%H%M%S%f}"
    _stash[token] = ({k: v.rename(columns=str) for k, v in named.items()}, source)
    while len(_stash) > 6:
        _stash.pop(next(iter(_stash)))
    return {"kind": "tables", "token": token, "source": source,
            "sheets": {k: common.records(v.rename(columns=str).head(15)) for k, v in named.items()}}


def _pdf(data, source):
    rows, info = pi.read_pdf(data, source)
    if info["scanned"]:
        note = (f"This PDF is a scan ({info['pages']} pages, no readable text). Type the rates into the table "
                "while looking at the pages.")
    else:
        note = f"Read {len(rows)} price lines from {info['pages']} pages. Check them before adding."
        if info["image_pages"]:
            note += f" {info['image_pages']} pages are pictures with no readable text; their rates need typing in."
    return _stage(rows if len(rows) else pi.empty_stage(), note, _decide((source, "the file name"), (info.get("dates") or [], "the document's text")))


def intake_file(filename, data):
    name = filename or "upload"
    ext = name.lower().rsplit(".", 1)[-1]
    try:
        if ext in ("xlsx", "xls", "csv"):
            return _tables(pi.read_table_file(name, data), name)
        if ext == "pdf":
            pi.keep_file(name, data)
            return _pdf(data, name)
        if ext in ("png", "jpg", "jpeg", "webp"):
            pi.keep_file(name, data)
            return _stage(pi.empty_stage(), "Pictures cannot be read here. The picture is kept as the source; type its "
                                            "rates into the table.", _decide((name, "the file name"))) | {"source": name}
    except common.Refused:
        raise
    except Exception as e:
        raise common.Refused(400, f"Could not read this file: {e}")
    raise common.Refused(400, "Use an Excel, CSV, PDF or picture file")


def _public(url):
    """The address, if Bring in prices may read it (price_import.not_public: public http or https only); else refused."""
    why = pi.not_public(url)
    if why:
        raise common.Refused(400, why + " Nothing was read.")
    return url


def intake_link(payload: dict):
    url = str(payload.get("url") or "").strip()
    if not url:
        raise common.Refused(400, "Give a page address")
    if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", url):
        url = "https://" + url                      # a page address typed without http(s)://
    _public(url)
    try:
        kind, got = pi.fetch_link(url)
        if kind == "pdf":
            return _pdf(got, url)
        tables, text = got
        if tables:
            return _tables({f"Table {i + 1} ({len(t)} rows)": t for i, t in enumerate(tables)}, url)
        rows = pi.rows_from_text(text, url)
        return _stage(rows if len(rows) else pi.empty_stage(), f"No tables on the page; {len(rows)} price-like lines found in its text.",
                      _decide((url, "the page address"), (text[:4000], "the page's text")))
    except Exception as e:
        raise common.Refused(400, f"Could not read this page: {e}. Pages behind a login cannot be read.")


def intake_api(payload: dict):
    url = str(payload.get("url") or "").strip()
    if not url:
        raise common.Refused(400, "Give the endpoint address")
    name = str(payload.get("header_name") or "").strip().lower()
    if name.startswith("x-ms-") or name in ("cookie", "host"):
        raise common.Refused(400, "That header is not sent: RightPrice never passes on sign-in, cookie or host headers. Nothing was read.")
    _public(url)
    try:        # the key is used for this one call and is not stored
        return _tables({"Reply": pi.fetch_api(url, payload.get("header_name"), payload.get("header_value"))}, url)
    except Exception as e:
        raise common.Refused(400, f"The call failed: {e}")


def intake_map(payload: dict):
    hit = _stash.get(payload.get("token"))
    if not hit or payload.get("sheet") not in hit[0]:
        raise common.Refused(400, "That file is no longer held; upload it again")
    if not payload.get("count") or not payload.get("low"):
        raise common.Refused(400, "Choose at least the count column and the rate column")
    try:
        rows = pi.map_columns(hit[0][payload["sheet"]], payload["count"], payload["low"], payload.get("high") or None,
                              payload.get("yarn") or None, payload.get("date") or None, hit[1])
    except Exception as e:
        raise common.Refused(400, f"Those columns could not be read: {e}")
    note = f"{len(rows)} rows with a rate were read. Check them before adding."
    if payload.get("date"):         # the file's own date column
        return _stage(rows, note, column=payload["date"])
    return _stage(rows, note, _decide((hit[1], "the file name"), (payload.get("sheet"), "the sheet's name")))


@upload_log.logs("Yarn prices", counts=upload_log.yarn_counts, name=upload_log.yarn_name)     # the row is made when Add is pressed (answer 44)
def intake_add(payload: dict, who: str = ""):
    good = pi.clean_stage(pd.DataFrame(payload.get("rows", []), columns=pi.STAGE_COLS))
    if good.empty:
        raise common.Refused(400, "No complete rows: each row needs a count and a rate")
    low = good[(good["Low Rs/kg"] <= 0) | (good["High Rs/kg"] <= 0)]
    if len(low):
        raise common.Refused(400, f"A yarn rate must be above zero: the row for {low.iloc[0]['Count']} has {low.iloc[0]['Low Rs/kg']:g}. Nothing was added.")
    if payload.get("source"):
        good["Source"] = good["Source"].fillna(payload["source"])
    seen = base_seen(payload)
    at, m = common.get_masters_at()
    check_base(seen, at)
    m = dict(m)
    m["Market_Yarn"] = pd.concat([m["Market_Yarn"], good], ignore_index=True)
    new = save_masters(m, reason=f"Market yarn prices brought in: {len(good)} rows", who=who, base=seen if seen is not None else at, seen=seen)
    return {"added": len(good), "rate_version": new}
