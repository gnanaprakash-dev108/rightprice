"""Admin may delete anything forever (GP, 15 Dec 2026; how it works: GP's cards of 16 Dec 2026). One rule for every kind, so
each page's Delete forever control calls the same address and the same guards hold everywhere.

Who: Admin only (do:delete_forever, fixed to Admin in rules/access.py; refused while user roles are off, as Clear and the
purge are, since then anyone could). How: one click deletes, no word to type, and no record is kept of the deletion (GP:
"no deletion log"): what is deleted is gone, from every table that held it. Scope (GP's option C, 16 Dec 2026):

  line           Right cost lines (the fabric list's rows, anyone's): the row (removed or not), its upload's row, its quote
                 history, its tracker steps, its status and remarks, its Log's choices changed in New cost, its alert mark
                 and the mill's own break-up of it.
                 A purchase-order row of Right cost is not a line: it goes with its purchase file.
  mill_card      a mill's card on the mill rate card, with every version of it: the mill uses Standard rates again.
  upload         a batch of the Uploads page (U-0001 ...), with its lines and its file. What it brought in stays (Right cost
                 lines, a purchase file ... each has its own Delete forever). A batch still being read is refused.
  step           a tracker step of a fabric ({key, id}), recorded or already removed.
  purchase_file  a purchase-order file (Purchase files' #N): its order lines whose figures came from it are deleted, a line it
                 only marked removed is counted again, a line it was only the newest file of keeps its own file as its
                 newest; its disagreements and its Uploads batch go too. A file still being read is refused.
  person         a person on Users and roles, their Claude connections and their notification devices. Their Right cost
                 lines and uploads stay (seen by Admin and whoever sees everyone's). Never the last active Admin.
  rate_version   an old version of the rate master: Go back can no longer return to it. Never the version in use.
  yarn_sheet     a mill's yarn sheet (Yarn prices > In-house), with every month's prices of it. Never Standard (the month's dated
                 yarn rates, not a sheet).
  message        a message between people (GP, 18 Dec 2026; rules/messages.py), with its deliveries. A reply to it keeps its
                 words. A line's messages go with the line; the deliveries to a person go with the person (what they sent stays).
  yarn_site      a web address a person added (Bring in prices > Web sites, "web:N"), with its readings waiting for an OK (none
                 today: no reader is built for an added address). Never a reader built into the code ("src:...").

Every kind answers {"kind", "deleted": how many, "words": one plain line}; a kind or id not known is refused (400 / 404)."""
from fastapi import Body, Request

import store
from foundation.parts import Router
from rules import access, common

router = Router("DEL")
PERMISSION = "do:delete_forever"
ROLES_OFF = "Turn on user roles to delete anything forever: until then anyone could. Nothing was deleted."
KINDS = ("line", "mill_card", "upload", "step", "purchase_file", "person", "rate_version", "yarn_sheet", "yarn_site", "message")
MOST = 1000                         # ids in one request (a Right cost selection); more is refused, nothing deleted
BUSY = ("queued", "working")


def _who(request):
    return access.identity(request.headers)["email"][:120] if request is not None else ""


def _ids(payload, kind):
    ids = (payload or {}).get("ids")
    if not isinstance(ids, list) or not ids:
        raise common.Refused(400, "Say what to delete (ids). Nothing was deleted.")
    if len(ids) > MOST:
        raise common.Refused(400, f"At most {MOST} at a time. Nothing was deleted.")
    if kind == "step":
        out = []
        for x in ids:
            if not isinstance(x, dict) or not str(x.get("key") or "").strip() or str(x.get("id") or "").strip() == "":
                raise common.Refused(400, "A tracker step is named by its fabric's key and its id. Nothing was deleted.")
            out.append((str(x["key"]).strip(), str(x["id"]).strip()))
        return out
    if kind == "yarn_site":
        if any(str(x).strip().lower().startswith("src:") for x in ids):
            raise common.Refused(400, "A reader built into RightPrice is never deleted: switch it off. Nothing was deleted.")
        ids = [str(x).strip().lower().removeprefix("web:") for x in ids]
    if kind in ("upload", "purchase_file", "rate_version", "yarn_sheet", "yarn_site", "message"):
        try:
            out = [int(str(x).strip().upper().removeprefix("U-")) for x in ids]
        except (TypeError, ValueError):
            raise common.Refused(400, "Say which by its number. Nothing was deleted.")
        if any(i <= 0 for i in out):
            raise common.Refused(400, "Say which by its number. Nothing was deleted.")
        return sorted(set(out))
    out = sorted({str(x).strip() for x in ids if str(x).strip()})
    if not out:
        raise common.Refused(400, "Say what to delete (ids). Nothing was deleted.")
    return out


def _n(n, one, many):
    return f"{n} {one if n == 1 else many}"


# ------------------------------------------------------------------ each kind
def _lines(ids):
    keys = [f"Fabric list|{i}" for i in ids]
    st = store.get()
    with st.tx(write="list") as c:
        found = [r[0] for r in c.all(f"SELECT DISTINCT legacy_id FROM quote WHERE legacy_id IN {store._in(len(ids))}", ids)]
        if not found:
            raise common.Refused(404, "Those Right cost lines are no longer there. Nothing was deleted.")
        fk = [f"Fabric list|{i}" for i in found]
        for table, col, vals in (("alert_seen", "quote_id", found), ("quote_history", "quote_id", found), ("calc_row", "quote_id", found),
                                 ("mill_breakup", "row_key", fk), ("quote", "legacy_id", found)):
            c.run(f"DELETE FROM {table} WHERE {col} IN {store._in(len(vals))}", vals)
    # the line's tracker steps and its status and remarks, each under its own kind's lock (store.tx: one kind a transaction)
    with st.tx(write="negotiations") as c:
        c.run(f"DELETE FROM negotiation_step WHERE negotiation_key IN {store._in(len(keys))}", keys)
        c.run(f"DELETE FROM negotiation WHERE key IN {store._in(len(keys))}", keys)
    with st.tx(write="items") as c:
        c.run(f"DELETE FROM item_status_change WHERE key IN {store._in(len(keys))}", keys)
        c.run(f"DELETE FROM item_status WHERE key IN {store._in(len(keys))}", keys)
    with st.tx(write="audit") as c:         # its Log tab's entries: choices changed (rules/fabric_list.py), closes (rules/check_inputs.py), shares
        c.run(f"DELETE FROM audit_log WHERE entity IN ('list_line', 'list_check', 'list_share') AND entity_id IN {store._in(len(found))}", found)
    from rules import line_share
    with st.tx(write="users") as c:         # whoever it was shared with to look at (GP, 17 Dec 2026)
        line_share.drop_lines(c, found)
    from rules import messages
    with st.tx(write="messages") as c:      # its messages (GP, 18 Dec 2026)
        messages.drop_lines(c, found)
    return len(found), f"{_n(len(found), 'Right cost line', 'Right cost lines')} deleted forever."


def _mill_cards(ids):
    import data_mill_cards as dmc
    from rules import mill_cards
    held = mill_cards._held()
    keys = sorted({mill_cards.to_key(k, held) for k in ids})
    with store.get().tx(write=dmc.KIND) as c:
        names = dict(c.all(f"SELECT mill_key, max(mill_name) FROM mill_card_version WHERE mill_key IN {store._in(len(keys))} GROUP BY mill_key", keys))
        if not names:
            raise common.Refused(404, "That mill has no card on the rate card. Nothing was deleted.")
        c.run(f"DELETE FROM mill_card_version WHERE mill_key IN {store._in(len(names))}", sorted(names))
    who = ", ".join(sorted(names.values()))
    mill_cards._after(f"{who}'s rate card deleted forever")
    return len(names), f"{who}'s card deleted forever, with its versions: {'its' if len(names) == 1 else 'their'} costings use Standard rates."


def _uploads(ids):
    import data_uploads as du
    with store.get().tx(write=du.WRITE) as c:
        got = dict(c.all(f"SELECT id, status FROM upload_log WHERE id IN {store._in(len(ids))}", ids))
        if not got:
            raise common.Refused(404, "Those uploads are no longer there. Nothing was deleted.")
        # a purchase file's batch keeps its status on the job's own upload row (db/100_uploads.sql): read there too (cold review)
        job = c.all(f"SELECT l.id FROM upload_log l JOIN upload u ON l.ref_kind = 'purchase' AND u.id = l.ref_id "
                    f"WHERE l.id IN {store._in(len(got))} AND u.status IN ({', '.join(['%s'] * len(BUSY))})", [*sorted(got), *BUSY])
        busy = sorted({i for i, s in got.items() if s in BUSY} | {r[0] for r in job})
        if busy:
            raise common.Refused(409, f"{', '.join(f'U-{i:04d}' for i in busy)} {'is' if len(busy) == 1 else 'are'} still being read: wait "
                                      "until it ends. Nothing was deleted.")
        c.run(f"DELETE FROM upload_log WHERE id IN {store._in(len(got))}", sorted(got))      # its lines go with it (ON DELETE CASCADE)
    return len(got), f"{_n(len(got), 'upload', 'uploads')} deleted forever. What {'it' if len(got) == 1 else 'they'} brought in stays."


def _steps(pairs):
    n = 0
    with store.get().tx(write="negotiations") as c:
        for key, sid in pairs:
            n += c.run("DELETE FROM negotiation_step WHERE negotiation_key = %s AND step_id = %s", (key, sid)).rowcount
    if not n:
        raise common.Refused(404, "That step is no longer there. Nothing was deleted.")
    return n, f"{_n(n, 'tracker step', 'tracker steps')} deleted forever."


def _purchase_files(ids):
    from rules import purchases
    purchases.need_db()
    with store.get().tx(write="purchases") as c:
        got = dict(c.all(f"SELECT id, status FROM upload WHERE id IN {store._in(len(ids))}", ids))
        if not got:
            raise common.Refused(404, "Those purchase files are no longer there. Nothing was deleted.")
        busy = sorted(i for i, s in got.items() if s in BUSY)
        if busy:
            raise common.Refused(409, f"{', '.join(f'#{i}' for i in busy)} {'is' if len(busy) == 1 else 'are'} still being read: wait "
                                      "until it ends. Nothing was deleted.")
        up = sorted(got)
        inn = store._in(len(up))
        # the lines whose figures came from these files go; another file's line they only covered or marked keeps its own file
        lines = c.run(f"DELETE FROM purchase_line WHERE upload_id IN {inn}", up).rowcount
        c.run(f"UPDATE purchase_line SET removed_upload_id = NULL, removed_why = NULL WHERE removed_upload_id IN {inn}", up)
        c.run(f"UPDATE purchase_line l SET state_upload_id = l.upload_id, state_from = COALESCE(u.covers_from, l.state_from), "
              f"state_to = u.covers_to, state_saved = u.covers_saved FROM upload u WHERE u.id = l.upload_id AND l.state_upload_id IN {inn}", up)
        c.run(f"DELETE FROM line_disagreement WHERE upload_id IN {inn}", up)
        for table in ("fab_group", "fabric_regroup", "fab_group_change"):          # where a group or a move was first seen: a note only
            c.run(f"UPDATE {table} SET upload_id = NULL WHERE upload_id IN {inn}", up)
        c.run(f"DELETE FROM upload_log WHERE ref_kind = 'purchase' AND ref_id IN {inn}", up)
        c.run(f"DELETE FROM upload WHERE id IN {inn}", up)
    purchases.kick_right_cost()                 # every purchase costed again without them, in the background
    return len(up), (f"{_n(len(up), 'purchase file', 'purchase files')} deleted forever, with {_n(lines, 'order line', 'order lines')} "
                     "whose figures came from it.")


def _people(emails):
    import data_users
    emails = sorted({e.lower() for e in emails})
    with store.get().tx(write="users") as c:
        found = {p["email"]: p for p in data_users.find(c, emails)}
        if not found:
            raise common.Refused(404, "That person is not in the list. Nothing was deleted.")
        admins = data_users.active_admins(c)
        if admins and set(admins) <= set(found):
            raise common.Refused(400, f"{admins[0] if len(admins) == 1 else 'These'} {'is the last admin' if len(admins) == 1 else 'are the last admins'} "
                                      "in the list, so they stay. Make someone else Admin first. Nothing was deleted.")
        from rules import connector, notify
        for email in found:
            connector.withdraw_person(c, email, by="deleted forever")      # their Claude connections, for good
            notify.remove_person(c, email)                                 # their devices' 7 AM yarn prices
        from rules import line_share
        line_share.drop_people(c, sorted(found))                           # the lines shared with them to look at (GP, 17 Dec 2026)
        from rules import messages
        messages.drop_people(c, sorted(found))                             # the messages delivered to them (GP, 18 Dec 2026)
        c.run(f"DELETE FROM app_user WHERE email IN {store._in(len(found))}", sorted(found))
    setting = access.admins_setting()
    still = sorted(e for e in found if setting and e in setting[0])
    words = f"{', '.join(sorted(found))} deleted forever. Their Right cost lines and uploads stay."
    if still:
        words += f" {', '.join(still)} still gets in as Admin while named in the app setting {access.ADMINS_ENV}."
    return len(found), words


def _rate_versions(ids):
    st = store.get()
    # under the fabric list's lock (its rows lose the note of the version they were costed on), not the rates': the rates'
    # version does not move, so nothing is costed again; the version in use is kept by the statement itself (id below the
    # newest), so a save meanwhile can never be the one deleted
    with st.tx(write="list") as c:
        newest = c.one("SELECT max(id) FROM rate_version")[0]
        if newest is not None and int(newest) in ids:
            raise common.Refused(409, f"Version {int(newest)} is the rates in use: it can never be deleted. Nothing was deleted.")
        have = [r[0] for r in c.all(f"SELECT id FROM rate_version WHERE id IN {store._in(len(ids))}", ids)]
        if not have:
            raise common.Refused(404, "Those versions of the rates are no longer there. Nothing was deleted.")
        inn = store._in(len(have))
        c.run(f"UPDATE quote SET rate_version_id = NULL WHERE rate_version_id IN {inn}", have)
        n = c.run(f"DELETE FROM rate_version WHERE id IN {inn} AND id < (SELECT max(id) FROM rate_version)", have).rowcount
    from rules import rate_month
    rate_month.forget()
    if n and rate_month.on():       # By month (GP, 18 Dec 2026): a month that read a deleted version now reads another one,
        with st.tx(write="rates"):  # so the rates' version moves and the purchases are costed again
            pass
    return n, f"{_n(n, 'old version', 'old versions')} of the rates deleted forever: Go back can no longer return to {'it' if n == 1 else 'them'}."


def _audit_gone(entity, ids):
    """the Log's entries of what was deleted (GP: no deletion log, nothing of it kept)"""
    if ids:
        with store.get().tx(write="audit") as c:
            c.run(f"DELETE FROM audit_log WHERE entity = %s AND entity_id IN {store._in(len(ids))}", [entity, *ids])


def _yarn_sheets(ids):
    from rules import yarn_sheets
    with store.get().tx(write=yarn_sheets.WRITE) as c:
        c.run("SELECT pg_advisory_xact_lock(%s)", (yarn_sheets.LOCK,))
        got = dict(c.all(f"SELECT id, name FROM yarn_mill_sheet WHERE id IN {store._in(len(ids))} AND name_key <> 'standard'", ids))
        if not got:
            raise common.Refused(404, "That mill's yarn sheet is no longer there. Nothing was deleted.")
        inn = store._in(len(got))
        c.run(f"DELETE FROM yarn_mill_price WHERE sheet_id IN {inn}", sorted(got))
        c.run(f"DELETE FROM yarn_mill_sheet WHERE id IN {inn}", sorted(got))
    _audit_gone(yarn_sheets.AUDIT, [str(i) for i in sorted(got)])
    who = ", ".join(sorted(got.values(), key=str.lower))
    return len(got), f"{who}'s yarn {'sheet' if len(got) == 1 else 'sheets'} deleted forever, with every month's prices."


def _yarn_sites(ids):
    from rules import yarn_sheets, yarn_web
    with store.get().tx(write=yarn_sheets.WRITE) as c:
        got = {int(i): (n, u) for i, n, u in c.all(f"SELECT id, name, url FROM yarn_web_site WHERE id IN {store._in(len(ids))}", ids)}
        if not got:
            raise common.Refused(404, "That web address is no longer in the list. Nothing was deleted.")
        c.run(f"DELETE FROM yarn_web_site WHERE id IN {store._in(len(got))}", sorted(got))
    # an added address has no reader yet, so no reading of it waits for an OK (rules/yarn_web.py W3, W4): nothing more to delete
    _audit_gone(yarn_web.AUDIT, [f"web:{i}" for i in sorted(got)] + sorted({u for _, u in got.values()}))
    who = ", ".join(sorted((n for n, _ in got.values()), key=str.lower))
    return len(got), f"{who} deleted forever from the yarn web sites."


def _messages(ids):
    from rules import messages
    n = messages.delete_ids(ids)
    if not n:
        raise common.Refused(404, "Those messages are no longer there. Nothing was deleted.")
    return n, f"{_n(n, 'message', 'messages')} deleted forever."


DO = {"line": _lines, "mill_card": _mill_cards, "upload": _uploads, "step": _steps, "purchase_file": _purchase_files,
      "person": _people, "rate_version": _rate_versions, "yarn_sheet": _yarn_sheets, "yarn_site": _yarn_sites,
      "message": _messages}


def delete(payload, who=""):
    """Delete forever: {kind, ids}. The caller is an Admin (the route's permission); `who` is kept for the error log only."""
    p = payload or {}
    kind = str(p.get("kind") or "").strip()
    if kind not in DO:
        raise common.Refused(400, f"Say what kind to delete: one of {', '.join(KINDS)}. Nothing was deleted.")
    n, words = DO[kind](_ids(p, kind))
    return {"kind": kind, "deleted": n, "words": words}


@router.post("/api/delete-forever", PERMISSION)
def delete_route(payload: dict = Body(...), request: Request = None):
    if not access.enforced():
        raise common.Refused(403, ROLES_OFF)
    return delete(payload, who=_who(request))
