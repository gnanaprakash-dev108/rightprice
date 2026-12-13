"""Parts H and I's server checks (GP, 12 Dec 2026): Right cost per person, and Bulk upload adding only complete lines, on made-up
people (Buyer A, Buyer B, an Admin, a Viewer) and made-up files only. Check and safeguard items 7 (each person their own
lines, and every figure made from them), 8 (the caches), 9 (the Negotiation desk) and 10 (a made-up 9-line file), the old
ways in going through the same rule (I9), the "Uploaded by" filter (H11), and the migration's backfill (H3) on made-up rows.
Called by check_server.py's part "per_person" with one line. Qlty-1 is read from Create cost, never typed."""
import asyncio
import io
import os

from checks.uploads_checks import _book, quote_rows, start, wait

A, B, ADM, VIEW, GP = "ann.buyer@example.com", "ben.buyer@example.com", "ada.admin@example.com", "vic.viewer@example.com", "gp@example.com"
MILL7, MILL9 = "MU Per Person Mill", "MU Nine Line Mill"        # made-up mills


def h(email):
    return {"X-MS-CLIENT-PRINCIPAL-NAME": email}


def run(c, check, server):
    """The checks act as the fixed key outside /mcp (check_server.py): here the screens are people's, as on the site, so the
    caller is cleared for the part (as checks/uploads_checks.py does) and set only where Claude is meant."""
    from rules import access
    mark = access.assistant_as(None)
    os.environ["RIGHTPRICE_ADMINS"] = GP
    try:
        _run(c, check, server)
    finally:
        os.environ.pop("RIGHTPRICE_ADMINS", None)
        access.assistant_reset(mark)


def _fl(d, prefix):
    """{code: row} of the quote lines of a /api/costs answer whose code starts with prefix (one row per code: the newest id)."""
    out = {}
    for r in d.get("rows") or []:
        if r.get("source") == "Fabric list" and str(r.get("code") or "").startswith(prefix):
            out.setdefault(r["code"], []).append(r)
    return out


def _ids(d, prefix):
    return sorted(str(r["id"]) for rs in _fl(d, prefix).values() for r in rs)


def _as_claude(email_or_token, f, *a, **kw):
    """f(*a, **kw) as Claude's caller: a person's sign-in (an e-mail) or the fixed key (None)."""
    from rules import access
    caller = access.TOKEN_CALLER if email_or_token is None else access.person_caller(email_or_token)[0]
    mark = access.assistant_as(caller)
    try:
        got = f(*a, **kw)
        return asyncio.run(got) if asyncio.iscoroutine(got) else got
    finally:
        access.assistant_reset(mark)


def _run(c, check, server):
    import store
    import masters
    k = f"[{store.get().kind}] Parts H and I, per person:"
    qlty = c.post("/api/cost", json=masters.EXAMPLE_ROW, headers=h(GP)).json()["total_per_m"]
    for email, name, role in ((A, "Ann Buyer", "Buyer"), (B, "Ben Buyer", "Buyer"), (ADM, "Ada Admin", "Admin"), (VIEW, "Vic Viewer", "Viewer")):
        c.post("/api/users/add", json={"email": email, "name": name, "role": role}, headers=h(GP))
    # the Calculator's pages (the desk, quote history, an upload's file) open to everyone for this part, as GP can set them
    c.post("/api/calculator/settings", json={"values": {"calc_feature": "everyone"}}, headers=h(GP))
    try:
        _people(c, check, server, k, qlty)
    finally:
        c.post("/api/calculator/settings", json={"values": {"calc_feature": "admins"}}, headers=h(GP))


def _people(c, check, server, k, qlty):  # noqa: C901
    import masters
    from rules import access, desk, rightcost
    check(f"{k} H4: do:see_everyone is a permission of its own: Admin holds it, Rates editor, Buyer and Viewer do not; not fixed to Admin",
          "do:see_everyone" in access.DEFAULTS[access.ADMIN] and not any("do:see_everyone" in access.DEFAULTS[r] for r in (access.RATES, access.BUYER, access.VIEWER))
          and "do:see_everyone" not in access.FIXED, "")

    # ---------------------------------------------------------------- item 7: A uploads 3 lines, B 2 (one the same code and mill as A's)
    a_rows = quote_rows(n=3, prefix="MUP7A", no_ppi=0, no_code=0, supplier=MILL7)
    a_rows[2].update({"EPI": 140, "PPI": 92})            # another construction: a desk row of A's lines only (item 9)
    ra = start(c, _book(a_rows), name="MU A three.xlsx", headers=h(A))
    ba = wait(c, ra.json().get("batch"), headers=h(A)) if ra.status_code == 200 else {}
    b_rows = [dict(quote_rows(n=1, prefix="MUP7B", no_ppi=0, no_code=0, supplier=MILL7)[0], **{"Quoted price (Rs/m)": 199.5}),
              dict(quote_rows(n=1, prefix="MUP7A", no_ppi=0, no_code=0, supplier=MILL7)[0], **{"Quoted price (Rs/m)": 175.25})]
    rb = start(c, _book(b_rows), name="MU B two.xlsx", headers=h(B))
    bb = wait(c, rb.json().get("batch"), headers=h(B)) if rb.status_code == 200 else {}
    da = server._ready_costs(c, headers=h(A), until=lambda d: len(_ids(d, "MUP7")) >= 3)
    db = server._ready_costs(c, headers=h(B), until=lambda d: len(_ids(d, "MUP7")) >= 2)
    dad = server._ready_costs(c, headers=h(ADM), until=lambda d: len(_ids(d, "MUP7")) >= 5)
    dv = c.get("/api/costs", params={"source": "*"}, headers=h(VIEW))
    a_ids, b_ids, adm_ids = _ids(da, "MUP7"), _ids(db, "MUP7"), _ids(dad, "MUP7")
    check(f"{k} item 7: A's 3 lines and B's 2 are added at once as their own (Bulk upload, I1); A sees 3, B 2, the Admin 5, the Viewer 0",
          ba.get("status_words") == "Added" and bb.get("status_words") == "Added" and len(a_ids) == 3 and len(b_ids) == 2
          and sorted(a_ids + b_ids) == adm_ids and dv.status_code == 200 and _ids(dv.json(), "MUP7") == [],
          str([ba.get("status_words"), bb.get("status_words"), len(a_ids), len(b_ids), len(adm_ids), dv.status_code]))
    own = rightcost.line_owners()
    check(f"{k} H2: each line's owner is the person who uploaded it (lower case)", all(own.get(i) == A for i in a_ids) and all(own.get(i) == B for i in b_ids),
          str({i: own.get(i) for i in a_ids + b_ids}))
    tick = lambda on: c.post("/api/users/permissions", json={"changes": [{"role": "Viewer", "permission": "do:see_everyone", "allowed": on}]}, headers=h(GP))
    t_on = tick(True)
    dv5 = c.get("/api/costs", params={"source": "*"}, headers=h(VIEW)).json()
    t_off = tick(False)
    check(f"{k} item 7: the Viewer sees the 5 once the Viewer role is ticked 'See everyone's Right cost' (and 0 again once unticked)",
          t_on.status_code == 200 and t_off.status_code == 200 and _ids(dv5, "MUP7") == adm_ids
          and _ids(c.get("/api/costs", params={"source": "*"}, headers=h(VIEW)).json(), "MUP7") == [], str([t_on.status_code, len(_ids(dv5, "MUP7"))]))
    from rules import fabric_list
    claude_a = _as_claude(A, lambda: sorted(str(r["id"]) for r in fabric_list.list_view({}, rightcost.viewer_now())["rows"] if str(r["mill"].get("Fab Code") or (r["inputs"] or {}).get("Fabric code") or "").startswith("MUP7")))
    claude_k = _as_claude(None, lambda: _ids(rightcost.costs_for(rightcost.viewer_now()), "MUP7"))
    import mcp_server
    found_a = _as_claude(A, mcp_server.find_fabrics, search="MUP7", source="Fabric list", limit=100)
    found_k = _as_claude(None, mcp_server.find_fabrics, search="MUP7", source="Fabric list", limit=100)
    check(f"{k} item 7: through Claude as A, 3 (the fabric list and find_fabrics); with the fixed key, 5",
          claude_a == a_ids and claude_k == adm_ids and found_a.get("found") == 3 and found_k.get("found") == 5,
          str([claude_a, claude_k, found_a.get("found"), found_k.get("found")]))

    # B quoted A's first code from the same mill after A: for A, A's line stays in A's totals; for the Admin, A's is the older quote
    a1 = next(r for r in _fl(da, "MUP7A001")["MUP7A001"])
    adm_a1 = next(r for r in _fl(dad, "MUP7A001")["MUP7A001"] if str(r["id"]) == str(a1["id"]))
    adm_b1 = next(r for r in _fl(dad, "MUP7A001")["MUP7A001"] if str(r["id"]) != str(a1["id"]))
    check(f"{k} item 7 / H7: B quotes the same code from the same mill after A: A's line stays in A's totals (not an older quote); for the "
          "Admin, A's is the older quote, replaced by B's, as today",
          not a1.get("replaced_by") and a1.get("tally") != "Older quote (in no total)" and adm_a1.get("replaced_by") and not adm_b1.get("replaced_by"),
          str([a1.get("replaced_by"), a1.get("tally"), adm_a1.get("replaced_by"), adm_a1.get("tally")]))
    ka = da.get("counts") or {}
    check(f"{k} H13: the counts are of the lines the person sees (A's Fabric list count holds only A's lines, the Admin's more)",
          ka.get("Fabric list", 0) < (dad.get("counts") or {}).get("Fabric list", 0), str([ka, dad.get("counts")]))

    # every figure made from them agrees
    sup_a = next((x for x in c.get("/api/suppliers", headers=h(A)).json().get("suppliers", []) if x.get("name") == MILL7), {})
    sup_adm = next((x for x in c.get("/api/suppliers", headers=h(ADM)).json().get("suppliers", []) if x.get("name") == MILL7), {})
    one_a = c.get("/api/supplier", params={"mill": MILL7}, headers=h(A)).json()
    pk_a = c.post("/api/pack", json={}, headers=h(A)).json()
    al_a = c.get("/api/alerts", headers=h(A)).json()
    every_line = set(rightcost.line_owners())
    mine_a = {i for i, o in rightcost.line_owners().items() if o == A}
    check(f"{k} item 7: Suppliers' quote figures, the supplier page, the negotiation pack and the quote alerts count A's own lines only",
          sup_a.get("quoted") == 3 and sup_adm.get("quoted") == 4 and len((one_a.get("quoted") or {}).get("rows") or []) == 3
          and {str(r["id"]) for r in pk_a.get("rows", []) + pk_a.get("not_costed", []) if r.get("id") is not None} <= mine_a
          and all(str(i) in mine_a for i in (al_a.get("all") or {})) and len(every_line) > len(mine_a),
          str([sup_a.get("quoted"), sup_adm.get("quoted"), len((one_a.get("quoted") or {}).get("rows") or [])]))
    ka1, kb1 = f"Fabric list|{a_ids[0]}", f"Fabric list|{b_ids[0]}"
    st_a = c.post("/api/item-status", json={"changes": {ka1: {"status": "To negotiate"}}}, headers=h(A))
    is_a, is_b, is_adm = (c.get("/api/item-status", headers=h(x)).json()["items"] for x in (A, B, ADM))
    check(f"{k} item 7: item status: A's own fabric's status shows to A and the Admin, not to B",
          st_a.status_code == 200 and ka1 in is_a and ka1 not in is_b and ka1 in is_adm, str([st_a.status_code, ka1 in is_a, ka1 in is_b, ka1 in is_adm]))
    hist_a = c.get("/api/quotes/history", params={"code": "MUP7A001"}, headers=h(A))
    hist_adm = c.get("/api/quotes/history", params={"code": "MUP7A001"}, headers=h(ADM))
    hist_b2 = c.get("/api/quotes/history", params={"code": "MUP7A002"}, headers=h(B))
    q_ids = lambda r: {str(q.get("quote_id")) for q in (r.json().get("rows") or [])} if r.status_code == 200 else None
    a1_ids = {str(x["id"]) for rs in _fl(dad, "MUP7A001").values() for x in rs}         # A's and B's quotes of MUP7A001
    check(f"{k} item 7: quote history: A sees A's quote of MUP7A001 only, the Admin A's and B's; B is told no quote of A's MUP7A002 is kept (404)",
          hist_a.status_code == 200 and hist_adm.status_code == 200 and q_ids(hist_a) == a1_ids & set(a_ids) and q_ids(hist_adm) == a1_ids
          and len(a1_ids) == 2 and hist_b2.status_code == 404,
          str([hist_a.status_code, q_ids(hist_a), q_ids(hist_adm), a1_ids, hist_b2.status_code]))
    import pandas as pd
    xa = c.post("/api/list/download", json={}, headers=h(A))
    xb = c.post("/api/costs/download", json={"source": "Fabric list"}, headers=h(B))
    codes_x = lambda r: {str(v) for df in pd.read_excel(io.BytesIO(r.content), sheet_name=None).values() for col in df.columns for v in df[col] if str(v).startswith("MUP7")} if r.status_code == 200 and r.content[:2] == b"PK" else None
    check(f"{k} item 7: the downloads hold the person's own lines (A's list: A's 3 codes; B's Right cost: B's 2)",
          codes_x(xa) == {"MUP7A001", "MUP7A002", "MUP7A003"} and codes_x(xb) == {"MUP7B001", "MUP7A001"}, str([xa.status_code, codes_x(xa), xb.status_code, codes_x(xb)]))
    money = [c.get("/api/home/money", headers=h(x)) for x in (A, B, ADM)]
    check(f"{k} item 7: Home's money tiles (purchases, shared) answer every person, the same figures",
          all(m.status_code == 200 for m in money) and money[0].json().get("tiles") == money[1].json().get("tiles") == money[2].json().get("tiles"),
          str([m.status_code for m in money]))

    # every action by key refuses B's line to A (404 "not found"), never its figures
    b_upload = next(r for rs in _fl(db, "MUP7B").values() for r in rs).get("upload_id")
    refused = {
        "page": c.get("/api/costs", params={"key": kb1}, headers=h(A)).status_code,
        "lines": c.get("/api/costs/lines", params={"key": kb1}, headers=h(A)).status_code,
        "quotes": c.get("/api/costs/quotes", params={"key": kb1}, headers=h(A)).status_code,
        "brief": c.get("/api/costs/brief", params={"key": kb1}, headers=h(A)).status_code,
        "update": c.post("/api/list/add", json=dict(masters.EXAMPLE_ROW, **{"Fabric code": "MUP7X", "Supplier": MILL7, "_id": b_ids[0]}), headers=h(A)).status_code,
        "remove": c.post("/api/list/remove", json={"ids": [b_ids[0]]}, headers=h(A)).status_code,
        "step": c.post("/api/negotiations/event", json={"key": kb1, "kind": "Mill's quote", "price": 200}, headers=h(A)).status_code,
        "step_remove": c.post("/api/negotiations/remove", json={"key": kb1, "id": "x"}, headers=h(A)).status_code,
        "status": c.post("/api/item-status", json={"changes": {kb1: {"status": "Dropped"}}}, headers=h(A)).status_code,
        "status_log": c.get("/api/item-status/log", params={"key": kb1}, headers=h(A)).status_code,
        "seen": c.post("/api/alerts/seen", json={"ids": [b_ids[0]]}, headers=h(A)).status_code,
        "file": c.get(f"/api/calculator/uploads/{b_upload}/file", headers=h(A)).status_code,
    }
    still = _ids(c.get("/api/costs", params={"source": "*"}, headers=h(B)).json(), "MUP7")
    check(f"{k} item 7 / H9: A's fabric page and every action by key refuse B's line (404); B's lines are untouched",
          set(refused.values()) == {404} and still == b_ids, str(refused))
    kept_a = c.get("/api/costs", params={"key": ka1}, headers=h(A))
    check(f"{k} H9: A's own line by key answers A", kept_a.status_code == 200 and kept_a.json().get("rows"), str(kept_a.status_code))
    rem_k = _as_claude(A, mcp_server.remove_fabric_list_rows, keys=[kb1])
    brief_k = _as_claude(A, mcp_server.fabric_brief, key=kb1)
    check(f"{k} H6/H9: through Claude as A, B's line is not on A's list (remove_fabric_list_rows removes nothing) and has no brief",
          rem_k.get("removed") == 0 and rem_k.get("not_on_the_list") == [kb1] and "error" in brief_k and still == _ids(c.get("/api/costs", params={"source": "*"}, headers=h(B)).json(), "MUP7"),
          str([rem_k, str(brief_k)[:120]]))

    # ---------------------------------------------------------------- item 8: the caches
    seq = [_ids(c.get("/api/costs", headers=h(x)).json(), "MUP7") for x in (A, B, A)]
    check(f"{k} item 8: A, then B, then A again each see only their own (GET /api/costs, its kept JSON included)",
          seq[0] == a_ids and seq[1] == b_ids and seq[2] == a_ids, str(seq))
    memo = _ids(rightcost.costs(), "MUP7")
    groups = {(r.get("items_group"), r.get("mill")) for rs in _fl(dad, "MUP7").values() for r in rs if str(r["code"]) in ("MUP7A001", "MUP7B001")}
    lo = desk.live_owners()
    check(f"{k} item 8: the shared answer (the brain's, the memo) and desk.sync see all 5; the desk's group and mill of A's and B's lines holds both",
          memo == adm_ids and any({A, B} <= lo.get(g, set()) for g in groups), str([len(memo), [lo.get(g) for g in groups]]))

    # ---------------------------------------------------------------- item 9: the Negotiation desk
    rows_adm = c.get("/api/desk", headers=h(ADM)).json().get("rows") or []
    rows_a = c.get("/api/desk", headers=h(A)).json().get("rows") or []
    rows_b = c.get("/api/desk", headers=h(B)).json().get("rows") or []
    mixed = [x for x in rows_adm if "MUP7B001" in str(x.get("codes_text"))]
    a_only = [x for x in rows_adm if "MUP7A003" in str(x.get("codes_text"))]
    has = lambda rows, d: any(x["id"] == d["id"] for x in rows)
    chg = c.post("/api/desk/change", json={"id": mixed[0]["id"], "remarks": "MU"}, headers=h(A)) if mixed else None
    check(f"{k} item 9: the desk row holding A's and B's lines shows to the Admin only; the one holding A's lines only shows to A once the "
          "desk is open to Buyers; A's Update of the mixed row is refused (404)",
          mixed and a_only and not has(rows_a, mixed[0]) and not has(rows_b, mixed[0]) and has(rows_a, a_only[0]) and not has(rows_b, a_only[0])
          and chg is not None and chg.status_code == 404, str([len(mixed), len(a_only), len(rows_a), len(rows_b), chg and chg.status_code]))
    # a row with no live line left (its upload cleared) shows to the Admin only
    solo = start(c, _book([dict(quote_rows(n=1, prefix="MUP7S", no_ppi=0, no_code=0, supplier=MILL7)[0], **{"EPI": 150, "PPI": 96})]),
                 name="MU A solo.xlsx", headers=h(A))
    wait(c, solo.json().get("batch"), headers=h(A))
    ds = server._ready_costs(c, headers=h(A), until=lambda d: bool(_fl(d, "MUP7S")))
    s_up = next(r for rs in _fl(ds, "MUP7S").values() for r in rs).get("upload_id")
    before = [x for x in c.get("/api/desk", headers=h(A)).json().get("rows") or [] if "MUP7S001" in str(x.get("codes_text"))]
    cl = c.post("/api/calculator/clear", json={"upload_id": s_up}, headers=h(GP))
    after_a = [x for x in c.get("/api/desk", headers=h(A)).json().get("rows") or [] if "MUP7S001" in str(x.get("codes_text"))]
    after_adm = [x for x in c.get("/api/desk", headers=h(ADM)).json().get("rows") or [] if "MUP7S001" in str(x.get("codes_text"))]
    check(f"{k} item 9: a desk row with no live line left (after Clear) shows to the Admin only",
          before and cl.status_code == 200 and not after_a and after_adm, str([len(before), cl.status_code, len(after_a), len(after_adm)]))

    # ---------------------------------------------------------------- item 10: a made-up file of 9 lines
    nine = quote_rows(n=9, prefix="MUP9", no_ppi=8, no_code=9, supplier=MILL9)
    data9 = _book(nine)
    r9 = start(c, data9, name="MU nine.xlsx", headers=h(A))
    b9 = wait(c, r9.json().get("batch"), headers=h(A))
    one9 = c.get(f"/api/uploads/{b9['batch']}", headers=h(A)).json()
    reasons = sorted(x.get("reason") for x in one9.get("failed_lines") or [])
    d9 = c.get("/api/costs", headers=h(A)).json()
    fx = c.get(f"/api/uploads/{b9['batch']}/failed-rows", headers=h(A))
    fdf = pd.read_excel(io.BytesIO(fx.content)) if fx.status_code == 200 else pd.DataFrame()
    check(f"{k} item 10: 9 lines (7 complete, 1 with PPI blank, 1 with no fabric code): '7 added · 2 not added', 'PPI missing', 'Fabric code "
          "missing'; Right cost shows the 7 at once; the failed rows file holds the 2 with their reasons",
          one9.get("words") == "9 lines · 2 not added · 7 added to Right cost" and (one9.get("result") or {}).get("added") == 7
          and (one9.get("result") or {}).get("not_added") == 2 and reasons == ["Fabric code missing", "PPI missing"]
          and len(_fl(d9, "MUP9")) == 7 and len(fdf) == 2 and sorted(fdf["Reason"]) == ["Fabric code missing", "PPI missing"]
          and one9.get("status_words") == "Partly added" and (one9.get("result") or {}).get("uploads") == f"#all-uploads/{b9['batch']}",
          str([one9.get("words"), one9.get("result"), reasons, len(_fl(d9, "MUP9")), len(fdf)]))
    again = wait(c, start(c, data9, name="MU nine again.xlsx", headers=h(A)).json().get("batch"), headers=h(A))
    again1 = c.get(f"/api/uploads/{again['batch']}", headers=h(A)).json()
    d9b = c.get("/api/costs", headers=h(A)).json()
    check(f"{k} item 10 / I4: the same file again by A: '7 already in your Right cost', nothing added; each such line 'Already in your Right cost'",
          (again1.get("result") or {}).get("added") == 0 and (again1.get("result") or {}).get("already") == 7
          and "7 already in your Right cost" in str(again1.get("words")) and sum(len(v) for v in _fl(d9b, "MUP9").values()) == 7
          and sum(1 for x in again1.get("lines") or [] if x["status_words"] == "Already in your Right cost") == 7 and again1.get("status_words") == "Partly added",
          str([again1.get("words"), again1.get("result")]))
    by_b = wait(c, start(c, data9, name="MU nine by B.xlsx", headers=h(B)).json().get("batch"), headers=h(B))
    by_b1 = c.get(f"/api/uploads/{by_b['batch']}", headers=h(B)).json()
    d9c = c.get("/api/costs", headers=h(B)).json()
    check(f"{k} item 10 / I4: the same file by B: 7 added to B's Right cost (the same lines held by A do not count for B)",
          (by_b1.get("result") or {}).get("added") == 7 and len(_fl(d9c, "MUP9")) == 7
          and all(rightcost.line_owners().get(str(r["id"])) == B for rs in _fl(d9c, "MUP9").values() for r in rs), str(by_b1.get("result")))
    from rules import quote_job
    tk = _as_claude(None, quote_job.keep_passed, "MU nine by key.xlsx", _book(quote_rows(n=2, prefix="MUP9K", no_ppi=0, no_code=0, supplier=MILL9)), {}, who="AI assistant")
    k_adm = _fl(c.get("/api/costs", headers=h(ADM)).json(), "MUP9K")
    k_a = _fl(c.get("/api/costs", headers=h(A)).json(), "MUP9K")
    check(f"{k} item 10: a file through the fixed key: its lines are nobody's, seen by the Admin only",
          tk.get("added") == 2 and len(k_adm) == 2 and not k_a and all(rightcost.line_owners().get(str(r["id"])) == "" for rs in k_adm.values() for r in rs),
          str([tk.get("added"), len(k_adm), len(k_a)]))

    # ---------------------------------------------------------------- I9: the old ways in add only complete, costed lines, as the caller's own
    i9 = quote_rows(n=2, prefix="MUP9L", no_ppi=2, no_code=0, supplier=MILL9)
    lu = c.post("/api/list/upload", files={"file": ("MU i9 list.xlsx", _book(i9))}, headers=h(A)).json()
    cu = c.post("/api/calculator/upload", files={"file": ("MU i9 calc.xlsx", _book(quote_rows(n=2, prefix="MUP9C", no_ppi=2, no_code=0, supplier=MILL9)))},
                data={"mill": MILL9}, headers=h(B)).json()
    lines_a = _fl(c.get("/api/costs", headers=h(A)).json(), "MUP9L")
    lines_b = _fl(c.get("/api/costs", headers=h(B)).json(), "MUP9C")
    check(f"{k} I9: POST /api/list/upload and POST /api/calculator/upload add only the complete, costed lines, as the caller's own; the line "
          "with PPI blank is not added: 'Not added: PPI missing'",
          lu.get("added") == 1 and cu.get("added") == 1 and list(lines_a) == ["MUP9L001"] and list(lines_b) == ["MUP9C001"]
          and [x.get("why") for x in lu.get("not_imported") or []] == ["Not added: PPI missing"]
          and [x.get("why") for x in cu.get("not_imported") or []] == ["Not added: PPI missing"], str([lu, cu])[:400])
    from rules import calculator
    pr = calculator.plain_reason
    said = [pr("'EPI' must be a number above zero", {"EPI": "abc"}), pr("kept, not costed: 'EPI' must be a number above zero", {"EPI": 0}),
            pr("'PPI' must be a number above zero", {"PPI": None}), pr("the same as row 4 of this sheet"),
            pr("'Weave' value 'Zigzag' is not on the list", {"Weave": "Zigzag"}), pr("'Warp yarn' value 'MU Yarn 99S' is not on the list"),
            pr("'Fabric code' is required; 'Supplier' is required")]
    check(f"{k} I3: one plain-words reason helper: a figure not a number, not above zero, blank; a repeat; a word not on the list; a yarn with "
          "no market price; several at once",
          said == ["EPI is not a number: abc", "EPI must be above zero", "PPI missing", "Same as line 4", "Weave 'Zigzag' is not on the list",
                   "MU Yarn 99S has no market price", "Fabric code missing; Supplier missing"], str(said))

    # ---------------------------------------------------------------- H11: Uploads' "Uploaded by", for whoever sees everyone only
    up_adm = c.get("/api/uploads", params={"limit": 500, "uploaded_by": A}, headers=h(ADM)).json()
    up_gp_all = c.get("/api/uploads", params={"limit": 500}, headers=h(ADM)).json()
    up_a = c.get("/api/uploads", params={"limit": 500, "uploaded_by": B}, headers=h(A)).json()
    check(f"{k} H11: the Uploads page's 'Uploaded by' filter (server side) and owner fields go to whoever sees everyone only",
          up_adm.get("rows") and all(x.get("owner_email") == A for x in up_adm["rows"]) and up_adm.get("uploaded_by")
          and any(o.get("value") == A or o.get("email") == A for o in up_adm["uploaded_by"]) if isinstance(up_adm.get("uploaded_by"), list) else False,
          str([len(up_adm.get("rows") or []), str(up_adm.get("uploaded_by"))[:200]]))
    check(f"{k} H11: a Buyer gets no owner fields and no 'Uploaded by' choices; the filter is ignored for them (their own rows only)",
          up_a.get("uploaded_by") is None and up_a.get("rows") and all("owner_email" not in x and "owner_name" not in x for x in up_a["rows"])
          and len(up_gp_all.get("rows") or []) > len(up_a["rows"]), str([len(up_a.get("rows") or []), up_a.get("uploaded_by")]))
    from rules import uploads as _up
    ch = _up.owner_choices([{"owner_email": A, "owner_name": "Ann Buyer"}, {"owner_email": B, "owner_name": "Ben Buyer"}], A)
    check(f"{k} H11 (screens): the 'Uploaded by' choices list the viewer once, as Mine (never again by e-mail)",
          [x["value"] for x in ch] == [_up.MINE, B, _up.NOBODYS] and ch[0]["count"] == 1, str(ch))
    rc_adm = c.get("/api/costs", headers=h(ADM)).json()
    rc_a = c.get("/api/costs", headers=h(A)).json()
    a_row = next(r for rs in _fl(rc_adm, "MUP7A002").values() for r in rs)
    check(f"{k} H11: Right cost's rows carry owner_email and owner_name (Users and roles' name) to whoever sees everyone only",
          a_row.get("owner_email") == A and a_row.get("owner_name") == "Ann Buyer"
          and all("owner_email" not in r and "owner_name" not in r for r in rc_a.get("rows") or []), str({x: a_row.get(x) for x in ("owner_email", "owner_name")}))

    # ---------------------------------------------------------------- H3: the migration's backfill, on made-up rows (rolled back)
    check(f"{k} H3: db/180's backfill gives each line its owner: its Uploads batch's, else its quote's added_by, else its upload's uploaded_by, "
          "only when an e-mail; a quote history row takes its line's", *_backfill(a_ids, b_ids))
    _review(c, check, server, k, a_ids, b_ids, mixed[0]["id"] if mixed else None)
    _stage2_fixes(c, check, k)
    check(f"{k} no rate changed: Qlty-1 is still Rs {qlty:.2f}, as Create cost gave it before",
          abs(c.post("/api/cost", json=masters.EXAMPLE_ROW, headers=h(GP)).json()["total_per_m"] - qlty) < 0.001)


def _review(c, check, server, k, a_ids, b_ids, mixed_id):  # noqa: C901
    """The cold review of 12 Dec 2026: nobody's line by key, a desk row's history and remarks and Plan purchases once another
    person's line has left the row, and who kept a shared upload."""
    import masters
    adm_k = [str(r["id"]) for rs in _fl(c.get("/api/costs", headers=h(ADM)).json(), "MUP9K").values() for r in rs]
    nobody = {
        "status": c.post("/api/item-status", json={"changes": {f"Fabric list|{adm_k[0]}": {"status": "Dropped"}}}, headers=h(A)).status_code,
        "remove": c.post("/api/list/remove", json={"ids": [adm_k[0]]}, headers=h(A)).status_code,
        "step": c.post("/api/negotiations/event", json={"key": f"Fabric list|{adm_k[0]}", "kind": "Mill's quote", "price": 200}, headers=h(A)).status_code,
        "no_line": c.post("/api/item-status", json={"changes": {"Fabric list|999999999999": {"status": "Dropped"}}}, headers=h(A)).status_code,
    }
    adm_ok = c.post("/api/item-status", json={"changes": {f"Fabric list|{adm_k[0]}": {"status": "To negotiate"}}}, headers=h(ADM)).status_code
    check(f"{k} H9 (review): a line that is nobody's (the fixed key's), or no line at all, is not found (404) for a Buyer acting by key, as "
          "reads answer; the Admin acts on it", set(nobody.values()) == {404} and adm_ok == 200
          and len(_fl(c.get("/api/costs", headers=h(ADM)).json(), "MUP9K")) == 2, str([nobody, adm_ok]))

    # a desk row that was B's alone: B changes its step (no code in it); then A's line joins the row; then B's line leaves it
    from rules import desk
    bd = start(c, _book([dict(quote_rows(n=1, prefix="MUP7D", no_ppi=0, no_code=0, supplier=MILL7)[0], **{"EPI": 160, "PPI": 100})]),
               name="MU B alone.xlsx", headers=h(B))
    wait(c, bd.json().get("batch"), headers=h(B))
    in_row = lambda who, code: next((x for x in c.get("/api/desk", headers=h(who)).json().get("rows") or [] if code in str(x.get("codes_text"))), None)
    rb_ = in_row(B, "MUP7D001")
    b_step = next(x for x in desk.STEPS if x != (rb_ or {}).get("step"))
    stp = c.post("/api/desk/change", json={"id": (rb_ or {}).get("id"), "step": b_step}, headers=h(B))
    ae = start(c, _book([dict(quote_rows(n=1, prefix="MUP7E", no_ppi=0, no_code=0, supplier=MILL7)[0], **{"EPI": 160, "PPI": 100})]),
               name="MU A joins.xlsx", headers=h(A))
    wait(c, ae.json().get("batch"), headers=h(A))
    mixed_before = in_row(A, "MUP7E001")
    d_ids = [str(r["id"]) for rs in _fl(c.get("/api/costs", headers=h(B)).json(), "MUP7D").values() for r in rs]
    gone_d = c.post("/api/list/remove", json={"ids": d_ids}, headers=h(B))
    ra_ = in_row(A, "MUP7E001")
    lg_a = c.get("/api/desk/log", params={"id": (ra_ or {}).get("id")}, headers=h(A)).json().get("changes") or []
    lg_adm = c.get("/api/desk/log", params={"id": (rb_ or {}).get("id")}, headers=h(ADM)).json().get("changes") or []
    mine_or_app = lambda xs: all(x["by_whom"] == A or desk._system(x["by_whom"]) for x in xs)
    check(f"{k} item 9 (confirm review): B changes the step of B's own row (no code in it), A's line joins, B's leaves: A then sees the row "
          "with no change of B's in its history and no 'changed by' naming B; the Admin's history keeps B's step",
          rb_ is not None and stp.status_code == 200 and mixed_before is None and gone_d.status_code == 200 and ra_ is not None
          and ra_["id"] == rb_["id"] and mine_or_app(lg_a) and not any(x["by_whom"] == B for x in lg_a) and ra_.get("updated_by") in ("", A)
          and ra_.get("changes") == len(lg_a) and any(x["by_whom"] == B and x["new"] == b_step for x in lg_adm),
          str([rb_ and rb_.get("id"), stp.status_code, mixed_before is None, gone_d.status_code, ra_ and ra_.get("updated_by"),
               [(x["by_whom"], x["what"], x["new"]) for x in lg_a]]))

    # the mixed desk row (A's and B's lines): the Admin writes B's code in its remarks and agrees it; then B removes B's lines
    rem = c.post("/api/desk/change", json={"id": mixed_id, "remarks": "MUP7B001 at Rs 199.50: MU note"}, headers=h(ADM))
    agr = c.post("/api/desk/agree", json={"id": mixed_id}, headers=h(ADM))
    plan_adm = {r["fabric_code"] for r in c.get("/api/plan", headers=h(ADM)).json().get("rows") or [] if r.get("desk_id") == mixed_id}
    gone = c.post("/api/list/remove", json={"ids": b_ids}, headers=h(B))
    row_a = next((x for x in c.get("/api/desk", headers=h(A)).json().get("rows") or [] if x["id"] == mixed_id), None)
    log_a = c.get("/api/desk/log", params={"id": mixed_id}, headers=h(A)).json().get("changes") or []
    log_adm = c.get("/api/desk/log", params={"id": mixed_id}, headers=h(ADM)).json().get("changes") or []
    plan_a = {r["fabric_code"]: r for r in c.get("/api/plan", headers=h(A)).json().get("rows") or [] if r.get("desk_id") == mixed_id}
    said = lambda xs: " ".join(f"{x.get('old')} {x.get('new')}" for x in xs)
    check(f"{k} item 9 (review): once B's lines leave the row, A sees it with A's codes only: no remarks naming B's code, no history entry "
          "made while B's line was in it (none by the Admin or B: only A's own and the app's), Plan purchases without B's code, and no "
          "price or history on the code B quoted too; the Admin's history and plan keep them",
          rem.status_code == 200 and agr.status_code == 200 and gone.status_code == 200 and row_a is not None
          and "MUP7B001" not in str(row_a) and row_a.get("remarks") == "" and row_a.get("updated_by") == ""
          and "MUP7B001" not in said(log_a) and "199.5" not in said(log_a) and mine_or_app(log_a)
          and not any(x["by_whom"] in (ADM, GP, B) for x in log_a)
          and row_a.get("changes") == len(log_a) and "MUP7B001" in said(log_adm) and "MUP7B001" in plan_adm
          and plan_a and "MUP7B001" not in plan_a and set(plan_a) <= {"MUP7A001", "MUP7A002", "MUP7A003"}
          and "MUP7A001" in plan_a and plan_a["MUP7A001"]["price"] is None and plan_a["MUP7A001"]["history"] == []
          and all(r["added_by"] in ("", A) and r["updated_by"] in ("", A) for r in plan_a.values()),
          str([rem.status_code, agr.status_code, gone.status_code, row_a and row_a.get("remarks"), [(x["by_whom"], x["what"]) for x in log_a],
               plan_adm, {c_: (r["price"], len(r["history"])) for c_, r in plan_a.items()}]))
    c.post("/api/desk/agree", json={"id": mixed_id, "undo": True}, headers=h(ADM))     # opened again: its step can be sent
    row_a = next((x for x in c.get("/api/desk", headers=h(A)).json().get("rows") or [] if x["id"] == mixed_id), row_a)
    probe = c.post("/api/desk/change", json={"id": mixed_id, "step": (row_a or {}).get("step")}, headers=h(A))
    c.post("/api/desk/change", json={"id": mixed_id, "remarks": "MU admin two"}, headers=h(ADM))
    stale = c.post("/api/desk/change", json={"id": mixed_id, "remarks": "MU A late", "stamp": (row_a or {}).get("stamp")}, headers=h(A))
    pr_row = probe.json().get("row") or {} if probe.status_code == 200 else {}
    check(f"{k} item 9 (confirm review): a desk change answered to A (nothing changed: the row as it stands) carries no remarks naming B's "
          "code and no other person's name; a stale change names no one ('Someone changed this row')",
          probe.status_code == 200 and probe.json().get("changed") == 0 and pr_row.get("remarks") == "" and pr_row.get("updated_by") == ""
          and pr_row.get("stamp") == (row_a or {}).get("stamp") and stale.status_code == 409
          and str(stale.json().get("detail")).startswith("Someone changed"),
          str([probe.status_code, pr_row, stale.status_code, stale.text[:120]]))
    row_a2 = next((x for x in c.get("/api/desk", headers=h(A)).json().get("rows") or [] if x["id"] == mixed_id), {})
    one = c.post("/api/desk/change", json={"id": mixed_id, "remarks": "MU A one", "stamp": row_a2.get("stamp")}, headers=h(A))
    two = c.post("/api/desk/change", json={"id": mixed_id, "remarks": "MU A two"}, headers=h(A))
    log_a2 = c.get("/api/desk/log", params={"id": mixed_id}, headers=h(A)).json().get("changes") or []
    check(f"{k} item 9 (review): A changes the remarks with the row's stamp as shown (accepted); A's changes show in A's history with "
          "A's name, the Admin's do not", one.status_code == 200 and two.status_code == 200 and (two.json().get("row") or {}).get("updated_by") == A
          and "MU A two" in said(log_a2) and "MUP7B001" not in said(log_a2) and "MU admin two" not in [x["new"] for x in log_a2] and mine_or_app(log_a2),
          str([one.status_code, two.status_code, [(x["by_whom"], x["new"]) for x in log_a2][-4:]]))
    # names, not e-mails (GP, 13 Dec 2026; access.add_names): Plan purchases and the Negotiation desk, as a Buyer and as an
    # Admin, give "<field>_name" beside each address: blank where the address is blank (hidden from this viewer or none), else
    # the person's name on Users and roles (an address not listed there: none)
    c.post("/api/desk/agree", json={"id": mixed_id}, headers=h(ADM))         # the row agreed again: Plan purchases has its rows
    listed = {p["email"].lower(): (p.get("name") or "").strip() for p in c.get("/api/users", headers=h(GP)).json().get("people") or []}
    seen_n, bad_n = {}, []
    for who in (A, ADM):
        dsk = c.get("/api/desk", headers=h(who)).json().get("rows") or []
        lg = c.get("/api/desk/log", params={"id": mixed_id}, headers=h(who)).json().get("changes") or []
        pl = c.get("/api/plan", headers=h(who)).json().get("rows") or []
        for what, recs, fields in (("desk", dsk, ("updated_by",)), ("desk log", lg, ("by_whom",)), ("plan", pl, ("added_by", "updated_by")),
                                   ("plan history", [x for r in pl for x in r.get("history") or []], ("by_whom",))):
            for r in recs:
                for f in fields:
                    e, n = str(r.get(f) or "").strip(), r.get(f + "_name")
                    want = listed.get(e.lower(), "") if e else ""
                    seen_n.setdefault((who, what), set()).add((e, n))
                    if n != want:
                        bad_n.append((who, what, f, e, n, want))
    named = {n for v in seen_n.values() for _, n in v if n}
    check(f"{k} names, not e-mails: /api/plan and the Negotiation desk (/api/desk, /api/desk/log), as Buyer A and as the Admin, carry "
          "<field>_name beside each address: blank where the address is blank (hidden from that viewer), else the person's name on "
          "Users and roles",
          not bad_n and {"Ann Buyer", "Ada Admin"} <= named and all(seen_n.get((w, x)) for w in (A, ADM) for x in ("desk", "plan"))
          and any(e == "" and n == "" for e, n in seen_n.get((A, "plan"), ())),
          str(bad_n[:5]) + " " + str({f"{w.split('@')[0]} {x}": sorted(v)[:4] for (w, x), v in seen_n.items()})[:600])
    c.post("/api/desk/agree", json={"id": mixed_id, "undo": True}, headers=h(ADM))

    # who kept a shared upload: the one-at-a-time upload ("Added from Create cost" of the day) carries whoever added its first line
    row = lambda code: dict(masters.EXAMPLE_ROW, **{"Fabric code": code, "Supplier": MILL7, "Quoted price (Rs/m)": 181, "Order quantity (m)": 1000})
    ad_a = c.post("/api/list/add", json=row("MUP7R001"), headers=h(A))
    ad_b = c.post("/api/list/add", json=row("MUP7R002"), headers=h(B))
    up_of = lambda who, code: next((r.get("upload_id") for rs in _fl(c.get("/api/costs", headers=h(who)).json(), code).values() for r in rs), None)
    ua, ub = up_of(A, "MUP7R001"), up_of(B, "MUP7R002")
    import store
    with store.get().tx() as cx:
        was = (cx.one("SELECT uploaded_by FROM calc_upload WHERE id = %s", (ua,)) or [""])[0]
    with store.get().tx(write="list") as cx:      # as on the site: A added the day's first line from Create cost
        cx.run("UPDATE calc_upload SET uploaded_by = %s WHERE id = %s", (A, ua))
    try:
        cv = {x: {u["id"]: u for u in c.get("/api/calculator", headers=h(x)).json().get("uploads") or []} for x in (A, B, ADM)}
    finally:
        with store.get().tx(write="list") as cx:
            cx.run("UPDATE calc_upload SET uploaded_by = %s WHERE id = %s", (was, ua))
    raw = (cv[ADM].get(ua) or {}).get("uploaded_by")
    check(f"{k} H9 (review): the Calculator's uploads name who kept them only to that person and whoever sees everyone: on the shared "
          "'Added from Create cost' upload B sees no one's name; A sees A's own only; every upload B is shown names B or no one",
          ad_a.status_code == 200 and ad_b.status_code == 200 and ua is not None and ua == ub and raw == A
          and cv[B][ub]["uploaded_by"] == "" and cv[A][ua]["uploaded_by"] == A
          and all(u["uploaded_by"] in ("", B) for u in cv[B].values()) and all(u["uploaded_by"] in ("", A) for u in cv[A].values()),
          str([ad_a.status_code, ad_b.status_code, ua, ub, raw, (cv[B].get(ub) or {}).get("uploaded_by"), (cv[A].get(ua) or {}).get("uploaded_by")]))

    # a batch that added its lines and stopped before it was marked done (a restart): finished again, its lines are Added
    import threading
    import time
    from rules import quote_job, uploads
    real, hit = quote_job._add_passed, threading.Event()

    def stops_after(*a, **kw):
        real(*a, **kw)
        hit.set()
        raise store.StoreUnavailable("made up for the check: the server stopped after adding the lines")
    quote_job._add_passed = stops_after
    try:
        rr = start(c, _book(quote_rows(n=3, prefix="MUP7Q", no_ppi=0, no_code=0, supplier=MILL7)), name="MU restart.xlsx", headers=h(A))
        hit.wait(120)
    finally:
        quote_job._add_passed = real
    i = uploads.id_of(rr.json().get("batch"))
    t0 = time.time()
    while i in quote_job._running and time.time() - t0 < 30:
        time.sleep(0.1)
    mid = c.get(f"/api/uploads/{rr.json()['batch']}", headers=h(A)).json()
    quote_job._finish(i)
    end = c.get(f"/api/uploads/{rr.json()['batch']}", headers=h(A)).json()
    lines_q = _fl(c.get("/api/costs", headers=h(A)).json(), "MUP7Q")
    check(f"{k} I1 (review): a batch that added its lines and stopped before it was marked done is finished again with its lines Added "
          "(not 'Already in your Right cost'), each line once",
          hit.is_set() and mid.get("status") not in ("completed", None) and end.get("status_words") == "Added" and (end.get("result") or {}).get("added") == 3
          and not (end.get("result") or {}).get("already") and [x["status_words"] for x in end.get("lines") or []] == ["Added"] * 3
          and sorted(len(v) for v in lines_q.values()) == [1, 1, 1],
          str([hit.is_set(), mid.get("status"), end.get("status_words"), end.get("result"), [x.get("status_words") for x in end.get("lines") or []]]))
    from rules import calculator
    q_up = next((r.get("upload_id") for rs in lines_q.values() for r in rs), None)
    q_label = (({u["id"]: u for u in c.get("/api/calculator", headers=h(A)).json().get("uploads") or []}).get(q_up) or {}).get("label", "")
    check(f"{k} I1 (confirm review): a Bulk upload's lines sit under an upload labelled with the batch's number (two files of one name in "
          "the same second stay two uploads)", q_label.endswith(f" · {rr.json()['batch']}"), q_label)

    # a person's own line removed since: still theirs by key (the quote history), another's still not found
    q1 = next(str(r["id"]) for r in lines_q["MUP7Q001"])
    rm_q = c.post("/api/list/remove", json={"ids": [q1]}, headers=h(A))
    own_gone = c.post("/api/item-status", json={"changes": {f"Fabric list|{q1}": {"status": "Dropped"}}}, headers=h(A)).status_code
    b_gone = c.post("/api/item-status", json={"changes": {f"Fabric list|{q1}": {"status": "Dropped"}}}, headers=h(B)).status_code
    check(f"{k} H9 (confirm review): A acts by key on A's own line removed since (its quote history says whose); B is still refused (404)",
          rm_q.status_code == 200 and own_gone == 200 and b_gone == 404, str([rm_q.status_code, own_gone, b_gone]))

    # an upload kept through Claude as A ("Ann Buyer via Claude"): A is told it was A, by e-mail; B is not shown it
    via = _as_claude(A, quote_job.keep_passed, "MU via Claude.xlsx", _book(quote_rows(n=1, prefix="MUP7V", no_ppi=0, no_code=0, supplier=MILL7)), {},
                     who="Ann Buyer via Claude")         # as calculator_upload records it (access.VIA_CLAUDE)
    v_up = via.get("upload_id")
    as_a = _as_claude(A, lambda: {u["id"]: u for u in calculator.view()["uploads"]})
    as_b = {u["id"]: u for u in c.get("/api/calculator", headers=h(B)).json().get("uploads") or []}
    check(f"{k} H9 (confirm review): who kept an upload is compared by e-mail: A's own through Claude ('<name> via Claude') shows to A; B is "
          "not shown it", via.get("added") == 1 and (as_a.get(v_up) or {}).get("uploaded_by") == "Ann Buyer via Claude" and v_up not in as_b,
          str([via.get("added"), (as_a.get(v_up) or {}).get("uploaded_by"), v_up in as_b]))


class _Undo(Exception):
    pass


def _stage2_fixes(c, check, k):
    """The stage 2 review's fixes (12 Dec 2026), on made-up lines: a line added from Create cost is written in one transaction
    with its owner row (a failure in between leaves neither; a desk sync can never see it without an owner), a quote kept with
    no owner takes its line's owner, and an upload's file asked by a number that is not one is 404, not 500."""
    import masters
    import store
    import data_calculator as dc
    import data_quote_history as dqh
    from rules import calculator, common, fabric_list, quote_history, rightcost
    sel = dict(masters.EXAMPLE_ROW, **{"Fabric code": "MUP7T001", "Supplier": MILL7, "Quoted price (Rs/m)": 181})
    real = dc.add_rows

    def broken(*a, **kw):
        raise RuntimeError("made-up failure between the line and its owner row")
    dc.add_rows = broken
    try:
        fabric_list.list_add(dict(sel), who=A)
        failed = False
    except RuntimeError:
        failed = True
    finally:
        dc.add_rows = real
    log = common.read_log()
    left = int((log["Fabric code"].astype(str) == "MUP7T001").sum()) if "Fabric code" in log.columns else -1
    got = fabric_list.list_add(dict(sel), who=A)
    owner = rightcost.line_owners().get(str(got.get("id")))
    check(f"{k} (stage 2 review) a line from Create cost and its owner row are one transaction: a failure writing the owner row "
          "leaves no line behind; the line added then is A's at once",
          failed and left == 0 and owner == A, str([failed, left, owner]))

    qid = "MU-STAGE2-REVIEW-1"
    st = store.get()
    q = {"quote_id": qid, "code": "MUP7T001", "mill": MILL7, "price": 181}
    try:
        with st.tx(write=dqh.KIND) as db:
            dqh.add(db, dict(q, owner_email=""), "a desk sync", "2026-12-12")
            dqh.add(db, dict(q, owner_email=A), "a desk sync", "2026-12-12")
            first = dqh.kept_owners(db).get(qid)
            dqh.add(db, dict(q, owner_email=B), "a desk sync", "2026-12-12")
            dqh.add(db, dict(q, owner_email=""), "a desk sync", "2026-12-12")
            after = dqh.kept_owners(db).get(qid)
            n = db.one("SELECT count(*) FROM quote_history WHERE quote_id = %s", (qid,))[0]
    finally:
        with st.tx(write=dqh.KIND) as db:
            db.run("DELETE FROM quote_history WHERE quote_id = %s", (qid,))
    picks = [quote_history._to_keep({"id": 1, "owner_email": A}, have) for have in ({}, {"1": ""}, {"1": A})] + \
        [quote_history._to_keep({"id": 1, "owner_email": ""}, {"1": ""})]
    check(f"{k} (stage 2 review) a quote kept with no owner takes its line's owner on the next sync (once: a kept owner is never "
          "changed, nor blanked); quote_history.keep sends only those and the new ones",
          first == A and after == A and n == 1 and picks == [True, True, False, False], str([first, after, n, picks]))

    codes = [c.get(f"/api/calculator/uploads/{x}/file", headers=h(ADM)).status_code for x in ("abc", "99999999999999999999")]
    refused = []
    for x in ("abc", "", None, "1.5", "-3", 2 ** 70):
        try:
            calculator.upload_file(x)
            refused.append(None)
        except common.Refused as e:
            refused.append(e.status_code)
    check(f"{k} (stage 2 review) an upload's file asked by a number that is not one (a word, a blank, a fraction, out of range): "
          "404, never a 500", all(x == 404 for x in refused) and all(x in (404, 422) for x in codes), str([refused, codes]))


def _backfill(a_ids, b_ids):
    """db/180_line_owner.sql's UPDATEs run again on made-up rows set back to nobody's, in a transaction rolled back after:
    A's first line (its Uploads batch names its upload), A's second with its quote's added_by an e-mail and no batch, A's third
    with neither but its upload's uploaded_by an e-mail, and B's first with only words ("AI assistant", "<name> via Claude").
    Answers (ok, detail)."""
    import store
    st = store.get()
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "db", "180_line_owner.sql")
    got = {}
    try:
        with st.tx(write="migrate") as c:
            ids = a_ids[:3] + b_ids[:1]
            ups = {q: u for q, u in c.all("SELECT quote_id, upload_id FROM calc_row WHERE quote_id = ANY(%s)", (ids,))}
            # every line nobody's again, its quote history too
            c.run("UPDATE calc_row SET owner_email = '' WHERE quote_id = ANY(%s)", (ids,))
            c.run("UPDATE quote_history SET owner_email = '' WHERE quote_id = ANY(%s)", (ids,))
            # A's 2nd and 3rd lines: moved to an upload of their own that no Uploads batch names
            for q, by_quote, by_upload in ((ids[1], A.upper(), "Ann Buyer"), (ids[2], "Ann Buyer via Claude", A)):
                uid = c.one("INSERT INTO calc_upload (label, filename, kind, mill, plant, uploaded_by, uploaded_at) "
                            "VALUES (%s, 'mu.xlsx', 'RightPrice template', '', '', %s, '2026-12-12T00:00:00') RETURNING id", (f"MU backfill {q}", by_upload))[0]
                c.run("UPDATE calc_row SET upload_id = %s WHERE quote_id = %s", (uid, q))
                c.run("UPDATE quote SET added_by = %s WHERE legacy_id = %s", (by_quote, q))
            # B's line: only words, nowhere an e-mail
            uid = c.one("INSERT INTO calc_upload (label, filename, kind, mill, plant, uploaded_by, uploaded_at) "
                        "VALUES ('MU backfill 2', 'mu2.xlsx', 'RightPrice template', '', '', 'AI assistant', '2026-12-12T00:00:00') RETURNING id")[0]
            c.run("UPDATE calc_row SET upload_id = %s WHERE quote_id = %s", (uid, ids[3]))
            c.run("UPDATE quote SET added_by = 'Ben Buyer via Claude' WHERE legacy_id = %s", (ids[3],))
            for stmt in st._sql_file(path):
                c.run(stmt)
            got = dict(c.all("SELECT quote_id, owner_email FROM calc_row WHERE quote_id = ANY(%s)", (ids,)))
            hist = dict(c.all("SELECT quote_id, max(owner_email) FROM quote_history WHERE quote_id = ANY(%s) GROUP BY quote_id", (ids,)))
            got = {"lines": [got.get(q) for q in ids], "history": [hist.get(q) for q in ids], "batch_upload": ups.get(ids[0])}
            raise _Undo()
    except _Undo:
        pass
    want = [A, A, A, ""]
    ok = got.get("lines") == want and all(h_ in (None, w) for h_, w in zip(got.get("history") or [], want)) and any(got.get("history") or [])
    return ok, str(got)
