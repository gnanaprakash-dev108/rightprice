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

    def get(self, url):
        self.calls.append(url)
        if "fbil.org.in" in url:
            if self.fbil_down:
                raise ValueError("the address answered 503")
            return [r for r in fbil_rows(self.fbil) if r["subProdName"][-3:] not in self.fbil_drop]
        cur = "USD" if "base=USD" in url else "EUR"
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
        check(f"{k} anyone who opens Market prices reads the daily rates and the switches (both on at first); a Buyer's or a Viewer's "
              "switch or Fetch now is refused (403): every rate edit is an Admin's",
              view.status_code == 200 and d0.get("settings") == {"fetch": True, "notify": True} and refused == [403] * 4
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

        # ---------------------------------------------------------------- the timer: 1:45 PM and 6:30 AM, working days, its switch
        web.calls.clear()
        web.fbil["2019-04-03"] = (69.65, 79.05)
        t_sat, t_early = fx_daily.tick(_ist(2019, 4, 6, 13, 50)), fx_daily.tick(_ist(2019, 4, 3, 13, 40))
        pm1 = fx_daily.tick(_ist(2019, 4, 3, 13, 50))
        pm2 = fx_daily.tick(_ist(2019, 4, 3, 14, 30))
        am1, am2 = fx_daily.tick(_ist(2019, 4, 4, 6, 35)), fx_daily.tick(_ist(2019, 4, 4, 6, 40))
        check(f"{k} the timer: nothing on a Saturday or before 1:45 PM; at 1:50 PM one fetch (today's FBIL rate in: OK) and none after it "
              "that day; at 6:35 AM the catch-up once (its slot claimed: never twice)",
              t_sat is None and t_early is None and pm1 and pm1["status"] == "OK" and pm2 is None and am1 and am1["status"] == "OK" and am2 is None
              and len([u for u in web.calls if "fbil" in u]) == 2, str((t_sat, t_early, pm1, pm2, am1, am2, web.calls)))
        late = fx_daily.tick(_ist(2019, 4, 5, 13, 50))           # FBIL not out yet for 5 Apr: tried again 30 minutes on
        late_same = fx_daily.tick(_ist(2019, 4, 5, 14, 5))
        web.fbil["2019-04-05"] = (69.70, 79.20)
        late_next = fx_daily.tick(_ist(2019, 4, 5, 14, 20))
        check(f"{k} FBIL not out yet at 1:50 PM: said so, tried again in the next half hour (not every 5 minutes) until today's rate is in",
              late and late["status"].startswith("FBIL not out yet for 5 Apr") and late_same is None and late_next and late_next["status"] == "OK",
              str((late, late_same, late_next)))

        off = c.post("/api/fx-daily/settings", json={"fetch": False}, headers=h(ADM))
        n_calls = len(web.calls)
        t_off = fx_daily.tick(_ist(2019, 4, 8, 13, 50))
        badset = c.post("/api/fx-daily/settings", json={"fetch": "yes"}, headers=h(ADM)).status_code
        on = c.post("/api/fx-daily/settings", json={"fetch": True, "notify": False}, headers=h(ADM))
        check(f"{k} \"Fetch USD and EUR every working day\" off (an Admin's switch): the timer fetches nothing; a switch is on or off "
              "(anything else refused, 400)",
              off.status_code == 200 and off.json()["settings"]["fetch"] is False and t_off == {"skipped": "switched off"}
              and len(web.calls) == n_calls and badset == 400 and on.json()["settings"] == {"fetch": True, "notify": False}, str((off.json(), t_off)))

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

        # ---------------------------------------------------------------- the fetch's own timer switch
        calls = {"tick": 0, "run": 0}
        real_tick, real_run = fx_daily.tick, notify.run
        fx_daily.tick = lambda *a, **kw: calls.__setitem__("tick", calls["tick"] + 1)
        notify.run = lambda *a, **kw: calls.__setitem__("run", calls["run"] + 1)
        try:
            notify.wake(1, notify_on=False, fx_on=True)
            a = dict(calls)
            notify.wake(1, notify_on=True, fx_on=False)
            b = dict(calls)
        finally:
            fx_daily.tick, notify.run = real_tick, real_run
        env = {x: os.environ.get(x) for x in ("RIGHTPRICE_NOTIFY_TIMER", "RIGHTPRICE_FX_TIMER")}
        check(f"{k} RIGHTPRICE_FX_TIMER is the fetch's own switch: the message's timer off still fetches, the fetch's off still sends; "
              "both off, no timer",
              a == {"tick": 1, "run": 0} and b == {"tick": 1, "run": 1} and env == {"RIGHTPRICE_NOTIFY_TIMER": "off", "RIGHTPRICE_FX_TIMER": "off"}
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
