/* Right cost > What-if tab (block FE-RightCost-WhatIf): iFactory's steps 1-5. Split from web/pages/rightcost-calc.js on
   7 Dec 2026, moved as it was; it uses web/pages/rightcost-shared.js (CALC, calcWhatifBody, calcSign, calcTile). */
"use strict";
const CALC_MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const calcDay = iso => { const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(iso || "")); return m ? `${Number(m[3])} ${CALC_MONTHS[Number(m[2]) - 1]} ${m[1]}` : String(iso || ""); };

// ------------------------------------------------------------------ the What-if tab: iFactory's steps 1-5 (GP's order of 3 Dec 2026)
/* Step 1 the move (yarn by a % or + Rs a kilo on every count, a count's new price, conversion by a %) with the switch
   "Overhead and margin stay the same in rupees" (on by default); step 2 the mill's flat % claim and the red line; step 3 the
   table over every fabric (Yarn kg/m, Justified rise), CSV and Excel; step 4 a rise asked on one fabric; step 5 an
   index-linked price clause on a reference index. Every figure is the server's (rules/whatif.py, on the engine's costing). */
function calcWhatif() {
  const w = CALC.whatif, res = w.res, rows = res ? res.rows : [];
  const step = (n, title, ...kids) => h("section", { class: "calc-step" }, h("h3", {}, h("span", { class: "calc-stepno", "aria-hidden": "true" }, String(n)), title), ...kids);
  const later = () => { clearTimeout(calcWhatif.t); calcWhatif.t = setTimeout(calcRunWhatif, 350); };
  const slider = (label, key, lo, hi) => {
    const out = h("b", {}, pc(w[key]));
    const s = h("input", { type: "range", min: String(lo), max: String(hi), step: "1", value: String(w[key]), "aria-label": label });
    s.addEventListener("input", () => { w[key] = Number(s.value); out.textContent = pc(w[key]); });
    s.addEventListener("change", () => calcRunWhatif());
    return h("label", { class: "calc-slider" }, h("span", {}, label, " ", out), s);
  };
  // step 1: the move
  const by = h("select", { "aria-label": "Move yarn by" }, h("option", { value: "pct" }, "a % on every count"), h("option", { value: "rs" }, "+ Rs a kilo on every count"));
  by.value = w.by;
  by.addEventListener("change", () => { w.by = by.value; render(); calcRunWhatif(); });
  const rsKg = h("input", { type: "number", step: "1", inputmode: "decimal", value: String(w.rsKg), "aria-label": "Rs a kilo on every count", style: "width:110px" });
  rsKg.addEventListener("change", () => { w.rsKg = Number(rsKg.value) || 0; calcRunWhatif(); });
  const counts = res && res.yarns && res.yarns.length ? h("details", { class: "calc-counts" }, h("summary", {}, "A new price for one count"),
    h("p", { class: "muted" }, "New yarn price by count (Rs/kg). Empty: it moves with the move above."),
    h("div", { class: "calc-row" }, res.yarns.filter(x => x.today).map(x => {
      const inp = h("input", { type: "number", step: "0.01", inputmode: "decimal", "aria-label": `New price of ${x.key} Rs/kg`, value: w.prices[x.key] || "",
        placeholder: n2(w.by === "rs" ? x.today + (w.rsKg || 0) : x.today * (1 + w.yarn / 100)), style: "width:110px" });
      inp.addEventListener("change", () => { if (inp.value === "") delete w.prices[x.key]; else w.prices[x.key] = Number(inp.value); calcRunWhatif(); });
      return h("label", { class: "calc-count" }, h("span", {}, x.key, h("small", { class: "muted" }, ` today Rs ${n2(x.today)}/kg`)), inp);
    }))) : null;
  const keep = h("input", { type: "checkbox", checked: w.keep, "aria-label": "Overhead and margin stay the same in rupees" });
  keep.addEventListener("change", () => { w.keep = keep.checked; calcRunWhatif(); });
  const s1 = step(1, "What changed in yarn prices?",
    h("p", { class: "muted" }, "Move all yarn by a % or by rupees a kilo, or type a count's new price. Leave conversion at 0 for a yarn price claim."),
    h("div", { class: "calc-row" }, h("label", { class: "calc-f" }, h("span", { class: "cl" }, "Move yarn by"), by),
      w.by === "rs" ? h("label", { class: "calc-f" }, h("span", { class: "cl" }, "Rs a kilo on every count"), rsKg) : null),
    h("div", { class: "calc-sliders" }, w.by === "rs" ? null : slider("Yarn rates", "yarn", -25, 40), slider("Conversion", "conv", -20, 30)), counts,
    h("label", { class: "calc-tick calc-keep" }, keep, h("span", {}, h("b", {}, "Overhead and margin stay the same in rupees"), " (recommended)",
      h("small", { class: "muted" }, "Only the yarn part of the price moves, with finishing shrinkage and process wastage. A mill's weaving, processing, overhead and margin do not cost more because yarn did. Off: a full re-cost, overhead and margin moving too."))),
    res && (res.not_moved || []).length ? h("p", { class: "muted calc-notmoved" }, "Not moved, no rate: " + res.not_moved.map(x => `${x.yarn} (${x.codes.join(", ")})`).join("; ")) : null);
  // step 2: the mill's claim
  const claim = h("input", { type: "number", step: "0.1", min: "0", max: "50", inputmode: "decimal", value: w.claim, placeholder: "e.g. 8", "aria-label": "The mill asks, per cent", style: "width:110px" });
  claim.addEventListener("change", () => { w.claim = claim.value; calcRunWhatif(); });
  const red = res && res.claim ? h("p", { class: "calc-claimline" + (res.claim.fabrics_over ? " red" : "") }, res.claim.line + (res.claim.fabrics_over ? " (at their order quantities)." : ".")) : null;
  const s2 = step(2, "What is the mill asking for? (optional)", h("label", { class: "calc-f", title: "A % of the mill's own quoted price, as it wrote it (iFactory's way); a price written a kilo is put a metre first" }, h("span", { class: "cl" }, "A flat % on its price"), claim),
    h("p", { class: "muted" }, "The table then shows how much of it the yarn change does not justify, a metre and on the order."), red);
  // step 3: the result for every fabric
  const hasClaim = !!(res && res.claim_pct);
  const dl = fmt => download("/api/calculator/download", Object.assign({ kind: "whatif", format: fmt }, calcWhatifBody(w)), fmt === "csv" ? "RightCost_what_if.csv" : "RightCost_what_if.xlsx")
    .then(() => toast(fmt === "csv" ? "CSV downloaded" : "Excel downloaded")).catch(e => toast(e.message, false));
  const still = rows.filter(r => r.gap_after !== null && r.gap_after > 0);
  const avg = rows.length ? rows.reduce((a, r) => a + r.change, 0) / rows.length : null;
  const tiles = res ? h("div", { class: "stiles calc-tiles" },
    calcTile("Fabrics tested", n0(rows.length), "costed rows with a should-cost (not-reliable rows left out)"),
    calcTile("Justified rise", avg === null ? "" : calcSign(avg) + "/m", "on average, " + (res.keep ? "overhead and margin the same in rupees" : "a full re-cost")),
    calcTile("Quotes still above after", `${n0(still.length)} of ${n0(rows.filter(r => r.quote !== null).length)}`, "against should-cost + freight after the move")) : null;
  const heads = ["Fabric code", "Mill", "Items group", "Yarn kg/m", "Now Rs/m", "New should-cost Rs/m", "Justified rise Rs/m", "Freight Rs/m", "Latest quote Rs/m", "Quote against after Rs/m", "%"]
    .concat(hasClaim ? [`Mill asks (${res.claim_pct}%) Rs/m`, "Extra asked Rs/m", "Extra on the order Rs"] : []);
  const cell = r => [r.yarn_kg.toFixed(4), n2(r.now), n2(r.after), h("span", { class: r.change > 0.004 ? "calc-up" : r.change < -0.004 ? "calc-down" : "" }, `${calcSign(r.change)}` + (r.justified_pct === null ? "" : ` (${pc(r.justified_pct)})`)),
    n2(r.freight), r.quote === null ? "" : n2(r.quote), r.gap_after === null ? "" : n2(r.gap_after), r.gap_after_pct === null ? "" : pc(r.gap_after_pct)]
    .concat(hasClaim ? [r.claim == null ? "" : n2(r.claim), r.extra == null ? "" : h("b", { class: r.extra > 0.004 ? "calc-up" : "" }, calcSign(r.extra)), r.extra_on_order == null ? "" : lakh(r.extra_on_order)] : []);
  const table = !res ? h("p", { class: "muted" }, w.busy ? "Working it out…" : "Move a slider: every costed row is worked out again.") : phone()
    ? h("div", { class: "crows" }, rows.map(r => h("div", { class: "calc-crow" }, h("div", {}, h("b", {}, r.code), " ", h("span", { class: "muted" }, r.supplier || "")),
        h("div", {}, `Should-cost Rs ${n2(r.now)} → Rs ${n2(r.after)} (justified ${calcSign(r.change)}) · yarn ${r.yarn_kg.toFixed(4)} kg/m`),
        r.quote !== null ? h("div", { class: r.gap_after > 0 ? "calc-up" : "muted" }, `Quote Rs ${n2(r.quote)}: ${calcSign(r.gap_after)} (${pc(r.gap_after_pct)}) after`) : null,
        hasClaim && r.extra != null ? h("div", { class: r.extra > 0 ? "calc-up" : "muted" }, `Mill asks Rs ${n2(r.claim)}: extra ${calcSign(r.extra)} a metre` + (r.extra_on_order == null ? "" : `, ${lakh(r.extra_on_order)} on the order`)) : null)))
    : h("div", { class: "gridwrap calc-grid" }, h("div", { class: "gridscroll", tabindex: "0", role: "region", "aria-label": "What-if" }, h("table", { class: "grid rc" },
      h("thead", {}, h("tr", {}, heads.map((c, i) => h("th", { class: i > 2 ? "n" : null }, c)))),
      h("tbody", {}, rows.map(r => h("tr", {}, h("td", {}, r.code), h("td", {}, r.supplier || ""), h("td", {}, r.items_group || ""), cell(r).map(v => h("td", { class: "n" }, v))))))));
  const s3 = step(3, "Result for every fabric", h("div", { class: "calc-row" },
    h("button", { type: "button", class: "btn", onclick: () => dl("csv") }, "Download (CSV)"), h("button", { type: "button", class: "btn", onclick: () => dl("xlsx") }, "Download Excel")), tiles, table);
  // step 4: a rise asked on one fabric
  const code = h("select", { "aria-label": "Fabric" }, rows.map(r => h("option", { value: r.key }, `${r.code} · ${r.supplier || ""}`)));
  if (w.riseKey) code.value = w.riseKey;
  const before = h("input", { type: "number", step: "0.01", inputmode: "decimal", placeholder: "Price before", "aria-label": "Price before Rs/m", style: "width:110px" });
  const asked = h("input", { type: "number", step: "0.01", inputmode: "decimal", placeholder: "Price asked now", "aria-label": "Price asked Rs/m", style: "width:110px" });
  const rise = w.rise ? h("p", { class: "calc-rise" + (w.rise.not_explained > 0.004 ? " red" : "") }, `${w.rise.code}: the mill asks ${w.rise.asked_rise === null ? "" : calcSign(w.rise.asked_rise) + " a metre"}; the move justifies ${calcSign(w.rise.justified)}` +
    (w.rise.not_explained !== null ? (w.rise.not_explained > 0 ? `: Rs ${n2(w.rise.not_explained)} a metre is not explained by the move.` : ": the rise is within what the move explains.") : ".")) : null;
  const s4 = rows.length ? step(4, "Is a price rise justified? Check one mill's new price", h("div", { class: "calc-row" }, code, before, asked,
    h("button", { type: "button", class: "btn", onclick: async () => {
      try { w.riseKey = code.value; const r = await calcJSON("/api/calculator/whatif", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(Object.assign(calcWhatifBody(w), { code: code.value, price_before: before.value, price_asked: asked.value })) });
        w.rise = r.rise; render(); } catch (e) { toast(e.message, false); } } }, "Test it")), rise) : null;
  return h("div", { class: "calc-whatif" }, h("p", { class: "sub" }, "Move yarn prices and see each fabric's should-cost move, and how much of a mill's price rise the yarn justifies."),
    s1, s2, s3, s4, calcIndexStep(w, res));
}

// step 5: the index-linked price clause, on a reference index (published, readings typed in; or RightPrice's own dated yarn rates)
function calcIndexStep(w, res) {
  const ix = w.ix, idx = CALC.indexes, cl = res && res.index;
  if (!idx && !calcIndexStep.asked) { calcIndexStep.asked = true; calcJSON("/api/calculator/indexes").then(d => { CALC.indexes = d; if (onRightCost() && state.tab === "whatif") render(); }).catch(() => {}); }
  const list = idx ? idx.indexes : [];
  const pick = h("select", { "aria-label": "Reference index" }, h("option", { value: "" }, "Type the index by hand"), list.map(x => h("option", { value: String(x.id) }, `${x.name}` + (x.kind === "own" ? " (RightPrice's own yarn rates)" : x.source ? ` (${x.source})` : ""))));
  pick.value = ix.index_id || "";
  pick.addEventListener("change", () => { ix.index_id = pick.value; render(); calcRunWhatif(); });
  const field = (label, key, attrs) => { const el = h("input", Object.assign({ "aria-label": label, value: ix[key] }, attrs)); el.addEventListener("change", () => { ix[key] = el.value; calcRunWhatif(); }); return h("label", { class: "calc-f" }, h("span", { class: "cl" }, label), el); };
  const mode = h("select", { "aria-label": "Outside the band" }, h("option", { value: "" }, `As set (${res && res.band_rule === "whole" ? "the whole move" : "only the part beyond the band"})`),
    h("option", { value: "beyond" }, "Only the part beyond the band"), h("option", { value: "whole" }, "The whole move (iFactory's)"));
  mode.value = ix.mode || "";
  mode.addEventListener("change", () => { ix.mode = mode.value; calcRunWhatif(); });
  const chosen = list.find(x => String(x.id) === String(ix.index_id));
  const typed = !chosen;
  const fields = h("div", { class: "calc-ixf" }, h("label", { class: "calc-f calc-wide" }, h("span", { class: "cl" }, "Reference index"), pick),
    typed ? field("Index and its source", "source", { type: "text", placeholder: "e.g. 40s combed cotton yarn, a published price list" }) : h("p", { class: "muted" }, chosen.kind === "own"
      ? "RightPrice's own dated yarn rates (Prices › Yarn prices), " + (chosen.basket && chosen.basket.length ? "the basket " + chosen.basket.join(", ") : "each fabric's own yarns") + ", weighted by each fabric's yarn mix."
      : `${chosen.source || "A published index"}${chosen.unit ? ", " + chosen.unit : ""}: ${chosen.readings.length} ${chosen.readings.length === 1 ? "reading" : "readings"} typed in.`),
    field("Base date (blank: each fabric's order date)", "base_date", { type: "date" }), typed ? field("Base index", "base_index", { type: "number", step: "any", inputmode: "decimal" }) : null,
    field("Index date (blank: today)", "index_date", { type: "date" }), typed ? field("Index now", "index_now", { type: "number", step: "any", inputmode: "decimal" }) : null,
    field("Band (± %)", "band", { type: "number", step: "0.1", min: "0", max: "25", inputmode: "decimal" }), h("label", { class: "calc-f" }, h("span", { class: "cl" }, "Outside the band"), mode));
  const verdict = cl ? h("p", { class: "calc-ixverdict", "data-testid": "index-verdict" }, cl.verdict) : h("p", { class: "calc-ixverdict muted" }, typed ? "Type the base index and the index now, or pick a reference index." : "Working it out…");
  const ixRows = cl ? cl.rows : [];
  const change = x => x.why ? x.why : x.within ? "No change" : calcSign(x.change) + ` (${pc(x.applied_pct)} applied)`;
  const table = !ixRows.length ? null : phone()
    ? h("div", { class: "crows" }, ixRows.map(x => h("div", { class: "calc-crow" }, h("div", {}, h("b", {}, x.code), " ", h("span", { class: "muted" }, x.supplier || "")),
        h("div", {}, `Base Rs ${n2(x.now)} · yarn Rs ${n2(x.yarn)}` + (x.move_pct != null ? ` · index ${pc(x.move_pct)}` : "")),
        h("div", { class: x.change > 0 ? "calc-up" : x.change < 0 ? "calc-down" : "muted" }, change(x) + (x.new_price != null ? ` → Rs ${n2(x.new_price)}` : "")))))
    : h("div", { class: "gridwrap calc-ixgrid" }, h("div", { class: "gridscroll", tabindex: "0", role: "region", "aria-label": "Index-linked price" }, h("table", { class: "grid rc" },
      h("thead", {}, h("tr", {}, ["Fabric", "Mill", "Base date", "Base index", "Index now", "Move", "Base price Rs/m", "Yarn in it Rs/m", "Change Rs/m", "New price Rs/m"].map((c, i) => h("th", { class: i > 2 ? "n" : null }, c)))),
      h("tbody", {}, ixRows.map(x => h("tr", {}, h("td", {}, x.code), h("td", {}, x.supplier || ""), h("td", {}, x.base_date ? calcDay(x.base_date) : ""),
        [x.base_index == null ? "" : n2(x.base_index), x.index_now == null ? "" : n2(x.index_now), x.move_pct == null ? "" : pc(x.move_pct), n2(x.now), n2(x.yarn),
          h("span", { class: x.change > 0 ? "calc-up" : x.change < 0 ? "calc-down" : "" }, change(x)), x.new_price == null ? "" : n2(x.new_price)].map(v => h("td", { class: "n" }, v))))))));
  return h("section", { class: "calc-step" }, h("h3", {}, h("span", { class: "calc-stepno", "aria-hidden": "true" }, "5"), "Index-linked price (a contract clause)"),
    h("p", { class: "muted" }, "Agree a base yarn index on the order date. If the index moves less than the band (for example ± 3%), the price stays. If it moves more, the price moves by formula, up or down, only on the yarn part: yarn Rs/m × the move × the carry. The sliders and the switch above do not change it."),
    fields, verdict, table, calcIndexAdmin(chosen));
}
function calcIndexAdmin(chosen) {
  if (!can("do:edit_rates")) return null;
  const done = d => { CALC.indexes = d; render(); calcRunWhatif(); };
  const name = h("input", { type: "text", maxlength: "80", "aria-label": "Index name" }), source = h("input", { type: "text", maxlength: "160", "aria-label": "Index source" });
  const unit = h("input", { type: "text", maxlength: "40", "aria-label": "Index unit", placeholder: "e.g. Rs a kg, or points" });
  const kind = h("select", { "aria-label": "Index kind" }, (CALC.indexes ? CALC.indexes.kinds : [["published", "A published index (its readings typed in)"], ["own", "RightPrice's own dated yarn rates"]]).map(([k, w]) => h("option", { value: k }, w)));
  const basket = h("input", { type: "text", "aria-label": "Basket of counts", placeholder: "blank: each fabric's own yarns; else counts, comma between" });
  const add = h("details", { class: "calc-ixadd" }, h("summary", {}, "Add a reference index"), h("div", { class: "calc-ixf" },
    h("label", { class: "calc-f" }, h("span", { class: "cl" }, "Name *"), name), h("label", { class: "calc-f" }, h("span", { class: "cl" }, "Kind"), kind),
    h("label", { class: "calc-f" }, h("span", { class: "cl" }, "Source"), source), h("label", { class: "calc-f" }, h("span", { class: "cl" }, "Unit"), unit),
    h("label", { class: "calc-f calc-wide" }, h("span", { class: "cl" }, "Counts (own yarn rates only)"), basket)),
    h("button", { type: "button", class: "btn fill", onclick: async () => {
      try { done(await calcJSON("/api/calculator/indexes", { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: name.value.trim(), kind: kind.value, source: source.value.trim(), unit: unit.value.trim(), basket: basket.value.split(",").map(s => s.trim()).filter(Boolean) }) })); toast("Reference index added"); }
      catch (e) { toast(e.message, false); } } }, "Add the index"));
  if (!chosen || chosen.kind !== "published") return add;
  const day = h("input", { type: "date", "aria-label": "Reading date" }), val = h("input", { type: "number", step: "any", inputmode: "decimal", "aria-label": "Reading value" });
  const note = h("input", { type: "text", maxlength: "160", "aria-label": "Where it was read", placeholder: "Where it was read" });
  const readings = h("details", { class: "calc-ixadd" }, h("summary", {}, `${chosen.name}: its readings (${chosen.readings.length})`),
    chosen.readings.length ? h("ul", { class: "calc-ixread" }, chosen.readings.slice().reverse().map(r => h("li", {}, `${calcDay(r.on_date)}: ${n2(r.value)}` + (r.source_note ? ` · ${r.source_note}` : "") + ` · ${r.by_whom || "someone"}, ${calcDay(String(r.at).slice(0, 10))}`))) : h("p", { class: "muted" }, "No reading yet."),
    h("div", { class: "calc-ixf" }, h("label", { class: "calc-f" }, h("span", { class: "cl" }, "Date"), day), h("label", { class: "calc-f" }, h("span", { class: "cl" }, "Value"), val),
      h("label", { class: "calc-f calc-wide" }, h("span", { class: "cl" }, "Source"), note)),
    h("button", { type: "button", class: "btn fill", onclick: async () => {
      try { done(await calcJSON("/api/calculator/indexes/reading", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ index_id: chosen.id, on_date: day.value, value: val.value, source_note: note.value.trim() }) })); toast("Reading added"); }
      catch (e) { toast(e.message, false); } } }, "Add the reading"));
  return h("div", {}, readings, add);
}
async function calcRunWhatif() {
  const w = CALC.whatif, asked = ++w.asked; w.busy = true; w.rise = null;
  try { const r = await calcJSON("/api/calculator/whatif", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(calcWhatifBody(w)) }); if (asked === w.asked) w.res = r; }
  catch (e) { toast(e.message, false); }
  w.busy = false; if (onRightCost() && state.tab === "whatif") render();
}
