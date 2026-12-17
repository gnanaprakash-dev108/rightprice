/* Right cost > Quote uploads (part F2, GP's decisions of 3 Dec 2026): every quote sheet kept, with its mill, its terms (freight
   included or not, GST included or not), who uploaded it and when, and its rows now; its file as uploaded, the RightPrice
   template, and the rows with the mill's own columns, to download. Uploads stay in the database until an admin clears them:
   Clear removes their rows for good (the Negotiation desk keeps its rows). Replaces New cost > Bulk upload. */
(function () {
  "use strict";
  const { h, fmt, day, getJSON, postJSON, toast, pageHead, can, api } = RP.kit;

  // GP, 7 Dec 2026 (every list page on Right cost's table): the uploads, the rate cards and the layouts kept, each in
  // Right cost's table (RP.table with the rows held in the browser, web/pages/rightcost-table.js): the WFX toolbar (like
  // and exact search, "Showing X of Y records", card and list views, saved views, the sort, the Filters drawer, ⋮ with
  // Export as shown: POST /api/lists/uploads/download), the tick boxes, the Columns panel at the right edge, a phone's
  // rows. Each list is made once and reads its rows from the page's latest answer (D); its buttons act through the page's
  // latest drawing (P). GP's answers (7 Dec 2026): each list starts newest first (the sort named in the toolbar), its
  // cards at least 300 px wide (cfg.cardMin, and uploads.css), a file's name shown whole.
  let D = { uploads: [], rate_cards: [], mappings: [] };
  const P = {}, T = {};
  const save = async (path, name) => {
    try { const r = await api(path); const url = URL.createObjectURL(await r.blob()), a = h("a", { href: url, download: name }); document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(url), 2000); }
    catch (e) { toast(e.message, false); }
  };
  const clear = async (body, what) => {
    if (!(await confirmBox(`Clear ${what}?`, `Its rows go for good from Right cost (the Negotiation desk keeps its rows, with the figures last seen). This cannot be undone.`, "Clear for good", { danger: true }))) return;
    try { const r = await (await postJSON("/api/calculator/clear", body)).json(); toast(`Cleared ${fmt(r.uploads, 0)} ${r.uploads === 1 ? "upload" : "uploads"}, ${fmt(r.rows, 0)} rows`); P.ctx.reload(); if (RP.shell) RP.shell.listChanged(); }
    catch (e) { toast(e.message, false); }
  };
  const when = at => RP.kit.when(at);
  // who uploaded, saved or changed it: by name (Users and roles), the address in its hover; the address where there is no
  // name; "someone" when this viewer may not see who (GP, 13 Dec 2026: names, not e-mails)
  const who = (by, name) => by ? RP.kit.byWho(by, name) : "someone";
  const whoText = (by, name) => name || by || "someone";
  const exp = name => ({ url: "/api/lists/uploads/download", method: "POST", name });          // RP.table POSTs it; the method named for check_server's reading of the calls
  const search = (placeholder, label, what) => ({ placeholder, label, like: "Search: contains the words", exact: `Exact search: the ${what} is one of those typed`, exactWord: `Exact ${what}` });
  const sorted_ = key => L => [...new Set(L.all.map(key).filter(Boolean))].sort().map(x => [x, plainUpload(x)]);          // shown as Stage 4 words (the value kept)
  const uplActs = u => h("div", { class: "upl-acts" }, u.has_file ? h("button", { type: "button", class: "btn small", onclick: () => save(`/api/calculator/uploads/${u.id}/file`, u.filename || "upload.xlsx") }, "Download the file") : null,
    can("do:clear_uploads") ? h("button", { type: "button", class: "btn small danger", onclick: () => clear({ upload_id: u.id }, u.filename || u.label) }, "Clear") : null);
  const uplCard = u => h("div", { class: "upl" },
    h("div", { class: "upl-top" }, h("b", {}, u.filename || plainUpload(u.label)), h("span", { class: "muted" }, ` ${plainUpload(u.kind)}`)),
    h("div", { class: "muted" }, [u.mill ? "Mill: " + u.mill : null, u.plant ? "Plant: " + u.plant : null, `${fmt(u.rows_now, 0)} ${u.rows_now === 1 ? "line" : "lines"} added` + (u.rows_total ? ` (of ${fmt(u.rows_total, 0)} in the file)` : ""),
      "by "].filter(Boolean).join(" · "), who(u.uploaded_by, u.uploaded_by_name), `, ${when(u.uploaded_at)}`),
    h("div", { class: "upl-terms" }, u.terms_words), uplActs(u));
  const uploadsTable = () => T.uploads || (T.uploads = RP.table({ id: "uploads", label: "Uploads", code: "file", exactWhole: true, key: u => u.id, title: u => u.filename || u.label,
    local: { rows: () => D.uploads }, exportShown: exp("Uploads"), cardMin: 300, sort: { field: "uploaded_at", dir: "desc" },
    search: search("Search a file, mill or person", "Search the uploads", "file"),
    filters: [{ id: "mill", label: "Mill", options: sorted_(u => u.mill) }, { id: "kind", label: "Kind", options: sorted_(u => u.kind) }],
    columns: [
      { id: "file", header: "File", pin: true, width: 220, value: u => u.filename || u.label, cell: u => h("b", {}, u.filename || plainUpload(u.label)) },
      { id: "kind", header: "Kind", width: 130, cell: u => plainUpload(u.kind) }, { id: "mill", header: "Mill", width: 160 }, { id: "plant", header: "Plant", width: 110 },
      { id: "rows_now", header: "Lines added", num: true, width: 90, cell: u => fmt(u.rows_now, 0) },
      { id: "rows_total", header: "Rows in the file", num: true, width: 110, cell: u => u.rows_total ? fmt(u.rows_total, 0) : "" },
      { id: "terms_words", header: "Terms", width: 320, wrap: true, tdClass: "upl-terms" },
      { id: "uploaded_by", header: "Uploaded by", width: 130, value: u => whoText(u.uploaded_by, u.uploaded_by_name), cell: u => who(u.uploaded_by, u.uploaded_by_name) },
      { id: "uploaded_at", header: "Uploaded", width: 140, value: u => String(u.uploaded_at || "") || null, cell: u => when(u.uploaded_at) },
      { id: "acts", header: "Actions", width: 240, sort: false, export: false, cell: uplActs }],
    // the page's buttons in the table's toolbar (GP, 17 Dec 2026, "Right cost is the model for space"): Bulk upload beside the
    // search, the downloads and Clear all in the ⋮
    toolChips: () => P.bulk ? P.bulk() : null,
    more: () => P.more ? P.more() : [],
    card: uplCard, empty: () => "No upload yet." }));
  const cardsTable = () => T.cards || (T.cards = RP.table({ id: "rate-cards", label: "Mills' sheet terms read", code: "mill", exactWhole: true, key: c => c.id, title: c => c.mill,
    local: { rows: () => D.rate_cards || [] }, exportShown: exp("Mills' sheet terms read"), cardMin: 300, sort: { field: "at", dir: "desc" },
    search: search("Search a mill", "Search the rate cards", "mill"),
    filters: [{ id: "mill", label: "Mill", options: sorted_(c => c.mill) }],
    columns: [{ id: "mill", header: "Mill", pin: true, width: 180, cell: c => h("b", {}, c.mill) }, { id: "upload", header: "From", width: 200, value: c => c.upload || "an upload" },
      { id: "words", header: "Rate card", width: 360, wrap: true, value: c => c.words || "no rate worked out" },
      { id: "rows_used", header: "Rows used", num: true, width: 90, cell: c => fmt(c.rows_used, 0) }, { id: "rows_off", header: "Rows off the card", num: true, width: 110, value: c => c.rows_off || 0, cell: c => fmt(c.rows_off || 0, 0) },
      { id: "at", header: "Worked out", width: 120, value: c => String(c.at || "") || null, cell: c => day(c.at) }],
    card: c => h("div", { class: "upl" }, h("div", { class: "upl-top" }, h("b", {}, c.mill), h("span", { class: "muted" }, ` · ${c.upload || "an upload"}`)),
      h("div", {}, c.words || "no rate worked out"), h("div", { class: "muted" }, `${fmt(c.rows_used, 0)} rows` + (c.rows_off ? `, ${fmt(c.rows_off, 0)} off the card or not adding up` : ", all adding up") + ` · ${day(c.at)}`)),
    empty: () => "No rate card yet." }));
  const mapWords = m => Object.entries(m.mapping).map(([f, v]) => `${f}: ${typeof v === "object" ? "every row " + v.value : v}`).join(" · ");
  const layoutsTable = () => T.layouts || (T.layouts = RP.table({ id: "layouts", label: "Layouts kept", code: "name", exactWhole: true, key: m => m.mill_key || m.name || m.mill, title: m => m.name || m.mill,
    local: { rows: () => D.mappings || [] }, exportShown: exp("Layouts kept"), cardMin: 300, sort: { field: "saved_at", dir: "desc" },
    search: search("Search a layout or mill", "Search the layouts", "layout"),
    filters: [{ id: "mill", label: "Mill", options: sorted_(m => m.mill) }],
    columns: [{ id: "name", header: "Layout", pin: true, width: 200, value: m => m.name || m.mill, cell: m => h("b", {}, m.name || m.mill) },
      { id: "mill", header: "Mill", width: 160 }, { id: "whose", header: "Kept for", width: 150, value: m => m.whose === "uploader" ? `${m.mill}'s own` : `the mill` },
      { id: "mapping", header: "Columns read", width: 420, wrap: true, value: mapWords },
      { id: "saved_by", header: "Saved by", width: 130, value: m => whoText(m.saved_by, m.saved_by_name), cell: m => who(m.saved_by, m.saved_by_name) }, { id: "saved_at", header: "Saved", width: 120, value: m => String(m.saved_at || "") || null, cell: m => day(m.saved_at) }],
    card: m => h("div", { class: "upl" }, h("div", { class: "upl-top" }, h("b", {}, m.name || m.mill), h("span", { class: "muted" }, m.whose === "uploader" ? ` · ${m.mill}'s own` : ` · for ${m.mill}`)),
      h("div", { class: "muted" }, mapWords(m)), h("div", { class: "muted" }, "by ", who(m.saved_by, m.saved_by_name), `, ${day(m.saved_at)}`)),
    empty: () => "No layout kept yet." }));

  RP.page("uploads", { title: "Quote uploads", section: "Right cost", tab: false }, async (arg, ctx) => {
    // 14 Dec 2026 (the flaky Uploads check): the admin's settings are read with the uploads, before any list is drawn. Read
    // after, the lists sat outside the page while it waited, and AG Grid arriving then left them grey outlines for good.
    const stAsk = can("do:calculator_settings") ? getJSON("/api/calculator/settings").catch(() => null) : null;
    let d;
    try { d = await getJSON("/api/calculator"); }
    catch (e) { return [...pageHead("Quote uploads", "The quote sheets kept for Right cost."), h("div", { class: "notice" }, e.message)]; }
    if (d.feature && !d.feature.shown) {          // one line on the page, the rest behind the ⓘ (CLAUDE.md rule 5)
      ctx.info("The quote sheets kept for Right cost.", "Quote uploads, the Negotiation desk and What-if are shown to admins first. Bring in quotes from New cost › Bulk upload as before.");
      return [h("div", { class: "notice info" }, "Shown to admins first."), h("p", {}, h("a", { href: "#rightcost" }, "← Right cost"))];
    }
    const stRead = stAsk ? await stAsk : null;
    P.ctx = ctx; D = d;
    for (const L of Object.values(T)) if (L.loaded) L.refresh();          // the page drawn again (a Clear): each list's rows read again in place
    const bulk = () => can("do:upload") && typeof calcUpload === "function" ? h("button", { type: "button", class: "btn fill upl-bulk", onclick: () => calcUpload() }, "Bulk upload") : null;
    const template = () => save("/api/calculator/template", "RightPrice_quote_template.xlsx");
    const fabricList = async () => { try { const r = await postJSON("/api/list/download", {}); const url = URL.createObjectURL(await r.blob()), a = h("a", { href: url, download: "RightPrice_fabric_list.xlsx" }); document.body.append(a); a.click(); a.remove(); } catch (e) { toast(e.message, false); } };
    P.bulk = bulk;
    P.more = () => [{ label: "Download the template", run: template }, { label: "Download the rows as uploaded", run: fabricList },
      can("do:clear_uploads") && D.uploads.length ? { label: `Clear all ${D.uploads.length} uploads…`, run: () => clear({ all: true }, `all ${D.uploads.length} uploads`) } : null];
    // no upload yet (no table, so no toolbar): the buttons on the title row
    if (!d.uploads.length) ctx.headActs(bulk(), h("button", { type: "button", class: "btn", onclick: template }, "Download the template"),
      h("button", { type: "button", class: "btn", onclick: fabricList }, "Download the rows as uploaded"));
    else ctx.headActs();
    const list = d.uploads.length ? h("div", { class: "upl-kept" }, uploadsTable().node())
      : RP.kit.emptyState({ icon: "inbox", title: "No upload yet", line: "Upload a mill's quote sheet from Right cost: it is checked first, then kept here until an admin clears it." });
    // each mill's rate card, worked back from its own sheets (GP, 3 Dec 2026): a later sheet is set against it
    const cards = (d.rate_cards || []).length ? h("div", { class: "card" }, RP.kit.cardHead("Mills' sheet terms read", "Worked back from each mill's own price sheet: its base price at the standard construction, and what it adds for an extra end and an extra pick. A later sheet is checked against these."),
      cardsTable().node()) : null;
    // the column-mapping templates: a mill's (or an uploader's) layout, used again without asking
    const tpls = (d.mappings || []).length ? h("div", { class: "card" }, RP.kit.cardHead("Layouts kept (templates)", "A sheet in another layout is read through its columns as chosen once: kept for the mill (or for the person who uploaded it, where no mill was named), and used again without asking."),
      layoutsTable().node()) : null;
    // the Calculator's settings: an admin's (the price basis, the C2FO %, who sees the new pages)
    let settingsCard = null;
    if (can("do:calculator_settings")) {
      const st = stRead;
      if (st) {
        const val = k => st.settings.find(x => x.name === k).value;
        const basis = h("select", { "aria-label": "Price basis" }, st.choices.calc_price_basis.map(([k, w]) => h("option", { value: k }, w)));
        basis.value = val("calc_price_basis");
        const pct = h("input", { type: "number", min: "0", max: "10", step: "0.01", inputmode: "decimal", value: String(val("calc_c2fo_pct")), "aria-label": "C2FO %" });
        const shown = h("select", { "aria-label": "Who sees the new pages" }, st.choices.calc_feature.map(([k, w]) => h("option", { value: k }, w)));
        shown.value = val("calc_feature");
        const band = h("select", { "aria-label": "Index clause outside its band" }, (st.choices.calc_index_band || []).map(([k, w]) => h("option", { value: k }, w)));
        band.value = val("calc_index_band");
        const go = h("button", { type: "button", class: "btn fill", onclick: async () => {
          go.disabled = true;
          try { await (await postJSON("/api/calculator/settings", { values: { calc_price_basis: basis.value, calc_c2fo_pct: pct.value, calc_feature: shown.value, calc_index_band: band.value } })).json(); toast("Settings saved: every gap is on the new basis"); ctx.reload(); if (RP.shell) RP.shell.listChanged(); }
          catch (e) { toast(e.message, false); go.disabled = false; }
        } }, "Save the settings");
        const last = st.log.length ? h("p", { class: "muted" }, `Last changed: ${st.log[0].name} to ${st.log[0].new} by `, who(st.log[0].by, st.log[0].by_name), `, ${day(st.log[0].at)}`) : null;
        settingsCard = h("div", { class: "card" }, RP.kit.cardHead("Settings (an admin's)", st.basis.line),
          h("div", { class: "upl-set" }, h("label", { class: "calc-f" }, h("span", { class: "cl" }, "Price basis"), basis),
            h("label", { class: "calc-f" }, h("span", { class: "cl" }, "C2FO % (the mill's payment terms)"), pct),
            h("label", { class: "calc-f" }, h("span", { class: "cl" }, "Who sees the Negotiation desk, What-if, Quote uploads and Plan purchases"), shown),
            h("label", { class: "calc-f" }, h("span", { class: "cl" }, "An index-linked price clause, outside its band (What-if step 5)"), band), go, last));
      }
    }
    // look v2 (10 Dec 2026): one line under the title, the rest behind the ⓘ beside it
    ctx.info("Every quote sheet kept for Right cost, with the terms its prices were written on. They stay until an admin clears them.",
      "Quotes are put on one footing before they are compared: delivered (freight included) and before GST. A sheet with other terms says so when it is uploaded, and its prices are put on that footing; each row in Right cost says how.",
      "Clear (an admin's, with user roles on) removes an upload's rows for good. The Negotiation desk keeps its rows, with the figures last seen.");
    // no line under the title (it is the ⓘ's first line) and no "← Right cost" (the crumb is the way back): GP, 17 Dec 2026
    return [list, cards, tpls, settingsCard].filter(Boolean);
  });
})();
