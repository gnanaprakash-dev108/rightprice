"""check_server.py's part "rate_month" (GP, 18 Dec 2026, rate card by month; rules/rate_month.py): with "Rates for older
costings" at Today's standard (the default) a costing on a date reads today's rate card, exactly as before; By month it reads
the rate card in force at the end of its month (Standard's rate card tables of the last version saved before the month
ended), says so in its Remarks, and a month before the oldest version kept takes the oldest; what-if rates are never swapped.
Made-up rates only: the part's versions are dated by hand in the check's own database and put back at the end (the rate
master written back as it was: RATES_PUT_BACK)."""
import masters

DAY_OLD, DAY_NEW = "2026-10-20", "2026-12-05"


def run(c, check, server):
    import store
    from rules import common, rate_month, rates
    k = "Rate card by month:"
    st = store.get()
    at0, m0 = common.get_masters_at()
    ex = dict(masters.EXAMPLE_ROW)
    before = masters.cost(ex, m0, on=DAY_OLD)["total_per_m"]
    off_remark = [r["text"] for r in masters.cost(ex, m0, on=DAY_OLD)["remarks"] if r["text"].startswith("Rate card of")]
    dates = st._read(lambda cc: cc.all("SELECT id, created_at FROM rate_version"))
    try:
        # the version in use now dated 10 Oct; a new one (today) with every weaving figure half as much again and the switch By month
        with st.tx(write="rates") as cc:
            cc.run("UPDATE rate_version SET created_at = %s WHERE id <= %s", ("2026-10-10T00:00:00", at0))
        m1 = {t: df.copy() for t, df in m0.items()}
        wt = m1["Weaving_Types"]
        for col in wt.select_dtypes("number").columns:
            wt[col] = wt[col] * 1.5
        s = m1["Settings"]
        if masters.MONTH_SETTING not in set(s["Setting"].astype(str)):
            masters.method_settings(m1)
            s = m1["Settings"]
        s.loc[s["Setting"] == masters.MONTH_SETTING, "Value"] = masters.MONTH_BY
        rates.save_masters(m1, reason="Rate card by month check: made-up weaving x 1.5, By month", who="rate.month@example.com", base=at0)
        common._cache.pop("#rates", None)
        at1, m = common.get_masters_at()
        old = masters.cost(ex, m, on=DAY_OLD)
        new = masters.cost(ex, m, on=DAY_NEW)
        undated = masters.cost(ex, m)
        ancient = masters.cost(ex, m, on="2001-03-15")
        what_if = masters.cost(ex, {t: df.copy() for t, df in m.items()}, on=DAY_OLD)
        said = lambda r: [x["text"] for x in r["remarks"] if x["text"].startswith("Rate card of")]
        check(f"{k} Today's standard (the default) reads today's card on any date, no remark; By month a costing of October reads "
              "the October card (Qlty-1 as before the change), one of December today's, one with no date today's; the Remarks say "
              "which card (Rate card of Oct 2026); a month before the oldest version takes the oldest, said; a what-if's own rates stay",
              not off_remark and rate_month.on(m) and abs(old["total_per_m"] - before) < 1e-9 and new["total_per_m"] > before
              and abs(undated["total_per_m"] - new["total_per_m"]) < 1e-9 and said(old) == ["Rate card of Oct 2026"] and said(new) == ["Rate card of Dec 2026"]
              and not said(undated) and said(ancient) == ["Rate card of Mar 2001 (the oldest kept)"]
              and abs(what_if["total_per_m"] - new["total_per_m"]) < 1e-9 and not said(what_if),
              str((before, old["total_per_m"], new["total_per_m"], undated["total_per_m"], said(old), said(new), said(ancient), said(what_if), off_remark)))
        fp_on = rate_month.fingerprint(DAY_OLD[:7])
        # the switch back to Today's standard: October reads today's card again
        m2 = {t: df.copy() for t, df in m.items()}
        s2 = m2["Settings"]
        s2.loc[s2["Setting"] == masters.MONTH_SETTING, "Value"] = masters.MONTH_TODAY
        rates.save_masters(m2, reason="Rate card by month check: Today's standard", who="rate.month@example.com", base=at1)
        common._cache.pop("#rates", None)
        mm = common.get_masters()
        back = masters.cost(ex, mm, on=DAY_OLD)
        check(f"{k} back on Today's standard, a costing of October reads today's card again (no remark); the brain's fingerprint of a "
              "month is there only By month",
              abs(back["total_per_m"] - new["total_per_m"]) < 1e-9 and not said(back) and fp_on is not None and rate_month.fingerprint(DAY_OLD[:7]) is None,
              str((back["total_per_m"], said(back), fp_on)))
        # a mill's card by month: none before its first version, the version saved in the month after it, none once removed
        import data_mill_cards as dmc
        mk = "rate-month-check-mill"
        with st.tx(write="rates") as cc:
            v1 = dmc.add(cc, mk, "Made-up Mill RM", {}, False, "add", "", "check", None, "rate.month@example.com", "2026-10-05T00:00:00")
            v2 = dmc.add(cc, mk, "Made-up Mill RM", {}, False, "save", "", "check", None, "rate.month@example.com", "2026-11-03T00:00:00")
            dmc.add(cc, mk, "Made-up Mill RM", {}, True, "remove", "", "check", None, "rate.month@example.com", "2026-12-02T00:00:00")
        got = [(rate_month.card_version(mk, mo) or {}).get("id") for mo in ("2026-09", "2026-10", "2026-11", "2026-12")]
        check(f"{k} a mill's card of a month is its last version saved before the month ended: none before the first, none once removed",
              got == [None, v1, v2, None], str((got, v1, v2)))
    finally:
        with st.tx(write="rates") as cc:
            cc.run("DELETE FROM mill_card_version WHERE mill_key = %s", ("rate-month-check-mill",))
            for vid, when in dates:
                cc.run("UPDATE rate_version SET created_at = %s WHERE id = %s", (when, vid))
        rate_month.forget()
