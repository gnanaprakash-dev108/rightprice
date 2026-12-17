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
import datetime as dt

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


def rows(viewer=None, shared=False):
    """Right cost's quotes (the fabric list's rows) a viewer sees (H6; None: viewer_now(), the person asking): their own, and
    the lines shared with them to look at only when shared is asked (calculator._rows)."""
    from rules import rightcost
    return calculator._rows(rightcost.viewer_now() if viewer is None else viewer, shared=shared)


def latest(rs=None, viewer=None):
    """Each mill's latest quote of each code: the row added last (calculator._latest, by numeric id); part P1: never an older
    quote (quote_totals.current: one replaced by a newer quote of the same mill and code, or a repeat of the same mill's order),
    the one definition every total uses. A quote with no fabric code is kept, on its own."""
    from rules import quote_totals
    rs = rows(viewer) if rs is None else rs
    # a row with no code is a quote of its own (calculator._latest keys it by its row), as quote_totals counts it: one rule
    # for the meeting sheet and every total (the cold review of PR 68)
    return calculator._latest(quote_totals.current(rs), lambda r: (mill_of(r), r.get("code")))


def briefs():
    """{row id: its brief} (costing.brief on the quote delivered against should-cost + freight: the Negotiation tab's)."""
    from rules import fabric_list
    return {str(i["id"]): i.get("brief") for i in fabric_list.list_view({})["rows"] if i.get("id") is not None}


def _rs(v):
    return f"Rs {common._inr(v)}"


FLOOR = 0.70                # a rival quote more than 30% below its own should-cost is not one to walk away to (a typing slip)


def rival_context():
    """What rival_test reads, once a request: (the re-quote settings, the re-quote flags, today)."""
    from rules import fab_groups, quote_history
    return quote_history.settings(), quote_history.flags(), fab_groups.today()


def rival_test(x, cfg, fl, today):
    """Which quotes count, one rule for the walk-away and for "Every mill's quote" (rules/fabric_detail.py: its Lowest):
    None for a quote that counts (sure, costed, not more than 30% below its own should-cost, and recent); else (kind, words):
    kind "unsure" for one never counted (no price, no should-cost, a should-cost not to be relied on, a blend or route not
    sure, no sure verdict, or a price more than 30% below its own should-cost: a typing slip), "stale" for one older than the
    re-quote days or flagged to re-quote."""
    sd = x.get("should_delivered")
    if x.get("price") is None:
        return "unsure", "no price"
    if x.get("band") == NOT_RELIABLE:
        return "unsure", "its should-cost is not to be relied on (a data conflict)"
    if x.get("route_note"):
        return "unsure", "its route is not sure: " + str(x["route_note"])[:160]
    if rightcost.blend_unsure(x):
        return "unsure", "a blend costed on rates not confirmed yet"
    if sd is None or x.get("band") == "Not costed":
        return "unsure", "its should-cost is not worked out"
    if x.get("band") == "Working it out":
        return "unsure", "its should-cost is still being worked out"
    if x.get("band") in NO_LADDER:
        return "unsure", NO_LADDER[x["band"]]
    if not calculator.sure(x):
        t = x.get("trust") or {}
        why = "; ".join(str(y) for y in [t.get("label")] + list(t.get("reasons") or []) if y)
        return "unsure", "the tool is unsure of it" + (f": {why}" if why else "")
    if x["price"] < FLOOR * sd:
        return "unsure", f"more than {round((1 - FLOOR) * 100)}% below its own should-cost (check it was typed right)"
    f = fl.get(key(x)) or {}
    if f.get("requote"):
        return "stale", "to re-quote: " + " ".join(y["words"] for y in f.get("reasons") or [])[:200]
    day = str(x.get("added"))[:10]
    try:
        age = (today - dt.date.fromisoformat(day)).days
    except (TypeError, ValueError):
        age = None
    if age is not None and age > cfg["days"]:
        return "stale", f"quoted {common._day(day)}, {age} days ago: older than {cfg['days']} days"
    return None


def rival_why(x, cfg, fl, today):
    """rival_test for the ladder: None for a rival quote fit to set a walk-away; "" for one never used; words for a stale one
    (said in the ladder when it would have set it)."""
    t = rival_test(x, cfg, fl, today)
    return None if t is None else "" if t[0] == "unsure" else t[1]


def _coded(x):
    return x.get("code") not in (None, "", "(no code)")


class RivalIndex:
    """The other mills' latest quotes, indexed once per request by code and by Items group (each with rival_why, its mill, key
    and rank worked out once), so each ladder looks only at its own code's and group's quotes: one pass over the rows, not one
    per fabric (the cold review of PR 63: 20,000 quotes)."""

    def __init__(self, latest_rows):
        cfg, fl, today = rival_context()
        self.by_code, self.by_group = {}, {}
        self.out_code, self.out_group = {}, {}          # part P1: the quotes never counted (rival_test "unsure"), with why
        for x in latest_rows:
            mk = mill_of(x)
            if not mk or x.get("price") is None:
                continue
            why = rival_why(x, cfg, fl, today)
            if why == "":
                t = rival_test(x, cfg, fl, today)
                e = (x, t[1] if t else "", mk, key(x), round(x["price"], 2), -calculator.id_order(x))
                if _coded(x):
                    self.out_code.setdefault(x.get("code"), []).append(e)
                if x.get("items_group"):
                    self.out_group.setdefault(x["items_group"], []).append(e)
                continue
            e = (x, why, mk, key(x), round(x["price"], 2), -calculator.id_order(x))
            if _coded(x):                                   # a quote with no code is no rival of another with none
                self.by_code.setdefault(x.get("code"), []).append(e)
            if x.get("items_group"):
                self.by_group.setdefault(x["items_group"], []).append(e)
        for d in (self.by_code, self.by_group, self.out_code, self.out_group):     # each list the cheapest first (then the latest added)
            for ls in d.values():
                ls.sort(key=lambda e: (e[4], e[5]))

    def not_counted(self, r, mine):
        """The other mills' quotes of r's code or Items group that rival_test never counts (unsure, not costed, a typing slip):
        [(row, why)], the cheapest first. Said apart, never used for a figure (part P1, 4 Dec 2026)."""
        seen, out = set(), []
        for e in sorted(list(self.out_code.get(r.get("code"), ())) + (list(self.out_group.get(r.get("items_group"), ())) if r.get("items_group") else []),
                        key=lambda e: (e[4], e[5])):
            if e[2] != mine and e[3] not in seen:
                seen.add(e[3])
                out.append((e[0], e[1]))
        return out

    def ranked(self, r, mine):
        """The other mills' quotes of r's code or Items group, each once, in walk-away order: the cheapest first, the same
        code before the group's at one price, then the latest added. A generator: a ladder reads only up to its first
        usable quote (the two sorted lists merged, not every quote of a large group sorted per fabric)."""
        import heapq
        code = r.get("code")
        lists = [((e[4], 0, e[5]), e) for e in self.by_code.get(code, ())]
        group = self.by_group.get(r.get("items_group"), ()) if r.get("items_group") else ()
        seen = set()
        for _, e in heapq.merge(lists, (((e[4], e[0].get("code") != code, e[5]), e) for e in group), key=lambda t: t[0]):
            if e[2] != mine and e[3] not in seen:
                seen.add(e[3])
                yield e

    def near(self, r, mine):
        """The other mills' quotes of r's code or Items group: [(row, None or why stale)], in walk-away order."""
        return [(e[0], e[1]) for e in self.ranked(r, mine)]


def ladder(r, rivals, brief_of):
    """The ladder of one quote (a fabric-list row): {opening, aim, walk_away, walk_from, words, capped} or {none: why}.
    `rivals`: a RivalIndex (or the latest rows, indexed here)."""
    out = {"key": key(r), "id": str(r["id"]), "code": r.get("code"), "mill_key": mill_of(r), "mill": r.get("supplier") or mill_of(r),
           "items_group": r.get("items_group"), "quote": r.get("price"), "should_delivered": r.get("should_delivered"),
           "quoted_on": r.get("added"), "metres": r.get("metres"), "band": r.get("band"), "sure": calculator.sure(r),
           "basis_label": r.get("basis_label") or "should-cost + freight"}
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
    idx = rivals if isinstance(rivals, RivalIndex) else RivalIndex(rivals)
    best, stale = None, []
    # a stale rival (older than the re-quote days, or flagged to re-quote) never sets the walk-away: said when it would have
    for e in idx.ranked(r, mine):
        if e[1] is None:
            best = e[0]
            break
        stale.append((e[0], e[1]))
    words, capped = [], []
    unsure = idx.not_counted(r, mine)
    n_mills = len({mill_of(x) for x, _ in unsure})
    apart = (f"; {len(unsure)} unsure {'quote' if len(unsure) == 1 else 'quotes'} from {n_mills} {'mill' if n_mills == 1 else 'mills'} "
             "below, not counted") if unsure else ""
    if best is None:
        walk0, src = aim0, {"kind": "usual range"}
        if unsure:
            # part P1: never "No other mill quotes this construction" while unsure quotes of it are there: how many, and below
            words.append(("No other mill has a sure, recent quote of this construction" if stale else "No other quote the tool is sure of")
                         + f"{apart} (the same code or its Items group): walk away above the top of the usual range against "
                         f"should-cost + freight, {_rs(aim0)}.")
        else:
            words.append(("No other mill has a sure, recent quote of this construction" if stale else "No other mill quotes this construction")
                         + " (the same code or its Items group): walk away above the top of the usual range against should-cost + freight, "
                         f"{_rs(aim0)}.")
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
            words.append(f"That is below the should-cost + freight, so the walk-away stops at it, {_rs(should)}.")
        if best.get("band") in ("Push", "Ask break-up, above range") and walk0 > aim0:
            # part P1 (4 Dec 2026): a rival itself priced above its own range is no fair price to walk away to
            walk0 = aim0
            src["over_range"] = True
            words.append(f"That quote is itself above the top of its own range against should-cost + freight (verdict {best.get('band')}), "
                         f"so the walk-away stops at the top of this fabric's range, {_rs(aim0)}.")
    cheaper = next(((x, why) for x, why in unsure if round(x["price"], 2) < (round(best["price"], 2) if best is not None else quote)), None)
    if cheaper is not None:
        x, why = cheaper
        src["cheaper_not_counted"] = {"mill": x.get("supplier") or mill_of(x), "code": x.get("code"), "key": key(x), "price": round(x["price"], 2),
                                      "quoted_on": x.get("added"), "why": why}
        src["cheaper_not_counted"]["words"] = f"Rival offers {_rs(x['price'])} (not counted: {why}): {x.get('supplier') or mill_of(x)}, {x.get('code')}."
        words.insert(0, src["cheaper_not_counted"]["words"])     # the screens show it once, above the ladder (negoRival), the rest after
    if unsure:
        src["not_counted"] = [{"mill": x.get("supplier") or mill_of(x), "code": x.get("code"), "key": key(x), "price": round(x["price"], 2), "why": why}
                              for x, why in unsure[:5]]
        src["not_counted_n"], src["not_counted_mills"] = len(unsure), n_mills
    if stale:
        src["left_out"] = [{"mill": x.get("supplier") or mill_of(x), "code": x.get("code"), "key": key(x), "price": round(x["price"], 2),
                            "quoted_on": x.get("added"), "why": why} for x, why in stale[:3]]
        words.append("Left out, as stale: " + "; ".join(f"{y['mill']}'s {y['code']} at {_rs(y['price'])} ({y['why']})" for y in src["left_out"]) + ".")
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


def ladders(mill=None, code=None, key_=None, viewer=None):
    """Every latest quote's ladder (or one mill's, one code's, one row's), the most rupees above the aim first: of the viewer's
    lines (H6), their walk-away from the viewer's own quotes of other mills."""
    if key_:
        from rules import rightcost
        rightcost.line_or_404(key_, viewer)          # another's line: not found (H9)
    rs = rows(viewer)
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
    idx = RivalIndex(lt)
    return [ladder(r, idx, bo) for r in pick]


def order(x):
    """The most rupees above the range first (Rs above its top x metres), then the most Rs a metre above it; no ladder last."""
    return (x.get("none") is not None, -(x.get("above_range_rs") or 0), -max(x.get("above_range") or 0, 0), str(x.get("code")), x.get("mill") or "")


def view(mill="", code="", key_="", viewer=None):
    """GET /api/walkaway: the ladders; with a key, that row's (any quote, latest or not)."""
    got = ladders(mill or None, code or None, key_ or None, viewer)
    if (key_ or code) and not got:
        raise common.Refused(404, "No quote of that fabric in Right cost")
    got.sort(key=order)
    with_ = [x for x in got if x.get("none") is None]
    return {"rows": got, "count": len(with_), "how": HOW}


HOW = ("Opening is the tool's counter (as far below the top of the range against should-cost as the quote is above it, never "
       "below the should-cost). Aim is the top of the range against should-cost: should-cost plus a fair margin. Walk-away is the "
       "best price another mill quotes for the same code or the same Items group, on the same footing (delivered, before GST, a "
       "metre), never below the should-cost; only a quote the tool is sure of, costed, not more than 30% below its own "
       "should-cost, and recent (not older than the re-quote days nor flagged to re-quote); with no such quote, the top of the "
       "usual range. None is above the mill's own quote.")
