/* FE-Kit: AG Grid Community draws the list tables (GP, 11 Dec 2026, dec11 C15-C27; track 1 step 2). Used by the one table
   (web/pages/rightcost-table.js RP.table.grid, Right cost's own list and every RP.table list) and the table tool
   (web/pages/grid.js RP.grid, RP.kit.dataGrid): their options stay as they were; only what draws the table changes.

   What stays the page's: each cell is the page's own <td> (its classes, its buttons, its listeners: a code, a pill, a tick
   box, an editable status), put inside AG Grid's cell with display: contents, so its look and its hooks stay; the header's
   words and its sort (the list sorts: the server or the browser, never AG Grid); the Columns panel (AG Grid's own is paid);
   the tick column; the paging (the list's own "next 100", the end of the rows watched in AG Grid's scroll box); the view kept
   in this browser (a width dragged and a column dragged to a new place are handed back to the list, which keeps them).

   Columns fit their content (C20-C27): AG Grid's autosize on the cells drawn (its fitCellContents, the headings left out),
   with the heading's longest word as the floor (a long heading wraps, on two lines at most, and never widens a figure
   column); a words column capped at 240 px (one line, "…", the whole text in its hover); figures, codes and dates never
   capped. Measured at each drawing (the first rows, the next 100, figures that came after their rows), each column kept at
   the larger of its old and new width: it only widens, never narrows by itself, so a search or a filter showing rows already
   measured moves nothing. A width the
   person dragged is theirs (the list keeps it) and is not measured. Reset to default (slot.reset()) measures afresh.
   The table fills its card's width (GP, 17 Dec 2026, "Use the whole page"; it hugged its columns before): the room left over
   goes to one column, the longest words column (o.stretch names it, else the capped words column whose words run longest),
   the others staying at their content's width; on a narrower window it gives the room back first. Its rows: with o.grow (Yarn
   prices, Order group: GP, 13 Dec 2026, no table in a small scroll box of its own) the box is as tall as all its rows, so the
   page is the one scroll; otherwise up to the screen's foot. Wider than the card, it scrolls sideways inside its box, the pinned columns staying. AG Grid's own scroll
   bars (a computer with scroll bars that take room, as Windows) are counted in the box, so they never cover a column; the
   columns are measured again once the page's fonts are in (a figure measured in the stand-in font is never cut after). When the columns are wider than
   the room, the capped words columns give way first, down to 160 px (C26: Right cost's Fabric).

   RP.ag.table(o) => the box (a div; AG Grid is made in it once it is on the page):
     o: { slot (an object the list keeps: the grid, its measured widths), cols: [{ id, type ("select": the tick column),
          num, cap (px, or 0: none; default 240 for a words column)}], giveWay: the capped columns give way down to 160 px when the table is wider than its card (C26, Right cost's Items), rows, key: r => the row's key, pinned: c => bool,
          head: c => the header's node, sorted: c => "ascending" | "descending" | null, onSort: c => (null: not sortable),
          help: c => the header's tip words, cell: (r, c) => the page's <td>, rowClass: r => class, onRow: r => (a row's click
          and Enter), dragged: c => the width the person dragged, onWidth: (c, px) => kept, onOrder: [ids] => kept,
          label, cls (the box's own classes), onScroll: viewport => (paging), drawn: () => (once the rows are drawn),
          grow (the box as tall as its rows, on a page that scrolls) }
   A box that grows with its rows has the class rpag-grow: its viewport never scrolls up and down (the lists watch the page).
   RP.ag.usable(): a computer, and AG Grid not refused; RP.ag.ready(): it is here; RP.ag.want(redraw): asks for it now,
   redraw() once it is here (or refused: the list then draws today's table). */
"use strict";
(function () {
  // when the person last clicked or pressed a key (again(): their own redraws are never held back)
  let lastInput = -1e9;
  for (const ev of ["pointerdown", "keydown", "click"]) addEventListener(ev, () => { lastInput = performance.now(); }, { capture: true, passive: true });
  const CAP = 240, GIVE = 160, WIDE = 1200, FIRST = 24, ROOMY = 4000;          // ROOMY: the stretched column may pass WIDE
  let failed = false;
  const waiting = new Set();
  const isPhone = () => typeof phone === "function" && phone();
  const ready = () => !!window.agGrid;
  const usable = () => !isPhone() && !failed;
  function want(redraw) {
    if (ready()) return true;
    if (!window.RP_WA || !RP_WA.needGrid) { failed = true; return false; }
    waiting.add(redraw);
    const all = () => { const w = [...waiting]; waiting.clear(); for (const f of w) { try { f(); } catch (e) { console.error(e); } } };
    RP_WA.needGrid().then(all, () => { failed = true; all(); });
    return false;
  }
  // the theme: AG Grid's Quartz from the app's own colour variables (FE-Kit, web/pages/common.css), so the light and the
  // dark theme follow data-theme with no second theme (C9)
  let theme = null;
  const themeOf = () => theme || (theme = agGrid.themeQuartz.withParams({
    fontFamily: "inherit", fontSize: 13, backgroundColor: "var(--panel)", foregroundColor: "var(--text)", textColor: "var(--text)",
    headerBackgroundColor: "var(--panel2)", headerTextColor: "var(--rp-label, var(--text2))", borderColor: "var(--border)",
    rowBorder: { color: "var(--border)" }, columnBorder: { color: "var(--border)" }, headerColumnBorder: { color: "var(--border)" },
    accentColor: "var(--rp-aqua, #2bb9bd)", rowHoverColor: "var(--hover)", selectedRowBackgroundColor: "var(--selected)",
    cellHorizontalPadding: 10, headerHeight: 46, rowHeight: 40, wrapperBorderRadius: 0, borderRadius: 8, spacing: 6,
    rangeSelectionBorderColor: "var(--rp-aqua, #2bb9bd)", focusShadow: "none",
  }));
  // a heading's floor: the narrowest width that shows its words on two lines at most, none cut (C23), with what sits beside
  // the words (the sort mark, the edit mark, an ⓘ), measured in the heading's own type
  let ruler = null;
  function headWidth(g) {
    if (!g) return 0;
    const hl = g.querySelector(".hl") || g;
    if (!ruler) ruler = document.createElement("canvas").getContext("2d");
    const cs = getComputedStyle(hl);
    ruler.font = `${cs.fontStyle} ${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`;
    if ("letterSpacing" in ruler) ruler.letterSpacing = cs.letterSpacing === "normal" ? "0px" : cs.letterSpacing;
    const text = [...hl.childNodes].map(n => n.nodeType === 3 || (n.nodeType === 1 && !n.matches("button, svg, .sorted, .mark, .rc-i, [class*=info]")) ? n.textContent : "").join("");
    const words = text.replace(/[▲▼▾ⓘ]/g, " ").split(/\s+/).filter(Boolean);
    // the elements beside the words: inside the words' box (an ⓘ after the last word) and beside it (the marks)
    let beside = 0;
    for (const e of hl.children) if (e.matches("button, svg, .sorted, .mark, .rc-i, [class*=info]") || /^[▲▼▾ⓘ]$/.test(e.textContent.trim())) beside += e.getBoundingClientRect().width + 2;
    if (hl !== g) for (const e of g.children) if (e !== hl && !e.contains(hl)) beside += e.getBoundingClientRect().width + 2;
    if (!words.length) return beside;
    const wd = words.map(w => ruler.measureText(w).width), sp = ruler.measureText(" ").width;
    const line = (a, b) => { let t = 0; for (let k = a; k < b; k++) t += wd[k] + (k > a ? sp : 0); return t; };
    let best = line(0, words.length);
    for (let k = 1; k < words.length; k++) best = Math.min(best, Math.max(line(0, k), line(k, words.length)));
    return Math.max(best, ...wd) + beside;
  }
  const capOf = c => c.type === "select" ? 0 : c.cap !== undefined ? c.cap : c.num || c.type === "num" ? 0 : CAP;
  const drawnBy = new WeakMap();          // a slot -> the options, columns and row count of its grid drawn
  const gaveCell = new WeakMap();          // AG Grid's cell -> the page's classes put on it at its last drawing
  const keyOf = (o, r, i) => { try { const k = o.key ? o.key(r) : null; return k === null || k === undefined ? "#" + i : String(k); } catch (e) { return "#" + i; } };
  // a key, a click or a wheel aimed at a control inside a cell is the control's, not AG Grid's
  const own = e => !!(e.target && e.target.closest && e.target.closest("input, select, textarea, button, a, [contenteditable]"));

  let helpIds = 0;
  class Head {
    init(p) {
      const hold = p.hold, o = hold.o, c = p.c, g = p.eGridHeader;          // hold.o: the list's latest options (the grid is kept between drawings)
      this.gui = h("span", { class: "rpag-head" }, o.head(c));
      this.g = g; this.c = c;
      if (g) {
        if (c.type !== "select") g.dataset.col = c.id;          // like today's <th>: the tick box's head has none
        for (const k of String(c.thClass || "").split(/\s+/).filter(Boolean)) g.classList.add(k);
        this.click = e => { const q = hold.o; if (e.target.closest(".ag-header-cell-resize, input, button.rpag-own") || !q.onSort) return; q.onSort(c); };
        this.key = e => { const q = hold.o; if (e.key === "Enter" && !e.target.closest("input, button") && q.onSort) { e.preventDefault(); q.onSort(c); } };
        g.addEventListener("click", this.click); g.addEventListener("keydown", this.key);
        g.classList.toggle("rpag-sortable", !!(o.onSort && (!o.canSort || o.canSort(c))));
        // the help in the hover; the heading keeps its own name for a screen reader, the help its description (C16)
        const help = o.help && o.help(c);
        if (help && typeof tipOn === "function") {
          const was = g.getAttribute("aria-label");
          tipOn(g, help);
          if (was === null) g.removeAttribute("aria-label"); else g.setAttribute("aria-label", was);
          // kept out of the heading (its words, its width): in one hidden holder on the page, gone with the heading
          let box = document.getElementById("rpag-helps");
          if (!box) document.body.append(box = h("div", { id: "rpag-helps", hidden: true }));
          const d = this.help = h("span", { id: "rpag-help-" + (++helpIds) }, help);
          box.append(d);
          g.setAttribute("aria-describedby", d.id);
        } else g.removeAttribute("aria-describedby");
      }
    }
    getGui() { return this.gui; }
    refresh() { return false; }
    destroy() { if (this.help) this.help.remove(); if (this.g) { this.g.removeEventListener("click", this.click); this.g.removeEventListener("keydown", this.key); } }
  }

  // not a plain object: AG Grid copies plain options deeply; given: a row's id -> every class getRowClass gave it since it was drawn
  class Hold { constructor(o) { this.o = o; this.given = new Map(); } }
  const words = s => String(s || "").split(/\s+/).filter(Boolean);
  const sigOf = o => JSON.stringify([o.cls || "", o.label || "", o.cols.map(c => [c.id, !!o.pinned(c), o.dragged(c) || 0, c.num ? 1 : 0, capOf(c)])]);
  function table(o) {
    const slot = o.slot, A = window.agGrid;
    slot.fit = slot.fit || {};
    const sig = sigOf(o);
    if (slot.api && !slot.api.isDestroyed() && slot.hold && slot.sig === sig && slot.host && slot.made) return again(o, slot);
    // the grid drawn before in this slot: its scroll kept, then it goes
    let sx = 0, sy = 0;
    if (slot.api) {
      const vp = slot.host && slot.host.querySelector(".ag-grid-viewport");
      if (vp && slot.host.isConnected) { sx = vp.scrollLeft; sy = vp.scrollTop; } else { sx = slot.sx || 0; sy = slot.sy || 0; }
      try { slot.api.destroy(); } catch (e) { /* already gone */ }
      slot.api = null;
    }
    const hold = slot.hold = new Hold(o);
    slot.made = false;
    slot.sig = sig;
    const host = h("div", { class: "rpag" + (o.cls ? " " + o.cls : ""), role: "region", "aria-label": o.label || "Table" });
    slot.host = host;
    const cols = o.cols, byId = Object.fromEntries(cols.map(c => [c.id, c]));
    const rows = o.rows.map((r, i) => ({ r, i, k: keyOf(o, r, i) }));
    drawnBy.set(slot, { o, cols, n: rows.length });          // for append (kept off the slot: AG Grid copies the options deeply)
    const headOpts = { hold };
    const defs = cols.map(c => {
      const sel = c.type === "select", pin = o.pinned(c), drag = sel ? null : o.dragged(c);
      return { colId: c.id, headerName: "", width: sel ? 44 : drag || (slot.gave && slot.gave[c.id]) || slot.fit[c.id] || (c.num ? 90 : 120), minWidth: sel ? 44 : 24, maxWidth: sel ? 44 : ROOMY,          // ROOMY for the stretch; a drag of any other column is held at WIDE (onColumnResized)
        pinned: pin ? "left" : null, suppressMovable: sel || pin, resizable: !sel, sortable: false,
        type: c.num || c.type === "num" ? "rightAligned" : undefined, autoHeight: !(sel || c.num || c.type === "num"),          // a figure or the tick box is one line: not measured (100 rows x every cell is slow)
       
        headerComponent: Head, headerComponentParams: Object.assign({ c }, headOpts),
        headerClass: [sel ? "rpag-sel" : "", c.num || c.type === "num" ? "rpag-n" : ""].filter(Boolean).join(" ") || undefined,
        valueGetter: p => p.data,          // a new row object each drawing: AG Grid draws the cell again
        cellRenderer: p => {
          const td = hold.o.cell(p.data.r, c);
          const g = p.eGridCell;
          // the cell's own classes on AG Grid's cell too (a page's look: Right cost's Should-cost band, an edited cell), but the
          // old table's pinning (AG Grid pins)
          // the grid is kept between drawings and its cells drawn again in place: the classes given last time taken off first and
          // the title set or cleared every time, so an unticked row or a saved edit leaves nothing behind
          if (g) {
            for (const k of gaveCell.get(g) || []) g.classList.remove(k);
            const mine = [];
            if (td instanceof Element) for (const k of td.classList) if (k !== "pin" && k !== "pinlast" && !g.classList.contains(k)) { g.classList.add(k); mine.push(k); }
            gaveCell.set(g, mine);
            if (td instanceof Element && td.title) g.title = td.title; else g.removeAttribute("title");
            delete g.dataset.cutTip;
          }
          if (td instanceof Element && td.tagName === "TD") { td.setAttribute("role", "presentation"); td.classList.add("rpag-td"); }
          return h("div", { class: "rpag-in" }, td);
        },
        suppressKeyboardEvent: p => own(p.event) };
    });
    const opts = {
      theme: themeOf(), columnDefs: defs, rowData: rows.length > FIRST + 10 ? rows.slice(0, FIRST) : rows, getRowId: p => p.data.k + "\u0000" + p.data.i,
      defaultColDef: { wrapHeaderText: true, autoHeaderHeight: true, suppressHeaderMenuButton: true, suppressHeaderContextMenu: true },
      suppressRowVirtualisation: true, suppressColumnVirtualisation: true, ensureDomOrder: true, suppressCellFocus: false,
      suppressDragLeaveHidesColumns: true, suppressRowHoverHighlight: false, enableCellTextSelection: true, animateRows: false,
      suppressMovableColumns: false, suppressAnimationFrame: true, autoSizePadding: 2, rowHeight: 40, headerHeight: 46, suppressNoRowsOverlay: true, suppressLoadingOverlay: true,
      processUnpinnedColumns: () => [],          // the pinned columns stay pinned, whatever the box's width while it is being sized
      getRowClass: p => {
        const q = hold.o, k = q.rowClass ? q.rowClass(p.data.r) || undefined : undefined;
        const ws = words(k);
        if (ws.length && p.node && p.node.id !== undefined) { let g = hold.given.get(p.node.id); if (!g) hold.given.set(p.node.id, g = new Set()); for (const x of ws) g.add(x); }
        return k;
      },
      onRowClicked: e => { const q = hold.o; if (q.onRow && !(e.event && own(e.event))) q.onRow(e.data.r); },
      onCellKeyDown: e => { const q = hold.o; if (q.onRow && e.event && e.event.key === "Enter" && !own(e.event)) q.onRow(e.data.r); },
      onColumnResized: e => { const q = hold.o;
        // a drag passes WIDE only on the stretched column (up to ROOMY): any other is held at WIDE
        if (e.source === "uiColumnResized" && slot.api) {
          const over = (e.columns || (e.column ? [e.column] : [])).filter(col => col.getColId() !== slot.sid && col.getActualWidth() > WIDE);
          if (over.length) slot.api.setColumnWidths(over.map(col => ({ key: col.getColId(), newWidth: WIDE })), !!e.finished, "api");
        }
        if (e.finished && e.source === "uiColumnResized" && e.column && q.onWidth) { const c = byId[e.column.getColId()]; if (c) q.onWidth(c, Math.round(Math.min(e.column.getActualWidth(), e.column.getColId() === slot.sid ? ROOMY : WIDE))); } },
      onDragStopped: () => { const q = hold.o; if (!q.onOrder || !slot.api) return; const ids = slot.api.getColumnState().map(s => s.colId); if (ids.join() !== cols.map(c => c.id).join()) q.onOrder(ids); },
    };
    // made once the box is on the page (the list puts it there in the same turn): AG Grid measures what it draws
    let tries = 0;
    const make = () => {
      if (slot.host !== host) return;          // drawn again meanwhile
      if (!host.isConnected) { if (tries++ < 20) requestAnimationFrame(make); return; }
      // the cells are drawn a frame after AG Grid says the first rows are: measured then
      // a long list shows its first rows first, measured, then the rest of the page's rows at those widths (adding rows to a
      // measured grid is quicker than measuring every row: check_browser 1c, Right cost's 6,000 rows); "drawn" once all are in
      const rest = slot.rest = rows.length > FIRST + 10 ? rows.slice(FIRST) : null;
      opts.onFirstDataRendered = () => requestAnimationFrame(() => {
        const api = slot.api; if (!api || slot.host !== host || api.isDestroyed()) return;
        fitColumns(hold.o, slot, api, cols, host);
        const size = box(host, api, () => fitColumns(hold.o, slot, api, cols, host));
        const done = () => {
          if (slot.api !== api || api.isDestroyed()) return;
          if (rest) fitColumns(hold.o, slot, api, cols, host);          // the rest's wider cells (a column only widens)
          size();
          const vp = host.querySelector(".ag-grid-viewport");
          if (vp) { vp.scrollLeft = sx; vp.scrollTop = sy; }
          sorts(host, hold.o, cols);
          host.dataset.drawn = "1";
          fontsIn(slot, api, host, size);
          if (hold.o.drawn) hold.o.drawn(host);
        };
        if (!rest) return done();
        setTimeout(() => {
          if (slot.rest !== rest || slot.api !== api || api.isDestroyed()) return;          // drawn again meanwhile: all its rows given
          slot.rest = null;
          api.applyTransaction({ add: rest });
          requestAnimationFrame(done);
        });
      });
      // o.grow, on a page that scrolls: the box grows with its rows (AG Grid's autoHeight layout), the page the one scroll
      // (GP, 13 Dec 2026: Yarn prices and Order group)
      const grow = !!o.grow && !host.closest(".main.listpage");
      opts.domLayout = grow ? "autoHeight" : "normal";
      host.classList.toggle("rpag-grow", grow);
      if (grow) host.style.height = "auto";
      const outer = host.closest(".gridwrap") || host;          // made at the room's width, then sized to its columns
      host.style.width = Math.max(320, (outer.parentElement ? outer.parentElement.clientWidth : 800) - 40) + "px";
      const api = A.createGrid(host, opts);
      slot.api = api; slot.made = true; slot.bornAt = performance.now();
      const vp = host.querySelector(".ag-grid-viewport");
      if (vp) {
        vp.addEventListener("scroll", () => { if (!host.isConnected) return; slot.sx = vp.scrollLeft; slot.sy = vp.scrollTop; if (hold.o.onScroll) hold.o.onScroll(vp); }, { passive: true });
        // the whole text of a cut cell in its hover (C24): a cell whose words run past its box, with no title of its own
        vp.addEventListener("mouseover", e => {
          // a cut cell (…) shows its whole text on hover (C22)
          // worked out afresh on each hover (the cell's words may have changed since), never over the page's own title
          const cell = e.target.closest && e.target.closest(".ag-cell"), inn = cell && cell.querySelector(".rpag-in");
          if (!inn || (cell.title && !cell.dataset.cutTip)) return;
          const cut = x => x.scrollWidth > x.clientWidth + 1 || x.scrollHeight > x.clientHeight + 1;
          if (cut(inn) || [...inn.querySelectorAll("*")].some(x => x.clientWidth && cut(x))) { cell.title = (inn.textContent || "").replace(/\s+/g, " ").trim(); cell.dataset.cutTip = "1"; }
          else if (cell.dataset.cutTip) { cell.removeAttribute("title"); delete cell.dataset.cutTip; }
        });
      }
      if (!rows.length) opts.onFirstDataRendered();
    };
    Promise.resolve().then(make);
    host.redraw = () => { if (slot.api) { hold.given.clear(); slot.api.redrawRows(); sorts(host, hold.o, cols); } };
    return host;
  }
  // drawn again with the same columns: the grid kept (moved into the list's new box), its rows and headings brought up to date,
  // the scroll kept, the columns measured again (they only widen)
  function again(o, slot) {
    const host = slot.host, api = slot.api, cols = o.cols;
    const vp = host.querySelector(".ag-grid-viewport");
    if (vp && host.isConnected) { slot.sx = vp.scrollLeft; slot.sy = vp.scrollTop; }
    const sx = slot.sx || 0, sy = slot.sy || 0;
    slot.hold.o = o;
    slot.rest = null;          // a first drawing's rows still to come: this drawing gives them all
    const rows = o.rows.map((r, i) => ({ r, i, k: keyOf(o, r, i) }));
    drawnBy.set(slot, { o, cols, n: rows.length });
    delete host.dataset.drawn;          // set again once its rows are drawn and measured
    let tries = 0;
    const go = () => {
      if (slot.host !== host || slot.api !== api || api.isDestroyed()) return;
      if (!host.isConnected) { if (tries++ < 20) requestAnimationFrame(go); return; }
      api.setGridOption("rowData", rows);
      restyle(slot.hold, api, o);
      api.refreshHeader();          // each row's cells are drawn again by the page (their value is the new row object)
      if (vp) { vp.scrollLeft = sx; vp.scrollTop = sy; }
      sorts(host, o, cols);
      requestAnimationFrame(() => {
        if (slot.api !== api || api.isDestroyed()) return;
        fitColumns(o, slot, api, cols, host);
        if (vp) { vp.scrollLeft = sx; vp.scrollTop = sy; }
        host.dataset.drawn = "1";
        if (o.drawn) o.drawn(host);
      });
    };
    // a new grid's first moments: the page's next drawings (its figures coming in) gathered into one, so the rows already
    // drawn stay on screen and the page answers (Right cost's 6,000 rows: check_browser 1c)
    // (not a drawing the person asked for: a click or a key in the last moment is answered at once)
    clearTimeout(slot.later);
    sorts(host, o, cols);
    const now = performance.now();
    if (now - (slot.bornAt || 0) < 1500 && now - lastInput > 400) slot.later = setTimeout(go, 300); else Promise.resolve().then(go);
    return host;
  }
  // AG Grid adds a row's getRowClass classes when its data changes but never takes the old ones off: a row given a class it
  // should no longer have (a row unticked keeps "picked") is drawn again, its classes then only its own
  // (the record of classes given is made again from the rows the grid holds now, so rows gone after a sort or a new page
  // leave nothing behind in it)
  function restyle(hold, api, o) {
    const stale = [], kept = new Map();
    api.forEachNode(n => {
      const g = hold.given.get(n.id); if (!g) return;
      const want = new Set(words(o.rowClass && n.data ? o.rowClass(n.data.r) : ""));
      if ([...g].some(x => !want.has(x))) stale.push(n); else kept.set(n.id, g);
    });
    hold.given = kept;
    if (stale.length) api.redrawRows({ rowNodes: stale });
  }
  // aria-sort on the sorted heading (AG Grid sets it only on its own sortable columns; the list sorts here)
  function sorts(host, o, cols) {
    for (const c of cols) {
      const g = host.querySelector(`.ag-header-cell[col-id="${CSS.escape(c.id)}"]`); if (!g) continue;
      const s = o.sorted ? o.sorted(c) : null;
      if (s) g.setAttribute("aria-sort", s); else g.removeAttribute("aria-sort");
    }
  }
  // each column's widest content on one line (its cells' words at their natural width) plus the cell's padding: read in one
  // pass with the cells let out to their content's width (AG Grid's own autosize clones every cell: too slow on 100 rows)
  function natural(host, ids) {
    const want = new Set(ids), out = {}, pad = {};
    host.classList.add("rpag-measure");
    for (const cell of host.querySelectorAll(".ag-row .ag-cell[col-id]")) {
      const id = cell.getAttribute("col-id"); if (!want.has(id)) continue;
      const inn = cell.querySelector(".rpag-in"); if (!inn) continue;
      if (pad[id] === undefined) { const cs = getComputedStyle(cell); pad[id] = parseFloat(cs.paddingLeft) + parseFloat(cs.paddingRight) + parseFloat(cs.borderLeftWidth) + parseFloat(cs.borderRightWidth); }
      const w = Math.ceil(inn.getBoundingClientRect().width + pad[id] + 4);          // 4: room for a point or two of another machine's text widths
      if (!(out[id] >= w)) out[id] = w;
    }
    host.classList.remove("rpag-measure");
    return out;
  }
  function fitColumns(o, slot, api, cols, host) {
    // every drawing measures the columns not dragged (a page's figures may come after its rows: Right cost's cost groups),
    // each kept at the larger of its old and new width, so a column only widens (C21)
    const measure = cols.filter(c => c.type !== "select" && !o.dragged(c)).map(c => c.id);
    // the stretch: off when the page widens its columns itself (o.stretch === false: Yarn prices); a column named by o.stretch,
    // else the longest words column, picked among the columns shown only (one hidden since gives the stretch to another)
    const off = o.stretch === false;
    const vis = id => { const col = id && cols.some(x => x.id === id) ? api.getColumn(id) : null; return !!(col && col.isVisible()); };
    if (slot.longId && !vis(slot.longId)) { slot.longId = null; slot.longW = 0; }
    const pick = () => off ? null : typeof o.stretch === "string" && vis(o.stretch) ? o.stretch : slot.longId;
    if (measure.length) {
      const need = natural(host, measure);
      const widths = [];
      for (const id of measure) {
        const c = cols.find(x => x.id === id), col = api.getColumn(id); if (!col) continue;
        const cellH = host.querySelector(`.ag-header-cell[col-id="${CSS.escape(id)}"]`), g = cellH && cellH.querySelector(".rpag-head");
        // the heading's longest word and the header's own padding (a long heading wraps at its words, C23)
        const pad = cellH ? parseFloat(getComputedStyle(cellH).paddingLeft) + parseFloat(getComputedStyle(cellH).paddingRight) : 20;
        const floor = Math.ceil(headWidth(g) + pad + 4);
        let w = Math.max(need[id] || 0, floor, 24);
        const cap = capOf(c); if (cap && w > cap) w = Math.max(cap, floor);
        w = Math.max(w, slot.fit[id] || 0);          // never narrower than it was (the next 100 only widen)
        slot.fit[id] = Math.min(w, WIDE);
        if (Math.round(col.getActualWidth()) !== slot.fit[id]) widths.push({ key: id, newWidth: slot.fit[id] });
        // the longest words column: a capped words column, by its words' own width (before the cap)
        if (!off && capOf(c) && col.isVisible() && !(slot.longW >= (need[id] || 0))) { slot.longW = need[id] || 0; slot.longId = id; }
      }
      // the stretched column keeps its stretch here: it is set once below, from its measured width
      const keep = pick(), set = widths.filter(x => x.key !== keep);
      if (set.length) api.setColumnWidths(set, true, "api");
    }
    // the longest words column (o.stretch names it), not dragged by the person, counted at its measured width until the room
    // left over is given to it below
    const sid = pick(), sc = sid && cols.find(x => x.id === sid), scol = sc && !o.dragged(sc) ? api.getColumn(sid) : null;
    const sbase = scol ? (slot.fit[sid] || scol.getActualWidth()) : 0;
    slot.sid = scol ? sid : null;          // the stretched column now (a drag may take it past WIDE)
    // the room: wider than the box can show, the capped words columns give way first, down to 160 px (C26)
    const outer = host.closest(".gridwrap") || host, side = outer.querySelector(".colside");
    const par = outer.parentElement, ps = par ? getComputedStyle(par) : null, vp = host.querySelector(".ag-grid-viewport");
    const inner = par ? par.clientWidth - parseFloat(ps.paddingLeft) - parseFloat(ps.paddingRight) : 0;          // the card's width inside its padding
    const room = inner - (side ? side.offsetWidth : 0) - Math.max(vp ? vp.offsetWidth - vp.clientWidth : 0, barY(host)) - 4;          // less the Columns rail, the scroll bar, the border
    const shown = api.getAllDisplayedColumns(), total = shown.reduce((t, c) => t + (c === scol ? sbase : c.getActualWidth()), 0);
    slot.gave = null;
    if (o.giveWay && room > 0 && total > room) {          // Right cost's Items only (C26)
      let over = total - room; const give = [];
      for (const col of shown) {
        const c = cols.find(x => x.id === col.getColId());
        if (!c || !capOf(c) || o.dragged(c)) continue;
        const w = col === scol ? sbase : col.getActualWidth(), less = Math.min(over, Math.max(0, w - GIVE));
        if (less > 0) { give.push({ key: c.id, newWidth: w - less }); over -= less; }
        if (over <= 0) break;
      }
      if (give.length) api.setColumnWidths(give, true, "api");
      slot.gave = Object.fromEntries(give.map(x => [x.key, x.newWidth]));          // the next drawing starts at these
    }
    // the whole page (GP, 17 Dec 2026): the room left over goes to the longest words column (o.stretch names it), not dragged
    // by the person; it is given back first when the room shrinks (its measured width is its floor)
    if (scol && scol.isVisible()) {
      const base = (slot.gave && slot.gave[sid]) || sbase;
      const others = api.getAllDisplayedColumns().reduce((t, c) => t + (c === scol ? 0 : c.getActualWidth()), 0);
      const want = Math.min(room > 0 ? Math.max(base, Math.floor(room - others)) : base, ROOMY);
      if (Math.round(scol.getActualWidth()) !== want) api.setColumnWidths([{ key: sid, newWidth: want }], true, "api");
    }
  }
  // the room AG Grid's own scroll bars take (0 where they float over the rows, as on a Mac or a phone): its vertical bar is an
  // element of its own beside the rows, not the viewport's, so the viewport's widths never show it
  const bar = (host, cls) => { const e = host.querySelector(cls); return e && !e.classList.contains("ag-scrollbar-invisible") && !e.classList.contains("ag-hidden") && !e.classList.contains("ag-invisible") ? e : null; };
  const barY = host => { const e = bar(host, ".ag-body-vertical-scroll"); return e ? e.offsetWidth : 0; };
  const barX = host => { const e = bar(host, ".ag-body-horizontal-scroll"); return e ? e.offsetHeight : 0; };
  // once the page's fonts are in (Poppins is swapped in when it comes: a column measured before in the stand-in font would cut
  // its figure), every grid drawn measures its columns again (they only widen) and its box is sized again
  // one entry per grid's slot (the latest drawing), so a redraw never adds another; a grid gone from the page is dropped
  const live = new Map();
  let fontWatch = false, fontWait = false;
  const again_ = () => { for (const [slot, x] of [...live]) {
    if (slot.api !== x.api || x.api.isDestroyed() || !x.host.isConnected) { live.delete(slot); continue; }
    const d = drawnBy.get(slot); if (!d) continue;
    fitColumns(d.o, slot, x.api, d.cols, x.host); x.size();
  } };
  function fontsIn(slot, api, host, size) {
    if (!document.fonts) return;
    for (const [s, x] of [...live]) if (s !== slot && (s.api !== x.api || x.api.isDestroyed() || !x.host.isConnected)) live.delete(s);
    live.set(slot, { api, host, size });
    if (!fontWatch) { fontWatch = true; document.fonts.addEventListener("loadingdone", () => requestAnimationFrame(again_)); }
    if (document.fonts.status !== "loaded" && !fontWait) { fontWait = true; document.fonts.ready.then(() => { fontWait = false; requestAnimationFrame(again_); }); }
  }
  // the box hugs its columns and its rows: as wide as the columns (up to the card), as tall as the rows (all of them on a page
  // that scrolls; up to the screen's foot on Right cost's list)
  function box(host, api, refit) {
    const size = () => {
      if (!host.isConnected) return;
      const vp = host.querySelector(".ag-grid-viewport"); if (!vp) return;
      const colsW = api.getAllDisplayedColumns().reduce((t, c) => t + c.getActualWidth(), 0);
      const sbY = Math.max(vp.offsetWidth - vp.clientWidth, barY(host)), sbX = Math.max(vp.offsetHeight - vp.clientHeight, barX(host));
      host.style.width = Math.ceil(colsW + sbY + 2) + "px";
      if (host.classList.contains("rpag-grow")) { host.style.height = "auto"; return; }          // AG Grid's autoHeight: as tall as its rows
      const n = api.getDisplayedRowCount(), last = n ? api.getDisplayedRowAtIndex(n - 1) : null;
      const head = host.querySelector(".ag-header"), headH = head ? head.offsetHeight : 46;
      const rowsH = last ? (last.rowTop || 0) + (last.rowHeight || 40) : 0;
      // the compact page head (GP, 17 Dec 2026): the table's card (its "Scroll for the next N" line under the rows too) ends
      // 12 px above the screen's foot, so the table fills the page with no empty band under it
      const hb = host.getBoundingClientRect(), wrap = host.closest(".gridwrap"), below = wrap ? Math.max(0, wrap.getBoundingClientRect().bottom - hb.bottom) : 0;
      const top = hb.top, foot = 12 + below;
      const room = Math.max(260, innerHeight - Math.max(top, 0) - foot);
      // a page whose list is the page (RP.table's fillPage: Uploads, Change record ...; GP, 17 Dec 2026): its card reaches the
      // screen's foot however few its rows, on a computer
      const fillPage = !!host.closest(".rpt-fill") && innerWidth >= 700 && innerHeight >= 500;
      host.style.height = Math.ceil(fillPage ? room : Math.min(headH + rowsH + sbX + 2, room)) + "px";
    };
    size();
    requestAnimationFrame(() => { size(); requestAnimationFrame(size); });
    api.addEventListener("columnResized", e => { if (e.finished) size(); });
    api.addEventListener("rowDataUpdated", size);
    // a window being resized sends many events: the columns measured and the box sized once a frame, not at each
    let frame = 0;
    const onResize = () => { if (!host.isConnected) { removeEventListener("resize", onResize); return; }
      if (frame) return;
      frame = requestAnimationFrame(() => { frame = 0; if (!host.isConnected || api.isDestroyed()) return; if (refit) refit(); size(); }); };
    addEventListener("resize", onResize);
    return size;
  }
  // a further page's rows added under the rows shown, the rows drawn kept (their elements, the scroll): false when the grid is
  // not drawn yet (then the list is drawn again)
  function append(slot, more) {
    const api = slot && slot.api, host = slot && slot.host, d = slot && drawnBy.get(slot);
    if (!api || !d || api.isDestroyed() || !host || !host.isConnected || !host.dataset.drawn) return false;
    const add = more.map((r, j) => ({ r, i: d.n + j, k: keyOf(d.o, r, d.n + j) }));
    d.n += add.length;
    api.applyTransaction({ add });
    // the new rows are on the page a frame later: measured then, and the list told (its watch on the last row moves to the new last)
    requestAnimationFrame(() => { if (slot.api !== api || api.isDestroyed()) return; fitColumns(d.o, slot, api, d.cols, host); if (d.o.drawn) d.o.drawn(host); });
    return true;
  }
  // Reset to default: the measured widths forgotten, so the next drawing measures afresh
  const reset = slot => { if (slot) { slot.fit = {}; slot.gave = null; slot.longId = null; slot.longW = 0; slot.sid = null; } };

  window.RP = window.RP || {};
  RP.ag = { table, append, ready, usable, want, reset, failed: () => failed, CAP, GIVE };
})();
