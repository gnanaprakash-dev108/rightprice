/* Right cost, the Calculator (part F2, GP's decisions of 3 Dec 2026): the tiles over the list, the upload of a mill's quote
   sheet ("Check the file" first, then keep it, with its terms), the Mills and What-if tabs, and the downloads in fixed
   formats. The rows themselves are Right cost's own list (web/pages/rightcost-list.js, the same table). The Negotiation desk
   is web/pages/rightcost-desk.js. Data: /api/calculator (rules/calculator.py). */
"use strict";
const CALC = { data: null, error: null, asked: 0, indexes: null,
  whatif: { yarn: 5, conv: 0, prices: {}, res: null, busy: false, rise: null, riseKey: "", asked: 0, keep: true, by: "pct", rsKg: 20, claim: "",
    ix: { index_id: "", source: "", base_date: "", base_index: "100", index_date: "", index_now: "100", band: "3", mode: "" } } };
const CALC_MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const calcDay = iso => { const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(iso || "")); return m ? `${Number(m[3])} ${CALC_MONTHS[Number(m[2]) - 1]} ${m[1]}` : String(iso || ""); };
const calcTile = (label, big, sub, cls) => h("div", { class: "stile" + (cls ? " " + cls : ""), title: sub || null }, h("div", { class: "sl" }, label), h("div", { class: "sb" }, big), sub ? h("div", { class: "ss" }, sub) : null);
// part P1 (4 Dec 2026): a tile opens the rows behind its figure: the list filtered on "In the totals" (the server's own words
// for where each row stands, rules/quote_totals.py), so the figure is the sum over the rows listed
const calcOpenTally = (words, name) => { state.cls = "Fabric list"; store.set("cls", state.cls); state.filters = { tally: words.slice() }; state.search.active = null; state.search.text = ""; state.costedOnly = false; state.saved = "Default"; state.tab = "items";
  if (decodeURIComponent(location.hash.slice(1)).split("?")[0] !== "rightcost") location.hash = "#rightcost"; else rerunWithSkeleton(); toast(`${name}: the rows behind the figure`); };
const calcTileOpen = (label, big, sub, cls, words) => { const t = calcTile(label, big, sub, cls); if (!words) return t;
  t.classList.add("open"); t.setAttribute("role", "button"); t.tabIndex = 0; t.setAttribute("aria-label", `${label}: ${big}. Show the rows behind it`);
  const go = () => calcOpenTally(words, label); t.addEventListener("click", go); t.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); go(); } }); return t; };
const calcJSON = async (path, opts) => {
  const r = await fetch(path, opts);
  if (!r.ok) { let m = r.statusText; try { m = (await r.json()).detail || m; } catch (e) { /* not JSON */ } throw new Error(m); }
  return r.json();
};
const onRightCost = () => !state.detail && !state.frame && !state.supplier && !state.users && !state.page;
// the feature switch (GP, 3 Dec 2026): the Negotiation desk, Mills, What-if and Uploads are shown to admins first
const calcShown = () => !!(CALC.data && CALC.data.feature && CALC.data.feature.shown);

async function calcLoad() {
  if (!can("page:rightcost")) return;
  const asked = ++CALC.asked;
  try { const d = await calcJSON("/api/calculator"); if (asked !== CALC.asked) return; CALC.data = d; CALC.error = null; CALC.conv = null; calcConversion.asked = false; }
  catch (e) { CALC.error = e.message; }
  if (onRightCost()) render();
}

// ------------------------------------------------------------------ the tiles and the actions over the list
function calcHead() {
  const d = CALC.data, k = d && d.kpis;
  const acts = h("div", { class: "calc-acts noprint" },
    can("do:upload") ? h("button", { type: "button", class: "btn fill", onclick: () => calcUpload() }, h("span", { html: svg("plus") }), "Upload quotes") : null,
    can("page:list") && calcShown() ? h("a", { class: "btn", href: "#uploads" }, "Uploads" + (d ? ` (${d.uploads.length})` : "")) : null,
    h("button", { type: "button", class: "btn", "aria-haspopup": "menu", onclick: e => calcDownloadMenu(e.currentTarget) }, "Download Excel ▾"));
  if (!k) return h("div", { class: "calc-head" }, CALC.error ? h("p", { class: "note" }, "The Calculator's figures could not be loaded: " + CALC.error) : null, acts);
  const tiles = h("div", { class: "stiles calc-tiles" + (state.tab === "items" ? " compact" : "") },          // a phone's list: the figures alone, so the list comes up
    // part P1 (4 Dec 2026): one definition each (rules/quote_totals.py): current quotes only (each mill's latest of a code), sure
    // and unsure apart; each tile opens its rows
    calcTileOpen("Current quotes", n0(k.quoted), `costed, of ${n0(k.fabrics)} fabric codes` + (k.older ? ` · ${n0(k.older)} older quotes in no total` : "") + (k.not_reliable ? ` · ${n0(k.not_reliable)} not reliable (no should-cost shown)` : "") + (k.not_costed ? ` · ${n0(k.not_costed)} not costed` : ""), "", k.tile && k.tile.quoted),
    calcTileOpen("Quotes above the range", `${n0(k.above)} of ${n0(k.quoted)}`, k.above ? `${n0(k.above_sure)} the tool is sure of · ${n0(k.above_unsure)} unsure, apart` : "none above its range against should-cost + freight", k.above_sure ? "red" : "", k.tile && k.tile.above),
    calcTileOpen("Rs above the top of the range", lakh(k.rs_above_range_sure), `on the ${n0(k.above_sure)} quotes the tool is sure of ((quote − top of the range) × metres)` + (k.rs_above_range_unsure ? ` · apart: ${lakh(k.rs_above_range_unsure)} the tool is unsure of` : "") + ` · above should-cost + freight on them: ${lakh(k.stake_firm)}` + (k.stake_unsure ? ` (unsure ${lakh(k.stake_unsure)}, apart)` : ""), k.rs_above_range_sure ? "red" : "", k.tile && k.tile.above_sure),
    calcTile("Average gap", k.avg_gap_pct === null ? "No quote" : pc(k.avg_gap_pct), "quote (delivered, before GST) against should-cost + freight" + (k.freight_not_set ? ` · freight not set on ${n0(k.freight_not_set)}: their difference includes freight` : "")));
  // the price basis in use (a setting, GP 3 Dec 2026): every gap, tile, draft and Excel is on it
  const basis = d.basis ? h("p", { class: "calc-basis" }, d.basis.line) : null;
  // a phone's Items tab shows the list alone, so five rows come up above the bar (package E): the figures are on the other
  // tabs, the actions in ⋮ (web/pages/calculator.css)
  return h("div", { class: "calc-head" + (state.tab === "items" ? " items" : "") }, tiles, basis, acts);
}

function calcDownloadMenu(anchor) {
  const get = (kind, extra) => download("/api/calculator/download", Object.assign({ kind }, extra || {}), {
    range: "RightCost_range.xlsx", negotiate: "RightCost_negotiate_first.xlsx", mills: "RightCost_mills.xlsx", whatif: "RightCost_what_if.xlsx", desk: "RightCost_negotiation_desk.xlsx", workbook: "RightCost_workbook.xlsx" }[kind])
    .then(() => toast("Excel downloaded")).catch(e => toast(e.message, false));
  menu(anchor, [
    { label: "The range table, with each row's cost break-up (rows as shown)", run: () => get("range", { keys: filtered().map(keyOf) }) },
    { label: "Negotiate first (the biggest Rs gap × metres first)", run: () => get("negotiate") },
    ...(calcShown() ? [{ label: "Mills", run: () => get("mills") },
      { label: "What-if (the moves on the What-if tab)", run: () => get("whatif", calcWhatifBody(CALC.whatif)) },
      { label: "Negotiation desk", run: () => get("desk") },
      { label: "One workbook: Range, Cost lines, Quotes, Rate card", run: () => get("workbook") }] : [])], { right: true, title: "Download Excel" });
}

// ------------------------------------------------------------------ the upload: Check the file, then keep it
function calcUpload() {
  if (!can("do:upload")) return toast(`Your role (${RPA.me.role}) may not upload`, false);
  const file = h("input", { type: "file", accept: ".xlsx,.xls", "aria-label": "The quote sheet (Excel)" });
  const mill = h("input", { type: "text", placeholder: "Where the sheet names none", "aria-label": "Mill" });
  const plant = h("input", { type: "text", placeholder: "Blank: the mill's one lane", "aria-label": "Receiving plant" });
  const freight = h("input", { type: "checkbox", checked: true }), gst = h("input", { type: "checkbox" }), perKg = h("input", { type: "checkbox" });
  const tplName = h("input", { type: "text", maxlength: "80", placeholder: "Blank: the mill's name + layout", "aria-label": "Template name" });
  const gstPct = h("input", { type: "number", min: "0", max: "28", step: "0.5", value: "5", inputmode: "decimal", style: "width:72px", "aria-label": "GST %" });
  const out = h("div", { class: "calc-check", "aria-live": "polite" });
  let checked = null, mapping = null, remap = false;
  const form = () => {
    const f = new FormData();
    f.append("file", file.files[0]); f.append("mill", mill.value.trim()); f.append("plant", plant.value.trim());
    f.append("freight_included", freight.checked ? "true" : "false"); f.append("gst_included", gst.checked ? "true" : "false"); f.append("gst_pct", gstPct.value || "5");
    f.append("per_kg", perKg.checked ? "true" : "false"); if (tplName.value.trim()) f.append("template", tplName.value.trim());
    if (mapping) f.append("mapping", JSON.stringify(mapping));
    if (remap) f.append("remap", "true");
    return f;
  };
  const keep = h("button", { type: "button", class: "btn fill", disabled: true, onclick: async () => {
    if (!checked || !file.files[0]) return;
    keep.disabled = true;
    try {
      const f = form(); f.append("sha256", checked.sha256);
      const r = await calcJSON("/api/calculator/upload", { method: "POST", body: f });
      dlg.remove();
      toast(`${n0(r.added)} ${r.added === 1 ? "row" : "rows"} kept` + (r.left_out.length ? `; ${r.left_out.length} left out` : "") + (r.already ? `; ${r.already} kept already` : "") + (r.alerts.length ? `; ${r.alerts.length} quote ${r.alerts.length === 1 ? "alert" : "alerts"}` : ""));
      load(); calcLoad(); if (typeof deskLoad === "function") deskLoad(); if (RP.shell && RP.shell.alertsChanged) RP.shell.alertsChanged();
    } catch (e) { toast(e.message, false); keep.disabled = false; }
  } }, "Import 0 rows");
  const reset = () => { checked = null; keep.disabled = true; keep.textContent = "Import 0 rows"; fill(out); };
  [mill, plant, freight, gst, gstPct, perKg].forEach(el => el.addEventListener("change", reset));
  file.addEventListener("change", () => { mapping = null; remap = false; reset(); });
  // a sheet in neither layout: which of its columns is which (the tool's guess first), remembered for the mill once kept
  const mapForm = m => {
    const picks = m.fields.map(f => {
      const sel = h("select", { "aria-label": f.label },
        h("option", { value: "" }, f.needed ? "(choose its column)" : "(not on the sheet)"),
        f.constants.map(v => h("option", { value: "=" + v }, `Every row: ${v}`)),
        m.headings.map(hd => h("option", { value: hd }, hd)));
      const g = m.guess[f.field];
      sel.value = g && typeof g === "object" ? "=" + g.value : g || "";
      return [f, sel];
    });
    const go = h("button", { type: "button", class: "btn fill", onclick: () => {
      mapping = {}; remap = false;
      for (const [f, sel] of picks) if (sel.value) mapping[f.field] = sel.value.startsWith("=") ? { value: sel.value.slice(1) } : sel.value;
      check.click();
    } }, "Check with these columns");
    return [h("p", { class: "note" }, m.why + (m.template ? ` (${m.template.whose}, "${m.template.name}", is shown: this sheet lacks some of its columns)` : m.remembered_for ? ` (the columns last chosen for ${m.remembered_for} are shown)` : "")),
      h("div", { class: "calc-map" }, picks.map(([f, sel]) => h("label", { class: "calc-f" }, h("span", { class: "cl" }, f.label + (f.needed ? "" : " (if on the sheet)")), sel)),
        h("label", { class: "calc-f" }, h("span", { class: "cl" }, "Name this layout (a template)"), tplName)), go];
  };
  const check = h("button", { type: "button", class: "btn", onclick: async () => {
    if (!file.files[0]) return toast("Choose the mill's sheet first", false);
    check.disabled = true; fill(out, h("p", { class: "muted" }, "Checking the file…"));
    try {
      checked = await calcJSON("/api/calculator/check", { method: "POST", body: form() });
      if (checked.needs_mapping) { fill(out, mapForm(checked)); checked = null; keep.disabled = true; check.disabled = false; return; }
      const c = checked.counts, n = c.kept + c["not costed"], mk = checked.marks || {};
      // the import check before saving (iFactory's "What this file holds"): each sheet, each row marked; nothing saved yet
      const holds = checked.holds ? h("div", { class: "calc-holds" }, h("h4", {}, "What this file holds"),
        h("ul", {}, checked.holds.map(x => h("li", { class: x.read ? "" : "muted" }, h("b", {}, x.sheet), ": " + x.what))),
        h("p", { class: "calc-marks" }, [["new", "new"], ["update", "update a fabric held (its latest quote)"], ["repeat", "kept already"], ["error", "with an error (left out)"]]
          .filter(([k]) => mk[k]).map(([k, w]) => `${n0(mk[k])} ${w}`).join(" · ") || "no fabric rows")) : null;
      fill(out, holds, h("p", { class: "calc-sum" }, h("b", {}, checked.kind === "mill sheet" ? "A mill's price sheet. " : "The RightPrice template. "),
          `${n0(n)} ${n === 1 ? "row" : "rows"} to keep (${n0(c.kept)} costed, ${n0(c["not costed"])} not costed, with why)` + (c["left out"] ? `; ${n0(c["left out"])} left out` : "") + (c.already ? `; ${n0(c.already)} kept already` : "") + ". " + checked.terms_words + "."),
        checked.terms.freight_why ? h("p", { class: "calc-why" }, "Freight: " + checked.terms.freight_why + ".") : null,
        checked.basis ? h("p", { class: "calc-why" }, checked.basis.line) : null,
        checked.rate_card && checked.rate_card.card ? h("p", { class: "calc-why calc-card" }, `The mill's rate card on this sheet: ${checked.rate_card.words}` +
          (checked.rate_card.earlier ? `; on its earlier sheets: ${checked.rate_card.earlier_words}` : "; no earlier sheet of this mill to set it against") +
          (checked.rate_card.rows_off ? `. ${n0(checked.rate_card.rows_off)} ${checked.rate_card.rows_off === 1 ? "row does" : "rows do"} not add up or use another rate: see Why.` : ". Every row adds up.")) : null,
        checked.template_used ? h("p", { class: "calc-why" }, `Read with ${checked.template_used.whose} ("${checked.template_used.name}").`) : null,
        checked.mapping_words ? h("p", { class: "calc-why" }, "Read through these columns: " + checked.mapping_words + ". ",
          h("button", { type: "button", class: "btn small", onclick: () => { mapping = null; remap = true; check.click(); } }, "Change the columns")) : null,
        checked.no_mill ? h("p", { class: "note" }, `${n0(checked.no_mill)} ${checked.no_mill === 1 ? "row names" : "rows name"} no mill: type the mill above, or its rows have no mill on the Negotiation desk.`) : null,
        calcCheckTable(checked.rows));
      keep.disabled = !checked.can_keep || !n; keep.textContent = `Import ${n0(n)} ${n === 1 ? "row" : "rows"}`;
    } catch (e) { fill(out, h("p", { class: "note" }, e.message)); }
    check.disabled = false;
  } }, "Check the file");
  const tpl = h("a", { href: "/api/calculator/template", download: "RightPrice_quote_template.xlsx" }, "the RightPrice template");
  const field = (label, el, hint) => h("label", { class: "calc-f" }, h("span", { class: "cl" }, label), el, hint ? h("small", {}, hint) : null);
  const dlg = dialog("Upload quotes", [
    h("p", { class: "sub" }, "A mill's own price sheet as it comes, or ", tpl, ". The file is checked first: what it holds, each row new, an update, kept already or an error, with its should-cost. Nothing is saved until you press Import."),
    field("Quote sheet (Excel)", file), field("Mill", mill, "Used where a row names no mill"), field("Receiving plant", plant, "For the freight lane (Prices › Freight rates)"),
    h("fieldset", { class: "calc-terms" }, h("legend", {}, "The prices on this sheet"),
      h("label", { class: "calc-tick" }, freight, " Include freight (delivered)"), h("label", { class: "calc-tick" }, gst, " Include GST at ", gstPct, " %"),
      h("label", { class: "calc-tick" }, perKg, " Priced a kilo (put a metre by the cloth's weight)"),
      h("small", {}, "The usual terms: freight included, GST excluded. Every quote is put on that footing before it is compared. A mill's own price sheet is ex-mill: its lane's freight is added.")),
    out], [h("button", { type: "button", class: "btn", onclick: () => dlg.remove() }, "Cancel"), check, keep]);
  dlg.classList.add("calc-dlg");
}
function calcCheckTable(rows) {
  const tag = s => h("span", { class: "tag " + ({ kept: "ok", "not costed": "warn", "left out": "down", already: "flat" }[s] || "flat") }, { kept: "Kept, costed", "not costed": "Kept, not costed", "left out": "Left out", already: "Kept already" }[s] || s);
  const mark = m => m ? h("span", { class: "calc-mark " + m }, { new: "New", update: "Updates yours", repeat: "Repeat", error: "Error" }[m]) : null;
  if (phone()) return h("div", { class: "crows calc-crows" }, rows.map(r => h("div", { class: "calc-crow" }, h("div", {}, h("b", {}, `Row ${r.n} · ${r.code}`), " ", mark(r.mark), " ", tag(r.status)),
    h("div", { class: "muted" }, [r.supplier, r.price !== null ? `Rs ${n2(r.price)}/m` : "no price", r.should != null ? `should-cost Rs ${n2(r.should)}/m` : null, r.metres !== null ? `${n0(r.metres)} m` : null].filter(Boolean).join(" · ")),
    r.messages.length ? h("div", { class: "calc-why" }, r.messages.join("; ")) : null, r.info ? h("div", { class: "muted" }, r.info) : null)));
  return h("div", { class: "calc-tablebox" }, h("table", { class: "grid rc calc-table" }, h("thead", {}, h("tr", {}, ["Row", "Fabric code", "Mill", "Price Rs/m", "Should-cost Rs/m", "Metres", "New or update", "What happens", "Why"].map(t => h("th", {}, t)))),
    h("tbody", {}, rows.map(r => h("tr", {}, h("td", { class: "n" }, String(r.n)), h("td", {}, r.code), h("td", {}, r.supplier || ""), h("td", { class: "n" }, r.price === null ? "" : n2(r.price)),
      h("td", { class: "n" }, r.should == null ? "" : n2(r.should)), h("td", { class: "n" }, r.metres === null ? "" : n0(r.metres)), h("td", {}, mark(r.mark)), h("td", {}, tag(r.status)), h("td", { class: "wrap" }, r.messages.join("; "), r.info ? h("div", { class: "muted" }, r.info) : null))))));
}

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

// ------------------------------------------------------------------ the What-if tab: iFactory's steps 1-5 (GP's order of 3 Dec 2026)
/* Step 1 the move (yarn by a % or + Rs a kilo on every count, a count's new price, conversion by a %) with the switch
   "Overhead and margin stay the same in rupees" (on by default); step 2 the mill's flat % claim and the red line; step 3 the
   table over every fabric (Yarn kg/m, Justified rise), CSV and Excel; step 4 a rise asked on one fabric; step 5 an
   index-linked price clause on a reference index. Every figure is the server's (rules/whatif.py, on the engine's costing). */
const calcSign = v => (v >= 0 ? "+" : "−") + "Rs " + n2(Math.abs(v));
function calcWhatifBody(w) {
  const b = { keep: w.keep, yarn_pct: w.by === "rs" ? 0 : w.yarn, yarn_rs_kg: w.by === "rs" ? w.rsKg : 0, conv_pct: w.conv, yarn_prices: w.prices };
  if (w.claim !== "" && Number(w.claim)) b.claim_pct = Number(w.claim);
  const ix = w.ix;
  if (ix.index_id || (ix.base_index !== "" && ix.index_now !== "")) {
    b.index = { band_pct: ix.band === "" ? 3 : Number(ix.band) };
    if (ix.index_id) b.index.index_id = ix.index_id; else { b.index.base_index = Number(ix.base_index); b.index.index_now = Number(ix.index_now); }
    if (ix.base_date) b.index.base_date = ix.base_date;
    if (ix.index_date) b.index.index_date = ix.index_date;
    if (ix.mode) b.index.mode = ix.mode;
  }
  return b;
}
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

// the body of the Right cost page's tabs other than Items
function calcTabBody() {
  if (!calcShown()) return h("div", { class: "empty" }, "Shown to admins first.");
  if (state.tab === "desk") return typeof deskBody === "function" ? deskBody() : null;
  if (state.tab === "mills") return calcMills();
  if (state.tab === "whatif") { if (!CALC.whatif.res && !CALC.whatif.busy) calcRunWhatif(); return calcWhatif(); }
  return h("div", { class: "empty" }, "No records to view");
}

// ------------------------------------------------------------------ a fabric's page: the mill's own cost break-up (iFactory v2)
/* On a Right cost fabric's Negotiation tab: the should-cost's lines beside the mill's own Rs a metre, typed line by line; the
   gap per line (red where the mill is higher, green where lower); the totals over the lines given only; saved with the
   mill's quote, with who and when (rules/whatif.py breakup_*). */
const CALC_BU = {};
function calcBreakup(r) {
  if (!calcShown() || r.source !== "Fabric list" || !r.choices || r.band === NOT_RELIABLE_BAND) return null;
  const k = keyOf(r), box = h("section", { class: "brief calc-bu" }, h("h3", {}, "Mill's own cost break-up"), h("p", { class: "muted" }, "Loading…"));
  const draw = v => {
    const typed = CALC_BU[k] || (CALC_BU[k] = {});
    const last = v.saved[0] ? v.saved[0].lines : {};
    const val = name => name in typed ? typed[name] : (last[name] ?? "");
    const gapCell = l => { const m = val(l.name); if (m === "" || isNaN(Number(m))) return h("span", { class: "muted" }, "–"); const g = Number(m) - l.should; return h("span", { class: g > 0.004 ? "calc-up" : g < -0.004 ? "calc-down" : "" }, calcSign(g)); };
    const given = v.lines.filter(l => val(l.name) !== "" && !isNaN(Number(val(l.name))));
    const tm = given.reduce((a, l) => a + Number(val(l.name)), 0), ts = given.reduce((a, l) => a + l.should, 0);
    const inputs = v.lines.map(l => { const inp = h("input", { type: "number", step: "0.01", inputmode: "decimal", value: val(l.name), "aria-label": `${l.name}: the mill's Rs a metre`, disabled: !can("do:record_steps") || null });
      inp.addEventListener("change", () => { typed[l.name] = inp.value; fill(box, ...draw(v)); }); return inp; });
    const save = can("do:record_steps") ? h("button", { type: "button", class: "btn fill", disabled: !given.length || null, onclick: async () => {
      try { const lines = Object.fromEntries(given.map(l => [l.name, Number(val(l.name))]));
        const nv = await calcJSON("/api/calculator/breakup", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ key: k, lines }) });
        delete CALC_BU[k]; fill(box, ...draw(nv)); toast("Break-up saved with " + (v.mill || "the mill") + "'s quote"); } catch (e) { toast(e.message, false); } } }, `Save with ${v.mill || "the mill"}'s quote`) : null;
    const rows = v.lines.map((l, i) => phone()
      ? h("div", { class: "calc-burow" }, h("div", {}, h("b", {}, l.name), h("small", { class: "muted" }, ` ${l.group} · should-cost Rs ${n2(l.should)}`)), h("div", { class: "calc-row" }, inputs[i], gapCell(l)))
      : h("tr", {}, h("td", {}, l.name, h("small", { class: "muted" }, ` ${l.group}`)), h("td", { class: "n" }, n2(l.should)), h("td", { class: "n" }, inputs[i]), h("td", { class: "n" }, gapCell(l))));
    const tot = given.length ? `Lines given (${given.length} of ${v.lines.length}): the mill Rs ${n2(tm)} against should-cost Rs ${n2(ts)}, ${calcSign(tm - ts)} a metre` : "Type the mill's Rs a metre on the lines it gave: the totals cover those lines only.";
    return [h("h3", {}, "Mill's own cost break-up"),
      h("p", { class: "muted" }, `${v.mill || "The mill"}'s quote` + (v.quote != null ? ` Rs ${n2(v.quote)} a metre` : "") + ": its cost lines as the mill gives them, against the should-cost's (Rs a metre)."),
      phone() ? h("div", { class: "calc-bulist" }, rows) : h("div", { class: "calc-tablebox" }, h("table", { class: "grid rc calc-butable" }, h("thead", {}, h("tr", {}, ["Cost line", "Should-cost Rs/m", "Mill Rs/m", "Gap Rs/m"].map((c, i) => h("th", { class: i ? "n" : null }, c)))), h("tbody", {}, rows))),
      h("p", { class: "calc-butot" + (given.length && tm - ts > 0.004 ? " red" : "") }, tot), save,
      v.saved.length ? h("p", { class: "muted" }, `Saved ${v.saved.length} ${v.saved.length === 1 ? "time" : "times"}; last by ${v.saved[0].by_whom || "someone"} on ${calcDay(String(v.saved[0].at).slice(0, 10))}.`) : null];
  };
  calcJSON("/api/calculator/breakup?key=" + encodeURIComponent(k)).then(v => fill(box, ...draw(v))).catch(e => fill(box, h("h3", {}, "Mill's own cost break-up"), h("p", { class: "muted" }, e.message)));
  return box;
}
const NOT_RELIABLE_BAND = "Not reliable (data conflict)";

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
