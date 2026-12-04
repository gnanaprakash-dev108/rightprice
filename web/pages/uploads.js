/* Right cost > Uploads (part F2, GP's decisions of 3 Dec 2026): every quote sheet kept, with its mill, its terms (freight
   included or not, GST included or not), who uploaded it and when, and its rows now; its file as uploaded, the RightPrice
   template, and the rows with the mill's own columns, to download. Uploads stay in the database until an admin clears them:
   Clear removes their rows for good (the Negotiation desk keeps its rows). Replaces New cost > Bulk upload. */
(function () {
  "use strict";
  const { h, fmt, day, getJSON, postJSON, toast, pageHead, can, api } = RP.kit;

  RP.page("uploads", { title: "Uploads", section: "Right cost", tab: false }, async (arg, ctx) => {
    let d;
    try { d = await getJSON("/api/calculator"); }
    catch (e) { return [...pageHead("Uploads", "The quote sheets kept for Right cost."), h("div", { class: "notice" }, e.message)]; }
    if (d.feature && !d.feature.shown) return [...pageHead("Uploads", "The quote sheets kept for Right cost."),
      h("div", { class: "notice info" }, "Uploads, the Negotiation desk, Mills and What-if are shown to admins first. Upload quotes from Right cost as before."),
      h("p", {}, h("a", { href: "#rightcost" }, "← Right cost"))];
    const clearOne = can("do:clear_uploads");
    const save = async (path, name) => {
      try { const r = await api(path); const url = URL.createObjectURL(await r.blob()), a = h("a", { href: url, download: name }); document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(url), 2000); }
      catch (e) { toast(e.message, false); }
    };
    const clear = async (body, what) => {
      if (!(await confirmBox(`Clear ${what}?`, `Its rows go for good from Right cost (the Negotiation desk keeps its rows, with the figures last seen). This cannot be undone.`, "Clear for good", { danger: true }))) return;
      try { const r = await (await postJSON("/api/calculator/clear", body)).json(); toast(`Cleared ${fmt(r.uploads, 0)} ${r.uploads === 1 ? "upload" : "uploads"}, ${fmt(r.rows, 0)} rows`); ctx.reload(); if (RP.shell) RP.shell.listChanged(); }
      catch (e) { toast(e.message, false); }
    };
    const acts = h("div", { class: "calc-acts" },
      can("do:upload") && typeof calcUpload === "function" ? h("button", { type: "button", class: "btn fill", onclick: () => calcUpload() }, "Upload quotes") : null,
      h("button", { type: "button", class: "btn", onclick: () => save("/api/calculator/template", "RightPrice_quote_template.xlsx") }, "Download the template"),
      h("button", { type: "button", class: "btn", onclick: async () => { try { const r = await postJSON("/api/list/download", {}); const url = URL.createObjectURL(await r.blob()), a = h("a", { href: url, download: "RightPrice_fabric_list.xlsx" }); document.body.append(a); a.click(); a.remove(); } catch (e) { toast(e.message, false); } } }, "Download the rows as uploaded"),
      clearOne && d.uploads.length ? h("button", { type: "button", class: "btn danger", onclick: () => clear({ all: true }, `all ${d.uploads.length} uploads`) }, "Clear all") : null);
    // part F3-B (GP, 4 Dec 2026: every list the same table tool): the uploads, the rate cards and the layouts kept, each in
    // RP.grid held in the browser (this page's answer, read as before): sort, search, Columns…, Export as shown (POST
    // /api/lists/uploads/download), a phone's cards, the view kept
    const when = (at) => `${day(String(at).slice(0, 10))} ${String(at).slice(11, 16)}`;
    const exp = name => ({ url: "/api/lists/uploads/download", method: "POST", name });
    const uplCard = u => h("div", { class: "upl" },
      h("div", { class: "upl-top" }, h("b", {}, u.filename || u.label), h("span", { class: "muted" }, ` ${u.kind}`)),
      h("div", { class: "muted" }, [u.mill ? "Mill: " + u.mill : null, u.plant ? "Plant: " + u.plant : null, `${fmt(u.rows_now, 0)} ${u.rows_now === 1 ? "row" : "rows"} now` + (u.rows_total ? ` (of ${fmt(u.rows_total, 0)} in the file)` : ""),
        `by ${u.uploaded_by || "someone"}, ${when(u.uploaded_at)}`].filter(Boolean).join(" · ")),
      h("div", { class: "upl-terms" }, u.terms_words), uplActs(u));
    const uplActs = u => h("div", { class: "upl-acts" }, u.has_file ? h("button", { type: "button", class: "btn small", onclick: () => save(`/api/calculator/uploads/${u.id}/file`, u.filename || "upload.xlsx") }, "Download the file") : null,
      clearOne ? h("button", { type: "button", class: "btn small danger", onclick: () => clear({ upload_id: u.id }, u.filename || u.label) }, "Clear") : null);
    const list = d.uploads.length ? h("div", { class: "upl-kept" }, RP.grid({ id: "uploads", label: "Uploads", unit: ["upload", "uploads"],
      local: { rows: () => d.uploads }, export: exp("Uploads"), classes: { cards: "upl-list" },
      search: { placeholder: "Search a file, mill or person", label: "Search the uploads" },
      filters: [{ id: "mill", label: "Mill", options: g => [...new Set(g.all.map(u => u.mill).filter(Boolean))].sort().map(x => [x, x]) },
        { id: "kind", label: "Kind", options: g => [...new Set(g.all.map(u => u.kind).filter(Boolean))].sort().map(x => [x, x]) }],
      columns: [
        { id: "file", head: "File", pin: true, value: u => u.filename || u.label, cell: u => h("b", {}, u.filename || u.label) },
        { id: "kind", head: "Kind" }, { id: "mill", head: "Mill" }, { id: "plant", head: "Plant", hidden: !d.uploads.some(u => u.plant) },
        { id: "rows_now", head: "Rows now", num: true, cell: u => fmt(u.rows_now, 0) },
        { id: "rows_total", head: "Rows in the file", num: true, cell: u => u.rows_total ? fmt(u.rows_total, 0) : "" },
        { id: "terms_words", head: "Terms", wide: true, tdClass: "upl-terms" },
        { id: "uploaded_by", head: "Uploaded by", value: u => u.uploaded_by || "someone" },
        { id: "uploaded_at", head: "Uploaded", value: u => String(u.uploaded_at || "") || null, cell: u => when(u.uploaded_at) },
        { id: "acts", head: "Actions", sort: false, export: false, cell: uplActs }],
      card: uplCard, empty: () => "No upload matches: clear the search or a filter." }).node())
      : RP.kit.emptyState({ icon: "inbox", title: "No upload yet", line: "Upload a mill's quote sheet from Right cost: it is checked first, then kept here until an admin clears it." });
    // each mill's rate card, worked back from its own sheets (GP, 3 Dec 2026): a later sheet is set against it
    const cards = (d.rate_cards || []).length ? h("div", { class: "card" }, h("h2", {}, "Mills' rate cards"),
      h("p", { class: "sub" }, "Worked back from each mill's own price sheet: its base price at the standard construction, and what it adds for an extra end and an extra pick. A later sheet is checked against these."),
      RP.grid({ id: "rate-cards", label: "Mills' rate cards", unit: ["mill", "mills"], local: { rows: () => d.rate_cards }, export: exp("Mills' rate cards"), classes: { cards: "upl-list" },
        search: { placeholder: "Search a mill", label: "Search the rate cards" },
        columns: [{ id: "mill", head: "Mill", pin: true, cell: c => h("b", {}, c.mill) }, { id: "upload", head: "From", value: c => c.upload || "an upload" },
          { id: "words", head: "Rate card", wide: true, value: c => c.words || "no rate worked out" },
          { id: "rows_used", head: "Rows used", num: true, cell: c => fmt(c.rows_used, 0) }, { id: "rows_off", head: "Rows off the card", num: true, value: c => c.rows_off || 0, cell: c => fmt(c.rows_off || 0, 0) },
          { id: "at", head: "Worked out", value: c => String(c.at || "") || null, cell: c => day(String(c.at).slice(0, 10)) }],
        card: c => h("div", { class: "upl" }, h("div", { class: "upl-top" }, h("b", {}, c.mill), h("span", { class: "muted" }, ` · ${c.upload || "an upload"}`)),
          h("div", {}, c.words || "no rate worked out"), h("div", { class: "muted" }, `${fmt(c.rows_used, 0)} rows` + (c.rows_off ? `, ${fmt(c.rows_off, 0)} off the card or not adding up` : ", all adding up") + ` · ${day(String(c.at).slice(0, 10))}`)) }).node()) : null;
    // the column-mapping templates: a mill's (or an uploader's) layout, used again without asking
    const mapWords = m => Object.entries(m.mapping).map(([f, v]) => `${f}: ${typeof v === "object" ? "every row " + v.value : v}`).join(" · ");
    const tpls = (d.mappings || []).length ? h("div", { class: "card" }, h("h2", {}, "Layouts kept (templates)"),
      h("p", { class: "sub" }, "A sheet in another layout is read through its columns as chosen once: kept for the mill (or for the person who uploaded it, where no mill was named), and used again without asking."),
      RP.grid({ id: "layouts", label: "Layouts kept", unit: ["layout", "layouts"], local: { rows: () => d.mappings }, export: exp("Layouts kept"), classes: { cards: "upl-list" },
        search: { placeholder: "Search a layout or mill", label: "Search the layouts" },
        columns: [{ id: "name", head: "Layout", pin: true, value: m => m.name || m.mill, cell: m => h("b", {}, m.name || m.mill) },
          { id: "mill", head: "Mill" }, { id: "whose", head: "Kept for", value: m => m.whose === "uploader" ? `${m.mill}'s own` : `the mill` },
          { id: "mapping", head: "Columns read", wide: true, value: mapWords },
          { id: "saved_by", head: "Saved by", value: m => m.saved_by || "someone" }, { id: "saved_at", head: "Saved", value: m => String(m.saved_at || "") || null, cell: m => day(String(m.saved_at).slice(0, 10)) }],
        card: m => h("div", { class: "upl" }, h("div", { class: "upl-top" }, h("b", {}, m.name || m.mill), h("span", { class: "muted" }, m.whose === "uploader" ? ` · ${m.mill}'s own` : ` · for ${m.mill}`)),
          h("div", { class: "muted" }, mapWords(m)), h("div", { class: "muted" }, `by ${m.saved_by || "someone"}, ${day(String(m.saved_at).slice(0, 10))}`)) }).node()) : null;
    // the Calculator's settings: an admin's (the price basis, the C2FO %, who sees the new pages)
    let settingsCard = null;
    if (can("do:calculator_settings")) {
      let st = null;
      try { st = await getJSON("/api/calculator/settings"); } catch (e) { st = null; }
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
        const last = st.log.length ? h("p", { class: "muted" }, `Last changed: ${st.log[0].name} to ${st.log[0].new} by ${st.log[0].by || "someone"}, ${day(String(st.log[0].at).slice(0, 10))}`) : null;
        settingsCard = h("div", { class: "card" }, h("h2", {}, "Settings (an admin's)"),
          h("p", { class: "sub" }, st.basis.line),
          h("div", { class: "upl-set" }, h("label", { class: "calc-f" }, h("span", { class: "cl" }, "Price basis"), basis),
            h("label", { class: "calc-f" }, h("span", { class: "cl" }, "C2FO % (the mill's payment terms)"), pct),
            h("label", { class: "calc-f" }, h("span", { class: "cl" }, "Who sees the Negotiation desk, Mills, What-if, Uploads and Plan purchases"), shown),
            h("label", { class: "calc-f" }, h("span", { class: "cl" }, "An index-linked price clause, outside its band (What-if step 5)"), band), go, last));
      }
    }
    return [...pageHead("Uploads", "Every quote sheet kept for Right cost, with the terms its prices were written on. They stay until an admin clears them.",
      "Quotes are put on one footing before they are compared: delivered (freight included) and before GST. A sheet with other terms says so when it is uploaded, and its prices are put on that footing; each row in Right cost says how.",
      "Clear (an admin's, with user roles on) removes an upload's rows for good. The Negotiation desk keeps its rows, with the figures last seen."),
      h("p", {}, h("a", { href: "#rightcost" }, "← Right cost")), acts, list, cards, tpls, settingsCard].filter(Boolean);
  });
})();
