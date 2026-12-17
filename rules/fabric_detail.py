"""A fabric's page and Right cost's list, part P2 (the iFactory gap study's P2 rows, 4 Dec 2026). Read only, and worked out
from what the rest of the app already holds, with no costing of its own:

- cost_lines(key): every cost line of the fabric's should-cost with how it is worked out and its share of the price (gap
  study row 7), and under them the price a kilo, the weight (GSM) beside the spec sheet's (row 12) and the yarn a metre, warp
  and weft. Costed exactly as the row's should-cost was: brain.quote_costings, the brain's own choices and order month for a
  code it holds (its purchase's should-cost), else the row's choices on today's rates (as Right cost prices a quote). When the
  rates moved since and the brain is still working the row out again, the lines are on the rates now and say so.
- quotes(key): every mill's latest quote for the same fabric code or Items group (the same construction), side by side, each
  on GP's terms (delivered, without GST: rules/calculator.py), with its gap to should-cost and the rupees on its order
  (row 8). Only a quote that counts for the walk-away (walkaway.rival_test: sure and recent) is the lowest or set against it;
  any other says why not ("stale: ...", "unsure: ..."); a not-reliable one has no figure but its price.
- cost_groups(): the Right cost list's optional cost-group columns (row 10), asked for only once one is shown, so the list
  itself stays as light as before.
- template_values(): Right cost's List view (IA v3, part G9): each fabric-list row's quote template columns as kept with it,
  asked for only while List view is shown. No figure changes.
- workbook_sheets(rows): Right cost's Download Excel gets the sheets Cost lines and Rate card beside its own (row 11), worked
  out off the request's thread (rightcost.costs_download) from the brain's own costings.
- gsm_check(spec, gsm): the spec sheet's GSM beside the worked-out GSM, a warning past GSM_WARN % (row 12). The spec is the one
  typed on Create cost ("GSM on the spec sheet", kept with the fabric by Add to list), else the PLM's weight in the Fab
  library. The upload template has no such column (a decision of part P2: the upload's columns stay as they are).

The routes are a part's Router (docs/adr/0017), put on the app by one line of server.py; the assistant's tools by one line
of mcp_server.py."""
import json
import math

from fastapi import Request

from foundation.parts import Router
from rules import common

router = Router("P2")
SPEC_GSM = "GSM on the spec sheet"          # the field of a costing's choices (Create cost's, kept by Add to list)
GSM_WARN = 5.0                              # per cent either way: past it the construction typed is to be checked
NOT_RELIABLE = "Not reliable (data conflict)"
# Download Excel's Cost lines (the review of 3394deb: 1,000 fabrics costed again took 6 to 10 s): the first this many fabrics,
# and no more than LINES_BUDGET seconds of costing (in chunks of LINES_CHUNK), so a download of every purchase stays quick;
# Notes says how many were covered
LINES_CAP = 200
LINES_BUDGET = 2.0
LINES_CHUNK = 25
MINUS = "−"
# the PLM's weight units read as grams a square metre (an ounce a square yard is 33.906 g/m2)
GSM_UNITS = {"gsm": 1.0, "g/m2": 1.0, "gm/m2": 1.0, "g/sqm": 1.0, "gms": 1.0, "gm": 1.0, "g": 1.0, "grams": 1.0,
             "oz": 33.906, "oz/yd2": 33.906, "osy": 33.906, "oz/sq yd": 33.906}


def _signed(v, d=1):
    return ("+" if v > 0 else MINUS if v < 0 else "") + f"{abs(v):.{d}f}"


def number_or_400(v, what):
    """A typed figure: None when blank; else a real number above zero (NaN, infinity, zero and below refused in words)."""
    if v is None or (isinstance(v, str) and not v.strip()):
        return None
    try:
        x = float(v)
    except (TypeError, ValueError):
        raise common.Refused(400, f"{what} is not a number: type it in figures")
    if not math.isfinite(x) or x <= 0:
        raise common.Refused(400, f"{what} must be a number above zero")
    return x


def gsm_check(spec, gsm, source="typed"):
    """The spec sheet's GSM beside the worked-out one: {spec, gsm, gap_pct, warn, source, words}, or None without a spec.
    gap_pct is the worked-out weight against the spec's, in per cent; warn when it is more than GSM_WARN either way."""
    s = number_or_400(spec, "The GSM on the spec sheet")
    if s is None or not gsm:
        return None
    gap = (gsm / s - 1) * 100
    warn = abs(round(gap, 6)) > GSM_WARN          # 105 against 100 is 5.000000000000004 in floating point: not past 5
    whose = "the spec sheet" if source == "typed" else "the PLM (Fab library)"
    words = f"{whose.capitalize()}: {s:g} g/m², worked out {gsm:.0f} g/m² ({_signed(gap)}%)"
    if warn:
        words += (f": the worked-out weight is more than {GSM_WARN:g}% {'above' if gap > 0 else 'below'} the spec's. Check the EPI, PPI "
                  "and the counts typed (and the finished width) against the spec sheet before trusting the should-cost.")
    return {"spec": s, "gsm": gsm, "gap_pct": gap, "warn": warn, "source": source, "words": words}


def plm_gsm(code):
    """The PLM's weight for a code (the Fab library), in g/m2, or None (not in the library, blank, 0, or a unit not read)."""
    if not code or code == "(no code)":
        return None
    try:
        from rules import fab_library
        got = (fab_library.specs_for([str(code)]) or {}).get(str(code)) or {}
    except Exception:
        return None
    raw, unit = got.get("article_cust_weight"), str(got.get("article_cust_weight_uom") or "gsm").strip().lower()
    try:
        x = float(str(raw).strip())
    except (TypeError, ValueError):
        return None
    k = GSM_UNITS.get(unit.replace(" ", "") if unit.replace(" ", "") in GSM_UNITS else unit)
    if not math.isfinite(x) or x <= 0 or k is None:
        return None
    return round(x * k, 1)


def spec_of(r):
    """(spec GSM, source) of a Right cost row: the one typed with its choices first, else the PLM's."""
    ch = r.get("choices") or {}
    if ch.get(SPEC_GSM) not in (None, ""):
        try:
            return number_or_400(ch[SPEC_GSM], "The GSM on the spec sheet"), "typed"
        except common.Refused:
            return None, None
    g = plm_gsm(r.get("code"))
    return (g, "plm") if g else (None, None)


def _row(key):
    from rules import rightcost
    rows = rightcost.costs_view(key=key)["rows"]
    if not rows:
        raise common.Refused(404, "This fabric is no longer in Right cost (removed, or its purchases are older than the last 12 months)")
    return rows[0]


def _code(r):
    c = str(r.get("code") or "").strip()
    return None if c in ("", "(no code)") else c


def costing_of(rows, m=None):
    """{key: (the costing as the row's should-cost was worked out (masters.cost's whole answer), or None, why not)} for Right
    cost rows: brain.quote_costings, then the brain's held ones costed again on their own choices and order month (the same
    figures, each line with its basis). Each construction costed once."""
    import data_dated
    import masters
    from rules import brain, mill_cards, rightcost
    m = m if m is not None else common.get_masters()
    # each row on the card of the mill named on it (IA v3 F5), as its should-cost was worked out
    # a line costed on its own choices (own_line, rules/calculator.py price_items) the same way here, so its lines add up to it
    want = {rightcost.key_of(r): (_code(r), r.get("choices"), mill_cards.mill_of_row(r), bool(r.get("own_line"))) for r in rows}
    got = brain.quote_costings(want, m) if want else {}
    table, memo, out = None, {}, {}
    for k, g in got.items():
        if g.get("route_note"):
            out[k] = (None, NOT_RELIABLE + ": " + g["route_note"])
            continue
        if g.get("full"):
            out[k] = (g["full"], None)
            continue
        if not g.get("choices") or g.get("error"):
            out[k] = (None, g.get("error") or "not costed")
            continue
        mk = (json.dumps(g["choices"], sort_keys=True, default=str), g.get("month"), g.get("card_key"))
        mm = mill_cards.masters_for_key(g.get("card_key"), m)
        if mk not in memo:
            try:
                if g.get("month"):
                    table = table if table is not None else data_dated.table()
                    memo[mk] = (masters.cost(dict(g["choices"]), mm, on=g["month"], dated=table), None)
                else:
                    memo[mk] = (masters.cost(dict(g["choices"]), mm), None)
            except Exception as e:          # a choice no longer on today's lists
                memo[mk] = (None, f"not costed now: {e}")
        out[k] = memo[mk]
    return out


def _placeholder_lines(res):
    from rules import costing
    names = set()
    for p in res.get("placeholders") or []:
        names |= set(costing.PLACEHOLDER_LINES.get(p, (p,)))
    return names


def lines_of(res):
    """The buckets of a costing, each line with its basis, its Rs a metre and its share of the price (per cent), the lines at
    Rs 0.00 left out (counted). Amounts as worked out (not rounded): they add up to the price."""
    total = res["total_per_m"] or 0.0
    ph = _placeholder_lines(res)
    out = []
    for b in res["buckets"]:
        shown = [{"name": ln["name"], "basis": ln["basis"], "amount": ln["amount"], "share": ln["amount"] / total * 100 if total else None,
                  "placeholder": ln["name"] in ph or ln["name"].split(": ")[0] in ph} for ln in b["lines"] if abs(ln["amount"]) >= 0.005]
        out.append({"name": b["name"], "amount": b["amount"], "share": b["amount"] / total * 100 if total else None, "lines": shown,
                    "at_zero": len(b["lines"]) - len(shown)})
    return out


def cost_lines(key):
    """GET /api/costs/lines?key=<source|id or code>: the fabric's cost lines (the module's note)."""
    r = _row(key)
    base = {"key": key, "code": r.get("code"), "source": r.get("source"), "should": r.get("should"), "lines": None, "why": None}
    if r.get("band") == NOT_RELIABLE:
        return dict(base, should=None, why=r.get("worked_out_again") or NOT_RELIABLE)
    if r.get("should") is None:
        return dict(base, why="; ".join(r.get("problems") or []) or r.get("worked_out_again") or "not costed yet")
    res, why = costing_of([r])[key]
    if res is None:
        return dict(base, why=why)
    total = res["total_per_m"]
    by_mill = r.get("by_mill")          # IA v3 F (GP's answer 26): bought from mills on different cards, each mill's line
    agree = abs(round(total, 2) - float(r["should"])) < 0.005 or bool(by_mill)
    spec, src = spec_of(r)
    fl = r.get("freight_line")
    ro = res.get("rates_of") or {}
    note = None if agree else (f"The rates have changed since this fabric was costed: these lines are on the rates now (Rs {total:,.2f} a "
                               f"metre) and its should-cost (Rs {float(r['should']):,.2f}) is being worked out again.")
    if by_mill:
        note = (f"Bought from mills on different rate cards: these lines are on {res.get('rates_card')} (the mill named on the row); its "
                f"should-cost (Rs {float(r['should']):,.2f}) weighs each mill's by its metres: "
                + "; ".join(f"{x['card']} Rs {x['should']:,.2f} on {x['metres']:,.0f} m" for x in by_mill) + ".")
    return dict(base, lines=lines_of(res), total=total, agrees=agree, note=note, rates_card=res.get("rates_card"), by_mill=by_mill,
                per_kg=res["per_kg"], gsm=res["gsm"], finished_g_per_m=res["finished_g_per_m"],
                warp_kg=res["warp_kg"], weft_kg=res["weft_kg"], yarn_kg=res["warp_kg"] + res["weft_kg"],
                gsm_check=gsm_check(spec, res["gsm"], src) if spec else None,
                freight=fl, delivered=None if not fl else round(float(r["should"]) + float(fl["amount"]), 2),
                rates=ro.get("text") or "Today's rates: the rate master in use",
                placeholders=list(res.get("placeholders") or []))


# ------------------------------------------------------------------ every mill's quote side by side (row 8)
def quotes(key):
    """GET /api/costs/quotes?key=...: the latest quote of each mill for each fabric code of the same code or Items group as
    this fabric (Right cost's quotes, the fabric list), on GP's terms, lowest first among those the tool is sure of."""
    from rules import calculator, mills, rightcost
    rightcost.line_or_404(key)              # H9: another person's line is not found
    rows = rightcost.costs_for(rightcost.viewer_now())["rows"]         # H6: the person's own quotes beside it
    me = next((r for r in rows if rightcost.key_of(r) == key), None)
    if me is None:
        raise common.Refused(404, "This fabric is no longer in Right cost (removed, or its purchases are older than the last 12 months)")
    code, grp = _code(me), me.get("items_group") or me.get("fab_group")
    same = [r for r in rows if r["source"] == "Fabric list" and not r.get("replaced_by")       # part P1: older quotes in no comparison
            and ((code and r.get("code") == code) or (grp and r.get("items_group") == grp))]
    latest = {}
    for r in same:
        mk = r.get("mill") or mills.mill_key(r.get("supplier") or "") or ("row", r.get("id"))
        k = (mk, r.get("code"))
        if k not in latest or calculator.id_order(r) > calculator.id_order(latest[k]):
            latest[k] = r
    bs = calculator.basis()
    from rules import walkaway
    ctx = walkaway.rival_context()
    out = []
    for r in latest.values():
        nr = r.get("band") == NOT_RELIABLE
        # which quotes count: the walk-away's rule (walkaway.rival_test: sure, costed, not 30% below its should-cost, recent)
        test = walkaway.rival_test(r, *ctx)
        sure = (not nr) and r.get("gap") is not None and calculator.sure(r)
        out.append({"key": rightcost.key_of(r), "id": r.get("id"), "code": r.get("code"), "description": r.get("description"),
                    "mill": r.get("supplier") or "No mill named", "mill_key": r.get("mill"), "added": r.get("added"),
                    "same_code": bool(code) and r.get("code") == code, "this": rightcost.key_of(r) == key,
                    "items_group": r.get("items_group"), "metres": r.get("metres"),
                    "quote_written": r.get("quote_written"), "terms": r.get("terms_words"), "price": r.get("price"),
                    "written_words": written_words(r.get("quote_written"), r.get("terms"), r.get("terms_words")),
                    "basis": r.get("basis") or bs["key"],
                    "should": None if nr else r.get("should"), "freight": None if nr else r.get("freight"),
                    "should_delivered": None if nr else r.get("should_delivered"),
                    "gap": None if nr else r.get("gap"), "gap_pct": None if nr else r.get("gap_pct"),
                    "excess": None if nr else r.get("excess"), "band": r.get("band"), "sure": sure, "counts": test is None,
                    "trust": (r.get("trust") or {}).get("label"), "notes": list(r.get("calc_notes") or []),
                    "stale": bool(test) and test[0] == "stale", "unsure_why": None if test is None else f"{test[0]}: {test[1]}",
                    "not_reliable": r.get("worked_out_again") if nr else None})
    firm = sorted([q for q in out if q["counts"] and q["price"] is not None], key=lambda q: (q["price"], q["mill"]))
    rest = sorted([q for q in out if q not in firm], key=lambda q: (q["price"] is None, q["price"] or 0, q["mill"]))
    ordered = firm + rest
    low = firm[0] if firm else None
    # part P1 (4 Dec 2026): never call a higher price the lowest. With only one quote that counts there is nothing it is the
    # lowest of: no badge. With two or more, the cheapest is "Lowest", or "Lowest that counts" when a quote set aside is cheaper
    cheaper = [q for q in rest if q["price"] is not None and low is not None and q["price"] < low["price"]]
    badge = None if low is None or len(firm) < 2 else ("Lowest that counts" if cheaper else "Lowest")
    others = [q for q in ordered if not q["this"]]
    apart = [q for q in others if not q["counts"]]
    for q in ordered:
        q["lowest"] = q is low and badge is not None
        q["lowest_label"] = badge if q["lowest"] else None
        q["lowest_words"] = (f"Lowest of the {len(firm)} quotes that count; {len(cheaper)} cheaper {'quote is' if len(cheaper) == 1 else 'quotes are'} "
                             "set aside below (not counted, with why)") if q["lowest"] and cheaper else None
        # only a quote that counts is set against the lowest (which is one too); any other says why not (stale, or unsure)
        q["above_lowest"] = round(q["price"] - low["price"], 2) if low and q["counts"] and q is not low and q["price"] is not None else None
        q["not_compared"] = None if q["counts"] else not_compared(q)
        q["price_label"] = PRICE_LABEL.get(q["basis"], PRICE_LABEL[calculator.BASIS_EXMILL])
    used = {q["basis"] for q in ordered} or {bs["key"]}
    sure_others = [q for q in others if q["counts"]]
    apart_mills = len({q["mill_key"] or q["mill"] for q in apart})
    if not others:
        summary = "No other mill has quoted this fabric or its Items group yet."
    elif not sure_others:
        summary = (f"No other quote the tool is sure of; {len(apart)} unsure {'quote' if len(apart) == 1 else 'quotes'} from {apart_mills} "
                   f"{'mill' if apart_mills == 1 else 'mills'} below, not counted (each says why).")
    else:
        summary = (f"{len(sure_others)} other {'quote' if len(sure_others) == 1 else 'quotes'} the tool is sure of"
                   + (f"; {len(apart)} unsure {'quote' if len(apart) == 1 else 'quotes'} from {apart_mills} {'mill' if apart_mills == 1 else 'mills'} below, not counted." if apart else "."))
    return {"key": key, "code": code, "items_group": grp, "quotes": ordered, "mills": len({q["mill_key"] or q["mill"] for q in ordered}),
            "counted": len(firm), "set_aside": len(apart), "set_aside_mills": apart_mills, "summary": summary,
            "lowest": None if not low or badge is None else {"mill": low["mill"], "price": low["price"], "code": low["code"], "label": badge},
            "basis": bs["key"] if len(used) != 1 else next(iter(used)),
            "how": ("Each mill's latest quote for this fabric code, and for the other codes of its Items group (the same construction in "
                    f"another colour), each put on the same terms as the should-cost: {' or '.join(PRICE_HOW[b] for b in sorted(used) if b in PRICE_HOW) or PRICE_HOW[calculator.BASIS_EXMILL]}. "
                    "The lowest is the lowest of the quotes that count (marked only when two or more count), as for the walk-away: sure, costed, not more than 30% below "
                    "its own should-cost, and recent (not older than the re-quote days nor flagged to re-quote). Only those are set "
                    "against it; any other is listed after them with why, never called lowest.")}


# ------------------------------------------------------------------ one basis per fabric (part P1, 4 Dec 2026)
def brief(key, price=None):
    """GET /api/costs/brief?key=...&price=...: the fabric's negotiation brief on the one basis its gap, verdict and counter
    ladder use: the price (a metre, delivered, without GST) against should-cost + freight. Without a price, the row's own: for a
    quote the very brief the list, the ladder and the meeting sheet use (rules/calculator.py price_items), so the brief's
    "open at" and "aim" are the ladder's opening and aim before any cap. With a price (the tracker's latest or agreed price),
    the same costing set against that price. {key, code, source, basis_label, should, freight, should_delivered, price, brief,
    rates_of, above_should_rs (Rs above should-cost + freight on the metres), above_range_rs (Rs above the top of the range on
    them, a Push only), why}."""
    from rules import costing, walkaway
    r = _row(key)
    fr = float(r.get("freight") or 0.0)
    base = {"key": key, "code": r.get("code"), "source": r.get("source"), "should": r.get("should"), "freight": round(fr, 2),
            "should_delivered": r.get("should_delivered"), "basis_label": r.get("basis_label"), "price": r.get("price"),
            "metres": r.get("metres"), "brief": None, "rates_of": None, "why": None}
    if r.get("band") == NOT_RELIABLE:
        return dict(base, should=None, should_delivered=None, why=r.get("worked_out_again") or NOT_RELIABLE)
    if r.get("should") is None:
        return dict(base, why="; ".join(r.get("problems") or []) or r.get("worked_out_again") or "not costed yet")
    if isinstance(price, str) and price and not price.strip():
        raise common.Refused(400, "The price is blank: type it in figures (Rs a metre, delivered, without GST), or leave it out for the fabric's own")
    p = number_or_400(price, "The price") if price not in (None, "") else r.get("price")
    if p is None:
        return dict(base, why="no price on this fabric yet")
    base["price"] = round(float(p), 2)
    if r.get("source") == "Fabric list" and r.get("price") is not None and abs(float(p) - float(r["price"])) < 0.005:
        b = walkaway.briefs().get(str(r["id"]))
        if b is not None:
            return dict(base, brief=b, rates_of={"month": None, "label": "today", "dated": False, "text": "Today's rates: the rate master in use"},
                        above_should_rs=round(r["excess"]) if r.get("excess") is not None else None,
                        above_range_rs=_above_range_rs(r, b, float(p)))
    res, why = costing_of([r])[key]
    if res is None:
        return dict(base, why=why)
    rr = dict(res, quote=float(p), total_per_m=res["total_per_m"] + fr)
    try:
        from rules import mill_cards
        b = costing.brief(rr, mill_cards.masters_for_row(r), r.get("metres") or None, (), dict(r.get("choices") or {}))
    except Exception as e:          # a choice no longer on today's lists
        return dict(base, why=f"no brief: {e}")
    q = r.get("metres") or None
    return dict(base, brief=b, rates_of=res.get("rates_of"), above_should_rs=None if b is None or not q else round(b["gap"] * q),
                above_range_rs=0 if b is None else _above_range_rs(r, b, float(p)))


def _above_range_rs(r, b, price):
    """Rs above the top of the range on the row's metres, at the row's own price or a typed one: one rule (the cold review of
    PR 68), by the brief's stance: Push, or Ask break-up with the price above the top of the range (the verdict
    "Ask break-up, above range"), the price less the top of the range (settle_up_to) times the metres; quote_totals' own
    figure (rules/quote_totals.above_range_rs), so at the row's price it is what every total counts."""
    from rules import quote_totals
    above = b.get("stance") == "push" or (b.get("stance") == "ask" and (b.get("above_band") or 0) > 0)
    return round(quote_totals.above_range_rs(dict(r, price=price, band=quote_totals.ABOVE[0] if above else None, top_of_range=b.get("settle_up_to"))))


# the quote's figure on the terms it was set against should-cost, by the price basis used (rules/calculator.py, Settings)
PRICE_LABEL = {"ex-mill": "Quote, delivered, without GST", "c2fo": "Quote on payment terms (C2FO) + freight, without GST"}
PRICE_HOW = {"ex-mill": "a metre, delivered (ex-mill plus freight), without GST",
             "c2fo": "a metre, the price on the mill's payment terms (C2FO) plus freight, without GST"}


def written_words(written, terms, terms_words=None):
    """The quote as the mill wrote it, with its unit and terms: "Rs 410 a kg, GST of 5% included, freight excluded"."""
    if written is None:
        return None
    try:
        w = float(written)
    except (TypeError, ValueError):
        return None
    t = terms if isinstance(terms, dict) else None
    if t is None:
        tw = str(terms_words or "")
        unit = "a kg" if "Rs a kilo" in tw else "a metre"
        rest = tw.replace("Prices as written: ", "").replace(", Rs a kilo", "").replace(" (the usual terms)", "")
        return f"Rs {_rs(w)} {unit}" + (f", {rest}" if rest else "")
    unit = "a kg" if t.get("per_kg") else "a metre"
    g = f"GST of {float(t.get('gst_pct', 5)):g}% included" if t.get("gst_included") else "without GST"
    f = "freight included" if t.get("freight_included", True) else "freight excluded"
    return f"Rs {_rs(w)} {unit}, {g}, {f}"


def _rs(w):
    """410 -> "410"; 410.5 -> "410.50"; 12345 -> "12,345"."""
    t = f"{w:,.2f}"
    return t[:-3] if t.endswith(".00") else t


def not_compared(q):
    """Why a quote is not set against the lowest, in words: the walk-away's reason (walkaway.rival_test), "stale: ..." or
    "unsure: ..."."""
    if q.get("not_reliable"):
        return "Not compared: unsure: " + str(q["not_reliable"])
    return "Not compared: " + (q.get("unsure_why") or "unsure: the tool is unsure of its should-cost")


# ------------------------------------------------------------------ the list's cost-group columns (row 10)
def cost_groups():
    """GET /api/costs/groups: {groups: the eight cost groups, rows: {row key: [Rs a metre in each]}} for Right cost's own list
    (the fabric list): its optional columns. A not-reliable row has none."""
    from rules import dashboard, rightcost
    out = {}
    viewer = rightcost.viewer_now()         # H6: the person's own lines
    for r in rightcost.costs()["rows"]:
        if not viewer.sees_row(r):
            continue
        b = r.get("buckets")
        if r["source"] != "Fabric list" or not b or r.get("band") == NOT_RELIABLE or r.get("should") is None:
            continue
        out[rightcost.key_of(r)] = [None if b.get(n) is None else round(float(b[n]), 2) for n in dashboard.BUCKETS]
    return {"groups": list(dashboard.BUCKETS), "rows": out}


# ------------------------------------------------------------------ List view's quote template columns (IA v3, part G9)
def template_columns():
    """The quote template's columns in its order, as Right cost's List view shows them after the fabric code (the code and
    the quoted price are shown by the list's own columns): masters.TEMPLATE_COLUMNS, then the Calculator's extra columns."""
    import masters
    from rules import calculator
    return [c for c, _, _ in masters.TEMPLATE_COLUMNS if c not in ("Fabric code", "Quoted price (Rs/m)")] + [n for n, _ in calculator.TEMPLATE_EXTRA]


def _blank(v):
    return v is None or (isinstance(v, str) and not v.strip()) or (isinstance(v, float) and math.isnan(v))


_template_memo = {"of": None, "val": None}          # GET /api/costs/template, kept for one reading of Right cost's list


def template_values():
    """GET /api/costs/template: {columns: the quote template's columns (template_columns), rows: {row key: {column: value}}}
    for Right cost's List view (IA v3, part G9), asked only while List view is shown. Each fabric-list row's own values as
    kept with it (its choices: the template's row, or Create cost's), else what the row was read with: its description,
    its mill, its metres, the receiving plant of its lane, and the upload's terms (a price a kilo, GST or freight included).
    Read only: no figure is worked out here."""
    from rules import rightcost
    held = rightcost.costs()          # the same answer object while rightcost._costs_memo's key holds: worked out once for it
    if _template_memo["of"] is not held:
        _template_memo.update(of=held, val=_template_all(held))
    val = _template_memo["val"]
    viewer = rightcost.viewer_now()         # H6/H8: the memo is everyone's; each person is sent their own lines' values
    if viewer.all:
        return val
    seen = {rightcost.key_of(r) for r in held["rows"] if r["source"] == "Fabric list" and viewer.sees_row(r)}
    return {"columns": val["columns"], "rows": {k: v for k, v in val["rows"].items() if k in seen}}


def _template_all(held):
    """template_values for every line of costs()' answer held (kept in _template_memo)."""
    from rules import calculator, rightcost
    cols = template_columns()
    out = {}
    for r in held["rows"]:
        if r["source"] != "Fabric list":
            continue
        ch, terms = r.get("choices") or {}, r.get("terms") or {}
        own = {"Description": r.get("description"), "Supplier": r.get("supplier"), "Order quantity (m)": r.get("metres"),
               "Receiving plant": r.get("plant")}
        if terms:
            for col in calculator.ROW_TERMS:
                key = calculator.TERM_WORDS[col][0]
                if key in terms and terms[key] is not None:
                    own[col] = ("Rs/kg" if terms[key] else "Rs/m") if col == "Price unit" else ("Yes" if terms[key] else "No")
        vals = {}
        for col in cols:
            v = own.get(col) if col == "Supplier" and not _blank(own.get(col)) else ch.get(col)          # the mill's name as the row shows it
            if _blank(v):
                v = own.get(col)
            v = common.clean(v)
            if not _blank(v):
                vals[col] = v
        out[rightcost.key_of(r)] = vals
    return {"columns": cols, "rows": out}


# ------------------------------------------------------------------ Download Excel's sheets (row 11)
def plain_basis(t):
    """A rate master's Basis in a buyer's words (as web/pages/common.js plainBasis): the value kept is unchanged."""
    t = str(t or "")
    return (t.replace("V1 workbook", "First costing workbook").replace("Pilot calibration", "Set from past purchases")
             .replace("Pilot-checked", "checked against past purchases"))


def workbook_sheets(rows):
    """{sheet: DataFrame} for Right cost's Download Excel beside its own sheet: Cost lines (each fabric's lines, how each is
    worked out, Rs a metre, share of the should-cost; the first LINES_CAP fabrics with a should-cost) and Rate card (every
    rate those costings used, what it is and where it came from, and how many of the fabrics use it). Not-reliable rows have
    no lines. Notes: what the sheets are."""
    import time
    import pandas as pd
    from rules import rightcost
    costed = [r for r in rows if r.get("should") is not None and r.get("band") != NOT_RELIABLE]
    take, got, t0 = [], {}, time.monotonic()
    m = common.get_masters() if costed else None
    for i in range(0, min(len(costed), LINES_CAP), LINES_CHUNK):
        if take and time.monotonic() - t0 > LINES_BUDGET:
            break
        chunk = costed[i:min(i + LINES_CHUNK, LINES_CAP)]
        got.update(costing_of(chunk, m))
        take += chunk
    lines, rates = [], {}
    for r in take:
        res, why = got.get(rightcost.key_of(r), (None, "not costed"))
        if res is None:
            continue
        for b in lines_of(res):
            for ln in b["lines"]:
                lines.append({"Source": r.get("source"), "Fabric code": r.get("code"), "Mill": r.get("supplier"), "Cost group": b["name"],
                              "Cost line": ln["name"], "How it is worked out": ln["basis"].replace(" x ", " × "), "Rs/m": round(ln["amount"], 2),
                              "Share of should-cost %": None if ln["share"] is None else round(ln["share"], 1),
                              "Placeholder rate": "Yes" if ln["placeholder"] else ""})
        for u in res.get("rates_used") or []:
            v = common.clean(u.get("Value"))
            k = (str(u.get("Item")), str(u.get("Choice")), str(v), str(u.get("Unit") or ""), str(u.get("Basis") or ""))
            rates[k] = rates.get(k, 0) + 1
    rate_rows = [{"Rate": k[0], "Choice": k[1], "Value": common.clean(_num(k[2])), "Unit": k[3], "Where it came from": plain_basis(k[4]),
                  "Placeholder": "Yes" if k[4].startswith("Placeholder") else "", "Fabrics using it": n}
                 for k, n in sorted(rates.items(), key=lambda kv: (kv[0][0], kv[0][1], kv[0][2]))]
    notes = ["Right cost: the rows as the list shows them.",
             "Cost lines: each fabric's should-cost line by line, how each is worked out, Rs a metre and its share of the should-cost "
             "(ex-mill, before freight). Costed as each should-cost was: a purchase on the yarn rates of its order month, a quote on today's.",
             "Rate card: every rate those costings used, what it is and where it came from, and how many of the fabrics use it.",
             "Not reliable rows (a data conflict) have no cost lines."]
    if len(take) < len(costed):
        notes.append(f"Cost lines and Rate card cover the first {len(take):,} of the {len(costed):,} fabrics with a should-cost, so "
                     "the file comes quickly: download fewer rows (tick them, or filter the list) for the others' lines. A fabric's "
                     "page shows its lines too.")
    return {"Cost lines": pd.DataFrame(lines, columns=["Source", "Fabric code", "Mill", "Cost group", "Cost line", "How it is worked out", "Rs/m",
                                                        "Share of should-cost %", "Placeholder rate"]),
            "Rate card": pd.DataFrame(rate_rows, columns=["Rate", "Choice", "Value", "Unit", "Where it came from", "Placeholder", "Fabrics using it"]),
            "Notes": pd.DataFrame({"About this file": notes})}


def _num(t):
    try:
        x = float(t)
        return x if math.isfinite(x) else t
    except (TypeError, ValueError):
        return t


# ------------------------------------------------------------------ the routes
@router.get("/api/costs/lines", "page:rightcost")
def costs_lines_route(key: str, request: Request = None):
    return cost_lines(key)


@router.get("/api/costs/quotes", "page:rightcost")
def costs_quotes_route(key: str, request: Request = None):
    return quotes(key)


@router.get("/api/costs/brief", "page:rightcost")
def costs_brief_route(key: str, price: str = "", request: Request = None):
    return brief(key, price or None)


@router.get("/api/costs/groups", "page:rightcost")
def costs_groups_route(request: Request = None):
    return cost_groups()


@router.get("/api/costs/template", "page:rightcost")
def costs_template_route(request: Request = None):
    return template_values()


def tools(tool, assistant):
    """The AI assistant's read-only tools for a fabric's cost lines and its quotes side by side (docs/adr/0017)."""
    import sys
    ms = sys.modules.get(getattr(tool, "__module__", ""))           # mcp_server, whose tool() this is
    if ms is not None and hasattr(ms, "NOT_MIRRORED"):
        ms.NOT_MIRRORED.setdefault("GET /api/costs/groups", "the Right cost list's cost-group columns, the same figures as fabric_cost_lines "
                                                            "gives line by line for one fabric")
        ms.NOT_MIRRORED.setdefault("GET /api/costs/template", "Right cost's List view: each fabric-list row's quote template values as "
                                                              "kept with it, the same as fabric_list and find_fabrics give")

    @tool(mirrors="GET /api/costs/lines")
    def fabric_cost_lines(key: str) -> dict:
        """One Right cost fabric's should-cost line by line, as its page's Costing tab shows it: each cost group and each line in
        it with how it is worked out (for example "0.1221 kg/m x Rs 345/kg") and its share of the price; then the price a kilo,
        the weight (GSM) beside the spec sheet's (a warning past 5% either way: check EPI, PPI and counts) and the yarn a metre,
        warp and weft. key is the row's key as Right cost writes it: "Fabric list|<id>" or "Purchase orders|<code>". Costed
        exactly as its should-cost was. A not-reliable fabric has no lines, and says why. Read only."""
        return cost_lines(key)

    @tool(mirrors="GET /api/costs/quotes")
    def fabric_quotes_side_by_side(key: str) -> dict:
        """Every mill's latest quote for this fabric code and the other codes of its Items group (the same construction),
        side by side, each on the same terms as the should-cost (a metre, delivered with freight, without GST): the quote as
        written and its terms, the quote on those terms, should-cost plus freight, the gap and the rupees on its order, the
        verdict, and which is the lowest of the quotes that count, as for the walk-away (sure, costed, recent: a stale or
        unsure quote is never called lowest, and says why in not_compared). key as in
        fabric_cost_lines. Read only."""
        return quotes(key)

    @tool(mirrors="GET /api/costs/brief")
    def fabric_brief_at_price(key: str, price: str = "") -> dict:
        """One Right cost fabric's negotiation brief on the one basis its gap, verdict and counter ladder use (part P1): the
        price (a metre, delivered, without GST) against should-cost + freight (basis_label says which; freight may be 0).
        Without a price, the row's own price: for a quote, the same brief the list, the ladder and the meeting sheet use, so
        its open_at and settle_up_to (the aim) are the ladder's opening and aim before any cap. price: another price to judge
        (for example the mill's latest in the tracker). key as in fabric_cost_lines. Read only."""
        return brief(key, price or None)

    return [fabric_cost_lines, fabric_quotes_side_by_side, fabric_brief_at_price]
