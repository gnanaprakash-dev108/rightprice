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
    moved = {i: (v, next((r["should"] for r in fl if r["id"] == i), "gone")) for i, v in others.items()
             if next((r["should"] for r in fl if r["id"] == i), "gone") != v}
    check(f"{k} no other line's figure moves, and Qlty-1 is the same (Rs {qlty1})", not moved
          and round(c.post("/api/cost", json=masters.EXAMPLE_ROW).json()["total_per_m"], 2) == qlty1, str(moved)[:300])
    again = c.post("/api/list/add", json=dict(new, _id=line)).json()
    log2 = c.get("/api/item-status/log", params={"key": key}).json()["log"]
    check(f"{k} saved again with nothing changed: the same line, no new Log entry", again.get("id") == line
          and sum(1 for e in log2 if e.get("change")) == sum(1 for e in log if e.get("change")), str(again)[:200])

    # Delete forever takes the line with its Log's entries
    delete_forever._lines([line])
    left = audit.rows(limit=10, entity=fabric_list.LOG_ENTITY, entity_id=line)["rows"]
    check(f"{k} Delete forever takes the line's Log entries of choices changed", not left, str(left)[:200])
