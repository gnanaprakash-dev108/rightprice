"""Yarn prices in GP's yarn list format (GP, 12 Dec 2026, part K; track 6): a yarn with no price yet (D14, K11-K15) and
bringing in a yarn list (K16-K17), on the made-up yarn master, with a made-up file in GP's format built here (check 16:
never a file of GP's). check_server.py calls run() from its part "yarnlist" with one line. Everything it adds to the rate
master is put back at the end (a rate version going back to the one before), so the parts after it see the master as it was.

Check 16: the file (heading on row 2): Cotton | 40s; Cotton | 40S Melange; Cotton | 2/60 Grindle; Tencel | 50S; Poly viscose |
2/30S; Poly wool | 2/80 Nm; Nylon | 20D; Linen | 44 Lea; Nylon | 20 D; Nylon | 8D gives "7 added with no price yet · 1 already
there · 1 repeated in the file · 1 not added" (8D: count not read) and one new rate version; the yarn master then holds 52
yarns (Cotton 29, Blends and other fibres 23), the 7 at Rs 1, Basis "Placeholder: no price yet (Rs 1)" (GP, 14 Dec 2026, R3:
Rs 1 means no price yet; D14's blank replaced), resultant counts 40, 30, 50, 15, 23.62, 265.75, 15.71. The same file again adds
nothing. Saving the yarn table with those rows works; a Rs/kg blanked there is saved as Rs 1. Create cost and a bulk line on
Tencel 50S are costed on Rs 1 and say Ask break-up; an old row with Rs/kg blank (D14's guard) is still refused by the engine.
No nan in any answer. Qlty-1 unchanged.
A Buyer and a Viewer cannot bring in a file. A file with a Rs/kg and no source keeps it as a Placeholder."""
import io

ROWS = [("Cotton", "40s"), ("Cotton", "40S Melange"), ("Cotton", "2/60 Grindle"), ("Tencel", "50S"), ("Poly viscose", "2/30S"),
        ("Poly wool", "2/80 Nm"), ("Nylon", "20D"), ("Linen", "44 Lea"), ("Nylon", "20 D"), ("Nylon", "8D")]
NEW = {"Cotton 40S Melange": 40, "Cotton 2/60 Grindle": 30, "Tencel 50S": 50, "Poly viscose 2/30S": 15, "Poly wool 2/80 Nm": 23.62,
       "Nylon 20D": 265.75, "Linen 44 Lea": 15.71}


def yarn_list_file(rows=ROWS, rates=None):
    """A made-up yarn list in GP's format: a title on row 1, the headings on row 2 as GP writes them ("count", "Resultant Count
    in NE ", "Rs/KG"), the resultant count and Rs/kg blank unless given."""
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Yarn list"
    ws.append(["Yarn list (made up for the checks)"])
    ws.append(["Composition", "count", "Resultant Count in NE ", "Rs/KG"])
    for i, (comp, count) in enumerate(rows):
        ws.append([comp, count, None, (rates or {}).get(i)])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def run(c, check, server):
    import json
    import pandas as pd
    import masters
    from checks.fixtures import made_up      # noqa: F401  (the made-up data's home, as every check)
    from rules import access, common, rate_versions
    k = "Yarn list (K):"
    gp_h = {"X-MS-CLIENT-PRINCIPAL-NAME": "gp@example.com"}

    # ---------------------------------------------------------------- permissions
    check(f"{k} POST /api/yarn-list/upload needs do:edit_rates (an admin's alone, GP 17 Dec 2026; a Rates editor, a Buyer and a Viewer have it not, so 403); "
          "Yarn prices' Export as shown is page:prices'",
          access.ROUTES.get("POST /api/yarn-list/upload") == "do:edit_rates" and "do:edit_rates" not in access.DEFAULTS[access.BUYER]
          and "do:edit_rates" not in access.DEFAULTS[access.RATES] and "do:edit_rates" in access.FIXED
          and "do:edit_rates" not in access.DEFAULTS[access.VIEWER] and access.ROUTES.get("POST /api/lists/yarn-prices/download") == "page:prices",
          str((access.ROUTES.get("POST /api/yarn-list/upload"), access.ROUTES.get("POST /api/lists/yarn-prices/download"))))

    def yarns():
        t = c.get("/api/table/Yarn_Rates").json()
        return [dict(zip(t["columns"], r)) for r in t["rows"]]

    def cotton(y):
        return str(y["Blend"]).startswith(("Cotton", "Organic Cotton"))

    q0 = round(c.post("/api/cost", json=masters.EXAMPLE_ROW).json()["total_per_m"], 2)
    y0 = yarns()
    v0 = (rate_versions.versions().get("in_use") or {}).get("id")
    n0, c0 = len(y0), sum(1 for y in y0 if cotton(y))
    import pilot
    import mill_sheet
    m0 = common.get_masters()
    ply60 = pilot.plm_count("2/60", pilot.inputs_context(m0)["ybc"])        # a 2/60 cotton purchase line's yarn, before
    ply60_cost = round(masters.cost(dict(masters.EXAMPLE_ROW, **{"Warp yarn": ply60, "Weft yarn": ply60}), m0)["total_per_m"], 2) if ply60 else None
    sheet60 = mill_sheet._yarn("2/60", m0["Yarn_Rates"])[0]

    # ---------------------------------------------------------------- check 16: the made-up file in GP's format
    up = c.post("/api/yarn-list/upload", files={"file": ("yarn list (made up).xlsx", yarn_list_file())}, data={"source": ""}, headers=gp_h)
    b = up.json() if up.status_code == 200 else {}
    v1 = b.get("rate_version")
    y1 = yarns()
    new = {y["Yarn key"]: y for y in y1 if y["Yarn key"] in NEW}
    check(f"{k} check 16: \"7 added with no price yet · 1 already there · 1 repeated in the file · 1 not added\" (8D: its count not read), "
          "one new rate version",
          up.status_code == 200 and b.get("words") == "7 added with no price yet · 1 already there · 1 repeated in the file · 1 not added"
          and v1 and len(b["refused"]) == 1 and b["refused"][0]["yarn"] == "Nylon 8D" and "cannot be read" in b["refused"][0]["why"]
          and [x["yarn"] for x in b["already"]] == ["Cotton 40s"] and [x["yarn"] for x in b["repeated"]] == ["Nylon 20 D"],
          str(b)[:600])
    check(f"{k} the yarn master then holds {n0 + 7} yarns (Cotton {c0 + 2}, Blends and other fibres {n0 - c0 + 5}; 52 = 29 + 23 on the fresh "
          f"made-up master), the 7 at Rs 1, Basis \"{masters.RS1_BASIS}\" (R3), no Rate date, resultant counts 40, 30, 50, 15, 23.62, 265.75, 15.71",
          len(y1) == n0 + 7 and sum(1 for y in y1 if cotton(y)) == c0 + 2 and len(new) == 7
          and all(new[x]["Rate Rs/kg"] == 1 and new[x]["Basis"] == masters.RS1_BASIS and not new[x]["Rate date"]
                  and abs(float(new[x]["Count Ne (resultant)"]) - NEW[x]) < 0.005 for x in new),
          str({x: (y["Rate Rs/kg"], y["Count Ne (resultant)"], y["Basis"]) for x, y in new.items()}))
    up_rows = next((u for u in c.get("/api/uploads", params={"limit": 500}).json().get("rows", []) if u.get("filename") == "yarn list (made up).xlsx"), None)
    check(f"{k} the file has its row on the Uploads page (Yarn prices)", up_rows is not None and up_rows.get("object") == "Yarn prices", str(up_rows)[:300])
    again = c.post("/api/yarn-list/upload", files={"file": ("yarn list (made up).xlsx", yarn_list_file())}, headers=gp_h).json()
    check(f"{k} the same file again adds nothing (no new rate version): \"0 added · 9 already there · 1 not added\" (Nylon 20 D is Nylon 20D, there now)", again.get("added") == [] and again.get("rate_version") is None
          and len(yarns()) == n0 + 7 and again.get("words") == "0 added · 9 already there · 1 not added", str(again.get("words")))

    # ---------------------------------------------------------------- the cold review (12 Dec 2026): a count's yarn is never one with no price
    siro = c.post("/api/yarn-list/upload", files={"file": ("siro list (made up).xlsx", yarn_list_file([("Cotton", "60/2 Siro")]))}, headers=gp_h).json()
    m1 = common.get_masters()
    yr1 = m1["Yarn_Rates"]
    siro_row = yr1[yr1["Yarn key"] == "Cotton 60/2 Siro"]
    now60 = pilot.plm_count("2/60", pilot.inputs_context(m1)["ybc"])
    now60_cost = round(masters.cost(dict(masters.EXAMPLE_ROW, **{"Warp yarn": now60, "Weft yarn": now60}), m1)["total_per_m"], 2) if now60 else None
    check(f"{k} after a list adds \"Cotton 60/2 Siro\" with no price, a 2/60 cotton purchase or PLM line still maps to the priced {ply60} and "
          f"costs as before (Rs {ply60_cost} on the example's other choices); a mill sheet's 2/60 too ({sheet60})",
          siro.get("words") == "1 added with no price yet" and len(siro_row) == 1
          and masters.is_rs1(siro_row.iloc[0]["Rate Rs/kg"], siro_row.iloc[0]["Basis"])
          and ply60 and now60 == ply60 and now60_cost == ply60_cost and mill_sheet._yarn("2/60", yr1)[0] == sheet60 == ply60,
          f"{siro.get('words')} {ply60} -> {now60} {ply60_cost} -> {now60_cost} sheet {sheet60}")

    # the Siro row priced at Rs 300: 2/60 lines stay on the plain Cotton 60/2 (a plain row before a Siro row of the same count), both paths
    t_ = c.get("/api/table/Yarn_Rates").json()
    ik_, ir_, ib_ = t_["columns"].index("Yarn key"), t_["columns"].index("Rate Rs/kg"), t_["columns"].index("Basis")
    rows_ = [list(r) for r in t_["rows"]]
    for r in rows_:
        if r[ik_] == "Cotton 60/2 Siro":
            r[ir_], r[ib_] = 300, "Placeholder: made up for the check"
    pr = c.put("/api/table/Yarn_Rates", json={"columns": t_["columns"], "rows": rows_, "base_version": t_["rate_version"]}, headers=gp_h)
    m2 = common.get_masters()
    p60 = pilot.plm_count("2/60", pilot.inputs_context(m2)["ybc"])
    p60_cost = round(masters.cost(dict(masters.EXAMPLE_ROW, **{"Warp yarn": p60, "Weft yarn": p60}), m2)["total_per_m"], 2) if p60 else None
    check(f"{k} with \"Cotton 60/2 Siro\" priced (Rs 300), a 2/60 line stays on the plain {ply60} at the same figure (Rs {ply60_cost}); "
          "the purchase path and the mill sheet path agree",
          pr.status_code == 200 and p60 == ply60 and p60_cost == ply60_cost and mill_sheet._yarn("2/60", m2["Yarn_Rates"])[0] == ply60,
          f"{pr.status_code} {p60} {p60_cost} {mill_sheet._yarn('2/60', m2['Yarn_Rates'])}")
    for r in rows_:
        if r[ik_] == "Cotton 60/2 Siro":
            r[ir_], r[ib_] = None, "No price yet"
    t_ = c.get("/api/table/Yarn_Rates").json()
    c.put("/api/table/Yarn_Rates", json={"columns": t_["columns"], "rows": rows_, "base_version": t_["rate_version"]}, headers=gp_h)
    # a dated rate brought in for a yarn at Rs 1 (no price yet, R3): it has a price row, so a month's rate may be given to it
    dp = c.post("/api/intake/add-dated", json={"rows": [[None, "Tencel", "50S", 400, None, "", "Tencel 50S", False],
                                                        [None, "Combed", "40s", 350, None, "", "Cotton 40S", False]], "month": "2026-11", "preview": True}).json()
    check(f"{k} bringing in dated rates (preview), a row on a yarn at Rs 1 (no price yet) goes on as the other row does",
          not dp.get("no_price") and all(any(p_["row"] == n and p_["month"] == "2026-11" for p_ in dp.get("plan", [])) for n in (1, 2)), str(dp)[:300])

    # ---------------------------------------------------------------- no price yet (Rs 1, R3): Ask break-up, no nan anywhere
    tencel = c.post("/api/cost", json=dict(masters.EXAMPLE_ROW, **{"Warp yarn": "Tencel 50S", "Quoted price (Rs/m)": 200}))
    melange = c.post("/api/cost", json=dict(masters.EXAMPLE_ROW, **{"Weft yarn": "Cotton 40S Melange", "Quoted price (Rs/m)": 200}))
    typed = c.post("/api/cost", json=dict(masters.EXAMPLE_ROW, **{"Warp yarn": "Tencel 50S", "Warp yarn price override": 410}))
    words = "No price yet for Tencel 50S: add its Rs/kg on Market prices › Yarn prices"
    old_blank = m1.copy()
    oyr = old_blank["Yarn_Rates"].copy()
    oyr.loc[oyr["Yarn key"] == "Tencel 50S", "Rate Rs/kg"] = None        # an old row with Rs/kg blank, from before R3 (D14's guard)
    old_blank["Yarn_Rates"] = oyr
    try:
        masters.cost(dict(masters.EXAMPLE_ROW, **{"Warp yarn": "Tencel 50S"}), old_blank)
        guard = ""
    except ValueError as e:
        guard = str(e)
    check(f"{k} Create cost on Tencel 50S (or Cotton 40S Melange) at Rs 1 is costed and says Ask break-up; with a price override typed it is "
          f"costed on it; an old row with Rs/kg blank is still refused, \"{words}\"",
          tencel.status_code == 200 and tencel.json()["brief"]["stance"] == "ask" and melange.status_code == 200
          and melange.json()["brief"]["stance"] == "ask" and words in guard
          and typed.status_code == 200 and any(u.get("Item") == "Warp yarn" and u.get("Value") == 410 and u.get("Basis") == "Typed override" for u in typed.json()["rates_used"]), f"{tencel.text[:200]} {typed.status_code} {guard}")
    tpl = pd.DataFrame([dict(masters.EXAMPLE_ROW, **{"Fabric code": "NP-1", "Warp yarn": "Tencel 50S"}),
                        dict(masters.EXAMPLE_ROW, **{"Fabric code": "NP-2", "Warp yarn": "Tencel 50S", "Warp yarn price override": 410})])
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        tpl.to_excel(xw, sheet_name="Fabrics", index=False)
    bulk = c.post("/api/bulk", files={"file": ("no price (made up).xlsx", buf.getvalue())})
    res = bulk.json().get("results") if bulk.status_code == 200 else None
    err = {r[res["columns"].index("Fabric code")]: r[res["columns"].index("Error")] for r in res["rows"]} if res else {}
    check(f"{k} a bulk line on Tencel 50S (Rs 1) is costed; with its override too", bulk.status_code == 200
          and set(err) == {"NP-1", "NP-2"} and not err.get("NP-1") and not err.get("NP-2"), str(err))
    meta = c.get("/api/meta").json()
    my = {y["key"]: y for y in meta["yarns"]}
    check(f"{k} Create cost's yarn drop-downs keep listing a yarn with no price yet, at Rs 1, its basis a placeholder",
          my.get("Tencel 50S", {}).get("rate") == 1 and my["Tencel 50S"]["basis"] == masters.RS1_BASIS, str(my.get("Tencel 50S")))
    blend = c.get("/api/blend-yarns").json()
    by = {y["key"]: y for y in blend["yarns"]}
    check(f"{k} the blend yarns list it at Rs 1, not confirmed",
          by.get("Tencel 50S", {}).get("rate") == 1 and by["Tencel 50S"]["confirmed"] is False, str(by.get("Tencel 50S")))
    nan = []
    for path in ("/api/table/Yarn_Rates", "/api/meta", "/api/blend-yarns", "/api/dashboard", "/api/dated-rates", "/api/insights",
                 "/api/yarn-data/prices?scope=mills", "/api/costs", "/api/calculator", "/api/forecast", "/api/notifications/yarn"):
        r = c.get(path)
        if r.status_code >= 500 or "NaN" in r.text:
            nan.append(f"{path} {r.status_code}")
    try:
        json.loads(c.get("/api/table/Yarn_Rates").text, parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))
        strict = True
    except ValueError:
        strict = False
    check(f"{k} no nan in any answer with those rows in (a blank Rs/kg goes out as null)", not nan and strict, str(nan))
    q1 = round(c.post("/api/cost", json=masters.EXAMPLE_ROW).json()["total_per_m"], 2)
    check(f"{k} Qlty-1 unchanged by the rows with no price (Rs {q0})", q1 == q0, f"{q0} {q1}")

    # ---------------------------------------------------------------- saving the yarn table with those rows (K11)
    t = c.get("/api/table/Yarn_Rates").json()

    def put(rows):
        at = c.get("/api/table/Yarn_Rates").json()["rate_version"]
        return c.put("/api/table/Yarn_Rates", json={"columns": t["columns"], "rows": rows, "base_version": at}, headers=gp_h)
    sv = put(t["rows"])
    rows_ = [list(r) for r in t["rows"]]
    ir, ib = t["columns"].index("Rate Rs/kg"), t["columns"].index("Basis")
    word = [list(r) for r in rows_]
    word[0][ir] = "abc"
    bad = put(word)
    zero = [list(r) for r in rows_]
    zero[0][ir] = 0
    z = put(zero)
    blanked = [list(r) for r in rows_]
    ikey = t["columns"].index("Yarn key")
    hit = next(i for i, r in enumerate(blanked) if r[ikey] == "Viscose 30S")
    blanked[hit][ir], blanked[hit][ib] = None, "typed basis"
    sb = put(blanked)
    after = {y["Yarn key"]: y for y in yarns()}
    check(f"{k} Edit › Save of the yarn table with those rows works; a word in Rs/kg and a rate of 0 are still refused; a Rs/kg blanked on a "
          f"priced yarn (Viscose 30S) is saved as Rs 1, Basis \"{masters.RS1_BASIS}\", no date (R3)",
          sv.status_code == 200 and bad.status_code == 400 and z.status_code == 400 and sb.status_code == 200
          and after["Viscose 30S"]["Rate Rs/kg"] == 1 and after["Viscose 30S"]["Basis"] == masters.RS1_BASIS and not after["Viscose 30S"]["Rate date"],
          f"{sv.status_code} {sv.text[:200]} {bad.status_code} {z.status_code} {sb.status_code} {after.get('Viscose 30S')}")

    # ---------------------------------------------------------------- with user roles on: a Buyer and a Viewer are refused (403)
    import os
    gone, added_ = [], {}
    fresh = yarn_list_file([("Hemp", "30 Lea"), ("Jute", "8 Lea")])      # two yarns the master has not got: an admin's upload would add them
    os.environ["RIGHTPRICE_ADMINS"] = "gp@example.com"
    try:
        for email, role in (("yarnlist.buyer@example.com", "Buyer"), ("yarnlist.viewer@example.com", "Viewer")):
            added_[role] = c.post("/api/users/add", json={"email": email, "role": role, "name": f"Made-up {role}"}, headers=gp_h).status_code
            gone.append(email)
        said = {role: c.post("/api/yarn-list/upload", files={"file": ("fresh list (made up).xlsx", fresh)},
                             headers={"X-MS-CLIENT-PRINCIPAL-NAME": email}).status_code for email, role in
                (("yarnlist.buyer@example.com", "Buyer"), ("yarnlist.viewer@example.com", "Viewer"))}
        for email in gone:
            c.post("/api/users/change", json={"email": email, "active": False}, headers=gp_h)
    finally:
        os.environ.pop("RIGHTPRICE_ADMINS", None)
    keys_now = {y["Yarn key"] for y in yarns()}
    check(f"{k} with user roles on, a made-up Buyer and Viewer (both added: 200) bringing in a list of two new yarns are refused (403); "
          "neither yarn added", added_ == {"Buyer": 200, "Viewer": 200} and said == {"Buyer": 403, "Viewer": 403} and len(keys_now) == n0 + 8
          and not {"Hemp 30 Lea", "Jute 8 Lea"} & keys_now, f"{added_} {said}")

    # ---------------------------------------------------------------- a Rs/kg in the file (GP's answer Q13a)
    priced = c.post("/api/yarn-list/upload", files={"file": ("priced list (made up).xlsx",
                                                            yarn_list_file([("Bamboo", "30S"), ("Bamboo", "40S"), ("Hemp", "20 Lea")], {0: 350, 1: 25000}))},
                    headers=gp_h).json()
    srced = c.post("/api/yarn-list/upload", files={"file": ("sourced list (made up).xlsx", yarn_list_file([("Bamboo", "50S")], {0: 420}))},
                   data={"source": "Mill quote, made up"}, headers=gp_h).json()
    yy = {y["Yarn key"]: y for y in yarns()}
    check(f"{k} a Rs/kg in the file with no source typed is kept as \"Placeholder: from <file name>\"; with a source typed it is that Basis, dated "
          "today; above Rs 20,000 a kg is not added; a row with no Rs/kg is Rs 1 (R3)",
          yy.get("Bamboo 30S", {}).get("Rate Rs/kg") == 350 and yy["Bamboo 30S"]["Basis"] == "Placeholder: from priced list (made up).xlsx"
          and "Bamboo 40S" not in yy and yy.get("Hemp 20 Lea", {}).get("Rate Rs/kg") == 1
          and yy.get("Bamboo 50S", {}).get("Basis") == "Mill quote, made up" and yy["Bamboo 50S"]["Rate Rs/kg"] == 420 and yy["Bamboo 50S"]["Rate date"]
          and len(priced.get("refused") or []) == 1 and "20,000" in priced["refused"][0]["why"], f"{priced.get('words')} {srced.get('words')}")
    bad_file = c.post("/api/yarn-list/upload", files={"file": ("not a list.xlsx", yarn_list_file()[:100])}, headers=gp_h)
    check(f"{k} a file that is not an Excel yarn list is refused in words", bad_file.status_code == 400 and "yarn list" in bad_file.json().get("detail", ""))

    # ---------------------------------------------------------------- put the rate master back as it was
    m_now = common.get_masters()
    cur = (rate_versions.versions().get("in_use") or {}).get("id")
    back = None
    if v0 and cur:
        back = rate_versions.restore({"version_id": v0, "in_use_id": cur}, who="checks")
    check(f"{k} the rate master put back as it was before these checks ({n0} yarns), Qlty-1 Rs {q0}",
          len(yarns()) == n0 and round(c.post("/api/cost", json=masters.EXAMPLE_ROW).json()["total_per_m"], 2) == q0,
          f"{back} {len(yarns())} {len(m_now['Yarn_Rates'])}")
