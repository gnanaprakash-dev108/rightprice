/* Right cost: the table view (its columns, the grid and its cells, column widths and the column chooser). Split from
   web/rightcost.js on 1 Dec 2026, moved as it was. */
"use strict";
// COLUMNS. The default (no order saved) is CONFIG's order, money first. A saved order is kept (the frozen columns lead it);
// a column is shown unless it was unticked, or it is hidden at first or empty for every row in view and was not ticked since.
// A phone freezes only the fabric code and never shows the Image column.
const headOf = c => c.head ? c.head() : c.header;
const isPin = c => phone() ? c.id === "code" || c.id === "fabric" : !!c.pinned;          // a phone: the code alone frozen (the Costing view's Fabric holds it)
const fixedCol = c => c.pinned || c.type === "status";
// IA v3 part G: where the page has views (Right cost's Costing view and List view, web/pages/rightcost-list.js rcColKey),
// each view keeps its own column choices in this browser; c.keep: a view's own column, shown even while its figures come
const colKey = k => typeof rcColKey === "function" ? rcColKey(k) : k;
function emptyCols(rows) {
  const out = new Set();
  for (const c of CONFIG.modules.costs.columns) {
    if (fixedCol(c) || c.keep || (c.type || "").startsWith("edit")) continue;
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
  const all = CONFIG.modules.costs.columns.filter(c => !c.need || typeof can !== "function" || can(c.need)), order = state.colOrder || all.map(c => c.id);          // a column with need: only for whoever has it (dec11 H11)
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
  store.set(colKey("colOrder"), null); store.set(colKey("colHidden"), []); store.set(colKey("colShown"), []); store.set(colKey("colWidth"), {});
  if (typeof RP !== "undefined" && RP.ag) RP.ag.reset(rcAgSlot());          // AG Grid measures the columns afresh (dec11 C21)
}
// END COLUMNS
const widthOf = c => state.colWidth[c.id] || (phone() && c.id === "code" ? 132 : c.width);          // a phone: the frozen code just wide enough to be read whole (package E follow-up)        // a phone: a narrow frozen code (the full code on its page)
function rerunWithSkeleton() { state.loading = true; state.shown = CONFIG.pageSize; render(); setTimeout(() => { state.loading = false; render(); }, 400); }
// part F3-C: the one table (RP.table.grid, below), handed Right cost's own columns, rows and cells
function gridView(rows, skeleton) {
  const shown = skeleton ? [] : rows.slice(0, state.shown);
  const tail = !skeleton && rows.length > state.shown ? h("div", { class: "more" }, `Scroll for the next ${Math.min(CONFIG.pageSize, rows.length - state.shown)}…`) : null;
  return RP.table.grid({ cols: columns(rows), shown, skeleton, label: "Costings",
    picked: r => state.selection.has(keyOf(r)), pickAll: (list, on) => { list.forEach(r => on ? state.selection.add(keyOf(r)) : state.selection.delete(keyOf(r))); render(); },
    head: typeof rcHead === "function" ? rcHead : headOf, canSort: c => !["image", "rowstatus"].includes(c.id), sortedBy: c => state.sort.field === c.id || (c.id === "epippi" && state.sort.field === "epi"), dir: state.sort.dir,
    onSort: c => {
      const f = c.id === "epippi" ? "epi" : c.id;
      const big = c.type === "num";          // money and metres: largest first, then the other way
      state.sort = { field: f, dir: state.sort.field === f ? (state.sort.dir === "asc" ? "desc" : "asc") : big ? "desc" : "asc" }; rerunWithSkeleton();
    },
    isPin, width: widthOf, cell: (r, c, cls, pinStyle) => cellFor(r, c, cls, pinStyle, state.pending[keyOf(r)]), rowClass: r => state.selection.has(keyOf(r)) ? "picked" : null,
    resize: startResize, tail, onScroll: sc => { if (sc.scrollTop + sc.clientHeight > sc.scrollHeight - 60) more(rows.length); }, chooser: () => columnChooser(),
    tableClass: typeof rcTableClass === "function" ? rcTableClass() : null,          // the view's own look (web/pages/rightcost-list.css)
    // AG Grid (dec11 C15): a slot per view (its measured widths), the page drawn again once it is here, a width or an order
    // dragged kept in the view's own keys (rc-col*)
    slot: rcAgSlot(), giveWay: true, redraw: () => render(), key: keyOf, dragged: c => state.colWidth[c.id],
    onWidth: (c, w) => { state.colWidth[c.id] = w; store.set(colKey("colWidth"), state.colWidth); },
    onOrder: ids => { state.colOrder = RP.table.reorder(colOrder().map(c => c.id), ids); store.set(colKey("colOrder"), state.colOrder); render(); } });
}
const RC_AG = {};
const rcAgSlot = () => { const k = colKey("ag"); return RC_AG[k] || (RC_AG[k] = {}); };
function cellFor(r, c, cls, pinStyle, pend) {
  const k = keyOf(r), st = pinStyle(c);
  if (c.cell) return c.cell(r, c, cls, st);          // a view's own cell (IA v3 part G: web/pages/rightcost-list.js)
  if (c.type === "select") { const b = h("input", { type: "checkbox", class: "cb", "aria-label": `Select ${r.code}` }); b.checked = state.selection.has(k); b.addEventListener("change", () => { b.checked ? state.selection.add(k) : state.selection.delete(k); render(); }); return h("td", { class: cls(c), style: st }, b); }
  if (c.type === "itemsgroup") return h("td", { class: cls(c), style: st }, itemsGroupCell(r));          // part F2
  if (c.type === "fabgroup") return h("td", { class: cls(c), style: st }, typeof RP_PURCH !== "undefined" ? RP_PURCH.cell(r) : "");     // stage 2: web/purchases.js
  if (c.type === "thumb") return h("td", { class: cls(c), style: st }, h("div", { class: "thumb", style: { background: ROUTE_COLOR[r.route] || "#B9BEC7" }, title: r.route || "" }, (r.route || "—").split(/[ /]/)[0].slice(0, 5).toUpperCase()));
  if (c.type === "link") return h("td", { class: cls(c), style: st, title: r.code }, h("button", { type: "button", class: "code", onclick: () => openDetail(r) }, r.code));
  if (c.type === "mill") return h("td", { class: cls(c), style: st, title: r.supplier || null }, millButton(r));
  if (c.type === "band" && r.band === "Working it out") return h("td", { class: cls(c), style: st });        // said once, above the list
  if (c.type === "band" && (r.replaced_words || r.duplicate_of)) return h("td", { class: cls(c), style: st }, h("span", { class: "pill", title: (r.replaced_words || "Same order as " + r.duplicate_of) + ": in no total (part P1: each mill's latest quote of a code counts)" }, h("i", { style: { background: "#B9BEC7" } }), h("span", { class: "pt" }, r.replaced_words || "Duplicate of " + r.duplicate_of)));
  if (c.type === "band") return h("td", { class: cls(c), style: st }, h("span", { class: "pill", title: r.band === "Ask break-up" && r.why_unsure ? r.why_unsure.join("; ") : null }, h("i", { style: { background: BAND_COLOR[r.band] || "#B9BEC7" } }), h("span", { class: "pt" }, r.band)));
  if (c.type === "trust") return h("td", { class: cls(c), style: st }, trustBadge(r, true, false, true));          // Right cost's words: Sure / Not sure (Stage 4)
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
  const up = () => { removeEventListener("mousemove", move); removeEventListener("mouseup", up); store.set(colKey("colWidth"), state.colWidth); render(); };
  addEventListener("mousemove", move); addEventListener("mouseup", up);
}
function columnChooser() {
  const empty = emptyCols(filtered());
  // part F3-C: the one table's Columns panel (RP.table.columnsPanel, below)
  RP.table.columnsPanel({ host: $(".gridwrap"),
    note: "Tick to show. Drag to reorder. " + (phone() ? "Fabric code stays put." : colOrder().filter(c => c.pinned && c.type !== "select").map(headOf).join(" and ") + (colOrder().filter(c => c.pinned && c.type !== "select").length > 1 ? " stay put." : " stays put.")) + " A column empty for every row in view is hidden until ticked.",
    items: colOrder().filter(c => !fixedCol(c) && !(c.id === "image" && phone())).map(c => ({ id: c.id, label: headOf(c), on: colShown(c, empty), empty: empty.has(c.id) })),
    toggle: (id, on, p) => {
      if (on) { state.colHidden.delete(id); state.colShown.add(id); } else { state.colHidden.add(id); state.colShown.delete(id); }
      store.set(colKey("colHidden"), [...state.colHidden]); store.set(colKey("colShown"), [...state.colShown]); render(); const w = $(".gridwrap"); if (w) w.append(p);
    },
    drop: (dragId, onId) => { const o = colOrder().map(x => x.id); o.splice(o.indexOf(dragId), 1); o.splice(o.indexOf(onId), 0, dragId); state.colOrder = o; store.set(colKey("colOrder"), o); render(); columnChooser(); },
    reset: () => {
      // Undo puts back the order, the ticks and the widths as they were (package E)
      const was = { colOrder: state.colOrder, colHidden: [...state.colHidden], colShown: [...state.colShown], colWidth: Object.assign({}, state.colWidth) };
      resetColumns(); render(); columnChooser();
      toast("Columns set back to the default", true, { undo: () => {
        state.colOrder = was.colOrder; state.colHidden = new Set(was.colHidden); state.colShown = new Set(was.colShown); state.colWidth = was.colWidth;
        store.set(colKey("colOrder"), was.colOrder); store.set(colKey("colHidden"), was.colHidden); store.set(colKey("colShown"), was.colShown); store.set(colKey("colWidth"), was.colWidth);
        const open = !!$(".colpanel"); render(); if (open) columnChooser(); toast("Columns as they were");
      } });
    } });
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

// ================================================================== part F3-C: the one table (RP.table), every list on Right cost's
/* Part F3-C (GP, 7 Dec 2026, "One table: Right cost's"): ONE table, Right cost's, on Right cost's list and on the big lists
   of Purchases (Purchase lines, the Fab library, the Supplier list). GP: "as per WFX toolbar and item column header with
   same functionality; FE Right cost list is having the same, so I want exactly as it is".

   Right cost's own pieces, moved here from web/pages/rightcost-list.js, -table.js and -filters.js as they were, each drawn
   from what the list hands it (so Right cost looks and behaves as before, and the other lists the same):
     RP.table.toolbar(o)      the toolbar: like search, exact search, the search box, Search, "Showing X of Y records";
                              at the right the card and list views, the saved views, the sort and its direction, the
                              filters (funnel) and ⋮ More. A phone: the search, Sort and filter, ⋮.
     RP.table.grid(o)         the table: the tick column and the key columns pinned, headers on two lines, a click on a
                              header sorts (again: the other way), widths dragged at a header's edge, the "Columns" rail
                              at the right edge. A phone: the page scrolls, the header row stays at the top, only the code
                              pinned.
     RP.table.columnsPanel(o) the Columns panel: tick to show, drag to reorder, "(empty here)", Reset to default.
     RP.table.filterDrawer(o) the Filters panel (#drawer; a phone: the bottom sheet): each attribute folded with its
                              values and how many rows have each, a min/max, dates or a text; Clear and Apply.
     RP.table.sortSheet(o)    a phone's Sort and filter sheet.
   Right cost's list (web/pages/rightcost-*.js) keeps its rows in the page and hands these its own state.

   RP.table(cfg): a list on the server, a page at a time (the big lists: about 20,000 codes, 50,000 lines), on the same
   pieces: the search (like or exact, as Right cost's: rules/table_tool.py matcher), the sort, the filters and the saved
   views asked of the server; the next page when the reader scrolls to the end (never by itself: the reader's own
   scroll only, as the table tool's checks ask); Export as shown in ⋮ (the server writes it: rules/table_tool.py), the
   ticked rows exported from the selection; cards (and a phone's compact rows), as Right cost's.
     cfg: { id, label, columns: [{ id, header, width, pin, num, hidden, sort (true: the server sorts by it), firstDir, wrap,
            help, cell: r => text or node, value: r => its plain value (a ticked row's export), can: () => shown to this
            person }], code: the key column's id (pinned on a phone; exactKey: an exact search finds a row by its key too, so no
            "No Results For" chip for a key typed; an answer's exact_missing, when the server gives it, names the entries that
            found no row instead), key: r => the row's key, open: r => what opening a row
            does, source: RP.grid.server(...), download: params => the download's address (cols and fmt added),
            exportShown: { url, name } (the ticked rows: POST {shown}), search: { placeholder, label, like, exact, exactWord },
            sort: { field, dir }, filters: [{ id, label, text, values: L => [[value, words, count]] }], views: [{ name,
            filters, sort }] (the first is "Default"), card: r => { code, side, desc, figs: [[label, value]], lines: [nodes],
            bar, icon }, more: L => [{ label, run }] (the page's own ⋮ entries), params: () => the page's own query,
            onLoad: L => after each answer, onFilters: L => after the filters or the search changed, empty: L => words,
            toolLead: L => the page's sub-tab switch (RP.kit.subSwitch) at the toolbar's left, before the search (a phone: at
            the toolbar's start, sliding sideways inside itself when the row is short of room), toolChips: L => the page's filter chips, in the toolbar after the search (a phone: the line under it), toolSays:
            (id, value) => true where those chips already say that filter (no tag for it under the toolbar) }
   RP.table(cfg) with cfg.local instead of cfg.source (GP, 7 Dec 2026, every list page on Right cost's table): a list whose
   rows the page holds in the browser (the Negotiation desk, Uploads), on the same structure and the same code paths; only
   the rows come from the page instead of the server. The search (like or exact, the same words as rules/table_tool.py
   matcher and Right cost's own), the filters, the sort and the paging are done here, by the same page size and the same
   "Scroll for the next N…" (the reader's own scroll only). What changes from the server mode:
     local: { rows: () => the rows (or a promise of them), read again at each load; hay: r => the text a like search looks
            in (default: every column's value but those with export: false); match: (r, text, mode) => whether a search
            keeps the row (instead of the like and exact rules); exact: r => more values an exact search finds the row by
            (beside its code: the desk's fabric codes), none of them named "No Results For" }
     key    r => the row's key (default r.id)
     columns  sortable unless sort: false (any column: the browser sorts); sortBy: r => the value it sorts by instead of
            its value (a month in time order); tdClass: the cell's own class; keepEmpty: shown even when empty for every row (a box to type in)
     filters  [{ id, label, text, options: [[value, words]] or L => them (each counted on the rows), test: (r, value) =>
            whether the row stays (default: the row's field of that id, else value: r => its value, else the column's value
            equals it), values: L => [[value, words, count]] (instead of options) }]; with neither options nor values, the
            values and their counts are worked out from the rows. A count is of the rows the search and the other filters
            (as being picked) keep, as on Right cost's list
     exportShown  { url, name }: Export as shown and the ticked rows both POST {shown: {fmt, name, heads, rows}} there
            (every row the search and filters keep, in the order shown; rules/table_tool.py shown_file); no exportShown: no
            Export
     card   as the server mode's, or r => a node of the page's own (its controls kept), with the tick box beside it;
            cardMin: a card's least width in px (the card size slider never goes below it)
     rowClass  r => the row's own class (the table row; an own-node card)
     L.all  every row read; L.matched every row the search and filters keep, in order
     L.refresh()  the rows read again in place (the page's rows changed): the rows drawn, the ticks and the scroll kept;
            L.reload() from the first page. The first L.node() reads the rows.
   GP, 7 Dec 2026, both modes: a like search runs as it is typed (300 ms after the last key; on the server only the latest
   answer is drawn), an exact one on Enter or Search; a filter value kept from an earlier visit that no longer exists is
   dropped without a word (in the browser: no row has it; on the server: its filter's values no longer hold it).
   The view is kept in this browser, per list: localStorage "rp-table:<id>:v1" (the columns, their order and widths, the
   view, a phone's rows, the sort, the filters, the saved view, the search's mode, the searches saved under a name); a
   damaged or older value gives the default, without a word. The table tool's earlier key ("rp-grid:<id>:v1") is read once
   into it and removed. */
(function () {
  const words = n => Number(n || 0).toLocaleString("en-IN");
  const isPhone = () => typeof phone === "function" && phone();

  // ================================================================ the toolbar (Right cost's)
  // o: { lead: [nodes] (a page's sub-tab switch, RP.kit.subSwitch, at the toolbar's left: GP, 17 Dec 2026), input, mode, run(mode), likeTip, exactTip, beforeCount: [nodes] (a page's filter chips, after the search: GP, 17 Dec
  //      2026), count (words or null), afterCount: [nodes], views: { view, set } | null,
  //      slider, saved: { name, menu(e) }, sort: { name, tip, flip(), menu(e) }, filtersOn, openFilters(), more(e), sheet() }
  function toolbar(o) {
    const more = ib("dots", "More", o.more);
    if (isPhone()) {
      // a phone: one row, the search and a button for the rest; the count and the search's chip go on the line below
      const sf = h("button", { type: "button", class: "selbtn sfbtn", "aria-haspopup": "dialog", onclick: o.sheet, "aria-label": "Sort and filter" }, h("span", { html: svg("filter") }), h("span", { class: "sft" }, "Sort and filter"), o.filtersOn ? h("span", { class: "dot" }) : null);
      const lead = (o.lead || []).filter(Boolean);
      return h("div", { class: "toolbar rctool" + (lead.length ? " hasseg" : "") }, ...lead, o.input, sf, more);
    }
    const views = o.views ? [ib("cards", "Cards", () => o.views.set("card"), { class: "ib" + (o.views.view === "card" ? " on" : ""), "aria-pressed": String(o.views.view === "card") }),
      ib("rows", "List", () => o.views.set("list"), { class: "ib" + (o.views.view === "list" ? " on" : ""), "aria-pressed": String(o.views.view === "list") })] : [];
    const saved = o.saved ? h("button", { type: "button", class: "selbtn", "aria-haspopup": "menu", onclick: o.saved.menu }, o.saved.name, h("span", {}, "▾")) : null;
    const sortIcon = tipOn(h("button", { type: "button", class: "selbtn", html: svg("sort"), onclick: o.sort.flip }), o.sort.tip);
    const sortSel = h("button", { type: "button", class: "selbtn", "aria-haspopup": "menu", "aria-label": "Sort by: " + o.sort.name, onclick: o.sort.menu }, o.sort.name, h("span", {}, "▾"));
    const filt = ib("filter", "Filters", () => o.openFilters()); if (o.filtersOn) filt.append(h("span", { class: "dot" }));
    const lead = (o.lead || []).filter(Boolean);
    return h("div", { class: "toolbar rctool" + (lead.length ? " hasseg" : "") }, ...lead,
      ib("search", o.likeTip, () => o.run("like"), { class: "ib" + (o.mode === "like" ? " on" : "") }),
      ib("exact", o.exactTip, () => o.run("exact"), { class: "ib" + (o.mode === "exact" ? " on" : "") }),
      h("span", { class: "vdiv" }), o.input, ib("arrow", "Search", () => o.run(o.mode)), ...(o.beforeCount || []),
      o.count === null || o.count === undefined ? null : h("span", { class: "count", "aria-live": "polite" }, o.count), ...(o.afterCount || []),
      h("span", { class: "spacer" }), o.slider || null, ...views, saved, h("span", { style: "display:inline-flex;align-items:center" }, sortIcon, sortSel), filt, more);
  }

  // ================================================================ the table (Right cost's)
  // o: { cols, shown (the rows drawn), skeleton, picked(r), pickAll(rows, on), head(c), canSort(c), sortedBy(c) (true when the
  //      list is sorted by it), dir, onSort(c) (null: not sortable), isPin(c), width(c), cell(r, c, cls, pinStyle),
  //      rowClass(r), resize(e, c), tail (node), onScroll(scroller), chooser(), label }
  // dec11 C15 (track 1 step 2): on a computer AG Grid draws the table (web/pages/ag-table.js), the same options handed to it;
  // o.slot (an object the list keeps) and o.redraw (the list drawn again once AG Grid is here) say the list can. Until it
  // is here, the grey outline; refused (offline on a first visit), today's table. A phone keeps today's table (C16).
  function grid(o) {
    if (o.slot && !o.skeleton && RP.ag && RP.ag.usable()) {
      if (RP.ag.ready() || RP.ag.want(o.redraw)) return agGrid(o);
      if (RP.ag.usable()) return grid(Object.assign({}, o, { skeleton: true, tail: null }));
    }
    const cols = o.cols;
    let left = 0; const lefts = {}; const pinned = cols.filter(o.isPin);
    for (const c of pinned) { lefts[c.id] = left; left += o.width(c); }
    const shown = o.skeleton ? [] : o.shown;
    const allBox = h("input", { type: "checkbox", class: "cb", "aria-label": "Select all loaded rows" });
    allBox.checked = shown.length > 0 && shown.every(o.picked);
    allBox.indeterminate = !allBox.checked && shown.some(o.picked);
    allBox.addEventListener("change", () => o.pickAll(shown, allBox.checked));
    const pinStyle = c => o.isPin(c) ? { left: lefts[c.id] + "px" } : null;
    const cls = (c, extra) => [c.type === "num" || c.num ? "n" : "", o.isPin(c) ? "pin" : "", c === pinned[pinned.length - 1] ? "pinlast" : "", extra || ""].join(" ").trim();
    const head = h("tr", {}, cols.map(c => {
      if (c.type === "select") return h("th", { class: cls(c), style: pinStyle(c) }, allBox);
      const sorted = o.sortedBy(c);
      const th = h("th", { class: cls(c), style: pinStyle(c), scope: "col", "data-col": c.id, "aria-sort": sorted ? (o.dir === "asc" ? "ascending" : "descending") : null, onclick: e => {
        if (e.target.classList.contains("rs") || !o.head(c) || (o.canSort && !o.canSort(c))) return;
        o.onSort(c);
      } }, h("span", { class: "hl" }, o.head(c), sorted ? h("span", { class: "sorted" }, o.dir === "asc" ? "▲" : "▼") : null), c.type && c.type.startsWith("edit") ? h("span", { class: "mark", title: "Editable" }, "▾") : null,
        c.type !== "select" ? h("span", { class: "rs", onmousedown: e => o.resize(e, c) }) : null);
      if (c.help) tipOn(th, c.help);
      return th;
    }));
    const bodyRows = o.skeleton ? Array.from({ length: 12 }, () => h("tr", { class: "skel" }, cols.map(c => h("td", { class: cls(c), style: pinStyle(c) }, h("span", { class: "b", style: { width: Math.min(o.width(c) - 16, 30 + Math.random() * 60) + "px" } })))))
      : shown.map(r => row(o, r, cols, cls, pinStyle));
    const width = { width: cols.reduce((a, c) => a + o.width(c), 0) + "px" }, colgroup = () => h("colgroup", {}, cols.map(c => h("col", { style: { width: o.width(c) + "px" } })));
    const tcls = "grid rc" + (o.tableClass ? " " + o.tableClass : "");
    if (isPhone()) {
      // a phone: the page scrolls, the header row stays at the top of the screen (a table of its own, moved sideways with the rows)
      const headBox = h("div", { class: "gridhead", "aria-hidden": "false" }, h("table", { class: tcls, style: width }, colgroup(), h("thead", {}, head)));
      const scroller = h("div", { class: "gridscroll", tabindex: "0", role: "region", "aria-label": o.label }, h("table", { class: tcls, style: width }, colgroup(), h("tbody", {}, bodyRows)), o.tail);
      scroller.addEventListener("scroll", () => { headBox.scrollLeft = scroller.scrollLeft; });
      return h("div", { class: "gridwrap paged" }, h("div", { class: "gridcol" }, headBox, scroller));
    }
    const table = h("table", { class: tcls, style: width }, colgroup(), h("thead", {}, head), h("tbody", {}, bodyRows));
    const scroller = h("div", { class: "gridscroll", tabindex: "0", role: "region", "aria-label": o.label }, table, o.tail);
    if (o.onScroll) scroller.addEventListener("scroll", () => o.onScroll(scroller));
    return h("div", { class: "gridwrap" }, scroller, h("div", { class: "colside" }, tipOn(h("button", { type: "button", onclick: e => o.chooser(e.currentTarget) }, h("span", { html: svg("cols") }), "Columns"), "Show, hide or reorder columns")));
  }
  // the table drawn by AG Grid: the tick column's header box, each heading's words and sort mark, each cell the page's own
  function agGrid(o) {
    const cols = o.cols, shown = o.shown, pinned = cols.filter(o.isPin);
    const allBox = h("input", { type: "checkbox", class: "cb", "aria-label": "Select all loaded rows" });
    allBox.checked = shown.length > 0 && shown.every(o.picked);
    allBox.indeterminate = !allBox.checked && shown.some(o.picked);
    allBox.addEventListener("change", () => o.pickAll(shown, allBox.checked));
    const cls = (c, extra) => [c.type === "num" || c.num ? "n" : "", o.isPin(c) ? "pin" : "", c === pinned[pinned.length - 1] ? "pinlast" : "", extra || ""].join(" ").trim();
    const sortable = c => c.type !== "select" && !!o.head(c) && (!o.canSort || o.canSort(c));
    const host = RP.ag.table({ slot: o.slot, giveWay: o.giveWay, cols, rows: shown, key: o.key, pinned: o.isPin, label: o.label, cls: "grid rc" + (o.tableClass ? " " + o.tableClass : ""),
      head: c => c.type === "select" ? allBox : [h("span", { class: "hl" }, o.head(c), o.sortedBy(c) ? h("span", { class: "sorted" }, o.dir === "asc" ? "▲" : "▼") : null),
        c.type && c.type.startsWith("edit") ? h("span", { class: "mark", title: "Editable" }, "▾") : null],
      sorted: c => o.sortedBy(c) ? (o.dir === "asc" ? "ascending" : "descending") : null, canSort: sortable,
      onSort: c => { if (sortable(c)) o.onSort(c); }, help: c => c.help, cell: (r, c) => o.cell(r, c, cls, () => null), rowClass: o.rowClass,
      dragged: o.dragged || (() => null), onWidth: o.onWidth, onOrder: o.onOrder, onScroll: o.onScroll, drawn: o.drawn, grow: o.grow, stretch: o.stretch });
    return h("div", { class: "gridwrap rpag-wrap" }, h("div", { class: "rpag-col" }, host, o.tail),
      h("div", { class: "colside" }, tipOn(h("button", { type: "button", onclick: e => o.chooser(e.currentTarget) }, h("span", { html: svg("cols") }), "Columns"), "Show, hide or reorder columns")));
  }
  // the columns shown, in the order dragged to, put back among every column (those not shown keep their places)
  function reorder(all, shownNow) {
    const set = new Set(shownNow), out = all.slice(); let i = 0;
    for (let j = 0; j < out.length; j++) if (set.has(out[j])) out[j] = shownNow[i++];
    return out;
  }
  function row(o, r, cols, cls, pinStyle) {
    return h("tr", { class: o.rowClass ? o.rowClass(r) : null }, cols.map(c => o.cell(r, c, cls, pinStyle)));
  }

  // ================================================================ the Columns panel (Right cost's)
  // o: { items: [{ id, label, on, empty }], note, toggle(id, on, p), drop(fromId, toId, p), reset(p), host }
  function columnsPanel(o) {
    document.querySelectorAll(".colpanel").forEach(e => e.remove());
    let dragId = null;
    const p = h("div", { class: "colpanel" }, h("div", { class: "cphead" }, h("div", { style: "display:flex;justify-content:space-between;align-items:center;margin-bottom:6px" }, h("b", {}, "Columns"), ib("x", "Close", () => p.remove())),
      h("div", { style: "color:var(--text2);font-size:11px;margin-bottom:6px" }, o.note)),
      h("div", { class: "cplist" }, o.items.map(it => {
        const box = h("input", { type: "checkbox", class: "cb" }); box.checked = !!it.on;
        box.addEventListener("change", () => o.toggle(it.id, box.checked, p));
        const lab = h("label", { draggable: "true", "data-col": it.id }, box, it.label, it.empty ? h("span", { class: "muted", style: "font-size:11px" }, "(empty here)") : null, h("span", { class: "grip" }, "≡"));
        lab.addEventListener("dragstart", () => { dragId = it.id; });
        lab.addEventListener("dragover", e => { e.preventDefault(); lab.classList.add("drop"); });
        lab.addEventListener("dragleave", () => lab.classList.remove("drop"));
        lab.addEventListener("drop", e => { e.preventDefault(); if (dragId && dragId !== it.id) o.drop(dragId, it.id, p); });
        return lab;
      })),
      h("div", { class: "cpfoot" }, h("button", { type: "button", class: "btn", onclick: () => o.reset(p) }, "Reset to default")));
    if (o.host) o.host.append(p);
    return p;
  }

  // ================================================================ the Filters panel (Right cost's)
  // o: { attrs: [{ id, label, num, date, text }], current (the filters applied), values(a, draft) => [[value, words, count]],
  //      extras: [{ label, value }] (switches under the list: Right cost's "Costed only"), apply(draft, extras),
  //      memo (an object that keeps a phone's picks not yet applied: memo.kept) }
  function filterDrawer(o) {
    closeLayers();
    // a phone: the filters are the shared bottom sheet (package E, after its cold review): a step in the history, Back or a tap
    // beside it closes it and keeps the picks not yet applied (they are there when it opens again, until Apply or Clear)
    const sheet = isPhone(), kept = sheet && o.memo.kept;
    const dr = $("#drawer"), attrs = o.attrs, draft = JSON.parse(JSON.stringify(kept ? kept.draft : o.current)); delete draft._codes;
    const extras = (o.extras || []).map((x, i) => kept ? kept.extras[i] : !!x.value);
    let applied = false;
    const shut = done => { applied = !!done; if (sheet && liveSheet && liveSheet.el === dr) shutSheet(); else { o.memo.kept = null; dr.hidden = true; } };
    const open = new Set(Object.keys(draft));
    const list = h("div", { class: "body" });
    const paintList = q => fill(list, ...attrs.filter(a => !q || a.label.toLowerCase().includes(q)).map(a => {
      const cnt = Array.isArray(draft[a.id]) ? draft[a.id].length : draft[a.id] ? 1 : 0;
      const box = h("div", { class: "attr", "data-attr": a.id }, h("button", { type: "button", "aria-expanded": String(open.has(a.id)), onclick: () => { open.has(a.id) ? open.delete(a.id) : open.add(a.id); paintList(q); } }, h("span", {}, a.label, cnt ? h("span", { class: "cnt" }, `(${cnt})`) : null), h("span", {}, open.has(a.id) ? "⌄" : " › ")));
      if (open.has(a.id)) {
        if (a.text) {
          const t = h("input", { type: "text", value: draft[a.id] || "", "aria-label": a.label, placeholder: a.placeholder || a.label });
          t.addEventListener("input", () => { if (t.value.trim()) draft[a.id] = t.value.trim(); else delete draft[a.id]; });
          box.append(h("div", { class: "vals" }, t));
        } else if (a.num || a.date) {
          const f = draft[a.id] || (a.date ? { date: true, from: "", to: "" } : { min: "", max: "" });
          const i1 = h("input", { type: a.date ? "date" : "number", value: a.date ? f.from : f.min, "aria-label": a.label + (a.date ? " from" : " minimum"), placeholder: a.date ? null : "Min" });
          const i2 = h("input", { type: a.date ? "date" : "number", value: a.date ? f.to : f.max, "aria-label": a.label + (a.date ? " to" : " maximum"), placeholder: a.date ? null : "Max" });
          const upd = () => { const v = a.date ? { date: true, from: i1.value, to: i2.value } : { min: i1.value, max: i2.value }; if ((a.date ? v.from || v.to : v.min !== "" || v.max !== "")) draft[a.id] = v; else delete draft[a.id]; };
          i1.addEventListener("input", upd); i2.addEventListener("input", upd);
          box.append(h("div", { class: "vals" }, a.date ? [h("span", {}, "From"), i1, h("span", {}, "To"), i2] : h("div", { class: "mm" }, i1, i2)));
        } else {
          const values = o.values(a, draft);
          const mini = h("input", { type: "text", placeholder: "Search", "aria-label": `Search ${a.label}` });
          const vals = h("div");
          const paintVals = () => fill(vals, ...values.filter(([, w]) => !mini.value || String(w).toLowerCase().includes(mini.value.toLowerCase())).slice(0, 200).map(([v, w, n]) => {
            const cb = h("input", { type: "checkbox", class: "cb", value: v }); cb.checked = (draft[a.id] || []).includes(v);
            cb.addEventListener("change", () => { const cur = new Set(draft[a.id] || []); cb.checked ? cur.add(v) : cur.delete(v); if (cur.size) draft[a.id] = [...cur]; else delete draft[a.id]; const keep = list.scrollTop; paintList(search.value.toLowerCase()); list.scrollTop = keep; });
            return h("label", {}, cb, n === null || n === undefined ? `${w}` : `${w} (${n})`);
          }));
          mini.addEventListener("input", paintVals); paintVals();
          box.append(h("div", { class: "vals" }, values.length > 8 ? mini : null, vals, values.length ? null : h("span", { style: "color:var(--text2)" }, "No values")));
        }
      }
      return box;
    }));
    const search = h("input", { type: "text", placeholder: "Search the filters", "aria-label": "Search the filter attributes" });
    search.addEventListener("input", () => paintList(search.value.toLowerCase()));
    const sws = (o.extras || []).map((x, i) => { const sw = h("input", { type: "checkbox", class: "cb" }); sw.checked = extras[i]; sw.addEventListener("change", () => { extras[i] = sw.checked; }); return sw; });
    fill(dr, sheet ? h("div", { class: "bshandle", "aria-hidden": "true" }) : null, h("div", { class: "hd" }, h("span", { id: "drawer-title" }, "Filters"), ib("x", "Close", () => shut(false))), h("div", { class: "fs", html: svg("search", 'width="14" height="14"') }, search), list,
      h("div", { class: "ft" }, (o.extras || []).map((x, i) => h("label", { class: "switch" }, x.label, sws[i])), h("div", { style: "display:flex;justify-content:space-between" },
        h("button", { type: "button", class: "btn", onclick: () => { for (const k of Object.keys(draft)) delete draft[k]; extras.fill(false); sws.forEach(s => { s.checked = false; }); open.clear(); paintList(""); } }, "Clear"),
        h("button", { type: "button", class: "btn fill", onclick: () => { const d = Object.assign({}, draft), x = extras.slice(); shut(true); o.apply(d, x); } }, "Apply"))));
    paintList(""); dr.hidden = false;
    if (sheet) { dr.setAttribute("role", "dialog"); dr.setAttribute("aria-modal", "true"); dr.setAttribute("aria-labelledby", "drawer-title"); sheetOpened(dr, () => { o.memo.kept = applied ? null : { draft, extras }; dr.hidden = true; }); }
    if (!matchMedia("(pointer: coarse)").matches) search.focus();
  }
  // picks made in a phone's Filters sheet and not applied yet (kept for its next opening): said beside its button
  function unapplied(memo, current, extras) {
    const k = memo.kept; if (!k) return "";
    const norm = f => JSON.stringify(Object.keys(f).filter(x => x !== "_codes").sort().map(x => [x, f[x]]));
    if (norm(k.draft) === norm(current) && JSON.stringify(k.extras) === JSON.stringify(extras || [])) return "";
    const n = Object.values(k.draft).reduce((t, f) => t + (Array.isArray(f) ? f.length : 1), 0) + k.extras.filter(Boolean).length;
    return ` (${n} picked, not applied)`;
  }

  // ================================================================ a phone's Sort and filter sheet (Right cost's)
  // o: { views: () => ({ view, set }) | null, mode: () => mode, setMode(v), exactWord, saved: () => ({ names, current, apply(name) }) | null,
  //      sortFields: () => [[id, words]], sortField: () => id, sortName: () => words, dir: () => dir, setSort(id), flip(),
  //      filtersOn: () => bool, unapplied: () => words, openFilters(), canSave: () => bool, save() }
  function sortSheet(o) {
    const row = (label, ...kids) => h("label", { class: "row sfrow" }, h("span", {}, label), ...kids);
    const pick = (label, opts, value, onchange) => { const sel = h("select", { "aria-label": label, onchange: e => onchange(e.target.value) }, opts.map(([v, l]) => h("option", { value: v }, l))); sel.value = value; return row(label, sel); };
    const seg = (label, opts, value, onpick) => h("div", { class: "row sfrow" }, h("span", {}, label), h("div", { class: "seg", role: "group", "aria-label": label },
      opts.map(([v, l]) => h("button", { type: "button", class: "btn line" + (v === value ? " on" : ""), "aria-pressed": String(v === value), onclick: () => { onpick(v); paint(); } }, l))));
    const body = h("div", { class: "sfsheet" });
    const paint = () => {
      const vw = o.views && o.views(), sv = o.saved && o.saved(), fields = o.sortFields(), field = o.sortField();
      fill(body,
        vw && !isPhone() ? seg("View", [["card", "Cards"], ["list", "List"]], vw.view, v => vw.set(v)) : null,          // a phone: ⋮ > Rows
        seg("Search", [["like", "Contains"], ["exact", o.exactWord || "Exact code"]], o.mode(), v => o.setMode(v)),
        sv ? pick("Saved search", sv.names.map(n => [n, n]), sv.current, v => sv.apply(v)) : null,
        pick("Sort by", fields.some(f => f[0] === field) ? fields : [...fields, [field, o.sortName()]], field, v => { o.setSort(v); paint(); }),
        seg("Order", [["asc", "Ascending"], ["desc", "Descending"]], o.dir(), v => { if (o.dir() !== v) o.flip(); }),
        h("div", { class: "row sfrow" }, h("span", {}, "Filters"), h("button", { type: "button", class: "btn line", onclick: () => leave(o.openFilters) }, (o.filtersOn() ? "Change the filters…" : "Filter the rows…") + o.unapplied()),
          o.canSave() ? h("button", { type: "button", class: "btn", onclick: () => leave(o.save) }, "Save this search…") : null));
    };
    paint();
    // a phone: the shared bottom sheet (package E); anywhere else (a screen that stopped being a phone meanwhile) the dialog
    let s = null;
    const leave = then => { if (s) { s.remove(); then(); } else shutSheet().then(then); };
    if (isPhone()) { bottomSheet("Sort and filter", body, h("button", { type: "button", class: "btn fill", onclick: () => shutSheet() }, "Done"), "sfbs"); return; }
    s = dialog("Sort and filter", body, [h("button", { type: "button", class: "btn fill", onclick: () => s.remove() }, "Done")]);
    s.firstElementChild.classList.add("sheet");
  }

  const TYPE_PAUSE = 300;          // ms after the last key before a like search runs (GP, 7 Dec 2026)
  // "Showing 100 of 1,696 records", "1 record" (Right cost's words)
  const showing = (shown, n, lead) => n === 1 ? "1 record" : `${lead ? "Showing " : ""}${Math.min(shown, n).toLocaleString("en-IN")} of ${n.toLocaleString("en-IN")} records`;
  const searchChip = (active, max, clear) => h("span", { class: "chip" }, `${active.mode === "exact" ? "Exact" : "Search"}: ${active.text.length > max ? active.text.slice(0, max) + "…" : active.text}`,
    tipOn(h("button", { type: "button", onclick: clear }, "✕"), "Clear the search"));
  // a pasted list (new lines or tabs): its entries with commas, as Right cost's search box does
  function terms(text) { return (/[\n,\t]/.test(text) ? text.split(/[\n,\t]+/) : text.split(/ +/)).map(t => t.trim()).filter(Boolean); }

  // ================================================================ a list on the server, on Right cost's table
  const VERSION = 1;
  const KEY = id => `rp-table:${id}:v${VERSION}`;
  const ids = (list, ok) => Array.isArray(list) ? [...new Set(list.filter(x => typeof x === "string" && ok.includes(x)))] : [];
  // the look Right cost's list has from its page (.main.listpage, web/rightcost.css), given to a list on any page: its rows
  // scroll in the table's box on a computer; on a phone the page scrolls, the cards one column; the next page's line
  const LOOK = `.rpt .cards { align-content: start; grid-auto-rows: max-content; }
.rpt .more .morebtn { background: none; border: 0; padding: 4px 8px; font: inherit; color: var(--text2); cursor: pointer; text-decoration: underline dotted; }
.rpt .more .morebtn:disabled { text-decoration: none; cursor: default; }
.rpt .more .err { color: var(--above); }
.rpt .card.rpt-own .txt { padding-left: 36px; }
@media (max-width: 699.98px), (max-height: 499.98px) {
  .rpt .gridwrap.paged { display: block; overflow: clip; }
  .rpt .gridscroll { max-height: none; min-height: 0; overflow-x: auto; overflow-y: hidden; }
  .rpt .cards { max-height: none; overflow: visible; grid-template-columns: repeat(auto-fill, minmax(min(100%, 330px), 1fr)) !important; gap: 10px; }
}`;
  const looked = () => { if (!document.getElementById("rpt-look")) document.head.append(h("style", { id: "rpt-look" }, LOOK)); };
  function list(cfg) {
    looked();
    // a check may ask for smaller pages (window.RP_TABLE_PAGE_SIZE, set before the app starts), so paging is proved on the
    // small made-up data, never on a big database
    const pageSize = Math.max(5, Math.min(500, Number(window.RP_TABLE_PAGE_SIZE) || cfg.pageSize || 100));
    const allCols = [{ id: "select", header: "", width: 40, pinned: true, type: "select" }].concat(cfg.columns.map(c => Object.assign({ width: 120 }, c, { pinned: !!c.pin, type: c.type || (c.num ? "num" : null) })));
    const colIds = allCols.map(c => c.id), attrIds = (cfg.filters || []).map(f => f.id), viewNames = (cfg.views || []).map(v => v.name);
    const local = !!cfg.local;          // the rows held in the browser (the page's), not asked of the server
    const sortable = c => local ? c.type !== "select" && c.sort !== false : !!c.sort;
    // ---------------------------------------------------------------- the view kept in this browser
    function clean(raw) {
      if (!raw || typeof raw !== "object" || Array.isArray(raw) || raw.v !== VERSION) return {};
      const out = { order: ids(raw.order, colIds), hidden: ids(raw.hidden, colIds), shown: ids(raw.shown, colIds), widths: {} };
      if (raw.widths && typeof raw.widths === "object" && !Array.isArray(raw.widths)) for (const [k, w] of Object.entries(raw.widths)) if (colIds.includes(k) && Number.isFinite(w) && w >= 40 && w <= 1200) out.widths[k] = w;
      for (const k of ["view", "viewPhone"]) if (raw[k] === "card" || raw[k] === "list") out[k] = raw[k];
      if (raw.density === "compact" || raw.density === "detailed") out.density = raw.density;
      if (Number.isFinite(raw.cardSize) && raw.cardSize >= 80 && raw.cardSize <= 200) out.cardSize = raw.cardSize;
      if (raw.mode === "like" || raw.mode === "exact") out.mode = raw.mode;
      const s = raw.sort;
      if (s && typeof s === "object" && allCols.some(c => c.id === s.field && sortable(c)) && (s.dir === "asc" || s.dir === "desc")) out.sort = { field: s.field, dir: s.dir };
      out.filters = cleanFilters(raw.filters);
      if (typeof raw.saved === "string" && raw.saved.length <= 80) out.saved = raw.saved;
      if (Array.isArray(raw.searches)) out.searches = raw.searches.filter(x => x && typeof x === "object" && typeof x.name === "string" && x.name.length <= 80).map(x => ({ name: x.name, filters: cleanFilters(x.filters),
        search: x.search && typeof x.search.text === "string" && x.search.text.length <= 4000 && (x.search.mode === "like" || x.search.mode === "exact") ? { text: x.search.text, mode: x.search.mode } : null })).slice(0, 50);
      if (out.saved && !viewNames.includes(out.saved) && !(out.searches || []).some(x => x.name === out.saved)) delete out.saved;
      return out;
    }
    function cleanFilters(f) {
      const out = {};
      if (!f || typeof f !== "object" || Array.isArray(f)) return out;
      for (const [k, v] of Object.entries(f)) {
        const a = (cfg.filters || []).find(x => x.id === k);
        if (!a) continue;
        if (a.text) { if (typeof v === "string" && v.trim() && v.length <= 200) out[k] = v.trim(); }
        else if (Array.isArray(v)) { const vs = v.filter(x => typeof x === "string" && x.length <= 200); if (vs.length) out[k] = [...new Set(vs)].slice(0, 200); }
      }
      return out;
    }
    function read() {
      try {
        const t = localStorage.getItem(KEY(cfg.id));
        if (t !== null) return clean(JSON.parse(t));
        // the table tool's earlier view of this list (part F3, "rp-grid:<id>:v1"): read once, then removed
        const old = localStorage.getItem(`rp-grid:${cfg.id}:v1`);
        if (old === null) return {};
        localStorage.removeItem(`rp-grid:${cfg.id}:v1`);
        const o = JSON.parse(old);
        if (!o || typeof o !== "object" || o.v !== 1) return {};
        const f = {}; if (o.filters && typeof o.filters === "object") for (const [k, v] of Object.entries(o.filters)) if (typeof v === "string") f[k] = (cfg.filters || []).some(x => x.id === k && x.text) ? v : [v];
        const back = clean({ v: VERSION, order: o.order, hidden: o.hidden, shown: o.shown, widths: o.widths, viewPhone: o.mode === "table" ? "list" : o.mode === "cards" ? "card" : undefined,
          sort: o.sort && { field: o.sort.id, dir: o.sort.dir }, filters: f });
        write(back);
        return back;
      } catch (e) { return {}; }
    }
    function write(v) { try { localStorage.setItem(KEY(cfg.id), JSON.stringify(Object.assign({ v: VERSION }, v))); } catch (e) { /* a private window: this visit only */ } }
    const kept = read();
    const L = { id: cfg.id, cfg, rows: [], total: null, data: null, loaded: false, loading: false, error: null, moreError: null, seq: 0,
      search: { text: "", mode: kept.mode || "like", active: null }, filters: kept.filters || {}, sort: kept.sort || Object.assign({}, cfg.sort),
      saved: kept.saved || "Default", selection: new Map(), cols: { order: kept.order && kept.order.length ? kept.order : null, hidden: new Set(kept.hidden || []), shown: new Set(kept.shown || []), widths: kept.widths || {} },
      view: kept.view || "list", viewPhone: kept.viewPhone || "card", density: kept.density || "compact", cardSize: kept.cardSize || 115, searches: kept.searches || [], memo: {},
      el: h("div", { class: "rpt" + (cfg.fillPage ? " rpt-fill" : ""), "data-table": cfg.id }) };          // fillPage: the list is the page, its card to the screen's foot (GP, 17 Dec 2026)
    const save = () => write({ order: L.cols.order, hidden: [...L.cols.hidden], shown: [...L.cols.shown], widths: L.cols.widths, view: L.view, viewPhone: L.viewPhone, density: L.density, cardSize: L.cardSize,
      mode: L.search.mode, sort: L.sort, filters: L.filters, saved: L.saved, searches: L.searches });
    L.keep = save;
    const view = () => isPhone() ? L.viewPhone : L.view;
    const setView = v => { if (isPhone()) L.viewPhone = v; else L.view = v; save(); paint(); };
    const keyOf_ = r => String(cfg.key ? cfg.key(r) : r.id);
    L.ag = {};          // AG Grid's slot (web/pages/ag-table.js): the grid drawn and the widths it measured

    // ---------------------------------------------------------------- the columns (Right cost's rules)
    const usable = () => allCols.filter(c => !c.can || c.can());
    const isPin = c => isPhone() ? c.id === cfg.code : !!c.pinned;
    const fixedCol = c => c.pinned;
    function colOrder() {
      const all = usable(), order = L.cols.order || all.map(c => c.id);
      const cols = order.map(id => all.find(c => c.id === id)).filter(Boolean);
      for (const c of all) if (!cols.includes(c)) cols.push(c);
      const lead = all.filter(c => c.pinned);
      return [...lead, ...cols.filter(c => !lead.includes(c))];
    }
    // a column empty for every row loaded is hidden until ticked (as Right cost's)
    function emptyCols() {
      const out = new Set();
      if (!L.rows.length) return out;
      for (const c of usable()) {
        if (fixedCol(c) || c.keepEmpty) continue;
        if (!L.rows.some(r => { const v = valueOf(r, c); return v !== null && v !== undefined && v !== ""; })) out.add(c.id);
      }
      return out;
    }
    function colShown(c, empty) {
      if (fixedCol(c)) return true;
      if (L.cols.hidden.has(c.id)) return false;
      if (L.cols.shown.has(c.id)) return true;
      return !c.hidden && !empty.has(c.id);
    }
    const columns = () => { const empty = emptyCols(); return colOrder().filter(c => colShown(c, empty)); };
    L.columns = () => columns().filter(c => c.type !== "select");
    const widthOf = c => L.cols.widths[c.id] || (isPhone() && c.id === cfg.code ? 132 : c.width);
    function valueOf(r, c) {
      let v;
      try { v = c.value ? c.value(r) : r[c.id] !== undefined && typeof r[c.id] !== "object" ? r[c.id] : cellText(r, c); } catch (e) { v = null; }
      if (v instanceof Node) v = (v.textContent || "").replace(/\s+/g, " ").trim();
      if (typeof v === "number") return Number.isFinite(v) ? v : null;
      if (typeof v === "boolean") return v ? "yes" : "no";
      return v === null || v === undefined || v === "" ? null : String(v);
    }
    function cellText(r, c) { const n = cellNode(r, c); return n instanceof Node ? (n.textContent || "").replace(/\s+/g, " ").trim() : n; }
    function cellNode(r, c) { let v; try { v = c.cell ? c.cell(r) : r[c.id]; } catch (e) { v = ""; } return v === null || v === undefined ? "" : v; }

    // ---------------------------------------------------------------- asking the server
    const filtersOn = () => Object.keys(L.filters).length > 0;
    const query = offset => {
      const f = {};
      for (const [k, v] of Object.entries(L.filters)) f[k] = Array.isArray(v) ? v.join("\n") : v;
      if (L.search.active && L.search.active.mode === "exact") f.match = "exact";
      return { q: L.search.active ? L.search.active.text : "", sort: L.sort.field || "", dir: L.sort.dir || "desc", offset, limit: pageSize, filters: f };
    };
    L.query = () => query(0);

    // ---------------------------------------------------------------- the rows held in the browser (cfg.local)
    // the same answer as the server's ({ rows: a page, total }), worked out here from the page's rows: the filters, the
    // search and the sort as the view has them, then the page asked (offset, limit)
    const filterOf = id => (cfg.filters || []).find(x => x.id === id);
    function fieldOf(f, r) {
      let v;
      try { v = f.value ? f.value(r) : r[f.id] !== undefined && r[f.id] !== null && typeof r[f.id] !== "object" ? r[f.id] : (c => c ? valueOf(r, c) : null)(allCols.find(x => x.id === f.id)); } catch (e) { v = null; }
      return v === null || v === undefined ? "" : String(v);
    }
    // a row kept by a filter: a text filter, the text in its value (or its test); else one of the values ticked
    const passes = (f, r, v) => f.text ? (f.test ? !!f.test(r, v) : fieldOf(f, r).toLowerCase().includes(String(v).toLowerCase()))
      : v.some(x => f.test ? !!f.test(r, x) : fieldOf(f, r) === x);
    function keptBy(rows, filters, skip) {
      for (const [id, v] of Object.entries(filters || {})) { const f = filterOf(id); if (f && id !== skip) rows = rows.filter(r => passes(f, r, v)); }
      return rows;
    }
    // the search, as Right cost's and the server's (rules/table_tool.py matcher): "like" finds every word typed, or any
    // entry of a pasted list; "exact" the rows whose code is one of the entries (cfg.exactWhole: the whole text typed)
    function searched(rows, s) {
      if (!s) return rows;
      if (cfg.local.match) return rows.filter(r => cfg.local.match(r, s.text, s.mode));
      const list = /[\n,\t]/.test(s.text), ts = terms(s.text).map(t => t.toLowerCase());
      if (s.mode === "exact") {
        const want = new Set(list || !cfg.exactWhole ? ts : [s.text.trim().replace(/\s+/g, " ").toLowerCase()]), code = allCols.find(c => c.id === cfg.code);
        return rows.filter(r => want.has(String((code ? valueOf(r, code) : keyOf_(r)) ?? "").trim().toLowerCase()) || (cfg.exactKey && want.has(keyOf_(r).toLowerCase()))
          || (cfg.local.exact && alsoExact(r).some(v => want.has(v))));
      }
      const hayCols = usable().filter(c => c.type !== "select" && c.export !== false);
      const hay = r => (cfg.local.hay ? String(cfg.local.hay(r) ?? "") : hayCols.map(c => valueOf(r, c)).filter(v => v !== null).join(" \u0001 ")).toLowerCase();
      return rows.filter(r => { const t = hay(r); return list ? ts.some(x => t.includes(x)) : ts.every(x => t.includes(x)); });
    }
    const alsoExact = r => { let a; try { a = cfg.local.exact(r); } catch (e) { a = null; } return (Array.isArray(a) ? a : []).filter(v => v !== null && v !== undefined).map(v => String(v).trim().toLowerCase()); };
    // the sort: a blank last whichever way, numbers before words, words as a person reads them (9 before 10); ties as they came
    function sorted(rows) {
      const c = usable().find(x => x.id === L.sort.field && sortable(x));
      if (!c) return rows;
      const by = r => { let v; try { v = c.sortBy ? c.sortBy(r) : valueOf(r, c); } catch (e) { v = null; } return v === undefined || v === "" || (typeof v === "number" && !Number.isFinite(v)) ? null : v; };
      const sign = L.sort.dir === "asc" ? 1 : -1, keyed = rows.map((r, i) => [by(r), i, r]);
      keyed.sort((a, b) => {
        if (a[0] === null || b[0] === null) return a[0] === b[0] ? a[1] - b[1] : a[0] === null ? 1 : -1;
        if ((typeof a[0] === "number") !== (typeof b[0] === "number")) return typeof a[0] === "number" ? -1 : 1;
        const d = typeof a[0] === "number" ? a[0] - b[0] : String(a[0]).localeCompare(String(b[0]), "en", { numeric: true, sensitivity: "base" });
        return d ? d * sign : a[1] - b[1];
      });
      return keyed.map(x => x[2]);
    }
    // a filter's values and how many rows have each: of the rows the search and the other filters (as being picked) keep
    function localValues(f, draft) {
      if (f.text) return [];
      const pool = searched(keptBy(L.all || [], draft || L.filters, f.id), L.search.active);
      const opts = f.options ? (typeof f.options === "function" ? f.options(L) : f.options) || [] : null;
      if (opts) return opts.map(([v, w]) => [String(v), w === undefined ? String(v) : w, pool.filter(r => passes(f, r, [String(v)])).length]);
      const counts = new Map();
      for (const r of pool) { const v = fieldOf(f, r); if (v) counts.set(v, (counts.get(v) || 0) + 1); }
      return [...counts.keys()].sort((a, b) => counts.get(b) - counts.get(a) || a.localeCompare(b, "en", { numeric: true })).map(v => [v, v, counts.get(v)]);
    }
    const valuesOf = (f, draft) => !local || f.values ? f.values(L) || [] : localValues(f, draft);
    const source = !local ? cfg.source : {
      async load(q) {
        let all = cfg.local.rows();
        if (all && typeof all.then === "function") all = await all;
        L.all = Array.isArray(all) ? all : [];
        for (const r of L.all) { const k = keyOf_(r); if (L.selection.has(k)) L.selection.set(k, r); }          // a ticked row: as read now
        L.matched = sorted(searched(keptBy(L.all, L.filters), L.search.active));
        return { rows: L.matched.slice(q.offset, q.offset + q.limit), total: L.matched.length, data: null };
      },
    };
    // more: the next page added under the rows shown (nothing else drawn again, the scroll kept); fresh: the rows shown asked
    // again in place (a list being worked out again); else the first page
    async function load(more, fresh) {
      // a list on the server: a kept value its filter's values already rule out (a fixed list) dropped before asking
      if (!more && L.pruneNext && !local && prune()) { save(); if (cfg.onFilters) cfg.onFilters(L); }
      const my = ++L.seq;
      L.loading = true; L.error = null; L.moreError = null;
      // a new search asked: the last answer's "No Results For" words go (they were for the search before)
      if (!more && !fresh) { L.rows = []; L.total = null; L.selection.clear(); if (L.data && L.data.exact_missing) L.data = Object.assign({}, L.data, { exact_missing: null }); paint(); }
      if (more) tailState();
      try {
        let rows, d;
        if (fresh) {
          const want = Math.max(pageSize, L.rows.length);
          rows = [];
          do {
            d = await source.load(Object.assign(query(rows.length), { limit: Math.min(500, want - rows.length) }));
            if (my !== L.seq) return;
            rows = rows.concat(d.rows);
          } while (d.rows.length && rows.length < want && rows.length < d.total);
        } else {
          d = await source.load(query(more ? L.rows.length : 0));
          if (my !== L.seq) return;
          rows = d.rows;
        }
        L.rows = more ? L.rows.concat(rows) : rows; L.total = d.total; L.data = d.data; L.loaded = true; L.loading = false;
        if (!more && L.pruneNext) { L.pruneNext = false; if (prune()) { save(); changed(); return; } }          // asked again without them
        if (!(more && appendRows(rows))) paint();
        else tailState();
      } catch (e) {
        if (my !== L.seq) return;
        L.loading = false;
        // a further page that failed: the rows shown stay, the error and Try again are where the next page goes
        if (more) { L.moreError = e.message || String(e); tailState(); }
        else { L.error = e.message || String(e); L.loaded = true; paint(); }
      }
      if (cfg.onLoad) keepCaret(() => cfg.onLoad(L));          // a page that draws itself again around the table: the search box keeps the focus
    }
    // GP, 7 Dec 2026: a filter's value kept from an earlier visit (the view kept in this browser, a saved search) that no
    // longer exists is dropped without a word: a list in the browser, a value no row has (whatever the other filters); a list
    // on the server, a value its filter's values (the server's, over the whole list) no longer hold. Never for an empty page
    // the other filters make. True when one was dropped.
    function prune() {
      let gone = false;
      for (const [id, v] of Object.entries(L.filters)) {
        const f = filterOf(id);
        if (!f || !Array.isArray(v)) continue;
        let keep;
        if (local) keep = x => (L.all || []).some(r => passes(f, r, [x]));
        else {
          let known = []; try { known = f.values(L) || []; } catch (e) { known = []; }
          if (!known.length) continue;          // the values not known: nothing dropped
          keep = x => known.some(y => String(y[0]) === x);
        }
        const now = v.filter(keep);
        if (now.length === v.length) continue;
        gone = true;
        if (now.length) L.filters[id] = now; else delete L.filters[id];
      }
      return gone;
    }
    L.pruneNext = Object.keys(L.filters).length > 0;
    L.reload = () => load(false);
    L.refresh = () => (!L.loaded || L.error ? load(false) : load(false, true));
    L.more = () => { if (!L.loading && L.total !== null && L.rows.length < L.total) load(true); };
    const changed = () => { if (cfg.onFilters) cfg.onFilters(L); load(false); };

    // ---------------------------------------------------------------- the search, the saved views, the sort, the filters
    // GP, 7 Dec 2026: a like search runs as it is typed, after a short pause (an exact one on Enter or Search, as before); on
    // the server only the latest answer is drawn (load's seq)
    function typed() {
      clearTimeout(L.typing);
      if (L.search.mode !== "like") return;
      L.typing = setTimeout(() => {
        const t = L.search.text.trim(), a = L.search.active;
        if (L.search.mode !== "like" || (a ? a.mode === "like" && a.text === t : !t)) return;
        runSearch("like");
      }, TYPE_PAUSE);
    }
    function runSearch(mode) { clearTimeout(L.typing); L.search.mode = mode; const t = L.search.text.trim(); L.search.active = t ? { text: t, mode } : null; save(); changed(); }
    L.runSearch = runSearch;
    const views = () => [...(cfg.views || [{ name: "Default", filters: {} }]), ...L.searches];
    function applySaved(x) {
      if (!x) return;
      L.saved = x.name; L.filters = JSON.parse(JSON.stringify(x.filters || {})); L.pruneNext = true;
      if (x.sort) L.sort = Object.assign({}, x.sort);
      if (x.search) { L.search.active = Object.assign({}, x.search); L.search.text = x.search.text; } else if (x.search === null || x.name === "Default") { L.search.active = null; L.search.text = ""; }
      if (L.input) L.input.value = L.search.text;
      save(); changed();
    }
    L.applySaved = name => applySaved(views().find(x => x.name === name));
    L.setFilters = (f, name) => { L.filters = cleanFilters(f); L.saved = name || (views().find(x => x.name !== "Default" && sameFilters(x.filters, L.filters) && !L.search.active) || {}).name || (sameFilters((views()[0] || {}).filters, L.filters) ? "Default" : "Default"); save(); changed(); };
    const sameFilters = (a, b) => JSON.stringify(Object.entries(a || {}).sort()) === JSON.stringify(Object.entries(b || {}).sort());
    // the saved view the filters are now, else Default (as Right cost: a filter changed by hand is "Default")
    const sortFields = () => cfg.sortFields || usable().filter(sortable).map(c => [c.id, c.sortLabel || c.header]);
    const sortName = () => { const f = sortFields().find(x => x[0] === L.sort.field); if (f) return f[1]; const c = allCols.find(x => x.id === L.sort.field); return c ? c.header : L.sort.field || "Sort"; };
    const firstDir = c => c.firstDir || (c.num ? "desc" : "asc");
    function setSort(k) { const c = allCols.find(x => x.id === k); L.sort = { field: k, dir: c ? firstDir(c) : "asc" }; save(); load(false); }
    function flipSort() { L.sort = { field: L.sort.field, dir: L.sort.dir === "asc" ? "desc" : "asc" }; save(); load(false); }
    L.setSort = (k, dir) => { L.sort = { field: k, dir: dir || L.sort.dir }; save(); load(false); };
    const canSave = () => L.saved === "Default" && L.total > 0 && (filtersOn() || !!L.search.active);
    function saveSearchPrompt() {
      const name = h("input", { type: "text", placeholder: "For example: " + (cfg.saveExample || "my search") });
      const d = dialog("Save search", [h("p", { class: "sub" }, "Keep these filters and the search under a name, to choose again from the saved search list."), name],
        [h("button", { type: "button", class: "btn", onclick: () => d.remove() }, "Not now"), h("button", { type: "button", class: "btn fill", onclick: () => {
          const n = name.value.trim(); if (!n) return name.focus();
          if (viewNames.includes(n)) { toast("That name is one of the list's own views: choose another", false); return name.focus(); }
          L.searches = [...L.searches.filter(s => s.name !== n), { name: n, filters: JSON.parse(JSON.stringify(L.filters)), search: L.search.active }]; L.saved = n; save();
          d.remove(); toast("Saved"); paint();
        } }, "Save")]);
      name.addEventListener("keydown", e => { if (e.key === "Enter") d.querySelector(".btn.fill").click(); });
    }
    function deleteSaved() {
      const sel = h("select", {}, L.searches.map(s => h("option", {}, s.name)));
      const d = dialog("Delete a saved search", sel, [h("button", { type: "button", class: "btn", onclick: () => d.remove() }, "Cancel"), h("button", { type: "button", class: "btn fill", onclick: () => {
        L.searches = L.searches.filter(s => s.name !== sel.value); if (L.saved === sel.value) L.saved = "Default"; save(); d.remove(); toast("Deleted"); paint(); } }, "Delete")]);
    }
    const attrs = () => (cfg.filters || []).map(f => ({ id: f.id, label: f.label, text: !!f.text, placeholder: f.placeholder }));
    function openFilters() {
      filterDrawer({ attrs: attrs(), current: L.filters, memo: L.memo,
        values: (a, draft) => { const f = cfg.filters.find(x => x.id === a.id); let v = []; try { v = valuesOf(f, draft); } catch (e) { v = []; }
          // a value applied that the list no longer offers stays tickable, so it can be taken off
          for (const x of L.filters[a.id] || []) if (!v.some(y => y[0] === x)) v = v.concat([[x, x, null]]);
          return v; },
        apply: d => { L.filters = cleanFilters(d); L.saved = "Default"; save(); changed(); } });
    }
    L.openFilters = openFilters;
    function filterWords(id, v) {
      const f = (cfg.filters || []).find(x => x.id === id); if (!f) return "";
      if (f.text) return `${f.label}: ${v}`;
      let opts = []; try { opts = valuesOf(f); } catch (e) { opts = []; }
      return `${f.label}: ${v.map(x => { const o = opts.find(y => y[0] === x); return o ? o[1] : x; }).join(", ")}`;
    }

    // ---------------------------------------------------------------- export: as shown, and the ticked rows
    async function exportShown(fmt) {
      if (local) return postShown(fmt, L.matched || L.rows, (cfg.exportShown || {}).name || cfg.label);
      const cols = L.columns().filter(c => c.export !== false).map(c => c.id);
      try {
        toast("Preparing the download…");
        const p = cfg.source.query(Object.assign({}, query(0), { offset: undefined, limit: undefined }));
        p.set("cols", cols.join(",")); p.set("fmt", fmt);
        const name = await RP.grid.save(await fetch(cfg.download(p)), `${cfg.label}.${fmt}`);
        toast(`Downloaded ${name}`);
      } catch (e) { toast(e.message || String(e), false); }
    }
    async function exportPicked(fmt) {
      return postShown(fmt, (local ? L.matched || L.rows : L.rows).filter(r => L.selection.has(keyOf_(r))), `${cfg.label} ticked`);
    }
    // the rows given, as shown (the columns shown, in their order), written by the page's own address (POST {shown})
    async function postShown(fmt, list_, name_) {
      const cols = L.columns().filter(c => c.export !== false);
      try {
        toast("Preparing the download…");
        const shown = { fmt, name: name_, heads: cols.map(c => c.header), rows: list_.map(r => cols.map(c => valueOf(r, c))) };
        const name = await RP.grid.save(await fetch(cfg.exportShown.url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ shown }) }), `${shown.name}.${fmt}`);
        toast(`Downloaded ${name}`);
      } catch (e) { toast(e.message || String(e), false); }
    }
    L.exportShown = exportShown; L.exportPicked = exportPicked;
    // a list in the browser exports through its page's own address; a list on the server through its download (none: no Export)
    const canExport = (!local && !!cfg.download) || !!cfg.exportShown;
    const moreMenu = e => menu(e.currentTarget, [...(cfg.more ? cfg.more(L) : []).filter(Boolean),
      view() === "list" ? { label: "Columns…", run: () => columnChooser() } : null,
      L.rows.length && canExport ? "-" : null,
      L.rows.length && canExport ? { label: "Export CSV, as shown", run: () => exportShown("csv") } : null,
      L.rows.length && canExport ? { label: "Export Excel, as shown", run: () => exportShown("xlsx") } : null,
      L.selection.size && cfg.exportShown ? { label: `Export the ${words(L.selection.size)} ticked, CSV`, run: () => exportPicked("csv") } : null,
      L.selection.size && cfg.exportShown ? { label: `Export the ${words(L.selection.size)} ticked, Excel`, run: () => exportPicked("xlsx") } : null,
      // a phone's one control for how the rows look (package E): compact rows, the detailed cards, or the table
      ...(isPhone() ? ["-", { head: "Rows" }, { label: "Compact", on: view() === "card" && L.density === "compact", run: () => { L.density = "compact"; setView("card"); } },
        { label: "Detailed", on: view() === "card" && L.density === "detailed", run: () => { L.density = "detailed"; setView("card"); } },
        { label: "Table", on: view() === "list", run: () => setView("list") }] : [])].filter(Boolean), { right: true, title: "More" });

    // ---------------------------------------------------------------- the columns panel
    function columnChooser() {
      const empty = emptyCols(), pin = allCols.filter(c => c.pinned && c.type !== "select").map(c => c.header);
      const p = columnsPanel({ host: L.el.querySelector(".gridwrap"),
        note: "Tick to show. Drag to reorder. " + (isPhone() ? `${(allCols.find(c => c.id === cfg.code) || {}).header || "The code"} stays put.` : `${pin.join(" and ")} ${pin.length === 1 ? "stays" : "stay"} put.`) + " A column empty for every row in view is hidden until ticked.",
        items: colOrder().filter(c => !fixedCol(c)).map(c => ({ id: c.id, label: c.header, on: colShown(c, empty), empty: empty.has(c.id) })),
        toggle: (id, on, panel) => {
          if (on) { L.cols.hidden.delete(id); L.cols.shown.add(id); } else { L.cols.hidden.add(id); L.cols.shown.delete(id); }
          save(); paint(); const w = L.el.querySelector(".gridwrap"); if (w) w.append(panel);
        },
        drop: (from, to) => { const o = colOrder().map(x => x.id); o.splice(o.indexOf(from), 1); o.splice(o.indexOf(to), 0, from); L.cols.order = o; save(); paint(); columnChooser(); },
        reset: () => {
          const was = { order: L.cols.order, hidden: [...L.cols.hidden], shown: [...L.cols.shown], widths: Object.assign({}, L.cols.widths) };
          L.cols = { order: null, hidden: new Set(), shown: new Set(), widths: {} }; RP.ag.reset(L.ag); save(); paint(); columnChooser();
          toast("Columns set back to the default", true, { undo: () => {
            L.cols = { order: was.order, hidden: new Set(was.hidden), shown: new Set(was.shown), widths: was.widths }; save();
            const open = !!L.el.querySelector(".colpanel"); paint(); if (open) columnChooser(); toast("Columns as they were");
          } });
        } });
      return p;
    }
    L.columnChooser = columnChooser;
    function startResize(e, c) {
      e.preventDefault(); e.stopPropagation();
      const x0 = e.clientX, w0 = widthOf(c), cols = columns();
      const move = ev => { L.cols.widths[c.id] = Math.max(40, w0 + ev.clientX - x0); const tbl = L.el.querySelector("table.grid"); if (tbl) { const i = cols.indexOf(c); tbl.querySelectorAll("col")[i].style.width = L.cols.widths[c.id] + "px"; tbl.style.width = cols.reduce((a, x) => a + widthOf(x), 0) + "px"; } };
      const up = () => { removeEventListener("mousemove", move); removeEventListener("mouseup", up); save(); paint(); };
      addEventListener("mousemove", move); addEventListener("mouseup", up);
    }

    // ---------------------------------------------------------------- the rows: the table, the cards, a phone's compact rows
    const picked = r => L.selection.has(keyOf_(r));
    const pick = (r, on) => { if (on) L.selection.set(keyOf_(r), r); else L.selection.delete(keyOf_(r)); };
    const ticked = () => { paint(); };
    function cell(r, c, cls, pinStyle) {
      const st = pinStyle(c);
      if (c.type === "select") { const b = h("input", { type: "checkbox", class: "cb", "aria-label": `Select ${cfg.title ? cfg.title(r) : keyOf_(r)}` }); b.checked = picked(r); b.addEventListener("change", () => { pick(r, b.checked); ticked(); }); return h("td", { class: cls(c), style: st }, b); }
      const v = cellNode(r, c), txt = v instanceof Node ? null : String(v);
      return h("td", { class: cls(c, [c.wrap ? "wrap" : "", c.tdClass || ""].filter(Boolean).join(" ")), style: st, "data-col": c.id, title: txt && txt.length > 18 ? txt : null }, c.wrap ? h("span", { class: "c2" }, v) : v);
    }
    const left = () => L.total === null ? 0 : L.total - L.rows.length;
    function tail() {
      if (!(left() > 0) || L.error) return null;
      if (L.moreError) return h("div", { class: "more rpt-more rpt-moreerr", role: "alert" }, h("span", { class: "err" }, `The next ${words(Math.min(pageSize, left()))} could not be loaded: ${L.moreError} `),
        h("button", { type: "button", class: "btn line", onclick: () => L.more() }, "Try again"));
      return h("div", { class: "more rpt-more" }, h("button", { type: "button", class: "morebtn", disabled: L.loading ? true : null, onclick: () => L.more() },
        L.loading ? "Loading…" : `Scroll for the next ${words(Math.min(pageSize, left()))}…`));
    }
    function gridOpts(skeleton) {
      return { cols: columns(), shown: L.rows, skeleton, picked, pickAll: (rows, on) => { rows.forEach(r => pick(r, on)); ticked(); },
        head: c => c.header, canSort: sortable, sortedBy: c => L.sort.field === c.id, dir: L.sort.dir, isPin, width: widthOf, cell, rowClass: r => [picked(r) ? "picked" : "", cfg.rowClass ? cfg.rowClass(r) || "" : ""].join(" ").trim() || null,
        onSort: c => { if (!sortable(c)) return; L.sort = { field: c.id, dir: L.sort.field === c.id ? (L.sort.dir === "asc" ? "desc" : "asc") : firstDir(c) }; save(); load(false); },
        resize: startResize, tail: tail(), chooser: () => columnChooser(), label: cfg.label, tableClass: cfg.tableClass, grow: !!cfg.grow, stretch: cfg.stretch,          // the box as tall as its rows, the page the one scroll (GP, 13 Dec 2026)
        // AG Grid (dec11 C15): its slot, the list drawn again once it is here, a width or an order dragged kept in the view
        slot: L.ag, redraw: () => { if (L.el.isConnected) paint(); }, key: keyOf_, dragged: c => L.cols.widths[c.id],
        onWidth: (c, w) => { L.cols.widths[c.id] = w; save(); },
        onOrder: ids => { L.cols.order = reorder(colOrder().map(c => c.id), ids.filter(id => id !== "select")); save(); paint(); },
        drawn: () => watchEnd() };
    }
    const fig = (label, v, cls) => h("span", { class: "mv" + (cls ? " " + cls : "") }, h("small", {}, label), h("b", {}, v === "" || v === null || v === undefined ? "—" : v));
    const openRow = r => { if (cfg.open) cfg.open(r); };
    // a card that is a node of the page's own (its controls kept): the tick box beside it (a list in the browser)
    function ownCard(r, node, compact) {
      const k = keyOf_(r), ck = h("input", { type: "checkbox", class: "cb", "aria-label": `Select ${cfg.title ? cfg.title(r) : k}` }); ck.checked = picked(r);
      ck.addEventListener("change", () => { pick(r, ck.checked); ticked(); });
      const cls = [compact ? "crow" : "card", "rpt-own", picked(r) ? "picked" : "", cfg.rowClass ? cfg.rowClass(r) || "" : ""].filter(Boolean).join(" ");
      return h("div", { class: cls, role: compact ? "listitem" : null, "data-key": k }, h("label", { class: "ck", onclick: e => e.stopPropagation() }, ck), h("div", { class: compact ? "ctext" : "txt" }, node));
    }
    function cardOf(r) {
      const own = cfg.card(r); if (own instanceof Node) return ownCard(r, own, false);
      const k = keyOf_(r), c = own || {}, ck = h("input", { type: "checkbox", class: "cb", "aria-label": `Select ${c.code || k}` }); ck.checked = picked(r);
      ck.addEventListener("change", () => { pick(r, ck.checked); ticked(); });
      const card = h("div", { class: "card" + (picked(r) ? " picked" : ""), "data-key": k, role: "link", tabindex: "0", "aria-label": `Open ${c.code || k}`, onclick: () => openRow(r), onkeydown: e => { if (e.key === "Enter" && e.target === card) openRow(r); } },
        h("div", { class: "img", style: { background: (c.tint || "#B9BEC7") + "22" }, html: svg(c.icon || "fabric") }), h("div", { class: "bar", style: { background: c.bar || "#B9BEC7" } }),
        h("div", { class: "txt" }, h("div", { class: "ctop" }, h("button", { type: "button", class: "code", onclick: e => { e.stopPropagation(); openRow(r); } }, c.code || k), c.side ? h("span", { class: "csup" }, c.side) : null),
          c.desc ? h("div", { class: "desc2", title: typeof c.desc === "string" ? c.desc : null }, c.desc) : null,
          (c.figs || []).length ? h("div", { class: "figs" }, c.figs.filter(Boolean).map(([l, v, cls]) => fig(l, v, cls))) : null,
          (c.lines || []).filter(Boolean).map(x => h("div", { class: "fig", onclick: e => { if (e.target.closest("button, a")) e.stopPropagation(); } }, x))),
        h("label", { class: "ck", onclick: e => e.stopPropagation() }, ck));
      return card;
    }
    function crowOf(r) {
      const own = cfg.card(r); if (own instanceof Node) return ownCard(r, own, true);
      const k = keyOf_(r), c = own || {}, ck = h("input", { type: "checkbox", class: "cb", "aria-label": `Select ${c.code || k}` }); ck.checked = picked(r);
      ck.addEventListener("change", () => { pick(r, ck.checked); ticked(); });
      const part = (label, v) => h("span", { class: "cf" }, h("small", {}, label), " ", h("b", {}, v === "" || v === null || v === undefined ? "—" : v));
      const row_ = h("div", { class: "crow" + (picked(r) ? " picked" : ""), role: "listitem", "data-key": k },
        h("label", { class: "ck", onclick: e => e.stopPropagation() }, ck),
        h("div", { class: "ctext", role: "link", tabindex: "0", "aria-label": `Open ${c.code || k}`, onclick: () => openRow(r), onkeydown: e => { if (e.key === "Enter") openRow(r); } },
          h("div", { class: "c1" }, h("b", { class: "ccode" }, c.code || k), c.side ? h("span", { class: "csup2" }, c.side) : null),
          (c.figs || []).length ? h("div", { class: "c2" }, c.figs.filter(Boolean).slice(0, 3).map(([l, v]) => part(l, v))) : null,
          (c.lines || []).filter(Boolean).length ? h("div", { class: "c3" }, c.lines.filter(Boolean)[0]) : null));
      row_.addEventListener("click", e => { if (!e.target.closest(".ck, .ctext")) openRow(r); });
      return row_;
    }
    // a card's least width: the size chosen (the slider), never below the list's own (cfg.cardMin: a card of the page's own
    // with its controls, the Negotiation desk's)
    const cardWidth = () => Math.max(Math.round(L.cardSize * 1.3), cfg.cardMin || 0);
    function cardsView() {
      if (isPhone() && L.density === "compact") return h("div", { class: "crows", role: "list" }, L.rows.map(crowOf), tail());
      const g = h("div", { class: "cards", style: { gridTemplateColumns: `repeat(auto-fill, minmax(${cardWidth()}px, 1fr))` } }, L.rows.map(cardOf), tail());
      return g;
    }
    // the rows of a further page added where they belong; false when the list must be drawn again
    function appendRows(rows) {
      const body = view() === "list" ? L.el.querySelector(".gridscroll table.grid tbody") : null, box = view() === "card" ? L.el.querySelector(".crows, .cards") : null;
      // AG Grid's table (dec11 C15): the rows added to the grid drawn
      if (view() === "list" && L.el.querySelector(".rpag") && RP.ag && RP.ag.append(L.ag, rows)) {
        const all = L.el.querySelector(".rpag .ag-header-cell input.cb"); if (all) { all.checked = false; all.indeterminate = L.selection.size > 0; }
        return true;
      }
      if (body) {
        const o = gridOpts(false), cols = o.cols, pins = cols.filter(isPin); let lft = 0; const lefts = {}; for (const c of pins) { lefts[c.id] = lft; lft += widthOf(c); }
        const pinStyle = c => isPin(c) ? { left: lefts[c.id] + "px" } : null;
        const cls = (c, extra) => [c.type === "num" ? "n" : "", isPin(c) ? "pin" : "", c === pins[pins.length - 1] ? "pinlast" : "", extra || ""].join(" ").trim();
        body.append(...rows.map(r => row(o, r, cols, cls, pinStyle)));
        const all = L.el.querySelector("thead input.cb"); if (all) { all.checked = false; all.indeterminate = L.selection.size > 0; }
        return true;
      }
      if (box) {
        const was = box.querySelector(".rpt-more"); if (was) was.remove();
        box.append(...rows.map(box.classList.contains("crows") ? crowOf : cardOf));
        return true;
      }
      return false;
    }
    // the count and the next page's place, after a page came (or failed)
    function tailState() {
      const was = L.el.querySelector(".rpt-more"), now = tail();
      const at = L.el.querySelector(".rpag-col") || L.el.querySelector(".gridscroll") || L.el.querySelector(".crows, .cards");
      if (was && now) was.replaceWith(now); else if (was) was.remove(); else if (now && at) at.append(now);
      L.el.querySelectorAll(".count").forEach(c => { c.textContent = countWords(!c.closest(".chips")); });
      watchEnd();
    }
    const countWords = lead => L.total === null ? "" : showing(L.rows.length, L.total, lead);

    // ---------------------------------------------------------------- the next page: the reader's own scroll to the end, only
    // The next page comes when the reader scrolls to the end of the rows: the last row watched inside the table's own scroll
    // box (a computer) or the page (a phone). Only a scroll of the reader's own (a wheel, a touch, a key or a pointer just
    // before it) counts, never one made by the page (a redraw putting the scroll back), and each such input asks for one page
    // at most: a page left alone, or a list that fits, never asks by itself (the table tool's rule, part F3's cold reviews).
    let watch = null, armed = false, endIn = false, scroller, userAt = 0, firedAt = 0, touchY = null;
    const DOWN = new Set(["PageDown", "End", "ArrowDown", " "]);
    const aimed = e => e.target instanceof Element && !!e.target.closest((e.type === "keydown" ? "button, a, " : "") + "input, select, textarea, [contenteditable], .bsheet, .colpanel, .drawer, [role=dialog], [role=menu]");
    const touched = e => {
      if (!L.el.isConnected) return;
      if (e.type === "touchstart") touchY = e.touches && e.touches[0] ? e.touches[0].clientY : null;
      if (aimed(e)) return;
      let towards = false;
      if (e.type === "touchmove") {
        const y = e.touches && e.touches[0] ? e.touches[0].clientY : null;
        if (y === null || touchY === null) return;
        towards = y < touchY; touchY = y;
        if (!towards) return;
      }
      userAt = performance.now();
      if (endIn && (e.type === "wheel" ? e.deltaY > 0 : e.type === "touchmove" ? towards : e.type === "keydown" && DOWN.has(e.key))) { armed = true; setTimeout(fire, 0); }
    };
    for (const t of ["wheel", "touchstart", "touchmove", "keydown", "pointerdown"]) window.addEventListener(t, touched, { passive: true, capture: true });
    const fire = () => { if (!armed || !endIn || L.loading || L.moreError || userAt <= firedAt || !L.el.isConnected) return; armed = false; firedAt = performance.now(); L.more(); };
    const scrolled = () => { if (performance.now() - userAt > 1500 || userAt <= firedAt) return; armed = true; fire(); };
    function watchEnd() {
      if (watch) { watch.disconnect(); watch = null; }
      endIn = false;
      if (!("IntersectionObserver" in window) || L.loading || L.error || L.total === null || L.rows.length >= L.total) return;
      // AG Grid's scroll box (dec11 C15): its last row; today's table: its last row in its own scroll box
      const ag = view() === "list" ? L.el.querySelector(".rpag .ag-grid-viewport") : null;
      const box = ag || (view() === "list" ? L.el.querySelector(".gridscroll") : L.el.querySelector(".cards, .crows"));
      // a box that grows with its rows (rpag-grow: a page that scrolls, GP 13 Dec 2026) never scrolls up and down: the page is watched
      const inner = (!!ag && !ag.closest(".rpag-grow")) || (!ag && !!box && !isPhone() && getComputedStyle(box).maxHeight !== "none" && /auto|scroll/.test(getComputedStyle(box).overflowY));
      const end = ag ? [...ag.querySelectorAll(".ag-row")].pop() : inner ? box.querySelector(view() === "list" ? "tbody tr:last-child" : ".card:last-of-type") : L.el.querySelector(".rpt-more");
      if (!end) return;
      const root = inner ? box : null;
      if (scroller !== root) {
        // the page's own scroll (its box, not the window, on a computer) reaches the window in its capture phase only
        if (scroller !== undefined) (scroller || window).removeEventListener("scroll", scrolled, { capture: !scroller });
        scroller = root; (root || window).addEventListener("scroll", scrolled, { passive: true, capture: !root });
      }
      let firstReport = true;
      watch = new IntersectionObserver(es => {
        endIn = es[es.length - 1].isIntersecting;
        if (firstReport && !endIn) armed = false;
        firstReport = false;
        fire();
      }, { root, rootMargin: "200px" });
      watch.observe(end);
    }

    // ---------------------------------------------------------------- the selection bar (Right cost's)
    function selbar() {
      const bar = $("#selbar"), n = L.selection.size;
      document.body.classList.toggle("selbar-on", !!n);
      if (!n) { bar.hidden = true; delete bar.dataset.table; return; }
      bar.hidden = false; bar.dataset.table = cfg.id;
      const narrow = isPhone() || innerWidth < 900;
      // a ticked row's code: the server's card code first; else (a list in the browser, whose card is drawn) the code column's
      // value, the one its exact search reads; else the row's key
      const codeCol = allCols.find(c => c.id === cfg.code);
      const codeOf = r => { const c = local ? null : (cfg.card(r) || {}).code; if (c) return c; const v = codeCol ? valueOf(r, codeCol) : null; return v === null ? keyOf_(r) : String(v); };
      const acts = () => [cfg.exportShown ? { label: "Export the ticked rows, CSV", run: () => exportPicked("csv") } : null, cfg.exportShown ? { label: "Export the ticked rows, Excel", run: () => exportPicked("xlsx") } : null,
        { label: "Copy the codes", run: async () => { const t = [...L.selection.values()].map(r => codeOf(r)).join(", "); try { await navigator.clipboard.writeText(t); toast("Copied"); } catch (e) { toast("The codes: " + t.slice(0, 300), true); } } },
        { label: "Search for exactly these", run: () => { L.search.text = [...L.selection.values()].map(r => codeOf(r)).join(", "); if (L.input) L.input.value = L.search.text; runSearch("exact"); } }].filter(Boolean);
      fill(bar,
        tipOn(h("button", { type: "button", class: "clear", "aria-label": "Clear the selection", onclick: () => { L.selection.clear(); paint(); } }, h("span", { class: "box" }, "✓")), "Clear the selection"),
        h("span", { class: "n" }, String(n)), h("span", { class: "lbl" }, narrow ? "selected" : n === 1 ? "row selected" : "rows selected"),
        h("span", { class: "spacer" }),
        narrow || !cfg.exportShown ? null : h("button", { type: "button", class: "btn", onclick: () => exportPicked("xlsx") }, "Export"),
        ib("dots", "Actions on the selected rows", e => menu(e.currentTarget, acts(), { right: true })));
    }
    // the bar is the page's while its list is drawn: another page opened, it goes
    addEventListener("hashchange", () => { setTimeout(() => { const bar = $("#selbar"); if (bar.dataset.table === cfg.id && !L.el.isConnected) { bar.hidden = true; delete bar.dataset.table; document.body.classList.remove("selbar-on"); } }, 0); });

    // ---------------------------------------------------------------- drawing
    function bar() {
      if (!L.input) {
        L.input = h("input", { class: "search", type: "search", enterkeyhint: "search", "aria-label": cfg.search.label });
        L.input.addEventListener("input", () => { L.search.text = L.input.value; typed(); });
        L.input.addEventListener("keydown", e => { if (e.key === "Enter") { clearTimeout(L.typing); runSearch(L.search.mode); } });
        L.input.addEventListener("paste", e => { const t = e.clipboardData.getData("text"); if (/[\n\t]/.test(t)) { e.preventDefault(); L.search.text = terms(t).join(", "); L.input.value = L.search.text; typed(); } });
      }
      L.input.placeholder = isPhone() ? "Search" : cfg.search.placeholder;
      if (L.input.value !== L.search.text && document.activeElement !== L.input) L.input.value = L.search.text;
      const s = L.search, clear = () => { s.active = null; s.text = ""; L.input.value = ""; save(); changed(); };
      const slider = view() === "card" ? h("input", { type: "range", class: "slider", min: "80", max: "200", value: String(L.cardSize), "aria-label": "Card size", oninput: e => { L.cardSize = Number(e.target.value); save(); const c = L.el.querySelector(".cards"); if (c) c.style.gridTemplateColumns = `repeat(auto-fill, minmax(${cardWidth()}px, 1fr))`; } }) : null;
      return toolbar({ lead: cfg.toolLead ? [cfg.toolLead(L)] : [], input: L.input, mode: s.mode, run: runSearch, likeTip: cfg.search.like, exactTip: cfg.search.exact,
        beforeCount: cfg.toolChips && !isPhone() ? [cfg.toolChips(L)].filter(Boolean) : [],
        count: L.rows.length ? countWords(true) : null, afterCount: s.active ? [searchChip(s.active, 40, clear)] : [],
        views: { view: view(), set: setView }, slider,
        saved: { name: L.saved, menu: e => menu(e.currentTarget, views().map(x => ({ label: x.name, on: L.saved === x.name, run: () => applySaved(x) })).concat(L.searches.length ? ["-", { label: "Delete a saved search…", run: deleteSaved }] : [])) },
        sort: { name: sortName(), tip: L.sort.dir === "asc" ? "Ascending: click for descending" : "Descending: click for ascending", flip: flipSort,
          menu: e => menu(e.currentTarget, sortFields().map(([k, l]) => ({ label: l, on: L.sort.field === k, run: () => setSort(k) }))) },
        filtersOn: filtersOn(), openFilters, more: moreMenu,
        sheet: () => sortSheet({ mode: () => L.search.mode, setMode: v => { L.search.mode = v; save(); if (L.search.active) runSearch(v); }, exactWord: cfg.search.exactWord,
          saved: () => ({ names: views().map(x => x.name), current: L.saved, apply: v => applySaved(views().find(x => x.name === v)) }),
          sortFields, sortField: () => L.sort.field, sortName, dir: () => L.sort.dir, setSort, flip: flipSort, filtersOn, unapplied: () => unapplied(L.memo, L.filters, []),
          openFilters, canSave, save: saveSearchPrompt }) });
    }
    function chipsRow() {
      const chips = [], s = L.search, clear = () => { s.active = null; s.text = ""; if (L.input) L.input.value = ""; save(); changed(); };
      if (isPhone()) {
        if (cfg.toolChips) { const tc = cfg.toolChips(L); if (tc) chips.push(tc); }
        if (L.rows.length) chips.push(h("span", { class: "count", "aria-live": "polite" }, countWords(false)));
        if (s.active) chips.push(searchChip(s.active, 24, clear));
      }
      // codes of an exact search that no row has: said, as Right cost's "No Results For". The server's own word where it gives
      // one (exact_missing: the entries as typed that found no row, its own reading of a code applied, "F12" as F0012; GP,
      // 7 Dec 2026: a term that found a row is never named); else worked out here once every row is loaded
      const missing = !local && L.data && Array.isArray(L.data.exact_missing) ? L.data.exact_missing : null;
      if (s.active && s.active.mode === "exact" && L.loaded && !L.error && missing) for (const t of missing) chips.push(h("span", { class: "chip bad" }, `No Results For: ${t}`));
      else if (s.active && s.active.mode === "exact" && L.loaded && !L.error && L.total !== null && L.rows.length >= L.total && cfg.code) {
        const have = new Set(L.rows.map(r => String(valueOf(r, allCols.find(c => c.id === cfg.code)) || "").toLowerCase()));
        if (cfg.exactKey) for (const r of L.rows) have.add(keyOf_(r).toLowerCase());          // the Supplier list: an exact search finds a mill by its key too (rules/table_tool.py)
        if (local && cfg.local.exact) for (const r of L.rows) for (const v of alsoExact(r)) have.add(v);          // the desk: its fabric codes too
        const ts = cfg.exactWhole && !/[\n,\t]/.test(s.active.text) ? [s.active.text.trim().replace(/\s+/g, " ")] : terms(s.active.text);
        for (const t of ts) if (!have.has(t.toLowerCase())) chips.push(h("span", { class: "chip bad" }, `No Results For: ${t}`));
      }
      // the compact page head (GP, 17 Dec 2026): the applied filters' tags only when a filter other than the list's default is
      // on, and none for a filter its toolbar chips already say (cfg.toolSays(id, value))
      const atDefault = !s.active && sameFilters(L.filters, (views()[0] || {}).filters);
      let tagged = !!s.active;
      for (const [id, f] of atDefault ? [] : Object.entries(L.filters)) {
        if (cfg.toolSays && cfg.toolSays(id, f)) continue;
        tagged = true;
        const text = filterWords(id, f);
        chips.push(h("span", { class: "chip" }, text.length > 70 ? text.slice(0, 70) + "…" : text, tipOn(h("button", { type: "button", onclick: () => { delete L.filters[id]; L.saved = "Default"; save(); changed(); } }, "✕"), "Remove this filter")));
      }
      if (canSave() && tagged) chips.push(h("button", { type: "button", class: "chiplink", onclick: saveSearchPrompt }, "Save this search"));
      return chips.length ? h("div", { class: "chips" }, chips) : h("div", { class: "chips none" });
    }
    function body() {
      if (L.error && navigator.onLine === false) {
        // no connection: not the server's refusal nor a filter's fault; the list asks again by itself once the browser is
        // back online (Look v2 frame pass, 10 Dec 2026)
        if (!L.onlineAgain) { L.onlineAgain = true; addEventListener("online", () => { L.onlineAgain = false; if (L.error && L.el && L.el.isConnected) L.reload(); }, { once: true }); }
        return RP.kit.emptyState({ error: true, icon: "offline", title: "The list could not be loaded", line: "You're offline: this list shows when you're back online",
          button: ["Try again", () => L.reload()], detail: L.error });
      }
      if (L.error) {
        const asked = !!L.search.active || filtersOn();
        return RP.kit.emptyState({ error: true, icon: "alert", title: "The list could not be loaded", line: asked ? "The search or a filter may be what the server refused: clear them, or try again." : "Try again; if it keeps happening, the detail below says why.",
          button: ["Try again", () => L.reload()], detail: L.error, extra: asked ? h("button", { type: "button", class: "btn line rpt-clear", onclick: () => { L.search.active = null; L.search.text = ""; if (L.input) L.input.value = ""; L.filters = {}; L.saved = "Default"; save(); changed(); } }, "Clear the search and filters") : null });
      }
      if (!L.loaded || (L.loading && !L.rows.length && L.total === null)) return view() === "list" ? grid(gridOpts(true)) : RP.kit.skeleton("table");
      if (!L.rows.length) {
        const narrowed = !!L.search.active || filtersOn();
        return RP.kit.emptyState({ icon: L.search.active ? "search" : "inbox", title: "No records to view", line: narrowed ? "Nothing here matches the search or the filters." : (cfg.empty ? cfg.empty(L) : "There are no records in this view."),
          button: narrowed ? ["Clear the search and filters", () => { L.search.active = null; L.search.text = ""; if (L.input) L.input.value = ""; L.filters = {}; L.saved = "Default"; save(); changed(); }] : null });
      }
      return view() === "list" ? grid(Object.assign(gridOpts(false), { onScroll: null })) : cardsView();
    }
    // the search box's focus and caret, put back after a redraw that moved or replaced it
    function caretOf() {
      const typing = !!L.input && document.activeElement === L.input, caret = typing ? [L.input.selectionStart, L.input.selectionEnd] : null;
      return () => { if (typing && L.input.isConnected && document.activeElement !== L.input) { L.input.focus(); try { L.input.setSelectionRange(caret[0], caret[1]); } catch (e) { /* not a text box */ } } };
    }
    function keepCaret(fn) { const back = caretOf(); fn(); back(); }
    function paint() {
      const open = L.el.querySelector(".colpanel");
      const back = caretOf();
      const sc = L.el.querySelector(".gridscroll"), sx = sc ? sc.scrollLeft : 0, sy = sc ? sc.scrollTop : 0, cd = L.el.querySelector(".cards"), ct = cd ? cd.scrollTop : 0;
      fill(L.el, bar(), chipsRow(), body());
      L.el.classList.toggle("rpt-phone", isPhone());
      const sc2 = L.el.querySelector(".gridscroll"); if (sc2) { sc2.scrollLeft = sx; if (L.rows.length) sc2.scrollTop = sy; const hd = L.el.querySelector(".gridhead"); if (hd) hd.scrollLeft = sx; }
      const cd2 = L.el.querySelector(".cards"); if (cd2 && ct) cd2.scrollTop = ct;
      if (open && !isPhone()) { const w = L.el.querySelector(".gridwrap"); if (w) w.append(open); }
      back();          // a search typed: the box keeps the caret
      L.painted = L.seq; L.paintedPhone = isPhone();
      selbar();
      watchEnd();
    }
    L.paint = paint;
    // the list as it stands, for the page to put where it draws (drawn again only when something changed since)
    L.node = () => {
      if (local && !L.loaded && !L.loading && L.seq === 0) load(false);          // a list in the browser: its rows read at its first drawing
      if (L.painted !== L.seq || L.paintedPhone !== isPhone() || !L.el.firstChild) paint(); else selbar();
      requestAnimationFrame(watchEnd);
      return L.el;
    };
    return L;
  }

  window.RP = window.RP || {};
  RP.table = Object.assign(list, { toolbar, grid, reorder, columnsPanel, filterDrawer, sortSheet, unapplied, showing, searchChip, terms, VERSION });
})();
