/* Part F0 (3 Dec 2026): an admin's page under Settings and account (admins: those who may see Users and roles).
     #errors    Error log: server errors and background jobs that failed (no request body or figures are kept)
   Moved as it was from web/pages/admin.js (one block per page, GP, 7 Dec 2026); its helpers shared with the other
   admin pages are in web/pages/admin-shared.js.
   The new look (13 Dec 2026): the errors on the one table (RP.table with the rows held in the browser, as Right cost's
   list), who was signed in by name where Users and roles knows it (the e-mail in its hover). */
(function () {
  "use strict";
  const { h, fmt, getJSON, pageHead } = RP.kit;
  const { when, failed, shut } = RP_ADM;
  let D = { rows: [] }, NAMES = new Map();
  const T = {};
  const where = r => `${r.method || ""} ${r.path || ""}`.trim();
  const table = () => T.errors || (T.errors = RP.table({ id: "error-log", label: "Error log", code: "request_id", key: r => r.id ?? `${r.at}|${r.request_id}`, title: r => r.request_id || r.error_type || "error",
    local: { rows: () => D.rows }, sort: { field: "at", dir: "desc" }, fillPage: true,
    search: { placeholder: "Search an error, address or request id", label: "Search the error log", like: "Search: contains the words", exact: "Exact search: the request id is one of those typed", exactWord: "Exact request id" },
    filters: [{ id: "source", label: "Where" }, { id: "error_type", label: "Error" }, { id: "status", label: "Status", value: r => r.status === null || r.status === undefined ? null : String(r.status) }],
    columns: [
      { id: "at", header: "When", width: 150, value: r => String(r.at || "") || null, sortBy: r => `${r.at || ""}|${String(r.id ?? "").padStart(12, "0")}`, cell: r => when(r.at) },
      { id: "source", header: "Where", width: 110 },
      { id: "path", header: "Address", width: 220, value: r => where(r) || null, cell: where },
      { id: "status", header: "Status", width: 70, num: true, value: r => r.status ?? null, cell: r => r.status ?? "" },
      { id: "error_type", header: "Error", width: 160 },
      { id: "message", header: "Message", width: 240 },
      { id: "request_id", header: "Request id", width: 150 },
      { id: "who", header: "Signed in", width: 150, value: r => r.who ? RP_ADM.whoText(r.who, NAMES) : null, cell: r => r.who ? RP_ADM.whoNode(r.who, NAMES) : "" }],
    card: r => h("div", { style: "display:grid;gap:4px" }, h("div", {}, h("b", {}, r.error_type || "Error"), ` · ${r.source || ""}`, r.status ? ` · ${r.status}` : ""),
      h("div", {}, r.message || ""), h("div", { class: "muted" }, [when(r.at), where(r), r.request_id].filter(Boolean).join(" · ")),
      r.who ? h("div", { class: "muted" }, "Signed in: ", RP_ADM.whoNode(r.who, NAMES)) : null),
    empty: () => "No error has been kept." }));

  RP.page("errors", { title: "Error log" }, async (arg, ctx) => {
    // look v2 (GP, 10 Dec 2026): one line under the title; the full lead and the method behind the ⓘ (FE-Kit's ctx.info)
    const full = "Server errors and background jobs that failed, newest first, so a fault is seen without the Azure portal. Kept 90 days; no request body or figures are kept.", lead = "Server errors and background jobs that failed, newest first.";
    ctx.info(full);
    const off = await shut("Error log", lead); if (off) return off;
    let d;
    try { [d, NAMES] = await Promise.all([getJSON("/api/admin/errors?limit=300"), RP_ADM.names()]); } catch (e) { return failed("Error log", lead, e); }
    D = d;
    for (const L of Object.values(T)) if (L.loaded) L.refresh();          // drawn again: the rows read again in place
    ctx.info(full, "Each row's request id is also on the answer (X-Request-ID) and in the server's log line, to find it in Azure. The AI assistant reads the same list (recent_errors).");
    // GP, 17 Dec 2026 ("no explanation text"): no line under the title (it is the ⓘ's first); the list to the screen's foot; the last 24 hours a small tag on the title row
    ctx.headActs(h("wa-tag", { size: "small", variant: d.last_24_hours ? "danger" : "success", appearance: "filled-outlined", class: "er-state", role: "status" }, d.last_24_hours ? `${fmt(d.last_24_hours, 0)} in the last 24 hours` : "No error in the last 24 hours"));
    return [table().node(),
      d.rows.length ? h("details", { class: "card" }, h("summary", {}, "The newest error's last steps (for the build)"), h("pre", { style: "white-space:pre-wrap;font-size:12px" }, d.rows[0].trace || "(none kept)")) : null];
  });
})();
