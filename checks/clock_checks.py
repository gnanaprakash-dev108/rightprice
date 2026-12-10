"""The app's one clock (foundation/clock.py, 10 Dec 2026), called from checks/foundation_checks.py (check_server.py's part
"foundation"): on a made-up clock at 00:30 India time (19:00 UTC the day before), "today" is India's day, a date of that
day is not "still to come" and tomorrow's is; a time kept stays UTC; every time shown ("last saved" too) is India time in
the one style ("10 Dec 26 12:30 AM", a day "10 Dec 26"). Nothing is written: only refusals and the rules' own date steps
are asked, so the database the other checks share is unchanged."""
import datetime as dt
import os


def _utc(y, mo, d, h, mi):
    return dt.datetime(y, mo, d, h, mi, tzinfo=dt.timezone.utc).timestamp()


def _refusal(fn, *a):
    from rules import common
    try:
        fn(*a)
    except common.Refused as e:
        return str(e.detail)
    except Exception as e:  # noqa: BLE001     anything else: the rule went past its date step (as a valid date does)
        return f"passed the date step ({type(e).__name__})"
    return ""


def run(c, check):
    import store
    from foundation import clock
    import threading
    from rules import calculator, common, fab_groups, fx, meeting, purchases, rate_versions, tracker, uploads
    k = "One clock:"
    real = dt.datetime.now(dt.timezone.utc)
    try:
        clock.use(lambda: _utc(2026, 12, 9, 19, 0))         # 00:30 on 10 Dec 2026 in India
        fixed_env = os.environ.pop(fab_groups.TODAY_ENV, None)
        try:
            usual_today = fab_groups.today()
        finally:
            if fixed_env is not None:
                os.environ[fab_groups.TODAY_ENV] = fixed_env
        check(f"{k} at 00:30 India time (19:00 UTC the day before) today is India's day, 10 Dec 2026, everywhere (the usual "
              "range's today too); the time kept stays UTC, without a zone",
              clock.today_iso() == "2026-12-10" and clock.today_india() == dt.date(2026, 12, 10) and usual_today == dt.date(2026, 12, 10)
              and clock.stamp() == "2026-12-09T19:00:00" and store._now() == "2026-12-09T19:00:00" and purchases.utc_now() == "2026-12-09T19:00:00",
              f"{clock.today_iso()} {usual_today} {clock.stamp()} {store._now()}")
        step = {"key": "Fabric list|made-up", "kind": "Mill's quote", "price": 150}
        meet_today, meet_next = _refusal(meeting._date, "2026-12-10"), _refusal(meeting._date, "2026-12-11")
        step_next = _refusal(tracker.negotiation_event, dict(step, date="2026-12-11"))
        fx_month = _refusal(fx.add, {"currency": "USD", "month": "2026-12"})            # no rate: refused after the month step
        check(f"{k} at 00:30 India time a meeting dated India's today is taken, tomorrow's is refused; a tracker step dated "
              "tomorrow is refused as in the future; this month's exchange rate is not \"still to come\"",
              meet_today == "" and "future" in meet_next and "future" in step_next and "still to come" not in fx_month,
              f"{meet_today!r} {meet_next!r} {step_next!r} {fx_month!r}")
        clock.use(lambda: _utc(2020, 1, 1, 0, 0))           # a day the real clock is never on
        other = []
        t = threading.Thread(target=lambda: other.append(clock.today_iso()))
        t.start()
        t.join()
        check(f"{k} the made-up clock holds for the check's own thread only: the app's background threads keep the real clock",
              other == [dt.datetime.now(clock.IST).date().isoformat()] and clock.today_iso() == "2020-01-01", str(other))
        clock.use(lambda: _utc(2026, 11, 30, 19, 0))         # 00:30 on 1 Dec 2026 in India: a new month there, not in UTC
        fx_new = _refusal(fx.add, {"currency": "USD", "month": "2026-12"})
        check(f"{k} at 00:30 India time on the 1st, the new month's exchange rate is not \"still to come\" (UTC is still in the month before)",
              clock.today_iso() == "2026-12-01" and "still to come" not in fx_new, f"{clock.today_iso()} {fx_new!r}")
    finally:
        clock.use(None)
    shown = {"when": clock.when("2026-12-09T19:00:00"), "when_z": clock.when("2026-12-10T05:28:59+00:00"), "day_t": clock.day("2026-12-09T19:00:00"),
             "day": clock.day("2026-12-09"), "day_d": clock.day(dt.date(2026, 12, 9)), "rv": rate_versions.when_words("2026-12-10T05:28:59"),
             "up": uploads.india("2026-12-10T05:28:59"), "common": common._day("2026-12-09"), "blank": clock.when(""), "text": clock.when("not a time"),
             "iso": clock.day_iso("2026-12-09T19:00:00")}
    check(f"{k} every time shown is India time in the one style (\"10 Dec 26 12:30 AM\", a day \"09 Dec 26\"); a time kept "
          "without a zone is UTC; a day alone is never moved; the Rates' \"last saved\" and the Uploads page write it the same",
          shown == {"when": "10 Dec 26 12:30 AM", "when_z": "10 Dec 26 10:58 AM", "day_t": "10 Dec 26", "day": "09 Dec 26", "day_d": "09 Dec 26",
                    "rv": "10 Dec 26 10:58 AM", "up": "10 Dec 26 10:58 AM", "common": "09 Dec 26", "blank": "", "text": "not a time", "iso": "2026-12-10"},
          str(shown))
    a = calculator.upload_label("same.xlsx", dt.datetime(2026, 12, 10, 5, 28, 1))
    b = calculator.upload_label("same.xlsx", dt.datetime(2026, 12, 10, 5, 28, 41))
    check(f"{k} two uploads of the same file name in the same minute keep two labels (the label is the upload's key), in its stored form as before",
          a != b and a == "same.xlsx · 10 Dec 05:28:01", f"{a} | {b}")
    v = c.get("/api/rates/versions?limit=1").json().get("in_use") or {}
    kept = clock.instant(v.get("saved_at"))
    now_kept = clock.instant(store._now())
    check(f"{k} the rates' \"last saved\" is the kept UTC time said in India time, and the app keeps the real time now in UTC",
          bool(v) and v.get("saved_words") == clock.when(v.get("saved_at")) and kept is not None
          and abs((now_kept - real).total_seconds()) < 120 and "+" not in store._now(),
          f"{v.get('saved_at')} {v.get('saved_words')} {store._now()} {real:%H:%M}")
