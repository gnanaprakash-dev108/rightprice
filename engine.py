"""Woven fabric should-be cost engine (GP's costing method, CLAUDE.md section 12, 8 Dec 2026).

EPI and PPI are FINISHED-fabric counts. No finishing shrinkage on the warp (GP, 12 Dec 2026): the warp wastage holds
that loss, so dividing by (1 - shrinkage) again would count it twice:
  warp kg/m            = EPI x finished width x K / warp Ne x (1+warp crimp) x (1+warp wastage)
  weft kg/m            = PPI x reed space x K / weft Ne x (1+weft wastage)
  woven cloth          = yarn + yarn dyeing + sizing (warp kg) + weaving (PPI x Rs/pick)
  base                 = woven cloth + finishing and piece dyeing ((warp kg + weft kg) x Rs/kg)
Wastage in three stages (GP, 15 Dec 2026): the yarn wastage is in the kg above, x (1 + %);
  weaving wastage      = % x woven cloth (Class_Defaults' figures, once called process wastage)
  final process wastage = (woven cloth + weaving wastage + finishing and dyeing + print charge) x (1 / (1 - %) - 1)
                         (Dyeing 8%, Printing 10%, RFD and bleached 6%, none on yarn dyed: cost / (1 - %))
  overhead             = % x base   (setting "Overhead on" = Base + wastage: % x (base + both wastages))
  margin               = % x (base + both wastages + overhead + order size overhead)
Several yarns on a side (GP, 15 Dec 2026): warp_lines / weft_lines, each yarn its share of the ends (warp) or picks (weft),
its own count, rate, dyeing and (warp) sizing; each is its own cost line. The flat keys (warp_ne, warp_rate, warp_dye,
sizing_rate ...) are the lines' kg-weighted totals, so every reader of them keeps working; when a reader moves a flat key
(a what-if, a mill's figure), the lines move with it by the same rupees, so the lines always add up to the flat figure.
  price                = base + wastage + overhead + order size overhead + margin + extra
There is no shrinkage line. Finishing shrinkage is used only by the setting "PPI is" = Greige (the PPI typed is the
loom's): the weft kg and weaving are divided by (1 - shrinkage). The old weft method (weft_method 'Old') puts the weft crimp in place of the
weft wastage, as before.

The order size slab's overhead points are on the conversion lines only (base less the yarn lines; GP, 3 Dec 2026).
Mill rate card items sit on top of that price and are not marked up:
  price     = (price + print + corduroy pile cutting + top beam + flat weft dyeing + finish upcharge)
              + small-lot upcharge x conversion - volume discount
  conversion = that price less the yarn in it (warp and weft yarn lines, with wastage, overhead and margin on them): the
              small-lot upcharge is on conversion only (weaving, processing, finishing), never on yarn (GP, 3 Dec 2026)
All of them default to zero.

Everything here is plain numbers in, plain numbers out. Turning drop-down
choices into rates is done in masters.resolve().
"""

K_DEFAULT = 0.00059  # kg per end-metre for Ne 1, as in the V1 workbook
# changes whenever the arithmetic here changes, so the saved costings (rules/brain.py) are worked out again once; an internal
# key, not a version shown to anyone (GP, 8 Dec 2026: no method versions)
ARITHMETIC = "2026-12-15 yarn lines per side; wastage in three stages"
UPCHARGE_BUCKET = "Upcharges and quantity terms"


# Count systems a yarn count can be typed in. The first is the one the yarn master uses.
COUNT_SYSTEMS = ["English count (Ne)", "Metric count (Nm)", "Tex", "Denier", "Lea (linen)", "Worsted count (Nw)"]


def to_ne(count, system="Ne"):
    """Convert a count in another system to English cotton count (Ne).

    Ne is hanks of 840 yards per pound. Nm is km per kg; tex is grams per km; denier is grams per
    9 km; a linen lea is 300 yards and a worsted hank 560 yards, both per pound.
    """
    count = float(count)
    if count <= 0:
        raise ValueError("A yarn count must be above zero")
    name = str(system).strip().lower()
    if "nm" in name or name.startswith("metric"):
        return count / 1.6934
    if name.startswith("denier"):
        return 5315.0 / count
    if name.startswith("tex"):
        return 590.5 / count
    if name.startswith("lea"):
        return count * 300.0 / 840.0
    if name.startswith("worsted") or name == "nw":
        return count * 560.0 / 840.0
    return count


def _n(d, key, default=0.0):
    v = d.get(key, default)
    try:
        if v is None or v == "" or v != v:  # v != v catches NaN
            return float(default)
        return float(v)
    except (TypeError, ValueError):
        return float(default)


PPI_IS = ("Finished", "Greige")              # setting "PPI is": the first is the default (CLAUDE.md section 12)
OVERHEAD_ON = ("Base", "Base + wastage")     # setting "Overhead on": the first is the default
# the cost groups, in their order (there is no "Losses" group since 8 Dec 2026: the shrinkage is inside the warp kg)
BUCKETS = ["Yarn", "Yarn dyeing", "Sizing and weaving", "Dyeing and finishing", "Process wastage", "Overhead", "Margin",
           UPCHARGE_BUCKET]


def ppi_greige(v):
    """Setting "PPI is": True for Greige, False for Finished (blank: Finished). Anything else is refused."""
    t = str(v if v is not None else "").strip().lower()
    if t in ("", "nan", "finished"):
        return False
    if t == "greige":
        return True
    raise ValueError(f"Setting 'PPI is' must be Finished or Greige, not '{v}'")


def overhead_with_wastage(v):
    """Setting "Overhead on": True for 'Base + wastage', False for 'Base' (blank: Base). Anything else is refused."""
    t = " ".join(str(v if v is not None else "").replace("+", " + ").split()).lower()
    if t in ("", "nan", "base"):
        return False
    if t == "base + wastage":
        return True
    raise ValueError(f"Setting 'Overhead on' must be Base or Base + wastage, not '{v}'")


def woven_carry(inp):
    """How a rupee on a line of the woven cloth (yarn, yarn dyeing, sizing, weaving) reaches the cost before overhead: its
    weaving wastage, then the final process wastage on it, (1 + weaving wastage) / (1 - final process wastage) (GP, 15 Dec
    2026). With no final process wastage (yarn dyed, or a costing kept from before) it is 1 + weaving wastage, as before."""
    return (1 + _n(inp, "process_wastage")) / (1 - _n(inp, "final_wastage"))


def markup(inp):
    """How a rupee on a line of the woven cloth (yarn, yarn dyeing, sizing, weaving) reaches the price before margin: its
    wastages (woven_carry) and overhead on it: woven_carry + overhead (overhead on Base), or woven_carry x (1 + overhead)
    (overhead on Base + wastage). The order size slab's points are left out: they are on conversion lines only. One rule for
    every page that moves a yarn or weaving line (GP, 15 Dec 2026: finishing and dyeing take only the final process wastage)."""
    c, oh = woven_carry(inp), _n(inp, "overhead")
    return c * (1 + oh) if overhead_with_wastage(inp.get("overhead_on")) else c + oh


def finishing_markup(inp):
    """markup() for a line of finishing or piece dyeing (and the rest of the Dyeing and finishing group): no weaving wastage
    on it, only the final process wastage, 1 / (1 - %), then overhead as markup() puts it (GP, 15 Dec 2026)."""
    c, oh = 1 / (1 - _n(inp, "final_wastage")), _n(inp, "overhead")
    return c * (1 + oh) if overhead_with_wastage(inp.get("overhead_on")) else c + oh


def _g(v, places=4):
    """A number as the working shows it: up to `places` decimals, no trailing zeros, thousands with commas."""
    t = f"{v:,.{places}f}".rstrip("0").rstrip(".")
    return "0" if t in ("-0", "") else t


def _rs(v):
    """Rupees as the working shows them: two decimals."""
    return f"{v:,.2f}".replace("-0.00", "0.00")


def _pct(v):
    return _g(v * 100, 2) + "%"


def compute(inp):
    """Return the full cost build-up for one fabric.

    inp keys (all numeric): epi, ppi, width_in, reed_in, warp_ne, weft_ne,
    warp_rate, weft_rate, warp_dye, weft_dye, warp_crimp, warp_wastage,
    weft_wastage, weaving_rate, sizing_rate, finishing_rate, piece_dye_rate,
    extra_per_m, shrinkage, process_wastage, overhead, margin, k.
    Optional: weft_crimp + weft_method='Old' puts the weft crimp in place of the weft wastage.
    Optional settings: ppi_is ('Finished', the default, or 'Greige'), overhead_on ('Base', the default, or 'Base + wastage').
    Optional rate card items, all zero unless given: print_per_m, dobby_shaft_per_m,
    top_beam_per_m, weft_dye_per_m, finish_upcharge_per_m (Rs per metre),
    small_lot_pct (share of the conversion price), volume_discount_per_m (Rs per metre).
    Optional small_lot_oh: the order size slab's overhead points (a share), on the conversion lines only (GP, 3 Dec 2026).
    Optional 'labels': {same keys: text} naming the choice behind each of them.
    Optional 'sources': {input key: text} naming the table and row each constant came from (masters.resolve).
    """
    k = _n(inp, "k", K_DEFAULT)
    epi, ppi = _n(inp, "epi"), _n(inp, "ppi")
    width, reed = _n(inp, "width_in"), _n(inp, "reed_in")
    warp_ne, weft_ne = _n(inp, "warp_ne"), _n(inp, "weft_ne")
    if min(epi, ppi, width, reed, warp_ne, weft_ne) <= 0:
        raise ValueError("EPI, PPI, width, reed space and both counts must be above zero")

    wc, ww = _n(inp, "warp_crimp"), _n(inp, "warp_wastage")
    wfw, wfc = _n(inp, "weft_wastage"), _n(inp, "weft_crimp")
    old = str(inp.get("weft_method", "Corrected")).startswith("Old")
    weft_allow = wfc if old else wfw
    shrink, pw = _n(inp, "shrinkage"), _n(inp, "process_wastage")
    oh, margin = _n(inp, "overhead"), _n(inp, "margin")
    if shrink >= 1:
        raise ValueError("Shrinkage must be below 100%")
    greige_ppi = ppi_greige(inp.get("ppi_is"))
    oh_on_pw = overhead_with_wastage(inp.get("overhead_on"))
    keep = 1 - shrink                       # finished metres per greige metre

    # Yarn per finished metre. EPI and PPI are finished counts. The warp kg is not divided by (1 - shrinkage): its
    # wastage holds that loss (GP, 12 Dec 2026). The weft is, only when the PPI typed is the greige one (CLAUDE.md 12).
    ends = epi * width
    w_k = ends * k
    w_ne = w_k / warp_ne
    w_crimp = w_ne * (1 + wc)
    warp_kg = w_crimp * (1 + ww)
    picks = ppi * reed
    f_k = picks * k
    f_ne = f_k / weft_ne
    weft_kg_finished = f_ne * (1 + weft_allow)
    weft_kg = weft_kg_finished / keep if greige_ppi else weft_kg_finished
    greige_kg = warp_kg + weft_kg
    allow_name = "weft crimp" if old else "weft wastage"
    yarn_steps = {
        "warp": [
            {"step": "a", "label": "ends", "calc": f"{_g(epi)} x {_g(width)}", "result": ends},
            {"step": "b", "label": "x K", "calc": f"{_g(ends)} x {_g(k, 6)}", "result": w_k},
            {"step": "c", "label": "/ warp Ne", "calc": f"{_g(w_k, 6)} / {_g(warp_ne)}", "result": w_ne},
            {"step": "d", "label": "x (1 + warp crimp)", "calc": f"{_g(w_ne, 6)} x {_g(1 + wc)}", "result": w_crimp},
            {"step": "e", "label": "x (1 + warp wastage): kg per finished metre", "calc": f"{_g(w_crimp, 6)} x {_g(1 + ww)}",
             "result": warp_kg}],
        "weft": [
            {"step": "a", "label": "PPI x reed space", "calc": f"{_g(ppi)} x {_g(reed)}", "result": picks},
            {"step": "b", "label": "x K", "calc": f"{_g(picks)} x {_g(k, 6)}", "result": f_k},
            {"step": "c", "label": "/ weft Ne", "calc": f"{_g(f_k, 6)} / {_g(weft_ne)}", "result": f_ne},
            {"step": "d", "label": f"x (1 + {allow_name})", "calc": f"{_g(f_ne, 6)} x {_g(1 + weft_allow)}",
             "result": weft_kg_finished}]}
    if greige_ppi:
        yarn_steps["weft"].append({"step": "e", "label": "/ (1 - finishing shrinkage): the PPI is the greige one",
                                   "calc": f"{_g(weft_kg_finished, 6)} / {_g(keep)}", "result": weft_kg})

    warp_rate, weft_rate = _n(inp, "warp_rate"), _n(inp, "weft_rate")
    warp_dye, weft_dye = _n(inp, "warp_dye"), _n(inp, "weft_dye")
    weaving_rate, sizing_rate = _n(inp, "weaving_rate"), _n(inp, "sizing_rate")
    fin_rate, pd_rate = _n(inp, "finishing_rate"), _n(inp, "piece_dye_rate")
    extra = _n(inp, "extra_per_m")
    fp = _n(inp, "final_wastage")
    if not 0 <= fp < 1:
        raise ValueError("The final process wastage must be from 0 to below 100%")

    warp_yarn = warp_kg * warp_rate
    weft_yarn = weft_kg * weft_rate
    warp_dyeing = warp_kg * warp_dye
    weft_dyeing = weft_kg * weft_dye
    sizing = warp_kg * sizing_rate
    picks_paid = ppi / keep if greige_ppi else ppi
    weaving = picks_paid * weaving_rate
    finishing = greige_kg * fin_rate
    piece_dyeing = greige_kg * pd_rate
    # each yarn of a side its own line (GP, 15 Dec 2026); None: one yarn a side, the lines as they always were
    warp_split = _split(inp.get("warp_lines"), warp_kg, warp_ne, {"rate": warp_rate, "dye": warp_dye, "sizing": sizing_rate})
    weft_split = _split(inp.get("weft_lines"), weft_kg, weft_ne, {"rate": weft_rate, "dye": weft_dye})

    # Mill rate card items: rupees per metre on the price (the print charge is also inside the final process wastage's base)
    print_pm, shaft_pm = _n(inp, "print_per_m"), _n(inp, "dobby_shaft_per_m")
    beam_pm, weft_pm = _n(inp, "top_beam_per_m"), _n(inp, "weft_dye_per_m")
    finish_pm = _n(inp, "finish_upcharge_per_m")
    small_lot, discount = _n(inp, "small_lot_pct"), _n(inp, "volume_discount_per_m")

    woven = warp_yarn + weft_yarn + warp_dyeing + weft_dyeing + sizing + weaving
    base = woven + finishing + piece_dyeing
    yarn_lines = warp_yarn + weft_yarn
    # wastage in three stages (GP, 15 Dec 2026): the yarn's is in its kg; the weaving wastage on the woven cloth only; the final
    # process wastage cost / (1 - %) on everything before it, the print charge inside that base
    weave_w = woven * pw
    fp_on = woven + weave_w + finishing + piece_dyeing + print_pm
    final_w = fp_on * fp / (1 - fp)
    pw_cost = weave_w + final_w
    oh_on = base + pw_cost if oh_on_pw else base
    oh_cost = oh_on * oh
    # the order size slab's overhead points: on the conversion lines only (base less the yarn lines), never on yarn
    lot_oh = _n(inp, "small_lot_oh")
    conv_lines = base - yarn_lines
    lot_oh_cost = conv_lines * lot_oh
    margin_on = base + pw_cost + oh_cost + lot_oh_cost
    margin_cost = margin_on * margin
    marked_up = margin_on + margin_cost + extra

    before_quantity = marked_up + print_pm + shaft_pm + beam_pm + weft_pm + finish_pm
    # the small-lot upcharge is on conversion only, never on yarn (GP, 3 Dec 2026): the price less the yarn in it
    yarn_in_price = yarn_lines * markup(inp) * (1 + margin)
    conversion_price = before_quantity - yarn_in_price
    small_lot_cost = conversion_price * small_lot
    total = before_quantity + small_lot_cost - discount
    labels = inp.get("labels") or {}
    sources = inp.get("sources") or {}

    def label(key, default):
        return str(labels.get(key) or default)

    # Fabric weight: yarn that stays in the cloth (no wastage), per finished metre: the warp as it is, the weft on the
    # greige length when the PPI is the greige one (the same rule as the yarn).
    fab_warp = epi * width * k * (1 + wc) / warp_ne
    fab_weft = ppi * reed * k / weft_ne / (keep if greige_ppi else 1)
    finished_kg = fab_warp + fab_weft
    gsm = finished_kg * 1000 / (width * 0.0254)

    def line(name, basis, amount, calc):
        return {"name": name, "basis": basis, "amount": amount, "calc": calc}

    oh_words = f"{_rs(oh_on)} (base + wastage)" if oh_on_pw else f"base {_rs(oh_on)}"
    margin_words = "base + wastage + overhead" + (" + order size overhead" if lot_oh_cost else "")
    weave_calc = (f"{_g(ppi)} picks / {_g(keep)} = {_g(picks_paid)} picks x Rs {_g(weaving_rate)}/pick" if greige_ppi
                  else f"{_g(ppi)} picks x Rs {_g(weaving_rate)}/pick")
    g_calc = f"({_g(warp_kg)} + {_g(weft_kg)}) = {_g(greige_kg)} kg"

    def per_m(v):
        return f"Rs {_rs(v)}/m, not marked up"

    buckets = [
        {"name": "Yarn", "lines": _yarn_lines("Warp", warp_split, warp_kg, warp_rate, warp_yarn)
                                + _yarn_lines("Weft", weft_split, weft_kg, weft_rate, weft_yarn)},
        {"name": "Yarn dyeing", "lines": _dye_lines("Warp", warp_split, warp_kg, warp_dye, warp_dyeing, None)
                                       + _dye_lines("Weft", weft_split, weft_kg, weft_dye, weft_dyeing, labels.get("weft_dye"))},
        {"name": "Sizing and weaving", "lines": _sizing_lines(warp_split, warp_kg, sizing_rate, sizing) + [
            line("Weaving", f"{picks_paid:g} picks/inch x Rs {weaving_rate:.3f}/pick", weaving, weave_calc)]},
        {"name": "Dyeing and finishing", "lines": [
            line(label("piece_dye_name", "Piece dyeing"), f"{greige_kg:.4f} kg greige x Rs {pd_rate:,.0f}/kg",
                 piece_dyeing, f"{g_calc} x Rs {_g(pd_rate, 2)}/kg"),
            line("Finishing", f"{greige_kg:.4f} kg greige x Rs {fin_rate:,.0f}/kg", finishing, f"{g_calc} x Rs {_g(fin_rate, 2)}/kg"),
            line("Extra charge", "fixed Rs/m, not marked up", extra, f"Rs {_rs(extra)}/m, fixed, not marked up")]},
        # the group keeps its name; it holds the weaving wastage and the final process wastage (GP, 15 Dec 2026)
        {"name": "Process wastage", "lines": [
            line("Weaving wastage", f"{pw:.1%} of the woven cloth", weave_w,
                 f"{_pct(pw)} x {_rs(woven)}"),       # x the woven cloth (yarn, yarn dyeing, sizing, weaving: its ⓘ); kept short for the print
            line("Final process wastage", label("final_wastage", "None") + f", {fp:.1%}: cost / (1 - {_pct(fp)})", final_w,
                 f"{_rs(fp_on)} / (1 - {_pct(fp)}) - {_rs(fp_on)} (woven cloth with its wastage {_rs(woven + weave_w)}, dyeing and "
                 f"finishing {_rs(finishing + piece_dyeing)}" + (f", print {_rs(print_pm)}" if print_pm else "") + ")")]},
        {"name": "Overhead", "lines": [
            line("Mill overhead", f"{oh:.1%} of " + ("base + wastage" if oh_on_pw else "base"), oh_cost, f"{_pct(oh)} x {oh_words}"),
            line("Order size overhead", label("small_lot_oh", "None") + f", {lot_oh:.1%} of conversion (not yarn)", lot_oh_cost,
                 f"{_pct(lot_oh)} x conversion {_rs(conv_lines)} (base {_rs(base)} less yarn {_rs(yarn_lines)})")]},
        {"name": "Margin", "lines": [
            line("Mill margin", f"{margin:.1%} on " + margin_words, margin_cost, f"{_pct(margin)} x {_rs(margin_on)} ({margin_words})")]},
        {"name": UPCHARGE_BUCKET, "lines": [
            line("Print method", label("print_per_m", "Not selected") + ", Rs/m, not marked up", print_pm, per_m(print_pm)),
            # dobby_shaft_per_m carries the corduroy pile cutting since the cost table (14 Dec 2026): shafts are priced in weaving
            line("Corduroy pile cutting", label("dobby_shaft_per_m", "Not a corduroy") + ", Rs/m, not marked up", shaft_pm, per_m(shaft_pm)),
            line("Top beam", label("top_beam_per_m", "No") + ", Rs/m, not marked up", beam_pm, per_m(beam_pm)),
            line("Weft dyeing, flat charge", label("weft_dye_per_m", "None") + ", Rs/m, not marked up", weft_pm, per_m(weft_pm)),
            line("Finish upcharge", label("finish_upcharge_per_m", "None") + ", Rs/m, not marked up", finish_pm, per_m(finish_pm)),
            line("Small-lot upcharge", label("small_lot_pct", "Not applied") + f", {small_lot:.1%} of conversion (not yarn)",
                 small_lot_cost, f"{_pct(small_lot)} x conversion {_rs(conversion_price)} (price {_rs(before_quantity)} "
                                 f"less the yarn in it {_rs(yarn_in_price)})"),
            line("Volume discount", label("volume_discount_per_m", "Not applied") + ", Rs/m off the price",
                 -discount, f"Rs {_rs(discount)}/m off the price")]},
    ]
    for b in buckets:
        b["amount"] = sum(l["amount"] for l in b["lines"])
        b["pct"] = b["amount"] / total if total else 0.0

    def const(name, key, value, unit, default_source="Input"):
        return {"name": name, "value": value, "unit": unit, "source": str(sources.get(key) or default_source)}

    constants = [const("K (kg per m of Ne 1)", "k", k, ""),
                 const("Warp crimp", "warp_crimp", wc, "share"),
                 const("Warp wastage", "warp_wastage", ww, "share")]
    constants.append(const("Weft crimp (old weft method)", "weft_crimp", wfc, "share") if old
                     else const("Weft wastage", "weft_wastage", wfw, "share"))
    constants += [const("Weaving wastage", "process_wastage", pw, "share"),
                  const("Final process wastage", "final_wastage", fp, "share"),
                  const("Overhead", "overhead", oh, "share"),
                  const("Margin", "margin", margin, "share")]
    if lot_oh:
        constants.append(const("Order size overhead (on conversion)", "small_lot_oh", lot_oh, "share"))
    if greige_ppi:  # used only when PPI is Greige (GP, 12 Dec 2026: not on the warp)
        constants.append(const("Finishing shrinkage", "shrinkage", shrink, "share", "Settings (used only when PPI is Greige)"))
    constants += [const("PPI is", "ppi_is", PPI_IS[1] if greige_ppi else PPI_IS[0], "", "Settings"),
                  const("Overhead on", "overhead_on", OVERHEAD_ON[1] if oh_on_pw else OVERHEAD_ON[0], "", "Settings")]
    if "reed_space_factor" in sources:
        constants.append(const("Reed space factor", "reed_space_factor", reed / width, ""))

    return {
        "total_per_m": total,
        "per_kg": total / finished_kg if finished_kg else 0.0,
        "gsm": gsm,
        "finished_g_per_m": finished_kg * 1000,
        # warp_kg_finished equals warp_kg since 12 Dec 2026 (no finishing shrinkage on the warp); kept for older readers
        "warp_kg_finished": warp_kg, "weft_kg_finished": weft_kg_finished,
        "warp_kg": warp_kg, "weft_kg": weft_kg, "greige_kg": greige_kg,
        # subtotal is the base since the method of 8 Dec 2026 (no shrinkage on top of it any more); kept for older readers
        # process_wastage: both wastages (weaving and final process), as the "Process wastage" group (GP, 15 Dec 2026)
        "base": base, "subtotal": base, "woven": woven, "process_wastage": pw_cost, "weaving_wastage": weave_w, "final_wastage": final_w, "overhead": oh_cost, "order_size_overhead": lot_oh_cost,
        "margin": margin_cost, "marked_up": marked_up, "yarn_in_price": yarn_in_price,
        "yarn_steps": yarn_steps, "constants": constants,
        # each yarn of a side (GP, 15 Dec 2026): [{label, yarn, share, ne, kg, rate, dye, sizing (warp)}]; None for one yarn
        "warp_lines": warp_split, "weft_lines": weft_split,
        "buckets": buckets,
    }


def _split(lines, side_kg, side_ne, flat):
    """A side's yarn lines costed (GP, 15 Dec 2026): each line's kg (its share of the ends or picks / its count) and its rates.
    The flat figures win: a line's rate moves by the difference between the flat rate and the lines' kg-weighted one, and its
    count by the flat count's (a reader that moved a flat key: each line's Ne in the same proportion, so the Ne shown is the one
    costed), so the lines always add up to the side. A line's rate never goes below 0: a fall larger than a line's rate takes
    it to 0 and the rest of the fall is spread over the other lines, so the side's total stays the flat one. None for under
    two lines."""
    if not lines or len(lines) < 2:
        return None
    w = [_n(x, "share") / _n(x, "ne", 1.0) if _n(x, "ne") > 0 else 0.0 for x in lines]
    tot = sum(w)
    if tot <= 0:
        raise ValueError("Each yarn line needs a share and a count above zero")
    # the lines' own side count (shares over their counts, harmonic); a flat count moved since scales every line's Ne
    own_ne = 1.0 / tot                   # as masters.resolve sets the flat count from the lines
    scale = side_ne / own_ne if side_ne > 0 and own_ne > 0 else 1.0
    out = [{"label": str(x.get("label") or x.get("yarn") or f"Yarn {i + 1}"), "yarn": x.get("yarn"), "share": _n(x, "share"),
            "ne": _n(x, "ne") * scale, "kg": side_kg * wi / tot,
            **({"plies": int(x["plies"])} if x.get("plies") else {})} for i, (x, wi) in enumerate(zip(lines, w))]
    for key, value in flat.items():
        own = [_n(x, key) for x in lines]
        if value <= 0 or not side_kg:
            for o, v in zip(out, own):
                o[key] = value if value <= 0 else v       # a side at no cost: every line at the flat figure
            continue
        want = value * side_kg                           # the side's rupees the lines must add up to
        free = list(range(len(out)))
        while True:
            fixed = sum(out[j]["kg"] * own[j] for j in free)
            kg_free = sum(out[j]["kg"] for j in free)
            delta = (want - fixed) / kg_free if kg_free else 0.0
            below = [j for j in free if own[j] + delta < 0]
            if not below:
                break
            for j in below:
                out[j][key] = 0.0
            free = [j for j in free if j not in below]
        for j in free:
            out[j][key] = own[j] + delta
    return out


def _yarn_lines(side, split, kg, rate, amount):
    if split is None:
        return [{"name": f"{side} yarn", "basis": f"{kg:.4f} kg/m x Rs {rate:,.0f}/kg", "amount": amount,
                 "calc": f"{_g(kg)} kg x Rs {_g(rate, 2)}/kg"}]
    return [{"name": f"{side} yarn: {x['label']}", "basis": f"{x['kg']:.4f} kg/m x Rs {x['rate']:,.0f}/kg", "amount": x["kg"] * x["rate"],
             "calc": f"{_g(x['kg'])} kg x Rs {_g(x['rate'], 2)}/kg ({_g(x['share'] * 100, 2)}% of the {_of(side)}, Ne {_g(x['ne'], 2)})"}
            for x in split]


def _of(side):
    return "ends" if side == "Warp" else "picks"


def _dye_lines(side, split, kg, dye, amount, words):
    if split is None:
        return [{"name": f"{side} yarn dyeing", "basis": str(words or f"{kg:.4f} kg/m x Rs {dye:,.0f}/kg"), "amount": amount,
                 "calc": f"{_g(kg)} kg x Rs {_g(dye, 2)}/kg"}]
    return [{"name": f"{side} yarn dyeing: {x['label']}", "basis": str(words or f"{x['kg']:.4f} kg/m x Rs {x['dye']:,.0f}/kg"),
             "amount": x["kg"] * x["dye"], "calc": f"{_g(x['kg'])} kg x Rs {_g(x['dye'], 2)}/kg"} for x in split]


def _sizing_lines(split, kg, rate, amount):
    if split is None:
        return [{"name": "Sizing", "basis": f"{kg:.4f} kg warp x Rs {rate:,.0f}/kg", "amount": amount,
                 "calc": f"{_g(kg)} kg warp x Rs {_g(rate, 2)}/kg"}]
    return [{"name": f"Sizing: {x['label']}", "basis": f"{x['kg']:.4f} kg warp x Rs {x['sizing']:,.0f}/kg", "amount": x["kg"] * x["sizing"],
             "calc": f"{_g(x['kg'])} kg warp x Rs {_g(x['sizing'], 2)}/kg"} for x in split]
