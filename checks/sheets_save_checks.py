"""check_server.py's part "sheets" (Dec 11 part D, 12 Dec 2026): the server side of the three sheets' one Save each.
PUT /api/tables (several Standard tables in one rate version, all or none), POST /api/mill-cards/{key}/save (a mill's sheet
in one card version), POST /api/mill-cards copy_from, POST /api/freight-rates/batch (lanes, the Default and factory
locations in one transaction). Run inside check_server.py's suite (TAGS.unit("sheets")) through its TestClient `c`, on the
made-up rate master and the made-up purchases stage 2 loads (checks/fixtures/made_up.py); every figure is read from the
server, never typed, and Qlty-1 from made_up.QLTY1. Leaves the rate master as it found it and removes its cards."""
import copy

from checks.fixtures.made_up import QLTY1


def run(c, check):
    import masters
    from rules import access, common, rates
    k = "Sheets' one Save:"
    q = lambda **kw: round(c.post("/api/cost", json=dict(masters.EXAMPLE_ROW, **kw)).json()["total_per_m"], 2)
    at0, m0 = common.get_masters_at()
    m0 = {s: t.copy() for s, t in m0.items()}
    check(f"{k} Qlty-1 on Standard is the made-up figure before anything is saved", q() == QLTY1, f"{q()} vs {QLTY1}")
    want = {"PUT /api/tables": "do:edit_rates", "POST /api/mill-cards/{key}/save": "do:edit_rates",
            "POST /api/freight-rates/batch": "do:edit_rates"}
    check(f"{k} each new address needs do:edit_rates", all(access.ROUTES.get(a) == p for a, p in want.items()),
          str({a: access.ROUTES.get(a) for a in want}))

    def table(sheet):
        t = c.get(f"/api/table/{sheet}").json()
        return t["columns"], [list(r) for r in t["rows"]], t["rate_version"]

    # ------------------------------------------------------------ D1: two Standard tables in one rate version, the source as Basis
    wc, wr, v0 = table("Weaving_Rates")
    cc, cr, _ = table("Class_Defaults")
    wi = {n: i for i, n in enumerate(wc)}
    ci = {n: i for i, n in enumerate(cc)}
    w_pick = next(i for i, r in enumerate(wr) if r[wi["Route"]] != "Yarn Dyed" and str(r[wi["Basis"]]).startswith("Placeholder"))
    w_keep = next(i for i, r in enumerate(wr) if i != w_pick and str(r[wi["Basis"]]).startswith("Placeholder"))
    c_pick = next(i for i, r in enumerate(cr) if r[ci["Route"]] != "Yarn Dyed")
    w2, c2 = copy.deepcopy(wr), copy.deepcopy(cr)
    w2[w_pick][wi["Rs per pick"]] = f"{float(wr[w_pick][wi['Rs per pick']]) + 0.01:.2f}"
    c2[c_pick][ci["Overhead"]] = round(float(cr[c_pick][ci["Overhead"]]) + 0.01, 6)
    body = {"tables": {"Weaving_Rates": {"columns": wc, "rows": w2}, "Class_Defaults": {"columns": cc, "rows": c2}},
            "base_version": v0, "source": "Made-up mill letter 12 Dec 2026"}
    dry = c.put("/api/tables", json=dict(body, check=True))
    wkey = f"{wr[w_pick][0]} / {wr[w_pick][1]}"
    check(f"{k} check: true lists the Placeholder row that stops being one, saves nothing",
          dry.status_code == 200 and dry.json()["ok"] and [x["row"] for x in dry.json()["placeholders_cleared"]] == [wkey]
          and table("Weaving_Rates")[2] == v0, dry.text[:300])
    nosrc = c.put("/api/tables", json=dict(body, source=""))
    check(f"{k} a changed table with a Basis column needs the source, naming the table; nothing saved",
          nosrc.status_code == 400 and "Weaving" in nosrc.json()["detail"] and table("Weaving_Rates")[2] == v0, nosrc.text[:300])
    ok = c.put("/api/tables", json=body)
    _, wr_now, v1 = table("Weaving_Rates")
    _, cr_now, v1c = table("Class_Defaults")
    st = c.get("/api/store").json()["rate_master_in_use"]
    check(f"{k} two tables saved in ONE new rate version, reason 'Tables edited: ...', the source the Basis of the changed rows only",
          ok.status_code == 200 and ok.json()["saved"] and v1 == v1c == ok.json()["rate_version"] == v0 + 1
          and st["reason"] == "Tables edited: Weaving_Rates, Class_Defaults"
          and wr_now[w_pick][wi["Basis"]] == body["source"] and cr_now[c_pick][ci["Basis"]] == body["source"]
          and wr_now[w_keep][wi["Basis"]] == wr[w_keep][wi["Basis"]]
          and [x["row"] for x in ok.json()["placeholders_cleared"]] == [wkey], ok.text[:300] + str(st))
    check(f"{k} Qlty-1 unchanged on Standard after the save", q() == QLTY1, str(q()))
    stale = c.put("/api/tables", json=body)
    check(f"{k} a save from an older version: 409, nothing saved", stale.status_code == 409 and table("Weaving_Rates")[2] == v1, stale.text[:200])
    same = c.put("/api/tables", json=dict(body, tables={"Weaving_Rates": {"columns": wc, "rows": wr_now}}, base_version=v1))
    check(f"{k} a table sent unchanged saves nothing", same.status_code == 200 and not same.json()["saved"] and table("Weaving_Rates")[2] == v1,
          same.text[:200])

    # a new Class_Defaults row with a blank figure: refused, naming the table and the row
    blank = copy.deepcopy(cr_now) + [[f"{cr_now[0][0]}", "Check route", 0.05, 0.03, 0.04, 0.03, 0.02, None, 0.1, ""]]
    bad = c.put("/api/tables", json={"tables": {"Class_Defaults": {"columns": cc, "rows": blank}}, "base_version": v1, "source": "x"})
    d = bad.json().get("detail", "")
    check(f"{k} a new row with a blank figure is refused, naming the table and the row; nothing saved",
          bad.status_code == 400 and "Crimp, wastage, overhead, margin" in d and "'Overhead' is blank in row 7" in d and "Check route" in d
          and table("Class_Defaults")[2] == v1, d)
    words = copy.deepcopy(cr_now)
    words[0][ci["Margin"]] = "abc"
    two = c.put("/api/tables", json={"tables": {"Class_Defaults": {"columns": cc, "rows": words},
                                                "Weaving_Rates": {"columns": wc, "rows": [r[:2] + [-1] + r[3:] if i == 0 else r for i, r in enumerate(wr_now)]}},
                                     "base_version": v1, "source": "x", "check": True})
    tj = two.json()
    check(f"{k} check: true lists every refusal, each naming its table",
          two.status_code == 200 and not tj["ok"] and sorted(r["table"] for r in tj["refusals"]) == ["Class_Defaults", "Weaving_Rates"], two.text[:400])

    # ------------------------------------------------------------ Settings and Weaves in one version, no source asked
    sc, sr, _ = table("Settings")
    vc, vr, _ = table("Weaves")
    s2 = copy.deepcopy(sr)
    have = {r[0] for r in sr}
    for name, val in ((masters.PPI_SETTING, "Finished"), (masters.OVERHEAD_SETTING, "Base")):
        if name not in have:
            s2.append([name, val, "Check"])
    tol = next(i for i, r in enumerate(s2) if r[0] == "Blend yarn count tolerance")      # blends only: Qlty-1 is cotton
    s2[tol][1] = f"{float(s2[tol][1]) + 0.01:g}"
    groups = sorted({r[1] for r in vr})
    vi = next(i for i, r in enumerate(vr) if r[0] not in ("Dobby",) and r[1] != "Dobby")
    v2 = copy.deepcopy(vr)
    v2[vi][1] = next(g for g in groups if g != vr[vi][1])
    sw = c.put("/api/tables", json={"tables": {"Settings": {"columns": sc, "rows": s2}, "Weaves": {"columns": vc, "rows": v2}}, "base_version": v1})
    st = c.get("/api/store").json()["rate_master_in_use"]
    check(f"{k} Settings and Weaves in one rate version through PUT /api/tables, no source asked",
          sw.status_code == 200 and sw.json()["rate_version"] == v1 + 1 and st["reason"] == "Tables edited: Settings, Weaves"
          and table("Weaves")[1][vi][1] == v2[vi][1], sw.text[:300] + str(st))
    v2_ = v1 + 1
    check(f"{k} Qlty-1 unchanged after Settings and Weaves", q() == QLTY1, str(q()))

    # ------------------------------------------------------------ Supplier cost ratios: Indian commas, Supplier + Year (answer 5a)
    bc, br, _ = table("Supplier_Benchmarks")
    bi = {n: i for i, n in enumerate(bc)}
    nxt = copy.deepcopy(br[0])
    y = str(br[0][bi["Year"]])
    nxt[bi["Year"]] = f"{int(y[:4]) + 1}-{(int(y[:4]) + 2) % 100:02d}" if "-" in y else int(float(y)) + 1
    nxt[bi["Sales Rs cr"]] = "1,23,456.50"
    b2 = copy.deepcopy(br) + [nxt]
    sb = c.put("/api/tables", json={"tables": {"Supplier_Benchmarks": {"columns": bc, "rows": b2}}, "base_version": v2_, "source": "Made-up annual report"})
    _, br_now, v3 = table("Supplier_Benchmarks")
    added = [r for r in br_now if r[0] == nxt[0] and r[bi["Year"]] == nxt[bi["Year"]]]
    check(f"{k} a second year of a supplier is a row of its own (Supplier + Year); '1,23,456.50' is saved as 123456.5; its Source the save's",
          sb.status_code == 200 and v3 == v2_ + 1 and len(added) == 1 and float(added[0][bi["Sales Rs cr"]]) == 123456.5
          and added[0][bi["Source"]] == "Made-up annual report", sb.text[:300])
    dup = c.put("/api/tables", json={"tables": {"Supplier_Benchmarks": {"columns": bc, "rows": br_now + [br_now[-1]]}}, "base_version": v3, "source": "x"})
    check(f"{k} the same supplier and year twice is refused", dup.status_code == 400 and "appears twice" in dup.json()["detail"], dup.text[:200])

    # ------------------------------------------------------------ D3: a mill's card from Standard, one change, a copy
    sup = [x for x in c.get("/api/mill-cards").json()["suppliers"] if not x["has_card"]]
    check(f"{k} two made-up mills without a card on the supplier list", len(sup) >= 2, str(sup[:3]))
    m1, m2 = sup[0], sup[1]
    a = c.post("/api/mill-cards", json={"mill": m1["key"], "copy_from": ""})
    key1 = a.json().get("key")
    check(f"{k} Create new from Standard: 0 differ", a.status_code == 200 and a.json()["differ"] == 0, a.text[:200])
    cv = c.get(f"/api/mill-cards/{key1}").json()
    _, cd_rows, _ = table("Class_Defaults")
    crow = {n: cd_rows[c_pick][i] for n, i in ci.items()}
    ph = next(r for r in table("Weaving_Rates")[1] if str(r[wi["Basis"]]).startswith("Placeholder") and r[wi["Route"]] != "Yarn Dyed")
    wrow = {n: ph[i] for n, i in wi.items()}
    wrow2 = dict(wrow, **{"Rs per pick": "0.9"})
    blank_card = c.post(f"/api/mill-cards/{key1}/save", json={"tables": {"Class_Defaults": [dict(crow, Overhead="")]}, "source": "x",
                                                              "in_use_id": cv["version"]})
    check(f"{k} card: a blank figure is refused, naming the table and the row",
          blank_card.status_code == 400 and "'Overhead' is blank in row 1" in blank_card.json()["detail"]
          and f"{crow['Weave group']} / {crow['Route']}" in blank_card.json()["detail"], blank_card.text[:300])
    dry = c.post(f"/api/mill-cards/{key1}/save", json={"tables": {"Weaving_Rates": [wrow2]}, "source": "Made-up mill letter",
                                                      "in_use_id": cv["version"], "check": True})
    check(f"{k} card: check: true lists the Placeholder row, saves nothing",
          dry.status_code == 200 and dry.json()["ok"] and len(dry.json()["placeholders_cleared"]) == 1
          and c.get(f"/api/mill-cards/{key1}").json()["version"] == cv["version"], dry.text[:300])
    one = c.post(f"/api/mill-cards/{key1}/save", json={"tables": {"Weaving_Rates": [wrow2], "Class_Defaults": [crow]},
                                                      "source": "Made-up mill letter", "in_use_id": cv["version"]})
    oj = one.json()
    check(f"{k} card: one change saved in one card version: 1 differ, reason 'Card saved for <mill>: Weaving_Rates'",
          one.status_code == 200 and oj.get("saved") and oj["differ"] == 1 and oj["tables"] == ["Weaving_Rates"]
          and c.get(f"/api/mill-cards/{key1}/versions").json()["in_use"]["reason"] == f"Card saved for {m1['name']}: Weaving_Rates",
          one.text[:300])
    old = c.post(f"/api/mill-cards/{key1}/save", json={"tables": {"Weaving_Rates": [dict(wrow, **{"Rs per pick": "0.95"})]}, "source": "x",
                                                      "in_use_id": cv["version"]})
    check(f"{k} card: a save from an older card version is refused (409)", old.status_code == 409, old.text[:200])
    check(f"{k} Qlty-1 unchanged on the made-up mill's card", q(Supplier=m1["name"]) == QLTY1, str(q(Supplier=m1["name"])))
    b = c.post("/api/mill-cards", json={"mill": m2["key"], "copy_from": key1})
    bj = b.json()
    tv = next(t for ch in bj.get("chips", []) for t in ch["tables"] if t["table"] == "Weaving_Rates")
    hit = [r for r in tv["rows"] if r["changed"]]
    check(f"{k} a second mill copied from the first: the same differing figure, its source 'Copied from <mill>'",
          b.status_code == 200 and bj["differ"] == 1 and len(hit) == 1 and hit[0]["basis"] == f"Copied from {m1['name']}"
          and hit[0]["cells"]["Rs per pick"]["card"] == 0.9, b.text[:300])
    again = c.post("/api/mill-cards", json={"mill": m2["key"], "copy_from": key1})
    check(f"{k} a mill that has a card already is refused", again.status_code == 409, again.text[:200])

    # ------------------------------------------------------------ answer 4a: × on a Standard row a card holds figures for
    wc_, wr_, vnow = table("Weaving_Rates")
    gone = [r for r in wr_ if not (r[0] == wrow["Weave group"] and r[1] == wrow["Route"])]
    rm = c.put("/api/tables", json={"tables": {"Weaving_Rates": {"columns": wc_, "rows": gone}}, "base_version": vnow, "source": "x"})
    rm1 = c.put("/api/table/Weaving_Rates", json={"columns": wc_, "rows": gone, "base_version": vnow})
    check(f"{k} removing a Standard row a mill's card holds figures for is refused, naming the mills (both addresses)",
          rm.status_code == 400 and m1["name"] in rm.json()["detail"] and m2["name"] in rm.json()["detail"]
          and rm1.status_code == 400 and m1["name"] in rm1.json()["detail"] and table("Weaving_Rates")[2] == vnow, rm.text[:300] + rm1.text[:200])

    # ------------------------------------------------------------ D4: freight, two lanes and the Default in one Save
    fr = c.get("/api/freight-rates").json()
    lanes = [x for x in fr["lanes"] if x["supplier_code"]]
    l1 = lanes[0]
    l2 = next((x for x in lanes if x["supplier_code"] != l1["supplier_code"]), lanes[1])
    n_rates, n_dflt = len(fr["rates"]), len(fr["default"]["history"])
    conflict = c.post("/api/freight-rates/batch", json={"lanes": [
        {"supplier_code": l1["supplier_code"], "location": "Made-up Town A", "plant": l1["plant"], "rate": 3},
        {"supplier_code": l1["supplier_code"], "location": "Made-up Town B", "plant": l1["plant"], "rate": 3}]})
    check(f"{k} freight: two factory locations for one supplier code in one Save are refused; nothing added",
          conflict.status_code == 400 and l1["supplier_code"] in conflict.json()["detail"]
          and len(c.get("/api/freight-rates").json()["rates"]) == n_rates, conflict.text[:300])
    batch = {"lanes": [{"supplier_code": l1["supplier_code"], "location": l1["location"], "plant": l1["plant"], "rate": "3.25", "from": ""},
                       {"supplier_code": l2["supplier_code"], "location": l2["location"], "plant": l2["plant"], "rate": 4.75, "from": "2026-01-01"}],
             "default": {"rate": "6.5", "from": ""}}
    fb = c.post("/api/freight-rates/batch", json=batch)
    fr2 = c.get("/api/freight-rates").json()
    check(f"{k} freight: two lanes and the Default saved: three dated rates added, none written over",
          fb.status_code == 200 and fb.json()["saved"] and len(fr2["rates"]) == n_rates + 2 and len(fr2["default"]["history"]) == n_dflt + 1
          and all(r in fr2["rates"] for r in fr["rates"]) and fr2["default"]["rate"] == 6.5, fb.text[:300])
    fb2 = c.post("/api/freight-rates/batch", json=batch)
    check(f"{k} freight: the same Save again adds nothing (each rate equal to the one in force)",
          fb2.status_code == 200 and not fb2.json()["saved"] and len(c.get("/api/freight-rates").json()["rates"]) == n_rates + 2, fb2.text[:300])
    from rules import freight
    sup_l2 = next(r for r in fr2["rates"] if r["supplier_code"] == l2["supplier_code"] and r["rs_per_kg"] == 4.75)
    check(f"{k} freight: a purchase takes the rate in force on its order date", sup_l2["valid_from"] == "2026-01-01"
          and freight.rate_for(f"{l2['supplier_code']}    MADE UP MILL", l2["plant"], "2026-01-01")["rs_per_kg"] == 4.75, str(sup_l2))

    # ------------------------------------------------------------ put back: the cards removed, the rate master as found
    for key in (key1, bj.get("key")):
        c.post(f"/api/mill-cards/{key}/remove", json={})
    at, _ = common.get_masters_at()
    rates.save_masters(m0, reason="Check: the sheets' Save checks put the rates back", who="check", base=at)
    check(f"{k} rates put back: Qlty-1 the made-up figure", q() == QLTY1 and not [x for x in c.get("/api/mill-cards").json()["cards"] if x["key"] in (key1, bj.get("key"))], str(q()))
