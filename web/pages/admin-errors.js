/* Part F0 (3 Dec 2026): an admin's page under Settings and account (admins: those who may see Users and roles).
     #errors    Error log: server errors and background jobs that failed (no request body or figures are kept)
   Moved as it was from web/pages/admin.js (one block per page, GP, 7 Dec 2026); its helpers shared with the other
   admin pages are in web/pages/admin-shared.js. */
(function () {
  "use strict";
  const { h, fmt, getJSON, postJSON, toast, dataTable, pageHead, can } = RP.kit;
  const { when, failed, shut } = RP_ADM;

  RP.page("errors", { title: "Error log" }, async (arg, ctx) => {
    // look v2 (GP, 10 Dec 2026): one line under the title; the full lead and the method behind the ⓘ (FE-Kit's ctx.info)
    const full = "Server errors and background jobs that failed, newest first, so a fault is seen without the Azure portal. Kept 90 days; no request body or figures are kept.", lead = "Server errors and background jobs that failed, newest first.";
    ctx.info(full);
    const off = await shut("Error log", lead); if (off) return off;
    let d;
    try { d = await getJSON("/api/admin/errors?limit=300"); } catch (e) { return failed("Error log", lead, e); }
    const rows = d.rows.map(r => [when(r.at), r.source, `${r.method || ""} ${r.path || ""}`.trim(), r.status ?? "", r.error_type, r.message, r.request_id, r.who]);
    ctx.info(full, "Each row's request id is also on the answer (X-Request-ID) and in the server's log line, to find it in Azure. The AI assistant reads the same list (recent_errors).");
    return [...pageHead("Error log", lead),
      h("div", { class: d.last_24_hours ? "notice err" : "notice info" }, d.last_24_hours ? `${fmt(d.last_24_hours, 0)} in the last 24 hours.` : "No error in the last 24 hours."),
      h("div", { class: "card" }, dataTable({ columns: ["When", "Where", "Address", "Status", "Error", "Message", "Request id", "Signed in"], rows },
        { label: "Error log", filter: true, empty: "No error has been kept." })),
      d.rows.length ? h("details", { class: "card" }, h("summary", {}, "The newest error's last steps (for the build)"), h("pre", { style: "white-space:pre-wrap;font-size:12px" }, d.rows[0].trace || "(none kept)")) : null];
  });
})();
