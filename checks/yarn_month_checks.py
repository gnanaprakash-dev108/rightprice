"""Yarn prices by month (GP, 14 Dec 2026; rules/yarn_prices.py, R1-R6), on the made-up yarn master and made-up files built here
(never a file of GP's). check_server.py calls run() from its part "yarnlist" with one line, after checks/yarn_list_checks.py.

"This month" is the server clock's (the checks' months are worked out from it). The first fill is off at the checks' start
(RIGHTPRICE_YARN_FIRST_FILL=off) and run here. Checked: the first fill (the current month from today's yarn master, once); R2 both
ways (a current-month Save writes Yarn_Rates in one rate version, a past month's only its dated rates); R3 (a blank Rs/kg is
saved as Rs 1, a placeholder, and Create cost on it says Ask break-up); R4 (a yarn a bulk upload names that is not on the list
is added once, at Rs 1, and the lines are costed; a name whose count does not read is not added); R5 (a Similar name finds its
yarn; a name given to two yarns is refused, naming it); the stamp (409); Migrate (R6); the template and the upload (good and bad
rows, by row number). Everything written is put back at the end (the rate version before, the month prices taken out), so the
parts after it see the master as it was; Qlty-1 stays Rs 199.34."""
import io


def _file(rows, heads=None):
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Yarn prices"
    ws.append(heads or ["Yarn", "Similar names", "Composition", "Count", "Resultant count in Ne", "Rs/kg", "Dye charge"])
    for r in rows:
        ws.append(list(r))
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def run(c, check, server):
    import pandas as pd
    import data_dated
    import masters
    import store
    from checks.fixtures import made_up      # noqa: F401  (the made-up data's home, as every check)
    from rules import access, common, rate_versions, yarn_prices
    k = "Yarn prices by month:"
    gp_h = {"X-MS-CLIENT-PRINCIPAL-NAME": "gp@example.com"}
    now = yarn_prices.this_month()
    past, older = "2026-10", "2026-09"

    def page(month=None):
        return c.get("/api/yarn-prices", params={"month": month} if month else {}).json()

    def rows(month=None):
        return {r["key"]: r for r in page(month)["rows"]}

    def master():
        return {str(r["Yarn key"]): r for r in common.get_masters()["Yarn_Rates"].to_dict("records")}

    def version():
        return (rate_versions.versions().get("in_use") or {}).get("id")

    def qlty1(**more):
        return c.post("/api/cost", json=dict(masters.EXAMPLE_ROW, **more))

    q0 = round(qlty1().json()["total_per_m"], 2)
    v0 = version()
    y0 = master()
    check(f"{k} the addresses' permissions: reads with Prices (page:prices), Save, Migrate and Upload with do:edit_rates",
          all(access.ROUTES.get(f"GET {p}") == "page:prices" for p in ("/api/yarn-prices", "/api/yarn-prices/{month}/template"))
          and all(access.ROUTES.get(f"POST {p}") == "do:edit_rates" for p in ("/api/yarn-prices/{month}", "/api/yarn-prices/{month}/migrate",
                                                                             "/api/yarn-prices/{month}/upload")),
          str({x: v for x, v in access.ROUTES.items() if "yarn-prices" in x}))
    p0 = page()
    check(f"{k} R1: Yarn_Rates has the columns Similar names and Dye charge (existing yarns: blank and \"To be added\")",
          {"Similar names", "Dye charge"} <= set(common.get_masters()["Yarn_Rates"].columns)
          and all(r["dye"] == "To be added" and r["similar"] == "" for r in p0["rows"]), str(p0["rows"][:2]))

    # ---------------------------------------------------------------- R4: a yarn a bulk upload names that is not on the list
    tpl = pd.DataFrame([dict(masters.EXAMPLE_ROW, **{"Fabric code": "MUYM-1", "Warp yarn": "MU Hemp 30 Lea", "Weft yarn": "Cotton 40S"}),
                        dict(masters.EXAMPLE_ROW, **{"Fabric code": "MUYM-2", "Warp yarn": "MU Hemp 30 Lea", "Weft yarn": "MU Hemp 30 Lea"}),
                        dict(masters.EXAMPLE_ROW, **{"Fabric code": "MUYM-3", "Warp yarn": "MU Mystery yarn"})])
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        tpl.to_excel(xw, sheet_name="Fabrics", index=False)
    vb = version()
    bulk = c.post("/api/bulk", files={"file": ("yarn month bulk (made up).xlsx", buf.getvalue())}, headers=gp_h)
    res = bulk.json().get("results") if bulk.status_code == 200 else None
    err = {r[res["columns"].index("Fabric code")]: r[res["columns"].index("Error")] for r in res["rows"]} if res else {}
    hemp = master().get("MU Hemp 30 Lea") or {}
    with store.get().tx() as tx:
        nv = tx.one("SELECT count(*) FROM rate_version WHERE id > %s", (vb,))[0]
    check(f"{k} R4: a bulk upload naming \"MU Hemp 30 Lea\" (not on the list) on two lines adds it once, in one rate version, at Rs 1 "
          "(Composition MU Hemp, Count 30 Lea, Ne 10.71, Basis \"Placeholder: added by a costing (gp@example.com, ...), Rs 1\"), "
          "and both lines are costed",
          bulk.status_code == 200 and not err.get("MUYM-1") and not err.get("MUYM-2") and nv == 1 and hemp.get("Rate Rs/kg") == 1
          and hemp.get("Blend") == "MU Hemp" and hemp.get("Count") == "30 Lea" and abs(float(hemp.get("Count Ne (resultant)") or 0) - 10.71) < 0.01
          and str(hemp.get("Basis")).startswith("Placeholder: added by a costing (gp@example.com,") and rows()["MU Hemp 30 Lea"]["rate"] == 1,
          f"{bulk.status_code} {err} {nv} {hemp}")
    check(f"{k} R4: a name whose count does not read (\"MU Mystery yarn\") is not added, and the line says why",
          "not on the list" in (err.get("MUYM-3") or "") and "MU Mystery yarn" not in master(), str(err.get("MUYM-3")))

    pc = page()
    check(f"{k} the cold review: a yarn a costing added (Rs 1) does not make {yarn_prices.label(now)} a month with prices, nor a nearest "
          "month to copy from; the page counts the yarns with no price in the month",
          pc["has_prices"] is False and now not in data_dated.months_with_rates(leave_out=(yarn_prices.COSTING,))
          and pc["counts"]["no_price"] == pc["counts"]["yarns"] - 1, str({x: pc[x] for x in pc if x != "rows"}))

    # ---------------------------------------------------------------- R4 fires only on a real costing run (the cold review, 14 Dec 2026)
    ramie = qlty1(**{"Warp yarn": "MU Ramie 40S", "Weft yarn": "MU Ramie 40S"})
    check(f"{k} R4: Create cost's live figures (POST /api/cost) on \"MU Ramie 40S\" (not on the list) add nothing: refused \"not on the "
          "list\" as before, nothing waiting to be added, the list unchanged",
          ramie.status_code == 400 and "not on the list" in ramie.text and not yarn_prices._pending and "MU Ramie 40S" not in master()
          and masters.AUTO_ON.get() is False, f"{ramie.status_code} {ramie.text[:200]} {list(yarn_prices._pending)}")
    with masters.costing_run():
        on_run = masters.cost(dict(masters.EXAMPLE_ROW, **{"Warp yarn": "MU Ramie 40S"}), common.get_masters())
    waiting = [r["Yarn key"] for r, _ in yarn_prices._pending.values()]
    yarn_prices._pending.clear()
    check(f"{k} R4: inside a costing run (masters.costing_run: Add to list, bulk upload, a file checked or added, the background costing) "
          "the same yarn is costed on Rs 1 and waits to be added; outside it, off again",
          on_run["total_per_m"] > 0 and waiting == ["MU Ramie 40S"] and masters.AUTO_ON.get() is False, str(waiting))

    # ---------------------------------------------------------------- the first fill
    before = page()
    n1 = yarn_prices.first_fill(who="checks")
    p1 = page()
    n2 = yarn_prices.first_fill(who="checks")
    check(f"{k} first fill: with no month priced (the costing's Rs 1 yarn left out), {yarn_prices.label(now)} is filled once from today's "
          f"yarn master ({len(y0)} yarns, the same figures; the costing's yarn kept at Rs 1); a second run does nothing",
          not before["has_prices"] and n1 == len(y0) and n2 == 0 and p1["has_prices"] and p1["counts"]["yarns"] == len(y0) + 1
          and all(r["dated"] and (abs(r["rate"] - float(y0[r["key"]]["Rate Rs/kg"])) < 1e-9 if r["key"] in y0 else r["rate"] == 1)
                  for r in p1["rows"]),
          f"{before['has_prices']} {n1} {n2} {p1['counts']}")
    check(f"{k} the month's answer: label, this month, 2010 first, nearest months, can_edit with do:edit_rates, a stamp",
          p1["label"] == yarn_prices.label(now) and p1["this_month"] == now and p1["first_month"] == "2010-01" and p1["can_edit"] is True
          and p1["stamp"] and page(past)["has_prices"] is False and page(past)["nearest"]["later"] == now, str({x: p1[x] for x in p1 if x != "rows"}))
    nxt = f"{int(now[:4]) + 1}-01" if now.endswith("-12") else f"{now[:5]}{int(now[5:]) + 1:02d}"
    check(f"{k} a month still to come, and one before 2010, are refused", c.get("/api/yarn-prices", params={"month": nxt}).status_code == 400
          and c.get("/api/yarn-prices", params={"month": "2009-12"}).status_code == 400)
    check(f"{k} Qlty-1 unchanged by the first fill (Rs {q0})", round(qlty1().json()["total_per_m"], 2) == q0)

    # ---------------------------------------------------------------- R2: the current month writes Yarn_Rates; a past month only its dated rates
    sv = c.post(f"/api/yarn-prices/{now}", json={"based_on": p1["stamp"], "changes": [{"key": "Cotton 50S", "rate": 512.5}]}, headers=gp_h)
    v1 = version()
    m1 = master()
    check(f"{k} R2: Save of {yarn_prices.label(now)} (Cotton 50S Rs 512.50) writes the month and Yarn_Rates in one new rate version",
          sv.status_code == 200 and v1 != v0 and m1["Cotton 50S"]["Rate Rs/kg"] == 512.5 and rows()["Cotton 50S"]["rate"] == 512.5
          and "typed by gp@example.com" in str(m1["Cotton 50S"]["Basis"]), f"{sv.status_code} {sv.text[:200]} {v0} {v1}")
    nd = c.post(f"/api/yarn-prices/{now}", json={"based_on": page()["stamp"], "changes": ["Cotton 50S"]}, headers=gp_h)
    with store.get().tx() as tx:
        d50 = tx.one("SELECT count(*) FROM yarn_rate_dated WHERE yarn_key = 'Cotton 50S'")[0]
    same = c.post(f"/api/yarn-prices/{now}", json={"based_on": page()["stamp"], "changes": [{"key": "Cotton 50S", "rate": 512.5, "dye": "To be added"}]},
                  headers=gp_h)
    with store.get().tx() as tx:
        d50b = tx.one("SELECT count(*) FROM yarn_rate_dated WHERE yarn_key = 'Cotton 50S'")[0]
    check(f"{k} a change that is not {{key, rate, dye, similar}} is refused (400, not 500); a save of the price and Dye charge held "
          "writes nothing: no dated rate, no rate version, saved 0",
          nd.status_code == 400 and same.status_code == 200 and same.json().get("saved") == 0 and same.json().get("rate_version") is None
          and d50b == d50 and version() == v1, f"{nd.status_code} {same.status_code} {same.text[:200]} {d50} {d50b}")
    pp = page(past)
    sp = c.post(f"/api/yarn-prices/{past}", json={"based_on": pp["stamp"], "changes": [{"key": "Cotton 60S", "rate": "6,01"}]}, headers=gp_h)
    check(f"{k} R2: Save of {yarn_prices.label(past)} writes only its dated rate: no rate version, Yarn_Rates' Cotton 60S unchanged",
          sp.status_code == 200 and version() == v1 and master()["Cotton 60S"]["Rate Rs/kg"] == y0["Cotton 60S"]["Rate Rs/kg"]
          and rows(past)["Cotton 60S"]["rate"] == 601 and rows(past)["Cotton 50S"]["rate"] is None and rows(past)["Cotton 50S"]["dated"] is False,
          f"{sp.status_code} {sp.text[:200]}")
    stale = c.post(f"/api/yarn-prices/{past}", json={"based_on": pp["stamp"], "changes": [{"key": "Cotton 60S", "rate": 602}]}, headers=gp_h)
    bad = [c.post(f"/api/yarn-prices/{past}", json={"based_on": page(past)["stamp"], "changes": [ch]}, headers=gp_h).status_code
           for ch in ({"key": "Cotton 60S", "rate": 0}, {"key": "Cotton 60S", "rate": 20001}, {"key": "Cotton 60S", "rate": "abc"},
                      {"key": "MU No such yarn", "rate": 300}, {"key": "Cotton 60S", "dye": "blue"})]
    check(f"{k} a save on an old stamp is refused (409); a rate of 0, above Rs 20,000 or a word, an unknown yarn and a Dye charge that is "
          "not a figure, Dyed yarn or To be added are refused (400)", stale.status_code == 409 and bad == [400] * 5, f"{stale.status_code} {bad}")

    # ---------------------------------------------------------------- R3: a blank Rs/kg is Rs 1, and a costing on it says Ask break-up
    r3 = c.post(f"/api/yarn-prices/{now}", json={"based_on": page()["stamp"], "changes": [{"key": "Cotton 60S", "rate": "", "dye": "Dyed yarn"}]},
                headers=gp_h)
    row60 = rows()["Cotton 60S"]
    cost60 = qlty1(**{"Warp yarn": "Cotton 60S", "Weft yarn": "Cotton 60S", "Quoted price (Rs/m)": 200})
    b60 = cost60.json() if cost60.status_code == 200 else {}
    check(f"{k} R3: a blank Rs/kg is saved as Rs 1, Basis \"{masters.RS1_BASIS}\" (⚠), in the month and Yarn_Rates; its Dye charge kept; "
          "the month counts 2 at Rs 1 (with the costing's MU Hemp 30 Lea)",
          r3.status_code == 200 and row60["rate"] == 1 and row60["basis"] == masters.RS1_BASIS and row60["placeholder"] and row60["dye"] == "Dyed yarn"
          and master()["Cotton 60S"]["Rate Rs/kg"] == 1 and master()["Cotton 60S"]["Basis"] == masters.RS1_BASIS
          and page()["counts"]["rs1"] == 2, f"{r3.status_code} {r3.text[:200]} {row60}")
    check(f"{k} R3: Create cost on the Rs 1 yarn is costed, its yarn a placeholder, and the verdict is Ask break-up (no target quoted)",
          cost60.status_code == 200 and "Warp yarn" in b60.get("placeholders", []) and b60.get("brief", {}).get("stance") == "ask"
          and "no price yet for Cotton 60S" in " ".join(b60["brief"].get("weak") or []),
          f"{cost60.status_code} {b60.get('placeholders')} {b60.get('brief', {}).get('stance')} {b60.get('brief', {}).get('weak')}")
    # dec15 P3 (15 Dec 2026): Rs 1/kg means no price yet whatever its Basis says. A file that held the number 1 saved it as a firm
    # price, so count matching landed on it; now a typed or uploaded 1 is saved as the placeholder, and an old firm Rs 1 is one too
    t1 = c.post(f"/api/yarn-prices/{now}", json={"based_on": page()["stamp"], "changes": [{"key": "Cotton 60/2", "rate": "1"}]}, headers=gp_h)
    r602 = rows()["Cotton 60/2"]
    c602 = qlty1(**{"Warp yarn": "Cotton 60/2", "Quoted price (Rs/m)": 200})
    b602 = c602.json() if c602.status_code == 200 else {}
    firm1 = {"Rate Rs/kg": 1, "Basis": "Yarn prices December 2026: from a made-up file, by someone, 2026-12-14"}
    check(f"{k} P3: a priced yarn typed to Rs 1 is saved as \"{masters.RS1_BASIS}\" (⚠), and a costing on it names it a placeholder and "
          "says Ask break-up; a Rs 1 row with a firm Basis is no price yet (not priced, so no count match lands on it)",
          t1.status_code == 200 and r602["rate"] == 1 and r602["basis"] == masters.RS1_BASIS and r602["placeholder"]
          and "Warp yarn" in b602.get("placeholders", []) and b602.get("brief", {}).get("stance") == "ask"
          and masters.is_rs1(firm1["Rate Rs/kg"], firm1["Basis"]) and not masters.priced(firm1)
          and masters.priced({"Rate Rs/kg": 1.5, "Basis": "firm"}),
          f"{t1.status_code} {t1.text[:200]} {r602} {b602.get('placeholders')} {b602.get('brief', {}).get('stance')}")
    back = c.post(f"/api/yarn-prices/{now}", json={"based_on": page()["stamp"], "changes": [{"key": "Cotton 60/2", "rate": "486"}]}, headers=gp_h)
    check(f"{k} P3: Cotton 60/2 typed back to Rs 486, a firm price again", back.status_code == 200 and rows()["Cotton 60/2"]["rate"] == 486
          and not rows()["Cotton 60/2"]["placeholder"], back.text[:200])

    # ---------------------------------------------------------------- R5: Similar names
    s5 = c.post(f"/api/yarn-prices/{now}", json={"based_on": page()["stamp"], "changes": [{"key": "Cotton 40S", "similar": " MU 40C ; mu combed 40 "}]},
                headers=gp_h)
    by_sim = qlty1(**{"Warp yarn": "mu40c", "Weft yarn": "MU Combed 40"})
    dup = c.post(f"/api/yarn-prices/{now}", json={"based_on": page()["stamp"], "changes": [{"key": "Cotton 50S", "similar": "MU 40 C"}]}, headers=gp_h)
    key_as = c.post(f"/api/yarn-prices/{now}", json={"based_on": page()["stamp"], "changes": [{"key": "Cotton 50S", "similar": "cotton 40s"}]}, headers=gp_h)
    check(f"{k} R5: Similar names saved trimmed (\"MU 40C; mu combed 40\"); Create cost on \"mu40c\" x \"MU Combed 40\" is Cotton 40S's, Rs {q0}",
          s5.status_code == 200 and rows()["Cotton 40S"]["similar"] == "MU 40C; mu combed 40" and by_sim.status_code == 200
          and round(by_sim.json()["total_per_m"], 2) == q0, f"{s5.status_code} {by_sim.status_code} {by_sim.text[:200]}")
    check(f"{k} R5: a Similar name another yarn has (case and spaces ignored), or another yarn's key, is refused naming it; nothing saved",
          dup.status_code == 400 and "MU 40 C" in dup.json()["detail"] and "Cotton 40S" in dup.json()["detail"]
          and key_as.status_code == 400 and "cotton 40s" in key_as.json()["detail"] and rows()["Cotton 50S"]["similar"] == "",
          f"{dup.text[:200]} {key_as.text[:200]}")

    # ---------------------------------------------------------------- R6: Migrate
    pm = page(older)
    mg = c.post(f"/api/yarn-prices/{older}/migrate", json={"from": now}, headers=gp_h)
    mo = rows(older)
    again = c.post(f"/api/yarn-prices/{older}/migrate", json={"from": now}, headers=gp_h)
    empty = c.post("/api/yarn-prices/2026-08/migrate", json={"from": "2015-01"}, headers=gp_h)
    from foundation import audit
    log = audit.rows(entity=yarn_prices.AUDIT, entity_id=older)
    n_now = page()["counts"]["yarns"]
    check(f"{k} R6: Migrate copies every yarn's Rs/kg of {yarn_prices.label(now)} into the empty {yarn_prices.label(older)} ({n_now} yarns), "
          "\"Copied from ...\", a Rs 1 staying a placeholder; no rate version (a past month); 'copied from' in the answer",
          not pm["has_prices"] and mg.status_code == 200 and mg.json().get("copied") == n_now and mg.json().get("copied_from") == yarn_prices.label(now)
          and mo["Cotton 50S"]["rate"] == 512.5 and mo["Cotton 50S"]["basis"].startswith(f"Copied from {yarn_prices.label(now)}: ")
          and mo["Cotton 60S"]["rate"] == 1 and mo["Cotton 60S"]["placeholder"] and mg.json().get("rate_version") is None,
          f"{mg.status_code} {mg.text[:300]}")
    check(f"{k} R6: a month with prices is not migrated into (409); a month with none to copy is refused (400); the copy is in the change "
          "record with who, from which month and how many yarns",
          again.status_code == 409 and empty.status_code == 400
          and any(x.get("who") == "gp@example.com" and (x.get("after") or {}).get("yarns") == n_now and (x.get("after") or {}).get("from") == now
                  for x in log["rows"]), f"{again.status_code} {empty.status_code} {str(log)[:300]}")

    # ---------------------------------------------------------------- the template and the upload (Y7)
    t = c.get(f"/api/yarn-prices/{now}/template")
    tdf = pd.read_excel(io.BytesIO(t.content), sheet_name="Yarn prices") if t.status_code == 200 else None
    te = c.get("/api/yarn-prices/2012-03/template")
    tedf = pd.read_excel(io.BytesIO(te.content), sheet_name="Yarn prices") if te.status_code == 200 else None
    check(f"{k} the template is the table's columns in order, filled with the month's rows; a month with no prices gives the headings only",
          tdf is not None and list(tdf.columns) == yarn_prices.COLUMNS and len(tdf) == n_now and tedf is not None and len(tedf) == 0
          and list(tedf.columns) == yarn_prices.COLUMNS, f"{t.status_code} {None if tdf is None else list(tdf.columns)}")
    up_rows = [("MU Combed 40", "", "Cotton", "40S", 40, 455, "To be added"),          # row 2: Cotton 40S by its Similar name
               ("MU Bamboo 30S", "MU Bam 30; mu bamboo thirty", "MU Bamboo", "30S", 30, None, "Dyed yarn"),     # row 3: new, Rs 1
               ("MU Linen 44 Lea", "", "", "44 Lea", 15.71, 900, "To be added"),        # row 4: Composition missing
               ("MU Nylon 20D", "", "MU Nylon", "20D", "abc", 700, "To be added"),     # row 5: Ne not a number
               ("Cotton 50S", "", "Cotton", "50S", 50, 530, "blue"),                    # row 6: a Dye charge that is no figure
               ("Cotton 50S", "MU 40C", "Cotton", "50S", 50, 530, "12"),                # row 7: MU 40C finds Cotton 40S too: two yarns
               ("MU Combed 40", "", "Cotton", "40S", 40, 460, "To be added")]          # row 8: Cotton 40S again
    up = c.post(f"/api/yarn-prices/{past}/upload", files={"file": ("yarn prices (made up).xlsx", _file(up_rows))}, headers=gp_h)
    ub = up.json() if up.status_code == 200 else {}
    rp = rows(past)
    why = {x["row"]: x["text"] for x in ub.get("rejected") or []}
    check(f"{k} upload into {yarn_prices.label(past)}: 2 rows taken (Cotton 40S by its Similar name at Rs 455; MU Bamboo 30S added, Rs/kg blank "
          "= Rs 1), 5 listed by row number with why",
          up.status_code == 200 and ub.get("taken") == 2 and ub.get("added") == 1 and rp["Cotton 40S"]["rate"] == 455
          and rp["MU Bamboo 30S"]["rate"] == 1 and rp["MU Bamboo 30S"]["placeholder"] and rp["MU Bamboo 30S"]["dye"] == "Dyed yarn"
          and rp["MU Bamboo 30S"]["similar"] == "MU Bam 30; mu bamboo thirty" and sorted(why) == [4, 5, 6, 7, 8]
          and why[4] == "Row 4: Composition missing" and "Resultant count in Ne" in why[5] and "Dye charge" in why[6]
          and "two yarns" in why[7] and "row 2" in why[8], f"{up.status_code} {str(ub)[:600]}")
    check(f"{k} the upload into a past month left today's rates alone (Cotton 40S in Yarn_Rates unchanged); the new yarn is on the list at Rs 1",
          master()["Cotton 40S"]["Rate Rs/kg"] == y0["Cotton 40S"]["Rate Rs/kg"] and master().get("MU Bamboo 30S", {}).get("Rate Rs/kg") == 1)
    # a past month's prices alone (the yarn list as it is) are its dated rates only: no rate version (R2)
    same = c.post(f"/api/yarn-prices/{past}/upload", files={"file": ("yarn prices again (made up).xlsx", _file(
        [("Cotton 40S", "", "Cotton", "40S", 40, 470, rp["Cotton 40S"]["dye"])]))}, headers=gp_h)
    sb = same.json() if same.status_code == 200 else {}
    check(f"{k} an upload into {yarn_prices.label(past)} of a price alone (the yarn's other columns as on the list) writes its dated rate and "
          "no rate version (R2)", same.status_code == 200 and sb.get("taken") == 1 and sb.get("rate_version") is None
          and rows(past)["Cotton 40S"]["rate"] == 470, f"{same.status_code} {str(sb)[:300]}")
    ul = next((u for u in c.get("/api/uploads", params={"limit": 500}).json().get("rows", []) if u.get("filename") == "yarn prices (made up).xlsx"), None)
    check(f"{k} the upload has its row on the Uploads page (Yarn prices)", ul is not None and ul.get("object") == "Yarn prices", str(ul)[:300])
    notpl = c.post(f"/api/yarn-prices/{past}/upload", files={"file": ("not ours.xlsx", _file([("a", "b")], heads=["Yarn", "Composition"]))}, headers=gp_h)
    check(f"{k} a file without the template's columns is refused naming them", notpl.status_code == 400 and "Count" in notpl.json().get("detail", ""),
          notpl.text[:200])

    # ---------------------------------------------------------------- the cold review's small ones (14 Dec 2026)
    check(f"{k} a whole number read from Excel as 40.0 is written \"40\" (Count, Yarn)", yarn_prices._text(40.0) == "40"
          and yarn_prices._text(40.5) == "40.5" and yarn_prices._text(" 2/40 ") == "2/40")
    import yarn_seed

    def similar(pairs):         # an old clash, written straight to a rate version as an older master might hold one
        st = store.get()
        with st.tx(write="rates") as tx:
            row = tx.one("SELECT id, workbook FROM rate_version ORDER BY id DESC LIMIT 1")
            wb = pd.read_excel(io.BytesIO(bytes(row[1])), sheet_name=None)
            yarn_seed.yarn_columns(wb)
            yr = wb["Yarn_Rates"]
            yr[yarn_seed.SIMILAR] = yr[yarn_seed.SIMILAR].astype(object)
            for key, v in pairs.items():
                yr.loc[yr["Yarn key"].astype(str) == key, yarn_seed.SIMILAR] = v
            st._insert_rates(tx, masters.workbook(wb), "checks: Similar names (made up)", "checks")
        common._cache.pop("#rates", None)
    similar({"Cotton 12S": "MU Old", "Cotton 16S": "MU Old"})
    ok_ = c.post(f"/api/yarn-prices/{now}", json={"based_on": page()["stamp"], "changes": [{"key": "Cotton 24S", "similar": "MU New one"}]}, headers=gp_h)
    new_ = c.post(f"/api/yarn-prices/{now}", json={"based_on": page()["stamp"], "changes": [{"key": "Cotton 30S", "similar": "MU New one"}]}, headers=gp_h)
    up_old = c.post(f"/api/yarn-prices/{now}/upload", files={"file": ("old clash (made up).xlsx", _file([("Cotton 32S", "MU New two", "Cotton", "32S", 32, 310, "To be added")]))},
                    headers=gp_h)
    check(f"{k} R5: a clash the list held already (MU Old on Cotton 12S and 16S) does not block another change, nor is it reported; a "
          "clash the change makes is refused naming it only (save and upload)",
          ok_.status_code == 200 and new_.status_code == 400 and "MU New one" in new_.json()["detail"] and "MU Old" not in new_.json()["detail"]
          and up_old.status_code == 200 and up_old.json().get("taken") == 1 and not up_old.json().get("rejected"),
          f"{ok_.status_code} {new_.text[:200]} {up_old.text[:300]}")
    bl = c.get("/api/blend-yarns").json()
    fam = (bl.get("families") or ["Tencel"])[0]
    import blends
    bkey = f"{fam} {blends.norm_count(blends.read_count('70S'))}"
    similar({"Cotton 12S": None, "Cotton 16S": None, "Cotton 24S": bkey})
    badd = c.post("/api/blend-yarns", json={"family": fam, "count": "70S", "rate": 400, "source": "Made-up quote", "based_on": c.get("/api/blend-yarns").json()["stamp"]},
                  headers=gp_h)
    check(f"{k} R5: a blend yarn added (\"{bkey}\") whose key is another yarn's Similar name is refused naming it; nothing added",
          badd.status_code == 400 and bkey in badd.json().get("detail", "") and bkey not in master(), f"{badd.status_code} {badd.text[:200]}")
    similar({"Cotton 24S": None})

    # a flush that keeps failing waits between tries, then lets the yarns go with an error logged (not a try on every answer)
    real = yarn_prices.flush
    yarn_prices._pending["mufake"] = ({"Yarn key": "MU Fake 40S"}, "checks")

    def boom():
        raise RuntimeError("made-up failure")
    yarn_prices.flush = boom
    try:
        yarn_prices.flush_quietly()
        waits = not yarn_prices.pending() and yarn_prices._fails["n"] == 1 and bool(yarn_prices._pending)
        for _ in range(yarn_prices.FLUSH_TRIES - 1):
            yarn_prices._fails["until"] = 0.0
            yarn_prices.flush_quietly()
        gone_ = not yarn_prices._pending and yarn_prices._fails["n"] == 0
    finally:
        yarn_prices.flush = real
        yarn_prices._pending.pop("mufake", None)
        yarn_prices._fails.update(n=0, until=0.0)
    check(f"{k} R4: a flush that fails waits before the next try (none on every answer); after {yarn_prices.FLUSH_TRIES} failures the "
          "yarns are let go, the error logged", waits and gone_, f"{waits} {gone_}")

    # ---------------------------------------------------------------- R2 and R6 when a new month starts (the cold review, 14 Dec 2026)
    with store.get().tx(write="dated") as tx:       # the month's prices taken out: as a month not fed yet (the costing's yarn stays)
        tx.run("DELETE FROM yarn_rate_dated WHERE valid_from = %s AND source <> %s", (now + "-01", yarn_prices.COSTING))
    pe = page()
    vn = version()
    s1 = c.post(f"/api/yarn-prices/{past}", json={"based_on": page(past)["stamp"], "changes": [{"key": "Cotton 60S", "rate": 640}]}, headers=gp_h)
    vn1 = version()
    s2 = c.post(f"/api/yarn-prices/{older}", json={"based_on": page(older)["stamp"], "changes": [{"key": "Cotton 60S", "rate": 700}]}, headers=gp_h)
    check(f"{k} R2: with {yarn_prices.label(now)} not fed, {yarn_prices.label(past)} is the latest month with prices: its Save writes "
          f"Yarn_Rates too (Cotton 60S Rs 640, one rate version); a Save of the older {yarn_prices.label(older)} writes only its dated rate",
          pe["has_prices"] is False and s1.status_code == 200 and vn1 != vn and master()["Cotton 60S"]["Rate Rs/kg"] == 640
          and s2.status_code == 200 and version() == vn1 and master()["Cotton 60S"]["Rate Rs/kg"] == 640 and rows(older)["Cotton 60S"]["rate"] == 700,
          f"{pe['has_prices']} {s1.status_code} {s1.text[:200]} {s2.status_code} {vn} {vn1} {version()}")
    one = c.post(f"/api/yarn-prices/{now}", json={"based_on": page()["stamp"], "changes": [{"key": "Cotton 50S", "rate": 530}]}, headers=gp_h)
    in_past = {key for key, r in rows(past).items() if r["dated"]}
    mg2 = c.post(f"/api/yarn-prices/{now}/migrate", json={"from": past}, headers=gp_h)
    rn, mn = rows(), master()
    n_all = len(rn)
    gap = next(key for key in rn if key not in in_past and key not in ("Cotton 50S", "MU Hemp 30 Lea"))
    check(f"{k} R6: after one price typed into the empty {yarn_prices.label(now)} (Cotton 50S Rs 530, also today's rate), Migrate from "
          f"{yarn_prices.label(past)} fills every other yarn: the typed price and the costing's yarn kept, a yarn with no price there Rs 1 "
          f"({gap}), and Yarn_Rates follows ({yarn_prices.label(now)} is the latest month)",
          one.status_code == 200 and mg2.status_code == 200 and mg2.json().get("kept") == 2 and mg2.json().get("copied") == n_all - 2
          and mg2.json().get("rs1") == n_all - 2 - len(in_past) and rn["Cotton 50S"]["rate"] == 530 and "typed" in rn["Cotton 50S"]["basis"]
          and rn["MU Hemp 30 Lea"]["rate"] == 1 and rn["Cotton 60S"]["rate"] == 640 and rn[gap]["rate"] == 1 and rn[gap]["basis"] == masters.RS1_BASIS
          and mn["Cotton 50S"]["Rate Rs/kg"] == 530 and mn["Cotton 60S"]["Rate Rs/kg"] == 640 and mn[gap]["Rate Rs/kg"] == 1
          and mn[gap]["Basis"] == masters.RS1_BASIS and mg2.json().get("rate_version") is not None,
          f"{one.status_code} {mg2.status_code} {str({x: mg2.json().get(x) for x in ('kept', 'copied', 'rs1')}) if mg2.status_code == 200 else mg2.text[:200]}")
    full = c.post(f"/api/yarn-prices/{now}/migrate", json={"from": past}, headers=gp_h)
    check(f"{k} R6: a month where every yarn has a price is not migrated into (409)", full.status_code == 409, full.text[:200])

    # ---------------------------------------------------------------- put everything back
    cur = version()
    if v0 and cur and cur != v0:
        rate_versions.restore({"version_id": v0, "in_use_id": cur}, who="checks")
    with store.get().tx(write="dated") as tx:
        tx.run("DELETE FROM yarn_rate_dated WHERE source = ANY(%s) OR (removed_why = 'replaced' AND removed_by = ANY(%s))",
               (list(yarn_prices.SOURCES), ["gp@example.com", "checks"]))
    common._cache.pop("#rates", None)
    check(f"{k} put back as it was: the rate master of before ({len(y0)} yarns), no month price of this page left, Qlty-1 Rs {q0}",
          len(master()) == len(y0) and not page()["has_prices"] and round(qlty1().json()["total_per_m"], 2) == q0
          and not any(r["source"] in yarn_prices.SOURCES for r in data_dated.rows(include_removed=True)), f"{len(master())} {page()['has_prices']}")
