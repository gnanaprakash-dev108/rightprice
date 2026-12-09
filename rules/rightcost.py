"""Right cost: every costing in one list, each with its verdict: every purchase of the last 12 months (part F1, GP's
decision of 1 Dec 2026: costed by the brain, rules/brain.py; before, the 1,696 fabrics of the first test) and the fabric
list (quotes, on today's rates). Right cost's own page shows the fabric list (part F2 rebuilds it); the purchases' rows
are read by the supplier pages, Purchases > Supplier, the Dashboard and a purchase's own page."""
import io
import hashlib
import json
import os
import re
import sys
import threading
import time
import traceback
import pandas as pd
from rules import common, costing, dashboard, dated, fabric_list, mills, quote_totals
import data_dated
import masters
import mill_sheet
import store
import yarn_seed


_costs_memo = {"key": None, "val": None, "ask": None}


def _pilot_choices(r, patterns, contents):
    """The choices behind one purchase-order costing, so it can be opened in Cost a fabric."""
    sel = {"Fabric code": r["Fabric code"], "Description": r["Description"], "Supplier": r["Supplier"], "Content": contents[0],
           "Route": r["Route"], "Weave": r["Weave"], "Finish": r["Finish"], "Warp yarn": r["Warp yarn"], "Weft yarn": r["Weft yarn"],
           "EPI": r["EPI"], "PPI": r["PPI"], "Finished width (in)": r["Finished width (in)"], "Order size": r["Order size"],
           "Rate card quantity": r["Rate card quantity"], "Quoted price (Rs/m)": r["PO price Rs/m"], "Order quantity (m)": r["PO metres"],
           "Pattern": r["PLM pattern"] if r["PLM pattern"] in patterns else "Solid"}
    if r["Route"] == "Yarn Dyed":
        sel.update({"Warp yarn dyeing": "Medium", "Weft yarn dyeing": "Medium", "Weft (yarn dyed)": r["Weft (yarn dyed)"] or "Dyed"})
    if r["Route"] == "Piece Dyed":
        sel["Piece shade"] = "Medium"
    if r["Print method"]:
        sel["Print method"] = r["Print method"]
    return {k: v for k, v in sel.items() if v not in (None, "")}


# the words of the negotiation brief, so a row reads the same in Right cost, the list and the pack
STANCE_BAND = {"push": "Push", "fair": "Fair", "below": "Below", "ask": "Ask break-up", "error": "Not costed"}


# The trust flag (UI review of 30 Nov 2026): a verdict the tool is unsure of is said on the row, not only on the detail
# page, and its rupees are ranked apart from the firm ones. Unsure: the brief's own reasons (placeholder rates, a fabric
# type the tool fits poorly or has too few purchases of, an order size outside the cost's band), a placeholder that could
# change the advice ("ask the mill first"), a quote far below should-cost, and two Fab group rules whose thresholds are
# settings (rules/app_settings.py; GP, 30 Nov 2026: "keep all as in setting"):
# - its Fab group always paid far more: the group's cheapest purchase in the last 12 months, on at least trust_group_orders
#   (3) separate orders, at least trust_group_far (1.5) times the should-cost (the costing is then more likely wrong than
#   every purchase);
# - few purchases behind a large gap (GP's choice "Over 30%, under 3 buys"): the price more than trust_gap_pct (30%) above
#   should-cost, and its Fab group with fewer than trust_gap_purchases (3) purchases in the last 12 months, so nothing but
#   the costing says the price is wrong (MU Ridgeway's 2/80s and 2/100s, +107% to +150%, on one or two purchases each).
NOT_RELIABLE = "Not reliable (data conflict)"
NO_TRUST = ("No price", "Not costed", "Working it out", NOT_RELIABLE)


def blends_row(ch, sh):
    """A blend's row fields (3 Dec 2026): its composition, each side's count as costed, and which fibres were costed on
    confirmed rates and which on rates not confirmed yet (blends.fibres_summary)."""
    unit = {"Lea (linen)": "lea", "Metric count (Nm)": "Nm", "Denier": "D", "Tex": "tex", "Worsted count (Nw)": "Nw"}
    side = lambda s: (f"{ch.get(s + ' count'):g}{unit.get(ch.get(s + ' count system'), 's')}" if ch.get(s + " count") is not None else None)
    fib = (sh or {}).get("fibres") or None
    return {"blend": ch["Blend"], "warp": side("Warp") or ch.get("Warp yarn"), "weft": side("Weft") or ch.get("Weft yarn"),
            "fibres": fib["text"] if fib else ch["Blend"], "fibres_confirmed": fib["confirmed"] if fib else [],
            "fibres_not_confirmed": fib["not_confirmed"] if fib else []}


def blend_unsure(r):
    """A row of a blend costed on rates not confirmed yet (a fibre or a fibre factor on a placeholder): in no sum of
    should-costs or gaps (the cold review of 3 Dec 2026). False for cotton."""
    return bool(r.get("blend")) and (bool(r.get("fibres_not_confirmed")) or bool(r.get("placeholders")))


def _why_short(w):
    w = str(w)
    if "placeholder rates" in w:
        return "rates not confirmed yet"          # a placeholder rate, in a buyer's words (recheck 2)
    if "too few purchases" in w:
        return "too few purchases of this fabric type"
    if "within 10%" in w:
        return "fits this fabric type poorly"
    if "order quantity" in w:
        return "order size outside the cost's band"
    return "unsure"


def _n(x):
    return f"{x:g}"


PRINT_WORD = re.compile(r"\bprint", re.I)


def printed_unpriced(r):
    """A cloth whose pattern or description says print but whose costing has no printing in it: not on the Printed
    route and no print method chosen (the second review of package B, 30 Nov 2026: MUFAB0002, Piece Dyed with
    Pattern Print, read Push and Firm at +48%). The costing is left as it is; only the trust flag says so."""
    if not (PRINT_WORD.search(str(r.get("pattern") or "")) or PRINT_WORD.search(str(r.get("description") or ""))):
        return False
    if r.get("route") == "Printed":
        return False
    method = str((r.get("choices") or {}).get("Print method") or "").strip()
    return method in ("", "Not selected", "None")


def pattern_clash(r):
    """The PLM pattern and the pattern the costing used, when they disagree: (costed, PLM) or None. A PLM pattern not on the
    rate master's list of patterns is costed as Solid (its weaving uplift), so a check or stripe with a print reads "Solid"
    beside a reason that names the print (the cold review of the print costing, 30 Nov 2026: MUFAB0001)."""
    if r.get("source") != "Purchase orders":
        return None
    plm, costed = str(r.get("pattern") or "").strip(), str(r.get("pattern_costed") or "").strip()
    if not plm or not costed or plm.lower() == costed.lower():
        return None
    return costed, plm


def trust(r, group=None, cfg=None):
    """Whether the tool is sure of a row's verdict: {"level": "firm" | "unsure", "label", "short": [...], "reasons": [...]},
    or None for a row with no verdict (no price, not costed, still being worked out). group: the row's Fab group's
    purchases in the last 12 months (fab_groups.prices_in_period), or None (none in the period, or no group).
    cfg: app_settings.values() (read once by the caller for many rows), or None to read them."""
    if r.get("band") in NO_TRUST or r.get("price") is None or r.get("should") is None:
        return None
    if cfg is None:
        from rules import app_settings
        cfg = app_settings.values()
    short, long_ = [], []
    for w in r.get("why_unsure") or []:
        short.append(_why_short(w))
        long_.append(str(w)[0].upper() + str(w)[1:])
    if r.get("band") == "Check quote":
        short.append("quote far below should-cost")
        long_.append("The price is more than 30% below should-cost: almost always a different cloth, a typing slip or a price per "
                     "something other than a metre")
    if r.get("ask_first"):
        short.append("an unconfirmed rate could change the advice")
        long_.append("A placeholder rate is used and the price is close to the edge of the range against should-cost: if the "
                     "placeholder were off by half the advice could change, so ask the mill for its charge first")
    if printed_unpriced(r):
        short.append("printed cloth costed without printing")
        why_not = (" Its route was chosen when it was costed (Cost a fabric or a mill sheet): choose Printed, or a print method, to "
                   "cost the printing." if r.get("source") == "Fabric list" else
                   " A purchase order is costed with printing only where its PLM pattern says print and its PLM route is Piece Dyed or "
                   "Yarn Dyed (decided on 30 Nov 2026); this one is not, or its costing has not been worked out again yet.")
        long_.append(f"Its pattern or description says print ({r.get('pattern') or 'see the description'}), but it is costed on the "
                     f"{r.get('route') or 'its'} route with no printing step (no Printed route, no print method): the should-cost leaves "
                     "the printing out, so the gap is no case for a lower price until the printing is costed." + why_not)
    note = str(r.get("route_note") or "")
    if note:            # costed on another route than its dye method says (its pattern says print): the data conflicts (recheck 2)
        short.append("the data conflicts: its dye route and its pattern disagree")
        long_.append(f"{note} The Fab library's dye method and pattern disagree, so its should-cost is not to be relied on: it stays out "
                     "of every firm figure until the Fab library is corrected")
    clash = pattern_clash(r)
    if clash:
        short.append(f"the fabric's pattern fields disagree ({clash[0]} vs {clash[1]})")
        long_.append(f"Its PLM pattern is {clash[1]}, which is not on the tool's list of patterns, so it is costed as {clash[0]} (the "
                     f"weaving rate's allowance for a {clash[0].lower()} pattern): the costing may miss what the pattern costs, so check it "
                     "before pushing")
    should = r["should"] + (r.get("freight") or 0.0)         # a price paid is set against should-cost + freight (GP, 1 Dec 2026)
    far, orders = cfg["trust_group_far"], cfg["trust_group_orders"]
    if group and group.get("orders", 0) >= orders and should and group["low"] >= far * should:
        short.append("its Fab group always paid far more")
        long_.append(f"Every one of the {group['purchases']} purchases of its Fab group {r.get('fab_group')} in the last 12 months was "
                     f"Rs {common._inr(group['low'])} to Rs {common._inr(group['high'])} a metre, at least {_n(far)} times this "
                     f"should-cost of Rs {common._inr(should)} (the setting: {_n(far)} times, on {orders} orders or more): "
                     "the costing is more likely wrong than every purchase")
    gap, few = r.get("gap_pct"), cfg["trust_gap_purchases"]
    bought = (group or {}).get("purchases", 0)
    if r.get("fab_group") and gap is not None and gap > cfg["trust_gap_pct"] and bought < few:
        short.append("few purchases behind a large gap")
        long_.append(f"The price is {gap:.1f}% above should-cost, but its Fab group {r.get('fab_group')} has only {bought} "
                     f"{'purchase' if bought == 1 else 'purchases'} in the last 12 months (the setting: more than "
                     f"{_n(cfg['trust_gap_pct'])}% above, on fewer than {few} purchases): nothing but the costing says the price is "
                     "wrong, so check the costing's specification before pushing")
    short = list(dict.fromkeys(short))
    if not short:
        out = {"level": "firm", "label": "Firm", "short": [], "reasons": []}
        n = len([p for p in str(r.get("placeholders") or "").split(",") if p.strip()])
        if n:
            # part P1 (4 Dec 2026): "Firm" beside "Placeholder rates used" says why it is still firm, in the Negotiation tab's
            # own words (the brief's caveat: so little of the price rests on the placeholder that it would not change the advice)
            out["note"] = f"{n} placeholder rate{'s' if n > 1 else ''}, does not change the advice"
            out["note_why"] = r.get("placeholder_why") or (
                f"A placeholder rate is used for {r.get('placeholders')}, but so little of the price rests on it that even if it were off "
                "by half the advice would not change (the Negotiation tab gives the figures).")
        return out
    return {"level": "unsure", "label": "Tool unsure: " + short[0] + (f" (+{len(short) - 1} more)" if len(short) > 1 else ""),
            "short": short, "reasons": long_}


def firm(r):
    """A row whose verdict the tool is sure of (its rupees count in the firm totals and the default ranking)."""
    return (r.get("trust") or {}).get("level") == "firm"


def costs():
    """Right cost (_costs), each kind's version read once for the whole answer (store.same_versions)."""
    with store.same_versions():
        return _costs()


def _costs():
    """Right cost: every fabric code bought in the last 12 months, as the brain costed it (rules/brain.py: on the yarn rates
    of its order month, worked out again in the background after every change of purchases, rates or settings), plus the
    rows of the fabric list, each with what the list page shows and the choices to open it in Create cost. Read-only."""
    m = common.get_masters()
    L = masters.lists(m)
    from rules import app_settings, brain, fab_groups      # the trust flag's thresholds (settings, GP 30 Nov 2026)
    cfg = app_settings.values()
    bkey, codes, costs_ = brain.held()
    busy = brain.busy()
    from rules import calculator as _calc               # part F2: the price basis (a setting) moves every gap
    memo = (common._state_key(), bkey, fab_groups.version(), fab_groups.default_period(), tuple(sorted(cfg.items())), busy, _calc.settings_key())
    if _costs_memo["key"] == memo:
        return _costs_memo["val"]
    out = po_rows(codes, costs_, m, L)
    listed = fabric_list.list_view({})["rows"]
    for i in listed:
        b, inp = i["brief"], i["inputs"] or {}
        st = None if b is None else ("Check quote" if b["implausible"] else STANCE_BAND[b["stance"]])
        out.append({
            "source": "Fabric list", "id": i["id"], "code": i["mill"].get("Fab Code") or inp.get("Fabric code") or "(no code)",
            "description": i["description"] or " ".join(str(i["mill"].get(c)) for c in ("Weave", "Variety") if i["mill"].get(c)),
            "supplier": i["supplier"] or "", "route": inp.get("Route"), "weave": inp.get("Weave"),
            "weave_group": m["Weaves"].set_index("Weave")["Weave group"].get(inp.get("Weave")) if inp.get("Weave") else None,
            "finish": inp.get("Finish"), "pattern": inp.get("Pattern"), "warp": inp.get("Warp yarn"), "weft": inp.get("Weft yarn"),
            "epi": inp.get("EPI"), "ppi": inp.get("PPI"), "width": inp.get("Finished width (in)"), "gsm": i.get("gsm"),
            "should": i["should_cost"], "per_kg": i.get("per_kg"), "price": inp.get("Quoted price (Rs/m)"),
            "gap": i["gap"], "gap_pct": None if i["gap_pct"] is None else i["gap_pct"] * 100, "metres": i["quantity"], "po_lines": None,
            "excess": i["at_stake"], "order_size": inp.get("Order size"), "qty_band": inp.get("Rate card quantity"),
            "placeholders": ", ".join(i["placeholders"]) or None, "held_back": None, "band": st or ("Not costed" if i["problems"] else "No price"),
            "range": None if b is None else [b["band"]["lo"] * 100, b["band"]["hi"] * 100], "buckets": None,
            "problems": i["problems"], "added": i["added"], "choices": inp, "why_unsure": None if b is None else b["weak"],
            "ask_first": bool(b and b.get("ask_first")),
            "rates": dated.today_rates()})
        # part F2 (rules/calculator.py): the brain's costing, the quote on GP's terms (delivered, ex-GST), the lane's freight,
        # the Items group, the upload it came in with
        calc = i.get("calc") or {}
        r = out[-1]
        if inp.get("Blend"):        # a blend quoted in the Calculator: its counts; unsure while a placeholder rate is used (blend_unsure)
            r.update(blends_row(inp, None))
        fl = calc.get("freight_line")
        r.update(price=calc.get("quote") if calc.get("quote") is not None else r["price"], quote_written=calc.get("quote_written"),
                 freight=calc.get("freight") or 0.0, freight_line=fl, freight_set=bool(calc.get("freight_set")), freight_how=calc.get("freight_how"),
                 items_group=calc.get("items_group"), items_group_name=calc.get("group_name"), group_how=calc.get("group_how"),
                 fab_group=calc.get("items_group"), fab_group_name=calc.get("group_name"),
                 upload=calc.get("upload"), upload_id=calc.get("upload_id"), upload_kind=calc.get("upload_kind"), terms=calc.get("terms"),
                 terms_words=calc.get("terms_words"), calc_notes=calc.get("notes") or [], costed_on=calc.get("source"), plant=calc.get("plant"),
                 buckets=calc.get("buckets"), should_delivered=calc.get("should_delivered"),
                 c2fo=calc.get("c2fo"), c2fo_how=calc.get("c2fo_how"), ex_mill=calc.get("ex_mill"), basis=calc.get("basis"),
                 sheet_info=calc.get("sheet_info"), info=calc.get("info") or {},
                 # what the should-cost was costed on (the brain's choices and order month for a code it holds): What-if and
                 # Mills cost exactly these again (the calculation review of 3 Dec 2026)
                 cost_choices=calc.get("cost_choices"), cost_month=calc.get("month"),
                 # IA v3 F5: the rates its should-cost is on ("Mill A's card" or "Standard rates") and the mill that chose them
                 rates_card=calc.get("rates_card") or masters.STANDARD_RATES, rates_mill=calc.get("rates_mill") or r["supplier"])
        if r["should"] is not None and r["price"] is not None and r["gap"] is not None:
            r["excess"] = None if not r["metres"] else round(r["gap"] * r["metres"], 2)
        # part P1 (4 Dec 2026): the brief's own top of the range and opening (on should-cost + freight), the one pair the card,
        # the Item tab, the brief, the ladder and the meeting sheet use; a firm verdict with a placeholder rate says why
        b_ = i.get("brief") or {}
        r.update(top_of_range=b_.get("settle_up_to"), open_at=b_.get("open_at"),
                 placeholder_why=next((c for c in (b_.get("caveats") or []) if c.startswith("A placeholder rate is used")), None))
        if calc.get("not_reliable"):
            # the brain's data conflict (recheck 4): no should-cost, gap or verdict leaves the server for it, in any table,
            # draft or Excel; what it is and why, said instead
            r.update(should=None, per_kg=None, gap=None, gap_pct=None, excess=None, range=None, freight=0.0, freight_line=None,
                     buckets=None, should_delivered=None, band=NOT_RELIABLE, why_unsure=None, ask_first=False,
                     worked_out_again=calc["not_reliable"], route_note=calc["not_reliable"])
    # an unsure verdict on a price above the top of its usual range is still money above should-cost:
    # it is marked "Ask break-up, above range" so it is not lost among the unsure rows
    for r in out:
        if r["band"] == "Ask break-up" and r.get("range") and r.get("gap_pct") is not None and r["gap_pct"] > r["range"][1]:
            r["band"] = "Ask break-up, above range"
    mills._learn_mill_names({r["supplier"] for r in out})
    for r in out:
        r["mill"] = mills.mill_key(r["supplier"])
        for o in r.get("outliers") or []:  # each ZLOI line's own mill (the Suppliers tab names those, not the row's supplier)
            o["mill_key"] = mills.mill_key(o["mill"])
    one_name(out)
    # the same order twice in the fabric list (as the negotiation pack decides it): the same mill's, never another mill's
    # quote of the same code and metres (an RFQ to two mills is two quotes, each its own; F2.5 cold review, 4 Dec 2026)
    # the newest is the one rule every figure uses (calculator.id_order: the highest numeric id; at one id the row listed
    # first); a row with no mill is no repeat of another (the cold review of PR 68)
    from rules.calculator import id_order
    pairs = list(zip([x for x in out if x["source"] == "Fabric list"], listed))
    rank = {id(r): (id_order(r), -n) for n, (r, _) in enumerate(pairs)}
    keys_of = {id(r): mills.order_keys(r["mill"], r["code"], r["metres"], i["mill"] if i["from_mill"] else None) if r.get("mill") else []
               for r, i in pairs}
    newest = {}
    for r, _ in pairs:
        for k in keys_of[id(r)]:
            if k not in newest or rank[id(r)] > rank[id(newest[k])]:
                newest[k] = r
    for r, i in pairs:
        newer = next((newest[k] for k in keys_of[id(r)] if newest[k] is not r and rank[id(newest[k])] > rank[id(r)]), None)
        r["duplicate_of"] = newer["code"] if newer is not None else None
        r["replaced_by"] = newer
        if r["metres"] is None:
            q = mill_sheet._num(i["mill"].get("Total order qnty")) if i["mill"] else None
            r["metres"] = q if q and q > 0 else None
    replaced(out)
    for r in out:           # stage 5: which rates each costing is on, in a few words, for the list and the spreadsheet
        r["rates_of"] = "Working it out" if r["band"] == "Working it out" else dated.rates_label(r.get("rates"))
    groups = fab_groups.by_code()
    for r in out:           # stage 2: the purchase-order fabric's Fab group, from the purchase history
        if r["source"] == "Purchase orders":
            g = groups.get(str(r["code"])) or {}
            r["fab_group"], r["fab_group_name"] = g.get("code"), g.get("name") or g.get("why")
    paid = fab_groups.prices_in_period()
    for r in out:           # is the tool sure of the verdict? (the row's badge; unsure rows are ranked apart)
        if r["source"] == "Fabric list":     # part F2: a quote's Items group is shown, but its trust is judged as before (no group)
            r["trust"] = trust(dict(r, fab_group=None), None, cfg)
        else:
            r["trust"] = trust(r, paid.get(r.get("fab_group")) if r.get("fab_group") else None, cfg)
        basis_of(r)
        r["tally"] = quote_totals.tally(r)      # part P1: where the row stands in the totals (the list's filter "In the totals")
        if r["source"] == "Fabric list":         # part P1: its Rs above the top of the range, as every total counts it
            r["above_range_rs"] = round(quote_totals.above_range_rs(r)) or None
    val = {"rows": out, "ready": not busy, "updating": busy,
           "counts": {"Purchase orders": sum(1 for r in out if r["source"] == "Purchase orders"),
                      "Fabric list": sum(1 for r in out if r["source"] == "Fabric list")}}
    _costs_memo.update(key=memo, val=val)
    return val


def one_name(rows):
    """One name per mill (part P1, 4 Dec 2026): a quote's mill is shown by the name its purchases have (the purchase side's
    spelling), else the spelling its quotes use most, with no SAP vendor number and no runs of spaces (mills.display_name).
    The row's own spelling stays in `supplier_written`; `mill` (the key) is unchanged."""
    names = {}
    for r in rows:
        if r.get("mill") and r.get("supplier"):
            n = mills.display_name(r["supplier"])
            e = names.setdefault(r["mill"], {}).setdefault(n, [False, 0, len(n)])
            e[0] = e[0] or r["source"] == "Purchase orders"
            e[1] += 1
    # the purchase side's spelling first, then the one used most, then the longest (a name cut at 24 characters loses)
    best = {mk: max(e.items(), key=lambda kv: (kv[1], kv[0]))[0] for mk, e in names.items()}
    for r in rows:
        if r["source"] == "Fabric list" and r.get("supplier"):
            r["supplier_written"] = r["supplier"]
            r["supplier"] = best.get(r.get("mill")) or mills.display_name(r["supplier"])


def replaced(rows):
    """Older quotes (part P1, 4 Dec 2026): a quote with a newer one of the same mill and code (by numeric id, as every figure
    takes a mill's latest), or a repeat of a newer row of the same mill (duplicate_of), is in no total. Each such row carries
    `replaced_by` (the newer row's key, code, price and day) and `replaced_words`: "Older quote, replaced by Rs X on <date>"."""
    from rules.calculator import id_order as num          # the one "newest" rule (the duplicate loop above uses it too)
    latest = {}
    for r in rows:
        # a row with no code, or no mill, is a quote of its own: two quotes with no mill are never one mill's (PR 68's review)
        if r["source"] != "Fabric list" or r.get("code") in (None, "", "(no code)") or not r.get("mill"):
            continue
        k = (r["mill"], r["code"])
        if k not in latest or num(r) > num(latest[k]):
            latest[k] = r
    for r in rows:
        if r["source"] != "Fabric list":
            continue
        new = r.get("replaced_by")
        if new is None and r.get("code") not in (None, "", "(no code)") and r.get("mill"):
            x = latest.get((r["mill"], r["code"]))
            new = x if x is not None and x is not r else None
        if new is None:
            r["replaced_by"], r["replaced_words"] = None, None
            continue
        r["replaced_by"] = {"key": f"Fabric list|{new['id']}", "code": new.get("code"), "price": new.get("price"), "added": new.get("added")}
        on = f" on {common._day(str(new.get('added'))[:10])}" if new.get("added") else ""
        price = f"Rs {common._inr(new['price'])}" if new.get("price") is not None else "a newer quote"
        r["replaced_words"] = f"Older quote, replaced by {price}{on}" + (f" ({new.get('code')})" if new.get("code") != r.get("code") else "")


def basis_of(r):
    """What a row's gap is against (part P1, 4 Dec 2026), the one basis of a fabric on every screen and export: the
    should-cost plus freight (a price paid and a quote on GP's terms both include freight and leave GST out), labelled.
    Sets should_delivered (for a purchase too) and basis_label ("should-cost + freight" or, with no freight, "should-cost")."""
    if r.get("should") is None:
        r["should_delivered"], r["basis_label"] = None, None
        return
    fr = r.get("freight") or 0.0
    if r.get("should_delivered") is None:
        r["should_delivered"] = round(r["should"] + fr, 2)
    r["basis_label"] = "should-cost + freight" if fr else "should-cost"


def key_of(r):
    """A row's key, as the pages write it (web/shell-base.js keyOf): its source and its id or code."""
    return f"{r['source']}|{r.get('id') or r['code']}"


def costs_view(source=None, key=None):
    """/api/costs. Right cost's own page reads the fabric list (part F1: the purchases are read on Purchases and the
    supplier pages; part F2 rebuilds this page); source "*": every row; "Purchase orders": the purchases; key: one row
    (a purchase's own page, #item/Purchase orders|<code>)."""
    d = costs()
    if key:
        rows = [r for r in d["rows"] if key_of(r) == key]
    elif source in ("*", "all"):
        rows = d["rows"]
    else:
        rows = [r for r in d["rows"] if r["source"] == (source or "Fabric list")]
        if not source:          # Right cost's own list: a quote's detail the page never reads stays on the server (part F2)
            rows = [{k: v for k, v in r.items() if k not in LIST_DETAIL and not (k == "group_how" and r.get("items_group"))} for r in rows]
    return dict(d, rows=rows)


# part F2: what a Calculator row carries for the server's own use (the desk, the drafts, the Excel files, the checks) and
# the page never reads; left out of Right cost's list so 6,000 quotes stay as quick to draw as before (the cold review's
# check). source "*" and key keep them.
# The cost lines (buckets) too: a fabric's Costing tab asks for its one row (/api/costs?key=...), which has them.
LIST_DETAIL = ("terms", "terms_words", "info", "upload_kind", "calc_notes", "c2fo_how", "freight_how", "items_group_name", "cost_choices", "cost_month",
               "buckets")


def po_rows(codes, costs_, m, L):
    """The purchases' rows, from the brain's costings (rules/brain.py): each fabric code bought in the last 12 months with
    its price paid (the value of its lines that count over their metres), its should-cost on the yarn rates of its order
    month, and the verdict worked out with them."""
    from rules import brain
    group_of = dict(zip(m["Weaves"]["Weave"], m["Weaves"]["Weave group"]))
    pm_rate = m["Print_Methods"].set_index("Print method")["Rs per metre"]

    def print_line(ch):
        """A print method's charge per metre, for the Costing tab's own "Printing (Rotary)" line (the cold review of 9aa559a)."""
        meth = (ch or {}).get("Print method")
        if not meth or meth == L["Print method"][0] or meth not in pm_rate.index:
            return None
        return {"label": f"Printing ({meth})", "amount": float(pm_rate[meth])}
    zl = brain.zloi()
    from rules import app_settings      # GP, 1 Dec 2026: a price paid includes freight: set against should-cost + its lanes' freight
    out = []
    for code, x in codes.items():
        cs = costs_.get(x["basis"]) if x["basis"] else None
        sh, ch, ext = (cs or {}).get("shown"), (cs or {}).get("choices") or {}, x["extra"] or {}
        sup = brain.mill_name(x["supplier"])
        price, metres = x["price"], x["metres"]
        sel = None
        if ch:
            sel = dict(ch, **{"Fabric code": code, "Description": x["description"], "Supplier": x["supplier"] or sup})
            if metres:
                sel["Order quantity (m)"] = metres
            if price is not None:
                sel["Quoted price (Rs/m)"] = price
        spec = ext.get("spec_columns") or {}
        pick = lambda k, sk=None: ch.get(k) if ch else spec.get(sk or k)
        om = ext.get("om")
        r = {"source": "Purchase orders", "code": code, "description": x["description"], "supplier": sup,
             "route": pick("Route"), "weave": pick("Weave"), "weave_group": group_of.get(ch.get("Weave")) if ch else spec.get("Weave group"),
             "finish": pick("Finish"), "pattern": ext.get("plm_pattern") or ch.get("Pattern"),
             "warp": pick("Warp yarn"), "weft": pick("Weft yarn"), "epi": pick("EPI"), "ppi": pick("PPI"),
             "width": pick("Finished width (in)"), "gsm": sh["gsm"] if sh else None, "should": sh["should"] if sh else None,
             "per_kg": sh["per_kg"] if sh else None, "price": price, "gap": None, "gap_pct": None, "metres": metres or None,
             "po_lines": x["po_lines"], "excess": None, "order_size": ch.get("Order size"), "qty_band": ch.get("Rate card quantity"),
             "placeholders": (", ".join(sh["placeholders"]) or None) if sh else None, "held_back": None, "band": None,
             "range": None, "buckets": {b: (sh["buckets"].get(b) if sh else None) for b in dashboard.BUCKETS},
             "choices": sel, "outliers": zl.get(code, []), "worked_out_again": None,
             # GP, 30 Nov 2026: a print pattern on a Piece Dyed or Yarn Dyed fabric is costed with printing; why, on the row
             "route_note": ext.get("route_note"), "pattern_costed": ch.get("Pattern"), "print_line": print_line(ch),
             "rates": dated.po_rates(code, {code: om} if om else {}, {"rates_of": sh.get("rates_of")} if sh and om else {}),
             "why_unsure": None, "ask_first": False,
             # IA v3 F5 (GP's answer 26): the card its lines were costed on, or each mill's share when its mills are on different cards
             "rates_card": (ext.get("card") or {}).get("label") or masters.STANDARD_RATES, "rates_mill": x["supplier"] or sup,
             "by_mill": (sh or {}).get("mills")}
        if ch.get("Blend"):         # a blend (blends.py): its counts as costed, and which fibres are on confirmed rates
            r.update(blends_row(ch, sh))
        fk = ext.get("freight_kg")          # a rate of 0 is a rate (that lane's freight is nothing), not "not set"
        fl = app_settings.freight_line((sh.get("kg_per_m") or 0.0) if sh else None, fk, ext.get("freight_from"))
        r["freight"], r["freight_line"], r["freight_set"] = (fl["amount"] if fl else 0.0), fl, fk is not None
        if sh is not None and price is not None:
            delivered = round(sh["should"] + r["freight"], 2)
            gap = round(price - delivered, 2)
            r.update(gap=gap, gap_pct=round((price / delivered - 1) * 100, 1) if delivered else None,
                     excess=None if not metres else gap * metres)
        v = x["verdict"]
        if price is None:
            r["band"] = "No price"
        elif sh is None:
            why = x["problems"] or ([f"not costed on today's rates: {cs['error']}"] if cs and cs.get("error") else ["not costed"])
            r["band"], r["worked_out_again"] = "Not costed", "not costed now: " + "; ".join(why)
        elif v and "stance" in v:
            r["band"] = "Check quote" if v.get("implausible") else STANCE_BAND[v["stance"]]
            r["why_unsure"] = v.get("weak")
            r["ask_first"] = bool(v.get("ask_first"))
            if "lo" in v:
                r["range"] = [v["lo"], v["hi"]]
        else:
            r["band"] = "Working it out"
        if r["route_note"] and sh is not None:
            # costed on another route than its dye method (its pattern says print): no should-cost or gap leaves the server for
            # it, to any page, download or tool (recheck 4); what it is and why, said instead
            r.update(should=None, per_kg=None, gap=None, gap_pct=None, excess=None, range=None, freight=0.0, freight_line=None,
                     buckets={b: None for b in r["buckets"]}, band=NOT_RELIABLE, why_unsure=None, ask_first=False,
                     worked_out_again=NOT_RELIABLE + ": " + r["route_note"])
        out.append(r)
    return out


def costs_download(payload: dict = None):
    """The Right cost rows asked for (codes), or all of one source, as Excel. Part F3 (GP, 4 Dec 2026): `shown`, the list as
    the page shows it (its headings and rows, every row the search and filters keep, in its order; rules/table_tool.py
    shown_file), as CSV or Excel."""
    payload = payload or {}
    if "shown" in payload:
        from rules import table_tool
        return table_tool.shown_file(payload["shown"], "RightCost")
    rows = [dict(r) for r in costs()["rows"]]
    src, order, extra = payload.get("source"), payload.get("keys") or [], payload.get("extra") or {}
    key = lambda r: f"{r['source']}|{r.get('id') or r['code']}"
    if "keys" in payload:           # the rows asked for, in the order the page shows them (none asked: none, not every purchase)
        at = {key(r): r for r in rows}
        pick = [at[k] for k in order if k in at]
    else:
        pick = [r for r in rows if not src or r["source"] == src]
    for r in pick:
        e = extra.get(key(r)) or {}
        r["status"], r["remarks"] = e.get("status"), e.get("remarks")
        r["trust_label"] = "; ".join([r["trust"]["label"]] + r["trust"]["reasons"]) if r.get("trust") else None
    cols = [("source", "Source"), ("code", "Fabric code"), ("description", "Description"), ("supplier", "Supplier"), ("fab_group", "Fab group"), ("route", "Route"),
            ("weave", "Weave"), ("finish", "Finish"), ("warp", "Warp yarn"), ("weft", "Weft yarn"), ("epi", "EPI"), ("ppi", "PPI"),
            ("width", "Finished width (in)"), ("should", "Should-cost Rs/m"), ("freight", "Freight Rs/m"),
            ("should_delivered", "Should-cost + freight Rs/m (the basis)"), ("price", "Price paid (purchase orders) or quoted (fabric list) Rs/m, delivered, before GST"),
            ("gap", "Above should-cost + freight Rs/m"), ("gap_pct", "Above should-cost + freight %"), ("metres", "Metres"),
            ("excess", "Above should-cost + freight Rs (gap x metres; minus = below)"), ("band", "Verdict: against the range on should-cost + freight"),
            ("above_range_rs", "Rs above the top of the range (quotes)"), ("replaced_words", "Older quote (in no total)"), ("tally", "In the totals"),
            ("placeholders", "Placeholder rates used"), ("trust_label", "Is the tool sure"), ("rates_of", "Rates of"), ("status", "Status"), ("remarks", "Remarks")]
    df = pd.DataFrame([{h: r.get(k) for k, h in cols} for r in pick], columns=[h for _, h in cols])
    # part P2 (gap study row 11): beside the rows, each fabric's cost lines and the rate card they used, written by part F2's
    # writer that takes no text for a formula (rules/calculator.py excel_bytes)
    from rules import calculator, fabric_detail
    return common.Download(calculator.excel_bytes({"Right cost": df, **fabric_detail.workbook_sheets(pick)}), "RightCost.xlsx")
