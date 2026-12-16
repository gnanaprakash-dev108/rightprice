"""Part F2's server checks (GP, 3 Dec 2026): the Calculator, the Negotiation desk, Plan purchases, and the mill price
sheet additions (column mapping templates, the mill's rate card, the price basis and C2FO, construction unclear, the sheet's
notes on the desk). Kept in a module of their own (the merge-safety rule of 3 Dec 2026): check_server.py calls run() with one
line, in its part "calculator", passing itself for what the checks share (the made-up data, the costs ready, the masters)."""
import io
import json
import os

masters = made_up = rules_common = _ready_costs = HERE = None


def run(cs, c, check):
    """Every F2 check, on the test client c, reported through check (check_server.py's)."""
    global masters, made_up, rules_common, _ready_costs, HERE
    masters, made_up, rules_common, _ready_costs, HERE = cs.masters, cs.made_up, cs.rules_common, cs._ready_costs, cs.HERE
    first(c, check)
    additions(c, check)
    __import__("checks.calculator_v2_checks").calculator_v2_checks.run(cs, c, check)          # stage two: iFactory v2 (checks/calculator_v2_checks.py)


def _calc_book(rows, columns=None):
    import pandas as pd
    buf = io.BytesIO()
    pd.DataFrame(rows, columns=columns).to_excel(buf, index=False)
    return buf.getvalue()


def _download_cells(data):
    """{values: every text cell of an .xlsx, formulas: every cell Excel would run} (openpyxl reads a formula as its text, type f)."""
    from openpyxl import load_workbook
    wb = load_workbook(io.BytesIO(data))
    vals, fx = [], []
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for cell in row:
                if isinstance(cell.value, str):
                    vals.append(cell.value)
                if cell.data_type == "f":
                    fx.append(cell.value)
    return {"values": vals, "formulas": fx}


def first(c, check):
    """Part F2 (GP, 3 Dec 2026), on the made-up purchases stage 2 loaded and the freight lanes the brain's checks set: Right cost
    as the Calculator (a quote sheet checked, then kept with its terms; each row costed by the brain, put on GP's terms and
    given its lane's freight and its Items group; the tiles, Negotiate first, mills, what-if, the fixed Excel files; a mill's
    own layout read through a column mapping and remembered), the Negotiation desk (one row per Items group and mill, each
    change kept; drafts in GP's voice; Agreed by an admin only, into Plan purchases), and Clear (admin only). Property checks:
    a code the brain holds has the brain's should-cost to the paisa; a not-reliable code's should-cost is nowhere."""
    import pandas as pd
    import store
    import data_calculator as dc
    from rules import access, brain, calculator, desk, fabric_list, mills
    st = store.get()
    k = f"[{st.kind}] Part F2, the Calculator:"
    gp_h = {"X-MS-CLIENT-PRINCIPAL-NAME": "gp@example.com"}
    d = _ready_costs(c)
    po = {r["code"]: r for r in d["rows"] if r["source"] == "Purchase orders"}
    good = sorted([r for r in po.values() if r["should"] is not None and not r.get("route_note")], key=lambda r: r["code"])
    unrel = sorted([r for r in po.values() if r.get("route_note")], key=lambda r: r["code"])
    check(f"{k} the made-up purchases give a code the brain holds a should-cost of and one it holds as not reliable", good and unrel,
          f"{len(good)} good, {len(unrel)} not reliable")
    if not (good and unrel):
        return
    held_code, nr_code = good[0]["code"], unrel[0]["code"]
    _, held_codes, held_costs = brain.held()
    hidden = (held_costs.get((held_codes.get(nr_code) or {}).get("basis")) or {}).get("shown") or {}
    hidden_should = hidden.get("should")
    lanes = [x for x in c.get("/api/freight-rates").json()["lanes"] if x.get("rate")]
    lane = lanes[0] if lanes else None
    mill = next((x for x in made_up.MILLS if lane and x.split()[0] == lane.get("supplier_code")), made_up.MILLS[0])
    plant = lane["plant"] if lane else "F006"
    rows_before = len([r for r in d["rows"] if r["source"] == "Fabric list"])
    base = dict(masters.EXAMPLE_ROW, **{"Supplier": mill, "Receiving plant": plant})
    q_held = round(good[0]["should"] * 1.3 + 7, 2)
    sheet = [dict(base, **{"Fabric code": held_code, "Quoted price (Rs/m)": q_held, "Order quantity (m)": 4000}),
             dict(base, **{"Fabric code": nr_code, "Quoted price (Rs/m)": 333.33, "Order quantity (m)": 2000}),
             dict(base, **{"Fabric code": "MUF2NEW1", "Quoted price (Rs/m)": 150, "Order quantity (m)": 1000, "Receiving plant": "ZZ99"}),
             dict(base, **{"Fabric code": "MUF2BAD1", "EPI": None, "PPI": None, "Quoted price (Rs/m)": 120})]
    data = _calc_book(sheet)
    terms = {"mill": mill, "gst_included": "true", "gst_pct": "5", "freight_included": "true"}
    ck = c.post("/api/calculator/check", files={"file": ("f2_quotes.xlsx", data)}, data=terms).json()
    by_ck = {r["code"]: r for r in ck.get("rows", [])}
    now_n = len([r for r in _ready_costs(c)["rows"] if r["source"] == "Fabric list"])
    check(f"{k} Check the file keeps nothing: each row with what becomes of it (kept, left out with why), the counts, the terms and the file's fingerprint",
          ck.get("kind") == "RightPrice template" and ck["counts"]["kept"] >= 3 and len(ck.get("sha256") or "") == 64 and ck["can_keep"]
          and by_ck.get(held_code, {}).get("status") == "kept" and by_ck.get("MUF2BAD1", {}).get("status") in ("left out", "not costed")
          and by_ck["MUF2BAD1"]["messages"] and "GST" in ck["terms_words"] and now_n == rows_before, str(ck)[:600])
    wrong = c.post("/api/calculator/upload", files={"file": ("f2_quotes.xlsx", data)}, data=dict(terms, sha256="0" * 64))
    # GP, 12 Dec 2026: part I9: the address adds only the complete, costed lines (checks/per_person_checks.py); these
    # rows are kept the way every row was kept before part I (calculator.accept, every row: the not-reliable code and the
    # row with no EPI and PPI too, as rows from before are on the site), so the checks of such rows stay as they were
    up = calculator.accept("f2_quotes.xlsx", data, dict(terms, sha256=ck["sha256"]), who="AI assistant", owner="")
    uid = up.get("upload_id")
    check(f"{k} a file other than the one checked is refused (409); the checked one is kept with its rows", wrong.status_code == 409
          and up.get("added", 0) >= 3 and uid is not None, str(up)[:300])
    d = _ready_costs(c, until=lambda d_: any(r.get("upload_id") == uid for r in d_["rows"]))
    fl = [r for r in d["rows"] if r["source"] == "Fabric list"]
    mine = {r["code"]: r for r in fl if r.get("upload_id") == uid}
    h, n, nw = mine.get(held_code) or {}, mine.get(nr_code) or {}, mine.get("MUF2NEW1") or {}
    check(f"{k} a code the brain holds is costed as its purchase is: the same should-cost to the paisa, its Fab group as its Items group",
          h.get("costed_on") == "brain" and h.get("should") is not None and abs(h["should"] - good[0]["should"]) < 0.006
          and h.get("items_group") == good[0].get("fab_group"), str({x: h.get(x) for x in ("costed_on", "should", "items_group")}) + f" vs {good[0]['should']} {good[0].get('fab_group')}")
    def _differs(a, b):
        return (a is None) != (b is None) or (a is not None and abs(a - b) > 0.006)
    prop = [(r["code"], r["should"], po[r["code"]]["should"]) for r in fl if r.get("costed_on") == "brain" and r["code"] in po
            and _differs(r["should"], po[r["code"]]["should"])]
    check(f"{k} (property) every Calculator row of a code the brain holds has the brain's should-cost: no second costing path", not prop, str(prop[:4]))
    gst_q = round(q_held / 1.05, 2)
    check(f"{k} the quote is put on GP's terms (delivered, freight in, GST out): 5% GST taken out, the lane's freight added to should-cost, the gap "
          "against should-cost delivered, the metres times the gap at stake",
          h.get("quote_written") == q_held and abs((h.get("price") or 0) - gst_q) < 0.011 and h.get("freight_set") is (lane is not None)
          and abs(h["should_delivered"] - round(h["should"] + h["freight"], 2)) < 0.011 and abs(h["gap"] - round(h["price"] - h["should_delivered"], 2)) < 0.011
          and h.get("metres") == 4000 and abs((h.get("excess") or 0) - round(h["gap"] * 4000, 2)) < 1 and any("GST" in x for x in h.get("calc_notes") or []),
          str({x: h.get(x) for x in ("quote_written", "price", "freight", "freight_set", "should_delivered", "gap", "metres", "excess", "calc_notes")}))
    check(f"{k} a lane with no freight rate says \"Freight not set: the difference includes freight\"; a code the brain does not hold is costed on "
          "today's rates and given an Items group",
          nw.get("costed_on") == "today" and nw.get("should") is not None and nw.get("freight_set") is False
          and any("Freight not set: the difference includes freight" in x for x in nw.get("calc_notes") or []) and nw.get("items_group"),
          str({x: nw.get(x) for x in ("costed_on", "should", "freight_set", "calc_notes", "items_group")}))
    check(f"{k} (property) a not-reliable code has no should-cost, freight, gap, Rs at stake or verdict in the table: it says why",
          n.get("band") == calculator.NOT_RELIABLE and all(n.get(x) is None for x in ("should", "gap", "gap_pct", "excess", "should_delivered", "buckets"))
          and "Not reliable" in str(n.get("route_note")) and all(r.get("should") is None for r in fl if r.get("band") == calculator.NOT_RELIABLE),
          str({x: n.get(x) for x in ("band", "should", "gap", "excess")}))
    again = c.post("/api/calculator/check", files={"file": ("f2_again.xlsx", data)}, data=terms).json()
    check(f"{k} the same quotes checked again are said to be in Right cost already (nothing added twice)",
          again["counts"]["kept"] == 0 and again["counts"]["already"] >= 3, str(again["counts"]))
    # the page: uploads with terms, tiles, Negotiate first, mills
    v = c.get("/api/calculator").json()
    u = next((x for x in v["uploads"] if x["id"] == uid), {})
    nf = [next(r for r in fl if f"Fabric list|{r['id']}" == key_) for key_ in v["negotiate_first"] if any(f"Fabric list|{r['id']}" == key_ for r in fl)]
    check(f"{k} the page: the upload kept with its terms, who and when; tiles; Negotiate first by Rs gap times metres, biggest first; each mill",
          u.get("gst_included") is True and u.get("gst_pct") == 5 and u.get("mill") == mill and u.get("rows_now", 0) >= 3 and u.get("has_file")
          and v["kpis"]["rows"] == len(fl) and v["kpis"]["not_reliable"] >= 1 and all((a["excess"] or 0) >= (b["excess"] or 0) for a, b in zip(nf, nf[1:]))
          and all((r["excess"] or 0) > 0 for r in nf) and any(b["rows"] >= 3 for b in v["mills"]), str(v["kpis"]) + str(u)[:300])
    got = c.get(f"/api/calculator/uploads/{uid}/file")
    tpl = pd.read_excel(io.BytesIO(c.get("/api/calculator/template").content), sheet_name="Fabrics")
    check(f"{k} the file kept is given back as uploaded; the template asks for the metres and the receiving plant",
          got.status_code == 200 and got.content == data and "Order quantity (m)" in tpl.columns and "Receiving plant" in tpl.columns)
    # the Excel files, fixed formats
    xl = {}
    for kind in ("range", "negotiate", "mills", "whatif", "desk"):
        r_ = c.post("/api/calculator/download", json={"kind": kind, "yarn_pct": 10})
        xl[kind] = pd.read_excel(io.BytesIO(r_.content)) if r_.status_code == 200 and r_.content[:2] == b"PK" else None
    rg = xl["range"]
    row_nr = rg[rg["Fabric code"] == nr_code] if rg is not None else None
    row_h = rg[rg["Fabric code"] == held_code] if rg is not None else None
    check(f"{k} five Excel files in fixed formats (range with the cost break-up, Negotiate first, mills, what-if, the desk); in the range a "
          "not-reliable code has its quote and no figure",
          all(x is not None for x in xl.values()) and list(rg.columns) == [hd for _, hd in calculator.RANGE_COLS]
          and len(row_nr) >= 1 and row_nr["Should-cost ex-mill Rs/m"].isna().all() and row_nr["Gap Rs/m"].isna().all() and row_nr["Yarn Rs/m"].isna().all()
          and len(row_h) >= 1 and abs(float(row_h["Should-cost ex-mill Rs/m"].iloc[0]) - h["should"]) < 0.006
          and c.post("/api/calculator/download", json={"kind": "nonsense"}).status_code == 400, str({k_: None if x is None else list(x.columns)[:3] for k_, x in xl.items()}))
    # the iFactory blueprint's one workbook: Range, Cost lines, Quotes, Rate card; a held row's cost lines add up to its should-cost
    r_ = c.post("/api/calculator/download", json={"kind": "workbook"})
    wb = pd.read_excel(io.BytesIO(r_.content), sheet_name=None) if r_.status_code == 200 and r_.content[:2] == b"PK" else {}
    cl = wb.get("Cost lines")
    held_lines = cl[cl["Fabric code"] == held_code] if cl is not None else None
    check(f"{k} one workbook (the blueprint's): sheets Range, Cost lines, Quotes, Rate card; a code's cost lines add up to its should-cost; "
          "a not-reliable code has no cost lines but its quote",
          list(wb) == ["Range", "Cost lines", "Quotes", "Rate card"] and list(wb["Range"].columns) == [hd for _, hd in calculator.RANGE_COLS]
          and len(held_lines) >= 1 and abs(float(held_lines["Rs/m"].sum()) / max(1, len(row_h)) - h["should"]) < 0.05
          and nr_code not in set(cl["Fabric code"]) and nr_code in set(wb["Quotes"]["Fabric code"]),
          f"{list(wb)} {None if held_lines is None else held_lines['Rs/m'].sum()} {h.get('should')}")
    # what-if
    w = c.post("/api/calculator/whatif", json={"yarn_pct": 10, "conv_pct": 5}).json()
    w0 = {x["code"]: x for x in c.post("/api/calculator/whatif", json={}).json()["rows"]}
    wh = next((x for x in w["rows"] if x["code"] == held_code), {})
    rise = c.post("/api/calculator/whatif", json={"yarn_pct": 10, "code": held_code, "price_asked": q_held + 20}).json().get("rise") or {}
    check(f"{k} what-if: yarn +10% and conversion +5% raise each should-cost; no move gives it unchanged; a not-reliable code is not in it; a move "
          "out of range refused; the rise test says how much of a rise asked the move explains",
          wh and wh["after"] > wh["now"] and abs(w0[held_code]["after"] - w0[held_code]["now"]) < 0.006 and nr_code not in {x["code"] for x in w["rows"]}
          and c.post("/api/calculator/whatif", json={"yarn_pct": 90}).status_code == 400 and rise.get("asked_rise") is not None
          and abs(rise["not_explained"] - round(rise["asked_rise"] - rise["justified"], 2)) < 0.011, str(wh) + str(rise))
    # a new price for one count (the iFactory blueprint's): every count in use priced at today's x 1.10 is the same as yarn +10%;
    # one count priced: only the rows on it move; a price more than 50% from today's refused
    ys = [x for x in c.post("/api/calculator/whatif", json={}).json().get("yarns", []) if x.get("today")]
    w10 = {x["code"]: x["after"] for x in c.post("/api/calculator/whatif", json={"yarn_pct": 10}).json()["rows"]}
    wp = {x["code"]: x["after"] for x in c.post("/api/calculator/whatif", json={"yarn_prices": {x["key"]: round(x["today"] * 1.10, 6) for x in ys}}).json()["rows"]}
    one = c.post("/api/calculator/whatif", json={"yarn_prices": {ys[0]["key"]: ys[0]["today"] * 1.2}}).json() if ys else {"rows": [], "yarns": []}
    moved_one = [x["code"] for x in one["rows"] if abs(x["change"]) > 0.004]
    check(f"{k} what-if, a new price for one count: every count at today's x 1.10 gives what yarn +10% gives (to the paisa, each row); "
          "one count priced moves only some rows and says its new price; a price 2x today's refused",
          bool(ys) and wp.keys() == w10.keys() and all(abs(wp[c_] - w10[c_]) < 0.011 for c_ in wp)
          and 0 < len(moved_one) <= len(one["rows"]) and any(x["new_price"] for x in one["yarns"])
          and c.post("/api/calculator/whatif", json={"yarn_prices": {ys[0]["key"]: ys[0]["today"] * 2}}).status_code == 400,
          f"{ys[:3]} {len(moved_one)}/{len(one['rows'])} {[(c_, wp.get(c_), w10.get(c_)) for c_ in list(w10)[:3]]}")
    # a mill's own layout: a column mapping, remembered for the mill
    lay = [["Quote of 3 Dec", None, None, None, None, None, None, None, None],
           ["Article", "Rate Rs/m", "Warp Count", "Weft Count", "Ends", "Picks", "Width cm", "Weave", "Mtrs"],
           ["MUF2MAP1", 182, 40, 40, 136, 90, 145, "2/1 RHT", 3000], ["MUF2MAP2", 260, "2/80", "2/80", 144, 100, 147, "Plain", 1500]]
    buf = io.BytesIO()
    pd.DataFrame(lay).to_excel(buf, index=False, header=False)
    lay_data, mill2 = buf.getvalue(), made_up.MILLS[3]
    m1 = c.post("/api/calculator/check", files={"file": ("own.xlsx", lay_data)}, data={"mill": mill2}).json()
    mp = dict(m1.get("guess") or {}, **{"YD/NYD": {"value": "YD"}})
    m2 = c.post("/api/calculator/check", files={"file": ("own.xlsx", lay_data)}, data={"mill": mill2, "mapping": json.dumps(mp)}).json()
    m3 = c.post("/api/calculator/upload", files={"file": ("own.xlsx", lay_data)}, data={"mill": mill2, "mapping": json.dumps(mp)}).json()
    m4 = c.post("/api/calculator/check", files={"file": ("own2.xlsx", lay_data)}, data={"mill": mill2}).json()
    m5 = c.post("/api/calculator/check", files={"file": ("own2.xlsx", lay_data)}, data={"mill": mill2, "remap": "true"}).json()
    badmap = c.post("/api/calculator/check", files={"file": ("own.xlsx", lay_data)}, data={"mill": mill2, "mapping": json.dumps({"YD/NYD": {"value": "Maybe"}})})
    check(f"{k} a sheet in neither layout asks which column is which (headings found under a title row, the tool's guess), is read through the "
          "columns chosen (no material column: 100% cotton, said), and the choice is remembered for the mill; Change the columns asks again",
          m1.get("needs_mapping") is True and "Article" in m1["headings"] and m1["guess"].get("Fab Code") == "Article" and m1["guess"].get("EPI") == "Ends"
          and m2.get("kind") == "mapped sheet" and m2["counts"]["kept"] == 2 and m2.get("mapping_words") and m3.get("added") == 2
          and m3.get("mapping_saved_for") == mill2 and m4.get("kind") == "mapped sheet" and m4["counts"]["already"] == 2
          and m5.get("needs_mapping") is True and m5.get("remembered_for") == mill2 and badmap.status_code == 400
          and any(x["mill_key"] == mills.mill_key(mill2) for x in c.get("/api/calculator").json()["mappings"]),
          str([m1.get("guess"), m2.get("counts"), m3, m4.get("kind"), m5.get("needs_mapping")])[:600])
    # the Negotiation desk
    dv = c.get("/api/desk").json()
    key_h = (h.get("items_group"), mills.mill_key(mill))
    drow = next((x for x in dv["rows"] if (x["items_group"], x["mill_key"]) == key_h), None)
    nrow = next((x for x in dv["rows"] if nr_code in x["codes_text"]), None)
    pairs = [(x["items_group"], x["mill_key"]) for x in dv["rows"]]
    check(f"{k} the Negotiation desk: one row per Items group and mill (never two), Open at Sourcing leads, with its codes and figures",
          drow is not None and drow["status"] == "Open" and drow["step"] == "Sourcing leads" and held_code in drow["codes_text"]
          and len(pairs) == len(set(pairs)) and dv["steps"] == desk.STEPS, str(dv["rows"][:2])[:500])
    if drow is None:
        return
    did = drow["id"]
    ch = lambda **b: c.post("/api/desk/change", json=dict(b, id=did), headers=gp_h)
    s1, s2, s3 = ch(step="Negotiate"), ch(status="Negotiation completed"), ch(remarks="Mill asked for 2 days")
    bad = [ch(step="Haggle").status_code, ch(status="Agreed").status_code, ch().status_code,
           c.post("/api/desk/change", json={"id": 999999, "step": "Negotiate"}).status_code]
    lg = c.get("/api/desk/log", params={"id": did}).json()["changes"]
    check(f"{k} a desk row's step, status and remarks change, each kept with who and when; a wrong step, Agreed (an admin's), nothing, or no such "
          "row refused", all(x.status_code == 200 for x in (s1, s2, s3)) and bad == [400, 403, 400, 404]
          and {x["what"] for x in lg} >= {"step", "status", "remarks", "added"} and all(x.get("at") for x in lg)
          and any(x["by_whom"] == "gp@example.com" for x in lg), str(bad) + str(lg[:3])[:300])
    # the security review of 3 Dec 2026: a change sent with the stamp of an older look is refused (409), never silently over
    # another's remarks; a remark that looks like a formula comes out of every download as text
    seen = next(x for x in c.get("/api/desk").json()["rows"] if x["id"] == did)
    mine = c.post("/api/desk/change", json={"id": did, "remarks": "Mill asked for 2 days; sampling", "stamp": seen["stamp"]}, headers=gp_h)
    stale = c.post("/api/desk/change", json={"id": did, "remarks": "an older look", "stamp": seen["stamp"]}, headers=gp_h)
    evil = '=HYPERLINK("http://example.com/x","click")'
    c.post("/api/desk/change", json={"id": did, "remarks": evil}, headers=gp_h)
    texts_ = _download_cells(c.post("/api/calculator/download", json={"kind": "desk"}).content)
    check(f"{k} a desk change sent with the stamp the page showed is kept; one sent with an older stamp is refused (409), saying who changed "
          "the row since; a remark written like a formula (=HYPERLINK(...)) comes out of the desk's Excel as text, never a formula",
          mine.status_code == 200 and stale.status_code == 409 and "since you opened it" in stale.text and evil in texts_["values"] and ("'" + evil) not in texts_["values"]
          and not texts_["formulas"], str((mine.status_code, stale.status_code, stale.text[:120], texts_["formulas"][:2])))
    c.post("/api/desk/change", json={"id": did, "remarks": "Mill asked for 2 days"}, headers=gp_h)
    dr = c.post("/api/desk/draft", json={"id": did, "to": "Ravi Kumar"}).json()
    dt_ = c.post("/api/desk/draft", json={"id": did}).json()
    ds = c.post("/api/desk/draft", json={"id": did, "formal": True}).json()
    check(f"{k} drafts in GP's voice: \"Hi <first name>,\" (or Dear team / Dear sir), the ask first with a time, the figures in a small table, "
          "\"Regards, Gnanaprakash M\"; the WhatsApp one or two lines with no sign-off",
          dr["email"].startswith("Hi Ravi,") and dt_["email"].startswith("Dear team,") and ds["email"].startswith("Dear sir,")
          and dr["email"].rstrip().endswith("Regards,\nGnanaprakash M") and "today itself" in dr["email"].split("\n\n")[1]
          and held_code in dr["email"] and "Regards" not in dr["whatsapp"] and dr["whatsapp"].count("\n") <= 1 and dr["whatsapp"].startswith("Hi Ravi,")
          and ("Plz" in dr["email"] or "Kindly" in dr["email"] or "Requesting" in dr["email"]), dr["email"][:400] + " | " + dr["whatsapp"])
    texts = [json.dumps(c.post("/api/desk/draft", json={"id": x["id"]}).json()) for x in dv["rows"]]
    nd = c.post("/api/desk/draft", json={"id": nrow["id"]}).json() if nrow else {}
    sh_txt = None if hidden_should is None else f"{hidden_should:,.2f}"
    excel_txt = "".join(x.to_csv() for x in xl.values() if x is not None)
    costs_txt = json.dumps([r for r in fl if r["code"] == nr_code])
    check(f"{k} (property) a not-reliable code's should-cost is nowhere: not in any draft, the desk, Right cost's rows or any Excel; its draft names "
          "it as left out",
          hidden_should is not None and nrow is not None and nr_code in nd.get("left_out", []) and "not reliable" in (nd.get("note") or "")
          and not any(t_ in x for x in texts + [excel_txt, costs_txt, json.dumps(dv)] for t_ in (sh_txt, f"{hidden_should:.2f}", rules_common.inr(hidden_should, 2)) if t_),
          f"{nr_code} hidden should {hidden_should}")
    # Agreed: an admin's only; refused while user roles are off; into Plan purchases
    off = c.post("/api/desk/agree", json={"id": did}, headers=gp_h)
    os.environ["RIGHTPRICE_ADMINS"] = "gp@example.com"
    try:
        not_admin = c.post("/api/desk/agree", json={"id": did}, headers={"X-MS-CLIENT-PRINCIPAL-NAME": "someone@example.com"})
        bad_price = c.post("/api/desk/agree", json={"id": did, "price": "lots"}, headers=gp_h)
        ag = c.post("/api/desk/agree", json={"id": did}, headers=gp_h).json()
        twice = c.post("/api/desk/agree", json={"id": did}, headers=gp_h)
        locked = c.post("/api/desk/change", json={"id": did, "step": "Negotiate"}, headers=gp_h)
        undo = c.post("/api/desk/agree", json={"id": did, "undo": True}, headers=gp_h).json()
        ag2 = c.post("/api/desk/agree", json={"id": did, "price": 199.5}, headers=gp_h).json()
        plan = c.get("/api/plan", headers=gp_h).json()
        pdl = c.get("/api/plan/download", headers=gp_h)
    finally:
        os.environ.pop("RIGHTPRICE_ADMINS", None)
    prow = [x for x in plan["rows"] if x["fabric_code"] == held_code and x["mill_key"] == mills.mill_key(mill)]
    check(f"{k} Agreed: refused while user roles are off and to anyone but an admin; an admin agrees (step Confirm), its codes go to Plan purchases "
          "(one row per fabric code and mill: agreed again, that row changes, with its history); an agreed row's step stays until opened again",
          off.status_code == 403 and "Turn on user roles" in off.text and not_admin.status_code == 403 and bad_price.status_code == 400
          and ag.get("agreed") and held_code in ag["planned"] and twice.status_code == 409 and locked.status_code == 409 and undo.get("agreed") is False
          and ag2.get("price") == 199.5 and len(prow) == 1 and prow[0]["price"] == 199.5 and any(x["what"] == "price" for x in prow[0]["history"])
          and pdl.content[:2] == b"PK" and "do:agree" in access.FIXED and "do:clear_uploads" in access.FIXED,
          str((off.status_code, not_admin.status_code, twice.status_code, locked.status_code)) + str(prow)[:300])
    from foundation import audit as f0_audit
    arec = [(r["action"], r["who"]) for r in f0_audit.rows(limit=50, entity="desk_row", entity_id=str(did))["rows"]]
    prec = [r["action"] for r in f0_audit.rows(limit=50, entity="plan_row", entity_id=str(prow[0]["id"]) if prow else "x")["rows"]]
    check(f"{k} the change record (part F0's audit_log) has each desk change, Agreed, opened again and Plan purchases' rows added and changed, "
          "with who, written in the same transaction", ("agreed", "gp@example.com") in arec and ("opened again", "gp@example.com") in arec
          and any(a == "changed" for a, _ in arec) and "added" in prec and "changed" in prec, f"{arec} {prec}")
    # a fabric list row from before F2 (no upload): given one at start, once
    m_ = rules_common.get_masters()
    old = fabric_list._list_row(dict(masters.EXAMPLE_ROW, **{"Fabric code": "MUF2OLD1"}), m_, mill=None, problems=[], notes=[], n=0)
    old["Upload"] = "old_sheet.xlsx · 01 Nov 10:00:00"
    with st.tx(write=dc.LIST) as cur:
        st._append(cur, [old], "before F2")
    g0 = c.get("/api/calculator").json()           # a GET writes nothing (the security review of 3 Dec 2026): not placed yet
    calculator.migrate()                           # the start's work (calculator_routes.at_start), and after the writes that add rows
    calculator.migrate()
    v1 = c.get("/api/calculator").json()
    v2 = c.get("/api/calculator").json()
    moved = [x for x in v1["uploads"] if x["kind"] == calculator.MOVED_KIND and x["label"] == old["Upload"]]
    with st.tx() as cur:
        placed_ = dc.rows(cur).get(str(old["Id"]))
    check(f"{k} a fabric list row from before F2 is given an upload (its file's name, the usual terms) and an Items group, once, at start "
          "(never by a page's GET)", not [x for x in g0["uploads"] if x["label"] == old["Upload"]] and len(moved) == 1 and placed_ is not None and placed_["upload_id"] == moved[0]["id"] and placed_["items_group"]
          and len([x for x in v2["uploads"] if x["label"] == old["Upload"]]) == 1, str(moved) + str(placed_))
    # Clear: an admin's only, refused while user roles are off; the desk keeps its rows with the figures last seen
    off_c = c.post("/api/calculator/clear", json={"upload_id": uid}, headers=gp_h)
    os.environ["RIGHTPRICE_ADMINS"] = "gp@example.com"
    try:
        na_c = c.post("/api/calculator/clear", json={"upload_id": uid}, headers={"X-MS-CLIENT-PRINCIPAL-NAME": "someone@example.com"})
        dry = c.post("/api/calculator/clear", json={"upload_id": uid, "dry_run": True}, headers=gp_h).json()
        still = c.get("/api/calculator/uploads/{}/file".format(uid), headers=gp_h).status_code
        cl = c.post("/api/calculator/clear", json={"upload_id": uid}, headers=gp_h).json()
        cl2 = c.post("/api/calculator/clear", json={"upload_id": uid}, headers=gp_h)
        bks = c.get("/api/calculator/clear/backups", headers=gp_h).json()
        bk = c.get(f"/api/calculator/clear/backups/{(cl.get('backup') or {}).get('id')}", headers=gp_h)
    finally:
        os.environ.pop("RIGHTPRICE_ADMINS", None)
    import zipfile
    from foundation import audit as f0_audit
    zf = zipfile.ZipFile(io.BytesIO(bk.content)) if bk.status_code == 200 else None
    names = zf.namelist() if zf else []
    qcsv = zf.read("quote.csv").decode("utf-8-sig") if zf and "quote.csv" in names else ""
    rec = f0_audit.rows(limit=20, entity="calc_upload", entity_id=str(uid))["rows"]
    check(f"{k} Clear (the security review): a dry run says how many uploads and rows would go and removes nothing; clearing keeps a backup "
          "first (a .zip of CSV files of every row and the upload's file, an admin's to download; refused with roles off) and writes the "
          "change record (who, what was cleared) in the same transaction",
          dry.get("dry_run") is True and dry.get("rows") == cl.get("rows") and still == 200 and (cl.get("backup") or {}).get("rows") == cl.get("rows")
          and bks.get("backups") and bks["backups"][0]["id"] == cl["backup"]["id"] and {"quote.csv", "calc_row.csv", "calc_upload.csv"} <= set(names)
          and any(n.startswith("files/") for n in names) and held_code in qcsv and c.get("/api/calculator/clear/backups").status_code == 403
          and any(r["action"] == "cleared" and r["who"] == "gp@example.com" and (r.get("before") or {}).get("rows") == cl.get("rows") for r in rec)
          and any(r["action"] == "kept" for r in rec),
          str((dry, cl.get("backup"), names, [(r["action"], r.get("before")) for r in rec]))[:600])
    d = _ready_costs(c, until=lambda d_: not any(r.get("upload_id") == uid for r in d_["rows"]))
    dv2 = c.get("/api/desk").json()
    kept_desk = next((x for x in dv2["rows"] if x["id"] == did), None)
    check(f"{k} Clear: refused while user roles are off and to anyone but an admin; an admin clears an upload, its rows go from Right cost; the "
          "Negotiation desk keeps its row with the figures last seen, and Plan purchases its rows",
          off_c.status_code == 403 and "Turn on user roles" in off_c.text and na_c.status_code == 403 and cl.get("uploads") == 1 and cl.get("rows", 0) >= 3
          and cl2.status_code == 404 and not any(r.get("upload_id") == uid for r in d["rows"]) and kept_desk is not None
          and held_code in kept_desk["codes_text"] and c.get("/api/plan").json()["count"] >= 1,
          str((off_c.status_code, na_c.status_code, cl, cl2.status_code)))
    src = open(os.path.join(HERE, "mcp_calculator.py"), encoding="utf8").read()
    check(f"{k} the admin actions have the assistant's tools (upload, clear, the desk's change and agree, Plan purchases)",
          all(f'mirrors="{r_}"' in src for r_ in ("POST /api/calculator/upload", "POST /api/calculator/clear", "POST /api/desk/change", "POST /api/desk/agree", "GET /api/plan")))


def assistant(call, web, sql, xlsx, b64, check, tag, AI):
    """The assistant's F2 tools, each beside its route (check_server.py's assistant part calls this with its helpers)."""
    import pandas as pd
    import masters as masters_
    masters = masters_
    q_x = xlsx(pd.DataFrame([dict(masters.EXAMPLE_ROW, **{"Fabric code": "AIF2001", "Supplier": "Check Mills", "Quoted price (Rs/m)": 250, "Order quantity (m)": 1000})]))
    cu_m = call("calculator_upload", file_base64=b64(q_x), file_name="f2 ai.xlsx", mill="Check Mills", gst_included=True, gst_pct=5)
    ov_m, ov_w = call("calculator_overview"), web("GET", "/api/calculator").json()
    dk_m, dk_w = call("negotiation_desk"), web("GET", "/api/desk").json()
    d_f2 = next((r for r in dk_w["rows"] if "AIF2001" in r["codes_text"]), None)
    ch_m = call("desk_change", id=d_f2["id"], step="Negotiate", remarks="asked for the break-up") if d_f2 else {}
    ag_m = call("desk_agree", id=d_f2["id"], price=240) if d_f2 else {}
    pl_m, pl_w = call("plan_purchases"), web("GET", "/api/plan").json()
    v2_assistant(call, web, sql, check, tag, AI)
    up_by = sql("SELECT uploaded_by, gst_included FROM calc_upload WHERE label LIKE %s", ("f2 ai.xlsx%",))
    cl_no = call("calculator_clear", upload_id=cu_m.get("upload_id") or 0)
    cl_m = call("calculator_clear", upload_id=cu_m.get("upload_id") or 0, confirm="CLEAR")
    lg_f2 = web("GET", "/api/desk/log", params={"id": d_f2["id"]}).json()["changes"] if d_f2 else []
    check(tag + "Part F2: calculator_upload keeps a sheet as Upload quotes does (its terms too), calculator_overview, negotiation_desk and "
                "plan_purchases give what the pages give, desk_change and desk_agree change the desk and Plan purchases, calculator_clear "
                "clears only with confirm=\"CLEAR\"; every change recorded as \"AI assistant\"",
          cu_m.get("added") == 1 and cu_m.get("recorded_as") == AI and [u["id"] for u in ov_m["uploads"]] == [u["id"] for u in ov_w["uploads"]]
          and [r["id"] for r in dk_m["rows"]] == [r["id"] for r in dk_w["rows"]] and d_f2 is not None and ch_m.get("changed") == 2
          and ag_m.get("agreed") and "AIF2001" in ag_m.get("planned", []) and pl_m["count"] == pl_w["count"] >= 1
          and "error" in cl_no and cl_m.get("uploads") == 1 and all(x["by_whom"] == AI for x in lg_f2 if x["what"] != "added")
          and up_by and up_by[0][0] == AI and up_by[0][1] == 1, str([cl_m, up_by, [(x["what"], x["by_whom"]) for x in lg_f2], pl_m["count"], pl_w["count"], [u["id"] for u in ov_m["uploads"]], [u["id"] for u in ov_w["uploads"]]])[:900])
    # the settings: read, changed (the basis moves every gap), and put back
    s0 = call("calculator_settings")
    s1 = call("change_calculator_settings", price_basis="c2fo", c2fo_pct=3.0)
    bad = call("change_calculator_settings", price_basis="invoice")
    s2 = call("change_calculator_settings", price_basis="ex-mill", c2fo_pct=2.84)
    by = sql("SELECT by_whom FROM app_setting_change WHERE name = %s ORDER BY id DESC LIMIT 1", ("calc_price_basis",))
    check(tag + "Part F2: calculator_settings reads the price basis, the C2FO % and who sees the new pages; change_calculator_settings changes "
                "them (recorded as \"AI assistant\"), and refuses a basis it does not know",
          s0.get("basis", {}).get("key") == "ex-mill" and s1.get("basis", {}).get("key") == "c2fo" and s1["basis"]["c2fo_pct"] == 3.0
          and "error" in bad and s2.get("basis", {}).get("key") == "ex-mill" and by and by[0][0] == AI, str([s0.get("basis"), s1.get("basis"), bad, by]))


def v2_assistant(call, web, sql, check, tag, AI):
    """Part F2 stage two's tools (iFactory v2), each beside its route, while the AI upload's row is in Right cost."""
    row = next((r for r in web("GET", "/api/costs", params={"source": "*"}).json()["rows"]
                if r["source"] == "Fabric list" and r.get("code") == "AIF2001"), None)
    key = f"Fabric list|{row['id']}" if row else ""
    bu_m, bu_w = call("mill_breakup", key=key), web("GET", "/api/calculator/breakup", params={"key": key}).json()
    first = (bu_w.get("lines") or [{}])[0].get("name")
    sv = call("save_mill_breakup", key=key, lines={first: 99.5}) if first else {}
    bu2 = web("GET", "/api/calculator/breakup", params={"key": key}).json()
    ix0 = call("yarn_indexes")
    add = call("add_yarn_index", name="AI check index", kind="published", source="a made-up price list")
    ix_id = next((x["id"] for x in add.get("indexes", []) if x["name"] == "AI check index"), 0)
    rd = call("add_index_reading", index_id=ix_id, on_date="2026-11-01", value=101.5, source_note="typed")
    ix_w = web("GET", "/api/calculator/indexes").json()
    cv_m, cv_w = call("conversion_by_construction"), web("GET", "/api/calculator/conversion").json()
    by = sql("SELECT by_whom FROM mill_breakup WHERE row_key = %s ORDER BY id DESC LIMIT 1", (key,))
    mine = next((x for x in ix_w.get("indexes", []) if x["name"] == "AI check index"), {})
    check(tag + "Part F2 stage two: mill_breakup and conversion_by_construction give what the pages give; save_mill_breakup keeps a break-up "
                "as the Negotiation tab does; yarn_indexes, add_yarn_index and add_index_reading as What-if's step 5 does; each change "
                "recorded as \"AI assistant\"",
          row is not None and bu_m.get("lines") == bu_w.get("lines") and sv.get("recorded_as") == AI and bu2["saved"]
          and bu2["saved"][0]["lines"].get(first) == 99.5 and by and by[0][0] == AI and "indexes" in ix0 and add.get("recorded_as") == AI
          and rd.get("recorded_as") == AI and mine and len(mine.get("readings") or []) == 1 and cv_m.get("rows") == cv_w.get("rows"),
          str([key, sv, add, rd, by, mine])[:600])
    rid = (mine.get("readings") or [{}])[0].get("id", 0)
    rm = call("remove_index_reading", reading_id=rid)
    left = next((x for x in web("GET", "/api/calculator/indexes").json().get("indexes", []) if x["name"] == "AI check index"), {})
    who = sql("SELECT removed_by FROM yarn_index_reading WHERE id = %s", (rid,))
    check(tag + "Part F2 (the security review): remove_index_reading takes a reading typed wrong out, as the route does, recorded as \"AI assistant\"",
          rm.get("recorded_as") == AI and not left.get("readings") and who and who[0][0] == AI, str([rm, who])[:300])


def additions(c, check):
    """GP's additions of 3 Dec 2026, on the made-up mill price sheet in its 41 columns (checks/fixtures/made_up.py): the
    mill's own sums and rate card (kept per mill; a later sheet set against it), its ex-mill prices with the lane's freight
    added, the C2FO price kept apart (or the basis, when an admin sets it to C2FO), a count no one can read flagged
    "construction unclear" with no should-cost, a mixed count costed on its main yarn, the sheet's status and comments shown
    and carried into the Negotiation desk's remarks; a mill's own layout read through a named template (GP's synonyms),
    columns no field takes kept as information; new constructions in Items groups of their own (N0001 ...), the purchase
    history's Fab group numbering untouched; the feature switch (admins first)."""
    import pandas as pd
    import store
    import data_calculator as dc
    import mill_sheet
    from rules import mills
    st = store.get()
    k = f"[{st.kind}] Part F2, the mill price sheet:"
    gp_h = {"X-MS-CLIENT-PRINCIPAL-NAME": "gp@example.com"}
    with st.tx() as cur:
        fab_n = cur.one("SELECT count(*) FROM fab_group")[0]
    # the sheet: checked, then kept
    data = made_up.mill_sheet_xlsx()
    ck = c.post("/api/calculator/check", files={"file": ("mu_mill_sheet.xlsx", data)}, data={"freight_included": "true"}).json()
    by = {r["code"]: r for r in ck.get("rows", [])}
    card = (ck.get("rate_card") or {}).get("card") or {}
    r1, r2, r3, r4 = (by.get(x, {}) for x in ("MUAR001", "MUAR002", "MUAR003", "MUAR004"))
    check(f"{k} the mill's sheet is read as it comes (its 41 columns); its prices are ex-mill, so the lane's freight is added whatever was ticked",
          ck.get("kind") == "mill sheet" and ck["terms"]["freight_included"] is False and "ex-mill" in (ck["terms"].get("freight_why") or "")
          and len(mill_sheet.COLUMNS) == 41 and list(pd.read_excel(io.BytesIO(data)).columns) == made_up.mill_sheet_columns(), str(ck.get("terms")))
    check(f"{k} the mill's rate card is worked back from its own rows (base at the standard EPI x PPI, Rs 0.70 an extra end, Rs 1.05 an extra pick)",
          card.get("per_end") == 0.7 and card.get("per_pick") == 1.05 and card.get("std_epi") == 120 and card.get("std_ppi") == 84 and card.get("base") == 150
          and "Rs 0.70 an extra end" in ck["rate_card"]["words"] and ck["rate_card"]["rows_off"] == 1, str(ck.get("rate_card")))
    check(f"{k} a row whose sums do not add up is flagged, and one whose EPI upcharge uses another rate an end says so (vs the sheet's other rows)",
          any("sums do not add up" in m_ for m_ in r3.get("messages", [])) and any("Rs 0.50 an end vs Rs 0.70 on the other rows of this sheet" in m_ for m_ in r3.get("messages", []))
          and not any("sums do not add up" in m_ for m_ in r1.get("messages", [])), str(r3.get("messages")))
    check(f"{k} a warp no count reads is kept, not costed: \"construction unclear\" with \"Count not fully read\" (GP's Q14); a mixed warp "
          "\"40+2/80 (98/2)\" is costed on its lead yarn until several-yarn costing is live, said (the one count reader, 15 Dec 2026)",
          r4.get("status") == "not costed" and any("construction unclear: Count not fully read: '40x40'" in m_ for m_ in r4.get("messages", []))
          and r2.get("status") == "kept" and any("Several yarns: costed on 40s until several-yarn costing is live" in m_ for m_ in r2.get("messages", []))
          and mill_sheet.count_parts("40+2/80 (98/2)") == ["40s", "2/80s"] and mill_sheet.count_parts("40x40") is None, str([r4, r2])[:500])
    check(f"{k} the sheet's status and comments are shown on the check, as information", "Status: Approved" in (r1.get("info") or "")
          and "Rahul's comment: Plz confirm hand feel before bulk" in (r1.get("info") or ""), str(r1.get("info")))
    # GP, 12 Dec 2026: part I9: the address now adds only the costed rows (checks/per_person_checks.py); kept here the way every
    # row was kept before part I (calculator.accept, MUAR004 too), so the checks of a row whose construction is unclear stay
    from rules import calculator as _calc_rules
    up = _calc_rules.accept("mu_mill_sheet.xlsx", data, {"sha256": ck.get("sha256") or ""}, who="AI assistant", owner="")
    uid = up.get("upload_id")
    with st.tx() as cur:
        cards = dc.cards(cur, mills.mill_key(made_up.MILL_SHEET_MILL))
    check(f"{k} keeping it keeps the mill's rate card in the database (one per upload), for its next sheets",
          up.get("added") == 5 and (up.get("rate_card") or {}).get("mill") == made_up.MILL_SHEET_MILL and len(cards) >= 1
          and cards[-1]["per_end"] == 0.7 and cards[-1]["upload_id"] == uid, str(up)[:300])
    d = _ready_costs(c, until=lambda d_: any(r.get("upload_id") == uid for r in d_["rows"]))
    mine = {r["code"]: r for r in d["rows"] if r["source"] == "Fabric list" and r.get("upload_id") == uid}
    a1, a4 = mine.get("MUAR001") or {}, mine.get("MUAR004") or {}
    stated = made_up.mill_sheet_rows()[0]["C2FO @2.84%"]
    exm = made_up.mill_sheet_rows()[0]["Ex mill price"]
    check(f"{k} Right cost: the quote is ex-mill (+ the lane's freight when set), the C2FO price its own column (never in the gap), the sheet's notes shown",
          a1.get("ex_mill") == exm and a1.get("c2fo") == stated and a1.get("basis") == "ex-mill"
          and abs((a1.get("price") or 0) - round(exm + (a1.get("freight") or 0), 2)) < 0.011
          and (a1.get("gap") is None or abs(a1["gap"] - round(a1["price"] - a1["should_delivered"], 2)) < 0.011)
          and "Status: Approved" in (a1.get("sheet_info") or ""), str({x: a1.get(x) for x in ("ex_mill", "c2fo", "price", "freight", "gap", "sheet_info")}))
    check(f"{k} (property) a row whose construction is unclear has no should-cost anywhere: not costed, said why",
          a4.get("should") is None and a4.get("gap") is None and a4.get("band") == "Not costed" and any("construction unclear" in p_ for p_ in a4.get("problems") or []),
          str({x: a4.get(x) for x in ("should", "band", "problems")}))
    dv = c.get("/api/desk").json()
    drow = next((x for x in dv["rows"] if "MUAR001" in x["codes_text"]), None)
    lg = c.get("/api/desk/log", params={"id": drow["id"]}).json()["changes"] if drow else []
    check(f"{k} the sheet's status and comments are carried into the Negotiation desk's remarks (by the Calculator, from the mill's sheet)",
          drow is not None and "MUAR001: Status: Approved" in drow["remarks"] and "Plz confirm hand feel" in drow["remarks"]
          and any(x["what"] == "remarks" and x["by_whom"] == "the Calculator (from the mill's sheet)" for x in lg)
          and drow["updated_by"] == "Calculator" and bool(drow["updated_at"]), str(drow)[:400])
    # PR 61's third review: the Calculator's remarks change the row's stamp, so a change sent with the older look is refused
    # naming the Calculator
    st409 = c.post("/api/desk/change", json={"id": drow["id"], "remarks": "x", "stamp": "0" * 16})
    check(f"{k} the Calculator's remarks set who and when on the row, so a stale change is refused (409) naming the Calculator",
          st409.status_code == 409 and "Calculator changed this row" in st409.text, st409.text[:200])
    # a later sheet of the same mill, its EPI upcharge at Rs 0.50 an end: set against the earlier sheet's card
    later = [dict(r, **{"Fab Code": r["Fab Code"].replace("MUAR", "MUAL")}) for r in made_up.mill_sheet_rows()[:2]]
    later = [made_up._ms_row(r["Fab Code"], str(r["Warp"]), r["EPI"], r["PPI"], r["Std EPI"], r["Std PPI"], r["Base Price"], per_end=0.5) for r in later]
    ck2 = c.post("/api/calculator/check", files={"file": ("mu_mill_sheet_2.xlsx", made_up.mill_sheet_xlsx(later))}).json()
    msgs2 = [m_ for r in ck2.get("rows", []) for m_ in r["messages"]]
    check(f"{k} a later sheet is set against the mill's earlier ones: \"this row's EPI upcharge uses Rs 0.50 an end vs Rs 0.70 on earlier sheets\"",
          any("this row's EPI upcharge uses Rs 0.50 an end vs Rs 0.70 on earlier sheets" in m_ for m_ in msgs2)
          and (ck2.get("rate_card") or {}).get("earlier", {}).get("per_end") == 0.7, str(msgs2)[:400])
    # the price basis: an admin's setting; C2FO moves every gap, and the page says so
    off = c.post("/api/calculator/settings", json={"values": {"calc_price_basis": "c2fo"}}, headers=gp_h)
    os.environ["RIGHTPRICE_ADMINS"] = "gp@example.com"
    try:
        not_admin = c.post("/api/calculator/settings", json={"values": {"calc_price_basis": "c2fo"}}, headers={"X-MS-CLIENT-PRINCIPAL-NAME": "someone@example.com"})
        badv = c.post("/api/calculator/settings", json={"values": {"calc_c2fo_pct": 40}}, headers=gp_h)
        sv = c.post("/api/calculator/settings", json={"values": {"calc_price_basis": "c2fo"}}, headers=gp_h).json()
        d2 = _ready_costs(c, until=lambda d_: any(r.get("basis") == "c2fo" for r in d_["rows"]), headers=gp_h)    # roles are on here
        v2 = c.get("/api/calculator", headers=gp_h).json()
        rg = pd.read_excel(io.BytesIO(c.post("/api/calculator/download", json={"kind": "range"}, headers=gp_h).content))
        back = c.post("/api/calculator/settings", json={"values": {"calc_price_basis": "ex-mill"}}, headers=gp_h).json()
    finally:
        os.environ.pop("RIGHTPRICE_ADMINS", None)
    b1 = next((r for r in d2["rows"] if r.get("upload_id") == uid and r["code"] == "MUAR001"), {})
    row_x = rg[rg["Fabric code"] == "MUAR001"]
    check(f"{k} the price basis is an admin's setting (refused with roles off, to a non-admin, or out of range); set to C2FO, the quote set against "
          "should-cost is the C2FO price + freight, the page and the Excel say which basis; set back to ex-mill",
          off.status_code == 403 and not_admin.status_code == 403 and badv.status_code == 400 and sv["basis"]["key"] == "c2fo"
          and abs((b1.get("price") or 0) - round(stated + (b1.get("freight") or 0), 2)) < 0.011 and v2["basis"]["key"] == "c2fo" and "C2FO" in v2["basis"]["line"]
          and len(row_x) >= 1 and str(row_x["Price basis"].iloc[0]).startswith("C2FO") and back["basis"]["key"] == "ex-mill"
          and "calc_price_basis" in {e["name"] for e in back["log"]}, str([off.status_code, not_admin.status_code, badv.status_code, b1.get("price"), v2.get("basis")]))
    # the feature switch: shown to admins first (with roles on); everyone when an admin says so
    os.environ["RIGHTPRICE_ADMINS"] = "gp@example.com"
    try:
        c.post("/api/users/add", json={"email": "buyer.f2@example.com", "name": "Buyer F2", "role": "Buyer"}, headers=gp_h)
        bh = {"X-MS-CLIENT-PRINCIPAL-NAME": "buyer.f2@example.com"}
        b_desk, a_desk = c.get("/api/desk", headers=bh), c.get("/api/desk", headers=gp_h)
        b_view = c.get("/api/calculator", headers=bh).json()
        c.post("/api/calculator/settings", json={"values": {"calc_feature": "everyone"}}, headers=gp_h)
        b_desk2 = c.get("/api/desk", headers=bh)
        c.post("/api/calculator/settings", json={"values": {"calc_feature": "admins"}}, headers=gp_h)
    finally:
        os.environ.pop("RIGHTPRICE_ADMINS", None)
    check(f"{k} the feature switch: with roles on, the Negotiation desk is an admin's until an admin shows it to everyone; Right cost's tiles stay for all",
          b_desk.status_code == 403 and a_desk.status_code == 200 and b_view.get("feature", {}).get("shown") is False and b_view.get("kpis")
          and b_view.get("mills") == [] and b_desk2.status_code == 200 and c.get("/api/desk").status_code == 200,
          str([b_desk.status_code, a_desk.status_code, b_view.get("feature"), b_desk2.status_code]))
    # a mill's own layout: GP's synonyms, a named template, columns no field takes kept as information
    own = made_up.own_layout_xlsx()
    o1 = c.post("/api/calculator/check", files={"file": ("mu_own.xlsx", own)}, data={"mill": "MU Own Mills"}).json()
    g = o1.get("guess") or {}
    want = {"Fab Code": "Article", "EPI": "Ends", "PPI": "Picks", "Ex mill price": "Rate", "Total order qnty": "Qty", "F.W.": "Finished width",
            "Del Date": "Del Date", "Status": "Status", "Rahul's comment": "Remark", "Warp": "Warp", "Weft": "Weft", "Weave": "Weave", "YD/NYD": "YD/NYD"}
    check(f"{k} a mill's own layout: the headings guessed by GP's synonyms (Article, Ends, Picks, Rate, Qty, Finished width, Del Date, Status, Remark)",
          o1.get("needs_mapping") is True and all(g.get(f_) == h_ for f_, h_ in want.items()) and "Shade card" not in g.values(), str(g))
    o2 = c.post("/api/calculator/upload", files={"file": ("mu_own.xlsx", own)}, data={"mill": "MU Own Mills", "mapping": json.dumps(g), "template": "MU Own Mills quote"}).json()
    o3 = c.post("/api/calculator/check", files={"file": ("mu_own_2.xlsx", own)}, data={}, headers={}).json()
    o4 = c.post("/api/calculator/check", files={"file": ("mu_own_3.xlsx", own)}, data={"mill": "MU Own Mills"}).json()
    vv = c.get("/api/calculator").json()
    tp = next((x for x in vv["mappings"] if x["name"] == "MU Own Mills quote"), None)
    d3 = _ready_costs(c, until=lambda d_: any(r.get("upload_id") == o2.get("upload_id") for r in d_["rows"]))
    ow = next((r for r in d3["rows"] if r.get("upload_id") == o2.get("upload_id") and r["code"] == "MUOWN01"), {})
    check(f"{k} the mapping is kept as a named template for the mill and used again without asking (by the mill, or any sheet with its columns); "
          "a column no field takes (Shade card) is kept with the row as information, with the status and comment",
          o2.get("added") == 2 and o2.get("template") == "MU Own Mills quote" and tp is not None and tp["whose"] == "mill"
          and o4.get("kind") == "mapped sheet" and (o4.get("template_used") or {}).get("name") == "MU Own Mills quote"
          and o3.get("kind") == "mapped sheet" and "Shade card: SC-7" in (ow.get("sheet_info") or "") and "Status: Offered" in (ow.get("sheet_info") or ""),
          str([o2, o3.get("kind"), o4.get("template_used"), ow.get("sheet_info")])[:600])
    # new constructions: an Items group of their own, the Fab group numbering untouched
    with st.tx() as cur:
        fab_after = cur.one("SELECT count(*) FROM fab_group")[0]
        news = dc.new_groups(cur)
    ng = [r for r in d3["rows"] if r["source"] == "Fabric list" and str(r.get("items_group") or "").startswith("N")]
    check(f"{k} a new construction from a quote gets an Items group of its own (N0001 ...): the purchase history's Fab groups are not added to",
          fab_after == fab_n and ng and all(r["items_group"] in news for r in ng) and all(str(x).startswith("N") and len(x) == 5 for x in news),
          f"{fab_n} -> {fab_after}; {sorted(news)[:5]}")
