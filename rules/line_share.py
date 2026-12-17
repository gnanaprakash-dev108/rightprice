"""Admin shares chosen Right cost lines with people, to look at (GP, 17 Dec 2026: "admin can select one or multiple style and
share view permissions to any user").

Right cost is per person (CLAUDE.md §13: a line is seen by its owner and by whoever sees everyone). An Admin ticks lines on
Right cost's list, then ⋮ › "Share with…" picks people on Users and roles, and "Stop sharing…" takes them away again.

- Kept in line_share (db/200, data_line_share.py): one row a line and person, with who shared it and when; written under the
  "users" kind, so each viewer's shared lines are read again at once (rules/rightcost.py shares, Viewer.shared).
- A person a line is shared with sees it on Right cost's list and its fabric page (rightcost.Viewer.sees_line, sees_row and
  costs_for), marked "Shared by <the Admin>" (shared_by); shown apart, never in their own figures (GP, 17 Dec 2026: every tile
  and total reads through rightcost.Viewer.own()).
- Look only: every change keeps its owner test (rightcost.owned_or_404, Viewer.sees), which refuses a shared line with
  rightcost.SHARED_WORDS (403): no New cost save, Check the inputs save or close, status and remarks, tracker steps, mill
  break-up, remove, or alerts marked seen.
- Who shares: do:share_lines, fixed to Admin (rules/access.py). With user roles off everyone sees every line, so nothing is
  shared then (and the people's addresses are not listed).
- Each share and each stop is one entry of the change record per line (foundation/audit.py, entity ENTITY), shown on the
  line's Log tab (rules/items.py item_log). Delete forever of a line or a person takes its shares (rules/delete_forever.py)."""
from fastapi import Body, Request

import store
from foundation.parts import Router
from rules import common

router = Router("Share lines")
PERMISSION = "do:share_lines"
ENTITY = "list_share"           # its entries in the change record, by the line's Id
ENTITY_LABEL = "Right cost lines shared to look at"
MOST_LINES, MOST_PEOPLE = 1000, 200
ROLES_OFF = "Turn on user roles to share lines: until then everyone sees every line. Nothing was shared."


def _who(request):
    from rules import access
    return access.identity(request.headers)["email"][:120].lower() if request is not None else ""


def _line_ids(keys):
    """The line ids of keys ("Fabric list|<id>" or a bare id) that are Right cost lines now; refused when none is given, too
    many are, or one is not a line."""
    from rules import rightcost
    if not isinstance(keys, list) or not keys:
        raise common.Refused(400, "Tick the Right cost lines to share first.")
    if len(keys) > MOST_LINES:
        raise common.Refused(400, f"At most {MOST_LINES} lines at a time.")
    ids = []
    for k in keys:
        k = str(k or "").strip()
        if k.startswith("Purchase orders|"):
            raise common.Refused(400, "A purchase-order row is everyone's already: only Right cost lines are shared.")
        i = k.split("|", 1)[1] if k.startswith("Fabric list|") else k
        if i:
            ids.append(i)
    ids = sorted(set(ids))
    live = {str(r.get("id")) for r in rightcost.costs()["rows"] if r.get("source") == "Fabric list"}
    gone = [i for i in ids if i not in live]
    if gone or not ids:
        raise common.Refused(404, f"{'That line is' if len(gone) == 1 else 'Those lines are'} no longer in Right cost. Nothing was shared.")
    return ids


def _emails(c, emails, must_be_listed=True):
    import data_users
    if not isinstance(emails, list) or not emails:
        raise common.Refused(400, "Pick the people to share with.")
    if len(emails) > MOST_PEOPLE:
        raise common.Refused(400, f"At most {MOST_PEOPLE} people at a time.")
    want = sorted({str(e or "").strip().lower() for e in emails if str(e or "").strip()})
    if not must_be_listed:
        return want
    found = {p["email"] for p in data_users.find(c, want)}
    missing = [e for e in want if e not in found]
    if missing:
        raise common.Refused(404, f"{', '.join(missing[:3])} {'is' if len(missing) == 1 else 'are'} not on Users and roles. Nothing was shared.")
    return want


def _record(c, line_id, action, before, after, who):
    from foundation import audit
    audit.ENTITIES.setdefault(ENTITY, ENTITY_LABEL)
    audit.record(ENTITY, str(line_id), action, before=before, after=after, who=who, c=c)


def _names_of():
    """The people's names (rightcost.people_names), read before a write transaction opens."""
    from rules import rightcost
    return rightcost.people_names()


def _names(emails, names):
    from rules import rightcost
    return ", ".join(rightcost.owner_name(e, names) for e in emails)


def share(payload, who=""):
    """POST /api/lines/share {keys, emails}: each line shared with each person, to look at. Answers shares() of the lines."""
    import data_line_share as dls
    from rules import access
    if not access.enforced():
        raise common.Refused(400, ROLES_OFF)
    p = payload or {}
    ids = _line_ids(p.get("keys"))
    at = store._now()
    names = _names_of()             # read before the write transaction opens (never a read inside it)
    with store.get().tx(write=dls.KIND) as c:
        emails = _emails(c, p.get("emails"))
        before = {i: sorted(e for (li, e, _, _) in dls.of_lines(c, [i])) for i in ids}
        added = dls.add(c, ids, emails, who, at)
        for i in ids:
            new = sorted(e for li, e in added if li == i)
            if new:
                _record(c, i, f"Shared to look at with {_names(new, names)}", {"shared_with": before[i]}, {"shared_with": sorted(set(before[i]) | set(new))}, who)
    n = len({li for li, _ in added})
    out = shares(ids)
    out["words"] = (f"{n} {'line' if n == 1 else 'lines'} shared with {_names(emails, names)}, to look at." if added
                    else "Already shared with them: nothing changed.")
    return out


def unshare(payload, who=""):
    """POST /api/lines/unshare {keys, emails}: those lines no longer shared with those people. Answers shares() of the lines."""
    import data_line_share as dls
    p = payload or {}
    keys = p.get("keys")
    if not isinstance(keys, list) or not keys:
        raise common.Refused(400, "Tick the Right cost lines first.")
    if len(keys) > MOST_LINES:
        raise common.Refused(400, f"At most {MOST_LINES} lines at a time.")
    ids = sorted({(str(k).split("|", 1)[1] if str(k).startswith("Fabric list|") else str(k)).strip() for k in keys} - {""})
    names = _names_of()             # read before the write transaction opens (never a read inside it)
    with store.get().tx(write=dls.KIND) as c:
        emails = _emails(c, p.get("emails"), must_be_listed=False)
        before = {i: sorted(e for (li, e, _, _) in dls.of_lines(c, [i])) for i in ids}
        gone = dls.remove(c, ids, emails)
        for i in ids:
            off = sorted(e for li, e in gone if li == i)
            if off:
                _record(c, i, f"Sharing stopped with {_names(off, names)}", {"shared_with": before[i]}, {"shared_with": sorted(set(before[i]) - set(off))}, who)
    out = shares(ids)
    n = len({li for li, _ in gone})
    out["words"] = f"{n} {'line is' if n == 1 else 'lines are'} no longer shared with them." if gone else "None of them was shared with those people."
    return out


def shares(ids=None):
    """GET /api/lines/shares?keys=...: {"people": [{email, name, role}] on Users and roles (active), "shares": {key: [{email,
    name, by, by_name, at}]}} of those lines (Admin's: who may share). With user roles off: no people, and a note."""
    import data_line_share as dls
    import data_users
    from rules import access, rightcost
    if not access.enforced():
        return {"people": [], "shares": {}, "note": ROLES_OFF}
    ids = sorted({str(i) for i in (ids or [])})
    with store.get().tx() as c:
        people = [p for p in data_users.people(c) if p.get("active")]
        rows = dls.of_lines(c, ids) if ids else []
    names = rightcost.people_names()
    out = {}
    for line_id, email, by, at in rows:
        out.setdefault(f"Fabric list|{line_id}", []).append({"email": email, "name": rightcost.owner_name(email, names), "by": by,
                                                             "by_name": rightcost.owner_name(by, names) if by else "", "at": at})
    return {"people": [{"email": p["email"], "name": p.get("name") or "", "role": p.get("role")} for p in people], "shares": out}


def drop_lines(c, ids):
    """Delete forever of lines: their shares go, in the caller's transaction (the "users" kind)."""
    import data_line_share as dls
    return dls.drop_lines(c, ids)


def drop_people(c, emails):
    """Delete forever of people: the lines shared with them go too, in the caller's transaction (the "users" kind)."""
    import data_line_share as dls
    return dls.drop_people(c, emails)


# ------------------------------------------------------------------ the routes
@router.post("/api/lines/share", PERMISSION)
def share_route(payload: dict = Body(...), request: Request = None):
    return share(payload, who=_who(request))


@router.post("/api/lines/unshare", PERMISSION)
def unshare_route(payload: dict = Body(...), request: Request = None):
    return unshare(payload, who=_who(request))


@router.get("/api/lines/shares", PERMISSION)
def shares_route(keys: str = "", request: Request = None):
    ids = [(k.split("|", 1)[1] if k.startswith("Fabric list|") else k).strip() for k in str(keys or "").split(",")]
    return shares([i for i in ids if i][:MOST_LINES])


NOT_MIRRORED = {
    "POST /api/lines/share": "Share Right cost lines with people to look at (Admin's alone, GP 17 Dec 2026): ticked on Right cost's list, "
                             "⋮ › Share with…; no assistant tool until GP asks for one",
    "POST /api/lines/unshare": "Stop sharing Right cost lines (Admin's alone, GP 17 Dec 2026): ⋮ › Stop sharing… on Right cost's list",
    "GET /api/lines/shares": "who the ticked Right cost lines are shared with, and the people to pick from, for the Share with… dialog",
}


def tools(tool, assistant):
    """No tool: sharing is a click on Right cost's list (a question for GP)."""
    import sys
    ms = sys.modules.get(getattr(tool, "__module__", ""))
    if ms is not None and hasattr(ms, "NOT_MIRRORED"):
        for k, v in NOT_MIRRORED.items():
            ms.NOT_MIRRORED.setdefault(k, v)
