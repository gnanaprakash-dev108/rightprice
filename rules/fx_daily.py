"""Exchange rates fetched every working day (GP, 17 Dec 2026, "Market prices like a trading app", stage 2): never typed.

- What: FBIL's reference rate (the RBI reference rate) for USD and EUR, read from FBIL's own site (its page's JSON:
  /wasdm/refrates/fetchfiltered). When FBIL cannot be read, ECB's rate (api.frankfurter.dev) is kept instead, marked
  "ECB (backup)"; FBIL's rate of the same day later takes its place, a backup never takes FBIL's. When FBIL's answer stops at
  an old day (its site showed nothing after 11 Dec 2026 for a week; GP, 19 Dec 2026), the afternoon's last try, the morning's
  catch-up and Fetch now keep ECB's rate of each working day after FBIL's newest (api.frankfurter.dev by day), marked backup.
- When: on the notifications' timer (rules/notify.py, every 5 minutes): from 1:30 PM India time on a working day (Monday to
  Friday) until today's FBIL rate is in (every 5 minutes until 3 PM, then every 30 minutes until 6 PM; FBIL publishes at about
  1:00 PM; GP, 18 Dec 2026), and once from 6:30 AM (a catch-up of anything missed). Each try is claimed by its slot (one row, fx_fetch.slot): two copies of
  the app never fetch the same slot twice. "Fetch now" (Admin) fetches at once.
- Each fetch reads from the first day of last month to today, so the two months' averages are whole; a fetch that brings
  nothing new writes nothing but its line in the log.
- The month: each month's rate the purchases use (fx_rate, rules/fx.py) is the average of that month's daily FBIL rates,
  "RBI reference rate (average of N daily FBIL rates)", entered as "FBIL daily fetch" and kept up to date in place, in a
  month with no RBI rate a person entered (REPLACE_PERSON_RBI); a person's RBI rate and a rate paid stay in force (rules/fx.py:
  a rate paid holds over the RBI rate). ECB's backup rates are not averaged; ECB is asked only for a currency FBIL lacks.
- Writes: the daily rates, the log and the switches under their own kind (OWN: no version moves); "fx" only when a month's
  rate changes. A fetch that fails after its slot is claimed says "Failed: <why>" and frees the slot for a later wake.
- Switches (Admin, do:edit_rates): "Fetch USD and EUR every working day" (on), "7 AM notification" (on: USD and EUR in
  the 7 AM message, rules/notify.py) and "1:31 PM notification" (on: "Exchange rate today" pushed once today's FBIL rate is
  in, rules/notify.fx_run; GP, 18 Dec 2026).
- Network: only through price_import._get (public addresses only, checked); the checks replace it (use()) and never
  reach the network."""
import datetime as dt
import json

import store
from foundation import clock
from rules import common
from rules import fx

KIND = fx.KIND                 # written only when a month's rate in fx_rate changes: it moves the purchases' rupee figures
OWN = "fx_daily"              # the daily rates, the fetch log and the switches: they wait for the rate writers but move no
                              # version (store.LOCKS_WITH), so a fetch never makes the purchase lines work their figures out again
# GP's rule "never change a rate unless GP asks": a month whose RBI rate a person entered (by hand or a file) keeps it; the
# daily average only fills a month with no such rate and keeps its own earlier average up to date. True: the average
# replaces a person's RBI rate too (kept, marked replaced). A rate paid always holds over the RBI rate (rules/fx.py).
REPLACE_PERSON_RBI = False
CURRENCIES = ("USD", "EUR")
FBIL, ECB = "FBIL", "ECB (backup)"
AUTO_WHO = "FBIL daily fetch"
FBIL_URL = "https://www.fbil.org.in/wasdm/refrates/fetchfiltered?fromDate={start}&toDate={end}&authenticated=false"
ECB_URL = "https://api.frankfurter.dev/v1/latest?base={cur}&symbols=INR"
ECB_DAYS_URL = "https://api.frankfurter.dev/v1/{start}..{end}?base={cur}&symbols=INR"
# from 1:30 PM until today's rate is in: every 5 minutes until 3 PM, then every 30 minutes until 6 PM (GP, 18 Dec 2026)
PM, PM_FAST_END, PM_FAST_EVERY, PM_END, PM_EVERY = (13, 30), (15, 0), 5, (18, 0), 30
AM, AM_END = (6, 30), (9, 0)                      # the catch-up: once from 6:30 AM (until 9 AM)
SETTINGS = {"fetch": ("Fetch USD and EUR every working day", True),
            "notify": ("7 AM notification: USD and EUR", True),
            "fx_notify": ("1:31 PM notification: USD and EUR", True)}
SOURCE_WORDS = "FBIL reference rate (RBI) · backup: ECB"
TIME_WORDS = "1:30 PM, again 6:30 AM (working days)"


def _real_get(url):
    import price_import
    reply, _ = price_import._get(url, timeout=20)
    return reply.json()


_hooks = {"get": _real_get}


def use(get=None):
    """Replace the web read (a function of an address giving its JSON); None puts the real one back. The checks only."""
    _hooks["get"] = get or _real_get


def _st():
    return store.get()


# ------------------------------------------------------------------ the switches
def settings(c=None):
    def read(cc):
        got = {r[0]: bool(r[1]) for r in cc.all("SELECT name, value FROM fx_daily_setting")}
        return {k: got.get(k, d) for k, (_, d) in SETTINGS.items()}
    if c is not None:
        return read(c)
    with _st().tx() as cc:
        return read(cc)


def set_settings(payload, who=""):
    """{fetch?: bool, notify?: bool, fx_notify?: bool}: an Admin's (do:edit_rates, ROUTES)."""
    p = payload if isinstance(payload, dict) else {}
    todo = {k: p[k] for k in SETTINGS if k in p}
    if not todo:
        raise common.Refused(400, "Say which switch: fetch, notify or fx_notify, on (true) or off (false).")
    if not all(isinstance(v, bool) for v in todo.values()):
        raise common.Refused(400, "A switch is on (true) or off (false).")
    now = store._now()
    with _st().tx(write=OWN) as c:
        for k, v in todo.items():
            c.run("INSERT INTO fx_daily_setting (name, value, changed_at, changed_by) VALUES (%s, %s, %s, %s) "
                  "ON CONFLICT (name) DO UPDATE SET value = EXCLUDED.value, changed_at = EXCLUDED.changed_at, changed_by = EXCLUDED.changed_by",
                  (k, v, now, who or ""))
        return {"settings": settings(c)}


# ------------------------------------------------------------------ reading FBIL and ECB
PAIRS = {"INR / 1 USD": "USD", "INR / 1 EUR": "EUR"}


def parse_fbil(payload):
    """FBIL's answer -> [(currency, day, rate)] for USD and EUR. ValueError when it does not read as FBIL's list."""
    if not isinstance(payload, list):
        raise ValueError("FBIL's answer is not a list of rates")
    out = []
    for r in payload:
        if not isinstance(r, dict):
            continue
        cur = PAIRS.get(str(r.get("subProdName") or "").strip())
        if not cur:
            continue
        try:
            day = dt.date.fromisoformat(str(r.get("processRunDate") or "")[:10]).isoformat()
            rate = float(r.get("rate"))
        except (TypeError, ValueError):
            continue
        if 1 <= rate <= 1000:
            out.append((cur, day, rate))
    return out


def parse_ecb(payload, cur):
    """Frankfurter's (ECB's) answer for base=cur -> (currency, day, rate). ValueError when it does not read."""
    try:
        rate = float(payload["rates"]["INR"])
        day = dt.date.fromisoformat(str(payload["date"])[:10]).isoformat()
    except (KeyError, TypeError, ValueError):
        raise ValueError("ECB's answer does not read as a rate")
    if str(payload.get("base") or cur).upper() != cur or not 1 <= rate <= 1000:
        raise ValueError("ECB's answer does not read as a rate")
    return cur, day, rate


def parse_ecb_days(payload, cur):
    """Frankfurter's (ECB's) answer over days for base=cur -> [(currency, day, rate)]. ValueError when it does not read."""
    try:
        days = payload["rates"]
        if str(payload.get("base") or cur).upper() != cur or not isinstance(days, dict):
            raise ValueError
        out = []
        for d, v in days.items():
            rate = float(v["INR"])
            if 1 <= rate <= 1000:
                out.append((cur, dt.date.fromisoformat(str(d)[:10]).isoformat(), rate))
        return sorted(out)
    except (KeyError, TypeError, ValueError, AttributeError):
        raise ValueError("ECB's answer does not read as rates by day")


def _working_before(day):
    """The working day (Monday to Friday) before a day."""
    day -= dt.timedelta(days=1)
    while day.weekday() >= 5:
        day -= dt.timedelta(days=1)
    return day


def _first_of_last_month(today):
    first = today.replace(day=1)
    return (first - dt.timedelta(days=1)).replace(day=1)


def _read(today, fill_to=None):
    """(rows, source, words): rows [(currency, day, rate, source)]: FBIL's USD and EUR from the first day of last month to
    today; ECB's latest for a currency FBIL has none of (FBIL's kept for the other). source: FBIL, ECB, or both joined by
    " + " (FBIL's first); rows is empty, source None and words why, when neither can be read.
    fill_to (a day): FBIL has been given up on up to that day (the afternoon's last try, the morning's catch-up, Fetch now):
    each working day after FBIL's newest day up to it that FBIL has no rate for takes ECB's rate of that day, marked backup
    (GP, 19 Dec 2026: FBIL's site showed nothing after 11 Dec for a week; FBIL's rate takes the backup's place when it comes)."""
    why, rows = "", []
    try:
        rows = [r + (FBIL,) for r in parse_fbil(_hooks["get"](FBIL_URL.format(start=_first_of_last_month(today).isoformat(), end=today.isoformat())))]
        have = {r[0] for r in rows}
        if have >= set(CURRENCIES) or fill_to is not None:
            return _fill(rows, today, fill_to)
        why = f"FBIL's answer had no {' or '.join(c for c in CURRENCIES if c not in have)} rate"
    except Exception as e:
        why = f"FBIL could not be read ({str(e)[:120] or type(e).__name__})"
    missing = [c for c in CURRENCIES if c not in {r[0] for r in rows}]
    try:
        got = [parse_ecb(_hooks["get"](ECB_URL.format(cur=cur)), cur) + (ECB,) for cur in missing]
    except Exception as e:
        if rows:
            return rows, FBIL, f"{why}; ECB could not be read either ({str(e)[:120] or type(e).__name__})"
        return [], None, f"{why}; ECB could not be read either ({str(e)[:120] or type(e).__name__})"
    return rows + got, (f"{FBIL} + {ECB}" if rows else ECB), why


def _fill(rows, today, fill_to):
    """FBIL's rows and, with fill_to, ECB's rate for each working day after each currency's newest FBIL day (in the answer,
    else the newest day kept) up to fill_to, never a day FBIL has. Returns (rows, source, words) as _read."""
    if fill_to is None:
        return rows, FBIL, ""
    end, got, why = min(fill_to, today), [], []
    for cur in CURRENCIES:
        mine = [r[1] for r in rows if r[0] == cur]
        if mine:
            newest = max(mine)
        else:
            with _st().tx() as c:
                newest = c.one("SELECT max(day) FROM fx_daily WHERE currency = %s", (cur,))[0]
        if not newest:
            continue
        start = dt.date.fromisoformat(newest) + dt.timedelta(days=1)
        if start > end or not any((start + dt.timedelta(days=i)).weekday() < 5 for i in range((end - start).days + 1)):
            continue
        why.append(f"FBIL has no {cur} after {newest}")
        try:
            got += [(c_, d, r, ECB) for c_, d, r in parse_ecb_days(_hooks["get"](ECB_DAYS_URL.format(start=start.isoformat(), end=end.isoformat(), cur=cur)), cur)
                    if start.isoformat() <= d <= end.isoformat() and dt.date.fromisoformat(d).weekday() < 5]
        except Exception as e:
            why.append(f"ECB could not be read either ({str(e)[:120] or type(e).__name__})")
    if not got:
        return rows, (FBIL if rows else None), "; ".join(why) or ("" if rows else "FBIL's answer had no USD or EUR rate")
    return rows + got, (f"{FBIL} + {ECB}" if rows else ECB), "; ".join(why)


# ------------------------------------------------------------------ keeping them
def _keep(c, rows, now):
    """Each day's rate kept (rows: [(currency, day, rate, source)]): FBIL's takes the place of a backup or of a changed figure;
    a backup never takes FBIL's. Returns the (currency, day) pairs that changed."""
    changed = []
    for cur, day, rate, source in rows:
        old = c.one("SELECT rate, source FROM fx_daily WHERE currency = %s AND day = %s", (cur, day))
        if old is not None and (old[1] == FBIL and source != FBIL or (old[1] == source and abs(float(old[0]) - rate) < 1e-9)):
            continue
        c.run("INSERT INTO fx_daily (currency, day, rate, source, fetched_at) VALUES (%s, %s, %s, %s, %s) "
              "ON CONFLICT (currency, day) DO UPDATE SET rate = EXCLUDED.rate, source = EXCLUDED.source, fetched_at = EXCLUDED.fetched_at",
              (cur, day, rate, source, now))
        changed.append((cur, day))
    return changed


def month_source(n):
    return f"{fx.RBI} (average of {n} daily FBIL rate{'s' if n != 1 else ''})"


def _months(months):
    """Each (currency, 'YYYY-MM') given: its rate in fx_rate made the average of its daily FBIL rates. The fetch's own row is
    kept up to date in place, or entered when the month has none. A month whose RBI rate a person entered keeps it
    (REPLACE_PERSON_RBI off: GP's rule, never change a rate unless GP asks); a rate paid is never touched (it holds over
    the RBI rate). Writes, under the "fx" kind, only what changes. Returns what was written."""
    done = []
    for cur, m in sorted(months):
        with _st().tx() as c:
            vals = [float(r[0]) for r in c.all("SELECT rate FROM fx_daily WHERE currency = %s AND source = %s AND day LIKE %s",
                                               (cur, FBIL, m + "-%"))]
            mine = c.one("SELECT id, rate, source FROM fx_rate WHERE currency = %s AND substr(month, 1, 7) = %s AND entered_by = %s "
                         "AND removed_at IS NULL ORDER BY id DESC LIMIT 1", (cur, m, AUTO_WHO))
            other = c.one("SELECT count(*) FROM fx_rate WHERE currency = %s AND substr(month, 1, 7) = %s AND removed_at IS NULL "
                          "AND entered_by <> %s AND source LIKE %s", (cur, m, AUTO_WHO, fx.RBI + "%"))[0]
        if not vals:
            continue
        if other and not REPLACE_PERSON_RBI:
            continue                    # a person's RBI rate stays in force
        avg, src = round(sum(vals) / len(vals), 4), month_source(len(vals))
        if mine and not other:
            if abs(float(mine[1]) - avg) < 1e-9 and mine[2] == src:
                continue
            with _st().tx(write=KIND) as c:
                c.run("UPDATE fx_rate SET rate = %s, source = %s, entered_at = %s WHERE id = %s", (avg, src, store._now(), mine[0]))
        else:
            fx.add({"currency": cur, "month": m, "rate": avg, "source": src, "note": "fbil.org.in, fetched every working day"}, who=AUTO_WHO)
        done.append({"currency": cur, "month": m, "rate": avg, "days": len(vals)})
    return done


def fetch(trigger="Fetch now", who="", slot=None, want_day=None, today=None, fill_to=None):
    """One fetch: FBIL (else ECB), kept, the months averaged, a line in the log. slot: the timer's claim (None for Fetch now).
    want_day: the day whose FBIL rate makes the fetch OK (the afternoon's: today); else the latest working day before
    today or today. fill_to: the day up to which FBIL is given up on (ECB's rate kept for each working day FBIL has none of,
    _read); None for the afternoon's tries before its last. Returns the log line, or None when the slot was taken already. Anything that goes wrong after the claim
    leaves the line "Failed: <why>" and frees the slot, so a later wake of the timer tries again."""
    today = today or clock.today_india()
    now = store._now()
    if slot:
        with _st().tx(write=OWN) as c:
            n = c.run("INSERT INTO fx_fetch (slot, at, trigger, status, by_whom) VALUES (%s, %s, %s, %s, %s) ON CONFLICT (slot) DO NOTHING",
                      (slot, now, trigger, "Fetching", who or "")).rowcount
        if not n:
            return None
    try:
        return _fetch(trigger, who, slot, want_day, today, now, fill_to)
    except Exception as e:
        why = (str(e).strip().splitlines() or [type(e).__name__])[0][:150]
        status = "Failed: " + why
        with _st().tx(write=OWN) as c:
            if slot:            # the slot freed (renamed): the same slot may be claimed again by a later wake
                c.run("UPDATE fx_fetch SET slot = slot || ' failed ' || id, at = %s, status = %s, ok = %s, detail = %s WHERE slot = %s",
                      (store._now(), status, False, json.dumps({"why": why}), slot))
                fid = c.one("SELECT max(id) FROM fx_fetch WHERE slot LIKE %s", (slot + " failed %",))[0]
            else:
                c.run("INSERT INTO fx_fetch (at, trigger, status, ok, source, detail, by_whom) VALUES (%s, %s, %s, %s, %s, %s, %s)",
                      (now, trigger, status, False, "", json.dumps({"why": why}), who or ""))
                fid = c.one("SELECT max(id) FROM fx_fetch")[0]
        try:
            from foundation import errors
            errors.note(e, source="exchange rate fetch")
        except Exception:
            pass
        return {"id": fid, "at": now, "trigger": trigger, "status": status, "ok": False, "day": None, "usd": None, "eur": None,
                "source": "", "new": 0, "months": [], "why": why}


def _fetch(trigger, who, slot, want_day, today, now, fill_to=None):
    rows, source, why = _read(today, fill_to)
    with _st().tx(write=OWN) as c:
        changed = _keep(c, rows, now) if rows else []
    months = {(cur, day[:7]) for cur, day, _, src in rows if src == FBIL}     # each checked: a month left behind by a failed fetch is caught up
    written = _months(months) if months else []
    last = {}
    for cur, day, rate, _ in rows:
        if cur not in last or day > last[cur][0]:
            last[cur] = (day, rate)
    day = max((d for d, _ in last.values()), default=None)
    if source is None:
        status, ok = "Failed: " + why, False
    elif ECB in source and fill_to is not None:
        filled = sorted({d for _, d, _, src in rows if src == ECB})
        fb = [r[1] for r in rows if r[3] == FBIL]
        status, ok = ((f"FBIL has nothing after {_words(max(fb))}" if fb else "FBIL has nothing") + " · ECB used for "
                      + (_words(filled[0]) if len(filled) == 1 else f"{_words(filled[0])} to {_words(filled[-1])}")), True
    elif ECB in source:
        status, ok = ("FBIL late · ECB used" if source == ECB else
                      "FBIL late for " + ", ".join(c for c in CURRENCIES if any(r[0] == c and r[3] == ECB for r in rows)) + " · ECB used"), True
    else:
        target = want_day or today
        status, ok = ("OK", True) if day and day >= target.isoformat() else (f"FBIL not out yet for {target.day} {target:%b}", True)
        if want_day is None:            # Fetch now and the morning's catch-up: the latest working day's rate is enough
            status = "OK"
    detail = json.dumps({"why": why, "new": len(changed), "months": written}, ensure_ascii=False)[:2000]
    vals = (now, trigger, status, ok, day, (last.get("USD") or (None, None))[1], (last.get("EUR") or (None, None))[1], source or "", detail, who or "")
    with _st().tx(write=OWN) as c:
        if slot:
            c.run("UPDATE fx_fetch SET at = %s, trigger = %s, status = %s, ok = %s, day = %s, usd = %s, eur = %s, source = %s, detail = %s, "
                  "by_whom = %s WHERE slot = %s", vals + (slot,))
            fid = c.one("SELECT id FROM fx_fetch WHERE slot = %s", (slot,))[0]
        else:
            c.run("INSERT INTO fx_fetch (at, trigger, status, ok, day, usd, eur, source, detail, by_whom) VALUES "
                  "(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)", vals)
            fid = c.one("SELECT max(id) FROM fx_fetch")[0]
    return {"id": fid, "at": now, "trigger": trigger, "status": status, "ok": ok, "day": day, "usd": vals[5], "eur": vals[6],
            "source": source or "", "new": len(changed), "months": written, "why": why}


def _words(day):
    d = dt.date.fromisoformat(day)
    return f"{d.day} {d:%b}"


def fetch_now(who=""):
    """Fetch now (an Admin's): at once, whatever the switch says; FBIL given up on up to the working day before today."""
    today = clock.today_india()
    return fetch("Fetch now", who=who, today=today, fill_to=_working_before(today))


# ------------------------------------------------------------------ the timer
def tick(t=None):
    """One wake of the timer (rules/notify.py's, every 5 minutes): the afternoon's fetch or the morning's catch-up when it is
    due, on a working day, with the switch on. Returns what it did (None: nothing due)."""
    at = dt.datetime.fromtimestamp(t, clock.IST) if t is not None else clock.now_india()
    today = at.date()
    if today.weekday() >= 5:
        return None
    hm = (at.hour, at.minute)
    if not (AM <= hm < AM_END or PM <= hm < PM_END):
        return None
    if not settings()["fetch"]:
        return {"skipped": "switched off"}
    if AM <= hm < AM_END:
        return fetch("Every day, 6:30 AM", slot=f"{today.isoformat()} am", today=today, fill_to=_working_before(today))
    with _st().tx() as c:
        done = c.one("SELECT count(*) FROM fx_fetch WHERE slot LIKE %s AND status = 'OK'", (f"{today.isoformat()} pm%",))[0]
    if done:
        return None
    last_try = pm_slot(hm) == pm_slot((PM_END[0], PM_END[1] - 1))     # the afternoon's last try: FBIL given up on for today
    return fetch("Every day, 1:30 PM", slot=f"{today.isoformat()} pm {pm_slot(hm)}", want_day=today, today=today,
                 fill_to=today if last_try else None)


def pm_slot(hm):
    """The afternoon's try that a time (hour, minute) falls in: 0, 1, ... every 5 minutes from 1:30 PM to 3 PM, then one each
    30 minutes until 6 PM; two wakes in the same try share its slot (fetched once)."""
    mins, start, fast_end = hm[0] * 60 + hm[1], PM[0] * 60 + PM[1], PM_FAST_END[0] * 60 + PM_FAST_END[1]
    if mins < fast_end:
        return (mins - start) // PM_FAST_EVERY
    return (fast_end - start) // PM_FAST_EVERY + (mins - fast_end) // PM_EVERY


# ------------------------------------------------------------------ reading back
def daily(currency=None):
    with _st().tx() as c:
        rows = c.all("SELECT currency, day, rate, source FROM fx_daily" + (" WHERE currency = %s" if currency else "") + " ORDER BY day, currency",
                     (currency,) if currency else ())
    return [{"currency": r[0], "day": r[1], "rate": float(r[2]), "source": r[3]} for r in rows]


def latest(rows=None, source=FBIL):
    """{currency: {rate, day, prev, prev_day, change, pct, source}}: each currency's last rate of this source (None: any) and
    its change against the working day before (with any source, the day before of the same source where there is one)."""
    rows = daily() if rows is None else rows
    out = {}
    for cur in CURRENCIES:
        mine = [r for r in rows if r["currency"] == cur and (source is None or r["source"] == source)]
        if not mine:
            continue
        last = mine[-1]
        same = [r for r in mine[:-1] if r["source"] == last["source"]]
        prev = same[-1] if source is None and same else (mine[-2] if len(mine) > 1 else None)
        ch = round(last["rate"] - prev["rate"], 4) if prev else None
        out[cur] = {"rate": last["rate"], "day": last["day"], "source": last["source"], "prev": prev and prev["rate"],
                    "prev_day": prev and prev["day"], "change": ch, "pct": round(ch / prev["rate"] * 100, 2) if prev else None}
    return out


def fetches(n=7):
    """The last n fetches, the newest first. Who pressed Fetch now by name (Users and roles), never the address: the page is
    everyone's (GP, 13 Dec 2026: names, not e-mails, everywhere)."""
    from rules import access
    with _st().tx() as c:
        rows = c.all("SELECT id, at, trigger, status, ok, day, usd, eur, source, by_whom FROM fx_fetch WHERE status <> 'Fetching' "
                     "ORDER BY at DESC, id DESC LIMIT %s", (n,))
    out = [{"id": r[0], "at": r[1], "trigger": r[2], "status": r[3], "ok": bool(r[4]), "day": r[5], "usd": r[6], "eur": r[7],
            "source": r[8], "by": r[9]} for r in rows]
    access.add_names(out, "by")
    for r in out:
        if "@" in str(r["by"] or ""):
            r["by"] = r["by_name"]
    return out


def page():
    """GET /api/fx-daily: the switches, the source and the fetch time, the last 7 fetches, every daily rate (the chart),
    and each currency's last rate with its change (the tiles: the newest day's, FBIL's or ECB's backup, marked; GP, 19 Dec 2026:
    a tile never stays on an old FBIL day while newer backup days are in)."""
    rows = daily()
    last = latest(rows, source=None)
    f = fetches(7)
    return {"settings": settings(), "labels": {k: w for k, (w, _) in SETTINGS.items()}, "source": SOURCE_WORDS, "fetch_time": TIME_WORDS,
            "last_fetch": f[0] if f else None, "fetches": f, "latest": last,
            "daily": rows, "currencies": list(CURRENCIES)}
