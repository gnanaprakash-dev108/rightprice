"""Messages between the people on Users and roles (GP, 18 Dec 2026, BE-Messages; the API both builders follow is GP's approved
plan of 18 Dec 2026). The screens are FE-Messages (web/pages/messages.js) and the fabric page's "Messages on this line" box.

Who and what:
- M1. Anyone let in may send; recipients are people on Users and roles only, switched on (the admins the
  app setting names among them). "Everyone" (every such person) is an
  Admin's alone. With user roles off RightPrice does not know who is who: nothing is sent and the lists are empty.
- M2. A general message is seen by its sender and the people it names (everyone: all of them, as they were when it was sent).
- M3. A message on a Right cost line: the sender must see the line, and each person named must see it already (its owner, an
  Admin, a role with "See everyone's Right cost", or someone it is shared with: rules/rightcost.py Viewer, the same rule Right
  cost uses, with the Right cost page ticked); a name who cannot is refused. Messages on a line are read by everyone who can
  see the line (GET /api/messages/line/...) and land in each named person's inbox, shown there (and to its sender) only while
  they can see the line. An @ never gives sight of a line.
- M4. Limits: words at most 2,000 letters; one table, its heading row and at most 200 rows under it, x 15 columns, each cell at
  most 200 letters. Over a limit is refused (400) in plain words; nothing is kept.
- M5. Read: opening the list marks the shown ones read (POST read); the unread count is the person's deliveries not read.
- M6. A reply keeps the message it answers (reply_to) and its line. With nobody named it goes to the original's sender and the
  people it named (an "everyone" message: its sender only), less the person replying.
- M7. Delete forever (Admin, GP 16 Dec 2026): one click, nothing to type, no record kept; a reply to it keeps its words.
  Delete forever of a line takes its messages; of a person, their deliveries (what they sent stays, as their lines do).
- M8. Push: each recipient's devices that turned notifications on (rules/notify.py's devices and its sending, never its 7 AM
  claims) get a Web Push: title the sender's name (+ " on <line code>"), body the words cut to 180 letters (+ " · Table: N
  rows", N the rows under the heading), never the table. In the background; a failure never stops the message (the error log keeps it).
- M9. A table "has yarn prices" when one heading reads like a yarn (Yarn, Quality, Item, Count) and another like a price (Rs/kg,
  Price, Rate, Rs). Each row's yarn is found by Yarn or a Similar name (masters.find_yarn, the app's one lookup).
- M10. Apply to Yarn prices (an Admin's alone, every rate edit is, GP 17 Dec 2026): never by itself. The preview shows each row,
  the month's price now and the change (over 10% flagged); the Admin ticks rows, picks a yarn for one not found or "Add as new",
  picks the month; Save goes through the Yarn prices page's own rule (rules/yarn_prices.py save_rows, the upload's), all or
  nothing, in one transaction (one rate version when the yarn list changes), with the note "From <sender>'s message", at the
  message's own prices (never a price the request sends); once a month per message; "Add as new" of a yarn the list has changes
  its price alone. A price of 1 is the Rs 1 placeholder. The message then shows "Applied by <name> · <date>" to its sender and to Admins."""
import json
import re
import threading

import data_messages as dm
import masters
import store
from rules import access, common

MAX_TEXT, MAX_ROWS, MAX_COLS, MAX_CELL = 2000, 200, 15, 200
PUSH_CUT = 180
PUSH_TTL = 24 * 3600            # a message waits at most a day for a device that is off
PAGE, PAGE_MAX = 50, 100
BIG = 10.0                      # a change over 10% is flagged
MOST_IDS = 500
ROLES_OFF = "Turn on user roles to send messages: until then RightPrice does not know who is who. Nothing was sent."
URL = "/#messages"
YARN_HEAD = [re.compile(r"\byarns?\b", re.I), re.compile(r"\bqualit(y|ies)\b", re.I), re.compile(r"\bitems?\b", re.I),
             re.compile(r"\bcounts?\b", re.I)]
PRICE_HEAD = re.compile(r"rs\s*/?\s*kg|\bprices?\b|\brates?\b|\brs\b|₹", re.I)

_hooks = {"background": True}


def use(background=True):
    """The checks only: background=False sends the push in the request's own thread (so a fake push service has been called
    when send() answers)."""
    _hooks["background"] = bool(background)


# ------------------------------------------------------------------ who is asking
class Me(dict):
    __getattr__ = dict.get


def _me(headers, need=True):
    """The person asking: Me(email, role, allowed, admin, on). need: refused when user roles are off or they are not let in."""
    p = access.person(headers or {})
    me = Me(email=str(p.get("email") or "").lower(), role=p.get("role"), allowed=set(p.get("allowed") or ()),
            admin=p.get("role") == access.ADMIN, on=bool(p.get("on")), let_in=bool(p.get("let_in")))
    if need:
        if not me.on:
            raise common.Refused(400, ROLES_OFF)
        if not me.let_in or not me.email:
            raise common.Refused(403, p.get("why") or "You may not use RightPrice now.")
    return me


def _people():
    """{e-mail: person} of the people on Users and roles who are switched on."""
    import data_users
    rows = store.get()._read(data_users.people)
    out = {p["email"]: p for p in rows if p.get("active")}
    # the admins named by the app setting are Admins on Users and roles too (its "From the setting" list), even when not added
    # to the list as well: a Buyer's yarn table must be able to reach them. One switched off on the list stays off.
    listed = {p["email"] for p in rows}
    for email in (access.admins_setting() or ([], []))[0]:
        if email not in listed:
            out[email] = {"email": email, "name": "", "role": access.ADMIN, "active": True}
    return out


def _names():
    from rules import rightcost
    return rightcost.people_names()


def initials(name, email=""):
    words = [w for w in re.split(r"[\s._-]+", str(name or "").strip()) if w[:1].isalnum()]
    if len(words) >= 2:
        return (words[0][0] + words[-1][0]).upper()
    if words:
        return words[0][:2].upper()
    local = str(email or "").split("@", 1)[0]
    return (local[:2] or "?").upper()


def _person_view(email, names):
    name = names.get(email) or email
    return {"email": email, "name": name, "initials": initials(names.get(email), email)}


# ------------------------------------------------------------------ Right cost lines (M3)
def _line_id(key):
    k = str(key or "").strip()
    if k.startswith("Purchase orders|"):
        raise common.Refused(400, "A purchase-order row is not a Right cost line: messages go on Right cost lines only.")
    return (k.split("|", 1)[1] if k.startswith("Fabric list|") else k).strip()


def _line(line_id):
    """{"id", "key", "code", "title", "owner"} of a Right cost line now; None when it is not there."""
    from rules import rightcost
    line_id = str(line_id or "")
    if not line_id:
        return None
    r = next((x for x in rightcost.costs()["rows"] if x.get("source") == "Fabric list" and str(x.get("id")) == line_id), None)
    if r is None:
        return None
    return {"id": line_id, "key": f"Fabric list|{line_id}", "code": str(r.get("code") or ""), "title": str(r.get("description") or ""),
            "owner": str(r.get("owner_email") or rightcost.line_owners().get(line_id, "") or "")}


def _line_or_404(key):
    line = _line(_line_id(key))
    if line is None:
        raise common.Refused(404, "That Right cost line is no longer there.")
    return line


def sees_line(email, line):
    """Whether this person can see this line now (M3): let in, the Right cost page ticked, and Right cost's own Viewer rule
    (their own line, everyone's, or one shared with them)."""
    from rules import rightcost
    if not email or line is None:
        return False
    p = access.person_by_email(email)
    if not p.get("let_in"):
        return False
    allowed = set(p.get("allowed") or ())
    if "page:rightcost" not in allowed:
        return False
    v = rightcost._viewer(p.get("email") or email, rightcost.SEE_ALL in allowed, p.get("role") == access.ADMIN)
    return v.sees_line(line["owner"], line["id"])


# ------------------------------------------------------------------ the table (M4, M9)
def _table_in(t):
    """A table sent: [[str]] padded to its widest row; (rows, cols), or None for no table. Refused over a limit."""
    if t is None or t == [] or t == "":
        return None
    if not isinstance(t, list) or not all(isinstance(r, list) for r in t):
        raise common.Refused(400, "A table is a list of rows, each a list of cells. Nothing was sent.")
    rows = [r for r in t if any(str(x if x is not None else "").strip() for x in r)]
    if not rows:
        return None
    if len(rows) - 1 > MAX_ROWS:            # rows[0] is the heading row: up to MAX_ROWS data rows under it
        raise common.Refused(400, f"A table holds at most {MAX_ROWS} rows under its heading; this one has {len(rows) - 1:,}. Use Upload for more. "
                                  "Nothing was sent.")
    cols = max(len(r) for r in rows)
    if cols > MAX_COLS:
        raise common.Refused(400, f"A table holds at most {MAX_COLS} columns; this one has {cols}. Nothing was sent.")
    out = []
    for r in rows:
        cells = ["" if x is None else str(x).strip() for x in r] + [""] * (cols - len(r))
        long = next((x for x in cells if len(x) > MAX_CELL), None)
        if long is not None:
            raise common.Refused(400, f"A table's cell holds at most {MAX_CELL} letters; one has {len(long):,} (\"{long[:30]}…\"). Nothing was sent.")
        out.append(cells)
    return out, cols


def _cells(m):
    try:
        got = json.loads(m.get("cells") or "null")
    except ValueError:
        got = None
    return got if isinstance(got, list) else None


def yarn_columns(rows):
    """(yarn column, price column) of a table whose heading row has both (M9); None when it has not."""
    if not rows:
        return None
    head = [str(x or "") for x in rows[0]]
    price = next((i for i, h in enumerate(head) if PRICE_HEAD.search(h)), None)
    if price is None:
        return None
    for pat in YARN_HEAD:
        yarn = next((i for i, h in enumerate(head) if i != price and pat.search(h)), None)
        if yarn is not None:
            return yarn, price
    return None


def price_of(v):
    """A price as written in a cell ("Rs 312", "₹1,240/kg", "315.50"): a number above 0, else None."""
    t = re.sub(r"(?i)rs\.?|₹|inr|/\s*kg|per\s*kg|kg|,|\s", "", str(v if v is not None else ""))
    try:
        n = float(t)
    except ValueError:
        return None
    return n if n > 0 and n == n else None


def yarn_rows(rows):
    """[(row number, given, price)] of a yarn table's rows with a name and a price that reads; [] when it is not one."""
    cols = yarn_columns(rows)
    if cols is None:
        return []
    yi, pi = cols
    out = []
    for n, r in enumerate(rows[1:], start=2):
        given = str(r[yi] if yi < len(r) else "").strip()
        price = price_of(r[pi] if pi < len(r) else "")
        if given and price is not None:
            out.append((n, given, price))
    return out


def match(m, given):
    """(Yarn key, "name" | "similar") a name finds in the yarn list (by Yarn or a Similar name), or (None, None)."""
    key = masters.find_yarn(m, given)
    if key is None:
        return None, None
    return key, ("name" if masters.name_key(key) == masters.name_key(given) else "similar")


def _yarn_counts(cells):
    got = yarn_rows(cells)
    if not got:
        return None
    m = common.get_masters()
    found = sum(1 for _, g, _ in got if match(m, g)[0] is not None)
    return {"found": found, "new": len(got) - found}


# ------------------------------------------------------------------ a message as the screens get it
def _view(m, to, me, names, lines):
    to_emails = [e for e, _ in to]
    read = dict(to).get(me.email) is not None if me.email in to_emails else True     # not delivered to them: nothing to read
    cells = _cells(m)
    line = None
    if m.get("line_id"):
        lid = str(m["line_id"])
        if lid not in lines:
            lines[lid] = _line(lid)
        got = lines[lid]
        line = {"key": f"Fabric list|{lid}", "code": got["code"] if got else "", "title": got["title"] if got else ""}
    yarn = _yarn_counts(cells) if cells else None
    applied = None
    if m.get("applied_at") and (me.admin or m["sender"] == me.email):
        applied = {"by": names.get(m["applied_by"]) or m["applied_by"], "at": m["applied_at"], "count": m.get("applied_count") or 0}
    return {"id": m["id"], "from": _person_view(m["sender"], names), "everyone": m["everyone"],
            "to": [] if m["everyone"] else [{"email": e, "name": names.get(e) or e} for e in to_emails],
            "line": line, "text": m.get("body") or "",
            "table": {"rows": cells, "cols": m.get("table_cols") or 0, "total_rows": len(cells)} if cells else None,
            "at": m["sent_at"], "read": read,
            "reply_to": m.get("reply_to"), "yarn": yarn, "applied": applied,
            "can_apply": bool(yarn) and me.admin and "do:edit_rates" in me.allowed,
            "can_delete": me.on and "do:delete_forever" in me.allowed}


def _views(c_msgs, me, lines=None):
    with store.get().tx() as c:
        to = dm.to_of(c, [m["id"] for m in c_msgs])
    names, lines = _names(), ({} if lines is None else lines)
    return [_view(m, to.get(m["id"], []), me, names, lines) for m in c_msgs]


def _sees_line_id(me, line_id, lines, sees):
    """Whether this person can see this line now, the line and the answer kept for the call (lines, sees)."""
    lid = str(line_id)
    if lid not in sees:
        if lid not in lines:
            lines[lid] = _line(lid)
        sees[lid] = sees_line(me.email, lines[lid])
    return sees[lid]


def _visible(m, to_emails, me, lines=None, sees=None):
    """M2, M3: a message on a line, only while the person can see the line (its sender and the people it names too: an @ never
    gives sight of a line, and losing sight of it hides its messages); any other, its sender or a person it was delivered to."""
    if m.get("line_id"):
        return _sees_line_id(me, m["line_id"], {} if lines is None else lines, {} if sees is None else sees)
    return m["sender"] == me.email or me.email in to_emails


def _unread(me, lines, sees):
    """M5: the person's deliveries not read, less those on a line they cannot see now (never shown, so never marked read)."""
    with store.get().tx() as c:
        n = dm.unread(c, me.email)
        on_lines = dm.unread_on_lines(c, me.email)
    hidden = sum(1 for _, lid in on_lines if not _sees_line_id(me, lid, lines, sees))
    return max(0, n - hidden)


def _one(mid, me):
    """A message this person may see, with its deliveries; 404 otherwise (never saying it exists)."""
    try:
        mid = int(str(mid).strip())
    except (TypeError, ValueError):
        raise common.Refused(404, "No such message.")
    with store.get().tx() as c:
        m = dm.get(c, [mid]).get(mid)
        to = dm.to_of(c, [mid]).get(mid, []) if m else []
    if m is None or not _visible(m, [e for e, _ in to], me):
        raise common.Refused(404, "No such message.")
    return m, to


# ------------------------------------------------------------------ reading
def _limit(v):
    try:
        n = int(v)
    except (TypeError, ValueError):
        n = PAGE
    return max(1, min(PAGE_MAX, n))


def _before(v):
    try:
        n = int(v)
    except (TypeError, ValueError):
        return None
    return n if n > 0 else None


def box(headers, which="inbox", before=None, limit=PAGE):
    """GET /api/messages?box=inbox|sent&before=<id>&limit=50: {messages, unread, more}, the newest first."""
    me = _me(headers, need=False)
    if not me.on or not me.let_in or not me.email:
        return {"messages": [], "unread": 0, "more": False}
    lim = _limit(limit)
    lines, sees, shown, at = {}, {}, [], _before(before)
    fetch = (dm.sent if which == "sent" else dm.inbox)
    while len(shown) <= lim:       # a message on a line the person cannot see now is left out: pages on until the page is full
        with store.get().tx() as c:
            got = fetch(c, me.email, at, lim)
        shown += [m for m in got[:lim] if not m.get("line_id") or _sees_line_id(me, m["line_id"], lines, sees)]
        if len(got) <= lim:
            break
        at = got[lim - 1]["id"]
    return {"messages": _views(shown[:lim], me, lines), "unread": _unread(me, lines, sees), "more": len(shown) > lim}


def line_box(headers, line_key):
    """GET /api/messages/line/{line_key}: {messages, can_post}: every message on the line, for whoever can see it (403 else)."""
    me = _me(headers, need=False)
    if not me.on or not me.let_in or not me.email:
        return {"messages": [], "can_post": False}
    line = _line_or_404(line_key)
    if not sees_line(me.email, line):
        raise common.Refused(403, "You cannot see this Right cost line.")
    with store.get().tx() as c:
        got = dm.on_line(c, line["id"])
    return {"messages": _views(got, me), "can_post": True}


def people(headers, line_key=None):
    """GET /api/messages/people?line=<key>: the people to pick (on Users and roles, switched on, not the person asking); with a
    line, can_see says who already sees it (the others are refused). everyone: the Admin's choice, with no line."""
    me = _me(headers, need=False)
    if not me.on or not me.let_in or not me.email:
        return {"people": [], "everyone": False}
    line = _line_or_404(line_key) if line_key else None
    if line is not None and not sees_line(me.email, line):
        raise common.Refused(403, "You cannot see this Right cost line.")
    out = []
    for email, p in sorted(_people().items(), key=lambda kv: ((kv[1].get("name") or kv[0]).lower(), kv[0])):
        if email == me.email:
            continue
        out.append({"email": email, "name": p.get("name") or email, "role": p.get("role"), "initials": initials(p.get("name"), email),
                    "can_see": True if line is None else sees_line(email, line)})
    return {"people": out, "everyone": me.admin and line is None}


# ------------------------------------------------------------------ sending
def _emails(v):
    if v is None:
        return []
    if not isinstance(v, list):
        raise common.Refused(400, "Say who to send it to as a list of e-mails. Nothing was sent.")
    return sorted({str(e or "").strip().lower() for e in v if str(e or "").strip()})


def send(headers, body):
    """POST /api/messages {to, everyone, line, text, table, reply_to}: the message, as the screens get it (M1-M8)."""
    me = _me(headers)
    p = body if isinstance(body, dict) else {}
    text = str(p.get("text") or "").strip()
    if len(text) > MAX_TEXT:
        raise common.Refused(400, f"A message holds at most {MAX_TEXT:,} letters; this one has {len(text):,}. Nothing was sent.")
    table = _table_in(p.get("table"))
    if not text and table is None:
        raise common.Refused(400, "Write something or paste a table. Nothing was sent.")
    everyone = bool(p.get("everyone"))
    if everyone and not me.admin:
        raise common.Refused(400, "Only an Admin may send to everyone. Nothing was sent.")
    to = _emails(p.get("to"))
    orig = None
    if p.get("reply_to") not in (None, ""):
        orig, orig_to = _one(p.get("reply_to"), me)
        if not to and not everyone:
            to = sorted(({orig["sender"]} | (set() if orig["everyone"] else {e for e, _ in orig_to})) - {me.email})
    line_key = p.get("line") or (f"Fabric list|{orig['line_id']}" if orig and orig.get("line_id") else None)
    line = _line_or_404(line_key) if line_key else None
    if line is not None and everyone:
        raise common.Refused(400, "A message on a line goes to the people named, not to everyone. Nothing was sent.")
    if line is not None and not sees_line(me.email, line):
        raise common.Refused(403, "You cannot see this Right cost line. Nothing was sent.")
    folks = _people()
    names = _names()
    if everyone:
        rec = sorted(set(folks) - {me.email})
    else:
        missing = [e for e in to if e not in folks]
        if missing:
            raise common.Refused(400, f"{', '.join(missing[:3])} {'is' if len(missing) == 1 else 'are'} not on Users and roles (or switched off). Nothing was sent.")
        if line is not None:
            blind = [e for e in to if not sees_line(e, line)]
            if blind:
                who = ", ".join(names.get(e) or e for e in blind[:3])
                raise common.Refused(400, f"{who} cannot see this line, so cannot be named on it. Nothing was sent.")
        rec = [e for e in to if e != me.email]
    if not rec and line is None:
        raise common.Refused(400, "Pick who to send it to. Nothing was sent.")
    cells, cols = (json.dumps(table[0], ensure_ascii=False), table[1]) if table else (None, 0)
    with store.get().tx(write=dm.KIND) as c:
        mid = dm.add(c, me.email, everyone, line["id"] if line else None, text, cells, len(table[0]) if table else 0, cols,
                     orig["id"] if orig else None, store._now())
        dm.add_to(c, mid, rec)
        m = dm.get(c, [mid])[mid]
        to_rows = dm.to_of(c, [mid])[mid]
    sender = names.get(me.email) or me.email
    title = sender + (f" on {line['code']}" if line and line["code"] else "")
    push(rec, title, push_body(text, len(table[0]) - 1 if table else 0), (f"/#item/{line['key']}" if line else URL), mid)
    return _view(m, to_rows, me, names, {line["id"]: line} if line else {})


def push_body(text, rows):
    """M8: the words cut to PUSH_CUT letters, and " · Table: N rows" when there is a table; never the table itself."""
    t = re.sub(r"\s+", " ", str(text or "")).strip()
    if len(t) > PUSH_CUT:
        t = t[:PUSH_CUT - 1].rstrip() + "…"
    if rows:
        t = (t + " · " if t else "") + f"Table: {rows} {'row' if rows == 1 else 'rows'}"
    return t


def push(emails, title, body, url, mid):
    """M8: a Web Push to each device of these people that turned notifications on, in the background (use())."""
    if not emails:
        return
    payload = {"kind": "message", "title": title[:120], "body": body, "url": url, "tag": f"rightprice-msg-{mid}"}
    if _hooks["background"]:
        threading.Thread(target=_push_now, args=(list(emails), payload), daemon=True, name="rightprice-message-push").start()
    else:
        _push_now(list(emails), payload)


def _push_now(emails, payload):
    import data_notify as dn
    from rules import notify
    try:
        priv, pub = notify.server_key()
        with store.get().tx() as c:
            devs = [d for e in sorted(set(emails)) for d in dn.devices(c, e)]
        for d in devs:
            if d["vapid_key"] != pub:           # made with a key that is gone: it turns on again when next opened
                continue
            out = notify._send(d, payload, PUSH_TTL, priv)
            if out.get("status") in (404, 410):     # the push service no longer knows the device
                with store.get().tx(write=dn.KIND) as c:
                    dn.remove_device(c, d["id"])
    except Exception as e:  # noqa: BLE001 - a push never stops a message (M8): the error log keeps it
        try:
            from foundation import errors
            errors.note(e, source="background: message push", request_id="", who="")
        except Exception:
            pass


def mark_read(headers, body):
    """POST /api/messages/read {ids}: those delivered to this person marked read; {unread}."""
    me = _me(headers)
    ids = (body or {}).get("ids") if isinstance(body, dict) else None
    if not isinstance(ids, list):
        raise common.Refused(400, "Say which messages (ids).")
    if len(ids) > MOST_IDS:
        raise common.Refused(400, f"At most {MOST_IDS} at a time.")
    try:
        ids = [int(i) for i in ids]
    except (TypeError, ValueError):
        raise common.Refused(400, "A message is named by its number.")
    with store.get().tx(write=dm.KIND) as c:
        dm.mark_read(c, me.email, ids, store._now())
    return {"unread": _unread(me, {}, {})}


# ------------------------------------------------------------------ Delete forever (M7)
def delete(headers, mid):
    """DELETE /api/messages/{id} (do:delete_forever, Admin's alone): the message and its deliveries, for good."""
    if not access.enforced():
        raise common.Refused(403, "Turn on user roles to delete anything forever: until then anyone could. Nothing was deleted.")
    try:
        mid = int(str(mid).strip())
    except (TypeError, ValueError):
        raise common.Refused(404, "No such message.")
    n = delete_ids([mid])
    if not n:
        raise common.Refused(404, "That message is no longer there. Nothing was deleted.")
    return {"ok": True}


def delete_ids(ids):
    with store.get().tx(write=dm.KIND) as c:
        return dm.delete(c, ids)


def drop_lines(c, ids):
    """Delete forever of Right cost lines: their messages go too (a write under dm.KIND, which takes no lock: joins any)."""
    return dm.drop_lines(c, ids)


def drop_people(c, emails):
    """Delete forever of people: the deliveries to them go; what they sent stays (as their lines do)."""
    return dm.drop_people(c, emails)


# ------------------------------------------------------------------ Apply to Yarn prices (M9, M10)
def _yarn_message(headers, mid):
    me = _me(headers)
    if not (me.admin and "do:edit_rates" in me.allowed):
        raise common.Refused(403, "Only an Admin may change yarn prices.")
    m, _ = _one(mid, me)
    cells = _cells(m)
    got = yarn_rows(cells) if cells else []
    if not got:
        raise common.Refused(400, "This message's table has no yarn prices (a yarn column and a price column).")
    return me, m, got


def _months():
    from rules import yarn_prices
    this = yarn_prices.this_month()
    y, mo = int(this[:4]), int(this[5:7])
    out = []
    for _ in range(12):
        out.append(f"{y:04d}-{mo:02d}")
        y, mo = (y - 1, 12) if mo == 1 else (y, mo - 1)
    return out


def yarn_preview(headers, mid, month=None):
    """GET /api/messages/{id}/yarn?month=YYYY-MM (Admin): each row's yarn found (by name or a Similar name), the month's price
    now and the change; nothing is saved."""
    from rules import yarn_prices
    _, _, got = _yarn_message(headers, mid)
    month = yarn_prices.month_ok(month or yarn_prices.this_month())
    m = common.get_masters()
    held = {r["key"]: r["rate"] for r in yarn_prices.page(month)["rows"]}
    rows = []
    for _, given, price in got:
        key, via = match(m, given)
        now = held.get(key) if key else None          # the month's price only: a month with none shows no "now" and no change
        change = pct = None
        if now is not None:
            change = round(price - now, 2)
            if not masters.is_rs1(now):
                pct = round((price - now) / now * 100, 1)
        rows.append({"given": given, "price": price, "yarn": key, "via": via, "now": now, "change": change, "pct": pct,
                     "big": pct is not None and abs(pct) > BIG})
    return {"month": month, "months": _months(), "rows": rows}


def yarn_apply(headers, mid, body):
    """POST /api/messages/{id}/yarn (Admin) {month, rows: [{given, price, yarn | null, add_new}]}: the ticked rows saved to Yarn
    prices through the page's own rule, all or nothing; {saved, added, version}. A row with no yarn picked and not "Add as new"
    is not saved."""
    from rules import yarn_prices
    me, m, got = _yarn_message(headers, mid)
    p = body if isinstance(body, dict) else {}
    month = yarn_prices.month_ok(p.get("month") or yarn_prices.this_month())
    rows = p.get("rows")
    if not isinstance(rows, list) or not rows:
        raise common.Refused(400, "Tick the rows to save first. Nothing was saved.")
    if len(rows) > MAX_ROWS:
        raise common.Refused(400, f"At most {MAX_ROWS} rows at a time. Nothing was saved.")
    # each row's price is the message's own (its table), never the one sent with the request; a name not in the table is refused
    given_price = {}
    for _, g, pr in got:
        given_price.setdefault(masters.name_key(g), pr)
    yarns = common.get_masters()
    take = []
    for n, r in enumerate(rows, start=1):
        if not isinstance(r, dict):
            raise common.Refused(400, "Each row is {given, price, yarn, add_new}. Nothing was saved.")
        given, yarn = str(r.get("given") or "").strip(), str(r.get("yarn") or "").strip()
        price = given_price.get(masters.name_key(given)) if given else None
        if price is None:
            raise common.Refused(400, f"Row {n}: \"{given}\" is not a yarn price in this message. Nothing was saved.")
        if not yarn and not r.get("add_new"):
            continue
        if not yarn:            # "Add as new" of a yarn the list has (by Yarn or a Similar name): its price alone, never its other columns
            yarn = masters.find_yarn(yarns, given) or ""
        if yarn:
            take.append({"row": n, "Yarn": yarn, "Rs/kg": price, "price_only": True})
            continue
        found = yarn_prices.read_name(given)
        if found is None:
            raise common.Refused(400, f"Row {n}: the count of \"{given}\" does not read, so it cannot be added. Pick a yarn of the list. "
                                      "Nothing was saved.")
        comp, count, c = found
        take.append({"row": n, "Yarn": given, "Similar names": "", "Composition": comp, "Count": count,
                     "Resultant count in Ne": round(float(c["ne"]), 2), "Rs/kg": price, "Dye charge": yarn_prices.TBA})
    if not take:
        raise common.Refused(400, "No row has a yarn picked or Add as new. Nothing was saved.")
    names = _names()
    sender = names.get(m["sender"]) or m["sender"]
    note = f"From {sender}'s message"
    at = store._now()

    def guard(c):           # in the save's own transaction, under the rate master's lock: one Apply a month per message
        done = dm.applied_to(c, m["id"], month)
        if done:
            raise common.Refused(400, f"Already applied to {yarn_prices.label(month)} by {names.get(done[0]) or done[0]}. Nothing was saved.")

    def record(c, out, version):
        if not dm.add_applied(c, m["id"], month, me.email, at, out.get("taken", 0), version):
            raise common.Refused(400, f"Already applied to {yarn_prices.label(month)}. Nothing was saved.")
        dm.set_applied(c, m["id"], me.email, at, out.get("taken", 0), version)

    out = yarn_prices.save_rows(month, take, me.email, f"{note}: Yarn prices {yarn_prices.label(month)}, {len(take)} saved",
                                f"from {sender}'s message,", {"message": m["id"]}, guard=guard, done=record)
    return {"saved": out.get("taken", 0), "added": out.get("added", 0), "version": out.get("rate_version"), "note": note}
