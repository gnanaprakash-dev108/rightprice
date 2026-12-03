/* Right cost, the Calculator (part F2, GP's decisions of 3 Dec 2026): the tiles over the list, the upload of a mill's quote
   sheet ("Check the file" first, then keep it, with its terms), the Mills and What-if tabs, and the downloads in fixed
   formats. The rows themselves are Right cost's own list (web/pages/rightcost-list.js, the same table). The Negotiation desk
   is web/pages/rightcost-desk.js. Data: /api/calculator (rules/calculator.py). */
"use strict";
const CALC = { data: null, error: null, asked: 0, whatif: { yarn: 5, conv: 0, prices: {}, res: null, busy: false, rise: null } };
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

// ------------------------------------------------------------------ the tiles and the actions over the list
function calcHead() {
  const d = CALC.data, k = d && d.kpis;
  const acts = h("div", { class: "calc-acts noprint" },
    can("do:upload") ? h("button", { type: "button", class: "btn fill", onclick: () => calcUpload() }, h("span", { html: svg("plus") }), "Upload quotes") : null,
    can("page:list") && calcShown() ? h("a", { class: "btn", href: "#uploads" }, "Uploads" + (d ? ` (${d.uploads.length})` : "")) : null,
    h("button", { type: "button", class: "btn", "aria-haspopup": "menu", onclick: e => calcDownloadMenu(e.currentTarget) }, "Download Excel ▾"));
  if (!k) return h("div", { class: "calc-head" }, CALC.error ? h("p", { class: "note" }, "The Calculator's figures could not be loaded: " + CALC.error) : null, acts);
  const tiles = h("div", { class: "stiles calc-tiles" + (state.tab === "items" ? " compact" : "") },          // a phone's list: the figures alone, so the list comes up
    calcTile("Fabrics costed", `${n0(k.costed)} of ${n0(k.rows)}`, `${n0(k.quoted)} with a quote` + (k.not_reliable ? ` · ${n0(k.not_reliable)} not reliable (no should-cost shown)` : "") + (k.not_costed ? ` · ${n0(k.not_costed)} not costed` : "")),
    calcTile("Quotes above the range", `${n0(k.above)} of ${n0(k.quoted)}`, k.above ? `${n0(k.above_firm)} the tool is sure of` : "none above its range against should-cost", k.above_firm ? "red" : ""),
    calcTile("Rs above should-cost", lakh(k.stake_firm), `on the quotes the tool is sure of (gap × metres)` + (k.stake_unsure ? ` · apart: ${lakh(k.stake_unsure)} the tool is unsure of` : ""), k.stake_firm ? "red" : ""),
    calcTile("Average gap", k.avg_gap_pct === null ? "No quote" : pc(k.avg_gap_pct), "quote (delivered, before GST) against should-cost + freight" + (k.freight_not_set ? ` · freight not set on ${n0(k.freight_not_set)}: their difference includes freight` : "")));
  // the price basis in use (a setting, GP 3 Dec 2026): every gap, tile, draft and Excel is on it
  const basis = d.basis ? h("p", { class: "calc-basis" }, d.basis.line) : null;
  return h("div", { class: "calc-head" }, tiles, basis, acts);
}

function calcDownloadMenu(anchor) {
  const get = (kind, extra) => download("/api/calculator/download", Object.assign({ kind }, extra || {}), {
    range: "RightCost_range.xlsx", negotiate: "RightCost_negotiate_first.xlsx", mills: "RightCost_mills.xlsx", whatif: "RightCost_what_if.xlsx", desk: "RightCost_negotiation_desk.xlsx", workbook: "RightCost_workbook.xlsx" }[kind])
    .then(() => toast("Excel downloaded")).catch(e => toast(e.message, false));
  menu(anchor, [
    { label: "The range table, with each row's cost break-up (rows as shown)", run: () => get("range", { keys: filtered().map(keyOf) }) },
    { label: "Negotiate first (the biggest Rs gap × metres first)", run: () => get("negotiate") },
    ...(calcShown() ? [{ label: "Mills", run: () => get("mills") },
      { label: "What-if (the moves on the What-if tab)", run: () => get("whatif", { yarn_pct: CALC.whatif.yarn, conv_pct: CALC.whatif.conv, yarn_prices: CALC.whatif.prices }) },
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
  } }, "Keep the rows");
  const reset = () => { checked = null; keep.disabled = true; keep.textContent = "Keep the rows"; fill(out); };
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
      const c = checked.counts, n = c.kept + c["not costed"];
      fill(out, h("p", { class: "calc-sum" }, h("b", {}, checked.kind === "mill sheet" ? "A mill's price sheet. " : "The RightPrice template. "),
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
      keep.disabled = !checked.can_keep; keep.textContent = checked.can_keep ? `Keep ${n0(n)} ${n === 1 ? "row" : "rows"}` : "Nothing to keep";
    } catch (e) { fill(out, h("p", { class: "note" }, e.message)); }
    check.disabled = false;
  } }, "Check the file");
  const tpl = h("a", { href: "/api/calculator/template", download: "RightPrice_quote_template.xlsx" }, "the RightPrice template");
  const field = (label, el, hint) => h("label", { class: "calc-f" }, h("span", { class: "cl" }, label), el, hint ? h("small", {}, hint) : null);
  const dlg = dialog("Upload quotes", [
    h("p", { class: "sub" }, "A mill's own price sheet as it comes, or ", tpl, ". The file is checked first: each row says whether it is costed, not costed and why, or left out and why. Nothing is kept until you press Keep."),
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
  if (phone()) return h("div", { class: "crows calc-crows" }, rows.map(r => h("div", { class: "calc-crow" }, h("div", {}, h("b", {}, `Row ${r.n} · ${r.code}`), " ", tag(r.status)),
    h("div", { class: "muted" }, [r.supplier, r.price !== null ? `Rs ${n2(r.price)}/m` : "no price", r.metres !== null ? `${n0(r.metres)} m` : null].filter(Boolean).join(" · ")),
    r.messages.length ? h("div", { class: "calc-why" }, r.messages.join("; ")) : null, r.info ? h("div", { class: "muted" }, r.info) : null)));
  return h("div", { class: "calc-tablebox" }, h("table", { class: "grid rc calc-table" }, h("thead", {}, h("tr", {}, ["Row", "Fabric code", "Mill", "Price Rs/m", "Metres", "What happens", "Why"].map(t => h("th", {}, t)))),
    h("tbody", {}, rows.map(r => h("tr", {}, h("td", { class: "n" }, String(r.n)), h("td", {}, r.code), h("td", {}, r.supplier || ""), h("td", { class: "n" }, r.price === null ? "" : n2(r.price)),
      h("td", { class: "n" }, r.metres === null ? "" : n0(r.metres)), h("td", {}, tag(r.status)), h("td", { class: "wrap" }, r.messages.join("; "), r.info ? h("div", { class: "muted" }, r.info) : null))))));
}

// ------------------------------------------------------------------ the Mills tab
function calcMills() {
  const d = CALC.data;
  if (!d) return h("div", { class: "empty" }, CALC.error || "Loading…");
  if (!d.mills.length) return RP.kit.emptyState({ icon: "inbox", title: "No mill yet", line: "Upload a mill's quote sheet: each mill's quotes are summed here." });
  const pick = m => { state.filters = { mill: [m.key] }; state.tab = "items"; rerunWithSkeleton(); };
  if (phone()) return h("div", { class: "crows" }, d.mills.map(m => h("div", { class: "calc-crow", role: "button", tabindex: "0", onclick: () => pick(m) },
    h("div", {}, h("b", {}, m.mill)), h("div", { class: "muted" }, `${n0(m.rows)} rows · ${n0(m.groups)} Items groups · ${n0(m.above)} above the range · average gap ${m.avg_gap_pct === null ? "none" : pc(m.avg_gap_pct)}`),
    h("div", {}, h("b", { class: m.stake_firm ? "calc-up" : "" }, lakh(m.stake_firm)), " above should-cost (tool sure)" + (m.stake_unsure ? ` · ${lakh(m.stake_unsure)} unsure` : "")))));
  const cols = ["Mill", "Rows", "Items groups", "Quoted", "Metres quoted", "Above the range", "Average gap %", "Rs above should-cost (tool sure)", "Rs above should-cost (tool unsure)"];
  return h("div", { class: "gridwrap calc-grid" }, h("div", { class: "gridscroll", tabindex: "0", role: "region", "aria-label": "Mills" }, h("table", { class: "grid rc" },
    h("thead", {}, h("tr", {}, cols.map((c, i) => h("th", { class: i ? "n" : null }, c)))),
    h("tbody", {}, d.mills.map(m => h("tr", {}, h("td", {}, h("button", { type: "button", class: "code", title: "Show its rows on the Items tab", onclick: () => pick(m) }, m.mill)),
      [n0(m.rows), n0(m.groups), n0(m.quoted), n0(m.metres), n0(m.above), m.avg_gap_pct === null ? "" : pc(m.avg_gap_pct), n0(m.stake_firm), n0(m.stake_unsure)].map(v => h("td", { class: "n" }, v))))))));
}

// ------------------------------------------------------------------ the What-if tab
function calcWhatif() {
  const w = CALC.whatif;
  const slider = (label, key, lo, hi) => {
    const out = h("b", {}, pc(w[key]));
    const s = h("input", { type: "range", min: String(lo), max: String(hi), step: "1", value: String(w[key]), "aria-label": label });
    s.addEventListener("input", () => { w[key] = Number(s.value); out.textContent = pc(w[key]); });
    s.addEventListener("change", () => calcRunWhatif());
    return h("label", { class: "calc-slider" }, h("span", {}, label, " ", out), s);
  };
  const res = w.res;
  const rows = res ? res.rows : [];
  // a new price for one count (the blueprint's): its placeholder is today's price x the yarn move; left empty, it moves with the slider
  const counts = res && res.yarns && res.yarns.length ? h("details", { class: "calc-counts" }, h("summary", {}, "A new price for one count"),
    h("div", { class: "calc-row" }, res.yarns.filter(x => x.today).map(x => {
      const inp = h("input", { type: "number", step: "0.01", inputmode: "decimal", "aria-label": `New price of ${x.key} Rs/kg`, value: w.prices[x.key] || "",
        placeholder: n2(x.today * (1 + w.yarn / 100)), style: "width:110px" });
      inp.addEventListener("change", () => { if (inp.value === "") delete w.prices[x.key]; else w.prices[x.key] = Number(inp.value); calcRunWhatif(); });
      return h("label", { class: "calc-count" }, h("span", {}, x.key, h("small", { class: "muted" }, ` today Rs ${n2(x.today)}/kg`)), inp);
    }))) : null;
  const still = rows.filter(r => r.gap_after !== null && r.gap_after > 0);
  const avg = rows.length ? rows.reduce((a, r) => a + r.change, 0) / rows.length : null;
  const tiles = res ? h("div", { class: "stiles calc-tiles" },
    calcTile("Fabrics tested", n0(rows.length), "costed rows with a should-cost (not-reliable rows left out)"),
    calcTile("Should-cost moves by", avg === null ? "" : (avg >= 0 ? "+" : "−") + "Rs " + n2(Math.abs(avg)) + "/m", "on average"),
    calcTile("Quotes still above after", `${n0(still.length)} of ${n0(rows.filter(r => r.quote !== null).length)}`, "against should-cost + freight after the move")) : null;
  const table = !res ? h("p", { class: "muted" }, w.busy ? "Working it out…" : "Move a slider: every costed row is worked out again.") : phone()
    ? h("div", { class: "crows" }, rows.map(r => h("div", { class: "calc-crow" }, h("div", {}, h("b", {}, r.code), " ", h("span", { class: "muted" }, r.supplier || "")),
        h("div", {}, `Should-cost Rs ${n2(r.now)} → Rs ${n2(r.after)} (${r.change >= 0 ? "+" : "−"}${n2(Math.abs(r.change))})`),
        r.quote !== null ? h("div", { class: r.gap_after > 0 ? "calc-up" : "muted" }, `Quote Rs ${n2(r.quote)}: ${r.gap_after >= 0 ? "+" : "−"}Rs ${n2(Math.abs(r.gap_after))} (${pc(r.gap_after_pct)}) after`) : null)))
    : h("div", { class: "gridwrap calc-grid" }, h("div", { class: "gridscroll", tabindex: "0", role: "region", "aria-label": "What-if" }, h("table", { class: "grid rc" },
      h("thead", {}, h("tr", {}, ["Fabric code", "Mill", "Items group", "Should-cost now Rs/m", "After Rs/m", "Change Rs/m", "Freight Rs/m", "Quote Rs/m", "Quote against after Rs/m", "%"].map((c, i) => h("th", { class: i > 2 ? "n" : null }, c)))),
      h("tbody", {}, rows.map(r => h("tr", {}, h("td", {}, r.code), h("td", {}, r.supplier || ""), h("td", {}, r.items_group || ""),
        [n2(r.now), n2(r.after), n2(r.change), n2(r.freight), r.quote === null ? "" : n2(r.quote), r.gap_after === null ? "" : n2(r.gap_after), r.gap_after_pct === null ? "" : pc(r.gap_after_pct)].map(v => h("td", { class: "n" }, v))))))));
  // a mill asks for a rise: how much of it the move explains
  const code = h("select", { "aria-label": "Fabric" }, rows.map(r => h("option", { value: r.key }, `${r.code} · ${r.supplier || ""}`)));
  const before = h("input", { type: "number", step: "0.01", inputmode: "decimal", placeholder: "Price now", "aria-label": "Price now Rs/m", style: "width:110px" });
  const asked = h("input", { type: "number", step: "0.01", inputmode: "decimal", placeholder: "Price asked", "aria-label": "Price asked Rs/m", style: "width:110px" });
  const rise = w.rise ? h("p", { class: "calc-rise" }, `${w.rise.code}: the mill asks ${w.rise.asked_rise === null ? "" : "Rs " + n2(w.rise.asked_rise) + " a metre more"}; the move explains Rs ${n2(w.rise.justified)}` +
    (w.rise.not_explained !== null ? (w.rise.not_explained > 0 ? `: Rs ${n2(w.rise.not_explained)} a metre is not explained by yarn or conversion.` : ": the rise is within what the move explains.") : ".")) : null;
  const riseBox = rows.length ? h("div", { class: "calc-risebox" }, h("h3", {}, "A mill asks for a rise"), h("div", { class: "calc-row" }, code, before, asked,
    h("button", { type: "button", class: "btn", onclick: async () => {
      try { const r = await calcJSON("/api/calculator/whatif", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ yarn_pct: w.yarn, conv_pct: w.conv, yarn_prices: w.prices, code: code.value, price_before: before.value, price_asked: asked.value }) });
        w.rise = r.rise; render(); } catch (e) { toast(e.message, false); } } }, "Test it")), rise) : null;
  return h("div", { class: "calc-whatif" }, h("p", { class: "sub" }, "What a move in yarn rates or in conversion (every cost line but yarn) does to the should-costs, and to the quotes against them."),
    h("div", { class: "calc-sliders" }, slider("Yarn rates", "yarn", -25, 40), slider("Conversion", "conv", -20, 30)), counts, tiles, table, riseBox);
}
async function calcRunWhatif() {
  const w = CALC.whatif; w.busy = true; w.rise = null;
  try { w.res = await calcJSON("/api/calculator/whatif", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ yarn_pct: w.yarn, conv_pct: w.conv, yarn_prices: w.prices }) }); }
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
