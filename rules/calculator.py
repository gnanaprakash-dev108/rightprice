"""The Calculator (part F2, GP's decisions of 3 Dec 2026): Right cost is the bulk-upload calculator.

A mill's quote or item sheet (the mill's own price sheet as it comes, or the RightPrice template) is first checked ("Check
the file": the columns it needs, and each row: costed, not costed and why, or left out and why) and only then kept. It is
kept on the server, in the database, until an admin clears it (Clear removes its rows for good: nothing else does). Its
rows are the fabric list's (the quote table, so the negotiation pack, the alerts and Create cost read them as before); the
old Bulk upload page and the saved fabric list are retired into this page, and the list's rows from before F2 are given an
upload once, at the first start (migrate()).

Each row is costed by the brain (rules/brain.py quote_costings: a fabric code the brain holds is shown with the brain's own
costing, the same figures as its purchase's row; any other with the brain's costing function on today's rates: no second
costing path). A should-cost the brain marks "Not reliable (data conflict)" is never shown, in any table, draft or Excel.

Quote terms (GP): quotes are delivered prices, freight included, GST excluded. Every quote is put on that footing:
    quote, delivered, ex-GST = the price as written / (1 + GST%) where the sheet's prices include GST
                               + the freight a metre where the sheet's prices exclude freight
    should-cost, delivered = should-cost + the freight a metre (when the lane has a rate)
    gap = quote, delivered - should-cost, delivered
The freight a metre is the lane's rate a kilo (Rates and settings > Freight charges: the mill to the receiving plant) times the cloth's kilos
a metre (GSM x finished width in metres / 1000). With no rate for the lane: "Freight not set: the difference includes
freight". The terms are ticked per upload, and every row says how its quote was put on that footing.

Each row is placed in an Items group: the brain's Fab groups (rules/fab_groups.py, F0001 ...). A code the purchase history
holds is in its own group; any other is placed by its construction with the same nine fields, tidied the same way
(fab_groups.signature_of): in the group with that construction where there is one, else in an Items group of its own for
that new construction, numbered N0001 onward apart from the Fab groups (which stay the purchase history's own); once a
purchase of that construction makes a Fab group, its rows are shown in it. The Negotiation desk (rules/desk.py) keeps one
row per Items group and mill.

Price basis (GP, 3 Dec 2026, a setting an admin changes): "Ex-mill + freight" (the default) sets the quote, ex-mill, plus the
lane's freight against should-cost plus the same freight, ex-GST; "C2FO" sets the price on the mill's payment terms
(ex-mill x (1 + C2FO %), 2.84% unless changed) plus freight against it instead. Either way the C2FO price is its own column,
and the page says which basis is in use. A mill's own price sheet gives ex-mill prices: its lane's freight is added.

A mill's price sheet has its own arithmetic checked (base + upcharges +/- quantity terms = price -> ex-mill), and the rate
card it was priced on (base at the standard EPI x PPI, Rs an extra end, Rs an extra pick) is worked back from its rows and
kept per mill (mill_rate_card), so each later sheet is set against the mill's earlier ones. A sheet in any other layout is
read through a named column mapping (a template), kept per mill, else per uploader, and used again without asking."""
import datetime as dt
import hashlib
import io
import json
import math
import statistics
import re
import threading

import pandas as pd

import data_calculator as dc
import data_purchases as dp
import masters
import mill_sheet
import store
from foundation import clock
from rules import common, mills
from rules import uploads as upload_log      # IA v3 part H: each file brought in gets its row on the Uploads page

TERMS_DEFAULT = {"freight_included": True, "gst_included": False, "gst_pct": 5.0}
GST_RANGE = (0.0, 28.0)
MOVED_KIND = "fabric list before F2"
ONE_AT_A_TIME = "Added from Create cost"
PRICE_LIMITS = (1.0, 50000.0)            # a price a metre (as the tracker's)
WHATIF_LIMITS = {"yarn": (-25.0, 40.0), "conv": (-20.0, 30.0)}      # the iFactory blueprint's sliders
NOT_RELIABLE = "Not reliable (data conflict)"
TEMPLATE_EXTRA = [("Order quantity (m)", "The metres the quote is for (the Rs at stake is the gap times these)"),
                  ("Receiving plant", "The plant the cloth goes to (its freight lane: Rates and settings > Freight charges); blank: the upload's plant"),
                  ("Price unit", "Rs/m or Rs/kg: a price a kilo is put a metre (x the fabric's kg a metre); blank: the upload's terms"),
                  ("GST included", "Yes or No: Yes takes the GST out (/ 1.05 at 5%); blank: the upload's terms"),
                  ("Freight included", "Yes or No: No adds the lane's freight to the quote; blank: the upload's terms")]
# a quote's own terms (the gap study of 3 Dec 2026, iFactory's quote form): per row, over the upload's ticks
ROW_TERMS = ("Price unit", "GST included", "Freight included")
REASON_COLUMN = "Reason"      # Bulk upload's "Download the failed rows" adds it last (rules/quote_job.py); read back, set aside
UNDERSTOOD_COLUMN = "Understood as"     # ... and this one just before it (GP's Q14, 15 Dec 2026): set aside with it


def _without_reason(df):
    if len(df.columns) and str(df.columns[-1]).strip() == REASON_COLUMN:
        df = df.iloc[:, :-1]
        if len(df.columns) and str(df.columns[-1]).strip() == UNDERSTOOD_COLUMN:
            df = df.iloc[:, :-1]
    return df
TERM_WORDS = {"Price unit": ("per_kg", {"rs/kg": True, "kg": True, "per kg": True, "rs per kg": True, "/kg": True,
                                        "rs/m": False, "m": False, "per m": False, "rs per m": False, "/m": False, "mtr": False, "metre": False, "meter": False}),
              "GST included": ("gst_included", None), "Freight included": ("freight_included", None)}
YES = ("yes", "y", "true", "1", "included", "incl", "incl.", "with")
NO = ("no", "n", "false", "0", "excluded", "excl", "excl.", "without", "ex")


def row_terms(sel):
    """A quote's own terms from its row (Price unit, GST included, Freight included): {terms key: bool} for those given and
    read; (terms, notes) with a note for a word not read (the upload's terms are kept for it)."""
    own, notes = {}, []
    for field in ROW_TERMS:
        v = (sel or {}).get(field)
        if v is None or _blank(v):
            continue
        key, words = TERM_WORDS[field]
        w = str(v).strip().lower().replace(" ", " ")
        if words is not None:
            hit = words.get(w.replace(" ", "") if w.replace(" ", "") in words else w)
        else:
            hit = True if w in YES else False if w in NO else None
        if hit is None:
            notes.append(f"{field} '{v}' not read (Rs/m or Rs/kg; Yes or No): the upload's terms kept")
        else:
            own[key] = hit
    return own, notes


def _now():
    return store._now()


# ------------------------------------------------------------------ the Calculator's settings (an admin's), kept in app_setting
BASIS_EXMILL, BASIS_C2FO = "ex-mill", "c2fo"
BASIS_WORDS = {BASIS_EXMILL: "Ex-mill + freight", BASIS_C2FO: "C2FO (payment terms) + freight"}
FEATURE_STATES = {"admins": "Shown to admins only (the first weeks)", "everyone": "Shown to everyone"}
# an index-linked price clause, outside its band (GP's decision of 3 Dec 2026: only the part beyond the band, by default; the
# whole move is iFactory's way, with a jump at the band's edge)
BAND_RULES = {"beyond": "Only the part of the move beyond the band", "whole": "The whole move (iFactory's: a jump at the band's edge)"}
# name: (default, what it is, check) -- kept in the app's settings table (store.change_settings: who and when, every change)
SETTINGS = {
    "calc_price_basis": (BASIS_EXMILL, "The price a quote is set against should-cost on: Ex-mill + freight, or C2FO (ex-mill x (1 + C2FO %)) + freight",
                         lambda v: v if v in BASIS_WORDS else None),
    "calc_c2fo_pct": (2.84, "C2FO %: what the mill adds to the ex-mill price for its payment terms",
                      lambda v: round(float(v), 4) if 0 <= float(v) <= 10 else None),
    "calc_feature": ("admins", "Who sees the Negotiation desk, Mills, What-if, Uploads and Plan purchases (Upload quotes is everyone's: it took Bulk upload's place)",
                     lambda v: v if v in FEATURE_STATES else None),
    "calc_index_band": ("beyond", "An index-linked price clause, outside its band: only the part of the move beyond the band, or the whole move",
                        lambda v: v if v in BAND_RULES else None),
    # part F2.5 (rules/quote_history.py): when a mill's latest quote is flagged Re-quote
    "calc_requote_days": (90, "A quote older than this many days is flagged Re-quote",
                          lambda v: int(float(v)) if 1 <= float(v) <= 3650 and float(v) == int(float(v)) else None),
    "calc_requote_band_pct": (3.0, "A quote whose yarn rates or index moved beyond this band (%) since its date is flagged Re-quote",
                              lambda v: round(float(v), 2) if 0.5 <= float(v) <= 25 else None),
}


def settings():
    """{name: value}: what an admin set, else the default."""
    try:
        held = store.get().read_settings()
    except store.StoreUnavailable:
        held = {}
    out = {}
    for k, (d, _, ok) in SETTINGS.items():
        try:
            v = ok(held[k]["value"]) if k in held else None
        except (TypeError, ValueError):
            v = None
        out[k] = d if v is None else v
    return out


def settings_key():
    """What the figures rest on among the settings (the basis and the C2FO %), for the pages' memos."""
    v = settings()
    return (v["calc_price_basis"], v["calc_c2fo_pct"])


def basis():
    """{key, words, c2fo_pct, line}: the price basis in use, as each page states it."""
    v = settings()
    k, pct = v["calc_price_basis"], float(v["calc_c2fo_pct"])
    words = BASIS_WORDS[k] + (f" (ex-mill + {pct:g}%)" if k == BASIS_C2FO else "")
    return {"key": k, "words": words, "c2fo_pct": pct,
            "line": f"Price basis: {words}, set against should-cost + freight, GST out. "
                    + ("The C2FO price is shown apart, never in the gap." if k == BASIS_EXMILL else "The ex-mill price is shown beside it.")}


def feature_for(headers):
    """{state, shown, words}: whether this person sees the Calculator's new parts (the feature switch: a setting until the
    feature flag table (part F0) is in; then it reads that). With user roles off, everyone is an admin, so it is shown."""
    from rules import access
    state = settings()["calc_feature"]
    shown = state == "everyone"
    if not shown:
        try:
            me = access.person(headers or {})
            shown = (not me.get("on")) or me.get("role") == access.ADMIN
        except Exception:
            shown = False
    return {"state": state, "shown": bool(shown), "words": FEATURE_STATES[state]}


# the addresses the switch holds back: each calls feature_or_403 (rules/calculator_routes.py, rules/negotiate_routes.py; the
# connector checks hold this list to them). The AI assistant's tools mirroring one are held to the switch too
# (mcp_server.tool); the Calculator's overview tool hides what its screen hides (feature_shown_to).
FEATURE_ROUTES = frozenset({
    "GET /api/calculator/uploads/{upload_id}/file", "POST /api/calculator/download", "POST /api/calculator/whatif",
    "GET /api/calculator/indexes", "POST /api/calculator/indexes", "POST /api/calculator/indexes/reading",
    "POST /api/calculator/indexes/reading/remove", "GET /api/calculator/breakup", "POST /api/calculator/breakup",
    "GET /api/calculator/conversion", "GET /api/desk", "GET /api/desk/log", "POST /api/desk/change", "POST /api/desk/draft",
    "GET /api/plan", "GET /api/plan/download", "GET /api/walkaway", "GET /api/meeting/mills", "GET /api/meeting",
    "GET /api/meeting/download", "POST /api/meeting/agreed", "GET /api/quotes/history", "GET /api/quotes/requote", "GET /api/club"})
FEATURE_WORDS = ("The Negotiation desk, Mills, What-if, Uploads and Plan purchases are shown to admins first: an admin can show "
                 "them to everyone (Right cost > Quote uploads > Settings).")


def feature_shown_to(caller):
    """The switch for the AI assistant's caller (BE-Connect): the fixed token (the Admin role's permissions) and an Admin
    through Claude see the new parts; anyone else only once an admin shows them to everyone, as on the screens."""
    if caller.get("kind") == "token":
        return True
    from rules import access
    return caller.get("role") == access.ADMIN or settings()["calc_feature"] == "everyone"


def feature_refusal(route, caller):
    """None if this caller may use a tool mirroring `route` (an address under the switch or not); else the words."""
    if route not in FEATURE_ROUTES or feature_shown_to(caller):
        return None
    return FEATURE_WORDS + " Nothing was done."


def feature_or_403(headers):
    if not feature_for(headers)["shown"]:
        raise common.Refused(403, FEATURE_WORDS)


def settings_view():
    held = {}
    try:
        held = store.get().read_settings()
        log = [e for e in store.get().read_setting_log(limit=50) if e["name"] in SETTINGS]
    except store.StoreUnavailable:
        log = []
    now = settings()
    return {"settings": [{"name": k, "value": now[k], "default": d, "what": what, "at": (held.get(k) or {}).get("at"), "by": (held.get(k) or {}).get("by")}
                         for k, (d, what, _) in SETTINGS.items()],
            "choices": {"calc_price_basis": [[k, w] for k, w in BASIS_WORDS.items()], "calc_feature": [[k, w] for k, w in FEATURE_STATES.items()],
                        "calc_index_band": [[k, w] for k, w in BAND_RULES.items()]},
            "basis": basis(), "log": _named(log, "by")}


def _named(rows, *fields):
    """The rows with "<field>_name" beside who did it (rules/access.py add_names): by name on screen, the address in its
    hover (GP, 13 Dec 2026: names, not e-mails)."""
    from rules import access
    return access.add_names(rows, *fields)


def settings_change(payload, who=""):
    """{values: {name: value}}: an admin's; each checked; all or none kept, with who and when. Answers settings_view()."""
    vals = (payload or {}).get("values") if isinstance(payload, dict) else None
    if not isinstance(vals, dict) or not vals:
        raise common.Refused(400, "Nothing to change: give the settings and their values")
    clean = {}
    for k, v in vals.items():
        if k not in SETTINGS:
            raise common.Refused(400, f"There is no Calculator setting '{str(k)[:40]}'")
        try:
            x = SETTINGS[k][2](v)
        except (TypeError, ValueError):
            x = None
        if x is None:
            raise common.Refused(400, {"calc_price_basis": "The price basis is ex-mill or c2fo", "calc_c2fo_pct": "C2FO % is from 0 to 10",
                                       "calc_feature": "Show it to admins or everyone",
                                       "calc_index_band": "The band rule is beyond or whole",
                                       "calc_requote_days": "Re-quote after a whole number of days, from 1 to 3,650",
                                       "calc_requote_band_pct": "The re-quote band is from 0.5% to 25%"}[k])
        clean[k] = x
    store.get().change_settings(clean, who=who)
    return settings_view()


def _blank(v):
    return mill_sheet._blank(v)


# ------------------------------------------------------------------ every F2 download written safely (the security review of 3 Dec 2026)
# a text a mill or a person typed (a remark, a code, a file name) that starts with = + - @ or a tab / return is taken by Excel
# (and by a CSV opened in it) for a formula: it is written with a ' before it, so it is shown as typed and never run
FORMULA_START = ("=", "+", "-", "@", "\t", "\r")


def clean_name(name, most=120):
    """A file's name as kept and given back: no folder, no control character or quote, at most `most` characters."""
    import os.path
    import unicodedata
    s = os.path.basename(str(name or "").replace("\\", "/"))
    s = "".join(ch for ch in s if unicodedata.category(ch)[0] != "C" and ch not in '"<>|*?')
    return s.strip()[:most]


def safe_cell(v):
    return "'" + v if isinstance(v, str) and v.startswith(FORMULA_START) else v


def safe(df):
    """A copy of df whose every text cell is safe_cell's (numbers, dates and blanks as they are)."""
    return df.map(safe_cell) if len(df) else df


def excel_bytes(sheets):
    """{sheet name: DataFrame} -> an .xlsx's bytes, the writer told to take no text for a formula or a link (as
    rules/forecast.py does): a text starting with = is written as text, as it is (no ' in front: Excel would show it)."""
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="xlsxwriter", engine_kwargs={"options": {"strings_to_formulas": False, "strings_to_urls": False}}) as xw:
        for name, df in sheets.items():
            df.to_excel(xw, sheet_name=name, index=False)
    return buf.getvalue()


def csv_bytes(df):
    """A download's CSV: a CSV has no "text" type, so a text cell starting like a formula gets a ' in front (safe)."""
    return safe(df).to_csv(index=False).encode("utf-8-sig")


# ------------------------------------------------------------------ part F0's change record (audit_log), for part F2's changes
AUDIT_ENTITIES = {
    "calc_upload": "Right cost's uploads (kept and cleared)",
    "desk_row": "Negotiation desk rows (step, status, remarks, Agreed)",
    "plan_row": "Plan purchases rows",
    "yarn_index": "Reference yarn indexes (What-if's index clause)",
    "yarn_index_reading": "Readings of a reference index",
    "mill_breakup": "Mills' own cost break-ups",
    "list_line": "Right cost lines changed in New cost (each choice, was and now)",      # rules/fabric_list.py, GP 16 Dec 2026
}


def record(entity, entity_id, action, before=None, after=None, who="", c=None):
    """One change of part F2 in F0's change record (foundation/audit.py), inside the caller's transaction (c): kept with the
    change or not at all (the security review of 3 Dec 2026)."""
    try:
        from foundation import audit as f0_audit
    except ImportError:             # (a checkout without part F0)
        return None
    for k, v in AUDIT_ENTITIES.items():
        f0_audit.ENTITIES.setdefault(k, v)
    return f0_audit.record(entity, str(entity_id), action, before=before, after=after, who=who or "", c=c)


# ------------------------------------------------------------------ the terms of an upload
def terms_of(payload):
    """The terms ticked on an upload: {freight_included, gst_included, gst_pct}. Refused when the GST rate is not one."""
    p = payload or {}
    yes = lambda v, d: d if v is None or v == "" else str(v).strip().lower() in ("1", "true", "yes", "on")
    t = {"freight_included": yes(p.get("freight_included"), True), "gst_included": yes(p.get("gst_included"), False)}
    try:
        g = float(p.get("gst_pct") if p.get("gst_pct") not in (None, "") else TERMS_DEFAULT["gst_pct"])
    except (TypeError, ValueError):
        raise common.Refused(400, "The GST rate is not a number: type it in per cent (5 for 5%)")
    if not GST_RANGE[0] <= g <= GST_RANGE[1]:
        raise common.Refused(400, f"The GST rate is {g:g}%: it is between {GST_RANGE[0]:g}% and {GST_RANGE[1]:g}%")
    t["gst_pct"] = g
    t["per_kg"] = yes(p.get("per_kg"), False)          # the iFactory blueprint: a quote per kilo is put per metre (x kg a metre)
    return t


def basis_of_kind(t, kind, mapping=None):
    """A mill's own price sheet gives ex-mill prices (its 'Ex mill price' column, freight out): the lane's freight is added to
    them whatever was ticked, and said. So is a mapped sheet whose price column is headed ex-mill."""
    head = str((mapping or {}).get("Ex mill price") or "").lower().replace(" ", "").replace("-", "").replace(".", "")
    if kind == "mill sheet" or "exmill" in head:
        why = "the mill's price sheet gives ex-mill prices" if kind == "mill sheet" else f"its price column ({mapping['Ex mill price']}) is ex-mill"
        return dict(t, freight_included=False, freight_why=why + ": the lane's freight is added to them")
    return t


def terms_words(t):
    """How an upload's prices were written, in a buyer's words."""
    f = "freight included" if t.get("freight_included", True) else "freight excluded"
    g = f"GST of {t.get('gst_pct', 5):g}% included" if t.get("gst_included") else "GST excluded"
    usual = t.get("freight_included", True) and not t.get("gst_included") and not t.get("per_kg")
    return f"Prices as written: {f}, {g}" + (", Rs a kilo" if t.get("per_kg") else "") + (" (the usual terms)" if usual else "")


# ------------------------------------------------------------------ freight: the lane of a quote
def lane_rate(supplier, plant):
    """(the freight a kilo of the lane from this mill to this plant, how it was found) or (None, why not). With no plant:
    the mill's one lane, where its rates are all to one plant."""
    from rules import freight
    h = freight.held()
    by = h[0]
    day = clock.today_iso()
    plant = str(plant or "").strip()
    if plant:
        r = freight.rate_for(supplier, plant, day, h)
        if r is not None and r["how"] != freight.DEFAULT_HOW:
            return float(r["rs_per_kg"]), f"the lane's rate ({r['how']}) to plant {plant}"
    group = mills.mill_key(freight.split_supplier(supplier)[1] if supplier else "")
    dflt = freight.default_for(day, h)          # IA v3 F4: Standard's default, whenever no lane rate is found
    if dflt is not None:
        dflt = (float(dflt["rs_per_kg"]), f"Standard rates' default freight (from {dflt['valid_from']}): no lane rate found")
    if not group:
        return dflt or (None, "no mill named")
    to = {}
    for rows in by.values():
        mine = [x for x in rows if x.get("mill_group") == group and (not plant or x["plant"] == plant)]
        if mine:
            r = freight._in_force(mine, day)
            to.setdefault(r["plant"], []).append(float(r["rs_per_kg"]))
    if not to:
        return dflt or (None, f"no freight rate for {supplier}" + (f" to plant {plant}" if plant else ""))
    if len(to) > 1:
        return None, f"{supplier} has freight lanes to {len(to)} plants: name the receiving plant on the upload"
    p, rates = next(iter(to.items()))
    rate = round(statistics.median(rates), 4)
    return rate, (f"the lane's rate to plant {p}" if len(rates) == 1 else f"the median of the mill's {len(rates)} factory lanes to plant {p}")


# ------------------------------------------------------------------ the Items group: the brain's Fab groups
def _spec_of_choices(sel, m):
    """A PLM-like specification from a row's costing choices, so fab_groups.signature_of reads it as it reads the PLM's: the
    nine fields of a Fab group."""
    counts = dict(zip(m["Yarn_Rates"]["Yarn key"], m["Yarn_Rates"]["Count"]))
    count = lambda k: counts.get(sel.get(k)) or sel.get(k.replace("yarn", "count")) or ""
    return {"article_productgroup_name": "Woven", "cust_blend_name": str(sel.get("Content") or "100% cotton"),
            "cust_dyemethod_name": str(sel.get("Route") or ""), "cust_weavetype_name": str(sel.get("Weave") or ""),
            "cust_warpcount": str(count("Warp yarn")), "cust_weftcount": str(count("Weft yarn")),
            "cust_epi": str(sel.get("EPI") or ""), "cust_ppi": str(sel.get("PPI") or ""),
            "cust_finishedwidth": str(sel.get("Finished width (in)") or ""), "cust_finishedwidth_uom": "in",
            "cust_finish_name": str(sel.get("Finish") or "")}


def _loose(f):
    """The fields that must agree for a looser match (weave by its group, finish not at all): a mill writes those its own way."""
    import grouping
    return (str(f["content"]).lower(), str(f["route"]).lower(), str(f["warp"]).lower(), str(f["weft"]).lower(),
            float(f["epi"]), float(f["ppi"]), grouping.weave_group(f["weave"]) or str(f["weave"]).lower())


def place(items, m=None, who=""):
    """Each row's Items group: {key: (group code shown, how in words)} for items {key: (fabric code, costing choices)}.
    In order: the code's own group in the purchase history; else its construction (the Fab library's specification of the
    code, else the row's costing choices) matched to a group as the brain matches (the nine fields, widths within half an
    inch); else, the weave read by its group and the finish left aside, the one group that matches; else a new group, by
    the same numbering."""
    from rules import fab_groups, fab_library
    m = m if m is not None else common.get_masters()
    out, todo = {}, {}
    by_code = fab_groups.by_code()
    codes = {str(c or "").strip() for c, _ in items.values() if c}
    try:
        specs = fab_library.specs_for(sorted(codes - set(by_code))) or {}
    except Exception:
        specs = {}
    for key, (code, sel) in items.items():
        code = str(code or "").strip()
        g = by_code.get(code) if code else None
        if g and g.get("code"):
            out[key] = (g["code"], f"its own Fab group in the purchase history ({code} was bought)")
            continue
        spec, whose = (specs.get(code), "the Fab library's specification of " + code) if code in specs else (None, None)
        fields = None
        if spec:
            fields, sig, why = fab_groups.signature_of(spec)
        if fields is None and sel:
            spec, whose = _spec_of_choices(sel, m), "the construction on the sheet"
            fields, sig, why = fab_groups.signature_of(spec)
        if fields is None:
            out[key] = (None, "not grouped: " + (why if sel or spec else "no construction") if (sel or spec) else "not grouped: no construction")
            continue
        todo[key] = (fields, sig, whose)
    if not todo:
        return out
    with store.get().tx() as c:
        groups = dp.groups(c)
    live = {gid: g for gid, g in groups.items() if g["merged_into"] is None}
    rest = lambda sig: fab_groups._rest(sig)
    by_rest, by_loose = {}, {}
    for gid, g in live.items():
        by_rest.setdefault(rest(g["signature"]), []).append(g)
        try:
            by_loose.setdefault(_loose(g), []).append(g)
        except (TypeError, ValueError):
            pass
    within = lambda w, g: g["width_in"] - fab_groups.WIDTH_TOLERANCE - 1e-9 <= w <= (g["width_to"] or g["width_in"]) + fab_groups.WIDTH_TOLERANCE + 1e-9
    fresh = {}
    for key, (fields, sig, whose) in todo.items():
        w = fields["width_in"]
        hit = [g for g in by_rest.get(rest(sig), []) if within(w, g)]
        if hit:
            out[key] = (sorted(hit, key=lambda g: g["code"])[0]["code"], f"its construction ({whose}) is this group's")
            continue
        loose = [g for g in by_loose.get(_loose(fields), []) if within(w, g)]
        if len(loose) == 1:
            out[key] = (loose[0]["code"], f"its construction ({whose}) matches this group's, the weave by its group and the finish left aside")
            continue
        fresh.setdefault(sig, []).append((key, fields, whose))
    if fresh:
        made = _new_groups({sig: v[0][1] for sig, v in fresh.items()})
        for sig, rows in fresh.items():
            for key, _, whose in rows:
                out[key] = (made[sig], f"a new construction ({whose}), not bought yet: an Items group of its own")
    return out


def _new_groups(fields_by_sig):
    """Items groups for these new constructions (none of the purchase history's): N0001 onward, apart from the Fab groups, so
    the purchase history's numbering is never taken by a quote (a signature held already keeps its code). {signature: code}."""
    from rules import fab_groups
    rows = []
    for sig, f in fields_by_sig.items():
        f = dict(f, width_to=f["width_in"])
        try:
            name = fab_groups.name_of(f)
        except Exception:
            name = ""
        rows.append((sig, name, f))
    with store.get().tx(write=dc.KIND) as c:
        return dc.add_new_groups(c, rows, _now())


def group_names(codes):
    """{group code shown: its name} for these codes (merged ones: the group they went into)."""
    from rules import fab_groups
    if not codes:
        return {}
    with store.get().tx() as c:
        groups = dp.groups(c)
        news = dc.new_groups(c) if any(str(x).startswith("N") for x in codes) else {}
        bought = dp.group_ids_by_signature(c, [g["signature"] for g in news.values()]) if news else {}
    by = {g["code"]: gid for gid, g in groups.items()}
    out = {}
    for code in codes:
        gid = by.get(code)
        if gid is None and code in news and news[code]["signature"] in bought:
            gid = bought[news[code]["signature"]]      # bought since: shown in the Fab group the purchase made
        if gid is not None:
            f = fab_groups.final(groups, gid)
            out[code] = {"code": groups[f]["code"], "name": groups[f]["name"]}
        elif code in news:
            out[code] = {"code": code, "name": (news[code]["name"] + " " if news[code]["name"] else "") + "(a new construction, not bought yet)"}
    return out


# ------------------------------------------------------------------ reading a sheet
def _plant_of(r):
    for k in ("Receiving plant", "Plant", "Delivery plant"):
        v = r.get(k)
        if not _blank(v):
            return str(v).strip()
    return ""


# ------------------------------------------------------------------ any mill's layout: map its columns, remembered per mill
# GP (3 Dec 2026): a missing input must not block: a sheet in neither layout is read through a column mapping, chosen once on
# the upload (the tool guesses it from the headings) and remembered for that mill. The fields are the mill price sheet's
# (mill_sheet.to_inputs reads them as a mill writes them: counts as 40 or 2/80, width in cm or inches, YD or NYD ...).
MAP_FIELDS = [
    # (field, in a buyer's words, needed to cost, words a heading may hold to be guessed as it)
    ("Fab Code", "Fabric code", True, ("fab code", "fabric code", "fab. code", "article", "article no", "quality", "item code", "code", "sort no", "design")),
    ("Ex mill price", "Price a metre (Rs, ex-mill)", True, ("ex mill price", "ex mill", "ex-mill", "exmill", "rate", "price", "rs/m", "rs per m", "cost")),
    ("Warp", "Warp count", True, ("warp count", "warp")),
    ("Weft", "Weft count", True, ("weft count", "weft")),
    ("EPI", "EPI (ends an inch)", True, ("epi", "ends", "reed")),
    ("PPI", "PPI (picks an inch)", True, ("ppi", "picks", "pick")),
    ("F.W.", "Finished width (cm or inches)", True, ("f.w.", "f.w", "fw", "finished width", "fin width", "fin. width", "width", "cuttable")),
    ("Weave", "Weave", True, ("weave", "structure")),
    ("YD/NYD", "Yarn dyed or not (YD / NYD)", True, ("yd/nyd", "yd", "dyed", "route", "process")),
    ("Material Type", "Material (100% cotton ...)", False, ("material type", "material", "content", "blend", "composition", "fibre", "fiber")),
    ("Finish", "Finish", False, ("finish",)),
    ("Total order qnty", "Metres (order quantity)", False, ("total order qnty", "order qnty", "qty", "qnty", "quantity", "metres", "meters", "mtrs", "order")),
    ("Variety", "Pattern (solid, check, stripe)", False, ("variety", "pattern")),
    ("Brand", "Brand or description", False, ("brand", "description", "desc")),
    ("Del Date", "Delivery date", False, ("del date", "del. date", "delivery date", "dispatch date")),
    ("Status", "Status (the mill's)", False, ("status",)),
    ("Quality comment", "Quality comment", False, ("quality comment", "quality remark", "qc comment")),
    ("Rahul's comment", "Merchandiser's comment", False, ("rahul", "merchant", "merchandiser", "comment", "remark")),
    ("C2FO @2.84%", "Price on payment terms (C2FO)", False, ("c2fo", "payment term", "credit price")),
    ("Receiving plant", "Receiving plant", False, ("receiving plant", "plant", "delivery plant")),
    ("Price unit", "Price unit (Rs/m or Rs/kg), this quote's", False, ("price unit", "unit", "uom", "per kg", "rs/kg")),
    ("GST included", "GST included? (Yes / No), this quote's", False, ("gst included", "gst incl", "incl gst", "with gst", "incl. gst")),
    ("Freight included", "Freight included? (Yes / No), this quote's", False, ("freight included", "freight incl", "incl freight", "incl. freight")),
]
# words that keep a heading from a field however well it matches otherwise ("Quality comment" is no fabric code)
MAP_NOT = {"Fab Code": ("comment", "remark"), "Ex mill price": ("c2fo", "base", "std", "upch", "total price", "payment"),
           "Total order qnty": ("date", "no", "status"), "Brand": ("comment",), "Weave": ("upch",), "Finish": ("upch",),
           "EPI": ("std", "diff", "upch"), "PPI": ("std", "diff", "upch"), "Status": ("comment",)}
INFO_FIELDS = ("Del Date", "Status", "Quality comment", "Rahul's comment")          # shown as information, carried to the desk
MAP_LABEL = {f: label for f, label, _, _ in MAP_FIELDS}
MAP_CONSTANT = {"YD/NYD": ["YD", "NYD"], "Material Type": ["100% Cotton"]}       # a whole sheet of one kind: chosen, not a column


def _headed(df):
    """The sheet with its heading row found: a mill's sheet often has a title or a date above the headings. The first of the
    first 15 rows with three or more cells of text is taken as the headings."""
    named = [c for c in df.columns if not str(c).startswith("Unnamed")]
    if len(named) >= 3:
        return df.rename(columns=lambda c: str(c).strip())
    for i in range(min(15, len(df))):
        cells = [v for v in df.iloc[i].tolist() if isinstance(v, str) and v.strip()]
        if len(cells) >= 3:
            out = df.iloc[i + 1:].copy()
            out.columns = [str(v).strip() if not _blank(v) else f"Column {k + 1}" for k, v in enumerate(df.iloc[i].tolist())]
            out.index = range(i + 1, i + 1 + len(out))          # its Excel row is still index + 2
            return out
    return df.rename(columns=lambda c: str(c).strip())


def guess_mapping(headings):
    """{field: heading} as the headings suggest (each heading used once, the longest word matched first)."""
    low = {h_: str(h_).strip().lower() for h_ in headings}
    used, out = set(), {}
    exact = {f: h_ for f, _, _, words in MAP_FIELDS for h_, l in low.items() if l in words[:2]}   # a heading named as GP's sheet names it
    for f, h_ in exact.items():
        if h_ not in used and f not in out:
            out[f] = h_
            used.add(h_)
    for field, _, _, words in MAP_FIELDS:
        if field in out:
            continue
        best = None
        for w in words:
            hit = [h_ for h_, l in low.items() if h_ not in used and (l == w or w in l) and not any(x in l for x in MAP_NOT.get(field, ()))]
            if hit:
                best = sorted(hit, key=lambda x: (low[x] != w, len(low[x])))[0]
                break
        if best is not None:
            out[field] = best
            used.add(best)
    return out


def _mapping_of(payload):
    raw = (payload or {}).get("mapping")
    if raw in (None, ""):
        return None
    try:
        got = json.loads(raw) if isinstance(raw, str) else raw
    except ValueError:
        raise common.Refused(400, "The column mapping could not be read: choose the columns again")
    if not isinstance(got, dict):
        raise common.Refused(400, "The column mapping could not be read: choose the columns again")
    out = {}
    for k, v in got.items():
        if k not in MAP_LABEL or v in (None, ""):
            continue
        if isinstance(v, dict):
            val = str(v.get("value") or "").strip()
            if k not in MAP_CONSTANT or val not in MAP_CONSTANT[k]:
                raise common.Refused(400, f"{MAP_LABEL[k]}: choose a column, or one of {', '.join(MAP_CONSTANT.get(k, []))}")
            out[k] = {"value": val}
        else:
            out[k] = str(v)
    return out


def saved_mapping(mill, who="", headings=None):
    """The template to read a sheet with: the mill's own, else the uploader's, else (headings given) any template whose every
    column the sheet has (the one with the most fields). (mapping, {key, name, whose}) or (None, None)."""
    with store.get().tx() as c:
        maps = dc.mappings(c)
    by = {m_["mill_key"]: m_ for m_ in maps}
    fits = lambda m_: headings is None or all(isinstance(v, dict) or v in headings for v in json.loads(m_["mapping"]).values())
    picks = []
    if mill and mills.mill_key(mill) in by:
        picks.append((by[mills.mill_key(mill)], f"the template kept for {mill}"))
    if who and f"by:{who}" in by:
        picks.append((by[f"by:{who}"], "your own template"))
    if headings is not None:
        rest = sorted((m_ for m_ in maps if fits(m_)), key=lambda m_: (-len(json.loads(m_["mapping"])), m_["saved_at"]))
        picks += [(m_, f"the template {m_['name'] or m_['mill']} (its columns are all on this sheet)") for m_ in rest]
    for m_, whose in picks:
        if fits(m_):
            return json.loads(m_["mapping"]), {"key": m_["mill_key"], "name": m_["name"] or f"{m_['mill']} layout", "whose": whose}
    if picks:                                 # the mill's own, though this sheet lacks some of its columns: offered, not used
        m_, whose = picks[0]
        return json.loads(m_["mapping"]), {"key": m_["mill_key"], "name": m_["name"] or f"{m_['mill']} layout", "whose": whose, "unfit": True}
    return None, None


def _mapped_rows(df, mapping, m):
    """The rows of a sheet read through a mapping: each as a mill sheet row (mill_sheet.to_inputs reads it), costed as a
    template row is (no mill build-up to check)."""
    missing = [MAP_LABEL[f] for f, _, need, _ in MAP_FIELDS if need and f not in mapping]
    absent = [f"{MAP_LABEL[f]} ({v})" for f, v in mapping.items() if isinstance(v, str) and v not in df.columns]
    if absent:
        raise common.Refused(400, "The sheet has no column " + "; ".join(absent) + ": choose the columns again")
    rows = []
    for i, r in df.iterrows():
        r = r.to_dict()
        if all(_blank(v) for v in r.values()):
            continue
        row = {f: (v["value"] if isinstance(v, dict) else r.get(v)) for f, v in mapping.items()}
        if all(_blank(row.get(f)) for f in ("Fab Code", "EPI", "PPI", "Warp", "Ex mill price")):
            continue                       # a total or a note under the table
        taken = {v for v in mapping.values() if isinstance(v, str)}
        info = mill_sheet.info_of(row)
        c2fo = mill_sheet._num(row.get(mill_sheet.C2FO_COLUMN))
        if c2fo is not None:
            info[mill_sheet.C2FO_COLUMN] = c2fo
        extra = {str(k): (v.isoformat()[:10] if hasattr(v, "isoformat") else common.clean(v)) for k, v in r.items()
                 if k not in taken and not _blank(v) and not str(k).startswith("Column ")}
        if extra:
            info["extra"] = extra          # GP: a column no field took is kept, as information
        cotton = "Material Type" not in mapping and _blank(row.get("Material Type"))
        if cotton:
            row["Material Type"] = "100% Cotton"
        sel, problems, notes = mill_sheet.to_inputs(row, m)
        if cotton:
            notes = list(notes) + ["no material column on the sheet: taken as 100% cotton"]
        qty = mill_sheet._num(row.get("Total order qnty"))
        if qty:
            sel["Order quantity (m)"] = qty
        sel.update({k: str(row[k]).strip() for k in ROW_TERMS if not _blank(row.get(k))})        # a quote's own terms
        price_raw = row.get("Ex mill price")
        if not _blank(price_raw) and mill_sheet._num(price_raw) is None:
            sel["Quoted price (Rs/m)"] = str(price_raw)          # said as an error by the check, not silently dropped
        if missing:
            problems = problems + [f"no column chosen for {', '.join(missing)}"]
        rows.append({"n": int(i) + 2, "sel": sel, "mill": None, "problems": problems, "notes": notes, "plant": _plant_of(row), "info": info})
    return rows


# a quote sheet opened up (the security review of 3 Dec 2026): an .xlsx is a zip, and a small one can open up to gigabytes
# (a "zip bomb") and take the server down. Before pandas reads it: refused when it opens up to more than BOOK_MAX_MB in all,
# or when any one part of it is packed more than BOOK_MAX_RATIO times (a real sheet's parts are packed 5 to 20 times)
BOOK_MAX_MB = 60
BOOK_MAX_RATIO = 100
BOOK_TOO_BIG = ("This file opens up to far more than a quote sheet does (over {mb} MB, or packed unusually tightly), so it was "
                "not read. Save the mill's sheet again in Excel and upload that. Nothing was kept.")
_book_memo = {"sha": None, "book": None, "at": 0.0}
_book_lock = threading.Lock()
BOOK_MEMO_SECONDS = 60          # a book read is kept a minute (the check's "what this file holds" reads it again), never longer
BOOK_MEMO_MB = 20               # and only a book under 20 MB in memory: a bigger one is read again rather than kept


def guard_book(data):
    """Refused (413) when the workbook would open up to more than BOOK_MAX_MB or any part is packed over BOOK_MAX_RATIO
    times; a file that is not a zip is left to pandas (which says it cannot read it)."""
    import zipfile
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
    except (zipfile.BadZipFile, ValueError):
        return
    total = 0
    for i in z.infolist():
        total += i.file_size
        if i.file_size > 1024 * 1024 and i.file_size > BOOK_MAX_RATIO * max(i.compress_size, 1):
            raise common.Refused(413, BOOK_TOO_BIG.format(mb=BOOK_MAX_MB))
    if total > BOOK_MAX_MB * 1024 * 1024:
        raise common.Refused(413, BOOK_TOO_BIG.format(mb=BOOK_MAX_MB))


def open_book(data):
    """{sheet: DataFrame} of a quote sheet, read once (guarded first); the check's "what this file holds" reuses it."""
    import time
    sha = hashlib.sha256(data).hexdigest()
    with _book_lock:            # the sha and its book read and written together (uploads run on several threads)
        if _book_memo["sha"] == sha and time.monotonic() - _book_memo["at"] < BOOK_MEMO_SECONDS:
            return {k: v.copy() for k, v in _book_memo["book"].items()}
        _book_memo.update(sha=None, book=None, at=0.0)          # an old book is let go, whatever comes next
    guard_book(data)
    try:
        book = pd.read_excel(io.BytesIO(data), sheet_name=None)
    except Exception:
        raise common.Refused(400, "This file could not be read as an Excel workbook (.xlsx). Save the mill's sheet as Excel and upload that.")
    # the failed rows downloaded from Bulk upload, fixed and uploaded again: their Reason column is not part of the quote
    # (only when it is the sheet's last column, as that download writes it: a mill's own Reason column elsewhere stays)
    # (and the "Understood as" column just before it, GP's Q14, 15 Dec 2026)
    book = {k: _without_reason(df) for k, df in book.items()}
    size = sum(int(df.memory_usage(deep=True).sum()) for df in book.values())
    if size <= BOOK_MEMO_MB * 1024 * 1024:
        with _book_lock:
            _book_memo.update(sha=sha, book={k: v.copy() for k, v in book.items()}, at=time.monotonic())
    return book


def forget_book():
    """Let the book read go (after an upload is kept or a check answered: it is not needed again)."""
    with _book_lock:
        _book_memo.update(sha=None, book=None, at=0.0)


def read_book(filename, data, m, payload=None, who=""):
    """(kind, rows, sheet) of a mill sheet, the RightPrice template, or any other layout through a column mapping (the one
    sent, else the one remembered for the upload's mill); or a Refused saying what the file lacks. A sheet in neither layout
    with no mapping raises NeedsMapping (the check answers with the headings and a guess). Each row: {n (its row in Excel),
    sel (costing choices), mill (the mill's own columns, a mill sheet's), problems (why it cannot be costed), notes, plant}."""
    book = open_book(data)
    mapping = _mapping_of(payload)
    if mapping is None:
        for name, df in book.items():
            df = df.rename(columns=lambda c: str(c).strip())
            if mill_sheet.is_mill_sheet(df):
                rows, sheet_cols = [], mill_sheet.columns(m)
                for i, r in df.iterrows():
                    r = r.to_dict()
                    if all(_blank(v) for v in r.values()) or all(_blank(r.get(c)) for c in ("Fab Code", "EPI", "PPI", "Warp")):
                        continue
                    sel, problems, notes = mill_sheet.to_inputs(r, m)
                    sel.update({k: str(r[k]).strip() for k in ROW_TERMS if not _blank(r.get(k))})        # a quote's own terms
                    info = mill_sheet.info_of(r)
                    extra = {str(k): common.clean(v) for k, v in r.items() if k not in sheet_cols and not _blank(v)
                             and k not in ("Receiving plant", "Plant", "Delivery plant") + ROW_TERMS and not str(k).startswith("Unnamed")}
                    if extra:
                        info["extra"] = {k: (v.isoformat()[:10] if hasattr(v, "isoformat") else v) for k, v in extra.items()}
                    rows.append({"n": int(i) + 2, "sel": sel, "mill": mill_sheet.clean_row(r, m), "problems": problems, "notes": notes, "plant": _plant_of(r), "info": info})
                return "mill sheet", rows, name, None
            if {"Fabric code", "Route", "EPI", "PPI"} <= set(df.columns):
                rows = []
                for i, r in df.iterrows():
                    r = r.to_dict()
                    if all(_blank(v) for v in r.values()):
                        continue
                    plant = _plant_of(r)
                    sel = {k: v for k, v in r.items() if not _blank(v) and k not in ("Receiving plant", "Plant", "Delivery plant")}
                    rows.append({"n": int(i) + 2, "sel": sel, "mill": None, "problems": [], "notes": [], "plant": plant})
                return "RightPrice template", rows, name, None
    # any other layout: the sheet with the most rows, read through the mapping
    sheets = {name: _headed(df) for name, df in book.items()}
    name = max(sheets, key=lambda k: (len(sheets[k].dropna(how="all")), -list(sheets).index(k))) if sheets else None
    if name is None:
        raise common.Refused(400, "The file has no sheet")
    df = sheets[name]
    headings = [str(c) for c in df.columns]
    remembered, whose = None, None
    if mapping is None:
        remembered, whose = saved_mapping((payload or {}).get("mill"), who, headings)
        fits = bool(remembered) and not (whose or {}).get("unfit")
        if fits and str((payload or {}).get("remap") or "").lower() not in ("1", "true", "yes"):
            mapping = remembered
            _used_template.v = whose
    if mapping is None:
        raise NeedsMapping(name, headings, remembered if remembered and fits else guess_mapping(headings), remembered, whose)
    return "mapped sheet", _mapped_rows(df, mapping, m), name, mapping


class _Used(threading.local):
    v = None


_used_template = _Used()           # the template read_book used on this thread's last sheet (said on the check)


class NeedsMapping(Exception):
    """A sheet in neither layout, with no mapping: the check answers with its headings and a guess."""

    def __init__(self, sheet, headings, guess, remembered=None, whose=None):
        super().__init__("needs a column mapping")
        self.sheet, self.headings, self.guess, self.remembered, self.whose = sheet, headings, guess, remembered, whose

    def answer(self, filename, payload):
        return {"needs_mapping": True, "filename": filename, "sheet": self.sheet, "headings": self.headings,
                "fields": [{"field": f, "label": label, "needed": need, "constants": MAP_CONSTANT.get(f, [])} for f, label, need, _ in MAP_FIELDS],
                "guess": self.guess, "remembered_for": (payload or {}).get("mill") if self.remembered else None,
                "template": self.whose, "unmapped_kept": True,
                "why": "This sheet is not in the RightPrice template or a mill price sheet's layout: say which of its columns is which "
                       "(the tool has guessed), and give the layout a name. It is kept as a template for this mill (or for you, where "
                       "no mill is named) and used again without asking. Columns no field takes are kept with each row, as information."}


def _num(v):
    n = mill_sheet._num(v)
    return None if n is None else float(n)


def _mill_of_sheet(rows, mill):
    """The mill a sheet is from: the upload's, else the one its rows name most."""
    if mill:
        return mill
    names = [str(r["sel"].get("Supplier") or "").strip() for r in rows if str(r["sel"].get("Supplier") or "").strip()]
    return max(set(names), key=names.count) if names else ""


def earlier_card(mill):
    """The mill's rate card from its earlier sheets (the latest kept), or None."""
    k = mills.mill_key(mill) if mill else ""
    if not k:
        return None
    with store.get().tx() as c:
        got = dc.cards(c, k)
    return got[-1] if got else None


def rate_card_check(rows, m, mill=""):
    """A mill sheet's rows checked against the mill's own arithmetic and its rate card: on each row, what does not add up
    (mill_sheet.check_sums), and where its per-end or per-pick rate differs from the rest of the sheet or from the mill's
    earlier sheets. Returns {mill, card (this sheet's), words, earlier, earlier_words, rows_off}; each row gets r["card_msgs"]."""
    mill = _mill_of_sheet(rows, mill)
    from rules import mill_cards
    m = mill_cards.masters_for(mill, m)         # the mill's own card's terms when it has one (Q33), as its list rows are checked
    cards = {r["n"]: mill_sheet.implied_card(r["mill"]) for r in rows if r.get("mill")}
    card = mill_sheet.sheet_card(list(cards.values()))
    before = earlier_card(mill)
    off = 0
    for r in rows:
        r["card_msgs"] = []
        if not r.get("mill"):
            continue
        sums = mill_sheet.check_sums(r["mill"], m)
        if sums and sums != ["no base price or price to check"]:
            r["card_msgs"].append("the mill's sums do not add up: " + "; ".join(sums))
        rc = cards.get(r["n"])
        # above 90 picks: the rate of the sheet's OTHER rows above 90 picks (a row is never its own yardstick there)
        others = mill_sheet.sheet_card([v for n_, v in cards.items() if n_ != r["n"]]) or {}
        r["card_msgs"] += mill_sheet.card_differs(rc, dict(card or {}, per_pick90=others.get("per_pick90")) if card else None,
                                                  "on the other rows of this sheet")
        r["card_msgs"] += mill_sheet.card_differs(rc, before, "on earlier sheets" + (f" ({before['upload']})" if before and before.get("upload") else ""))
        off += any(mill_sheet.NOTHING_TO_COMPARE not in x for x in r["card_msgs"])     # "no rate to compare it with" is said, not counted off
    if card:
        card["rows_off"] = off
    return {"mill": mill, "card": card, "words": mill_sheet.card_words(card), "earlier": before,
            "earlier_words": mill_sheet.card_words(before) if before else "", "rows_off": off}


def _check_rows(rows, m, known, mill=""):
    """Each row's messages and what becomes of it: "kept" (costed), "not costed" (kept, with why), "left out" (an error: it
    is not kept), "already" (the same row is kept from an earlier upload). known: the rows held already (their Mill or
    Inputs text)."""
    from rules import fabric_list
    seen = {}
    for r in rows:
        sel, msgs = r["sel"], list(r.get("card_msgs") or [])
        r["code"] = str(sel.get("Fabric code") or (r["mill"] or {}).get("Fab Code") or "").strip()
        r["supplier"] = str(sel.get("Supplier") or "").strip()
        raw_price = sel.get("Quoted price (Rs/m)")
        price = _num(raw_price) if not _blank(raw_price) else None
        errors = []
        if not _blank(raw_price) and price is None:
            errors.append(f"the price '{raw_price}' is not a number")
        elif price is not None and not PRICE_LIMITS[0] <= price <= PRICE_LIMITS[1]:
            errors.append(f"the price Rs {price:g} a metre is not between Rs {PRICE_LIMITS[0]:g} and Rs {PRICE_LIMITS[1]:,.0f}: check it is per metre")
        qty_raw = sel.get("Order quantity (m)") if r["mill"] is None else (r["mill"] or {}).get("Total order qnty")
        qty = _num(qty_raw) if not _blank(qty_raw) else None
        if not _blank(qty_raw) and qty is None:
            errors.append(f"the metres '{qty_raw}' are not a number")
        elif qty is not None and qty < 0:
            errors.append(f"the metres ({qty:g}) are below zero")
        if not r["code"] and not r["mill"]:
            errors.append("no fabric code")
        if r.get("no_mill"):
            errors.append("no mill")            # Bulk upload: a file that names mills, and this row names none (mill_rule)
        if r["mill"] is None and not errors and not r["problems"]:
            try:
                fabric_list.costing.cost_or_400(sel, m)
            except common.Refused as e:
                r["problems"].append(str(e.detail if hasattr(e, "detail") else e))
        if price is None and not errors:
            msgs.append("no price: costed, with nothing to compare it with")
        if qty is None and not errors:
            msgs.append("no metres: the gap is shown a metre only, with no Rs at stake")
        r["price"], r["metres"] = price, qty
        text = json.dumps(mill_sheet.clean_row(r["mill"], m) if r["mill"] else None, sort_keys=True, default=str) if r["mill"] else None
        r["_key"] = text or json.dumps({k: (v if isinstance(v, str) else common.clean(v)) for k, v in sel.items()}, sort_keys=True, default=str)
        if errors:
            r["status"], r["messages"] = "left out", errors + msgs
        elif r["_key"] in seen:
            r["status"], r["messages"] = "left out", [f"the same as row {seen[r['_key']]} of this sheet"]
        elif _held(r, known, mill):
            r["status"], r["messages"] = "already", ["kept already from an earlier upload: not added twice"]
        elif r["problems"]:
            r["status"], r["messages"] = "not costed", ["kept, not costed: " + "; ".join(r["problems"])] + r["notes"] + msgs
        else:
            r["status"], r["messages"] = "kept", r["notes"] + msgs
        seen.setdefault(r["_key"], r["n"])
    return rows


# ------------------------------------------------------------------ a line that is not added: its reason in plain words (I2, I3)
# Bulk upload adds only a complete, costed line (GP, 12 Dec 2026). What a line must have from the file: the template's required
# columns and a Supplier (a file that names no mill takes the Mill box: mill_rule); a mill's own sheet is read through its
# mapped columns, with the same inputs (GP's answer 8a).
REQUIRED = ("Fabric code", "Route", "Weave", "Warp yarn", "Weft yarn", "EPI", "PPI", "Finished width (in)", "Supplier")
YARN_FIELDS = ("Warp yarn", "Weft yarn")
SHORT = {"Finished width (in)": "Finished width", "Quoted price (Rs/m)": "Quoted price", "Order quantity (m)": "Order quantity"}


def missing_inputs(r):
    """The required inputs a checked line (_check_rows' row: its sel, code and supplier) leaves blank, in the template's order."""
    sel = r.get("sel") or {}
    out = []
    for f in REQUIRED:
        if f in YARN_FIELDS and f"{f} lines" in sel and r.get("problems"):
            continue        # a count the reader held or could not price: its own reason says why (GP's Q14, 15 Dec 2026)
        v = r.get("code") if f == "Fabric code" else (r.get("supplier") or sel.get("Supplier")) if f == "Supplier" else sel.get(f)
        if _blank(v):
            out.append(f)
    return out


_PATTERNS = [
    (re.compile(r"^'(?P<f>[^']+)' is required$"), lambda m_, sel: f"{SHORT.get(m_['f'], m_['f'])} missing"),
    (re.compile(r"^'(?P<f>[^']+)' value '(?P<v>.*)' is not on the list$"),
     lambda m_, sel: f"{m_['v']} has no market price" if m_["f"] in YARN_FIELDS else f"{SHORT.get(m_['f'], m_['f'])} '{m_['v']}' is not on the list"),
    (re.compile(r"^'(?P<f>[^']+)' must be a number above zero$"), lambda m_, sel: _number_words(m_["f"], (sel or {}).get(m_["f"]))),
    (re.compile(r"^no fabric code$"), lambda m_, sel: "Fabric code missing"),
    (re.compile(r"^no mill$"), lambda m_, sel: "Supplier missing"),
    (re.compile(r"^the price '(?P<v>.*)' is not a number$"), lambda m_, sel: f"Quoted price is not a number: {m_['v']}"),
    (re.compile(r"^the metres '(?P<v>.*)' are not a number$"), lambda m_, sel: f"Order quantity is not a number: {m_['v']}"),
    (re.compile(r"^the metres \((?P<v>.*)\) are below zero$"), lambda m_, sel: "Order quantity must be above zero"),
    (re.compile(r"^the same as row (?P<n>\d+) of this sheet$"), lambda m_, sel: f"Same as line {m_['n']}"),
]
_PREFIXES = ("kept, not costed: ", "Not costed: ", "Left out: ", "Not imported: ", "Not added: ")


def _number_words(field, v):
    name = SHORT.get(field, field)
    if _blank(v):
        return f"{name} missing"
    n = _num(v)
    if n is None:
        return f"{name} is not a number: {v}"
    return f"{name} must be above zero"


def plain_reason(why, sel=None):
    """Why a line is not added, in plain words (I3): the one helper the job, the pop-up, the batch's side panel, the failed
    rows' file and Claude's tools use. why: today's words (one message, or several joined by "; "); sel: the line's inputs
    (to tell a blank figure from one that is not a number). "PPI missing", "Fabric code missing", "Supplier missing", "<column>
    is not a number: <value>", "<column> must be above zero", "<yarn> has no market price", "<column> '<value>' is not on
    the list", "Same as line N"; a rate the card lacks, and anything else, in today's words without "kept, not costed:"."""
    out = []
    for part in [p.strip() for p in str(why or "").split("; ") if p.strip()]:
        while part.startswith(_PREFIXES):
            part = next(part[len(x):] for x in _PREFIXES if part.startswith(x)).strip()
        said = part
        for pat, words in _PATTERNS:
            hit = pat.match(part)
            if hit:
                said = words(hit, sel)
                break
        if said and said not in out:
            out.append(said)
    return "; ".join(out)


def line_reason(r):
    """A checked line's reason it fails before costing (I2), in plain words, or '' when it has every input and no error: the
    required inputs left blank first ("PPI missing"), then _check_rows' own errors (a figure not a number, a repeat)."""
    miss = missing_inputs(r)
    said = [f"{SHORT.get(f, f)} missing" for f in miss]
    if r.get("status") == "left out":
        for x in plain_reason("; ".join(r.get("messages") or []), r.get("sel")).split("; "):
            if x and x not in said:
                said.append(x)
    return "; ".join(said)


def mill_rule(rows, mill):
    """Bulk upload (GP's answer 49, 9 Dec 2026): each row keeps its Supplier as the file has it. The Mill box fills the rows
    only when the whole file names no mill (a mill's own price sheet); in a file that names mills, a row with no Supplier is
    left out ("no mill"). Whether the file names a mill."""
    names = any(not _blank(r["sel"].get("Supplier")) for r in rows)
    for r in rows:
        if _blank(r["sel"].get("Supplier")):
            if names:
                r["no_mill"] = True
            elif mill:
                r["sel"]["Supplier"] = mill
    return names


def _list_sel(sel):
    """A choice set as the fabric list writes it (fabric_list._list_row), to tell a row kept already."""
    return {k: (v if isinstance(v, str) else common.clean(v)) for k, v in sel.items() if v not in ("", None)}


def _held(r, known, mill=""):
    """Whether a checked row is one of the lines held (known: their Mill or Inputs text)."""
    sel = r["sel"]
    if r["mill"] is not None:
        return json.dumps(r["mill"]) in known
    return json.dumps(_list_sel(sel)) in known or json.dumps(_list_sel(dict(sel, Supplier=sel.get("Supplier") or mill))) in known


def _known(owner=None, label=None):
    """The lines held already (their Mill or Inputs text), to tell a line kept already. owner (I4, 12 Dec 2026): only that
    person's own lines ('' the fixed key's: nobody's); None every line. label: only the lines of that upload."""
    log = common.read_log()
    if label is not None:
        log = log[(log["Upload"] == label).astype(bool)] if "Upload" in log.columns else log.iloc[0:0]
    if owner is not None and "Id" in log.columns:
        own = _owners()
        log = log[log["Id"].map(lambda i: own.get(str(i).split(".")[0], "") == str(owner).lower()).astype(bool)]
    have = set()
    for col in ("Mill", "Inputs"):
        if col in log.columns:
            have |= {str(v) for v in log[col].dropna()}
    return have


def _owners():
    """{quote id: owner e-mail} of every line placed (db/180)."""
    from rules import rightcost
    return rightcost.line_owners()


def check(filename, data, payload=None, who=""):
    """Check the file (nothing is kept): its kind, each row with what becomes of it and why, the counts, and whether it can be
    kept. payload: the terms ticked, the mill and the receiving plant."""
    m = common.get_masters()
    t = terms_of(payload)
    _used_template.v = None
    try:
        kind, rows, sheet, mapping = read_book(filename, data, m, payload, who)
    except NeedsMapping as e:
        return e.answer(filename, payload)
    if not rows:
        raise common.Refused(400, "The sheet has the right headings but no fabric rows")
    t = basis_of_kind(t, kind, mapping)
    card = rate_card_check(rows, m, str((payload or {}).get("mill") or "").strip()) if kind == "mill sheet" else None
    from rules import rightcost          # I4: "kept already" and the preview's marks against the person's own lines
    owner = rightcost.owner_of(who)
    mill = str((payload or {}).get("mill") or "").strip()
    with masters.costing_run():         # the file check costs its lines: a yarn no name finds added at Rs 1 (R4)
        rows = _check_rows(rows, m, _known(owner), mill)
        preview = _preview(rows, m, mill, owner)
    counts = {k: sum(1 for r in rows if r["status"] == k) for k in ("kept", "not costed", "left out", "already")}
    no_mill = sum(1 for r in rows if r["status"] in ("kept", "not costed") and not r["supplier"] and not mill)
    return {"holds": _holds(data, sheet, kind, len(rows)), "marks": {k: sum(1 for r in rows if preview[r["n"]]["mark"] == k) for k in MARKS},
            "importable": counts["kept"] + counts["not costed"],
            "kind": kind, "sheet": sheet, "filename": filename, "terms": t, "mapping": mapping,
            "mapping_words": None if not mapping else "; ".join(f"{MAP_LABEL[f]}: {v['value'] if isinstance(v, dict) else v}" for f, v in mapping.items()), "terms_words": terms_words(t), "mill": mill,
            "plant": str((payload or {}).get("plant") or "").strip(), "sha256": hashlib.sha256(data).hexdigest(),
            "counts": counts, "no_mill": no_mill, "can_keep": counts["kept"] + counts["not costed"] > 0,
            "rate_card": card, "template_used": _used_template.v, "basis": basis(),
            "rows": [{"n": r["n"], "code": r["code"] or "(no code)", "supplier": r["supplier"] or mill, "price": r["price"], "metres": r["metres"],
                      "plant": r["plant"], "status": r["status"], "messages": r["messages"], **preview[r["n"]],
                      "info": mill_sheet.info_words(r.get("info"))} for r in rows]}


# the import check before saving (the gap study of 3 Dec 2026, iFactory's "What this file holds"): each row marked
MARKS = ("new", "update", "repeat", "error")


def _holds(data, sheet, kind, n):
    """What the workbook holds, sheet by sheet: the one read (its kind, its fabric rows) and the others (not read, with
    their rows), so a quote sheet on the wrong tab is seen before anything is saved."""
    try:
        book = open_book(data)          # (read once: read_book's)
    except common.Refused:
        book = {}
    out = []
    for name, df in book.items():
        rows = int(len(df.dropna(how="all")))
        if name == sheet:
            out.append({"sheet": name, "read": True, "rows": n, "what": f"{kind}: {n} fabric {'row' if n == 1 else 'rows'} read"})
        else:
            out.append({"sheet": name, "read": False, "rows": rows,
                        "what": "not read: no quote table found" + (f" ({rows} {'row' if rows == 1 else 'rows'})" if rows else ", empty")})
    return out


def _preview(rows, m, mill="", owner=None):
    """Each checked row's mark and should-cost, before anything is saved: new (a code not in Right cost), update (a code
    Right cost holds from this mill: this quote becomes its latest), repeat (the same row is kept already), error (left
    out); the should-cost as the brain costs it (rules/brain.py quote_costings: no second costing path)."""
    from rules import brain
    held = {}
    log = common.read_log()
    if owner is not None and "Id" in log.columns:       # the person's own lines only (I4)
        own = _owners()
        log = log[log["Id"].map(lambda i: own.get(str(i).split(".")[0], "") == str(owner).lower()).astype(bool)]
    if "Fabric code" in log.columns:
        for code, sup in zip(log["Fabric code"], log["Supplier"] if "Supplier" in log.columns else [None] * len(log)):
            if not _blank(code):
                held.setdefault(str(code).strip(), set()).add(mills.mill_key(str(sup or "")) if not _blank(sup) else "")
    want = {r["n"]: (r["code"], r["sel"], r["supplier"] or mill) for r in rows if r["status"] in ("kept", "not costed") and not r.get("problems")}
    try:
        got = brain.quote_costings(want, m) if want else {}
    except Exception:
        got = {}
    out = {}
    for r in rows:
        mk = mills.mill_key(r["supplier"] or mill)
        if r["status"] == "left out":
            mark = "error"
        elif r["status"] == "already":
            mark = "repeat"
        elif r["code"] and r["code"] in held and (mk in held[r["code"]] or not mk):
            mark = "update"
        else:
            mark = "new"
        cg = got.get(r["n"]) or {}
        sh = cg.get("shown") or {}
        should = None if cg.get("route_note") or sh.get("should") is None else round(float(sh["should"]), 2)
        out[r["n"]] = {"mark": mark, "should": should}
    return out


_placing = {"pending": True}


def start_placing(source="start"):
    """The start-up placing (migrate: the rows from before F2 given their uploads; desk.migrate_tracker: the tracker's entries
    on the desk), until it has once worked: at start, then on the next upload kept or the brain's next run after a failure,
    each failure in the error log. True when it has worked (now or before)."""
    if not _placing["pending"]:
        return True
    from rules import desk
    try:
        migrate()
        desk.migrate_tracker()
        _placing["pending"] = False
        return True
    except Exception as e:
        from foundation import errors
        errors.note(e, source=f"calculator start placing ({source})", message=f"The Calculator's start-up placing failed: {type(e).__name__}: {e}")
        return False


@upload_log.logs(upload_log.QUOTES, counts=upload_log.quote_counts)        # Claude's calculator_upload and today's upload: kept at once (answer 47)
@common.one_at_a_time
def accept(filename, data, payload=None, who="", template_by="", only=None, reasons=None, owner=None, label_at=None, label_tag=""):
    """Keep a checked file (_accept); the book read is let go after, kept or refused (never held in memory past its use).
    owner (H2, I1): whose lines they become ('' nobody's); None: the caller's own (rightcost.owner_of(who)). The bulk job runs
    with no one signed in, so it always passes the batch's owner.
    A start-up placing that failed is tried again first. template_by: whose column template the file is read with and kept
    under, when not `who`'s (Uploads' Import by an admin: the uploader's); `who` stays the one recorded as keeping it.
    only: the rows (their Excel row numbers) that passed Bulk upload's check (rules/quote_job.py, 10 Dec 2026): only those
    are kept, and only when costed; every other row is not imported and is said in "not_imported" (its why from reasons,
    {row: why}, when the caller knows it); "already_rows" names the rows kept already.
    label_at (Bulk upload, the review of 12 Dec 2026): the upload's label is made from this time (the batch's), not now, so a
    batch finished again after a restart keeps its lines under the same upload; "again_rows" names the rows that upload holds
    already (added by the batch itself, so not "kept already from an earlier upload"). label_tag: the batch's number, added to
    the label, so two files of the same name uploaded in the same second stay two uploads."""
    start_placing("upload")
    try:
        if owner is None:
            from rules import rightcost
            owner = rightcost.owner_of(who)
        return _accept(filename, data, payload, who, template_by, only, reasons, str(owner or "").lower(), label_at, label_tag)
    finally:
        forget_book()


def _accept(filename, data, payload=None, who="", template_by="", only=None, reasons=None, line_owner="", label_at=None, label_tag=""):  # noqa: C901
    """Keep a checked file: its rows join Right cost (the ones left out stay out, and are said), the file and its terms are
    kept with them, each row placed in its Items group, the Negotiation desk given a row for each new group and mill."""
    from rules import alerts, desk, fabric_list
    m = common.get_masters()
    t = terms_of(payload)
    payload = payload or {}
    owner = str(template_by or who)                     # whose column template (Uploads' Import by an admin: the uploader's)
    try:
        kind, rows, _, mapping = read_book(filename, data, m, payload, owner)
    except NeedsMapping as e:
        raise common.Refused(400, "Say which of the sheet's columns is which first (Check the file asks for it). Its headings: "
                             + ", ".join(e.headings[:40]) + ". The tool's guess: " + json.dumps(e.guess))
    if not rows:
        raise common.Refused(400, "The sheet has the right headings but no fabric rows")
    ticked = t["freight_included"]
    t = basis_of_kind(t, kind, mapping)
    if payload.get("bulk"):         # Bulk upload's Import (rules/quote_job.py): its rows' mill as answer 49 says
        mill_rule(rows, str(payload.get("mill") or "").strip())
    card = rate_card_check(rows, m, str((payload or {}).get("mill") or "").strip()) if kind == "mill sheet" else None
    rows = _check_rows(rows, m, _known(line_owner), str((payload or {}).get("mill") or "").strip())     # I4: the owner's own lines
    want = payload.get("sha256")
    if want and want != hashlib.sha256(data).hexdigest():
        raise common.Refused(409, "This is not the file that was checked: check it again before keeping it")
    keep = [r for r in rows if r["status"] in ("kept", "not costed")]
    not_imported = []
    if only is not None:            # only the rows that passed the check, costed: a failed row is never written to the list
        only = {int(n) for n in only}
        not_imported = [r for r in keep if not (r["status"] == "kept" and r["n"] in only)]
        keep = [r for r in keep if r["status"] == "kept" and r["n"] in only]
    mill = str(payload.get("mill") or "").strip()
    plant = str(payload.get("plant") or "").strip()
    out = {"kind": kind, "added": 0, "already": sum(1 for r in rows if r["status"] == "already"),
           "left_out": [{"n": r["n"], "code": r["code"] or "(no code)", "why": "; ".join(r["messages"])} for r in rows if r["status"] == "left out"],
           "not_costed": sum(1 for r in keep if r["status"] == "not costed"), "alerts": [], "upload_id": None,
           "not_imported": [{"n": r["n"], "code": r["code"] or "(no code)",
                             "why": (reasons or {}).get(r["n"]) or "; ".join(r["problems"]) or "did not pass the check"} for r in not_imported],
           "already_rows": [r["n"] for r in rows if r["status"] == "already"]}
    label = upload_label(clean_name(filename) or "sheet.xlsx", label_at or clock.utc_naive()) + (f" · {label_tag}" if label_tag else "")
    if label_at is not None:
        again = _known(line_owner, label=label)
        out["again_rows"] = [r["n"] for r in rows if r["status"] == "already" and _held(r, again, mill)]
        if out["again_rows"]:
            with store.get().tx() as c:
                out["upload_id"] = dc.upload_by_label(c, label)
    if not keep:
        return out
    filename = clean_name(filename) or "sheet.xlsx"
    made = []
    for n, r in enumerate(keep):
        sel = dict(r["sel"])
        if mill and _blank(sel.get("Supplier")):
            sel["Supplier"] = mill
        row = fabric_list._list_row(sel, m, mill=r["mill"], problems=r["problems"], notes=r["notes"], n=n)
        row["Upload"] = label
        made.append((row, r))
    placed = place({row["Id"]: (r["code"], None if r["problems"] else row_sel(row)) for row, r in made}, m)
    st = store.get()
    with st.tx(write=dc.LIST) as c:
        uid = dc.add_upload(c, {"label": label, "filename": filename or "sheet.xlsx", "kind": kind, "mill": mill, "plant": plant, "file": data,
                                "sha256": hashlib.sha256(data).hexdigest(), "rows_total": len(rows), "rows_kept": len(made), "uploaded_by": who, **t}, _now())
        st._append(c, [row for row, _ in made], who)
        dc.add_rows(c, [(row["Id"], uid, *placed.get(row["Id"], (None, "")), r["plant"], line_owner) for row, r in made])
        dc.set_info(c, [(row["Id"], r.get("info")) for row, r in made])
        dc.set_kept(c, uid)
        if payload.get("bulk") and ticked and mill:        # answer 49: with Freight included ticked, Mill and Plant give the lane
            dc.set_lane_from_upload(c, uid)
        record("calc_upload", uid, "kept", after={"label": label, "filename": filename, "kind": kind, "mill": mill, "plant": plant,
                                                 "rows_total": len(rows), "rows_kept": len(made), **t}, who=who, c=c)
    out.update(added=len(made), upload_id=uid)
    if card and card.get("card") and card.get("mill"):      # the mill's rate card, as this sheet shows it, kept for its next sheets
        with st.tx(write=dc.KIND) as c:
            dc.add_card(c, dict(card["card"], mill_key=mills.mill_key(card["mill"]), mill=card["mill"], upload_id=uid, upload=label), who, _now())
        out["rate_card"] = {"mill": card["mill"], "words": card["words"], "rows_off": card["rows_off"]}
    if mapping:                     # GP: a layout is kept as a named template (the mill's, else the uploader's) and used again
        key = mills.mill_key(mill) if mill else (f"by:{owner}" if owner else "")
        if key:
            name = str(payload.get("template") or "").strip()[:80] or (f"{mill} layout" if mill else f"{owner}'s layout")
            heads = sorted({v for v in mapping.values() if isinstance(v, str)})
            with st.tx(write=dc.KIND) as c:
                dc.set_mapping(c, key, mill or owner, mapping, who, _now(), name=name, headings=heads)
            out["mapping_saved_for"] = mill or owner
            out["template"] = name
    try:
        desk.sync(who)
    except Exception:
        pass
    try:
        ids = {str(row["Id"]) for row, _ in made}
        from rules import rightcost         # I4: worked out over the owner's own lines
        out["alerts"] = [a for a in alerts._alerts_all(rightcost.Viewer(line_owner, False) if line_owner else rightcost.EVERYONE) if a["id"] in ids]
    except Exception:
        pass
    return out


def row_sel(row):
    return common._loads(row.get("Inputs"), None)


# ------------------------------------------------------------------ the fabric list's rows: their upload and terms
_migrated = {"key": None}


def migrate(who="moved in at start (part F2)"):
    """The fabric list's rows with no upload (rows from before F2, and a row added one at a time) are given one: an upload for
    each file they came in with (its label), one for the rows added from Create cost, on the usual terms; each placed in its
    Items group. Once: a row given an upload keeps it (idempotent; nothing else changes). Returns how many were placed."""
    st = store.get()
    key = st.version(dc.LIST)
    if _migrated["key"] == key:
        return 0
    with st.tx() as c:
        loose = dc.unplaced_list_rows(c)
    if not loose:
        _migrated["key"] = key
        return 0
    m = common.get_masters()
    log = common.read_log()
    by_id = {str(r.get("Id")).split(".")[0]: r for _, r in log.iterrows()} if "Id" in log.columns else {}
    items, from_mill = {}, set()
    for qid, label, at, by in loose:
        r = by_id.get(str(qid))
        if r is not None and label and common._loads(r.get("Mill"), None):
            from_mill.add(label)            # a mill's own price sheet (its rows keep the sheet's columns): ex-mill prices
        sel = common._loads(r.get("Inputs"), None) if r is not None else None
        probs = common._loads(r.get("Problems"), []) if r is not None else []
        code = (sel or {}).get("Fabric code") or (common._loads(r.get("Mill"), {}) or {}).get("Fab Code") if r is not None else None
        items[qid] = (code, None if probs else sel)
    # placed as they came: one upload's rows together, a row added from Create cost on its own, in the order they were added
    # (so new Items groups are numbered as they would have been had the rows come in after F2)
    placed, batch = {}, []
    for k, (qid, label, at, by) in enumerate(loose):
        batch.append(qid)
        nxt = loose[k + 1] if k + 1 < len(loose) else None
        if not label or nxt is None or nxt[1] != label:
            placed.update(place({q: items[q] for q in batch}, m))
            batch = []
    with st.tx(write=dc.LIST) as c:
        n = 0
        for qid, label, at, by in dc.unplaced_list_rows(c):
            day_ = clock.day_iso(at) if at else ""          # India's day, as add_one gives it
            try:
                day_ = dt.date.fromisoformat(day_).strftime("%d %b %Y")          # a stored label: its form as before
            except ValueError:
                day_ = "before F2"
            lab = label or f"{ONE_AT_A_TIME} · {day_}"          # the label a row added from Create cost that day is given
            kind = ("mill sheet" if label in from_mill else MOVED_KIND) if label else ONE_AT_A_TIME
            terms = basis_of_kind(dict(TERMS_DEFAULT), kind)
            uid = dc.add_upload(c, {"label": lab, "filename": label.split(" · ")[0] if label else "", "kind": kind, "uploaded_by": by or who,
                                    **{k: terms[k] for k in TERMS_DEFAULT}}, at or _now())
            # GP's answer 6a (12 Dec 2026): a line with no costing row yet takes the e-mail in its quote's added_by, else nobody's
            dc.add_rows(c, [(qid, uid, *placed.get(qid, (None, "not grouped")), "", _email_or_blank(by))])
            dc.set_kept(c, uid)
            n += 1
    _migrated["key"] = st.version(dc.LIST)
    try:
        from rules import desk
        desk.sync(who)
    except Exception:
        pass
    return n


def _email_or_blank(text):
    """An e-mail (lower case) or '' (a name, "AI assistant", "<name> via Claude": nobody's), as db/180 reads one."""
    from rules import access
    t = str(text or "").strip().lower()
    return t if access.valid_email(t) else ""


def upload_label(filename, at):
    """An upload's label, kept as it always was ("sheet.xlsx · 10 Dec 05:28:59", the server's UTC clock, to the second): it is
    the upload's key (data_calculator.add_upload), so two sheets of the same name a few seconds apart stay two uploads."""
    return f"{filename} · {at:%d %b %H:%M:%S}"


def add_one(row_id, sel, who="", like=None, owner="", keep=None):
    """A row added from Create cost (Add to list): kept with the day's upload of rows added one at a time, on the usual terms.
    like: the row it takes the place of (opened from the list and saved again): it stays in that row's upload, and keeps that
    row's owner (an admin's Update of someone's line, H2). owner: whose line a new one is ('' nobody's). keep(): writes the
    fabric-list line itself, called inside this transaction so the line and its owner row land together (a desk sync never
    sees the line without its owner)."""
    label = f"{ONE_AT_A_TIME} · {clock.today_india():%d %b %Y}"          # the day's upload: stored, its form as before
    placed = place({row_id: (sel.get("Fabric code"), sel)})
    with store.get().tx(write=dc.LIST) as c:
        old = dc.rows(c).get(str(like)) if like else None
        if keep is not None:
            keep()
        if old:
            uid, plant = old["upload_id"], old["plant"]
            owner = old.get("owner_email") or ""
        else:
            uid, plant = dc.add_upload(c, {"label": label, "filename": "", "kind": ONE_AT_A_TIME, "uploaded_by": who, **TERMS_DEFAULT}, _now()), ""
        dc.add_rows(c, [(str(row_id), uid, *placed.get(row_id, (None, "")), plant, owner)])
        dc.set_kept(c, uid)
    try:
        from rules import desk
        desk.sync(who)
    except Exception:
        pass


def placing():
    """{row Id: {upload (with its terms), items_group, group_how, plant}} for every row kept. Only reads (a row with no upload
    yet is placed by migrate(), at start and after the writes that add rows; never by a GET)."""
    with store.get().tx() as c:
        ups = {u["id"]: u for u in dc.uploads(c)}
        rows = dc.rows(c)
    for r in rows.values():
        r["upload"] = ups.get(r["upload_id"])
    return rows


# ------------------------------------------------------------------ a row priced: the brain's costing, the terms, the freight
def price_items(items, m, sim=None):
    """Each fabric-list item (fabric_list.list_view) costed by the brain and its quote put on GP's terms (the module's note).
    Sets on each: should_cost, per_kg, gsm, gap, gap_pct, placeholders, yarn, quantity, brief, at_stake, the what-if figures
    when sim is given, and calc: {source, month, items_group, group_name, group_how, upload_id, upload, terms, quote_written,
    quote, freight, freight_line, freight_set, freight_how, should_delivered, notes, not_reliable, buckets, kg_per_m}."""
    from rules import brain, costing, mill_cards
    place_ = placing()
    bs = basis()
    # IA v3 F5: each row on the card of the mill named on it (its Supplier, else its upload's Mill), else Standard rates
    mill_of = lambda i: i["supplier"] or (((place_.get(i["id"]) or {}).get("upload") or {}).get("mill")) or ""
    # GP, 16 Dec 2026 (Stage 1): a line changed and saved again in New cost is costed on its own saved choices, the figure New
    # cost gave, even for a code the brain holds (rules/brain.py). GP, 17 Dec 2026: so too a line added one at a time (from
    # Create cost / New cost) whose choices are not its code's purchases'; uploaded sheets keep the brain's costing (part F2)
    own_line = lambda i: bool(i.get("own_choices")) or ((place_.get(i["id"]) or {}).get("upload") or {}).get("kind") == ONE_AT_A_TIME
    want = {i["id"]: ((i["inputs"] or {}).get("Fabric code") or (i["mill"] or {}).get("Fab Code"), i["inputs"], mill_of(i), own_line(i)) for i in items
            if i["inputs"] is not None and not i["problems"]}
    for i in items:
        i["own_line"] = own_line(i)         # Right cost's row carries it: its cost lines are worked out the same way (fabric_detail)
    got = brain.quote_costings(want, m)
    names = group_names(sorted({p["items_group"] for p in place_.values() if p.get("items_group")}))
    from rules import fab_groups
    by_code = fab_groups.by_code()
    have_cards = mill_cards.cards()             # read once for the list (IA v3 F)
    for i in items:
        p = place_.get(i["id"]) or {}
        i["owner"] = p.get("owner_email") or ""         # whose line (H2, db/180): '' nobody's
        up = p.get("upload") or {}
        t = {k: up.get(k, TERMS_DEFAULT[k]) for k in TERMS_DEFAULT}
        t["per_kg"] = bool(up.get("per_kg"))         # an upload's prices written a kilo (db/023)
        if up.get("kind") == "mill sheet" and not t["freight_included"]:
            t["freight_why"] = "the mill's price sheet gives ex-mill prices: the lane's freight is added to them"
        own, own_notes = row_terms(i["inputs"] or {})
        if own:             # the quote's own terms, over the upload's (a mill sheet's ex-mill basis too)
            t = dict(t, **own)
            if "freight_included" in own:
                t.pop("freight_why", None)
        code = str(want.get(i["id"], (None,))[0] or (i["inputs"] or {}).get("Fabric code") or "").strip()
        mm = mill_cards.masters_for(mill_of(i), m, have_cards)      # the rates its should-cost is on: the brief and what-if follow them
        bc = by_code.get(code) if code else None
        grp = (bc or {}).get("code") or p.get("items_group")
        gname = (bc or {}).get("name") if bc and bc.get("code") else (names.get(grp) or {}).get("name")
        if grp in names:
            grp = names[grp]["code"]            # a group merged since: the one it went into
        written = common._num_or_none((i["inputs"] or {}).get("Quoted price (Rs/m)"))
        calc = {"source": None, "month": None, "items_group": grp, "group_name": gname,
                "group_how": "its own Fab group in the purchase history" if bc and bc.get("code") else p.get("group_how") or "",
                "upload_id": p.get("upload_id"), "upload": up.get("label"), "upload_kind": up.get("kind"), "terms": t, "terms_words": terms_words(t),
                "quote_written": written, "quote": None, "freight": 0.0, "freight_line": None, "freight_set": False, "freight_how": None,
                "should_delivered": None, "notes": ([f"This quote's own terms: {terms_words(t)[len('Prices as written: '):]}"] if own else []) + own_notes,
                "not_reliable": None, "buckets": None, "kg_per_m": None, "own_terms": own,
                "plant": p.get("plant") or up.get("plant") or "", "basis": bs["key"], "c2fo": None, "c2fo_how": None, "ex_mill": None,
                "rates_card": mill_cards.label_of_masters(mm), "rates_mill": mill_of(i)}
        info = dict(p.get("info") or {})
        if i["from_mill"]:
            info = dict(mill_sheet.info_of(i["mill"] or {}), **{k: v for k, v in info.items() if k == "extra"})
        stated_c2fo = mill_sheet._num((i["mill"] or {}).get(mill_sheet.C2FO_COLUMN)) if i["from_mill"] else mill_sheet._num(info.pop(mill_sheet.C2FO_COLUMN, None))
        info.pop(mill_sheet.C2FO_COLUMN, None)
        calc.update(info=info, sheet_info=mill_sheet.info_words(info) or None)
        i["calc"] = calc
        cg = got.get(i["id"])
        if cg is None:
            continue
        if cg["error"] or cg["shown"] is None:
            i["problems"] = [cg["error"] or "not costed"]
            continue
        sh, res = cg["shown"], cg["res"]
        calc.update(source=cg["source"], month=cg["month"], kg_per_m=sh.get("kg_per_m"), cost_choices=cg["choices"])
        if cg["source"] == "brain":
            calc["notes"].append("Costed as the brain costs its purchases of " + code + (f", on the yarn rates of {sh['rates_of']['label']}" if (sh.get("rates_of") or {}).get("label") else "")
                                 + " (the same should-cost as on its purchase)")
        elif cg["source"] == "card":
            calc["notes"].append(f"Costed on {cg['card']} with the brain's choices for {code}" + (f", on the yarn rates of {sh['rates_of']['label']}" if (sh.get("rates_of") or {}).get("label") else "")
                                 + " (its purchases were costed on other rates)")
        if cg["route_note"]:
            # the brain's data conflict: no should-cost, gap or verdict leaves the server for it (as on its purchase's row)
            calc["not_reliable"] = NOT_RELIABLE + ": " + cg["route_note"]
            continue
        sup = i["supplier"] or up.get("mill") or ""
        if up.get("lane_from_upload"):          # Bulk upload, Freight included ticked (answer 49): the upload's Mill and Plant
            sup, calc["plant"] = up.get("mill") or sup, up.get("plant") or calc["plant"]
        per_kg, how = lane_rate(sup, calc["plant"]) if sup else (None, "no mill named")
        if per_kg is None and cg.get("freight_kg") is not None:
            per_kg, how = cg["freight_kg"], f"the freight of {code}'s own purchases' lanes"
        from rules import app_settings
        fl = app_settings.freight_line(sh.get("kg_per_m"), per_kg)
        fr = fl["amount"] if fl else 0.0
        calc.update(freight=fr, freight_line=fl, freight_set=fl is not None, freight_how=how, buckets=sh.get("buckets"))
        should = round(sh["should"], 2)
        quote = None
        if written is not None and written > 0:
            q = written
            gst_out = (lambda v: v / (1 + t["gst_pct"] / 100)) if t["gst_included"] else (lambda v: v)
            if t.get("per_kg"):
                kgm = sh.get("kg_per_m")
                if kgm:
                    q = q * kgm
                    calc["notes"].append(f"Quoted per kg: Rs {common._inr(written)}/kg x {kgm:.4f} kg/m = Rs {common._inr(q)}/m")
            if t["gst_included"]:
                q0 = q
                q = gst_out(q)
                calc["notes"].append(f"GST of {t['gst_pct']:g}% taken out of the quote: Rs {common._inr(q0)} is Rs {common._inr(q)} before GST")
            ex_mill = q - fr if t["freight_included"] and fl else q        # the price at the mill's gate
            calc["ex_mill"] = round(ex_mill, 2)
            if stated_c2fo is not None and stated_c2fo > 0:
                calc["c2fo"], calc["c2fo_how"] = round(gst_out(stated_c2fo), 2), "as the mill's sheet gives it"
            else:
                calc["c2fo"], calc["c2fo_how"] = round(ex_mill * (1 + bs["c2fo_pct"] / 100), 2), f"ex-mill + {bs['c2fo_pct']:g}%"
            if not t["freight_included"]:
                if fl:
                    q = q + fr
                    calc["notes"].append(f"The quote is ex-mill ({t.get('freight_why') or 'without freight'}): Rs {common._inr(fr)} a metre added to it ({fl['text']})")
                else:
                    calc["notes"].append("The quote is without freight and no freight rate is set: both are compared without freight")
            elif fl is None:
                calc["notes"].append("Freight not set: the difference includes freight" + (f" ({how})" if how else ""))
            if bs["key"] == BASIS_C2FO:
                q = calc["c2fo"] + (fr if fl else 0.0)
                calc["notes"].append(f"Price basis C2FO: the price on the mill's payment terms, Rs {common._inr(calc['c2fo'])} ({calc['c2fo_how']})"
                                     + (f", plus freight Rs {common._inr(fr)}" if fl else "") + ", is set against should-cost")
            quote = round(q, 2)
        delivered = round(should + fr, 2)
        calc.update(quote=quote, should_delivered=delivered)
        qty = common._qty((i["mill"] or {}).get("Total order qnty")) if i["from_mill"] else None
        qty = qty or common._qty((i["inputs"] or {}).get("Order quantity (m)"))
        qty = qty if qty and qty > 0 else None
        i["quantity"] = qty
        i.update(should_cost=should, per_kg=sh.get("per_kg"), gsm=sh.get("gsm"), placeholders=list(sh.get("placeholders") or []),
                 gap=None if quote is None else round(quote - delivered, 2),
                 gap_pct=None if quote is None or not delivered else (quote - delivered) / delivered,
                 yarn=costing.yarn_sensitivity(cg["full"]) if cg["full"] else None)
        if quote is not None and res is not None:
            rr = dict(res, quote=quote, total_per_m=res["total_per_m"] + fr)
            try:
                i["brief"] = costing.brief(rr, mm, qty, i["notes"], dict(cg["choices"] or {}))
            except Exception as e:
                i["brief"] = None
                calc["notes"].append(f"no verdict: {e}")
            i["at_stake"] = None if i["brief"] is None else i["brief"]["at_stake"]
        if sim is not None and cg["choices"]:
            try:
                # one yarn-move rule everywhere (rules/yarn_claim.py, What-if's step 1): overhead and margin the same in rupees
                from rules import yarn_claim
                sim_mm = mill_cards.masters_for(mill_of(i), sim, have_cards)        # the what-if's yarn on the row's own card
                simulated = round(should + yarn_claim.justified(masters.cost(cg["choices"], mm), masters.cost(cg["choices"], sim_mm), keep=True), 2)
                i.update(simulated=simulated, sim_gap=None if quote is None else round(quote - simulated - fr, 2),
                         sim_gap_pct=None if quote is None else (quote - simulated - fr) / (simulated + fr))
                if quote is not None and res is not None:
                    i["sim_brief"] = costing.brief(dict(res, quote=quote, total_per_m=simulated + fr), sim_mm, qty, i["notes"], dict(cg["choices"]))
            except Exception:
                pass
    return items


# ------------------------------------------------------------------ the page
def _rows(viewer=None, shared=False):
    """Right cost's quote lines: a viewer's own (H6: rightcost.costs_for), or every line (None: the background paths, Clear).
    The lines shared with the viewer to look at only when shared is asked (the rows a list shows): never in a tile or a total
    (GP, 17 Dec 2026: rightcost.Viewer.own)."""
    from rules import rightcost
    d = rightcost.costs() if viewer is None else rightcost.costs_for(viewer if shared else viewer.own())
    return [r for r in d["rows"] if r["source"] == "Fabric list"]


def sure(r):
    """A row whose rupees count as sure: the tool's verdict is firm and it is no blend costed on rates not confirmed yet
    (rightcost.blend_unsure: in no sum of should-costs, as Suppliers and Home money; main's Blends, 3 Dec 2026)."""
    from rules import rightcost
    return rightcost.firm(r) and not rightcost.blend_unsure(r)


def _blend_unsure(r):
    from rules import rightcost
    return rightcost.blend_unsure(r)


def kpis(rows):
    """The tiles (part P1, 4 Dec 2026: quote_totals, the one definition every screen counts by): the current quotes (each
    mill's latest of each code; older quotes in no total), how many are above the range (sure, and unsure apart), the Rs above
    the top of the range and the Rs above should-cost + freight on them (sure, and unsure apart, never added), the average gap
    of the current quotes against should-cost + freight; with the list filter that opens the rows behind each tile (tile)."""
    from rules import quote_totals
    t = quote_totals.totals(rows)
    cur = quote_totals.current(rows)
    quoted = [r for r in cur if r.get("gap_pct") is not None]
    mean_of = [r for r in quoted if not _blend_unsure(r)]       # a blend on rates not confirmed yet: in no average gap
    return dict(t, costed_rows=sum(1 for r in rows if r.get("should") is not None),
                # the names the page and the assistant read since part F2, on the one definition
                above_firm=t["above_sure"], stake_firm=t["rs_above_should_sure"], stake_unsure=t["rs_above_should_unsure"],
                avg_gap_pct=round(statistics.mean(r["gap_pct"] for r in mean_of), 1) if mean_of else None,
                not_reliable=sum(1 for r in cur if r.get("band") == NOT_RELIABLE),
                not_costed=sum(1 for r in cur if r.get("band") == "Not costed"),
                freight_not_set=sum(1 for r in quoted if not r.get("freight_set")), words=quote_totals.WORDS)


def id_order(r):
    """A row's id as a number, for "the row added last" (ids are numbers: 10 comes after 9)."""
    try:
        return int(r.get("id") or 0)
    except (TypeError, ValueError):
        return 0


def _latest(rows, key):
    """Each fabric's latest quote (the iFactory blueprint's tiles and mills): the row added last for each key."""
    out = {}
    for r in rows:
        k = key(r) if r.get("code") not in (None, "", "(no code)") else ("row", r.get("id"))
        k = (k, bool(r.get("shared_by")))      # a line shared to look at (GP, 17 Dec 2026) never takes the place of the person's own
        if k not in out or id_order(r) > id_order(out[k]):
            out[k] = r
    return list(out.values())


def negotiate_first(rows):
    """The rows to take up first: a quote above should-cost (delivered), the biggest gap in rupees times metres first; the
    rows the tool is sure of before the unsure ones of the same size (a not-reliable row never: it has no figure)."""
    from rules import quote_totals          # part P1: an older quote (replaced by a newer one) is in no list to negotiate
    out = [r for r in rows if r.get("excess") is not None and r["excess"] > 0 and quote_totals.is_current(r)]
    return sorted(out, key=lambda r: (-r["excess"], r["code"]))


def by_mill(rows):
    """Each mill (part P1, 4 Dec 2026: quote_totals, as the tiles): its rows, its current quotes and their metres, how many
    are above the range (sure and unsure), the Rs above the top of the range and above should-cost + freight on them (sure,
    and unsure apart), the average gap % of its current quotes. Older quotes (replaced by a newer one of the same mill and
    code) are counted as rows and in no figure."""
    from rules import quote_totals
    out = {}
    for r in rows:
        k = r.get("mill") or mills.mill_key(r.get("supplier") or "") or "no mill"
        b = out.setdefault(k, {"key": k, "names": {}, "rows": [], "groups": set()})
        nm = r.get("supplier") or "No mill named"
        b["names"][nm] = b["names"].get(nm, 0) + 1
        b["rows"].append(r)
        if r.get("items_group"):
            b["groups"].add(r["items_group"])
    res = []
    for b in out.values():
        rs = b.pop("rows")
        t = quote_totals.totals([dict(r, source="Fabric list") for r in rs])
        cur = quote_totals.current(rs)
        gaps = [r["gap_pct"] for r in cur if r.get("gap_pct") is not None and not _blend_unsure(r)]
        b.update(mill=sorted(b.pop("names").items(), key=lambda kv: (-kv[1], -len(kv[0])))[0][0], rows=len(rs), groups=len(b["groups"]),
                 quoted=t["quoted"], older=t["older"], metres=round(sum(r.get("metres") or 0 for r in cur if r.get("gap_pct") is not None)),
                 above=t["above"], above_sure=t["above_sure"], above_unsure=t["above_unsure"],
                 rs_above_range_sure=t["rs_above_range_sure"], rs_above_range_unsure=t["rs_above_range_unsure"],
                 stake_firm=t["rs_above_should_sure"], stake_unsure=t["rs_above_should_unsure"],
                 avg_gap_pct=round(statistics.mean(gaps), 1) if gaps else None)
        res.append(b)
    return sorted(res, key=lambda b: (-(b["rs_above_range_sure"]), -(b["stake_firm"] + b["stake_unsure"]), b["mill"]))


def view(viewer=None):
    """GET /api/calculator: the uploads kept (with their terms, who and when), the tiles, the mills, Negotiate first (the keys
    of the rows, in order), and how freight is set. viewer (H6): the person's lines only, and the uploads that hold one of
    them; the mills' sheet terms read and the layouts kept stay shared (method data)."""
    from rules import app_settings, rightcost
    viewer = rightcost.viewer_now() if viewer is None else viewer
    rows = _rows(viewer)
    with store.get().tx() as c:
        ups = dc.uploads(c)
    count = {}
    for r in rows:
        count[r.get("upload_id")] = count.get(r.get("upload_id"), 0) + 1
    if not viewer.all:
        ups = [u for u in ups if count.get(u["id"])]
        # the reviews of 12 Dec 2026: who kept an upload only when it is the person, compared by e-mail (rightcost.said_by:
        # "<name> via Claude" is the one person of that name); a shared one, such as "Added from Create cost", kept first by
        # someone else: blank
        for u in ups:
            if not rightcost.by_viewer(u.get("uploaded_by"), viewer):
                u["uploaded_by"] = ""
    for u in ups:
        u["rows_now"] = count.get(u["id"], 0)
        u["terms_words"] = terms_words(u)
        u["has_file"] = u["kind"] not in (MOVED_KIND, ONE_AT_A_TIME) and bool(u.get("sha256"))       # a sheet moved in has no file
    with store.get().tx() as c:
        maps = dc.mappings(c)
        cards_ = dc.cards(c)
    for x in cards_:
        x["words"] = mill_sheet.card_words(x)
    _named(ups, "uploaded_by")          # after the blanking above: only who this viewer already sees is named
    maps = _named([dict(x, mapping=json.loads(x["mapping"]), whose="uploader" if x["mill_key"].startswith("by:") else "mill") for x in maps], "saved_by")
    return {"uploads": list(reversed(ups)), "kpis": kpis(rows), "mappings": maps, "mills": by_mill(rows),
            "basis": basis(), "rate_cards": list(reversed(cards_)), "settings": settings(),
            "negotiate_first": [f"Fabric list|{r['id']}" for r in negotiate_first(rows)],
            "freight": app_settings.freight(), "terms_default": dict(TERMS_DEFAULT, words=terms_words(TERMS_DEFAULT)),
            "template_note": "The RightPrice template, with the metres and the receiving plant; or a mill's own price sheet as it comes"}


def upload_file(upload_id, viewer=None):
    """An upload's file: one that holds a line of the person's own (H6), else 404; whoever sees everyone any."""
    from rules import rightcost
    try:
        upload_id = int(str(upload_id).strip())
    except (TypeError, ValueError):
        upload_id = None
    if upload_id is None or not 0 < upload_id < 2 ** 63:          # not an upload's number (a word, a blank, out of range): 404, not 500
        raise common.Refused(404, "Not found: no upload with that number.")
    viewer = rightcost.viewer_now() if viewer is None else viewer
    if not viewer.all:
        with store.get().tx() as c:
            mine = any(r["upload_id"] == upload_id and viewer.sees(r.get("owner_email")) for r in dc.rows(c).values())
        if not mine:
            raise common.Refused(404, "Not found: no upload of yours with that number.")
    with store.get().tx() as c:
        got = dc.upload_file(c, upload_id)
    if got is None:
        raise common.Refused(404, "That upload has no file kept: its rows came in before F2 or from Create cost")
    return common.Download(got[1], got[0] or "upload.xlsx")


def template():
    """The RightPrice template (its drop-downs as the rate master's), with the two columns a quote needs added: the metres and
    the receiving plant."""
    from openpyxl import load_workbook
    from openpyxl.styles import Font, PatternFill
    wb = load_workbook(io.BytesIO(masters.make_template(common.get_masters())))
    ws = wb["Fabrics"]
    col = ws.max_column
    for k, (name, _) in enumerate(TEMPLATE_EXTRA, start=1):
        cell = ws.cell(row=1, column=col + k, value=name)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="A7A1E6")
        ws.column_dimensions[cell.column_letter].width = max(14, len(name) + 2)
    notes = wb["Read me"] if "Read me" in wb.sheetnames else wb.create_sheet("Read me")
    r = notes.max_row + 2
    notes.cell(row=r, column=1, value="Right cost (the Calculator): prices are taken without freight and without GST unless Freight included "
                                       "or GST included is ticked on the upload; a row's own Freight included and GST included columns win.")
    for k, (name, words) in enumerate(TEMPLATE_EXTRA, start=1):
        notes.cell(row=r + k, column=1, value=f"{name}: {words}")
    buf = io.BytesIO()
    wb.save(buf)
    return common.Download(buf.getvalue(), "RightPrice_quote_template.xlsx")


def clear(payload, who=""):
    """An admin clears uploads (Clear: the only way an upload's rows go): {upload_id} for one, {all: true} for every one. Their
    rows go from Right cost, the fabric list's rows too; the Negotiation desk keeps its rows, with the figures last seen.
    {dry_run: true}: what would go (uploads and rows), nothing removed. Otherwise, in one transaction: every row removed is
    first written into a backup (a .zip of CSV files, with each upload's file, kept in the database: clear_backup_file),
    and the change record (audit_log) gets one line per upload cleared (the security review of 3 Dec 2026)."""
    from rules import desk
    payload = payload or {}
    with store.get().tx() as c:
        ups = dc.uploads(c)
    if payload.get("all"):
        ids = [u["id"] for u in ups]
    else:
        try:
            ids = [int(payload.get("upload_id"))]
        except (TypeError, ValueError):
            raise common.Refused(400, "Choose the upload to clear")
        if ids[0] not in {u["id"] for u in ups}:
            raise common.Refused(404, "That upload is no longer kept: someone has cleared it")
    if not ids:
        return {"uploads": 0, "rows": 0}
    by_id = {u["id"]: u for u in ups}
    if payload.get("dry_run"):
        with store.get().tx() as c:
            counts = dc.clear_counts(c, ids)
        return {"dry_run": True, "uploads": len(ids), "rows": sum(counts.values()),
                "which": [{"id": i, "label": by_id[i]["label"], "rows": counts.get(i, 0)} for i in ids],
                "note": "Nothing was cleared. Clearing keeps a backup of every row first (an admin downloads it)."}
    try:
        desk.sync(who)          # the desk keeps the figures as they were before the rows go
    except Exception:
        pass
    import zipfile
    from rules import quote_history
    going = [r for r in _rows() if r.get("upload_id") in set(ids)]      # part F2.5: their quotes, kept in the history below
    at = _now()
    with store.get().tx(write=dc.LIST) as c:
        # every quote cleared is kept in the quote history in this same transaction: if that fails, nothing is cleared
        quote_history.keep_in(c, going, who)
        counts = dc.clear_counts(c, ids)
        tables, files = dc.clear_backup_tables(c, ids)
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for table, cols, rows in tables:
                df = pd.DataFrame([[(bytes(v).hex() if isinstance(v, (bytes, memoryview)) else v) for v in r] for r in rows], columns=cols)
                zf.writestr(f"{table}.csv", df.to_csv(index=False).encode("utf-8-sig"))      # the raw values: a backup, never a download to open
            for fid, fname, data in files:
                zf.writestr(f"files/{fid} {clean_name(fname) or 'upload.xlsx'}", data)
        which = [{"id": i, "label": by_id[i]["label"], "filename": by_id[i]["filename"], "rows": counts.get(i, 0),
                  "uploaded_by": by_id[i]["uploaded_by"], "uploaded_at": by_id[i]["uploaded_at"]} for i in ids]
        name = f"RightPrice uploads cleared {clock.now_india():%Y-%m-%d %H%M%S}.zip"
        bid = dc.add_clear_backup(c, at, who, name, which, sum(counts.values()), buf.getvalue())
        u, n = dc.clear(c, ids)
        for w in which:
            record("calc_upload", w["id"], "cleared", before=dict(w, backup_id=bid), after=None, who=who, c=c)
    return {"uploads": u, "rows": n, "cleared_by": who, "backup": {"id": bid, "filename": name, "rows": sum(counts.values())}}


def clear_backups():
    """GET /api/calculator/clear/backups: every backup of uploads cleared, newest first (no file)."""
    with store.get().tx() as c:
        return {"backups": dc.clear_backups(c)}


def clear_backup_file(backup_id):
    with store.get().tx() as c:
        got = dc.clear_backup_file(c, int(backup_id))
    if got is None:
        raise common.Refused(404, "No such backup")
    return common.Download(got[1], got[0], "application/zip")


# ------------------------------------------------------------------ what-if: a yarn or conversion move
def conversion(viewer=None):
    """GET /api/calculator/conversion: Mills' conversion price by construction (iFactory v2; rules/whatif.py conversion_rows):
    each mill's latest quote per Items group with the yarn taken out, against the should-cost's conversion, the lowest marked.
    viewer (H6): the person's lines."""
    from rules import rightcost, whatif as wi
    viewer = rightcost.viewer_now() if viewer is None else viewer
    rows = [r for r in _rows(viewer) if r.get("should") is not None and r.get("band") != NOT_RELIABLE]
    out = wi.conversion_rows(rows)
    return {"rows": out, "constructions": len({x["items_group"] for x in out}),
            "note": "Yarn in it = the yarn lines x the construction's carry (process wastage; no finishing shrinkage on the warp); the mill's "
                    "conversion = its quote ex-mill (the lane's freight taken out) less the yarn in it. Where no lane is set the "
                    "quote is taken as it is, freight and all: marked (incl. freight)."}


def whatif(payload, viewer=None):
    """POST /api/calculator/whatif: iFactory's What-if steps 1-5 (GP's order of 3 Dec 2026; rules/whatif.py). {keep (the
    switch "Overhead and margin stay the same in rupees", on by default), yarn_pct or yarn_rs_kg (+Rs a kilo on every count),
    yarn_prices {yarn key: Rs/kg}, conv_pct, claim_pct, index {...}}: every costed row now and after the move (the justified
    rise), Yarn kg/m, the claim and its extra; the red line; the index clause. With price_asked and code: how much of a rise a
    mill asks the move explains. A not-reliable code is left out."""
    from rules import fabric_list, rightcost, whatif as wi
    viewer = rightcost.viewer_now() if viewer is None else viewer          # H6: the person's lines and the yarns they use
    p = payload or {}
    try:
        y, cv = float(p.get("yarn_pct") or 0), float(p.get("conv_pct") or 0)
    except (TypeError, ValueError):
        raise common.Refused(400, "Type the moves in per cent")
    if not (math.isfinite(y) and math.isfinite(cv)):
        raise common.Refused(400, wi.NOT_A_NUMBER.format(what="The yarn or conversion move (%)"))
    for v, (lo, hi), what in ((y, WHATIF_LIMITS["yarn"], "yarn"), (cv, WHATIF_LIMITS["conv"], "conversion")):
        if not lo <= v <= hi:
            raise common.Refused(400, f"The {what} move is between {lo:g}% and +{hi:g}%")
    today = _yarn_today()
    rows = [r for r in _rows(viewer) if r.get("should") is not None and r.get("band") != NOT_RELIABLE]
    res = wi.compute(p, rows, today)
    moves = wi.moves_of(p, today)
    used = sorted(fabric_list.list_view({}, viewer.own()).get("yarns_in_use") or [])
    res["yarns"] = [{"key": k, "today": (today.get(k) or {}).get("rate"), "moved_pct": moves.get(k, moves.get("*", 0.0)),
                     "new_price": None if k not in moves or not (today.get(k) or {}).get("rate") else round(today[k]["rate"] * (1 + moves[k] / 100), 2)}
                    for k in used]
    res["index"] = wi.clause(p, res["rows"])
    res["band_rule"] = settings()["calc_index_band"]
    code, asked = p.get("code"), wi.positive(p.get("price_asked"), "The price the mill asks")
    if code:
        hit = next((x for x in res["rows"] if x["key"] == code or x["code"] == code), None)
        if hit is None:
            raise common.Refused(404, f"{code} has no should-cost to test a rise on")
        before = wi.positive(p.get("price_before"), "The price before the rise") or hit["quote"]
        just = hit["change"]
        res["rise"] = {"code": hit["code"], "before": before, "asked": asked, "justified": round(just, 2),
                       "asked_rise": None if asked is None or before is None else round(asked - before, 2),
                       "not_explained": None if asked is None or before is None else round(asked - before - just, 2)}
    return res


def _yarn_today():
    """{yarn key: {'rate'}}: today's rate of each yarn (the scope's where it gives one, else the rate master's), the rate the
    what-if moves from."""
    from rules import yarn_data
    out = {}
    yr = common.get_masters()["Yarn_Rates"]
    for k, r in zip(yr["Yarn key"], yr["Rate Rs/kg"]):
        v = common._num_or_none(r)
        if v and v == v:            # a yarn with no price yet (NaN, D14) is left out
            out[str(k)] = {"rate": float(v)}
    for k, v in yarn_data.today_rates().items():
        if v.get("rate") is not None:
            out[k] = {"rate": float(v["rate"])}
    return out


# ------------------------------------------------------------------ Excel, in fixed formats
RANGE_COLS = [("code", "Fabric code"), ("description", "Description"), ("supplier", "Mill"), ("items_group", "Items group"),
              ("upload", "Upload"), ("terms_words", "Terms of the price as written"), ("quote_written", "Quote as written Rs/m"),
              ("price", "Quote, delivered, ex-GST Rs/m"), ("ex_mill", "Ex-mill price, ex-GST Rs/m"), ("c2fo", "C2FO price (payment terms) Rs/m"),
              ("basis_words", "Price basis")] + [(f"b:{b}", f"{b} Rs/m") for b in
              ["Yarn", "Yarn dyeing", "Sizing and weaving", "Dyeing and finishing", "Process wastage", "Overhead", "Margin", "Upcharges and quantity terms"]] + \
             [("should", "Should-cost ex-mill Rs/m"), ("freight", "Freight Rs/m"), ("should_delivered", "Should-cost, delivered Rs/m"),
              ("gap", "Gap Rs/m"), ("gap_pct", "Gap %"), ("metres", "Metres"), ("excess", "Gap Rs (gap x metres)"), ("band", "Verdict"),
              ("trust_label", "Is the tool sure"), ("costed_on", "Costed on"), ("calc_notes", "How the quote was put on the usual terms"),
              ("sheet_info", "From the mill's sheet (status, comments)")]
DOWNLOADS = {"range": "RightCost_range.xlsx", "negotiate": "RightCost_negotiate_first.xlsx", "mills": "RightCost_mills.xlsx",
             "whatif": "RightCost_what_if.xlsx", "desk": "RightCost_negotiation_desk.xlsx", "workbook": "RightCost_workbook.xlsx"}
BUCKETS = ["Yarn", "Yarn dyeing", "Sizing and weaving", "Dyeing and finishing", "Process wastage", "Overhead", "Margin", "Upcharges and quantity terms"]


def _workbook(rows):
    """The iFactory blueprint's one workbook: sheets Range (the range table), Cost lines (each row's cost lines, Rs/m and share
    of the should-cost), Quotes (each quote as written and on GP's terms) and Rate card (the mills' rate cards worked back from
    their sheets). A not-reliable row has no cost lines."""
    lines, quotes = [], []
    for r in rows:
        nr = r.get("band") == NOT_RELIABLE
        b = r.get("buckets") or {}
        tot = sum(v for v in b.values() if isinstance(v, (int, float))) or None
        if not nr:
            for name in BUCKETS:
                v = b.get(name)
                if v is None:
                    continue
                lines.append({"Fabric code": r.get("code"), "Mill": r.get("supplier"), "Cost line": name, "Rs/m": v,
                              "Share of should-cost %": None if not tot else round(v / tot * 100, 1)})
        quotes.append({"Fabric code": r.get("code"), "Mill": r.get("supplier"), "Upload": r.get("upload"), "Terms as written": r.get("terms_words"),
                       "Quote as written Rs/m": r.get("quote_written"), "Quote, delivered, ex-GST Rs/m": r.get("price"),
                       "Ex-mill price, ex-GST Rs/m": r.get("ex_mill"), "C2FO price (payment terms) Rs/m": r.get("c2fo"),
                       "Price basis": BASIS_WORDS.get(r.get("basis") or BASIS_EXMILL), "Metres": r.get("metres"),
                       "Gap Rs/m": None if nr else r.get("gap"), "Verdict": r.get("band")})
    with store.get().tx() as c:
        cards_ = dc.cards(c)
    ccols = [("mill", "Mill"), ("upload", "Upload"), ("base", "Base Rs/m at the standard EPI x PPI"), ("std_epi", "Standard EPI"),
             ("std_ppi", "Standard PPI"), ("per_end", "Rs an extra end"), ("per_pick", "Rs an extra pick"), ("rows_used", "Rows it was worked from"),
             ("rows_off", "Rows off the card"), ("at", "Kept on"), ("by_whom", "By")]
    sheets = {"Range": pd.DataFrame([_range_row(r) for r in rows], columns=[h for _, h in RANGE_COLS]),
              "Cost lines": pd.DataFrame(lines, columns=["Fabric code", "Mill", "Cost line", "Rs/m", "Share of should-cost %"]),
              "Quotes": pd.DataFrame(quotes, columns=["Fabric code", "Mill", "Upload", "Terms as written", "Quote as written Rs/m", "Quote, delivered, ex-GST Rs/m",
                                                      "Ex-mill price, ex-GST Rs/m", "C2FO price (payment terms) Rs/m", "Price basis", "Metres", "Gap Rs/m", "Verdict"]),
              "Rate card": pd.DataFrame([{h: (str(x.get(k)) if k == "at" and x.get(k) is not None else x.get(k)) for k, h in ccols} for x in cards_], columns=[h for _, h in ccols])}
    return common.Download(excel_bytes(sheets), DOWNLOADS["workbook"])


def _range_row(r):
    """One row of the range table as the Excel writes it: a not-reliable row has no figure but its quote."""
    out = {}
    nr = r.get("band") == NOT_RELIABLE
    for k, h in RANGE_COLS:
        if k.startswith("b:"):
            v = None if nr else (r.get("buckets") or {}).get(k[2:])
        elif k == "trust_label":
            v = "; ".join([r["trust"]["label"]] + r["trust"]["reasons"]) if r.get("trust") else None
        elif k == "calc_notes":
            v = "; ".join(r.get("calc_notes") or []) or None
        elif k == "basis_words":
            v = BASIS_WORDS.get(r.get("basis") or BASIS_EXMILL)
        else:
            v = r.get(k)
        if nr and k in ("should", "should_delivered", "gap", "gap_pct", "excess", "freight"):
            v = None
        out[h] = v
    return out


def download(payload, viewer=None):
    """POST /api/calculator/download {kind: range | negotiate | mills | whatif | desk | workbook, keys (range: the rows in the page's
    order), upload_id, yarn_pct, conv_pct}: an Excel in a fixed format (the same columns every time). viewer (H6): the
    person's lines and desk rows."""
    from rules import desk, rightcost
    viewer = rightcost.viewer_now() if viewer is None else viewer
    p = payload or {}
    kind = p.get("kind") or "range"
    if kind not in DOWNLOADS:
        raise common.Refused(400, "Choose one of: " + ", ".join(DOWNLOADS))
    rows = _rows(viewer, shared=kind == "range" and bool(p.get("keys")))     # the list's rows as shown: with the shared ones
    if p.get("upload_id") not in (None, ""):
        rows = [r for r in rows if str(r.get("upload_id")) == str(p["upload_id"])]
    if kind == "workbook":
        return _workbook(rows)
    if kind in ("range", "negotiate"):
        pick = rows
        if kind == "negotiate":
            pick = negotiate_first(rows)
        elif p.get("keys"):
            at = {f"Fabric list|{r['id']}": r for r in rows}
            pick = [at[k] for k in p["keys"] if k in at]
        df = pd.DataFrame([_range_row(r) for r in pick], columns=[h for _, h in RANGE_COLS])
    elif kind == "mills":
        cols = [("mill", "Mill"), ("rows", "Rows"), ("groups", "Items groups"), ("quoted", "Current quotes"), ("older", "Older quotes (in no total)"),
                ("metres", "Metres quoted"), ("above", "Above the range"), ("above_sure", "Above the range (tool sure)"),
                ("avg_gap_pct", "Average gap %"), ("rs_above_range_sure", "Rs above the top of the range (tool sure)"),
                ("rs_above_range_unsure", "Rs above the top of the range (tool unsure)"),
                ("stake_firm", "Rs above should-cost + freight (tool sure)"), ("stake_unsure", "Rs above should-cost + freight (tool unsure)")]
        df = pd.DataFrame([{h: b[k] for k, h in cols} for b in by_mill(rows)], columns=[h for _, h in cols])
    elif kind == "whatif":
        w = whatif(p, viewer)
        move = f"yarn +Rs {w['yarn_rs_kg']:g}/kg" if w.get("yarn_rs_kg") else f"yarn {w['yarn_pct']:+g}%"
        cols = [("code", "Fabric code"), ("supplier", "Mill"), ("items_group", "Items group"), ("yarn_kg", "Yarn kg/m"), ("now", "Should-cost now Rs/m"),
                ("after", f"Should-cost after ({move}, conversion {w['conv_pct']:+g}%) Rs/m"), ("change", "Justified rise Rs/m"),
                ("freight", "Freight Rs/m"), ("quote", "Quote, delivered, ex-GST Rs/m"), ("gap_after", "Quote against after Rs/m"),
                ("gap_after_pct", "Quote against after %"), ("metres", "Metres")]
        if w.get("claim_pct"):
            cols += [("claim", f"Mill asks ({w['claim_pct']:g}%) Rs/m"), ("extra", "Extra asked Rs/m"), ("extra_on_order", "Extra on the order Rs")]
        df = pd.DataFrame([{h: x.get(k) for k, h in cols} for x in w["rows"]], columns=[h for _, h in cols])
        df.insert(0, "Overhead and margin", "stay the same in rupees" if w["keep"] else "scale with the costs (a full re-cost)")
        if p.get("format") == "csv":
            return common.Download(csv_bytes(df), "RightCost_what_if.csv", "text/csv")
    else:
        d = desk.view(viewer)
        cols = [("items_group", "Items group"), ("group_name", "Construction"), ("mill", "Mill"), ("codes_text", "Fabric codes"),
                ("quote", "Quote, delivered, ex-GST Rs/m"), ("should_delivered", "Should-cost + freight Rs/m"), ("gap", "Gap Rs/m"),
                ("metres", "Metres"), ("stake", "Gap Rs (gap x metres)"), ("step", "Step"), ("status", "Status"), ("remarks", "Remarks"),
                ("agreed_price", "Agreed Rs/m"), ("updated_by", "Last changed by"), ("updated_at", "Last changed")]
        df = pd.DataFrame([{h: x.get(k) for k, h in cols} for x in d["rows"]], columns=[h for _, h in cols])
    return common.Download(excel_bytes({"Sheet1": df}), DOWNLOADS[kind])
