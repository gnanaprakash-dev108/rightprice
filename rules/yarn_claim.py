"""Part F2, iFactory's What-if steps 1-5, the mill's own cost break-up and the conversion price by construction (GP's
order of 3 Dec 2026: "adopt everything iFactory has"; the blueprint's costEngine.js whatIf, claimCheck, claimSummary,
indexLinked, conversionByConstruction, millBreakupGap). Pure arithmetic on the engine's own costing (engine.compute, through
masters.cost and the brain): no second costing path.

The line carry. A moved cost line reaches the price through process wastage only, when overhead and margin stay the same
in rupees (GP's rule: only the yarn moves; weaving, processing and margin stay fixed in rupees): carry = (base + process
wastage) / base = 1 + process wastage. Finishing shrinkage is not in the carry since GP's method of 8 Dec 2026 (CLAUDE.md
section 12): it is inside the warp kg, so a warp line (and the base built from it) already holds it, and the weft is not
divided by it at all (unless the setting says the PPI is the greige one, when the weft kg holds it too). Before, the
shrinkage was a "Losses" line on the whole base and the carry was 1 / (1 - shrinkage) x (1 + process wastage) (iFactory's
sample, 4% and 2%: 1.0625); now iFactory's 2% is 1.02. The wastage is the construction's (the rate master's, as the
costing used it), read off the costing.
"""


def carry(res):
    """The line carry of a yarn line of one costing (engine.compute's result): how a rupee of yarn reaches the cost before
    overhead, through its wastages. Since GP's three wastage stages (15 Dec 2026): (1 + weaving wastage) / (1 - final process
    wastage), engine.woven_carry of its inputs (1 + process wastage, as before, where there is no final process wastage). A
    costing kept without its inputs: (base + process wastage) / base, as before."""
    i = res.get("inputs")
    if i:
        import engine
        return engine.woven_carry(i)
    base = float(res.get("base") or 0.0)
    if base <= 0:
        return 1.0
    pw = res.get("process_wastage")
    if pw is None:          # a kept costing without the amount: its Process wastage group's lines
        pw = sum(l["amount"] for b in res["buckets"] if b["name"] == "Process wastage" for l in b["lines"])
    return (base + float(pw)) / base


def bucket(res, name):
    return sum(b["amount"] for b in res["buckets"] if b["name"] == name)


def justified(now, moved, keep=True):
    """Step 1: the rise a move justifies, Rs a metre. keep (the switch "Overhead and margin stay the same in rupees", on by
    default): the change of the cost lines (yarn and conversion: the costing's base) x the line carry; off: a full re-cost
    (overhead and margin scale with it)."""
    if keep:
        # each moved line with its own wastages (GP, 15 Dec 2026: the woven cloth's lines take the weaving and the final process
        # wastage, finishing and dyeing the final one only): the change of base + wastage, exactly
        if now.get("process_wastage") is not None and moved.get("process_wastage") is not None:
            return (float(moved["base"]) + float(moved["process_wastage"])) - (float(now["base"]) + float(now["process_wastage"]))
        return (float(moved["base"]) - float(now["base"])) * carry(now)
    return float(moved["total_per_m"]) - float(now["total_per_m"])


def full_factor(res):
    """How a rupee on the YARN lines reaches the price on a full re-cost: engine.markup (1 + process wastage + overhead, or
    (1 + wastage) x (1 + overhead) with overhead on base + wastage) x (1 + margin), costing.yarn_carry(keep=False): the order-size points and the small-lot upcharge are on conversion only,
    never on yarn (GP, 3 Dec 2026). A conversion move is costed again by the engine instead (whatif.moved_costing)."""
    from rules import costing
    return costing.yarn_carry(res["inputs"], keep=False)


def justified_delta(dyarn, res, keep=True):
    """The justified rise for a change of the YARN lines (dyarn, Rs a metre): x the line carry with the switch on, x the
    yarn's full factor with it off (a full re-cost of a yarn move)."""
    return float(dyarn) * (carry(res) if keep else full_factor(res))


def claim_check(quote, claim_pct, just, metres):
    """Step 2: a flat % claim on the mill's latest price, against the justified rise. claim = quote x %; extra = claim -
    justified; extra on the order = extra x metres (None without metres)."""
    if quote is None:
        return {"claim": None, "extra": None, "extra_on_order": None}
    claim = float(quote) * float(claim_pct) / 100
    extra = claim - just
    return {"claim": claim, "extra": extra, "extra_on_order": None if not metres else extra * float(metres)}


def claim_summary(rows):
    """The red line: the positive extras on the order added up, on n of N fabrics (rows with a claim)."""
    with_claim = [r for r in rows if r.get("extra") is not None]
    over = [r for r in with_claim if r["extra"] > 0]
    return {"total": sum(r["extra_on_order"] or 0.0 for r in over), "fabrics_over": len(over), "fabrics": len(with_claim)}


def index_linked(yarn, cry, should, base_index, index_now, band_pct, mode="beyond"):
    """Step 5: an index-linked price clause. move = now / base - 1. Inside the band (inclusive) nothing changes; beyond it
    the change = yarn Rs/m x move x carry, both ways: with mode "beyond" (GP's, the default) only the part beyond the band
    (no jump at the band's edge), or the whole move (iFactory's). Independent of the sliders and of the switch."""
    move = float(index_now) / float(base_index) - 1
    band = float(band_pct) / 100
    within = abs(move) <= band + 1e-9
    if within:
        part = 0.0
    elif mode == "beyond":
        part = move - band if move > 0 else move + band
    else:
        part = move
    change = float(yarn) * part * cry
    return {"move": move, "within": within, "direction": "none" if within else ("up" if move > 0 else "down"),
            "applied": part, "yarn": float(yarn), "change": change, "new_price": float(should) + change}


def conversion(quote_ex_mill, yarn, cry, should):
    """Mills: the conversion price a quote implies. Yarn in it = yarn Rs/m x carry; the mill's conversion = the quote
    ex-mill - yarn in it; the should-cost's = should-cost - yarn in it; against = mill / should - 1."""
    yarn_in = float(yarn) * cry
    conv = float(quote_ex_mill) - yarn_in
    sc_conv = float(should) - yarn_in
    return {"yarn_in": yarn_in, "conversion": conv, "should_conversion": sc_conv,
            "against": None if sc_conv <= 0 else conv / sc_conv - 1}


def breakup_lines(res):
    """The should-cost's cost lines (name, Rs/m) as the mill's break-up is typed against them: every line with an amount."""
    return [{"group": b["name"], "name": l["name"], "should": l["amount"]} for b in res["buckets"] for l in b["lines"]
            if abs(l["amount"]) > 1e-9]


def breakup_gap(lines, mill):
    """The gap per line (mill - should-cost) for the lines the mill gave; the totals over those lines only."""
    out = []
    for l in lines:
        v = (mill or {}).get(l["name"])
        try:
            given = v is not None and str(v).strip() != "" and float(v) == float(v)
        except (TypeError, ValueError):
            given = False
        out.append(dict(l, mill=float(v) if given else None, gap=float(v) - l["should"] if given else None))
    g = [x for x in out if x["mill"] is not None]
    return {"lines": out, "given": len(g), "mill_total": sum(x["mill"] for x in g) if g else None,
            "should_total": sum(x["should"] for x in g) if g else None, "gap_total": sum(x["gap"] for x in g) if g else None}
