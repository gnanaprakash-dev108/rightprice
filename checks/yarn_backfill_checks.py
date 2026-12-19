"""check_server.py's part "yarnbackfill" (GP, 18 Dec 2026, "past yarn months come from the web readings, each kept on a person's
OK"; rules/yarn_backfill.py, B1-B6): Fill from web indices on Market prices > Yarn prices. Made-up prices of this month (the
anchor) and made-up index readings (yarn_backfill._held swapped for the part's own series, so no kept reading of another part is
read or changed); the past months 2018-02 and 2018-03, which no other check uses. Checked: the permissions (Admin's alone), the
proposal maths (an index that lags the anchor month), Rs 1 at the anchor skipped, linen and a series with no reading give a
reason, a yarn priced in the month already is left, the anchor is never a backfill, the anchor month and later and months before
2017 refused, a range, GET writes nothing, the Save (one transaction, the Basis "⚠ From web", the change log), a newer backfill
replaces only a changed figure, and the page's flags. Everything written is taken away at the end."""

ADM, BUY = "gp@example.com", "yb.buyer@example.com"
M1, M2 = "2018-02", "2018-03"


def h(email):
    return {"X-MS-CLIENT-PRINCIPAL-NAME": email}


def run(c, check, server):
    import os
    from rules import access
    mark = access.assistant_as(None)
    os.environ["RIGHTPRICE_ADMINS"] = ADM
    try:
        _run(c, check, "Fill from web indices:")
    finally:
        os.environ.pop("RIGHTPRICE_ADMINS", None)
        access.assistant_reset(mark)


def _run(c, check, k):  # noqa: C901
    import data_dated
    import masters
    import store
    from checks.fixtures import made_up      # noqa: F401  (the made-up data's home, as every check)
    from foundation import audit
    from rules import access, yarn_backfill, yarn_prices
    st = store.get()
    now = yarn_prices.this_month()
    c.post("/api/users/add", json={"email": BUY, "name": "Yb Buyer", "role": "Buyer"}, headers=h(ADM))
    lag = yarn_backfill._add(now, -1)
    series = {"wpi.cotton_yarn": {M1: 96.0, M2: 100.0, lag: 125.0},          # the cotton index ends a month before the anchor (lag)
              "wpi.synthetic_yarn": {M2: 80.0, now: 100.0},
              "wpi.pc_yarn": {lag: 110.0}}                                    # blended yarn: no reading in 2018
    real_held = yarn_backfill._held
    yarn_backfill._held = lambda: {s: dict(v) for s, v in series.items()}
    with st.tx() as cc:
        first_id = cc.one("SELECT COALESCE(max(id), 0) FROM yarn_rate_dated")[0]
    t0 = store._now()

    def count():
        with st.tx() as cc:
            return (cc.one("SELECT count(*) FROM yarn_rate_dated")[0], cc.one("SELECT version FROM store_state WHERE kind = 'dated'")[0])

    def prev(first, last=None, who=ADM):
        return c.get("/api/yarn-backfill", params={"from": first, **({"to": last} if last else {})}, headers=h(who))

    def rows(got, month=M2):
        return {r["key"]: r for r in next(m for m in got["months"] if m["month"] == month)["rows"]}
    try:
        check(f"{k} the addresses: the dry run and the Save need Edit rates (an Admin's alone)",
              access.ROUTES.get("GET /api/yarn-backfill") == "do:edit_rates" and access.ROUTES.get("POST /api/yarn-backfill") == "do:edit_rates"
              and "do:edit_rates" in access.FIXED, str({x: v for x, v in access.ROUTES.items() if "backfill" in x}))
        # B1: a backfill never makes the anchor: one put in this month before any other price there leaves the anchor where it was
        with st.tx() as cc:
            a0 = yarn_backfill.anchor(cc)
        data_dated.add([{"yarn_key": "Nylon 70D", "month": now, "rate": 400.0, "basis": yarn_backfill.MARK + ": made up", "source": yarn_backfill.BACKFILL}], who="checks")
        with st.tx() as cc:
            a1 = yarn_backfill.anchor(cc)
        check(f"{k} B1: a backfilled price is never the anchor (a backfill put in {now} leaves it at {a0})", a1 == a0, f"{a0} {a1}")
        # the anchor: made-up prices of this month; Cotton 30S at Rs 1 (no price yet); Viscose 30S given none
        data_dated.add([{"yarn_key": key, "month": now, "rate": rate, "basis": basis, "source": "yarn prices"} for key, rate, basis in
                        [("Cotton 40S", 340.0, "Made up"), ("Polyester 30S", 196.0, "Made up"), ("Poly Cotton 65/35 30S", 209.0, "Made up"),
                         ("Linen 25 Lea", 739.0, "Made up"), ("Cotton 50S", 384.0, "Made up"), ("Cotton 30S", masters.RS1, masters.RS1_BASIS)]]
                       + [{"yarn_key": "Cotton 50S", "month": M2, "rate": 300.0, "basis": "Made up, typed", "source": "yarn prices"}], who="checks")
        n0 = count()
        p = prev(M2)
        n1 = count()
        got = p.json() if p.status_code == 200 else {}
        r = rows(got) if got else {}
        cot, pol = r.get("Cotton 40S", {}), r.get("Polyester 30S", {})
        check(f"{k} B2: {M2}'s proposal is the anchor price x index then / index at the anchor, to Rs 1: Cotton 40S 340 x 100 / 125 = "
              f"Rs 272 on WPI cotton yarn (its index at {lag}, the anchor {now} not read yet); Polyester 30S 196 x 80 / 100 = Rs 157",
              p.status_code == 200 and got["anchor"] == now and cot.get("rate") == 272 and cot.get("series") == "wpi.cotton_yarn"
              and cot.get("index_then") == 100 and cot.get("index_anchor") == 125 and cot.get("index_anchor_month") == lag
              and pol.get("rate") == 157 and pol.get("series") == "wpi.synthetic_yarn"
              and str(cot.get("basis", "")).startswith("⚠ From web: WPI cotton yarn, index 100"), f"{p.status_code} {cot} {pol}")
        check(f"{k} B3/B5: no proposal, each with its reason: Rs 1 at the anchor, linen, a blend with no reading in {M2}, no anchor price; "
              "a yarn priced in the month already is left as it is",
              r.get("Cotton 30S", {}).get("rate") is None and "Rs 1" in r.get("Cotton 30S", {}).get("why", "")
              and "Linen" in r.get("Linen 25 Lea", {}).get("why", "") and "no kept reading" in r.get("Poly Cotton 65/35 30S", {}).get("why", "")
              and "No price in" in r.get("Viscose 30S", {}).get("why", "") and r.get("Cotton 50S", {}).get("rate") is None
              and "already" in r.get("Cotton 50S", {}).get("why", ""), str({x: r.get(x, {}).get("why") for x in ("Cotton 30S", "Linen 25 Lea", "Poly Cotton 65/35 30S", "Viscose 30S", "Cotton 50S")}))
        check(f"{k} B6: the dry run writes nothing (the dated rates and their version the same)", n0 == n1, f"{n0} {n1}")
        rg = prev(M1, M2)
        rgj = rg.json() if rg.status_code == 200 else {}
        r1 = rows(rgj, M1) if rgj else {}
        check(f"{k} a range ({M1} to {M2}): both months, oldest first; {M1}'s Cotton 40S 340 x 96 / 125 = Rs 261, its Polyester 30S none "
              "(no reading that month)",
              [m["month"] for m in rgj.get("months", [])] == [M1, M2] and r1.get("Cotton 40S", {}).get("rate") == 261
              and r1.get("Polyester 30S", {}).get("rate") is None and "no kept reading" in r1.get("Polyester 30S", {}).get("why", ""), str(r1.get("Cotton 40S")))
        bad = [prev(now).status_code, prev(lag, now).status_code, prev("2016-12").status_code, prev("2018-13").status_code]
        check(f"{k} B1: the anchor month and a range reaching it are refused, so is a month before 2017 or not a month (400); a Buyer 403",
              bad == [400, 400, 400, 400] and prev(M2, who=BUY).status_code == 403, str(bad))
        buy = c.post("/api/yarn-backfill", json={"months": [M2]}, headers=h(BUY))
        n2 = count()
        no = c.post("/api/yarn-backfill", json={"months": [now]}, headers=h(ADM))
        check(f"{k} the Save is an Admin's alone (a Buyer 403) and never for the anchor month (400); neither writes",
              buy.status_code == 403 and no.status_code == 400 and count() == n2, f"{buy.status_code} {no.status_code}")
        sv = c.post("/api/yarn-backfill", json={"months": [M2, M1]}, headers=h(ADM))
        b = sv.json() if sv.status_code == 200 else {}
        held = data_dated.table()
        kept = (held.get("Cotton 40S") or {}).get(M2) or {}
        log = [x for x in audit.rows(entity=yarn_prices.AUDIT, entity_id=M2)["rows"] if x.get("action") == "filled from web indices"]
        check(f"{k} Save: both months in one save ({M1}: Cotton 40S and Cotton 50S, {M2}: Cotton 40S and Polyester 30S), source web backfill, Basis \"⚠ From web\", the typed "
              f"Cotton 50S of {M2} kept, the change log names who and how many",
              sv.status_code == 200 and b.get("written") == 4 and [m["written"] for m in b.get("months", [])] == [2, 2] and kept.get("rate") == 272 and kept.get("source") == yarn_backfill.BACKFILL
              and kept.get("basis", "").startswith("⚠ From web") and ((held.get("Cotton 50S") or {}).get(M2) or {}).get("rate") == 300
              and log and log[0].get("who") == ADM, f"{sv.status_code} {b} {kept} {log[:1]}")
        pg = c.get("/api/yarn-prices", params={"month": M2}, headers=h(ADM)).json()
        pr = {x["key"]: x for x in pg["rows"]}
        pn = c.get("/api/yarn-prices", params={"month": now}, headers=h(ADM)).json()
        pb = c.get("/api/yarn-prices", params={"month": "2018-04"}, headers=h(BUY)).json()
        pa = c.get("/api/yarn-prices", params={"month": "2018-04"}, headers=h(ADM)).json()
        check(f"{k} the page: {M2}'s Cotton 40S marked from the web (Cotton 50S not); Fill from web indices offered an Admin on a past month, "
              "never on the anchor month nor to a Buyer",
              pr["Cotton 40S"]["from_web"] and not pr["Cotton 50S"]["from_web"] and pa["web_fill"] and not pn["web_fill"] and not pb["web_fill"],
              str((pr["Cotton 40S"].get("from_web"), pa.get("web_fill"), pn.get("web_fill"), pb.get("web_fill"))))
        again = c.post("/api/yarn-backfill", json={"months": [M2]}, headers=h(ADM)).json()
        series["wpi.cotton_yarn"][M2] = 110.0
        r3 = rows(prev(M2).json())
        newer = c.post("/api/yarn-backfill", json={"months": [M2]}, headers=h(ADM)).json()
        held = data_dated.table()
        check(f"{k} B5: the same Save again writes nothing; a newer reading (index 110) replaces only the backfilled Cotton 40S "
              "(Rs 299), the typed price never",
              again.get("written") == 0 and r3["Cotton 40S"]["replaces"] == 272 and r3["Cotton 40S"]["rate"] == 299 and newer.get("written") == 1
              and held["Cotton 40S"][M2]["rate"] == 299 and held["Cotton 50S"][M2]["rate"] == 300, f"{again} {newer} {r3['Cotton 40S']}")
        yarn_prices.save(M2, {"based_on": yarn_prices.page(M2)["stamp"], "changes": [{"key": "Cotton 40S", "rate": 305}]}, who=ADM)
        r4 = rows(prev(M2).json())
        check(f"{k} B5: a person's own price over a backfilled one stays: the next dry run leaves it",
              r4["Cotton 40S"]["rate"] is None and "already" in r4["Cotton 40S"]["why"], str(r4["Cotton 40S"]))
    finally:
        yarn_backfill._held = real_held
        with st.tx(write="dated") as cc:
            cc.run("DELETE FROM yarn_rate_dated WHERE id > %s", (first_id,))
            # a price of another part's this part replaced: in force again
            cc.run("UPDATE yarn_rate_dated SET removed_at = NULL, removed_by = NULL, removed_why = NULL WHERE removed_why = 'replaced' "
                   "AND id <= %s AND removed_at >= %s", (first_id, t0))
        data_dated.table()


def assistant_calls(call, web, check, tag):
    """check_server.py's part "assistant": yarn_backfill_preview gives what the screen's dry run gives, and yarn_backfill_save
    writes it (so it is seen writing), recorded as the AI assistant. A made-up price of this month and made-up readings stay in
    force until the returned call takes them away (after the read-only tools are called again by the part)."""
    import data_dated
    import store
    from rules import yarn_backfill, yarn_prices
    st = store.get()
    now = yarn_prices.this_month()
    with st.tx() as cc:
        first_id = cc.one("SELECT COALESCE(max(id), 0) FROM yarn_rate_dated")[0]
    t0 = store._now()
    real_held = yarn_backfill._held
    yarn_backfill._held = lambda: {"wpi.cotton_yarn": {M2: 100.0, now: 125.0}}
    data_dated.add([{"yarn_key": "Cotton 40S", "month": now, "rate": 340.0, "basis": "Made up for the assistant's check", "source": "yarn prices"}], who="checks")
    pm = call("yarn_backfill_preview", from_month=M2)
    pw = web("GET", "/api/yarn-backfill", params={"from": M2}).json()
    sv = call("yarn_backfill_save", months=[M2])
    got = ((data_dated.table().get("Cotton 40S") or {}).get(M2) or {})
    check(tag + "yarn_backfill_preview gives the screen's dry run; yarn_backfill_save writes it (Cotton 40S 340 x 100 / 125 = Rs 272 for "
                f"{M2}), entered by the AI assistant",
          pm.get("months") == pw.get("months") and sv.get("written") == 1 and got.get("rate") == 272 and got.get("entered_by") == sv.get("recorded_as"),
          str([pm.get("error"), sv, got])[:400])

    def done():
        yarn_backfill._held = real_held
        with st.tx(write="dated") as cc:
            cc.run("DELETE FROM yarn_rate_dated WHERE id > %s", (first_id,))
            cc.run("UPDATE yarn_rate_dated SET removed_at = NULL, removed_by = NULL, removed_why = NULL WHERE removed_why = 'replaced' "
                   "AND id <= %s AND removed_at >= %s", (first_id, t0))       # the rows the made-up price replaced come back
    return done
