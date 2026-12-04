"""check_server.py's part "p1" (part P1, GP's decision of 4 Dec 2026: "figures a buyer can trust in a meeting"): one mill one
record (a supplier written SAP's way joins its purchase mill), one cost basis per fabric (should-cost + freight, against the
quote delivered without GST), reconciled totals (one definition, rules/quote_totals.py, older quotes in none), an honest
quote comparison (the Lowest badge, the rivals not counted, the walk-away capped at the top of the range, Firm's words beside
a placeholder rate), and the migration that re-keys the stored mill keys (db/070_one_mill_key.sql). Run inside
check_server.py's suite (TAGS.unit("p1")) on its TestClient `c`.

Every mill and fabric here is made up (checks/fixtures/made_up.py's mills, checks/negotiate_checks.py's sheets, and the two
sheets below). Each figure is set against one worked out apart: the rows Right cost lists, sums done here."""
import json
import os

from checks import negotiate_checks as f25

MILL_X, MILL_Y = "MU Only Looms", "MU Slip Two"            # one construction no sure rival quotes; a rival typed wrong
G4 = dict(EPI=150, PPI=100)                                  # a construction no other check quotes
CODE_SAP, CODE_X, CODE_Y = "P1SAP01", "P1G4X1", "P1G4Y1"


def _rows(c, cs, until=lambda d: True):
    return cs._ready_costs(c, until=until)["rows"]


def setup(c, cs):
    """F2.5's made-up sheets, and three more: a quote from a mill of the made-up purchases written SAP's way (vendor number and
    runs of spaces), and two of a construction of their own (MILL_X's, and MILL_Y's typed wrong at Rs 20)."""
    s = f25.setup(c, cs)
    base = dict(cs.masters.EXAMPLE_ROW)
    sap = cs.made_up.MILLS[1]                   # "1290002    TUNGA COTTON MILLS"

    def row(code, mill, price, metres, g):
        return dict(base, **{"Fabric code": code, "Supplier": mill, "Quoted price (Rs/m)": price, "Order quantity (m)": metres}, **g)
    ups = [f25._upload(c, "p1_sap.xlsx", [row(CODE_SAP, sap, 230, 800, dict(EPI=128, PPI=76))], sap),
           f25._upload(c, "p1_only.xlsx", [row(CODE_X, MILL_X, 240, 700, G4)], MILL_X),
           f25._upload(c, "p1_slip.xlsx", [row(CODE_Y, MILL_Y, 20, 700, G4)], MILL_Y)]
    rows = _rows(c, cs, until=lambda d: all(any(r.get("upload_id") == u for r in d["rows"]) for u in ups if u))
    by = {r["code"]: r for r in rows if r["source"] == "Fabric list" and r.get("upload_id") in ups}
    return dict(s, p1=by, sap=sap, rows=rows)


def run(c, check, cs):
    from rules import mills, quote_totals, rightcost
    k = "P1:"
    s = setup(c, cs)
    rows, by, sap = s["rows"], s["p1"], s["sap"]
    key_ = lambda r: f"Fabric list|{r['id']}"

    # ---------------------------------------------------------------- 1. one mill, one record
    q = by.get(CODE_SAP) or {}
    mk = mills.mill_key("Tunga Cotton Mills")
    po = [r for r in rows if r["source"] == "Purchase orders" and r.get("mill") == mk]
    check(f"{k} mill_key strips SAP's vendor number: '{sap}' and 'Tunga Cotton Mills' are one mill; the name shown has no vendor number "
          "and no runs of spaces",
          mills.mill_key(sap) == mk == mills.mill_key("TUNGA  COTTON MILLS") and mills.display_name(sap) == "Tunga Cotton Mills"
          and mills.plain_name("  1290002   X") == "X", json.dumps([mills.mill_key(sap), mk, mills.display_name(sap)]))
    check(f"{k} a quote whose supplier is written SAP's way joins its purchase mill: one key, and the purchase side's name on screen",
          q.get("mill") == mk and po and q.get("supplier") == po[0]["supplier"] and "1290002" not in str(q.get("supplier")) and "  " not in str(q.get("supplier"))
          and q.get("supplier_written") == sap,
          json.dumps({"quote": [q.get("mill"), q.get("supplier"), q.get("supplier_written")], "purchases": len(po), "po_name": po[0]["supplier"] if po else None}))
    sups = c.get("/api/suppliers").json()
    sups = sups["suppliers"]
    mine = [x for x in sups if x.get("key") == mk]
    page_sap, page_plain = c.get("/api/supplier", params={"mill": sap}), c.get("/api/supplier", params={"mill": "Tunga Cotton Mills"})
    meet_sap, meet_plain = c.get("/api/meeting", params={"mill": sap}), c.get("/api/meeting", params={"mill": mk})
    chooser = [x for x in c.get("/api/meeting/mills").json()["mills"] if x["mill_key"] == mk]
    lad = c.get("/api/walkaway", params={"key": key_(q)}).json()["rows"] if q else []
    desk = [d for d in c.get("/api/desk").json()["rows"] if d.get("mill_key") == mk]
    check(f"{k} one supplier for the mill (bought and quoted on one line); its page and the meeting sheet answer 200 for either spelling; "
          "the meeting sheet's chooser, the walk-away and the desk use the same key and name",
          len(mine) == 1 and mine[0]["bought"] >= 1 and mine[0]["quoted"] >= 1 and "1290002" not in mine[0]["name"]
          and not [x for x in sups if "1290002" in str(x.get("name"))]
          and page_sap.status_code == page_plain.status_code == 200 and meet_sap.status_code == meet_plain.status_code == 200
          and meet_sap.json()["mill_key"] == meet_plain.json()["mill_key"] == mk and CODE_SAP in [x["code"] for x in meet_sap.json()["rows"]]
          and len(chooser) == 1 and chooser[0]["mill"] == q.get("supplier") and lad and lad[0]["mill_key"] == mk and lad[0]["mill"] == q.get("supplier")
          and desk and all(d["mill"] == q.get("supplier") for d in desk),
          json.dumps({"suppliers": [(x.get("key"), x.get("name"), x.get("bought"), x.get("quoted")) for x in mine], "pages": [page_sap.status_code, page_plain.status_code],
                      "meeting": [meet_sap.status_code, meet_plain.status_code], "chooser": chooser, "desk": [(d.get("mill_key"), d.get("mill")) for d in desk]}, default=str)[:700])
    check(f"{k} every mill is shown by one name: no quote row's name carries a vendor number or a run of spaces, and one key has one name",
          all(not mills.VENDOR_NO.match(str(r.get("supplier") or "")) and "  " not in str(r.get("supplier") or "") for r in rows if r["source"] == "Fabric list")
          and all(len({r["supplier"] for r in rows if r.get("mill") == m_ and r["source"] == "Fabric list"}) == 1
                  for m_ in {r.get("mill") for r in rows if r["source"] == "Fabric list" and r.get("mill")}),
          str(sorted({r.get("supplier") for r in rows if r["source"] == "Fabric list"})[:12]))

    # the migration: old keys stored with a vendor number join the same mill; run twice, nothing more changes
    import store
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "db", "070_one_mill_key.sql")
    st = store.get()
    now = "2026-12-04T00:00:00"
    with st.tx(write="migrate") as cur:
        for g_, k_, m_ in (("P1-MIG", "1290099 mu migr", "1290099    MU MIGR"), ("P1-MIG2", "1290098 mu twin", "1290098    MU TWIN"), ("P1-MIG2", "mu twin", "MU TWIN")):
            cur.run("INSERT INTO nego_desk (items_group, mill_key, mill, created_at, updated_at) VALUES (%s, %s, %s, %s, %s)", (g_, k_, m_, now, now))
        cur.run("INSERT INTO quote_history (quote_id, code, mill_key, mill, recorded_at) VALUES (%s, %s, %s, %s, %s)",
                ("p1-mig-1", "P1MIG", "1290099 mu migr", "1290099    MU MIGR", now))
    snap = lambda: st._read(lambda cur: (sorted(tuple(x) for x in cur.all("SELECT items_group, mill_key, mill FROM nego_desk WHERE items_group LIKE 'P1-MIG%%'")),
                                         list(cur.one("SELECT mill_key, mill FROM quote_history WHERE quote_id = 'p1-mig-1'"))))
    got = []
    for _ in range(2):
        with st.tx(write="migrate") as cur:
            for stmt in st._sql_file(path):
                cur.run(stmt)
        got.append(snap())
    # both rows of the pair whose new key was taken are still on the Negotiation desk, each as it was: nothing lost
    twins = sorted((d["mill_key"], d["mill"]) for d in c.get("/api/desk").json()["rows"] if d["items_group"] == "P1-MIG2")
    got.append(twins)
    with st.tx(write="migrate") as cur:
        cur.run("DELETE FROM nego_desk WHERE items_group LIKE 'P1-MIG%%'")
        cur.run("DELETE FROM quote_history WHERE quote_id = 'p1-mig-1'")
    check(f"{k} db/070_one_mill_key.sql re-keys a stored key with a vendor number to the key mill_key gives now, cleans the name shown, "
          "leaves a row whose new key is taken as it was (nothing deleted: the desk shows both rows), and a second run changes nothing",
          got[0] == got[1] and got[2] == [("1290098 mu twin", "1290098    MU TWIN"), ("mu twin", "MU TWIN")] and got[0][0] == [("P1-MIG", mills.mill_key("1290099    MU MIGR"), "MU MIGR"), ("P1-MIG2", "1290098 mu twin", "1290098    MU TWIN"),
                                              ("P1-MIG2", "mu twin", "MU TWIN")] and got[0][1] == [mills.mill_key("1290099 MU MIGR"), "MU MIGR"],
          json.dumps(got))

    # ---------------------------------------------------------------- 2. one cost basis per fabric
    fl = [r for r in rows if r["source"] == "Fabric list" and r.get("gap_pct") is not None and r.get("should_delivered")]
    off = [(r["code"], r["gap_pct"], r["price"], r["should_delivered"]) for r in fl
           if abs(r["gap_pct"] - (r["price"] - r["should_delivered"]) / r["should_delivered"] * 100) > 0.051
           or abs(r["should_delivered"] - (r["should"] + (r.get("freight") or 0))) > 0.011
           or r.get("basis_label") != ("should-cost + freight" if (r.get("freight") or 0) > 0 else "should-cost")]
    check(f"{k} the card's gap is (quote - basis) / basis, the basis should-cost + freight (labelled; should-cost alone only where freight is 0), "
          f"on every quote ({len(fl)})", fl and not off, str(off[:3]))
    a1 = s["by"][("MU25A1", f25.MILL_A)]
    a1 = next(r for r in rows if r["source"] == "Fabric list" and str(r["id"]) == str(a1["id"]))
    b_ = c.get("/api/costs/brief", params={"key": key_(a1)}).json()
    w_ = c.get("/api/walkaway", params={"key": key_(a1)}).json()["rows"][0]
    sh = next(x for x in c.get("/api/meeting", params={"mill": f25.MILL_A}).json()["rows"] if x["code"] == "MU25A1")
    at = c.get("/api/costs/brief", params={"key": key_(a1), "price": "230"}).json()
    check(f"{k} the brief is the ladder: one opening and aim per fabric on should-cost + freight (the Item tab's brief, the walk-away, the "
          "meeting sheet and the card agree), the Rs above the top of the range once, from the server; at another price the same basis",
          b_["basis_label"] == a1["basis_label"] and b_["should_delivered"] == a1["should_delivered"] == w_["should_delivered"] == sh["should_delivered"]
          and b_["brief"]["settle_up_to"] == w_["top_of_range"] == a1["top_of_range"] and b_["brief"]["open_at"] == w_["opening"] == a1["open_at"] == sh["opening"]
          and b_["above_range_rs"] == w_["above_range_rs"] == a1["above_range_rs"] == sh["above_range_rs"]
          and b_["above_should_rs"] == round(a1["excess"]) and at["price"] == 230.0 and at["should_delivered"] == a1["should_delivered"]
          and at["brief"]["settle_up_to"] == b_["brief"]["settle_up_to"],
          json.dumps({"brief": [b_.get("should_delivered"), (b_.get("brief") or {}).get("open_at"), (b_.get("brief") or {}).get("settle_up_to"), b_.get("above_range_rs")],
                      "ladder": [w_.get("should_delivered"), w_.get("opening"), w_.get("top_of_range"), w_.get("above_range_rs")],
                      "row": [a1.get("should_delivered"), a1.get("open_at"), a1.get("top_of_range"), a1.get("above_range_rs")],
                      "sheet": [sh.get("opening"), sh.get("above_range_rs")]}, default=str))
    bad = [c.get("/api/costs/brief", params=p_).status_code for p_ in ({"key": "Fabric list|nope"}, {"key": key_(a1), "price": "nan"}, {"key": key_(a1), "price": "-3"})]
    check(f"{k} the brief's address: an unknown fabric 404, a price not a number above zero 400", bad == [404, 400, 400], str(bad))

    # ---------------------------------------------------------------- 3. reconciled totals
    old = next(r for r in rows if r["source"] == "Fabric list" and str(r["id"]) == str(s["old"]["id"]))
    check(f"{k} an older quote (MILL_A's first MU25A1 at Rs 260, replaced by Rs 255) is in no total and says so in words",
          old.get("tally") == quote_totals.OLDER and str(old.get("replaced_words")).startswith("Older quote, replaced by Rs 255.00 on ")
          and old["replaced_by"]["key"] == key_(a1) and a1.get("tally") != quote_totals.OLDER, json.dumps([old.get("tally"), old.get("replaced_words")]))
    calc = c.get("/api/calculator").json()
    t, ms = calc["kpis"], calc["mills"]
    home = c.get("/api/alerts").json()["totals"]
    fls = [r for r in rows if r["source"] == "Fabric list"]
    tiles = quote_totals.TILE
    listed = lambda tile: [r for r in fls if r.get("tally") in tiles[tile]]
    near = lambda a, b, n: a is not None and b is not None and abs(a - b) <= n / 2 + 0.5        # whole rupees on n rows
    sums = {"quoted": len(listed("quoted")), "above_sure": len(listed("above_sure")), "older": len(listed("older")),
            "rs_above_range_sure": sum(r.get("above_range_rs") or 0 for r in listed("above_sure")),
            "rs_above_range_unsure": sum(r.get("above_range_rs") or 0 for r in listed("above_unsure"))}
    mills_sum = {kk: sum(m_.get(kk) or 0 for m_ in ms) for kk in ("quoted", "above_sure", "older", "rs_above_range_sure", "rs_above_range_unsure")}
    check(f"{k} the cards = the Mills tab = Home = the sum over the rows each card opens (its \"In the totals\" filter), older quotes in none",
          all(t[kk] == sums[kk] == mills_sum[kk] for kk in ("quoted", "above_sure", "older"))
          and all(near(t[kk], sums[kk], len(fls)) and near(t[kk], mills_sum[kk], len(ms)) for kk in ("rs_above_range_sure", "rs_above_range_unsure"))
          and all(home[kk] == t[kk] for kk in ("quoted", "above", "above_sure", "rs_above_range_sure", "rs_above_range_unsure", "rs_above_should_sure", "older"))
          and t["older"] >= 1 and t["stake_firm"] == t["rs_above_should_sure"],
          json.dumps({"cards": {kk: t.get(kk) for kk in sums}, "rows": sums, "mills": mills_sum, "home": home}, default=str)[:800])
    dk = [d for d in c.get("/api/desk").json()["rows"] if d.get("live")]
    # (the desk leaves a blend costed on rates not confirmed yet out of every sum, main's Blends: so does this sum)
    cur_g = [r for r in quote_totals.current(fls) if r.get("items_group") and r.get("mill") and not rightcost.blend_unsure(r)]
    tg = quote_totals.totals(cur_g)
    check(f"{k} the desk counts by the same rule: its Rs above the top of the range and above should-cost + freight (sure, and unsure apart) "
          "add up to the totals of the current quotes it groups",
          near(sum(d.get("rs_above_range") or 0 for d in dk), tg["rs_above_range_sure"], len(dk)) and near(sum(d.get("stake") or 0 for d in dk), tg["rs_above_should_sure"], len(dk))
          and near(sum(d.get("stake_unsure") or 0 for d in dk), tg["rs_above_should_unsure"], len(dk)),
          json.dumps([sum(d.get("rs_above_range") or 0 for d in dk), sum(d.get("stake") or 0 for d in dk), sum(d.get("stake_unsure") or 0 for d in dk),
                      tg["rs_above_range_sure"], tg["rs_above_should_sure"], tg["rs_above_should_unsure"]]))
    sha = c.get("/api/meeting", params={"mill": f25.MILL_A}).json()
    ma = next((m_ for m_ in ms if m_["key"] == mills.mill_key(f25.MILL_A)), {})
    check(f"{k} the meeting sheet's Rs above the top of the range is the Mills tab's for the mill (sure, and unsure apart)",
          sha["above_range_sure"] == ma.get("rs_above_range_sure") and sha["above_range_unsure"] == ma.get("rs_above_range_unsure"),
          json.dumps([sha["above_range_sure"], sha["above_range_unsure"], ma.get("rs_above_range_sure"), ma.get("rs_above_range_unsure")]))

    # ---------------------------------------------------------------- 4. honest quote comparison
    qa = c.get("/api/costs/quotes", params={"key": key_(a1)}).json()
    lows = [x for x in qa["quotes"] if x.get("lowest")]
    counted = [x for x in qa["quotes"] if x.get("counts") and x.get("price") is not None]
    check(f"{k} the Lowest badge sits on the cheapest quote that counts, never on a higher price; a cheaper quote set aside (MILL_E's Rs 24 "
          "typing slip) makes it \"Lowest that counts\", and says why",
          len(lows) == 1 and all(lows[0]["price"] <= x["price"] for x in counted) and lows[0]["lowest_label"] == "Lowest that counts"
          and "set aside below" in str(lows[0].get("lowest_words")) and qa["lowest"]["label"] == "Lowest that counts" and qa["set_aside"] >= 1,
          json.dumps([(x.get("mill"), x.get("price"), x.get("counts"), x.get("lowest_label")) for x in qa["quotes"]])[:600])
    x_ = by.get(CODE_X) or {}
    qx = c.get("/api/costs/quotes", params={"key": key_(x_)}).json() if x_ else {"quotes": []}
    lx = c.get("/api/walkaway", params={"key": key_(x_)}).json()["rows"][0] if x_ else {}
    check(f"{k} no other quote the tool is sure of: no Lowest badge on the one quote that counts, and no false \"No other mill quotes this "
          "construction\": it says how many unsure quotes from how many mills are below, not counted",
          qx.get("lowest") is None and not [x for x in qx["quotes"] if x.get("lowest")] and qx.get("counted") == sum(1 for x in qx["quotes"] if x.get("counts")) <= 1 and qx.get("set_aside") == 1
          and str(qx.get("summary")).startswith("No other quote the tool is sure of; 1 unsure quote from 1 mill below")
          and "No other quote the tool is sure of; 1 unsure quote from 1 mill below" in str(lx.get("words")) and "No other mill quotes" not in str(lx.get("words"))
          and lx.get("walk_from", {}).get("not_counted_n") == 1,
          json.dumps({"counted": qx.get("counted"), "set_aside": qx.get("set_aside"), "lowest": qx.get("lowest"),
                      "quotes": [(x.get("mill"), x.get("price"), x.get("counts"), x.get("unsure_why"), x.get("lowest")) for x in qx["quotes"]],
                      "n": lx.get("walk_from", {}).get("not_counted_n"), "summary": qx.get("summary"), "words": lx.get("words")})[:900])
    check(f"{k} a cheaper rival not counted is named with why: \"Rival offers Rs 20.00 (not counted: ...)\" (MILL_Y's typing slip)",
          str(lx.get("words", "")).startswith("Rival offers Rs 20.00 (not counted: ")
          and lx["walk_from"]["cheaper_not_counted"]["price"] == 20.0 and lx["walk_from"]["cheaper_not_counted"]["mill"] == MILL_Y, str(lx.get("words"))[:400])
    d_a1 = next(r for r in rows if r["source"] == "Fabric list" and str(r["id"]) == str(s["by"][("MU25A1", f25.MILL_D)]["id"]))
    check(f"{k} the rival used is itself above its range (MILL_D's Rs 245, {d_a1.get('band')}): the walk-away stops at the top of the range, "
          "and says why",
          d_a1["band"] in quote_totals.ABOVE and w_["walk_from"]["mill"] == f25.MILL_D and w_["walk_from"].get("over_range") is True
          and w_["walk_away"] == w_["aim"] == w_["top_of_range"] and "above the top of its own range" in w_["words"],
          json.dumps({kk: w_.get(kk) for kk in ("opening", "aim", "walk_away", "top_of_range", "words")}, default=str)[:600])
    from rules import walkaway as wk
    ctx = wk.rival_context()
    rk = {key_(r): r for r in fls}
    agree = [(x["mill"], x["code"], x["counts"]) for x in qa["quotes"] + qx["quotes"] if (wk.rival_test(rk[x["key"]], *ctx) is None) != x["counts"]]
    in_ladder = {y["key"] for y in w_["walk_from"].get("not_counted") or []} | {y["key"] for y in lx.get("walk_from", {}).get("not_counted") or []}
    check(f"{k} walkaway.rival_test is the one rule for which quotes count: the quotes compared count exactly where it says so, and the "
          "ladders list as not counted only quotes it never counts",
          not agree and in_ladder and all(wk.rival_test(rk[kk], *ctx) is not None for kk in in_ladder), str(agree))

    # Firm beside placeholder rates, in words
    cfg_ = __import__("rules.app_settings", fromlist=["values"]).values()
    # a1's own row with a small gap (no "few purchases behind a large gap"), its placeholders as each case gives them
    plain = dict({kk: v for kk, v in a1.items() if kk not in ("placeholders", "placeholder_why", "why_unsure", "ask_first", "route_note")}, gap_pct=5.0)
    one = rightcost.trust(dict(plain, placeholders="Weaving rate"), cfg=cfg_)
    two = rightcost.trust(dict(plain, placeholders="Weaving rate, Sizing rate"), cfg=cfg_)
    none_ = rightcost.trust(dict(plain), cfg=cfg_)
    firm_ph = [r for r in rows if (r.get("trust") or {}).get("level") == "firm" and str(r.get("placeholders") or "").strip()]
    check(f"{k} \"Firm\" beside placeholder rates gets words: \"1 placeholder rate, does not change the advice\" (and why, from the brief); "
          f"none without a placeholder; every firm row with one has them ({len(firm_ph)})",
          one["label"] == "Firm" and one["note"] == "1 placeholder rate, does not change the advice" and "not change" in one["note_why"]
          and two["note"] == "2 placeholder rates, does not change the advice" and "note" not in none_
          and all(r["trust"].get("note", "").endswith("does not change the advice") for r in firm_ph), json.dumps([one, two, none_])[:500])

    # the assistant's tools give the same reconciled figures
    call = f25._rpc(c)
    ov = call("calculator_overview")
    tb = call("fabric_brief_at_price", key=key_(a1))
    ff = call("find_fabrics", search="MU25A1")
    frow = next((r_ for r_ in (ff.get("rows") or ff.get("fabrics") or []) if r_.get("key") == key_(old)), {})
    check(f"{k} the assistant's tools give the same reconciled figures: the tiles, the brief, and an older quote said as one",
          (ov.get("kpis") or ov.get("tiles") or {}).get("rs_above_range_sure") == t["rs_above_range_sure"] and tb == b_
          and (not frow or str(frow.get("older_quote")).startswith("Older quote, replaced by")),
          json.dumps({"overview": str(ov)[:200], "brief_same": tb == b_, "find": frow.get("older_quote")}, default=str))
