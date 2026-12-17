/* Right cost: the list page (toolbar, chips, the rows' body, loading, empty and error states, compact rows and
   cards, the selection bar, status and remarks kept on the server, the More actions). Split from web/rightcost.js on
   1 Dec 2026, moved as it was. */
"use strict";
// IA v3 part G3: the ⋮ holds Quote uploads (n) (for whoever opens that page, shown to admins first) and Download Excel, which
// opens today's menu of files (GP's answer 2), anchored at the ⋮
const moreMenu = rows => e => { const at = e.currentTarget; return menu(at, [...CONFIG.modules.costs.moreActions.filter(a => a !== "Quote uploads" || (can("page:list") && calcShown()))
    .map(a => ({ label: actionLabel(a), run: () => a === "Download Excel" ? calcDownloadMenu(at) : moreAction(a, rows) })),
  state.tab === "items" && state.view === "list" ? { label: "Columns…", run: () => columnChooser() } : null,
  // part F3: the shared table's Export, as shown: every row the search and filters keep, sorted as shown, the columns
  // shown in their order (the server writes the file: POST /api/costs/download {shown}, rules/table_tool.py shown_file)
  state.tab === "items" && state.rows.length ? "-" : null,
  state.tab === "items" && state.rows.length ? { label: "Export CSV, as shown", run: () => exportShown("csv") } : null,
  state.tab === "items" && state.rows.length ? { label: "Export Excel, as shown", run: () => exportShown("xlsx") } : null,
  // a phone's rows: compact (three lines, Mailhub-like) or detailed (the cards as they were); kept in this browser
  // a phone's one control for how the rows look (package E): compact rows, the detailed cards, or the table
  ...(phone() && state.tab === "items" ? ["-", { head: "Rows" }, { label: "Compact", on: state.view === "card" && density() === "compact", run: () => { store.set("density", "compact"); setView("card"); } },
    { label: "Detailed", on: state.view === "card" && density() === "detailed", run: () => { store.set("density", "detailed"); setView("card"); } },
    { label: "Table", on: state.view === "list", run: () => setView("list") }] : [])].filter(Boolean), { right: true, title: "More" }); };
// the list as shown, for Export: the headings and each row's cells as the table shows them (a figure as its number)
function shownTable(rows) {
  const cols = columns(rows).filter(c => !["select", "status", "thumb"].includes(c.type));
  const cellText = (r, c) => {
    if (c.type === "num") { const v = c.value ? c.value(r) : r[c.id]; return v === null || v === undefined || v === "" || !isFinite(Number(v)) ? null : Number(v); }
    if (c.type === "edit-dd" || c.type === "edit-text") return String(val(r, c.id) || "");
    const td = cellFor(r, c, () => "", () => null, null), said = e => (e.textContent || "").replace(/\s+/g, " ").trim();
    if (td.querySelector(".rc-l2")) return [...td.children].map(said).filter(Boolean).join(" · ");          // a two-line cell (part G9): its lines apart
    return said(td);
  };
  return { heads: cols.map(c => headOf(c) || c.header || c.id), rows: rows.map(r => cols.map(c => cellText(r, c))) };
}
async function exportShown(fmt) {
  try {
    toast("Preparing the download…");
    const t = shownTable(filtered());
    const r = await fetch("/api/costs/download", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ shown: Object.assign({ fmt }, t) }) });
    const name = await RP.grid.save(r, `RightCost.${fmt}`);
    toast(`Downloaded ${name}`);
  } catch (e) { toast(e.message || String(e), false); }
}
/* a phone's Right cost rows (package E): "compact" (default) or "detailed" (package A's cards), per browser */
const density = () => { const d = store.get("density", "compact"); return d === "detailed" ? "detailed" : "compact"; };
function toolbar(rows) {
  // an empty list (none yet): no sort or filter to offer, only the way in (the recheck of 2 Dec 2026)
  // look v2 (10 Dec 2026): the ⋮ alone at the right, with no empty bar drawn round it
  if (state.loaded && !state.rows.length && !state.loadError) return h("div", { class: "rctool rc-bare" }, ib("dots", "More", moreMenu(rows)));
  const mod = CONFIG.modules.costs, s = state.search, st = sortState(), items = state.tab === "items";
  const input = h("input", { class: "search", id: "search", type: "search", enterkeyhint: "search", placeholder: phone() ? "Search" : "Search code, name, supplier or Fab group", value: s.text, "aria-label": "Search code, name, supplier or Fab group" });
  input.addEventListener("input", () => { s.text = input.value; searchTyped(); });
  input.addEventListener("keydown", e => { if (e.key === "Enter") { clearTimeout(searchTyped.t); runSearch(s.mode); } });
  input.addEventListener("paste", e => { const t = e.clipboardData.getData("text"); if (/[\n\t]/.test(t)) { e.preventDefault(); s.text = terms(t).join(", "); input.value = s.text; searchTyped(); } });
  // a search being typed when the page is drawn again: the new box keeps the focus and the caret
  const was = document.activeElement && document.activeElement.id === "search" ? document.activeElement : null;
  if (was) { const at = [was.selectionStart, was.selectionEnd]; setTimeout(() => { if (input.isConnected && document.activeElement !== input) { input.focus(); try { input.setSelectionRange(at[0], at[1]); } catch (e) { /* not a text box */ } } }, 0); }
  const sch = s.active ? RP.table.searchChip(s.active, 40, () => { s.active = null; s.text = ""; rerunWithSkeleton(); }) : null;
  const slider = items && state.view === "card" ? h("input", { type: "range", class: "slider", min: "80", max: "200", value: String(state.cardSize), "aria-label": "Card size", oninput: e => { state.cardSize = Number(e.target.value); store.set("cardSize", state.cardSize); const c = $(".cards"); if (c) c.style.gridTemplateColumns = `repeat(auto-fill, minmax(${Math.round(state.cardSize * 1.3)}px, 1fr))`; } }) : null;
  // part F3-C: the one table's toolbar (web/pages/rightcost-table.js RP.table.toolbar), handed Right cost's own state
  return RP.table.toolbar({ input, mode: s.mode, run: runSearch, likeTip: "Search: code, description or supplier contains", exactTip: "Exact search: the fabric code matches exactly",
    count: !items || !state.rows.length ? null : countWords(rows.length, true), afterCount: [sch, items && state.rows.length ? rcRefresh() : null, rcUpdating()],
    views: items ? { view: state.view, set: setView } : null, slider,
    saved: { name: rcViewName(), menu: e => rcViewMenu(e.currentTarget) },          // IA v3 part G5: Costing view, List view, then the saved views
    sort: { name: sortName(), tip: st.dir === "asc" ? (st.field === "added" ? "Oldest to latest" : "Ascending") + ": click for descending" : (st.field === "added" ? "Latest to oldest" : "Descending") + ": click for ascending", flip: flipSort,
      menu: e => menu(e.currentTarget, sortFields().map(([k, l]) => ({ label: l, on: st.field === k, run: () => setSort(k) }))) },
    filtersOn: filtersOn(), openFilters: openDrawer, more: moreMenu(rows), sheet: sortSheet });
}
// GP, 7 Dec 2026: a like search runs as it is typed, 300 ms after the last key (an exact one on Enter or Search, as before)
function searchTyped() {
  clearTimeout(searchTyped.t);
  if (state.search.mode !== "like") return;
  searchTyped.t = setTimeout(() => {
    const s = state.search, t = s.text.trim(), a = s.active;
    if (s.mode !== "like" || (a ? a.mode === "like" && a.text === t : !t)) return;
    runSearch("like");
  }, 300);
}
// GP's answer 7: while the list is being brought up to date (the brain at work after a change), a small chip by the count
const rcUpdating = () => state.updating && state.rows.length ? tipOn(h("span", { class: "chip rc-updating" }, "Being brought up to date"),
  "A minute or two after a change: the figures shown are the last worked out") : null;
/* GP, 17 Dec 2026: the refresh button by the count. The figures follow a rate, a mill's card or a line's mill by themselves (a
   run a few seconds after the last change, rules/brain.py); the button says whether they are up to date and recalculates now
   (POST /api/costs/recalculate, then the rows read again; while a run goes the shell keeps looking, as after any change) */
function rcRefresh() {
  const busy = !!(state.updating || state.recalcing);
  return ib("refresh", busy ? "Recalculating: the figures update by themselves in a minute or two" : "Figures are up to date. Click to recalculate now",
    recalcNow, { class: "ib rc-refresh" + (busy ? " spin" : "") });
}
async function recalcNow() {
  if (state.recalcing) return;
  state.recalcing = true; render();
  try {
    const s = await calcJSON("/api/costs/recalculate", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" });
    await load();
    if (state.loadError) throw new Error("The figures could not be read again: try the button once more");
    toast(s && s.updating ? "Recalculating: the figures update in a minute or two" : "Recalculated: every figure is on today's rates");
  } catch (e) { toast(e.message || String(e), false); }
  finally { state.recalcing = false; render(); }
}
// "Showing 100 of 1,696 records", "1 record"
const countWords = (n, showing) => n === 1 ? "1 record" : `${showing ? "Showing " : ""}${Math.min(state.shown, n).toLocaleString("en-IN")} of ${n.toLocaleString("en-IN")} records`;
// filters or a search not yet saved under a name: offered as a link, never asked for
const canSave = n => state.tab === "items" && state.saved === "Default" && n > 0 && (Object.keys(state.filters).some(k => k !== "_codes") || !!state.search.active);
function chipsRow(rows) {
  const chips = [], s = state.search;
  if (phone()) {
    if (!state.rows.length) { /* no count while the costings come, or when they could not be loaded */ }
    else if (state.tab === "items") chips.push(h("span", { class: "count", "aria-live": "polite" }, countWords(rows.length, false)), rcRefresh(), rcUpdating());
    else chips.push(h("span", { class: "count" }, `Sorted by ${sortName()} ${state.supSort.dir === "asc" ? "\u25B2" : "\u25BC"}`));
    if (s.active) chips.push(h("span", { class: "chip" }, `${s.active.mode === "exact" ? "Exact" : "Search"}: ${s.active.text.length > 24 ? s.active.text.slice(0, 24) + "…" : s.active.text}`, tipOn(h("button", { type: "button", onclick: () => { s.active = null; s.text = ""; rerunWithSkeleton(); } }, "✕"), "Clear the search")));
  }
  for (const m of missingCodes()) chips.push(m.elsewhere ? h("span", { class: "chip" }, `${m.t} is under ${m.elsewhere === "Fabric list" ? "Fabric list" : "Purchase-order costings"}`, h("button", { type: "button", title: "Show all costings", onclick: () => { state.cls = "*"; store.set("cls", "*"); rerunWithSkeleton(); } }, "\u2192")) : h("span", { class: "chip bad" }, `No Results For: ${m.t}`));
  for (const [id, f] of Object.entries(state.filters)) {
    const a = CONFIG.modules.costs.filterAttrs.find(x => x.id === id);
    const text = id === "_codes" ? `${state.saved}: ${f.length} items` : Array.isArray(f) ? `${a.label}: ${(id === "order_size" ? f.map(RP.kit.sizeLabel) : id === "uploaded_by_who" ? f.map(whoLabel) : id === "trust" ? f.map(plainTrust) : id === "upload" ? f.map(plainUpload) : f).join(", ")}` : f.date ? `${a.label}: ${f.from || "…"} to ${f.to || "…"}` : `${a.label}: ${f.min === "" || f.min === undefined ? "…" : f.min} to ${f.max === "" || f.max === undefined ? "…" : f.max}`;
    chips.push(h("span", { class: "chip" }, text.length > 70 ? text.slice(0, 70) + "…" : text, tipOn(h("button", { type: "button", onclick: () => { delete state.filters[id]; state.saved = "Default"; rerunWithSkeleton(); } }, "✕"), "Remove this filter")));
  }
  if (state.alerts.count && !state.filters.has_alert) chips.push(tipOn(h("button", { type: "button", class: "chip alertchip", onclick: showAlerts }, `${state.alerts.count} quote ${state.alerts.count === 1 ? "alert" : "alerts"} to look at \u2192`), "Show only the fabrics with a quote alert"));
  if (state.costedOnly) chips.push(h("span", { class: "chip" }, "Costed only", h("button", { type: "button", onclick: () => { state.costedOnly = false; rerunWithSkeleton(); } }, "✕")));
  if (canSave(rows.length)) chips.push(h("button", { type: "button", class: "chiplink", onclick: saveSearchPrompt }, "Save this search"));
  if (state.tab === "items" && state.rows.some(r => r.band === "Working it out")) chips.push(h("span", { class: "chip working" }, "Verdicts are being worked out (about 20 seconds); the figures show meanwhile"));
  return chips.length ? h("div", { class: "chips" }, chips) : h("div");
}

function body(rows) {
  state.inView = rows.length;
  if (!state.rows.length && state.loadError) return loadFailed();
  if (!state.loaded) return skeletonRows();          // the outline only while the first answer comes (an empty list says so, 2 Dec 2026)
  if (!state.rows.length) return emptyState();
  if (state.loading) return state.view === "list" ? gridView(rows, true) : skeletonRows();
  if (!rows.length) return emptyState();
  return state.view === "list" ? gridView(rows) : cardView(rows);
}
// the costings could not be loaded and none are kept: the shared error state with Try again (not grey rows for ever)
function loadFailed() {
  if (state.signedOut) return RP.kit.signedOutState();          // Azure's sign-in lapsed: say so, with Sign in (web/offline.js)
  const off = navigator.onLine === false;
  return RP.kit.emptyState({ error: true, icon: off ? "offline" : "alert", title: "The costings could not be loaded",
    line: off ? "You're offline, and no copy of the costings was kept on this device." : "Try again; if it keeps happening, the detail below says why.",
    button: ["Try again", () => { state.loadError = null; render(); load(); }], detail: state.loadError });
}
// back online after the costings failed: ask again by itself
addEventListener("online", () => { if (state.loadError && !state.rows.length) { state.loadError = null; render(); load(); } });
// while the costings come: grey rows in the shape of the cards or the compact rows (package E), not "Loading…"
function skeletonRows() {
  const compact = phone() && density() === "compact", bar = (w, ht = 11) => h("i", { class: "sk", style: `width:${w};height:${ht}px` });
  if (state.view === "list") return h("div", { class: "sklist skelpage", role: "status", "aria-busy": "true", "aria-label": "Loading" },
    Array.from({ length: 10 }, (_, i) => h("div", { class: "skline" }, ["9%", "16%", "8%", "8%", "6%", "7%", "12%", "20%"].map((w, j) => bar(j === 7 ? ["24%", "18%", "21%"][i % 3] : w)))));
  return h("div", { class: (compact ? "crows" : "cards skcards") + " skelpage", role: "status", "aria-busy": "true", "aria-label": "Loading" },
    Array.from({ length: compact ? 6 : 4 }, (_, i) => compact
      ? h("div", { class: "crow skrow2" }, h("span", { class: "ck" }), h("div", { class: "ctext" }, bar(["58%", "64%", "52%"][i % 3], 13), bar("82%"), bar("36%")))
      : h("div", { class: "card skc" }, h("div", { class: "txt" }, bar("60%", 13), bar("85%"), bar("70%", 18), bar("40%")))));
}
// nothing to show: say why, and offer what would find something (a filter whose values hold the words searched for;
// the fabric list's own way in). The look is the shared empty state (RP.kit.emptyState, package E).
function emptyState() {
  const s = state.search.active, kids = [];
  // dec11 H12 (GP, 12 Dec 2026): Right cost is each person's own (the server sends only their lines, and counts only those):
  // none yet says so; the way in only for whoever may upload
  if (state.cls === "Fabric list" && !state.counts["Fabric list"]) return RP.kit.emptyState({ title: "No lines of yours yet",
    line: can("do:upload") ? "Upload a mill's quote sheet: each row is costed by the brain and set against its quote." : null,
    button: can("do:upload") ? ["Bulk upload", () => calcUpload()] : null });
  if (s && s.mode === "like") {
    const pool = state.rows.filter(r => state.cls === "*" || r.source === state.cls), ts = terms(s.text).map(t => t.toLowerCase().replace(/(ed|s)$/, ""));
    const offers = [];
    for (const a of CONFIG.modules.costs.filterAttrs.filter(a => !a.num && !a.date && ["route", "weave", "weave_group", "finish", "pattern", "warp", "weft", "supplier", "order_size"].includes(a.id))) {
      const counts = {}; for (const r of pool) { const v = String(val(r, a.id) ?? ""); if (v && ts.some(t => t.length > 2 && v.toLowerCase().includes(t))) counts[v] = (counts[v] || 0) + 1; }
      for (const [v, n] of Object.entries(counts).sort((x, y) => y[1] - x[1]).slice(0, 3)) offers.push([a, v, n]);
    }
    if (offers.length) kids.push(h("p", { class: "muted" }, `The search looks in the code, the description, the supplier and the Fab group. These filters match \u201C${s.text}\u201D:`),
      h("div", { class: "offers" }, offers.slice(0, 8).map(([a, v, n]) => h("button", { type: "button", class: "btn line", onclick: () => { state.filters[a.id] = [v]; state.search.active = null; state.search.text = ""; state.saved = "Default"; rerunWithSkeleton(); } }, `${a.label} = ${a.id === "order_size" ? RP.kit.sizeLabel(v) : v} (${n.toLocaleString("en-IN")})`))));
  }
  const narrowed = !!s || filtersOn();
  return RP.kit.emptyState({ icon: s ? "search" : "inbox", title: "No records to view", line: narrowed ? "Nothing here matches the search or the filters." : "There are no costings in this view.",
    button: narrowed ? ["Clear the search and filters", () => { state.search.active = null; state.search.text = ""; const codes = state.filters._codes; state.filters = {}; if (codes) state.filters._codes = codes; state.costedOnly = false; state.saved = "Default"; rerunWithSkeleton(); }] : null,
    extra: kids });
}
// the next rows, as the list or the cards near their end (a phone: as the page does); the sideways place is kept
function more(rows) {
  if (state.shown >= rows) return;
  const sc = $(".gridscroll"), lft = sc ? sc.scrollLeft : 0, top = sc && !phone() ? sc.scrollTop : 0, cards = $(".cards"), ct = cards ? cards.scrollTop : 0;
  state.shown += CONFIG.pageSize; render();
  const s2 = $(".gridscroll"); if (s2) { s2.scrollLeft = lft; if (!phone()) s2.scrollTop = top; const hd = $(".gridhead"); if (hd) hd.scrollLeft = lft; }
  const g = $(".cards"); if (g && !phone()) g.scrollTop = ct;
}
const priceWord = r => r.source === "Purchase orders" ? "Paid" : "Quoted";
// a figure with its label, kept on one line
const fig = (label, v, cls) => h("span", { class: "mv" + (cls ? " " + cls : "") }, h("small", {}, label), h("b", {}, v === "" || v === null || v === undefined ? "—" : v));
// the supplier, to its page (a row with no mill: the name only)
const millButton = r => r.mill && r.supplier ? h("button", { type: "button", class: "code mill", onclick: e => { e.stopPropagation(); location.hash = "#supplier/" + encodeURIComponent(r.mill); } }, r.supplier) : (r.supplier || "");
// THE TWO RANGES. The verdict's range is a band of percentages around should-cost for the fabric type (r.range): "range
// against should-cost", shown in rupees as "fair from Rs a to Rs b". The Fab group's price range is the middle of what
// was paid for the group (its page and the price popup): "Fab group price range". Neither is worked out here.
const fairRs = r => r.range && r.should !== null && r.should !== undefined ? [r.should * (1 + r.range[0] / 100), r.should * (1 + r.range[1] / 100)] : null;
// below the range (whatever the verdict says, e.g. "Ask break-up" on a type the tool is unsure of) it says so: the cheap
// price is the thing to check, not to push on
const belowRange = r => { const f = fairRs(r); return !!f && r.price !== null && r.price !== undefined && r.price < f[0] - 0.005 && r.band !== "Check quote"; };
const shouldRangeWords = r => { const f = fairRs(r); if (!f) return "";
  return belowRange(r) ? `below range (fair from Rs ${n2(f[0])}): check the spec or the should-cost` : `fair up to Rs ${n2(f[1])} (range against should-cost ${pc(r.range[0])} to ${pc(r.range[1])})`; };
const ABOVE = new Set(["Push", "Ask break-up, above range"]);
// a purchase order whose PLM pattern says print, costed with printing (decided on 30 Nov 2026): its route marked so in the list
// ("Printed*", "Yarn Dyed + print") and a short line on a phone's row, the reason on hover or a tap (the cold review of 9aa559a)
const routeMark = r => !r.route_note ? (r.route || "") : r.route === "Printed" ? "Printed*" : `${r.route} + print`;
const routeShort = r => !r.route_note ? "" : r.route === "Printed" ? "Costed as Printed: its pattern says print" : `Costed as ${r.route} with printing: its pattern says print`;
/* A phone's compact rows (package E) are, since IA v3 part G12, the cards of picture 08 (rcPhoneCards, below); "Detailed" in
   ⋮ gives package A's cards back, "Table" the table. */
function cardView(rows) {
  if (phone() && density() === "compact") return rcPhoneCards(rows);          // IA v3 part G12: picture 08's cards
  const shown = rows.slice(0, state.shown);
  const grid = h("div", { class: "cards", style: { gridTemplateColumns: `repeat(auto-fill, minmax(${Math.round(state.cardSize * 1.3)}px, 1fr))` } }, shown.map(r => {
    const k = keyOf(r), ck = h("input", { type: "checkbox", class: "cb", "aria-label": `Select ${r.code}` }); ck.checked = state.selection.has(k);
    ck.addEventListener("change", () => { ck.checked ? state.selection.add(k) : state.selection.delete(k); render(); });
    const tick = h("label", { class: "ck", onclick: e => e.stopPropagation() }, ck);           // its own 44 px target
    const fair = shouldRangeWords(r), working = r.band === "Working it out";
    // a row the tool is unsure of: its band's colour muted, its gap figures grey (the cold review of 9c19945)
    const soft = !!r.trust && !isFirm(r);
    const bar = tipOn(h("div", { class: "bar" + (soft ? " soft" : ""), tabindex: "0", style: { background: BAND_COLOR[r.band] || "#B9BEC7" } }), r.band + (fair ? `: ${fair}` : "") + (soft ? " (tool unsure)" : ""));
    const costed = r.should !== null && r.should !== undefined, priced = r.price !== null && r.price !== undefined && r.price !== "";
    const month = r.source === "Purchase orders" && r.rates && r.rates.label ? r.rates.label : "";
    const fg = typeof RP_PURCH !== "undefined" ? RP_PURCH.cell(r) : "";
    const card = h("div", { class: "card" + (state.selection.has(k) ? " picked" : ""), "data-key": k, role: "link", tabindex: "0", "aria-label": `Open ${r.code}`, onclick: () => openDetail(r), onkeydown: e => { if (e.key === "Enter" && e.target === card) openDetail(r); } },
      h("div", { class: "img", style: { background: (ROUTE_COLOR[r.route] || "#B9BEC7") + "22" }, html: svg("fabric") }), bar,
      h("div", { class: "txt" }, h("div", { class: "ctop" }, h("button", { type: "button", class: "code", onclick: e => { e.stopPropagation(); openDetail(r); } }, r.code), h("span", { class: "csup" }, millButton(r))),
        r.description ? h("div", { class: "desc2", title: r.description }, r.description) : null,
        r.shared_by ? h("div", { class: "fig" }, sharedChip(r)) : null,
        h("div", { class: "figs" }, fig(priceWord(r) + " Rs/m", priced ? n2(r.price) : "no price"), fig(r.basis_label === "should-cost + freight" ? "Should-cost + freight" : "Should-cost", costed ? n2(r.should_delivered ?? r.should) : "not costed"),
          fig("Gap %", priced && costed ? pc(r.gap_pct) : "", ABOVE.has(r.band) && isFirm(r) ? "up" : soft ? "soft" : null),
          // "Overpaid" (in red) only where the tool is sure of the verdict; an unsure row's gap is just a gap (second review of package B)
          fig(r.source === "Purchase orders" ? (r.excess > 0 && isFirm(r) ? "Overpaid, Rs total" : "Gap Rs (total)") : "Gap Rs, total (quote)", priced && costed && r.excess !== null && r.excess !== undefined ? n0(r.excess) : "", ABOVE.has(r.band) && isFirm(r) ? "up" : soft ? "soft" : null)),
        h("div", { class: "fig meta" }, r.metres ? h("span", { class: "nw" }, `${n0(r.metres)} m`) : null, r.metres && month ? " · " : null, month ? h("span", { class: "nw" }, `order month ${month}`) : null),
        working ? null : h("div", { class: "fig range" }, r.replaced_words || r.duplicate_of ? r.replaced_words || "Duplicate of " + r.duplicate_of : [bandPill(r.band), chkTag(r), fair ? h("div", { class: "fairw" }, fair) : null]),
        r.trust && !working && !r.duplicate_of && !r.replaced_words ? h("div", { class: "fig trustl" }, trustBadge(r, true, true, true)) : null,
        r.route_note ? h("div", { class: "fig croute", title: r.route_note }, routeShort(r)) : null,
        fg ? h("div", { class: "fig fgline", onclick: e => e.stopPropagation() }, h("small", {}, "Fab group "), fg) : null,
        r.source === "Fabric list" && (r.items_group || r.fab_group) ? h("div", { class: "fig fgline", onclick: e => e.stopPropagation() }, h("small", {}, "Upload group "), h("span", { class: "fgcell" }, itemsGroupCell(r))) : null,
        val(r, "nego") ? h("div", { class: "fig nego" }, val(r, "nego")) : null),
      tick, h("button", { type: "button", class: "qv", onclick: e => { e.stopPropagation(); quickView(r); } }, "Quick view"));
    return card;
  }), !phone() || rows.length <= state.shown ? null : h("div", { class: "more" }, `Scroll for the next ${Math.min(CONFIG.pageSize, rows.length - state.shown)}…`));
  grid.addEventListener("scroll", () => { if (grid.scrollTop + grid.clientHeight > grid.scrollHeight - 80) more(rows.length); });
  return grid;
}
function renderSelbar() {
  const bar = $("#selbar"), n = state.selection.size, pend = Object.keys(state.pending).length;
  document.body.classList.toggle("selbar-on", !!(n || pend));
  if (!n && !pend) { bar.hidden = true; return; }
  bar.hidden = false;
  const picked = state.rows.filter(r => state.selection.has(keyOf(r)));
  // the selection's money: its total gap to should-cost and its metres (rows with both)
  const withGap = picked.filter(r => r.excess !== null && r.excess !== undefined), gapRs = withGap.reduce((a, r) => a + r.excess, 0), met = picked.reduce((a, r) => a + (r.metres || 0), 0);
  const actions = () => [
    { label: "Edit status", run: () => bulkEdit(picked) }, { label: "Share", run: () => share(picked) }, "-",
        { label: "Add to a saved search", run: () => addToSaved(picked) },
        { label: "Download selected", run: () => download("/api/costs/download", { keys: picked.map(keyOf), extra: extras(picked) }, "RightCost selected.xlsx").then(() => toast("Downloaded")).catch(err => toast(err.message, false)) },
        { label: picked.length === 1 ? "Open in Create cost" : "Open in Create cost (tick one)", run: () => picked.length === 1 ? openCostPopup(picked[0]) : toast("Tick one row to open it", false) },
        // Check the inputs (GP, 16 Dec 2026): the line's page with its panel open
        { label: picked.length === 1 ? "Check the inputs" : "Check the inputs (tick one)", run: () => picked.length === 1 && picked[0].source === "Fabric list" ? openCheck(picked[0]) : toast(picked.length === 1 ? "A purchase-order row has no inputs of its own to check" : "Tick one row to check its inputs", false) },
        !(can("page:pack") && calcShown()) ? null : { label: "Negotiation pack for the ticked rows", run: () => moreAction("Negotiation pack", picked) },
        picked.length !== 2 || !rcTabShown(CONFIG.modules.costs.tabs.find(t => t[0] === "compare") || ["compare", "", { soon: true }]) ? null : { label: "Compare the two ticked", run: () => moreAction("Compare", picked) },
        !can("do:draft") ? null : { label: "Draft a message to the mill on the ticked rows", run: () => draftDialog({ type: "rows", keys: picked.map(keyOf) }, [...new Set(picked.map(r => r.supplier).filter(Boolean))][0] || "the mill", (picked.find(r => r.mill) || {}).mill) },
        !can("do:mark_seen") ? null : { label: "Mark quote alerts seen (for everyone)", run: () => { const ids = picked.filter(r => val(r, "has_alert") === "Yes").map(r => r.id); if (!ids.length) return toast("None of the ticked rows has a quote alert to look at", false); markSeen(ids); } },
        !can("do:mark_seen") ? null : { label: "Bring back quote alerts marked seen", run: () => { const ids = picked.filter(r => val(r, "has_alert") === "Seen").map(r => r.id); if (!ids.length) return toast("None of the ticked rows has an alert marked seen", false); markSeen(ids, true); } },
        // an Admin shares the ticked Right cost lines with people, to look at (GP, 17 Dec 2026; rules/line_share.py)
        !can("do:share_lines") ? null : "-",
        !can("do:share_lines") ? null : { label: "Share with…", run: () => shareLines(picked) },
        !can("do:share_lines") ? null : { label: "Stop sharing…", run: () => shareLines(picked, true) },
        // an admin's Delete forever (GP, 15-16 Dec 2026): the ticked Right cost lines, one click; a purchase-order row goes with its purchase file
        !RP.kit.mayDeleteForever() ? null : "-",
        !RP.kit.mayDeleteForever() ? null : { label: "Delete forever", run: () => deleteLines(picked) },
      ].filter(Boolean);
  const narrow = phone() || innerWidth < 900;
  fill(bar,
    n ? [tipOn(h("button", { type: "button", class: "clear", "aria-label": "Clear the selection", onclick: () => { state.selection.clear(); render(); } }, h("span", { class: "box" }, "✓")), "Clear the selection"),
      h("span", { class: "n" }, String(n)), h("span", { class: "lbl" }, narrow ? "selected" : n === 1 ? "row selected" : "rows selected"),
      withGap.length ? h("span", { class: "lbl selsum" }, h("span", { class: "nw" }, `Gap Rs ${n0(gapRs)}`), h("span", { class: "nw selm" }, ` · ${n0(met)} m`)) : null] : null,
    pend ? h("span", { class: "lbl", style: "margin-left:8px" }, `${pend} unsaved`) : null,
    pend ? h("button", { type: "button", class: "btn fill", onclick: saveEdits }, "Save") : null,
    pend ? h("button", { type: "button", class: "btn", onclick: () => { state.pending = {}; render(); } }, "Discard") : null,
    h("span", { class: "spacer" }),
    n ? [narrow ? null : [h("button", { type: "button", class: "btn", onclick: () => bulkEdit(picked) }, "Edit"), h("button", { type: "button", class: "btn", onclick: () => share(picked) }, "Share")],
      ib("dots", "Actions on the selected rows", e => menu(e.currentTarget, narrow ? actions() : actions().slice(3), { right: true }))] : null);
}
/* Right cost lines shared to look at (GP, 17 Dec 2026; rules/line_share.py): an Admin ticks lines, ⋮ › "Share with…" picks
   people on Users and roles; "Stop sharing…" lists who the ticked lines are shared with, untick to stop. The person sees the
   line marked "Shared by <Admin>" and may not change it (the server refuses). */
const sharedChip = r => r.shared_by ? tipOn(h("span", { class: "rc-shared" }, `Shared by ${r.shared_by}`), "Shared with you to look at: only its owner or an Admin can change it") : null;
async function shareLines(picked, stop) {
  const keys = picked.filter(r => r.source === "Fabric list" && r.id).map(keyOf);
  if (!keys.length) return toast("None of the ticked rows is a Right cost line: a purchase-order row is everyone's already", false);
  let d;
  try { const res = await fetch("/api/lines/shares?keys=" + encodeURIComponent(keys.join(","))); d = await res.json(); if (!res.ok) throw new Error(d.detail || res.statusText); }
  catch (e) { return toast(e.message, false); }
  if (d.note) return toast(d.note, false);
  const now = {};
  for (const k of keys) for (const x of (d.shares[k] || [])) now[x.email] = (now[x.email] || 0) + 1;
  const people = stop ? d.people.filter(p => now[p.email]).concat(Object.keys(now).filter(e => !d.people.some(p => p.email === e)).map(e => ({ email: e, name: "" })))
    : d.people.filter(p => p.role !== "Admin");
  const n = keys.length, lines = `${n} ${n === 1 ? "line" : "lines"}`;
  if (stop && !people.length) return toast(`The ticked ${n === 1 ? "line is" : "lines are"} not shared with anyone`, false);
  if (!stop && !people.length) return toast("Nobody on Users and roles to share with: add people there first", false);
  const boxes = people.map(p => { const cb = h("input", { type: "checkbox", value: p.email }); cb.checked = !!stop;
    return [cb, h("label", { class: "rc-share-p" }, cb, h("span", { class: "rc-share-n" }, p.name || p.email), p.name ? h("span", { class: "rc-share-e" }, p.email) : null,
      !stop && now[p.email] ? h("span", { class: "rc-share-e" }, now[p.email] === n ? "already shared" : `shared ${now[p.email]} of ${n}`) : null,
      stop && now[p.email] < n ? h("span", { class: "rc-share-e" }, `${now[p.email]} of ${n}`) : null)]; });
  const dlg = dialog(stop ? `Stop sharing ${lines}` : `Share ${lines} with…`,
    [h("p", { class: "sub" }, stop ? "Untick a person to stop sharing the ticked lines with them." : "They see the lines to look at only; they cannot change them."),
      h("div", { class: "rc-share-list" }, boxes.map(b => b[1]))],
    [h("button", { type: "button", class: "btn", onclick: () => dlg.remove() }, "Cancel"), h("button", { type: "button", class: "btn fill", onclick: async () => {
      const emails = boxes.filter(([cb]) => stop ? !cb.checked : cb.checked).map(([cb]) => cb.value);
      if (!emails.length) return toast(stop ? "Untick the people to stop sharing with" : "Tick the people to share with", false);
      try {
        const res = await fetch(stop ? "/api/lines/unshare" : "/api/lines/share", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ keys, emails }) });
        const out = await res.json(); if (!res.ok) throw new Error(out.detail || res.statusText);
        if (typeof SHARES === "object") for (const k of keys) delete SHARES[k];
        dlg.remove(); toast(out.words);
      } catch (e) { toast(e.message, false); }
    } }, stop ? "Stop sharing" : "Share")]);
  dlg.classList.add("rc-share-dlg");
}
// an admin's Delete forever of the ticked Right cost lines (rules/delete_forever.py): the lines themselves, their steps, status
// and quote history; a purchase-order row is not a line (it goes with its purchase file), so it is left as it is and said
async function deleteLines(picked) {
  const ids = picked.filter(r => r.source === "Fabric list" && r.id).map(r => String(r.id));
  if (!ids.length) return toast("None of the ticked rows is a Right cost line: a purchase-order row goes with its purchase file", false);
  try {
    await RP.kit.deleteForever("line", ids);
    const left = picked.length - ids.length;
    if (left) toast(`${left} purchase-order ${left === 1 ? "row was" : "rows were"} left: ${left === 1 ? "it goes" : "they go"} with ${left === 1 ? "its" : "their"} purchase file`);
    state.selection.clear(); await load(); render();
  } catch (e) { toast(e.message, false); }
}
// ------------------------------------------------------------------ status and remarks: kept on the server (rules/items.py)
// Each fabric's status and remarks, everyone's the same, with who changed them and when. Until 30 Nov 2026 they were
// kept in each browser (localStorage "rc-edits"): those are moved to the server once, the next time Right cost opens,
// never over a value the server already holds; the browser keeps its copy as "rc-edits-moved" so nothing is lost.
async function putItems(changes, fromBrowser, undoing) {
  if (!Object.keys(changes).length) { toast("Nothing to save", false); return false; }
  // what each fabric held before, for Undo (package E): the server's values, put back as they were
  const before = {}; for (const k of Object.keys(changes)) { const e = state.edits[k] || {}; before[k] = { status: e.status || "", remarks: e.remarks || "" }; }
  try {
    const res = await fetch("/api/item-status", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ changes, from_browser: !!fromBrowser }) });
    if (!res.ok) throw new Error((await res.json().catch(() => ({}))).detail || res.statusText);
    const d = await res.json(); state.edits = d.items || {}; state.itemLog = {};
    if (!fromBrowser) { for (const k of d.changed) { const r = state.rows.find(x => keyOf(x) === k), e = state.edits[k] || {}; addLog(`${r ? r.code : k}: status ${e.status || "Not started"}${e.remarks ? `, remarks "${e.remarks}"` : ""}`, true); } const n = d.changed.length;
      toast(undoing ? (n ? "Undone: status and remarks as they were" : "Nothing changed") : n ? `Saved for everyone${n > 1 ? ` (${n.toLocaleString("en-IN")} fabrics)` : ""}` : "Nothing changed", true,
        n && !undoing ? { undo: () => putItems(Object.fromEntries(d.changed.map(k => [k, before[k]])), false, true) } : undefined);
      render(); }
    return d;
  } catch (e) { toast("Not saved: " + e.message, false); return false; }
}
async function loadItemLog(k) {
  state.itemLog = state.itemLog || {}; state.itemLog[k] = null;          // asked for: not asked again while it comes
  // only the latest request's answer counts: an older one (asked before a change was saved) may come back after it
  const ask = loadItemLog.n = (loadItemLog.n || 0) + 1;
  let log = [];
  try { const d = await (await fetch("/api/item-status/log?key=" + encodeURIComponent(k))).json(); log = d.log || []; } catch (e) { /* none */ }
  if (ask !== loadItemLog.n) return;
  state.itemLog = state.itemLog || {}; state.itemLog[k] = log;
  if (state.detail && state.detail.key === k && state.detail.tab === "log") render();
}
async function loadItems(init) {          // init: the shell's own look every 30 s marks its request (web/rightcost.js POLL)
  await RPA.ready; if (!can("page:rightcost")) return;
  try {
    const was = JSON.stringify(state.edits), d = await (await fetch("/api/item-status", init)).json(); state.edits = d.items || {};
    const mine = store.get("edits", null);
    if (mine && Object.keys(mine).length && can("do:record_steps")) {
      const changes = {};
      for (const [k, e] of Object.entries(mine)) if (e && (e.status || e.remarks)) changes[k] = { status: e.status || "", remarks: e.remarks || "" };
      const moved = Object.keys(changes).length ? await putItems(changes, true) : { changed: [], kept: [] };
      if (moved) {
        store.set("edits-moved", { at: new Date().toISOString(), values: mine, moved: moved.changed, kept: moved.kept });
        try { localStorage.removeItem("rc-edits"); } catch (e) { /* kept as it was */ }
        if (moved.changed.length || moved.kept.length) toast(`Status and remarks kept in this browser: ${moved.changed.length} moved to the server` + (moved.kept.length ? `; ${moved.kept.length} not moved, as the server already had a value for those fabrics (this browser's copy is kept)` : ""), !moved.kept.length);
      }
    }
    if (was !== JSON.stringify(state.edits) && !state.frame && !document.querySelector(".grid td.edit select, .grid td.edit input")) render();
  } catch (e) { /* the next opening will try again */ }
}
function bulkEdit(picked) {
  const st = h("select", {}, h("option", { value: "" }, "(leave as it is)"), STATUS.map(o => h("option", {}, o))), rem = h("input", { type: "text", placeholder: "Leave blank to keep each row's remarks" });
  const d = dialog(`Edit ${picked.length} ${picked.length === 1 ? "item" : "items"}`, [h("label", { class: "row" }, "Status"), st, h("label", { class: "row" }, "Remarks"), rem, h("p", { class: "sub" }, "Kept on the server: everyone sees the same, with who changed it and when. Costing figures cannot be edited here; open a fabric in Create cost to change its choices.")],
    [h("button", { type: "button", class: "btn", onclick: () => d.remove() }, "Cancel"), h("button", { type: "button", class: "btn fill", onclick: async () => {
      const changes = {};
      for (const r of picked) { const e = {}; if (st.value) e.status = st.value; if (rem.value.trim()) e.remarks = rem.value.trim(); if (Object.keys(e).length) changes[keyOf(r)] = e; }
      if (await putItems(changes)) d.remove();
    } }, "Save")]);
}
function share(picked) {
  const msg = h("textarea", { rows: "4" }, `${picked.length} fabrics from Right cost: ${picked.map(r => r.code).join(", ")}`);
  const d = dialog("Share", [h("p", { class: "sub" }, "There are no user accounts in RightPrice to send to. Copy the codes and paste them where you need them; Exact Search finds them again."), msg],
    [h("button", { type: "button", class: "btn", onclick: () => d.remove() }, "Close"), h("button", { type: "button", class: "btn fill", onclick: async () => { try { await navigator.clipboard.writeText(msg.value); toast("Copied"); } catch (e) { msg.select(); toast("Select and copy the text", false); } } }, "Copy")]);
}
function saveEdits() {
  const changes = Object.assign({}, state.pending);
  putItems(changes).then(ok => { if (ok) { for (const k of Object.keys(changes)) delete state.pending[k]; render(); } });
}
function moreAction(a, rows) {
  if (a === "Upload quotes") return calcUpload();          // part F2: Right cost is the Calculator
  if (a === "Uploads" || a === "Quote uploads") { location.hash = "#uploads"; return; }
  if (a === "Download Excel") return download("/api/costs/download", { keys: rows.map(keyOf), extra: extras(rows) }, "RightCost.xlsx").then(() => toast("Excel downloaded")).catch(e => toast(e.message, false));
  const tab = { "Create cost": "cost", "Compare": "compare", "Negotiation pack": "pack" }[a];
  if (tab === "pack") {
    // the pack is made from the fabric list (mill sheets): ticked fabric-list rows go with it
    const ids = state.rows.filter(r => r.source === "Fabric list" && state.selection.has(keyOf(r)) && r.id).map(r => r.id);
    if (state.selection.size && !ids.length) return toast("The pack is made from fabric-list rows (mill sheets); none of the ticked rows is one. Untick them for the whole list", false);
    try { if (ids.length) sessionStorage.setItem("rp-pack-ids", JSON.stringify(ids)); else sessionStorage.removeItem("rp-pack-ids"); } catch (e) { /* no handover */ }
  }
  if (tab === "compare") {
    const ticked = state.rows.filter(r => state.selection.has(keyOf(r)));
    const listed = ticked.filter(r => r.source === "Fabric list" && r.id);
    try { if (listed.length === 2) sessionStorage.setItem("rp-compare-ids", JSON.stringify(listed.map(r => r.id))); else sessionStorage.removeItem("rp-compare-ids"); } catch (e) { /* no handover */ }
    if (ticked.length && listed.length !== 2) return toast("Compare takes exactly two fabric-list rows. To compare a purchase order, open it in Create cost and press Add to list first", false);
  }
  if (tab) openPopup(tab);
}

// ================================================================== IA v3 part G (GP, 9 Dec 2026): Costing view and List view
/* The view menu's first two entries set the table's columns, with no filter (part G5):
   - Costing view (picture 04): Fabric (pinned: the code and the name; a grey line of warp × weft counts · EPI × PPI · route),
     the eight cost groups under one light aqua band (hover: "Cost break-up, Rs per metre"), Should-cost (its second line
     "<should-cost + freight> with freight" where the lane's freight is set, GP's answer 12), Quoted (the mill under it), Gap %,
     Gap Rs (total) and Verdict (Firm or Tool unsure under it). Every other column is in the Columns panel, unticked.
   - List view (picture 05): the fabric code (pinned), the quote template's columns in its order (GET /api/costs/template,
     asked only while List view is shown), then the break-up, should-cost, should-cost + freight, the quote, the gap and the
     verdict. A column empty on every row shown is hidden, as before.
   Each view keeps its own column choices in this browser (rc-colOrder:costing, rc-colHidden:list ...: rcColKey); a saved
   view keeps its filters and shows the columns of the last of the two used (Costing view at first). Everyone starts from the
   Costing view: the column choices kept before IA v3 are dropped once (GP's answer 13). Layout only: every figure is the
   server's, as before. */
const RC_VIEWS = { costing: "Costing view", list: "List view" };
const rcView = () => state.rcView === "list" ? "list" : "costing";
const rcColKey = k => `${k}:${rcView()}`;
// the cost groups' words on the table (GET /api/costs/groups gives them in COST_GROUPS' order)
// Stage 4 (GP, 16 Dec 2026): the wastage group (weaving and final process wastage) reads "Wastage"
const RC_GROUP_HEADS = ["Yarn", "Yarn dyeing", "Sizing & weaving", "Dyeing & finishing", "Wastage", "Overhead", "Margin", "Upcharges"];
const RC_GROUP_WIDTHS = [52, 52, 64, 66, 66, 70, 56, 78];          // each header's longest word whole at 1366 x 900 (part G8)
// the quote template's columns in its order after the fabric code (masters.TEMPLATE_COLUMNS, then rules/calculator.py
// TEMPLATE_EXTRA; the code and the quoted price are the list's own columns): rules/fabric_detail.py template_columns
const RC_TEMPLATE = ["Description", "Supplier", "Route", "Weave", "Pattern", "Finish", "Warp yarn", "Weft yarn", "Count system", "Warp count",
  "Weft count", "Warp yarn dyeing", "Weft yarn dyeing", "Warp dyed %", "Weft dyed %", "Piece shade", "EPI", "PPI", "Finished width (in)", "Reed space (in)", "Loom type", "Mill tier",
  "Order size", "Print method", "Print ground", "Dobby shafts", "Top beam", "Weft (yarn dyed)", "Rate card quantity", "Warp yarn price override",
  "Weft yarn price override", "Weaving rate override (Rs/pick)", "Extra charge (Rs/m)", "Order quantity (m)", "Receiving plant", "Price unit",
  "GST included", "Freight included"];
const RC_TEMPLATE_NUM = new Set(["Warp count", "Weft count", "Warp dyed %", "Weft dyed %", "EPI", "PPI", "Finished width (in)", "Reed space (in)", "Dobby shafts", "Warp yarn price override",
  "Weft yarn price override", "Weaving rate override (Rs/pick)", "Extra charge (Rs/m)", "Order quantity (m)"]);
const RC_TEMPLATE_WIDE = { Description: 170, Supplier: 160, Route: 120, Weave: 116, "Piece shade": 110, "Loom type": 110, "Mill tier": 100, Finish: 120, "Warp yarn": 120, "Weft yarn": 120, "Order size": 120, "Rate card quantity": 130 };
// the list's columns a template column shows in List view (not offered twice in its Columns panel)
const RC_IN_TEMPLATE = new Set(["description", "supplier", "route", "weave", "finish", "pattern", "warp", "weft", "epippi", "width", "order_size", "metres"]);

// the figures asked of the server for the views, each once per reading of the list: the cost groups (both views and the
// phone's cards; the cache FE-Shell's costGroup keeps) and the template's values (List view only)
const rcTpl = { rows: null, data: null, asking: false };
// an answer that comes once the person has gone to another page redraws nothing there (that page asks for its own data)
const rcRedraw = () => { if (!state.users && !state.frame && !state.supplier && !state.page && !state.detail) render(); };
function rcGroups() {
  if (cgMemo.rows !== state.rows && !cgMemo.asking && state.rows.length) {
    cgMemo.asking = true; const rows = state.rows;
    fetch("/api/costs/groups").then(x => x.ok ? x.json() : null).then(d => { cgMemo.rows = rows; cgMemo.data = d && d.rows || {}; cgMemo.asking = false; rcRedraw(); })
      .catch(() => { cgMemo.rows = rows; cgMemo.data = {}; cgMemo.asking = false; });
  }
  return cgMemo.data;          // the last answer while the list's next reading is asked for: no blank flash on each refresh
}
const rcGroup = (r, i) => { const d = rcGroups(), g = d && d[keyOf(r)]; return g ? g[i] : null; };
function rcTemplate(r, col) {
  if (rcTpl.rows !== state.rows && !rcTpl.asking && state.rows.length && rcView() === "list") {
    rcTpl.asking = true; const rows = state.rows;
    fetch("/api/costs/template").then(x => x.ok ? x.json() : null).then(d => { rcTpl.rows = rows; rcTpl.data = d && d.rows || {}; rcTpl.asking = false; rcRedraw(); })
      .catch(() => { rcTpl.rows = rows; rcTpl.data = {}; rcTpl.asking = false; });
  }
  const v = rcTpl.data && rcTpl.data[keyOf(r)];          // the last answer while the next is asked for
  return v && v[col] !== undefined ? v[col] : null;
}
// "Cotton 40S" -> "40S", "Cotton 2/80" -> "2/80", "Linen 40 Lea" -> "40 Lea": the count in a yarn's name
const rcCount = y => { const m = /(\d+(?:\/\d+)?(?:\s*(?:S|D|Lea|Nm|Ne))?)\s*$/i.exec(String(y || "").trim()); return m ? m[1] : String(y || ""); };
const rcConstruction = r => [r.warp || r.weft ? `${rcCount(r.warp)} × ${rcCount(r.weft)}` : "", r.epi ? `${n0(r.epi)} × ${n0(r.ppi)}` : ""].filter(Boolean).join(" · ");
const rcTrustWord = r => !r.trust || r.band === "Working it out" || r.duplicate_of || r.replaced_words ? "" : r.trust.level === "firm" ? "Sure" : "Not sure";          // Stage 4: plain words
// the gap's colour: above in red only where the tool is sure (as the cards: an unsure row's gap is just a gap)
const rcGapClass = r => r.gap_pct === null || r.gap_pct === undefined ? "" : !isFirm(r) ? " rc-soft" : r.gap_pct > 0 ? " rc-up" : r.gap_pct < 0 ? " rc-down" : "";

// the views' own cells
function rcFabricCell(r, c, cls, st) {
  const line2 = [rcConstruction(r), routeMark(r)].filter(Boolean).join(" · ");
  return h("td", { class: cls(c, "rc-fab"), style: st, title: [r.code, r.description, line2].filter(Boolean).join(" · ") },
    h("div", { class: "rc-l1" }, h("button", { type: "button", class: "code", onclick: () => openDetail(r) }, r.code), r.description ? h("span", { class: "rc-name" }, " " + r.description) : null),
    line2 ? h("div", { class: "rc-l2" }, line2) : null);
}
function rcShouldCell(r, c, cls, st) {
  const costed = r.should !== null && r.should !== undefined;
  // GP's answer 12: no second line where the lane's freight is not set
  const fr = costed && r.freight_set && r.should_delivered !== null && r.should_delivered !== undefined ? h("div", { class: "rc-l2" }, `${n2(r.should_delivered)} with freight`) : null;
  return h("td", { class: cls(c, "rc-should"), style: st }, costed ? h("b", {}, n2(r.should)) : "", fr);
}
function rcQuotedCell(r, c, cls, st) {
  const priced = r.price !== null && r.price !== undefined && r.price !== "";
  return h("td", { class: cls(c, "rc-two"), style: st, title: r.supplier || null }, priced ? h("div", {}, n2(r.price)) : "", r.supplier ? h("div", { class: "rc-l2" }, r.mill ? h("button", { type: "button", class: "code mill", onclick: e => { e.stopPropagation(); location.hash = "#supplier/" + encodeURIComponent(r.mill); } }, millName(r.supplier)) : millName(r.supplier)) : null);          // the mill opens its supplier page, as the Supplier column does
}
function rcGapCell(fmt) {
  return (r, c, cls, st) => { const v = val(r, c.id); return h("td", { class: cls(c, rcGapClass(r).trim()), style: st }, v === null || v === undefined || v === "" ? "" : fmt(v)); };
}
function rcVerdictCell(r, c, cls, st) {
  if (r.band === "Working it out") return h("td", { class: cls(c, "rc-verdict"), style: st });          // said once, above the list
  const off = r.replaced_words || r.duplicate_of;
  const pill = h("span", { class: "pill", title: off ? (r.replaced_words || "Same order as " + r.duplicate_of) + ": in no total (part P1: each mill's latest quote of a code counts)" : r.band === "Ask break-up" && r.why_unsure ? r.why_unsure.join("; ") : null },
    h("i", { style: { background: off ? "#B9BEC7" : BAND_COLOR[r.band] || "#B9BEC7" } }), h("span", { class: "pt" }, off ? r.replaced_words || "Duplicate of " + r.duplicate_of : r.band));
  const w = rcTrustWord(r);
  return h("td", { class: cls(c, "rc-verdict"), style: st, title: r.trust && w ? [plainTrust(r.trust.label)].concat(r.trust.reasons || []).join(". ") : null }, pill, w || chkFirst(r) ? h("div", { class: "rc-l2" + (chkFirst(r) ? " rc-chkl" : "") }, chkTag(r), w && chkFirst(r) ? " " : null, w) : null,
    r.shared_by ? h("div", { class: "rc-l2 rc-sharel" }, sharedChip(r)) : null);          // "Check first" ahead of the trust word; the two on two lines where they do not fit the 132 px side by side (nothing cut)
}
// a header's words wrap only at a space (part G8): each word kept whole
const rcHead = c => { const t = headOf(c); const words = typeof t === "string" ? t.split(" ").map((w, i) => [i ? " " : null, h("span", { class: "rc-w" }, w)]) : t;
  return c.id === "should" ? [words, h("span", { class: "rc-i", "aria-hidden": "true" }, "ⓘ")] : words; };          // the price basis behind the ⓘ (part G3)

// each view's columns: its own, in its order, then every other column of the list (unticked, in the Columns panel)
const RC_BASE = CONFIG.modules.costs.columns.slice();
const rcBase = id => RC_BASE.find(c => c.id === id);
const RC_BREAKUP_HELP = "Cost break-up, Rs per metre";
const rcGroupCols = () => RC_GROUP_HEADS.map((g, i) => ({ id: "cg" + i, header: g, width: RC_GROUP_WIDTHS[i], type: "num", fmt: n2, keep: true, band: true, value: r => rcGroup(r, i), help: RC_BREAKUP_HELP }));
const rcShouldHelp = () => "Should-cost: what the fabric should cost ex-mill, Rs a metre (the sum of the cost break-up). " +
  (CALC.data && CALC.data.basis ? CALC.data.basis.line : "Each quote is set against should-cost + freight.");
const rcVerdictCol = () => Object.assign({}, rcBase("band"), { header: "Verdict", width: 132, cap: 132, keep: true, cell: rcVerdictCell });          // dec11 C24: the pill puts its words on two lines inside 132 px
const rcGapCols = () => [Object.assign({}, rcBase("gap_pct"), { width: 64, keep: true, cell: rcGapCell(pc) }), Object.assign({}, rcBase("excess"), { width: 70, keep: true, cell: rcGapCell(n0) })];
const rcRest = (taken, skip) => RC_BASE.filter(c => !taken.has(c.id) && !skip.has(c.id) && c.type !== "status").map(c => Object.assign({}, c, { pinned: false, hidden: true }));
const rcStatusCol = () => Object.assign({}, rcBase("rowstatus"), { width: 18 });
const RC_COLS = {};
function rcColumns(view) {
  if (RC_COLS[view]) return RC_COLS[view];
  const should = Object.assign({}, rcBase("should"), { width: 96, keep: true });
  Object.defineProperty(should, "help", { get: rcShouldHelp, enumerable: true });          // the price basis, behind the header's ⓘ (part G3)
  let own;
  if (view === "list") {
    own = [rcBase("select"), Object.assign({}, rcBase("code"), { keep: true, width: 104 }),
      ...RC_TEMPLATE.map(t => ({ id: "t:" + t, header: t, width: RC_TEMPLATE_WIDE[t] || Math.max(84, Math.min(150, t.length * 7 + 20)), type: RC_TEMPLATE_NUM.has(t) ? "num" : null,
        fmt: RC_TEMPLATE_NUM.has(t) ? (v => v === null || v === undefined || v === "" ? "" : isFinite(Number(v)) ? Number(v).toLocaleString("en-IN", { maximumFractionDigits: 2 }) : String(v)) : null,
        ...(t === "Supplier" ? { fmt: v => v ? millName(v) : "" } : {}),          // the mill's name, as on the other views (the code kept stays in the export)
        value: r => rcTemplate(r, t), help: `${t}: as the quote template has it for the row` })),
      ...rcGroupCols(), should, Object.assign({}, rcBase("should_delivered"), { width: 112, keep: true }),
      Object.assign({}, rcBase("price"), { width: 84, keep: true }), ...rcGapCols(), rcVerdictCol()];
  } else {
    own = [Object.assign({}, rcBase("select"), { width: 30 }), { id: "fabric", header: "Fabric", width: 162, pinned: true, keep: true, value: r => r.code, cell: rcFabricCell,
        help: "The fabric code and its name; under them the warp × weft counts, EPI × PPI and the process. A click on the code opens the fabric" },
      ...rcGroupCols(), Object.assign(should, { width: 114, cell: rcShouldCell }), Object.assign({}, rcBase("price"), { width: 100, cap: 100, keep: true, cell: rcQuotedCell }), ...rcGapCols(), rcVerdictCol()];
    Object.defineProperty(own[1], "width", { get: () => phone() ? 136 : 162, enumerable: true });          // a phone's frozen Fabric column stays narrow (package E)
  }
  const taken = new Set(own.map(c => c.id));
  const skip = new Set(view === "list" ? RC_IN_TEMPLATE : ["code"]);
  RC_COLS[view] = [...own, ...rcRest(taken, skip), rcStatusCol()];
  return RC_COLS[view];
}
const rcTableClass = () => "rc-v-" + rcView();          // table.grid.rc-v-costing / rc-v-list (web/pages/rightcost-list.css)
Object.defineProperty(CONFIG.modules.costs, "columns", { configurable: true, get: () => rcColumns(rcView()) });
// the column choices of the view shown, as kept in this browser
function rcLoadCols() {
  state.colOrder = keptIds(store.get(rcColKey("colOrder"), null), null);
  state.colHidden = new Set(keptIds(store.get(rcColKey("colHidden"), []), []));
  state.colShown = new Set(keptIds(store.get(rcColKey("colShown"), []), []));
  state.colWidth = keptWidths(store.get(rcColKey("colWidth"), {}));
}
(function rcViewsStart() {
  // GP's answer 13: everyone starts from picture 04's Costing view; the column choices kept before are dropped, once
  if (!store.get("viewsV3", false)) {
    for (const k of ["colOrder", "colHidden", "colShown", "colWidth"]) { try { localStorage.removeItem("rc-" + k); } catch (e) { /* nothing kept */ } }
    store.set("viewsV3", true);
  }
  state.rcView = store.get("rcView", "costing") === "list" ? "list" : "costing";
  rcLoadCols();
})();
// Costing view or List view picked in the view menu: its columns, and no filter (part G5)
function rcPickView(v) {
  state.rcView = v === "list" ? "list" : "costing"; store.set("rcView", state.rcView); rcLoadCols();
  document.querySelectorAll(".colpanel").forEach(e => e.remove());
  if (state.view !== "list" && !phone()) { state.view = "list"; store.set(viewKey(), "list"); }          // the two views are the table's
  applySaved(CONFIG.modules.costs.savedSearches[0]);
}
// the view menu (picture 05): Costing view, List view, a line, then the saved views and the person's own
// a built-in view shows its viewLabel where it has one (Stage 4: "Firm verdicts only" reads "Sure verdicts only"); its name stays its key
const rcViewLabel = x => x.viewLabel || x.name;
const rcViewName = () => { if (state.saved === "Default") return RC_VIEWS[rcView()]; const x = CONFIG.modules.costs.savedSearches.find(v => v.name === state.saved); return x ? rcViewLabel(x) : state.saved; };
function rcViewMenu(anchor) {
  const mod = CONFIG.modules.costs, plain = state.saved === "Default";
  menu(anchor, [{ label: RC_VIEWS.costing, on: plain && rcView() === "costing", run: () => rcPickView("costing") },
    { label: RC_VIEWS.list, on: plain && rcView() === "list", run: () => rcPickView("list") }, "-",
    ...[...mod.savedSearches.slice(1), ...state.userSearches].map(x => ({ label: rcViewLabel(x), on: state.saved === x.name, run: () => applySaved(x) })),
    ...(state.userSearches.length ? ["-", { label: "Delete a saved search…", run: deleteSaved }] : [])], { title: "Views" });
}

/* A phone's cards (part G12, picture 08; GP's answer 11): one card per fabric: the code and the name with the should-cost on
   the right; the construction and the mill with "<should-cost + freight> with freight"; Quoted, the gap in Rs a metre and %
   and the verdict; "Tool unsure: why" in grey on an unsure card; a thin bar of the eight cost groups, their colour key once
   above the cards. A tap opens the fabric. */
const rcGroupKey = () => h("div", { class: "rc-key", role: "note", "aria-label": "The colours of the cost groups" }, RC_GROUP_HEADS.map((g, i) => h("span", { class: "rc-keyi" }, h("i", { class: "rc-cg" + i }), g)));
function rcGroupBar(r) {
  const g = rcGroups(), v = g && g[keyOf(r)], tot = v ? v.reduce((a, x) => a + (x > 0 ? x : 0), 0) : 0;
  if (!tot) return null;
  return h("div", { class: "rc-bar", role: "img", "aria-label": "Cost break-up: " + v.map((x, i) => `${RC_GROUP_HEADS[i]} ${n2(x)}`).join(", ") },
    v.map((x, i) => x > 0 ? h("i", { class: "rc-cg" + i, style: { width: (x / tot * 100).toFixed(2) + "%" } }) : null));
}
function rcPhoneCards(rows) {
  const shown = rows.slice(0, state.shown);
  return h("div", { class: "rc-cards" }, rcGroupKey(), h("div", { class: "crows rc-crows", role: "list" }, shown.map(r => {
    const costed = r.should !== null && r.should !== undefined, priced = r.price !== null && r.price !== undefined && r.price !== "";
    const working = r.band === "Working it out", unsure = r.trust && !working && !r.duplicate_of && !r.replaced_words && r.trust.level !== "firm";
    const gap = priced && costed && r.gap !== null && r.gap !== undefined ? h("span", { class: "rc-gap" + rcGapClass(r) }, (r.gap > 0 ? "+" : r.gap < 0 ? "−" : "") + n2(Math.abs(r.gap)) + " ", h("small", {}, `(${pc(r.gap_pct)})`)) : null;
    const verdict = working ? h("span", { class: "cmuted" }, "Verdict being worked out") : r.replaced_words || r.duplicate_of ? h("span", { class: "cmuted" }, r.replaced_words || "Duplicate of " + r.duplicate_of) : bandPill(r.band);
    // a tick box of its own, 44 px, as the compact rows had (the ticked rows' bar: the pack, Compare); a tap elsewhere opens the fabric
    const k = keyOf(r), ck = h("input", { type: "checkbox", class: "cb", "aria-label": `Select ${r.code}` }); ck.checked = state.selection.has(k);
    ck.addEventListener("change", () => { ck.checked ? state.selection.add(k) : state.selection.delete(k); render(); });
    return h("div", { class: "crow rc-card" + (state.selection.has(k) ? " picked" : ""), role: "listitem", "data-key": k },
      h("label", { class: "ck", onclick: e => e.stopPropagation() }, ck),
      h("div", { class: "ctext rc-text", role: "link", tabindex: "0", "aria-label": `Open ${r.code}`, onclick: () => openDetail(r), onkeydown: e => { if (e.key === "Enter") openDetail(r); } },
        h("div", { class: "c1 rc-c1" }, h("span", { class: "rc-id" }, h("b", { class: "ccode" }, r.code), r.description ? h("span", { class: "rc-name" }, " " + r.description) : null), chkTag(r), h("b", { class: "rc-sh" }, costed ? n2(r.should) : "not costed")),          // "Check first" on the first line, beside should-cost: no line of its own (package E: compact cards keep their height)
        h("div", { class: "c2 rc-c2" }, h("span", { class: "rc-id" }, [rcConstruction(r), r.supplier ? millName(r.supplier) : ""].filter(Boolean).join(" · ")), sharedChip(r),
          costed && r.freight_set && r.should_delivered !== null && r.should_delivered !== undefined ? h("span", { class: "rc-fr" }, `${n2(r.should_delivered)} with freight`) : null),
        h("div", { class: "c3 rc-c3" }, h("span", { class: "rc-id" }, `${priceWord(r)} ${priced ? n2(r.price) : "no price"} `, gap), verdict),
        unsure ? h("div", { class: "c4 rc-c4" }, plainTrust(r.trust.label || "Tool unsure")) : null,          // GP's answer 11: "Not sure: why" (Stage 4's words)
        r.route_note ? h("div", { class: "rc-c4 rc-route", title: r.route_note }, routeShort(r)) : null,
        rcGroupBar(r)));
  }), rows.length <= state.shown ? null : h("div", { class: "more" }, `Scroll for the next ${Math.min(CONFIG.pageSize, rows.length - state.shown)}…`)));
}

/* Check the inputs (GP, 16 Dec 2026, Stage 2): a line whose quote is more than 10% above or below its should-cost, and not
   closed, is marked "Check first" (the rule is the server's: rules/check_inputs.py, GET /api/check-inputs), with a built-in
   view "To check"; its fabric page has the panel (web/pages/rightcost-item.js checkPanel). Asked once per reading of the list
   (as the cost groups are), and again after a close; each row then carries to_check "Check first" or "" for the filter. */
const CHK = { rows: null, data: null, asking: false };
const CHK_WORD = "Check first";
function chkMarks(fresh) {
  if ((fresh || CHK.rows !== state.rows) && !CHK.asking && state.rows.length && can("page:rightcost")) {
    CHK.asking = true; const rows = state.rows;
    if (CHK.data && CHK.tagged !== rows) chkTag2(rows);          // the last answer on the new rows while the next is asked for
    fetch("/api/check-inputs").then(x => x.ok ? x.json() : null).then(d => { CHK.asking = false; CHK.rows = rows; if (d) CHK.data = d; chkTag2(rows); rcRedraw(); if (state.detail) render(); })
      .catch(() => { CHK.asking = false; CHK.rows = rows; });
  }
  return CHK.data;
}
function chkTag2(rows) {
  CHK.tagged = rows; const set = new Set((CHK.data || {}).to_check || []);
  for (const r of rows) r.to_check = set.has(keyOf(r)) ? CHK_WORD : r.source === "Fabric list" ? "" : undefined;
}
// a close's answer (POST /api/check-inputs/close answers the marks again)
function chkTake(d) { if (!d) return; CHK.data = d; CHK.rows = state.rows; chkTag2(state.rows); }
const chkFirst = r => { const d = chkMarks(); return !!d && (d.to_check || []).includes(keyOf(r)); };
const chkTag = r => chkFirst(r) ? tipOn(h("span", { class: "chk-tag" }, CHK_WORD), "The quote is more than 10% above or below should-cost: check the inputs on its page") : null;
(function chkView() {
  const mod = CONFIG.modules.costs;
  if (!mod._filterAttrs.some(a => a.id === "to_check")) mod._filterAttrs.push({ id: "to_check", label: "Check the inputs" });
  // a built-in view, never pruned (GP, 7 Dec 2026): with no line to check it shows 0 records
  if (!mod.savedSearches.some(x => x.name === "To check")) mod.savedSearches.splice(1, 0, { name: "To check", filters: { to_check: [CHK_WORD] } });
})();
