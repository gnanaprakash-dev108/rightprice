"""Admin may delete anything forever (GP, 15-16 Dec 2026; rules/delete_forever.py): the server's checks, on made-up people and
made-up rows only. Admin deletes each kind; a Rates editor, a Buyer and a Viewer get 403 and hold no permission for it (the
pages show the control by that permission alone); user roles off refuses it; the rates in use and the last admin are never
deleted; Qlty-1 is the same before and after. Called by check_server.py's part "delete_forever" with one line."""
import os

ADM, RATES, BUYER, VIEW, GONE, GP = ("dee.admin@example.com", "rae.rates@example.com", "bo.buyer@example.com",
                                     "val.viewer@example.com", "gus.gone@example.com", "gp@example.com")
MILL = "MU Delete Forever Mill"          # made up
URL = "/api/delete-forever"


def h(email):
    return {"X-MS-CLIENT-PRINCIPAL-NAME": email}


def run(c, check, server):
    """The screens are people's here (as checks/per_person_checks.py): the caller is cleared for the part."""
    from rules import access
    mark = access.assistant_as(None)
    import masters
    k = "Delete forever:"
    before = round(c.post("/api/cost", json=masters.EXAMPLE_ROW).json()["total_per_m"], 2)
    off = c.post(URL, json={"kind": "line", "ids": ["1"]})
    check(f"{k} refused while user roles are off (then anyone could), nothing deleted", off.status_code == 403 and "user roles" in off.json().get("detail", ""), str(off.status_code))
    os.environ["RIGHTPRICE_ADMINS"] = GP
    try:
        _run(c, check, k)
    finally:
        os.environ.pop("RIGHTPRICE_ADMINS", None)
        access.assistant_reset(mark)
    after = round(c.post("/api/cost", json=masters.EXAMPLE_ROW).json()["total_per_m"], 2)
    check(f"{k} Qlty-1 is the same before and after every kind deleted (Rs {before})", after == before, f"{before} -> {after}")


def _run(c, check, k):  # noqa: C901
    import store
    import masters
    from rules import access
    for email, name, role in ((ADM, "Dee Admin", "Admin"), (RATES, "Rae Rates", "Rates editor"), (BUYER, "Bo Buyer", "Buyer"),
                              (VIEW, "Val Viewer", "Viewer"), (GONE, "Gus Gone", "Buyer")):
        c.post("/api/users/add", json={"email": email, "name": name, "role": role}, headers=h(GP))

    # ---------------------------------------------------------------- who
    check(f"{k} do:delete_forever is Admin's alone (fixed): no other role holds it, the AI assistant's role holds it as Admin's",
          "do:delete_forever" in access.FIXED and "do:delete_forever" in access.DEFAULTS[access.ADMIN]
          and not any("do:delete_forever" in access.DEFAULTS[r] for r in (access.RATES, access.BUYER, access.VIEWER)), "")
    mes = {e: c.get("/api/me", headers=h(e)).json() for e in (ADM, RATES, BUYER, VIEW)}
    check(f"{k} /api/me: Admin is allowed it (the pages show Delete forever), Rates editor, Buyer and Viewer are not (no control)",
          "do:delete_forever" in mes[ADM]["allowed"] and not any("do:delete_forever" in mes[e]["allowed"] for e in (RATES, BUYER, VIEW)),
          str({e: "do:delete_forever" in m["allowed"] for e, m in mes.items()}))
    line = c.post("/api/list/add", json=dict(masters.EXAMPLE_ROW, **{"Fabric code": "MU-DEL-1", "Supplier": MILL}), headers=h(BUYER)).json()["id"]
    refused = {e: c.post(URL, json={"kind": "line", "ids": [line]}, headers=h(e)).status_code for e in (RATES, BUYER, VIEW)}
    check(f"{k} a Rates editor, a Buyer (the line's owner) and a Viewer get 403", set(refused.values()) == {403}, str(refused))
    bad = [c.post(URL, json=p, headers=h(ADM)).status_code for p in ({"kind": "everything", "ids": [1]}, {"kind": "line", "ids": []},
                                                                     {"kind": "rate_version", "ids": ["x"]}, {"kind": "step", "ids": ["x"]})]
    check(f"{k} an unknown kind, no ids, a bad number or a step without its key are refused (400)", bad == [400] * 4, str(bad))

    # ---------------------------------------------------------------- a Right cost line, with its step, status and alert mark
    key = f"Fabric list|{line}"
    c.post("/api/negotiations/event", json={"key": key, "kind": "Mill's quote", "price": 250, "code": "MU-DEL-1", "supplier": MILL}, headers=h(ADM))
    c.post("/api/item-status", json={"changes": {key: {"status": "To negotiate", "remarks": "made up"}}}, headers=h(ADM))

    def count(sql, args):
        return store.get()._read(lambda cc: cc.one(sql, args)[0])
    held = (count("SELECT count(*) FROM quote WHERE legacy_id = %s", (line,)), count("SELECT count(*) FROM negotiation_step WHERE negotiation_key = %s", (key,)),
            count("SELECT count(*) FROM item_status WHERE key = %s", (key,)))
    r = c.post(URL, json={"kind": "line", "ids": [line]}, headers=h(ADM))
    gone = (count("SELECT count(*) FROM quote WHERE legacy_id = %s", (line,)), count("SELECT count(*) FROM calc_row WHERE quote_id = %s", (line,)),
            count("SELECT count(*) FROM negotiation_step WHERE negotiation_key = %s", (key,)), count("SELECT count(*) FROM negotiation WHERE key = %s", (key,)),
            count("SELECT count(*) FROM item_status WHERE key = %s", (key,)), count("SELECT count(*) FROM item_status_change WHERE key = %s", (key,)),
            count("SELECT count(*) FROM quote_history WHERE quote_id = %s", (line,)))
    seen = [x for x in c.get("/api/costs", headers=h(ADM)).json().get("rows", []) if str(x.get("id")) == str(line) and x.get("source") == "Fabric list"]
    check(f"{k} Admin deletes another person's Right cost line: the row, its step, its status and remarks, its history go; Right cost no longer lists it",
          r.status_code == 200 and r.json()["deleted"] == 1 and held[0] >= 1 and held[1] == 1 and held[2] == 1 and gone == (0,) * 7 and not seen,
          f"{r.status_code} {r.text[:200]} held {held} left {gone} listed {len(seen)}")
    again = c.post(URL, json={"kind": "line", "ids": [line]}, headers=h(ADM))
    check(f"{k} a line already gone: 404, nothing deleted", again.status_code == 404, str(again.status_code))

    # ---------------------------------------------------------------- a tracker step (recorded, and one already removed)
    line2 = c.post("/api/list/add", json=dict(masters.EXAMPLE_ROW, **{"Fabric code": "MU-DEL-2", "Supplier": MILL}), headers=h(ADM)).json()["id"]
    key2 = f"Fabric list|{line2}"
    for p in (250, 240):
        c.post("/api/negotiations/event", json={"key": key2, "kind": "Mill's quote", "price": p, "code": "MU-DEL-2", "supplier": MILL}, headers=h(ADM))
    steps = c.get("/api/negotiations", headers=h(ADM)).json()["items"][key2]["events"]
    c.post("/api/negotiations/remove", json={"key": key2, "id": steps[0]["id"]}, headers=h(ADM))
    r1 = c.post(URL, json={"kind": "step", "ids": [{"key": key2, "id": steps[1]["id"]}]}, headers=h(ADM))
    r2 = c.post(URL, json={"kind": "step", "ids": [{"key": key2, "id": steps[0]["id"]}]}, headers=h(ADM))
    left = count("SELECT count(*) FROM negotiation_step WHERE negotiation_key = %s", (key2,))
    check(f"{k} Admin deletes a tracker step, and one removed before (the Log keeps neither)",
          r1.status_code == 200 and r2.status_code == 200 and left == 0, f"{r1.status_code} {r2.status_code} left {left}")
    c.post(URL, json={"kind": "line", "ids": [line2]}, headers=h(ADM))

    # ---------------------------------------------------------------- a mill's card, with its versions
    import data_mill_cards as dmc
    from rules import mill_cards
    mk = "mu delete forever mill"
    with store.get().tx(write=dmc.KIND) as cc:
        dmc.add(cc, mk, MILL, {}, False, "added", "", "made up", None, ADM, store._now())
        dmc.add(cc, mk, MILL, {}, False, "chip saved", "", "made up", None, ADM, store._now())
    mill_cards.forget()
    r = c.post(URL, json={"kind": "mill_card", "ids": [mk]}, headers=h(ADM))
    check(f"{k} Admin deletes a mill's card with every version of it",
          r.status_code == 200 and r.json()["deleted"] == 1 and count("SELECT count(*) FROM mill_card_version WHERE mill_key = %s", (mk,)) == 0
          and mk not in mill_cards.cards(), f"{r.status_code} {r.text[:200]}")

    # ---------------------------------------------------------------- an upload (a batch of the Uploads page), and one still read
    import data_uploads as du
    with store.get().tx(write=du.WRITE) as cc:
        done = du.add(cc, {"object": "Fabric list", "filename": "MU delete.xlsx", "status": "completed", "uploaded_by": ADM, "owner_email": ADM, "uploaded_at": store._now()})
        busy = du.add(cc, {"object": "Fabric list", "filename": "MU busy.xlsx", "status": "working", "uploaded_by": ADM, "owner_email": ADM, "uploaded_at": store._now()})
    r = c.post(URL, json={"kind": "upload", "ids": [f"U-{done:04d}"]}, headers=h(ADM))
    rb = c.post(URL, json={"kind": "upload", "ids": [busy]}, headers=h(ADM))
    check(f"{k} Admin deletes an upload (its batch ID); one still being read is refused (409)",
          r.status_code == 200 and count("SELECT count(*) FROM upload_log WHERE id = %s", (done,)) == 0 and rb.status_code == 409
          and count("SELECT count(*) FROM upload_log WHERE id = %s", (busy,)) == 1, f"{r.status_code} {rb.status_code}")
    with store.get().tx(write=du.WRITE) as cc:
        cc.run("DELETE FROM upload_log WHERE id = %s", (busy,))

    # ---------------------------------------------------------------- a purchase file: its lines go, an older file's line it marked comes back
    with store.get().tx(write="purchases") as cc:
        ups = []
        for name, at in (("MU older.xlsx", "2026-01-01T00:00:00"), ("MU newer.xlsx", "2026-02-01T00:00:00")):
            ups.append(cc.one("INSERT INTO upload (kind, filename, uploaded_by, uploaded_at, status, covers_from, covers_to) "
                              "VALUES ('purchase_orders', %s, %s, %s, 'done', %s, %s) RETURNING id", (name, ADM, at, at, at))[0])
        older, newer = ups
        ins = ("INSERT INTO purchase_line (upload_id, po_number, item, removed_upload_id, removed_why, state_upload_id, state_from, state_to) "
               "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)")
        cc.run(ins, (older, "MUDEL-1", "10", newer, "deleted in SAP", newer, "2026-02-01T00:00:00", "2026-02-01T00:00:00"))     # the newer file marked it
        cc.run(ins, (older, "MUDEL-2", "10", None, None, newer, "2026-02-01T00:00:00", "2026-02-01T00:00:00"))                 # the newer file covered it
        cc.run(ins, (newer, "MUDEL-3", "10", None, None, newer, "2026-02-01T00:00:00", "2026-02-01T00:00:00"))                 # its own
    r = c.post(URL, json={"kind": "purchase_file", "ids": [newer]}, headers=h(ADM))
    rows = store.get()._read(lambda cc: cc.all("SELECT po_number, removed_upload_id, state_upload_id FROM purchase_line WHERE po_number LIKE 'MUDEL-%%' ORDER BY po_number"))
    check(f"{k} Admin deletes a purchase file: the line whose figures came from it goes; an older file's line it marked removed counts again; one it covered keeps its own file",
          r.status_code == 200 and [tuple(x) for x in rows] == [("MUDEL-1", None, older), ("MUDEL-2", None, older)]
          and count("SELECT count(*) FROM upload WHERE id = %s", (newer,)) == 0, f"{r.status_code} {r.text[:200]} {rows}")
    r = c.post(URL, json={"kind": "purchase_file", "ids": [older]}, headers=h(ADM))
    check(f"{k} the older file deleted too: none of its lines is left",
          r.status_code == 200 and count("SELECT count(*) FROM purchase_line WHERE po_number LIKE %s", ("MUDEL-%",)) == 0, f"{r.status_code}")

    # ---------------------------------------------------------------- a person; never the last admin
    r = c.post(URL, json={"kind": "person", "ids": [GONE]}, headers=h(ADM))
    me = c.get("/api/me", headers=h(GONE)).json()
    check(f"{k} Admin deletes a person: out of the list, no longer let in", r.status_code == 200 and not me["let_in"]
          and count("SELECT count(*) FROM app_user WHERE email = %s", (GONE,)) == 0, f"{r.status_code} {me.get('why')}")
    admins = store.get()._read(lambda cc: [e for (e,) in cc.all("SELECT email FROM app_user WHERE role = 'Admin' AND active = 1")])
    r = c.post(URL, json={"kind": "person", "ids": admins}, headers=h(GP))
    check(f"{k} the last admins in the list are never deleted (400), nothing deleted",
          r.status_code == 400 and count("SELECT count(*) FROM app_user WHERE email = %s", (ADM,)) == 1, f"{r.status_code} {admins}")

    # ---------------------------------------------------------------- an old rate version; never the one in use
    st = store.get()
    with st.tx(write="rates") as cc:
        cur = cc.one("SELECT id, workbook FROM rate_version ORDER BY id DESC LIMIT 1")
        st._insert_rates(cc, bytes(cur[1]), "Made up: the same rates again, for the check", ADM)       # the same rates: no figure moves
        new = int(cc.one("SELECT max(id) FROM rate_version")[0])
    old = int(cur[0])
    r_use = c.post(URL, json={"kind": "rate_version", "ids": [new]}, headers=h(ADM))
    r_old = c.post(URL, json={"kind": "rate_version", "ids": [old]}, headers=h(ADM))
    vs = c.get("/api/rates/versions", headers=h(ADM)).json()
    check(f"{k} the rates in use can never be deleted (409); an old version is, and Go back no longer lists it",
          r_use.status_code == 409 and r_old.status_code == 200 and vs["in_use"]["id"] == new and old not in [v["id"] for v in vs["earlier"]]
          and count("SELECT count(*) FROM rate_version WHERE id = %s", (old,)) == 0, f"{r_use.status_code} {r_old.status_code} {r_old.text[:200]}")
    gb = c.post("/api/rates/restore", json={"version_id": old, "in_use_id": new}, headers=h(ADM))
    check(f"{k} Go back to the deleted version: 404", gb.status_code == 404, str(gb.status_code))

    # ---------------------------------------------------------------- a mill's yarn sheet with its months' prices; never Standard
    sheet = c.post("/api/yarn-sheets", json={"name": "MU Delete Yarn Mill"}, headers=h(ADM)).json()["id"]
    with store.get().tx(write="yarn_sheets") as cc:
        for m in ("2026-10", "2026-11"):
            cc.run("INSERT INTO yarn_mill_price (sheet_id, yarn_key, month, rate, entered_at) VALUES (%s, %s, %s, 250, %s)",
                   (sheet, "MU yarn", m, store._now()))
    rb = c.post(URL, json={"kind": "yarn_sheet", "ids": [sheet]}, headers=h(BUYER))
    rs = c.post(URL, json={"kind": "yarn_sheet", "ids": ["standard"]}, headers=h(ADM))
    r = c.post(URL, json={"kind": "yarn_sheet", "ids": [sheet]}, headers=h(ADM))
    check(f"{k} a Buyer gets 403; Standard is never deleted (400); Admin deletes a mill's yarn sheet with every month's prices",
          rb.status_code == 403 and rs.status_code == 400 and r.status_code == 200 and r.json()["deleted"] == 1
          and count("SELECT count(*) FROM yarn_mill_sheet WHERE id = %s", (sheet,)) == 0
          and count("SELECT count(*) FROM yarn_mill_price WHERE sheet_id = %s", (sheet,)) == 0
          and count("SELECT count(*) FROM audit_log WHERE entity = 'yarn_mill_sheet' AND entity_id = %s", (str(sheet),)) == 0
          and sheet not in [x["id"] for x in c.get("/api/yarn-sheets", headers=h(ADM)).json()["sheets"]],
          f"{rb.status_code} {rs.status_code} {r.status_code} {r.text[:200]}")

    # ---------------------------------------------------------------- an added yarn web site; never a built-in reader
    sites = c.post("/api/yarn-web/sites", json={"name": "MU Yarn Site", "url": "https://yarn.example.com/prices"}, headers=h(ADM)).json()["sites"]
    sid = next(s["id"] for s in sites if s["name"] == "MU Yarn Site")
    built = next(s["id"] for s in sites if s.get("reader"))
    rb = c.post(URL, json={"kind": "yarn_site", "ids": [sid]}, headers=h(BUYER))
    rr = c.post(URL, json={"kind": "yarn_site", "ids": [built]}, headers=h(ADM))
    r = c.post(URL, json={"kind": "yarn_site", "ids": [sid]}, headers=h(ADM))
    left = [s["id"] for s in c.get("/api/yarn-web/sites", headers=h(ADM)).json()["sites"]]
    check(f"{k} a Buyer gets 403; a built-in reader is never deleted (400); Admin deletes an added web address",
          rb.status_code == 403 and rr.status_code == 400 and r.status_code == 200 and sid not in left and built in left
          and count("SELECT count(*) FROM yarn_web_site WHERE id = %s", (int(sid[4:]),)) == 0,
          f"{rb.status_code} {rr.status_code} {r.status_code} {r.text[:200]}")
