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
    v_now = c.get("/api/table/Yarn_Rates").json()["rate_version"]
    bare = c.put("/api/table/Yarn_Rates", json={"columns": yr["columns"], "rows": rows_with(was + 1)})
    check(f"{k} a table saved from a page without the version it read is refused (409, an out-of-date page), nothing saved",
          bare.status_code == 409 and bare.json()["detail"] == rates.OUT_OF_DATE
          and c.get("/api/table/Yarn_Rates").json()["rate_version"] == v_now, bare.text[:160])
    my0 = len(c.get("/api/table/Market_Yarn").json()["rows"])
    intake = c.post("/api/intake/add", json={"rows": [["2026-11-20", "Cotton", "40S", 300, 310, "check"]], "source": "check", "base_version": base})
    sheets = c.post("/api/costsheet/apply", json={"ids": ["none"], "base_version": base})
    check(f"{k} prices brought in and mill cost sheet drafts from a page read before a save are refused (409), nothing added or applied",
          intake.status_code == 409 and intake.json()["detail"].startswith(MOVED) and sheets.status_code == 409
          and sheets.json()["detail"].startswith(MOVED) and len(c.get("/api/table/Market_Yarn").json()["rows"]) == my0
          and c.get("/api/table/Yarn_Rates").json()["rate_version"] == v_now, f"{intake.text[:160]} {sheets.text[:160]}")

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
    loads, real = [], masters.load_at
    def counted():
        loads.append(1)
        return real()
    common._cache.pop("#rates", None)
    masters.load_at = counted
    try:
        got = []
        ts = [threading.Thread(target=lambda: got.append(common.get_masters_at()[0])) for _ in range(6)]
        [t.start() for t in ts]
        [t.join() for t in ts]
    finally:
        masters.load_at = real
    check(f"{k} six requests after a change read the rate master once between them", len(loads) == 1 and got == [at2] * 6,
          f"{len(loads)} reads, {got}")

    back = c.put("/api/table/Yarn_Rates", json={"columns": yr["columns"], "rows": rows_with(was), "base_version": at2})
    check(f"{k} the rate put back from the version in use, Qlty-1 at its figure from before", back.status_code == 200 and cost() == before,
          f"{back.status_code} {cost()} {before}")


def assistant(call, web, check, tag):
    """From check_server.py's assistant part (its `call` of a tool and `web` request as GP): the assistant's rate saves given a
    base_version read before someone else's save are refused, nothing changed; without one they still save (the part's other checks)."""
    rt = call("rate_table", sheet="Yarn_Rates")
    base = rt["rate_version"]
    t = web("GET", "/api/table/Yarn_Rates").json()
    web("PUT", "/api/table/Yarn_Rates", json={"columns": t["columns"], "rows": t["rows"], "base_version": t["rate_version"]})    # someone saves
    v1 = web("GET", "/api/table/Yarn_Rates").json()["rate_version"]
    row = rt["rows"][0]
    col = next(k for k, v in row.items() if k != "row" and isinstance(v, (int, float)))
    got = {"edit_rate_table": call("edit_rate_table", sheet="Yarn_Rates", changes=[{"row": 1, "column": col, "old": row[col], "new": row[col]}],
                                   base_version=base),
           "add_cotton_price": call("add_cotton_price", date="2026-11-20", price_per_candy=61000, source="check", base_version=base),
           "intake_add_rows": call("intake_add_rows", rows=[["2026-11-20", "Cotton", "40S", 300, 310, "check"]], source="check", base_version=base),
           "apply_cost_sheet_drafts": call("apply_cost_sheet_drafts", drafts=[{"id": "none", "now": 0, "proposed": 0}], base_version=base)}
    check(tag + "the assistant's rate saves given a base_version read before someone else's save are refused (409, in plain words), nothing saved",
          all("Someone saved the rates since" in str(v.get("error", "")) for v in got.values())
          and web("GET", "/api/table/Yarn_Rates").json()["rate_version"] == v1, str({k: str(v)[:120] for k, v in got.items()}))
