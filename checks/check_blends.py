"""Blends' checks (3 Dec 2026, blends.py, rules/blend_rates.py, mcp_blends.py), in their own module: check_server.py calls
blend_checks from its part "blends" and assistant_calls from its assistant part, one line each. The rates entered here are
made up for the checks; the purchases are the made-up ones of checks/fixtures/made_up.py."""
import io

import made_up      # checks/fixtures/made_up.py (check_server puts checks/fixtures on the path)


def blend_checks(c, check, ready_costs):
    """Blends (3 Dec 2026, blends.py, rules/blend_rates.py), on the made-up purchases stage 2 loaded: the PV fabric bought
    (made_up.BLEND, 65% Polyester 35% Viscose, 40 x 40) is costed through the engine and the brain, on placeholder yarns, so it
    says which fibres are not confirmed and is "Tool unsure: rates not confirmed yet", out of every firm total; Prices > Blend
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
    p0 = c.get("/api/blend-yarns").json()
    y0 = {y["key"]: y for y in p0["yarns"]}
    post = lambda **b: c.post("/api/blend-yarns", json=b, headers=gp_h)
    r_nostamp = post(key="Polyester 40S", rate=230, source="Quote, made up")
    r_stale = post(key="Polyester 40S", rate=230, source="Quote, made up", based_on="0" * 16)
    r_nosrc = post(key="Polyester 40S", rate=230, source="", based_on=p0["stamp"])
    r_large = post(key="Polyester 40S", rate=900, source="Quote, made up", based_on=p0["stamp"])
    r_cotton = post(key="Cotton 40S", rate=300, source="Quote, made up", based_on=p0["stamp"])
    check(f"{k} Prices > Blend yarns lists the fibre yarns, all but the V1 workbook's two placeholders; a price is refused without the stamp, on a "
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
          and y2["Viscose 40S"]["rate"] == 305 and y2["Viscose 40S"]["confirmed"] and abs(y2["Linen 50 lea"]["ne"] - 17.86) < 0.01
          and again.status_code == 409 and p2["entries"][0]["how"] == "template" and len(p2["entries"][0]["refused"]) == 2, str(up)[:500])
    d2 = ready_costs(c, until=lambda dd: next((r for r in dd["rows"] if r["code"] == made_up.BLEND), {}).get("fibres_confirmed") == ["Polyester", "Viscose"])
    pv2 = next(r for r in d2["rows"] if r["code"] == made_up.BLEND)
    check(f"{k} the PV fabric is costed again on the confirmed yarns (the brain follows the rate master): both fibres confirmed; still unsure while "
          "the fibre factors (disperse dyeing) are placeholders", pv2["should"] != pv["should"] and pv2["fibres_not_confirmed"] == []
          and "Fibre dyeing add" in (pv2["placeholders"] or "") and pv2["trust"]["level"] == "unsure", str({x: pv2.get(x) for x in ("should", "fibres", "placeholders")}))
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
