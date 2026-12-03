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
    const clearOne = can("do:clear_uploads");
    const save = async (path, name) => {
      try { const r = await api(path); const url = URL.createObjectURL(await r.blob()), a = h("a", { href: url, download: name }); document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(url), 2000); }
      catch (e) { toast(e.message, false); }
    };
    const clear = async (body, what) => {
      if (!confirm(`Clear ${what}? Its rows go for good from Right cost (the Negotiation desk keeps its rows, with the figures last seen). This cannot be undone.`)) return;
      try { const r = await (await postJSON("/api/calculator/clear", body)).json(); toast(`Cleared ${fmt(r.uploads, 0)} ${r.uploads === 1 ? "upload" : "uploads"}, ${fmt(r.rows, 0)} rows`); ctx.reload(); if (RP.shell) RP.shell.listChanged(); }
      catch (e) { toast(e.message, false); }
    };
    const acts = h("div", { class: "calc-acts" },
      can("do:upload") && typeof calcUpload === "function" ? h("button", { type: "button", class: "btn fill", onclick: () => calcUpload() }, "Upload quotes") : null,
      h("button", { type: "button", class: "btn", onclick: () => save("/api/calculator/template", "RightPrice_quote_template.xlsx") }, "Download the template"),
      h("button", { type: "button", class: "btn", onclick: async () => { try { const r = await postJSON("/api/list/download", {}); const url = URL.createObjectURL(await r.blob()), a = h("a", { href: url, download: "RightPrice_fabric_list.xlsx" }); document.body.append(a); a.click(); a.remove(); } catch (e) { toast(e.message, false); } } }, "Download the rows as uploaded"),
      clearOne && d.uploads.length ? h("button", { type: "button", class: "btn danger", onclick: () => clear({ all: true }, `all ${d.uploads.length} uploads`) }, "Clear all") : null);
    const list = d.uploads.length ? h("div", { class: "upl-list" }, d.uploads.map(u => h("div", { class: "upl" },
      h("div", { class: "upl-top" }, h("b", {}, u.filename || u.label), h("span", { class: "muted" }, ` ${u.kind}`)),
      h("div", { class: "muted" }, [u.mill ? "Mill: " + u.mill : null, u.plant ? "Plant: " + u.plant : null, `${fmt(u.rows_now, 0)} ${u.rows_now === 1 ? "row" : "rows"} now` + (u.rows_total ? ` (of ${fmt(u.rows_total, 0)} in the file)` : ""),
        `by ${u.uploaded_by || "someone"}, ${day(String(u.uploaded_at).slice(0, 10))} ${String(u.uploaded_at).slice(11, 16)}`].filter(Boolean).join(" · ")),
      h("div", { class: "upl-terms" }, u.terms_words),
      h("div", { class: "upl-acts" }, u.has_file ? h("button", { type: "button", class: "btn small", onclick: () => save(`/api/calculator/uploads/${u.id}/file`, u.filename || "upload.xlsx") }, "Download the file") : null,
        clearOne ? h("button", { type: "button", class: "btn small danger", onclick: () => clear({ upload_id: u.id }, u.filename || u.label) }, "Clear") : null))))
      : RP.kit.emptyState({ icon: "inbox", title: "No upload yet", line: "Upload a mill's quote sheet from Right cost: it is checked first, then kept here until an admin clears it." });
    return [...pageHead("Uploads", "Every quote sheet kept for Right cost, with the terms its prices were written on. They stay until an admin clears them.",
      "Quotes are put on one footing before they are compared: delivered (freight included) and before GST. A sheet with other terms says so when it is uploaded, and its prices are put on that footing; each row in Right cost says how.",
      "Clear (an admin's, with user roles on) removes an upload's rows for good. The Negotiation desk keeps its rows, with the figures last seen."),
      h("p", {}, h("a", { href: "#rightcost" }, "← Right cost")), acts, list];
  });
})();
