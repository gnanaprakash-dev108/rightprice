"""check_server.py's part "p1" (part P1, GP's decision of 4 Dec 2026: "figures a buyer can trust in a meeting"): one mill one
record (a supplier written SAP's way joins its purchase mill), one cost basis per fabric (should-cost + freight, against the
quote delivered without GST), reconciled totals (one definition, rules/quote_totals.py, older quotes in none), an honest
quote comparison (the Lowest badge, the rivals not counted, the walk-away capped at the top of the range, Firm's words beside
a placeholder rate), and the one-time step that re-keys the stored mill keys (rules/mill_rekey.py). Run inside
check_server.py's suite (TAGS.unit("p1")) on its TestClient `c`.

Every mill and fabric here is made up (checks/fixtures/made_up.py's mills, checks/negotiate_checks.py's sheets, and the two
sheets below). Each figure is set against one worked out apart: the rows Right cost lists, sums done here."""
import json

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
    from rules import freight
    sp = freight.split_supplier("1200094    786 MU WEAVES")
    gaps = {"one space": " ", "a no-break space": "\u00a0", "a tab": "\t", "two spaces": "  "}
    split = {w: mills.split_vendor(f"1200094{g}MU ONE LOOMS") for w, g in gaps.items()}
    check(f"{k} a vendor number is five digits or more then whitespace (one space, a no-break space, a tab, two spaces: each "
          "stripped, once, on every side); a name starting with a shorter number keeps it: '786 MU Weaves' and '999 MU Weaves' are "
          "two mills, '555 MU Mills Ltd' keeps its number, '1200094    786 MU WEAVES' is '786 mu weave' on the purchase side and on a "
          "quote alike, and stripping again changes nothing",
          all(v == ("1200094", "MU ONE LOOMS") for v in split.values())
          and len({mills.mill_key(f"1200094{g}MU ONE LOOMS") for g in gaps.values()} | {mills.mill_key("MU One Looms")}) == 1
          and mills.mill_key("786 MU Weaves") != mills.mill_key("999 MU Weaves") and mills.mill_key("786 MU Weaves") == "786 mu weave"
          and mills.mill_key("555 MU Mills Ltd") == "555 mu" and mills.mill_key("4-MU Star Fabrics") == "4 mu star fabric"
          and mills.mill_key("1291088-MU KELLEY") == "1291088 mu kelley"
          and mills.mill_key("1200094    786 MU WEAVES") == sp[2] == "786 mu weave" == mills.mill_key(sp[1])
          and sp[:2] == ("1200094", "786 Mu Weaves") and mills.plain_name(mills.plain_name("1200094    786 MU WEAVES")) == "786 MU WEAVES",
          json.dumps({"split": split, "keys": [mills.mill_key(n_) for n_ in ("786 MU Weaves", "999 MU Weaves", "555 MU Mills Ltd", "1200094    786 MU WEAVES")],
                      "freight": list(sp)}))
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

    # the one-time re-key (rules/mill_rekey.py: mills.mill_key itself, not a pattern of its own): keys stored with a vendor
    # number join the same mill; one mill under two vendor numbers merges into one row (history kept, audited); a name that
    # merely starts with a number or has punctuation after its digits stays; run again, nothing changes; an error leaves
    # every key as it was and the app up
    import store
    from rules import mill_rekey
    st = store.get()
    old, new_ = "2026-12-01T00:00:00", "2026-12-03T00:00:00"
    ids = {}
    with st.tx(write="migrate") as cur:
        def desk(g_, name, at, remarks="", status="Open", step="Sourcing leads", price=None):
            cur.run("INSERT INTO nego_desk (items_group, mill_key, mill, remarks, status, step, agreed_price, created_at, updated_at) "
                    "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)", (g_, mills._mill_base(name, strip=False), name, remarks, status, step, price, at, at))
            return cur.one("SELECT id FROM nego_desk WHERE items_group = %s AND mill = %s", (g_, name))[0]
        ids["migr"] = desk("P1-MIG", "1290099    MU MIGR", old)
        ids["twin_a"] = desk("P1-MIG2", "1290098    MU TWIN", old, "asked for the break-up")      # older, with a note
        ids["twin_b"] = desk("P1-MIG2", "1290097\tMU TWIN", new_)                                  # newest: kept
        ids["twin_p"] = desk("P1-MIG2", "MU TWIN", "2026-11-30T00:00:00")                          # already under the new key
        # an Agreed row under the old key, and a fresh Open row under the new key (as desk.sync makes one after a first run that
        # failed): the merged row is the Agreed one, with its price
        ids["agreed"] = desk("P1-MIG5", "1290095    MU AGREE", old, status="Agreed", step="Confirm", price=222.5)
        ids["fresh"] = desk("P1-MIG5", "Mu Agree", new_)
        for d_ in ("agreed", "fresh"):
            cur.run("INSERT INTO nego_desk_change (desk_id, at, by_whom, what, old, new) VALUES (%s, %s, 'p1 check', 'status', '', %s)", (ids[d_], old, d_))
        for n_ in ("1291088-MU KELLEY", "4-MU Star Fabrics", "786 MU Weaves", "999 MU Weaves"):
            ids[n_] = desk("P1-MIG3", n_, old)
        for d_ in ("twin_a", "twin_b", "twin_p"):
            cur.run("INSERT INTO nego_desk_change (desk_id, at, by_whom, what, old, new) VALUES (%s, %s, 'p1 check', 'status', 'Open', %s)", (ids[d_], old, d_))
        for name, at, d_ in (("1290098    MU TWIN", old, "twin_a"), ("1290097    MU TWIN", new_, "twin_b")):
            cur.run("INSERT INTO plan_purchase (fabric_code, mill_key, mill, desk_id, added_at, updated_at) VALUES ('P1MIGC', %s, %s, %s, %s, %s)",
                    (mills._mill_base(name, strip=False), name, ids[d_], at, at))
            pid = cur.one("SELECT id FROM plan_purchase WHERE fabric_code = 'P1MIGC' AND mill = %s", (name,))[0]
            cur.run("INSERT INTO plan_purchase_change (plan_id, at, by_whom, what, old, new) VALUES (%s, %s, 'p1 check', 'price', '', %s)", (pid, at, d_))
        for name, at, m_ in (("1290098    MU TWIN", old, '{"price": "older"}'), ("1290097    MU TWIN", new_, '{"price": "newer"}')):
            cur.run("INSERT INTO calc_mapping (mill_key, mill, mapping, saved_at) VALUES (%s, %s, %s, %s)", (mills._mill_base(name, strip=False), name, m_, at))
        for i_, name in enumerate(("1290098    MU TWIN", "1290097    MU TWIN")):
            cur.run("INSERT INTO quote_history (quote_id, code, mill_key, mill, recorded_at) VALUES (%s, 'P1MIG', %s, %s, %s)",
                    (f"p1-mig-{i_}", mills._mill_base(name, strip=False), name, old))
            cur.run("INSERT INTO mill_rate_card (mill_key, mill, at) VALUES (%s, %s, %s)", (mills._mill_base(name, strip=False), name, f"p1-mig-{i_}"))
    twin = mills.mill_key("MU TWIN")

    def snap(cur):
        g = lambda sql, *a: [tuple(x) for x in cur.all(sql, a)]
        return {"desk": g("SELECT id, items_group, mill_key, mill, remarks FROM nego_desk WHERE items_group LIKE 'P1-MIG%%' ORDER BY id"),
                "desk_changes": g("SELECT desk_id, by_whom, what, new FROM nego_desk_change WHERE desk_id IN (SELECT id FROM nego_desk WHERE items_group LIKE 'P1-MIG%%') ORDER BY id"),
                "plan": g("SELECT p.id, p.mill_key, p.mill, p.desk_id FROM plan_purchase p WHERE fabric_code = 'P1MIGC' ORDER BY id"),
                "plan_changes": g("SELECT c.what, c.new FROM plan_purchase_change c JOIN plan_purchase p ON p.id = c.plan_id WHERE p.fabric_code = 'P1MIGC' ORDER BY c.id"),
                "maps": g("SELECT mill_key, mill, mapping FROM calc_mapping WHERE mill_key LIKE '%%mu twin' ORDER BY mill_key"),
                "history": g("SELECT mill_key, mill FROM quote_history WHERE quote_id LIKE 'p1-mig-%%' ORDER BY quote_id"),
                "cards": g("SELECT mill_key, mill FROM mill_rate_card WHERE at LIKE 'p1-mig-%%' ORDER BY at")}
    with st.tx(write="migrate") as cur:
        audit0 = cur.one("SELECT COALESCE(MAX(id), 0) FROM audit_log")[0]
        done1 = mill_rekey.rekey(cur)
        after1 = snap(cur)
        agreed = [tuple(x) for x in cur.all("SELECT id, mill_key, status, step, agreed_price FROM nego_desk WHERE items_group = 'P1-MIG5'")]
        agreed_hist = sorted(x[0] for x in cur.all("SELECT new FROM nego_desk_change WHERE desk_id = %s AND what = 'status'", (ids["agreed"],)))
        merged_at = [x[0] for x in cur.all("SELECT at FROM nego_desk_change WHERE desk_id = %s AND what = 'merged'", (ids["agreed"],))]
        audit = [tuple(x) for x in cur.all("SELECT entity, entity_id, action FROM audit_log WHERE id > %s AND who = %s", (audit0, mill_rekey.WHO))]
        done2 = mill_rekey.rekey(cur)
        after2 = snap(cur)
    check(f"{k} the re-key keeps the desk row that got furthest: an Agreed row under the old key and a fresh Open row under the new key "
          "(as the desk makes after a first run that failed) merge into the Agreed row, with its step and agreed price, and both rows' "
          "history; the 'merged' line timed as the app writes times",
          agreed == [(ids["agreed"], mills.mill_key("Mu Agree"), "Agreed", "Confirm", 222.5)] and agreed_hist == ["agreed", "fresh"]
          and len(merged_at) == 1 and len(merged_at[0]) == 19 and merged_at[0][10] == "T",
          json.dumps({"agreed": agreed, "history": agreed_hist, "merged_at": merged_at}, default=str))
    kept = [d for d in after1["desk"] if d[1] == "P1-MIG2"]
    others = {d[3]: d[2] for d in after1["desk"] if d[1] == "P1-MIG3"}
    check(f"{k} the one-time re-key (rules/mill_rekey.py) re-keys a key stored with SAP's vendor number by mills.mill_key itself; one mill "
          "under two vendor numbers and its plain spelling merge into one desk row (the newest kept, the older one's note taken, every "
          "change history line kept on it, a 'merged' line added), its plan purchases into one row following that desk row (history kept), "
          "its column mappings into one (the latest), the quote history and rate cards re-keyed; every change in the change record "
          "(who = 'system: one mill key')",
          [d[2:] for d in after1["desk"] if d[1] == "P1-MIG"] == [(mills.mill_key("1290099    MU MIGR"), "Mu Migr", "")]
          and len(kept) == 1 and kept[0][0] == ids["twin_b"] and kept[0][2:] == (twin, "Mu Twin", "asked for the break-up")
          and sorted(x[3] for x in after1["desk_changes"] if x[2] == "status" and x[3].startswith("twin")) == ["twin_a", "twin_b", "twin_p"]
          and all(x[0] == ids["twin_b"] for x in after1["desk_changes"] if x[3] in ("twin_a", "twin_b", "twin_p"))
          and sum(1 for x in after1["desk_changes"] if x[0] == ids["twin_b"] and x[2] == "merged" and x[1] == mill_rekey.WHO) == 2
          and len(after1["plan"]) == 1 and after1["plan"][0][1:] == (twin, "Mu Twin", ids["twin_b"])
          and sorted(x[1] for x in after1["plan_changes"] if x[0] == "price") == ["twin_a", "twin_b"]
          and after1["maps"] == [(twin, "Mu Twin", '{"price": "newer"}')]
          and after1["history"] == after1["cards"] == [(twin, "Mu Twin")] * 2
          and {("nego_desk", str(ids["twin_a"])), ("nego_desk", str(ids["twin_p"])), ("nego_desk", str(ids["twin_b"])), ("nego_desk", str(ids["migr"]))}
          <= {(a[0], a[1]) for a in audit} and sum(1 for a in audit if a[0] in ("plan_purchase", "calc_mapping", "quote_history", "mill_rate_card")) >= 7,
          json.dumps({"after": after1, "audit": audit[:20], "done": done1}, default=str)[:900])
    check(f"{k} the re-key leaves a name that merely starts with a number, or has punctuation after its digits, as it was "
          "('1291088-MU KELLEY', '4-MU Star Fabrics', '786 MU Weaves', '999 MU Weaves': four mills, keyed as mill_key keys them), and run "
          "again on its own result it changes nothing",
          others == {n_: mills.mill_key(n_) for n_ in ("1291088-MU KELLEY", "4-MU Star Fabrics", "786 MU Weaves", "999 MU Weaves")}
          and len(set(others.values())) == 4 and after2 == after1 and not any(done2.values()),
          json.dumps({"others": others, "done2": done2}, default=str)[:600])

    # a forced error: everything rolled back, the error logged, the step not recorded (tried again next start), the app up
    with st.tx(write="migrate") as cur:
        cur.run("DELETE FROM schema_migration WHERE name = %s", (mill_rekey.STEP,))
        cur.run("INSERT INTO nego_desk (items_group, mill_key, mill, created_at, updated_at) VALUES ('P1-MIG4', '1290096 mu fail', '1290096    MU FAIL', %s, %s)", (old, old))
    real = mill_rekey.rekey

    def broken(cur, who=mill_rekey.WHO):
        real(cur, who)
        raise RuntimeError("p1 check: a forced error after the re-key")
    from foundation import errors as errors_
    mill_rekey.rekey = broken
    try:
        failed = mill_rekey.run_once()
    finally:
        mill_rekey.rekey = real
    with st.tx() as cur:
        stays = cur.one("SELECT mill_key, mill FROM nego_desk WHERE items_group = 'P1-MIG4'")
        recorded = cur.one("SELECT name FROM schema_migration WHERE name = %s", (mill_rekey.STEP,))
    logged = [e for e in errors_.recent(limit=20)["rows"] if "one mill key" in str(e.get("source"))]
    up = c.get("/api/desk").status_code
    again = mill_rekey.run_once()                                        # the next start: done, and recorded
    with st.tx() as cur:
        fixed = cur.one("SELECT mill_key FROM nego_desk WHERE items_group = 'P1-MIG4'")[0]
        recorded2 = cur.one("SELECT name FROM schema_migration WHERE name = %s", (mill_rekey.STEP,))
    check(f"{k} an error during the re-key changes nothing (every key as it was, the step not recorded), is in the error log, and the app "
          "answers on the old keys; the next start does it, and records it once",
          isinstance(failed, dict) and "error" in failed and tuple(stays) == ("1290096 mu fail", "1290096    MU FAIL") and not recorded
          and logged and up == 200 and fixed == mills.mill_key("1290096    MU FAIL") == "mu fail" and recorded2 and mill_rekey.run_once() is None
          and isinstance(again, dict) and "error" not in again,
          json.dumps({"failed": failed, "stays": stays, "logged": len(logged), "up": up, "fixed": fixed}, default=str)[:600])
    with st.tx(write="migrate") as cur:
        cur.run("DELETE FROM plan_purchase_change WHERE plan_id IN (SELECT id FROM plan_purchase WHERE fabric_code = 'P1MIGC')")
        cur.run("DELETE FROM plan_purchase WHERE fabric_code = 'P1MIGC'")
        cur.run("DELETE FROM nego_desk_change WHERE desk_id IN (SELECT id FROM nego_desk WHERE items_group LIKE 'P1-MIG%%')")
        cur.run("DELETE FROM nego_desk WHERE items_group LIKE 'P1-MIG%%'")
        cur.run("DELETE FROM calc_mapping WHERE mill_key = %s", (twin,))
        cur.run("DELETE FROM quote_history WHERE quote_id LIKE 'p1-mig-%%'")
        cur.run("DELETE FROM mill_rate_card WHERE at LIKE 'p1-mig-%%'")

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
    bad = [c.get("/api/costs/brief", params=p_) for p_ in ({"key": "Fabric list|nope"}, {"key": key_(a1), "price": "nan"}, {"key": key_(a1), "price": "-3"},
                                                           {"key": key_(a1), "price": "   "})]
    check(f"{k} the brief's address: an unknown fabric 404, a price not a number above zero 400, a blank price (spaces) 400 in words",
          [x.status_code for x in bad] == [404, 400, 400, 400] and "blank" in bad[3].text, str([(x.status_code, x.text[:80]) for x in bad]))
    near_ = c.get("/api/costs/brief", params={"key": key_(a1), "price": f"{a1['price'] + 0.01:.2f}"}).json()
    check(f"{k} the brief's Rs above the top of the range by one rule at the row's own price and at a typed one (a paisa more: a paisa "
          "more a metre)", a1.get("metres") and abs((near_.get("above_range_rs") or 0) - (b_["above_range_rs"] + 0.01 * a1["metres"])) <= 1,
          json.dumps([near_.get("above_range_rs"), b_["above_range_rs"], a1.get("metres"), a1.get("band")]))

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
    in_sum = lambda w: [x for x in sha["rows"] if x.get("in_totals") == w and x.get("above_range_rs")]
    check(f"{k} the meeting sheet's Rs above the top of the range is the Mills tab's for the mill (sure, and unsure apart), and adds up on "
          "the sheet: \"Rs X on N fabrics\" is the sum of the rows' Rs and N the rows that add to it (no-metre quotes said apart)",
          near(sha["above_range_sure"], ma.get("rs_above_range_sure"), len(sha["rows"])) and near(sha["above_range_unsure"], ma.get("rs_above_range_unsure"), len(sha["rows"]))
          and sha["above_range_sure"] == sum(x["above_range_rs"] for x in in_sum(quote_totals.ABOVE_SURE)) and sha["sure_fabrics"] == len(in_sum(quote_totals.ABOVE_SURE))
          and sha["above_range_unsure"] == sum(x["above_range_rs"] for x in in_sum(quote_totals.ABOVE_UNSURE)) and sha["unsure_fabrics"] == len(in_sum(quote_totals.ABOVE_UNSURE))
          and sha["sure_fabrics"] >= 1 and all(x.get("above_range_rs") is None for x in sha["rows"] if x.get("in_totals") not in (quote_totals.ABOVE_SURE, quote_totals.ABOVE_UNSURE)),
          json.dumps([sha["above_range_sure"], sha["above_range_unsure"], sha["sure_fabrics"], sha["unsure_fabrics"], ma.get("rs_above_range_sure"), ma.get("rs_above_range_unsure"),
                      [(x["code"], x.get("in_totals"), x.get("above_range_rs")) for x in sha["rows"]]], default=str)[:800])
    # a blend costed on rates not confirmed yet is in no sum, sure or unsure (rightcost.blend_unsure; the cold review of PR 68)
    bl = dict(source="Fabric list", id="p1-blend", code="P1BL", price=300.0, should=200.0, gap=100.0, metres=1000, band="Push",
              top_of_range=210.0, excess=100000, blend=True, placeholders=["a fibre rate"])
    tb = quote_totals.totals([bl])
    check(f"{k} a blend costed on rates not confirmed yet (a Push at Rs 90 a metre above its range, 1,000 m) is in no sum: counted apart, "
          "neither sure nor unsure",
          quote_totals.tally(bl) == quote_totals.BLEND and tb["blend_unsure"] == 1 and tb["quoted"] == tb["above"] == 0
          and tb["rs_above_range_sure"] == tb["rs_above_range_unsure"] == tb["rs_above_should_unsure"] == 0
          and quote_totals.tally(dict(bl, blend=False)) in (quote_totals.ABOVE_SURE, quote_totals.ABOVE_UNSURE), json.dumps(tb, default=str)[:400])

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
