"""check_server.py's part "market_today" (GP, 17 Dec 2026, "Market prices like a trading app", stage 3; rules/market.py and
rules/cotton_sites.py): the Dashboard's one endpoint (GET /api/market), the bell's strip (?view=today) and the 7 AM message
read the same figures; a yarn's "Today %" is against last month (1M); Cotton › Bring in prices' sites: CAI's Upcountry Spot
Rates sheet read (a made-up sheet, made here as a PDF), its first reading waiting for a person's OK, the next going in by
itself; an Admin's switch; the sites with no reader say Coming soon. Made-up rates, people and days (2019 for cotton, made-up
FBIL rates); the web is replaced by a fake and any real web read fails the part. Everything it wrote is taken away at the end,
but the two made-up 2019 cotton prices kept (a rate version each, as a person's OK makes them)."""
import datetime as dt
import os

ADM, VIEW, GP = "mkt.admin@example.com", "mkt.viewer@example.com", "gp@example.com"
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


class FakeWeb:
    def __init__(self):
        self.home, self.pdf, self.calls = "", b"", []

    def get(self, url):
        self.calls.append(url)
        if url == "https://caionline.in/":
            return self.home.encode()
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
    from rules import common, cotton_sites, fx, market, notify, yarn_prices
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
              and s6.get("value") is not None and access_ok(c), str((r.status_code, y30.get("pct"), want_pct, usd.get("pct")))[:400])
        check(f"{k} the strip (Market today): USD, EUR, Shankar-6 and the person's first yarn picked for 7 AM; ?view=today gives those four "
              "with their last points only (the bell)",
              d.get("today") == ["fx:USD", "fx:EUR", "cotton:Shankar-6", "yarn:" + yarn]
              and [i["id"] for i in c.get("/api/market", params={"view": "today"}, headers=h(VIEW)).json()["items"]] == d["today"]
              and all(len(i["points"]) <= 40 for i in c.get("/api/market", params={"view": "today"}, headers=h(VIEW)).json()["items"]), str(d.get("today")))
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
        link = cotton_sites.cai_link('<a href="https://caionline.in/uploads/cards/doc/5th_March_2019_CAI_Upcountry_Spot_Rates.pdf" style="x">')
        check(f"{k} CAI's Upcountry Spot Rates sheet reads by row (a staple over two lines, N.A. seasons); Shankar-6 is GUJ ICS-105 29 mm, "
              "Rs per candy, the current season; the home page's link to the newest sheet is found",
              day0 == "2019-03-05" and len(rows0) == 5 and rows0[0]["staple"] == "below22mm" and rows0[1]["per_candy"] is None
              and cotton_sites.shankar6(rows0) == 61200 and link == "https://caionline.in/uploads/cards/doc/5th_March_2019_CAI_Upcountry_Spot_Rates.pdf",
              str((day0, rows0[:2])))

        # ---------------------------------------------------------------- the switches: an Admin's
        v = c.post("/api/cotton-sites/switch", json={"site": "cai", "on": True}, headers=h(VIEW)).status_code
        p0 = c.get("/api/cotton-sites", headers=h(VIEW)).json()
        on = c.post("/api/cotton-sites/switch", json={"site": "cai", "on": True}, headers=h(ADM))
        bad = c.post("/api/cotton-sites/switch", json={"site": "cai", "on": "yes"}, headers=h(ADM)).status_code
        soon = c.post("/api/cotton-sites/read", json={"site": "mcx"}, headers=h(ADM))
        check(f"{k} the four sites (CAI, CCI, MCX, ICE / Cotlook) are listed, each off at first; a Viewer's switch is refused (403), an "
              "Admin's is kept; a site with no reader says Coming soon",
              v == 403 and [s["id"] for s in p0["sites"]] == ["cai", "cci", "mcx", "ice"] and not any(s["on"] for s in p0["sites"])
              and on.status_code == 200 and on.json()["sites"][0]["on"] is True and bad == 400 and soon.status_code == 400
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
              "decided once only; from then on the site's readings go in by themselves",
              refused == 403 and kept.status_code == 200 and again == 409 and ("2019-03-05", 61200.0) in cot()
              and t2 and t2[0]["kept"] is True and ("2019-03-06", 61500.0) in cot() and not kept.json()["waiting"],
              str((refused, kept.status_code, again, t2)))
        check(f"{k} no check reached the network (CAI read only through the fake)", not reached and len(web.calls) == 4, str((reached, web.calls)))
    finally:
        price_import._get = real_get
        cotton_sites.use()
        with st.tx(write="dated") as cc:
            cc.run("DELETE FROM yarn_rate_dated WHERE source = %s", (SRC,))
            cc.run("UPDATE store_state SET version = version + 1 WHERE kind = 'dated'")
        with st.tx(write=fx.KIND) as cc:
            cc.run("DELETE FROM fx_daily WHERE fetched_at = %s", (SRC,))
            cc.run("DELETE FROM cotton_reading")
            cc.run("DELETE FROM cotton_site")


def access_ok(c):
    """A person who may not open Market prices is refused the Dashboard's figures."""
    from rules import access
    return access.ROUTES["GET /api/market"] == "page:prices" and access.ROUTES["POST /api/cotton-sites/decide"] == "do:edit_rates"
