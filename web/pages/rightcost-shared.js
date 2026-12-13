/* Right cost: what its pages share (block FE-RightCost-Shared): the Calculator's data and feature switch, the page's head
   and tabs, Download Excel's menu, Upload quotes (which opens New cost > Bulk upload), the helpers the negotiation parts
   share, and the helpers of the pages #meeting and #club (RP_RC). Split by page on 7 Dec 2026: What-if is
   web/pages/rightcost-whatif.js, the Negotiation desk rightcost-desk.js, a fabric's page rightcost-item.js, the pages
   #meeting and #club rightcost-meeting.js and rightcost-club.js. IA v3 (GP, 9 Dec 2026, part G): the Mills tab and the
   tiles over the list are gone (G3, G18); Mills stays in Download Excel. */
/* Right cost, the Calculator (part F2, GP's decisions of 3 Dec 2026): the What-if tab and the downloads in fixed formats.
   The rows themselves are Right cost's own list (web/pages/rightcost-list.js). Data: /api/calculator (rules/calculator.py). */
"use strict";
const CALC = { data: null, error: null, asked: 0, indexes: null,
  whatif: { yarn: 5, conv: 0, prices: {}, res: null, busy: false, rise: null, riseKey: "", asked: 0, keep: true, by: "pct", rsKg: 20, claim: "",
    ix: { index_id: "", source: "", base_date: "", base_index: "100", index_date: "", index_now: "100", band: "3", mode: "" } } };
const calcTile = (label, big, sub, cls) => h("div", { class: "stile" + (cls ? " " + cls : ""), title: sub || null }, h("div", { class: "sl" }, label), h("div", { class: "sb" }, big), sub ? h("div", { class: "ss" }, sub) : null);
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
  try { const d = await calcJSON("/api/calculator"); if (asked !== CALC.asked) return; CALC.data = d; CALC.error = null; }
  catch (e) { CALC.error = e.message; }
  if (onRightCost()) render();
}

// ------------------------------------------------------------------ Download Excel (the toolbar's ⋮ and each tab's ⋮)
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
const calcDay = iso => iso ? RP.kit.day(iso) : "";          // "09 Dec 26", India time (FE-Kit)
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

// IA v3 (GP's answer 2): the What-if tab's own ⋮, with Download Excel (today's menu of files); the Negotiation desk's is its
// table's ⋮ (web/pages/rightcost-desk.js)
const calcTabMore = () => h("div", { class: "calc-more noprint" }, ib("dots", "More", e => { const at = e.currentTarget; menu(at, [{ label: "Download Excel", run: () => calcDownloadMenu(at) }], { right: true, title: "More" }); }));
// the body of the Right cost page's tabs other than Items
function calcTabBody() {
  if (!calcShown()) return h("div", { class: "empty" }, "Shown to admins first.");
  if (state.tab === "compare") return rcTabBody();          // IA v3 part G1: Compare, as a tab (the shell draws it)
  if (state.tab === "desk") return typeof deskBody === "function" ? deskBody() : null;
  if (state.tab === "whatif") { if (!CALC.whatif.res && !CALC.whatif.busy) calcRunWhatif(); return h("div", {}, calcTabMore(), calcWhatif()); }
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
/* IA v3 (GP, 9 Dec 2026, part G and GP's answer 7): a plain "Right cost" heading (picture 04), the tabs, "+ New cost" at the
   right; the table starts right under the tabs (part G3: the tiles, the price basis line and the buttons over the list are
   gone on every tab: the basis is behind the ⓘ of the Should-cost header, the buttons in the toolbar's ⋮). While the list is
   being brought up to date, a small chip by the count says so (web/pages/rightcost-list.js rcUpdating). */
/* GP, 13 Dec 2026 (look review, package B): the same page frame as every page: the crumb (Home › Right cost) over the title,
   and an ⓘ beside the title holding what the page is. On a phone "+ New cost" keeps its place at the right of the tab row
   (IA v3 Q4). The ⓘ is made once and moved into each new head, so one opened stays open while the list is drawn again. */
/* Left open (by the keyboard, or an address typed), it is closed as the page is left, so it never comes back open and its
   listeners on the document (a click outside, Escape) go with it: its own ⓘ button closes it, as a click on it would. */
let rcInfo = null;
const rcInfoShut = () => { const b = rcInfo && rcInfo.querySelector(".pginfo-btn"); if (b && b.getAttribute("aria-expanded") === "true") b.click(); };
addEventListener("hashchange", () => { if (rcInfo && (!rcInfo.isConnected || location.hash.slice(1).split(/[/?]/)[0] !== "rightcost")) rcInfoShut(); });
const rcInfoBtn = () => { if (rcInfo && !rcInfo.isConnected) rcInfoShut(); return rcInfo || (rcInfo = RP.kit.infoBtn([
  "Every fabric costed: what it should cost ex-mill in Rs a metre, set against the mill's quote or the price paid, with a verdict (Push, Fair, Below, Ask break-up, Check quote).",
  "You see your own lines and uploads; Admin, or a role given \"See everyone's Right cost\", sees everyone's. + New cost costs one fabric or brings in many (Bulk upload)."], "About Right cost")); };
function renderRightCost(main) {
  const tabs = rcTabStrip();          // IA v3 part G1: the shell's tabs (web/rightcost.js), every tab after Items behind the feature switch; it settles state.tab
  const rows = filtered(), items = state.tab === "items";
  // the Columns panel open on a computer stays open when the list is drawn again (its figures coming in, a look every 30 s,
  // the quote alerts): moved into the new table's box, as the one table does (web/pages/rightcost-table.js paint)
  const open = main.querySelector(".gridwrap > .colpanel");
  fill(main, RP.kit.crumb(CONFIG.appName), h("div", { class: "tabsrow" }, h("div", {}, h("div", { class: "headrow" }, h("h1", { class: "title rc-title" }, CONFIG.appName), rcInfoBtn()), tabs), newCostButton()),
    items ? toolbar(rows) : null, items ? chipsRow(rows) : null, items ? body(rows) : h("div", { class: "calc-body" }, calcTabBody()));
  if (open && !phone()) { const w = main.querySelector(".gridwrap"); if (w) w.append(open); }
  renderSelbar();
}
