"""check_server.py's part "yarnsheets" (GP, 17 Dec 2026, "Market prices like a trading app", stage 4; rules/yarn_sheets.py,
rules/yarn_web.py): In-house mill sheets (create, save, the change % vs last month and 12 months, Admin only, never a costing),
From the web matched through a Similar name, Suggestions' "Keep into a mill's sheet", the web sites' switch and added address,
the readings waiting for an OK, and the weekly reading's claim. Made-up mills, sites and months (2019-05 and 2019-06, which no
other check uses); no check reaches the network (the weekly reading's start is a fake). Everything written is taken away at the
end; the rate master is put back by the part (RATES_PUT_BACK)."""
import datetime as dt

ADM, BUY = "gp@example.com", "ys.buyer@example.com"
M1, M2 = "2019-05", "2019-06"
NORTH, SOUTH = "MU Mill North", "MU Mill South"
YARN = "Cotton 40S"


def h(email):
    return {"X-MS-CLIENT-PRINCIPAL-NAME": email}


def run(c, check, server):
    import os
    from rules import access
    mark = access.assistant_as(None)
    os.environ["RIGHTPRICE_ADMINS"] = ADM
    try:
        _run(c, check, "Yarn mill sheets:")
    finally:
        os.environ.pop("RIGHTPRICE_ADMINS", None)
        access.assistant_reset(mark)


def _run(c, check, k):  # noqa: C901
    import data_dated
    import data_yarn
    import masters
    import price_import
    import store
    from rules import access, forecast, yarn_data, yarn_web
    st = store.get()
    c.post("/api/users/add", json={"email": BUY, "name": "Ys Buyer", "role": "Buyer"}, headers=h(ADM))
    real_get, reached = price_import._get, []

    def no_network(*a, **kw):
        reached.append(a[0] if a else "")
        raise AssertionError("a check reached the network")
    price_import._get = no_network
    real_start = forecast.start
    forecast.start = lambda *a, **kw: None          # a switch's training: not here
    wpi_was = yarn_data.source_on("wpi")
    q0 = round(c.post("/api/cost", json=masters.EXAMPLE_ROW, headers=h(ADM)).json()["total_per_m"], 2)

    def sheet(sid, month):
        return c.get(f"/api/yarn-sheets/{sid}", params={"month": month}, headers=h(ADM)).json()

    def row(d, key=YARN):
        return next(r for r in d["rows"] if r["key"] == key)
    try:
        routes = {x: v for x, v in access.ROUTES.items() if "/api/yarn-sheets" in x or "/api/yarn-web" in x or "/api/yarn-suggestions" in x}
        check(f"{k} the addresses' permissions: reads with Prices (the web sites' table with page:forecast, as Data sources), every "
              "change and Upload's targets with do:edit_rates (an Admin's alone)",
              len(routes) == 13 and all(v == ("do:edit_rates" if not x.startswith("GET ") else "page:forecast" if x == "GET /api/yarn-web/sites"
                                              else "page:prices") for x, v in routes.items())
              and access.ROUTES.get("GET /api/yarn-upload-targets") == "do:edit_rates"
              and "do:edit_rates" in access.FIXED, str(routes))

        # ------------------------------------------------------------ create (M2)
        data_yarn.add_point({"series": f"mills.{YARN}", "month": M1, "value": 288.0, "unit": "Rs/kg", "source": "mills",
                             "detail": {"yarn_key": YARN, "mill": SOUTH, "gst": False, "note": "made up", "via": "typed"}}, "ys.checks")
        no = c.post("/api/yarn-sheets", json={"name": NORTH}, headers=h(BUY))
        a = c.post("/api/yarn-sheets", json={"name": NORTH}, headers=h(ADM))
        b = c.post("/api/yarn-sheets", json={"name": "  mu mill   NORTH "}, headers=h(ADM))
        s = c.post("/api/yarn-sheets", json={"name": SOUTH}, headers=h(ADM))
        std = c.post("/api/yarn-sheets", json={"name": "Standard"}, headers=h(ADM))
        north, south = a.json().get("id"), s.json().get("id")
        lst = c.get("/api/yarn-sheets", headers=h(BUY)).json()
        check(f"{k} + Create new: Admin creates {NORTH}'s sheet (a Buyer is refused, 403); the same name again (case and spaces "
              "ignored) is refused, 409; \"Standard\" is refused; the list holds both mills, A to Z",
              no.status_code == 403 and a.status_code == 200 and b.status_code == 409 and std.status_code == 400 and s.status_code == 200
              and [x["name"] for x in lst["sheets"] if x["name"].startswith("MU Mill")] == [NORTH, SOUTH] and lst["can_edit"] is False,
              f"{no.status_code} {a.status_code} {b.status_code} {std.status_code} {lst}")
        p0 = sheet(north, M1)
        check(f"{k} a new mill sheet starts with no price: every yarn of the list, Rs/kg blank (no price yet), as Standard's columns",
              not p0["has_prices"] and p0["rows"] and all(r["rate"] is None and not r["dated"] for r in p0["rows"])
              and {"key", "similar", "composition", "count", "ne", "dye", "change", "trend"} <= set(p0["rows"][0]), str(p0["counts"]))
        ps = sheet(south, M1)
        check(f"{k} a new sheet of a mill in Our mills' prices takes its prices ({SOUTH}: {YARN} Rs 288 in {M1}); the original stays",
              s.json().get("copied") == 1 and row(ps)["rate"] == 288.0
              and any(p["detail"].get("mill") == SOUTH for p in data_yarn.points(sources=["mills"])), f"{s.json()} {row(ps)}")

        # ------------------------------------------------------------ save (M3), change % and 12 months (M4)
        sv1 = c.post(f"/api/yarn-sheets/{north}/{M1}", json={"based_on": p0["stamp"], "changes": [{"key": YARN, "rate": 300}]}, headers=h(ADM))
        p2 = sheet(north, M2)
        sv2 = c.post(f"/api/yarn-sheets/{north}/{M2}", json={"based_on": p2["stamp"], "changes": [{"key": YARN, "rate": "330"},
                                                                                                  {"key": "Cotton 50S", "rate": ""}]}, headers=h(ADM))
        r2 = row(sheet(north, M2))
        r50 = row(sheet(north, M2), "Cotton 50S")
        check(f"{k} Save: {YARN} Rs 300 in {M1}, Rs 330 in {M2}: {M2} shows +10.0% vs last month and the 12 months end 300, 330; "
              "a blank Rs/kg is Rs 1, a placeholder, with no change %",
              sv1.status_code == 200 and sv2.status_code == 200 and sv2.json()["saved"] == 2 and r2["rate"] == 330 and r2["prev"] == 300
              and r2["change"] == 10.0 and r2["trend"][-2:] == [300, 330] and len(r2["trend"]) == 12
              and r50["rate"] == 1 and r50["placeholder"] and r50["change"] is None, f"{sv2.text[:200]} {r2} {r50}")
        stale = c.post(f"/api/yarn-sheets/{north}/{M2}", json={"based_on": p2["stamp"], "changes": [{"key": YARN, "rate": 333}]}, headers=h(ADM))
        buyer = c.post(f"/api/yarn-sheets/{north}/{M2}", json={"based_on": "x", "changes": [{"key": YARN, "rate": 333}]}, headers=h(BUY))
        bad = c.post(f"/api/yarn-sheets/{north}/{M2}", json={"based_on": sheet(north, M2)["stamp"], "changes": [{"key": YARN, "rate": 99999}]}, headers=h(ADM))
        check(f"{k} Save against an older stamp is refused (409); a Buyer is refused (403); Rs 99,999 is refused (400)",
              stale.status_code == 409 and buyer.status_code == 403 and bad.status_code == 400, f"{stale.status_code} {buyer.status_code} {bad.status_code}")
        with st.tx() as tx:
            kept = tx.one("SELECT count(*) FROM yarn_mill_price WHERE sheet_id = %s AND yarn_key = %s AND removed_at IS NOT NULL", (north, YARN))[0]
        sv3 = c.post(f"/api/yarn-sheets/{north}/{M2}", json={"based_on": sheet(north, M2)["stamp"], "changes": [{"key": YARN, "rate": 340}]}, headers=h(ADM))
        with st.tx() as tx:
            kept2 = tx.one("SELECT count(*) FROM yarn_mill_price WHERE sheet_id = %s AND yarn_key = %s AND removed_at IS NOT NULL", (north, YARN))[0]
        q1 = round(c.post("/api/cost", json=masters.EXAMPLE_ROW, headers=h(ADM)).json()["total_per_m"], 2)
        std2 = c.get("/api/yarn-prices", params={"month": M2}, headers=h(ADM)).json()
        check(f"{k} a changed price keeps the old row, marked removed; mill sheets never feed a costing: Qlty-1 stays Rs {q0}, "
              f"Standard's {M2} has no price from them",
              sv3.status_code == 200 and kept2 == kept + 1 and q1 == q0 and row(std2)["rate"] is None and row(std2)["change"] is None,
              f"{kept} {kept2} {q1} {row(std2)}")

        # ------------------------------------------------------------ From the web, matched through a Similar name (M5)
        sim = c.post(f"/api/yarn-prices/{M2}", json={"based_on": std2["stamp"], "changes": [{"key": YARN, "similar": "MU40 combed web"}]}, headers=h(ADM))
        with st.tx(write="dated") as tx:
            data_dated.add_within(tx, [{"yarn_key": YARN, "month": M2, "rate": 320.0, "basis": "made up", "source": "yarn prices", "detail": {"ys": 1}}], "ys.checks")
        for month, v, day in ((M1, 310.0, "2019-05-20"), (M2, 341.0, "2019-06-18")):
            data_yarn.add_point({"series": "site.MU Trade.MU40", "month": month, "value": v, "unit": "Rs/kg", "source": "site",
                                 "detail": {"read_name": "mu40 COMBED web", "site": "MU Trade", "date": day, "via": "web reading"}}, "ys.checks")
        web = c.get("/api/yarn-web", params={"month": M2}, headers=h(BUY)).json()
        w = next((r for r in web["rows"] if r["key"] == YARN), None)
        check(f"{k} From the web: a reading named \"mu40 COMBED web\" finds {YARN} through its Similar name; {M2} shows Rs 341, "
              "the site, the reading's date and +10.0% vs the reading before",
              sim.status_code == 200 and w is not None and w["rate"] == 341.0 and w["site"] == "MU Trade" and w["date"] == "2019-06-18"
              and w["change"] == 10.0 and w["trend"][-2:] == [310.0, 341.0], str(w))

        # ------------------------------------------------------------ Suggestions and Keep into a mill's sheet (M6)
        sg = c.get("/api/yarn-suggestions", params={"month": M2}, headers=h(ADM)).json()
        g = next((r for r in sg["rows"] if r["key"] == YARN), {})
        check(f"{k} Suggestions: {YARN}'s Standard Rs 320, {NORTH}'s Rs 340, web Rs 341, gap +6.56% (web vs Standard)",
              g.get("standard") == 320.0 and g.get("mills", {}).get(str(north)) == 340.0 and g.get("web") == 341.0 and g.get("gap") == 6.56, str(g))
        kb = c.post("/api/yarn-suggestions/keep", json={"month": M2, "key": YARN, "sheet": south}, headers=h(BUY))
        ks = c.post("/api/yarn-suggestions/keep", json={"month": M2, "key": YARN, "sheet": "standard"}, headers=h(ADM))
        kk = c.post("/api/yarn-suggestions/keep", json={"month": M2, "key": YARN, "sheet": south}, headers=h(ADM))
        std3 = c.get("/api/yarn-prices", params={"month": M2}, headers=h(ADM)).json()
        check(f"{k} Keep into a mill's sheet: the web Rs 341 goes into {SOUTH}'s {M2} (Admin; a Buyer 403); never into Standard (400), "
              "which stays Rs 320",
              kb.status_code == 403 and ks.status_code == 400 and kk.status_code == 200 and row(sheet(south, M2))["rate"] == 341.0
              and row(std3)["rate"] == 320.0, f"{kb.status_code} {ks.status_code} {kk.text[:200]}")

        # ------------------------------------------------------------ Web sites: the table, an added address, the switch (W1-W3)
        sp = c.get("/api/yarn-web/sites", headers=h(BUY)).json()
        addb = c.post("/api/yarn-web/sites", json={"name": "MU Yarn News", "url": "example-yarn-news.example/prices"}, headers=h(BUY))
        addp = c.post("/api/yarn-web/sites", json={"name": "MU Local", "url": "http://127.0.0.1/prices"}, headers=h(ADM))
        add = c.post("/api/yarn-web/sites", json={"name": "MU Yarn News", "url": "example-yarn-news.example/prices", "gives": "Cotton yarn 20s-40s"}, headers=h(ADM))
        mine = next((x for x in add.json().get("sites", []) if x["name"] == "MU Yarn News"), {})
        check(f"{k} Web sites: the built-in yarn readers listed (no cotton site); + Add a web address stores it (Admin; a Buyer 403; "
              "a private address 400), marked \"Reader to be built\", on",
              [x["id"] for x in sp["sites"] if x["reader"]] == ["src:wpi", "src:txc_note"] and addb.status_code == 403 and addp.status_code == 400
              and add.status_code == 200 and mine.get("how_often") == "Reader to be built" and mine.get("on") is True
              and mine.get("url") == "https://example-yarn-news.example/prices", f"{addb.status_code} {addp.status_code} {mine}")
        offb = c.post("/api/yarn-web/sites/switch", json={"id": mine.get("id"), "on": False}, headers=h(BUY))
        off = c.post("/api/yarn-web/sites/switch", json={"id": mine.get("id"), "on": False}, headers=h(ADM))
        woff = c.post("/api/yarn-web/sites/switch", json={"id": "src:wpi", "on": not wpi_was}, headers=h(ADM))
        sites = {x["id"]: x for x in woff.json().get("sites", [])}
        check(f"{k} the switch (Admin; a Buyer 403): the added address off; the wholesale price index's reader switched, which is the "
              "yarn data's own source switch",
              offb.status_code == 403 and off.status_code == 200 and sites.get(mine.get("id"), {}).get("on") is False
              and sites["src:wpi"]["on"] is (not wpi_was) and yarn_data.source_on("wpi") is (not wpi_was), f"{offb.status_code} {off.status_code}")
        yarn_data.change_settings({"sources": {"wpi": True, "txc_note": False}}, who="ys.checks")

        # ------------------------------------------------------------ the weekly reading's claim (W5) and the readings waiting (W4)
        started = []

        def fake_start(payload, who=""):
            started.append((payload["source"], who))
            return {"fetch_id": None}
        day = dt.date(2019, 6, 12)
        t1 = yarn_web.tick(day, start=fake_start)
        t2 = yarn_web.tick(day + dt.timedelta(days=2), start=fake_start)
        t3 = yarn_web.tick(day + dt.timedelta(days=7), start=fake_start)
        check(f"{k} weekly: the readers that are on are read once a week (wpi on, txc_note off), the same week not again; "
              "the network never reached",
              t1 == ["wpi"] and t2 == [] and t3 == ["wpi"] and started == [("wpi", "Weekly reading")] * 2 and not reached, f"{t1} {t2} {t3} {reached}")
        fid = data_yarn.new_fetch("wpi", "web", "ys.checks")
        data_yarn.set_fetch(fid, status="review", finished_at=data_yarn.now(), progress="read",
                            result={"points": [{"series": "wpi.mu_yarn", "month": M2, "value": 101.5, "unit": "index"}],
                                    "meta": {"wpi.mu_yarn": {"label": "MU yarn index", "unit": "index", "fibre": "cotton", "kind": "index"}},
                                    "about": {"how": "web"}})
        wt = c.get("/api/yarn-web/sites", headers=h(ADM)).json()["waiting"]
        sk = c.post("/api/yarn-web/skip", json={"fetch_id": fid}, headers=h(ADM))
        check(f"{k} a reading waits for an OK (Waiting for your OK: its site, 1 figure, 1 new); Skip discards it, nothing kept",
              any(x["fetch_id"] == fid and x["points"] == 1 and x["counts"].get("new") == 1 for x in wt) and sk.status_code == 200
              and data_yarn.fetch(fid, full=False)["status"] == "discarded" and not data_yarn.points(series=["wpi.mu_yarn"]), f"{wt} {sk.text[:200]}")
    finally:
        price_import._get = real_get
        forecast.start = real_start
        yarn_data.change_settings({"sources": {"wpi": wpi_was, "txc_note": yarn_data.ys.SOURCES["txc_note"]["on"]}}, who="ys.checks")
        with st.tx(write="yarn_sheets") as tx:
            tx.run("DELETE FROM yarn_mill_sheet WHERE name LIKE 'MU Mill%%'")
            tx.run("DELETE FROM yarn_web_site WHERE name LIKE 'MU %%'")
            tx.run("DELETE FROM yarn_web_run WHERE slot LIKE '%%:2019-W%%'")
        with st.tx(write="yarndata") as tx:
            tx.run("DELETE FROM yarn_point WHERE entered_by = 'ys.checks'")
            tx.run("DELETE FROM yarn_fetch WHERE asked_by = 'ys.checks'")
        with st.tx(write="dated") as tx:
            tx.run("DELETE FROM yarn_rate_dated WHERE entered_by = 'ys.checks'")
