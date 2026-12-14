"""Blends' checks (3 Dec 2026, blends.py, rules/blend_rates.py, mcp_blends.py), in their own module: check_server.py calls
blend_checks from its part "blends" and assistant_calls from its assistant part, one line each. The rates entered here are
made up for the checks; the purchases are the made-up ones of checks/fixtures/made_up.py."""
import io

import made_up      # checks/fixtures/made_up.py (check_server puts checks/fixtures on the path)


def blend_checks(c, check, ready_costs):
    """Blends (3 Dec 2026, blends.py, rules/blend_rates.py), on the made-up purchases stage 2 loaded: the PV fabric bought
    (made_up.BLEND, 65% Polyester 35% Viscose, 40 x 40) is costed through the engine and the brain, on placeholder yarns, so it
    says which fibres are not confirmed and is "Tool unsure: rates not confirmed yet", out of every firm total; Market prices > Yarn prices
    yarns: a price needs its source and the stamp, a large change its confirmation; the Excel template round trip (rows turned
    down by number, a stale template refused); every change recorded (db/040); then the fabric's fibres follow."""
    import openpyxl
    import masters
    from rules import common as rules_common
    import store
    from rules import rightcost
    st = store.get()
    k = f"[{st.kind}] Blends:"
    gp_h = {"X-MS-CLIENT-PRINCIPAL-NAME": "gp@example.com"}
    d = ready_costs(c)
    pv = next(r for r in d["rows"] if r["source"] == "Purchase orders" and r["code"] == made_up.BLEND)
    m = rules_common.get_masters()
    res = masters.cost(pv["choices"], m, on=(pv["rates"] or {}).get("month"))
    check(f"{k} the PV fabric bought is costed through the engine (its choices carry the blend and the counts), the same to the paisa, and says "
          "which fibres are on rates not confirmed yet", pv["should"] is not None and round(res["total_per_m"], 2) == pv["should"]
          and pv["choices"].get("Blend") == "65% Polyester 35% Viscose" and pv["choices"].get("Warp count") == 40 and pv["choices"].get("Warp yarn") in (None, "Cotton 40S")
          and pv["fibres_not_confirmed"] == ["Polyester", "Viscose"] and "rates not confirmed yet: Polyester, Viscose" in pv["fibres"]
          and pv["warp"] == "40s", str({x: pv.get(x) for x in ("should", "fibres", "warp", "choices")})[:500])
    check(f"{k} ...it is 'Tool unsure: rates not confirmed yet', so it counts in no firm total", pv["trust"] and pv["trust"]["level"] == "unsure"
          and "rates not confirmed yet" in pv["trust"]["short"] and not rightcost.firm(pv), str(pv.get("trust"))[:300])
    reliability_checks(c, check, k, d, pv)
    p0 = c.get("/api/blend-yarns").json()
    y0 = {y["key"]: y for y in p0["yarns"]}
    post = lambda **b: c.post("/api/blend-yarns", json=b, headers=gp_h)
    r_nostamp = post(key="Polyester 40S", rate=230, source="Quote, made up")
    r_stale = post(key="Polyester 40S", rate=230, source="Quote, made up", based_on="0" * 16)
    r_nosrc = post(key="Polyester 40S", rate=230, source="", based_on=p0["stamp"])
    r_large = post(key="Polyester 40S", rate=900, source="Quote, made up", based_on=p0["stamp"])
    r_cotton = post(key="Cotton 40S", rate=300, source="Quote, made up", based_on=p0["stamp"])
    check(f"{k} Market prices > Yarn prices lists the fibre yarns, all but the V1 workbook's two placeholders; a price is refused without the stamp, on a "
          "stale stamp, without its source, more than twice the rate in use unless confirmed, and on a cotton yarn; nothing saved",
          not y0["Polyester 40S"]["confirmed"] and y0["Viscose 40/2"]["confirmed"] and y0["Polyester 75D"]["confirmed"]
          and r_nostamp.status_code == 400 and r_stale.status_code == 409 and r_nosrc.status_code == 400 and "source" in r_nosrc.json()["detail"]
          and r_large.status_code == 409 and "twice" in r_large.json()["detail"] and r_cotton.status_code == 400
          and c.get("/api/blend-yarns").json()["stamp"] == p0["stamp"],
          str([x.status_code for x in (r_nostamp, r_stale, r_nosrc, r_large, r_cotton)]))
    ok1 = post(key="Polyester 40S", rate=232, source="Quote, made up for the check", based_on=p0["stamp"])
    p1 = c.get("/api/blend-yarns").json()
    y1 = {y["key"]: y for y in p1["yarns"]}
    e1 = p1["entries"][0] if p1["entries"] else {}
    check(f"{k} a price with its source is saved as a new rate version: confirmed, its Basis names the source and who; the change is recorded",
          ok1.status_code == 200 and y1["Polyester 40S"]["rate"] == 232 and y1["Polyester 40S"]["confirmed"] and "Quote, made up for the check" in y1["Polyester 40S"]["basis"]
          and "gp@example.com" in y1["Polyester 40S"]["basis"] and e1.get("how") == "typed" and e1.get("taken")[0]["old"] == y0["Polyester 40S"]["rate"]
          and e1.get("rate_version") and p1["stamp"] != p0["stamp"], str(ok1.json())[:300])
    from foundation import audit        # (its page is admins' only, and permissions are off in this part: read as the page reads it)
    au = audit.rows(5, "blend_yarn_rate", "Polyester 40S")
    arow = (au.get("rows") or [{}])[0]
    check(f"{k} ...and kept in the change record (part F0): the old rate and the new, who, and the rate version it made",
          arow.get("action") == "rate set" and arow.get("who") == "gp@example.com"
          and (arow.get("before") or {}).get("rate") == y0["Polyester 40S"]["rate"] and (arow.get("after") or {}).get("rate") == 232
          and (arow.get("after") or {}).get("rate_version") == e1.get("rate_version"), str(arow)[:300])
    # the template: one good row (Viscose 40S), one without a source, a new yarn whose count does not read, a new yarn (Linen 50 lea)
    tpl = c.get("/api/blend-yarns/template")
    wb = openpyxl.load_workbook(io.BytesIO(tpl.content))
    ws = wb["Blend yarn prices"]
    heads = [x.value for x in ws[1]]
    col = {h_: i + 1 for i, h_ in enumerate(heads)}
    row_of = {ws.cell(row=i, column=1).value: i for i in range(2, ws.max_row + 1)}
    ws.cell(row=row_of["Viscose 40S"], column=col["New rate Rs/kg"], value=305)
    ws.cell(row=row_of["Viscose 40S"], column=col["Source"], value="Price list, made up")
    ws.cell(row=row_of["Modal 40S"], column=col["New rate Rs/kg"], value=450)
    n = ws.max_row
    for i, (fam, cnt, rate, src) in enumerate((("Linen", "fifty", 1000, "Quote"), ("Linen", "50 lea", 1050, "Quote, made up")), start=1):
        for h_, v in (("Yarn family", fam), ("Count", cnt), ("New rate Rs/kg", rate), ("Source", src)):
            ws.cell(row=n + i, column=col[h_], value=v)
    buf = io.BytesIO()
    wb.save(buf)
    up = c.post("/api/blend-yarns/upload", files={"file": ("blend.xlsx", buf.getvalue())}, headers=gp_h).json()
    p2 = c.get("/api/blend-yarns").json()
    y2 = {y["key"]: y for y in p2["yarns"]}
    again = c.post("/api/blend-yarns/upload", files={"file": ("blend.xlsx", buf.getvalue())}, headers=gp_h)
    check(f"{k} the Excel template filled and brought back: the good rows taken (one a new yarn, Linen 50 lea at its count), the others turned down "
          "by row number with why (no source; a count that does not read); the same file again is refused (the blend yarns changed since)",
          tpl.status_code == 200 and up["taken"] == 2 and sorted(x["row"] for x in up["refused"]) == [row_of["Modal 40S"], n + 1]
          and y2["Viscose 40S"]["rate"] == 305 and y2["Viscose 40S"]["confirmed"] and abs(y2["Linen 50 Lea"]["ne"] - 17.86) < 0.01
          and again.status_code == 409 and p2["entries"][0]["how"] == "template" and len(p2["entries"][0]["refused"]) == 2, str(up)[:500])
    entry_checks(c, check, k, gp_h)
    d2 = ready_costs(c, until=lambda dd: next((r for r in dd["rows"] if r["code"] == made_up.BLEND), {}).get("fibres_confirmed") == ["Polyester", "Viscose"])
    pv2 = next(r for r in d2["rows"] if r["code"] == made_up.BLEND)
    check(f"{k} the PV fabric is costed again on the confirmed yarns (the brain follows the rate master): both fibres confirmed; still unsure while "
          "the fibre factors (viscose's wastage add) are placeholders", pv2["should"] != pv["should"] and pv2["fibres_not_confirmed"] == []
          and "Fibre wastage add" in (pv2["placeholders"] or "") and pv2["trust"]["level"] == "unsure", str({x: pv2.get(x) for x in ("should", "fibres", "placeholders")}))
    from rules import rates as rules_rates
    ft = c.get("/api/table/Fibre_Factors")
    check(f"{k} Rate tables shows the fibre factors, editable like every rate table (no factor below zero)",
          ft.status_code == 200 and "Fibre_Factors" in rules_rates.EDITABLE and "Wastage add" in ft.json()["columns"], str(ft.status_code))


def assistant_calls(call, check, tag):
    """The assistant's blend yarn tools, called for real (so each is seen writing): a price with the stamp blend_yarn_rates
    gave; one without its source refused in words; the template filled and brought back as base64."""
    import base64
    import openpyxl
    from rules import blend_rates
    p0 = call("blend_yarn_rates")
    nosrc = call("set_blend_yarn_rate", yarn_key="Modal 40S", rate_per_kg=420, source="", based_on=p0.get("stamp", ""))
    one = call("set_blend_yarn_rate", yarn_key="Modal 40S", rate_per_kg=420, source="Quote, made up for the assistant's check",
               based_on=p0.get("stamp", ""))
    wb = openpyxl.load_workbook(io.BytesIO(blend_rates.template().data))
    ws = wb["Blend yarn prices"]
    col = {x.value: i + 1 for i, x in enumerate(ws[1])}
    row_of = {ws.cell(row=i, column=1).value: i for i in range(2, ws.max_row + 1)}
    ws.cell(row=row_of["Lyocell 40S"], column=col["New rate Rs/kg"], value=470)
    ws.cell(row=row_of["Lyocell 40S"], column=col["Source"], value="Price list, made up for the assistant's check")
    buf = io.BytesIO()
    wb.save(buf)
    up = call("upload_blend_yarn_prices", file_base64=base64.b64encode(buf.getvalue()).decode(), file_name="blend.xlsx")
    p1 = call("blend_yarn_rates")
    y1 = {y["key"]: y for y in p1.get("yarns", [])}
    check(tag + "Blend yarns: a price without its source is refused in words; with the stamp and a source it is saved, recorded as the "
                "AI assistant; the template filled and sent as base64 is taken; both yarns are then confirmed",
          "source" in str(nosrc.get("error", "")) and one.get("saved") and one.get("recorded_as") == "AI assistant" and up.get("taken") == 1
          and y1.get("Modal 40S", {}).get("rate") == 420 and y1.get("Lyocell 40S", {}).get("confirmed")
          and "AI assistant" in y1.get("Modal 40S", {}).get("basis", ""), str([nosrc, one, up])[:400])


def reliability_checks(c, check, k, d, pv):
    """The cold review of 3 Dec 2026 (issues 1 and 2): a blend on rates not confirmed yet sets no bar. It is in no fit by
    fabric type (the usual range every cotton verdict rests on), counts in no reliable should-cost of its Fab group, and stays
    out of its mill's should-cost and gap, the same on the supplier list, the supplier page and Home."""
    import blends
    import masters
    from rules import brain, common as rules_common, rightcost
    m = rules_common.get_masters()
    _, held_codes, costs_ = brain.held()
    fit_rows = brain.stats_rows(held_codes, costs_, m)
    in_fit = {r["code"] for r in fit_rows}
    shown_of = lambda code: (costs_.get((held_codes.get(code) or {}).get("basis")) or {})
    check(f"{k} (review 1, property over every code) the fit by fabric type rests on cotton and on blends whose fibres are all confirmed: "
          "the PV fabric on placeholders is not in it, nor any blend on a rate not confirmed",
          made_up.BLEND not in in_fit and not [c_ for c_ in in_fit if blends.unconfirmed(shown_of(c_).get("choices"), shown_of(c_).get("shown"))]
          and all(not (shown_of(c_).get("choices") or {}).get("Blend") or not blends.unconfirmed(shown_of(c_)["choices"], shown_of(c_)["shown"]) for c_ in in_fit),
          f"{len(in_fit)} codes in the fit")
    # (review 1) the fit with the blends on placeholders is the fit of the cotton alone: no cotton verdict moves with them
    from rules import dashboard, fab_groups
    cotton_only = [r for r in fit_rows if not (shown_of(r["code"]).get("choices") or {}).get("Blend")]
    check(f"{k} (review 1) the usual range by fabric type is the cotton's own: worked out from the cotton rows alone it is the same, group by group",
          dashboard.fit_stats(fit_rows, fab_groups.period()) == dashboard.fit_stats(cotton_only, fab_groups.period()), f"{len(fit_rows)} rows, {len(cotton_only)} cotton")
    # (review 2) the mill the PV fabric is bought from, on its list line, its page and Home: one figure, without the PV metres
    rows = [r for r in d["rows"] if r["source"] == "Purchase orders" and r.get("supplier") == pv["supplier"] and r.get("price") is not None]
    rel = [r for r in rows if r.get("metres") and r.get("should") is not None and not r.get("route_note") and not rightcost.blend_unsure(r)]
    met = sum(r["metres"] for r in rel)
    want = round(sum((r["should"] + (r.get("freight") or 0.0)) * r["metres"] for r in rel) / met, 2) if met else None
    from rules import mills
    key = mills.mill_key(pv["supplier"])
    page_ = c.get("/api/supplier", params={"mill": key}).json()
    listed = next((x for x in c.get("/api/suppliers").json()["suppliers"] if x["key"] == key), {})
    home = next((x for x in ((c.get("/api/insights").json().get("fit") or {}).get("suppliers") or []) if x.get("key") == key), None)
    line = page_.get("line") or {}
    check(f"{k} (review 2) the PV fabric's mill (cotton and blend metres): its should-cost and gap rest on the cotton alone, the PV metres "
          "counted with the fabrics not costed; the list, its page and Home give the same figures",
          any(r.get("blend") for r in rows) and any(not r.get("blend") for r in rows) and line.get("should") == want
          and line.get("metres_uncosted", 0) >= round(pv["metres"]) and listed.get("should") == line.get("should")
          and listed.get("gap") == line.get("gap") and (home is None or home.get("gap") == line.get("gap")),
          str({"want": want, "line": {x: line.get(x) for x in ("should", "gap", "metres", "metres_uncosted")}, "listed": listed.get("gap"),
               "home": None if home is None else home.get("gap")}))
    # (review 2) its Fab group: the PV fabric's should-cost is listed, not relied on; its lines are judged against the range's top alone
    grp = None
    for g in c.get("/api/groups").json()["groups"]:
        gg = c.get(f"/api/groups/{g['code']}").json()
        if any(f["code"] == made_up.BLEND for f in gg.get("fabrics", [])):
            grp = gg
            break
    fab = next((f for f in (grp or {}).get("fabrics", []) if f["code"] == made_up.BLEND), {})
    check(f"{k} (review 2) the PV fabric's Fab group does not rely on its should-cost (rates not confirmed yet): no group should-cost from it",
          grp is not None and fab.get("should") is not None and fab.get("should_reliable") is False
          and all(f["code"] == made_up.BLEND or not f.get("should_reliable") or f.get("should") is not None for f in grp["fabrics"])
          and (grp["should"]["median"] is None or len([f for f in grp["fabrics"] if f.get("should_reliable")]) > 0),
          str({"group": (grp or {}).get("code"), "fabric": {x: fab.get(x) for x in ("should", "should_reliable")}, "should": (grp or {}).get("should")})[:300])
    del masters


def entry_checks(c, check, k, gp_h):
    """The cold review of 3 Dec 2026 (issues 3, 4 and 5): a count typed in another case is the same yarn, and a tie goes to a
    confirmed rate; an upload with a large move not confirmed saves nothing, and its confirmed pass saves every good row at
    once; the stamp is checked again under the rate master's lock, and the entry, the change record and the rate version
    are written with the rates."""
    import io
    import openpyxl
    import store
    from rules import blend_rates, common as rules_common
    post = lambda **b: c.post("/api/blend-yarns", json=b, headers=gp_h)
    p0 = c.get("/api/blend-yarns").json()
    y0 = {y["key"]: y for y in p0["yarns"]}
    same = post(family="polyester", count="40s", rate=236, source="Quote, made up for the case check", based_on=p0["stamp"])
    p1 = c.get("/api/blend-yarns").json()
    keys1 = [y["key"] for y in p1["yarns"]]
    check(f"{k} (review 3) 'polyester' '40s' typed is the yarn Polyester 40S (no second row); a new count is written as the master writes it",
          same.status_code == 200 and same.json()["saved"]["key"] == "Polyester 40S" and keys1.count("Polyester 40S") == 1
          and not [x for x in keys1 if x.lower() == "polyester 40s" and x != "Polyester 40S"] and len(keys1) == len(p0["yarns"]),
          str(same.json())[:300])
    # a tie of two rows of one count: the confirmed rate wins over the placeholder, whichever key sorts first
    import blends
    m = dict(rules_common.get_masters())
    yr = m["Yarn_Rates"].copy()
    tie = yr[yr["Yarn key"] == "Viscose 30S"].copy()
    tie["Yarn key"], tie["Rate Rs/kg"], tie["Basis"] = "Viscose 30s confirmed", 251.0, "Quote, made up"
    m["Yarn_Rates"] = __import__("pandas").concat([yr, tie], ignore_index=True)
    picked = blends._nearest([r for r in m["Yarn_Rates"].to_dict("records") if r["Blend"] == "Viscose"], 30.0, False)
    check(f"{k} (review 3) two yarns of one count: the one on a confirmed rate is used, not the placeholder",
          y0.get("Viscose 30S") is not None and not y0["Viscose 30S"]["confirmed"] and picked["Yarn key"] == "Viscose 30s confirmed", picked["Yarn key"])
    # (review 4) the template with one good row and one large move: not confirmed, nothing is saved; confirmed, both at once
    tpl = c.get("/api/blend-yarns/template")
    wb = openpyxl.load_workbook(io.BytesIO(tpl.content))
    ws = wb["Blend yarn prices"]
    col = {x.value: i + 1 for i, x in enumerate(ws[1])}
    row_of = {ws.cell(row=i, column=1).value: i for i in range(2, ws.max_row + 1)}
    cur = {y["key"]: y["rate"] for y in p1["yarns"]}
    for key_, rate in (("Modal 40S", cur["Modal 40S"] * 1.1), ("Wool 2/48 Nm", cur["Wool 2/48 Nm"] * 3)):
        ws.cell(row=row_of[key_], column=col["New rate Rs/kg"], value=round(rate))
        ws.cell(row=row_of[key_], column=col["Source"], value="Quote, made up for the large-change check")
    buf = io.BytesIO()
    wb.save(buf)
    up = lambda conf: c.post("/api/blend-yarns/upload" + ("?large_change_confirmed=true" if conf else ""), files={"file": ("blend.xlsx", buf.getvalue())}, headers=gp_h)
    first = up(False)
    p2 = c.get("/api/blend-yarns").json()
    second = up(True)
    p3 = c.get("/api/blend-yarns").json()
    y3 = {y["key"]: y for y in p3["yarns"]}
    check(f"{k} (review 4) an upload with a large move not confirmed saves nothing (the large row listed, the good one held back, the stamp "
          "unchanged); confirmed, the same file saves both at once",
          first.status_code == 200 and first.json()["taken"] == 0 and first.json()["held"] == 1 and first.json()["saved"] is False
          and [x["row"] for x in first.json()["refused"] if x.get("large")] == [row_of["Wool 2/48 Nm"]] and p2["stamp"] == p1["stamp"]
          and second.status_code == 200 and second.json()["taken"] == 2 and y3["Wool 2/48 Nm"]["rate"] == round(cur["Wool 2/48 Nm"] * 3)
          and y3["Modal 40S"]["rate"] == round(cur["Modal 40S"] * 1.1), str([first.json(), second.status_code])[:400])
    # (review 5) the version named is the one made, and the entry and the change record name it, written with the rates
    sql = lambda q, a=(): store.get()._read(lambda cur_: cur_.all(q, a))
    newest = sql("SELECT max(id) FROM rate_version")[0][0]
    entry = sql("SELECT rate_version FROM blend_yarn_entry ORDER BY id DESC LIMIT 1")[0][0]
    aud = sql("SELECT after FROM audit_log WHERE entity = 'blend_yarn_rate' ORDER BY id DESC LIMIT 1")[0][0]
    aud = aud if isinstance(aud, dict) else __import__("json").loads(aud)
    # a save on a stamp that was current when read but not when the lock is held: refused, nothing written
    stale = p1["stamp"]
    n0 = sql("SELECT count(*) FROM rate_version")[0][0]
    e0 = sql("SELECT count(*) FROM blend_yarn_entry")[0][0]
    try:
        blend_rates._apply([{"key": "Modal 40S", "family": "Modal", "count": "40S", "ne": 40.0, "old": 1.0, "new": 999.0, "date": "2026-12-01",
                             "source": "made up"}], "typed", "gp@example.com", stale)
        refused = None
    except rules_common.Refused as e:
        refused = e
    check(f"{k} (review 5) the rate version an entry and its change record name is the one the save made; a save whose stamp is no longer "
          "current when the rate master's lock is held is refused (409) and writes nothing",
          second.json()["rate_version"] == newest == entry == aud.get("rate_version") and refused is not None and refused.status_code == 409
          and sql("SELECT count(*) FROM rate_version")[0][0] == n0 and sql("SELECT count(*) FROM blend_yarn_entry")[0][0] == e0,
          str([second.json()["rate_version"], newest, entry, aud.get("rate_version"), getattr(refused, "status_code", None)]))
