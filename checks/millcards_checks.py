"""check_server.py's part "millcards" (IA v3 part F, 9 Dec 2026): a rate card per mill (rules/mill_cards.py, the addresses of
rules/mill_card_routes.py) and Standard rates' default freight (rules/freight.py). Run inside check_server.py's suite
(TAGS.unit("millcards")) on the made-up purchases stage 2 loads (checks/fixtures/made_up.py), through its TestClient `c`.

GP's F8 on made-up data: Mill A's card copied costs Qlty-1 as Standard; Weaving_Types "Satin, sateen, dobby up to 8 shafts",
YD checks 45 to 48 paise on it gives 201.51 (Sizing and weaving 55.59, Process wastage 10.12, Overhead 10.09, Margin 13.18; GP's cost
table, 14 Dec 2026) for Mill A only; no mill and Mill B
stay on Standard; only the rows naming the mill move (Right cost, purchases, Home); Go back returns to Standard's figure. With no
card (and with a card that changes nothing) every page's figures are the same as before."""
import io
import json
import time

from checks.fixtures.made_up import QLTY1         # Qlty-1 on the fresh made-up master: check_server's isolation keeps the suite's base on it


def _ready(c, ready_costs, until):
    return ready_costs(c, until=until)


def _home(c, limit=180):
    end = time.time() + limit
    while time.time() < end:
        d = c.get("/api/home/money", params={"limit": 0}).json()
        if d.get("ready") and not d.get("updating"):
            return d
        time.sleep(1)
    return c.get("/api/home/money", params={"limit": 0}).json()


def _figures(c, ready_costs, until=lambda d: True):
    """What a card may move, read from the pages: each Right cost row's should-cost and verdict, Home's money row, the
    Supplier list's totals and the Calculator's page."""
    d = _ready(c, ready_costs, until)
    rows = {_key(r): (r.get("should"), r.get("band"), r.get("excess")) for r in d["rows"]}
    home = _home(c)
    tiles = {k: {x: v for x, v in t.items() if x not in ("how", "line")} for k, t in home["tiles"].items()}
    sup = c.get("/api/suppliers").json()
    calc = c.get("/api/calculator").json()
    return {"rows": rows, "home": tiles, "suppliers": json.dumps(sup, sort_keys=True, default=str),
            "calculator": json.dumps(calc, sort_keys=True, default=str)}, d


def _key(r):
    return f"{r['source']}|{r.get('id') or r['code']}"


def _same(a, b):
    return [k for k in a if a[k] != b[k]]


def run(c, check, server, ready_costs):
    import masters
    from checks.fixtures import made_up
    from rules import access, freight, mill_cards, mills
    k = "Mill cards:"
    ex = dict(masters.EXAMPLE_ROW)
    cost = lambda **kw: c.post("/api/cost", json=dict(ex, **kw)).json()
    std = cost()
    std_total = round(std["total_per_m"], 2)
    check(f"{k} with no card every costing says Standard rates (Create cost, Right cost rows)",
          std.get("rates_card") == "Standard rates" and not c.get("/api/mill-cards").json()["cards"]
          and all(r.get("rates_card") in (None, "Standard rates") for r in ready_costs(c)["rows"]), std.get("rates_card"))

    # ---------------------------------------------------------------- permissions: each address with its own
    view = "page:rates"          # Rates and settings alone reads the cards (IA v3 E7)
    want = {"GET /api/mill-cards": view, "POST /api/mill-cards": "do:edit_rates",
            "GET /api/mill-cards/{key}": view, "POST /api/mill-cards/{key}/chip/{chip}": "do:edit_rates",
            "POST /api/mill-cards/{key}/remove": "do:edit_rates", "GET /api/mill-cards/{key}/versions": view,
            "POST /api/mill-cards/{key}/restore": "do:restore_rates", "POST /api/freight-rates/default": "do:edit_rates"}
    check(f"{k} every address has its permission (looking: Rates and settings; changing: do:edit_rates; going back: "
          "do:restore_rates)", all(access.ROUTES.get(a) == p for a, p in want.items()),
          str({a: access.ROUTES.get(a) for a, p in want.items() if access.ROUTES.get(a) != p}))

    before, _ = _figures(c, ready_costs)

    # ---------------------------------------------------------------- F8 (1): Mill A's card copied from Standard
    for code, mill in (("MC-A", "Mill A"), ("MC-B", "Mill B"), ("MC-N", "")):
        c.post("/api/list/add", json=dict(ex, Supplier=mill, **{"Fabric code": code, "Quoted price (Rs/m)": 200}))
    check(f"{k} a mill not on the supplier list gets no card", c.post("/api/mill-cards", json={"mill": "Mill Nowhere"}).status_code == 400)
    a = c.post("/api/mill-cards", json={"mill": "Mill A"})
    key = mills.mill_key("Mill A")
    again = c.post("/api/mill-cards", json={"mill": "Mill A"})
    on_a = cost(Supplier="Mill A")
    check(f"{k} F8 (1): Mill A's card added from the supplier list, copied from Standard: Qlty-1 for Mill A costs as Standard "
          f"(Rs {std_total}), and the costing says Mill A's card; a second card for the mill is refused",
          a.status_code == 200 and a.json()["differ"] == 0 and again.status_code == 409
          and abs(on_a["total_per_m"] - std["total_per_m"]) < 0.005 and on_a.get("rates_card") == "Mill A's card",
          f"{a.status_code} {round(on_a['total_per_m'], 2)} {on_a.get('rates_card')}")
    lst = c.get("/api/mill-cards").json()
    check(f"{k} the Mill picker lists Standard first and Mill A with 0 rates differing; the supplier list offers the mills",
          lst["standard"]["key"] == "standard" and [x["key"] for x in lst["cards"]] == [key] and lst["cards"][0]["differ"] == 0
          and any(s["key"] == key for s in lst["suppliers"]) and len(lst["chips"]) == 8 and len(lst["tables"]) == 19, str(lst["cards"]))

    # ---------------------------------------------------------------- F8 (2): Weaving_Types, Qlty-1's line, YD checks on Mill A's card
    import cost_table
    wr = c.get(f"/api/mill-cards/{key}", params={"chip": "weaving"}).json()
    tbl = next(t for t in wr["chips"][0]["tables"] if t["table"] == "Weaving_Types")
    from rules import common
    m = common.get_masters()
    wrt = m["Weaving_Types"].set_index("Weave type")
    now = float(wrt.loc[cost_table.SATIN, cost_table.YD_CHECKS])
    new = 0.48 if abs(now - 0.45) < 1e-9 else round(now + 0.03, 4)
    row = {"Weave type": cost_table.SATIN, **{col: float(wrt.loc[cost_table.SATIN, col]) for col in (cost_table.GREIGE, cost_table.YD_STRIPE)},
           cost_table.YD_CHECKS: new}
    no_source = c.post(f"/api/mill-cards/{key}/chip/weaving", json={"tables": {"Weaving_Types": {"rows": [row]}}})
    bad_row = c.post(f"/api/mill-cards/{key}/chip/weaving", json={"tables": {"Weaving_Types": {"rows": [dict(row, **{"Weave type": "Nowhere"})]}}, "source": "x"})
    below = c.post(f"/api/mill-cards/{key}/chip/weaving", json={"tables": {"Weaving_Types": {"rows": [dict(row, **{cost_table.YD_CHECKS: 0})]}}, "source": "x"})
    other_chip = c.post(f"/api/mill-cards/{key}/chip/yarn-dyeing", json={"tables": {"Weaving_Types": {"rows": [row]}}, "source": "x"})
    stale = c.post(f"/api/mill-cards/{key}/chip/weaving", json={"tables": {"Weaving_Types": {"rows": [row]}}, "source": "x", "in_use_id": -5})
    saved = c.post(f"/api/mill-cards/{key}/chip/weaving", json={"tables": {"Weaving_Types": {"rows": [row]}},
                                                                   "source": "Mill A's letter (made up)", "in_use_id": a.json()["version"]})
    check(f"{k} a changed figure needs its source; a row Standard does not hold, a rate of 0, a table of another chip and a stale "
          "version are refused, and nothing is saved by them", no_source.status_code == 400 and "comes from" in no_source.json()["detail"]
          and bad_row.status_code == 400 and below.status_code == 400 and other_chip.status_code == 400 and stale.status_code == 409
          and saved.status_code == 200, f"{no_source.status_code} {bad_row.status_code} {below.status_code} {other_chip.status_code} {stale.status_code} {saved.status_code} {saved.text[:200]}")
    mm = {t: v.copy() for t, v in m.items()}
    w2 = mm["Weaving_Types"]
    w2[cost_table.YD_CHECKS] = w2[cost_table.YD_CHECKS].astype(float)
    w2.loc[w2["Weave type"] == cost_table.SATIN, cost_table.YD_CHECKS] = new
    expect = masters.cost(dict(ex), mm)
    on_a, on_b, on_none = cost(Supplier="Mill A"), cost(Supplier="Mill B"), cost()
    bk = {b["name"]: round(b["amount"], 2) for b in on_a["buckets"]}
    # GP's F8 figures, on the clean made-up base (check_server's isolation: every part before this one left Qlty-1 as it began)
    f8 = abs(std_total - QLTY1) <= 0.005 and (round(on_a["total_per_m"], 2) == 201.51 and bk["Sizing and weaving"] == 55.59
                                            and bk["Process wastage"] == 10.12 and bk["Overhead"] == 10.09 and bk["Margin"] == 13.18)
    check(f"{k} F8 (2): Mill A's weaving, Qlty-1's line, YD checks {now:g} to {new:g}: Qlty-1 for Mill A costs as the rate master would "
          "with that one figure (201.51 on the made-up rates since GP's three wastage stages, 15 Dec 2026; 202.38 before: Sizing and weaving 55.59, Process wastage 10.12, Overhead 10.09, Margin 13.18)",
          abs(on_a["total_per_m"] - expect["total_per_m"]) < 0.005 and f8 and on_a["rates_card"] == "Mill A's card",
          f"{on_a['total_per_m']:.2f} vs {expect['total_per_m']:.2f}; {bk}")
    check(f"{k} F8 (3): no mill and Mill B stay on Standard rates (Rs {std_total})",
          abs(on_b["total_per_m"] - std["total_per_m"]) < 0.005 and abs(on_none["total_per_m"] - std["total_per_m"]) < 0.005
          and on_b["rates_card"] == on_none["rates_card"] == "Standard rates")
    v = c.get(f"/api/mill-cards/{key}", params={"chip": "weaving"}).json()
    tw = next(t for t in v["chips"][0]["tables"] if t["table"] == "Weaving_Types")
    lst = c.get("/api/mill-cards").json()
    check(f"{k} the card's view: 1 rate differs (on the weaving chip), that figure with Standard's beside it and its source as Basis; "
          "the Mill picker says so", v["differ"] == 1 and v["by_chip"] == {"weaving": 1} and tw["differ"] == 1
          and lst["cards"][0]["differ"] == 1 and lst["cards"][0]["by_chip"] == {"weaving": 1} and tbl["differ"] == 0,
          json.dumps(v["by_chip"]))
    # Right cost: only the rows naming Mill A move
    d = ready_costs(c, until=lambda d_: any(r.get("rates_card") == "Mill A's card" for r in d_["rows"]))
    by = {r["code"]: r for r in d["rows"] if r.get("code") in ("MC-A", "MC-B", "MC-N")}
    check(f"{k} F8 (4): on Right cost only the row naming Mill A moves (to Rs {expect['total_per_m']:.2f}); Mill B's and the row with "
          "no mill stay on Standard; each says which rates", set(by) == {"MC-A", "MC-B", "MC-N"}
          and abs(by["MC-A"]["should"] - round(expect["total_per_m"], 2)) < 0.006 and by["MC-A"]["rates_card"] == "Mill A's card"
          and abs(by["MC-B"]["should"] - std_total) < 0.006 and abs(by["MC-N"]["should"] - std_total) < 0.006
          and by["MC-B"]["rates_card"] == by["MC-N"]["rates_card"] == "Standard rates",
          str({x: (r.get("should"), r.get("rates_card")) for x, r in by.items()}))
    import pandas as pd
    buf = io.BytesIO()
    pd.DataFrame([dict(ex, Supplier="Mill A"), dict(ex, Supplier="Mill B")]).to_excel(buf, sheet_name="Fabrics", index=False)
    bulk = c.post("/api/bulk", files={"file": ("b.xlsx", buf.getvalue())}).json()["results"]
    bl = [dict(zip(bulk["columns"], r_)) for r_ in bulk["rows"]]
    check(f"{k} the cost template (bulk upload) costs each row on its Supplier's card and says which",
          abs(bl[0]["Should-cost Rs/m"] - round(expect["total_per_m"], 2)) < 0.006 and bl[0]["Rates"] == "Mill A's card"
          and abs(bl[1]["Should-cost Rs/m"] - std_total) < 0.006 and bl[1]["Rates"] == "Standard rates", str(bl)[:300])
    import mcp_server
    tool = mcp_server.cost_fabric(dict({k_: v_ for k_, v_ in ex.items() if k_ in mcp_server._fields()}, Supplier="Mill A"))
    if hasattr(tool, "__await__"):          # the tools are coroutines on the app; run here, outside its loop
        import asyncio
        tool = asyncio.run(tool)
    check(f"{k} Claude's cost_fabric costs on the Supplier's card and says which", tool.get("rates_card") == "Mill A's card"
          and abs(tool["should_cost_per_m"] - round(expect["total_per_m"], 2)) < 0.006, str(tool)[:200])

    # ---------------------------------------------------------------- versions and Go back
    vs = c.get(f"/api/mill-cards/{key}/versions").json()
    off = c.post(f"/api/mill-cards/{key}/restore", json={"version_id": vs["earlier"][-1]["id"], "in_use_id": vs["in_use"]["id"]})
    check(f"{k} versions: the card added, then the weaving chip saved (one version, who and when); going back is refused while user "
          "roles are off", vs["count"] == 2 and vs["in_use"]["action"] == "chip saved" and vs["in_use"]["chip"] == "weaving"
          and vs["earlier"][-1]["action"] == "added" and off.status_code == 403, f"{vs['count']} {off.status_code}")
    back = mill_cards.restore(key, {"version_id": vs["earlier"][-1]["id"], "in_use_id": vs["in_use"]["id"]}, who="checks")
    on_a = cost(Supplier="Mill A")
    vs2 = c.get(f"/api/mill-cards/{key}/versions").json()
    check(f"{k} F8 (5): Go back to the card as added: Qlty-1 for Mill A is Rs {std_total} again; the going back is a version of its own",
          back["done"] and abs(on_a["total_per_m"] - std["total_per_m"]) < 0.005 and vs2["count"] == 3 and vs2["in_use"]["action"] == "gone back",
          f"{on_a['total_per_m']:.2f}")

    # ---------------------------------------------------------------- answer 28: a mill cost sheet of a mill with a card
    tpl = c.get("/api/costsheet/template")
    cs = pd.read_excel(io.BytesIO(tpl.content), sheet_name="Cost sheet").astype(object)
    cs.loc[0, "Mill"] = "Mill A"
    cs.loc[0, "Fabric code"] = "MC-CS-1"
    cs.loc[0, "Overhead %"] = 9.5
    cs.loc[0, "Weave"] = "Plain"          # a weave type Class_Defaults holds a row for
    buf = io.BytesIO()
    cs.to_excel(buf, index=False)
    rv_before = c.get("/api/table/Class_Defaults").json()
    c.post("/api/costsheet/upload", files={"file": ("mc.xlsx", io.BytesIO(buf.getvalue()))})
    view = c.get("/api/costsheet").json()
    mine = [x for x in view["drafts"] if (x.get("card") or {}).get("key") == key]
    row_cs = next((x for x in view["rows"] if x.get("code") == "MC-CS-1"), {})
    check(f"{k} answer 28: Mill A's cost sheet is set beside Mill A's card, and its drafts are the card's (no Standard draft from it)",
          bool(mine) and row_cs.get("rates_card") == "Mill A's card" and all(x["id"].startswith(f"card:{key}|") for x in mine)
          and not any("Mill A" in (x.get("mills") or []) and not x.get("card") and x["table"] != "Yarn_Rates" for x in view["drafts"]),
          str([(x["id"], x.get("proposed")) for x in mine])[:300])
    oh = next((x for x in mine if x["table"] == "Class_Defaults" and x["col"] == "Overhead"), None)
    if oh is not None:
        ap = c.post("/api/costsheet/apply", json={"ids": [oh["id"]], "expect": {oh["id"]: {"now": oh["now"], "proposed": oh["proposed"]}}})
        cv = c.get(f"/api/mill-cards/{key}", params={"chip": "wastage-overhead-margin"}).json()
        check(f"{k} answer 28: the draft applied goes into Mill A's card as a version (with the cost sheet as its source); Standard's "
              "Class_Defaults are untouched", ap.status_code == 200 and ap.json()["backup"] is None and cv["differ"] == 1
              and c.get("/api/table/Class_Defaults").json() == rv_before
              and c.get(f"/api/mill-cards/{key}/versions").json()["in_use"]["action"] == "cost sheet drafts", ap.text[:300])
    else:
        check(f"{k} answer 28: an Overhead draft for Mill A's card", False, str([x["id"] for x in mine]))
    c.post("/api/costsheet/remove", json={"upload": row_cs.get("upload")} if row_cs.get("upload") else {"ids": [row_cs.get("id")]})

    rm = c.post(f"/api/mill-cards/{key}/remove", json={})
    on_a = cost(Supplier="Mill A")
    check(f"{k} removing Mill A's card puts its costings back on Standard rates; the card stays in its versions",
          rm.status_code == 200 and on_a["rates_card"] == "Standard rates" and abs(on_a["total_per_m"] - std["total_per_m"]) < 0.005
          and c.get(f"/api/mill-cards/{key}/versions").json()["removed"], rm.text[:200])
    ready_costs(c, until=lambda d_: not any(r.get("rates_card") == "Mill A's card" for r in d_["rows"]))
    c.post("/api/list/remove", json={"ids": [r["id"] for r in ready_costs(c)["rows"] if r.get("code") in ("MC-A", "MC-B", "MC-N") and r.get("id")]})

    # ---------------------------------------------------------------- a mill whose name ends in "ss" (cold review: a key is not keyed again)
    ex_name = "Mill Express"
    c.post("/api/list/add", json=dict(ex, Supplier=ex_name, **{"Fabric code": "MC-X", "Quoted price (Rs/m)": 200}))
    ax = c.post("/api/mill-cards", json={"mill": ex_name})
    xk = ax.json().get("key") if ax.status_code == 200 else None
    xv = c.get(f"/api/mill-cards/{xk}")
    xs = c.post(f"/api/mill-cards/{xk}/chip/weaving", json={"tables": {"Weaving_Types": {"rows": [row]}}, "source": "made up", "in_use_id": (ax.json() or {}).get("version")})
    on_x = cost(Supplier=ex_name)
    sp_x = c.get("/api/supplier", params={"mill": ex_name})
    sp_k = c.get("/api/supplier", params={"mill": xk})
    mt_x = c.get("/api/meeting", params={"mill": ex_name})
    xvs = c.get(f"/api/mill-cards/{xk}/versions")
    check(f"{k} a mill named \"{ex_name}\" (its key ends in an s, which mills.mill_key would cut again): its card opens, saves, lists its "
          "versions and costs its quotes; its supplier page (by name or by the card's key) and meeting sheet are on its card",
          ax.status_code == 200 and xv.status_code == 200 and xs.status_code == 200 and xvs.status_code == 200 and xvs.json()["count"] == 2
          and on_x["rates_card"] == f"{ex_name}'s card" and abs(on_x["total_per_m"] - expect["total_per_m"]) < 0.005
          and sp_x.status_code == 200 and sp_x.json().get("rates_card") == f"{ex_name}'s card"
          and (sp_k.status_code != 200 or sp_k.json().get("rates_card") == f"{ex_name}'s card")
          and (mt_x.status_code != 200 or all(x.get("rates_card") == f"{ex_name}'s card" for x in (mt_x.json().get("rows") or []) if "rates_card" in x)),
          f"{ax.status_code} {xk} {xv.status_code} {xs.status_code} {xvs.status_code} {on_x.get('rates_card')} {sp_x.status_code} "
          f"{sp_x.json().get('rates_card') if sp_x.status_code == 200 else sp_x.text[:100]} {mt_x.status_code}")
    # a save built on a card read before another save is refused, whatever the request says (no lost update)
    stale = dict(mill_cards.cards())
    c.post(f"/api/mill-cards/{xk}/chip/weaving", json={"tables": {"Weaving_Types": {"rows": [dict(row, **{cost_table.YD_CHECKS: round(new + 0.01, 4)})]}}, "source": "made up"})
    real = mill_cards.cards
    mill_cards.cards = lambda: stale
    try:
        lost = c.post(f"/api/mill-cards/{xk}/chip/weaving", json={"tables": {"Weaving_Types": {"rows": [dict(row, **{cost_table.YD_CHECKS: round(new + 0.02, 4)})]}}, "source": "made up"})
        lost_rm = c.post(f"/api/mill-cards/{xk}/remove", json={})
    finally:
        mill_cards.cards = real
    check(f"{k} a save or a removal built on a card read before another save is refused (409), even with no version named",
          lost.status_code == 409 and lost_rm.status_code == 409, f"{lost.status_code} {lost_rm.status_code}")
    rmx = c.post(f"/api/mill-cards/{xk}/remove", json={})
    check(f"{k} \"{ex_name}\"'s card is removed by its key", rmx.status_code == 200, rmx.text[:200])
    by_key = c.post("/api/mill-cards", json={"mill": xk})
    check(f"{k} a card added by the supplier list's key (\"{xk}\") is that mill's, under the same key",
          by_key.status_code == 200 and by_key.json()["key"] == xk and by_key.json()["name"] == ex_name, by_key.text[:200])
    c.post(f"/api/mill-cards/{xk}/remove", json={})
    ready_costs(c, until=lambda d_: not any(r.get("rates_card") == f"{ex_name}'s card" for r in d_["rows"]))
    c.post("/api/list/remove", json={"ids": [r["id"] for r in ready_costs(c)["rows"] if r.get("code") == "MC-X" and r.get("id")]})

    # ---------------------------------------------------------------- cold review: with no card, a brain run asks the store for the cards
    # a few times (at most once a second), never once a purchase line
    from rules import brain
    calls = []
    real_v = mill_cards._version
    mill_cards._version = lambda: (calls.append(1), real_v())[1]
    looked, real_ck = [], mill_cards.card_key
    mill_cards.card_key = lambda *a, **kw: (looked.append(1), real_ck(*a, **kw))[1]
    mill_cards._state["at"] = 0.0          # the cards read afresh at the run's start
    try:
        end = time.time() + 300
        while brain.busy() and time.time() < end:       # the run after the card's removal first: this one alone, here
            time.sleep(0.2)
        v0, t0 = brain.version(), time.time()
        brain._run("mill cards check: a run with no card")      # a whole run, every code (no worker runs meanwhile: nothing moved)
        secs = time.time() - t0
    finally:
        mill_cards._version, mill_cards.card_key = real_v, real_ck
    n_lines = sum(len(v_) for v_ in brain.lines()[1].values())
    check(f"{k} a brain run with no card reads the cards' version a few times, not once a purchase line ({n_lines} lines)",
          not mill_cards.cards() and brain.version() != v0 and 1 <= len(calls) <= 5 + 3 * secs and not looked,
          f"{len(calls)} reads in {secs:.1f} s; a mill looked up {len(looked)} times")

    # ---------------------------------------------------------------- purchases: a card of a mill bought from
    po = [r for r in made_up.po_rows() if r["Purchasing Doc. Type"] == "BO"]
    pm = made_up.MILLS[3]
    pk = mills.mill_key(pm)
    from_mill = {r["Material"] for r in po if mills.mill_key(r["Name of Supplier"]) == pk}
    others = {r["Material"] for r in po if mills.mill_key(r["Name of Supplier"]) != pk}
    # the Calculator's page lists the uploads the checks above made (the day's rows typed one at a time): read again here
    before["calculator"] = _figures(c, ready_costs)[0]["calculator"]
    added = c.post("/api/mill-cards", json={"mill": pm})
    label = added.json().get("label")
    copied, _ = _figures(c, ready_costs, until=lambda d_: any(r.get("rates_card") == label for r in d_["rows"]))
    check(f"{k} a purchase mill's card copied from Standard changes no figure: Right cost, Home's money row, the Supplier list and the "
          "Calculator read as before", added.status_code == 200 and not _same(before, copied), str(_same(before, copied)))
    shr = c.get(f"/api/mill-cards/{pk}", params={"chip": "finishing"}).json()
    st = next(t for t in shr["chips"][0]["tables"] if t["table"] == "Settings")
    val = float(st["standard"][0][st["columns"].index("Value")]) if st.get("standard") else 0.045
    sh = c.post(f"/api/mill-cards/{pk}/chip/finishing", json={"tables": {"Settings": {"rows": [{"Setting": mill_cards.SHRINK, "Value": round(val + 0.03, 4)}]}},
                                                              "source": "the mill's finishing figures (made up)"})
    # GP, 12 Dec 2026: no finishing shrinkage on the warp. With PPI is Finished (the default) a card's Finishing shrinkage moves
    # nothing; "only that mill's codes move" is shown below with the card's Finishing rates instead
    from rules import common as _common
    ex_std = masters.cost(ex, _common.get_masters())["total_per_m"]
    ex_card = masters.cost(ex, mill_cards.masters_for_key(pk))["total_per_m"]
    ds = ready_costs(c)
    still = [r["code"] for r in ds["rows"] if r.get("source") == "Purchase orders" and _key(r) in before["rows"]
             and r.get("should") is not None and before["rows"][_key(r)][0] is not None and abs(r["should"] - before["rows"][_key(r)][0]) > 0.005]
    check(f"{k} Finishing shrinkage on {pm.split(None, 1)[-1]}'s card (answer 35) moves nothing while PPI is Finished (GP, 12 Dec 2026: no "
          "finishing shrinkage on the warp): Create cost on the card and every purchase's should-cost as before",
          sh.status_code == 200 and abs(ex_card - ex_std) < 1e-9 and not still, f"{sh.status_code} {ex_card} {ex_std} {still[:5]}")
    # the cold review (12 Dec 2026): with PPI is Greige the card's Finishing shrinkage still moves the weft (and the weaving picks), never the warp
    import pandas as _pd
    g_std = dict(_common.get_masters())
    sets = g_std["Settings"].copy()
    if (sets["Setting"] == masters.PPI_SETTING).any():
        sets.loc[sets["Setting"] == masters.PPI_SETTING, "Value"] = "Greige"
    else:
        sets = _pd.concat([sets, _pd.DataFrame([{"Setting": masters.PPI_SETTING, "Value": "Greige"}])], ignore_index=True)
    g_std["Settings"] = sets
    g0, g1 = masters.cost(ex, g_std), masters.cost(ex, mill_cards.masters_for_key(pk, g_std))
    check(f"{k} with PPI is Greige, the card's Finishing shrinkage (+3 points) still moves the weft: its kg up, the warp's the same, "
          "the should-cost up", g1["weft_kg"] > g0["weft_kg"] + 1e-6 and abs(g1["warp_kg"] - g0["warp_kg"]) < 1e-12
          and g1["total_per_m"] > g0["total_per_m"], f"weft {g0['weft_kg']:.5f} -> {g1['weft_kg']:.5f}, warp {g0['warp_kg']:.5f} -> {g1['warp_kg']:.5f}, "
          f"{g0['total_per_m']:.2f} -> {g1['total_per_m']:.2f}")
    fin = next(t for t in shr["chips"][0]["tables"] if t["table"] == "Finishing_Base")          # by GSM band (GP's cost table, 14 Dec 2026)
    fcols = [x for x in fin["figures"] if x in ("Without merc.", "With merc.")]
    frows = [dict({kc: r["standard"][fin["columns"].index(kc)] for kc in fin["keys"]},
                  **{x: round(float(r["standard"][fin["columns"].index(x)] or 0) + 5, 4) for x in fcols}) for r in fin["rows"]]
    sv = c.post(f"/api/mill-cards/{pk}/chip/finishing", json={"tables": {"Finishing_Base": {"rows": frows}},
                                                              "source": "the mill's finishing figures (made up)"})
    d1 = ready_costs(c, until=lambda d_: any(r.get("rates_card") == label and r.get("should") is not None
                                             and r["should"] != before["rows"].get(_key(r), (None,))[0] for r in d_["rows"]))
    d0 = {_key(r): r for r in d1["rows"]}
    po_rows = {r["code"]: r for r in d1["rows"] if r.get("source") == "Purchase orders" and r.get("should") is not None}
    was = {r["code"]: before["rows"][_key(r)][0] for r in d0.values() if r.get("source") == "Purchase orders" and _key(r) in before["rows"]}
    moved = {code for code, r in po_rows.items() if was.get(code) is not None and abs(r["should"] - was[code]) > 0.005}
    only = {code for code in po_rows if code in from_mill and code not in others}
    mixed = {code for code in po_rows if code in from_mill and code in others}
    check(f"{k} Finishing rates on {pm.split(None, 1)[-1]}'s card (answer 35's chip; GP, 12 Dec 2026: no finishing shrinkage on the "
          "warp): only codes bought from that mill move (up: Rs 5 a kg more finishing); every code never bought from it keeps its "
          "should-cost to the paisa",
          sv.status_code == 200 and moved and moved <= from_mill and all(po_rows[x]["should"] > was[x] for x in moved)
          and all(abs(po_rows[x]["should"] - was[x]) <= 0.005 for x in po_rows if x not in from_mill),
          f"moved {len(moved)}, from the mill {len(from_mill & set(po_rows))}, outside {sorted(moved - from_mill)[:5]}")
    check(f"{k} a code bought only from that mill says its card; a code bought from it and another mill is costed per mill, its "
          "should-cost the metre-weighted one, with each mill's line (answer 26)",
          all(po_rows[x].get("rates_card") == label for x in only & moved)
          and all(len(po_rows[x].get("by_mill") or []) >= 2 and was[x] - 0.005 <= po_rows[x]["should"] for x in mixed & moved),
          str({x: (po_rows[x].get("rates_card"), po_rows[x].get("by_mill")) for x in list(mixed & moved)[:2]})[:400])
    if moved:
        code = sorted(moved)[0]
        code = sorted(mixed & moved)[0] if mixed & moved else code
        fp = c.get("/api/purchases/history", params={"code": code})
        check(f"{k} the fabric page gives each mill's should-cost line where the code was bought from mills on different rates",
              fp.status_code == 200 and (code not in mixed or len(fp.json().get("should_by_mill") or []) >= 2), fp.text[:300])
    rm = c.post(f"/api/mill-cards/{pk}/remove", json={})
    after, _ = _figures(c, ready_costs, until=lambda d_: not any(r.get("rates_card") == label for r in d_["rows"]))
    check(f"{k} the purchase mill's card removed: every page's figures are as before the cards (Right cost, Home, Suppliers, Calculator)",
          rm.status_code == 200 and not _same(before, after), str(_same(before, after)))

    # ---------------------------------------------------------------- M9: a card saved on the old tables moves onto the cost table once
    import data_mill_cards as dmc
    import store
    old_key = mills.mill_key("Mill Old Tables (made up)")
    k_ = lambda *v: json.dumps(list(v))          # noqa: E731
    fig = lambda **v: {"values": v, "basis": "made up"}          # noqa: E731
    old = {"Weaving_Rates": {k_("Plain", "Any"): fig(**{"Rs per pick": 0.2})},
           "Yarn_Dyeing": {k_("Bleaching"): fig(**{"Rs per kg yarn": 70})},
           "Dobby_Charges": {k_("Top beam", "Yes"): fig(**{"Rs per metre": 11})}}
    with store.get().tx(write=dmc.KIND) as tc:
        dmc.add(tc, old_key, "Mill Old Tables (made up)", old, False, "chip saved", "weaving", "made up", mill_cards._rates_version(tc), "check", mill_cards._now())
    with mill_cards._lock:
        mill_cards._state["key"] = None
    mill_cards._memo.clear()
    c.get("/api/mill-cards")
    # a read of the cards never moves one (the cold review of 14 Dec 2026): the move is the one-time step at start
    before_move = next((x for x in mill_cards.cost_table_moves()["cards"] if x["key"] == old_key), None)
    check(f"{k} M9: reading the cards moves nothing; the read-only listing says, before the move, what it will drop and carry",
          c.get(f"/api/mill-cards/{old_key}/versions").json()["count"] == 1 and before_move is not None and before_move["status"] == "to move"
          and [d["table"] for d in before_move["dropped"]] == ["Weaving_Rates"] and len(before_move["carried"]) == 2,
          str(before_move)[:400])
    with store.get().tx(write=dmc.KIND) as tc:          # the step as on a database that has not had it yet
        tc.run("DELETE FROM schema_migration WHERE name = %s", (mill_cards.MOVE_STEP,))
    first, second = mill_cards.run_once(), mill_cards.run_once()
    vs_old = c.get(f"/api/mill-cards/{old_key}/versions").json()
    listing = next((x for x in mill_cards.cost_table_moves()["cards"] if x["key"] == old_key), None)
    now_figs = c.get(f"/api/mill-cards/{old_key}").json()
    check(f"{k} M9: a card on the old tables is moved once, as one version: the renamed shade and top beam carried, the weaving "
          "figure dropped and named in the version's reason and in the read-only listing (mill_cards.cost_table_moves)",
          vs_old["in_use"]["action"] == mill_cards.MOVE_ACTION and "Weaving_Rates" in vs_old["in_use"]["reason"] and vs_old["count"] == 2
          and listing is not None and listing["status"] == "moved" and [d["table"] for d in listing["dropped"]] == ["Weaving_Rates"]
          and len(listing["carried"]) == 2 and now_figs["differ"] == 2 and "Mill Old Tables" in mill_cards.cost_table_moves_text(),
          str([vs_old.get("in_use"), listing, now_figs.get("differ")])[:600])
    with mill_cards._lock:
        mill_cards._state["key"] = None
    c.get("/api/mill-cards")
    check(f"{k} M9: the migration run twice writes one card version only (the second run, and a read, move nothing)",
          "Mill Old Tables (made up)" in (first or []) and second == [] and c.get(f"/api/mill-cards/{old_key}/versions").json()["count"] == 2,
          str([first, second]))
    c.post(f"/api/mill-cards/{old_key}/remove", json={})

    # ---------------------------------------------------------------- F4: Standard rates' default freight
    fr = c.get("/api/freight-rates").json()
    empty = fr["default"]["rate"] is None
    none_lane = freight.rate_for("9999999    NO LANE MILL", "", "2026-06-01")
    bad = c.post("/api/freight-rates/default", json={"rs_per_kg": -1})
    ok = c.post("/api/freight-rates/default", json={"rs_per_kg": 4.5, "valid_from": "2026-01-01", "note": "made up"})
    hit = freight.rate_for("9999999    NO LANE MILL", "F006", "2026-06-01")
    fr2 = c.get("/api/freight-rates").json()
    check(f"{k} F4: Standard's default Rs per kg starts empty (freight as before), is refused below zero, holds from its date with "
          "its history, and applies to a line whose lane has no rate", empty and none_lane is None and bad.status_code == 400
          and ok.status_code == 200 and fr2["default"]["rate"] == 4.5 and len(fr2["default"]["history"]) == 1
          and hit is not None and float(hit["rs_per_kg"]) == 4.5 and hit["how"] == freight.DEFAULT_HOW, str(fr2["default"])[:200])
