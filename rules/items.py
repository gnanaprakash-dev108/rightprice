"""Each fabric's Status and Remarks in Right cost, kept on the server (UI review of 30 Nov 2026): everyone sees the same,
with who changed it and when, as the negotiation steps beside them are. Until then they were kept in each person's
browser; a browser's own values are moved in once, the next time it opens Right cost, and never overwrite what the
server already holds for a fabric (store.change_items with only_new)."""
import re
from rules import common
import store

STATUS = ["Not started", "To negotiate", "In negotiation", "Agreed", "Dropped"]     # as web/rightcost.js offers them
REMARKS_MAX = 1000          # characters in one remark
KEY = re.compile(r"^(Purchase orders|Fabric list)\|.{1,200}$")
HOW = {"typed": "typed", "browser": "moved from a browser"}


def items(viewer=None):
    """Every fabric's status and remarks as they are now, of the fabrics the viewer sees (H6; None: viewer_now()):
    {"items": {key: {"status", "remarks", "at", "by"}}}."""
    from rules import rightcost
    got = store.get().read_items()
    seen = set(rightcost.keys_seen(got, viewer))
    return {"items": {k: v for k, v in got.items() if k in seen}}


def item_log(key: str):
    """One fabric's changes, newest first. Each entry keeps its old words ("change", or "status" / "remarks", "at", "by", "how")
    and, as GP's WFX log has them (GP, 18 Dec 2026), "action" (Created / Changed / Shared / Closed...), "field", "from", "to",
    "kind" (inputs / status / share / check) and "by_name". A Right cost line's Log also holds each choice changed in New cost
    or Check the inputs, the should-cost each save moved, and the line's Created row (when it was added, by whom, how)."""
    key = str(key or "")
    if not KEY.match(key):
        raise common.Refused(400, "Name the fabric as Right cost does: 'Purchase orders|<code>' or 'Fabric list|<row id>'")
    from rules import rightcost
    rightcost.owned_or_404([key], read=True)        # H9 (a line shared with the person to look at: its Log too)
    log = _status_rows(store.get().read_item_log(key, limit=None))
    if key.startswith("Fabric list|"):      # GP, 16 Dec 2026: each choice changed in New cost ("PPI 90 → 80"), with who and when
        from rules import fabric_list
        from foundation import audit
        from rules import check_inputs
        line_id = key.split("|", 1)[1]
        got = audit.rows(limit=200, entity=fabric_list.LOG_ENTITY, entity_id=line_id)["rows"]
        # a save from Check the inputs is named so (its "via"); a close there too (GP, 16 Dec 2026, Stage 2)
        got += audit.rows(limit=200, entity=check_inputs.ENTITY, entity_id=line_id)["rows"]
        from rules import line_share            # shared to look at, and stopped (GP, 17 Dec 2026): for whoever sees everyone
        if rightcost.viewer_now().all:
            got += audit.rows(limit=200, entity=line_share.ENTITY, entity_id=line_id)["rows"]
        how = lambda r: ("Share" if r["entity"] == line_share.ENTITY else check_inputs.HOW if r["entity"] == check_inputs.ENTITY
                         or (r.get("after") or {}).get("via") == check_inputs.HOW else "New cost")
        log += [dict({"key": key, "at": r["at"], "by": r["who"], "how": how(r), "change": r["action"], "_n": int(r.get("id") or 0)},
                     **_audit_cols(r, line_share.ENTITY, check_inputs.ENTITY)) for r in got]
        made = _created(line_id)
        if made:
            log.append(dict(made, key=key))
    names = rightcost.people_names()
    looker = rightcost.viewer_now()
    shared = key.startswith("Fabric list|") and not rightcost.keys_owned([key], looker)     # only shared with them to look at
    for e in log:
        if shared and (e.get("by") or "").lower() != looker.email:       # who else changed it is not said (OWNER_FIELDS, 17 Dec)
            e["by"], e["hidden"] = "", True
        e["by_name"] = rightcost.owner_name(e.get("by") or "", names) if e.get("by") else ""
    log.sort(key=lambda e: (str(e["at"]), e.get("action") != "Created", e.pop("_n", 0)), reverse=True)     # same second: as recorded
    return {"key": key, "log": log}


def _status_rows(kept):
    """Status and remarks changes as the Log's rows: each entry says what it became; what it was is the entry before it."""
    out, was = [], {"status": "", "remarks": ""}
    for e in reversed(kept):                # oldest first, so each knows the one before it
        changed = [(f, was[f], e.get(f) or "") for f in ("status", "remarks") if (e.get(f) or "") != was[f]]
        if not changed:                     # set again to the same: still a row, as before (nothing changed in it)
            changed = [("status", was["status"], e.get("status") or "")]
        out.append(dict(e, action="Changed", kind="status", field=" and ".join(f.capitalize() for f, _, _ in changed),
                        **{"from": "; ".join((a or ("Not started" if f == "status" else "(blank)")) for f, a, _ in changed),
                           "to": "; ".join((b or ("Not started" if f == "status" else "(blank)")) for f, _, b in changed)}))
        was = {"status": e.get("status") or "", "remarks": e.get("remarks") or ""}
    return out[::-1]


def _audit_cols(r, share_entity, check_entity):
    """action, field, from, to, kind of one change-record row of a line."""
    before, after = dict(r.get("before") or {}), dict(r.get("after") or {})
    after.pop("via", None)
    if r["entity"] == share_entity:
        return {"action": "Shared", "kind": "share", "field": "Shared with", "from": ", ".join(before.get("shared_with") or []),
                "to": ", ".join(after.get("shared_with") or [])}
    if r["entity"] == check_entity:
        closed = bool(after.get("closed"))
        return {"action": "Closed" if closed else "Opened again", "kind": "check", "field": "Check the inputs",
                "from": "" if closed else "Closed", "to": after.get("reason") or "" if closed else "To check"}
    if len(after) == 1 and set(before) <= set(after):
        (f, b), = after.items()
        from rules import fabric_list
        return {"action": "Changed", "kind": "cost" if f == fabric_list.SHOULD_FIELD else "inputs", "field": f,
                "from": fabric_list._shown(before.get(f), f), "to": fabric_list._shown(b, f)}
    return {"action": "Changed", "kind": "inputs", "field": "", "from": "", "to": r["action"]}


def _created(line_id):
    """The line's Created row: when it was added (its Id is the India time it was added), by whom (its owner, else who uploaded
    it), how (added in New cost, or the upload's name), and the should-cost it was added at. None when not known."""
    import datetime as dt
    from foundation import clock
    from rules import calculator
    import data_calculator as dc
    with store.get().tx() as c:          # this one line and its upload, not every row (cold review)
        got = c.one(f"SELECT r.owner_email, {', '.join('u.' + x.strip() for x in dc.UPLOAD.split(','))} FROM calc_row r "
                    "LEFT JOIN calc_upload u ON u.id = r.upload_id WHERE r.quote_id = %s", (str(line_id),))
    cols = [x.strip() for x in dc.UPLOAD.split(",")]
    p = {"owner_email": got[0]} if got else {}
    up = dict(zip(cols, got[1:])) if got else {}
    try:
        at = dt.datetime.strptime(str(line_id)[:14], "%Y%m%d%H%M%S").replace(tzinfo=clock.IST)
        at = at.astimezone(dt.timezone.utc).replace(tzinfo=None).isoformat(timespec="seconds")
    except ValueError:
        at = up.get("uploaded_at")
    if not at:
        return None
    kind = up.get("kind") or ""
    how = "New cost" if kind == calculator.ONE_AT_A_TIME else (up.get("filename") or up.get("label") or "Upload")
    return {"at": str(at), "by": p.get("owner_email") or up.get("uploaded_by") or "", "how": how, "action": "Created",
            "kind": "inputs", "field": "", "from": "", "to": "Added in " + how if kind == calculator.ONE_AT_A_TIME else "Uploaded: " + how,
            "change": "Created"}


def change(payload: dict, who: str = ""):
    """Set status and remarks: {"changes": {key: {"status"?, "remarks"?}}}. A field left out keeps what the server holds.
    With "from_browser": true (the one-time move of a browser's own values) only fabrics the server holds nothing for are
    set; the rest are listed as kept. Answers what was changed, what was kept, and every fabric's values now."""
    changes = payload.get("changes")
    if not isinstance(changes, dict) or not changes:
        raise common.Refused(400, "Nothing to change: give the fabrics and their status or remarks")
    if len(changes) > 5000:
        raise common.Refused(400, "At most 5,000 fabrics at a time")
    browser = bool(payload.get("from_browser"))
    from rules import rightcost
    if browser:                 # a browser's own values for lines the person no longer sees, or may not change, are let go (H6)
        changes = {k: changes[k] for k in rightcost.keys_owned(changes)}      # never a line shared to look at (GP, 17 Dec 2026)
    else:
        rightcost.owned_or_404(changes)     # H9: another person's line is not found
    held = store.get().read_items()
    whole = {}
    for key, v in changes.items():
        key = str(key)
        if not KEY.match(key) or not isinstance(v, dict):
            raise common.Refused(400, f"{key[:80]} is not a fabric of Right cost")
        now = held.get(key) or {"status": "", "remarks": ""}
        status = v.get("status", now["status"])
        remarks = v.get("remarks", now["remarks"])
        status = "" if status is None else str(status).strip()
        remarks = "" if remarks is None else str(remarks).strip()
        if status and status not in STATUS:
            raise common.Refused(400, f"{status[:40]} is not a status: one of {', '.join(STATUS)}")
        if len(remarks) > REMARKS_MAX:
            raise common.Refused(400, f"A remark is at most {REMARKS_MAX:,} characters")
        if browser and not (status or remarks):
            continue
        if not browser and status == now["status"] and remarks == now["remarks"]:
            continue            # nothing changes: no record of a change
        whole[key] = {"status": status, "remarks": remarks}
    done, kept = store.get().change_items(whole, who=who, how=HOW["browser" if browser else "typed"], only_new=browser) if whole else ([], [])
    return {"changed": done, "kept": kept, **items()}
