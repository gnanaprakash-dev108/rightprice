"""The Negotiation desk and Plan purchases (part F2, GP's decisions of 3 Dec 2026).

The desk keeps one row per Items group (the brain's Fab group, F0001 ...) and mill, for good and shared by everyone: a
row is made the first time an upload brings a quote of that group from that mill, and Clear never removes it. Each row
goes through three steps, Sourcing leads, Negotiate, Confirm, and its status is Open, then Negotiation completed; only an
admin marks it Agreed (with user roles on, like the purge). Every change is kept with who and when. An agreed row moves its
fabric codes to Plan purchases (under Purchases): one row per fabric code and mill, with the agreed price; agreeing the same
code from the same mill again changes that row, and its history says from what.

The figures of a desk row are its rows in Right cost now (quote delivered ex-GST, should-cost + freight, the gap, the
metres); after the uploads are cleared, the figures last seen. A should-cost the brain marks "Not reliable (data conflict)"
is never a figure here or in a draft: that code is named apart, with no number.

The drafts (an e-mail and a short WhatsApp) are in GP's voice: the ask first, short, "Plz", "Kindly", "will validate
internally", a time for the answer, a table only for the figures; e-mails end "Regards, Gnanaprakash M"; nothing is sent."""
import json
import re
import threading

import pandas as pd

import data_calculator as dc
import store
from rules import access, common

STEPS = ["Sourcing leads", "Negotiate", "Confirm"]
STATUSES = ["Open", "Negotiation completed"]
AGREED = "Agreed"
NOT_RELIABLE = "Not reliable (data conflict)"
BLEND_WORDS = "blend: fibre rates not confirmed yet, no should-cost shown"      # main's Blends: its own words, never "data conflict"
SIGN_OFF = "Regards,\nGnanaprakash M"
REMARKS_MAX = 2000
AGREE_ROLES_OFF = ("Turn on user roles to mark a row Agreed: until then anyone could. Nothing was changed. (The owner can ask "
                   "Claude to do it through the assistant's tool desk_agree.)")
_sync_lock = threading.RLock()
_busy = threading.local()


def _now():
    return store._now()


def rs(v, d=2):
    return "Rs " + common._inr(v, d)


def lakh(v):
    """Rupees in lakh and crore, for totals."""
    v = float(v or 0)
    a = abs(v)
    if a >= 1e7:
        return f"Rs {v / 1e7:,.2f} crore"
    if a >= 1e5:
        return f"Rs {v / 1e5:,.2f} lakh"
    return "Rs " + common._inr(v, 0)


# ------------------------------------------------------------------ the figures of a group and mill, from Right cost's rows
def _calc_rows():
    from rules import rightcost
    return [r for r in rightcost.costs()["rows"] if r["source"] == "Fabric list"]


def _current_rows():
    """The current quotes (part P1, quote_totals.current: each mill's latest of each code): the desk's figures are on them,
    never on an older quote replaced by a newer one."""
    from rules import quote_totals
    return quote_totals.current(_calc_rows())


def _code_fact(r):
    from rules import quote_totals, rightcost
    bu = rightcost.blend_unsure(r)              # a blend on rates not confirmed yet: in no sum (main's Blends), in its own words
    nr = r.get("band") == NOT_RELIABLE or bu
    return {"key": f"Fabric list|{r['id']}", "code": r.get("code"), "quote": r.get("price"),
            "should_delivered": None if nr or r.get("should") is None else round(r["should"] + (r.get("freight") or 0.0), 2),
            "freight": None if nr else r.get("freight"), "freight_set": bool(r.get("freight_set")), "gap": None if nr else r.get("gap"),
            "metres": r.get("metres"), "excess": None if nr else r.get("excess"), "not_reliable": nr and not bu, "blend_unsure": bu,
            "trust": (r.get("trust") or {}).get("level"), "band": r.get("band"), "info": r.get("sheet_info") or "",
            "c2fo": r.get("c2fo"),
            # part P1: where the quote stands in Right cost's totals (quote_totals, the cards' and the Mills tab's one rule)
            "above_range": quote_totals.above_range(r), "above_range_rs": None if nr else quote_totals.above_range_rs(r),
            "sure": quote_totals.sure(r)}


def _left_out(c):
    """A code with no figure in any sum: its should-cost not reliable (data conflict) or a blend on rates not confirmed yet."""
    return bool(c.get("not_reliable") or c.get("blend_unsure"))


def _sum_facts(codes, mill):
    """A group and mill's figures from its codes: the quotes and should-costs weighed by metres (by row where none has metres);
    a not-reliable code adds nothing but its name."""
    good = [c for c in codes if not _left_out(c) and c["quote"] is not None and c["should_delivered"] is not None]
    w = lambda c: c["metres"] or 0
    total = sum(w(c) for c in good)
    avg = (lambda k: round(sum(c[k] * w(c) for c in good) / total, 2)) if total else (lambda k: round(sum(c[k] for c in good) / len(good), 2) if good else None)
    q, s = avg("quote"), avg("should_delivered")
    return {"mill": mill, "codes": codes, "quote": q, "should_delivered": s, "gap": None if q is None or s is None else round(q - s, 2),
            "metres": round(sum(c["metres"] or 0 for c in codes)) or None,
            # part P1, quote_totals (the cards', the Mills tab's and Home's one rule): on the quotes above the range, the Rs above
            # should-cost + freight (gap x metres) and the Rs above the top of the range; the codes the tool is sure of, and the
            # unsure ones apart, never added. A quote inside its range is fair: its gap is no money to ask back.
            "stake": round(sum(c["excess"] for c in good if c.get("above_range") and c["excess"] and c["excess"] > 0 and c.get("sure"))) if good else None,
            "stake_unsure": round(sum(c["excess"] for c in good if c.get("above_range") and c["excess"] and c["excess"] > 0 and not c.get("sure"))) if good else None,
            "rs_above_range": round(sum(c.get("above_range_rs") or 0 for c in good if c.get("sure"))) if good else None,
            "rs_above_range_unsure": round(sum(c.get("above_range_rs") or 0 for c in good if not c.get("sure"))) if good else None,
            "not_reliable": [c["code"] for c in codes if c["not_reliable"]],
            "blend_unsure": [c["code"] for c in codes if c.get("blend_unsure")], "freight_not_set": [c["code"] for c in good if not c["freight_set"]],
            "unsure": [c["code"] for c in good if c["trust"] == "unsure"], "seen_at": _now()}


def _live():
    """{(items group, mill key): figures} from Right cost's rows now."""
    by = {}
    names = {}
    for r in _current_rows():
        g, k = r.get("items_group"), r.get("mill")
        if not g or not k:
            continue
        by.setdefault((g, k), []).append(_code_fact(r))
        names.setdefault((g, k), {}).setdefault(r.get("supplier") or k, 0)
        names[(g, k)][r.get("supplier") or k] += 1
    out = {}
    for gk, codes in by.items():
        mill = sorted(names[gk].items(), key=lambda kv: (-kv[1], -len(kv[0])))[0][0]
        out[gk] = _sum_facts(sorted(codes, key=lambda c: str(c["code"])), mill)
    return out


def sync(who=""):
    """A desk row for every Items group and mill the uploads bring (one, ever), and the figures last seen kept on each (for
    after Clear). Rows already there keep their step, status and remarks."""
    if getattr(_busy, "on", False):
        return 0
    _busy.on = True
    try:
        with _sync_lock:
            from rules import quote_history         # part F2.5: every quote kept once, as it came in (after Clear too)
            quote_history.keep(_calc_rows(), who)
            live = _live()
            if not live:
                return 0
            at, made = _now(), 0
            with store.get().tx(write=dc.KIND) as c:
                have = {(d["items_group"], d["mill_key"]): d for d in dc.desk(c)}
                touched = {ch["desk_id"] for ch in dc.desk_changes(c) if ch["what"] == "remarks"}
                for (g, k), f in sorted(live.items()):
                    d = have.get((g, k))
                    if d is None:
                        did, new = dc.add_desk(c, g, k, f["mill"], f, who or "the Calculator", at)
                        if new:
                            made += 1
                            dc.add_desk_change(c, did, "added", "", f"{len(f['codes'])} fabric code(s) from an upload", who or "the Calculator", at)
                        d = {"id": did, "remarks": ""}
                    elif _figures(d["facts"]) != _figures(f):
                        c.run("UPDATE nego_desk SET facts = %s WHERE id = %s", (json.dumps(f, default=str), d["id"]))
                    note = sheet_remarks(f)
                    if note and not d["remarks"] and d["id"] not in touched:
                        # GP: the mill sheet's status and comments go into the remarks (a row nobody has written remarks on)
                        dc.set_desk(c, d["id"], {"remarks": note}, "Calculator", at)       # who and when: a 409 names the Calculator
                        dc.add_desk_change(c, d["id"], "remarks", "", note, "the Calculator (from the mill's sheet)", at)
            return made
    finally:
        _busy.on = False


def sheet_remarks(f):
    """The mill sheet's notes on a group and mill's codes (status, quality comment, the merchandiser's comment ...), as remarks:
    "AR-1: Status: Approved · Rahul's comment: ...". GP: carried into the desk's remarks, never costed."""
    bits = [f"{c['code']}: {c['info']}" for c in (f or {}).get("codes") or [] if c.get("info")]
    return "; ".join(dict.fromkeys(bits))[:REMARKS_MAX]


def _figures(f):
    f = f or {}
    return (f.get("quote"), f.get("should_delivered"), f.get("metres"), tuple(c.get("code") for c in f.get("codes") or []))


def migrate_tracker(who="moved in at start (part F2)"):
    """The fabric list's tracker entries (Right cost's negotiation tracker, before F2) copied into the history of their desk
    row, once each (live had none on 3 Dec 2026). The tracker itself is left as it is."""
    negos = store.get().read_negotiations()
    if not negos:
        return 0
    rows = {f"Fabric list|{r['id']}": r for r in _calc_rows()}
    n = 0
    with store.get().tx(write=dc.KIND) as c:
        desk = {(d["items_group"], d["mill_key"]): d["id"] for d in dc.desk(c)}
        done = {ch["new"] for ch in dc.desk_changes(c) if ch["what"] == "moved from the tracker"}
        for key, rec in negos.items():
            r = rows.get(key)
            did = desk.get((r.get("items_group"), r.get("mill"))) if r else None
            if did is None:
                continue
            for e in rec.get("events", []):
                text = f"{r['code']}: {e.get('kind')} Rs {e.get('price')} on {e.get('date')}" + (f" ({e['note']})" if e.get("note") else "") + f" [{e.get('id')}]"
                if text in done:
                    continue
                dc.add_desk_change(c, did, "moved from the tracker", "", text, e.get("by") or who, e.get("at") or _now())
                n += 1
    return n


# ------------------------------------------------------------------ who sees a desk row (part H10, D5; GP's answer 1a, 12 Dec 2026)
# The desk stays one shared row per Items group and mill, on everyone's current quotes (sync unchanged). A person sees a row
# when they see everyone, or when every live line in it is theirs; a row with no live line left (after Clear), or one that holds
# two people's lines, shows only to those who see everyone. Meeting sheets, Club orders and Plan purchases follow the rows a
# person sees. (The Calculator switch, "admins" at first, still decides who sees the desk at all.)
def _viewer(viewer):
    from rules import rightcost
    return rightcost.viewer_now() if viewer is None else viewer


def live_owners():
    """{(items group, mill key): the owners of its live lines (each mill's latest quote of each code, everyone's)}."""
    out = {}
    for r in _current_rows():
        g, k = r.get("items_group"), r.get("mill")
        if g and k:
            out.setdefault((g, k), set()).add(r.get("owner_email") or "")
    return out


def sees(viewer, d, owners=None):
    """Whether this viewer sees the desk row d (items_group, mill_key)."""
    if viewer.all:
        return True
    owners = live_owners() if owners is None else owners
    who = owners.get((d["items_group"], d["mill_key"])) or set()
    return bool(viewer.email) and who == {viewer.email}


def seen_ids(viewer=None):
    """The ids of the desk rows this viewer sees (None: every row, for whoever sees everyone)."""
    viewer = _viewer(viewer)
    if viewer.all:
        return None
    owners = live_owners()
    with store.get().tx() as c:
        return {d["id"] for d in dc.desk(c) if sees(viewer, d, owners)}


def _row_seen(c, desk_id, viewer=None):
    """A desk row by id for this viewer: 404 when there is none, or it is one they may not see (H9)."""
    d = _row(c, desk_id)
    if not sees(_viewer(viewer), d):
        raise common.Refused(404, "That Negotiation desk row is not there: reload the page")
    return d


def _changes_seen(c, changes, viewer, rows):
    """H9 (the review of 12 Dec 2026): a desk row's history for whoever does not see everyone, without what came from another
    person's line: no change made up to the last time another person's quote came into the row, and none naming another
    person's fabric code. Only the rows given (the ones they see)."""
    from rules import rightcost
    by_id = {d["id"]: (d["items_group"], d["mill_key"]) for d in rows}
    if viewer.all:
        return [x for x in changes if x["desk_id"] in by_id]
    import data_quote_history as dqh
    others = dqh.others_by_row(c, viewer.email)
    out = []
    for x in changes:
        gk = by_id.get(x["desk_id"])
        if gk is None:
            continue
        codes, last = others.get(gk, (set(), ""))
        if last and str(x["at"] or "") <= last:
            continue
        if _names_any(f"{x['old']} {x['new']}", codes):
            continue
        if not _system(x["by_whom"]) and not rightcost.by_viewer(x["by_whom"], viewer):
            continue                # another person's change (the confirm review of 12 Dec 2026): never shown with their name
        out.append(x)
    return out


SYSTEM_WHO = ("the calculator", "calculator", "moved in at start")


def _system(who):
    """Whether a change's who is the app itself (the Calculator's sync, the sheet's remarks, the move at start), no person."""
    w = str(who or "").strip().casefold()
    return not w or w.startswith(SYSTEM_WHO)


def _for_viewer(c, d, viewer, others=None):
    """A desk row as this viewer may read it (the reviews of 12 Dec 2026): for whoever does not see everyone, remarks naming
    another person's code blank, and who changed it last only when it is them; its stamp stays the stored row's."""
    from rules import rightcost
    if viewer.all:
        return d
    if others is None:
        import data_quote_history as dqh
        others = dqh.others_by_row(c, viewer.email)
    out = dict(d, _stamp=stamp(d))
    if _names_any(d["remarks"], others.get((d["items_group"], d["mill_key"]), (set(), ""))[0]):
        out["remarks"] = ""
    if not rightcost.by_viewer(d.get("updated_by"), viewer):
        out["updated_by"] = ""
    return out


def _names_any(text, codes):
    """Whether text names one of these fabric codes (as a word of its own)."""
    return any(re.search(rf"(?<![\w-]){re.escape(code)}(?![\w-])", str(text or "")) for code in codes)


# ------------------------------------------------------------------ the desk
def view(viewer=None):
    """GET /api/desk: every desk row this viewer sees (sees()), with its figures (now, or as last seen after Clear), its
    step, status, remarks, who changed it last, and how many changes its history holds; the rows with the most rupees above
    should-cost first."""
    # (only reads: the rows are made by the writes that bring them, accept / add_one / migrate at start, never by a GET;
    # the security review of 3 Dec 2026)
    viewer = _viewer(viewer)
    live = _live()
    owners = None if viewer.all else live_owners()
    with store.get().tx() as c:
        rows = [d for d in dc.desk(c) if viewer.all or sees(viewer, d, owners)]
        changes = _changes_seen(c, dc.desk_changes(c), viewer, rows)
        if not viewer.all:          # remarks naming another person's code, another person's name: not shown
            import data_quote_history as dqh
            others = dqh.others_by_row(c, viewer.email)
            rows = [_for_viewer(c, d, viewer, others) for d in rows]
    count = {}
    for ch in changes:
        count[ch["desk_id"]] = count.get(ch["desk_id"], 0) + 1
    from rules import calculator as calc
    names = calc.group_names(sorted({d["items_group"] for d in rows}))
    out = []
    for d in rows:
        f = live.get((d["items_group"], d["mill_key"]))
        now = f is not None
        f = f or d["facts"] or {}
        # part P1: a live row shows the mill's one name (Right cost's), as every other screen
        out.append({"id": d["id"], "items_group": d["items_group"], "group_name": (names.get(d["items_group"]) or {}).get("name"),
                    "mill_key": d["mill_key"], "mill": (f.get("mill") or d["mill"]) if now else d["mill"], "step": d["step"], "status": d["status"], "remarks": d["remarks"],
                    "agreed_price": d["agreed_price"], "updated_at": d["updated_at"], "updated_by": d["updated_by"],
                    "created_at": d["created_at"], "changes": count.get(d["id"], 0), "live": now, "stamp": d.get("_stamp") or stamp(d),
                    "codes": f.get("codes") or [], "codes_text": ", ".join(str(c["code"]) for c in f.get("codes") or []),
                    "quote": f.get("quote"), "should_delivered": f.get("should_delivered"), "gap": f.get("gap"), "metres": f.get("metres"),
                    "stake": f.get("stake"), "stake_unsure": f.get("stake_unsure"), "rs_above_range": f.get("rs_above_range"), "rs_above_range_unsure": f.get("rs_above_range_unsure"), "not_reliable": f.get("not_reliable") or [], "blend_unsure": f.get("blend_unsure") or [], "freight_not_set": f.get("freight_not_set") or [],
                    "unsure": f.get("unsure") or [], "seen_at": f.get("seen_at")})
    out.sort(key=lambda x: (x["status"] == AGREED, -(x["stake"] or 0), x["items_group"], x["mill"]))
    access.add_names(out, "updated_by")          # who changed it last (as this viewer sees it): by name, the address in its hover (GP, 13 Dec 2026)
    return {"rows": out, "steps": STEPS, "statuses": STATUSES + [AGREED],
            "counts": {s: sum(1 for x in out if x["status"] == s) for s in STATUSES + [AGREED]}}


def _row(c, desk_id):
    try:
        d = dc.desk_row(c, int(desk_id))
    except (TypeError, ValueError):
        d = None
    if d is None:
        raise common.Refused(404, "That Negotiation desk row is not there: reload the page")
    return d


def stamp(d):
    """A desk row's fingerprint as it was seen (its step, status, remarks, agreed price and last change): a change sent with
    the stamp of an older look is refused, so one person's remarks never silently overwrite another's."""
    import hashlib
    return hashlib.sha256(json.dumps([d.get(k) for k in ("step", "status", "remarks", "agreed_price", "updated_at", "updated_by")],
                                     default=str).encode()).hexdigest()[:16]


STALE = "{by} changed this row at {at} since you opened it: reload to see their change, then make yours. Nothing was changed."


def change(payload, who="", viewer=None):
    """POST /api/desk/change {id, step?, status?, remarks?, stamp?}: a step, a status (Open or Negotiation completed) or the
    remarks, each change kept with who and when (and in the change record). Agreed is an admin's (desk_agree); an agreed
    row's step and status stay until an admin opens it again (agree with undo). stamp: the row's stamp as the page showed it;
    refused (409) when the row changed since."""
    p = payload or {}
    fields = {}
    if "step" in p and p["step"] is not None:
        if p["step"] not in STEPS:
            raise common.Refused(400, "The step is one of: " + ", ".join(STEPS))
        fields["step"] = p["step"]
    if "status" in p and p["status"] is not None:
        if p["status"] == AGREED:
            raise common.Refused(403, "Only an admin marks a row Agreed (the Agree button)")
        if p["status"] not in STATUSES:
            raise common.Refused(400, "The status is one of: " + ", ".join(STATUSES))
        fields["status"] = p["status"]
    if "remarks" in p and p["remarks"] is not None:
        text = str(p["remarks"]).strip()
        if len(text) > REMARKS_MAX:
            raise common.Refused(400, f"Remarks are at most {REMARKS_MAX} characters")
        fields["remarks"] = text
    if not fields:
        raise common.Refused(400, "Nothing to change: a step, a status or remarks")
    at = _now()
    viewer = _viewer(viewer)
    with store.get().tx(write=dc.KIND) as c:
        d = _row_seen(c, p.get("id"), viewer)
        if p.get("stamp") and p["stamp"] != stamp(d):
            from rules import rightcost
            by = d.get("updated_by") if viewer.all or rightcost.by_viewer(d.get("updated_by"), viewer) else ""
            by = access.names_of([by]).get(str(by or "").lower()) or by          # by name where Users and roles has one (GP, 13 Dec 2026)
            raise common.Refused(409, STALE.format(by=by or "Someone", at=d.get("updated_at") or "a moment ago"))
        if d["status"] == AGREED and ("step" in fields or "status" in fields):
            raise common.Refused(409, "This row is Agreed: an admin opens it again before its step or status changes")
        moved = {k: v for k, v in fields.items() if d.get(k) != v}
        if not moved:
            return {"changed": 0, "row": _public(_for_viewer(c, d, viewer))}
        dc.set_desk(c, d["id"], moved, who, at)
        for k, v in moved.items():
            dc.add_desk_change(c, d["id"], k, d.get(k), v, who, at)
        _record("desk_row", d["id"], "changed", {k: d.get(k) for k in moved}, moved, who, c)
        d = _for_viewer(c, dc.desk_row(c, d["id"]), viewer)
    return {"changed": len(moved), "row": _public(d)}


def _public(d):
    return dict({k: d[k] for k in ("id", "items_group", "mill", "step", "status", "remarks", "agreed_price", "updated_at", "updated_by")},
                stamp=d.get("_stamp") or stamp(d))


def _record(entity, eid, action, before, after, who, c):
    from rules import calculator
    calculator.record(entity, eid, action, before=before, after=after, who=who, c=c)


def agree(payload, who="", viewer=None):
    """POST /api/desk/agree {id, price?, undo?}: an admin marks the row Agreed (step Confirm), at the price agreed (Rs a metre,
    delivered ex-GST; blank: the quote now), and its fabric codes move to Plan purchases (one row per code and mill: an
    agreed code from the same mill again changes that row). undo: open the row again (Plan purchases keeps its rows)."""
    p = payload or {}
    at = _now()
    viewer = _viewer(viewer)
    if p.get("undo"):
        with store.get().tx(write=dc.KIND) as c:
            d = _row_seen(c, p.get("id"), viewer)
            if d["status"] != AGREED:
                raise common.Refused(409, "This row is not Agreed")
            dc.set_desk(c, d["id"], {"status": "Negotiation completed"}, who, at)
            dc.add_desk_change(c, d["id"], "status", AGREED, "Negotiation completed (opened again by an admin)", who, at)
            _record("desk_row", d["id"], "opened again", {"status": AGREED}, {"status": "Negotiation completed"}, who, c)
        return {"agreed": False, "id": d["id"]}
    price = p.get("price")
    if price not in (None, ""):
        try:
            price = round(float(price), 2)
        except (TypeError, ValueError):
            raise common.Refused(400, "The agreed price is a number, Rs a metre")
        if not 1 <= price <= 50000:
            raise common.Refused(400, "The agreed price is Rs a metre, between Rs 1 and Rs 50,000")
    else:
        price = None
    with _sync_lock:         # the figures read under the desk's lock: no sync between them and the write
        live = _live()
        with store.get().tx(write=dc.KIND) as c:
            d = _row_seen(c, p.get("id"), viewer)
            if d["status"] == AGREED:
                raise common.Refused(409, "This row is Agreed already")
            f = live.get((d["items_group"], d["mill_key"])) or d["facts"] or {}
            codes = [x for x in f.get("codes") or [] if x.get("code") and x["code"] != "(no code)"]
            if not codes:
                raise common.Refused(400, "This row has no fabric code to plan a purchase of")
            old = {"status": d["status"], "step": d["step"], "agreed_price": d["agreed_price"]}
            dc.set_desk(c, d["id"], {"status": AGREED, "step": "Confirm", "agreed_price": price}, who, at)
            for k, v in (("status", AGREED), ("step", "Confirm"), ("agreed_price", price)):
                if old[k] != v:
                    dc.add_desk_change(c, d["id"], k, old[k], v, who, at)
            _record("desk_row", d["id"], "agreed", old, {"status": AGREED, "step": "Confirm", "agreed_price": price}, who, c)
            planned = []
            for x in codes:
                each = price if price is not None else x.get("quote")
                r = {"fabric_code": str(x["code"]), "mill_key": d["mill_key"], "mill": d["mill"], "items_group": d["items_group"],
                     "price": each, "metres": x.get("metres"), "desk_id": d["id"]}
                have = dc.plan_row(c, r["fabric_code"], r["mill_key"])
                if have is None:
                    pid = dc.add_plan(c, r, who, at)
                    dc.add_plan_change(c, pid, "added", "", f"agreed on the Negotiation desk ({d['items_group']}, {d['mill']}) at "
                                       + (rs(each) if each is not None else "no price"), who, at)
                    _record("plan_row", pid, "added", None, r, who, c)
                else:
                    pid = have["id"]
                    moved = {k: r[k] for k in ("price", "metres", "items_group", "mill", "desk_id") if have.get(k) != r[k]}
                    if moved:
                        dc.set_plan(c, pid, moved, who, at)
                        for k, v in moved.items():
                            dc.add_plan_change(c, pid, k, have.get(k), v, who, at)
                        _record("plan_row", pid, "changed", {k: have.get(k) for k in moved}, moved, who, c)
                planned.append(r["fabric_code"])
        return {"agreed": True, "id": d["id"], "planned": planned, "price": price}


def log(desk_id=None, viewer=None):
    """GET /api/desk/log?id=: a row's history (every change, who and when), newest first; all rows' without an id. Only rows
    the viewer sees (a row they may not see: 404)."""
    viewer = _viewer(viewer)
    with store.get().tx() as c:
        if desk_id not in (None, ""):
            _row_seen(c, desk_id, viewer)
        got = dc.desk_changes(c, int(desk_id) if desk_id not in (None, "") else None)
        owners = None if viewer.all else live_owners()
        got = _changes_seen(c, got, viewer, [d for d in dc.desk(c) if viewer.all or sees(viewer, d, owners)])
    return {"changes": access.add_names(list(reversed(got)), "by_whom")}          # by name (GP, 13 Dec 2026)


# ------------------------------------------------------------------ drafts, in GP's voice
def _first_name(name):
    name = str(name or "").strip()
    return name.split()[0].strip(",") if name else ""


def draft(payload, viewer=None):
    """POST /api/desk/draft {id, to? (a first name; blank: "Dear team,"), formal? ("Dear sir,")}: an e-mail and a short
    WhatsApp for one desk row, in GP's voice. They state, per fabric code, the quote (delivered, ex-GST) against our
    should-cost + freight a metre, the gap and the metres, and ask. A code whose should-cost is not reliable is left out of
    the figures and named in what comes back, never in the message with a number. Nothing is sent."""
    p = payload or {}
    with store.get().tx() as c:
        d = _row_seen(c, p.get("id"), viewer)
    f = _live().get((d["items_group"], d["mill_key"])) or d["facts"] or {}
    codes = f.get("codes") or []
    good = [x for x in codes if not _left_out(x) and x.get("quote") is not None and x.get("should_delivered") is not None]
    conflict = [x["code"] for x in codes if x.get("not_reliable")]
    blend = [x["code"] for x in codes if x.get("blend_unsure") and not x.get("not_reliable")]
    left_out = conflict + blend
    no_figure = [x["code"] for x in codes if not _left_out(x) and x not in good]
    name = _first_name(p.get("to"))
    hello = f"Hi {name}," if name else ("Dear sir," if p.get("formal") else "Dear team,")
    above = [x for x in good if (x.get("gap") or 0) > 0.005]
    what = f"{d['items_group']}" + (f" ({len(codes)} fabric{'s' if len(codes) != 1 else ''})" if codes else "")
    lines = []
    if above:
        lines.append(f"Requesting your revised price for the below fabric{'s' if len(above) != 1 else ''} today itself: "
                     f"your quote is above our should-cost including freight.")
        lines.append("Kindly share the revised rate, or the cost break-up (yarn, weaving, processing) where the price cannot move; "
                     "we will validate internally.")
        ask_wa = "Plz share revised rate today itself."
    elif good:
        lines.append(f"Plz confirm the price and the delivery timeline for the below fabric{'s' if len(good) != 1 else ''} today itself.")
        lines.append("The quote is in line with our should-cost; will validate internally and revert.")
        ask_wa = "Plz confirm price and delivery timeline today itself."
    else:
        lines.append(f"Requesting your input on the quote for {what}: plz share the price a metre, delivered, with the cost break-up.")
        ask_wa = "Plz share price and break-up today itself."
    table = []
    if good:
        head = ["Fabric code", "Your quote Rs/m", "Our should-cost + freight Rs/m", "Gap Rs/m", "Metres"]
        table = [head] + [[str(x["code"]), common._inr(x["quote"]), common._inr(x["should_delivered"]),
                           common._inr(x["gap"]) if x.get("gap") is not None else "", common._inr(x["metres"], 0) if x.get("metres") else ""]
                          for x in sorted(good, key=lambda x: -((x.get("gap") or 0) * (x.get("metres") or 1)))]
    width = [max(len(r[i]) for r in table) for i in range(len(table[0]))] if table else []
    text_table = "\n".join("  ".join(v.ljust(width[i]) for i, v in enumerate(r)).rstrip() for r in table)
    stake = sum((x.get("gap") or 0) * (x.get("metres") or 0) for x in above)
    subject = f"Price revision: {d['items_group']}" + (f" {f.get('codes')[0]['code']}" if len(codes) == 1 else f", {len(codes)} fabrics") if codes else f"Price revision: {d['items_group']}"
    body = hello + "\n\n" + "\n".join(lines) + ("\n\n" + text_table if text_table else "") + "\n\n" + SIGN_OFF
    if above:
        one = above[0] if len(above) == 1 else None
        if one:
            wa = (f"{hello} plz revise {one['code']}: quote Rs {common._inr(one['quote'])}/m vs our Rs {common._inr(one['should_delivered'])}/m "
                  f"incl. freight, gap Rs {common._inr(one['gap'])}/m" + (f" on {common._inr(one['metres'], 0)} m" if one.get("metres") else "") + ". " + ask_wa)
        else:
            wa = (f"{hello} plz revise {len(above)} fabrics of {d['items_group']}: quotes above our should-cost incl. freight by "
                  f"Rs {common._inr(min(x['gap'] for x in above))} to Rs {common._inr(max(x['gap'] for x in above))}/m. Details on mail. " + ask_wa)
    else:
        wa = f"{hello} {ask_wa}"
    why_out = ([", ".join(conflict) + " (its should-cost is not reliable: the data conflicts)"] if conflict else []) \
        + ([", ".join(blend) + " (" + BLEND_WORDS + ")"] if blend else [])
    return {"id": d["id"], "subject": subject, "email": body, "whatsapp": wa, "table": table, "left_out": left_out, "no_figure": no_figure,
            "stake": round(stake) if stake else None, "stake_words": lakh(stake) if stake else None,
            "note": ("Not in the message: " + "; ".join(why_out)) if why_out else None}


# ------------------------------------------------------------------ Plan purchases
def plan_view(viewer=None):
    """GET /api/plan: Plan purchases: every agreed fabric code and mill (one row each), its price and metres, its Items group,
    who agreed it and when, and its history. Only the rows of desk rows the viewer sees (H10), and of those, the fabric codes
    whose quotes were theirs (the review of 12 Dec 2026: never another person's code agreed in the row earlier)."""
    viewer = _viewer(viewer)
    seen = seen_ids(viewer)
    with store.get().tx() as c:
        rows = dc.plan(c)
        ch = dc.plan_changes(c)
        if seen is not None:
            import data_quote_history as dqh
            mine = dqh.own_codes_by_row(c, viewer.email)
            others = dqh.others_by_row(c, viewer.email)
    shared = set()
    if seen is not None:
        from rules import rightcost
        gk = lambda r: (r.get("items_group"), r.get("mill_key"))
        rows = [r for r in rows if r.get("desk_id") in seen and str(r.get("fabric_code")) in mine.get(gk(r), set())]
        # a code another person also quoted at this mill (the confirm review): its agreed price may be theirs: no price, no history
        shared = {r["id"] for r in rows if str(r.get("fabric_code")) in others.get(gk(r), (set(), ""))[0]}
        for r in rows:
            for k in ("added_by", "updated_by"):
                if not rightcost.by_viewer(r.get(k), viewer):
                    r[k] = ""
    hist = {}
    for x in ch:
        hist.setdefault(x["plan_id"], []).append(x)
    for r in rows:
        if r["id"] in shared:
            r["price"] = None
        r["history"] = [] if r["id"] in shared else list(reversed(hist.get(r["id"], [])))
        r["value"] = None if r["price"] is None or not r["metres"] else round(r["price"] * r["metres"])
    total = sum(r["value"] or 0 for r in rows)
    # who agreed and changed it, and each change of its history (as this viewer sees them): by name, the address in its hover
    access.add_names(rows, "added_by", "updated_by")
    access.add_names([x for r in rows for x in r["history"]], "by_whom")
    return {"rows": list(reversed(rows)), "total": round(total), "total_words": lakh(total), "count": len(rows)}


def plan_download(viewer=None):
    v = plan_view(viewer)
    cols = [("fabric_code", "Fabric code"), ("mill", "Mill"), ("items_group", "Items group"), ("price", "Agreed Rs/m (delivered, ex-GST)"),
            ("metres", "Metres"), ("value", "Value Rs"), ("added_by", "Agreed by"), ("added_at", "Agreed on"), ("updated_by", "Last changed by"),
            ("updated_at", "Last changed")]
    df = pd.DataFrame([{h: r.get(k) for k, h in cols} for r in v["rows"]], columns=[h for _, h in cols])
    from rules import calculator
    return common.Download(calculator.excel_bytes({"Sheet1": df}), "RightPrice_plan_purchases.xlsx")
