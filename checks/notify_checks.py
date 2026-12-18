"""check_server.py's part "notifications" (BE-Notifications and DB-Notifications, IA v3 part I, 9 Dec 2026): the yarn prices
at 7 AM by Web Push. Run inside check_server.py's suite (TAGS.unit("notifications")) through its TestClient `c`, on a
made-up clock (India time) and a fake push service: no network, no real device, made-up people.

What it proves (I11): RFC 8291's Appendix A example; the VAPID header; 06:59 sends nothing, 07:00 one per device, 07:05
none; after a 503 (or a network error before sending) it is sent at the next run; after a timeout it is not sent again; a
device turned off gets nothing; a 410 removes it; any other refusal is kept and logged; after 10:00 nothing; the (+2)
against the person's previous morning message, "No new yarn prices since"; Send a test's three answers, one per 10 s; a
lost key gives a new pair; a person switched off loses their devices; no rate changed."""
import datetime as dt
import json
import os


def _ist(y, mo, d, h, mi, s=0):
    return dt.datetime(y, mo, d, h, mi, s, tzinfo=dt.timezone(dt.timedelta(hours=5, minutes=30))).timestamp()


class FakePush:
    """The push services, faked: each POST kept; the answer scripted per device address (else 201)."""

    def __init__(self, webpush):
        self.w, self.got, self.script, self.peek, self.seen = webpush, [], {}, None, []

    def post(self, endpoint, headers, body, timeout=15.0):
        if self.peek:
            self.seen.append(self.peek(endpoint))
        self.got.append((endpoint, headers, body))
        todo = self.script.get(endpoint) or []
        if todo:
            kind, status = todo.pop(0)
            return self.w.Outcome(kind=kind, status=status, text="made-up refusal" if status else "", error="" if status else "Timeout")
        return self.w.Outcome(kind="answer", status=201, text="")

    def to(self, endpoint):
        return [g for g in self.got if g[0] == endpoint]


def _yarn_moves(c, check, k, st, notify, fake, subscribe, devices):
    """"Yarn prices changed": a Save of the month in use moving a yarn 3% or more pushes once (in the background, after the save),
    2.9% does not, a Rs 1 placeholder on either side never; several yarns in one save, one push. Everything written is put back:
    the rate master as it was, the month's dated rates as they were, the claims gone."""
    import json
    from rules import common, webpush, yarn_prices
    who = "checks: yarn move"
    month = yarn_prices.this_month()
    rates0 = st.read_rates()
    with st.tx() as cc:
        top = cc.one("SELECT COALESCE(max(id), 0) FROM yarn_rate_dated")[0]
    try:
        subscribe("K", 3)
        ep = devices["K"]["endpoint"]

        def held(key):
            yr = common.get_masters()["Yarn_Rates"]
            return float(yr.loc[yr["Yarn key"].astype(str) == key, "Rate Rs/kg"].iloc[0])

        def save(changes):
            t0 = yarn_prices._pushing["last"]
            n0 = len(fake.to(ep))
            yarn_prices.save(month, {"based_on": yarn_prices.page(month)["stamp"], "changes": changes}, who=who)
            t1 = yarn_prices._pushing["last"]
            if t1 is not None and t1 is not t0:
                t1.join(20)
            return [json.loads(webpush.decrypt(b, devices["K"]["ua"], devices["K"]["auth"])) for _, _, b in fake.to(ep)[n0:]]
        base = held("Cotton 40S")
        r29 = round(base * 1.029, 2)
        small = save([{"key": "Cotton 40S", "rate": r29}])
        r31 = round(r29 * 1.031, 2)
        big = save([{"key": "Cotton 40S", "rate": r31}])
        same = save([{"key": "Cotton 40S", "rate": r31}])
        to1 = save([{"key": "Cotton 40S", "rate": ""}])          # a blank is Rs 1, a placeholder
        from1 = save([{"key": "Cotton 40S", "rate": round(base * 1.5, 2)}])
        b30, b60, b40 = held("Cotton 30S"), held("Cotton 60S"), held("Cotton 40S")
        many = save([{"key": "Cotton 30S", "rate": round(b30 * 1.05, 2)}, {"key": "Cotton 60S", "rate": round(b60 * 0.96, 2)},
                     {"key": "Cotton 40S", "rate": round(b40 * 1.10, 2)}])
        check(f"{k} big yarn moves (GP, 18 Dec 2026): a Save of the month in use moving a yarn 2.9% pushes nothing, 3.1% pushes once "
              "\"Yarn prices changed\" (\"Cotton 40S Rs ... (+3.1%)\"); the same price again, and a Rs 1 placeholder on either side, never",
              not small and len(big) == 1 and big[0]["title"] == "Yarn prices changed"
              and big[0]["body"] == f"Cotton 40S Rs {notify._money(r31, 'yarn')} (+3.1%)" and big[0]["url"] == "/#yarn"
              and not same and not to1 and not from1, str((small, big, same, to1, from1)))
        check(f"{k} big yarn moves: several yarns moved in one save make one push, the biggest move first (up to 3 yarns)",
              len(many) == 1 and many[0]["body"].startswith("Cotton 40S Rs ") and many[0]["body"].count(" · ") == 2
              and "(+10.0%)" in many[0]["body"] and "(+5.0%)" in many[0]["body"] and "(−4.0%)" in many[0]["body"], str(many))
        moves = notify.yarn_moves({"A": 100.0, "B": 100.0, "C": 1.0, "D": 200.0, "E": 50.0}, {"A": 103.0, "B": 102.9, "C": 50.0, "D": 1.0, "F": 9.0})
        check(f"{k} big yarn moves: 3% or more against the price before the save (3.0% yes, 2.9% no), Rs 1 on either side never, a new yarn never",
              [m[0] for m in moves] == ["A"], str(moves))
    finally:
        if st.read_rates() != rates0:
            st.write_rates(rates0, reason="Checks: the rates put back after the big yarn moves' check")
            common._cache.pop("#rates", None)
        with st.tx(write="dated") as cc:
            cc.run("DELETE FROM yarn_rate_dated WHERE id > %s", (top,))
            cc.run("UPDATE yarn_rate_dated SET removed_at = NULL, removed_by = NULL, removed_why = NULL WHERE removed_by = %s", (who,))
        with st.tx(write="notify") as cc:
            cc.run("DELETE FROM notify_claim WHERE claim LIKE 'yarn-move-%%'")
        common._cache.pop("#rates", None)


def run(c, check, server):
    import store
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature
    import data_notify as dn
    from rules import access, notify, webpush
    from foundation import errors
    k = "Yarn alert:"
    st = store.get()
    rates_before, fx_before = st.version("rates"), st.version("fx")
    fake = FakePush(webpush)
    clock = [_ist(2026, 12, 10, 6, 0)]
    notify.use(clock=lambda: clock[0], post=fake.post)
    real_figures = notify.figures
    devices = {}
    try:
        # ---------------------------------------------------------------- RFC 8291 and RFC 8292
        vec = webpush.check_vector()
        check(f"{k} RFC 8291 Appendix A's example gives every intermediate value and the message byte for byte, and reads back",
              all(vec.values()), str(vec))

        def person(n):
            return {"x-ms-client-principal-name": f"buyer{n}@made-up.example",
                    "user-agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_4 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148 Safari/604.1"}

        r1, r2 = c.get("/api/notifications/key", headers=person(1)), c.get("/api/notifications/key", headers=person(1))
        pub = r1.json().get("public_key")
        key_file = os.path.join(store.data_dir(), notify.KEY_FILE)
        with st.tx() as cc:
            row = dn.key(cc)
        priv, _ = notify.server_key()
        check(f"{k} the server's VAPID key is made on first use and kept: the same public key twice; its private half is in the database only "
              "sealed with a key in the data folder (readable by the app alone), which does not open with any other key; answers not kept (no-store)",
              r1.status_code == 200 and pub and pub == r2.json().get("public_key") == row["public_key"] and len(webpush.unb64u(pub)) == 65
              and os.path.exists(key_file) and oct(os.stat(key_file).st_mode & 0o777) == "0o600"
              and webpush.b64u(webpush.private_bytes(priv)) not in row["private_sealed"] and webpush.unseal(os.urandom(32), row["private_sealed"]) is None
              and "no-store" in r1.headers.get("cache-control", ""), str((r1.status_code, pub))[:200])

        def subscribe(n, who, extra=None):
            ua = ec.generate_private_key(ec.SECP256R1())
            auth = os.urandom(16)
            ep = f"https://fcm.googleapis.com/fcm/send/made-up-device-{n}"
            body = {"subscription": {"endpoint": ep, "keys": {"p256dh": webpush.b64u(webpush.public_bytes(ua.public_key())), "auth": webpush.b64u(auth)}},
                    "public_key": notify.server_key()[1], **(extra or {})}
            r = c.post("/api/notifications/yarn/on", json=body, headers=person(who))
            devices[n] = {"endpoint": ep, "ua": ua, "auth": auth, "who": who, "id": (r.json() or {}).get("device_id")}
            return r

        def read(n, i=-1):
            got = fake.to(devices[n]["endpoint"])
            return json.loads(webpush.decrypt(got[i][2], devices[n]["ua"], devices[n]["auth"]))

        ons = [subscribe(n, w) for n, w in (("A", 1), ("B", 1), ("C", 2))]
        bad_host = c.post("/api/notifications/yarn/on", headers=person(1), json={"subscription": {"endpoint": "https://made-up.example/push/1",
                          "keys": {"p256dh": webpush.b64u(webpush.public_bytes(devices["A"]["ua"].public_key())), "auth": webpush.b64u(os.urandom(16))}}})
        bad_key = c.post("/api/notifications/yarn/on", headers=person(1), json={"subscription": {"endpoint": "https://fcm.googleapis.com/fcm/send/x",
                         "keys": {"p256dh": webpush.b64u(b"\x04" + b"\x01" * 64), "auth": webpush.b64u(os.urandom(16))}}})
        old_key = c.post("/api/notifications/yarn/on", headers=person(1), json={"subscription": {"endpoint": "https://fcm.googleapis.com/fcm/send/y",
                         "keys": {"p256dh": webpush.b64u(webpush.public_bytes(devices["A"]["ua"].public_key())), "auth": webpush.b64u(os.urandom(16))}},
                         "public_key": webpush.b64u(webpush.public_bytes(ec.generate_private_key(ec.SECP256R1()).public_key()))})
        check(f"{k} Turn on keeps the device for its person; an address that is not a browser push service's (400), a key not on P-256 (400) "
              "or one made with another server key (409) is refused",
              all(r.status_code == 200 and r.json().get("on") for r in ons) and bad_host.status_code == 400 and bad_key.status_code == 400
              and old_key.status_code == 409, str([r.status_code for r in ons + [bad_host, bad_key, old_key]]))

        ov = c.get("/api/notifications/yarn", params={"endpoint": devices["A"]["endpoint"]}, headers=person(1))
        o = ov.json()
        picks_of = {x["pick"] for x in o.get("choices", [])}
        check(f"{k} the sheet's answer: this device on, the person's two devices (labelled), the defaults Cotton 30S, 40S, 60S, Shankar-6 and USD; "
              "every yarn of the yarn master and Shankar-6 can be picked; a preview titled \"Market today\" (GP, 17 Dec 2026); not kept (no-store)",
              ov.status_code == 200 and o["on_this_device"] is True and len(o["devices"]) == 2 and o["devices"][0]["label"] == "Safari on iPhone"
              and o["picks"] == notify.DEFAULTS and {"yarn:Cotton 30S", "yarn:Cotton 40S", "yarn:Cotton 60S", "cotton:Shankar-6"} <= picks_of
              and o["preview"]["title"] == "Market today" and "Cotton" in o["preview"]["body"] and "no-store" in ov.headers.get("cache-control", ""),
              str({x: o.get(x) for x in ("on_this_device", "picks", "preview", "missing")})[:400])
        table = c.get("/api/table/Yarn_Rates").json()
        cols = table["columns"]
        master = {r[cols.index("Yarn key")]: r[cols.index("Rate Rs/kg")] for r in table["rows"]}
        figs = real_figures()
        check(f"{k} a yarn's figure is the yarn master's rate (what Yarn prices shows), for every yarn of the master",
              all(abs(figs["yarn:" + y]["value"] - float(v)) < 1e-9 for y, v in master.items() if v is not None)
              and len([p for p in figs if p.startswith("yarn:")]) == len([v for v in master.values() if v is not None]), str(len(master)))
        bad_pick = c.post("/api/notifications/yarn/picks", headers=person(2), json={"picks": ["yarn:No such yarn"]})
        set_pick = c.post("/api/notifications/yarn/picks", headers=person(2), json={"picks": ["yarn:Cotton 60S", "cotton:Shankar-6"]})
        check(f"{k} each person picks their own figures; a figure that is not in the master is refused",
              bad_pick.status_code == 400 and set_pick.status_code == 200
              and c.get("/api/notifications/yarn", headers=person(2)).json()["picks"] == ["yarn:Cotton 60S", "cotton:Shankar-6"]
              and c.get("/api/notifications/yarn", headers=person(1)).json()["picks"] == notify.DEFAULTS)

        # ---------------------------------------------------------------- the morning, on a made-up clock
        clock[0] = _ist(2026, 12, 10, 6, 59)
        r659 = notify.run()
        clock[0] = _ist(2026, 12, 10, 7, 0)
        r700 = notify.run()
        clock[0] = _ist(2026, 12, 10, 7, 5)
        r705 = notify.run()
        a = read("A")
        hdr = fake.to(devices["A"]["endpoint"])[0][1]
        jwt = hdr["Authorization"].split("t=", 1)[1].split(",", 1)[0]
        head, claims, sig = jwt.split(".")
        raw = webpush.unb64u(sig)
        try:
            priv.public_key().verify(encode_dss_signature(int.from_bytes(raw[:32], "big"), int.from_bytes(raw[32:], "big")),
                                     f"{head}.{claims}".encode(), ec.ECDSA(hashes.SHA256()))
            signed = True
        except Exception:
            signed = False
        cl = json.loads(webpush.unb64u(claims))
        check(f"{k} 06:59 sends nothing; 07:00 one message per device (3); 07:05 none",
              r659["sent"] == 0 and not r659["window"] and r700["sent"] == 3 and r705["sent"] == 0
              and all(len(fake.to(devices[n]["endpoint"])) == 1 for n in "ABC"), str((r659, r700, r705)))
        check(f"{k} each message is encrypted for its device (aes128gcm) with a VAPID header (RFC 8292: ES256 by the server's key, for the push "
              "service's origin, at most 24 hours) and a TTL that ends at 10:00",
              hdr["Content-Encoding"] == "aes128gcm" and signed and cl["aud"] == "https://fcm.googleapis.com" and cl["exp"] <= clock[0] + 86400
              and hdr["Authorization"].endswith("k=" + pub) and int(hdr["TTL"]) == 3 * 3600, str(cl))
        b1 = read("A")["body"]
        y1 = b1.split("\n")[-1].split(" · ", 1)[1] if " · " in b1 else ""
        check(f"{k} the message: title \"Market today\" (GP, 17 Dec 2026), names and figures only (Shankar-6 a candy first, then Cotton 30S, 40S, "
              "60S), a tap opens Market prices > Yarn prices (#yarn); the other person gets their own picks",
              a["title"] == "Market today" and a["url"] == "/#yarn" and b1.split("\n")[-1].startswith("Shankar-6 Rs ") and y1.startswith("Cotton 30S Rs ")
              and "60S Rs " in y1 and "a candy" in b1 and "(" not in y1 and read("C")["body"].split("\n")[-1].startswith("Shankar-6 Rs ")
              and "Cotton 60S Rs " in read("C")["body"],
              b1 + " | " + read("C")["body"])

        # a 503, a network error before sending, a timeout after sending, a 410 and a 400, on new devices turned on at 07:06
        clock[0] = _ist(2026, 12, 10, 7, 6)
        for n in "DEFGH":
            subscribe(n, 1)
        fake.script.update({devices["D"]["endpoint"]: [("answer", 503)], devices["E"]["endpoint"]: [("after", None)],
                            devices["F"]["endpoint"]: [("answer", 410)], devices["G"]["endpoint"]: [("before", None)],
                            devices["H"]["endpoint"]: [("answer", 400)]})
        clock[0] = _ist(2026, 12, 10, 7, 10)
        r710 = notify.run()
        clock[0] = _ist(2026, 12, 10, 7, 15)
        r715 = notify.run()
        with st.tx() as cc:
            left = {d["endpoint"] for d in dn.devices(cc)}
            claims_today = dn.claims(cc, "2026-12-10")
        n_ = lambda x: len(fake.to(devices[x]["endpoint"]))
        check(f"{k} after a 503 or a network error before sending, the claim is freed and it is sent at the next run; after a timeout it is not sent again",
              r710["freed"] == 2 and r710["kept"] == 1 and n_("D") == 2 and n_("G") == 2 and n_("E") == 1 and r715["sent"] == 2
              and claims_today[f"yarn-alert-2026-12-10-{devices['D']['id']}"]["state"] == "sent"
              and claims_today[f"yarn-alert-2026-12-10-{devices['E']['id']}"]["state"] == "unknown", str((r710, r715)))
        logged = [e for e in errors.recent(20)["rows"] if e.get("source") == "yarn alert"]
        check(f"{k} a 410 removes the device; another refusal (400) is kept (not sent again) and goes to the error log, naming the push "
              "service's host, never the device's address",
              devices["F"]["endpoint"] not in left and n_("F") == 1 and n_("H") == 1 and r710["removed"] == 1 and r710["refused"] == 1
              and claims_today[f"yarn-alert-2026-12-10-{devices['H']['id']}"]["state"] == "refused" and logged
              and "fcm.googleapis.com" in logged[0]["message"] and "made-up-device" not in json.dumps(logged), str(logged[:1])[:300])

        # a port that is not a number (400, never 500); another person's device is never taken over (409)
        bad_port = c.post("/api/notifications/yarn/on", headers=person(1), json={"subscription": {"endpoint": "https://fcm.googleapis.com:abc/x",
                          "keys": {"p256dh": webpush.b64u(webpush.public_bytes(devices["A"]["ua"].public_key())), "auth": webpush.b64u(os.urandom(16))}}})
        steal = c.post("/api/notifications/yarn/on", headers=person(2), json={"subscription": {"endpoint": devices["A"]["endpoint"],
                       "keys": {"p256dh": webpush.b64u(webpush.public_bytes(ec.generate_private_key(ec.SECP256R1()).public_key())),
                                "auth": webpush.b64u(os.urandom(16))}}})
        with st.tx() as cc:
            owner = dn.device_at(cc, devices["A"]["endpoint"])["email"]
        check(f"{k} an address with a port that is not a number is refused (400); a device another person turned on is never taken over (409)",
              bad_port.status_code == 400 and steal.status_code == 409 and owner == "buyer1@made-up.example", str((bad_port.status_code, steal.status_code, owner)))
        # subscribed again the same morning (replaces): the new subscription takes over the claim, nothing is sent twice
        clock[0] = _ist(2026, 12, 10, 7, 20)
        subscribe("C2", 2, {"replaces": devices["C"]["endpoint"]})
        clock[0] = _ist(2026, 12, 10, 7, 25)
        r725 = notify.run()
        check(f"{k} a device subscribed again the same morning (replacing its old subscription) is not sent that morning's message again",
              r725["sent"] == 0 and not fake.to(devices["C2"]["endpoint"]), str(r725))

        # ---------------------------------------------------------------- the next mornings: turned off, the (+2), nothing new
        off = c.post("/api/notifications/yarn/off", headers=person(1), json={"endpoint": devices["B"]["endpoint"]})
        not_mine = c.post("/api/notifications/yarn/off", headers=person(2), json={"id": devices["A"]["id"]})
        carried = {p_: dict(f, date="2026-12-01", label=None) for p_, f in json.loads(json.dumps(figs)).items()}
        carried["yarn:Cotton 40S"] = dict(carried["yarn:Cotton 40S"], value=carried["yarn:Cotton 40S"]["value"] + 2, date="2026-12-11")
        # stage 3 (GP, 17 Dec 2026): the change shown is the Dashboard's (rules/market.figures: a yarn vs last month), made up here
        carried["yarn:Cotton 40S"]["pct"] = round(2 / (carried["yarn:Cotton 40S"]["value"] - 2) * 100, 2)
        clock[0] = _ist(2026, 12, 11, 7, 0)
        with st.tx(write=dn.KIND) as cc:      # a claim left by a copy of the app that stopped between claim and send (11 minutes ago)
            dn.claim(cc, f"yarn-alert-2026-12-11-{devices['A']['id']}", devices["A"]["id"], "2026-12-11", clock[0] - 660)
            cc.run("UPDATE notify_device SET auth = 'AAAA' WHERE id = %s", (devices["D"]["id"],))      # its message cannot be made
            # a copy of the app that stopped while sending to E (marked 'sending' 11 minutes ago): kept, never sent again
            dn.claim(cc, f"yarn-alert-2026-12-11-{devices['E']['id']}", devices["E"]["id"], "2026-12-11", clock[0] - 660)
            dn.sending(cc, f"yarn-alert-2026-12-11-{devices['E']['id']}", clock[0] - 660)
        n_e = len(fake.to(devices["E"]["endpoint"]))
        def broken(today=None):
            raise RuntimeError("made-up failure reading the prices")
        notify.figures = broken
        r_fail = notify.run()
        with st.tx() as cc:
            claims_fail = dn.claims(cc, "2026-12-11")
        check(f"{k} a claim left 'claimed' for over 10 minutes is freed; the message is worked out before any claim, so prices that "
              "cannot be read claim nothing (the next run sends)",
              r_fail["freed"] == 1 and r_fail["sent"] == 0 and set(claims_fail) == {f"yarn-alert-2026-12-11-{devices['E']['id']}"},
              str((r_fail, claims_fail))[:300])
        notify.figures = lambda today=None: carried

        def peek(endpoint):
            with st.tx() as cx:
                d_ = dn.device_at(cx, endpoint)
                return dn.claims(cx, "2026-12-11").get(f"yarn-alert-2026-12-11-{d_['id']}", {}).get("state") if d_ else None
        fake.peek = peek
        r2 = notify.run()
        fake.peek = None
        with st.tx() as cc:
            claim_e = dn.claims(cc, "2026-12-11").get(f"yarn-alert-2026-12-11-{devices['E']['id']}")
        with st.tx(write=dn.KIND) as cc:      # a stalled run whose claim was freed and taken again by another run: it must not send
            nm = f"yarn-alert-2026-12-30-{devices['A']['id']}"
            dn.claim(cc, nm, devices["A"]["id"], "2026-12-30", 100.0)
            cc.run("DELETE FROM notify_claim WHERE claim = %s", (nm,))
            dn.claim(cc, nm, devices["A"]["id"], "2026-12-30", 200.0)
            stalled, fresh = dn.sending(cc, nm, 100.0), dn.sending(cc, nm, 200.0)
            cc.run("DELETE FROM notify_claim WHERE claim = %s", (nm,))
        check(f"{k} a run marks only its own claim 'sending' (a stalled run whose claim was freed and taken again does not send)",
              stalled is False and fresh is True)
        check(f"{k} never two: each claim is marked 'sending' (committed) before its message goes out; a 'sending' claim left by a copy "
              "of the app that stopped is never freed (at most one lost message, never a double)",
              fake.seen and all(x == "sending" for x in fake.seen) and claim_e and claim_e["state"] == "sending"
              and len(fake.to(devices["E"]["endpoint"])) == n_e, str((fake.seen, claim_e))[:300])
        n_d = len(fake.to(devices["D"]["endpoint"]))
        clock[0] = _ist(2026, 12, 11, 7, 5)
        r2b = notify.run()
        with st.tx() as cc:
            claim_d = dn.claims(cc, "2026-12-11").get(f"yarn-alert-2026-12-11-{devices['D']['id']}")
        made = [e for e in errors.recent(50)["rows"] if e.get("source") == "yarn alert" and "could not be made" in (e.get("message") or "")]
        check(f"{k} a message the server cannot make (a device's keys unreadable) is kept as refused and logged once, never tried again that morning",
              claim_d and claim_d["state"] == "refused" and len(fake.to(devices["D"]["endpoint"])) == n_d and r2b["sent"] == 0 and len(made) == 1,
              str((claim_d, r2b, len(made))))
        a2 = read("A")["body"]
        v40 = notify._money(carried["yarn:Cotton 40S"]["value"], "yarn")
        check(f"{k} a device turned off gets nothing (and one person cannot turn off another's); the next morning the yarn that moved comes "
              "first (after Shankar-6) with its change % against this person's previous message: \"Cotton 40S Rs ... (+0.59%) · 30S ...\"",
              off.json().get("removed") is True and not_mine.json().get("removed") is False and n_("B") == 1
              and f" · Cotton 40S Rs {v40} (+0.59%) · 30S Rs " in a2 and r2["sent"] >= 1, a2)
        clock[0] = _ist(2026, 12, 12, 7, 0)
        notify.run()
        a3 = read("A")["body"]
        check(f"{k} nothing changed since the previous message: \"No new yarn prices since 11 Dec\" (the day a chosen figure last changed), "
              "with the same figures, each with the Dashboard's change (stage 3: one set of figures; USD and EUR on their own line first)",
              a3.startswith("No new yarn prices since 11 Dec\n") and "\nShankar-6 " in a3 and "Cotton 30S" in a3 and f"40S Rs {v40} (+0.59%)" in a3, a3)
        clock[0] = _ist(2026, 12, 13, 10, 0)
        late = notify.run()
        clock[0] = _ist(2026, 12, 14, 9, 59)
        last = notify.run()
        check(f"{k} from 10:00 that day's message is dropped (none sent); at 09:59 it still goes",
              late["sent"] == 0 and not late["window"] and last["sent"] >= 1, str((late, last)))

        # ---------------------------------------------------------------- the message's words (picture 08)
        pf = {"yarn:Cotton 30S": {"name": "Cotton 30S", "kind": "yarn", "value": 302.0, "date": "2026-12-01", "blend": "Cotton", "count": "30S"},
              "yarn:Cotton 40S": {"name": "Cotton 40S", "kind": "yarn", "value": 342.0, "date": "2026-12-09", "blend": "Cotton", "count": "40S"},
              "yarn:Cotton 60S": {"name": "Cotton 60S", "kind": "yarn", "value": 440.0, "date": "2026-12-01", "blend": "Cotton", "count": "60S"},
              "yarn:Viscose 30S": {"name": "Viscose 30S", "kind": "yarn", "value": 250.5, "date": "2026-12-01", "blend": "Viscose", "count": "30S"},
              "cotton:Shankar-6": {"name": "Shankar-6", "kind": "cotton", "value": 66134.0, "date": "2026-12-09", "label": None},
              "fx:USD": {"name": "USD", "kind": "fx", "value": 84.2, "date": "2026-12-02", "label": None}}
        prev = {"yarn:Cotton 30S": 302.0, "yarn:Cotton 40S": 340.0, "yarn:Cotton 60S": 440.0, "cotton:Shankar-6": 66134.0, "fx:USD": 84.2}
        m8 = notify.message(notify.DEFAULTS, pf, prev, dt.date(2026, 12, 10))
        m_new = notify.message(notify.DEFAULTS + ["yarn:Viscose 30S"], pf, prev, dt.date(2026, 12, 10))
        old = dict(pf, **{"cotton:Shankar-6": dict(pf["cotton:Shankar-6"], label="24 Jun"), "fx:USD": dict(pf["fx:USD"], value=84.35, label="Oct")})
        m_old = notify.message(notify.DEFAULTS, old, prev, dt.date(2026, 12, 10))
        check(f"{k} \"Market today\" (GP, 17 Dec 2026; was picture 08): USD first (no daily rate yet: the month's, no %), then Shankar-6 "
              "and the yarns with their change % (\"Cotton 40S Rs 342 (+0.59%)\"); a yarn newly added has no bracket; a cotton or USD figure older "
              "than 7 days shows its date",
              m8["body"] == "USD Rs 84.20\nShankar-6 Rs 66,134 a candy · Cotton 40S Rs 342 (+0.59%) · 30S Rs 302 · 60S Rs 440" and m8["title"] == "Market today"
              and m_new["body"].endswith("60S Rs 440 · Viscose 30S Rs 250.50")
              and m_old["body"].startswith("USD Rs 84.35 (Oct)\nShankar-6 Rs 66,134 a candy (24 Jun) · "),
              " | ".join((m8["body"], m_new["body"], m_old["body"])))
        check(f"{k} a cotton price older than 7 days carries its date (\"24 Jun\"), a fresh one none",
              notify._old(dt.date(2026, 6, 24), dt.date(2026, 12, 10)) == "24 Jun" and notify._old(dt.date(2026, 12, 4), dt.date(2026, 12, 10)) is None
              and notify._old(dt.date(2025, 6, 24), dt.date(2026, 12, 10)) == "24 Jun 2025")
        notify.figures = real_figures

        # ---------------------------------------------------------------- Send a test
        t1 = c.post("/api/notifications/yarn/test", headers=person(1), json={"endpoint": devices["A"]["endpoint"]})
        t1b = c.post("/api/notifications/yarn/test", headers=person(1), json={"endpoint": devices["A"]["endpoint"]})
        tok = t1.json().get("token")
        st1 = c.get(f"/api/notifications/yarn/test/{tok}", headers=person(1)).json()
        shown_other = c.post("/api/notifications/yarn/test/shown", headers=person(2), json={"token": tok}).json()
        shown = c.post("/api/notifications/yarn/test/shown", headers=person(1), json={"token": tok}).json()
        st2 = c.get(f"/api/notifications/yarn/test/{tok}", headers=person(1)).json()
        payload = read("A")
        clock[0] += 11
        fake.script[devices["A"]["endpoint"]] = [("answer", 403)]
        t2 = c.post("/api/notifications/yarn/test", headers=person(1), json={"endpoint": devices["A"]["endpoint"]}).json()
        clock[0] += 11
        fake.script[devices["G"]["endpoint"]] = [("answer", 410)]
        t3 = c.post("/api/notifications/yarn/test", headers=person(1), json={"endpoint": devices["G"]["endpoint"]}).json()
        not_on = c.post("/api/notifications/yarn/test", headers=person(1), json={"endpoint": "https://fcm.googleapis.com/fcm/send/never"})
        check(f"{k} Send a test: \"The push service took it.\", then \"This device showed it.\" once the service worker says so (only the person's own); "
              "a second within 10 seconds is refused (429); a refusal says \"The push service refused it.\"; a 410 removes the device; a device "
              "not turned on is told to Turn on first",
              t1.status_code == 200 and t1.json()["result"] == "taken" and t1.json()["words"] == "The push service took it." and t1b.status_code == 429
              and payload.get("kind") == "test" and payload.get("test") == tok and st1["result"] == "taken" and shown_other["shown"] is False
              and shown["shown"] is True and st2["result"] == "shown" and st2["words"] == "This device showed it."
              and t2["result"] == "refused" and t2["words"] == "The push service refused it." and "403" in t2["detail"]
              and t3["result"] == "refused" and not_on.status_code == 404
              and devices["G"]["id"] not in [d["id"] for d in c.get("/api/notifications/yarn", headers=person(1)).json()["devices"]],
              str((t1.json(), t1b.status_code, st1, st2, t2, t3, not_on.status_code))[:600])

        # ---------------------------------------------------------------- a person switched off loses their devices
        os.environ["RIGHTPRICE_ADMINS"] = "admin@made-up.example"
        try:
            access.add_person({"email": "buyer9@made-up.example", "name": "Buyer Nine", "role": "Buyer"}, assistant=True)
            on9 = subscribe("I", 9)
            mine9 = c.get("/api/notifications/yarn", headers=person(9)).json().get("devices", [])
            access.change_person({"email": "buyer9@made-up.example", "active": False}, assistant=True)
            with st.tx() as cc:
                left9 = dn.devices(cc, "buyer9@made-up.example")
        finally:
            os.environ.pop("RIGHTPRICE_ADMINS", None)
        check(f"{k} a person switched off on Users and roles has every device turned off",
              on9.status_code == 200 and len(mine9) == 1 and left9 == [], str((on9.status_code, mine9, left9))[:300])

        # ---------------------------------------------------------------- the data folder's key lost: a new pair
        os.replace(key_file, key_file + ".gone")
        real_link = os.link

        def no_link(*a, **kw):          # as Azure's /home (a network share) may answer
            raise PermissionError(1, "Operation not permitted")
        os.link = no_link
        try:
            new_pub = c.get("/api/notifications/key", headers=person(1)).json()["public_key"]
            o2 = c.get("/api/notifications/yarn", params={"endpoint": devices["A"]["endpoint"]}, headers=person(1)).json()
            before = len(fake.got)
            clock[0] = _ist(2026, 12, 15, 7, 0)
            skipped = notify.run()
            re_on = subscribe("J", 1, {"replaces": devices["A"]["endpoint"]})
            with st.tx() as cc:
                eps = {d["endpoint"]: d["vapid_key"] for d in dn.devices(cc, "buyer1@made-up.example")}
        finally:
            os.link = real_link
            if os.path.exists(key_file + ".gone"):
                os.remove(key_file + ".gone")
        check(f"{k} where the data folder refuses links (Azure's network share), the key file is made in place all the same (32 bytes, "
              "readable by the app alone), with no file left over",
              len(open(key_file, "rb").read()) == 32 and oct(os.stat(key_file).st_mode & 0o777) == "0o600"
              and not [f for f in os.listdir(os.path.dirname(key_file)) if f.startswith(notify.KEY_FILE + ".") and f.endswith(".new")])
        check(f"{k} the data folder's key lost: a new key pair; each device shows it must turn on again (the page sees the key change) and is not "
              "sent to meanwhile; turning on again replaces the old subscription",
              new_pub != pub and o2["on_this_device"] is False and all(d["turn_on_again"] for d in o2["devices"]) and len(fake.got) == before
              and skipped["sent"] == 0 and skipped["skipped"] >= 1 and re_on.status_code == 200 and devices["A"]["endpoint"] not in eps
              and eps.get(devices["J"]["endpoint"]) == new_pub, str((skipped, re_on.status_code))[:300])

        clock[0] = _ist(2026, 12, 25, 6, 0)
        notify.tidy()
        with st.tx() as cc:
            mornings = [tuple(m) for m in cc.all("SELECT email, day FROM notify_morning WHERE email = 'buyer1@made-up.example' ORDER BY day")]
            claims_left = cc.one("SELECT count(*) FROM notify_claim")[0]
        check(f"{k} tidied once a day: claims more than a week old go; each person keeps only their latest morning message (the (+2) compares with it)",
              claims_left == 0 and mornings == [("buyer1@made-up.example", "2026-12-14")], str((claims_left, mornings))[:300])
        check(f"{k} it reads prices only: the rate master and the exchange rates did not change",
              st.version("rates") == rates_before and st.version("fx") == fx_before)

        # ---------------------------------------------------------------- big yarn moves (GP, 18 Dec 2026, plan Q4): put back at the end
        _yarn_moves(c, check, k, st, notify, fake, subscribe, devices)
    finally:
        notify.figures = real_figures
        notify.use()
        with st.tx(write=dn.KIND) as cc:        # the made-up devices go: no later part's save or rate reaches a push service
            cc.run("DELETE FROM notify_device WHERE endpoint LIKE %s", ("%made-up-device-%",))
