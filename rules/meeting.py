"""Part F2.5, the meeting sheet (GP, 4 Dec 2026): one printable page per mill, to take into the meeting.

Each of the mill's fabrics (its latest quote of each code, as every figure in Right cost), the most rupees above the range
first: the quote, the should-cost (delivered, before GST, a metre: what the quote is set against), the gap, the counter
ladder (opening, aim, walk-away: rules/walkaway.py), the asks (the cost lines to question: where the mill's own break-up is
above ours, line by line; without one, our largest lines, to ask for theirs), and a blank for the price agreed.

After the meeting the agreed prices are typed back on the page and kept (agreed()): each is an "Agreed" step in the
negotiation tracker (with the mill's quote as its first step when the tracker has none, so what was won is counted), and a
line in the Negotiation desk's history of the fabric's row (its Items group and the mill), whose step moves to Confirm. All
in one transaction, with the change record; refused (409) when the desk row or the tracker changed since the sheet was read,
as the desk's own changes are (desk.STALE). Marking a desk row Agreed (into Plan purchases) stays an admin's.

Sure and unsure rupees are added apart, never into one figure; a fabric whose should-cost is not to be relied on is listed
with no figures."""
import datetime as dt
import hashlib
import json

import data_calculator as dc
import data_yarn_claim as dy
import masters
import store
from foundation import clock
from rules import calculator, common, desk, mills, quote_totals, walkaway, yarn_claim as yc

ASK_TOP = 3                 # without the mill's break-up: our largest cost lines, to ask for theirs
calculator.AUDIT_ENTITIES.setdefault("negotiation_step", "Negotiation tracker steps (the agreed price typed back from the meeting sheet)")


def _mill_key(mill):
    return mills.mill_key(str(mill or "")) or str(mill or "")


def _asks(r, saved, m):
    """The cost lines to question on one quote: [{line, ours, theirs, more, words}] and where they come from."""
    if walkaway.left_out(r) or not r.get("choices") or r.get("should") is None:
        return [], None
    try:
        res = masters.cost(dict(r["choices"]), m)          # as the mill's break-up is typed against it (whatif.breakup_view)
    except Exception:
        return [], None
    lines = yc.breakup_lines(res)
    if saved:
        gap = yc.breakup_gap(lines, saved["lines"])["lines"]
        over = sorted((x for x in gap if x.get("gap") is not None and x["gap"] > 0.005), key=lambda x: -x["gap"])
        return ([{"line": x["name"], "ours": round(x["should"], 2), "theirs": round(x["mill"], 2), "more": round(x["gap"], 2),
                  "words": f"{x['name']}: theirs Rs {common._inr(x['mill'])} a metre, ours Rs {common._inr(x['should'])} (Rs {common._inr(x['gap'])} more). "
                           "Ask how they get it."} for x in over],
                f"their break-up of {clock.day(saved.get('at') or '')}")
    top = sorted(lines, key=lambda x: -x["should"])[:ASK_TOP]
    return ([{"line": x["name"], "ours": round(x["should"], 2), "theirs": None, "more": None,
              "words": f"{x['name']}: ours is Rs {common._inr(x['should'])} a metre. Ask for theirs."} for x in top],
            "our largest cost lines (no break-up of theirs is kept)")


NO_TRACKER = ("this quote repeats an order of the same mill that is no longer in Right cost, so there is no row of this mill "
              "to record its negotiation on: record it on the fabric's own page")


def _tracker_key(r, rows_):
    """Where a quote's negotiation is recorded: its own row, or for a row that repeats an order of the same mill already on
    the list (duplicate_of), the row it repeats (the tracker refuses a step on the repeat: it would be counted twice).
    Never another mill's row (F2.5 cold review, 4 Dec 2026): with no row of the same mill, None, refused when written."""
    if not r.get("duplicate_of"):
        return walkaway.key(r)
    same = [x for x in rows_ if x.get("code") == r.get("duplicate_of") and not x.get("duplicate_of")
            and walkaway.mill_of(x) == walkaway.mill_of(r)]
    return walkaway.key(max(same, key=calculator.id_order)) if same else None


def _stamp(c, desk_ids, tracker_keys):
    """The sheet's fingerprint: its desk rows' stamps, and every step of each fabric's negotiation (its id, and whether it
    was removed): one step removed and another added changes it, as a count of steps would not."""
    want = set(desk_ids)
    rows = {d["id"]: desk.stamp(d) for d in dc.desk(c) if d["id"] in want}
    keys = sorted({k for k in tracker_keys if k})
    steps = [list(x) for x in c.all("SELECT negotiation_key, id, step_id, removed_at FROM negotiation_step WHERE negotiation_key = ANY(%s) "
                                    "ORDER BY negotiation_key, id", (keys,))] if keys else []
    raw = json.dumps([sorted(rows.items()), keys, steps], default=str)
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def _pre(mill, viewer=None):
    """What the sheet rests on that is not the desk or the tracker (Right cost's rows, the ladders, the settings), read before
    the sheet's transaction opens (a transaction is never opened inside another). viewer (H6): the person's own lines; the
    desk rows shown beside them only those the person sees (H10)."""
    from rules import rightcost
    viewer = rightcost.viewer_now() if viewer is None else viewer
    mk = _mill_key(mill)
    if not mk:
        raise common.Refused(400, "Choose the mill")
    rows_ = walkaway.rows(viewer)
    lt = walkaway.latest(rows_)
    mine = [r for r in lt if walkaway.mill_of(r) == mk]
    if not mine:
        raise common.Refused(404, "No quote of that mill in Right cost")
    bo, idx = walkaway.briefs(), walkaway.RivalIndex(lt)
    from rules import mill_cards
    # the mill's own card when it has one (IA v3 F5): the break-up's lines are on the rates its should-cost is on
    return {"mk": mk, "rows": rows_, "mine": mine, "ladders": [walkaway.ladder(r, idx, bo) for r in mine], "m": mill_cards.masters_for(mill),
            "basis": calculator.basis(), "viewer": viewer, "owners": None if viewer.all else desk.live_owners()}


def _sheet(mill, c=None, pre=None):
    """The sheet's figures; `c`: the transaction to read the desk, the tracker and the break-ups in (sheet() reads the stamp in
    the same one, a snapshot: REPEATABLE READ)."""
    pre = pre or _pre(mill)
    if c is None:
        with store.get().tx() as c_:
            return _sheet(mill, c_, pre)
    mk, rows_, m = pre["mk"], pre["rows"], pre["m"]
    saved = {}
    for b in dy.breakups(c):
        saved[b["row_key"]] = b                             # the latest of each row (in id order)
    desks = {(d["items_group"], d["mill_key"]): d for d in dc.desk(c) if d["mill_key"] == mk
             and (pre["owners"] is None or desk.sees(pre["viewer"], d, pre["owners"]))}
    negos = store.get()._negos(c)
    out = []
    for r, lad in zip(pre["mine"], pre["ladders"]):
        # part P1: a row's Rs above the top of the range is quote_totals' (the cards', the Mills tab's and Home's one rule), so
        # the sheet's sums are the sums of its rows; a blend on rates not confirmed yet, or a quote inside its range: none
        t_ = quote_totals.tally(r)
        lad = dict(lad, above_range_rs=round(quote_totals.above_range_rs(r)) or None if t_ in (quote_totals.ABOVE_SURE, quote_totals.ABOVE_UNSURE) else None,
                   in_totals=t_)
        asks, ask_from = _asks(r, saved.get(walkaway.key(r)), m)
        d = desks.get((r.get("items_group"), mk))
        tk = _tracker_key(r, rows_)
        ev = (negos.get(tk) or {}).get("events") or []
        agreed = next((e for e in reversed(sorted(ev, key=lambda e: (e["date"], e.get("at", "")))) if e["kind"] == "Agreed"), None)
        out.append(dict(lad, description=r.get("description"), gap=None if lad.get("should_delivered") is None else r.get("gap"),
                        gap_pct=None if lad.get("should_delivered") is None else r.get("gap_pct"), asks=asks, asks_from=ask_from,
                        desk_id=d["id"] if d else None, desk_step=d["step"] if d else None, desk_status=d["status"] if d else None,
                        tracker_key=tk, no_tracker=None if tk else NO_TRACKER, steps=len(ev), agreed=agreed["price"] if agreed else None, agreed_on=agreed["date"] if agreed else None,
                        left_out=walkaway.left_out(r), quote_written=r.get("quote_written"), terms_words=r.get("terms_words"),
                        shared_by=r.get("shared_by")))        # shared to look at (GP, 17 Dec 2026): no agreed price typed on it
    out.sort(key=walkaway.order)
    # part P1: "Rs X on N fabrics" adds up on the sheet: X the sum of the rows' Rs above the top of the range, N the rows that
    # add to it; the quotes above the range with no metres (Rs 0) are said apart
    above = {w: [x for x in out if x["in_totals"] == w] for w in (quote_totals.ABOVE_SURE, quote_totals.ABOVE_UNSURE)}
    sure, unsure = ([x for x in above[w] if x["above_range_rs"]] for w in (quote_totals.ABOVE_SURE, quote_totals.ABOVE_UNSURE))
    name = sorted({x["mill"] for x in out}, key=lambda n: (-sum(1 for x in out if x["mill"] == n), -len(n)))[0]
    return {"mill_key": mk, "mill": name, "rows": out, "fabrics": len(out),
            "above_range_sure": sum(x["above_range_rs"] for x in sure), "above_range_unsure": sum(x["above_range_rs"] for x in unsure),
            "sure_fabrics": len(sure), "unsure_fabrics": len(unsure),
            "sure_no_metres": len(above[quote_totals.ABOVE_SURE]) - len(sure), "unsure_no_metres": len(above[quote_totals.ABOVE_UNSURE]) - len(unsure),
            "no_figures": [{"code": x["code"], "why": x["none"]} for x in out if x.get("none") is not None],
            "desk_ids": sorted({x["desk_id"] for x in out if x["desk_id"]}), "tracker_keys": sorted({x["tracker_key"] for x in out if x["tracker_key"]}),
            "basis": pre["basis"], "how": walkaway.HOW, "today": clock.today_iso(),
            "rates_card": getattr(m, "card_label", masters.STANDARD_RATES)}         # IA v3 F5: the rates its break-up lines are on


def sheet(mill, viewer=None):
    """GET /api/meeting?mill=: the mill's sheet, with its stamp (sent back with the agreed prices): the desk, the tracker and
    the stamp read in one transaction."""
    pre = _pre(mill, viewer)
    with store.get().tx() as c:
        s = _sheet(mill, c, pre)
        s["stamp"] = _stamp(c, s["desk_ids"], s["tracker_keys"])
    return s



def mills_view(viewer=None):
    """The mills with a quote in Right cost (the viewer's lines), for the sheet's chooser: {mill_key, mill, fabrics}."""
    lt = walkaway.latest(viewer=viewer)
    by = {}
    for r in lt:
        k = walkaway.mill_of(r)
        if k:
            b = by.setdefault(k, {"mill_key": k, "names": {}, "fabrics": 0})
            b["fabrics"] += 1
            n = r.get("supplier") or k
            b["names"][n] = b["names"].get(n, 0) + 1
    out = [{"mill_key": k, "mill": sorted(b["names"].items(), key=lambda kv: (-kv[1], -len(kv[0])))[0][0], "fabrics": b["fabrics"]} for k, b in by.items()]
    return sorted(out, key=lambda x: x["mill"].lower())


# ------------------------------------------------------------------ the agreed prices typed back
STALE = ("Someone changed this mill's Negotiation desk rows or recorded a negotiation step since this sheet was read: reload "
         "the sheet to see their change, then type the agreed prices again. Nothing was changed.")


def _date(v):
    try:
        day_ = dt.date.fromisoformat(str(v or clock.today_iso())[:10])
    except ValueError:
        raise common.Refused(400, "The meeting's date is not a date")
    if day_ > clock.today_india():
        raise common.Refused(400, "The meeting's date is in the future")
    if day_ < clock.today_india() - dt.timedelta(days=730):
        raise common.Refused(400, f"The meeting's date is {common._day(day_.isoformat())}, more than two years ago: check the year")
    return day_.isoformat()


def agreed(payload, who="", viewer=None):
    """POST /api/meeting/agreed {mill, stamp, date?, prices: {row key: Rs a metre}, note?}: the prices agreed in the meeting,
    each an Agreed step in the tracker and a line on the desk row's history, in one transaction (see the module's words)."""
    from rules import whatif
    p = payload if isinstance(payload, dict) else {}
    prices = p.get("prices")
    if not p.get("mill") or not isinstance(prices, dict):
        raise common.Refused(400, "Give the mill and the agreed prices (Rs a metre, by fabric)")
    if not p.get("stamp"):
        raise common.Refused(400, "The sheet's stamp is missing: reload the sheet, then type the agreed prices")
    day_ = _date(p.get("date"))
    note = str(p.get("note") or "").strip()[:300]
    at = clock.stamp()
    st = store.get()
    with desk._sync_lock:                       # the figures read under the desk's lock: no sync between them and the write
        s = _sheet(p["mill"], pre=_pre(p["mill"], viewer))       # the person's own lines only: another's key is not on it
        by = {x["key"]: x for x in s["rows"]}
        clean = {}
        for k, v in prices.items():
            x = by.get(str(k))
            if x is None:
                raise common.Refused(400, f"{str(k)[:60]} is not a fabric on {s['mill']}'s sheet: reload the sheet")
            n = whatif.positive(v, f"The agreed price of {x['code']}")
            if n is None:
                continue
            if not x.get("tracker_key"):
                raise common.Refused(400, f"The agreed price of {x['code']} cannot be kept from the meeting sheet: {NO_TRACKER}")
            if round(n, 2) < 1 or n > 50000:
                raise common.Refused(400, f"The agreed price of {x['code']} is Rs a metre, between Rs 1 and Rs 50,000: check what was typed")
            clean[x["key"]] = round(n, 2)
        if not clean:
            raise common.Refused(400, "Type at least one agreed price, Rs a metre")
        # a line shared with the person to look at (GP, 17 Dec 2026) is not theirs to agree: refused (403, SHARED_WORDS), as is
        # a row whose tracker is kept on a line they do not own (a repeat's tracker_key points at the row it repeats)
        from rules import rightcost
        if any(by[k].get("shared_by") for k in clean):
            raise common.Refused(403, rightcost.SHARED_WORDS)
        rightcost.owned_or_404(sorted(set(clean) | {by[k]["tracker_key"] for k in clean}), viewer)
        with st.tx(write=dc.KIND) as c:
            # the tracker's own lock too (its writers wait for this one), and its version moved below: a page reading the
            # tracker sees the new steps
            c.run("SELECT pg_advisory_xact_lock(%s)", (st.LOCK_KEY + 1 + store.KINDS.index("negotiations"),))
            if p["stamp"] != _stamp(c, s["desk_ids"], s["tracker_keys"]):
                raise common.Refused(409, STALE)
            done, by_desk = [], {}
            for k, price in clean.items():
                x = by[k]
                tk = x["tracker_key"]
                rec = st._negos(c, only=tk).get(tk)
                fields = {"code": x["code"], "supplier": x["mill"], "source": "Fabric list"}
                if x.get("description"):
                    fields["description"] = x["description"]
                for f, v in (("metres", x.get("metres")), ("should", x.get("should_delivered")), ("row_price", x.get("quote"))):
                    if v is not None:
                        fields[f] = v
                if rec is None:
                    c.run("INSERT INTO negotiation (key, fields) VALUES (%s, %s)", (tk, json.dumps(fields, default=str)))
                    rec = {"events": []}
                stamp_id = clock.utc_naive().strftime("%Y%m%d%H%M%S%f")
                added = []
                quoted = any(e["kind"] in ("Mill's quote", "Mill's revised quote") for e in rec.get("events") or [])
                if not quoted and x.get("quote") is not None:
                    # the mill's quote is the first step (what was won is measured from it), dated the day it came in
                    q_day = str(x.get("quoted_on") or day_)[:10]
                    q_day = q_day if q_day <= day_ else day_
                    e0 = {"id": stamp_id + "q", "at": at, "date": q_day, "kind": "Mill's quote", "price": round(x["quote"], 2),
                          "note": "The quote in Right cost (added with the price agreed at the meeting)", "by": who}
                    st._insert_step(c, tk, e0)
                    added.append(e0)
                e = {"id": stamp_id, "at": at, "date": day_, "kind": "Agreed", "price": price,
                     "note": ("Agreed at the meeting (meeting sheet)" + (f": {note}" if note else ""))[:500], "by": who}
                st._insert_step(c, tk, e)
                added.append(e)
                calculator.record("negotiation_step", tk, "agreed at the meeting", before=None, after={"steps": added, "code": x["code"], "mill": x["mill"]}, who=who, c=c)
                done.append({"key": k, "tracker_key": tk, "code": x["code"], "price": price, "quote_added": len(added) > 1})
                if x.get("desk_id"):
                    by_desk.setdefault(x["desk_id"], []).append(f"{x['code']} at Rs {common._inr(price)}")
            for did, bits in by_desk.items():
                d = dc.desk_row(c, did)
                line = f"Agreed at the meeting of {common._day(day_)}: " + "; ".join(bits)
                dc.add_desk_change(c, did, "meeting", "", line, who, at)
                before = {"step": d["step"]}
                if d["status"] != desk.AGREED and d["step"] != "Confirm":
                    dc.set_desk(c, did, {"step": "Confirm"}, who, at)
                    dc.add_desk_change(c, did, "step", d["step"], "Confirm", who, at)
                else:           # the row's stamp moves all the same: a page that showed it before sees the change
                    c.run("UPDATE nego_desk SET updated_at = %s, updated_by = %s WHERE id = %s", (at, who or "", did))
                calculator.record("desk_row", did, "agreed at the meeting", before=before, after={"step": "Confirm" if d["status"] != desk.AGREED else d["step"], "meeting": line}, who=who, c=c)
            c.run("UPDATE store_state SET version = version + 1 WHERE kind = %s", ("negotiations",))
    out = sheet(p["mill"], viewer)
    return dict(out, saved=done)


def download(mill):
    """GET /api/meeting/download?mill=: the sheet as an Excel file (calculator.excel_bytes: no text taken for a formula),
    with a blank column for the price agreed."""
    import pandas as pd
    s = _sheet(mill)
    r2 = lambda v: None if v is None else round(v, 2)
    rows = [{"Fabric code": x["code"], "Items group": x.get("items_group"), "Description": x.get("description"),
             "Quoted on": x.get("quoted_on"), "Metres": x.get("metres"), "Quote Rs/m": r2(x.get("quote")),
             "Should-cost + freight Rs/m": r2(x.get("should_delivered")), "Gap Rs/m": r2(x.get("gap")),
             "Rs above the top of the range": x.get("above_range_rs"), "Tool sure": "yes" if x["sure"] else "no",
             "Opening Rs/m": x.get("opening"), "Aim Rs/m": x.get("aim"), "Walk-away Rs/m": x.get("walk_away"),
             "Walk-away rests on": x.get("words") or x.get("none"), "Asks": " | ".join(a["words"] for a in x.get("asks") or []),
             "Agreed Rs/m": None} for x in s["rows"]]
    about = [f"Meeting sheet: {s['mill']}", (s.get("basis") or {}).get("line") or "",
             f"Rs above the top of the range, sure: Rs {common._inr(s['above_range_sure'])} on {s['sure_fabrics']} fabrics"
             + (f" ({s['sure_no_metres']} more above the range without metres, not in the Rs)" if s["sure_no_metres"] else "") + "; "
             f"unsure (kept apart): Rs {common._inr(s['above_range_unsure'])} on {s['unsure_fabrics']}"
             + (f" ({s['unsure_no_metres']} more without metres, not in the Rs)" if s["unsure_no_metres"] else ""), walkaway.HOW]
    data = calculator.excel_bytes({"Meeting sheet": pd.DataFrame(rows), "About": pd.DataFrame({"About this sheet": about})})
    name = calculator.clean_name(f"RightPrice_meeting_{s['mill']}_{clock.today_iso()}.xlsx")
    return common.Download(data, name)
