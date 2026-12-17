"""check_server.py's part "p2" (part P2, the iFactory gap study's rows 7 to 16, 4 Dec 2026): a fabric's cost lines, every
mill's quote side by side, each mill's gap against its own band, the cost-group columns, Download Excel's sheets, the spec
GSM beside the worked-out one, and going back to an earlier version of the rates. Run inside check_server.py's suite
(TAGS.unit("p2")) on the made-up purchases stage 2 loads, through its TestClient `c`; assistant() inside its assistant part.

Every fabric and mill here is made up. Each figure is set against one worked out apart: the engine's own costing of the
example fabric, the rows Right cost lists, sums done here."""
import io
import json
import os

MILL_A, MILL_B = "Made Up Mill Pinewood", "Made Up Mill Riverbend"
CODE = "P2-QUOTE-01"
GP = {"X-MS-CLIENT-PRINCIPAL-NAME": "gp@example.com"}
EDITOR = {"X-MS-CLIENT-PRINCIPAL-NAME": "p2-rates-editor@example.com"}      # a made-up Rates editor: reads the versions; may not edit rates (GP, 17 Dec 2026) nor go back


def _add(c, **kw):
    import masters
    sel = dict(masters.EXAMPLE_ROW, **{"Fabric code": CODE}, **kw)
    r = c.post("/api/list/add", json=sel)
    assert r.status_code == 200, r.text
    return f"Fabric list|{r.json()['id']}"


def _roles_on(fn):
    keep = os.environ.get("RIGHTPRICE_ADMINS")
    os.environ["RIGHTPRICE_ADMINS"] = "gp@example.com"
    try:
        return fn()
    finally:
        if keep is None:
            os.environ.pop("RIGHTPRICE_ADMINS", None)
        else:
            os.environ["RIGHTPRICE_ADMINS"] = keep


def run(c, check, server, ready_costs):
    import pandas as pd
    import masters
    from rules import common, fabric_detail, rightcost, supplier
    k = "P2:"

    # ---------------------------------------------------------------- the spec sheet's GSM (row 12)
    ex = c.post("/api/cost", json=dict(masters.EXAMPLE_ROW)).json()
    gsm = ex["gsm"] if "gsm" in ex else masters.cost(dict(masters.EXAMPLE_ROW), common.get_masters())["gsm"]
    warn = c.post("/api/cost", json=dict(masters.EXAMPLE_ROW, **{fabric_detail.SPEC_GSM: 130})).json()["gsm_check"]
    near = c.post("/api/cost", json=dict(masters.EXAMPLE_ROW, **{fabric_detail.SPEC_GSM: round(gsm * 1.04, 1)})).json()["gsm_check"]
    bad = {v: c.post("/api/cost", json=dict(masters.EXAMPLE_ROW, **{fabric_detail.SPEC_GSM: v})).status_code for v in ("nan", "inf", "-5", "0", "heavy")}
    bad_add = c.post("/api/list/add", json=dict(masters.EXAMPLE_ROW, **{fabric_detail.SPEC_GSM: "nan"})).status_code
    check(f"{k} Create cost: the GSM on the spec sheet beside the worked-out GSM, the gap in per cent, a warning past 5% either way "
          "(130 typed against the example's worked-out weight); none without a spec; NaN, infinity, zero, below zero and words refused, "
          "on Create cost and on Add to list",
          ex.get("gsm_check") is None and warn["spec"] == 130 and abs(warn["gap_pct"] - (warn["gsm"] / 130 - 1) * 100) < 1e-9
          and abs(warn["gsm"] - gsm) < 1e-9 and warn["warn"] is (abs(warn["gap_pct"]) > 5) and warn["warn"] and "Check the EPI, PPI" in warn["words"]
          and near["warn"] is False and abs(near["gap_pct"]) < 5 and set(bad.values()) == {400} and bad_add == 400,
          json.dumps([warn, near, bad, bad_add])[:400])
    g = fabric_detail.gsm_check
    check(f"{k} the 5% line exactly: 105 and 95 against a spec of 100 warn not, 105.01 and 94.99 do",
          not g(100, 105)["warn"] and not g(100, 95)["warn"] and g(100, 105.01)["warn"] and g(100, 94.99)["warn"] and g(None, 100) is None)

    # ---------------------------------------------------------------- made-up quotes: two mills, the same code, one quoted twice
    ka_old = _add(c, Supplier=MILL_A, **{"Quoted price (Rs/m)": 230})
    ka = _add(c, Supplier=MILL_A, **{"Quoted price (Rs/m)": 220, fabric_detail.SPEC_GSM: 130})
    kb = _add(c, Supplier=MILL_B, **{"Quoted price (Rs/m)": 205, "Description": "=1+2 made up"})
    d = ready_costs(c, until=lambda d: all(any(rightcost.key_of(r) == x and r.get("should") is not None for r in d["rows"]) for x in (ka, kb)))
    rows = {rightcost.key_of(r): r for r in d["rows"]}
    ref = masters.cost(dict(masters.EXAMPLE_ROW), common.get_masters())

    # ---------------------------------------------------------------- cost lines (row 7)
    ln = c.get("/api/costs/lines", params={"key": ka}).json()
    flat = [x for b in ln["lines"] for x in b["lines"]]
    check(f"{k} a fabric's cost lines: the eight cost groups, each line with how it is worked out, adding up (lines to groups, groups to "
          "the should-cost Right cost lists, which is the engine's own costing of the example), shares to 100%",
          ln["agrees"] and [b["name"] for b in ln["lines"]] == [b["name"] for b in ref["buckets"]]
          and abs(sum(x["amount"] for x in flat) - ln["total"]) < 1e-6 and abs(round(ln["total"], 2) - rows[ka]["should"]) < 0.005
          and abs(ln["total"] - ref["total_per_m"]) < 1e-6
          and all(abs(sum(x["amount"] for x in b["lines"]) - b["amount"]) < 0.0051 * max(1, b["at_zero"] + 1) for b in ln["lines"])
          and abs(sum(b["share"] for b in ln["lines"]) - 100) < 1e-6 and all(x["basis"] for x in flat),
          json.dumps({"total": ln.get("total"), "should": rows[ka]["should"], "ref": ref["total_per_m"]}))
    check(f"{k} under the lines: the price a kilo, the GSM beside the spec typed (130: a warning), the yarn a metre warp + weft = total",
          abs(ln["per_kg"] - ref["per_kg"]) < 1e-6 and abs(ln["gsm"] - ref["gsm"]) < 1e-6 and ln["gsm_check"]["spec"] == 130 and ln["gsm_check"]["warn"]
          and abs(ln["yarn_kg"] - (ref["warp_kg"] + ref["weft_kg"])) < 1e-9 and ln["gsm_check"]["source"] == "typed",
          json.dumps({x: ln.get(x) for x in ("per_kg", "gsm", "gsm_check", "yarn_kg")})[:300])
    lb = c.get("/api/costs/lines", params={"key": kb}).json()
    gone = c.get("/api/costs/lines", params={"key": "Fabric list|0"})
    check(f"{k} no spec typed and none in the PLM: no GSM check; a fabric not in Right cost: 404 in words",
          (lb["gsm_check"] is None or lb["gsm_check"]["source"] == "plm") and gone.status_code == 404, str(lb.get("gsm_check")))

    # ---------------------------------------------------------------- every mill's quote side by side (row 8)
    q = c.get("/api/costs/quotes", params={"key": ka}).json()
    mine = [x for x in q["quotes"] if x["code"] == CODE]
    by_mill = {x["mill"]: x for x in mine}
    sure = [x for x in q["quotes"] if x["counts"] and x["price"] is not None]      # the quotes that count (the walk-away's rule)
    check(f"{k} quotes side by side: each mill's latest quote for the code once (the first quote of {MILL_A} left out for its later one), each "
          "with its should-cost and gap as Right cost lists them; the lowest only among the quotes that count (sure and recent: the "
          "walk-away's rule, walkaway.rival_test); this fabric marked",
          set(by_mill) >= {MILL_A, MILL_B} and len([x for x in mine if x["mill"] == MILL_A]) == 1 and by_mill[MILL_A]["key"] == ka
          and ka_old not in {x["key"] for x in q["quotes"]} and by_mill[MILL_A]["this"] and not by_mill[MILL_B]["this"]
          and all(x["should"] == rows[x["key"]]["should"] and x["gap"] == rows[x["key"]]["gap"] and x["price"] == rows[x["key"]]["price"]
                  for x in q["quotes"] if rows.get(x["key"]) and x["should"] is not None)
          # part P1 (4 Dec 2026): a lowest only among two or more quotes that count (one alone is the lowest of nothing)
          and (q["lowest"] is None if len(sure) < 2 else q["lowest"]["price"] == min(x["price"] for x in sure))
          and sum(1 for x in q["quotes"] if x["lowest"]) == (1 if len(sure) >= 2 else 0) and all(x["counts"] and x["sure"] for x in q["quotes"] if x["lowest"]),
          json.dumps([{y: x.get(y) for y in ("mill", "code", "price", "sure", "lowest", "should")} for x in q["quotes"]])[:500])
    check(f"{k} each quote that counts says by how much it is above the lowest (Rs a metre); any other is not set against it, and says why",
          all(x["above_lowest"] == (None if x["lowest"] or x["price"] is None or not q["lowest"] or not x["counts"] else round(x["price"] - q["lowest"]["price"], 2))
              and (x["counts"] or (x["not_compared"] or "").startswith("Not compared: ")) for x in q["quotes"]))
    side_by_side_checks(check, k)

    # ---------------------------------------------------------------- cost-group columns (row 10)
    gr = c.get("/api/costs/groups").json()
    fl = [r for r in d["rows"] if r["source"] == "Fabric list" and r.get("should") is not None and r.get("band") != fabric_detail.NOT_RELIABLE]
    off = [key for key, vals in gr["rows"].items() if rows.get(key) and abs(sum(v or 0 for v in vals) - rows[key]["should"]) > 0.05]
    check(f"{k} the list's cost-group columns: the eight groups, a row for every costed quote, the groups adding up to its should-cost",
          len(gr["groups"]) == 8 and {rightcost.key_of(r) for r in fl} <= set(gr["rows"]) and not off
          and [round(b["amount"], 2) for b in ref["buckets"]] == gr["rows"][ka], str(off[:3]))

    # ---------------------------------------------------------------- Download Excel: Cost lines and Rate card (row 11)
    import openpyxl
    dl = c.post("/api/costs/download", json={"keys": [ka, kb]}).content
    book = pd.read_excel(io.BytesIO(dl), sheet_name=None)
    wb = openpyxl.load_workbook(io.BytesIO(dl))
    formulas = [cell.coordinate for ws in wb.worksheets for row in ws.iter_rows() for cell in row if cell.data_type == "f"]
    cl = book.get("Cost lines", pd.DataFrame())
    per = cl.groupby("Fabric code")["Rs/m"].sum() if len(cl) else {}
    rc = book.get("Rate card", pd.DataFrame())
    check(f"{k} Download Excel: the rows first, then Cost lines (each fabric's lines adding to its should-cost to the paisa or so) and Rate card "
          "(every rate used, how many fabrics use it); a text starting with = is kept as text, never a formula",
          list(book)[:3] == ["Right cost", "Cost lines", "Rate card"] and len(book["Right cost"]) == 2 and len(cl) and abs(per[CODE] / 2 - ref["total_per_m"]) < 0.06
          and len(rc) and rc["Fabrics using it"].max() == 2 and not formulas and "=1+2 made up" in set(book["Right cost"]["Description"].astype(str)),
          str(list(book)) + str(formulas[:3]))

    # the review of 3394deb: the Cost lines sheet costs again no more than LINES_CAP fabrics in LINES_BUDGET seconds (1,000 took
    # 6 to 10 s), and Notes says how many it covers; a download of every purchase answers quickly
    import time
    keep = (fabric_detail.LINES_BUDGET, fabric_detail.LINES_CHUNK)
    try:
        fabric_detail.LINES_BUDGET, fabric_detail.LINES_CHUNK = 0.0, 1          # the budget spent after the first fabric
        short = pd.read_excel(io.BytesIO(c.post("/api/costs/download", json={"keys": [ka, kb]}).content), sheet_name=None)
    finally:
        fabric_detail.LINES_BUDGET, fabric_detail.LINES_CHUNK = keep
    t = time.monotonic()
    every = c.post("/api/costs/download", json={"source": "Purchase orders"})
    took = time.monotonic() - t
    said = " ".join(short["Notes"]["About this file"].astype(str))
    check(f"{k} Download Excel's Cost lines stop at the time allowed ({fabric_detail.LINES_BUDGET:g} s of costing, at most "
          f"{fabric_detail.LINES_CAP} fabrics) and Notes says how many they cover; every purchase downloads in under 15 s",
          set(short["Cost lines"]["Fabric code"]) == {CODE} and len(short["Cost lines"]) * 2 == len(cl) and "first 1 of the 2" in said
          and fabric_detail.LINES_CAP <= 200 and every.status_code == 200 and took < 15, f"{said[-200:]!r} {took:.1f} s")
    tpl = c.get("/api/calculator/template")
    tpl_cols = [str(x) for x in pd.read_excel(io.BytesIO(tpl.content), sheet_name="Fabrics").columns] if tpl.status_code == 200 else []
    check(f"{k} the spec GSM is typed on Create cost only: the upload template has no such column, and fabric_detail's note says no "
          "column it has not", tpl.status_code == 200 and fabric_detail.SPEC_GSM not in tpl_cols
          and "upload template's column" not in (fabric_detail.__doc__ or "") and "The upload template has no such column" in (fabric_detail.__doc__ or ""),
          str(tpl_cols[:12]))

    # ---------------------------------------------------------------- each mill against its own band (row 9)
    made = [{"metres": 100, "price": 110.0, "should": 100.0, "range": [-5.0, 5.0], "band": "Push", "trust": {"level": "firm"}},
            {"metres": 300, "price": 100.0, "should": 100.0, "range": [0.0, 10.0], "band": "In range", "trust": {"level": "firm"}},
            {"metres": 500, "price": 999.0, "should": 100.0, "range": [50.0, 60.0], "band": "Push", "route_note": "made up conflict"}]
    b = supplier._bought_line(made)
    check(f"{k} a mill's band: the range of the same costed purchases its gap is over (a data conflict left out), each at the same "
          "should-cost here: (-5 x 100 + 0 x 300) / 400 = -1.25 to (5 x 100 + 10 x 300) / 400 = 8.75; its gap 2.5% is inside",
          b["band_lo"] == round(-1.25, 1) and b["band_hi"] == round(8.75, 1) and b["gap"] == 2.5 and b["against"] == "inside", json.dumps(b))
    # the review of 3394deb: the band over exactly the rows of the gap, weighted as the gap is (the rupees of should-cost +
    # freight x metres); a row with no range yet: no band, said so (never a band over fewer rows than the gap)
    vw = [{"metres": 100, "price": 330.0, "should": 290.0, "freight": 10.0, "range": [0.0, 20.0], "band": "Push", "trust": {"level": "firm"}},
          {"metres": 100, "price": 100.0, "should": 100.0, "freight": 0.0, "range": [-10.0, 0.0], "band": "In range", "trust": {"level": "firm"}}]
    bv = supplier._bought_line(vw)
    # gap: (330 + 100) / (300 + 100) - 1 = 7.5%; band: (300 x 0 + 100 x -10) / 400 = -2.5 to (300 x 20 + 100 x 0) / 400 = 15
    pend = supplier._bought_line([vw[0], dict(vw[1], range=None, band="Working it out")])
    check(f"{k} a mill's band is weighted as its gap is (by the rupees of should-cost + freight on the metres, not the metres alone): "
          "gap 7.5%, band -2.5 to 15 (by metres it would be -5 to 10); a costed row with no range yet: no band, and it says the band is "
          "still being worked out, with no place against it",
          bv["gap"] == 7.5 and bv["band_lo"] == -2.5 and bv["band_hi"] == 15.0 and bv["against"] == "inside" and bv["band_note"] is None
          and pend["band_lo"] is None and pend["against"] is None and pend["gap"] is not None and "still being worked out" in (pend["band_note"] or ""),
          json.dumps([bv, pend])[:400])
    b2 = supplier._bought_line([dict(made[0], price=120.0)])
    check(f"{k} a gap past the top of the band is above it; below the bottom, below", b2["against"] == "above" and b2["band_hi"] == 5.0
          and supplier._bought_line([dict(made[0], price=90.0)])["against"] == "below", json.dumps(b2))
    sup = c.get("/api/suppliers").json()["suppliers"]
    po = [r for r in d["rows"] if r["source"] == "Purchase orders" and r.get("price") is not None]
    wrong = []
    for s in sup:
        mine_ = [r for r in po if r.get("mill") == s["key"] and r.get("metres") and r.get("price") and r.get("should") is not None
                 and not r.get("route_note") and not rightcost.blend_unsure(r)]
        w_ = [((r["should"] + (r.get("freight") or 0.0)) * r["metres"], r.get("range")) for r in mine_]
        m_ = sum(w for w, _ in w_) if mine_ and all(g for _, g in w_) and s["gap"] is not None else 0
        lo = round(sum(w * g[0] for w, g in w_) / m_, 1) if m_ else None
        hi = round(sum(w * g[1] for w, g in w_) / m_, 1) if m_ else None
        want = None if s["gap"] is None or lo is None else ("above" if s["gap"] > hi else "below" if s["gap"] < lo else "inside")
        if (s.get("band_lo"), s.get("band_hi"), s.get("against")) != (lo, hi, want):
            wrong.append((s["name"], s.get("band_lo"), s.get("band_hi"), s.get("against"), lo, hi, want))
    check(f"{k} Supplier list: every mill's band and where its gap sits, as worked out here from Right cost's own purchase rows",
          not wrong and any(s.get("against") for s in sup), str(wrong[:3]))

    # ---------------------------------------------------------------- going back to an earlier version of the rates (row 13)
    restore_checks(c, check, k)


def side_by_side_checks(check, k):
    """The quotes side by side on made-up rows (the review of 3394deb): an unsure quote below the lowest sure one is never
    "above the lowest" by a minus figure; the quote as the mill wrote it has its unit and terms; the label and how follow the
    price basis used."""
    from rules import calculator, fabric_detail, rightcost
    base = {"source": "Fabric list", "code": "P2-SIDE-01", "items_group": "P2 made-up group", "should": 180.0, "should_delivered": 186.0,
            "freight": 6.0, "metres": 1000, "band": "Push", "range": [-5.0, 5.0]}
    made = [dict(base, id="901", supplier=MILL_A, mill="p2 pinewood", price=199.0, gap=13.0, gap_pct=7.0, trust={"level": "firm", "label": "Firm", "reasons": []},
                 quote_written=410.0, terms={"per_kg": True, "gst_included": True, "gst_pct": 5, "freight_included": True}, basis="ex-mill"),
            dict(base, id="902", supplier=MILL_B, mill="p2 riverbend", price=195.0, gap=9.0, gap_pct=4.8,
                 trust={"level": "weak", "label": "Tool unsure", "reasons": ["made-up placeholder rates"]},
                 quote_written=195.0, terms={"freight_included": False}, basis="ex-mill")]
    keep_costs, keep_basis = rightcost.costs, calculator.basis
    try:
        rightcost.costs = lambda *a, **kw: {"rows": [dict(r) for r in made]}
        q = fabric_detail.quotes("Fabric list|901")
        calculator.basis = lambda: dict(keep_basis(), key=calculator.BASIS_C2FO)
        made[0]["basis"] = made[1]["basis"] = calculator.BASIS_C2FO
        q2 = fabric_detail.quotes("Fabric list|901")
    finally:
        rightcost.costs, calculator.basis = keep_costs, keep_basis
    a, b = {x["id"]: x for x in q["quotes"]}["901"], {x["id"]: x for x in q["quotes"]}["902"]
    # part P1 (4 Dec 2026, GP's decision): the one sure quote (Rs 199) is above the unsure Rs 195, so it is never called lowest
    check(f"{k} quotes side by side, made up: an unsure quote (Rs 195) below the only sure one (Rs 199) is not set against it, never "
          "\"Rs −4.00 above the lowest\", and says why; the sure one, alone and higher, is not called lowest (part P1)",
          not a["lowest"] and a["sure"] and not b["sure"] and b["above_lowest"] is None and (b["not_compared"] or "").startswith("Not compared: unsure: the tool is unsure of it")
          and "placeholder" in b["not_compared"] and a["not_compared"] is None and q["lowest"] is None, json.dumps([a, b], default=str)[:400])
    # one rule with the walk-away (walkaway.rival_test): a sure quote older than the re-quote days is never the lowest either
    stale_row = dict(made[0], id="903", supplier=MILL_B, mill="p2 riverbend", price=190.0, gap=4.0, gap_pct=2.2, added="2026-01-01", basis="ex-mill")
    try:
        rightcost.costs = lambda *a, **kw: {"rows": [dict(made[0], basis="ex-mill"), dict(stale_row)]}
        q3 = fabric_detail.quotes("Fabric list|901")
    finally:
        rightcost.costs = keep_costs
    a3, s3 = {x["id"]: x for x in q3["quotes"]}["901"], {x["id"]: x for x in q3["quotes"]}["903"]
    check(f"{k} quotes side by side, made up: a sure quote older than the re-quote days (Rs 190 of 01 Jan 26) is not the lowest and not "
          "set against it, as the walk-away leaves it out: \"Not compared: stale: ...\"; the recent Rs 199, the only one that counts, is no \"lowest\" (part P1)",
          not a3["lowest"] and not s3["lowest"] and s3["sure"] and not s3["counts"] and s3["stale"] and s3["above_lowest"] is None
          and (s3["not_compared"] or "").startswith("Not compared: stale: quoted 01 Jan 26") and "older than" in s3["not_compared"]
          and q3["lowest"] is None, json.dumps([a3, s3], default=str)[:500])
    check(f"{k} the quote as the mill wrote it carries its unit and terms (Rs 410 a kg, GST of 5% included; Rs 195 a metre, freight excluded)",
          a["written_words"] == "Rs 410 a kg, GST of 5% included, freight included" and b["written_words"] == "Rs 195 a metre, without GST, freight excluded",
          f"{a['written_words']!r} {b['written_words']!r}")
    c2 = {x["id"]: x for x in q2["quotes"]}["901"]
    check(f"{k} the quote's label and how follow the price basis used: ex-mill + freight (\"delivered\") or C2FO + freight (\"payment terms\")",
          a["price_label"] == "Quote, delivered, without GST" and "delivered (ex-mill plus freight)" in q["how"] and "C2FO" not in q["how"]
          and "C2FO" in c2["price_label"] and "payment terms" in c2["price_label"] and "payment terms (C2FO) plus freight" in q2["how"]
          and "delivered (ex-mill" not in q2["how"], json.dumps([a["price_label"], c2["price_label"], q["how"][:200], q2["how"][:200]]))


def restore_checks(c, check, k):
    import pandas as pd
    import masters
    import store
    from rules import access, common
    ex = lambda: c.post("/api/cost", json=dict(masters.EXAMPLE_ROW)).json()["total_per_m"]
    off = c.post("/api/rates/restore", json={"version_id": 1, "in_use_id": 1}, headers=GP)
    v0 = c.get("/api/rates/versions").json()
    t0 = ex()
    yr = c.get("/api/table/Yarn_Rates").json()
    i = yr["columns"].index("Rate Rs/kg")
    rows = [list(r) for r in yr["rows"]]
    for r in rows:
        if r[0] == masters.EXAMPLE_ROW["Warp yarn"]:
            r[i] = float(r[i]) + 10
    assert c.put("/api/table/Yarn_Rates", json={"columns": yr["columns"], "rows": rows, "base_version": yr["rate_version"]}, headers=GP).status_code == 200
    t1 = ex()

    def on():
        c.post("/api/users/add", json={"email": EDITOR["X-MS-CLIENT-PRINCIPAL-NAME"], "name": "Made-up rates editor", "role": "Rates editor"}, headers=GP)
        v1 = c.get("/api/rates/versions", headers=GP).json()
        n1 = v1["in_use"]["id"]
        return v1, {
            "not admin": c.post("/api/rates/restore", json={"version_id": v0["in_use"]["id"], "in_use_id": n1}, headers=EDITOR).status_code,
            "stale": c.post("/api/rates/restore", json={"version_id": v0["in_use"]["id"], "in_use_id": v0["in_use"]["id"]}, headers=GP),
            "same": c.post("/api/rates/restore", json={"version_id": n1, "in_use_id": n1}, headers=GP).status_code,
            "none": c.post("/api/rates/restore", json={"version_id": 99999999, "in_use_id": n1}, headers=GP).status_code,
            "words": c.post("/api/rates/restore", json={"version_id": "first", "in_use_id": n1}, headers=GP).status_code,
            "editor sees": c.get("/api/rates/versions", headers=EDITOR).json(),
            # GP, 17 Dec 2026 ("Every rate edit is an Admin's alone"): the Rates editor's save of a rate table is refused
            "editor edits": c.put("/api/table/Yarn_Rates", json={"columns": yr["columns"], "rows": rows, "base_version": n1}, headers=EDITOR).status_code,
            "done": c.post("/api/rates/restore", json={"version_id": v0["in_use"]["id"], "in_use_id": n1}, headers=GP).json(),
            "after": c.get("/api/rates/versions", headers=GP).json(),
            "audit": c.get("/api/admin/audit", params={"entity": "rate_version", "limit": 5}, headers=GP).json()}
    v1, r = _roles_on(on)
    # GP, 13 Dec 2026: who saved a version is shown by name (Users and roles), the address in its hover; no name, the address
    ed = EDITOR["X-MS-CLIENT-PRINCIPAL-NAME"]
    named = access.names_of([ed, ed.upper(), "AI assistant", "nobody-listed@example.com"])
    check(f"{k} who saved a version: by_name beside by on every version (the name in Users and roles, '' when none); a listed "
          "person's address gives their name, any other (the AI assistant, an address not listed) none",
          all("by_name" in v for v in [r["after"]["in_use"]] + r["after"]["earlier"]) and named == {ed: "Made-up rates editor"},
          f"{named} {r['after']['in_use']}")
    # the same for every page that says who did something (GP, 13 Dec 2026: names, not e-mails, everywhere): access.add_names
    # puts "<field>_name" beside each field, keeps the address, and names only the addresses the rows already carry
    rows = access.add_names([{"by": ed, "at": 1}, {"by": "AI assistant"}, {"by": ed.upper()}, {"by": ""}, None], "by")
    check(f"{k} add_names: each row gets by_name beside by (kept as it was): a listed person's address their name, the AI "
          "assistant, a blank or no row nothing",
          rows == [{"by": ed, "at": 1, "by_name": "Made-up rates editor"}, {"by": "AI assistant", "by_name": ""},
                   {"by": ed.upper(), "by_name": "Made-up rates editor"}, {"by": "", "by_name": ""}], str(rows))
    # the version just brought back holds v0's very rates: going back to v0 again is refused (the same rates) by the address
    # and by what the assistant's tool calls (the review of 3394deb: not on the page alone; the tool itself: assistant())
    from rules import rate_versions
    same = _roles_on(lambda: c.post("/api/rates/restore", json={"version_id": v0["in_use"]["id"], "in_use_id": r["done"]["version"]}, headers=GP))
    try:
        rate_versions.restore({"version_id": v0["in_use"]["id"], "in_use_id": r["done"]["version"]}, who="AI assistant")
        same_tool = "saved"
    except common.Refused as e:
        same_tool = str(e.detail)
    check(f"{k} a version holding the same rates as the one in use is refused (400, in words), by the address and as the assistant's tool "
          "calls it, and nothing is saved",
          same.status_code == 400 and "same rates" in same.text and "same rates" in same_tool
          and c.get("/api/rates/versions").json()["in_use"]["id"] == r["done"]["version"], same.text[:200] + same_tool[:200])
    t2 = ex()
    done, after = r["done"], r["after"]
    a = (r["audit"].get("rows") or [{}])[0]
    with store.get().tx() as cur:
        old_bytes = bytes(cur.one("SELECT workbook FROM rate_version WHERE id = %s", (v0["in_use"]["id"],))[0])
        new_bytes = bytes(cur.one("SELECT workbook FROM rate_version WHERE id = %s", (done.get("version"),))[0]) if done.get("version") else b""
    apart = masters.cost(dict(masters.EXAMPLE_ROW), pd.read_excel(io.BytesIO(old_bytes), sheet_name=None))["total_per_m"]
    check(f"{k} the rates' versions: the one in use with who saved it and when, the ones before it; roles off, going back is refused "
          "(403, in words); only an admin may (403 for another; a Rates editor may not save a rate table either, GP 17 Dec 2026), the version in use as the person saw it (a newer save since: 409), "
          "not the one in use (400), not one that is not there (404) or named in words (400)",
          off.status_code == 403 and "Turn on user roles" in off.text and v0["in_use"]["id"] >= 1 and v1["in_use"]["by"] == "gp@example.com"
          and v1["in_use"]["id"] > v0["in_use"]["id"] and v1["can_go_back"] and r["not admin"] == 403 and r["stale"].status_code == 409
          and "saved again" in r["stale"].text and r["same"] == 400 and r["none"] == 404 and r["words"] == 400
          and r["editor sees"]["in_use"]["id"] == v1["in_use"]["id"] and r["editor sees"]["can_go_back"] is False and "do:restore_rates" in access.FIXED
          and r["editor edits"] == 403 and "do:edit_rates" in access.FIXED,
          json.dumps({x: (y if isinstance(y, int) else str(getattr(y, "status_code", ""))) for x, y in r.items() if x not in ("done", "after", "audit", "editor sees")}))
    check(f"{k} going back: the earlier version's workbook, byte for byte, is the rates in use again as a new version (the one before kept); "
          "the example fabric costs again what it did then (and not what it cost on the yarn raised), as costed apart on that version",
          done.get("done") and done["copy_of"] == v0["in_use"]["id"] and done["was"] == v1["in_use"]["id"] and after["in_use"]["id"] == done["version"]
          and new_bytes == old_bytes and abs(t2 - t0) < 1e-9 and abs(t1 - t0) > 0.5 and abs(t2 - apart) < 1e-9
          and any(e["id"] == v1["in_use"]["id"] for e in after["earlier"]) and f"Gone back to version {v0['in_use']['id']}" in after["in_use"]["reason"]
          and next(e for e in after["earlier"] if e["id"] == v0["in_use"]["id"])["same_as_in_use"],
          json.dumps({"done": done, "t": [t0, t1, t2, apart]})[:400])
    check(f"{k} going back is in the change record, in the same change: who, what was in use and which version came back",
          a.get("entity") == "rate_version" and a.get("entity_id") == str(done.get("version")) and a.get("who") == "gp@example.com"
          and (a.get("before") or {}).get("version") == v1["in_use"]["id"] and (a.get("after") or {}).get("copy_of") == v0["in_use"]["id"],
          json.dumps(a)[:300])
    common._cache.pop("#rates", None)
    older_checks(c, check, k)


def older_checks(c, check, k):
    """Going back to a version older than the code (one without the sheet Fibre_Factors, as before blends): the version made is
    the one brought up to date, said in the answer and the change record, and no read afterwards saves another version (the
    review of 3394deb: the rates' next read brought it up to date and saved a version itself, with no record, during a GET)."""
    import pandas as pd
    import masters
    import store
    from rules import common
    st = store.get()
    with st.tx(write="rates") as cur:
        top = cur.one("SELECT id, workbook FROM rate_version ORDER BY id DESC LIMIT 1")
        m = pd.read_excel(io.BytesIO(bytes(top[1])), sheet_name=None)
        assert "Fibre_Factors" in m
        st._insert_rates(cur, masters.workbook({n: df for n, df in m.items() if n != "Fibre_Factors"}), "Made up for the check: a version from before blends", "gp@example.com")
        old_id = int(cur.one("SELECT max(id) FROM rate_version")[0])
        st._insert_rates(cur, bytes(top[1]), "Made up for the check: the rates in use again", "gp@example.com")
        in_use = int(cur.one("SELECT max(id) FROM rate_version")[0])
    common._cache.pop("#rates", None)
    done = _roles_on(lambda: c.post("/api/rates/restore", json={"version_id": old_id, "in_use_id": in_use}, headers=GP)).json()
    count = lambda: st._read(lambda x: x.one("SELECT count(*), max(id) FROM rate_version"))
    n0 = count()
    reads = {a: c.get(a).status_code for a in ("/api/rates/versions", "/api/table/Fibre_Factors", "/api/table/Yarn_Rates", "/api/meta", "/api/costs", "/api/suppliers")}
    reads["cost"] = c.post("/api/cost", json=dict(masters.EXAMPLE_ROW)).status_code
    n1 = count()
    with st.tx() as cur:
        kept = pd.read_excel(io.BytesIO(bytes(cur.one("SELECT workbook FROM rate_version WHERE id = %s", (done.get("version"),))[0])), sheet_name=None)
    left = masters.up_to_date(kept)[0]
    audit = _roles_on(lambda: c.get("/api/admin/audit", params={"entity": "rate_version", "limit": 1}, headers=GP).json()).get("rows") or [{}]
    back = _roles_on(lambda: c.post("/api/rates/restore", json={"version_id": in_use, "in_use_id": done.get("version")}, headers=GP))
    check(f"{k} going back to a version older than the code: the version made is the one brought up to date (Fibre_Factors added), said in "
          "the answer and the change record; reading the rates afterwards (versions, tables, Create cost, Right cost, Suppliers) saves no "
          "version, and going back again is not refused as stale",
          done.get("version") == in_use + 1 and done.get("brought_up_to_date") and "Fibre_Factors" in kept and not left
          and "brought up to date" in done.get("reason", "") and n0 == n1 and n1[1] == done["version"] and set(reads.values()) == {200}
          and (audit[0].get("after") or {}).get("brought_up_to_date") == done["brought_up_to_date"] and back.status_code == 200,
          json.dumps({"done": done, "counts": [list(n0), list(n1)], "reads": reads, "back": back.status_code})[:500])
    common._cache.pop("#rates", None)


def assistant(call, web, check, tag):
    """The assistant's P2 tools beside their routes (check_server.py's assistant part calls this with its helpers)."""
    lst = web("GET", "/api/costs", params={"source": "Fabric list"}).json()["rows"]
    key = next((f"Fabric list|{r['id']}" for r in lst if r.get("should") is not None), None)
    if key:
        lines_m, lines_w = call("fabric_cost_lines", key=key), web("GET", "/api/costs/lines", params={"key": key}).json()
        q_m, q_w = call("fabric_quotes_side_by_side", key=key), web("GET", "/api/costs/quotes", params={"key": key}).json()
        check(tag + "fabric_cost_lines and fabric_quotes_side_by_side answer as the fabric page's addresses do",
              json.dumps(lines_m, sort_keys=True) == json.dumps(lines_w, sort_keys=True) and json.dumps(q_m, sort_keys=True) == json.dumps(q_w, sort_keys=True),
              str(lines_m)[:200])
    v = call("rate_versions")
    earlier = next((e["id"] for e in v.get("earlier") or [] if not e.get("same_as_in_use")), None)       # the same rates: refused
    no = call("go_back_to_rate_version", version_id=earlier or 1, in_use_id=(v.get("in_use") or {}).get("id") or 1)
    yes = call("go_back_to_rate_version", version_id=earlier or 1, in_use_id=(v.get("in_use") or {}).get("id") or 1, confirm="GO BACK")
    back = call("rate_versions")
    twin = next((e["id"] for e in back.get("earlier") or [] if e.get("same_as_in_use")), None)
    if twin:
        again = call("go_back_to_rate_version", version_id=twin, in_use_id=back["in_use"]["id"], confirm="GO BACK")
        check(tag + "go_back_to_rate_version refuses a version holding the same rates as the one in use, and saves nothing",
              "same rates" in json.dumps(again) and call("rate_versions")["in_use"]["id"] == back["in_use"]["id"], json.dumps(again)[:300])
    check(tag + "rate_versions lists the versions as the Prices pages do; go_back_to_rate_version refuses without the person's yes "
                "(confirm=\"GO BACK\") and then goes back, recorded as the AI assistant",
          earlier and "GO BACK" in str(no.get("error")) and yes.get("copy_of") == earlier and back["in_use"]["id"] == yes.get("version")
          and back["in_use"]["by"] == "AI assistant" and yes.get("recorded_as") == "AI assistant",
          json.dumps([no, yes])[:300])
