"""Messages between people (GP, 18 Dec 2026; rules/messages.py, BE-Messages): the server's checks, on made-up people, a made-up
line and a made-up table only. Called by check_server.py's part "messages" with one line.

Checked: send and each person's inbox (unread first); a third person sees nothing; Everyone is an Admin's alone; the limits
(2,001 letters, a heading and 201 rows, 16 columns, a 201-letter cell, nobody named, a person not on Users and roles); read marks and the
unread count; a reply goes back to the sender; a line's @ list offers only who sees the line and the server refuses the rest;
Web Push to the recipient's device with the words cut and "Table: N rows", never the table (a fake push service); a yarn table's
preview by name, by Similar name and not found; Apply writes one rate version noted "From <sender>'s message", Admin's alone, at
the message's own prices, once a month per message, "Add as new" of a listed yarn its price alone; a line's message leaves the
inbox of one who no longer sees the line;
Admin's Delete forever (one message, a line's messages, a person's deliveries). The rates are put back after (RATES_PUT_BACK)."""
import json
import os

GP, ADM, AMY, BEN, VIC = ("gp@example.com", "mia.admin@example.com", "amy.buyer@example.com", "ben.buyer@example.com",
                          "vic.viewer@example.com")
MILL = "MU Message Mill"        # made up


def h(email):
    return {"X-MS-CLIENT-PRINCIPAL-NAME": email}


def run(c, check, server):
    """The screens are people's here (as checks/share_checks.py): the caller is cleared for the part."""
    from rules import access, messages, notify
    mark = access.assistant_as(None)
    os.environ["RIGHTPRICE_ADMINS"] = GP
    messages.use(background=False)
    try:
        _run(c, check, "Messages:")
    finally:
        messages.use()
        notify.use()
        os.environ.pop("RIGHTPRICE_ADMINS", None)
        access.assistant_reset(mark)


def _run(c, check, k):  # noqa: C901
    import masters
    import store
    from cryptography.hazmat.primitives.asymmetric import ec
    from rules import common, notify, webpush, yarn_prices
    for email, name, role in ((ADM, "Mia Admin", "Admin"), (AMY, "Amy Buyer", "Buyer"), (BEN, "Ben Buyer", "Buyer"),
                              (VIC, "Vic Viewer", "Viewer")):
        c.post("/api/users/add", json={"email": email, "name": name, "role": role}, headers=h(GP))

    def send(who, **body):
        return c.post("/api/messages", json=dict({"to": [], "everyone": False, "line": None, "text": "", "table": None, "reply_to": None},
                                                 **body), headers=h(who))

    def box(who, which="inbox"):
        return c.get("/api/messages", params={"box": which}, headers=h(who)).json()

    def ids(who, which="inbox"):
        return [m["id"] for m in box(who, which)["messages"]]

    # ---------------------------------------------------------------- the fake push service and Ben's device
    from checks.notify_checks import FakePush
    fake = FakePush(webpush)
    notify.use(post=fake.post)
    ua, auth = ec.generate_private_key(ec.SECP256R1()), os.urandom(16)
    ep = "https://fcm.googleapis.com/fcm/send/made-up-message-device"
    on = c.post("/api/notifications/yarn/on", headers=h(BEN), json={"subscription": {"endpoint": ep, "keys": {
        "p256dh": webpush.b64u(webpush.public_bytes(ua.public_key())), "auth": webpush.b64u(auth)}}, "public_key": notify.server_key()[1]})
    check(f"{k} (set up) Ben's made-up device turned on for notifications", on.status_code == 200, on.text[:200])

    # ---------------------------------------------------------------- send, inbox, privacy
    u0 = box(BEN)["unread"]
    words = "Hello @Ben Buyer, " + "the new yarn prices are in. " * 12          # over 180 letters: cut in the push
    r = send(AMY, to=[BEN], text=words, table=[["Mill", "Note"], ["MU A", "x"], ["MU B", "y"]])
    m1 = r.json() if r.status_code == 200 else {}
    check(f"{k} Amy sends Ben a message with a 3-row table: the answer is the message as the screens get it",
          r.status_code == 200 and m1["from"] == {"email": AMY, "name": "Amy Buyer", "initials": "AB"} and m1["to"] == [{"email": BEN, "name": "Ben Buyer"}]
          and m1["table"] == {"rows": [["Mill", "Note"], ["MU A", "x"], ["MU B", "y"]], "cols": 2, "total_rows": 3} and m1["everyone"] is False
          and m1["line"] is None and m1["yarn"] is None and m1["can_apply"] is False and m1["can_delete"] is False and m1["reply_to"] is None,
          r.text[:300])
    bb = box(BEN)
    check(f"{k} it is in Ben's inbox, not read, and his unread count went up by 1; it is in Amy's sent box, read",
          bb["messages"] and bb["messages"][0]["id"] == m1.get("id") and bb["messages"][0]["read"] is False and bb["unread"] == u0 + 1
          and m1.get("id") in ids(AMY, "sent") and m1.get("id") not in ids(AMY), str(bb)[:300])
    pushed = fake.to(ep)
    got = json.loads(webpush.decrypt(pushed[-1][2], ua, auth)) if pushed else {}
    check(f"{k} Ben's device got one Web Push: title Amy's name, the words cut to 180 letters, then \" · Table: 2 rows\" (the rows under the heading), never the table",
          len(pushed) == 1 and got.get("title") == "Amy Buyer" and got.get("body", "").endswith("… · Table: 2 rows")
          and len(got["body"].split(" · Table")[0]) <= messages_cut() and "MU A" not in got["body"] and got.get("kind") == "message",
          str(got)[:300])
    third = [ids(VIC), c.post("/api/messages", json={"reply_to": m1.get("id"), "text": "me too"}, headers=h(VIC)).status_code,
             c.get(f"/api/messages/{m1.get('id')}/yarn", headers=h(VIC)).status_code]
    check(f"{k} a third person (Vic) does not see it: not in his inbox, a reply to it is 404, as is anything about it",
          m1.get("id") not in third[0] and third[1] == 404 and third[2] in (403, 404), str(third[1:]))

    # ---------------------------------------------------------------- Everyone, the limits
    ev_b = send(AMY, everyone=True, text="To all")
    ev_a = send(ADM, everyone=True, text="Team: new rates from Monday")
    eid = ev_a.json().get("id") if ev_a.status_code == 200 else None
    check(f"{k} Everyone: refused for a Buyer (400, plain words); an Admin's lands in every inbox (Amy, Ben, Vic), not the Admin's own",
          ev_b.status_code == 400 and "Admin" in ev_b.json().get("error", "") and ev_a.status_code == 200 and ev_a.json()["everyone"] is True
          and ev_a.json()["to"] == [] and all(eid in ids(p) for p in (AMY, BEN, VIC)) and eid not in ids(ADM), ev_b.text[:200])
    pe = c.get("/api/messages/people", headers=h(AMY)).json()
    pa = c.get("/api/messages/people", headers=h(ADM)).json()
    check(f"{k} the people to pick: everyone on Users and roles but the person asking; the Everyone choice for an Admin only",
          pe["everyone"] is False and pa["everyone"] is True and {p["email"] for p in pe["people"]} >= {ADM, BEN, VIC}
          and AMY not in {p["email"] for p in pe["people"]} and all(p["can_see"] for p in pe["people"]), str(pe)[:300])
    lim = {"2,001 letters": send(AMY, to=[BEN], text="x" * 2001),
           "a heading and 201 rows": send(AMY, to=[BEN], text="t", table=[["a", "b"]] * 202),
           "16 columns": send(AMY, to=[BEN], text="t", table=[[str(i) for i in range(16)]]),
           "a 201-letter cell": send(AMY, to=[BEN], text="t", table=[["y" * 201]]),
           "nothing written": send(AMY, to=[BEN], text="   "),
           "nobody named": send(AMY, text="hello"),
           "someone not on Users and roles": send(AMY, to=["nobody@example.com"], text="hello")}
    ok_max = send(AMY, to=[BEN], text="x" * 2000, table=[[str(i) for i in range(15)]] * 201)
    check(f"{k} limits refused (400, plain words in \"error\"): " + ", ".join(lim) + "; 2,000 letters and a heading with 200 rows under it x 15 columns are taken",
          all(x.status_code == 400 and x.json().get("error") for x in lim.values()) and ok_max.status_code == 200
          and ok_max.json()["table"]["total_rows"] == 201 and "Use Upload" in lim["a heading and 201 rows"].json()["error"],
          str({n: x.status_code for n, x in lim.items()}) + ok_max.text[:100])

    # ---------------------------------------------------------------- read, reply
    mine = ids(BEN)
    rd = c.post("/api/messages/read", json={"ids": mine}, headers=h(BEN))
    check(f"{k} Ben opens his list: the shown ones are marked read, his unread count is 0, each shows read",
          rd.status_code == 200 and rd.json() == {"unread": 0} and box(BEN)["unread"] == 0 and all(m["read"] for m in box(BEN)["messages"]),
          rd.text[:200])
    fake.got.clear()
    rp = send(BEN, reply_to=m1.get("id"), text="Thanks @Amy Buyer")
    rid = rp.json().get("id") if rp.status_code == 200 else None
    re_all = send(BEN, reply_to=eid, text="Noted")
    check(f"{k} a reply with nobody named goes to the original's sender (Amy) with reply_to; a reply to an Admin's Everyone message "
          "goes to that Admin only",
          rp.status_code == 200 and rp.json()["to"] == [{"email": AMY, "name": "Amy Buyer"}] and rp.json()["reply_to"] == m1.get("id")
          and rid in ids(AMY) and box(AMY)["unread"] >= 1 and re_all.status_code == 200 and [p["email"] for p in re_all.json()["to"]] == [ADM]
          and not fake.to(ep), rp.text[:200] + re_all.text[:200])

    # ---------------------------------------------------------------- a Right cost line
    line_id = str(c.post("/api/list/add", json=dict(masters.EXAMPLE_ROW, **{"Supplier": MILL, "Fabric code": "MU-MSG-1"}),
                         headers=h(AMY)).json()["id"])
    key = f"Fabric list|{line_id}"
    pl = {p["email"]: p["can_see"] for p in c.get("/api/messages/people", params={"line": key}, headers=h(AMY)).json()["people"]}
    blind = send(AMY, line=key, to=[BEN], text="@Ben Buyer look at this")
    ok_line = send(AMY, line=key, to=[ADM], text="@Mia Admin please check")
    lid = ok_line.json().get("id") if ok_line.status_code == 200 else None
    check(f"{k} on Amy's line the @ list marks who can see it (Mia the Admin yes; Ben and Vic no); naming Ben is refused (400), "
          "naming Mia is sent, with the line's code",
          pl.get(ADM) is True and pl.get(BEN) is False and pl.get(VIC) is False and blind.status_code == 400
          and "cannot see this line" in blind.json().get("error", "") and ok_line.status_code == 200
          and ok_line.json()["line"] == {"key": key, "code": "MU-MSG-1", "title": ok_line.json()["line"]["title"]}, blind.text[:200])
    lb = {e: c.get(f"/api/messages/line/{key}", headers=h(e)) for e in (AMY, ADM, BEN)}
    check(f"{k} the line's messages: read by Amy and the Admin (can_post), 403 for Ben who cannot see the line; it is in Mia's inbox",
          lb[AMY].status_code == 200 and [m["id"] for m in lb[AMY].json()["messages"]] == [lid] and lb[AMY].json()["can_post"] is True
          and lb[ADM].status_code == 200 and lb[BEN].status_code == 403 and lid in ids(ADM) and lid not in ids(BEN), str({e: r.status_code for e, r in lb.items()}))
    sh = c.post("/api/lines/share", json={"keys": [key], "emails": [VIC]}, headers=h(GP))
    pl2 = {p["email"]: p["can_see"] for p in c.get("/api/messages/people", params={"line": key}, headers=h(AMY)).json()["people"]}
    vic_line = send(AMY, line=key, to=[VIC], text="@Vic Viewer shared with you")
    check(f"{k} once the Admin shares the line with Vic, Vic can see it: offered, named, and he reads the line's messages",
          sh.status_code == 200 and pl2.get(VIC) is True and vic_line.status_code == 200
          and c.get(f"/api/messages/line/{key}", headers=h(VIC)).status_code == 200, vic_line.text[:200])
    vlid = vic_line.json().get("id") if vic_line.status_code == 200 else None
    vu0 = box(VIC)["unread"]
    un = c.post("/api/lines/unshare", json={"keys": [key], "emails": [VIC]}, headers=h(GP))
    gone = [vlid in ids(VIC), c.post("/api/messages", json={"reply_to": vlid, "text": "still here?"}, headers=h(VIC)).status_code,
            box(VIC)["unread"], c.get(f"/api/messages/line/{key}", headers=h(VIC)).status_code]
    check(f"{k} once the line is no longer shared with Vic, its message to him leaves his inbox and his unread count, a reply to it "
          "is 404 and the line's messages 403; Amy (its owner) still has it",
          un.status_code == 200 and gone[0] is False and gone[1] == 404 and gone[2] == vu0 - 1 and gone[3] == 403
          and vlid in ids(AMY, "sent"), f"{un.status_code} {gone} {vu0}")

    # ---------------------------------------------------------------- a yarn table: preview and Apply
    now = yarn_prices.this_month()
    st = yarn_prices.page(now)["stamp"]
    sim = c.post(f"/api/yarn-prices/{now}", json={"based_on": st, "changes": [{"key": "Cotton 50S", "similar": "MU C50"}]}, headers=h(GP))
    table = [["Yarn", "Rs/kg"], ["Cotton 60S", "Rs 700"], ["mu c50", "555"], ["Cotton 44S", "1,234/kg"]]
    ys = send(AMY, to=[ADM], text="This week's yarn prices", table=table)
    yid = ys.json().get("id") if ys.status_code == 200 else None
    adm_view = next((m for m in box(ADM)["messages"] if m["id"] == yid), {})
    check(f"{k} a table with a Yarn and a Rs/kg column has yarn prices: \"2 found · 1 new\"; Apply offered to the Admin only",
          sim.status_code == 200 and ys.status_code == 200 and ys.json()["yarn"] == {"found": 2, "new": 1} and ys.json()["can_apply"] is False
          and adm_view.get("can_apply") is True and adm_view.get("can_delete") is True, ys.text[:200] + sim.text[:100])
    pv = c.get(f"/api/messages/{yid}/yarn", headers=h(ADM))
    rows = {x["given"]: x for x in pv.json().get("rows", [])} if pv.status_code == 200 else {}
    month_had = {r["key"]: r["rate"] for r in yarn_prices.page(now)["rows"]}.get("Cotton 60S")
    check(f"{k} the preview finds Cotton 60S by its name, \"mu c50\" by its Similar name (Cotton 50S), Cotton 44S not at all; a month "
          "with no price for the yarn shows no price now and no change (not today's yarn-list price); this month first in the months",
          pv.status_code == 200 and pv.json()["month"] == now and pv.json()["months"][0] == now
          and rows.get("Cotton 60S", {}).get("yarn") == "Cotton 60S" and rows["Cotton 60S"]["via"] == "name" and rows["Cotton 60S"]["price"] == 700
          and rows.get("mu c50", {}).get("yarn") == "Cotton 50S" and rows["mu c50"]["via"] == "similar"
          and rows.get("Cotton 44S", {}).get("yarn") is None and rows["Cotton 44S"]["price"] == 1234
          and month_had is None and rows["Cotton 60S"]["now"] is None and rows["Cotton 60S"]["change"] is None,
          pv.text[:400])
    body = {"month": now, "rows": [{"given": "Cotton 60S", "price": 999, "yarn": "Cotton 60S", "add_new": False},     # 999: ignored
                                   {"given": "mu c50", "price": 555, "yarn": "Cotton 50S", "add_new": False},
                                   {"given": "Cotton 44S", "price": 1234, "yarn": None, "add_new": True}]}
    refused = [c.get(f"/api/messages/{yid}/yarn", headers=h(AMY)).status_code, c.post(f"/api/messages/{yid}/yarn", json=body, headers=h(AMY)).status_code]

    def versions():
        return store.get()._read(lambda cc: cc.all("SELECT id, reason FROM rate_version ORDER BY id"))
    v0 = versions()
    ap = c.post(f"/api/messages/{yid}/yarn", json=body, headers=h(ADM))
    v1 = versions()
    common._cache.pop("#rates", None)
    held = {r["key"]: r for r in yarn_prices.page(now)["rows"]}
    check(f"{k} Apply is the Admin's alone (Amy 403 for the preview and the save); the Admin's Save writes ONE rate version noted "
          "\"From Amy Buyer's message\": Cotton 60S Rs 700 (the message's price, not the 999 the request sent) and Cotton 50S Rs 555 "
          "this month, Cotton 44S added at Rs 1,234",
          refused == [403, 403] and ap.status_code == 200 and ap.json()["saved"] == 3 and ap.json()["added"] == 1
          and len(v1) == len(v0) + 1 and ap.json()["version"] == v1[-1][0] and v1[-1][1].startswith("From Amy Buyer's message")
          and held.get("Cotton 60S", {}).get("rate") == 700 and held.get("Cotton 50S", {}).get("rate") == 555
          and held.get("Cotton 44S", {}).get("rate") == 1234, f"{refused} {ap.text[:300]}")
    pv2 = {x["given"]: x for x in c.get(f"/api/messages/{yid}/yarn", headers=h(ADM)).json().get("rows", [])}
    check(f"{k} once the month has the price, the preview shows it now with the change (Cotton 60S: Rs 700 now, change 0)",
          pv2.get("Cotton 60S", {}).get("now") == 700 and pv2["Cotton 60S"]["change"] == 0, str(pv2.get("Cotton 60S")))
    shown = {e: next((m for m in box(e, w)["messages"] if m["id"] == yid), {}) for e, w in ((AMY, "sent"), (ADM, "inbox"))}
    check(f"{k} the message then shows \"Applied by Mia Admin\" with the count, to its sender and the Admin",
          all((shown[e].get("applied") or {}).get("by") == "Mia Admin" and shown[e]["applied"]["count"] == 3 for e in shown), str(shown)[:300])
    twice = c.post(f"/api/messages/{yid}/yarn", json=body, headers=h(ADM))
    check(f"{k} a second Apply of the same message to the same month is refused (400, \"Already applied to <month> by Mia Admin\"); "
          "no version written",
          twice.status_code == 400 and twice.json().get("error", "").startswith(f"Already applied to {yarn_prices.label(now)} by Mia Admin")
          and len(versions()) == len(v1), twice.text[:200])
    y, mo = int(now[:4]), int(now[5:7])
    last = f"{y - 1:04d}-12" if mo == 1 else f"{y:04d}-{mo - 1:02d}"
    other = c.post(f"/api/messages/{yid}/yarn", json={"month": last, "rows": [{"given": "Cotton 60S", "price": 700, "yarn": "Cotton 60S",
                                                                                "add_new": False}]}, headers=h(ADM))
    check(f"{k} the same message applied to another month is allowed",
          other.status_code == 200 and other.json()["saved"] == 1, other.text[:200])
    nothing = c.post(f"/api/messages/{yid}/yarn", json={"month": last, "rows": [{"given": "Cotton 44S", "price": 1, "yarn": None, "add_new": False}]},
                     headers=h(ADM))
    bad = c.post(f"/api/messages/{yid}/yarn", json={"month": last, "rows": [{"given": "MU Mystery", "price": 300, "yarn": None, "add_new": True}]},
                 headers=h(ADM))
    check(f"{k} a row with no yarn picked and not Add as new is not saved (400: nothing to save); a name that is not in the message "
          "is refused (400); no version written for either",
          nothing.status_code == 400 and bad.status_code == 400 and "not a yarn price in this message" in bad.json().get("error", "")
          and len(versions()) == len(v1), nothing.text[:150] + bad.text[:150])

    def yarn_row(name):
        common._cache.pop("#rates", None)
        yr = common.get_masters()["Yarn_Rates"]
        hit = yr[yr["Yarn key"].astype(str) == name]
        return {col: str(hit.iloc[0][col]) for col in ("Blend", "Count", "Count Ne (resultant)", "Similar names", "Dye charge")
                if col in hit.columns} if len(hit) else None
    before60 = yarn_row("Cotton 60S")
    ys2 = send(AMY, to=[ADM], text="One more", table=[["Yarn", "Rs/kg"], ["Cotton 60S", "710"]])
    y2 = ys2.json().get("id") if ys2.status_code == 200 else None
    an = c.post(f"/api/messages/{y2}/yarn", json={"month": now, "rows": [{"given": "Cotton 60S", "price": 710, "yarn": None, "add_new": True}]},
                headers=h(ADM))
    common._cache.pop("#rates", None)
    check(f"{k} \"Add as new\" of a yarn the list has (Cotton 60S) changes its price alone: nothing added, its Blend, Count, Ne, "
          "Similar names and Dye charge as they were",
          an.status_code == 200 and an.json()["saved"] == 1 and an.json()["added"] == 0 and before60 is not None
          and yarn_row("Cotton 60S") == before60
          and {r["key"]: r for r in yarn_prices.page(now)["rows"]}.get("Cotton 60S", {}).get("rate") == 710, f"{an.text[:200]} {before60}")
    no_yarn = c.get(f"/api/messages/{m1.get('id')}/yarn", headers=h(ADM))
    check(f"{k} a table with no yarn prices: Apply refused (404 to the Admin, who was not sent it; 400 to one who was)",
          no_yarn.status_code in (400, 404), no_yarn.text[:150])

    # ---------------------------------------------------------------- Delete forever
    dels = [c.delete(f"/api/messages/{rid}", headers=h(e)).status_code for e in (AMY, BEN)]
    da = c.delete(f"/api/messages/{rid}", headers=h(ADM))
    again = c.delete(f"/api/messages/{rid}", headers=h(ADM))
    m1_after = next((m for m in box(AMY, "sent")["messages"] if m["id"] == m1.get("id")), None)
    check(f"{k} Delete forever: refused for Buyers (403); the Admin's one click deletes it (gone from Amy's inbox and Ben's sent), "
          "a second time 404; the message it answered stays",
          dels == [403, 403] and da.status_code == 200 and da.json() == {"ok": True} and again.status_code == 404
          and rid not in ids(AMY) and rid not in ids(BEN, "sent") and m1_after is not None, f"{dels} {da.text[:100]} {again.status_code}")
    dl = c.post("/api/delete-forever", json={"kind": "line", "ids": [line_id]}, headers=h(GP))
    n_line = store.get()._read(lambda cc: cc.one("SELECT count(*) FROM message WHERE line_id = %s", (line_id,))[0])
    dp = c.post("/api/delete-forever", json={"kind": "person", "ids": [VIC]}, headers=h(GP))
    n_vic = store.get()._read(lambda cc: cc.one("SELECT count(*) FROM message_to WHERE email = %s", (VIC,))[0])
    dm_ = c.post("/api/delete-forever", json={"kind": "message", "ids": [eid]}, headers=h(GP))
    check(f"{k} Delete forever of the line takes its messages; of Vic, the messages delivered to him; kind \"message\" deletes one",
          dl.status_code == 200 and n_line == 0 and dp.status_code == 200 and n_vic == 0 and dm_.status_code == 200
          and eid not in ids(AMY), f"{dl.status_code} {n_line} {dp.status_code} {n_vic} {dm_.text[:120]}")

    # ---------------------------------------------------------------- put back (the rate master: RATES_PUT_BACK; the month's prices here)
    with store.get().tx(write="dated") as tx:
        # the rows these checks entered go first, then the ones they replaced come back (the other way round, a replaced
        # row comes back beside its live replacement and the database refuses it: one live row a yarn and month)
        tx.run("DELETE FROM yarn_rate_dated WHERE entered_by = %s", (ADM,))
        tx.run("UPDATE yarn_rate_dated SET removed_at = NULL, removed_by = NULL, removed_why = NULL WHERE removed_by = %s "
               "AND removed_why = 'replaced'", (ADM,))
    common._cache.pop("#rates", None)


def messages_cut():
    from rules import messages
    return messages.PUSH_CUT
