"""check_server.py's part "fx_daily" (GP, 17 Dec 2026, "Market prices like a trading app", stage 2; rules/fx_daily.py): USD and
EUR fetched every working day from FBIL, ECB as a marked backup, each month's rate the average of its daily FBIL rates, the
two switches (an Admin's alone), and the 7 AM "Market today" message's first line. On made-up rates, made-up people and
made-up months (2019, which no other check uses); the web is replaced by a fake (fx_daily.use), and any real web read during
the part fails it: no check reaches the network. Everything it wrote is taken away at the end."""
import datetime as dt
import os

ADM, BUY, VIEW, GP = "fxd.admin@example.com", "fxd.buyer@example.com", "fxd.viewer@example.com", "gp@example.com"
M1, M2 = "2019-03", "2019-04"           # made-up months: no other check has rates there


def h(email):
    return {"X-MS-CLIENT-PRINCIPAL-NAME": email}


def _ist(y, mo, d, hh, mi):
    return dt.datetime(y, mo, d, hh, mi, tzinfo=dt.timezone(dt.timedelta(hours=5, minutes=30))).timestamp()


def fbil_rows(days):
    """FBIL's answer as its page gets it (made-up rates): {day: (usd, eur)} -> its list, with a pair it is not asked for."""
    out = []
    for d, (u, e) in days.items():
        out += [{"processRunDate": f"{d} 00:00:00", "subProdName": "INR / 1 USD", "displayTime": f"{d} 13:00:00", "rate": u, "comments": ""},
                {"processRunDate": f"{d} 00:00:00", "subProdName": "INR / 1 EUR", "displayTime": f"{d} 13:00:00", "rate": e, "comments": ""},
                {"processRunDate": f"{d} 00:00:00", "subProdName": "INR / 1 GBP", "displayTime": f"{d} 13:00:00", "rate": 99.5, "comments": ""}]
    return out


class FakeWeb:
    def __init__(self):
        self.fbil, self.ecb, self.calls, self.fbil_down, self.fbil_drop = {}, {"USD": None, "EUR": None}, [], False, set()
        self.ecb_days = {"USD": {}, "EUR": {}}          # ECB's rates by day (the gap fill, GP 19 Dec 2026): {cur: {day: rate}}

    def get(self, url):
        self.calls.append(url)
        if "fbil.org.in" in url:
            if self.fbil_down:
                raise ValueError("the address answered 503")
            return [r for r in fbil_rows(self.fbil) if r["subProdName"][-3:] not in self.fbil_drop]
        cur = "USD" if "base=USD" in url else "EUR"
        if ".." in url:                               # ECB over days: /v1/<start>..<end>
            start, end = url.split("/v1/")[1].split("?")[0].split("..")
            days = {d: {"INR": r} for d, r in sorted(self.ecb_days[cur].items()) if start <= d <= end}
            return {"amount": 1.0, "base": cur, "start_date": start, "end_date": end, "rates": days}
        if self.ecb[cur] is None:
            raise ValueError("the address answered 503")
        d, r = self.ecb[cur]
        return {"amount": 1.0, "base": cur, "date": d, "rates": {"INR": r}}


def run(c, check, server):
    from rules import access
    mark = access.assistant_as(None)
    os.environ["RIGHTPRICE_ADMINS"] = GP
    try:
        _run(c, check, "Exchange rates fetched:")
    finally:
        os.environ.pop("RIGHTPRICE_ADMINS", None)
        access.assistant_reset(mark)


def _fx_alert(c, check, k, web, st, fx_daily, notify, count):
    """"Exchange rate today": pushed once a device once today's FBIL rate is in (never ECB's, never a weekend), until 6 PM, its
    own switch; on a made-up clock and a fake push service (notify.use), a device of the made-up Admin."""
    import json
    from cryptography.hazmat.primitives.asymmetric import ec
    from rules import webpush
    got, script = [], []

    def post(endpoint, headers, body, timeout=15.0):
        got.append((endpoint, body))
        if script and endpoint == ep:
            kind, status = script.pop(0)
            return webpush.Outcome(kind=kind, status=status, text="", error="")
        return webpush.Outcome(kind="answer", status=201, text="")
    clock = [_ist(2019, 4, 13, 14, 0)]
    notify.use(clock=lambda: clock[0], post=post)
    ua, auth = ec.generate_private_key(ec.SECP256R1()), os.urandom(16)
    ep = "https://fcm.googleapis.com/fcm/send/made-up-fx-device"
    try:
        on = c.post("/api/notifications/yarn/on", headers=h(ADM), json={"subscription": {"endpoint": ep, "keys": {
            "p256dh": webpush.b64u(webpush.public_bytes(ua.public_key())), "auth": webpush.b64u(auth)}}, "public_key": notify.server_key()[1]})
        mine = lambda: [json.loads(webpush.decrypt(b, ua, auth)) for e, b in got if e == ep]

        def at(y, mo, d, hh, mi):
            clock[0] = _ist(y, mo, d, hh, mi)
            fx_daily.tick(clock[0])
            return notify.fx_run(clock[0])
        sat = at(2019, 4, 13, 14, 0)                            # a Saturday: no FBIL rate of the day
        web.fbil_down, web.ecb = True, {"USD": ("2019-04-15", 70.25), "EUR": ("2019-04-15", 79.80)}
        ecb = at(2019, 4, 15, 13, 35)                           # FBIL late: ECB's backup kept, no push
        web.fbil_down = False
        web.fbil["2019-04-15"] = (70.30, 79.70)
        first = at(2019, 4, 15, 13, 40)                         # FBIL's rate in: pushed
        again = at(2019, 4, 15, 13, 45)
        twin = notify.fx_run(clock[0])                          # a second copy of the app on the same wake
        msgs = mine()
        check(f"{k} 1:31 PM (GP, 18 Dec 2026): no push on a Saturday or on ECB's backup; once FBIL's rate of the day is in, \"Exchange "
              "rate today\" once per device (USD and EUR with their change against the FBIL day before), never twice across two runs",
              on.status_code == 200 and sat.get("skipped") == "weekend" and ecb.get("skipped") == "no FBIL rate of today"
              and first.get("sent", 0) >= 1 and again.get("sent") == 0 and twin.get("sent") == 0 and len(msgs) == 1
              and msgs[0]["title"] == "Exchange rate today" and msgs[0]["body"] == "USD Rs 70.30 (+0.20) · EUR Rs 79.70 (−0.05) · FBIL 15 Apr"
              and msgs[0]["url"] == "/#fx", str((on.status_code, sat, ecb, first, again, twin, msgs)))
        web.fbil["2019-04-16"] = (70.35, 79.70)
        fx_daily.tick(_ist(2019, 4, 16, 13, 30))
        clock[0] = _ist(2019, 4, 16, 18, 0)
        after6 = notify.fx_run(clock[0])                        # first woken at 6 PM: dropped
        script[:] = [("answer", 429)]
        web.fbil["2019-04-17"] = (70.20, 79.90)
        busy = at(2019, 4, 17, 17, 0)                           # late, and the push service busy: tried again on the next wake
        late = at(2019, 4, 17, 17, 55)
        msgs2 = mine()
        check(f"{k} 1:31 PM: a rate first pushed at or after 6 PM is dropped; a late rate goes when it lands, until 6 PM; a 429 is tried "
              "again on the next wake (no change: \"(0.00)\")",
              after6 == {"day": "2019-04-16", "window": False} and busy.get("freed") == 1 and late.get("sent", 0) >= 1 and len(msgs2) == 3
              and msgs2[-1] == msgs2[-2] and msgs2[-1]["body"] == "USD Rs 70.20 (−0.15) · EUR Rs 79.90 (+0.20) · FBIL 17 Apr", str((after6, busy, late, msgs2[1:])))       # the 429'd try and the one taken
        sw = c.post("/api/fx-daily/settings", json={"fx_notify": False}, headers=h(ADM))
        bad = c.post("/api/fx-daily/settings", json={"fx_notify": False}, headers=h(BUY)).status_code
        web.fbil["2019-04-18"] = (70.10, 79.95)
        off = at(2019, 4, 18, 13, 35)
        c.post("/api/fx-daily/settings", json={"fx_notify": True}, headers=h(ADM))
        labels = c.get("/api/fx-daily", headers=h(VIEW)).json()["labels"]
        check(f"{k} 1:31 PM: its own switch (an Admin's), \"1:31 PM notification: USD and EUR\": off, nothing is pushed",
              sw.status_code == 200 and sw.json()["settings"]["fx_notify"] is False and bad == 403 and off.get("skipped") == "switched off"
              and len(mine()) == 3 and labels.get("fx_notify") == "1:31 PM notification: USD and EUR", str((sw.text[:200], bad, off, labels)))
    finally:
        notify.use()
        c.post("/api/notifications/yarn/off", headers=h(ADM), json={"endpoint": ep})
        with st.tx(write="notify") as cc:
            cc.run("DELETE FROM notify_claim WHERE day LIKE '2019-%%'")


def _gap(c, check, k, web, st, fx_daily, fx, count):
    """FBIL's answer stops at an old day (its site showed nothing after 11 Dec 2026 for a week, GP 19 Dec 2026): the afternoon's
    tries before the last keep waiting; its last try, the morning's catch-up and Fetch now keep ECB's rate for each working day
    after FBIL's newest, marked backup, never averaged; FBIL's later rate takes the backup's place. Made-up days 22-26 Apr 2019."""
    def kept(lo, hi):
        return [tuple(x) for x in st._read(lambda cc: cc.all("SELECT day, currency, rate, source FROM fx_daily WHERE day >= %s AND day <= %s "
                                                             "ORDER BY day, currency", (lo, hi)))]
    web.fbil_down, web.fbil_drop, web.ecb = False, set(), {"USD": None, "EUR": None}
    newest = max(d for d in web.fbil if d.startswith("2019-04"))               # FBIL's newest made-up day (18 Apr)
    web.ecb_days = {"USD": {"2019-04-22": 70.40, "2019-04-23": 70.50, "2019-04-24": 70.60, "2019-04-27": 70.9},
                    "EUR": {"2019-04-22": 80.10, "2019-04-23": 80.20, "2019-04-24": 80.30, "2019-04-27": 80.9}}
    avg0 = fx.table()[("USD", "2019-04")]
    web.calls.clear()
    early = fx_daily.tick(_ist(2019, 4, 23, 17, 0))           # not the last try: still waiting for FBIL, nothing from ECB
    none_yet = kept("2019-04-19", "2019-04-30")
    last = fx_daily.tick(_ist(2019, 4, 23, 17, 40))           # the afternoon's last try: FBIL given up on for 22 and 23 Apr
    got = kept("2019-04-19", "2019-04-30")
    avg1 = fx.table()[("USD", "2019-04")]
    check(f"{k} FBIL stuck on an old day: the afternoon's tries before the last wait (FBIL not out yet, nothing from ECB); its last try "
          "keeps ECB's rate of each working day after FBIL's newest (22 and 23 Apr, marked backup, the weekend skipped), says so, and the "
          "month's average stays on FBIL's days",
          early and early["status"].startswith("FBIL not out yet") and not none_yet and not [u for u in web.calls[:1] if ".." in u]
          and got == [("2019-04-22", "EUR", 80.1, fx_daily.ECB), ("2019-04-22", "USD", 70.4, fx_daily.ECB),
                      ("2019-04-23", "EUR", 80.2, fx_daily.ECB), ("2019-04-23", "USD", 70.5, fx_daily.ECB)]
          and last and last["ok"] and last["status"] == f"FBIL has nothing after {int(newest[-2:])} Apr · ECB used for 22 Apr to 23 Apr"
          and avg1 == avg0, str((early, none_yet, got, last, avg0, avg1)))
    am = fx_daily.tick(_ist(2019, 4, 25, 6, 35))              # the catch-up: up to the working day before (24 Apr)
    got2 = kept("2019-04-24", "2019-04-30")
    p = fx_daily.page()["latest"]["USD"]
    check(f"{k} the morning's catch-up fills up to the working day before (24 Apr, ECB), never today or a weekend; the tile shows the "
          "newest day (24 Apr, ECB backup) with its change against the backup's day before",
          am and am["status"] == "FBIL has nothing after %d Apr · ECB used for 22 Apr to 24 Apr" % int(newest[-2:])
          and got2 == [("2019-04-24", "EUR", 80.3, fx_daily.ECB), ("2019-04-24", "USD", 70.6, fx_daily.ECB)]
          and p["day"] == "2019-04-24" and p["source"] == fx_daily.ECB and p["prev_day"] == "2019-04-23" and p["change"] == round(70.6 - 70.5, 4),
          str((am, got2, p)))
    web.fbil["2019-04-22"] = (70.45, 80.15)
    web.fbil["2019-04-23"] = (70.55, 80.25)
    fx_daily.fetch("Fetch now", today=dt.date(2019, 4, 25), fill_to=dt.date(2019, 4, 24))
    got3 = kept("2019-04-22", "2019-04-30")
    avg3 = fx.table()[("USD", "2019-04")]
    check(f"{k} FBIL's rates of the filled days, once its site has them, take the backups' places and join the month's average; "
          "the day FBIL still lacks keeps its backup",
          got3 == [("2019-04-22", "EUR", 80.15, "FBIL"), ("2019-04-22", "USD", 70.45, "FBIL"), ("2019-04-23", "EUR", 80.25, "FBIL"),
                   ("2019-04-23", "USD", 70.55, "FBIL"), ("2019-04-24", "EUR", 80.3, fx_daily.ECB), ("2019-04-24", "USD", 70.6, fx_daily.ECB)]
          and avg3["rate"] != avg0["rate"] and avg3["source"].endswith(f"(average of {int(avg0['source'].split('of ')[1].split()[0]) + 2} daily FBIL rates)"),
          str((got3, avg0, avg3)))
    web.fbil_drop = {"USD", "EUR"}                            # FBIL dark for longer than its window: the newest day kept counts
    web.ecb_days = {"USD": {"2019-04-25": 70.7}, "EUR": {"2019-04-25": 80.4}}
    dark = fx_daily.fetch("Fetch now", today=dt.date(2019, 4, 26), fill_to=dt.date(2019, 4, 25))
    got4 = kept("2019-04-25", "2019-04-30")
    web.fbil_drop, web.ecb_days = set(), {"USD": {}, "EUR": {}}
    check(f"{k} FBIL's answer with no USD or EUR at all: each currency's newest day kept counts, ECB fills the days after it (25 Apr)",
          dark["ok"] and dark["status"] == "FBIL has nothing · ECB used for 25 Apr"
          and got4 == [("2019-04-25", "EUR", 80.4, fx_daily.ECB), ("2019-04-25", "USD", 70.7, fx_daily.ECB)], str((dark, got4)))


def _run(c, check, k):  # noqa: C901
    import price_import
    import store
    from rules import access, fx, fx_daily, notify
    st = store.get()
    for email, name, role in ((ADM, "Fxd Admin", "Admin"), (BUY, "Fxd Buyer", "Buyer"), (VIEW, "Fxd Viewer", "Viewer")):
        c.post("/api/users/add", json={"email": email, "name": name, "role": role}, headers=h(GP))
    web = FakeWeb()
    real_get, reached = price_import._get, []

    def no_network(*a, **kw):
        reached.append(a[0] if a else "")
        raise AssertionError("a check reached the network")
    price_import._get = no_network
    fx_daily.use(get=web.get)
    with st.tx(write=fx.KIND) as cc:        # Gujcot's cotton site (on since db/221) is market_today's part, never read here
        cc.run("UPDATE cotton_site SET on_off = FALSE WHERE site = 'gujcot'")
    rates_before = st.version("rates")

    def count(sql, args=()):
        return st._read(lambda cc: cc.one(sql, args)[0])

    def month_rates(cur, m):
        return st._read(lambda cc: cc.all("SELECT id, rate, source, entered_by, removed_at FROM fx_rate WHERE currency = %s AND substr(month, 1, 7) = %s ORDER BY id",
                                          (cur, m)))
    try:
        # ---------------------------------------------------------------- reading FBIL's and ECB's answers
        rows = fx_daily.parse_fbil(fbil_rows({"2019-03-01": (69.1234, 78.5)}))
        e = fx_daily.parse_ecb({"amount": 1.0, "base": "EUR", "date": "2019-03-01", "rates": {"INR": 78.4}}, "EUR")
        bad = []
        for junk in ({"x": 1}, "<html>", None):
            try:
                fx_daily.parse_fbil(junk)
                bad.append(junk)
            except ValueError:
                pass
        check(f"{k} FBIL's answer reads as USD and EUR by day (other pairs left out), ECB's as one rate; anything else is refused",
              sorted(rows) == [("EUR", "2019-03-01", 78.5), ("USD", "2019-03-01", 69.1234)] and e == ("EUR", "2019-03-01", 78.4) and not bad,
              str((rows, e, bad)))

        # ---------------------------------------------------------------- who may: an Admin's alone
        view = c.get("/api/fx-daily", headers=h(VIEW))
        refused = [c.post(p, json=b, headers=h(who)).status_code for who in (BUY, VIEW)
                   for p, b in (("/api/fx-daily/settings", {"fetch": False}), ("/api/fx-daily/fetch", {}))]
        d0 = view.json() if view.status_code == 200 else {}
        check(f"{k} anyone who opens Market prices reads the daily rates and the switches (all on at first); a Buyer's or a Viewer's "
              "switch or Fetch now is refused (403): every rate edit is an Admin's",
              view.status_code == 200 and d0.get("settings") == {"fetch": True, "notify": True, "fx_notify": True} and refused == [403] * 4
              and access.ROUTES["POST /api/fx-daily/settings"] == access.ROUTES["POST /api/fx-daily/fetch"] == "do:edit_rates"
              and not web.calls, str((view.status_code, d0.get("settings"), refused)))

        # ---------------------------------------------------------------- a rate paid is never touched
        paid = c.post("/api/fx-rates", json={"currency": "USD", "month": M1, "rate": 70.0, "source": "rate paid", "note": "made up"}, headers=h(ADM))
        web.fbil = {"2019-03-01": (69.10, 78.40), "2019-03-04": (69.30, 78.60), "2019-03-05": (69.20, 78.50), "2019-04-01": (69.50, 78.90)}
        r1 = c.post("/api/fx-daily/fetch", json={}, headers=h(ADM))
        b1 = r1.json() if r1.status_code == 200 else {}
        tab = fx.table()
        usd, eur = month_rates("USD", M1), month_rates("EUR", M1)
        auto_usd = [r for r in usd if r[3] == fx_daily.AUTO_WHO]
        check(f"{k} Fetch now (an Admin's): FBIL's USD and EUR kept by day (8 rates, source FBIL); each month's rate is the average of "
              "its daily FBIL rates, \"RBI reference rate (average of 3 daily FBIL rates)\"",
              r1.status_code == 200 and b1.get("status") == "OK" and b1.get("source") == "FBIL" and b1.get("new") == 8
              and count("SELECT count(*) FROM fx_daily WHERE day LIKE '2019-%%' AND source = 'FBIL'") == 8
              and tab[("EUR", M1)]["rate"] == round((78.40 + 78.60 + 78.50) / 3, 4)
              and tab[("EUR", M1)]["source"] == "RBI reference rate (average of 3 daily FBIL rates)"
              and tab[("USD", M2)]["source"] == "RBI reference rate (average of 1 daily FBIL rate)" and len(eur) == 1,
              str((r1.status_code, b1, tab.get(("EUR", M1)))))
        check(f"{k} a rate paid a person entered is never touched: it stays in force for its month (Rs 70.00), the FBIL average kept beside it",
              paid.status_code == 200 and tab[("USD", M1)]["rate"] == 70.0 and tab[("USD", M1)]["source"] == "rate paid"
              and len(auto_usd) == 1 and auto_usd[0][1] == round((69.10 + 69.30 + 69.20) / 3, 4) and auto_usd[0][4] is None,
              str(usd))

        # ---------------------------------------------------------------- the same again writes nothing; a new day moves the month
        n_rates, v_fx = count("SELECT count(*) FROM fx_rate"), st.version("fx")
        again = fx_daily.fetch("Fetch now", who=ADM, today=dt.date(2019, 4, 1))
        same = (count("SELECT count(*) FROM fx_rate"), count("SELECT count(*) FROM fx_daily WHERE day LIKE '2019-%%'"))
        web.fbil["2019-03-06"] = (69.40, 78.80)
        fx_daily.fetch("Fetch now", who=ADM, today=dt.date(2019, 4, 1))
        eur2 = month_rates("EUR", M1)
        check(f"{k} a fetch that brings nothing new writes no rate (only its line in the log); a new day's rate updates the month's average "
              "in place (one row, now of 4 days)",
              again["new"] == 0 and same == (n_rates, 8) and len(eur2) == 1 and eur2[0][1] == round((78.40 + 78.60 + 78.50 + 78.80) / 4, 4)
              and eur2[0][2].endswith("(average of 4 daily FBIL rates)") and st.version("fx") > v_fx, str((again, same, eur2)))

        # ---------------------------------------------------------------- FBIL down: ECB, marked, never averaged; FBIL's takes its place
        web.fbil_down = True
        web.ecb = {"USD": ("2019-04-02", 69.70), "EUR": ("2019-04-02", 79.10)}
        e1 = fx_daily.fetch("Fetch now", who=ADM, today=dt.date(2019, 4, 2))
        kept = st._read(lambda cc: cc.all("SELECT currency, rate, source FROM fx_daily WHERE day = '2019-04-02' ORDER BY currency"))
        apr = fx.table()[("USD", M2)]
        check(f"{k} FBIL cannot be read: ECB's rate is kept, marked \"ECB (backup)\", the fetch says \"FBIL late · ECB used\"; a month's "
              "average counts FBIL's rates only",
              e1["source"] == fx_daily.ECB and e1["status"] == "FBIL late · ECB used" and [tuple(x) for x in kept] == [("EUR", 79.1, "ECB (backup)"), ("USD", 69.7, "ECB (backup)")]
              and apr["rate"] == 69.5 and apr["source"].endswith("(average of 1 daily FBIL rate)"), str((e1, kept, apr)))
        web.fbil_down = False
        web.fbil["2019-04-02"] = (69.60, 79.00)
        fx_daily.fetch("Fetch now", who=ADM, today=dt.date(2019, 4, 2))
        kept2 = st._read(lambda cc: cc.all("SELECT currency, rate, source FROM fx_daily WHERE day = '2019-04-02' ORDER BY currency"))
        web.fbil_down = True
        fx_daily.fetch("Fetch now", who=ADM, today=dt.date(2019, 4, 2))
        kept3 = st._read(lambda cc: cc.all("SELECT currency, rate, source FROM fx_daily WHERE day = '2019-04-02' ORDER BY currency"))
        web.fbil_down, web.ecb = True, {"USD": None, "EUR": None}
        e3 = fx_daily.fetch("Fetch now", who=ADM, today=dt.date(2019, 4, 2))
        web.fbil_down = False
        check(f"{k} FBIL's rate of the same day takes the backup's place, and a backup never takes FBIL's; with neither readable the "
              "fetch says it failed and keeps nothing",
              [tuple(x) for x in kept2] == [("EUR", 79.0, "FBIL"), ("USD", 69.6, "FBIL")] and kept3 == kept2
              and e3["status"].startswith("Failed: FBIL could not be read") and not e3["ok"], str((kept2, kept3, e3["status"])))

        # ---------------------------------------------------------------- the timer: 1:30 PM and 6:30 AM, working days, its switch
        web.calls.clear()
        web.fbil["2019-04-03"] = (69.65, 79.05)
        t_sat, t_early = fx_daily.tick(_ist(2019, 4, 6, 13, 50)), fx_daily.tick(_ist(2019, 4, 3, 13, 25))
        pm1 = fx_daily.tick(_ist(2019, 4, 3, 13, 50))
        pm2 = fx_daily.tick(_ist(2019, 4, 3, 14, 30))
        am1, am2 = fx_daily.tick(_ist(2019, 4, 4, 6, 35)), fx_daily.tick(_ist(2019, 4, 4, 6, 40))
        check(f"{k} the timer: nothing on a Saturday or before 1:30 PM; at 1:50 PM one fetch (today's FBIL rate in: OK) and none after it "
              "that day; at 6:35 AM the catch-up once (its slot claimed: never twice)",
              t_sat is None and t_early is None and pm1 and pm1["status"] == "OK" and pm2 is None and am1 and am1["status"] == "OK" and am2 is None
              and len([u for u in web.calls if "fbil" in u]) == 2, str((t_sat, t_early, pm1, pm2, am1, am2, web.calls)))
        late = fx_daily.tick(_ist(2019, 4, 5, 13, 30))           # GP, 18 Dec 2026: from 1:30 PM, every 5 minutes until 3 PM
        late_same = fx_daily.tick(_ist(2019, 4, 5, 13, 34))
        late_5 = fx_daily.tick(_ist(2019, 4, 5, 13, 35))
        web.fbil["2019-04-05"] = (69.70, 79.20)
        late_next = fx_daily.tick(_ist(2019, 4, 5, 13, 40))
        late_done = fx_daily.tick(_ist(2019, 4, 5, 13, 45))
        slots = [fx_daily.pm_slot(x) for x in ((13, 30), (13, 34), (13, 35), (14, 55), (14, 59), (15, 0), (15, 29), (15, 30), (17, 59))]
        check(f"{k} from 1:30 PM (GP, 18 Dec 2026): FBIL not out yet said so and tried again 5 minutes on (one try per 5 minutes) until "
              "today's rate is in, then no more that day; every 5 minutes until 3 PM, then every 30 minutes until 6 PM",
              late and late["status"].startswith("FBIL not out yet for 5 Apr") and late["trigger"] == "Every day, 1:30 PM" and late_same is None
              and late_5 and late_5["status"].startswith("FBIL not out yet") and late_next and late_next["status"] == "OK" and late_done is None
              and slots == [0, 0, 1, 17, 17, 18, 18, 19, 23] and fx_daily.tick(_ist(2019, 4, 5, 18, 0)) is None,
              str((late, late_same, late_5, late_next, late_done, slots)))
        t15a, t15b, t15c = (fx_daily.tick(_ist(2019, 4, 8, 15, m)) for m in (2, 25, 31))       # 8 Apr's rate not out yet
        with st.tx(write=fx.KIND) as cc:        # this made-up afternoon's tries taken away (the rest of the part counts its own)
            cc.run("DELETE FROM fx_fetch WHERE slot LIKE '2019-04-08 pm%%'")
        check(f"{k} after 3 PM the afternoon's fetch tries once a half hour (15:02 and 15:31 try, 15:25 does not)",
              t15a and t15b is None and t15c, str((t15a, t15b, t15c)))

        off = c.post("/api/fx-daily/settings", json={"fetch": False}, headers=h(ADM))
        n_calls = len(web.calls)
        t_off = fx_daily.tick(_ist(2019, 4, 8, 13, 50))
        badset = c.post("/api/fx-daily/settings", json={"fetch": "yes"}, headers=h(ADM)).status_code
        on = c.post("/api/fx-daily/settings", json={"fetch": True, "notify": False}, headers=h(ADM))
        check(f"{k} \"Fetch USD and EUR every working day\" off (an Admin's switch): the timer fetches nothing; a switch is on or off "
              "(anything else refused, 400)",
              off.status_code == 200 and off.json()["settings"]["fetch"] is False and t_off == {"skipped": "switched off"}
              and len(web.calls) == n_calls and badset == 400 and on.json()["settings"] == {"fetch": True, "notify": False, "fx_notify": True}, str((off.json(), t_off)))

        # ---------------------------------------------------------------- the page's answer and the 7 AM message
        p = c.get("/api/fx-daily", headers=h(VIEW)).json()
        lu = p["latest"]["USD"]
        check(f"{k} the page: each currency's last FBIL rate with its change and % against the working day before; the last 7 fetches, the newest first",
              lu["day"] == "2019-04-05" and lu["rate"] == 69.7 and lu["prev_day"] == "2019-04-03" and lu["change"] == round(69.7 - 69.65, 4)
              and lu["pct"] == round((69.7 - 69.65) / 69.65 * 100, 2) and len(p["fetches"]) == 7 and p["fetches"][0]["at"] >= p["fetches"][-1]["at"]
              and p["settings"]["notify"] is False, str((lu, len(p["fetches"]))))
        figs = {"fx:USD": {"name": "USD", "kind": "fx", "value": 92.1, "date": "2026-12-16", "pct": 0.18, "daily": True, "label": None},
                "fx:EUR": {"name": "EUR", "kind": "fx", "value": 107.42, "date": "2026-12-16", "pct": -0.22, "daily": True, "label": None},
                "cotton:Shankar-6": {"name": "Shankar-6", "kind": "cotton", "value": 58900.0, "date": "2026-12-16", "label": None},
                "yarn:Cotton 30S": {"name": "Cotton 30S", "kind": "yarn", "value": 268.0, "date": "2026-12-16", "blend": "Cotton", "count": "30S"}}
        prev = {"cotton:Shankar-6": 58500.0, "yarn:Cotton 30S": 271.0, "fx:USD": 91.9}
        picks = ["yarn:Cotton 30S", "cotton:Shankar-6", "fx:USD"]
        m_on = notify.message(picks, figs, prev, dt.date(2026, 12, 17))
        m_off = notify.message(picks, figs, prev, dt.date(2026, 12, 17), fx_first=())
        m_off2 = notify.message(picks[:2], figs, prev, dt.date(2026, 12, 17), fx_first=())
        check(f"{k} the 7 AM message \"Market today\": USD and EUR first (the last FBIL rate, % against the working day before), then "
              "Shankar-6 and the chosen yarns with their change %; the 7 AM switch off leaves out only the added USD and EUR line: "
              "a person's own USD pick stays",
              m_on["title"] == "Market today"
              and m_on["body"] == "USD Rs 92.10 (+0.18%) · EUR Rs 107.42 (−0.22%)\nShankar-6 Rs 58,900 a candy (+0.68%) · Cotton 30S Rs 268 (−1.11%)"
              # a figure carrying its own % (the Dashboard's, stage 3) shows it: USD's +0.18% against the working day before
              and m_off["body"] == "Shankar-6 Rs 58,900 a candy (+0.68%) · Cotton 30S Rs 268 (−1.11%) · USD Rs 92.10 (+0.18%)"
              and m_off2["body"] == "Shankar-6 Rs 58,900 a candy (+0.68%) · Cotton 30S Rs 268 (−1.11%)" and notify.fx_first() == (),
              m_on["body"] + " | " + m_off["body"] + " | " + m_off2["body"])

        # ---------------------------------------------------------------- who pressed Fetch now: a name, never an address
        p2 = c.get("/api/fx-daily", headers=h(VIEW)).json()
        check(f"{k} the last fetches name who pressed Fetch now (Fxd Admin), and no address reaches the page",
              any(f["by"] == "Fxd Admin" for f in p2["fetches"]) and "@" not in str(p2["fetches"]), str(p2["fetches"][:2]))

        # ---------------------------------------------------------------- a person's RBI rate stays in force (never change a rate unless GP asks)
        person = c.post("/api/fx-rates", json={"currency": "EUR", "month": M2, "rate": 80.0, "source": "RBI reference rate", "note": "made up"}, headers=h(ADM))
        usd_m2 = fx.table()[("USD", M2)]["rate"]
        web.fbil["2019-04-09"] = (69.90, 79.50)
        fx_daily.fetch("Fetch now", who=ADM, today=dt.date(2019, 4, 9))
        t2 = fx.table()
        auto_eur = [r for r in month_rates("EUR", M2) if r[3] == fx_daily.AUTO_WHO and r[4] is None]
        check(f"{k} a month whose RBI rate a person entered keeps it (Rs 80.00 stays in force; no average entered beside it); a month with "
              "only the fetch's average has it brought up to date",
              person.status_code == 200 and t2[("EUR", M2)]["rate"] == 80.0 and not auto_eur and t2[("USD", M2)]["rate"] != usd_m2
              and fx_daily.REPLACE_PERSON_RBI is False, str((t2.get(("EUR", M2)), auto_eur)))
        fx_daily.REPLACE_PERSON_RBI = True
        try:
            web.fbil["2019-04-10"] = (69.95, 79.60)
            fx_daily.fetch("Fetch now", who=ADM, today=dt.date(2019, 4, 10))
            t3 = fx.table()[("EUR", M2)]
        finally:
            fx_daily.REPLACE_PERSON_RBI = False
        check(f"{k} the one switch REPLACE_PERSON_RBI on: the average takes the place of a person's RBI rate (kept, marked replaced)",
              t3["source"].startswith("RBI reference rate (average of") and t3["rate"] != 80.0, str(t3))

        # ---------------------------------------------------------------- FBIL with USD but not EUR: FBIL's USD kept, ECB for EUR only
        web.calls.clear()
        web.fbil_drop, web.ecb = {"EUR"}, {"USD": None, "EUR": ("2019-04-11", 79.70)}
        web.fbil["2019-04-11"] = (70.05, 79.65)
        half = fx_daily.fetch("Fetch now", who=ADM, today=dt.date(2019, 4, 11))
        web.fbil_drop = set()
        kept4 = st._read(lambda cc: cc.all("SELECT currency, rate, source FROM fx_daily WHERE day = '2019-04-11' ORDER BY currency"))
        check(f"{k} FBIL sends USD but not EUR: FBIL's USD is kept, ECB is asked for EUR alone (\"FBIL late for EUR · ECB used\")",
              [tuple(x) for x in kept4] == [("EUR", 79.7, "ECB (backup)"), ("USD", 70.05, "FBIL")] and half["status"] == "FBIL late for EUR · ECB used"
              and not [u for u in web.calls if "base=USD" in u], str((kept4, half["status"], web.calls)))

        # ---------------------------------------------------------------- the fetch moves no "fx" version unless a rate changed
        fx_daily.fetch("Fetch now", who=ADM, today=dt.date(2019, 4, 11))          # FBIL's EUR of 11 Apr takes the backup's place
        v1 = st.version("fx")
        same2 = fx_daily.fetch("Fetch now", who=ADM, today=dt.date(2019, 4, 11))
        c.post("/api/fx-daily/settings", json={"notify": True}, headers=h(ADM))
        check(f"{k} a fetch that changes no month's rate, and a switch, leave the exchange rates' version alone (the purchase lines' figures stay cached)",
              same2["new"] == 0 and st.version("fx") == v1, str((same2, v1, st.version("fx"))))

        # ---------------------------------------------------------------- a fetch that breaks after its claim: Failed, and tried again
        real_months = fx_daily._months

        def broken(months):
            raise RuntimeError("made-up failure")
        fx_daily._months = broken
        try:
            web.fbil["2019-04-12"] = (70.10, 79.75)
            bad1 = fx_daily.tick(_ist(2019, 4, 12, 13, 50))
        finally:
            fx_daily._months = real_months
        stuck = count("SELECT count(*) FROM fx_fetch WHERE status = 'Fetching'")
        retry = fx_daily.tick(_ist(2019, 4, 12, 13, 55))
        apr12 = fx.table()[("USD", M2)]
        check(f"{k} a fetch that breaks after its slot is claimed says \"Failed: <why>\" (never left Fetching) and frees the slot: the next "
              "wake tries again and brings the month's average up to date",
              bad1 and bad1["status"] == "Failed: made-up failure" and not bad1["ok"] and stuck == 0 and retry and retry["status"] == "OK"
              and apr12["source"].endswith("(average of 8 daily FBIL rates)"), str((bad1, stuck, retry, apr12)))

        # ---------------------------------------------------------------- the 1:31 PM "Exchange rate today" (GP, 18 Dec 2026)
        _fx_alert(c, check, k, web, st, fx_daily, notify, count)

        # ---------------------------------------------------------------- FBIL stuck on an old day (GP, 19 Dec 2026): ECB fills the gap
        _gap(c, check, k, web, st, fx_daily, fx, count)

        # ---------------------------------------------------------------- the fetch's own timer switch
        calls = {"tick": 0, "run": 0}
        real_tick, real_run = fx_daily.tick, notify.run
        fx_daily.tick = lambda *a, **kw: calls.__setitem__("tick", calls["tick"] + 1)
        real_fx_run = notify.fx_run
        notify.run = lambda *a, **kw: calls.__setitem__("run", calls["run"] + 1)
        notify.fx_run = lambda *a, **kw: calls.__setitem__("fx_run", calls.get("fx_run", 0) + 1)
        try:
            notify.wake(1, notify_on=False, fx_on=True)
            a = dict(calls)
            notify.wake(1, notify_on=True, fx_on=False)
            b = dict(calls)
        finally:
            fx_daily.tick, notify.run, notify.fx_run = real_tick, real_run, real_fx_run
        env = {x: os.environ.get(x) for x in ("RIGHTPRICE_NOTIFY_TIMER", "RIGHTPRICE_FX_TIMER")}
        check(f"{k} RIGHTPRICE_FX_TIMER is the fetch's own switch: the message's timer off still fetches, the fetch's off still sends; "
              "both off, no timer",
              a == {"tick": 1, "run": 0} and b == {"tick": 1, "run": 1, "fx_run": 1} and env == {"RIGHTPRICE_NOTIFY_TIMER": "off", "RIGHTPRICE_FX_TIMER": "off"}
              and notify.start_timer() is False, str((a, b, env)))
        check(f"{k} no check reached the network, and no rate of the rate master changed",
              not reached and st.version("rates") == rates_before, str(reached))
    finally:
        price_import._get = real_get
        fx_daily.use()
        with st.tx(write=fx.KIND) as cc:
            cc.run("DELETE FROM fx_daily WHERE day LIKE '2019-%%'")
            cc.run("DELETE FROM fx_fetch WHERE day LIKE '2019-%%' OR slot LIKE '2019-%%' OR by_whom = %s OR detail LIKE %s", (ADM, "%made-up failure%"))
            cc.run("DELETE FROM fx_rate WHERE substr(month, 1, 4) = '2019'")
            cc.run("DELETE FROM fx_daily_setting")
