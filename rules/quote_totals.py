"""Right cost's totals of quotes, one definition each (part P1, GP's decision of 4 Dec 2026: "figures a buyer can trust in a
meeting"). The tiles over Right cost, the Mills tab, Home's quote alerts, the Negotiation desk, the meeting sheets and the
assistant's tools all count from here, so the same figure is the same number on every screen.

- A current quote: each mill's latest quote of each fabric code (by numeric id, calculator.id_order), never an older quote
  (one replaced by a newer quote of the same mill and code, or a repeat of the same mill's order: rightcost.replaced, which
  marks it `replaced_by`). A row with no code counts on its own.
- Quoted: the current quotes with a price; fabrics: their codes.
- Above the range: a current quote whose verdict is Push, or Ask break-up above the range (the price above the top of the
  range against should-cost + freight).
- Sure or unsure: calculator.sure (the tool's verdict firm, and no blend on rates not confirmed yet). Sure and unsure
  rupees are kept apart, never added.
- Two rupee totals, both on the metres quoted, each named for what it is against:
  - "above the top of the range": (quote - top of the range) x metres, on the quotes above the range (the money to
    negotiate: Home's and the meeting sheet's figure);
  - "above should-cost + freight": (quote - should-cost - freight) x metres, on the same quotes above the range (the gap
    on them; a quote inside its range is fair, and its gap is no money to ask back).
A row whose should-cost is not to be relied on (a data conflict, a route note) has no gap and adds nothing. A blend costed on
rates not confirmed yet (rightcost.blend_unsure) is in no sum, sure or unsure (the rule of 3 Dec 2026; the cold review of
PR 68): counted apart as `blend_unsure`. Read only."""
ABOVE = ("Push", "Ask break-up, above range")
NOT_RELIABLE = "Not reliable (data conflict)"


def key(r):
    return f"Fabric list|{r['id']}"


def is_current(r):
    """A quote in the totals: not an older quote (rightcost.replaced)."""
    return not r.get("replaced_by")


def current(rows):
    """The current quotes of these Fabric list rows (the module's note), in their order."""
    return [r for r in rows if r.get("source", "Fabric list") == "Fabric list" and is_current(r)]


def sure(r):
    from rules import calculator
    return calculator.sure(r)


def above_range(r):
    """True for a quote above the top of its range against should-cost + freight (its verdict says so)."""
    return r.get("band") in ABOVE


def above_range_rs(r):
    """(quote - top of the range) x metres for a quote above the range with metres, else 0. The top is the brief's own
    (settle_up_to, on should-cost + freight), the ladder's aim before any cap."""
    top, p, m = r.get("top_of_range"), r.get("price"), r.get("metres")
    if not above_range(r) or top is None or p is None or not m or p <= top:
        return 0.0
    return (p - top) * m


def above_should_rs(r):
    """(quote - should-cost - freight) x metres when positive (Right cost's excess), else 0."""
    e = r.get("excess")
    return e if e and e > 0 else 0.0


# where a quote stands in the totals, in words: the list's filter "In the totals" (each tile opens its rows with it)
OLDER, NO_PRICE, ABOVE_SURE, ABOVE_UNSURE, INSIDE = ("Older quote (in no total)", "Current quote, no price or no should-cost",
                                                      "Above the range, sure", "Above the range, unsure", "Current quote, not above the range")
BLEND = "Blend on rates not confirmed yet (in no total)"
TILE = {"quoted": [ABOVE_SURE, ABOVE_UNSURE, INSIDE], "above": [ABOVE_SURE, ABOVE_UNSURE], "above_sure": [ABOVE_SURE],
        "above_unsure": [ABOVE_UNSURE], "older": [OLDER], "blend_unsure": [BLEND]}


def tally(r):
    """Where a Fabric list row stands in the totals (the words above), or None for a purchase's row."""
    if r.get("source", "Fabric list") != "Fabric list":
        return None
    if not is_current(r):
        return OLDER
    if r.get("price") is None or r.get("should") is None or r.get("gap") is None:
        return NO_PRICE
    from rules import rightcost
    if rightcost.blend_unsure(r):
        return BLEND
    if above_range(r):
        return ABOVE_SURE if sure(r) else ABOVE_UNSURE
    return INSIDE


def totals(rows):
    """The figures of these Fabric list rows (the module's note): {rows, older, quoted (current quotes with a price and a
    should-cost: costed, a blend on rates not confirmed left out), blend_unsure (those left out), fabrics (their codes), priced (with a price), above, above_sure, above_unsure (and above_sure_no_metres, above_unsure_no_metres: of those, the ones with no
    metres, in the count but Rs 0), rs_above_range_sure,
    rs_above_range_unsure, rs_above_should_sure, rs_above_should_unsure, tile (the "In the totals" words of each tile)}.
    Every count is a count of rows by tally(), so a tile's figure is the sum over the rows its filter lists."""
    rows = [r for r in rows if r.get("source", "Fabric list") == "Fabric list"]
    t = {}
    for r in rows:
        t.setdefault(tally(r), []).append(r)
    cur = [r for r in rows if is_current(r)]
    a_sure, a_unsure = t.get(ABOVE_SURE, []), t.get(ABOVE_UNSURE, [])
    costed = a_sure + a_unsure + t.get(INSIDE, [])
    return {"rows": len(rows), "older": len(t.get(OLDER, [])), "blend_unsure": len(t.get(BLEND, [])), "priced": sum(1 for r in cur if r.get("price") is not None),
            "quoted": len(costed), "fabrics": len({r.get("code") for r in costed}),
            "above": len(a_sure) + len(a_unsure), "above_sure": len(a_sure), "above_unsure": len(a_unsure),
            # of those, the quotes with no metres: counted, but Rs 0 in the rupees ("N quotes (M without metres, not in the Rs)")
            "above_sure_no_metres": sum(1 for r in a_sure if not r.get("metres")), "above_unsure_no_metres": sum(1 for r in a_unsure if not r.get("metres")),
            "rs_above_range_sure": round(sum(above_range_rs(r) for r in a_sure)),
            "rs_above_range_unsure": round(sum(above_range_rs(r) for r in a_unsure)),
            "rs_above_should_sure": round(sum(above_should_rs(r) for r in a_sure)),
            "rs_above_should_unsure": round(sum(above_should_rs(r) for r in a_unsure)),
            "tile": TILE}


def by_mill(rows):
    """totals() of each mill's rows: {mill key: totals}."""
    out = {}
    for r in rows:
        if r.get("source", "Fabric list") == "Fabric list":
            out.setdefault(r.get("mill") or "no mill", []).append(r)
    return {k: totals(v) for k, v in out.items()}


def view(viewer=None):
    """The totals of the quotes in Right cost now that the viewer sees (H6; None: viewer_now(): rightcost.costs_for)."""
    from rules import calculator, rightcost
    return totals(calculator._rows(rightcost.viewer_now() if viewer is None else viewer))


WORDS = {
    "quoted": "Current quotes: each mill's latest quote of each fabric code; an older quote (replaced by a newer one of the same mill "
              "and code) is in no total",
    "above": "Above the range: the quote is above the top of its range against should-cost + freight (verdict Push, or Ask "
             "break-up above the range)",
    "rs_above_range": "Rs above the top of the range: (quote - top of the range) x metres, on the quotes above the range",
    "rs_above_should": "Rs above should-cost + freight: (quote - should-cost - freight) x metres, on the same quotes above the range",
    "sure": "Sure and unsure rupees are kept apart, never added",
}
