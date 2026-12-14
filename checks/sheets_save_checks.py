"""check_server.py's part "sheets" (Dec 11 part D, 12 Dec 2026): the server side of the three sheets' one Save each.
PUT /api/tables (several Standard tables in one rate version, all or none), POST /api/mill-cards/{key}/save (a mill's sheet
in one card version), POST /api/mill-cards copy_from, POST /api/freight-rates/batch (lanes, the Default and factory
locations in one transaction). Run inside check_server.py's suite (TAGS.unit("sheets")) through its TestClient `c`, on the
made-up rate master and the made-up purchases stage 2 loads (checks/fixtures/made_up.py); every figure is read from the
server, never typed, and Qlty-1 from made_up.QLTY1. Leaves the rate master as it found it and removes its cards."""
import copy
import json
import os
import shutil
import subprocess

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
    wc, wr, v0 = table("Weaving_Types")         # GP's cost table (14 Dec 2026): Double cloth is its Placeholder row
    cc, cr, _ = table("Class_Defaults")
    wi = {n: i for i, n in enumerate(wc)}
    ci = {n: i for i, n in enumerate(cc)}
    w_pick = next(i for i, r in enumerate(wr) if str(r[wi["Basis"]]).startswith("Placeholder"))
    w_keep = next(i for i, r in enumerate(wr) if i != w_pick)
    c_pick = next(i for i, r in enumerate(cr) if r[ci["Route"]] != "Yarn Dyed" and r[ci["Weave group"]] != "Default")      # not Qlty-1's row
    w2, c2 = copy.deepcopy(wr), copy.deepcopy(cr)
    w2[w_pick][wi["Greige"]] = f"{float(wr[w_pick][wi['Greige']]) + 0.01:.2f}"
    c2[c_pick][ci["Overhead"]] = round(float(cr[c_pick][ci["Overhead"]]) + 0.01, 6)
    body = {"tables": {"Weaving_Types": {"columns": wc, "rows": w2}, "Class_Defaults": {"columns": cc, "rows": c2}},
            "base_version": v0, "source": "Made-up mill letter 12 Dec 2026"}
    dry = c.put("/api/tables", json=dict(body, check=True))
    wkey = f"{wr[w_pick][0]}"
    check(f"{k} check: true lists the Placeholder row that stops being one, saves nothing",
          dry.status_code == 200 and dry.json()["ok"] and [x["row"] for x in dry.json()["placeholders_cleared"]] == [wkey]
          and table("Weaving_Types")[2] == v0, dry.text[:300])
    nosrc = c.put("/api/tables", json=dict(body, source=""))
    check(f"{k} a changed table with a Basis column needs the source, naming the table; nothing saved",
          nosrc.status_code == 400 and "Weaving" in nosrc.json()["detail"] and table("Weaving_Types")[2] == v0, nosrc.text[:300])
    ok = c.put("/api/tables", json=body)
    _, wr_now, v1 = table("Weaving_Types")
    _, cr_now, v1c = table("Class_Defaults")
    st = c.get("/api/store").json()["rate_master_in_use"]
    check(f"{k} two tables saved in ONE new rate version, reason 'Tables edited: ...', the source the Basis of the changed rows only",
          ok.status_code == 200 and ok.json()["saved"] and v1 == v1c == ok.json()["rate_version"] == v0 + 1
          and st["reason"] == "Tables edited: Weaving_Types, Class_Defaults"
          and wr_now[w_pick][wi["Basis"]] == body["source"] and cr_now[c_pick][ci["Basis"]] == body["source"]
          and wr_now[w_keep][wi["Basis"]] == wr[w_keep][wi["Basis"]]
          and [x["row"] for x in ok.json()["placeholders_cleared"]] == [wkey], ok.text[:300] + str(st))
    check(f"{k} Qlty-1 unchanged on Standard after the save", q() == QLTY1, str(q()))
    stale = c.put("/api/tables", json=body)
    check(f"{k} a save from an older version: 409, nothing saved", stale.status_code == 409 and table("Weaving_Types")[2] == v1, stale.text[:200])
    same = c.put("/api/tables", json=dict(body, tables={"Weaving_Types": {"columns": wc, "rows": wr_now}}, base_version=v1))
    check(f"{k} a table sent unchanged saves nothing", same.status_code == 200 and not same.json()["saved"] and table("Weaving_Types")[2] == v1,
          same.text[:200])

    # a new Class_Defaults row with a blank figure: refused, naming the table and the row
    blank = copy.deepcopy(cr_now) + [[f"{cr_now[0][0]}", "Check route", 0.05, 0.03, 0.04, 0.03, 0.02, None, 0.1, ""]]
    bad = c.put("/api/tables", json={"tables": {"Class_Defaults": {"columns": cc, "rows": blank}}, "base_version": v1, "source": "x"})
    d = bad.json().get("detail", "")
    check(f"{k} a new row with a blank figure is refused, naming the table and the row; nothing saved",
          bad.status_code == 400 and "Overhead, margin, process wastage" in d and f"'Overhead' is blank in row {len(blank)}" in d and "Check route" in d
          and table("Class_Defaults")[2] == v1, d)
    words = copy.deepcopy(cr_now)
    words[0][ci["Margin"]] = "abc"
    two = c.put("/api/tables", json={"tables": {"Class_Defaults": {"columns": cc, "rows": words},
                                                "Weaving_Types": {"columns": wc, "rows": [r[:1] + [-1] + r[2:] if i == 0 else r for i, r in enumerate(wr_now)]}},
                                     "base_version": v1, "source": "x", "check": True})
    tj = two.json()
    check(f"{k} check: true lists every refusal, each naming its table",
          two.status_code == 200 and not tj["ok"] and sorted(r["table"] for r in tj["refusals"]) == ["Class_Defaults", "Weaving_Types"], two.text[:400])
    # the one number rule (Dec 11 review): plain decimals, commas only as real grouping; the same rule as the pages' RP.kit.typedNumber
    tn = rates.typed_number
    good = {"1,23,456.50": 123456.5, "123,456.5": 123456.5, "1,000": 1000, "12,34,567": 1234567, ".5": 0.5, " 42 ": 42, "-3.25": -3.25, 7: 7}
    worse = ["1,45", "3,25", "1,0000", "12,3456", "0x10", "1e2", "Infinity", "inf", "nan", "1 000", "", float("inf"), True]
    check(f"{k} one number rule: real Indian / Western grouping read, \"1,45\", \"0x10\", \"1e2\", Infinity refused",
          all(tn(x) == v for x, v in good.items()) and all(tn(x) is None for x in worse),
          str({x: tn(x) for x in list(good) + worse}))
    # the page's rule and the server's on one table of inputs: they cannot drift apart (RP.kit.typedNumber run here by node)
    if shutil.which("node"):
        js = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web", "pages", "common.js"), encoding="utf8").read()
        fn = js[js.index("  const TYPED_NUMBER"):js.index("  const signedFigure")]
        inputs = ["1,23,456.50", "123,456.5", "1,000", "12,34,567", "1,234,567", ".5", " 42 ", "-3.25", "+7", "0", "007", "1,45", "3,25",
                  "1,0000", "12,3456", ",100", "1,", "5.", "1 000", "0x10", "1e2", "Infinity", "-Infinity", "NaN", "nan", "", " ",
                  "١٢", "１２", "12\u00a0", "1.2.3", "--1", "1_000", 12, 1.5]
        ran = subprocess.run(["node", "-e", fn + f"\nconsole.log(JSON.stringify({json.dumps(inputs)}.map(typedNumber)))"], capture_output=True, text=True)
        page_side = json.loads(ran.stdout) if ran.returncode == 0 else None
        server_side = [tn(x) for x in inputs]
        check(f"{k} one number rule: the page's typedNumber and the server's typed_number agree on {len(inputs)} inputs",
              page_side is not None and len(page_side) == len(inputs)
              and all((a is None and b is None) or (a is not None and b is not None and abs(a - b) < 1e-12) for a, b in zip(page_side, server_side)),
              str([(x, a, b) for x, a, b in zip(inputs, page_side or [None] * len(inputs), server_side) if (a is None) != (b is None)]) + ran.stderr[-300:])
    # a setting stored as a number (K) takes only a number through PUT /api/tables (the API and the assistant's path too)
    sc0, sr0, sv0 = table("Settings")
    k_row = next(i for i, r in enumerate(sr0) if r[0] == "Yarn weight constant K")
    kref = []
    for typed in ("1,45", "abc"):
        sk = [list(r) for r in sr0]
        sk[k_row][1] = typed
        kref.append(c.put("/api/tables", json={"tables": {"Settings": {"columns": sc0, "rows": sk}}, "base_version": sv0}))
    check(f"{k} a setting stored as a number (K) refuses \"1,45\" and \"abc\" as its value, naming the row; nothing saved",
          [x.status_code for x in kref] == [400, 400] and all("Yarn weight constant K" in x.json().get("detail", "") for x in kref)
          and table("Settings")[2] == sv0, str([x.text[:160] for x in kref]))
    as0 = {x["name"]: x["value"] for x in c.get("/api/app-settings").json()["settings"]}
    as_bad = [c.post("/api/app-settings", json={"values": {"trust_gap_pct": t}}) for t in ("1,45", "0x10", "1e2", "Infinity")]
    as_now = {x["name"]: x["value"] for x in c.get("/api/app-settings").json()["settings"]}
    check(f"{k} Tool unsure (POST /api/app-settings) refuses \"1,45\", \"0x10\", \"1e2\" and Infinity; nothing changed",
          [x.status_code for x in as_bad] == [400] * 4 and as_now == as0, str([x.text[:80] for x in as_bad]))
    sent_bad = []
    for typed in ("1,45", "0x10", "1e2", "Infinity"):
        wb = [list(r) for r in wr_now]
        wb[w_pick][wi["Greige"]] = typed
        sent_bad.append(c.put("/api/tables", json={"tables": {"Weaving_Types": {"columns": wc, "rows": wb}}, "base_version": v1, "source": "x"}))
    wg = [list(r) for r in wr_now]
    wg[w_pick][wi["Greige"]] = "1,000"
    grouped = c.put("/api/tables", json={"tables": {"Weaving_Types": {"columns": wc, "rows": wg}}, "base_version": v1, "source": "x", "check": True})
    check(f"{k} PUT /api/tables refuses \"1,45\", \"0x10\", \"1e2\" and Infinity as a figure, naming the table; \"1,000\" is a figure; nothing saved",
          [x.status_code for x in sent_bad] == [400] * 4 and all("Weaving" in x.json().get("detail", "") for x in sent_bad)
          and grouped.status_code == 200 and grouped.json()["ok"] and table("Weaving_Types")[2] == v1,
          str([x.text[:120] for x in sent_bad]) + grouped.text[:200])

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

    # Weaving_Types has one Placeholder row (Double cloth, GP's cost table): D1 cleared it; put back as it was, a Placeholder again
    _, wr_back, vback = table("Weaving_Types")
    wr_back[w_pick] = list(wr[w_pick])
    c.put("/api/tables", json={"tables": {"Weaving_Types": {"columns": wc, "rows": wr_back}}, "base_version": vback,
                               "source": str(wr[w_pick][wi["Basis"]])})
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
    ph = next(r for r in table("Weaving_Types")[1] if str(r[wi["Basis"]]).startswith("Placeholder"))
    wrow = {n: ph[i] for n, i in wi.items()}
    wrow2 = dict(wrow, **{"Greige": "0.9"})
    blank_card = c.post(f"/api/mill-cards/{key1}/save", json={"tables": {"Class_Defaults": [dict(crow, Overhead="")]}, "source": "x",
                                                              "in_use_id": cv["version"]})
    check(f"{k} card: a blank figure is refused, naming the table and the row",
          blank_card.status_code == 400 and "'Overhead' is blank in row 1" in blank_card.json()["detail"]
          and f"{crow['Weave group']} / {crow['Route']}" in blank_card.json()["detail"], blank_card.text[:300])
    dry = c.post(f"/api/mill-cards/{key1}/save", json={"tables": {"Weaving_Types": [wrow2]}, "source": "Made-up mill letter",
                                                      "in_use_id": cv["version"], "check": True})
    check(f"{k} card: check: true lists the Placeholder row, saves nothing",
          dry.status_code == 200 and dry.json()["ok"] and len(dry.json()["placeholders_cleared"]) == 1
          and c.get(f"/api/mill-cards/{key1}").json()["version"] == cv["version"], dry.text[:300])
    one = c.post(f"/api/mill-cards/{key1}/save", json={"tables": {"Weaving_Types": [wrow2], "Class_Defaults": [crow]},
                                                      "source": "Made-up mill letter", "in_use_id": cv["version"]})
    oj = one.json()
    check(f"{k} card: one change saved in one card version: 1 differ, reason 'Card saved for <mill>: Weaving_Types'",
          one.status_code == 200 and oj.get("saved") and oj["differ"] == 1 and oj["tables"] == ["Weaving_Types"]
          and c.get(f"/api/mill-cards/{key1}/versions").json()["in_use"]["reason"] == f"Card saved for {m1['name']}: Weaving_Types",
          one.text[:300])
    old = c.post(f"/api/mill-cards/{key1}/save", json={"tables": {"Weaving_Types": [dict(wrow, **{"Greige": "0.95"})]}, "source": "x",
                                                      "in_use_id": cv["version"]})
    check(f"{k} card: a save from an older card version is refused (409)", old.status_code == 409, old.text[:200])
    check(f"{k} Qlty-1 unchanged on the made-up mill's card", q(Supplier=m1["name"]) == QLTY1, str(q(Supplier=m1["name"])))
    b = c.post("/api/mill-cards", json={"mill": m2["key"], "copy_from": key1})
    bj = b.json()
    tv = next(t for ch in bj.get("chips", []) for t in ch["tables"] if t["table"] == "Weaving_Types")
    hit = [r for r in tv["rows"] if r["changed"]]
    check(f"{k} a second mill copied from the first: the same differing figure, its source 'Copied from <mill>'",
          b.status_code == 200 and bj["differ"] == 1 and len(hit) == 1 and hit[0]["basis"] == f"Copied from {m1['name']}"
          and hit[0]["cells"]["Greige"]["card"] == 0.9, b.text[:300])
    again = c.post("/api/mill-cards", json={"mill": m2["key"], "copy_from": key1})
    check(f"{k} a mill that has a card already is refused", again.status_code == 409, again.text[:200])

    # a column not sent keeps the card's figure (merged, not replaced); Qlty-1 moves on its own card only
    cd2 = dict(crow, Overhead=round(float(crow["Overhead"]) + 0.01, 6))
    vnow_c = c.get(f"/api/mill-cards/{key1}").json()["version"]
    s1 = c.post(f"/api/mill-cards/{key1}/save", json={"tables": {"Class_Defaults": [cd2]}, "source": "Made-up letter", "in_use_id": vnow_c})
    only = {x: crow[x] for x in ("Weave group", "Route")}
    only["Margin"] = round(float(crow["Margin"]) + 0.01, 6)
    s2_ = c.post(f"/api/mill-cards/{key1}/save", json={"tables": {"Class_Defaults": [only]}, "source": "Made-up letter",
                                                       "in_use_id": s1.json().get("version")})
    check(f"{k} card: a row sent without a column keeps the card's figure for it (Overhead kept, Margin added: 3 differ)",
          s1.status_code == 200 and s1.json()["differ"] == 2 and s2_.status_code == 200 and s2_.json()["differ"] == 3, s2_.text[:300])
    # review, 12 Dec 2026: a row not sent keeps what the card holds (the page sends only rows with a changed figure); a
    # Standard saved since the sheet was read is refused (409, base_version = GET's rates_version); a figure by the one rule
    cv2 = c.get(f"/api/mill-cards/{key1}").json()
    other = next({n: r[i] for n, i in wi.items()} for r in table("Weaving_Types")[1]
                 if r[wi["Weave type"]] != wrow["Weave type"])
    other2 = dict(other, **{"Greige": round(float(other["Greige"]) + 0.07, 6)})
    rv0 = cv2.get("rates_version")
    rates.save_masters(common.get_masters_at()[1], reason="Check: Standard saved again, the same figures", who="check", base=rv0)
    moved = c.post(f"/api/mill-cards/{key1}/save", json={"tables": {"Weaving_Types": [other2]}, "source": "Made-up letter",
                                                        "in_use_id": cv2["version"], "base_version": rv0})
    moved_chk = c.post(f"/api/mill-cards/{key1}/save", json={"tables": {"Weaving_Types": [other2]}, "source": "Made-up letter",
                                                            "in_use_id": cv2["version"], "base_version": rv0, "check": True})
    check(f"{k} card: GET gives rates_version; a Standard saved since the sheet was read is refused (409, 'Standard rates were saved meanwhile'), check too; nothing saved",
          rv0 is not None and moved.status_code == 409 and "Standard rates were saved meanwhile" in moved.json()["detail"]
          and moved_chk.status_code == 409 and c.get(f"/api/mill-cards/{key1}").json()["version"] == cv2["version"], moved.text[:200])
    cv3 = c.get(f"/api/mill-cards/{key1}").json()
    commas_card = [c.post(f"/api/mill-cards/{key1}/save", json={"tables": {"Weaving_Types": [dict(other, **{"Greige": v})]}, "source": "x",
                                                               "in_use_id": cv3["version"], "base_version": cv3["rates_version"], "check": True})
                   for v in ("1,45", "0x10", "1e2")]
    check(f"{k} card: \"1,45\", \"0x10\", \"1e2\" are not figures (the one number rule)",
          all(x.status_code == 200 and not x.json()["ok"] and "needs a number" in str(x.json()["refusals"]) for x in commas_card),
          str([x.text[:100] for x in commas_card]))
    kept = c.post(f"/api/mill-cards/{key1}/save", json={"tables": {"Weaving_Types": [other2]}, "source": "Made-up letter",
                                                       "in_use_id": cv3["version"], "base_version": cv3["rates_version"]})
    wv = next(t for ch in c.get(f"/api/mill-cards/{key1}").json()["chips"] for t in ch["tables"] if t["table"] == "Weaving_Types")
    held_rows = {r["key"][0] for r in wv["rows"] if r["changed"]}
    check(f"{k} card: only the changed row sent: saved, and the card's other row (not sent) is kept",
          kept.status_code == 200 and kept.json().get("saved") and wrow["Weave type"] in held_rows
          and other["Weave type"] in held_rows, kept.text[:300] + str(held_rows))
    undo_other = c.post(f"/api/mill-cards/{key1}/save", json={"tables": {"Weaving_Types": [other]}, "source": "x",
                                                             "in_use_id": kept.json().get("version")})
    check(f"{k} card: the other row typed back to Standard's follows Standard again", undo_other.status_code == 200, undo_other.text[:200])
    s2_ = undo_other          # the version the next save follows
    weave_group = next(r[1] for r in table("Weaves")[1] if r[0] == masters.EXAMPLE_ROW["Weave"])
    qrow = next({n: r[i] for n, i in wi.items()} for r in table("Weaving_Types")[1]
                if r[0] == weave_group)          # Qlty-1 is yarn dyed checks: its YD checks figure
    vq = s2_.json()["version"]
    up = c.post(f"/api/mill-cards/{key1}/save", json={"tables": {"Weaving_Types": [dict(qrow, **{"YD checks": float(qrow["YD checks"]) + 0.05})]},
                                                     "source": "Made-up letter", "in_use_id": vq})
    on1, on2, std_ = q(Supplier=m1["name"]), q(Supplier=m2["name"]), q()
    back = c.post(f"/api/mill-cards/{key1}/save", json={"tables": {"Weaving_Types": [qrow]}, "source": "Made-up letter",
                                                       "in_use_id": up.json().get("version")})
    check(f"{k} card: a figure Qlty-1 uses changed on the card moves Qlty-1 on that card only; typed back, it is the made-up figure again",
          up.status_code == 200 and on1 > QLTY1 and on2 == QLTY1 and std_ == QLTY1 and back.status_code == 200
          and q(Supplier=m1["name"]) == QLTY1, f"{on1} {on2} {std_} {back.text[:120]}")
    m3 = sup[2] if len(sup) > 2 else None
    if m3:
        s3 = c.post("/api/mill-cards", json={"mill": m3["key"], "copy_from": "Standard"})
        check(f"{k} copy_from 'Standard' (any case) is Standard: 0 differ", s3.status_code == 200 and s3.json()["differ"] == 0, s3.text[:200])
        c.post(f"/api/mill-cards/{m3['key']}/remove", json={})

    # ------------------------------------------------------------ PUT /api/tables takes only the three sheets' tables, as objects
    yc, yr_, yv = table("Yarn_Rates")
    ny = c.put("/api/tables", json={"tables": {"Yarn_Rates": {"columns": yc, "rows": yr_}}, "base_version": yv, "source": "x"})
    nd = c.put("/api/tables", json={"tables": {"Weaves": [["Plain", "Plain"]]}, "base_version": yv})
    check(f"{k} PUT /api/tables refuses a table not on the three sheets (Yarn master) and a table not sent as {{columns, rows}} (400)",
          ny.status_code == 400 and "Yarn master" in ny.json()["detail"] and nd.status_code == 400 and table("Yarn_Rates")[2] == yv,
          ny.text[:200] + nd.text[:200])

    # ------------------------------------------------------------ answer 4a: × on a Standard row a card holds figures for
    wc_, wr_, vnow = table("Weaving_Types")
    gone = [r for r in wr_ if r[0] != wrow["Weave type"]]
    rm = c.put("/api/tables", json={"tables": {"Weaving_Types": {"columns": wc_, "rows": gone}}, "base_version": vnow, "source": "x"})
    rm1 = c.put("/api/table/Weaving_Types", json={"columns": wc_, "rows": gone, "base_version": vnow})
    check(f"{k} removing a Standard row a mill's card holds figures for is refused, naming the mills (both addresses)",
          rm.status_code == 400 and m1["name"] in rm.json()["detail"] and m2["name"] in rm.json()["detail"]
          and rm1.status_code == 400 and m1["name"] in rm1.json()["detail"] and table("Weaving_Types")[2] == vnow, rm.text[:300] + rm1.text[:200])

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

    nan1 = c.post("/api/freight-rates", json={"supplier_code": l1["supplier_code"], "plant": l1["plant"], "rs_per_kg": "nan"})
    nan2 = c.post("/api/freight-rates/batch", json={"lanes": [{"supplier_code": l1["supplier_code"], "plant": l1["plant"], "rate": "NaN"}]})
    nan3 = c.post("/api/freight-rates/default", json={"rs_per_kg": "nan"})
    nan4 = c.post("/api/freight-rates/batch", json={"default": {"rate": "inf"}})
    check(f"{k} freight: a rate that is not a finite number (NaN, inf) is refused on every address; nothing added",
          [x.status_code for x in (nan1, nan2, nan3, nan4)] == [400] * 4 and len(c.get("/api/freight-rates").json()["rates"]) == n_rates + 2,
          str([x.text[:80] for x in (nan1, nan2, nan3, nan4)]))
    commas = [c.post("/api/freight-rates/batch", json={"lanes": [{"supplier_code": l1["supplier_code"], "plant": l1["plant"], "rate": r}]})
              for r in ("3,25", "0x10", "1e2", "Infinity")] + [c.post("/api/freight-rates/batch", json={"default": {"rate": "3,25"}})]
    check(f"{k} freight: \"3,25\", \"0x10\", \"1e2\" and Infinity are not rates (the one number rule), on a lane and on the Default; nothing added",
          [x.status_code for x in commas] == [400] * 5 and len(c.get("/api/freight-rates").json()["rates"]) == n_rates + 2,
          str([x.text[:80] for x in commas]))
    twice = c.post("/api/freight-rates/batch", json={"lanes": [dict(batch["lanes"][0], rate=5), dict(batch["lanes"][0], rate=6)]})
    check(f"{k} freight: the same lane twice in one Save is refused", twice.status_code == 400 and "same lane" in twice.json()["detail"], twice.text[:200])
    # a lane that gets a factory location: purchases dated before its first rate keep the code's own rate
    used = {r["supplier_code"] for r in fr2["rates"]} | {x["supplier_code"] for x in fr2["locations"]}
    l3 = next((x for x in lanes if x["supplier_code"] not in used and not x["location"]), None)
    check(f"{k} freight: a made-up lane with no rate and no location", l3 is not None)
    if l3:
        one3 = lambda **kw: dict({"supplier_code": l3["supplier_code"], "plant": l3["plant"], "location": ""}, **kw)
        sup3 = f"{l3['supplier_code']}    MADE UP MILL"
        b1 = c.post("/api/freight-rates/batch", json={"lanes": [one3(rate=3, **{"from": "2026-02-01"})]})
        b2 = c.post("/api/freight-rates/batch", json={"lanes": [one3(rate=3.5, location="Made-up Town C", **{"from": "2026-06-01"})],
                                                       "locations": [{"supplier_code": l3["supplier_code"], "location": "Made-up Town C"}]})
        old_p, new_p = freight.rate_for(sup3, l3["plant"], "2026-03-01"), freight.rate_for(sup3, l3["plant"], "2026-07-01")
        check(f"{k} freight: a rate added for a factory location leaves older purchases on the code's own rate (3.00), newer take 3.50",
              b1.status_code == 200 and b2.status_code == 200 and old_p["rs_per_kg"] == 3 and old_p["how"] == "supplier code"
              and new_p["rs_per_kg"] == 3.5 and new_p["how"] == "supplier code and location", f"{b2.text[:200]} {old_p} {new_p}")
        # review, 12 Dec 2026: a code with rates kept under its location keeps it: a change or a clear is refused, naming both
        mv = c.post("/api/freight-rates/batch", json={"locations": [{"supplier_code": l3["supplier_code"], "location": "Made-up Town D"}]})
        clr = c.post("/api/freight-rates/batch", json={"locations": [{"supplier_code": l3["supplier_code"], "location": ""}], "check": True})
        loc_now = {x["supplier_code"]: x["location"] for x in c.get("/api/freight-rates").json()["locations"]}
        check(f"{k} freight: a code with rates under its factory location: changing (400) or clearing (check lists it) the location is refused, naming the code and the location",
              mv.status_code == 400 and l3["supplier_code"] in mv.json()["detail"] and "Made-up Town C" in mv.json()["detail"]
              and clr.status_code == 200 and not clr.json()["ok"] and "Made-up Town C" in str(clr.json()["refusals"])
              and loc_now.get(l3["supplier_code"]) == "Made-up Town C", mv.text[:300] + clr.text[:200])
        n3 = len(c.get("/api/freight-rates").json()["rates"])
        s3b = c.post("/api/freight-rates/batch", json={"lanes": [one3(rate=3.5, location="Made-up Town C", **{"from": ""})]})
        check(f"{k} freight: a rate equal to its own lane's rate in force on that day is not added again",
              s3b.status_code == 200 and not s3b.json()["saved"] and len(c.get("/api/freight-rates").json()["rates"]) == n3, s3b.text[:200])
    # a rate equal to ANOTHER lane's (the mill group's; the code's own under a location) is added, so it holds when that one changes
    used |= {l3["supplier_code"]} if l3 else set()
    groups_rated = {r["mill_group"] for r in c.get("/api/freight-rates").json()["rates"] if not r["supplier_code"]}
    l4 = next((x for x in lanes if x["supplier_code"] not in used and not x["location"] and x["mill_group"] not in groups_rated), None)
    l5 = next((x for x in lanes if x["supplier_code"] not in used | {(l4 or {}).get("supplier_code")} and not x["location"]), None)
    check(f"{k} freight: two more made-up lanes with no rate", l4 is not None and l5 is not None)
    if l4 and l5:
        bt = lambda *ls, **kw: c.post("/api/freight-rates/batch", json=dict({"lanes": list(ls)}, **kw))
        g = lambda rate, day: {"supplier_code": "", "mill_group": l4["mill_group"], "plant": l4["plant"], "rate": rate, "from": day}
        g7 = bt(g(7, "2026-01-01"))
        c7 = bt({"supplier_code": l4["supplier_code"], "location": "", "plant": l4["plant"], "rate": 7, "from": "2026-02-01"})
        g8 = bt(g(8, "2026-03-01"))
        p4 = freight.rate_for(f"{l4['supplier_code']}    MADE UP MILL", l4["plant"], "2026-04-01")
        check(f"{k} freight: a code's rate equal to its mill group's is still added; the group raised later, the code's purchase keeps 7",
              g7.status_code == c7.status_code == g8.status_code == 200 and c7.json()["saved"] and p4["rs_per_kg"] == 7
              and p4["how"] == "supplier code", f"{c7.text[:160]} {p4}")
        lane5 = lambda rate, day, loc="": {"supplier_code": l5["supplier_code"], "location": loc, "plant": l5["plant"], "rate": rate, "from": day}
        a5 = bt(lane5(3, "2026-02-01"), )
        b5 = bt(lane5(4, "2026-05-01"))
        loc5 = bt(lane5(3, "2026-03-01", "Made-up Town E"), locations=[{"supplier_code": l5["supplier_code"], "location": "Made-up Town E"}])
        p5 = freight.rate_for(f"{l5['supplier_code']}    MADE UP MILL", l5["plant"], "2026-07-01")
        check(f"{k} freight: a location rate equal to the code's own on its day is still added; a purchase after the code's rise keeps the location's 3",
              a5.status_code == b5.status_code == loc5.status_code == 200 and loc5.json()["saved"] and p5["rs_per_kg"] == 3
              and p5["how"] == "supplier code and location", f"{loc5.text[:160]} {p5}")

    # ------------------------------------------------------------ a restricted role (a made-up Buyer) is refused the three Saves
    _, wv_rows, vb = table("Weaves")
    tb = {"tables": {"Weaves": {"columns": vc, "rows": wv_rows}}, "base_version": vb, "check": True}
    os.environ["RIGHTPRICE_ADMINS"] = "gp@example.com"
    try:
        gp_h, buyer = {"X-MS-CLIENT-PRINCIPAL-NAME": "gp@example.com"}, {"X-MS-CLIENT-PRINCIPAL-NAME": "sheets.buyer@example.com"}
        c.post("/api/users/add", json={"email": "sheets.buyer@example.com", "role": "Buyer", "name": "Made-up Buyer"}, headers=gp_h)
        r403 = [c.put("/api/tables", json=tb, headers=buyer),
                c.post(f"/api/mill-cards/{key1}/save", json={"tables": {"Weaving_Types": [wrow]}, "check": True}, headers=buyer),
                c.post("/api/freight-rates/batch", json={"check": True}, headers=buyer)]
        r200 = c.put("/api/tables", json=tb, headers=gp_h)
        check(f"{k} a made-up Buyer gets 403 on the three Saves; an admin may", [x.status_code for x in r403] == [403] * 3
              and r200.status_code == 200, str([x.status_code for x in r403]) + r200.text[:120])
    finally:
        os.environ.pop("RIGHTPRICE_ADMINS", None)

    # ------------------------------------------------------------ put back: the cards removed, the rate master as found
    for key in (key1, bj.get("key")):
        c.post(f"/api/mill-cards/{key}/remove", json={})
    at, _ = common.get_masters_at()
    rates.save_masters(m0, reason="Check: the sheets' Save checks put the rates back", who="check", base=at)
    check(f"{k} rates put back: Qlty-1 the made-up figure", q() == QLTY1 and not [x for x in c.get("/api/mill-cards").json()["cards"] if x["key"] in (key1, bj.get("key"))], str(q()))
