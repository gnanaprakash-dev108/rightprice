"""check_server.py's part "home_money" (part Home money, 3 Dec 2026): Home's money row and "Negotiate first"
(rules/home_money.py, GET /api/home/money, the assistant's home_money_tiles). Run inside check_server.py's suite
(TAGS.unit("home_money")) on the made-up purchases stage 2 loads (checks/fixtures/made_up.py), through its TestClient `c`.

The properties hold over every Fab group and every mill: each figure on Home is the same figure the group pages, the
supplier pages, the Supplier list and Home's accuracy tile give, worked out by them, not again here."""
import json
import os
import time


def _rpc(c, tok):
    hd = {"Authorization": "Bearer " + tok, "Accept": "application/json, text/event-stream", "Content-Type": "application/json"}

    def call(tool_, **args):
        r = c.post("/mcp", headers=hd, json={"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": tool_, "arguments": args}}).json()
        return json.loads(r["result"]["content"][0]["text"])
    return call


def _ready(c, limit=180):
    end = time.time() + limit
    while time.time() < end:
        d = c.get("/api/home/money", params={"limit": 0}).json()
        if d.get("ready") and not d.get("updating"):
            return d
        time.sleep(1)
    return c.get("/api/home/money", params={"limit": 0}).json()


def run(c, check, server):
    from rules import access
    k = "Home money:"
    d = _ready(c)
    t = d["tiles"]
    check(f"{k} GET /api/home/money answers once the purchases are costed, with the four tiles, each with one line and the full "
          "words of how it is worked out, and the period (the last 12 months) and the costing basis",
          d["ready"] and set(t) == {"above", "codes", "paid", "lever"} and all(x.get("line") and len(x["how"]) > len(x["line"]) for x in t.values())
          and d["period"]["to"] == os.environ.get("RIGHTPRICE_TODAY", d["period"]["to"]) and d["basis"], str(list(t))[:200])
    check(f"{k} the made-up purchases give a non-trivial row: some firm rupees above the range, some codes, a gap and a 1% lever",
          t["above"]["rs"] > 0 and t["codes"]["n"] > 0 and t["codes"]["m"] >= t["codes"]["n"] and t["paid"]["gap"] is not None and t["lever"]["one_pct"] > 0,
          json.dumps({x: {y: v for y, v in t[x].items() if y not in ("how", "line")} for x in t})[:600])

    # ---------------------------------------------------------------- the rows: the supplier page's verdict, the group page's rupees
    po = {r["code"]: r for r in c.get("/api/costs", params={"source": "Purchase orders"}).json()["rows"]}
    firm_push = {code for code, r in po.items() if r["band"] == "Push" and (r.get("trust") or {}).get("level") == "firm"}
    unsure_push = {code for code, r in po.items() if r["band"] == "Push" and (r.get("trust") or {}).get("level") != "firm"}
    rows, unsure, inside, no_range = d["negotiate"], d["unsure"], d["inside"], d["no_range"]
    codes_ = lambda xs: {x["code"] for x in xs}
    check(f"{k} every firm Push code bought is in exactly one of: counted (Negotiate first), Push only on should-cost (inside what its group "
          "usually pays), or no group range yet; the unsure Push codes only apart; no other code anywhere",
          codes_(rows) | codes_(inside) | codes_(no_range) == firm_push and not (codes_(rows) & codes_(inside)) and not (codes_(rows) & codes_(no_range))
          and codes_(unsure) <= unsure_push and not (codes_(unsure) & firm_push),
          f"{sorted(firm_push ^ (codes_(rows) | codes_(inside) | codes_(no_range)))[:5]} {sorted(codes_(unsure) - unsure_push)[:5]}")
    check(f"{k} Negotiate first is sorted by rupees above the range, the largest first; the tile is their sum and counts their codes and purchases",
          [x["above_rs"] for x in rows] == sorted((x["above_rs"] for x in rows), reverse=True) and t["above"]["rs"] == round(sum(x["above_rs"] for x in rows))
          and t["above"]["codes"] == len(codes_(rows)) == t["codes"]["n"] and t["above"]["purchases"] == sum(x["purchases"] for x in rows)
          and t["above"]["unsure_rs"] == round(sum(x["above_rs"] for x in unsure)), str([x["above_rs"] for x in rows][:6]))

    # over every Fab group: its page's "priced well above the group" lines of the firm Push codes are exactly Home's, line for line
    groups = c.get("/api/groups").json()["groups"]
    pages = {g["code"]: c.get(f"/api/groups/{g['code']}").json() for g in groups}
    want, want_unsure, bad_should, bad_bar = {}, {}, [], []
    for gcode, g in pages.items():
        fab = {f["code"]: f for f in g.get("fabrics") or []}
        for a in g.get("above") or []:
            tgt = want if a["code"] in firm_push else want_unsure if a["code"] in unsure_push else None
            if tgt is not None:
                e = tgt.setdefault((a["code"], a["mill"]), {"rs": 0.0, "n": 0, "bars": set(), "group": gcode})
                e["rs"] += a["above_rs"]
                e["n"] += 1
                e["bars"].add(a["against"])
        for code in fab:
            r = po.get(code)
            if r and r["band"] == "Push" and r.get("should") is not None and fab[code]["should"] != r["should"]:
                bad_should.append((gcode, code, fab[code]["should"], r["should"]))
    got = {(x["code"], x["mill"]): x for x in rows}
    got_u = {(x["code"], x["mill"]): x for x in unsure}
    off = [kk for kk in set(want) | set(got) if kk not in want or kk not in got or abs(want[kk]["rs"] - got[kk]["above_rs"]) > 0.5
           or want[kk]["n"] != got[kk]["purchases"] or sorted(want[kk]["bars"]) != got[kk]["bars"] or want[kk]["group"] != got[kk]["fab_group"]]
    off_u = [kk for kk in set(want_unsure) | set(got_u) if kk not in want_unsure or kk not in got_u or abs(want_unsure[kk]["rs"] - got_u[kk]["above_rs"]) > 0.5]
    check(f"{k} (properties, every one of the {len(pages)} Fab groups) each Negotiate first row is its group page's \"priced well above the group\" "
          "purchases of that code and mill: the same purchases, the same bar (\"against\") and the same rupees; none of the group pages' firm Push "
          "lines is missing from Home; the unsure ones likewise apart",
          len(pages) > 5 and not off and not off_u and want, f"{sorted(off)[:4]} {sorted(off_u)[:4]}")
    check(f"{k} (properties) the tile's rupees are the sum, over every group page, of its well-above purchases of the firm Push codes",
          abs(t["above"]["rs"] - sum(e["rs"] for e in want.values())) <= 1, f"{t['above']['rs']} {sum(e['rs'] for e in want.values())}")
    check(f"{k} (properties) a code's should-cost is the same on Right cost's row (the supplier page) and its group page, for every Push code",
          not bad_should, str(bad_should[:4]))
    for x in rows:          # the bar is the classifier's: the group's usual top, or the code's own should-cost + freight (the row's)
        g = pages[x["fab_group"]]
        top = g["range"].get("upper")
        if not (x["bar"] >= x["delivered"] - 0.005 and (top is None or x["bar"] >= top - 0.005)
                and (abs(x["bar"] - top) < 0.005 if x["bar_is"] == "range" else abs(x["bar"] - x["delivered"]) < 0.005 if x["bar_is"] == "own" else True)
                and x["paid"] > x["bar"]):
            bad_bar.append((x["code"], x["mill"], x["bar"], x["bar_is"], top, x["delivered"], x["paid"]))
    check(f"{k} (properties) every row's bar is the higher of its group's usual top and its own should-cost plus freight (Right cost's "
          "delivered figure), it says which, and the price paid on those purchases is above it", not bad_bar, str(bad_bar[:3]))
    bad_bar = []
    for x in inside:
        g = pages.get(x["fab_group"]) or {}
        mine = [a for a in g.get("above") or [] if a["code"] == x["code"]]
        if mine or not (g.get("range") or {}).get("enough"):
            bad_bar.append(("inside", x["code"]))
    check(f"{k} (properties) a Push code listed as \"inside what its group usually pays\" has a group range and no purchase priced well above its group",
          not bad_bar, str(bad_bar[:3]))

    # ---------------------------------------------------------------- the supplier pages and the Supplier list, every mill
    sups = c.get("/api/suppliers").json()["suppliers"]
    by_key = {s["key"]: s for s in sups}
    pages_s = {s["key"]: c.get("/api/supplier", params={"mill": s["key"]}).json() for s in sups if s["bought"]}
    bad_v = []
    for x in rows + unsure + inside + no_range:
        sp = pages_s.get(x["code_mill_key"]) or {}
        r = next((r for r in (sp.get("bought") or {}).get("rows") or [] if r["code"] == x["code"]), None)
        if r is None or r["band"] != x["band"] or r["gap"] != x["gap"] or r["gap_pct"] != x["gap_pct"] or r["price"] != x["price"] \
                or (r["trust"] or {}).get("level") != ("firm" if x["firm"] else "unsure") \
                or round(r["above_range"] or r["above_range_unsure"] or 0) != x["above_range_vs_should"]:
            bad_v.append((x["code"], x["code_mill_key"], r and (r["band"], r["gap"], r["gap_pct"], r["above_range"]), (x["band"], x["gap"], x["gap_pct"], x["above_range_vs_should"])))
    check(f"{k} (properties, every mill's supplier page) each code's verdict, trust, price paid, gap and gap % on Home are its supplier page's",
          not bad_v and len(pages_s) > 3, str(bad_v[:3]))
    bad_m = [(m["key"], m["gap"], by_key.get(m["key"], {}).get("gap")) for m in d["mills"]
             if any(m[f] != by_key.get(m["key"], {}).get(f) for f in ("paid", "should", "gap", "gap_unsure", "metres", "metres_all", "paid_all"))
             or m["above_range_vs_should"] != by_key[m["key"]]["bought_above_range"] or m["push"] != by_key[m["key"]]["bought_push"]]
    check(f"{k} (properties, every mill) the list behind \"Paid against should-cost\" is the Supplier list's own line for each mill (paid, should-cost, "
          "gap, metres, its firm Push and rupees above the range against should-cost); every mill bought from is there",
          not bad_m and {m["key"] for m in d["mills"]} == {s["key"] for s in sups if s["bought"]}, str(bad_m[:3]))
    check(f"{k} the supplier pages' own figure against should-cost alone (summed over the Supplier list, each mill's rounded to the rupee) is said beside the tile",
          abs(t["above"]["vs_should_rs"] - sum(s["bought_above_range"] for s in sups)) <= len(sups) and t["above"]["vs_should_codes"] == len(firm_push),
          f"{t['above']['vs_should_rs']} {sum(s['bought_above_range'] for s in sups)}")

    # ---------------------------------------------------------------- tiles 2, 3 and 4
    ins = c.get("/api/insights").json()
    check(f"{k} \"n of m codes\": m is the accuracy tile's fabrics costed and bought (one row each in Right cost)",
          ins["accuracy"] and t["codes"]["m"] == ins["accuracy"]["costed"], f"{t['codes']['m']} {ins['accuracy']}")
    from rules import rightcost
    # a blend on rates not confirmed yet is in no sum of should-costs (rightcost.blend_unsure; the Supplier list leaves it out too)
    costed = [r for r in po.values() if r.get("should") is not None and r.get("price") is not None and r.get("metres")
              and not rightcost.blend_unsure(r)]
    paid_v = sum(r["price"] * r["metres"] for r in costed)
    should_v = sum((r["should"] + (r.get("freight") or 0.0)) * r["metres"] for r in costed)
    met = sum(r["metres"] for r in costed)
    check(f"{k} \"Paid against should-cost\" is the metres-weighted paid over should-cost plus freight, less one, over the codes with a reliable "
          "should-cost (a code whose data conflict has no should-cost, or a blend on rates not confirmed yet, is not in it)",
          t["paid"]["gap"] == round((round(paid_v / met, 2) / round(should_v / met, 2) - 1) * 100, 1) and t["paid"]["metres"] == round(met)
          and not any(r["band"] == "Not reliable (data conflict)" for r in costed), f"{t['paid']} {paid_v / should_v - 1:.4f}")
    allpo = [r for r in po.values() if r.get("price") is not None and r.get("metres")]
    rows_v = sum(r["price"] * r["metres"] for r in allpo)
    rows_m = sum(r["metres"] for r in allpo)
    lev = t["lever"]
    check(f"{k} \"Every 1%\": 1% of what was bought (price x metres, the last 12 months), the same value as Right cost's purchase rows (to the "
          "paisa a metre) and as the mills' lines added up; its base, metres, lines and period are said",
          lev["one_pct"] == round(lev["base"] / 100) and abs(lev["base"] - rows_v) <= rows_m * 0.005 + 1 and abs(lev["metres"] - rows_m) <= 1
          and abs(sum(m["value"] for m in d["bought_by_mill"]) - lev["base"]) <= len(d["bought_by_mill"]) and lev["from"] == d["period"]["from"]
          and lev["lines"] > 0 and lev["codes"] == len({r["code"] for r in allpo}), f"{lev} {rows_v:.0f} {rows_m:.0f}")
    from rules import brain, fab_groups
    _, by = brain.lines()
    win = fab_groups.default_period()
    pos = [x[0] for ls in by.values() for x in brain.window(ls, win)]
    zl = {o["po"] for ls in brain.zloi().values() for o in ls}
    check(f"{k} \"Every 1%\" rests on bulk lines only: every line in it is of the series 331 or M33, none a sample (321, M70), a return (930) or a ZLOI",
          pos and all(str(p).upper().startswith(("331", "M33")) for p in pos) and not (set(pos) & zl), str(sorted({str(p)[:3] for p in pos})))
    check(f"{k} the list behind \"Every 1%\" splits it by the mill written on each line, and the firm rupees above the range by the mill that charged them",
          abs(sum(m["above_range"] for m in d["bought_by_mill"]) - t["above"]["rs"]) <= len(d["bought_by_mill"])
          and [m["value"] for m in d["bought_by_mill"]] == sorted((m["value"] for m in d["bought_by_mill"]), reverse=True), "")
    cods = d["codes"]
    check(f"{k} the list behind \"n of m codes\" has one line a code, its mills' rupees together, the most first, and n lines",
          len(cods) == t["codes"]["n"] and len({x["code"] for x in cods}) == len(cods) and abs(sum(x["above_rs"] for x in cods) - sum(x["above_rs"] for x in rows)) < 0.5
          and [x["above_rs"] for x in cods] == sorted((x["above_rs"] for x in cods), reverse=True), str([(x["code"], x["above_range"]) for x in cods][:4]))

    # ---------------------------------------------------------------- the top 10, See all, a draft, the permission, the assistant
    top = c.get("/api/home/money").json()
    check(f"{k} by default Negotiate first sends the ten largest and the count of all (See all asks with limit=0); the tiles are the same either way",
          top["limit"] == 10 and top["negotiate"] == rows[:10] and top["negotiate_total"] == len(rows) and top["tiles"] == t, f"{len(top['negotiate'])} {top['negotiate_total']}")
    one = next((x for x in rows if x["draft"]), None)
    dr = c.post("/api/draft", json={"scope": {"type": "fabric", "key": one["key"]}, "writer": "A", "contact": "B"}) if one else None
    check(f"{k} \"Draft a message\" on the top row the mill most of it was bought from drafts with the existing feature (its words, its rules): "
          "to that mill, about that fabric; a row of another mill offers none",
          one is not None and dr.status_code == 200 and one["code"] in dr.json()["fabrics"] and dr.json()["mill_key"] == one["code_mill_key"]
          and all(x["draft"] == (x["mill_key"] == x["code_mill_key"]) for x in rows), dr.text[:300] if dr is not None else "no row to draft")
    check(f"{k} the address needs the Dashboard's permission, which reads it (access.PAGE_USES), and the key of a row opens its fabric page",
          access.ROUTES.get("GET /api/home/money") == "page:dashboard" and "GET /api/home/money" in access.PAGE_USES["page:dashboard"]
          and c.get("/api/costs", params={"key": rows[0]["key"]}).json()["rows"][0]["code"] == rows[0]["code"])
    tok = "h" * 40
    keep = os.environ.get("RIGHTPRICE_MCP_TOKEN")
    os.environ["RIGHTPRICE_MCP_TOKEN"] = tok
    try:
        call = _rpc(c, tok)
        a = call("home_money_tiles", limit=0)
        a10 = call("home_money_tiles")
    finally:
        if keep is None:
            os.environ.pop("RIGHTPRICE_MCP_TOKEN", None)
        else:
            os.environ["RIGHTPRICE_MCP_TOKEN"] = keep
    mirrors = getattr(server.mcp_server, "MIRRORS", {}) if server.mcp_server is not None else {}
    check(f"{k} the assistant's home_money_tiles (read only, mirroring GET /api/home/money) gives the page's figures exactly",
          a["tiles"] == t and a["negotiate"] == rows and len(a10["negotiate"]) == min(10, len(rows)) and mirrors.get("home_money_tiles") == "GET /api/home/money",
          str(a)[:200])
