"""Check the inputs of a Right cost line (GP, 16 Dec 2026, "Stage 2"; rules/check_inputs.py): on made-up lines only. A line
15% above its should-cost is marked to check first, one 5% above is not; a PPI changed and saved there is the same line,
its Log naming the change as made in Check the inputs; a close with a reason takes it out of "To check" and its Log says
why; a bad reason is refused; with roles on, a person who sees the line but does not own it (a Viewer, a Rates editor given
"See everyone's Right cost") sees it read only and may not close it, its owner and Admin may; Delete forever takes the
closes too. Called by check_server.py's part "check_inputs" with one line."""
import os

GP, ADM, BUYER, RATES, VIEW = ("gp@example.com", "ci.admin@example.com", "ci.buyer@example.com", "ci.rates@example.com",
                               "ci.viewer@example.com")
MILL = "MU Check Inputs Mill"            # made up


def h(email):
    return {"X-MS-CLIENT-PRINCIPAL-NAME": email}


def run(c, check, ready_costs):
    import masters
    from foundation import audit
    from rules import access, check_inputs, delete_forever
    k = "Check the inputs:"
    qlty1 = round(c.post("/api/cost", json=masters.EXAMPLE_ROW).json()["total_per_m"], 2)
    base = dict(masters.EXAMPLE_ROW, Supplier=MILL)
    ids = {}
    for name, f in (("hi", 1.15), ("near", 1.05)):
        ids[name] = c.post("/api/list/add", json=dict(base, **{"Fabric code": f"MU-CHK-{name}", "Quoted price (Rs/m)": round(qlty1 * f, 2)})).json()["id"]
    d = ready_costs(c, until=lambda d_: all(any(r.get("id") == i for r in d_["rows"]) for i in ids.values()))
    row = {n: next(r for r in d["rows"] if r.get("id") == i) for n, i in ids.items()}
    key = {n: f"Fabric list|{i}" for n, i in ids.items()}
    marks = c.get("/api/check-inputs").json()
    check(f"{k} a line 15% above should-cost is marked to check first, one 5% above is not (the list's Gap %, more than {check_inputs.MARK_PCT:g}% either way)",
          key["hi"] in marks["to_check"] and key["near"] not in marks["to_check"] and abs(row["hi"]["gap_pct"]) > 10 and abs(row["near"]["gap_pct"]) < 10,
          str({n: r["gap_pct"] for n, r in row.items()}))
    ln = c.get("/api/check-inputs/line", params={"key": key["hi"]}).json()
    check(f"{k} the line's panel: may change (roles off), not closed, no mill sheet figure for a line typed in, the reasons in GP's words",
          ln.get("may_change") is True and ln.get("closed") is None and ln.get("mill") == {} and ln.get("off_by_more") is True
          and ln.get("reasons") == ["Input corrected", "Mill is high", "Agreed"], str(ln)[:300])

    # PPI changed in the panel: recost, Save on the same line, Log entry
    sel = row["hi"]["choices"]
    ppi = float(sel["PPI"])
    new = round(c.post("/api/cost", json=dict(sel, PPI=ppi - 4)).json()["total_per_m"], 2)
    got = c.post("/api/list/add", json=dict(sel, PPI=ppi - 4, _id=ids["hi"], _via="Check the inputs")).json()
    d2 = ready_costs(c, until=lambda d_: any(r.get("id") == ids["hi"] and float(r.get("ppi") or 0) == ppi - 4 for r in d_["rows"]))
    after = next(r for r in d2["rows"] if r.get("id") == ids["hi"])
    log = c.get("/api/item-status/log", params={"key": key["hi"]}).json()["log"]
    words = f"PPI {ppi:g} → {ppi - 4:g}"
    check(f"{k} PPI changed there and saved: the same line, the new should-cost (Rs {new}), its Log names the change as made in Check the inputs",
          got.get("id") == ids["hi"] and got.get("updated") is True and abs(got["after"] - new) < 0.006 and abs(after["should"] - new) < 0.006
          and any(e.get("change") == words and e.get("how") == "Check the inputs" for e in log), str(got)[:200] + str(log)[:300])

    # Close with a reason
    bad = c.post("/api/check-inputs/close", json={"key": key["hi"], "reason": "Because"})
    shut = c.post("/api/check-inputs/close", json={"key": key["hi"], "reason": "Mill is high"})
    marks2 = c.get("/api/check-inputs").json()
    log2 = c.get("/api/item-status/log", params={"key": key["hi"]}).json()["log"]
    ln2 = c.get("/api/check-inputs/line", params={"key": key["hi"]}).json()
    check(f"{k} a reason not GP's is refused (400); Close with Mill is high: the line leaves To check, is closed with why, its Log says so",
          bad.status_code == 400 and shut.status_code == 200 and key["hi"] not in marks2["to_check"]
          and (marks2["closed"].get(key["hi"]) or {}).get("reason") == "Mill is high" and (ln2.get("closed") or {}).get("reason") == "Mill is high"
          and any(e.get("change") == "Inputs checked and closed: Mill is high" for e in log2), f"{bad.status_code} {shut.text[:200]}")
    opened = c.post("/api/check-inputs/close", json={"key": key["hi"], "reason": None}).json()
    check(f"{k} Open again puts it back in To check (it is still more than 10% off)", key["hi"] in opened["to_check"] or abs(after["gap_pct"]) <= 10,
          str(opened)[:200])

    # who may: roles on
    mark = access.assistant_as(None)
    os.environ["RIGHTPRICE_ADMINS"] = GP
    try:
        for email, name, role in ((ADM, "Cy Admin", "Admin"), (BUYER, "Cy Buyer", "Buyer"), (RATES, "Cy Rates", "Rates editor"), (VIEW, "Cy Viewer", "Viewer")):
            c.post("/api/users/add", json={"email": email, "name": name, "role": role}, headers=h(GP))
        tick = lambda on: c.post("/api/users/permissions", json={"changes": [{"role": r, "permission": "do:see_everyone", "allowed": on}
                                                                              for r in ("Viewer", "Rates editor")]}, headers=h(GP))
        tick(True)
        own = c.post("/api/list/add", json=dict(base, **{"Fabric code": "MU-CHK-own", "Quoted price (Rs/m)": round(qlty1 * 1.2, 2)}), headers=h(BUYER)).json()["id"]
        ok_ = ready_costs(c, until=lambda d_: any(r.get("id") == own for r in d_["rows"]), headers=h(ADM))
        kk = f"Fabric list|{own}"
        seen = {e: c.get("/api/check-inputs/line", params={"key": kk}, headers=h(e)) for e in (BUYER, RATES, VIEW, ADM)}
        may = {e: (r.json().get("may_change") if r.status_code == 200 else r.status_code) for e, r in seen.items()}
        check(f"{k} roles on: the owner (Buyer) and Admin may change the line; a Viewer and a Rates editor who see everyone's lines see it read only",
              may == {BUYER: True, RATES: False, VIEW: False, ADM: True}, str(may))
        tries = {e: c.post("/api/check-inputs/close", json={"key": kk, "reason": "Agreed"}, headers=h(e)).status_code for e in (VIEW, RATES)}
        mine = c.post("/api/check-inputs/close", json={"key": kk, "reason": "Agreed"}, headers=h(BUYER)).status_code
        adm = c.post("/api/check-inputs/close", json={"key": kk, "reason": None}, headers=h(ADM)).status_code
        check(f"{k} a Viewer and a Rates editor who do not own it may not close it (403); its owner and Admin may", tries == {VIEW: 403, RATES: 403}
              and mine == 200 and adm == 200, str((tries, mine, adm)))
        ids["own"] = own
        del ok_
    finally:
        tick(False)
        os.environ.pop("RIGHTPRICE_ADMINS", None)
        access.assistant_reset(mark)

    # Delete forever takes the closes with the lines; Qlty-1 the same
    delete_forever._lines(list(ids.values()))
    left = [r for i in ids.values() for r in audit.rows(limit=10, entity=check_inputs.ENTITY, entity_id=i)["rows"]]
    check(f"{k} Delete forever takes a line's closes too; Qlty-1 is the same (Rs {qlty1})", not left
          and round(c.post("/api/cost", json=masters.EXAMPLE_ROW).json()["total_per_m"], 2) == qlty1, str(left)[:200])
