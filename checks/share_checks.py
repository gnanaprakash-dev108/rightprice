"""Admin shares chosen Right cost lines with people, to look at (GP, 17 Dec 2026; rules/line_share.py): the server's checks, on
made-up people and made-up lines only. An Admin shares 2 of a Buyer's 3 lines with another Buyer and a Viewer: they see exactly
those 2 (marked "Shared by" the Admin) and not the third; every change they try on a shared line is refused; the Admin sees who
each line is shared with, and its Log names the share; unsharing takes a line away; Delete forever of a line or a person takes
its shares; only an Admin may share. New cost's Save on a line is its owner's or an Admin's alone (GP, 17 Dec 2026), even
for a role that sees everyone's lines. Called by check_server.py's part "share" with one line."""
import os

ADM, OWNER, OTHER, VIEW, GONE, GP = ("sha.admin@example.com", "sam.buyer@example.com", "sia.buyer@example.com",
                                    "vic.viewer@example.com", "pip.person@example.com", "gp@example.com")
MILL = "MU Share Mill"          # made up
WORDS = "shared with you to look at"


def h(email):
    return {"X-MS-CLIENT-PRINCIPAL-NAME": email}


def run(c, check, server):
    """The screens are people's here (as checks/delete_forever_checks.py): the caller is cleared for the part."""
    from rules import access
    mark = access.assistant_as(None)
    os.environ["RIGHTPRICE_ADMINS"] = GP
    try:
        _run(c, check, "Share lines:")
    finally:
        os.environ.pop("RIGHTPRICE_ADMINS", None)
        access.assistant_reset(mark)


def _run(c, check, k):  # noqa: C901
    import masters
    import store
    from rules import access
    for email, name, role in ((ADM, "Sha Admin", "Admin"), (OWNER, "Sam Buyer", "Buyer"), (OTHER, "Sia Buyer", "Buyer"),
                              (VIEW, "Vic Viewer", "Viewer"), (GONE, "Pip Person", "Buyer")):
        c.post("/api/users/add", json={"email": email, "name": name, "role": role}, headers=h(GP))

    def count(sql, args):
        return store.get()._read(lambda cc: cc.one(sql, args)[0])

    # ---------------------------------------------------------------- who may share
    mes = {e: c.get("/api/me", headers=h(e)).json() for e in (ADM, OWNER, VIEW)}
    check(f"{k} do:share_lines is Admin's alone (fixed): /api/me allows it to the Admin, not to a Buyer or a Viewer",
          "do:share_lines" in access.FIXED and "do:share_lines" in mes[ADM]["allowed"]
          and not any("do:share_lines" in mes[e]["allowed"] for e in (OWNER, VIEW))
          and not any("do:share_lines" in access.DEFAULTS[r] for r in (access.RATES, access.BUYER, access.VIEWER)), "")

    # Sia's own quote of the same mill and code as the first line, added before it (older): a shared newer line never marks it
    # replaced (H7)
    # each with a quote above its range and metres, so a shared line in any of Sia's sums would move it
    priced = {"Supplier": MILL, "Quoted price (Rs/m)": 260, "Order quantity (m)": 1000}
    sia_own = str(c.post("/api/list/add", json=dict(masters.EXAMPLE_ROW, **priced, **{"Fabric code": "MU-SHR-1"}),
                         headers=h(OTHER)).json()["id"])
    lines = [str(c.post("/api/list/add", json=dict(masters.EXAMPLE_ROW, **priced, **{"Fabric code": f"MU-SHR-{n}"}),
                        headers=h(OWNER)).json()["id"]) for n in (1, 2, 3)]
    keys = [f"Fabric list|{i}" for i in lines]
    two = keys[:2]
    refused = {e: c.post("/api/lines/share", json={"keys": two, "emails": [OTHER]}, headers=h(e)).status_code for e in (OWNER, OTHER, VIEW)}
    check(f"{k} a Buyer (the lines' owner too) and a Viewer get 403 sharing", set(refused.values()) == {403}, str(refused))
    bad = [c.post("/api/lines/share", json=p, headers=h(ADM)).status_code for p in (
        {"keys": [], "emails": [OTHER]}, {"keys": two, "emails": []}, {"keys": two, "emails": ["nobody@example.com"]},
        {"keys": ["Fabric list|999999999"], "emails": [OTHER]}, {"keys": ["Purchase orders|X"], "emails": [OTHER]})]
    check(f"{k} no lines, no people, a person not on Users and roles, a line not there, a purchase row: refused, nothing shared",
          bad == [400, 400, 404, 404, 400] and count("SELECT count(*) FROM line_share WHERE email = %s", (OTHER,)) == 0, str(bad))

    # ---------------------------------------------------------------- Admin shares 2 of the 3
    before = {e: {str(r["id"]) for r in c.get("/api/costs", headers=h(e)).json()["rows"] if r["source"] == "Fabric list"} for e in (OTHER, VIEW)}
    figs_before = _figures(c, OTHER)
    r = c.post("/api/lines/share", json={"keys": two, "emails": [OTHER, VIEW, GONE]}, headers=h(ADM))
    check(f"{k} the Admin shares 2 lines with 3 people: answered with who each is shared with", r.status_code == 200
          and all(sorted(x["email"] for x in r.json()["shares"].get(kk, [])) == sorted([OTHER, VIEW, GONE]) for kk in two)
          and "2 lines shared" in r.json().get("words", ""), r.text[:300])
    again = c.post("/api/lines/share", json={"keys": two, "emails": [OTHER]}, headers=h(ADM))
    check(f"{k} sharing again changes nothing", again.status_code == 200 and "nothing changed" in again.json()["words"]
          and count("SELECT count(*) FROM line_share WHERE email = %s", (OTHER,)) == 2, again.text[:200])
    for e in (OTHER, VIEW):
        rows = [x for x in c.get("/api/costs", headers=h(e)).json()["rows"] if x["source"] == "Fabric list"]
        got = {str(x["id"]): x for x in rows if str(x["id"]) not in before[e]}
        check(f"{k} {e.split('@')[0]}: Right cost lists exactly the 2 shared lines, each marked 'Shared by Sha Admin', not the third, no owner sent",
              set(got) == set(lines[:2]) and all(x.get("shared_by") == "Sha Admin" and "owner_email" not in x for x in got.values()),
              str({i: x.get("shared_by") for i, x in got.items()}))
    # GP, 17 Dec 2026 ("No, show them apart"): the shared lines are on Sia's list, and in none of her own figures
    figs_after = _figures(c, OTHER)
    differ = sorted(n for n in figs_before if figs_before[n] != figs_after[n])
    check(f"{k} Sia's own figures are the same as before the share: Right cost's tiles, mills and Negotiate first, Home's money, the "
          "dashboard, the supplier list and page, the alerts' totals, what negotiation won, the pack, re-quote",
          not differ and all(v is not None for v in figs_after.values()), str(differ) + str({n: (figs_before[n], figs_after[n]) for n in differ})[:400])
    sam, mine_t = _figures(c, OWNER), figs_after["Right cost tiles"] or {}
    check(f"{k} ...while the shared lines are in their owner's figures (Sam: 3 quotes above the range on the mill's page and the "
          "tiles), and Sia's tiles count her own quote alone",
          (sam["supplier page"] or [0])[0] == 3 and (sam["Right cost tiles"] or {}).get("above", 0) >= 3
          and (figs_after["supplier page"] or [0])[0] == 1 and mine_t.get("above") == 1,
          str({n: (sam[n] or {}).get("above") if n == "Right cost tiles" else (sam[n] or [None])[0] for n in ("supplier page", "Right cost tiles")})
          + str(mine_t.get("above")))
    own = [x for x in c.get("/api/costs", headers=h(OWNER)).json()["rows"] if str(x.get("id")) in lines]
    check(f"{k} the owner still sees all 3 as their own (not marked shared)", len(own) == 3 and not any(x.get("shared_by") for x in own), str(len(own)))
    one = c.get("/api/costs", params={"key": keys[0]}, headers=h(OTHER))
    third = c.get("/api/costs", params={"key": keys[2]}, headers=h(OTHER))
    log = c.get("/api/item-status/log", params={"key": keys[0]}, headers=h(OTHER))
    line = c.get("/api/check-inputs/line", params={"key": keys[0]}, headers=h(OTHER))
    check(f"{k} the fabric page reads: its row, its Log, Check the inputs (may not change); the third line is not found",
          one.status_code == 200 and len(one.json()["rows"]) == 1 and third.status_code == 404 and log.status_code == 200
          and line.status_code == 200 and line.json()["may_change"] is False,
          f"{one.status_code} {third.status_code} {log.status_code} {line.status_code} {line.text[:120]}")
    seen = log.json()["log"] if log.status_code == 200 else []
    check(f"{k} its Log (GP, 18 Dec 2026, WFX's change log) has its Created row and never says who owns or changed it (no owner's e-mail or name)",
          any(e.get("action") == "Created" for e in seen) and all(not e.get("by") and not e.get("by_name") for e in seen)
          and OWNER not in log.text and "Sam" not in log.text, log.text[:300])

    # ---------------------------------------------------------------- the cold review of 17 Dec 2026
    from rules import rightcost
    check(f"{k} a viewer is no Admin unless built as one; EVERYONE (the background paths) is one",
          rightcost.EVERYONE.admin is True and rightcost.Viewer("x@example.com", True).admin is False and rightcost.NOBODY.admin is False, "")
    sia = {str(x.get("id")): x for x in c.get("/api/costs", headers=h(OTHER)).json()["rows"] if x["source"] == "Fabric list"}
    mine_ = sia.get(sia_own) or {}
    check(f"{k} Sia's own older quote of the same mill and code is not marked replaced or a repeat by the newer line shared with her (H7)",
          bool(mine_) and not mine_.get("replaced_by") and not mine_.get("duplicate_of") and not mine_.get("replaced_words")
          and not mine_.get("shared_by"), str({kk: mine_.get(kk) for kk in ("replaced_by", "duplicate_of", "replaced_words")}))
    lv = {str(x.get("id")): x for x in c.post("/api/list", json={}, headers=h(OTHER)).json()["rows"]}
    check(f"{k} the list's rows (POST /api/list): the shared lines come without their owner's address, Sia's own line with hers",
          all(i in lv and "owner" not in lv[i] for i in lines[:2]) and lines[2] not in lv and lv.get(sia_own, {}).get("owner") == OTHER,
          str({i: lv.get(i, {}).get("owner", "-") for i in lines + [sia_own]}))
    fb = c.post("/api/item-status", json={"from_browser": True, "changes": {keys[0]: {"status": "To negotiate"},
                                                                            f"Fabric list|{sia_own}": {"status": "To negotiate"}}}, headers=h(OTHER))
    check(f"{k} a browser's own status moved to the server (from_browser) is let go on a shared line, kept on Sia's own",
          fb.status_code == 200 and count("SELECT count(*) FROM item_status WHERE key = %s", (keys[0],)) == 0
          and count("SELECT count(*) FROM item_status WHERE key = %s", (f"Fabric list|{sia_own}",)) == 1, fb.text[:200])
    from rules import calculator           # the meeting sheet open to everyone for a moment, as GP can set it (checks/per_person_checks.py)
    was = calculator.settings()["calc_feature"]
    c.post("/api/calculator/settings", json={"values": {"calc_feature": "everyone"}}, headers=h(GP))
    try:
        ms = c.get("/api/meeting", params={"mill": MILL}, headers=h(OTHER))
        srow = {x["key"]: x for x in (ms.json().get("rows") or [])} if ms.status_code == 200 else {}
        ag = c.post("/api/meeting/agreed", json={"mill": MILL, "stamp": ms.json().get("stamp") if ms.status_code == 200 else "",
                                                 "prices": {keys[1]: 240}}, headers=h(OTHER))
    finally:
        c.post("/api/calculator/settings", json={"values": {"calc_feature": was}}, headers=h(GP))
    check(f"{k} the meeting sheet lists Sia's own quote, never a line shared with her; an agreed price typed on one is refused, no step written",
          ms.status_code == 200 and f"Fabric list|{sia_own}" in srow and not any(kk in srow for kk in two) and ag.status_code == 400
          and count("SELECT count(*) FROM negotiation_step WHERE negotiation_key = %s", (keys[1],)) == 0,
          f"{ms.status_code} {ms.text[:150] if ms.status_code != 200 else list(srow)} {ag.status_code} {ag.text[:200]}")

    # ---------------------------------------------------------------- look only: every change refused
    i0, k0 = lines[0], keys[0]
    tries = {
        "New cost save": c.post("/api/list/add", json=dict(masters.EXAMPLE_ROW, **{"Fabric code": "MU-SHR-1", "Supplier": MILL, "EPI": 150, "_id": i0}), headers=h(OTHER)),
        "status": c.post("/api/item-status", json={"changes": {k0: {"status": "To negotiate"}}}, headers=h(OTHER)),
        "close": c.post("/api/check-inputs/close", json={"key": k0, "reason": "Agreed"}, headers=h(OTHER)),
        "step": c.post("/api/negotiations/event", json={"key": k0, "kind": "Mill's quote", "price": 250, "code": "MU-SHR-1", "supplier": MILL}, headers=h(OTHER)),
        "remove": c.post("/api/list/remove", json={"ids": [i0]}, headers=h(OTHER)),
        "alert seen": c.post("/api/alerts/seen", json={"ids": [i0]}, headers=h(OTHER)),
    }
    said = {n: (x.status_code, WORDS in str(x.json().get("detail", "")).lower()) for n, x in tries.items()}
    check(f"{k} a Buyer it is shared with may not change it: New cost save, status, Check the inputs close, a step, remove, alert seen "
          "all refused (403) in plain words", all(v == (403, True) for v in said.values()), str(said))
    vtries = [c.post("/api/item-status", json={"changes": {k0: {"status": "To negotiate"}}}, headers=h(VIEW)).status_code,
              c.post("/api/negotiations/event", json={"key": k0, "kind": "Mill's quote", "price": 250}, headers=h(VIEW)).status_code]
    still = c.get("/api/costs", params={"key": k0}, headers=h(OWNER)).json()["rows"][0]
    check(f"{k} a Viewer it is shared with is refused too; the line is as it was (EPI, no step, no status)",
          vtries == [403, 403] and float(still.get("epi") or 0) == float(masters.EXAMPLE_ROW["EPI"])
          and count("SELECT count(*) FROM negotiation_step WHERE negotiation_key = %s", (k0,)) == 0
          and count("SELECT count(*) FROM item_status WHERE key = %s", (k0,)) == 0, str(vtries) + str(still.get("epi")))

    # ---------------------------------------------------------------- the Admin sees who; the Log names it
    sh = c.get("/api/lines/shares", params={"keys": ",".join(keys)}, headers=h(ADM))
    alog = c.get("/api/item-status/log", params={"key": k0}, headers=h(ADM)).json()["log"]
    olog = log.json()["log"]
    check(f"{k} the Admin: who each line is shared with (by name), the people to pick from; its Log says 'Shared to look at with ...' "
          "(not shown to the person it is shared with)",
          sh.status_code == 200 and sorted(x["name"] for x in sh.json()["shares"].get(k0, [])) == ["Pip Person", "Sia Buyer", "Vic Viewer"]
          and keys[2] not in sh.json()["shares"] and any(p["email"] == OTHER for p in sh.json()["people"])
          and any("Shared to look at with" in str(e.get("change")) for e in alog) and not any("Shared" in str(e.get("change")) for e in olog),
          sh.text[:200] + str(alog)[:200])

    # ---------------------------------------------------------------- stop sharing
    un = c.post("/api/lines/unshare", json={"keys": [keys[1]], "emails": [OTHER]}, headers=h(ADM))
    left = {str(x["id"]) for x in c.get("/api/costs", headers=h(OTHER)).json()["rows"] if x["source"] == "Fabric list"} - before[OTHER]
    check(f"{k} Stop sharing one line with one person: they see the other line only; the Viewer still sees both",
          un.status_code == 200 and left == {lines[0]} and c.get("/api/costs", params={"key": keys[1]}, headers=h(OTHER)).status_code == 404
          and c.get("/api/costs", params={"key": keys[1]}, headers=h(VIEW)).status_code == 200, un.text[:200] + str(left))
    nu = c.post("/api/lines/unshare", json={"keys": two, "emails": [OTHER]}, headers=h(OWNER)).status_code
    check(f"{k} a Buyer may not stop sharing either (403)", nu == 403, str(nu))

    # ---------------------------------------------------------------- only its owner or an Admin saves a line in New cost
    # GP, 17 Dec 2026: a role that sees everyone's lines (here the Buyer, given "See everyone's Right cost" for a moment) but
    # does not own the line is refused New cost's Save on it (403, the owner words), the line as it was; its owner and an Admin
    # save it. The third line, never shared.
    i2, k2 = lines[2], keys[2]
    epi = lambda: float(c.get("/api/costs", params={"key": k2}, headers=h(OWNER)).json()["rows"][0].get("epi") or 0)
    save = lambda who, n: c.post("/api/list/add", json=dict(masters.EXAMPLE_ROW, **{"Fabric code": "MU-SHR-3", "Supplier": MILL, "EPI": n, "_id": i2}),
                                 headers=h(who))
    epi0 = epi()
    ticked = c.post("/api/users/permissions", json={"changes": [{"role": "Buyer", "permission": "do:see_everyone", "allowed": True}]}, headers=h(GP))
    try:
        sees = c.get("/api/costs", params={"key": k2}, headers=h(OTHER)).status_code
        wide = save(OTHER, 161)
        epi1 = epi()
    finally:
        back = c.post("/api/users/permissions", json={"changes": [{"role": "Buyer", "permission": "do:see_everyone", "allowed": False}]}, headers=h(GP))
    check(f"{k} New cost's Save: another Buyer who sees everyone's lines but does not own this one is refused (403, '{rightcost.OWNER_WORDS}'), "
          "the line as it was",
          ticked.status_code == 200 and back.status_code == 200 and sees == 200 and wide.status_code == 403
          and wide.json().get("detail") == rightcost.OWNER_WORDS and epi1 == epi0,
          f"{ticked.status_code} {back.status_code} {sees} {wide.status_code} {wide.text[:200]} {epi0} {epi1}")
    by_owner, owner_epi = save(OWNER, 162), epi()
    by_admin, admin_epi = save(ADM, 163), epi()
    check(f"{k} New cost's Save: the line's owner saves it, and an Admin saves it (the same line, its EPI changed each time)",
          by_owner.status_code == 200 and str(by_owner.json().get("id")) == i2 and owner_epi == 162
          and by_admin.status_code == 200 and str(by_admin.json().get("id")) == i2 and admin_epi == 163,
          f"{by_owner.status_code} {by_owner.text[:150]} {owner_epi} {by_admin.status_code} {by_admin.text[:150]} {admin_epi}")

    # ---------------------------------------------------------------- Delete forever takes the shares
    dp = c.post("/api/delete-forever", json={"kind": "person", "ids": [GONE]}, headers=h(ADM))
    check(f"{k} Delete forever of a person takes the lines shared with them",
          dp.status_code == 200 and count("SELECT count(*) FROM line_share WHERE email = %s", (GONE,)) == 0, dp.text[:200])
    dl = c.post("/api/delete-forever", json={"kind": "line", "ids": [i0]}, headers=h(ADM))
    check(f"{k} Delete forever of a line takes its shares and its Log's share entries",
          dl.status_code == 200 and count("SELECT count(*) FROM line_share WHERE line_id = %s", (i0,)) == 0
          and count("SELECT count(*) FROM audit_log WHERE entity = 'list_share' AND entity_id = %s", (i0,)) == 0
          and i0 not in {str(x["id"]) for x in c.get("/api/costs", headers=h(VIEW)).json()["rows"] if x["source"] == "Fabric list"}, dl.text[:200])
    # the made-up lines left go (they are nobody's business after this part)
    c.post("/api/delete-forever", json={"kind": "line", "ids": lines[1:] + [sia_own]}, headers=h(ADM))
    check(f"{k} nothing of the part is left shared", count(f"SELECT count(*) FROM line_share WHERE line_id IN {store._in(3)}", lines) == 0, "")


def _figures(c, email):
    """A person's own figures, each read as the page reads it (None: not read): the sums a line shared with them to look at must
    never move (GP, 17 Dec 2026, "No, show them apart"). Mills, Negotiate first and the meeting sheet open to everyone for the
    moment (calc_feature, as checks/per_person_checks.py)."""
    import time
    from rules import calculator
    for _ in range(240):            # the figures as worked out, not while the background work brings them up to date
        if c.get("/api/costs/status", headers=h(GP)).json().get("ready"):
            break
        time.sleep(0.5)
    was = calculator.settings()["calc_feature"]
    c.post("/api/calculator/settings", json={"values": {"calc_feature": "everyone"}}, headers=h(GP))
    try:
        get = lambda url, **kw: (lambda r: r.json() if r.status_code == 200 else None)(c.get(url, headers=h(email), **kw))
        calc, home, dash = get("/api/calculator"), get("/api/home/money"), get("/api/dashboard")
        sups, page, al = get("/api/suppliers"), get("/api/supplier", params={"mill": MILL}), get("/api/alerts")
        won, req = get("/api/negotiations/summary"), get("/api/quotes/requote")
        pk = c.post("/api/pack", json={"empty_ok": True}, headers=h(email))
    finally:
        c.post("/api/calculator/settings", json={"values": {"calc_feature": was}}, headers=h(GP))
    mill_row = lambda rows: [x for x in (rows or []) if MILL.lower() in str(x.get("name") or x.get("supplier") or x.get("mill") or "").lower()]
    return {
        "Right cost tiles": calc and calc["kpis"], "Right cost mills": calc and calc["mills"], "Negotiate first": calc and calc["negotiate_first"],
        "Home money": home and {kk: v for kk, v in home.items() if kk not in ("ready", "updating")}, "dashboard": dash and {kk: dash.get(kk) for kk in ("saved", "saved_items", "saved_count", "avg_gap_pct")},
        "supplier list": sups and mill_row(sups.get("rows") if isinstance(sups, dict) else sups),
        "supplier page": page and (len(page["quoted"]["rows"]), {kk: v for kk, v in page["quoted"].items() if kk != "rows"}, page["tracker"], page["sums"]),
        "alerts": al and {kk: al.get(kk) for kk in ("count", "totals", "above_money", "above_rows", "ids")},
        "negotiation won": won, "pack": pk.json().get("totals") if pk.status_code == 200 else None,
        "re-quote": req and (req["count"], req["quotes"])}
