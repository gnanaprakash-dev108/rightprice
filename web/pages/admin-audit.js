/* Part F0 (3 Dec 2026): an admin's page under Settings and account (admins: those who may see Users and roles).
     #audit     Change record: every admin change, newest first (who, when, what, before and after)
   Moved as it was from web/pages/admin.js (one block per page, GP, 7 Dec 2026); its helpers shared with the other
   admin pages are in web/pages/admin-shared.js.
   The new look (13 Dec 2026): the changes on the one table (RP.table with the rows held in the browser, as Right cost's
   list: like and exact search, "Showing X of Y records", the sort, the filters, the Columns panel, a phone's cards); who
   made each change by name where Users and roles knows it, the e-mail in its hover; no sideways scroll of the page. */
(function () {
  "use strict";
  const { h, fmt, getJSON, pageHead } = RP.kit;
  const { when, failed, shut } = RP_ADM;
  const short = v => v === null || v === undefined ? "" : typeof v === "string" ? v : JSON.stringify(v).replace(/[{}"]/g, "").replace(/,/g, ", ").replace(/:/g, ": ").slice(0, 200);
  let D = { rows: [], entities: [] }, NAMES = new Map();
  const T = {};
  const what = r => (D.entities.find(e => e.entity === r.entity) || {}).label || r.entity;
  const who = r => r.who || "(not signed in)";
  const table = () => T.audit || (T.audit = RP.table({ id: "change-record", label: "Change record", code: "entity_id", key: r => r.id ?? `${r.at}|${r.entity}|${r.entity_id}|${r.action}`, title: r => `${what(r)} ${r.entity_id || ""}`.trim(),
    local: { rows: () => D.rows }, sort: { field: "at", dir: "desc" }, fillPage: true,
    search: { placeholder: "Search a change, a person or a name", label: "Search the change record", like: "Search: contains the words", exact: "Exact search: which is one of those typed", exactWord: "Exact which" },
    filters: [{ id: "what", label: "What", value: what }, { id: "action", label: "Change" }, { id: "who", label: "Who", value: r => RP_ADM.whoText(who(r), NAMES) }],
    columns: [
      { id: "at", header: "When", width: 150, value: r => String(r.at || "") || null, sortBy: r => `${r.at || ""}|${String(r.id ?? "").padStart(12, "0")}`, cell: r => when(r.at) },          // two changes in one second: the later kept first
      { id: "who", header: "Who", width: 160, value: r => RP_ADM.whoText(who(r), NAMES), cell: r => RP_ADM.whoNode(r.who, NAMES) },
      { id: "what", header: "What", width: 150, value: what, cell: what },
      { id: "entity_id", header: "Which", width: 180, value: r => r.entity_id === null || r.entity_id === undefined ? null : String(r.entity_id), cell: r => r.entity_id ?? "" },
      { id: "action", header: "Change", width: 130 },
      { id: "before", header: "Was", width: 240, value: r => short(r.before) || null, cell: r => short(r.before) },
      { id: "after", header: "Now", width: 240, value: r => short(r.after) || null, cell: r => short(r.after) }],
    card: r => h("div", { style: "display:grid;gap:4px" }, h("div", {}, h("b", {}, what(r)), r.entity_id ? ` · ${r.entity_id}` : "", ` · ${r.action}`),
      h("div", { class: "muted" }, RP_ADM.whoNode(r.who, NAMES), ", ", when(r.at)),
      r.before !== null && r.before !== undefined ? h("div", { class: "muted" }, "Was: " + short(r.before)) : null,
      r.after !== null && r.after !== undefined ? h("div", { class: "muted" }, "Now: " + short(r.after)) : null),
    empty: () => "No change has been recorded yet." }));

  RP.page("audit", { title: "Change record" }, async (arg, ctx) => {
    // look v2 (GP, 10 Dec 2026): one line under the title; the full lead and the method behind the ⓘ (FE-Kit's ctx.info)
    const full = "Every change an admin, a rates editor or the AI assistant made to settings, freight rates, order types, users and roles, feature switches and the purchase lines deleted: who, when, what it was and what it became. Only added to.", lead = "Every change an admin, a rates editor or the AI assistant made.";
    ctx.info(full);
    const off = await shut("Change record", lead); if (off) return off;
    let d;
    try { [d, NAMES] = await Promise.all([getJSON("/api/admin/audit?limit=500"), RP_ADM.names()]); } catch (e) { return failed("Change record", lead, e); }
    D = d;
    for (const L of Object.values(T)) if (L.loaded) L.refresh();          // drawn again: the rows read again in place
    // the count of each kind of change (all of them, not only the 500 shown) behind the ⓘ: one line on the page (rule 5)
    ctx.info(full, d.entities.length ? "Kept so far: " + d.entities.map(e => `${e.label}: ${fmt(e.rows, 0)}`).join(" · ") + "." : null,
      d.more ? "The newest 500 are shown." : null,
      "Rate tables need no row here: every save of the rate master is a version of its own (Rates and settings > Mill rate card). Dated yarn rates, exchange rates and Fab group merges keep who and when in their own lists.");
    // GP, 17 Dec 2026 ("no explanation text"): no line under the title (it is the ⓘ's first); the list to the screen's foot
    return [table().node()];
  });
})();
