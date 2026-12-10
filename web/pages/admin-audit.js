/* Part F0 (3 Dec 2026): an admin's page under Settings and account (admins: those who may see Users and roles).
     #audit     Change record: every admin change, newest first (who, when, what, before and after)
   Moved as it was from web/pages/admin.js (one block per page, GP, 7 Dec 2026); its helpers shared with the other
   admin pages are in web/pages/admin-shared.js. */
(function () {
  "use strict";
  const { h, fmt, getJSON, postJSON, toast, dataTable, pageHead, can } = RP.kit;
  const { when, failed, shut } = RP_ADM;
  const short = v => v === null || v === undefined ? "" : typeof v === "string" ? v : JSON.stringify(v).replace(/[{}"]/g, "").replace(/,/g, ", ").replace(/:/g, ": ").slice(0, 200);

  RP.page("audit", { title: "Change record" }, async (arg, ctx) => {
    // look v2 (GP, 10 Dec 2026): one line under the title; the full lead and the method behind the ⓘ (FE-Kit's ctx.info)
    const full = "Every change an admin, a rates editor or the AI assistant made to settings, freight rates, order types, users and roles, feature switches and the purchase lines deleted: who, when, what it was and what it became. Only added to.", lead = "Every change an admin, a rates editor or the AI assistant made.";
    ctx.info(full);
    const off = await shut("Change record", lead); if (off) return off;
    let d;
    try { d = await getJSON("/api/admin/audit?limit=500"); } catch (e) { return failed("Change record", lead, e); }
    ctx.info(full, "Rate tables need no row here: every save of the rate master is a version of its own (Rates and settings > Mill rate card). Dated yarn rates, exchange rates and Fab group merges keep who and when in their own lists.");
    return [...pageHead("Change record", lead),
      d.entities.length ? h("p", { class: "sub" }, d.entities.map(e => `${e.label}: ${fmt(e.rows, 0)}`).join(" · ")) : null,
      h("div", { class: "card" }, dataTable({ columns: ["When", "Who", "What", "Which", "Change", "Was", "Now"],
        rows: d.rows.map(r => [when(r.at), r.who || "(not signed in)", (d.entities.find(e => e.entity === r.entity) || {}).label || r.entity, r.entity_id, r.action, short(r.before), short(r.after)]) },
        { label: "Change record", filter: true, empty: "No change has been recorded yet." })),
      d.more ? h("p", { class: "sub" }, "The newest 500 are shown.") : null];
  });
})();
