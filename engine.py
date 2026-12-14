"""Woven fabric should-be cost engine (GP's costing method, CLAUDE.md section 12, 8 Dec 2026).

EPI and PPI are FINISHED-fabric counts. No finishing shrinkage on the warp (GP, 12 Dec 2026): the warp wastage holds
that loss, so dividing by (1 - shrinkage) again would count it twice:
  warp kg/m            = EPI x finished width x K / warp Ne x (1+warp crimp) x (1+warp wastage)
  weft kg/m            = PPI x reed space x K / weft Ne x (1+weft wastage)
  base                 = yarn + yarn dyeing + sizing (warp kg) + weaving (PPI x Rs/pick)
                         + finishing and piece dyeing ((warp kg + weft kg) x Rs/kg)
  process wastage      = % x base
  overhead             = % x base   (setting "Overhead on" = Base + wastage: % x (base + process wastage))
  margin               = % x (base + process wastage + overhead + order size overhead)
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
ARITHMETIC = "2026-12-14 cost table (same arithmetic; the rates and their rules moved)"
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


def markup(inp):
    """How a rupee on a cost line of the base reaches the price before margin: process wastage and overhead on it,
    1 + wastage + overhead (overhead on Base), or (1 + wastage) x (1 + overhead) (overhead on Base + wastage). The order size
    slab's points are left out: they are on conversion lines only. One rule for every page that moves a line."""
    pw, oh = _n(inp, "process_wastage"), _n(inp, "overhead")
    return (1 + pw) * (1 + oh) if overhead_with_wastage(inp.get("overhead_on")) else 1 + pw + oh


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

    warp_yarn = warp_kg * warp_rate
    weft_yarn = weft_kg * weft_rate
    warp_dyeing = warp_kg * warp_dye
    weft_dyeing = weft_kg * weft_dye
    sizing = warp_kg * sizing_rate
    picks_paid = ppi / keep if greige_ppi else ppi
    weaving = picks_paid * weaving_rate
    finishing = greige_kg * fin_rate
    piece_dyeing = greige_kg * pd_rate

    base = (warp_yarn + weft_yarn + warp_dyeing + weft_dyeing + sizing + weaving
            + finishing + piece_dyeing)
    yarn_lines = warp_yarn + weft_yarn
    pw_cost = base * pw
    oh_on = base + pw_cost if oh_on_pw else base
    oh_cost = oh_on * oh
    # the order size slab's overhead points: on the conversion lines only (base less the yarn lines), never on yarn
    lot_oh = _n(inp, "small_lot_oh")
    conv_lines = base - yarn_lines
    lot_oh_cost = conv_lines * lot_oh
    margin_on = base + pw_cost + oh_cost + lot_oh_cost
    margin_cost = margin_on * margin
    marked_up = margin_on + margin_cost + extra

    # Mill rate card items: rupees per metre on the price, then the quantity terms.
    print_pm, shaft_pm = _n(inp, "print_per_m"), _n(inp, "dobby_shaft_per_m")
    beam_pm, weft_pm = _n(inp, "top_beam_per_m"), _n(inp, "weft_dye_per_m")
    finish_pm = _n(inp, "finish_upcharge_per_m")
    small_lot, discount = _n(inp, "small_lot_pct"), _n(inp, "volume_discount_per_m")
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
        {"name": "Yarn", "lines": [
            line("Warp yarn", f"{warp_kg:.4f} kg/m x Rs {warp_rate:,.0f}/kg", warp_yarn, f"{_g(warp_kg)} kg x Rs {_g(warp_rate, 2)}/kg"),
            line("Weft yarn", f"{weft_kg:.4f} kg/m x Rs {weft_rate:,.0f}/kg", weft_yarn, f"{_g(weft_kg)} kg x Rs {_g(weft_rate, 2)}/kg")]},
        {"name": "Yarn dyeing", "lines": [
            line("Warp yarn dyeing", f"{warp_kg:.4f} kg/m x Rs {warp_dye:,.0f}/kg", warp_dyeing, f"{_g(warp_kg)} kg x Rs {_g(warp_dye, 2)}/kg"),
            line("Weft yarn dyeing", label("weft_dye", f"{weft_kg:.4f} kg/m x Rs {weft_dye:,.0f}/kg"), weft_dyeing,
                 f"{_g(weft_kg)} kg x Rs {_g(weft_dye, 2)}/kg")]},
        {"name": "Sizing and weaving", "lines": [
            line("Sizing", f"{warp_kg:.4f} kg warp x Rs {sizing_rate:,.0f}/kg", sizing, f"{_g(warp_kg)} kg warp x Rs {_g(sizing_rate, 2)}/kg"),
            line("Weaving", f"{picks_paid:g} picks/inch x Rs {weaving_rate:.3f}/pick", weaving, weave_calc)]},
        {"name": "Dyeing and finishing", "lines": [
            line(label("piece_dye_name", "Piece dyeing"), f"{greige_kg:.4f} kg greige x Rs {pd_rate:,.0f}/kg",
                 piece_dyeing, f"{g_calc} x Rs {_g(pd_rate, 2)}/kg"),
            line("Finishing", f"{greige_kg:.4f} kg greige x Rs {fin_rate:,.0f}/kg", finishing, f"{g_calc} x Rs {_g(fin_rate, 2)}/kg"),
            line("Extra charge", "fixed Rs/m, not marked up", extra, f"Rs {_rs(extra)}/m, fixed, not marked up")]},
        {"name": "Process wastage", "lines": [
            line("Process wastage", f"{pw:.1%} of base", pw_cost, f"{_pct(pw)} x base {_rs(base)}")]},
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
    constants += [const("Process wastage", "process_wastage", pw, "share"),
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
        "base": base, "subtotal": base, "process_wastage": pw_cost, "overhead": oh_cost, "order_size_overhead": lot_oh_cost,
        "margin": margin_cost, "marked_up": marked_up, "yarn_in_price": yarn_in_price,
        "yarn_steps": yarn_steps, "constants": constants,
        "buckets": buckets,
    }
