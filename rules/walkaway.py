"""Part F2.5, the walk-away price (GP, 4 Dec 2026): for each fabric in negotiation three figures, the counter ladder.

- Opening: the tool's counter, the brief's "open at" (as far below the top of the range against should-cost as the quote is
  above it, never below the should-cost; the should-cost when the quote is not above the range).
- Aim: should-cost plus a fair margin, the brief's "settle up to" (the top of the range against should-cost).
- Walk-away: the best price another mill quotes for the same construction (the same fabric code, or the same Items group:
  the Fab group's construction), on the same footing (delivered, before GST, a metre, on the price basis: Right cost's
  normalised price, rules/calculator.py), never below the should-cost. It names the mill and the quote it rests on. With no
  other mill quoting the construction, it says so and falls back to the top of the usual range (the aim).

The three never cross: walk-away is at most the mill's own quote (above it there is nothing to walk away from), the aim at
most the walk-away, the opening at most the aim; each cap is said in words. Figures are Rs a metre, delivered, before GST,
as every gap in Right cost. A fabric whose should-cost is not to be relied on (a data conflict, a route note, or a blend
on rates not confirmed yet) gets no ladder: its should-cost is in no figure. Each quote is the mill's latest for the code
(the row added last, calculator.id_order). Read only."""
from rules import calculator, common, mills, rightcost

NOT_RELIABLE = "Not reliable (data conflict)"
NO_LADDER = {"Not costed": "the fabric is not costed, so there is no should-cost to set a ladder on",
             "No price": "there is no quote on it",
             "Check quote": "the quote looks wrong (far from the should-cost): check it is per metre and typed right first",
             NOT_RELIABLE: "its should-cost is not to be relied on (a data conflict), so the tool sets no figures on it"}


def left_out(r):
    """A row in no sum of should-costs: not reliable (a data conflict or a route note), or a blend on rates not confirmed
    yet (rightcost.blend_unsure). The same rule as the desk (desk._left_out) and the supplier pages."""
    return r.get("band") == NOT_RELIABLE or bool(r.get("route_note")) or rightcost.blend_unsure(r)


def mill_of(r):
    return r.get("mill") or mills.mill_key(r.get("supplier") or "") or ""


def key(r):
    return f"Fabric list|{r['id']}"


def rows():
    """Right cost's quotes (the fabric list's rows)."""
    return calculator._rows()


def latest(rs=None):
    """Each mill's latest quote of each code: the row added last (calculator._latest, by numeric id)."""
    rs = rows() if rs is None else rs
    return calculator._latest([r for r in rs if r.get("code") not in (None, "", "(no code)")], lambda r: (mill_of(r), r.get("code")))


def briefs():
    """{row id: its brief} (costing.brief on the quote delivered against should-cost + freight: the Negotiation tab's)."""
    from rules import fabric_list
    return {str(i["id"]): i.get("brief") for i in fabric_list.list_view({})["rows"] if i.get("id") is not None}


def _rs(v):
    return f"Rs {common._inr(v)}"


def ladder(r, latest_rows, brief_of):
    """The ladder of one quote (a fabric-list row): {opening, aim, walk_away, walk_from, words, capped} or {none: why}."""
    out = {"key": key(r), "id": str(r["id"]), "code": r.get("code"), "mill_key": mill_of(r), "mill": r.get("supplier") or mill_of(r),
           "items_group": r.get("items_group"), "quote": r.get("price"), "should_delivered": r.get("should_delivered"),
           "quoted_on": r.get("added"), "metres": r.get("metres"), "band": r.get("band"), "sure": calculator.sure(r)}
    if rightcost.blend_unsure(r):
        return dict(out, should_delivered=None, none="it is a blend costed on fibre rates not confirmed yet, so the tool sets no figures on it")
    if left_out(r):
        return dict(out, should_delivered=None, none=NO_LADDER[NOT_RELIABLE])
    b = brief_of.get(str(r["id"]))
    if r.get("band") in NO_LADDER or b is None or r.get("price") is None or r.get("should_delivered") is None:
        return dict(out, none=NO_LADDER.get(r.get("band")) or "there is no verdict on this quote yet")
    quote, should = round(r["price"], 2), round(b["should"], 2)
    aim0, open0 = b["settle_up_to"], b["open_at"]
    mine = mill_of(r)
    others = [x for x in latest_rows if mill_of(x) and mill_of(x) != mine and x.get("price") is not None and x.get("band") != "Check quote"
              and (x.get("code") == r.get("code") or (r.get("items_group") and x.get("items_group") == r.get("items_group")))]
    best = min(others, key=lambda x: (round(x["price"], 2), x.get("code") != r.get("code"), -calculator.id_order(x)), default=None)
    words, capped = [], []
    if best is None:
        walk0, src = aim0, {"kind": "usual range"}
        words.append("No other mill quotes this construction (the same code or its Items group): walk away above the top of the usual "
                     f"range against should-cost, {_rs(aim0)}.")
    else:
        same = "code" if best.get("code") == r.get("code") else "group"
        src = {"kind": "other mill", "mill_key": mill_of(best), "mill": best.get("supplier") or mill_of(best), "code": best.get("code"),
               "key": key(best), "price": round(best["price"], 2), "quoted_on": best.get("added"), "upload": best.get("upload"),
               "same": same, "items_group": best.get("items_group")}
        what = f"the same code, {best.get('code')}" if same == "code" else f"{best.get('code')}, of the same Items group {best.get('items_group')}"
        on = f", quoted {common._day(best['added'])}" if best.get("added") else ""
        walk0 = round(best["price"], 2)
        words.append(f"{src['mill']} quotes {what}, at {_rs(walk0)}{on}" + (f" (upload {best.get('upload')})" if best.get("upload") else "") + ".")
        if walk0 < should:
            walk0 = should
            src["floored"] = True
            words.append(f"That is below the should-cost, so the walk-away stops at the should-cost, {_rs(should)}.")
    walk = min(walk0, quote)
    if walk < walk0:
        capped.append("walk_away")
        words.append(f"The quote, {_rs(quote)}, is already at or below that: walk-away is the quote.")
    aim = min(aim0, walk)
    if aim < aim0:
        capped.append("aim")
        words.append(f"The aim is held at the walk-away ({_rs(walk)}), below the top of the range ({_rs(aim0)}).")
    opening = min(open0, aim)
    if opening < open0:
        capped.append("opening")
    return dict(out, opening=round(opening, 2), aim=round(aim, 2), walk_away=round(walk, 2), walk_from=src, should=should,
                above_aim=round(quote - aim, 2), top_of_range=aim0, above_range=round(quote - aim0, 2),
                above_range_rs=None if not r.get("metres") or quote <= aim0 else round((quote - aim0) * r["metres"]), capped=capped, words=" ".join(words),
                range=r.get("range"), stance=b.get("stance"))


def ladders(mill=None, code=None, key_=None):
    """Every latest quote's ladder (or one mill's, one code's, one row's), the most rupees above the aim first."""
    rs = rows()
    lt = latest(rs)
    bo = briefs()
    pick = lt
    if key_:
        pick = [r for r in rs if key(r) == key_]
    elif mill:
        mk = mills.mill_key(mill) or mill
        pick = [r for r in lt if mill_of(r) == mk]
    if code:
        pick = [r for r in pick if r.get("code") == code]
    return [ladder(r, lt, bo) for r in pick]


def order(x):
    """The most rupees above the range first (Rs above its top x metres), then the most Rs a metre above it; no ladder last."""
    return (x.get("none") is not None, -(x.get("above_range_rs") or 0), -max(x.get("above_range") or 0, 0), str(x.get("code")), x.get("mill") or "")


def view(mill="", code="", key_=""):
    """GET /api/walkaway: the ladders; with a key, that row's (any quote, latest or not)."""
    got = ladders(mill or None, code or None, key_ or None)
    if (key_ or code) and not got:
        raise common.Refused(404, "No quote of that fabric in Right cost")
    got.sort(key=order)
    with_ = [x for x in got if x.get("none") is None]
    return {"rows": got, "count": len(with_), "how": HOW}


HOW = ("Opening is the tool's counter (as far below the top of the range against should-cost as the quote is above it, never "
       "below the should-cost). Aim is the top of the range against should-cost: should-cost plus a fair margin. Walk-away is the "
       "best price another mill quotes for the same code or the same Items group, on the same footing (delivered, before GST, a "
       "metre), never below the should-cost; with no other mill, the top of the usual range. None is above the mill's own quote.")
