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
    import io

    import data_dated
    import data_yarn
    import pandas as pd
    import masters
    import price_import
    import store
    from rules import access, forecast, yarn_data, yarn_prices, yarn_web
    st = store.get()
    c.post("/api/users/add", json={"email": BUY, "name": "Ys Buyer", "role": "Buyer"}, headers=h(ADM))
    real_get, reached = price_import._get, []

    def no_network(*a, **kw):
        reached.append(a[0] if a else "")
        raise AssertionError("a check reached the network")
    price_import._get = no_network
    real_start = forecast.start
    forecast.start = lambda *a, **kw: None          # a switch's training: not here
    wpi_was, txc_was = yarn_data.source_on("wpi"), yarn_data.source_on("txc_note")
    q0 = round(c.post("/api/cost", json=masters.EXAMPLE_ROW, headers=h(ADM)).json()["total_per_m"], 2)

    def sheet(sid, month):
        return c.get(f"/api/yarn-sheets/{sid}", params={"month": month}, headers=h(ADM)).json()

    def row(d, key=YARN):
        return next(r for r in d["rows"] if r["key"] == key)
    try:
        routes = {x: v for x, v in access.ROUTES.items() if "/api/yarn-sheets" in x or "/api/yarn-web" in x or "/api/yarn-suggestions" in x}
        check(f"{k} the addresses' permissions: reads with Prices (the web sites' table with page:forecast, as Data sources), every "
              "change and Upload's targets with do:edit_rates (an Admin's alone)",
              len(routes) == 14 and all(v == ("do:edit_rates" if not x.startswith("GET ") else "page:forecast" if x == "GET /api/yarn-web/sites"
                                              else "page:prices") for x, v in routes.items())
              and access.ROUTES.get("GET /api/yarn-upload-targets") == "do:edit_rates"
              and "do:edit_rates" in access.FIXED, str(routes))

        # ------------------------------------------------------------ create (M2)
        data_yarn.add_point({"series": f"mills.{YARN}", "month": M1, "value": 288.0, "unit": "Rs/kg", "source": "mills",
                             "detail": {"yarn_key": YARN, "mill": SOUTH, "gst": False, "note": "made up", "via": "typed"}}, "ys.checks")
        data_yarn.add_point({"series": "mills.Cotton 50S", "month": M1, "value": 350.0, "unit": "Rs/kg", "source": "mills",
                             "detail": {"yarn_key": "Cotton 50S", "mill": SOUTH, "gst": True, "note": "made up", "via": "typed"}}, "ys.checks")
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
        check(f"{k} a new sheet of a mill in Our mills' prices takes its prices without GST ({SOUTH}: {YARN} Rs 288 in {M1}; "
              "Cotton 50S's price with GST not copied, counted); the original stays",
              s.json().get("copied") == 1 and s.json().get("skipped_gst") == 1 and row(ps)["rate"] == 288.0
              and row(ps, "Cotton 50S")["rate"] is None and not row(ps)["basis"].endswith(" ")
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
        # this month's mill price on Qlty-1's own yarn (warp and weft): Qlty-1's cost must not move
        now = yarn_prices.this_month()
        svq = c.post(f"/api/yarn-sheets/{north}/{now}", json={"based_on": sheet(north, now)["stamp"], "changes": [{"key": YARN, "rate": 1999}]},
                     headers=h(ADM))
        q1 = round(c.post("/api/cost", json=masters.EXAMPLE_ROW, headers=h(ADM)).json()["total_per_m"], 2)
        std2 = c.get("/api/yarn-prices", params={"month": M2}, headers=h(ADM)).json()
        check(f"{k} a changed price keeps the old row, marked removed; mill sheets never feed a costing: with {NORTH}'s {YARN} at "
              f"Rs 1,999 this month, Qlty-1 stays Rs {q0}; Standard's {M2} has no price from them",
              sv3.status_code == 200 and kept2 == kept + 1 and svq.status_code == 200 and row(sheet(north, now))["rate"] == 1999
              and q1 == q0 and row(std2)["rate"] is None and row(std2)["change"] is None,
              f"{kept} {kept2} {svq.status_code} {q1} {row(std2)}")

        # ------------------------------------------------------------ a mill sheet's own template and its upload (M3)
        tp = c.get(f"/api/yarn-sheets/{north}/{M2}/template", headers=h(BUY))
        book = pd.read_excel(io.BytesIO(tp.content), sheet_name=None) if tp.status_code == 200 else {}
        tr = book.get("Yarn prices", pd.DataFrame(columns=["Yarn", "Rs/kg"])).set_index("Yarn")["Rs/kg"].to_dict()
        notes = " ".join(book.get("How to fill", pd.DataFrame(columns=["How to fill it"]))["How to fill it"].astype(str))
        check(f"{k} a mill sheet's Template is its own: {NORTH}'s {M2} prices ({YARN} Rs 340, Cotton 50S Rs 1), blank where it has "
              "none (never Standard's Rs 320); its notes never say a new yarn is added",
              tp.status_code == 200 and tr.get(YARN) == 340 and tr.get("Cotton 50S") == 1
              and all(pd.isna(v) for y, v in tr.items() if y not in (YARN, "Cotton 50S")) and "added" not in notes and "Only Rs/kg" in notes,
              f"{tp.status_code} {tr.get(YARN)} {notes[:200]}")
        f = io.BytesIO()
        pd.DataFrame([[YARN, "", "100% Cotton", "40s", 40, None, "To be added"], ["Cotton 50S", "", "100% Cotton", "50s", 50, 1, "To be added"]],
                     columns=yarn_prices.COLUMNS).to_excel(f, index=False)
        up = c.post(f"/api/yarn-sheets/{north}/{M2}/upload", files={"file": ("mu.xlsx", f.getvalue())}, headers=h(ADM)).json()
        check(f"{k} a mill upload: a blank Rs/kg is skipped ({YARN} keeps Rs 340, never Rs 1); a typed 1 is Rs 1, a placeholder",
              up.get("skipped") == 1 and up.get("taken") == 1 and row(sheet(north, M2))["rate"] == 340
              and row(sheet(north, M2), "Cotton 50S")["placeholder"], str(up))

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
        odd = [u for u in ("http://127.1/", "http://0x7f.1/", "http://0177.0.0.1/", "http://[::ffff:127.0.0.1]/", "http://999.1.1.1/")
               if yarn_web._not_public(u) is None]
        check(f"{k} an address written as odd numbers (127.1, 0x7f.1, 0177.0.0.1, ::ffff:127.0.0.1) is not public; a site's name is",
              not odd and yarn_web._not_public("https://example-yarn-news.example/p") is None, str(odd))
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
        def broken_start(payload, who=""):
            raise RuntimeError("made-up failure")
        try:
            yarn_web.tick(day + dt.timedelta(days=14), start=broken_start)
            raised = False
        except RuntimeError:
            raised = True
        t4 = yarn_web.tick(day + dt.timedelta(days=15), start=fake_start)
        check(f"{k} weekly: a reading that fails to start gives the week's claim back; the next wake reads it",
              raised and t4 == ["wpi"], f"{raised} {t4}")
        check(f"{k} weekly: the readers that are on are read once a week (wpi on, txc_note off), the same week not again; "
              "the network never reached",
              t1 == ["wpi"] and t2 == [] and t3 == ["wpi"] and started[:2] == [("wpi", "Weekly reading")] * 2 and not reached, f"{t1} {t2} {t3} {reached}")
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
        # ------------------------------------------------------------ a failed reading says why (18 Dec 2026: the WPI's certificate on live)
        import urllib3

        def bad_certificate(url, **kw):
            raise urllib3.exceptions.SSLError("[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: unable to get local issuer certificate (_ssl.c:1018)")
        price_import._get = bad_certificate
        try:
            ffid = data_yarn.new_fetch("wpi", "web", "ys.checks")
            yarn_data._work(ffid, "wpi", "web")
        finally:
            price_import._get = no_network
        fw = {s_["id"]: s_ for s_ in c.get("/api/yarn-web/sites", headers=h(ADM)).json()["sites"]}.get("src:wpi", {})
        words = [yarn_web.failed_words(e) for e in ("ReadTimeoutError: timed out", "ValueError: the address answered 503", "ValueError: odd")]
        nxt = yarn_web.tick(day + dt.timedelta(days=21), start=fake_start)
        check(f"{k} a reading that fails on the site's certificate (a made-up SSL failure, no network) shows on Web sites as Last read "
              "'Failed: certificate', the whole error on hover; nothing waits for an OK; the next week reads it again",
              data_yarn.fetch(ffid, full=False)["status"] == "failed" and fw.get("last_status") == "Failed: certificate"
              and "CERTIFICATE_VERIFY_FAILED" in fw.get("last_error", "") and fw.get("last_read")
              and not any(x["fetch_id"] == ffid for x in c.get("/api/yarn-web/sites", headers=h(ADM)).json()["waiting"])
              and words == ["Failed: timed out", "Failed: the site answered 503", "Failed: could not read"] and nxt == ["wpi"],
              f"{fw} {words} {nxt}")
    finally:
        price_import._get = real_get
        forecast.start = real_start
        yarn_data.change_settings({"sources": {"wpi": wpi_was, "txc_note": txc_was}}, who="ys.checks")
        with st.tx(write="yarn_sheets") as tx:
            tx.run("DELETE FROM yarn_mill_sheet WHERE name LIKE 'MU Mill%%'")
            tx.run("DELETE FROM yarn_web_site WHERE name LIKE 'MU %%'")
            tx.run("DELETE FROM yarn_web_run WHERE slot LIKE '%%:2019-W%%'")
        with st.tx(write="yarndata") as tx:
            tx.run("DELETE FROM yarn_point WHERE entered_by = 'ys.checks'")
            tx.run("DELETE FROM yarn_fetch WHERE asked_by = 'ys.checks'")
        with st.tx(write="dated") as tx:
            tx.run("DELETE FROM yarn_rate_dated WHERE entered_by = 'ys.checks'")
