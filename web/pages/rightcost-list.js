/* Right cost: the list page (toolbar, chips, the rows' body, loading, empty and error states, compact rows and
   cards, the selection bar, status and remarks kept on the server, the More actions). Split from web/rightcost.js on
   1 Dec 2026, moved as it was. */
"use strict";
const moreMenu = rows => e => menu(e.currentTarget, [...CONFIG.modules.costs.moreActions.map(a => ({ label: a, run: () => moreAction(a, rows) })),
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
    { label: "Table", on: state.view === "list", run: () => setView("list") }] : [])].filter(Boolean), { right: true, title: "More" });
// the list as shown, for Export: the headings and each row's cells as the table shows them (a figure as its number)
function shownTable(rows) {
  const cols = columns(rows).filter(c => !["select", "status", "thumb"].includes(c.type));
  const cellText = (r, c) => {
    if (c.type === "num") { const v = c.value ? c.value(r) : r[c.id]; return v === null || v === undefined || v === "" || !isFinite(Number(v)) ? null : Number(v); }
    if (c.type === "edit-dd" || c.type === "edit-text") return String(val(r, c.id) || "");
    const td = cellFor(r, c, () => "", () => null, null);
    return (td.textContent || "").replace(/\s+/g, " ").trim();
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
  if (state.loaded && !state.rows.length && !state.loadError) return h("div", { class: "toolbar rctool" }, h("span", { class: "spacer" }), ib("dots", "More", moreMenu(rows)));
  const mod = CONFIG.modules.costs, s = state.search, st = sortState(), items = state.tab === "items";
  const input = h("input", { class: "search", id: "search", type: "search", enterkeyhint: "search", placeholder: phone() ? "Search" : "Search code, name, supplier or Fab group", value: s.text, "aria-label": "Search code, name, supplier or Fab group" });
  input.addEventListener("input", () => { s.text = input.value; });
  input.addEventListener("keydown", e => { if (e.key === "Enter") runSearch(s.mode); });
  input.addEventListener("paste", e => { const t = e.clipboardData.getData("text"); if (/[\n\t]/.test(t)) { e.preventDefault(); s.text = terms(t).join(", "); input.value = s.text; } });
  const sch = s.active ? h("span", { class: "chip" }, `${s.active.mode === "exact" ? "Exact" : "Search"}: ${s.active.text.length > 40 ? s.active.text.slice(0, 40) + "…" : s.active.text}`, tipOn(h("button", { type: "button", onclick: () => { s.active = null; s.text = ""; rerunWithSkeleton(); } }, "✕"), "Clear the search")) : null;
  const more = ib("dots", "More", moreMenu(rows));
  if (phone()) {
    // a phone: one row, the search and a button for the rest; the count and the search's chip go on the line below
    const sf = h("button", { type: "button", class: "selbtn sfbtn", "aria-haspopup": "dialog", onclick: sortSheet, "aria-label": "Sort and filter" }, h("span", { html: svg("filter") }), h("span", { class: "sft" }, "Sort and filter"), filtersOn() ? h("span", { class: "dot" }) : null);
    return h("div", { class: "toolbar rctool" }, input, sf, more);      // New cost is in the ⋮ menu (Create cost)
  }
  const views = items ? [ib("cards", "Cards", () => setView("card"), { class: "ib" + (state.view === "card" ? " on" : ""), "aria-pressed": String(state.view === "card") }),
    ib("rows", "List", () => setView("list"), { class: "ib" + (state.view === "list" ? " on" : ""), "aria-pressed": String(state.view === "list") })] : [];
  const slider = items && state.view === "card" ? h("input", { type: "range", class: "slider", min: "80", max: "200", value: String(state.cardSize), "aria-label": "Card size", oninput: e => { state.cardSize = Number(e.target.value); store.set("cardSize", state.cardSize); const c = $(".cards"); if (c) c.style.gridTemplateColumns = `repeat(auto-fill, minmax(${Math.round(state.cardSize * 1.3)}px, 1fr))`; } }) : null;
  const saved = h("button", { type: "button", class: "selbtn", "aria-haspopup": "menu", onclick: e => menu(e.currentTarget, [...mod.savedSearches, ...state.userSearches].map(x => ({ label: x.name, on: state.saved === x.name, run: () => applySaved(x) })).concat(state.userSearches.length ? ["-", { label: "Delete a saved search…", run: deleteSaved }] : [])) }, state.saved, h("span", {}, "▾"));
  const sortNm = sortName();
  const sortIcon = tipOn(h("button", { type: "button", class: "selbtn", html: svg("sort"), onclick: flipSort }), st.dir === "asc" ? (st.field === "added" ? "Oldest to latest" : "Ascending") + ": click for descending" : (st.field === "added" ? "Latest to oldest" : "Descending") + ": click for ascending");
  const sortSel = h("button", { type: "button", class: "selbtn", "aria-haspopup": "menu", "aria-label": "Sort by: " + sortNm, onclick: e => menu(e.currentTarget, sortFields().map(([k, l]) => ({ label: l, on: st.field === k, run: () => setSort(k) }))) }, sortNm, h("span", {}, "▾"));
  const filt = ib("filter", "Filters", () => openDrawer()); if (filtersOn()) filt.append(h("span", { class: "dot" }));
  return h("div", { class: "toolbar rctool" },
    ib("search", "Search: code, description or supplier contains", () => runSearch("like"), { class: "ib" + (s.mode === "like" ? " on" : "") }),
    ib("exact", "Exact search: the fabric code matches exactly", () => runSearch("exact"), { class: "ib" + (s.mode === "exact" ? " on" : "") }),
    h("span", { class: "vdiv" }), input, ib("arrow", "Search", () => runSearch(s.mode)),
    !items || !state.rows.length ? null : h("span", { class: "count", "aria-live": "polite" }, countWords(rows.length, true)), sch,
    h("span", { class: "spacer" }), slider, ...views, saved, h("span", { style: "display:inline-flex;align-items:center" }, sortIcon, sortSel), filt, more);
}
// "Showing 100 of 1,696 records", "1 record"
const countWords = (n, showing) => n === 1 ? "1 record" : `${showing ? "Showing " : ""}${Math.min(state.shown, n).toLocaleString("en-IN")} of ${n.toLocaleString("en-IN")} records`;
// filters or a search not yet saved under a name: offered as a link, never asked for
const canSave = n => state.tab === "items" && state.saved === "Default" && n > 0 && (Object.keys(state.filters).some(k => k !== "_codes") || !!state.search.active);
function chipsRow(rows) {
  const chips = [], s = state.search;
  if (phone()) {
    if (!state.rows.length) { /* no count while the costings come, or when they could not be loaded */ }
    else if (state.tab === "items") chips.push(h("span", { class: "count", "aria-live": "polite" }, countWords(rows.length, false)));
    else chips.push(h("span", { class: "count" }, `Sorted by ${sortName()} ${state.supSort.dir === "asc" ? "\u25B2" : "\u25BC"}`));
    if (s.active) chips.push(h("span", { class: "chip" }, `${s.active.mode === "exact" ? "Exact" : "Search"}: ${s.active.text.length > 24 ? s.active.text.slice(0, 24) + "…" : s.active.text}`, tipOn(h("button", { type: "button", onclick: () => { s.active = null; s.text = ""; rerunWithSkeleton(); } }, "✕"), "Clear the search")));
  }
  for (const m of missingCodes()) chips.push(m.elsewhere ? h("span", { class: "chip" }, `${m.t} is under ${m.elsewhere === "Fabric list" ? "Fabric list" : "Purchase-order costings"}`, h("button", { type: "button", title: "Show all costings", onclick: () => { state.cls = "*"; store.set("cls", "*"); rerunWithSkeleton(); } }, "\u2192")) : h("span", { class: "chip bad" }, `No Results For: ${m.t}`));
  for (const [id, f] of Object.entries(state.filters)) {
    const a = CONFIG.modules.costs.filterAttrs.find(x => x.id === id);
    const text = id === "_codes" ? `${state.saved}: ${f.length} items` : Array.isArray(f) ? `${a.label}: ${(id === "order_size" ? f.map(RP.kit.sizeLabel) : f).join(", ")}` : f.date ? `${a.label}: ${f.from || "…"} to ${f.to || "…"}` : `${a.label}: ${f.min === "" || f.min === undefined ? "…" : f.min} to ${f.max === "" || f.max === undefined ? "…" : f.max}`;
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
  if (state.cls === "Fabric list" && !state.counts["Fabric list"]) return RP.kit.emptyState({ title: "No quotes yet", line: "Upload a mill's quote sheet: each row is costed by the brain and set against its quote.",
    button: can("do:upload") ? ["Upload quotes", () => calcUpload()] : null });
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
/* A phone's compact rows (package E, GP's choice of 30 Nov 2026, as Mailhub's list): flush rows with dividers, about 100 px
   each, so four or more show on an iPhone 13. Line 1 the code and the supplier; line 2 Paid, Should-cost and the gap (%
   and Rs); line 3 the verdict and whether the tool is sure. A tap anywhere opens the fabric; the tick box is its own 44 px
   target. The figures are the cards' (the same fields, the same formats); "Detailed" in ⋮ gives the cards back. */
function compactView(rows) {
  const shown = rows.slice(0, state.shown);
  const list = h("div", { class: "crows", role: "list" }, shown.map(r => {
    const k = keyOf(r), ck = h("input", { type: "checkbox", class: "cb", "aria-label": `Select ${r.code}` }); ck.checked = state.selection.has(k);
    ck.addEventListener("change", () => { ck.checked ? state.selection.add(k) : state.selection.delete(k); render(); });
    const costed = r.should !== null && r.should !== undefined, priced = r.price !== null && r.price !== undefined && r.price !== "";
    // as the cards (PR 43): a row the tool is unsure of has its gap figures grey
    const up = ABOVE.has(r.band) && isFirm(r) ? " up" : r.trust && !isFirm(r) ? " soft" : "", working = r.band === "Working it out";
    const part = (label, v, cls) => h("span", { class: "cf" + (cls || "") }, h("small", {}, label), " ", h("b", {}, v));
    // the gap in rupees on the verdict's line, said short as the tiles say it (Rs 4.9 lakh; package C's RPPhone.short), the full figure in its title
    const gapFull = priced && costed && r.excess !== null && r.excess !== undefined ? "Rs " + n0(r.excess) : "";
    const gapRs = gapFull && typeof RPPhone !== "undefined" ? RPPhone.short(gapFull) || gapFull : gapFull;
    const row = h("div", { class: "crow" + (state.selection.has(k) ? " picked" : ""), role: "listitem", "data-key": k },
      h("label", { class: "ck", onclick: e => e.stopPropagation() }, ck),
      h("div", { class: "ctext", role: "link", tabindex: "0", "aria-label": `Open ${r.code}`, onclick: () => openDetail(r), onkeydown: e => { if (e.key === "Enter") openDetail(r); } },
        h("div", { class: "c1" }, h("b", { class: "ccode" }, r.code), r.supplier ? h("span", { class: "csup2" }, r.supplier) : null),
        h("div", { class: "c2" }, part(priceWord(r), priced ? n2(r.price) : "no price"), part(r.basis_label === "should-cost + freight" ? "Should+fr" : "Should", costed ? n2(r.should_delivered ?? r.should) : "not costed"),
          priced && costed ? h("span", { class: "cf gap" + up }, h("small", {}, "Gap"), " ", h("b", {}, pc(r.gap_pct))) : null),
        h("div", { class: "c3" }, working ? h("span", { class: "cmuted" }, "Verdict being worked out") : r.replaced_words || r.duplicate_of ? h("span", { class: "cmuted" }, r.replaced_words || "Duplicate of " + r.duplicate_of) : bandPill(r.band),
          r.trust && !working && !r.duplicate_of && !r.replaced_words && r.trust.level === "firm" ? h("span", { class: "ctrust", title: [r.trust.label + (r.trust.note ? " · " + r.trust.note : "")].concat(r.trust.reasons || []).join(". ") }, r.trust.note ? "Firm · " + r.trust.note : "Firm") : null,
          val(r, "nego") ? h("span", { class: "cnego" }, val(r, "nego")) : null,
          gapRs ? h("span", { class: "cgrs" + up, title: (r.source === "Purchase orders" ? "Gap Rs (total): " : "Gap Rs, total (quote): ") + gapFull }, gapRs) : null),
        // a row the tool is unsure of says why, as the computer's list does ("Tool unsure: placeholder rates"): a phone shows no
        // tooltips, so the reason is a line of its own on these rows only (the combined review of 1 Dec 2026)
        r.trust && !working && !r.duplicate_of && r.trust.level !== "firm" ? h("div", { class: "c4" }, h("span", { class: "ctrust unsure" }, r.trust.label || "Tool unsure")) : null,
        r.route_note ? h("div", { class: "c4 croute", title: r.route_note }, routeShort(r)) : null));
    row.addEventListener("click", e => { if (!e.target.closest(".ck, .ctext")) openDetail(r); });
    return row;
  }), rows.length <= state.shown ? null : h("div", { class: "more" }, `Scroll for the next ${Math.min(CONFIG.pageSize, rows.length - state.shown)}…`));
  return list;
}
function cardView(rows) {
  if (phone() && density() === "compact") return compactView(rows);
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
        h("div", { class: "figs" }, fig(priceWord(r) + " Rs/m", priced ? n2(r.price) : "no price"), fig(r.basis_label === "should-cost + freight" ? "Should-cost + freight" : "Should-cost", costed ? n2(r.should_delivered ?? r.should) : "not costed"),
          fig("Gap %", priced && costed ? pc(r.gap_pct) : "", ABOVE.has(r.band) && isFirm(r) ? "up" : soft ? "soft" : null),
          // "Overpaid" (in red) only where the tool is sure of the verdict; an unsure row's gap is just a gap (second review of package B)
          fig(r.source === "Purchase orders" ? (r.excess > 0 && isFirm(r) ? "Overpaid, Rs total" : "Gap Rs (total)") : "Gap Rs, total (quote)", priced && costed && r.excess !== null && r.excess !== undefined ? n0(r.excess) : "", ABOVE.has(r.band) && isFirm(r) ? "up" : soft ? "soft" : null)),
        h("div", { class: "fig meta" }, r.metres ? h("span", { class: "nw" }, `${n0(r.metres)} m`) : null, r.metres && month ? " · " : null, month ? h("span", { class: "nw" }, `order month ${month}`) : null),
        working ? null : h("div", { class: "fig range" }, r.replaced_words || r.duplicate_of ? r.replaced_words || "Duplicate of " + r.duplicate_of : [bandPill(r.band), fair ? h("div", { class: "fairw" }, fair) : null]),
        r.trust && !working && !r.duplicate_of && !r.replaced_words ? h("div", { class: "fig trustl" }, trustBadge(r, true, true)) : null,
        r.route_note ? h("div", { class: "fig croute", title: r.route_note }, routeShort(r)) : null,
        fg ? h("div", { class: "fig fgline", onclick: e => e.stopPropagation() }, h("small", {}, "Fab group "), fg) : null,
        r.source === "Fabric list" && (r.items_group || r.fab_group) ? h("div", { class: "fig fgline", onclick: e => e.stopPropagation() }, h("small", {}, "Items group "), h("span", { class: "fgcell" }, itemsGroupCell(r))) : null,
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
        { label: "Negotiation pack for the ticked rows", run: () => moreAction("Negotiation pack", picked) },
        !can("do:draft") ? null : { label: "Draft a message to the mill on the ticked rows", run: () => draftDialog({ type: "rows", keys: picked.map(keyOf) }, [...new Set(picked.map(r => r.supplier).filter(Boolean))][0] || "the mill", (picked.find(r => r.mill) || {}).mill) },
        !can("do:mark_seen") ? null : { label: "Mark quote alerts seen (for everyone)", run: () => { const ids = picked.filter(r => val(r, "has_alert") === "Yes").map(r => r.id); if (!ids.length) return toast("None of the ticked rows has a quote alert to look at", false); markSeen(ids); } },
        !can("do:mark_seen") ? null : { label: "Bring back quote alerts marked seen", run: () => { const ids = picked.filter(r => val(r, "has_alert") === "Seen").map(r => r.id); if (!ids.length) return toast("None of the ticked rows has an alert marked seen", false); markSeen(ids, true); } },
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
async function loadItems() {
  await RPA.ready; if (!can("page:rightcost")) return;
  try {
    const was = JSON.stringify(state.edits), d = await (await fetch("/api/item-status")).json(); state.edits = d.items || {};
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
  if (a === "Uploads") { location.hash = "#uploads"; return; }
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
