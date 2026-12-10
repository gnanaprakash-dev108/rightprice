"""check_server.py's part "rates" (improvement round, 10 Dec 2026): two people saving the rates at nearly the same moment.
Every save of the rate master (a table, a cotton price, prices brought in, mill cost sheet drafts) takes the rate version
the page read (base_version, which GET /api/table/{sheet} gives as rate_version) and is refused (409) when someone saved
since, inside the rates' write transaction (rules/rates.py save_masters): one save wins, the other is told, no change is
lost without a word. Run inside check_server.py's suite (TAGS.unit("rates")) through its TestClient `c`, on the made-up
rate master; every figure is compared with the server's own, never a fixed one. Leaves the rates as it found them."""
import threading

MOVED = "Someone saved the rates since you opened this page"


def run(c, check):
    import masters
    from rules import common, rates
    k = "Two saves at once:"
    cost = lambda: round(c.post("/api/cost", json=dict(masters.EXAMPLE_ROW)).json()["total_per_m"], 2)
    before = cost()
    yr = c.get("/api/table/Yarn_Rates").json()
    base = yr.get("rate_version")
    check(f"{k} a rate table comes with the rate version it was read at", isinstance(base, int) and base > 0, str(base))
    ki, ri = yr["columns"].index("Yarn key"), yr["columns"].index("Rate Rs/kg")
    i40 = next(i for i, r in enumerate(yr["rows"]) if r[ki] == "Cotton 40S")
    was = yr["rows"][i40][ri]

    def rows_with(rate):
        rows = [list(r) for r in yr["rows"]]
        rows[i40][ri] = rate
        return rows

    first = c.put("/api/table/Yarn_Rates", json={"columns": yr["columns"], "rows": rows_with(was + 3), "base_version": base})
    second = c.put("/api/table/Yarn_Rates", json={"columns": yr["columns"], "rows": rows_with(was + 7), "base_version": base})
    now = c.get("/api/table/Yarn_Rates").json()
    held = next(r for r in now["rows"] if r[ki] == "Cotton 40S")[ri]
    check(f"{k} two saves from the same version: the first saved, the second refused (409) in plain words, the first change kept",
          first.status_code == 200 and first.json().get("rate_version") == now["rate_version"] and now["rate_version"] > base
          and second.status_code == 409 and second.json()["detail"].startswith(MOVED) and held == was + 3,
          f"{first.status_code} {second.status_code} {second.text[:160]} held {held}")
    bad = c.put("/api/table/Yarn_Rates", json={"columns": yr["columns"], "rows": rows_with(was), "base_version": "abc"})
    check(f"{k} a base version that is not a number is refused (400)", bad.status_code == 400, bad.text[:160])
    n0 = len(c.get("/api/cotton").json()["points"])
    stale = c.post("/api/cotton", json={"date": "2026-11-20", "price": 61000, "source": "check", "base_version": base})
    check(f"{k} a cotton price from a page read before a save is refused (409), nothing added",
          stale.status_code == 409 and len(c.get("/api/cotton").json()["points"]) == n0, stale.text[:160])

    # the guard inside the write transaction itself: two saves worked out on the same version, one after the other
    at, m = common.get_masters_at()
    m1 = dict(m)
    m1["Yarn_Rates"] = m["Yarn_Rates"].copy()
    m1["Yarn_Rates"].loc[m1["Yarn_Rates"]["Yarn key"] == "Cotton 40S", "Rate Rs/kg"] = was + 5
    won = rates.save_masters(m1, reason="Check: the first of two saves", who="check", base=at)
    try:
        rates.save_masters(dict(m), reason="Check: the second of two saves", who="check", base=at)
        lost = None
    except common.Refused as e:
        lost = e
    at2, m2 = common.get_masters_at()
    check(f"{k} inside the write itself, the second save on the same version is refused (409) and the first stays in use",
          won == at2 and lost is not None and lost.status_code == 409
          and float(m2["Yarn_Rates"].set_index("Yarn key").loc["Cotton 40S", "Rate Rs/kg"]) == was + 5, str(lost and lost.detail))

    # the rate master read again after a change: requests at the same moment wait for one read, not each its own
    loads, real = [], masters.load
    def counted():
        loads.append(1)
        return real()
    common._cache.pop("#rates", None)
    masters.load = counted
    try:
        got = []
        ts = [threading.Thread(target=lambda: got.append(common.get_masters_at()[0])) for _ in range(6)]
        [t.start() for t in ts]
        [t.join() for t in ts]
    finally:
        masters.load = real
    check(f"{k} six requests after a change read the rate master once between them", len(loads) == 1 and got == [at2] * 6,
          f"{len(loads)} reads, {got}")

    back = c.put("/api/table/Yarn_Rates", json={"columns": yr["columns"], "rows": rows_with(was), "base_version": at2})
    check(f"{k} the rate put back from the version in use, Qlty-1 at its figure from before", back.status_code == 200 and cost() == before,
          f"{back.status_code} {cost()} {before}")
