/* Part F3, one table tool on every big list (GP, 4 Dec 2026: grow Right cost's table into one shared table). The same look
   and behaviour on Right cost's list, the Supplier list, the Fab groups, Purchase lines and the Fab library:
     - sort by a heading (aria-sort), done by the list's source (the server, for the big lists);
     - the page's search and filters in the table's toolbar;
     - "Columns…": show, hide and order the columns (the pinned first column stays first), Reset to default;
     - "Export": CSV or Excel AS SHOWN: every row the search and filters keep (not only the rows loaded), in the order shown,
       the columns as chosen, in their order; made by the page's own download address (the server: rules/table_tool.py);
     - a phone: the rows as cards (a title, a line under it, a few figures), the same sort, filters, columns and export in a
       "Sort and filter" sheet; a computer: the table;
     - the view kept in this browser, per page: localStorage "rp-grid:<page id>:v1" (columns shown and their order, the
       sort, the filters, a phone's cards or table). A bad or older value is dropped silently: the page's default instead;
     - rows come in pages (offset and limit), "Show the next 100" and on by themselves as the end comes into view.

   One list:  const g = RP.grid({ id, label, columns, source, card, sort, search, filters, extra, download, count, empty,
   onLoad }); the page puts g.node() in what it draws (each time it draws), and g.reload() asks again.
     id        the page's id (its saved view's key)
     label     the table's name, for a screen reader ("Fab groups")
     columns   [{ id, head (as shown, and the download's heading), num (a figure: right-aligned, largest first at the first
               click), pin (the first column, kept in view sideways), hidden (not shown at first), sort: false (not
               sortable), cell: row => text or node, value: row => its plain value (a number, a text or null: the
               sort, the search and the export; default the row's own field, else the cell's text), sortBy: row => the
               value a local list sorts by instead (a month as a number in time order), can: () => whether this person
               sees it, export: false (a column of buttons: not in a download) }]
     source    { load: async query => ({ rows, total, data }) }: query is { q, sort, dir, offset, limit, filters }.
               The big lists: RP.grid.server(url, { rows: "groups", params: () => ({...}) }) asks url with the query.
     local     (instead of source; part F3-B, the small lists) { rows: () => the rows (or a promise of them), match:
               (row, q) => whether a search keeps it }: the rows read once (the page's own answer, as before), then
               searched, filtered and sorted in the browser, every row shown at once: no request for a sort, a filter or
               a search, and no paging. A column's value (below) is what it sorts, searches and exports by.
               g.reload() reads the rows again (the page's answer changed), in place
     export    (a local list) { url, method: "POST", name }: the list's own page's download address, which writes what the
               table shows (POST {shown: {fmt, name, heads, rows}}: rules/table_tool.py shown_file)
     card      (row, columns shown) => { title, sub, figs: [[label, value]...], foot } (or the page's own card, a node): a
               phone's card
     classes   { table, scroll, cards, card }: the page's own classes beside the table tool's (its look, its checks)
               (a column may add thClass and tdClass)
     sort      { id, dir }: the first sort
     search    { placeholder, label } (null: no search box)
     filters   [{ id, label, options: [[value, words]...] (or g => them, a local list's from its rows), test: (row,
               value) => whether it stays (a local list; default: the row's own field of the same id is the value, else
               that column's value) }]: drop-downs in the toolbar, kept in the view; a kept value the drop-down no
               longer offers is dropped when a local list's rows are read
     onRow     row => what a click (or Enter) on a row does; rowClass: row => the row's own class
     unit      ["mill", "mills"]: the count's word (default row, rows); a local list filtered says "3 of 12 mills"
     extra     g => node: the page's own controls under the toolbar (Purchase lines' filters)
     download  query => the page's download address with the query (the table adds cols and fmt); or exportFile(fmt, cols,
               query) => promise, for a list that sends what it shows (POST {shown: {fmt, heads, rows}})
     count     g => the words beside the toolbar ("120 groups")
     empty     g => the words when nothing matches
     onLoad    g => after each answer (the page draws its own parts from g.data)
     clear     g => what "Clear filters" does when the server refuses the list (default: the search and the filters cleared)
   Shared pieces Right cost's own table uses too: RP.grid.saved (the versioned view in this browser), RP.grid.picker (the
   Columns panel), RP.grid.exportButton and RP.grid.save (a file from the server saved). */
"use strict";
(function () {
  const VERSION = 1;
  const MOST = 500;          // the most rows a list's server gives in one answer (rules/table_tool.py MAX_PAGE)
  const key = id => `rp-grid:${id}:v${VERSION}`;
  const isPhone = () => typeof phone === "function" && phone();
  const words = n => Number(n || 0).toLocaleString("en-IN");
  // the server's refusal in words: its detail as said, or a list of what is wrong (FastAPI's 422: [{loc, msg}]), never
  // "[object Object]"
  function said(d, fallback) {
    if (typeof d === "string" && d) return d;
    if (Array.isArray(d) && d.length) return d.map(x => x && typeof x === "object" ? [x.msg || "", Array.isArray(x.loc) ? x.loc.filter(l => l !== "body" && l !== "query").join(" ") : ""].filter(Boolean).join(": ") : String(x)).join("; ");
    if (d && typeof d === "object" && typeof d.message === "string") return d.message;
    return fallback;
  }

  // ---------------------------------------------------------------- the view kept in this browser, per page
  // spec: { cols: [ids], sortable: [ids], filters: { id: [values] | true (any text) } }. Anything not as written here is
  // dropped: a value from an older version, or one damaged, gives the page's default without a word.
  function clean(raw, spec) {
    if (!raw || typeof raw !== "object" || Array.isArray(raw) || raw.v !== VERSION) return null;
    const ids = list => Array.isArray(list) ? [...new Set(list.filter(x => typeof x === "string" && spec.cols.includes(x)))] : [];
    const out = { v: VERSION, order: ids(raw.order), hidden: ids(raw.hidden), shown: ids(raw.shown), widths: {}, sort: null, filters: {}, mode: null };
    const s = raw.sort;
    if (s && typeof s === "object" && spec.sortable.includes(s.id) && (s.dir === "asc" || s.dir === "desc")) out.sort = { id: s.id, dir: s.dir };
    if (raw.filters && typeof raw.filters === "object" && !Array.isArray(raw.filters)) {
      for (const [k, v] of Object.entries(raw.filters)) {
        const ok = spec.filters[k];
        if (ok && ((typeof v === "string" && (ok === true || ok.includes(v))) || (ok === "any" && typeof v === "string" && v.length <= 200))) out.filters[k] = v;
      }
    }
    if (raw.mode === "cards" || raw.mode === "table") out.mode = raw.mode;
    if (raw.widths && typeof raw.widths === "object" && !Array.isArray(raw.widths)) {
      for (const [k, w] of Object.entries(raw.widths)) if (spec.cols.includes(k) && Number.isFinite(w) && w >= 40 && w <= 1200) out.widths[k] = w;
    }
    return out;
  }
  function saved(id, spec) {
    return {
      get() { try { const t = localStorage.getItem(key(id)); return t ? clean(JSON.parse(t), spec) : null; } catch (e) { return null; } },
      set(v) { try { localStorage.setItem(key(id), JSON.stringify(Object.assign({}, v, { v: VERSION }))); } catch (e) { /* a private window: this visit only */ } },
      clear() { try { localStorage.removeItem(key(id)); } catch (e) { /* nothing kept */ } },
      key: key(id),
    };
  }

  // ---------------------------------------------------------------- the Columns panel (Right cost's, shared)
  // host: where the panel goes (the table's box); o: { items: () => [{ id, label, on, note }], toggle(id, on), move(id, toId),
  // reset(), note, sheet (a phone: the panel in a bottom sheet) }. Tick to show; drag a row, or its ↑ ↓, to move it.
  function picker(host, o) {
    document.querySelectorAll(".colpanel").forEach(e => e.remove());
    let dragId = null;
    const list = h("div", { class: "cplist" });
    const paint = () => {
      const items = o.items();
      fill(list, items.map((it, i) => {
        const box = h("input", { type: "checkbox", class: "cb", "aria-label": `Show ${it.label}` }); box.checked = !!it.on;
        box.addEventListener("change", () => { o.toggle(it.id, box.checked); paint(); });
        const step = (d, sym, words_) => h("button", { type: "button", class: "cpmv", "aria-label": `Move ${it.label} ${words_}`, disabled: (d < 0 ? i === 0 : i === items.length - 1) ? true : null,
          onclick: e => { e.preventDefault(); e.stopPropagation(); o.move(it.id, items[i + d].id); paint(); } }, sym);
        const lab = h("label", { draggable: "true", "data-col": it.id }, box, it.label, it.note ? h("span", { class: "muted", style: "font-size:11px" }, it.note) : null,
          h("span", { class: "cpstep" }, step(-1, "↑", "up"), step(1, "↓", "down")), h("span", { class: "grip", "aria-hidden": "true" }, "≡"));
        lab.addEventListener("dragstart", () => { dragId = it.id; });
        lab.addEventListener("dragover", e => { e.preventDefault(); lab.classList.add("drop"); });
        lab.addEventListener("dragleave", () => lab.classList.remove("drop"));
        lab.addEventListener("drop", e => { e.preventDefault(); if (dragId && dragId !== it.id) { o.move(dragId, it.id); paint(); } });
        return lab;
      }));
    };
    paint();
    const p = h("div", { class: "colpanel", role: o.sheet ? null : "dialog", "aria-label": o.sheet ? null : "Columns" },
      h("div", { class: "cphead" }, o.sheet ? null : h("div", { style: "display:flex;justify-content:space-between;align-items:center;margin-bottom:6px" }, h("b", {}, "Columns"),
        ib("x", "Close", () => p.remove())), h("div", { style: "color:var(--text2);font-size:11px;margin-bottom:6px" }, o.note || "Tick to show. Drag, or use the arrows, to reorder.")),
      list, h("div", { class: "cpfoot" }, h("button", { type: "button", class: "btn", onclick: () => { o.reset(); paint(); } }, "Reset to default")));
    p.repaint = paint;
    if (o.sheet && typeof bottomSheet === "function") { bottomSheet("Columns", p, h("button", { type: "button", class: "btn fill", onclick: () => shutSheet() }, "Done"), "cpsheet"); return p; }
    if (host) host.append(p);
    return p;
  }

  // ---------------------------------------------------------------- Export: CSV or Excel, as shown
  function exportButton(run, label) {
    const b = h("button", { type: "button", class: "btn line rpg-exp", "aria-haspopup": "menu", onclick: e => menu(e.currentTarget, [
      { label: "CSV, as shown", run: () => run("csv") }, { label: "Excel, as shown", run: () => run("xlsx") }], { title: "Export" }) },
    h("span", { html: svg("download") }), label || "Export", h("span", { "aria-hidden": "true" }, " ▾"));
    return tipOn(b, "Download the rows as filtered and sorted (all of them), the columns as shown");
  }
  // a file from the server, saved under the name it gives (its words shown when it refuses)
  async function save(resp, fallback) {
    if (!resp.ok) { let d = ""; try { d = (await resp.json()).detail; } catch (e) { /* not JSON */ } throw new Error(said(d, resp.statusText || "The download failed")); }
    const cd = resp.headers.get("Content-Disposition") || "", m = /filename="?([^";]+)"?/.exec(cd);
    const name = m ? m[1] : fallback, url = URL.createObjectURL(await resp.blob()), a = h("a", { href: url, download: name });
    document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(url), 3000);
    if (typeof state === "object" && state && Array.isArray(state.downloads)) state.downloads.unshift({ name, at: new Date().toISOString() });
    return name;
  }

  // ---------------------------------------------------------------- a source on the server (the big lists)
  // url asked with q, sort, dir, offset, limit and the filters (blank ones left out) and params() (the page's own)
  function server(url, o) {
    o = o || {};
    return {
      query(q) {
        const p = new URLSearchParams();
        for (const [k, v] of Object.entries(Object.assign({}, o.params ? o.params() : {}, q.filters || {}))) if (v !== "" && v !== null && v !== undefined) p.set(k, v);
        if (q.q) p.set("q", q.q);
        if (q.sort) { p.set("sort", q.sort); p.set("dir", q.dir); }
        if (q.offset !== undefined) p.set("offset", String(q.offset));
        if (q.limit !== undefined) p.set("limit", String(q.limit));
        return p;
      },
      async load(q) {
        const r = await fetch(url + "?" + this.query(q).toString(), q.offset ? { cache: "no-store" } : undefined);
        let d = null; try { d = await r.json(); } catch (e) { /* not JSON */ }
        if (!r.ok) throw new Error(said(d && d.detail, r.statusText || "The list could not be loaded"));
        // a further page answered from the copy kept for offline use (web/sw.js) may not follow the rows shown: refused,
        // so Try again asks the network (the 4th review of F3-A)
        if (q.offset && r.headers.get("X-RP-Saved")) throw new Error("No connection: the next rows were not loaded");
        return { rows: (o.rows ? d[o.rows] : d.rows) || [], total: o.total ? o.total(d) : d.total, data: d };
      },
    };
  }

  // ---------------------------------------------------------------- the table
  function grid(o) {
    const pageSize = o.pageSize || 100, all = o.columns, k = o.classes || {};
    const spec = { cols: all.map(c => c.id), sortable: all.filter(c => c.sort !== false).map(c => c.id),
      filters: Object.fromEntries((o.filters || []).map(f => [f.id, typeof f.options === "function" ? "any" : f.options ? f.options.map(x => String(x[0])) : true]).concat((o.keep || []).map(k => [k, "any"]))) };
    const store_ = saved(o.id, spec);
    const fresh = () => ({ v: VERSION, order: [], hidden: [], shown: [], widths: {}, sort: Object.assign({}, o.sort || {}), filters: {}, mode: null });
    const kept = store_.get();
    const view = Object.assign(fresh(), kept || {});
    if (!view.sort || !view.sort.id) view.sort = Object.assign({}, o.sort || {});
    const g = { id: o.id, rows: [], all: [], total: null, data: null, error: null, loading: false, loaded: false, q: "", view, seq: 0, local: !!o.local,
      el: h("div", { class: "rpg", "data-grid": o.id }) };
    const keep = () => store_.set({ order: view.order, hidden: view.hidden, shown: view.shown, widths: view.widths, sort: view.sort, filters: view.filters, mode: view.mode });
    const usable = () => all.filter(c => !c.can || c.can());
    const isOn = c => c.pin || view.shown.includes(c.id) || (!c.hidden && !view.hidden.includes(c.id));
    const ordered = () => {
      const cols = usable(), lead = cols.filter(c => c.pin), rest = cols.filter(c => !c.pin);
      const byOrder = view.order.map(id => rest.find(c => c.id === id)).filter(Boolean);
      return [...lead, ...byOrder, ...rest.filter(c => !byOrder.includes(c))];
    };
    const shownCols = () => ordered().filter(isOn);
    const mode = () => isPhone() ? (view.mode || "cards") : "table";
    const query = offset => ({ q: g.q, sort: view.sort.id || "", dir: view.sort.dir || "desc", offset, limit: pageSize, filters: Object.assign({}, view.filters) });
    g.columns = shownCols;
    g.query = () => query(0);

    // ---------------------------------------------------------------- a list held in the browser (part F3-B)
    // a column's plain value: what it sorts, searches and exports by
    const valueOf = (r, c) => {
      let v;
      try { v = c.value ? c.value(r) : r[c.id] !== undefined ? r[c.id] : cellOf(r, c); } catch (e) { v = null; }
      if (v instanceof Node) v = (v.textContent || "").replace(/\s+/g, " ").trim();
      if (typeof v === "number") return Number.isFinite(v) ? v : null;
      if (typeof v === "boolean") return v ? "yes" : "no";
      return v === null || v === undefined || v === "" ? null : String(v);
    };
    g.valueOf = valueOf;
    const optionsOf = f => (typeof f.options === "function" ? f.options(g) : f.options) || [];
    const textOf = r => usable().map(c => valueOf(r, c)).filter(v => v !== null).join(" ").toLowerCase();
    // the rows the search and the filters keep, in the order asked (a blank last, whichever way; ties as they came)
    function shape(rows) {
      let out = rows;
      for (const [id, v] of Object.entries(view.filters)) {
        const f = (o.filters || []).find(x => x.id === id), c = all.find(x => x.id === id);
        if (!f) continue;
        // a filter's value is the row's own field (the drop-down's values are), not the words a column shows for it
        // ("Agreed" against "Agreed at Rs 41.50": the 1st review of F3-B); a field the row has not: the column's value
        out = out.filter(r => f.test ? f.test(r, v) : r[id] !== undefined && r[id] !== null ? String(r[id]) === v : c ? String(valueOf(r, c) ?? "") === v : false);
      }
      const q = g.q.toLowerCase().split(/\s+/).filter(Boolean);
      if (q.length) out = out.filter(r => o.local.match ? o.local.match(r, g.q) : (t => q.every(w => t.includes(w)))(textOf(r)));
      const c = all.find(x => x.id === view.sort.id && x.sort !== false);
      if (c) {
        // c.sortBy: a sort value of its own (a month in time order, a number said in words); a blank last, then words
        // after the numbers, whichever way
        const by = r => { if (!c.sortBy) return valueOf(r, c); try { const v = c.sortBy(r); return v === undefined || v === "" || (typeof v === "number" && !Number.isFinite(v)) ? null : v; } catch (e) { return null; } };
        const sign = view.sort.dir === "asc" ? 1 : -1, keyed = out.map((r, i) => [by(r), i, r]);
        keyed.sort((a, b) => {
          if (a[0] === null || b[0] === null) return a[0] === b[0] ? a[1] - b[1] : a[0] === null ? 1 : -1;
          if ((typeof a[0] === "number") !== (typeof b[0] === "number")) return typeof a[0] === "number" ? -1 : 1;
          const d = typeof a[0] === "number" && typeof b[0] === "number" ? a[0] - b[0] : String(a[0]).localeCompare(String(b[0]), "en", { numeric: true, sensitivity: "base" });
          return d ? d * sign : a[1] - b[1];
        });
        out = keyed.map(x => x[2]);
      }
      return out;
    }
    // a filter's value kept in the view that its drop-down no longer offers (a mill gone from the rows): dropped, so no
    // filter works unseen behind "Mill: all" (the 1st review of F3-B)
    function prune() {
      let gone = false;
      for (const f of o.filters || []) {
        if (!(f.id in view.filters) || !f.options) continue;
        let opts; try { opts = optionsOf(f); } catch (e) { continue; }
        if (!opts.some(x => String(x[0]) === view.filters[f.id])) { delete view.filters[f.id]; gone = true; }
      }
      if (gone) keep();
    }
    const reshape = () => { g.rows = shape(g.all); g.total = g.rows.length; g.seq++; paint(); };
    async function loadLocal() {
      const my = ++g.seq;
      g.error = null; g.moreError = null;
      try {
        let rows = o.local.rows();
        if (rows && typeof rows.then === "function") { g.loading = true; if (!g.loaded) paint(); rows = await rows; if (my !== g.seq) return; }
        g.all = Array.isArray(rows) ? rows : []; prune(); g.rows = shape(g.all); g.total = g.rows.length; g.loaded = true; g.loading = false;
        paint();
      } catch (e) {
        if (my !== g.seq) return;
        g.loading = false; g.error = e.message || String(e); paint();
      }
      if (o.onLoad) o.onLoad(g);
    }

    // more: the next page added under the rows shown (nothing else redrawn, the scroll kept); fresh: the rows shown asked
    // again in place (a list being worked out again: the rows and the scroll stay while it asks); else the first page
    async function load(more, fresh) {
      const my = ++g.seq;
      g.loading = true; g.error = null; g.moreError = null;
      if (!more && !fresh) { g.rows = []; g.total = null; }
      if (more) { moreState(); g.painted = g.seq; } else if (!fresh) paint();
      try {
        let rows, d;
        if (fresh) {
          // the rows shown in one request where the server gives that many at once (500), so a list changing meanwhile
          // is read at one moment; more than that, in as few as it takes
          const want = Math.max(pageSize, g.rows.length);
          rows = [];
          do {
            d = await o.source.load(Object.assign(query(rows.length), { limit: Math.min(MOST, want - rows.length) }));
            if (my !== g.seq) return;
            rows = rows.concat(d.rows);
          } while (d.rows.length && rows.length < want && rows.length < d.total);
        } else {
          d = await o.source.load(query(more ? g.rows.length : 0));
          if (my !== g.seq) return;
          rows = d.rows;
        }
        const added = more ? rows : null;
        g.rows = more ? g.rows.concat(rows) : rows; g.total = d.total; g.data = d.data; g.loaded = true;
        g.loading = false;
        if (more && appendRows(added)) { moreState(); g.painted = g.seq; } else paint();
      } catch (e) {
        if (my !== g.seq) return;
        g.loading = false;
        // a further page that failed: the rows shown stay, the error and Try again are where the next page goes
        if (more) { g.moreError = e.message || String(e); moreState(); g.painted = g.seq; }
        else { g.error = e.message || String(e); paint(); }
      }
      if (o.onLoad) o.onLoad(g);
    }
    // a sort, a filter or a search: a local list's rows shaped again here (no request), a server list's asked again
    const relist = () => o.local ? (g.loaded ? reshape() : loadLocal()) : load(false);
    g.reload = () => o.local ? loadLocal() : load(false);
    g.refresh = () => { if (o.local) return loadLocal(); if (!g.loaded || g.error) return load(false); return load(false, true); };          // in place: the rows and the scroll kept
    g.more = () => { if (!o.local && !g.loading && g.total !== null && g.rows.length < g.total) load(true); };
    g.setSort = (id, dir) => { view.sort = { id, dir }; keep(); relist(); };
    g.setFilter = (id, v) => { if (v === "" || v === null || v === undefined) delete view.filters[id]; else view.filters[id] = v; keep(); relist(); };
    g.setFilters = f => { view.filters = Object.assign({}, f); keep(); relist(); };
    g.search = q => { g.q = String(q || "").trim(); if (g.input && g.input.value.trim() !== g.q) g.input.value = g.q; relist(); };
    g.keep = keep;
    g.filtersOn = () => Object.keys(view.filters).length > 0;

    // the search box: one for as long as the page is open (a redraw keeps what is being typed)
    if (o.search) {
      g.input = h("input", { type: "search", class: "search", enterkeyhint: "search", placeholder: o.search.placeholder || "Search", "aria-label": o.search.label || "Search" });
      g.input.addEventListener("keydown", e => { if (e.key === "Enter") g.search(g.input.value); });
      // a local list: the rows kept as it is typed (nothing asked of the server)
      let typing = null;
      if (o.local) g.input.addEventListener("input", () => { clearTimeout(typing); typing = setTimeout(() => { const at = g.input.selectionStart; g.search(g.input.value); if (document.activeElement !== g.input) { g.input.focus(); try { g.input.setSelectionRange(at, at); } catch (e) { /* not a text box */ } } }, 120); });
    }

    function headClick(c) {
      if (c.sort === false) return;
      const same = view.sort.id === c.id;
      g.setSort(c.id, same ? (view.sort.dir === "asc" ? "desc" : "asc") : (c.firstDir || (c.num ? "desc" : "asc")));
    }
    function filterSelects() {
      return (o.filters || []).map(f => {
        const sel = h("select", { "aria-label": f.label, "data-filter": f.id, onchange: e => g.setFilter(f.id, e.target.value) },
          h("option", { value: "" }, f.all || `${f.label}: all`), optionsOf(f).map(([v, w]) => h("option", { value: v }, w)));
        sel.value = view.filters[f.id] || "";
        return h("label", { class: "rpg-f" }, sel);
      });
    }
    function columnsPanel(sheet) {
      return picker(g.el, { sheet, note: "Tick to show. Drag, or use the arrows, to reorder." + (all.some(c => c.pin) ? ` ${all.find(c => c.pin).head} stays first.` : ""),
        items: () => ordered().filter(c => !c.pin).map(c => ({ id: c.id, label: c.head, on: isOn(c) })),
        toggle: (id, on) => {
          const c = all.find(x => x.id === id);
          view.hidden = view.hidden.filter(x => x !== id); view.shown = view.shown.filter(x => x !== id);
          if (on && c.hidden) view.shown.push(id); if (!on && !c.hidden) view.hidden.push(id);
          keep(); paint();
        },
        move: (id, to) => {
          const o_ = ordered().filter(c => !c.pin).map(c => c.id), from = o_.indexOf(id), at = o_.indexOf(to);
          o_.splice(from, 1); o_.splice(at, 0, id); view.order = o_; keep(); paint();
        },
        reset: () => { view.order = []; view.hidden = []; view.shown = []; view.widths = {}; RP.ag.reset(g.ag); keep(); paint(); toast("Columns set back to the default"); } });
    }
    async function exportAs(fmt) {
      const cols = shownCols().map(c => c.id), q = query(0);
      try {
        toast("Preparing the download…");
        let name;
        if (o.exportFile) name = await o.exportFile(fmt, cols, q, shownCols());
        else if (o.local) {
          // what the table shows: every row the search and filters keep, in its order, the columns shown in theirs; the
          // list's own page's address writes the file (the formula guard, the cap: rules/table_tool.py shown_file)
          const sc = shownCols().filter(c => c.export !== false), shown = { fmt, name: o.export.name || o.label, heads: sc.map(c => c.head), rows: g.rows.map(r => sc.map(c => valueOf(r, c))) };
          name = await save(await fetch(o.export.url, { method: o.export.method || "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ shown }) }), `${shown.name}.${fmt}`);
        }
        else {
          const url = o.download(q, o.source.query ? o.source.query(Object.assign({}, q, { offset: undefined, limit: undefined })) : new URLSearchParams());
          const sep = url.includes("?") ? "&" : "?";
          name = await save(await fetch(url + sep + new URLSearchParams({ cols: cols.join(","), fmt }).toString()), `${o.label}.${fmt}`);
        }
        toast(`Downloaded ${name || ""}`.trim());
      } catch (e) { toast(e.message || String(e), false); }
    }
    g.exportAs = exportAs;
    function sortSheet() {
      const body = h("div", { class: "sfsheet rpg-sheet" });
      const row = (label, ...kids) => h("label", { class: "row sfrow" }, h("span", {}, label), ...kids);
      const seg = (label, opts, value, pick) => h("div", { class: "row sfrow" }, h("span", {}, label), h("div", { class: "seg", role: "group", "aria-label": label },
        opts.map(([v, l]) => h("button", { type: "button", class: "btn line" + (v === value ? " on" : ""), "aria-pressed": String(v === value), onclick: () => { pick(v); paintS(); } }, l))));
      const paintS = () => {
        const sortable = ordered().filter(c => c.sort !== false);
        const sel = h("select", { "aria-label": "Sort by", onchange: e => { const c = all.find(x => x.id === e.target.value); g.setSort(c.id, c.firstDir || (c.num ? "desc" : "asc")); paintS(); } },
          sortable.map(c => h("option", { value: c.id }, c.head)));
        sel.value = view.sort.id || "";
        fill(body, row("Sort by", sel),
          seg("Order", [["asc", "Ascending"], ["desc", "Descending"]], view.sort.dir, v => { if (v !== view.sort.dir) g.setSort(view.sort.id, v); }),
          (o.filters || []).map(f => row(f.label, filterSelects().find(l => l.querySelector(`[data-filter="${f.id}"]`)).firstChild)),
          seg("Rows", [["cards", "Cards"], ["table", "Table"]], mode(), v => { view.mode = v; keep(); paint(); }),
          h("div", { class: "row sfrow" }, h("span", {}, "Columns"), h("button", { type: "button", class: "btn line rpg-cols", onclick: () => shutSheet().then(() => columnsPanel(true)) }, "Columns…")),
          h("div", { class: "row sfrow" }, h("span", {}, "Export, as shown"), h("div", { class: "seg" },
            h("button", { type: "button", class: "btn line", "data-fmt": "csv", onclick: () => shutSheet().then(() => exportAs("csv")) }, "CSV"),
            h("button", { type: "button", class: "btn line", "data-fmt": "xlsx", onclick: () => shutSheet().then(() => exportAs("xlsx")) }, "Excel"))));
      };
      paintS();
      bottomSheet("Sort and filter", body, h("button", { type: "button", class: "btn fill", onclick: () => shutSheet() }, "Done"), "sfbs rpg-sfbs");
    }
    g.sortSheet = sortSheet;

    function toolbar() {
      const unit = o.unit || ["row", "rows"];
      const counted = () => `${words(g.total)}${o.local && g.total !== g.all.length ? " of " + words(g.all.length) : ""} ${(o.local ? g.all.length : g.total) === 1 ? unit[0] : unit[1]}`;
      const count = h("span", { class: "count", "aria-live": "polite" }, g.error ? "" : g.total === null ? (g.loading ? "Loading…" : "") : (o.count ? o.count(g) : counted()));
      if (isPhone()) {
        const sf = h("button", { type: "button", class: "selbtn sfbtn rpg-sf", "aria-haspopup": "dialog", "aria-label": "Sort and filter", onclick: sortSheet },
          h("span", { html: svg("filter") }), h("span", { class: "sft" }, "Sort and filter"), g.filtersOn() ? h("span", { class: "dot" }) : null);
        return [h("div", { class: "toolbar rpg-bar rpg-phone" }, g.input || null, sf), h("div", { class: "rpg-sub" }, count)];
      }
      return h("div", { class: "toolbar rpg-bar" },
        g.input ? [g.input, h("button", { type: "button", class: "btn line rpg-go", onclick: () => g.search(g.input.value) }, g.loading && g.q ? "Searching…" : "Search")] : null,
        filterSelects(), count, h("span", { class: "spacer" }),
        tipOn(h("button", { type: "button", class: "btn line rpg-cols", "aria-haspopup": "dialog", onclick: () => columnsPanel(false) }, h("span", { html: svg("cols") }), "Columns…"), "Show, hide or reorder the columns"),
        exportButton(exportAs));
    }
    function cellOf(r, c) {
      let v;
      try { v = c.cell ? c.cell(r) : r[c.id]; } catch (e) { v = ""; }
      return v === null || v === undefined ? "" : v;
    }
    // dec11 C15 (track 1 step 2): on a computer AG Grid draws the table (web/pages/ag-table.js), each cell the same <td>; until
    // it is here the grey outline, refused (offline on a first visit) today's table
    g.ag = {};
    function table(cols) {
      if (RP.ag && RP.ag.usable()) {
        if (RP.ag.ready() || RP.ag.want(() => { if (g.el.isConnected) paint(); })) return agTable(cols);
        if (RP.ag.usable()) return RP.kit.skeleton("table");
      }
      const pin = cols.find(c => c.pin);
      const cls = c => [c.num ? "n" : "", c === pin ? "pin" : "", c.wide ? "w" : ""].join(" ").trim() || null;
      const head = h("tr", {}, cols.map(c => {
        const on = view.sort.id === c.id, sortable = c.sort !== false;
        return h("th", { class: [cls(c), c.thClass].filter(Boolean).join(" ") || null, scope: "col", "data-col": c.id, "aria-sort": on ? (view.sort.dir === "asc" ? "ascending" : "descending") : null, onclick: sortable ? () => headClick(c) : null },
          sortable ? h("button", { type: "button", class: "rpg-sh", title: "Sort by " + c.head }, c.head, on ? h("span", { class: "sorted", "aria-hidden": "true" }, view.sort.dir === "asc" ? "▲" : "▼") : null)
            : h("span", { class: "rpg-nh" }, c.head));
      }));
      const body = rowsOf(g.rows, cols);
      return h("div", { class: "gridscroll rpg-scroll" + (k.scroll ? " " + k.scroll : ""), tabindex: "0", role: "region", "aria-label": o.label }, h("table", { class: "grid rpg-t" + (k.table ? " " + k.table : "") }, h("thead", {}, head), h("tbody", {}, body)));
    }
    function agTable(cols) {
      const pin = cols.find(c => c.pin);
      const cls = c => [c.num ? "n" : "", c.wide ? "w" : "", c.tdClass || ""].join(" ").trim() || null;
      return RP.ag.table({ slot: g.ag, cols: cols.map(c => Object.assign({}, c, { pin: c === pin, cap: c.cap !== undefined ? c.cap : c.num ? 0 : undefined })), rows: g.rows, label: o.label,
        cls: "rpg-ag" + (k.table ? " " + k.table : "") + (k.scroll ? " " + k.scroll : ""), key: o.key, pinned: c => c.pin,
        head: c => c.sort !== false ? h("button", { type: "button", class: "rpg-sh", title: "Sort by " + c.head }, c.head, view.sort.id === c.id ? h("span", { class: "sorted", "aria-hidden": "true" }, view.sort.dir === "asc" ? "▲" : "▼") : null)
          : h("span", { class: "rpg-nh" }, c.head),
        sorted: c => view.sort.id === c.id ? (view.sort.dir === "asc" ? "ascending" : "descending") : null, canSort: c => c.sort !== false, onSort: c => headClick(c),
        cell: (r, c) => h("td", { class: cls(c), "data-col": c.id }, cellOf(r, c)), rowClass: r => [o.onRow ? "click" : "", o.rowClass ? o.rowClass(r) || "" : ""].join(" ").trim() || null,
        onRow: o.onRow || null, dragged: c => view.widths[c.id], onWidth: (c, w) => { view.widths[c.id] = w; keep(); },
        onOrder: ids => { view.order = RP.table.reorder(ordered().filter(c => !c.pin).map(c => c.id), ids.filter(id => !(all.find(c => c.id === id) || {}).pin)); keep(); paint(); },
        drawn: () => watchEnd() });
    }
    function rowsOf(rows, cols) {
      const pin = cols.find(c => c.pin);
      const cls = c => [c.num ? "n" : "", c === pin ? "pin" : "", c.wide ? "w" : "", c.tdClass || ""].join(" ").trim() || null;
      return rows.map(r => clickable(h("tr", { class: o.rowClass ? o.rowClass(r) || null : null }, cols.map(c => h("td", { class: cls(c), "data-col": c.id }, cellOf(r, c)))), r));
    }
    function cards() {
      return h("div", { class: "rpg-cards" + (k.cards ? " " + k.cards : ""), role: "list", "aria-label": o.label }, cardsOf(g.rows));
    }
    function cardsOf(rows) {
      return rows.map(r => {
        const c = o.card(r, shownCols()) || {};
        if (c instanceof Node) { c.classList.add("rpg-card"); c.setAttribute("role", "listitem"); return clickable(c, r); }
        return clickable(h("div", { class: "card rpg-card" + (k.card ? " " + k.card : "") + (o.rowClass && o.rowClass(r) ? " " + o.rowClass(r) : ""), role: "listitem" }, h("div", { class: "rpg-ct" }, c.title || ""), c.sub ? h("div", { class: "rpg-cs" }, c.sub) : null,
          (c.figs || []).length ? h("div", { class: "rpg-cf" }, c.figs.filter(Boolean).map(([l, v]) => h("span", { class: "mv" }, h("small", {}, l), h("b", {}, v === null || v === undefined || v === "" ? "—" : v)))) : null,
          c.foot ? h("div", { class: "rpg-cs" }, c.foot) : null), r);
      });
    }
    // a row (or card) that does something when clicked: by a click, or Enter on it (a control inside it keeps its own)
    function clickable(el, r) {
      if (!o.onRow) return el;
      el.classList.add("click"); el.tabIndex = 0;
      const mine = e => !e.target.closest("button, a, input, select, textarea, label") || e.target === el;
      el.addEventListener("click", e => { if (mine(e)) o.onRow(r); });
      el.addEventListener("keydown", e => { if (e.key === "Enter" && e.target === el) o.onRow(r); });
      return el;
    }
    // the next page comes when the reader scrolls to the end of the rows: a mark after the last row, watched inside the
    // table's own scroll box (a computer) or the page (a phone's cards). Only a scroll of the reader's own (a wheel, a
    // touch, a key or a pointer just before it) counts, never one made by the page (a redraw putting the scroll back), and
    // each such scroll asks for one page at most: a page left alone, or a list that fits, never asks by itself (the cold
    // reviews of F3-A). Once a page has come, the end is looked at again: still in view after a scroll of theirs, the next.
    // one input of the reader's, one page at most: a page asked for needs an input made after the one that asked for the
    // last (a phone's scroll still running on, or the page growing under it, asks for nothing more)
    let watch = null, armed = false, endIn = false, scroller, userAt = 0, firedAt = 0;          // scroller: undefined until the first watch
    // a wheel, a swipe or a key towards the end with the end already in view (no scroll left to make) asks too
    const DOWN = new Set(["PageDown", "End", "ArrowDown", " "]);
    // a key, a wheel or a swipe aimed at a control (a search box, a drop-down, a button, a sheet) is not a scroll of the
    // list; a swipe counts only when it moves towards the end (the finger going up); times by performance.now(), which a
    // clock set back does not move (the 4th review of F3-A)
    // (a wheel over a button still scrolls what is under it: only a key counts as aimed at a button)
    const aimed = e => e.target instanceof Element && !!e.target.closest((e.type === "keydown" ? "button, a, " : "") + "input, select, textarea, [contenteditable], .bsheet, .colpanel, [role=dialog], [role=menu]");
    let touchY = null;
    const touched = e => {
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
    if (!o.local) for (const t of ["wheel", "touchstart", "touchmove", "keydown", "pointerdown"]) window.addEventListener(t, touched, { passive: true, capture: true });
    const fire = () => { if (!armed || !endIn || g.loading || g.moreError || userAt <= firedAt) return; armed = false; firedAt = performance.now(); g.more(); };
    const scrolled = () => { if (performance.now() - userAt > 1500 || userAt <= firedAt) return; armed = true; fire(); };
    function moreButton() {
      const left = g.total === null ? 0 : g.total - g.rows.length;
      if (!(left > 0) || g.error) return null;
      if (g.moreError) return h("div", { class: "more rpg-more rpg-moreerr", role: "alert" }, h("span", { class: "err" }, `The next ${words(Math.min(pageSize, left))} could not be loaded: ${g.moreError} `),
        h("button", { type: "button", class: "btn line", onclick: () => g.more() }, "Try again"));
      return h("div", { class: "more rpg-more" }, h("button", { type: "button", class: "btn line", disabled: g.loading ? true : null, onclick: () => g.more() },
        g.loading ? "Loading…" : `Show the next ${words(Math.min(pageSize, left))} (${words(left)} more)`));
    }
    function moreState() {
      const was = g.el.querySelector(".rpg-more"), now = moreButton();
      if (was && now) was.replaceWith(now); else if (was) was.remove(); else if (now) g.el.append(now);
      const c = g.el.querySelector(".count");
      if (c && o.count && g.total !== null) c.textContent = o.count(g);
      watchEnd();
    }
    // the rows of a further page added where they belong; false when the table must be drawn again (none drawn yet)
    function appendRows(rows) {
      if (mode() === "cards") {
        const box = g.el.querySelector(".rpg-cards"); if (!box) return false;
        box.append(...cardsOf(rows)); return true;
      }
      if (g.el.querySelector(".rpag") && window.RP.ag) return RP.ag.append(g.ag, rows);          // AG Grid's table (dec11 C15)
      const body = g.el.querySelector("table.rpg-t tbody"); if (!body) return false;
      body.append(...rowsOf(rows, shownCols())); return true;
    }
    function watchEnd() {
      if (watch) { watch.disconnect(); watch = null; }
      endIn = false;
      if (o.local || !("IntersectionObserver" in window) || g.loading || g.error || g.total === null || g.rows.length >= g.total) return;
      const ag = mode() === "cards" ? null : g.el.querySelector(".rpag .ag-grid-viewport");          // AG Grid's scroll box (dec11 C15)
      const sc = ag || (mode() === "cards" ? null : g.el.querySelector(".rpg-scroll"));
      // a box that grows with its rows (rpag-grow: a page that scrolls, GP 13 Dec 2026) never scrolls up and down: the page is watched
      const inner = (!!ag && !ag.closest(".rpag-grow")) || (!ag && sc && getComputedStyle(sc).maxHeight !== "none");
      const end = ag ? [...ag.querySelectorAll(".ag-row")].pop() : inner ? sc.querySelector("table.rpg-t tbody tr:last-child") : g.el.querySelector(".rpg-more");
      if (!end) return;
      const root = inner ? sc : null;
      if (scroller !== root) {
        // the page's own scroll (its box, not the window, on a computer) reaches the window in its capture phase only
        if (scroller !== undefined) (scroller || window).removeEventListener("scroll", scrolled, { capture: !scroller });
        scroller = root; (root || window).addEventListener("scroll", scrolled, { passive: true, capture: !root });
      }
      // its first report (just after a page came): the end out of view, a scroll the reader made before it counts no more
      let firstReport = true;
      watch = new IntersectionObserver(es => {
        endIn = es[es.length - 1].isIntersecting;
        if (firstReport && !endIn) armed = false;
        firstReport = false;
        fire();
      }, { root, rootMargin: "200px" });
      watch.observe(end);
    }
    function paint() {
      const open = g.el.querySelector(".colpanel");
      let body;
      if (g.error && navigator.onLine === false) {
        // no connection: not the server's refusal nor a filter's fault; the list asks again by itself once the browser is
        // back online (Look v2 frame pass, 10 Dec 2026)
        if (!g.onlineAgain) { g.onlineAgain = true; addEventListener("online", () => { g.onlineAgain = false; if (g.error && g.el.isConnected) g.reload(); }, { once: true }); }
        body = RP.kit.emptyState({ error: true, icon: "offline", title: "The list could not be loaded", line: "You're offline: this list shows when you're back online",
          button: ["Try again", () => g.reload()], detail: g.error });
      }
      else if (g.error) {
        // the server refused what was asked (a filter or a search it does not take): the way back is one click
        const asked = g.q || g.filtersOn() || (o.filtered && o.filtered(g));
        const clear = () => { if (o.clear) return o.clear(g); g.q = ""; if (g.input) g.input.value = ""; g.setFilters({}); };
        body = RP.kit.emptyState({ error: true, icon: "alert", title: "The list could not be loaded", line: asked ? "The search or a filter may be what the server refused: clear them, or try again." : "Try again; if it keeps happening, the detail below says why.",
          button: ["Try again", () => g.reload()], detail: g.error, extra: asked ? h("button", { type: "button", class: "btn line rpg-clear", onclick: clear }, "Clear filters") : null });
      }
      else if (!g.loaded && !g.rows.length) body = RP.kit.skeleton("table");
      else if (!g.rows.length && !g.loading) body = h("div", { class: "empty rpg-empty" }, o.empty ? o.empty(g) : "Nothing matches.");
      else body = mode() === "cards" ? cards() : table(shownCols());
      const sc = g.el.querySelector(".rpg-scroll"), sx = sc ? sc.scrollLeft : 0, sy = sc ? sc.scrollTop : 0;
      fill(g.el, toolbar(), o.extra ? h("div", { class: "rpg-extra" }, o.extra(g)) : null, body, moreButton());
      const sc2 = g.el.querySelector(".rpg-scroll"); if (sc2) { sc2.scrollLeft = sx; if (g.rows.length) sc2.scrollTop = sy; }
      if (open && !isPhone()) { g.el.append(open); if (open.repaint) open.repaint(); }
      g.painted = g.seq;
      watchEnd();
    }
    g.paint = paint;
    // the table as it stands, for the page to put where it draws: drawn again only when something changed since; the
    // table box's scroll kept when the page draws itself again around it
    g.node = () => {
      if (o.local && !g.loaded && !g.loading && !g.error && g.seq === 0) loadLocal();
      const sc = g.el.querySelector(".rpg-scroll"), top = sc ? sc.scrollTop : 0, left = sc ? sc.scrollLeft : 0;
      if (g.painted !== g.seq || g.dirtyMode !== mode()) { g.dirtyMode = mode(); paint(); }
      requestAnimationFrame(() => { const s2 = g.el.querySelector(".rpg-scroll"); if (s2 && (top || left)) { s2.scrollTop = top; s2.scrollLeft = left; } watchEnd(); });
      return g.el;
    };
    return g;
  }

  window.RP = window.RP || {};
  RP.grid = Object.assign(grid, { saved, clean, picker, exportButton, save, server, said, VERSION });
})();
