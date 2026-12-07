/* Right cost > Mills tab (block FE-RightCost-Mills): the mills, and the conversion price by construction (iFactory v2).
   Split from web/pages/rightcost-calc.js on 7 Dec 2026, moved as it was; it uses web/pages/rightcost-shared.js. */
"use strict";
// ------------------------------------------------------------------ the Mills tab
// part F3-B (GP, 4 Dec 2026: every list the same table tool): the mills, and the conversion price by construction, each in
// RP.grid held in the browser (the answers of /api/calculator and /api/calculator/conversion, read as before): sort by a
// heading, the search, Columns…, Export as shown (POST /api/lists/rightcost/download), a phone's cards, the view kept
const CALC_GRIDS = { mills: null, millsOf: null, conv: null, convOf: null };
const calcMillPick = m => { state.filters = { mill: [m.key] }; state.tab = "items"; rerunWithSkeleton(); };
function calcMillsGrid() {
  if (CALC_GRIDS.mills) return CALC_GRIDS.mills;
  const fig = id => ({ id, num: true, cell: m => n0(m[id]) });
  CALC_GRIDS.mills = RP.grid({ id: "calc-mills", label: "Mills", unit: ["mill", "mills"],
    local: { rows: () => (CALC.data && CALC.data.mills) || [] },
    export: { url: "/api/lists/rightcost/download", method: "POST", name: "Mills" },
    classes: { table: "rc", scroll: "calc-grid", cards: "crows" },
    search: { placeholder: "Search a mill", label: "Search the mills" },
    columns: [
      { id: "mill", head: "Mill", pin: true, cell: m => h("button", { type: "button", class: "code", title: "Show its rows on the Items tab", onclick: () => calcMillPick(m) }, m.mill) },
      Object.assign(fig("rows"), { head: "Rows" }), Object.assign(fig("groups"), { head: "Items groups" }), Object.assign(fig("quoted"), { head: "Current quotes" }),
      Object.assign(fig("older"), { head: "Older quotes (in no total)" }),
      Object.assign(fig("metres"), { head: "Metres quoted" }), Object.assign(fig("above"), { head: "Above the range" }), Object.assign(fig("above_sure"), { head: "Above the range (tool sure)" }),
      { id: "avg_gap_pct", head: "Average gap %", num: true, cell: m => m.avg_gap_pct === null ? "" : pc(m.avg_gap_pct) },
      Object.assign(fig("rs_above_range_sure"), { head: "Rs above the top of the range (tool sure)" }), Object.assign(fig("rs_above_range_unsure"), { head: "Rs above the top of the range (tool unsure)" }),
      Object.assign(fig("stake_firm"), { head: "Rs above should-cost + freight (tool sure)" }), Object.assign(fig("stake_unsure"), { head: "Rs above should-cost + freight (tool unsure)" })],
    onRow: calcMillPick,
    card: m => h("div", { class: "calc-crow" },
      h("div", {}, h("b", {}, m.mill)), h("div", { class: "muted" }, `${n0(m.quoted)} current quotes` + (m.older ? ` (${n0(m.older)} older, in no total)` : "") + ` · ${n0(m.groups)} Items groups · ${n0(m.above)} above the range · average gap ${m.avg_gap_pct === null ? "none" : pc(m.avg_gap_pct)}`),
      h("div", {}, h("b", { class: m.rs_above_range_sure ? "calc-up" : "" }, lakh(m.rs_above_range_sure)), " above the top of the range (tool sure)" + (m.rs_above_range_unsure ? ` · ${lakh(m.rs_above_range_unsure)} unsure, apart` : "")),
      h("div", { class: "muted" }, `${lakh(m.stake_firm)} above should-cost + freight (tool sure)` + (m.stake_unsure ? ` · ${lakh(m.stake_unsure)} unsure, apart` : ""))),
    empty: () => "No mill matches the search." });
  return CALC_GRIDS.mills;
}
function calcMills() {
  const d = CALC.data;
  if (!d) return h("div", { class: "empty" }, CALC.error || "Loading…");
  if (!d.mills.length) return RP.kit.emptyState({ icon: "inbox", title: "No mill yet", line: "Upload a mill's quote sheet: each mill's quotes are summed here." });
  const g = calcMillsGrid();
  if (CALC_GRIDS.millsOf !== d) { CALC_GRIDS.millsOf = d; g.reload(); }
  return h("div", {}, g.node(), calcConversion());
}

// ------------------------------------------------------------------ Mills: the conversion price by construction (iFactory v2)
function calcConvGrid() {
  if (CALC_GRIDS.conv) return CALC_GRIDS.conv;
  const ex = x => n2(x.ex_mill) + (x.incl_freight ? " (incl. freight)" : "");
  const low = x => x.lowest ? h("span", { class: "calc-mark new" }, "Lowest") : null;
  CALC_GRIDS.conv = RP.grid({ id: "calc-conversion", label: "Conversion price by construction", unit: ["row", "rows"],
    local: { rows: () => (CALC.conv && CALC.conv.rows) || [] },
    export: { url: "/api/lists/rightcost/download", method: "POST", name: "Conversion price by construction" },
    classes: { table: "rc", scroll: "calc-convgrid", cards: "crows" },
    search: { placeholder: "Search a construction, mill or code", label: "Search the conversion prices" },
    filters: [{ id: "lowest", label: "Lowest", all: "Every mill", options: [["yes", "The lowest of each construction"]], test: (x, v) => !!x.lowest === (v === "yes") },
      { id: "mill", label: "Mill", options: g => [...new Set(g.all.map(x => x.mill).filter(Boolean))].sort().map(x => [x, x]) }],
    columns: [
      { id: "items_group", head: "Construction (Items group)", pin: true },
      { id: "mill", head: "Mill" }, { id: "code", head: "Fabric code" },
      { id: "ex_mill", head: "Quote ex-mill Rs/m", num: true, cell: ex },
      { id: "yarn_in", head: "Yarn in it Rs/m", num: true, cell: x => n2(x.yarn_in) },
      { id: "conversion", head: "Mill's conversion Rs/m", num: true, cell: x => n2(x.conversion) },
      { id: "should_conversion", head: "Should-cost's conversion Rs/m", num: true, cell: x => n2(x.should_conversion) },
      { id: "against_pct", head: "Against", num: true, cell: x => x.against_pct == null ? "" : h("span", { class: x.against_pct > 0 ? "calc-up" : "calc-down" }, pc(x.against_pct)) },
      { id: "lowest", head: "Lowest", value: x => x.lowest ? "Lowest" : null, cell: low }],
    card: x => h("div", { class: "calc-crow" }, h("div", {}, h("b", {}, x.items_group || x.code), " ", h("span", { class: "muted" }, x.mill || ""), " ", low(x)),
      h("div", {}, `Quote ex-mill Rs ${ex(x)} − yarn in it Rs ${n2(x.yarn_in)} = conversion Rs ${n2(x.conversion)}`),
      h("div", { class: x.against_pct > 0 ? "calc-up" : "muted" }, `Should-cost's conversion Rs ${n2(x.should_conversion)} · against ${x.against_pct == null ? "–" : pc(x.against_pct)}`)),
    empty: () => "No row matches: clear the search or a filter." });
  return CALC_GRIDS.conv;
}
function calcConversion() {
  const c = CALC.conv;
  if (!c && !calcConversion.asked) { calcConversion.asked = true; calcJSON("/api/calculator/conversion").then(d => { CALC.conv = d; if (onRightCost() && state.tab === "mills") render(); }).catch(e => { CALC.conv = { rows: [], error: e.message }; }); }
  const head = [h("h3", {}, "Conversion price by construction"), h("p", { class: "muted" }, c && c.note ? c.note + " Against = the mill's conversion ÷ the should-cost's − 1; the lowest of each construction is marked." : "Working it out…")];
  if (!c) return h("section", { class: "calc-step calc-conv" }, head);
  if (!c.rows.length) return h("section", { class: "calc-step calc-conv" }, head, h("p", { class: "muted" }, c.error || "No quote with a should-cost yet."));
  const g = calcConvGrid();
  if (CALC_GRIDS.convOf !== c) { CALC_GRIDS.convOf = c; g.reload(); }
  return h("section", { class: "calc-step calc-conv" }, head, g.node());
}
