/* FE-Purchases-FabLibrary (the block split, GP, 7 Dec 2026): moved as is from web/library.js; its own note follows. */
/* The Fab library (GP's decision, 28 Nov 2026): the PLM fabric code list, every code with its construction, its Fab group
   and its purchases; and the admin upload of the list (read in the background, like purchase files). Loaded after
   purchases-shared.js and purchases-price-popup.js (it adds its pages to RP_PAGES and uses RP_PURCH's price popup) and
   before rightcost.js; it uses the
   shell's own helpers (h, fill, svg, ib, tipOn, n0, n2, toast, dayOf, state ...) when it runs, never while it loads.
   Pages: #fab-library (search, uploads) and #fab-library/<code> (one code). Drawn inside .rp-purch, with stage 2's look. */
"use strict";
(function () {
  const may = perm => typeof can !== "function" || can(perm);
  const known = async () => { if (typeof RPA !== "undefined") await RPA.ready; };
  const api = async (path, opts) => {
    const r = await fetch(path, opts);
    let body = null; try { body = await r.json(); } catch (e) { /* not JSON */ }
    if (!r.ok) throw new Error((body && body.detail) || r.statusText || "Request failed");
    return body;
  };
  const day = iso => iso ? RP.kit.day(iso) : "";
  // who uploaded a list: by name (Users and roles), the address in its hover; the address where there is no name (GP, 13 Dec 2026)
  const byWho = (who, name) => who ? [" by ", RP.kit.byWho(who, name)] : "";
  const byText = (who, name) => who ? " by " + (name || who) : "";          // in words only (an ⓘ's text): the name, else the address
  const fillP = (main, ...kids) => fill(main, h("div", { class: "rp-purch rp-lib" }, ...kids));
  const crumbs = window.RP_PUR.crumbs;          // the crumb: home › Purchases › the page (FE-Kit's one breadcrumb)
  const tile = (label, big, sub, cls) => h("div", { class: "stile" + (cls ? " " + cls : "") }, h("div", { class: "sl" }, label), h("div", { class: "sb" }, big), sub ? h("div", { class: "ss" }, sub) : null);
  const table = (heads, rows, numeric) => h("div", { class: "gridscroll sup pgt" }, h("table", { class: "grid", style: { width: "100%" } },
    h("thead", {}, h("tr", {}, heads.map((t, i) => h("th", { class: numeric.includes(i) ? "n" : "" }, t)))),
    h("tbody", {}, rows.map(cells => h("tr", {}, cells.map((c, i) => h("td", { class: numeric.includes(i) ? "n" : (c && c.wide ? "w" : "") }, c && c.wide ? c.el : c)))))));
  const wide = el => ({ wide: true, el });
  const needsDb = msg => /kept in the database/.test(msg || "");
  const codeLink = code => h("button", { type: "button", class: "code", onclick: () => { location.hash = "#fab-library/" + encodeURIComponent(code); } }, code);
  const popupOk = () => may("page:groups") || may("page:rightcost");
  const groupCell = g => {
    if (!g) return "";
    if (g.code) {
      const link = may("page:groups") ? h("button", { type: "button", class: "code", onclick: () => { location.hash = "#group/" + encodeURIComponent(g.code); } }, g.code) : h("span", {}, g.code);
      return tipOn(h("span", {}, link, g.how === "construction" ? h("span", { class: "muted" }, " (its construction; not bought under this code)") : null), g.name || "");
    }
    return h("span", { class: "muted" }, g.how === "none yet" ? "No group yet" : "Not grouped: " + String(g.why || "").replace(/^PLM specification /, ""));
  };
  // inline: in a table cell that wraps over two lines (the one table's), the words and the chart button flow as text
  const boughtCell = (code, b, inline) => !b ? h("span", { class: "muted" }, "Not bought") :
    h("span", { class: inline ? null : "fgcell" }, `${n0(b.lines)} ${b.lines === 1 ? "line" : "lines"}, ${n0(b.metres)} m` + (b.last_price !== null ? `; last Rs ${n2(b.last_price)} on ${day(b.last)}` : "")
      + (b.other_lines ? `; ${n0(b.other_lines)} other order ${b.other_lines === 1 ? "line" : "lines"} in no figure` : ""),
      popupOk() && (b.lines || b.other_lines) && window.RP_PURCH ? tipOn(h("button", { type: "button", class: "ib pib", style: inline ? { display: "inline-grid", verticalAlign: "middle" } : null, onclick: e => { e.stopPropagation(); RP_PURCH.openHistory(code); }, html: svg("chart") }), "Price over time for " + code) : null);

  // TOO BIG: what a file over the limit is told on the screen at once, before it is sent (as rules/fab_library.py too_big;
  // check_server.py runs this function and compares the two). A .zip is checked by the server as soon as it arrives.
  function tooBig(size, max, name) {
    return size > max ? `${name} is ${(size / 1048576).toFixed(1)} MB: larger than ${Math.floor(max / 1048576)} MB, the most read at once. Send it as a .zip (the full list is about 4 MB zipped), or split it into parts.` : null;
  }
  // END TOO BIG

  // ---------------------------------------------------------------- #fab-library: search, and the uploads
  // part F3 (GP, 4 Dec 2026): every code from the start, searched, filtered (bought or not) and sorted on the server a page
  // at a time. Part F3-C (GP, 7 Dec 2026, "One table: Right cost's"): on Right cost's table (RP.table, web/pages/
  // rightcost-table.js): its toolbar (like and exact search, "Showing X of Y", cards or list, saved views, sort, the
  // Filters panel with "Bought or not", ⋮ with Export as shown and the ticked rows), the tick column and the Columns panel.
  const lib = { data: null, error: null, table: null, open: null, detail: null, timer: null };
  const en = v => Number(v).toLocaleString("en-US", { maximumFractionDigits: 2 });
  // the words a ticked row's export gives: as the server's "as shown" file has them (rules/table_tool.py LIBRARY_COLS)
  const groupWords = g => !g ? null : g.code ? g.code : g.how === "none yet" ? "No group yet" : "Not grouped: " + String(g.why || "").replace(/^PLM specification /, "");
  const boughtWords = b => !b ? "Not bought" : `${en(b.lines)} ${b.lines === 1 ? "line" : "lines"}, ${Number(b.metres).toLocaleString("en-US", { maximumFractionDigits: 0 })} m`
    + (b.last_price !== null && b.last_price !== undefined ? `; last Rs ${Number(b.last_price).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })} on ${String(b.last).slice(0, 10)}` : "")          // as the server's file: the ISO day
    + (b.other_lines ? `; ${en(b.other_lines)} other order ${b.other_lines === 1 ? "line" : "lines"} in no figure` : "");
  const libTable = () => lib.table || (lib.table = RP.table({
    id: "fab-library", label: "Fab library", code: "code",
    key: r => r.code, title: r => r.code,
    toolLead: () => purchSwitch(),          // Fabric list · Fabric group at the toolbar's left (GP, 17 Dec 2026)
    open: r => { location.hash = "#fab-library/" + encodeURIComponent(r.code); },
    columns: [
      { id: "code", header: "Fabric code", width: 130, pin: true, sort: true, firstDir: "asc", cell: r => codeLink(r.code), value: r => r.code },
      { id: "construction", header: "Construction", width: 280, wrap: true, cell: r => r.construction || h("span", { class: "muted" }, "blank in the PLM"), value: r => r.construction || null },
      { id: "product", header: "Product", width: 150, cell: r => h("span", { class: "muted" }, r.product || ""), value: r => r.product || null },
      { id: "group", header: "Fab group", width: 220, wrap: true, cell: r => groupCell(r.group), value: r => groupWords(r.group) },
      { id: "bought", header: "Purchases", width: 340, wrap: true, sort: true, firstDir: "desc", cell: r => boughtCell(r.code, r.bought, true), value: r => boughtWords(r.bought) },
      { id: "lines", header: "Lines bought", width: 100, num: true, hidden: true, cell: r => r.bought ? n0(r.bought.lines) : "", value: r => r.bought ? r.bought.lines : null },
      { id: "bought_metres", header: "Metres bought", width: 110, num: true, hidden: true, cell: r => r.bought ? n0(r.bought.metres) : "", value: r => r.bought ? r.bought.metres : null },
      { id: "last_price", header: "Last price Rs/m", width: 110, num: true, hidden: true, cell: r => r.bought && r.bought.last_price !== null ? n2(r.bought.last_price) : "", value: r => r.bought ? r.bought.last_price : null },
      { id: "last", header: "Last bought", width: 110, hidden: true, cell: r => r.bought ? day(r.bought.last) : "", value: r => r.bought && r.bought.last ? String(r.bought.last).slice(0, 10) : null },
    ],
    source: RP.grid.server("/api/fab-library/search", { rows: "results" }),
    download: p => "/api/fab-library/download?" + p,
    exportShown: { url: "/api/lists/fab-library/download", method: "POST" },
    search: { placeholder: "A code, or words of its construction (twill 40s, 136 x 90)", label: "Search the Fab library",
      like: "Search: the code or its construction contains the words", exact: "Exact search: the fabric code is one of those typed", exactWord: "Exact code" },
    sort: { field: "bought", dir: "desc" },
    // GP, 1 Dec 2026: the purchase codes the library lacks, or holds without a construction field the costing needs, for GP to
    // complete (each such code is left un-costed until the library gives it); in the ⋮ since 17 Dec 2026 (no card of its own)
    more: () => [{ label: "Download purchase codes to complete (Excel)", run: () => { const a = h("a", { href: "/api/purchases/plm-missing", download: "" }); document.body.append(a); a.click(); a.remove(); } }],
    filters: [{ id: "bought", label: "Bought or not", values: () => [["yes", "Bought", null], ["no", "Not bought", null]] }],
    views: [{ name: "Default", filters: {} }, { name: "Bought", filters: { bought: ["yes"] } }, { name: "Not bought", filters: { bought: ["no"] } }],
    // the card (cards, a phone's Detailed) and a phone's compact row (the code, the first three figures, the first line):
    // short figures, the purchases' sentence (with its price chart) on the line under them
    card: r => { const b = r.bought, g = r.group || {};
      return { code: r.code, side: r.product || null, desc: r.construction || "Construction blank in the PLM", icon: "fabric",
        figs: [["Fab group", g.code ? groupCell(g) : g.how === "none yet" ? "No group yet" : "Not grouped"], ["Lines bought", b ? n0(b.lines) : "None"],
          ["Metres", b ? n0(b.metres) : ""], ["Last Rs/m", b && b.last_price !== null ? n2(b.last_price) : ""]],
        lines: [boughtCell(r.code, b, true)] }; },
    empty: () => "No code in the library yet.",
  }));
  async function enterLibrary(p) {
    clearTimeout(lib.timer);
    await known(); if (!may("page:fab_library")) return;
    if (p && p.arg) return enterCode(p);
    const first = !lib.data;
    try { lib.data = await api("/api/fab-library"); lib.error = null; } catch (e) { lib.error = e.message; }
    if (!(state.page && state.page.id === "fab-library" && !state.page.arg)) return;
    const busy = (lib.data && lib.data.uploads || []).some(u => u.status === "queued" || u.status === "working" || (u.status === "done" && !(u.summary || {}).regroup));
    if (lib.open && lib.data) {
      const u = lib.data.uploads.find(x => x.id === lib.open);
      if (u && (!lib.detail || lib.detail.id !== u.id || lib.detail.status !== u.status || busy)) { try { lib.detail = await api("/api/fab-library/uploads/" + u.id); } catch (e) { lib.detail = null; } }
    }
    if (busy) lib.timer = setTimeout(() => { if (state.page && state.page.id === "fab-library" && !state.page.arg) enterLibrary({ poll: true }); }, 2000);
    if (lib.data && lib.data.available && (first || !p || !p.poll || (lib.wasBusy && !busy))) libTable().reload();
    lib.wasBusy = busy;
    render();
  }
  const mb = b => b === null || b === undefined ? "" : b < 1048576 ? `${n0(Math.ceil(b / 1024))} KB` : `${(b / 1048576).toFixed(1)} MB`;
  const STATUS_WORDS = { queued: "Waiting to be read", working: "Being read", done: "Read", failed: "Failed" };
  function renderLibrary(main) {
    tip.hidden = true;
    $("#selbar").hidden = true;
    if (state.page.arg) return renderCode(main);
    // the one line under the title; the rest of the page's words behind its ⓘ (look v2, 10 Dec 2026)
    const top = crumbs("Fabric list"), title = window.RP_PUR.head("Purchases",          // Purchases › Fabric › Fabric list (Dec 11 J4)
      "Every PLM fabric code: what the cloth is made of and what was bought of it.",
      "Every fabric code of the PLM, with what the cloth is made of and what was bought of it.",
      "The PLM fabric code list: every code with its construction, its Fab group and its purchases. Once a list is uploaded, the purchase history takes each code's PLM specification from here (in place of the list that came with RightPrice), and a code whose specification a later list corrects is moved to its Fab group and costed again at once.");
    if (lib.error) return fillP(main, top, title, h("p", { class: needsDb(lib.error) ? "note" : "err" }, lib.error));
    if (!lib.data) return fillP(main, top, title, h("div", { class: "empty" }, "Loading…"));
    const d = lib.data;
    if (!d.available) return fillP(main, top, title, h("p", { class: "note" }, d.why));
    const latest = d.uploads.find(u => u.id === d.latest);
    // the space rule (GP, 17 Dec 2026, "Right cost is the model for space"): the key figures one slim strip (FE-Kit), the table
    // straight under it with no card round it, the purchase codes to complete in the table's ⋮
    // on a wide screen the strip sits in the head row beside the tabs (FE-Kit's .kpistrip.inhead), so the table starts high
    const strip = RP.kit.kpiStrip(tile("Codes in the library", n0(d.codes), latest ? `from ${latest.filename}` : (d.uploads || []).some(u => u.status === "working") ? "written so far: the first list is being read" : "no list uploaded yet"),
      tile("Latest list", latest ? `#${latest.id}` : "None", latest ? [day(latest.uploaded_at), byWho(latest.uploaded_by, latest.uploaded_by_name)] : ""),
      tile("Specifications come from", d.latest ? "The Fab library" : "No list yet", d.source));
    const headEl = Array.isArray(title) ? title[0] : title, inHead = innerWidth >= 1200 && !!(headEl && headEl.classList && headEl.classList.contains("tabsrow"));
    if (inHead) { strip.classList.add("inhead"); headEl.append(strip); }
    fillP(main, top, title,
      inHead ? null : strip,
      h("div", { class: "libfound" }, window.RP_PUR.ticks(libTable())),
      may("do:upload_fab_library") ? uploadBox(d) : h("p", { class: "note" }, `Your role${typeof RPA !== "undefined" && RPA.me && RPA.me.role ? " (" + RPA.me.role + ")" : ""} may look at the library but not upload a list: that is an admin action.`),
      h("section", { class: "sec" }, h("h2", {}, "Uploads"),
        d.uploads.length ? h("div", { class: "gridscroll sup pgt libups" }, h("table", { class: "grid", style: { width: "100%" } }, h("thead", {}, h("tr", {}, ["Upload", "File", "Where it stands", "What was read"].map(t => h("th", {}, t)))), h("tbody", {}, d.uploads.map(uploadRow))))
          : h("p", { class: "muted" }, "No list uploaded yet."),
        lib.open && lib.detail && lib.detail.id === lib.open ? uploadDetail(lib.detail) : null));
  }
  function uploadBox(d) {
    // one file box for as long as the page is open: the page is drawn again when a file is chosen, and a new box would lose it
    const fresh = !lib.input;
    const input = lib.input || (lib.input = h("input", { type: "file", accept: ".csv,.zip,.xlsx", "aria-label": "PLM fabric code list" }));
    const big = () => input.files.length ? tooBig(input.files[0].size, d.max_bytes, input.files[0].name) : null;
    if (fresh) input.addEventListener("change", () => { lib.uploadError = big(); render(); });
    const send = async () => {
      if (!input.files.length) return toast("Choose the PLM fabric code list first", false);
      lib.uploadError = big();
      if (lib.uploadError) return render();
      const fd = new FormData(); fd.append("file", input.files[0]);
      try { const r = await api("/api/fab-library/upload", { method: "POST", body: fd }); lib.open = r.id; lib.detail = null; input.value = ""; toast("Uploaded: it is read in the background"); enterLibrary({}); }
      catch (e) { lib.uploadError = e.message; render(); }
    };
    // what the file must be: behind the ⓘ beside the section's heading (look v2, 10 Dec 2026)
    return h("section", { class: "sec" }, window.RP_PUR.secHead("h2", "Upload the PLM fabric code list", `A .csv with the 26 columns of the PLM fabric list (article_code to article_cust_weftcount), a .zip holding that one .csv, or an .xlsx with the same columns. Up to ${Math.floor(d.max_bytes / 1048576)} MB for the list itself (a .zip's list counts unzipped). Codes with a blank EPI, PPI, width or count are kept with the blanks.`),
      h("div", { class: "uprow" }, input, h("button", { type: "button", class: "btn fill", onclick: send }, "Upload")),
      lib.uploadError ? h("p", { class: "err", role: "alert" }, lib.uploadError) : null);
  }
  const kept = u => [u.rows_total !== null ? `${n0(u.rows_total)} ${u.rows_total === 1 ? "row" : "rows"}` : null, u.codes_total !== null ? `${n0(u.codes_total)} ${u.codes_total === 1 ? "code" : "codes"}` : null,
    u.codes_new !== null ? `${n0(u.codes_new)} new, ${n0(u.codes_changed || 0)} corrected, ${n0(u.codes_same || 0)} the same` : null,
    u.codes_older ? `${n0(u.codes_older)} not used: a later list has them` : null, u.codes_kept ? `${n0(u.codes_kept)} from earlier lists not in this one, kept as they were` : null,
    u.rows_repeated ? `${n0(u.rows_repeated)} rows repeat a code (the first is used)` : null, u.rows_no_code ? `${n0(u.rows_no_code)} rows without a code, left out` : null].filter(Boolean).join(" · ");
  function uploadRow(u) {
    const rg = (u.summary || {}).regroup;
    return h("tr", { class: lib.open === u.id ? "picked" : null },
      h("td", {}, h("button", { type: "button", class: "code", onclick: async () => { lib.open = lib.open === u.id ? null : u.id; lib.detail = null; if (lib.open) { try { lib.detail = await api("/api/fab-library/uploads/" + u.id); } catch (e) { toast(e.message, false); } } render(); } }, `#${u.id}`)),
      h("td", { class: "w" }, u.filename, h("div", { class: "muted" }, day(u.uploaded_at), byWho(u.uploaded_by, u.uploaded_by_name), ` · ${mb(u.file_bytes)}` + (u.content_bytes && u.content_bytes !== u.file_bytes ? ` (${mb(u.content_bytes)} unzipped)` : ""))),
      // read, but the purchase history not yet grouped and costed again on it: not "Read" until that is done too
      u.status === "done" && !rg ? h("td", { class: "w" }, h("span", { class: "upst working" }, "Read; grouping again"), h("div", { class: "muted" }, "The purchase history is being grouped and costed again on this list…"))
        : h("td", { class: "w" }, h("span", { class: "upst " + u.status }, STATUS_WORDS[u.status] || u.status), u.step ? h("div", { class: "muted" }, u.step) : null, u.error ? h("div", { class: "err" }, u.error) : null),
      h("td", { class: "w" }, kept(u), rg ? h("div", { class: "muted" }, regroupWords(rg)) : null));
  }
  const regroupWords = rg => !rg.fabrics ? "When this list was read no purchase was held yet: the purchase files read since were grouped on it as they came." :
    `Purchase history grouped again on it: ${n0(rg.fabrics)} fabric codes (${n0(rg.with_spec)} with a specification in the library); ${n0(rg.grouped_now)} put in a Fab group, ${n0(rg.moved)} moved, ${n0(rg.respecified)} with a corrected specification, ${n0(rg.groups_new)} new groups; ${n0(rg.costed_again)} costed again.`;
  function uploadDetail(u) {
    const s = u.summary || {}, rg = s.regroup;
    return h("div", { class: "updetail" }, h("h3", {}, `Upload #${u.id}: ${u.filename}`),
      u.status === "done" ? h("p", {}, `${n0(u.codes_total)} codes in ${n0(u.rows_total)} rows: ${n0(u.codes_new)} new to the library, ${n0(u.codes_changed)} with a specification corrected (this list's is used now), ${n0(u.codes_same)} the same` +
        (u.codes_older ? `, ${n0(u.codes_older)} not used because a later list has them` : "") + `. ${n0(u.codes_kept || 0)} codes of earlier lists are not in this one: they keep the specification they had.`) : null,
      u.status === "done" ? h("p", { class: "muted" }, `Kept with blanks, as the PLM has them: ${n0(u.no_epi_ppi)} codes without EPI or PPI, ${n0(u.no_width)} without a finished width, ${n0(u.no_counts)} without a warp or weft count. Such a code is not put in a Fab group (nothing is guessed).`) : null,
      rg ? h("p", {}, regroupWords(rg)) : u.status === "done" ? h("p", { class: "note" }, "The purchase history is being grouped and costed again on this list…") : null,
      (s.columns_ignored || []).length ? h("p", { class: "muted" }, `Columns not read: ${s.columns_ignored.join(", ")}.`) : null,
      s.seconds ? h("p", { class: "muted" }, `Read and written in ${n0(s.seconds.read_and_write)} s; the purchase history grouped and costed again in ${n0(s.seconds.regroup_and_cost)} s.`) : null,
      (u.changes || []).length ? [h("h3", {}, "Specifications this list corrected"), table(["Fabric code", "What changed"], u.changes.map(x => [codeLink(x.code), wide(h("span", {}, x.what))]), []),
        u.changes.length < (u.codes_changed || 0) ? h("p", { class: "muted" }, `The first ${u.changes.length} are shown.`) : null] : null);
  }

  // ---------------------------------------------------------------- #fab-library/<code>: one code
  const one = { code: null, data: null, error: null };
  async function enterCode(p) {
    const code = p.arg;
    if (one.code === code && one.data) return;
    Object.assign(one, { code, data: null, error: null });
    try { one.data = await api("/api/fab-library/code/" + encodeURIComponent(code)); } catch (e) { one.error = e.message; }
    if (state.page && state.page.id === "fab-library" && state.page.arg === code) render();
  }
  function renderCode(main) {
    const top = crumbs(["Fabric list", "#fab-library"], one.code || state.page.arg);
    if (one.error) return fillP(main, top, purchTabs(), h("div", { class: "empty" }, one.error));
    const d = one.data;
    if (!d || d.code.toLowerCase() !== String(state.page.arg).toLowerCase()) return fillP(main, top, purchTabs(), h("div", { class: "empty" }, "Loading…"));
    document.title = d.code + " - RightPrice";
    const g = d.group, b = d.bought, up = x => x ? `upload #${x.id} (${x.filename}), ${day(x.at)}${byText(x.by, x.by_name)}` : "";
    // the look of 13 Dec 2026: the title first (what the code is behind its ⓘ), its construction the one line under it; the
    // actions in the header as Web Awesome buttons; one key figure and one short line a tile, the rest behind its ⓘ
    const { waBtn, waIcon, keyTile, info } = window.RP_PUR;
    const stale = !d.in_latest ? `last in ${up(d.last_in)}; it keeps that specification` : null;
    fillP(main, top,
      h("div", { class: "dhead" }, h("div", {}, h("div", { class: "headrow" }, h("h1", {}, d.code), info("Fabric list · PLM fabric code" + (d.product ? " · " + d.product : "") + ".", "About " + d.code)),
        h("div", { class: "gname lead1" }, d.construction || "Its construction is blank in the PLM"),
        h("div", { class: "small printonly" }, "Fabric list · PLM fabric code" + (d.product ? " · " + d.product : ""))),          // on paper, what is behind the ⓘ
        h("div", { class: "dicons noprint" }, b && (b.lines || b.other_lines) && popupOk() && window.RP_PURCH ? waBtn("Price over time", () => RP_PURCH.openHistory(d.code), { icon: "chart" }) : null,
          g.code && may("page:groups") ? waBtn(`Open Fab group ${g.code}`, () => { location.hash = "#group/" + encodeURIComponent(g.code); }, { appearance: "accent", variant: "brand" }) : null,
          waIcon("pdf", "Print this page", () => print()))),
      purchTabs(),
      h("div", { class: "stiles" },
        keyTile("Fab group", g.code || (g.how === "none yet" ? "None yet" : "Not grouped"), g.code ? (g.how === "construction" ? "its construction's group" : g.name) : g.why, g.code ? "" : "amber",
          g.code && g.how === "construction" ? "Its construction is this group's; not bought under this code." : null),
        keyTile("Purchases", b ? `${n0(b.lines)} ${b.lines === 1 ? "line" : "lines"}` : "Not bought", b ? `${n0(b.metres)} m on ${n0(b.orders)} ${b.orders === 1 ? "order" : "orders"}` : "none in the purchase history", "",
          b ? `${n0(b.metres)} m on ${n0(b.orders)} ${b.orders === 1 ? "order" : "orders"}` + (b.last ? `; last Rs ${n2(b.last_price)} on ${day(b.last)}` : "")
            + (b.other_lines ? `; ${n0(b.other_lines)} other order ${b.other_lines === 1 ? "line" : "lines"} (sample, yardage, deleted ...) in no figure` : "") + "." : "No purchase of this code is in the purchase history."),
        keyTile("Specification from", d.spec_from ? `Upload #${d.spec_from.id}` : "", d.spec_from ? [day(d.spec_from.at), byWho(d.spec_from.by, d.spec_from.by_name)] : ""),
        keyTile("In the latest list", d.in_latest ? "Yes" : "No", d.in_latest ? `upload #${d.latest}` : "it keeps an older specification", d.in_latest ? "" : "amber", stale ? stale[0].toUpperCase() + stale.slice(1) + "." : null)),
      h("section", { class: "sec" }, window.RP_PUR.secHead("h2", "Its PLM specification", `As the PLM fabric code list gives it (${up(d.spec_from)}); first in ${up(d.first_in)}. A blank stays blank: a code without EPI, PPI, width or counts is not put in a Fab group.`),
        h("dl", { class: "kv gfields" }, d.values.map(v => [h("dt", {}, v.label), h("dd", {}, v.zero_blank ? h("span", { class: "muted" }, `blank (${v.value} in the PLM)`) : String(v.value).trim() ? v.value : h("span", { class: "muted" }, "blank"))]))),
      d.changes.length ? h("section", { class: "sec" }, h("h2", {}, "Corrected by later lists"), h("ul", { class: "mon" }, d.changes.map(x => h("li", {}, `Upload #${x.upload} (${x.filename}) on ${day(x.at)}`, byWho(x.by, x.by_name), `: ${x.what}.`)))) : null,
      d.same_construction.codes > 1 ? h("section", { class: "sec" }, h("h2", {}, "The same construction in the library"),
        h("p", {}, `${n0(d.same_construction.codes)} codes of the library have the same eight fields (any width): `, d.same_construction.first.filter(c => c !== d.code).slice(0, 12).flatMap((c, i) => [i ? ", " : "", codeLink(c)]), d.same_construction.codes > 13 ? " …" : "", ".")) : null);
  }

  // ---------------------------------------------------------------- what the shell sees
  window.RP_PAGES = Object.assign(window.RP_PAGES || {}, {
    "fab-library": { enter: enterLibrary, render: renderLibrary, title: p => p.arg || "Fabric list · Purchases", rail: "purchases" },
  });
})();
