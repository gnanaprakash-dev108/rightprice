/* Right cost: the rows shown (class, search, filters, sort), the sort fields, a phone's Sort and filter sheet, the
   search and saved searches, the Filters drawer. Split from web/rightcost.js on 1 Dec 2026, moved as it was; it uses the
   shell's base (web/shell-base.js) and is used by web/rightcost.js. */
"use strict";
// ------------------------------------------------------------------ the rows shown: class, search, filters, sort
function terms(text) { return (/[\n,\t]/.test(text) ? text.split(/[\n,\t]+/) : text.split(/ +/)).map(t => t.trim()).filter(Boolean); }
function filtered() {
  let rows = state.rows.filter(r => state.cls === "*" || r.source === state.cls);
  const s = state.search.active;
  if (s) {
    const ts = terms(s.text).map(t => t.toLowerCase());
    if (s.mode === "exact") rows = rows.filter(r => ts.includes(String(r.code).toLowerCase()));
    else {
      // a pasted list (commas or new lines) finds any of its entries; words typed with spaces must all match
      const list = /[\n,\t]/.test(s.text), hay = r => [r.code, r.description, r.supplier, r.fab_group].map(v => String(v || "").toLowerCase()).join(" \u0001 ");
      rows = rows.filter(r => list ? ts.some(t => hay(r).includes(t)) : ts.every(t => hay(r).includes(t)));
    }
  }
  for (const [id, f] of Object.entries(state.filters)) {
    if (id === "_codes") { const set = new Set(f); rows = rows.filter(r => set.has(keyOf(r))); continue; }
    if (Array.isArray(f)) { if (f.length) rows = rows.filter(r => f.includes(String(val(r, id) ?? ""))); }
    else if (f.date) rows = rows.filter(r => { const v = String(r[id] || "").slice(0, 10); return v && (!f.from || v >= f.from) && (!f.to || v <= f.to); });
    else rows = rows.filter(r => { const v = Number(val(r, id)); return val(r, id) !== null && val(r, id) !== "" && (f.min === "" || f.min === undefined || v >= Number(f.min)) && (f.max === "" || f.max === undefined || v <= Number(f.max)); });
  }
  if (state.costedOnly) rows = rows.filter(r => r.should !== null && r.should !== undefined);
  const { field, dir } = state.sort, k = dir === "asc" ? 1 : -1, f2 = field === "band" ? "band_rank" : field === "push_first" ? "excess" : field;
  // the rupee ranking keeps the verdicts the tool is unsure of apart (UI review, 30 Nov 2026): firm rows first (by default
  // Push first among them), then the unsure ones, then rows with no verdict; within each, by the field chosen
  const tier = field === "push_first" ? r => !r.trust ? 3 : r.trust.level !== "firm" ? 2 : r.band === "Push" ? 0 : 1
    : field === "excess" ? r => !r.trust ? 2 : r.trust.level !== "firm" ? 1 : 0 : null;
  return [...rows].sort((a, b) => {
    if (tier) { const ta = tier(a), tb = tier(b); if (ta !== tb) return ta - tb; }
    const x = val(a, f2), y = val(b, f2);
    if (x === null || x === undefined || x === "") return 1; if (y === null || y === undefined || y === "") return -1;
    return (typeof x === "number" && typeof y === "number" ? x - y : String(x).localeCompare(String(y), "en", { numeric: true })) * k;
  });
}
function missingCodes() {
  // codes not in this view: either in another view (say which) or nowhere
  const s = state.search.active; if (!s) return [];
  const here = new Set(state.rows.filter(r => state.cls === "*" || r.source === state.cls).map(r => String(r.code).toLowerCase()));
  const where = {}; for (const r of state.rows) where[String(r.code).toLowerCase()] = r.source;
  const ts = /[\n,\t]/.test(s.text) || s.mode === "exact" ? terms(s.text) : [];
  return ts.filter(t => s.mode === "exact" ? !here.has(t.toLowerCase()) : !state.rows.some(r => (state.cls === "*" || r.source === state.cls) && [r.code, r.description, r.supplier, r.fab_group].some(v => String(v || "").toLowerCase().includes(t.toLowerCase()))))
    .map(t => ({ t, elsewhere: here.has(t.toLowerCase()) ? null : where[t.toLowerCase()] || null }));
}
// the sort fields of the tab in view: the Items tab's, or the Suppliers tab's own columns
const supSortFields = () => SUP_COLS.filter(c => c.id).map(c => [c.id, c.sort || c.label()]);
const sortState = () => state.tab === "suppliers" ? state.supSort : state.sort;
const sortFields = () => state.tab === "suppliers" ? supSortFields() : CONFIG.modules.costs.sortFields.map(([k, l]) => [k, k === "price" ? priceHead() : l]);
// the name of what the list is sorted by: a sort field's, else the header of the column clicked (never a bare key)
const sortName = () => { const st = sortState(), f = sortFields().find(x => x[0] === st.field); if (f) return f[1];
  const c = CONFIG.modules.costs.columns.find(x => x.id === st.field || (x.id === "epippi" && st.field === "epi")); return c ? headOf(c) : st.field; };
function setSort(k) {
  if (state.tab === "suppliers") { state.supSort = { field: k, dir: k === "s" ? "asc" : "desc" }; return render(); }
  state.sort.field = k; if (k === "band" || k === "nego") state.sort.dir = "asc"; rerunWithSkeleton();
}
function flipSort() { const st = sortState(); st.dir = st.dir === "asc" ? "desc" : "asc"; if (state.tab === "suppliers") render(); else rerunWithSkeleton(); }
const filtersOn = () => Object.keys(state.filters).filter(k => k !== "_codes").length > 0 || state.costedOnly;
// picks made in the phone's Filters sheet and not applied yet (kept for its next opening): said beside its button
function unappliedWords() { return RP.table.unapplied(openDrawer, state.filters, [state.costedOnly]); }
// a phone's "Sort and filter": the view, how the search matches, the saved searches, the sort and the filters, in one sheet
// part F3-C: the one table's sheet (RP.table.sortSheet, web/pages/rightcost-table.js), handed Right cost's own state
function sortSheet() {
  const mod = CONFIG.modules.costs, items = state.tab === "items", all = () => [...mod.savedSearches, ...state.userSearches];
  RP.table.sortSheet({ views: () => items ? { view: state.view, set: setView } : null, mode: () => state.search.mode,
    setMode: v => { state.search.mode = v; store.set("searchMode", v); if (state.search.active) runSearch(v); }, exactWord: "Exact code",
    // IA v3 part G5: Costing view and List view first (the built-in Default under its two names), then the saved views
    saved: () => items ? { names: [RC_VIEWS.costing, RC_VIEWS.list, ...all().slice(1).map(x => x.name)], current: rcViewName(),
      apply: v => v === RC_VIEWS.costing ? rcPickView("costing") : v === RC_VIEWS.list ? rcPickView("list") : applySaved(all().find(x => x.name === v)) } : null,
    sortFields, sortField: () => sortState().field, sortName, dir: () => sortState().dir, setSort, flip: flipSort,
    filtersOn, unapplied: unappliedWords, openFilters: openDrawer, canSave: () => canSave(filtered().length), save: saveSearchPrompt });
}
// ================================================================== EVENTS (actions)
function runSearch(mode) { state.search.mode = mode; store.set("searchMode", mode); const t = state.search.text.trim(); state.search.active = t ? { text: t, mode } : null; rerunWithSkeleton(); }
function setView(v) { state.view = v; store.set(viewKey(), v); state.shown = CONFIG.pageSize; render(); }
// GP, 7 Dec 2026: a saved search's filter value no row has any more is dropped without a word (the rows loaded, whatever the
// other filters). GP, 7 Dec 2026: only the reader's own saved searches (and the state kept from a visit); a built-in view
// (CONFIG.modules.costs.savedSearches) is never pruned: one no row matches shows 0 records
const prunedFilters = f => { if (!state.rows.length) return f; for (const [id, v] of Object.entries(f)) { if (id === "_codes" || !Array.isArray(v)) continue;
  const now = v.filter(x => state.rows.some(r => String(val(r, id) ?? "") === x)); if (now.length) f[id] = now; else delete f[id]; } return f; };
function applySaved(x) { state.saved = x.name; const f = JSON.parse(JSON.stringify(x.filters || {})); state.filters = CONFIG.modules.costs.savedSearches.includes(x) ? f : prunedFilters(f); if (x.codes) state.filters._codes = x.codes; if (x.search) { state.search.active = x.search; state.search.text = x.search.text; } rerunWithSkeleton(); }
function deleteSaved() {
  const sel = h("select", {}, state.userSearches.map(s => h("option", {}, s.name)));
  const d = dialog("Delete a saved search", sel, [h("button", { type: "button", class: "btn", onclick: () => d.remove() }, "Cancel"), h("button", { type: "button", class: "btn fill", onclick: () => { state.userSearches = state.userSearches.filter(s => s.name !== sel.value); store.set("searches", state.userSearches); if (state.saved === sel.value) state.saved = "Default"; d.remove(); toast("Deleted"); render(); } }, "Delete")]);
}
function saveSearchPrompt() {
  const name = h("input", { type: "text", placeholder: "For example: twills above range" });
  const d = dialog("Save search", [h("p", { class: "sub" }, "Keep these filters and the search under a name, to choose again from the saved search list."), name],
    [h("button", { type: "button", class: "btn", onclick: () => d.remove() }, "Not now"), h("button", { type: "button", class: "btn fill", onclick: () => {
      const n = name.value.trim(); if (!n) return name.focus();
      const f = Object.assign({}, state.filters); delete f._codes;
      state.userSearches = [...state.userSearches.filter(s => s.name !== n), { name: n, filters: f, search: state.search.active }]; store.set("searches", state.userSearches);
      state.saved = n; d.remove(); toast("Saved"); render();
    } }, "Save")]);
  name.addEventListener("keydown", e => { if (e.key === "Enter") d.querySelector(".btn.fill").click(); });
}
function addToSaved(picked) {
  const mine = state.userSearches;
  const rNew = h("input", { type: "radio", name: "how", checked: true }), rOld = h("input", { type: "radio", name: "how", disabled: !mine.length || null });
  const name = h("input", { type: "text", placeholder: "Name of the new search" }), old = h("select", { disabled: !mine.length || null }, mine.map(s => h("option", {}, s.name)));
  const d = dialog("Add to a saved search", [h("label", { class: "row" }, rNew, "Create a new search"), name, h("label", { class: "row" }, rOld, "Add to an existing search"), old, !mine.length ? h("p", { class: "sub" }, "No saved search yet.") : null],
    [h("button", { type: "button", class: "btn", onclick: () => d.remove() }, "Cancel"), h("button", { type: "button", class: "btn fill", onclick: () => {
      const codes = picked.map(keyOf);
      if (rNew.checked) { const n = name.value.trim(); if (!n) return name.focus(); state.userSearches = [...mine.filter(s => s.name !== n), { name: n, codes }]; }
      else { const s = mine.find(x => x.name === old.value); s.codes = [...new Set([...(s.codes || []), ...codes])]; }
      store.set("searches", state.userSearches); d.remove(); toast("Saved"); render();
    } }, "Save")]);
}
// part F3-C: the one table's Filters panel (RP.table.filterDrawer, web/pages/rightcost-table.js); each attribute counts the
// rows the other filters (as drafted) leave, as before; "Costed only" is Right cost's own switch under it
function openDrawer() {
  const poolFor = (id, draft) => { const keep = state.filters; state.filters = Object.fromEntries(Object.entries(draft).filter(([k]) => k !== id)); const sAct = state.search.active; const rows = filtered(); state.filters = keep; state.search.active = sAct; return rows; };
  RP.table.filterDrawer({ attrs: CONFIG.modules.costs.filterAttrs, current: state.filters, memo: openDrawer,
    values: (a, draft) => { const counts = {}; for (const r of poolFor(a.id, draft)) { const v = String(val(r, a.id) ?? ""); if (v) counts[v] = (counts[v] || 0) + 1; }
      if (a.id === "uploaded_by_who") return ownerValues(counts);
      return Object.keys(counts).sort((x, y) => counts[y] - counts[x]).map(v => [v, a.id === "order_size" ? RP.kit.sizeLabel(v) : v, counts[v]]); },
    extras: [{ label: "Costed only (leave out rows not costed)", value: state.costedOnly }],
    apply: (draft, x) => { const codes = state.filters._codes; state.filters = draft; if (codes) state.filters._codes = codes; state.costedOnly = x[0]; state.saved = "Default"; rerunWithSkeleton(); } });
}
// dec11 H11 (D4): the "Uploaded by" filter (whoever sees everyone's Right cost; its attribute and value are FE-Shell's,
// web/shell-base.js uploaded_by_who, whose value is the owner's e-mail, lower case): Mine first, each person by name, Nobody's
// last, each with its count of the rows the other filters keep; Mine and Nobody's offered even at 0, as the Uploads page's.
// People are told apart by e-mail, not by name (two people of one name stay two, each name then followed by its e-mail).
const OWNER_MINE = "Mine", OWNER_NOBODY = "Nobody's";
function ownerValues(counts) {
  const names = {};
  for (const r of state.rows || []) { const e = String(r.owner_email || "").toLowerCase(); if (e && !names[e]) names[e] = r.owner_name || r.owner_email; }
  const people = Object.keys(counts).filter(v => v !== OWNER_MINE && v !== OWNER_NOBODY).map(v => [v, names[v.toLowerCase()] || v]);
  const seen = {};
  for (const [, n] of people) seen[n] = (seen[n] || 0) + 1;
  const labelled = people.map(([v, n]) => [v, seen[n] > 1 && n !== v ? `${n} (${v})` : n])
    .sort((x, y) => x[1].localeCompare(y[1], "en", { sensitivity: "base" }) || x[0].localeCompare(y[0]));
  return [[OWNER_MINE, OWNER_MINE], ...labelled, [OWNER_NOBODY, OWNER_NOBODY]].map(([v, l]) => [v, l, counts[v] || 0]);
}
