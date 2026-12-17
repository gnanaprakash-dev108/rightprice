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
    """One fabric's changes, newest first (who, when, what it became, and how); a Right cost line's also each choice changed
    in New cost ({"change": "PPI 90 → 80", "at", "by", "how": "New cost"}, rules/fabric_list.py)."""
    key = str(key or "")
    if not KEY.match(key):
        raise common.Refused(400, "Name the fabric as Right cost does: 'Purchase orders|<code>' or 'Fabric list|<row id>'")
    from rules import rightcost
    rightcost.owned_or_404([key], read=True)        # H9 (a line shared with the person to look at: its Log too)
    log = store.get().read_item_log(key)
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
        log = sorted(log + [{"key": key, "at": r["at"], "by": r["who"], "how": how(r), "change": r["action"]} for r in got],
                     key=lambda e: str(e["at"]), reverse=True)
    return {"key": key, "log": log}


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
