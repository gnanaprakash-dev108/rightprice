"""check_server.py's parts "walkaway", "meeting", "quote_history" and "club" (part F2.5, GP 4 Dec 2026): the walk-away
price, the meeting sheet per mill, quote history and re-quote, and clubbing orders to the next band (rules/walkaway.py,
meeting.py, quote_history.py, club.py; their addresses and tools in rules/negotiate_routes.py). Run inside check_server.py's
suite, each part through one line, on its TestClient `c`; assistant() runs in its assistant part.

The data is made up here (made-up mills and fabric codes, never a real one): six quote sheets of three constructions of the
example fabric (masters.EXAMPLE_ROW, a yarn-dyed dobby, with its ends and picks changed so that no other check's quote shares
their Items groups) uploaded through the Calculator as a buyer does, freight included and GST out, so each price in Right
cost is the price typed. Every expected figure is exact on those sheets (EXPECT): the should-costs are the engine's on the
rate master the checks run on, and each figure is also worked again here from the row's own figures by GP's rule."""
import json
import os

MILL_A, MILL_B, MILL_C = "MU Ladder Mills", "MU Rival Weaves", "MU Lone Looms"
MILL_D, MILL_E = "MU Fresh Weaves", "MU Slip Fabrics"          # F2.5 cold review: a recent rival, and one typed wrong
G1, G2, G3 = dict(EPI=136, PPI=80), dict(EPI=140, PPI=92), dict(EPI=120, PPI=70)       # three constructions, three Items groups
INDEX = "MU25 made-up yarn index"
_setup = {}

# the exact figures on the sheets below (Rs a metre unless said), as the engine costs them on the made-up rate master as it
# starts (since 10 Dec 2026 check_server's part "costsheets" puts back the rates it changes, so every run has the same
# figures whichever parts ran before: they moved then, from the master with that cost sheet applied, about Rs 1.5 down)
# part P1 (4 Dec 2026): MILL_D's 245, the rival both ladders rest on, is itself above its own range (Push), so their walk-aways
# stop at the top of their range (a1 was 245.0, ba1 240.0)
# GP's costing method (CLAUDE.md section 12) and GP's cost table of 14 Dec 2026 (Class_Defaults' rows moved to the weave types)
# moved every figure; these are the latest (the tops of the ranges move with the made-up purchases' prices too)
# GP, 15 Dec 2026 (wastage in three stages) moved them again (a1 208.51 / 220.4, ba1 200.5 / 211.93, c1 214.93, d1 173.55 / 183.44 and
# club_a 208.51 / 200.5 before)
EXPECT = {"a1": (207.64, 220.72, 220.72), "ba1": (199.63, 212.21, 212.21), "c1": (214.0, 214.0, 214.0), "d1": (172.79, 183.68, 183.68),
          # GP, 15 Dec 2026 (wastage in three stages): the sheet's rupees above the range (20760, 14800 and 35560 before)
          "sheet_a": [("MU25A1", 20568), ("MU25A2", 14640), ("MU25C2", None)], "sheet_a_sure": (35208, 0),
          "club_a": (207.64, 199.63, 8.01, 8811, 0), "index_change": 2.25}       # on the made-up rate master (repo clean-up, 4 Dec 2026)


def _rpc(c):
    """The assistant's tools on the test client, with a token of the checks' own for each call (as home_money_checks.py)."""
    tok = "n" * 40
    hd = {"Authorization": "Bearer " + tok, "Accept": "application/json, text/event-stream", "Content-Type": "application/json"}

    def call(tool_, **args):
        keep = os.environ.get("RIGHTPRICE_MCP_TOKEN")
        os.environ["RIGHTPRICE_MCP_TOKEN"] = tok
        try:
            r = c.post("/mcp", headers=hd, json={"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": tool_, "arguments": args}}).json()
        finally:
            if keep is None:
                os.environ.pop("RIGHTPRICE_MCP_TOKEN", None)
            else:
                os.environ["RIGHTPRICE_MCP_TOKEN"] = keep
        return json.loads(r["result"]["content"][0]["text"])
    return call


def _book(rows):
    import io
    import pandas as pd
    buf = io.BytesIO()
    pd.DataFrame(rows).to_excel(buf, index=False)
    return buf.getvalue()


def _upload(c, name, rows, mill):
    data = _book(rows)
    terms = {"mill": mill, "freight_included": "true", "gst_included": "false"}
    ck = c.post("/api/calculator/check", files={"file": (name, data)}, data=terms).json()
    up = c.post("/api/calculator/upload", files={"file": (name, data)}, data=dict(terms, sha256=ck.get("sha256") or "")).json()
    return up.get("upload_id")


def setup(c, cs):
    """The four made-up sheets, once for the four parts: {"rows": Right cost's rows of them, "by": {(code, mill): latest row}}."""
    if _setup:
        return _setup
    import store
    base = dict(cs.masters.EXAMPLE_ROW)

    def row(code, mill, price, metres, size, g):
        r = dict(base, **{"Fabric code": code, "Supplier": mill, "Quoted price (Rs/m)": price, "Order quantity (m)": metres}, **g)
        if size:
            r["Order size"] = size
        return r
    up = [
        _upload(c, "mu25_first.xlsx", [row("MU25A1", MILL_A, 260, 600, "Below 1,000 m", G1), row("MU25A2", MILL_A, 250, 500, "Below 1,000 m", G1),
                                       row("MU25C2", MILL_A, 170, 1200, "1,000 to 3,000 m", G2)], MILL_A),
        _upload(c, "mu25_rival.xlsx", [row("MU25A1", MILL_B, 240, 1500, "1,000 to 3,000 m", G1), row("MU25B1", MILL_B, 236, 900, "Below 1,000 m", G1)], MILL_B),
        _upload(c, "mu25_lone.xlsx", [row("MU25C1", MILL_C, 300, 2500, None, G2), row("MU25D1", MILL_C, 210, 3500, "3,000 m and above", G3)], MILL_C),
        # the same code and metres as MILL_A's (one RFQ to two mills: two quotes, never one the repeat of the other)
        _upload(c, "mu25_fresh.xlsx", [row("MU25A1", MILL_D, 245, 600, "Below 1,000 m", G1)], MILL_D),
        _upload(c, "mu25_slip.xlsx", [row("MU25E1", MILL_E, 24, 900, "Below 1,000 m", G1)], MILL_E),          # a typing slip: Rs 24
        _upload(c, "mu25_again.xlsx", [row("MU25A1", MILL_A, 255, 600, "Below 1,000 m", G1)], MILL_A),      # MILL_A's latest of MU25A1
    ]
    days = {up[0]: "2026-11-10", up[1]: "2026-07-01", up[2]: "2026-11-10", up[3]: "2026-11-15", up[4]: "2026-11-12",
            up[5]: "2026-11-20"}      # the days each was saved on, made up
    d = cs._ready_costs(c, until=lambda d_: all(any(r.get("upload_id") == u for r in d_["rows"]) for u in up if u))
    mine = [r for r in d["rows"] if r["source"] == "Fabric list" and r.get("upload_id") in up]
    with store.get().tx(write="list") as cur:
        for r in mine:
            cur.run("UPDATE quote SET saved_on = %s WHERE legacy_id = %s AND removed_at IS NULL", (days[r["upload_id"]], str(r["id"])))
            cur.run("UPDATE quote_history SET quoted_on = %s WHERE quote_id = %s", (days[r["upload_id"]], str(r["id"])))     # as if it came in that day
    d = cs._ready_costs(c, until=lambda d_: all(r.get("added") == days[r["upload_id"]] for r in d_["rows"] if r.get("upload_id") in up))
    rows = sorted([r for r in d["rows"] if r["source"] == "Fabric list" and r.get("upload_id") in up], key=lambda r: int(r["id"]))
    latest = {}
    for r in rows:
        latest[(r["code"], r["supplier"])] = r
    _setup.update(rows=rows, by=latest, uploads=up, days=days, old=rows[0])
    return _setup


def _key(r):
    return f"Fabric list|{r['id']}"


def explore(c, cs):
    """What the pages give on the made-up sheets, into a file (RIGHTPRICE_F25_DUMP, when set), for setting EXPECT."""
    if not os.environ.get("RIGHTPRICE_F25_DUMP"):
        return
    s = setup(c, cs)
    out = {"rows": [{k: r.get(k) for k in ("id", "code", "supplier", "mill", "items_group", "price", "should", "freight", "should_delivered", "band", "range",
                                           "added", "metres", "trust", "upload_id", "excess")} for r in s["rows"]]}
    for path, params in (("/api/walkaway", {}), ("/api/meeting", {"mill": MILL_A}), ("/api/quotes/requote", {}), ("/api/quotes/history", {"code": "MU25A1"}),
                         ("/api/club", {})):
        r = c.get(path, params=params)
        out[path] = {"status": r.status_code, "body": r.json()}
    with open(os.environ["RIGHTPRICE_F25_DUMP"], "w") as f:
        json.dump(out, f, indent=1, default=str)


def _exp(name, got):
    """got as EXPECT holds it (any figure when EXPECT has none yet); a figure that differs is printed, for setting EXPECT again."""
    same = EXPECT.get(name, got) == got
    if not same:
        print(f"   (EXPECT[{name!r}] is {EXPECT[name]!r}; the pages gave {got!r})")
    return same


# ------------------------------------------------------------------ the walk-away price
def walkaway(c, cs, check):
    explore(c, cs)
    s = setup(c, cs)
    k = "Part F2.5, the walk-away price:"
    by = s["by"]
    w = {x["key"]: x for x in c.get("/api/walkaway").json()["rows"]}
    a1, ba1 = by[("MU25A1", MILL_A)], by[("MU25A1", MILL_B)]
    c1, d1 = by[("MU25C1", MILL_C)], by[("MU25D1", MILL_C)]
    check(f"{k} each mill's latest quote of each code has a ladder; MILL_A's first quote of MU25A1 (the older row) is not among them",
          all(_key(r) in w for r in by.values()) and _key(s["old"]) not in w and s["old"]["code"] == "MU25A1" and s["old"]["price"] == 260.0,
          str(sorted(w)[:3]))
    top = lambda r: round(r["should_delivered"] * (1 + r["range"][1] / 100), 2)
    x = w[_key(a1)]
    lad = lambda v: (v["opening"], v["aim"], v["walk_away"])
    # MU25A1 from MILL_A at 255: MILL_D quotes the same code at 245 (15 Nov); MILL_B's 240 and 236 (MU25B1, same group) are of
    # 1 Jul, 150 days before 28 Nov: stale (F2.5 cold review); MILL_E's MU25E1 at Rs 24 is a typing slip: never used
    d_a1, e1 = by[("MU25A1", MILL_D)], by[("MU25E1", MILL_E)]
    # part P1: MILL_D's 245 is itself above its own range (Push): the walk-away stops at the top of this fabric's range, and says why
    check(f"{k} the walk-away rests on the best sure, recent price another mill quotes for the same code or Items group (MILL_D's MU25A1 at "
          "Rs 245.00), naming the mill, the code and the quote's day; that rival above its own range, the walk-away stops at the top of "
          "the range (part P1); the aim is the top of the range against should-cost + freight; opening the brief's",
          x["walk_away"] == x["aim"] == top(a1) and x["walk_from"].get("over_range") is True and x["walk_from"]["price"] == 245.0 and x["walk_from"]["kind"] == "other mill" and x["walk_from"]["mill"] == MILL_D and x["walk_from"]["code"] == "MU25A1"
          and x["walk_from"]["same"] == "code" and x["walk_from"]["key"] == _key(d_a1) and x["walk_from"]["quoted_on"] == "2026-11-15"
          and x["aim"] == top(a1) and x["opening"] <= x["aim"] <= x["walk_away"] <= x["quote"] == 255.0 and MILL_D in x["words"] and _exp("a1", lad(x)),
          json.dumps({kk: x.get(kk) for kk in ("opening", "aim", "walk_away", "should_delivered", "walk_from", "words")}, default=str))
    left = [(y_["mill"], y_["code"], y_["price"]) for y_ in x["walk_from"].get("left_out") or []]
    check(f"{k} a rival quote older than the re-quote days (MILL_B's 236 and 240 of 1 Jul) never sets the walk-away: the next sure rival "
          "does, and the stale ones are named as left out, with why",
          left == [(MILL_B, "MU25B1", 236.0), (MILL_B, "MU25A1", 240.0)] and "Left out, as stale" in x["words"] and "older than 90 days" in x["words"],
          json.dumps(x["walk_from"], default=str)[:500])
    # part P1: a cheaper rival not counted is shown as "Rival offers Rs X (not counted: why)", never used for a figure
    check(f"{k} a rival quote typed wrong (MILL_E's MU25E1 at Rs 24, more than 30% below its should-cost) sets no walk-away; it is named "
          "only as a rival not counted, with why (part P1)",
          e1["price"] == 24.0 and x["words"].startswith("Rival offers Rs 24.00 (not counted: ") and x["walk_from"]["cheaper_not_counted"]["mill"] == MILL_E
          and all(v.get("walk_from", {}).get("mill") != MILL_E and (MILL_E not in (v.get("words") or "") or (v["words"].startswith("Rival offers Rs 24.00 (not counted: ")
                  and v["words"].count(MILL_E) == 1)) for v in w.values()), x["words"])
    y = w[_key(ba1)]
    # part P1: MILL_D's 245 is above its own range, so the walk-away is the top of the range (below the mill's own 240), not the quote
    check(f"{k} a quote below the best other mill's (MILL_B's MU25A1 at Rs 240.00; MILL_D is at 245, MILL_A at 250 and 255): that rival "
          "above its own range, the walk-away stops at the top of the range, below the mill's own quote, and none of the three is above it",
          y["walk_away"] == y["aim"] == top(ba1) < 240.0 and y["walk_from"].get("over_range") is True and y["walk_from"]["price"] == 245.0 and y["walk_from"]["mill"] == MILL_D
          and y["aim"] == min(top(ba1), 240.0) and y["opening"] <= y["aim"] and _exp("ba1", lad(y)),
          json.dumps({kk: y.get(kk) for kk in ("opening", "aim", "walk_away", "capped", "words")}))
    # every rival quote but a sure, costed, recent one is never used (walkaway.rival_why): one row of each kind, made from MILL_D's
    from rules import walkaway as wk
    cfg, today = {"days": 90, "band_pct": 3.0, "mode": "beyond"}, cs._dt.date(2026, 11, 28)
    sd = d_a1["should_delivered"]
    kinds = {"as it is": dict(d_a1), "not reliable": dict(d_a1, band=wk.NOT_RELIABLE), "route note": dict(d_a1, route_note="made up"),
             "not costed": dict(d_a1, band="Not costed"), "no price": dict(d_a1, price=None), "working it out": dict(d_a1, band="Working it out"),
             "no should-cost": dict(d_a1, should_delivered=None), "unsure": dict(d_a1, trust={"level": "low"}, band="Ask break-up"),
             "blend unsure": dict(d_a1, blend=True, placeholders=["made up"]), "31% below": dict(d_a1, price=round(sd * 0.69, 2)), "check quote": dict(d_a1, band="Check quote"),
             "flagged": dict(d_a1, id="flagged"), "old": dict(d_a1, added="2026-07-01")}
    got = {kk: wk.rival_why(v, cfg, {"Fabric list|flagged": {"requote": True, "reasons": [{"words": "made up"}]}}, today) for kk, v in kinds.items()}
    check(f"{k} only sure, costed quotes not more than 30% below their should-cost are rivals; a stale one (older than the days, or flagged "
          "to re-quote) is one, said as left out",
          got["as it is"] is None and all(got[kk] == "" for kk in kinds if kk not in ("as it is", "flagged", "old"))
          and got["flagged"].startswith("to re-quote") and "older than 90 days" in got["old"], json.dumps(got))
    # the rival index (fix 5 of the cold review: indexed once, each ladder reads its code's and group's quotes in walk-away order)
    mu = lambda i, mill_, code_, p_, g_="MUG": {"id": str(i), "mill": mill_, "code": code_, "price": p_, "items_group": g_}
    fake = [mu(1, "mu x", "MUX1", 200.0), mu(2, "mu y", "MUX2", 190.0), mu(3, "mu z", "MUX1", 190.0), mu(4, "mu z", "MUX3", 190.0),
            mu(5, "mu me", "MUX1", 150.0), mu(6, "mu w", "MUX9", 100.0, "MUOTHER")]
    orig_why = wk.rival_why
    wk.rival_why = lambda x, *a: None
    import rules.quote_history as qh_
    orig_flags = qh_.flags
    qh_.flags = lambda *a: {}
    try:
        order_ = [x["id"] for x, _ in wk.RivalIndex(fake).near({"code": "MUX1", "items_group": "MUG"}, "mu me")]
    finally:
        wk.rival_why, qh_.flags = orig_why, orig_flags
    check(f"{k} the rival index reads the code's and the group's quotes in walk-away order: the cheapest first, the same code before "
          "the group's at one price, then the latest added; never the fabric's own mill, another group, or one quote twice",
          order_ == ["3", "4", "2", "1"], json.dumps(order_))
    # with the re-quote days at 10, MILL_D's quote of 15 Nov is stale too: no sure, recent rival: the top of the usual range, said
    from rules import calculator as calc_
    calc_.settings_change({"values": {"calc_requote_days": 10}}, who="the checks")
    try:
        x10 = next(v for v in c.get("/api/walkaway", params={"key": _key(a1)}).json()["rows"])
    finally:
        calc_.settings_change({"values": {"calc_requote_days": 90}}, who="the checks")
    check(f"{k} no sure, recent rival quote (the re-quote days at 10): walk away above the top of the usual range, and it says the others "
          "are left out as stale",
          x10["walk_from"]["kind"] == "usual range" and x10["walk_away"] == x10["aim"] == top(a1) and "No other mill has a sure, recent quote" in x10["words"]
          and [y_["mill"] for y_ in x10["walk_from"]["left_out"]][:1] == [MILL_B] and MILL_D in x10["words"], x10["words"])
    z = w[_key(c1)]
    check(f"{k} the best other mill's price below the should-cost: the walk-away stops at the should-cost (MU25C1; MILL_A's MU25C2 at Rs 170), "
          "and the aim is held there too",
          z["walk_away"] == c1["should_delivered"] and z["walk_from"].get("floored") and z["walk_from"]["price"] == 170.0 and z["aim"] == z["walk_away"]
          and "aim" in z["capped"] and "below the should-cost" in z["words"] and _exp("c1", lad(z)),
          json.dumps({kk: z.get(kk) for kk in ("opening", "aim", "walk_away", "should_delivered", "words")}))
    n = w[_key(d1)]
    check(f"{k} no other mill quotes the construction (MU25D1): it says so, and walks away above the top of the usual range",
          n["walk_from"] == {"kind": "usual range"} and n["walk_away"] == n["aim"] == top(d1) and "No other mill quotes this construction" in n["words"]
          and _exp("d1", lad(n)), json.dumps({kk: n.get(kk) for kk in ("opening", "aim", "walk_away", "words")}))
    one = c.get("/api/walkaway", params={"key": _key(s["old"])}).json()["rows"]
    bad = c.get("/api/walkaway", params={"key": "Fabric list|nope"})
    check(f"{k} one row's ladder by its key (any quote, the older one too); an unknown key is 404",
          len(one) == 1 and one[0]["quote"] == 260.0 and bad.status_code == 404, str(one)[:200])
    nr = [v for v in w.values() if v.get("band") == "Not reliable (data conflict)" or v.get("none")]
    check(f"{k} a fabric whose should-cost is not to be relied on, or with no verdict, gets no ladder (and no should-cost when not reliable), "
          "and says why", all(v.get("none") and "opening" not in v and (v["band"] != "Not reliable (data conflict)" or v.get("should_delivered") is None) for v in nr),
          str(nr[:1])[:200])
    call = _rpc(c)
    m = call("walkaway_prices", mill=MILL_A)
    web = c.get("/api/walkaway", params={"mill": MILL_A}).json()
    check(f"{k} the assistant's walkaway_prices gives what GET /api/walkaway gives", m == web and len(m["rows"]) == 3, str(m)[:200])


# ------------------------------------------------------------------ the meeting sheet per mill
def meeting(c, cs, check):
    import store
    s = setup(c, cs)
    k = "Part F2.5, the meeting sheet:"
    by = s["by"]
    sh = c.get("/api/meeting", params={"mill": MILL_A}).json()
    codes = [x["code"] for x in sh["rows"]]
    rs_above = [x["above_range_rs"] or 0 for x in sh["rows"]]
    check(f"{k} one sheet per mill: its latest quote of each code, the most rupees above the range first; each with the quote, should-cost, "
          "gap, the ladder and the asks",
          sorted(codes) == ["MU25A1", "MU25A2", "MU25C2"] and rs_above == sorted(rs_above, reverse=True) and sh["mill"] == MILL_A
          and all(x["asks"] for x in sh["rows"]) and all(x["quote"] is not None and x["opening"] <= x["aim"] <= x["walk_away"] for x in sh["rows"])
          and _exp("sheet_a", [(x["code"], x["above_range_rs"]) for x in sh["rows"]]),
          json.dumps([(x["code"], x["above_range_rs"], x.get("opening"), x.get("aim"), x.get("walk_away")) for x in sh["rows"]]))
    a1 = next(x for x in sh["rows"] if x["code"] == "MU25A1")
    ra1 = by[("MU25A1", MILL_A)]
    exp = round((255.0 - round(ra1["should_delivered"] * (1 + ra1["range"][1] / 100), 2)) * 600)
    check(f"{k} Rs above the range is (quote - top of the range) x metres (MU25A1 at 255 on 600 m); sure and unsure rupees are added apart",
          a1["above_range_rs"] == exp and sh["above_range_sure"] == round(sum(x["above_range_rs"] or 0 for x in sh["rows"] if x["sure"] and not x.get("none")))
          and sh["above_range_unsure"] == round(sum(x["above_range_rs"] or 0 for x in sh["rows"] if not x["sure"] and not x.get("none")))
          and _exp("sheet_a_sure", (sh["above_range_sure"], sh["above_range_unsure"])),
          f"{a1['above_range_rs']} vs {exp}; {sh['above_range_sure']} sure, {sh['above_range_unsure']} unsure")
    check(f"{k} with no break-up of the mill's kept, the asks are our three largest cost lines, to ask for theirs",
          len(a1["asks"]) == 3 and a1["asks"][0]["ours"] >= a1["asks"][1]["ours"] >= a1["asks"][2]["ours"] and "Ask for theirs" in a1["asks"][0]["words"],
          str(a1["asks"]))
    bu = c.get("/api/calculator/breakup", params={"key": a1["key"]}).json()
    first = bu["lines"][0]
    c.post("/api/calculator/breakup", json={"key": a1["key"], "lines": {first["name"]: round(first["should"] + 4.5, 2)}})
    a1b = next(x for x in c.get("/api/meeting", params={"mill": MILL_A}).json()["rows"] if x["code"] == "MU25A1")
    check(f"{k} with the mill's break-up saved, the asks are the lines where theirs is above ours (Rs 4.50 more on {first['name']})",
          [a["line"] for a in a1b["asks"]] == [first["name"]] and a1b["asks"][0]["more"] == 4.5 and "their break-up" in a1b["asks_from"], str(a1b["asks"]))
    dl = c.get("/api/meeting/download", params={"mill": MILL_A})
    from checks.calculator_checks import _download_cells
    cells = _download_cells(dl.content) if dl.status_code == 200 else {"values": [], "formulas": ["?"]}
    check(f"{k} the sheet downloads as an Excel file with a blank Agreed column, its name in plain ASCII and as written (RFC 5987), no formula",
          dl.status_code == 200 and "filename*=UTF-8''" in dl.headers.get("content-disposition", "") and "Agreed Rs/m" in cells["values"]
          and "MU25A1" in cells["values"] and not cells["formulas"], dl.headers.get("content-disposition", ""))
    # the agreed prices typed back after the meeting
    bad = [c.post("/api/meeting/agreed", json=p_) for p_ in (
        {}, {"mill": MILL_A, "stamp": sh["stamp"], "prices": {a1["key"]: "nan"}}, {"mill": MILL_A, "stamp": sh["stamp"], "prices": {a1["key"]: 0}},
        {"mill": MILL_A, "stamp": sh["stamp"], "prices": {a1["key"]: "1e9"}}, {"mill": MILL_A, "stamp": sh["stamp"], "prices": {"Fabric list|nope": 200}},
        {"mill": MILL_A, "stamp": sh["stamp"], "prices": {a1["key"]: 200}, "date": "2099-01-01"}, {"mill": MILL_A, "prices": {a1["key"]: 200}},
        {"mill": MILL_A, "stamp": sh["stamp"], "prices": {a1["key"]: "inf"}})]
    check(f"{k} an agreed price that is not a number above zero (blank, NaN, 0, infinity), out of Rs 1 to 50,000, not on the sheet, a date ahead, "
          "or no stamp: refused (400), nothing kept", [r.status_code for r in bad] == [400] * 8, str([(r.status_code, r.json().get("detail")) for r in bad]))
    sh = c.get("/api/meeting", params={"mill": MILL_A}).json()
    a1 = next(x for x in sh["rows"] if x["code"] == "MU25A1")
    a2 = next(x for x in sh["rows"] if x["code"] == "MU25A2")
    count_audit = lambda: store.get()._read(lambda cur: cur.one("SELECT count(*) FROM audit_log WHERE entity IN ('negotiation_step', 'desk_row')")[0])
    n_audit = count_audit()
    ok = c.post("/api/meeting/agreed", json={"mill": MILL_A, "stamp": sh["stamp"], "date": "2026-11-27", "prices": {a1["key"]: 241.5, a2["key"]: "238"}})
    stale = c.post("/api/meeting/agreed", json={"mill": MILL_A, "stamp": sh["stamp"], "prices": {a1["key"]: 240}})
    nego = c.get("/api/negotiations").json()["items"]
    ev1 = [(e["kind"], e["price"], e["date"]) for e in nego.get(a1["tracker_key"], {}).get("events", [])]
    sm1 = nego.get(a1["tracker_key"], {}).get("summary", {})
    drow = {r["id"]: r for r in c.get("/api/desk").json()["rows"]}.get(a1["desk_id"]) or {}
    log = c.get("/api/desk/log", params={"id": a1["desk_id"]}).json()["changes"]
    n_audit2 = count_audit()
    check(f"{k} the agreed prices typed back are kept: each an Agreed step in the tracker, after the mill's quote (added, dated the day it was "
          "quoted, so what was won counts: Rs 13.50 a metre on MU25A1), and a line on the desk row, whose step moves to Confirm; in the change record",
          ok.status_code == 200 and ev1 == [("Mill's quote", 255.0, "2026-11-20"), ("Agreed", 241.5, "2026-11-27")] and sm1.get("won_per_m") == 13.5
          and sm1.get("won") == 8100 and sm1.get("status") == "Agreed" and drow.get("step") == "Confirm"
          and any(x["what"] == "meeting" and "MU25A1 at Rs 241.50" in x["new"] and "MU25A2 at Rs 238.00" in x["new"] for x in log)
          and n_audit2 == n_audit + 3, str([ok.status_code, ok.json() if ok.status_code != 200 else "", ev1, sm1.get("won_per_m"), drow.get("step"), n_audit, n_audit2])[:600])
    check(f"{k} the same sheet sent again after the change is refused (409, as the desk's stale stamp), nothing kept twice",
          stale.status_code == 409 and len(c.get("/api/negotiations").json()["items"][a1["tracker_key"]]["events"]) == 2, str(stale.json()))
    again = next(x for x in c.get("/api/meeting", params={"mill": MILL_A}).json()["rows"] if x["code"] == "MU25A1")
    check(f"{k} the sheet read again shows the agreed price and its day", again["agreed"] == 241.5 and again["agreed_on"] == "2026-11-27", str(again["agreed"]))
    # F2.5 cold review, fix 1: MILL_D quotes MU25A1 for 600 m, as MILL_A does (one RFQ, two mills): its own quote, never a repeat of
    # MILL_A's; its agreed price goes to its own tracker, and its sheet never shows MILL_A's
    from rules import meeting as mt
    d_a1, a_a1 = by[("MU25A1", MILL_D)], by[("MU25A1", MILL_A)]
    shd = c.get("/api/meeting", params={"mill": MILL_D}).json()
    xd = shd["rows"][0]
    n_a = len(c.get("/api/negotiations").json()["items"][a1["tracker_key"]]["events"])
    okd = c.post("/api/meeting/agreed", json={"mill": MILL_D, "stamp": shd["stamp"], "date": "2026-11-27", "prices": {xd["key"]: 239}})
    items = c.get("/api/negotiations").json()["items"]
    check(f"{k} two mills quoting the same code and metres are two quotes: MILL_D's MU25A1 repeats nothing (MILL_A's own first quote "
          "repeats its second, the latest), its sheet shows no price MILL_A agreed, and its agreed price goes to MILL_D's own tracker only",
          d_a1.get("duplicate_of") is None and s["old"].get("duplicate_of") == "MU25A1" and a_a1.get("duplicate_of") is None and xd["tracker_key"] == _key(d_a1) and xd["agreed"] is None
          and okd.status_code == 200 and [e["price"] for e in items[_key(d_a1)]["events"]] == [245.0, 239.0]
          and len(items[a1["tracker_key"]]["events"]) == n_a, str([d_a1.get("duplicate_of"), s["old"].get("duplicate_of"), a_a1.get("duplicate_of"), xd["tracker_key"], xd["agreed"], okd.status_code])[:400])
    # the negotiation pack decides a repeat by the same rule (mills.order_keys): MILL_A's and MILL_D's MU25A1 for 600 m are two
    from rules import mills as ml_
    pk = c.post("/api/pack", json={"ids": [str(d_a1["id"]), str(a_a1["id"])]}).json()
    check(f"{k} the negotiation pack keeps two mills' quotes of the same code and metres, each its own (one rule with Right cost: "
          "mills.order_keys, the mill in the key)",
          pk["totals"].get("duplicates") == 0 and sorted(str(r["id"]) for r in pk["rows"]) == sorted([str(d_a1["id"]), str(a_a1["id"])])
          and ml_.order_keys("mu a", "C1", 600) != ml_.order_keys("mu d", "C1", 600) and ml_.order_keys("mu a", "C1", 600) == [("code", "mu a", "C1", 600)]
          and ml_.order_keys("mu a", "(no code)", 600) == [] and len(ml_.order_keys("mu a", "C1", None, {"EPI": 1})) == 1,
          json.dumps({"totals": pk.get("totals"), "ids": [r.get("id") for r in pk.get("rows", [])]}, default=str)[:400])
    # a repeat whose own mill's original is gone: no tracker row of another mill, ever; refused in words when written
    other = [dict(by[("MU25A1", MILL_B)])]
    tk = mt._tracker_key(dict(d_a1, duplicate_of="MU25A1"), other)
    keep_sheet = mt._sheet
    mt._sheet = lambda mill, c_=None, pre=None: {"mill": MILL_D, "desk_ids": [], "tracker_keys": [], "rows": [dict(xd, tracker_key=None)]}
    try:
        mt.agreed({"mill": MILL_D, "stamp": "x", "prices": {xd["key"]: 239}}, who="the checks")
        refused = None
    except Exception as e:
        refused = (getattr(e, "status_code", None), getattr(e, "detail", str(e)))
    finally:
        mt._sheet = keep_sheet
    check(f"{k} a repeat whose own mill's original is no longer listed records on no other mill's row: the sheet says why and saving is "
          "refused in words (400)", tk is None and refused and refused[0] == 400 and "no row of this mill" in refused[1], str([tk, refused]))
    # fix 6: the stamp is on every step, not a count: one step removed and another added since the sheet was read is a change
    sh6 = c.get("/api/meeting", params={"mill": MILL_D}).json()
    ev_d = items[_key(d_a1)]["events"]
    c.post("/api/negotiations/remove", json={"key": _key(d_a1), "id": ev_d[-1]["id"]})
    c.post("/api/negotiations/event", json={"key": _key(d_a1), "code": "MU25A1", "supplier": MILL_D, "kind": "Our counter", "price": 230, "date": "2026-11-27"})
    same_n = len([e for e in c.get("/api/negotiations").json()["items"][_key(d_a1)]["events"]]) == len(ev_d)
    late = c.post("/api/meeting/agreed", json={"mill": MILL_D, "stamp": sh6["stamp"], "date": "2026-11-27", "prices": {xd["key"]: 238}})
    check(f"{k} a step removed and another added since the sheet was read (the same number of steps): refused as stale (409), nothing kept",
          same_n and late.status_code == 409 and not any(e["price"] == 238 for e in c.get("/api/negotiations").json()["items"][_key(d_a1)]["events"]),
          str([same_n, late.status_code]))
    call = _rpc(c)
    mm, mw = call("meeting_sheet", mill=MILL_B), c.get("/api/meeting", params={"mill": MILL_B}).json()
    ml = call("meeting_sheet_mills")
    check(f"{k} the assistant's meeting_sheet and meeting_sheet_mills give what the pages give; a mill with no quote is 404",
          mm == mw and any(x["mill"] == MILL_A and x["fabrics"] == 3 for x in ml["mills"]) and c.get("/api/meeting", params={"mill": "MU No Such Mills"}).status_code == 404,
          str(ml)[:200])


# ------------------------------------------------------------------ quote history and re-quote
def quote_history(c, cs, check):
    import store
    from rules import calculator, whatif, yarn_claim as yc
    s = setup(c, cs)
    k = "Part F2.5, quote history and re-quote:"
    by = s["by"]
    rows = c.get("/api/quotes/history", params={"code": "MU25A1"}).json()["rows"]
    check(f"{k} every quote of a code, every mill, the newest first (by number): MILL_A's two, MILL_D's and MILL_B's; each mill's latest marked",
          [(x["mill"], x["price"]) for x in rows] == [(MILL_A, 255.0), (MILL_D, 245.0), (MILL_B, 240.0), (MILL_A, 260.0)]
          and [x["latest"] for x in rows] == [True, True, True, False] and all(x["in_right_cost"] for x in rows),
          str([(x["mill"], x["price"], x["latest"]) for x in rows]))
    kept = store.get()._read(lambda cur: cur.all("SELECT quote_id, price, quoted_on FROM quote_history WHERE code = 'MU25A1' ORDER BY id"))
    check(f"{k} each quote is kept once in the history (db/060_quote_history.sql), as it came in",
          sorted((str(q), p) for q, p, _ in kept) == sorted((x["quote_id"], x["price"]) for x in rows), str(kept))
    rq = {x["key"]: x for x in c.get("/api/quotes/requote").json()["rows"]}
    old_b = [_key(by[("MU25A1", MILL_B)]), _key(by[("MU25B1", MILL_B)])]
    ages = {kk: [r for r in rq[kk]["reasons"] if r["kind"] == "age"] for kk in old_b}
    check(f"{k} a quote older than 90 days (MILL_B's, quoted 01 Jul 26: 150 days before 28 Nov) is to re-quote, in plain words; MILL_A's "
          "of 10 and 20 Nov are not, by age",
          all(rq[kk]["requote"] and ages[kk] and ages[kk][0]["days"] == 150 and "150 days ago: older than 90 days" in ages[kk][0]["words"] for kk in old_b)
          and not [r for r in rq[_key(by[("MU25A1", MILL_A)])]["reasons"] if r["kind"] == "age"], json.dumps({kk: rq[kk]["reasons"] for kk in old_b})[:500])
    # a published index: 100 on 1 Jul, 104 on 10 Nov, 106 on 28 Nov
    c.post("/api/calculator/indexes", json={"name": INDEX, "kind": "published", "source": "made up for the checks", "unit": "points"})
    idx = next(x for x in c.get("/api/calculator/indexes").json()["indexes"] if x["name"] == INDEX)
    for day_, v in (("2026-07-01", 100), ("2026-11-10", 104), ("2026-11-28", 106)):
        c.post("/api/calculator/indexes/reading", json={"index_id": idx["id"], "on_date": day_, "value": v, "source_note": "made up"})
    rq = {x["key"]: x for x in c.get("/api/quotes/requote").json()["rows"]}
    mine = lambda kk: [r for r in rq[kk]["reasons"] if r["kind"] == "index" and r["index"] == INDEX]
    r_b = by[("MU25A1", MILL_B)]
    _, now = whatif.costed(r_b, cs.rules_common.get_masters())
    want = round(yc.index_linked(yc.bucket(now, "Yarn"), yc.carry(now), r_b["should"], 100, 106, 3.0, "beyond")["change"], 2)
    check(f"{k} the index moved beyond the ±3% band since the quote (100 to 106: +6%): to re-quote, with the Rs a metre only the part beyond the "
          f"band is worth (Rs {want:.2f}: yarn x 3% x the line carry); 104 to 106 (+1.9%) is inside the band: no flag",
          bool(mine(old_b[0])) and mine(old_b[0])[0]["move_pct"] == 6.0 and mine(old_b[0])[0]["change"] == want and want > 0 and _exp("index_change", want)
          and "moved +6.0% since it was quoted (01 Jul 26), beyond the ±3% band" in mine(old_b[0])[0]["words"]
          and not mine(_key(by[("MU25A1", MILL_A)])) and not mine(_key(by[("MU25A2", MILL_A)])),
          json.dumps({"b": mine(old_b[0]), "a": mine(_key(by[("MU25A1", MILL_A)])), "want": want}))
    # the settings: 200 days and a 10% band: MILL_B's quotes are no longer to re-quote by age or by this index
    cs_ = calculator.settings_change({"values": {"calc_requote_days": 200, "calc_requote_band_pct": 10}}, who="the checks")
    rq2 = {x["key"]: x for x in c.get("/api/quotes/requote").json()["rows"]}
    refused = []
    for v in ({"calc_requote_days": 0}, {"calc_requote_days": 2.5}, {"calc_requote_days": "nan"}, {"calc_requote_days": "inf"}, {"calc_requote_band_pct": 40}):
        try:
            calculator.settings_change({"values": v}, who="the checks")
            refused.append(None)
        except Exception as e:
            refused.append(getattr(e, "status_code", None) or type(e).__name__)
    calculator.settings_change({"values": {"calc_requote_days": 90, "calc_requote_band_pct": 3}}, who="the checks")
    off = c.post("/api/calculator/settings", json={"values": {"calc_requote_days": 30}})
    check(f"{k} re-quote after N days and its band are the Calculator's settings (an admin's): at 200 days and 10% MILL_B's quote is no longer "
          "flagged by age or by the index; a day count that is not a whole number from 1 to 3,650, or a band over 25%, is refused; the address "
          "refuses while user roles are off",
          not [r for r in rq2[old_b[0]]["reasons"] if r["kind"] == "age" or r.get("index") == INDEX]
          and {x["name"]: x["value"] for x in cs_["settings"]}.get("calc_requote_days") == 200 and None not in refused and off.status_code == 403,
          str([rq2[old_b[0]]["reasons"], refused, off.status_code]))
    rq3 = c.get("/api/quotes/requote").json()
    mine_n = sum(1 for x in rq3["rows"] if x["key"] in {_key(r) for r in by.values()} and x["requote"])
    check(f"{k} the count of quotes to re-quote (on the Negotiation desk) counts each mill's latest quote once: on the made-up sheets, MILL_B's two",
          rq3["count"] == sum(1 for x in rq3["rows"] if x["requote"]) and mine_n == 2, f"{mine_n} of mine, {rq3['count']} in all")
    # fix 4 (F2.5 cold review): RightPrice's own index needs a dated rate of every yarn of the mix on both days: W30 at 300 from
    # January and F40 at 500 only from October is no "move" of 33% (whatif._own_value alone leaves F40 out in February)
    from rules import quote_history as qh
    dated = {"MU W30": [("2026-01-01", 300.0)], "MU F40": [("2026-10-01", 500.0)]}
    mix = {"warp_key": "MU W30", "weft_key": "MU F40", "warp_yarn": 20.0, "weft_yarn": 20.0}
    old_way = (whatif._own_value({}, mix, dated, "2026-02-10"), whatif._own_value({}, mix, dated, "2026-11-28"))
    got = qh.own_move(mix, dated, "2026-02-10", "2026-11-28")
    both = qh.own_move(mix, dict(dated, **{"MU F40": [("2026-01-01", 500.0)]}), "2026-02-10", "2026-11-28")
    check(f"{k} RightPrice's own index: a yarn of the mix with no dated rate on the quote's day is no move (whatif alone gave "
          f"{old_way[0]:.0f} then and {old_way[1]:.0f} now, +33%): no flag, and it says it can't tell; with every yarn rated on both days, its value",
          old_way == (300.0, 400.0) and got == (None, None, "Can't tell whether its yarn rates moved: no rate for MU F40 on 10 Feb 26.")
          and both == (400.0, 400.0, None), str([old_way, got, both]))
    # fix 7: the quotes from before quote history are kept once at start (idempotent); a quote Clear removes is kept in Clear's
    # own transaction, so a failure there refuses the Clear (nothing removed)
    one = by[("MU25C1", MILL_C)]
    with store.get().tx(write="desk") as cur:          # as if it came in before quote history did
        cur.run("DELETE FROM quote_history WHERE quote_id = %s", (str(one["id"]),))
    first, second = qh.backfill(), qh.backfill()
    n_kept = store.get()._read(lambda cur: cur.one("SELECT count(*) FROM quote_history WHERE quote_id = %s", (str(one["id"]),))[0])
    check(f"{k} at start every quote in Right cost not kept yet is kept, once: run twice, the second keeps nothing",
          (first or 0) >= 1 and second == 0 and n_kept == 1, str([first, second, n_kept]))
    keep_in = qh.keep_in

    def broken(*a, **kw):
        raise RuntimeError("made up: the history could not be written")
    qh.keep_in = broken
    try:
        calculator.clear({"upload_id": s["uploads"][2]}, who="the checks")
        why = None
    except Exception as e:
        why = str(e)
    finally:
        qh.keep_in = keep_in
    still = c.get("/api/quotes/history", params={"code": "MU25D1"}).json()["rows"]
    check(f"{k} Clear with the quote history failing is refused, and nothing is cleared (the quote still in Right cost)",
          why and "made up" in why and len(still) == 1 and still[0]["in_right_cost"], str([why, still])[:300])
    # after Clear the history keeps the quote, with its figures then
    hist_c0 = c.get("/api/quotes/history", params={"code": "MU25D1"}).json()["rows"]
    calculator.clear({"upload_id": s["uploads"][2]}, who="the checks")
    hist_c = c.get("/api/quotes/history", params={"code": "MU25D1"}).json()["rows"]
    check(f"{k} an upload cleared: its quote stays in the history, with its figures then, marked not in Right cost",
          len(hist_c) == 1 and hist_c[0]["price"] == 210.0 and not hist_c[0]["in_right_cost"] and hist_c[0]["should_delivered"] == hist_c0[0]["should_delivered"]
          and hist_c[0]["quoted_on"] == "2026-11-10", str(hist_c))
    call = _rpc(c)
    hm, hw = call("quote_history_of", code="MU25A1"), c.get("/api/quotes/history", params={"code": "MU25A1"}).json()
    qm, qw = call("quotes_to_requote"), c.get("/api/quotes/requote").json()
    check(f"{k} the assistant's quote_history_of and quotes_to_requote give what the pages give; an unknown code is 404",
          hm == hw and qm == qw and c.get("/api/quotes/history", params={"code": "MU-NO-SUCH"}).status_code == 404, "")


# ------------------------------------------------------------------ club orders to the next band
def club(c, cs, check):
    s = setup(c, cs)
    k = "Part F2.5, club orders:"
    by = s["by"]
    d = c.get("/api/club").json()
    mine = {(x["items_group"], x["mill"]): x for x in d["clubs"] if x["mill"] in (MILL_A, MILL_B, MILL_C)}
    g1 = by[("MU25A1", MILL_A)]["items_group"]
    a, b = mine.get((g1, MILL_A)), mine.get((g1, MILL_B))
    check(f"{k} two fabrics of one Items group from one mill whose metres together reach a better order size: MILL_A's MU25A1 (600 m) and "
          "MU25A2 (500 m), 1,100 m together, both from below 1,000 m to 1,000 to 3,000 m; MILL_B's 1,500 + 900 m, MU25B1 moves; a mill's "
          "single fabric of a group is no club",
          a is not None and b is not None and len(mine) == 2 and a["metres"] == 1100 and a["band_club"] == "1,000 to 3,000 m"
          and [(x["code"], x["band_alone"], x["moves"]) for x in a["codes"]] == [("MU25A1", "Below 1,000 m", True), ("MU25A2", "Below 1,000 m", True)]
          and [(x["code"], x["moves"]) for x in b["codes"]] == [("MU25A1", False), ("MU25B1", True)] and a["field"] == "Order size",
          json.dumps(list(mine.values()), default=str)[:800])
    if not (a and b):
        return
    r_a1, r_b1 = by[("MU25A1", MILL_A)], by[("MU25B1", MILL_B)]
    x = a["codes"][0]
    together = by[("MU25A1", MILL_B)]["should"]           # the same construction costed at 1,000 to 3,000 m (MILL_B's quote of it)
    check(f"{k} alone is the should-cost at its own band (the row's own should-cost, below 1,000 m); together the should-cost at the club's band "
          "(MILL_B's MU25A1, quoted at 1,000 to 3,000 m); the saving a metre and on the metres",
          x["should_alone"] == round(r_a1["should"], 2) and x["should_club"] == round(together, 2) and abs(x["saving_per_m"] - (r_a1["should"] - together)) < 0.011 and x["saving_per_m"] > 0
          and x["saving"] == round(x["saving_per_m"] * 600) and b["codes"][1]["should_alone"] == round(r_b1["should"], 2)
          and _exp("club_a", (x["should_alone"], x["should_club"], x["saving_per_m"], a["saving_sure"], a["saving_unsure"])),
          json.dumps([x, a["saving_sure"], a["saving_unsure"]]))
    sure = lambda cl: round(sum(y["saving"] for y in cl["codes"] if y["sure"]))
    unsure = lambda cl: round(sum(y["saving"] for y in cl["codes"] if not y["sure"]))
    check(f"{k} the rupees it saves, sure and unsure apart (never one figure), and which band is next",
          a["saving_sure"] == sure(a) and a["saving_unsure"] == unsure(a) and d["saving_sure"] == sum(cl["saving_sure"] for cl in d["clubs"])
          and a["next_band"] == {"band": "3,000 m and above", "short_by": 1900} and "conversion only" in a["words"],
          json.dumps({kk: a[kk] for kk in ("saving_sure", "saving_unsure", "next_band")}))
    # fix 8 (F2.5 cold review): the same mill's order typed twice under two codes counts its metres once
    from rules import club as cl_
    ra2 = by[("MU25A2", MILL_A)]
    here = {"MU25A1", "MU25A2"}
    check(f"{k} a fabric repeating another of the club (the same mill's order twice: duplicate_of, same mill only) is left out, its "
          "metres counted once; a repeat of an older quote of its own code (already left out by the latest) or of a code not in the club is not",
          cl_.same_order(dict(r_a1, duplicate_of="MU25A2"), here) == "MU25A2" and cl_.same_order(dict(ra2, duplicate_of="MU25A2"), here) is None
          and cl_.same_order(dict(r_a1, duplicate_of="MU25ZZ"), here) is None and cl_.same_order(dict(r_a1, duplicate_of=None), here) is None, "")
    one = c.get("/api/club", params={"group": g1}).json()
    check(f"{k} one Items group's clubs (the group page's link): only that group's", one["clubs"] and all(cl["items_group"] == g1 for cl in one["clubs"]), str(one["count"]))
    call = _rpc(c)
    check(f"{k} the assistant's club_orders gives what GET /api/club gives", call("club_orders", group=g1) == one, "")


# ------------------------------------------------------------------ the assistant part (its own process and data)
def assistant(call, web, check, tag, AI):
    """meeting_agreed_prices, called for real, as the meeting sheet's Save does (check_server.py's assistant part)."""
    mills = call("meeting_sheet_mills")["mills"]
    m = next((x for x in mills if x["mill"] == "Check Mills"), mills[0] if mills else None)
    sh = call("meeting_sheet", mill=m["mill_key"]) if m else {}
    row = next((x for x in sh.get("rows", []) if x.get("quote")), None)
    got = call("meeting_agreed_prices", mill=m["mill_key"], stamp=sh.get("stamp", ""), prices={row["key"]: round(row["quote"] - 5, 2)}) if row else {}
    steps = web("GET", "/api/negotiations").json()["items"].get(row["tracker_key"], {}).get("events", []) if row else []
    check(tag + "Part F2.5: meeting_agreed_prices keeps an agreed price as the meeting sheet does (an Agreed step in the tracker, recorded as "
                "\"AI assistant\")", got.get("recorded_as") == AI and got.get("saved") and any(e["kind"] == "Agreed" and e["by"] == AI for e in steps),
          str(got)[:300])
