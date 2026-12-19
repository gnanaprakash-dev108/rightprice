"""check_server.py's part "market_today" (GP, 17 Dec 2026, "Market prices like a trading app", stage 3; rules/market.py and
rules/cotton_sites.py): the Dashboard's one endpoint (GET /api/market), the bell's strip (?view=today) and the 7 AM message
read the same figures; a yarn's "Today %" is against last month (1M); Cotton › Bring in prices' sites: CAI's Upcountry Spot
Rates sheet read (a made-up sheet, made here as a PDF), every reading waiting for a person's OK (GP's rule: never change a rate
unless GP asks); a read with nothing new tried again until 8 PM; a failed keep put back to waiting; one site's error never
skips the others; CCI's floor prices and Cotlook's A Index read (made-up pages), the A Index its own series in US cents/lb; an
Admin's switch; the sites with no reader say Coming soon; a Rs 1 yarn never in the 7 AM figures. Made-up
rates, people and days (2019 for cotton, made-up FBIL rates); the web is replaced by a fake and any real web read fails the
part. Everything it wrote is taken away at the end, the made-up 2019 cotton prices too (one more rate version)."""
import datetime as dt
import os

ADM, VIEW, GP = "mkt.admin@example.com", "mkt.viewer@example.com", "gp@example.com"
STRANGER = "mkt.stranger@example.com"      # never added: refused every page
SRC = "market check"


def h(email):
    return {"X-MS-CLIENT-PRINCIPAL-NAME": email}


def _ist(y, mo, d, hh, mi):
    return dt.datetime(y, mo, d, hh, mi, tzinfo=dt.timezone(dt.timedelta(hours=5, minutes=30))).timestamp()


# a made-up Upcountry Spot Rates sheet: the lines as CAI's PDF gives them (made-up prices)
def sheet_lines(day_words, s6):
    return ["Final Rate Sheet", "COTTON ASSOCIATION OF INDIA", f"Tuesday {day_words} at 3.00 P.M.", "UPCOUNTRY SPOT RATES",
            "1", "P/H/R", "ICS-101", "Fine", "Below", "22mm", "5.0 – 7.0", "4%", "15", "15000", "53300", "(+100)", "N.A.", "N.A.",
            "2", "GUJ", "ICS-102", "Fine", "22mm", "4.0 – 6.0", "15%", "20", "N.A.", "N.A.", "14000", "49800", "(-100)",
            "3", "GUJ", "ICS-105", "Fine", "28mm", "3.7 – 4.9", "3.5%", "27", "N.A.", "N.A.", "N.A.", "N.A.",
            "4", "GUJ", "ICS-105", "Fine", "29mm", "3.7 – 4.9", "3%", "28", str(round(s6 * 0.2812)), str(s6), "(N.C.)", "N.A.", "N.A.",
            "5", "M/M(P)", "ICS-105", "Fine", "29mm", "3.7 – 4.9", "3%", "28", "18000", "64000", "(+200)", "N.A.", "N.A."]


def sheet_pdf(lines):
    import pymupdf
    doc = pymupdf.open()
    page = doc.new_page(width=595, height=1400)
    for i, line in enumerate(lines):
        page.insert_text((40, 30 + i * 18), line, fontsize=9)
    data = doc.tobytes()
    doc.close()
    return data


# a made-up CCI floor price sheet (made-up branches and prices) and a made-up Cotlook home page
def cci_lines(day_dotted, p1, p2):
    return [f"Date {day_dotted}", "FLOOR PRICE FOR E-AUCTION - STOCK OF 2018-19", "Br/Branch", "Variety", "Staple Length (mm)", "Mic.",
            "Ap/Alphapur", "S6 SUP", "28", "3.6-4.8", str(p1), "Bt/Betapur", "MECH MOD", "29.5+", "3.5-4.7", str(p2)]


def gujcot_page(day, low, high):
    """A made-up Gujcot spot rate card as its page writes it (dd-mm-yyyy; made-up prices), the average half way."""
    y, m, d = day.split("-")
    avg = (low + high) // 2
    return (f'<div id="spot-rate-card"><span>{d}-{m}-{y}</span><p>Date : <b>{d}-{m}-{y}</b></p><table><tr><th>Variety</th><th>Staple</th>'
            f'<th>Mic.</th><th>Price Range</th><th>Rs./Candy</th></tr><tr><td>Shankar 6</td><td>29</td><td>3.8</td>'
            f'<td>{low:,} - {high:,}</td><td><b>{avg:,}</b></td><td>&#9650; 150</td><td>19,136</td></tr></table></div>')


def cotlook_page(day_words, value):
    return (f'<p><strong id="indexDate"><span>. Date of index value: </span>14:30 GMT {day_words}</strong></p>'
            f'<table><tr id="aIndex"><th scope="row">A Index</th><td>{value}</td><td>(-0.75)</td></tr></table>')


class FakeWeb:
    def __init__(self):
        self.home, self.pdf, self.calls = "", b"", []
        self.cci_home, self.cci_pdf, self.cotlook = "", b"", ""
        self.gujcot = {}            # day -> its card's page; a day with none shows the newest card before it (no market)

    def gujcot_get(self, url):
        want = url.split("?date=")[1] if "?date=" in url else "9999-12-31"
        before = [d for d in sorted(self.gujcot) if d <= want]
        return (self.gujcot[before[-1]] if before else "<html><body>No spot rates</body></html>").encode()

    def get(self, url):
        self.calls.append(url)
        if url == "https://caionline.in/":
            return self.home.encode()
        if url == "https://cotcorp.org.in/":
            return self.cci_home.encode()
        if url == "https://www.cotlook.com/":
            return self.cotlook.encode()
        if url.startswith("https://www.gujcot.com/"):
            return self.gujcot_get(url)
        if "FLOOR_PRICE" in url:
            return self.cci_pdf
        if url.endswith(".pdf"):
            return self.pdf
        raise ValueError("the address answered 404")


def run(c, check, server):
    from rules import access
    mark = access.assistant_as(None)
    os.environ["RIGHTPRICE_ADMINS"] = GP
    try:
        _run(c, check, "Market today:")
    finally:
        os.environ.pop("RIGHTPRICE_ADMINS", None)
        access.assistant_reset(mark)


def _run(c, check, k):  # noqa: C901
    import data_dated
    import price_import
    import store
    from rules import access, common, cotton_sites, fx, market, notify, yarn_prices
    st = store.get()
    for email, name, role in ((ADM, "Mkt Admin", "Admin"), (VIEW, "Mkt Viewer", "Viewer")):
        c.post("/api/users/add", json={"email": email, "name": name, "role": role}, headers=h(GP))
    real_get, reached = price_import._get, []

    def no_network(*a, **kw):
        reached.append(a[0] if a else "")
        raise AssertionError("a check reached the network")
    price_import._get = no_network
    web = FakeWeb()
    cotton_sites.use(get=web.get)
    auto_sites = cotton_sites.AUTO_SITES
    cotton_sites.AUTO_SITES = ()            # the OK path first (CCI's and Cotlook's way); CAI's own way checked at the end
    with st.tx(write=fx.KIND) as cc:        # Gujcot's switch (on since db/221): off until its own part at the end
        cc.run("DELETE FROM cotton_site WHERE site = 'gujcot'")
    this = yarn_prices.this_month()
    y, m = int(this[:4]), int(this[5:7])
    last = f"{y - (m == 1)}-{(m - 2) % 12 + 1:02d}"
    try:
        # ---------------------------------------------------------------- made-up figures: a yarn's last month, two FBIL days
        yarn = "Cotton 30S"
        now_rate = (data_dated.table().get(yarn) or {}).get(this, {}).get("rate")
        if now_rate is None:
            now_rate = float(common.get_masters()["Yarn_Rates"].set_index("Yarn key").loc[yarn, "Rate Rs/kg"])
            data_dated.add([{"yarn_key": yarn, "month": this, "rate": now_rate, "basis": "made up", "source": SRC}], who=ADM)
        data_dated.add([{"yarn_key": yarn, "month": last, "rate": round(now_rate * 1.02, 2), "basis": "made up", "source": SRC}], who=ADM)
        with st.tx(write=fx.KIND) as cc:
            for cur, d, r in (("USD", "2026-12-15", 91.94), ("USD", "2026-12-16", 92.10), ("EUR", "2026-12-15", 107.66), ("EUR", "2026-12-16", 107.42)):
                cc.run("INSERT INTO fx_daily (currency, day, rate, source, fetched_at) VALUES (%s, %s, %s, 'FBIL', %s) ON CONFLICT (currency, day) DO NOTHING",
                       (cur, d, r, SRC))

        r = c.get("/api/market", headers=h(VIEW))
        d = r.json() if r.status_code == 200 else {}
        g = d.get("groups") or {}
        by = {i["id"]: i for grp in g.values() for i in grp}
        y30, usd, s6 = by.get("yarn:" + yarn) or {}, by.get("fx:USD") or {}, by.get("cotton:Shankar-6") or {}
        want_pct = round((now_rate - round(now_rate * 1.02, 2)) / round(now_rate * 1.02, 2) * 100, 2)
        check(f"{k} GET /api/market (anyone who opens Market prices): the yarn, cotton and exchange rate series; a yarn's price is the "
              "Standard sheet's month price, its Today % against last month (1M); USD the last FBIL rate against the day before (1D)",
              r.status_code == 200 and g.get("yarn") and g.get("cotton") and g.get("fx") and y30.get("value") == now_rate
              and y30.get("pct") == want_pct and y30.get("span") == "1M" and y30["points"][-2] == [last + "-01", round(now_rate * 1.02, 2)]
              and usd.get("value") == 92.1 and usd.get("pct") == round((92.10 - 91.94) / 91.94 * 100, 2) and usd.get("span") == "1D"
              and s6.get("value") is not None, str((r.status_code, y30.get("pct"), want_pct, usd.get("pct")))[:400])
        check(f"{k} the strip (Market today): USD, EUR, Shankar-6 and the person's first yarn picked for 7 AM; ?view=today gives those four "
              "with their last points only (the bell)",
              d.get("today") == ["fx:USD", "fx:EUR", "cotton:Shankar-6", "yarn:" + yarn]
              and [i["id"] for i in c.get("/api/market", params={"view": "today"}, headers=h(VIEW)).json()["items"]] == d["today"]
              and all(len(i["points"]) <= 40 for i in c.get("/api/market", params={"view": "today"}, headers=h(VIEW)).json()["items"]), str(d.get("today")))
        refused = c.get("/api/market", headers=h(STRANGER)).status_code
        cot_v = c.get("/api/market", params={"view": "cotton"}, headers=h(VIEW)).json()
        sites_v, sites_a = c.get("/api/cotton-sites", headers=h(VIEW)).json(), c.get("/api/cotton-sites", headers=h(ADM)).json()
        check(f"{k} a person who may not open Market prices is refused the figures (a real request: 403); ?view=cotton gives the cotton "
              "series alone (Cotton prices); the sites' who-changed is left out for a person who may not edit rates, named for an Admin",
              refused == 403 and access_ok() and list(cot_v.get("groups") or {}) == ["cotton"] and cot_v["groups"]["cotton"] == g["cotton"]
              and all("changed_by" not in x for x in sites_v["sites"]) and all("changed_by_name" in x for x in sites_a["sites"]),
              str((refused, list(cot_v.get("groups") or {}))))
        # Market changes in the bell (GP, 18 Dec 2026): the same series; one message a changed point, none for an unchanged
        # one, a Rs 1 placeholder (never a point) or a month-rate currency; the route for whoever opens Market prices
        ch = c.get("/api/market/changes", headers=h(VIEW))
        ch_refused = c.get("/api/market/changes", headers=h(STRANGER)).status_code
        live_ids = {x["id"] for x in (ch.json().get("changes") or [])} if ch.status_code == 200 else set()
        saved = market.yarns, market.cottons, market.currencies
        try:
            it = market._item
            market.yarns = lambda: [it("yarn", "Mkt Y", "Mkt Y", "Rs/kg", [["2026-10-01", 300.0], ["2026-11-01", 310.0], ["2026-12-01", 310.0]], monthly=True),
                                    it("yarn", "Mkt Old", "Mkt Old", "Rs/kg", [["2026-08-01", 200.0], ["2026-09-01", 220.0]], monthly=True),
                                    it("yarn", "Mkt Rs1", "Mkt Rs1", "Rs/kg", [["2026-11-01", 1.0], ["2026-12-01", 250.0]], monthly=True)]
            market.cottons = lambda: [it("cotton", "Shankar-6", "Shankar-6", "Rs/candy", [["2026-12-01", 55000.0], ["2026-12-10", 55500.0], ["2026-12-12", 55500.0]])]
            market.currencies = lambda: [it("fx", "USD", "USD", "Rs", [["2026-12-15", 91.94], ["2026-12-16", 92.10]], daily=True),
                                         dict(it("fx", "AED", "AED", "Rs", [["2026-11-01", 24.0], ["2026-12-01", 25.0]], monthly=True), daily=False)]
            got = market.changes_now(today=dt.date(2026, 12, 17))["changes"]
        finally:
            market.yarns, market.cottons, market.currencies = saved
        cby = {x["id"]: x for x in got}
        check(f"{k} Market changes (the bell): one message a changed point, newest first (USD 16 Dec 91.94 → 92.10, Shankar-6 10 Dec "
              "55,000 → 55,500, a yarn's November 300 → 310); none for an unchanged point, a month older than last month or a month-rate "
              "currency, nor from a Rs 1 placeholder; GET /api/market/changes for whoever opens Market prices, 403 for a stranger",
              [x["id"] for x in got] == ["fx:USD:2026-12-16", "cotton:Shankar-6:2026-12-10", "yarn:Mkt Y:2026-11-01"]
              and cby["fx:USD:2026-12-16"]["old"] == 91.94 and cby["fx:USD:2026-12-16"]["new"] == 92.10 and cby["fx:USD:2026-12-16"]["pct"] == round(0.16 / 91.94 * 100, 2)
              and cby["yarn:Mkt Y:2026-11-01"]["pct"] == round(10 / 300 * 100, 2) and cby["cotton:Shankar-6:2026-12-10"]["unit"] == "Rs/candy"
              and ch.status_code == 200 and ch_refused == 403 and bool(ch.json().get("sig") or not live_ids)
              and access.ROUTES.get("GET /api/market/changes") == "page:prices",
              str(([x["id"] for x in got], ch.status_code, ch_refused)))
        orig_yarns = market.yarns
        try:
            market.yarns = lambda: orig_yarns() + [dict(market._item("yarn", "Mkt Rs1 yarn", "Mkt Rs1 yarn", "Rs/kg", [[this + "-01", 1.0]], monthly=True,
                                                                  blend="", count="", sub=""), placeholder=True)]
            rs1 = market.figures()
        finally:
            market.yarns = orig_yarns
        check(f"{k} a Rs 1 placeholder yarn (no price yet) is never a figure of the 7 AM message", "yarn:Mkt Rs1 yarn" not in rs1 and "yarn:" + yarn in rs1,
              str(sorted(rs1)[:5]))
        figs = notify.figures()
        same = all(figs[i]["value"] == by[i]["value"] and figs[i]["pct"] == by[i]["pct"] for i in d["today"])
        msg = notify.message(notify.DEFAULTS, figs, None, dt.date(2026, 12, 17))
        pct30 = notify._pct(want_pct)
        check(f"{k} the 7 AM message reads the Dashboard's figures (one function, rules/market.figures): the same price and % for each "
              "of the strip's four, and the message carries them (\"USD Rs 92.10 (+0.17%)\", the yarn's change vs last month)",
              same and msg["body"].startswith("USD Rs 92.10 (+0.17%) · EUR Rs 107.42 (−0.22%)") and f"Cotton 30S Rs {notify._money(now_rate, 'yarn')} ({pct30})" in msg["body"],
              msg["body"])

        # ---------------------------------------------------------------- CAI's sheet read
        day0, rows0 = cotton_sites.parse_cai_text("\n".join(sheet_lines("5th March 2019", 61200)))
        link = cotton_sites.cai_link('<a href="https://caionline.in/uploads/cards/doc/2nd_March_2019_CAI_Upcountry_Spot_Rates.pdf">'
                                     '<a href="https://caionline.in/uploads/cards/doc/5th_March_2019_CAI_Upcountry_Spot_Rates.pdf" style="x">'
                                     '<a href="/uploads/cards/doc/28th_February_2019_CAI_Upcountry_Spot_Rates.pdf">')
        check(f"{k} CAI's Upcountry Spot Rates sheet reads by row (a staple over two lines, N.A. seasons); Shankar-6 is GUJ ICS-105 29 mm, "
              "Rs per candy, the current season; the home page's newest sheet is found by the date in its file name",
              day0 == "2019-03-05" and len(rows0) == 5 and rows0[0]["staple"] == "below22mm" and rows0[1]["per_candy"] is None
              and cotton_sites.shankar6(rows0) == 61200 and link == "https://caionline.in/uploads/cards/doc/5th_March_2019_CAI_Upcountry_Spot_Rates.pdf",
              str((day0, rows0[:2])))

        # ---------------------------------------------------------------- the switches: an Admin's
        v = c.post("/api/cotton-sites/switch", json={"site": "cai", "on": True}, headers=h(VIEW)).status_code
        p0 = c.get("/api/cotton-sites", headers=h(VIEW)).json()
        on = c.post("/api/cotton-sites/switch", json={"site": "cai", "on": True}, headers=h(ADM))
        bad = c.post("/api/cotton-sites/switch", json={"site": "cai", "on": "yes"}, headers=h(ADM)).status_code
        soon = c.post("/api/cotton-sites/read", json={"site": "mcx"}, headers=h(ADM))
        check(f"{k} the six sites (Gujcot, CAI, CCI, MCX, ICE, Cotlook) are listed, Gujcot first, each off here (Gujcot switched off "
              "for this part); a Viewer's switch is refused (403), an Admin's is kept; a site with no reader (MCX, ICE) says Coming soon",
              v == 403 and [s["id"] for s in p0["sites"]] == ["gujcot", "cai", "cci", "mcx", "ice", "cotlook"] and not any(s["on"] for s in p0["sites"])
              and [s["id"] for s in p0["sites"] if s["reader"]] == ["gujcot", "cai", "cci", "cotlook"]
              and on.status_code == 200 and on.json()["sites"][1]["on"] is True and bad == 400 and soon.status_code == 400
              and "Coming soon" in soon.json().get("detail", ""), str((v, on.status_code, bad, soon.text[:120])))

        # ---------------------------------------------------------------- the timer and the first OK
        web.home = '<a href="https://caionline.in/uploads/cards/doc/5th_March_2019_CAI_Upcountry_Spot_Rates.pdf">'
        web.pdf = sheet_pdf(sheet_lines("5th March 2019", 61200))
        early, sunday = cotton_sites.tick(_ist(2019, 3, 5, 15, 30)), cotton_sites.tick(_ist(2019, 3, 3, 16, 30))
        t1 = cotton_sites.tick(_ist(2019, 3, 5, 16, 5))
        t1b = cotton_sites.tick(_ist(2019, 3, 5, 16, 10))
        cot = lambda: [(str(x[0])[:10], float(x[1])) for x in common.get_masters()["Cotton_Prices"][["Date", "Price"]].values.tolist()]  # noqa: E731
        p1 = c.get("/api/cotton-sites", headers=h(ADM)).json()
        waiting = p1["waiting"]
        check(f"{k} the timer reads CAI once a day from 4 PM India time (not before, not on a Sunday, not twice); the first reading waits "
              "for a person's OK and is not in the cotton prices yet",
              early is None and sunday is None and t1 and t1[0]["status"] == "Waiting for an OK" and t1b is None
              and len(waiting) == 1 and waiting[0]["price"] == 61200 and waiting[0]["day"] == "2019-03-05" and ("2019-03-05", 61200.0) not in cot(),
              str((early, sunday, t1, t1b, waiting)))
        refused = c.post("/api/cotton-sites/decide", json={"id": waiting[0]["id"], "keep": True}, headers=h(VIEW)).status_code
        kept = c.post("/api/cotton-sites/decide", json={"id": waiting[0]["id"], "keep": True}, headers=h(ADM))
        again = c.post("/api/cotton-sites/decide", json={"id": waiting[0]["id"], "keep": True}, headers=h(ADM)).status_code
        web.home = '<a href="https://caionline.in/uploads/cards/doc/6th_March_2019_CAI_Upcountry_Spot_Rates.pdf">'
        web.pdf = sheet_pdf(sheet_lines("6th March 2019", 61500))
        t2 = cotton_sites.tick(_ist(2019, 3, 6, 16, 5))
        check(f"{k} a person's OK (an Admin's; a Viewer's refused) puts the reading into the cotton prices (Shankar-6, its CAI source); "
              "decided once only; the site's next reading waits for a person's OK again (never kept by itself)",
              refused == 403 and kept.status_code == 200 and again == 409 and ("2019-03-05", 61200.0) in cot()
              and t2 and t2[0]["kept"] is False and t2[0]["status"] == "Waiting for an OK" and ("2019-03-06", 61500.0) not in cot()
              and [w["day"] for w in kept.json()["waiting"]] == [] and [w["day"] for w in c.get("/api/cotton-sites", headers=h(ADM)).json()["waiting"]] == ["2019-03-06"],
              str((refused, kept.status_code, again, t2)))

        # ---------------------------------------------------------------- nothing new: tried again until 8 PM
        n0 = len(web.calls)                                     # the home page still links the 6th's sheet on the 7th
        r1 = cotton_sites.tick(_ist(2019, 3, 7, 16, 5))
        r2 = cotton_sites.tick(_ist(2019, 3, 7, 16, 20))        # under 30 minutes: not yet
        r3 = cotton_sites.tick(_ist(2019, 3, 7, 16, 40))
        r4 = cotton_sites.tick(_ist(2019, 3, 7, 20, 5))         # after 8 PM: no more tries
        web.home = ('<a href="https://caionline.in/uploads/cards/doc/6th_March_2019_CAI_Upcountry_Spot_Rates.pdf">'
                    '<a href="https://caionline.in/uploads/cards/doc/11th_March_2019_CAI_Upcountry_Spot_Rates.pdf">')     # its words say the 6th
        r5 = cotton_sites.tick(_ist(2019, 3, 11, 16, 5))
        check(f"{k} a read with nothing new is tried again every 30 minutes until 8 PM, then not; the newest sheet's file name gives "
              "the reading's day (the 11th's sheet is the 11th's, whatever its words say)",
              r1 and r1[0]["status"] == "Nothing new" and r2 is None and r3 and r3[0]["status"] == "Nothing new" and r4 is None
              and r5 and r5[0]["day"] == "2019-03-11" and r5[0]["status"] == "Waiting for an OK" and len(web.calls) - n0 == 6,
              str((r1, r2, r3, r4, r5)))

        # ---------------------------------------------------------------- a failed keep; one site's error never skips the others
        real_keep, real_auto, real_read = cotton_sites._keep, cotton_sites.AUTO_KEEP_AFTER_FIRST, cotton_sites.read
        try:
            cotton_sites.AUTO_KEEP_AFTER_FIRST = True
            with st.tx(write=fx.KIND) as cc:
                cc.run("UPDATE cotton_site SET trusted = TRUE WHERE site = 'cai'")

            def boom(*a, **kw):
                raise RuntimeError("the rate master is busy")
            cotton_sites._keep = boom
            web.home = '<a href="https://caionline.in/uploads/cards/doc/8th_March_2019_CAI_Upcountry_Spot_Rates.pdf">'
            web.pdf = sheet_pdf(sheet_lines("8th March 2019", 61700))
            f1 = cotton_sites.read("cai", today=dt.date(2019, 3, 8), stamp="2019-03-08T10:35:00")
            with st.tx() as cc:
                st8 = cc.one("SELECT status FROM cotton_reading WHERE site = 'cai' AND day = '2019-03-08'")
                last8 = cc.one("SELECT last_status FROM cotton_site WHERE site = 'cai'")[0]
            cotton_sites._keep = real_keep
            cotton_sites.AUTO_KEEP_AFTER_FIRST = False
            c.post("/api/cotton-sites/switch", json={"site": "cci", "on": True}, headers=h(ADM))

            def one_fails(site, **kw):
                if site == "cai":
                    raise RuntimeError("CAI's page changed")
                return {"site": site, "status": "Nothing new", "ok": True}
            cotton_sites.read = one_fails
            both = cotton_sites.tick(_ist(2019, 3, 9, 16, 5))
            with st.tx() as cc:
                cai9 = cc.one("SELECT last_status FROM cotton_site WHERE site = 'cai'")[0]
        finally:
            cotton_sites._keep, cotton_sites.AUTO_KEEP_AFTER_FIRST, cotton_sites.read = real_keep, real_auto, real_read
        check(f"{k} a reading whose keep fails goes back to waiting for a person and its site says Failed; one site's error is noted "
              "on it and the other sites are still read",
              f1["ok"] is False and st8 and st8[0] == "waiting" and last8.startswith("Failed: keeping")
              and both and [x["site"] for x in both] == ["cai", "cci"] and both[0]["ok"] is False and both[1]["ok"] is True
              and cai9.startswith("Failed: CAI's page changed") and ("2019-03-08", 61700.0) not in cot(),
              str((f1, st8, last8, both, cai9)))
        cai_calls = len(web.calls)

        # ---------------------------------------------------------------- CCI's floor prices and Cotlook's A Index (18 Dec 2026)
        cday, crows = cotton_sites.parse_cci_text("\n".join(cci_lines("12.03.2019", 61400, 60800)))
        clink = cotton_sites.cci_link('<a href="https://cotcorp.org.in/storage/AnnouncementDocument/Announcement_1_FLOOR_PRICE__11.03.2019_2018-19.pdf">'
                                      '<a href="/storage/AnnouncementDocument/Announcement_2_FLOOR_PRICE__12.03.2019_2018-19.pdf">'
                                      '<a href="https://cotcorp.org.in/storage/AnnouncementDocument/Announcement_3_Notice.pdf">')
        # 18 Dec 2026: the export sheet (CFR, US cents a pound) listed first, neither dated in its name: the e-auction one is read
        xlink = cotton_sites.cci_link('<a href="/storage/AnnouncementDocument/Announcement_9_Floor_Price_for_Export_2018-19.pdf">'
                                      '<a href="/storage/AnnouncementDocument/Announcement_8_FLOOR_PRICE_2018-19.pdf">')
        lday, lval = cotton_sites.parse_cotlook(cotlook_page("11th Mar, 2019", "71.25"))
        check(f"{k} CCI's floor price sheet reads a row per branch and variety (staple, micronaire, Rs per candy), its newest sheet found by "
              "the date in its file name; Cotlook's home page gives the A Index (US cents a pound) and its date",
              cday == "2019-03-12" and [(r["branch"], r["variety"], r["staple"], r["price"]) for r in crows]
              == [("Alphapur", "S6 SUP", "28", 61400.0), ("Betapur", "MECH MOD", "29.5+", 60800.0)]
              and clink == "https://cotcorp.org.in/storage/AnnouncementDocument/Announcement_2_FLOOR_PRICE__12.03.2019_2018-19.pdf"
              and xlink == "https://cotcorp.org.in/storage/AnnouncementDocument/Announcement_8_FLOOR_PRICE_2018-19.pdf"
              and (lday, lval) == ("2019-03-11", 71.25), str((cday, crows, clink, xlink, lday, lval)))
        s6_before = next((i["points"] for i in market.cottons() if i["id"] == "cotton:Shankar-6"), None)
        web.cci_home = f'<a href="{clink}">'
        web.cci_pdf = sheet_pdf(cci_lines("12.03.2019", 61400, 60800))
        web.cotlook = cotlook_page("11th Mar, 2019", "71.25")
        rc = cotton_sites.read("cci", today=dt.date(2019, 3, 12), stamp="2019-03-12T10:35:00")
        rc2 = cotton_sites.read("cci", today=dt.date(2019, 3, 12), stamp="2019-03-12T11:05:00")
        rl = cotton_sites.read("cotlook", today=dt.date(2019, 3, 12), stamp="2019-03-12T10:36:00")
        wait = {w["variety"]: w for w in c.get("/api/cotton-sites", headers=h(ADM)).json()["waiting"]}
        names = ["CCI Alphapur S6 SUP 28 mm", "CCI Betapur MECH MOD 29.5+ mm", "Cotlook A Index"]
        check(f"{k} CCI and Cotlook are read (through the fake): each CCI row and the A Index wait for a person's OK with their unit "
              "(Rs per candy; US cents/lb), none in the cotton prices yet; a second read the same day finds them read already",
              rc["ok"] and rc["status"] == "Waiting for an OK" and rc["readings"] == 2 and rc2["status"] == "Already read"
              and rl["ok"] and rl["status"] == "Waiting for an OK" and all(n in wait for n in names)
              and wait[names[0]]["unit"] == "Rs per candy" and wait[names[2]]["unit"] == "US cents/lb" and wait[names[2]]["price"] == 71.25
              and not any(str(x[0])[:10] == "2019-03-11" and float(x[1]) == 71.25 for x in common.get_masters()["Cotton_Prices"][["Date", "Price"]].values.tolist()),
              str((rc, rc2, rl, sorted(wait))))
        for n in names[:1] + names[2:]:
            c.post("/api/cotton-sites/decide", json={"id": wait[n]["id"], "keep": True}, headers=h(ADM))
        from rules import rates
        rates.add_cotton({"date": "2019-03-13", "price": 61900, "source": "CAI upcountry spot rates, 2019-03-13 (typed, market check)"}, who=ADM)
        cmap = {i["id"]: i for i in market.cottons()}
        cl, cc1, s6 = cmap.get("cotton:Cotlook A Index") or {}, cmap.get("cotton:" + names[0]) or {}, cmap.get("cotton:Shankar-6") or {}
        figs2 = market.figures()
        msg2 = notify.message(["cotton:Cotlook A Index"], figs2, None, dt.date(2019, 3, 14))
        check(f"{k} kept, the A Index is its own cotton series in US cents/lb and a CCI row its own in Rs/candy, never mixed into "
              "Shankar-6 (its points unchanged but for the price typed after them, which still goes to Shankar-6); the 7 AM message "
              "writes the A Index in its unit, not rupees",
              cl.get("unit") == "US cents/lb" and cl.get("value") == 71.25 and cc1.get("unit") == "Rs/candy" and cc1.get("value") == 61400
              and [p for p in s6.get("points", []) if p[0] != "2019-03-13"] == s6_before and ["2019-03-13", 61900.0] in s6.get("points", [])
              and "Cotlook A Index 71.25 US cents/lb" in msg2["body"] and "Rs" not in msg2["body"].split("Cotlook A Index")[1][:20],
              str((cl.get("unit"), cl.get("value"), cc1.get("unit"), msg2["body"][:200])))
        _other_varieties_apart(c, check, k)
        check(f"{k} no check reached the network (CAI, CCI and Cotlook read only through the fake)", not reached and cai_calls == 12
              and len(web.calls) - cai_calls == 5, str((reached, web.calls)))

        # ---------------------------------------------------------------- GP, 18 Dec 2026: CAI goes in by itself; the gap filled
        cotton_sites.AUTO_SITES = auto_sites
        cotton_sites._asked_empty.clear()
        asked = []

        def cai_day(url, form):
            asked.append(form["date"])
            d = dt.datetime.strptime(form["date"], "%d-%m-%Y").date()
            if d.isoformat() == "2019-03-20":        # a holiday: no Shankar-6 that day
                return b'{"list": []}'
            return ('{"list": [{"grade_standard": "ICS-105", "growth": "GUJ", "staple": "29 mm", "per_candy": "%d"}]}' % (60000 + d.day)).encode()
        cotton_sites.use(get=web.get, post=cai_day)
        today = dt.date(2019, 3, 30)
        due = [x.isoformat() for x in cotton_sites.gap_days(today)]
        vers = lambda: st._read(lambda cc: cc.one("SELECT count(*) FROM rate_version")[0])     # noqa: E731
        v0 = vers()
        f1 = cotton_sites.fill(today, limit=len(due))
        held = dict(cot())
        f2 = cotton_sites.fill(today)
        web.home = '<a href="https://caionline.in/uploads/cards/doc/30th_March_2019_CAI_Upcountry_Spot_Rates.pdf">'
        web.pdf = sheet_pdf(sheet_lines("30th March 2019", 62300))
        t30 = cotton_sites.tick(_ist(2019, 3, 30, 16, 5))
        want = [x for x in due if x != "2019-03-20"]
        check(f"{k} CAI goes in by itself (GP, 18 Dec 2026): the gap in Shankar-6 is filled from CAI's rates by date, every working "
              "day with no price, as one rate version (a holiday with none left out, not asked again); the day's sheet read at 4 PM is "
              "kept with no OK",
              bool(due) and "2019-03-20" in due and all(x.weekday() != 6 for x in map(dt.date.fromisoformat, due))
              and f1 == {"asked": len(due), "found": len(want), "kept": True} and vers() - v0 >= 1
              and all(held.get(x) == 60000 + int(x[8:]) for x in want) and f2 is None
              and t30 and t30[0]["status"] == "Kept" and ("2019-03-30", 62300.0) in cot(),
              str((due, f1, f2, t30, [(x, held.get(x)) for x in want[:5]])))

        # ---------------------------------------------------------------- GP, 19 Dec 2026: Shankar-6 follows Gujcot, CAI the backup
        gday, gval = cotton_sites.parse_gujcot(gujcot_page("2019-03-28", 61900, 62200))
        check(f"{k} Gujcot's spot rate card reads its date and Shankar 6, 29 mm: the low, the high and the average (the price)",
              gday == "2019-03-28" and gval == {"low": 61900.0, "high": 62200.0, "price": 62050.0}, str((gday, gval)))
        for d, lo in (("2019-03-19", 60900), ("2019-03-21", 61000), ("2019-03-22", 61100), ("2019-03-25", 61200), ("2019-03-26", 61300), ("2019-03-28", 61400),
                      ("2019-03-29", 61500), ("2019-03-30", 62400)):
            web.gujcot[d] = gujcot_page(d, lo, lo + 200)         # none for the 23rd or the 27th (no market): the day before's card shows
        before = dict(cot())
        real_back = cotton_sites.FILL_BACK
        try:
            cotton_sites.FILL_BACK = 10                          # 20 to 29 March: a few made-up days, never a year
            off = cotton_sites.fill(dt.date(2019, 3, 30), limit=50)
            on = c.post("/api/cotton-sites/switch", json={"site": "gujcot", "on": True}, headers=h(ADM)).status_code
            due = [x.isoformat() for x in cotton_sites.gujcot_due(dt.date(2019, 3, 30))]
            v0 = vers()
            g1 = cotton_sites.fill(dt.date(2019, 3, 30), limit=50)
            v1 = vers()
            g2 = cotton_sites.fill(dt.date(2019, 3, 30), limit=50)
        finally:
            cotton_sites.FILL_BACK = real_back
        rows = [(str(x[0])[:10], float(x[1]), str(x[2])) for x in common.get_masters()["Cotton_Prices"][["Date", "Price", "Source"]].values.tolist()]
        day_rows = lambda d: [r for r in rows if r[0] == d]     # noqa: E731
        check(f"{k} with Gujcot switched on, the days gone by follow Gujcot (GP, 19 Dec 2026): each working day whose Shankar-6 is "
              "not Gujcot's is asked of it, newest first; its average takes the place of CAI's price (one row a day, its range in the "
              "source); a day Gujcot has no card for keeps CAI's; one rate version; nothing asked again",
              off is None and on == 200 and due[:3] == ["2019-03-29", "2019-03-28", "2019-03-27"] and "2019-03-24" not in due
              and g1 and g1["found"] == 6 and g1["kept"] is True and v1 - v0 == 1 and g2 is None
              and day_rows("2019-03-28") == [("2019-03-28", 61500.0, "Gujcot spot rate, 2019-03-28 (gujcot.com): average of Rs 61,400 to 61,600")]
              and [r[1] for r in day_rows("2019-03-21")] == [61100.0] and [r[1] for r in day_rows("2019-03-27")] == [before["2019-03-27"]]
              and [r[1] for r in day_rows("2019-03-23")] == [before["2019-03-23"]],
              str((off, on, due, g1, g2, v1 - v0, day_rows("2019-03-28"), day_rows("2019-03-27"))))
        web.home = '<a href="https://caionline.in/uploads/cards/doc/1st_April_2019_CAI_Upcountry_Spot_Rates.pdf">'
        web.pdf = sheet_pdf(sheet_lines("1st April 2019", 62600))
        rg = cotton_sites.read("gujcot", today=dt.date(2019, 3, 30), stamp="2019-03-30T11:00:00")
        rc1 = cotton_sites.read("cai", today=dt.date(2019, 4, 1), stamp="2019-04-01T10:35:00")
        web.gujcot["2019-04-01"] = gujcot_page("2019-04-01", 62700, 62900)
        rg1 = cotton_sites.read("gujcot", today=dt.date(2019, 4, 1), stamp="2019-04-01T11:05:00")
        web.home = '<a href="https://caionline.in/uploads/cards/doc/2nd_April_2019_CAI_Upcountry_Spot_Rates.pdf">'
        web.pdf = sheet_pdf(sheet_lines("2nd April 2019", 62650))
        web.gujcot["2019-04-02"] = gujcot_page("2019-04-02", 62800, 63000)
        try:
            cotton_sites.FILL_BACK = 10
            t2a = cotton_sites.tick(_ist(2019, 4, 2, 16, 5))
        finally:
            cotton_sites.FILL_BACK = real_back
        s6 = dict(cot())
        rows = [(str(x[0])[:10], float(x[1])) for x in common.get_masters()["Cotton_Prices"][["Date", "Price"]].values.tolist()]
        check(f"{k} the day's read: Gujcot's price takes the place of CAI's kept earlier that day (30 March, 1 April); CAI read after "
              "Gujcot's price is in is not needed; the timer reads Gujcot first",
              rg["ok"] and rg["kept"] and s6.get("2019-03-30") == 62500.0 and ("2019-03-30", 62300.0) not in rows
              and rc1["ok"] and rc1["kept"] and rg1["ok"] and rg1["kept"] and [r for r in rows if r[0] == "2019-04-01"] == [("2019-04-01", 62800.0)]
              and t2a and [x["site"] for x in t2a][:2] == ["gujcot", "cai"] and t2a[0]["status"] == "Kept"
              and t2a[1]["status"] == "Not needed: the day's price is held" and [r for r in rows if r[0] == "2019-04-02"] == [("2019-04-02", 62900.0)],
              str((rg, rc1, rg1, t2a, [r for r in rows if r[0] in ("2019-03-30", "2019-04-01", "2019-04-02")])))
    finally:
        cotton_sites.AUTO_SITES = auto_sites
        price_import._get = real_get
        cotton_sites.use()
        with st.tx(write="dated") as cc:
            cc.run("DELETE FROM yarn_rate_dated WHERE source = %s", (SRC,))
            cc.run("UPDATE store_state SET version = version + 1 WHERE kind = 'dated'")
        with st.tx(write=fx.KIND) as cc:
            cc.run("DELETE FROM fx_daily WHERE fetched_at = %s", (SRC,))
            cc.run("DELETE FROM cotton_reading")
            cc.run("DELETE FROM cotton_site")
        _drop_2019_cotton()


VARIETY_SRC = "Market check, other variety"        # the rows _other_varieties_apart keeps for a moment (taken away by _drop_2019_cotton)


def _other_varieties_apart(c, check, k):
    """A Cotlook row and a CCI row kept as the newest cotton prices: Home's cotton tile, Insights' cotton by year, /api/cotton,
    the assistant's cotton_prices and add_cotton_price's check against the newest price all still read Shankar-6 alone."""
    import json
    import pandas as pd
    from foundation import clock
    from rules import common, rates
    today = clock.today_india().isoformat()

    def s6_rows():
        cot = common.get_masters()["Cotton_Prices"]
        v = cot["Variety"].fillna("").astype(str).str.strip() if "Variety" in cot.columns else cot["Date"].map(lambda _: "")
        mine = cot[v.str.lower().str.replace(r"[^a-z0-9]", "", regex=True).isin(["", "nan", "shankar6"])]     # "Shankar 6", "Shankar-6" or blank
        mine = mine.assign(Date=pd.to_datetime(mine["Date"], errors="coerce"), Price=pd.to_numeric(mine["Price"], errors="coerce"))
        return mine.dropna(subset=["Date", "Price"]).sort_values("Date", kind="stable")
    s6 = s6_rows()
    rates.add_cotton({"date": today, "price": 150000, "variety": "CCI Alphapur S6 SUP 28 mm", "unit": "Rs per candy",
                      "source": VARIETY_SRC + " (CCI)"}, who=ADM)
    rates.add_cotton({"date": today, "price": 71.25, "variety": "Cotlook A Index", "unit": "US cents/lb", "source": VARIETY_SRC + " (Cotlook)"}, who=ADM)
    last = s6.iloc[-1]
    tile = c.get("/api/dashboard", headers=h(GP)).json().get("cotton") or {}
    years = {y["year"]: y for y in c.get("/api/insights", headers=h(GP)).json().get("cotton_years", [])}
    mine_y = s6[s6["Date"].dt.year == last["Date"].year]["Price"]
    api = c.get("/api/cotton", headers=h(GP)).json()
    others = {o["variety"]: o for o in api.get("others", [])}
    tok = "m" * 40
    keep = os.environ.get("RIGHTPRICE_MCP_TOKEN")
    os.environ["RIGHTPRICE_MCP_TOKEN"] = tok
    hd = {"Authorization": "Bearer " + tok, "Accept": "application/json, text/event-stream", "Content-Type": "application/json"}

    def call(tool_, **args):
        r = c.post("/mcp", headers=hd, json={"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": tool_, "arguments": args}}).json()
        try:
            return json.loads(r["result"]["content"][0]["text"])
        except ValueError:
            return {"error": r["result"]["content"][0]["text"]}
    try:
        tool = call("cotton_prices", last=5000)
        typed = round(float(last["Price"]) * 1.01)             # near Shankar-6's newest, far from the A Index's 71.25 and CCI's 150,000
        added = call("add_cotton_price", date=today, price_per_candy=typed, source=VARIETY_SRC + " (typed)")
    finally:
        if keep is None:
            os.environ.pop("RIGHTPRICE_MCP_TOKEN", None)
        else:
            os.environ["RIGHTPRICE_MCP_TOKEN"] = keep
    was = added.get("latest_before") or {}
    check(f"{k} with a Cotlook row and a CCI row kept as the newest cotton prices, Home's cotton tile, Insights' cotton by year, "
          "/api/cotton, the assistant's cotton_prices and add_cotton_price's check against the newest price read Shankar-6 alone "
          "(the others apart under their own variety and unit)",
          tile.get("price") == float(last["Price"]) and tile.get("date") == last["Date"].date().isoformat()
          and years.get(last["Date"].year, {}).get("high") == float(mine_y.max()) and years[last["Date"].year]["low"] == float(mine_y.min())
          and len(api["points"]) == len(s6) and api["points"][-1] == [last["Date"].date().isoformat(), float(last["Price"])]
          and api.get("unit") and "cents" not in api["unit"]
          and others.get("Cotlook A Index", {}).get("unit") == "US cents/lb" and others["Cotlook A Index"]["points"][-1] == [today, 71.25]
          and others.get("CCI Alphapur S6 SUP 28 mm", {}).get("unit") == "Rs per candy"
          and tool.get("held") == len(s6) and tool.get("unit") == api["unit"]
          and {o["variety"]: o["unit"] for o in tool.get("other_varieties", [])}.get("Cotlook A Index") == "US cents/lb"
          and "error" not in added and float(was.get("Price", 0)) == float(last["Price"]) and common.cotton_variety(was.get("Variety")) == "Shankar-6",
          str((tile, years.get(last["Date"].year), len(api["points"]), len(s6), api.get("unit"), sorted(others), tool.get("held"), added))[:600])


def _drop_2019_cotton():
    """The made-up 2019 cotton prices a person's Keep put in the rate master: taken away again (one more rate version)."""
    from rules import common, rates
    at, m = common.get_masters_at()
    cot = m["Cotton_Prices"]
    if not len(cot) or "Source" not in cot.columns:
        return
    mine = cot["Source"].astype(str).str.startswith(("CAI upcountry spot rates, 2019-", "CAI spot rates, 2019-", "Gujcot spot rate, 2019-",
                                                     "CCI floor price for e-auction, 2019-", "Cotlook A Index, 2019-", VARIETY_SRC))
    if mine.any():
        m = dict(m)
        m["Cotton_Prices"] = cot[~mine].reset_index(drop=True)
        rates.save_masters(m, reason="Market check: its made-up 2019 cotton prices taken away", who=ADM, base=at)


def access_ok():
    """The addresses' permissions: the figures for whoever opens Market prices, a reading's decision an Admin's."""
    from rules import access
    return access.ROUTES["GET /api/market"] == "page:prices" and access.ROUTES["POST /api/cotton-sites/decide"] == "do:edit_rates"
