/* Right cost: the table view (its columns, the grid and its cells, column widths and the column chooser). Split from
   web/rightcost.js on 1 Dec 2026, moved as it was. */
"use strict";
// COLUMNS. The default (no order saved) is CONFIG's order, money first. A saved order is kept (the frozen columns lead it);
// a column is shown unless it was unticked, or it is hidden at first or empty for every row in view and was not ticked since.
// A phone freezes only the fabric code and never shows the Image column.
const headOf = c => c.head ? c.head() : c.header;
const isPin = c => phone() ? c.id === "code" : !!c.pinned;
const fixedCol = c => c.pinned || c.type === "status";
function emptyCols(rows) {
  const out = new Set();
  for (const c of CONFIG.modules.costs.columns) {
    if (fixedCol(c) || (c.type || "").startsWith("edit")) continue;
    const has = c.type === "fabgroup" ? r => r.fab_group || r.fab_group_name : c.type === "thumb" ? r => r.route : r => { const v = val(r, c.id); return v !== null && v !== undefined && String(c.fmt ? c.fmt(v) : v) !== ""; };
    if (!rows.some(has)) out.add(c.id);
  }
  return out;
}
function colShown(c, empty) {
  if (fixedCol(c)) return true;
  if (c.id === "image" && phone()) return false;
  if (state.colHidden.has(c.id)) return false;
  if (state.colShown.has(c.id)) return true;
  return !c.hidden && !empty.has(c.id);
}
function colOrder() {
  const all = CONFIG.modules.costs.columns, order = state.colOrder || all.map(c => c.id);
  const cols = order.map(id => all.find(c => c.id === id)).filter(Boolean);
  for (const c of all) if (!cols.includes(c)) cols.splice(cols.length - (cols[cols.length - 1] && cols[cols.length - 1].type === "status" ? 1 : 0), 0, c);
  const lead = all.filter(c => c.pinned);
  return [...lead, ...cols.filter(c => !lead.includes(c))];
}
function columns(rows) {
  const empty = emptyCols(rows || filtered());
  return colOrder().filter(c => colShown(c, empty));
}
function resetColumns() {
  state.colOrder = null; state.colHidden.clear(); state.colShown.clear(); state.colWidth = {};
  store.set("colOrder", null); store.set("colHidden", []); store.set("colShown", []); store.set("colWidth", {});
}
// END COLUMNS
const widthOf = c => state.colWidth[c.id] || (phone() && c.id === "code" ? 132 : c.width);          // a phone: the frozen code just wide enough to be read whole (package E follow-up)        // a phone: a narrow frozen code (the full code on its page)
function rerunWithSkeleton() { state.loading = true; state.shown = CONFIG.pageSize; render(); setTimeout(() => { state.loading = false; render(); }, 400); }
function gridView(rows, skeleton) {
  const cols = columns(rows), mod = CONFIG.modules.costs;
  let left = 0; const lefts = {}; const pinned = cols.filter(isPin);
  for (const c of pinned) { lefts[c.id] = left; left += widthOf(c); }
  const shown = skeleton ? [] : rows.slice(0, state.shown);
  const allBox = h("input", { type: "checkbox", class: "cb", "aria-label": "Select all loaded rows" });
  allBox.checked = shown.length > 0 && shown.every(r => state.selection.has(keyOf(r)));
  allBox.indeterminate = !allBox.checked && shown.some(r => state.selection.has(keyOf(r)));
  allBox.addEventListener("change", () => { shown.forEach(r => allBox.checked ? state.selection.add(keyOf(r)) : state.selection.delete(keyOf(r))); render(); });
  const pinStyle = c => isPin(c) ? { left: lefts[c.id] + "px" } : null;
  const cls = (c, extra) => [c.type === "num" ? "n" : "", isPin(c) ? "pin" : "", c === pinned[pinned.length - 1] ? "pinlast" : "", extra || ""].join(" ").trim();
  const head = h("tr", {}, cols.map(c => {
    if (c.type === "select") return h("th", { class: cls(c), style: pinStyle(c) }, allBox);
    const sorted = state.sort.field === c.id || (c.id === "epippi" && state.sort.field === "epi");
    const th = h("th", { class: cls(c), style: pinStyle(c), scope: "col", "data-col": c.id, "aria-sort": sorted ? (state.sort.dir === "asc" ? "ascending" : "descending") : null, onclick: e => {
      if (e.target.classList.contains("rs") || !headOf(c) || ["image", "rowstatus"].includes(c.id)) return;
      const f = c.id === "epippi" ? "epi" : c.id;
      const big = c.type === "num";          // money and metres: largest first, then the other way
      state.sort = { field: f, dir: state.sort.field === f ? (state.sort.dir === "asc" ? "desc" : "asc") : big ? "desc" : "asc" }; rerunWithSkeleton();
    } }, h("span", { class: "hl" }, headOf(c), sorted ? h("span", { class: "sorted" }, state.sort.dir === "asc" ? "▲" : "▼") : null), c.type && c.type.startsWith("edit") ? h("span", { class: "mark", title: "Editable" }, "▾") : null,
      c.type !== "select" ? h("span", { class: "rs", onmousedown: e => startResize(e, c) }) : null);
    if (c.help) tipOn(th, c.help);
    return th;
  }));
  const bodyRows = skeleton ? Array.from({ length: 12 }, () => h("tr", { class: "skel" }, cols.map(c => h("td", { class: cls(c), style: pinStyle(c) }, h("span", { class: "b", style: { width: Math.min(widthOf(c) - 16, 30 + Math.random() * 60) + "px" } }))))) :
    shown.map(r => {
      const k = keyOf(r), pend = state.pending[k];
      return h("tr", { class: state.selection.has(k) ? "picked" : null }, cols.map(c => cellFor(r, c, cls, pinStyle, pend)));
    });
  const width = { width: cols.reduce((a, c) => a + widthOf(c), 0) + "px" }, colgroup = () => h("colgroup", {}, cols.map(c => h("col", { style: { width: widthOf(c) + "px" } })));
  const tail = !skeleton && rows.length > state.shown ? h("div", { class: "more" }, `Scroll for the next ${Math.min(CONFIG.pageSize, rows.length - state.shown)}…`) : null;
  if (phone()) {
    // a phone: the page scrolls, the header row stays at the top of the screen (a table of its own, moved sideways with the rows)
    const headBox = h("div", { class: "gridhead", "aria-hidden": "false" }, h("table", { class: "grid rc", style: width }, colgroup(), h("thead", {}, head)));
    const scroller = h("div", { class: "gridscroll", tabindex: "0", role: "region", "aria-label": "Costings" }, h("table", { class: "grid rc", style: width }, colgroup(), h("tbody", {}, bodyRows)), tail);
    scroller.addEventListener("scroll", () => { headBox.scrollLeft = scroller.scrollLeft; });
    return h("div", { class: "gridwrap paged" }, h("div", { class: "gridcol" }, headBox, scroller));
  }
  const table = h("table", { class: "grid rc", style: width }, colgroup(), h("thead", {}, head), h("tbody", {}, bodyRows));
  const scroller = h("div", { class: "gridscroll", tabindex: "0", role: "region", "aria-label": "Costings" }, table, tail);
  scroller.addEventListener("scroll", () => { if (scroller.scrollTop + scroller.clientHeight > scroller.scrollHeight - 60) more(rows.length); });
  return h("div", { class: "gridwrap" }, scroller, h("div", { class: "colside" }, tipOn(h("button", { type: "button", onclick: e => columnChooser(e.currentTarget) }, h("span", { html: svg("cols") }), "Columns"), "Show, hide or reorder columns")));
}
function cellFor(r, c, cls, pinStyle, pend) {
  const k = keyOf(r), st = pinStyle(c);
  if (c.type === "select") { const b = h("input", { type: "checkbox", class: "cb", "aria-label": `Select ${r.code}` }); b.checked = state.selection.has(k); b.addEventListener("change", () => { b.checked ? state.selection.add(k) : state.selection.delete(k); render(); }); return h("td", { class: cls(c), style: st }, b); }
  if (c.type === "itemsgroup") return h("td", { class: cls(c), style: st }, itemsGroupCell(r));          // part F2
  if (c.type === "fabgroup") return h("td", { class: cls(c), style: st }, typeof RP_PURCH !== "undefined" ? RP_PURCH.cell(r) : "");     // stage 2: web/purchases.js
  if (c.type === "thumb") return h("td", { class: cls(c), style: st }, h("div", { class: "thumb", style: { background: ROUTE_COLOR[r.route] || "#B9BEC7" }, title: r.route || "" }, (r.route || "—").split(/[ /]/)[0].slice(0, 5).toUpperCase()));
  if (c.type === "link") return h("td", { class: cls(c), style: st, title: r.code }, h("button", { type: "button", class: "code", onclick: () => openDetail(r) }, r.code));
  if (c.type === "mill") return h("td", { class: cls(c), style: st, title: r.supplier || null }, millButton(r));
  if (c.type === "band" && r.band === "Working it out") return h("td", { class: cls(c), style: st });        // said once, above the list
  if (c.type === "band" && (r.replaced_words || r.duplicate_of)) return h("td", { class: cls(c), style: st }, h("span", { class: "pill", title: (r.replaced_words || "Same order as " + r.duplicate_of) + ": in no total (part P1: each mill's latest quote of a code counts)" }, h("i", { style: { background: "#B9BEC7" } }), h("span", { class: "pt" }, r.replaced_words || "Duplicate of " + r.duplicate_of)));
  if (c.type === "band") return h("td", { class: cls(c), style: st }, h("span", { class: "pill", title: r.band === "Ask break-up" && r.why_unsure ? r.why_unsure.join("; ") : null }, h("i", { style: { background: BAND_COLOR[r.band] || "#B9BEC7" } }), h("span", { class: "pt" }, r.band)));
  if (c.type === "trust") return h("td", { class: cls(c), style: st }, trustBadge(r, true));
  if (c.type === "status") return h("td", { class: cls(c), style: st }, pend ? tipOn(h("button", { type: "button", class: "discard", onclick: () => { delete state.pending[k]; render(); } }, "✕"), "Discard the unsaved change") : "");
  if (c.type === "edit-dd" || c.type === "edit-text") {
    const changed = pend && pend[c.id] !== undefined;
    const td = h("td", { class: cls(c, "edit" + (c.type === "edit-dd" ? " dd" : "") + (changed ? " changed" : "")), style: st, tabindex: "0" }, String(val(r, c.id) || ""));
    const startEdit = () => {
      if (td.querySelector("input, select")) return;
      const inp = c.type === "edit-dd" ? h("select", {}, c.options.map(o => h("option", {}, o))) : h("input", { type: "text" });
      inp.value = val(r, c.id) || (c.type === "edit-dd" ? c.options[0] : "");
      const done = keep => { if (keep && inp.value !== String(val(r, c.id) || "")) { state.pending[k] = Object.assign(state.pending[k] || {}, { [c.id]: inp.value }); toast("Changed: press Save on the bar below to keep it", false); } render(); };
      inp.addEventListener("keydown", e => { if (e.key === "Enter") done(true); if (e.key === "Escape") { e.stopPropagation(); done(false); } });
      inp.addEventListener("blur", () => done(true)); if (c.type === "edit-dd") inp.addEventListener("change", () => done(true));
      fill(td, inp); inp.focus();
    };
    td.addEventListener("click", startEdit); td.addEventListener("keydown", e => { if (e.key === "Enter") startEdit(); });
    return td;
  }
  if (c.id === "route" && r.route_note) return h("td", { class: cls(c), style: st, title: r.route_note },
    h("button", { type: "button", class: "routemark", "aria-label": `${r.route}: ${r.route_note}`, onclick: e => { e.stopPropagation(); toast(r.route_note, true); } }, routeMark(r)));
  const v = val(r, c.id), text = c.fmt ? c.fmt(v) : v === null || v === undefined ? "" : String(v);
  return h("td", { class: cls(c, c.wrap ? "wrap" : ""), style: st, title: typeof v === "string" && v.length > 18 ? v : null }, c.wrap ? h("span", { class: "c2" }, text) : text);
}
function startResize(e, c) {
  e.preventDefault(); e.stopPropagation();
  const x0 = e.clientX, w0 = widthOf(c), cols = columns();
  const move = ev => { state.colWidth[c.id] = Math.max(40, w0 + ev.clientX - x0); const tbl = $("table.grid"); if (tbl) { const i = cols.indexOf(c); tbl.querySelectorAll("col")[i].style.width = state.colWidth[c.id] + "px"; tbl.style.width = cols.reduce((a, x) => a + widthOf(x), 0) + "px"; } };
  const up = () => { removeEventListener("mousemove", move); removeEventListener("mouseup", up); store.set("colWidth", state.colWidth); render(); };
  addEventListener("mousemove", move); addEventListener("mouseup", up);
}
function columnChooser() {
  document.querySelectorAll(".colpanel").forEach(e => e.remove());
  const all = CONFIG.modules.costs.columns, empty = emptyCols(filtered());
  let dragId = null;
  const p = h("div", { class: "colpanel" }, h("div", { class: "cphead" }, h("div", { style: "display:flex;justify-content:space-between;align-items:center;margin-bottom:6px" }, h("b", {}, "Columns"), ib("x", "Close", () => p.remove())),
    h("div", { style: "color:var(--text2);font-size:11px;margin-bottom:6px" }, "Tick to show. Drag to reorder. " + (phone() ? "Fabric code stays put." : "Fabric code and Supplier stay put.") + " A column empty for every row in view is hidden until ticked.")),
    h("div", { class: "cplist" }, colOrder().filter(c => !fixedCol(c) && !(c.id === "image" && phone())).map(c => {
      const box = h("input", { type: "checkbox", class: "cb" }); box.checked = colShown(c, empty);
      box.addEventListener("change", () => {
        if (box.checked) { state.colHidden.delete(c.id); state.colShown.add(c.id); } else { state.colHidden.add(c.id); state.colShown.delete(c.id); }
        store.set("colHidden", [...state.colHidden]); store.set("colShown", [...state.colShown]); render(); const w = $(".gridwrap"); if (w) w.append(p);
      });
      const lab = h("label", { draggable: "true" }, box, headOf(c), empty.has(c.id) ? h("span", { class: "muted", style: "font-size:11px" }, "(empty here)") : null, h("span", { class: "grip" }, "≡"));
      lab.addEventListener("dragstart", () => { dragId = c.id; });
      lab.addEventListener("dragover", e => { e.preventDefault(); lab.classList.add("drop"); });
      lab.addEventListener("dragleave", () => lab.classList.remove("drop"));
      lab.addEventListener("drop", e => { e.preventDefault(); const o = colOrder().map(x => x.id); o.splice(o.indexOf(dragId), 1); o.splice(o.indexOf(c.id), 0, dragId); state.colOrder = o; store.set("colOrder", o); render(); columnChooser(); });
      return lab;
    })),
    h("div", { class: "cpfoot" }, h("button", { type: "button", class: "btn", onclick: () => {
      // Undo puts back the order, the ticks and the widths as they were (package E)
      const was = { colOrder: state.colOrder, colHidden: [...state.colHidden], colShown: [...state.colShown], colWidth: Object.assign({}, state.colWidth) };
      resetColumns(); render(); columnChooser();
      toast("Columns set back to the default", true, { undo: () => {
        state.colOrder = was.colOrder; state.colHidden = new Set(was.colHidden); state.colShown = new Set(was.colShown); state.colWidth = was.colWidth;
        store.set("colOrder", was.colOrder); store.set("colHidden", was.colHidden); store.set("colShown", was.colShown); store.set("colWidth", was.colWidth);
        const open = !!$(".colpanel"); render(); if (open) columnChooser(); toast("Columns as they were");
      } });
    } }, "Reset to default")));
  const wrap = $(".gridwrap"); if (wrap) wrap.append(p);
}

// part F2: the Items group (the brain's Fab group) of a row: its code (to the group's page, where this role has Fab groups),
// how it was placed, in its title
function itemsGroupCell(r) {
  const g = r.items_group || r.fab_group;
  if (!g) return h("span", { class: "muted", title: r.group_how || "Not grouped: no construction to group it by" }, "Not grouped");
  const how = [r.items_group_name || r.fab_group_name, r.group_how].filter(Boolean).join(". ");
  return can("page:groups") ? h("button", { type: "button", class: "code", title: how, onclick: e => { e.stopPropagation(); location.hash = "#group/" + encodeURIComponent(g); } }, g)
    : h("span", { title: how }, g);
}
