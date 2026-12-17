/* FE-Uploads (IA v3 part H, GP 9 Dec 2026; picture 07): the Uploads page, #all-uploads, opened from the Uploads icon at the
   foot of the side panel (on a phone, from the account sheet). Every file brought in, from every place that takes one, on
   the screens and through the Claude connector (BE-Uploads: GET /api/uploads), each person their own and an admin everyone's,
   on Right cost's table (RP.table, a page at a time from the server): the status icon, Batch ID, Status, File Name, Object,
   Imported On, Completed On (India time, 12-hour, as the server writes them), Records Processed ("done | total", a thin bar
   while In Progress) and Summary ("1 failed · 3 passed"); search by ID or name, "Showing X of Y records", the sort (Imported On,
   newest first), the filters Object and Status, Columns and the tick boxes.
   A batch clicked opens its side panel, "<Batch ID> · line by line" (GET /api/uploads/{batch}): the file and the object,
   the count over a bar, and one row per line (Line, Fabric, Should-cost Rs/m, Status; GP's answer 48: nothing more). At
   Ready to import: Import N rows and "Nothing is kept until you import.", and Discard (GP's answer 43). Expired, Discarded
   and Validation Failed (with why) are said there.
   The Uploads icon's ring (RP.shell.uploadsBusy): GET /api/uploads/working once the page loads, again on coming back to the
   tab, and every 10 s while one of this person's uploads is Queued or In Progress; never while none is, and never for someone
   not let in or who may not see the page. New cost > Bulk upload calls RP_UPLOADS.ring() when it starts a batch.
   dec11 part I (GP, 12 Dec 2026; picture 11): a quote batch's lines are added when its check ends. A finished batch reads
   Added, Partly added or Not added (the server's status_words; the Status filter offers them), its side panel "9 of 9 lines ·
   7 added · 2 not added" and each line "Added", "Already in your Right cost" or "Not added: <reason>"; the Summary stays
   "2 failed · 7 passed". A batch left Ready to import from before keeps Import and Discard (I8).
   dec11 H11 (GP's answers 9a, D4): for whoever sees everyone's Right cost (do:see_everyone) only, the "Uploaded by" column
   (the same id, uploaded_by, so saved views keep it; hidden at first) shows the owner's name (owner_name), and the Filters
   panel has "Uploaded by": Mine, each person, Nobody's, each with its count (GET /api/uploads?uploaded_by=, the server's
   own filter and counts). Anyone else has neither. */
(function () {
  "use strict";
  const { h, fill, fmt, getJSON, api, toast, can, download } = RP.kit;
  const n0 = v => fmt(v || 0, 0);
  const RING_EVERY = 10000, ROWS_EVERY = 3000, PANEL_EVERY = 1500;
  const busy = s => s === "queued" || s === "working";

  // ---------------------------------------------------------------- the Uploads icon's ring
  const ring = { t: null, asking: false, on: false };
  // asked only for someone who may see the Uploads page: let in (web/access.js shutOut), and the page open to them (OPEN_PAGES,
  // else its PAGE_NEEDS); not yet known who this is: not asked (the page opening, or coming back to the tab, asks then)
  function maySee() {
    if (typeof RPA !== "object" || !RPA) return true;                 // no access layer on this screen: the server decides
    const me = RPA.me;
    if (!me || (me.permissions_on && !me.let_in)) return false;
    if (typeof OPEN_PAGES !== "undefined" && OPEN_PAGES.includes("all-uploads")) return true;
    const need = typeof PAGE_NEEDS !== "undefined" ? PAGE_NEEDS["all-uploads"] : null;
    return !need || typeof needMet !== "function" || needMet(need);
  }
  async function ringCheck() {
    clearTimeout(ring.t);
    if (document.hidden || ring.asking) return;
    if (!maySee()) { if (ring.on && RP.shell && RP.shell.uploadsBusy) RP.shell.uploadsBusy(false); ring.on = false; return; }
    ring.asking = true;
    try {
      const d = await getJSON("/api/uploads/working");
      ring.on = !!d.working;
      if (RP.shell && RP.shell.uploadsBusy) RP.shell.uploadsBusy(ring.on);
      if (ring.on) ring.t = setTimeout(ringCheck, RING_EVERY);
    } catch (e) {
      // a failed read while the ring is on: asked again, so the ring never stays on (or goes off) on a guess
      if (ring.on) ring.t = setTimeout(ringCheck, RING_EVERY);
    }
    finally { ring.asking = false; }
  }
  (async () => { try { if (RP.known()) await RP.known(); } catch (e) { /* the shell asks again */ } ringCheck(); })();
  document.addEventListener("visibilitychange", () => { if (!document.hidden) ringCheck(); });

  // ---------------------------------------------------------------- the cells
  const ICON_WORDS = { queued: "Queued", working: "In Progress", waiting: "Waiting for Import", done: "Done", warn: "Some lines failed, or the file did" };
  const icon = r => r.icon ? h("span", { class: "upl-ic upl-ic-" + r.icon, role: "img", "aria-label": ICON_WORDS[r.icon] || r.status_words, title: ICON_WORDS[r.icon] || r.status_words }, r.icon === "queued" ? "…" : r.icon === "warn" ? "!" : "") : "";
  // Stage 4, plain words (GP, 16 Dec 2026): a line's reason says Process where the server says Route ("Route missing" reads
  // "Process missing: pick one"), as on New cost > Bulk upload; the server's words stay as they are
  const plainReason = s => String(s || "").replace(/\bRoute missing\b/g, "Process missing: pick one").replace(/\bRoute '/g, "Process '");
  const statusCell = r => h("span", { class: "upl-st upl-st-" + r.status }, r.status_words);
  const pctOf = (done, total) => total ? Math.max(0, Math.min(100, Math.round(100 * (done || 0) / total))) : 0;
  const records = r => h("span", { class: "upl-rec" }, h("span", {}, r.records_shown),
    r.status === "working" ? h("i", { class: "upl-bar", role: "progressbar", "aria-valuemin": "0", "aria-valuemax": String(r.lines_total || 0), "aria-valuenow": String(r.lines_done || 0), "aria-label": `${r.batch}: ${r.records_shown} lines` },
      h("i", { style: `width:${pctOf(r.lines_done, r.lines_total)}%` })) : null);
  // "1 failed · 3 passed" (the columns Failed and Passed; Bulk upload's pop-up says it the same way)
  const summary = r => r.summary_shown ? h("span", { class: "upl-sum" }, h("span", { class: "upl-fail" + (r.failed ? "" : " upl-zero") }, `${n0(r.failed)} failed`), h("span", { class: "upl-pipe" }, " · "), h("span", { class: "upl-pass" }, `${n0(r.passed)} passed`)) : "";
  const batchLink = r => h("button", { type: "button", class: "code upl-id", onclick: e => { e.stopPropagation(); openBatch(r.batch); } }, r.batch);

  // ---------------------------------------------------------------- the list (Right cost's table, from the server)
  const T = { L: null };
  const list = () => T.L || (T.L = RP.table({
    id: "all-uploads", label: "Uploads", code: "batch", exactKey: true, key: r => r.id, title: r => r.batch, fillPage: true,          // to the screen's foot (GP, 17 Dec 2026)
    open: r => openBatch(r.batch),
    columns: [
      { id: "icon", header: "", width: 36, pin: true, sort: false, export: false, cell: icon, value: r => r.status_words },
      { id: "batch", header: "Batch ID", width: 92, pin: true, sort: true, firstDir: "desc", cell: batchLink, value: r => r.batch },
      { id: "status", header: "Status", width: 128, sort: true, firstDir: "asc", cell: statusCell, value: r => r.status_words },
      { id: "filename", header: "File Name", width: 210, sort: true, firstDir: "asc", wrap: true, value: r => r.filename },
      { id: "object", header: "Object", width: 140, sort: true, firstDir: "asc", value: r => r.object },
      { id: "imported_on", header: "Imported On", width: 140, sort: true, firstDir: "desc", cell: r => r.imported_on_shown || "—", value: r => r.imported_on_shown || null },
      { id: "completed_on", header: "Completed On", width: 140, sort: true, firstDir: "desc", cell: r => r.completed_on_shown || "—", value: r => r.completed_on_shown || null },
      { id: "records", header: "Records Processed", width: 136, num: true, sort: true, cell: records, value: r => r.records_shown },
      { id: "summary", header: "Summary", width: 150, num: true, sort: false, cell: summary, value: r => r.summary_shown || null },
      // H11: the owner, only for whoever sees everyone (the server sends owner_name to them alone)
      { id: "uploaded_by", header: "Uploaded by", width: 160, sort: true, firstDir: "asc", hidden: true, can: seesAll, cell: r => r.owner_name || "", value: r => r.owner_name || null },
    ],
    source: RP.grid.server("/api/uploads"),
    search: { placeholder: "Search by ID or Name", label: "Search the uploads", like: "Search: the batch ID or the file name contains the words",
      exact: "Exact search: the batch ID (U-0042 or 42) or the whole file name", exactWord: "Exact ID or name" },
    sort: { field: "imported_on", dir: "desc" },
    get filters() {
      return [{ id: "object", label: "Object", values: L => ((L.data || {}).objects || []).map(o => [o, o, null]) },
        { id: "status", label: "Status", values: L => ((L.data || {}).statuses || []).map(s => [s, s, null]) },
        // H11: Mine, each person, Nobody's, with the server's counts (of the rows the other filters keep)
        ...(seesAll() ? [{ id: "uploaded_by", label: "Uploaded by", values: L => ((L.data || {}).uploaded_by || []).filter(o => !isMe(o.value)).map(o => [o.value, o.label, o.count]) }] : [])];
    },
    rowClass: r => "upl-r upl-r-" + r.id + (P.batch === r.batch ? " upl-open" : ""),
    card: r => ({ code: r.batch, side: r.status_words, icon: "upload", lines: [h("span", { class: "upl-cfile" }, r.filename)],
      figs: [["Records", r.records_shown], ["Summary", r.summary_shown || "—"], ["Imported On", r.imported_on_shown || "—"], ["Object", r.object]] }),
    // an admin's Delete forever (GP, 15-16 Dec 2026): the ticked batches, one click; what they brought in stays
    more: L => [L.selection.size && can("do:delete_forever") && RP.kit.mayDeleteForever() ? { label: `Delete the ${L.selection.size} ticked forever`, run: async () => {
      try { await RP.kit.deleteForever("upload", [...L.selection.values()].map(r => r.id)); L.selection.clear(); if (P.batch) closePanel(); L.reload(); }
      catch (e) { toast(e.message, false); } } } : null],
    onLoad: L => { dropOwner(L); watchRows(L); },
    empty: () => "No upload yet. Every file brought in from now on is listed here.",
  }));
  // H11: whoever sees everyone's Right cost (their role's do:see_everyone; the server's answer says so too)
  function seesAll() { return can("do:see_everyone") && !(T.L && T.L.data && T.L.data.uploaded_by === null); }
  // the viewer's own e-mail among the people: they are "Mine" (picture 12), not listed a second time by name
  const isMe = v => { const me = typeof RPA === "object" && RPA && RPA.me && RPA.me.email; return !!me && String(v).toLowerCase() === String(me).toLowerCase(); };
  // an "Uploaded by" filter kept in this browser by someone who no longer sees everyone: dropped without a word
  function dropOwner(L) {
    if (!L.data || L.data.uploaded_by !== null || !L.filters.uploaded_by) return;
    delete L.filters.uploaded_by; if (L.keep) L.keep(); L.reload();
  }
  // a row of the table clicked (not its tick box): its batch's side panel
  function rowClicks(L) {
    if (L.el.dataset.clicks) return;
    L.el.dataset.clicks = "1";
    L.el.addEventListener("click", e => {
      const tr = e.target.closest("tr.upl-r, .ag-row.upl-r");          // today's table or AG Grid's (Dec 11 C15)
      if (!tr || e.target.closest("input, button, a, label, .ck")) return;
      // a tap beside a row's tick box, in its cell (44 px on a phone: all-uploads.css), ticks it (look v2, 10 Dec 2026)
      const cell = e.target.closest("td, .ag-cell"), cb = cell && (cell.matches("td") ? cell.firstElementChild : cell.querySelector("input.cb"));
      if (cb && cb.matches("input.cb")) return cb.click();
      const id = Number((/upl-r-(\d+)/.exec(tr.className) || [])[1]), r = L.rows.find(x => x.id === id);
      if (r) openBatch(r.batch);
    });
  }
  // while a row shown is Queued or In Progress, the rows shown are read again in place every few seconds
  function watchRows(L) {
    clearTimeout(T.t);
    if (!L.el.isConnected || !L.rows.some(r => busy(r.status))) return;
    T.t = setTimeout(() => {
      if (!L.el.isConnected || document.hidden) return watchRows(L);
      // a refresh that answers calls onLoad, which arms this again; one that fails does not, so the next try is armed here
      T.t = setTimeout(() => watchRows(L), ROWS_EVERY);
      L.refresh();
    }, ROWS_EVERY);
  }

  RP.page("all-uploads", { title: "Uploads" }, async arg => {
    const L = list();
    rowClicks(L);
    L.reload();
    const want = decodeURIComponent(arg || "").trim();
    if (want) setTimeout(() => openBatch(want), 0);           // #all-uploads/U-0042: that batch's side panel
    else closePanel();
    return [h("div", { class: "upl-page" }, L.node())];
  });

  // ---------------------------------------------------------------- a batch, line by line (the side panel)
  const P = { el: null, batch: null, data: null, lines: [], t: null, seq: 0 };
  const LINES = () => Math.max(5, Math.min(500, Number(window.RP_TABLE_PAGE_SIZE) || 200));
  function closePanel() {
    clearTimeout(P.t);
    if (P.el) P.el.remove();
    P.el = null; P.batch = null; P.data = null; P.lines = [];
    document.querySelectorAll("tr.upl-open, .ag-row.upl-open").forEach(tr => tr.classList.remove("upl-open"));
  }
  addEventListener("keydown", e => { if (e.key === "Escape" && P.el && !document.querySelector(".scrim")) { e.stopPropagation(); closePanel(); } }, true);
  addEventListener("hashchange", () => { if (P.el && !/^#all-uploads(\/|$)/.test(location.hash)) closePanel(); });
  async function openBatch(batch) {
    if (P.batch !== batch) { closePanel(); P.batch = batch; }
    if (!P.el) {
      P.el = h("aside", { class: "upl-side", role: "dialog", "aria-modal": "false", "aria-label": `${batch}, line by line` });
      document.body.append(P.el);
      fill(P.el, h("div", { class: "upl-side-head" }, h("h2", {}, `${batch} · line by line`), closeBtn()), h("p", { class: "upl-wait" }, "Loading…"));
    }
    document.querySelectorAll("tr.upl-r, .ag-row.upl-r").forEach(tr => tr.classList.toggle("upl-open", T.L && T.L.rows.some(r => r.batch === batch && tr.classList.contains("upl-r-" + r.id))));
    await loadPanel(true);
  }
  const closeBtn = () => h("button", { type: "button", class: "upl-x", "aria-label": "Close", title: "Close", onclick: closePanel, html: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg>' });
  // the batch read again: its first lines (as many as are shown already, or a page), or the next page under them
  async function loadPanel(fresh, more) {
    clearTimeout(P.t);
    const my = ++P.seq, batch = P.batch;
    const want = more ? LINES() : Math.max(LINES(), fresh ? 0 : P.lines.length);
    try {
      const d = await getJSON(`/api/uploads/${encodeURIComponent(batch)}?` + new URLSearchParams({ offset: String(more ? P.lines.length : 0), limit: String(want) }));
      if (my !== P.seq || P.batch !== batch || !P.el) return;
      P.data = d; P.lines = more ? P.lines.concat(d.lines) : d.lines;
      drawPanel();
      if (busy(d.status)) P.t = setTimeout(() => { if (P.el && !document.hidden) loadPanel(false); else if (P.el) P.t = setTimeout(() => loadPanel(false), PANEL_EVERY); }, PANEL_EVERY);
    } catch (e) {
      if (my !== P.seq || !P.el) return;
      if (!fresh && !more && P.data && busy(P.data.status)) { P.t = setTimeout(() => loadPanel(false), PANEL_EVERY); return; }   // a poll that failed: the panel kept, asked again
      fill(P.el, h("div", { class: "upl-side-head" }, h("h2", {}, `${batch} · line by line`), closeBtn()), h("p", { class: "upl-err", role: "alert" }, e.message || String(e)));
    }
  }
  const lineClass = st => st === "costed" || st === "already" ? "upl-pass" : st === "not_costed" || st === "left_out" ? "upl-fail" : "upl-quiet";
  function counts(d) {
    const c = d.counts || {};
    // part I: a batch whose lines were added: "9 of 9 lines · 7 added · 2 not added" (· N already in your Right cost)
    if (d.result) {
      return h("p", { class: "upl-count" }, h("b", {}, `${n0(c.done)} of ${n0(c.total ?? d.lines_count)} lines`),
        d.result.added || !d.result.already ? h("span", { class: "upl-pass" }, `${n0(d.result.added)} added`) : null,
        d.result.already ? h("span", { class: "upl-pass" }, `${n0(d.result.already)} already in your Right cost`) : null,
        h("span", { class: "upl-fail" + (d.result.not_added ? "" : " upl-zero") }, `${n0(d.result.not_added)} not added`));
    }
    if (d.object === "Right cost quotes" && d.lines_count) {
      return h("p", { class: "upl-count" }, h("b", {}, c.total !== null && c.total !== undefined ? `${n0(c.done)} of ${n0(c.total)} lines` : `${n0(c.done)} lines`),
        h("span", { class: "upl-pass" }, `${n0(c.costed)} costed`), h("span", { class: "upl-fail" }, `${n0(c.not_costed)} not costed`),
        h("span", { class: "upl-fail" }, `${n0(c.left_out)} left out`), c.already ? h("span", { class: "upl-pass" }, `${n0(c.already)} already kept`) : null);
    }
    return d.lines_total !== null && d.lines_total !== undefined ? h("p", { class: "upl-count" }, h("b", {}, `${n0(d.lines_total)} lines`),
      d.passed !== null && d.passed !== undefined ? h("span", { class: "upl-pass" }, `${n0(d.passed)} passed`) : null,
      d.failed !== null && d.failed !== undefined ? h("span", { class: "upl-fail" + (d.failed ? "" : " upl-zero") }, `${n0(d.failed)} failed`) : null) : null;
  }
  function drawPanel() {
    const d = P.data, c = d.counts || {};
    const total = c.total ?? d.lines_total, done = c.total !== null && c.total !== undefined ? c.done : d.lines_done;
    const said = d.status === "failed" ? h("p", { class: "upl-state upl-fail", role: "alert" }, "Validation Failed" + (d.error ? `: ${d.error}` : ""))
      : ["expired", "discarded"].includes(d.status) ? h("p", { class: "upl-state upl-quiet" }, d.status === "expired" ? `Expired: not imported in 30 days${d.held_until_shown ? ` (held until ${d.held_until_shown})` : ""}. Nothing was kept.` : "Discarded. Nothing was kept.")
      : d.imported_words ? h("p", { class: "upl-state upl-pass" }, d.imported_words + (d.imported_at_shown ? ` · ${d.imported_at_shown}` : ""))
      : d.no_import_words ? h("p", { class: "upl-state upl-fail" }, d.no_import_words)
      : d.status === "completed" && d.object === "Right cost quotes" && d.importable === 0 && !d.result ? h("p", { class: "upl-state upl-quiet" }, "Nothing to import.") : null;
    const bar = total ? h("div", { class: "upl-bar upl-bar-big", role: "progressbar", "aria-label": "Lines done", "aria-valuemin": "0", "aria-valuemax": String(total), "aria-valuenow": String(done || 0) }, h("i", { style: `width:${pctOf(done, total)}%` })) : null;
    const rows = P.lines.map(x => h("tr", { "data-n": String(x.n) }, h("td", { class: "n" }, String(x.n)), h("td", {}, x.fabric || ""),
      h("td", { class: "n" }, x.should === null || x.should === undefined ? "—" : fmt(x.should, 2)), h("td", { class: lineClass(x.status) }, plainReason(x.status_words)),
      h("td", { class: "upl-und", title: x.understood || "" }, x.understood || "—")));      // "Understood as" (GP, 15 Dec 2026: Q14)
    const left = (d.lines_count || 0) - P.lines.length;
    const table = P.lines.length ? h("div", { class: "upl-lines" }, h("table", { class: "upl-table" },
      h("thead", {}, h("tr", {}, h("th", { class: "n" }, "Line"), h("th", {}, "Fabric"), h("th", { class: "n" }, "Should-cost Rs/m"), h("th", {}, "Status"), h("th", { class: "upl-und" }, "Understood as"))), h("tbody", {}, rows)),
      left > 0 ? h("button", { type: "button", class: "btn line upl-more", onclick: () => loadPanel(false, true) }, `Show the next ${n0(Math.min(LINES(), left))}`) : null) : null;
    const may = can("do:upload");
    const dl = d.failed_rows_url ? h("button", { type: "button", class: "btn line upl-fdl", onclick: e => saveFailed(e.currentTarget, d) }, "Download the failed rows") : null;
    const foot = (d.can_import && may) || d.nothing_kept || (d.can_discard && may) || dl ? h("div", { class: "upl-foot" },
      d.can_import && may ? h("button", { type: "button", class: "btn fill upl-import", onclick: e => importBatch(e.currentTarget) }, d.import_words) : null,
      d.nothing_kept ? h("span", { class: "upl-quiet" }, d.nothing_kept) : null,
      d.can_discard && may ? h("button", { type: "button", class: "btn line upl-discard", onclick: e => discardBatch(e.currentTarget) }, "Discard") : null, dl) : null;
    const box = P.el.querySelector(".upl-lines"), top = box ? box.scrollTop : 0;
    fill(P.el, h("div", { class: "upl-side-head" }, h("h2", {}, `${d.batch} · line by line`), closeBtn()),
      h("p", { class: "upl-file" }, `${d.filename} · ${d.object}`), said, counts(d), bar, table, foot);
    const box2 = P.el.querySelector(".upl-lines"); if (box2 && top) box2.scrollTop = top;
  }
  const afterChange = () => { loadPanel(false); if (T.L && T.L.el.isConnected) T.L.refresh(); ringCheck(); };
  // the failed rows in the file's own layout with a Reason column (the same download as Bulk upload's pop-up)
  async function saveFailed(btn, d) {
    btn.disabled = true;
    try { await download(await api(d.failed_rows_url), `${d.batch} failed rows.xlsx`); }
    catch (e) { toast(e.message, false); }
    finally { btn.disabled = false; }
  }
  async function importBatch(btn) {
    btn.disabled = true;
    try {
      const r = await (await api(`/api/uploads/${encodeURIComponent(P.batch)}/import`, { method: "POST" })).json();
      toast(r.words || "Imported");
      if (RP.shell && RP.shell.listChanged) RP.shell.listChanged();          // Right cost shows the rows costed, as today
    } catch (e) { toast(e.message, false); btn.disabled = false; }
    afterChange();
  }
  async function discardBatch(btn) {
    const ok = typeof window.confirmBox === "function" ? await window.confirmBox(`Discard ${P.batch}?`, "The file is let go and nothing is kept. This cannot be undone.", "Discard", { danger: true }) : true;
    if (!ok) return;
    btn.disabled = true;
    try { await api(`/api/uploads/${encodeURIComponent(P.batch)}/discard`, { method: "POST" }); toast(`${P.batch} discarded`); }
    catch (e) { toast(e.message, false); btn.disabled = false; }
    afterChange();
  }

  window.RP_UPLOADS = { ring: ringCheck, open: openBatch, close: closePanel };
})();
