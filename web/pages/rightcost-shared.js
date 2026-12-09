/* Right cost: what its pages share (block FE-RightCost-Shared): the Calculator's data and feature switch, the tiles and
   actions over every tab (Upload quotes, which opens New cost > Bulk upload; Download Excel), the page's head and tabs, the helpers the negotiation parts
   share, and the helpers of the pages #meeting and #club (RP_RC). Split by page on 7 Dec 2026, moved as it was: the Mills
   tab is web/pages/rightcost-mills.js, What-if rightcost-whatif.js, the Negotiation desk rightcost-desk.js, a fabric's
   page rightcost-item.js, the pages #meeting and #club rightcost-meeting.js and rightcost-club.js. */
/* Right cost, the Calculator (part F2, GP's decisions of 3 Dec 2026): the tiles over the list, the upload of a mill's quote
   sheet ("Check the file" first, then keep it, with its terms), the Mills and What-if tabs, and the downloads in fixed
   formats. The rows themselves are Right cost's own list (web/pages/rightcost-list.js, the same table). The Negotiation desk
   is web/pages/rightcost-desk.js. Data: /api/calculator (rules/calculator.py). */
"use strict";
const CALC = { data: null, error: null, asked: 0, indexes: null,
  whatif: { yarn: 5, conv: 0, prices: {}, res: null, busy: false, rise: null, riseKey: "", asked: 0, keep: true, by: "pct", rsKg: 20, claim: "",
    ix: { index_id: "", source: "", base_date: "", base_index: "100", index_date: "", index_now: "100", band: "3", mode: "" } } };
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
  // tabs, the actions in ⋮ (web/pages/rightcost-shared.css)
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

// ------------------------------------------------------------------ the upload: New cost > Bulk upload
// IA v3 part H (GP, 9 Dec 2026): today's Upload quotes entry points open New cost > Bulk upload (FE-BulkUpload,
// web/pages/bulk-upload.js), where a file is checked in the background and kept at Import (the Uploads page)
function calcUpload() {
  if (!can("do:upload")) return toast(`Your role (${RPA.me.role}) may not upload`, false);
  RP.shell.popup("bulk");
}
// the RightPrice quote template, to download (New cost > Bulk upload's link: a tab of Right cost's New cost pop-up)
const calcTemplateLink = (label, cls) => h("a", { class: cls || null, href: "/api/calculator/template", download: "RightPrice_quote_template.xlsx" }, label);
// a sheet in neither layout: which of its columns is which (the tool's guess first), remembered for the mill once kept.
// m: the server's answer for such a sheet (fields, headings, guess, why, template, remembered_for); tplName: the box for
// the layout's name; onGo(mapping): what the button does with the columns chosen. Used by New cost > Bulk upload (answer 42).
function calcColumnsForm(m, tplName, onGo, goLabel) {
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
    const mapping = {};
    for (const [f, sel] of picks) if (sel.value) mapping[f.field] = sel.value.startsWith("=") ? { value: sel.value.slice(1) } : sel.value;
    onGo(mapping);
  } }, goLabel || "Check with these columns");
  return [h("p", { class: "note" }, m.why + (m.template ? ` (${m.template.whose}, "${m.template.name}", is shown: this sheet lacks some of its columns)` : m.remembered_for ? ` (the columns last chosen for ${m.remembered_for} are shown)` : "")),
    h("div", { class: "calc-map" }, picks.map(([f, sel]) => h("label", { class: "calc-f" }, h("span", { class: "cl" }, f.label + (f.needed ? "" : " (if on the sheet)")), sel)),
      h("label", { class: "calc-f" }, h("span", { class: "cl" }, "Name this layout (a template)"), tplName)), go];
}

// a date as "7 Dec 2026" (the What-if tab, a fabric's page)
const CALC_MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const calcDay = iso => { const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(iso || "")); return m ? `${Number(m[3])} ${CALC_MONTHS[Number(m[2]) - 1]} ${m[1]}` : String(iso || ""); };
// the What-if tab's sign and request body (web/pages/rightcost-whatif.js), also read by Download Excel and a fabric's break-up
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

// the body of the Right cost page's tabs other than Items
function calcTabBody() {
  if (!calcShown()) return h("div", { class: "empty" }, "Shown to admins first.");
  if (state.tab === "compare") return rcTabBody();          // IA v3 part G1: Compare, as a tab (the shell draws it)
  if (state.tab === "desk") return typeof deskBody === "function" ? deskBody() : null;
  if (state.tab === "mills") return calcMills();
  if (state.tab === "whatif") { if (!CALC.whatif.res && !CALC.whatif.busy) calcRunWhatif(); return calcWhatif(); }
  return h("div", { class: "empty" }, "No records to view");
}

// ---------------------------------------------------------------- shown to admins first (the Calculator's feature switch)
// A page opened straight from its address (a supplier's, a fabric's) can be drawn before /api/calculator is read: then a
// placeholder takes the part's place and is filled once the switch is known (nothing, for someone it is not shown to).
function negoWhenShown(make) {
  if (typeof calcShown !== "function") return null;
  if (calcShown()) return make();
  if (CALC.data) return null;
  const box = h("span", { class: "ng-wait" });
  calcJSON("/api/calculator").then(d => { if (!CALC.data) CALC.data = d; const el = d.feature && d.feature.shown ? make() : null; if (el) box.replaceWith(el); else box.remove(); }).catch(() => box.remove());
  return box;
}

// part P1 (4 Dec 2026): a cheaper rival the walk-away's rule does not count, said above the ladder with why; the quotes set
// aside listed apart (never used for a figure)
function negoRival(x) {
  const c = x.walk_from && x.walk_from.cheaper_not_counted;
  return c ? h("p", { class: "ng-rival", role: "note" }, h("b", {}, `Rival offers Rs ${n2(c.price)}`), ` (not counted: ${c.why}): ${c.mill}, ${c.code}.`) : null;
}
// the ladder's words without the "Rival offers ..." sentence negoRival already shows above it: said once (the cold review of PR 68)
function negoWordsAfterRival(x) {
  const c = x.walk_from && x.walk_from.cheaper_not_counted, w = x.words || "";
  return c && c.words && w.startsWith(c.words) ? w.slice(c.words.length).trim() : w;
}
function negoApart(x) {
  const ls = (x.walk_from && x.walk_from.not_counted) || [];
  return ls.length ? h("p", { class: "muted ng-apart" }, `Set aside, not counted (${x.walk_from.not_counted_n} from ${x.walk_from.not_counted_mills} ${x.walk_from.not_counted_mills === 1 ? "mill" : "mills"}): ` + ls.map(y => `${y.mill} ${y.code} Rs ${n2(y.price)} (${y.why})`).join("; ") + (x.walk_from.not_counted_n > ls.length ? "; …" : "") + ".") : null;
}
// a supplier's page: its link to the mill's meeting sheet (web/pages/rightcost-suppliers.js)
const negoSupplierLink = key => negoWhenShown(() => h("a", { class: "btn line", href: "#meeting/" + encodeURIComponent(key) }, "Meeting sheet"));

// ---------------------------------------------------------------- the pages #meeting and #club: what both use (RP_RC)
window.RP_RC = (function () {
  const { h, fill, fmt, day, getJSON, postJSON, toast, pageHead, can, dateBox, emptyState } = RP.kit;
  const shown = async () => { try { const c = await getJSON("/api/calculator"); return !(c.feature && !c.feature.shown); } catch (e) { return true; } };
  const notYet = t => [...pageHead(t, "Shown to admins first."), h("div", { class: "notice info" }, "The meeting sheets and club orders, with the Negotiation desk, are shown to admins first.")];
  return { shown, notYet };
})();

// ------------------------------------------------------------------ the Right cost page: its head, its tabs and the tab shown
/* Drawn by the shell's render() (web/rightcost.js) for #rightcost; moved here as it was on 7 Dec 2026 (one block per page). */
function renderRightCost(main) {
  const mod = CONFIG.modules.costs, rows = filtered(), cls = mod.classes.find(c => c[0] === state.cls) || mod.classes[0];
  const crumbs = h("div", { class: "crumb" }, h("a", { href: "#dashboard", html: svg("home", 'width="12" height="12"') }), "\u00A0\u203A\u00A0", CONFIG.appName, "\u00A0\u203A\u00A0", h("span", {}, cls[1]));
  const title = h("button", { type: "button", class: "title", "aria-haspopup": "menu", onclick: e => menu(e.currentTarget, mod.classes.map(([k, label]) => ({ label: `${label} (${k === "*" ? state.rows.length : state.counts[k] || 0})`, on: k === state.cls, run: () => { state.cls = k; store.set("cls", k); state.selection.clear(); rerunWithSkeleton(); } }))) },
    CONFIG.appName, h("span", { class: "caret" }, "▾"));
  const tabs = rcTabStrip();          // IA v3 part G1: the shell's tabs (web/rightcost.js), every tab after Items behind the feature switch
  // part F2: the Calculator's tiles and actions over every tab; the Items tab is the list, the others web/pages/rightcost-mills.js, -whatif.js and -desk.js
  const items = state.tab === "items";
  fill(main, crumbs, h("div", { class: "tabsrow" }, h("div", {}, h("div", { class: "headrow" }, title, h("span", { class: "headsub" }, cls[1] + (state.updating ? " · being brought up to date (a minute or two after a change; the figures shown are the last worked out)" : ""))), tabs), newCostButton()),
    calcHead(), items ? toolbar(rows) : null, items ? chipsRow(rows) : null, items ? body(rows) : h("div", { class: "calc-body" }, calcTabBody()));
  renderSelbar();
}
