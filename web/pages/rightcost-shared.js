/* Right cost: what its pages share (block FE-RightCost-Shared): the Calculator's data and feature switch, the page's head
   and tabs, Download Excel's menu, the upload, the helpers the negotiation parts share, and the helpers of the pages
   #meeting and #club (RP_RC). Split by page on 7 Dec 2026: What-if is web/pages/rightcost-whatif.js, the Negotiation desk
   rightcost-desk.js, a fabric's page rightcost-item.js, the pages #meeting and #club rightcost-meeting.js and
   rightcost-club.js. IA v3 (GP, 9 Dec 2026, part G): the Mills tab and the tiles over the list are gone (G3, G18); Mills
   stays in Download Excel. */
/* Right cost, the Calculator (part F2, GP's decisions of 3 Dec 2026): the upload of a mill's quote sheet ("Check the file"
   first, then keep it, with its terms), the What-if tab, and the downloads in fixed formats. The rows themselves are Right
   cost's own list (web/pages/rightcost-list.js). Data: /api/calculator (rules/calculator.py). */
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
    field("Quote sheet (Excel)", file), field("Mill", mill, "Used where a row names no mill"), field("Receiving plant", plant, "For the freight lane (Rates and settings › Freight charges)"),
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
function renderRightCost(main) {
  const tabs = rcTabStrip();          // IA v3 part G1: the shell's tabs (web/rightcost.js), every tab after Items behind the feature switch; it settles state.tab
  const rows = filtered(), items = state.tab === "items";
  fill(main, h("div", { class: "tabsrow" }, h("div", {}, h("div", { class: "headrow" }, h("h1", { class: "title rc-title" }, CONFIG.appName)), tabs), newCostButton()),
    items ? toolbar(rows) : null, items ? chipsRow(rows) : null, items ? body(rows) : h("div", { class: "calc-body" }, calcTabBody()));
  renderSelbar();
}
