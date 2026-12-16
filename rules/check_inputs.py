"""Check the inputs of a Right cost line (GP, 16 Dec 2026, "Stage 2"): "when the mill quote is more than 10% off, I want to
edit the inputs and save, because the input is surely not correct; then and there I will review and close it."

- Every fabric-list line's page has Check the inputs (web/pages/rightcost-item.js): the inputs that move the cost most, the
  mill sheet's own figure beside ours where the line came from one, a recost at once (POST /api/cost), Save on this same
  line (POST /api/list/add with _id: rules/fabric_list.py _list_update, its Log "PPI 90 → 80") and Close with a reason.
- A line whose quote is more than MARK_PCT above or below its should-cost (the list's Gap %), and not closed, is marked
  "Check first" in the list (web/pages/rightcost-list.js), with a built-in view "To check".
- A close is one entry of the change record (foundation/audit.py, entity ENTITY, by the line's Id): the reason, who and
  when; the line's Log tab shows it (rules/items.py item_log). The latest entry of a line holds. Delete forever takes them
  (rules/delete_forever.py).
- Who may change: the line's owner and Admin (and the fixed key, or anyone while permissions are off); others see it read
  only. Read: whoever sees the line (H9)."""
from fastapi import Body, Request

from foundation.parts import Router
from rules import common

router = Router("Check the inputs")

MARK_PCT = 10.0                 # GP, 16 Dec 2026: "more than 10% variance", above or below
REASONS = ["Input corrected", "Mill is high", "Agreed"]     # GP's three, in plain words
ENTITY = "list_check"           # its entries in the change record, by the line's Id
HOW = "Check the inputs"        # how its Log entries are named
# the inputs the panel shows (the ones that move the cost most), each with the mill sheet's heading for it (mill_sheet.COLUMNS)
INPUTS = [("EPI", "EPI"), ("PPI", "PPI"), ("Finished width (in)", "F.W."), ("Reed space (in)", None),
          ("Warp yarn", "Warp"), ("Weft yarn", "Weft"), ("Weave", "Weave"), ("Route", "Variety"), ("Finish", "Finish"),
          ("Quoted price (Rs/m)", "Ex mill price")]
ACTUAL = {"EPI": "Actual EPI", "PPI": "Actual PPI"}        # a mill sheet's actual figure beside its own, where it gives one


def _line_id(key):
    k = str(key or "")
    if not k.startswith("Fabric list|") or len(k) <= len("Fabric list|"):
        raise common.Refused(400, "Name a Right cost line as 'Fabric list|<line id>'")
    return k.split("|", 1)[1]


def closes(ids=None):
    """{line id: {"reason", "at", "by"}} of the lines closed now (each line's latest entry; one that was opened again holds
    none)."""
    import store
    st = store.get()
    if not hasattr(st, "tx"):
        return {}
    args, where = [ENTITY], ""
    if ids is not None:
        ids = [str(i) for i in ids]
        if not ids:
            return {}
        where = f" AND entity_id IN {store._in(len(ids))}"
        args += ids
    with st.tx() as c:
        rows = c.all("SELECT DISTINCT ON (entity_id) entity_id, after, who, at FROM audit_log WHERE entity = %s" + where
                     + " ORDER BY entity_id, id DESC", args)
    import json
    out = {}
    for i, after, who, at in rows:
        try:
            a = json.loads(after) if after else {}
        except ValueError:
            a = {}
        if a.get("closed"):
            out[str(i)] = {"reason": a.get("reason") or "", "at": at, "by": who or ""}
    return out


def off_by_more(row):
    """Whether a Right cost row's quote is more than MARK_PCT above or below its should-cost (its Gap %, as the list shows
    it; on the price basis the list uses)."""
    g = row.get("gap_pct")
    return row.get("source") == "Fabric list" and g is not None and row.get("should") is not None and abs(float(g)) > MARK_PCT + 1e-9


def marks(viewer=None):
    """GET /api/check-inputs: {"pct", "reasons", "to_check": [keys], "closed": {key: {reason, at, by}}} of the lines this
    viewer sees: to_check the lines off by more than MARK_PCT and not closed."""
    from rules import rightcost
    viewer = rightcost.viewer_now() if viewer is None else viewer
    rows = [r for r in rightcost.costs_for(viewer)["rows"] if r.get("source") == "Fabric list" and r.get("id")]
    shut = closes([r["id"] for r in rows])
    return {"pct": MARK_PCT, "reasons": REASONS,
            "to_check": [rightcost.key_of(r) for r in rows if off_by_more(r) and str(r["id"]) not in shut],
            "closed": {f"Fabric list|{i}": v for i, v in shut.items()}}


def _person():
    """(email, role, allowed) of whoever asks now: Claude's caller when one is named, else the screen's sign-in; None for the
    fixed key, permissions off and every background path (they hold Admin's permissions)."""
    from rules import access, rightcost
    v = rightcost.viewer_now()
    if v == rightcost.EVERYONE:
        return None
    c = access.assistant_caller()
    if c and c.get("kind") == "person":
        return str(c.get("email") or "").lower(), c.get("role"), list(c.get("allowed") or [])
    p = access.person(rightcost._request_headers.get() or {})
    if not p.get("on"):
        return None
    return str(p.get("email") or "").lower(), p.get("role"), list(p.get("allowed") or [])


def may_change(line_id):
    """Whether whoever asks may change the line, save it and close it: its owner and Admin (with Upload), the fixed key."""
    from rules import access, rightcost
    who = _person()
    if who is None:
        return True
    email, role, allowed = who
    if "do:upload" not in allowed:
        return False
    return role == access.ADMIN or (bool(email) and rightcost.line_owners().get(str(line_id), "").lower() == email)


def line(key):
    """GET /api/check-inputs/line: {"key", "may_change", "closed", "off_by_more", "mill": {input: the mill sheet's figure}}
    of one line the viewer sees (404 otherwise, H9). mill is empty unless the line came from a mill's own sheet."""
    from rules import rightcost
    i = _line_id(key)
    row = rightcost.line_or_404(f"Fabric list|{i}")
    if row is None:
        raise common.Refused(404, "That line is no longer in Right cost")
    mill = {}
    log = common.read_log()
    if "Id" in log.columns:
        hit = log[log["Id"].astype(str) == i]
        sheet = common._loads(hit.iloc[0].get("Mill"), None) if len(hit) else None
        for name, col in INPUTS:
            if not sheet or not col:
                continue
            v = common.clean(sheet.get(col))
            if v is None or str(v).strip() == "":
                continue
            text = str(v)
            a = common.clean(sheet.get(ACTUAL.get(name, ""))) if name in ACTUAL else None
            if a not in (None, "") and str(a) != text:
                text += f" (actual {a})"
            mill[name] = text
    shut = closes([i]).get(i)
    return {"key": f"Fabric list|{i}", "may_change": may_change(i), "closed": shut, "off_by_more": off_by_more(row),
            "inputs": [n for n, _ in INPUTS], "mill": mill, "reasons": REASONS, "pct": MARK_PCT}


def close(payload, who=""):
    """POST /api/check-inputs/close {"key", "reason"}: the line marked checked, with GP's reason (one of REASONS), by its
    owner or an Admin; it leaves "To check". {"key", "reason": None} opens it again. Answers marks()."""
    from rules import calculator, rightcost
    p = payload or {}
    i = _line_id(p.get("key"))
    rightcost.owned_or_404([f"Fabric list|{i}"])            # H9: another person's line is not found
    if rightcost.line_or_404(f"Fabric list|{i}") is None:
        raise common.Refused(404, "That line is no longer in Right cost")
    reason = p.get("reason")
    if reason is not None and reason not in REASONS:
        raise common.Refused(400, f"Pick a reason: {', '.join(REASONS)}")
    if not may_change(i):
        raise common.Refused(403, "Only the line's owner or an Admin may close it")
    words = f"Inputs checked and closed: {reason}" if reason else "Inputs to check again (opened)"
    calculator.record(ENTITY, i, words, before=None, after={"closed": reason is not None, "reason": reason or ""}, who=who)
    return marks()


# ------------------------------------------------------------------ the routes
@router.get("/api/check-inputs", "page:rightcost")
def marks_route(request: Request = None):
    return marks()


@router.get("/api/check-inputs/line", "page:rightcost")
def line_route(key: str = "", request: Request = None):
    return line(key)


@router.post("/api/check-inputs/close", "do:upload")
def close_route(payload: dict = Body(...), request: Request = None):
    return close(payload, who=_who(request))


def _who(request):
    """The signed-in person (as server.py's _who)."""
    from rules import access
    return access.identity(request.headers)["email"][:120] if request is not None else ""


NOT_MIRRORED = {"POST /api/check-inputs/close": "Close a line after checking its inputs (GP, 16 Dec 2026): a click on the fabric's "
                                                "page by its owner or an Admin; its Log tab keeps it"}


def tools(tool, assistant):
    """No tool yet: closing a line is a click on its page (a question for GP)."""
    import sys
    ms = sys.modules.get(getattr(tool, "__module__", ""))
    if ms is not None and hasattr(ms, "NOT_MIRRORED"):
        for k, v in NOT_MIRRORED.items():
            ms.NOT_MIRRORED.setdefault(k, v)
