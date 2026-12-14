"""Yarn prices by month (GP, 14 Dec 2026; rules/yarn_prices.py, R1-R6), on the made-up yarn master and made-up files built here
(never a file of GP's). check_server.py calls run() from its part "yarnlist" with one line, after checks/yarn_list_checks.py.

"This month" is the server clock's (the checks' months are worked out from it). The first fill is off at the checks' start
(RIGHTPRICE_YARN_FIRST_FILL=off) and run here. Checked: the first fill (the current month from today's yarn master, once); R2 both
ways (a current-month Save writes Yarn_Rates in one rate version, a past month's only its dated rates); R3 (a blank Rs/kg is
saved as Rs 1, a placeholder, and Create cost on it says Ask break-up); R4 (a yarn a bulk upload names that is not on the list
is added once, at Rs 1, and the lines are costed; a name whose count does not read is not added); R5 (a Similar name finds its
yarn; a name given to two yarns is refused, naming it); the stamp (409); Migrate (R6); the template and the upload (good and bad
rows, by row number). Everything written is put back at the end (the rate version before, the month prices taken out), so the
parts after it see the master as it was; Qlty-1 stays Rs 173.30."""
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

    # ---------------------------------------------------------------- the first fill
    before = page()
    n1 = yarn_prices.first_fill(who="checks")
    p1 = page()
    n2 = yarn_prices.first_fill(who="checks")
    check(f"{k} first fill: with no month priced, {yarn_prices.label(now)} is filled once from today's yarn master ({len(y0)} yarns, the same "
          "figures); a second run does nothing",
          not before["has_prices"] and n1 == len(y0) and n2 == 0 and p1["has_prices"] and p1["counts"]["yarns"] == len(y0)
          and all(r["dated"] and abs(r["rate"] - float(y0[r["key"]]["Rate Rs/kg"])) < 1e-9 for r in p1["rows"]),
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
    check(f"{k} R3: a blank Rs/kg is saved as Rs 1, Basis \"{masters.RS1_BASIS}\" (⚠), in the month and Yarn_Rates; its Dye charge kept",
          r3.status_code == 200 and row60["rate"] == 1 and row60["basis"] == masters.RS1_BASIS and row60["placeholder"] and row60["dye"] == "Dyed yarn"
          and master()["Cotton 60S"]["Rate Rs/kg"] == 1 and master()["Cotton 60S"]["Basis"] == masters.RS1_BASIS
          and page()["counts"]["rs1"] == 1, f"{r3.status_code} {r3.text[:200]} {row60}")
    check(f"{k} R3: Create cost on the Rs 1 yarn is costed, its yarn a placeholder, and the verdict is Ask break-up (no target quoted)",
          cost60.status_code == 200 and "Warp yarn" in b60.get("placeholders", []) and b60.get("brief", {}).get("stance") == "ask"
          and "no price yet for Cotton 60S" in " ".join(b60["brief"].get("weak") or []),
          f"{cost60.status_code} {b60.get('placeholders')} {b60.get('brief', {}).get('stance')} {b60.get('brief', {}).get('weak')}")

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
    ul = next((u for u in c.get("/api/uploads", params={"limit": 500}).json().get("rows", []) if u.get("filename") == "yarn prices (made up).xlsx"), None)
    check(f"{k} the upload has its row on the Uploads page (Yarn prices)", ul is not None and ul.get("object") == "Yarn prices", str(ul)[:300])
    notpl = c.post(f"/api/yarn-prices/{past}/upload", files={"file": ("not ours.xlsx", _file([("a", "b")], heads=["Yarn", "Composition"]))}, headers=gp_h)
    check(f"{k} a file without the template's columns is refused naming them", notpl.status_code == 400 and "Count" in notpl.json().get("detail", ""),
          notpl.text[:200])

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
