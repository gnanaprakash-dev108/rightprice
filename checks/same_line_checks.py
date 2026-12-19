"""Saving a Right cost line from New cost updates that same line (GP, 16 Dec 2026, "Stage 1"; rules/fabric_list.py
_list_update, rules/brain.py quote_costings): on the made-up purchases stage 2 loads, a line copied from a purchase's
choices (a code the brain holds) is opened in New cost, its EPI changed and saved. It keeps its Id, owner, upload, status
and remarks; its Log tab names the change ("EPI 162 → 150", who and when); the list, the fabric page and the toast show
the figure New cost gave, and no other line's figure moves (Qlty-1 the same). Delete forever takes its Log entries too.
Called by check_server.py's part "same_line" with one line."""


def run(c, check, ready_costs):
    import masters
    from foundation import audit
    from rules import delete_forever, fabric_list
    k = "Same line:"
    qlty1 = round(c.post("/api/cost", json=masters.EXAMPLE_ROW).json()["total_per_m"], 2)
    d = ready_costs(c)
    po = [r for r in d["rows"] if r["source"] == "Purchase orders" and r.get("should") is not None and not r.get("route_note")
          and r.get("choices") and r["choices"].get("EPI")]
    check(f"{k} the made-up purchases give a code the brain holds a should-cost of", bool(po), str(len(po)))
    if not po:
        return
    p = po[0]
    sel = dict(p["choices"], **{"Quoted price (Rs/m)": round(p["should"] * 1.2, 2)})
    line = c.post("/api/list/add", json=sel).json()["id"]
    key = f"Fabric list|{line}"
    d = ready_costs(c, until=lambda d_: any(r.get("id") == line for r in d_["rows"]))
    row = next(r for r in d["rows"] if r.get("id") == line)
    check(f"{k} a line on its purchase's own choices ({p['code']}) shows the purchase's should-cost (the brain's, as before)",
          row["costed_on"] == "brain" and abs(row["should"] - p["should"]) < 0.006, str((row["costed_on"], row["should"], p["should"])))
    c.post("/api/item-status", json={"changes": {key: {"status": "In negotiation", "remarks": "made-up remark"}}})
    others = {r["id"]: r["should"] for r in d["rows"] if r["source"] == "Fabric list" and r["id"] != line}
    n_lines = len(others) + 1

    # New cost: EPI changed and saved on the line (what cost.js saveLine posts: the choices and _id)
    epi = float(sel["EPI"])
    new = dict(sel, EPI=epi - 12)
    shown = round(c.post("/api/cost", json=new).json()["total_per_m"], 2)
    got = c.post("/api/list/add", json=dict(new, _id=line)).json()
    d2 = ready_costs(c, until=lambda d_: any(r.get("id") == line and float(r.get("epi") or 0) == epi - 12 for r in d_["rows"]))
    fl = [r for r in d2["rows"] if r["source"] == "Fabric list"]
    after = next((r for r in fl if r["id"] == line), None)
    check(f"{k} the save keeps the line's Id (no new line, none removed) and answers its should-cost before and after (the toast)",
          got.get("id") == line and got.get("updated") is True and after is not None and len(fl) == n_lines
          and abs(got["before"] - p["should"]) < 0.006 and abs(got["after"] - shown) < 0.006, str(got)[:300])
    check(f"{k} the list and the fabric page show the figure New cost gave (Rs {shown}), costed on the line's own EPI, upload and owner kept",
          after is not None and abs(after["should"] - shown) < 0.006 and after["costed_on"] == "today"
          and float((after.get("cost_choices") or {}).get("EPI") or 0) == epi - 12
          and after.get("upload_id") == row.get("upload_id") and after.get("owner_email") == row.get("owner_email"),
          str({x: (after or {}).get(x) for x in ("should", "costed_on", "upload_id", "owner_email")}) + f" vs {shown}")
    st = c.get("/api/item-status").json()["items"].get(key) or {}
    log = c.get("/api/item-status/log", params={"key": key}).json()["log"]
    words = f"EPI {epi:g} → {epi - 12:g}"
    check(f"{k} the line's status and remarks stay; its Log tab names the change ({words}) with when",
          st.get("status") == "In negotiation" and st.get("remarks") == "made-up remark"
          and any(e.get("change") == words and e.get("at") for e in log) and any(e.get("status") == "In negotiation" for e in log),
          str(st) + str(log)[:300])
    # GP, 18 Dec 2026: the Log as WFX's change log: each row says action, field, from, to; the save's should-cost was -> now;
    # the line's Created row (when it was added, how)
    ep = next((e for e in log if e.get("field") == "EPI"), {})
    sc = next((e for e in log if e.get("field") == fabric_list.SHOULD_FIELD), {})
    made = [e for e in log if e.get("action") == "Created"]
    check(f"{k} its Log rows say Changed EPI {epi:g} → {epi - 12:g}, the should-cost Rs {got['before']} → Rs {got['after']}, and one Created row (the oldest)",
          ep.get("action") == "Changed" and ep.get("from") == f"{epi:g}" and ep.get("to") == f"{epi - 12:g}" and ep.get("kind") == "inputs"
          and sc.get("kind") == "cost" and float(sc.get("from")) == got["before"] and float(sc.get("to")) == got["after"]
          and len(made) == 1 and made[0] is log[-1] and made[0].get("how") == "New cost" and "by_name" in made[0]
          and any(e.get("kind") == "status" and e.get("field") == "Status and Remarks" and e.get("to", "").startswith("In negotiation") for e in log),
          str(log)[:600])
    moved = {i: (v, next((r["should"] for r in fl if r["id"] == i), "gone")) for i, v in others.items()
             if next((r["should"] for r in fl if r["id"] == i), "gone") != v}
    check(f"{k} no other line's figure moves, and Qlty-1 is the same (Rs {qlty1})", not moved
          and round(c.post("/api/cost", json=masters.EXAMPLE_ROW).json()["total_per_m"], 2) == qlty1, str(moved)[:300])
    again = c.post("/api/list/add", json=dict(new, _id=line)).json()
    log2 = c.get("/api/item-status/log", params={"key": key}).json()["log"]
    check(f"{k} saved again with nothing changed: the same line, no new Log entry", again.get("id") == line
          and sum(1 for e in log2 if e.get("change")) == sum(1 for e in log if e.get("change")), str(again)[:200])

    # GP, 17 Dec 2026: a line added one at a time on other choices than its code's purchases (never saved again in New cost)
    # is costed on its own choices too; its cost lines add up to that figure; the refresh button moves no figure
    other = dict(sel, PPI=float(sel["PPI"]) - 8)
    own_fig = round(c.post("/api/cost", json=other).json()["total_per_m"], 2)
    line2 = c.post("/api/list/add", json=other).json()["id"]
    d3 = ready_costs(c, until=lambda d_: any(r.get("id") == line2 for r in d_["rows"]))
    r2 = next(r for r in d3["rows"] if r.get("id") == line2)
    check(f"{k} a line added one at a time on another PPI than its purchase shows its own figure (Rs {own_fig}), not the brain's",
          r2["costed_on"] == "today" and abs(r2["should"] - own_fig) < 0.006 and r2.get("own_line") is True,
          str({x: r2.get(x) for x in ("costed_on", "should", "own_line")}))
    cl = c.get("/api/costs/lines", params={"key": f"Fabric list|{line2}"}).json()
    total = sum(b["amount"] for b in cl.get("lines") or [])
    check(f"{k} that line's cost lines add up to its own figure", cl.get("lines") and abs(total - own_fig) < 0.01, str(cl)[:300])
    before = {r["id"]: r["should"] for r in d3["rows"] if r["source"] == "Fabric list"}
    rc = c.post("/api/costs/recalculate")
    d4 = ready_costs(c)
    after4 = {r["id"]: r["should"] for r in d4["rows"] if r["source"] == "Fabric list"}
    check(f"{k} the refresh button answers whether the figures are up to date and moves no figure",
          rc.status_code == 200 and set(rc.json()) == {"ready", "updating"} and after4 == before, f"{rc.status_code} {rc.text[:200]}")

    # GP, 19 Dec 2026 (own_figures.py): a figure typed in an element's panel and a cost added to an element, saved on the line:
    # kept on reopen, the line's figure is New cost's, the Log names each; out of range refused in words; the rate card unmoved
    import json
    import own_figures
    adds = json.dumps([{"e": "E3", "rs": 2.5, "note": "density stripes"}])
    typed = dict(new, **{"Own warp crimp (%)": 8, own_figures.ADDED: adds})
    tr = c.post("/api/cost", json=typed).json()
    t_fig = round(tr["total_per_m"], 2)
    t_lines = {ln["name"]: ln for b in tr["buckets"] for ln in b["lines"]}
    check(f"{k} New cost with a warp crimp typed (8%) and a cost added to E3: the remark, the E3 line and the panel's figures",
          any(r["text"].startswith("Typed for this fabric: warp crimp 8%") and r.get("element") == "E2" for r in tr["remarks"])
          and t_lines.get("E3 Unusual density: density stripes", {}).get("e") == ["E3"]
          and tr["own"]["Own warp crimp (%)"]["typed"] and tr["own"]["Own warp crimp (%)"]["used"] == 8.0
          and "E3" in tr["elements"], str(tr.get("own", {}).get("Own warp crimp (%)")))
    bad = c.post("/api/cost", json=dict(new, **{"Own warp crimp (%)": 45}))
    check(f"{k} a warp crimp of 45% is refused in words", bad.status_code == 400 and "from 0 to 30%" in bad.text, bad.text[:200])
    by = c.post("/api/cost", json=dict(new, **{"Warp yarn price override": 6000}))
    ok_y = c.post("/api/cost", json=dict(new, **{"Warp yarn price override": 410}))
    tag = c.post("/api/cost", json=dict(new, **{own_figures.ADDED: json.dumps([{"e": "E3", "rs": 1, "note": "<img src=x onerror=alert(1)>"}])}))
    many = c.post("/api/cost", json=dict(new, **{own_figures.ADDED: json.dumps([{"e": "E3", "rs": 1, "note": f"n{i}"} for i in range(21)])}))
    check(f"{k} refused in words: a warp yarn price override of Rs 6,000/kg (410 costs), a note with <>, 21 added costs",
          by.status_code == 400 and "from 1 to 5,000 Rs/kg" in by.text and ok_y.status_code == 200
          and tag.status_code == 400 and "cannot hold" in tag.text and many.status_code == 400 and "At most 20" in many.text,
          f"{by.status_code} {by.text[:120]} {ok_y.status_code} {tag.status_code} {tag.text[:120]} {many.status_code} {many.text[:120]}")
    sv = c.post("/api/list/add", json=dict(typed, _id=line)).json()
    d5 = ready_costs(c, until=lambda d_: any(r.get("id") == line and (r.get("choices") or {}).get(own_figures.ADDED) for r in d_["rows"]))
    r5 = next((r for r in d5["rows"] if r.get("id") == line), {})
    ch5 = r5.get("choices") or {}
    check(f"{k} saved on the same line: reopened, it keeps the typed figure and the added cost, and shows New cost's figure (Rs {t_fig})",
          sv.get("id") == line and float(ch5.get("Own warp crimp (%)") or 0) == 8 and json.loads(ch5.get(own_figures.ADDED) or "[]")[0]["note"] == "density stripes"
          and abs(r5.get("should", 0) - t_fig) < 0.006, str({x: r5.get(x) for x in ("should", "costed_on")}) + str(ch5)[:300])
    log3 = c.get("/api/item-status/log", params={"key": key}).json()["log"]
    cr = next((e for e in log3 if e.get("field") == "Own warp crimp (%)"), {})
    ad = next((e for e in log3 if e.get("field") == own_figures.ADDED), {})
    check(f"{k} its Log names each: Own warp crimp (%) (blank) → 8, Added costs (blank) → E3 density stripes Rs 2.5/m",
          cr.get("from") == "(blank)" and cr.get("to") == "8" and ad.get("from") == "(blank)" and ad.get("to") == "E3 density stripes Rs 2.5/m",
          str([e for e in log3 if e.get("kind") == "inputs"])[:500])
    check(f"{k} the rate card is not changed: Qlty-1 is still Rs {qlty1}",
          round(c.post("/api/cost", json=masters.EXAMPLE_ROW).json()["total_per_m"], 2) == qlty1)

    # Delete forever takes the line with its Log's entries
    delete_forever._lines([line, line2])
    left = audit.rows(limit=10, entity=fabric_list.LOG_ENTITY, entity_id=line)["rows"]
    check(f"{k} Delete forever takes the line's Log entries of choices changed", not left, str(left)[:200])
