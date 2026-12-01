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
function unappliedWords() {
  const k = openDrawer.kept; if (!k) return "";
  const norm = f => JSON.stringify(Object.keys(f).filter(x => x !== "_codes").sort().map(x => [x, f[x]]));
  if (norm(k.draft) === norm(state.filters) && k.costed === state.costedOnly) return "";
  const n = Object.values(k.draft).reduce((t, f) => t + (Array.isArray(f) ? f.length : 1), 0) + (k.costed ? 1 : 0);
  return ` (${n} picked, not applied)`;
}
// a phone's "Sort and filter": the view, how the search matches, the saved searches, the sort and the filters, in one sheet
function sortSheet() {
  const mod = CONFIG.modules.costs, items = state.tab === "items";
  const row = (label, ...kids) => h("label", { class: "row sfrow" }, h("span", {}, label), ...kids);
  const pick = (label, opts, value, onchange) => { const sel = h("select", { "aria-label": label, onchange: e => onchange(e.target.value) }, opts.map(([v, l]) => h("option", { value: v }, l))); sel.value = value; return row(label, sel); };
  const seg = (label, opts, value, onpick) => h("div", { class: "row sfrow" }, h("span", {}, label), h("div", { class: "seg", role: "group", "aria-label": label },
    opts.map(([v, l]) => h("button", { type: "button", class: "btn line" + (v === value ? " on" : ""), "aria-pressed": String(v === value), onclick: () => { onpick(v); paint(); } }, l))));
  const body = h("div", { class: "sfsheet" });
  const paint = () => fill(body,
    items && !phone() ? seg("View", [["card", "Cards"], ["list", "List"]], state.view, v => setView(v)) : null,          // a phone: ⋮ > Rows
    seg("Search", [["like", "Contains"], ["exact", "Exact code"]], state.search.mode, v => { state.search.mode = v; store.set("searchMode", v); if (state.search.active) runSearch(v); }),
    items ? pick("Saved search", [...mod.savedSearches, ...state.userSearches].map(x => [x.name, x.name]), state.saved, v => applySaved([...mod.savedSearches, ...state.userSearches].find(x => x.name === v))) : null,
    pick("Sort by", sortFields().some(f => f[0] === sortState().field) ? sortFields() : [...sortFields(), [sortState().field, sortName()]], sortState().field, v => { setSort(v); paint(); }),
    seg("Order", [["asc", "Ascending"], ["desc", "Descending"]], sortState().dir, v => { if (sortState().dir !== v) flipSort(); }),
    h("div", { class: "row sfrow" }, h("span", {}, "Filters"), h("button", { type: "button", class: "btn line", onclick: () => leave(openDrawer) }, (filtersOn() ? "Change the filters…" : "Filter the rows…") + unappliedWords()),
      canSave(filtered().length) ? h("button", { type: "button", class: "btn", onclick: () => leave(saveSearchPrompt) }, "Save this search…") : null));
  paint();
  // a phone: the shared bottom sheet (package E); anywhere else (a screen that stopped being a phone meanwhile) the dialog
  let s = null;
  const leave = then => { if (s) { s.remove(); then(); } else shutSheet().then(then); };
  if (phone()) { bottomSheet("Sort and filter", body, h("button", { type: "button", class: "btn fill", onclick: () => shutSheet() }, "Done"), "sfbs"); return; }
  s = dialog("Sort and filter", body, [h("button", { type: "button", class: "btn fill", onclick: () => s.remove() }, "Done")]);
  s.firstElementChild.classList.add("sheet");
}
// ================================================================== EVENTS (actions)
function runSearch(mode) { state.search.mode = mode; store.set("searchMode", mode); const t = state.search.text.trim(); state.search.active = t ? { text: t, mode } : null; rerunWithSkeleton(); }
function setView(v) { state.view = v; store.set(viewKey(), v); state.shown = CONFIG.pageSize; render(); }
function applySaved(x) { state.saved = x.name; state.filters = JSON.parse(JSON.stringify(x.filters || {})); if (x.codes) state.filters._codes = x.codes; if (x.search) { state.search.active = x.search; state.search.text = x.search.text; } rerunWithSkeleton(); }
function deleteSaved() {
  const sel = h("select", {}, state.userSearches.map(s => h("option", {}, s.name)));
  const d = dialog("Delete a saved search", sel, [h("button", { type: "button", class: "btn", onclick: () => d.remove() }, "Cancel"), h("button", { type: "button", class: "btn fill", onclick: () => { state.userSearches = state.userSearches.filter(s => s.name !== sel.value); store.set("searches", state.userSearches); if (state.saved === sel.value) state.saved = "Default"; d.remove(); toast("Deleted"); render(); } }, "Delete")]);
}
function saveSearchPrompt() {
  const name = h("input", { type: "text", placeholder: "For example: Arvind twills above range" });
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
function openDrawer() {
  closeLayers();
  // a phone: the filters are the shared bottom sheet (package E, after its cold review): a step in the history, Back or a tap
  // beside it closes it and keeps the picks not yet applied (they are there when it opens again, until Apply or Clear)
  const sheet = phone(), kept = sheet && openDrawer.kept;
  const dr = $("#drawer"), attrs = CONFIG.modules.costs.filterAttrs, draft = JSON.parse(JSON.stringify(kept ? kept.draft : state.filters)); delete draft._codes;
  let costed = kept ? kept.costed : state.costedOnly;
  let applied = false;
  const shut = done => { applied = !!done; if (sheet && liveSheet && liveSheet.el === dr) shutSheet(); else { openDrawer.kept = null; dr.hidden = true; } };
  // each attribute counts the rows the other filters (as drafted) leave
  const poolFor = id => { const keep = state.filters; state.filters = Object.fromEntries(Object.entries(draft).filter(([k]) => k !== id)); const sAct = state.search.active; const rows = filtered(); state.filters = keep; state.search.active = sAct; return rows; };
  const open = new Set(Object.keys(draft));
  const list = h("div", { class: "body" });
  const paintList = q => fill(list, ...attrs.filter(a => !q || a.label.toLowerCase().includes(q)).map(a => {
    const cnt = Array.isArray(draft[a.id]) ? draft[a.id].length : draft[a.id] ? 1 : 0;
    const box = h("div", { class: "attr" }, h("button", { type: "button", "aria-expanded": String(open.has(a.id)), onclick: () => { open.has(a.id) ? open.delete(a.id) : open.add(a.id); paintList(q); } }, h("span", {}, a.label, cnt ? h("span", { class: "cnt" }, `(${cnt})`) : null), h("span", {}, open.has(a.id) ? "⌄" : "\u00A0\u203A\u00A0")));
    if (open.has(a.id)) {
      if (a.num || a.date) {
        const f = draft[a.id] || (a.date ? { date: true, from: "", to: "" } : { min: "", max: "" });
        const i1 = h("input", { type: a.date ? "date" : "number", value: a.date ? f.from : f.min, "aria-label": a.label + (a.date ? " from" : " minimum"), placeholder: a.date ? null : "Min" });
        const i2 = h("input", { type: a.date ? "date" : "number", value: a.date ? f.to : f.max, "aria-label": a.label + (a.date ? " to" : " maximum"), placeholder: a.date ? null : "Max" });
        const upd = () => { const v = a.date ? { date: true, from: i1.value, to: i2.value } : { min: i1.value, max: i2.value }; if ((a.date ? v.from || v.to : v.min !== "" || v.max !== "")) draft[a.id] = v; else delete draft[a.id]; };
        i1.addEventListener("input", upd); i2.addEventListener("input", upd);
        box.append(h("div", { class: "vals" }, a.date ? [h("span", {}, "From"), i1, h("span", {}, "To"), i2] : h("div", { class: "mm" }, i1, i2)));
      } else {
        const counts = {}; for (const r of poolFor(a.id)) { const v = String(val(r, a.id) ?? ""); if (v) counts[v] = (counts[v] || 0) + 1; }
        const values = Object.keys(counts).sort((x, y) => counts[y] - counts[x]);
        const mini = h("input", { type: "text", placeholder: "Search", "aria-label": `Search ${a.label}` });
        const vals = h("div");
        const paintVals = () => fill(vals, ...values.filter(v => !mini.value || v.toLowerCase().includes(mini.value.toLowerCase())).slice(0, 200).map(v => {
          const cb = h("input", { type: "checkbox", class: "cb" }); cb.checked = (draft[a.id] || []).includes(v);
          cb.addEventListener("change", () => { const cur = new Set(draft[a.id] || []); cb.checked ? cur.add(v) : cur.delete(v); if (cur.size) draft[a.id] = [...cur]; else delete draft[a.id]; const keep = list.scrollTop; paintList(search.value.toLowerCase()); list.scrollTop = keep; });
          return h("label", {}, cb, `${a.id === "order_size" ? RP.kit.sizeLabel(v) : v} (${counts[v]})`);
        }));
        mini.addEventListener("input", paintVals); paintVals();
        box.append(h("div", { class: "vals" }, values.length > 8 ? mini : null, vals, values.length ? null : h("span", { style: "color:var(--text2)" }, "No values")));
      }
    }
    return box;
  }));
  const search = h("input", { type: "text", placeholder: "Search the filters", "aria-label": "Search the filter attributes" });
  search.addEventListener("input", () => paintList(search.value.toLowerCase()));
  const sw = h("input", { type: "checkbox", class: "cb" }); sw.checked = costed; sw.addEventListener("change", () => { costed = sw.checked; });
  fill(dr, sheet ? h("div", { class: "bshandle", "aria-hidden": "true" }) : null, h("div", { class: "hd" }, h("span", { id: "drawer-title" }, "Filters"), ib("x", "Close", () => shut(false))), h("div", { class: "fs", html: svg("search", 'width="14" height="14"') }, search), list,
    h("div", { class: "ft" }, h("label", { class: "switch" }, "Costed only (leave out rows not costed)", sw), h("div", { style: "display:flex;justify-content:space-between" },
      h("button", { type: "button", class: "btn", onclick: () => { for (const k of Object.keys(draft)) delete draft[k]; costed = false; sw.checked = false; open.clear(); paintList(""); } }, "Clear"),
      h("button", { type: "button", class: "btn fill", onclick: () => { const codes = state.filters._codes; state.filters = draft; if (codes) state.filters._codes = codes; state.costedOnly = costed; state.saved = "Default"; shut(true); rerunWithSkeleton(); } }, "Apply"))));
  paintList(""); dr.hidden = false;
  if (sheet) { dr.setAttribute("role", "dialog"); dr.setAttribute("aria-modal", "true"); dr.setAttribute("aria-labelledby", "drawer-title"); sheetOpened(dr, () => { openDrawer.kept = applied ? null : { draft, costed }; dr.hidden = true; }); }
  if (!matchMedia("(pointer: coarse)").matches) search.focus();
}

