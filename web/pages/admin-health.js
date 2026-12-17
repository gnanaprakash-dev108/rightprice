/* Part F0 (3 Dec 2026): an admin's page under Settings and account (admins: those who may see Users and roles).
     #health    Database health: the database, its tables and rules, the brain, the errors (GET /api/health/deep)
   Moved as it was from web/pages/admin.js (one block per page, GP, 7 Dec 2026); its helpers shared with the other
   admin pages are in web/pages/admin-shared.js. */
(function () {
  "use strict";
  const { h, fmt, getJSON, pageHead } = RP.kit;
  const { when, failed, shut } = RP_ADM;
  // the new look (13 Dec 2026): the parts on the one table (RP.table with the rows held in the browser, as Right cost's
  // list); each part's state a Web Awesome tag (green: well; red: look at this)
  let ROWS = [];
  const T = {};
  const tag = st => h("wa-tag", { size: "small", variant: st === "Well" || st === "On" ? "success" : st === "Off" ? "neutral" : "danger", appearance: "filled-outlined" }, st);
  const table = () => T.parts || (T.parts = RP.table({ id: "database-health", label: "Database health", code: "part", key: r => r.part, title: r => r.part,
    local: { rows: () => ROWS }, fillPage: true,
    search: { placeholder: "Search a part", label: "Search the parts", like: "Search: contains the words", exact: "Exact search: the part is one of those typed", exactWord: "Exact part" },
    filters: [{ id: "state", label: "State" }],
    columns: [
      { id: "part", header: "Part", pin: true, width: 200, cell: r => h("b", {}, r.part) },
      { id: "state", header: "State", width: 120, cell: r => tag(r.state) },
      { id: "detail", header: "Detail", width: 480 }],
    card: r => h("div", { style: "display:grid;gap:4px" }, h("div", {}, h("b", {}, r.part), " ", tag(r.state)), h("div", { class: "muted" }, r.detail || "")),
    empty: () => "No part here." }));

  RP.page("health", { title: "Database health" }, async (arg, ctx) => {
    // look v2 (GP, 10 Dec 2026): one line under the title; the full lead and the method behind the ⓘ (FE-Kit's ctx.info)
    const full = "Whether everything behind the site is well: the database, its tables and rules, the brain's costings and the errors. Nothing here changes anything.", lead = "Whether everything behind the site is well. Nothing here changes anything.";
    ctx.info(full);
    const off = await shut("Database health", lead); if (off) return off;
    let d;
    try { [d] = await Promise.all([getJSON("/api/health/deep"), RP_ADM.waReady()]); } catch (e) { return failed("Database health", lead, e); }          // its tags in before the table fits its columns
    const line = (what, ok, words) => [what, ok ? "Well" : "Look at this", words];
    const rows = [
      line("Database", d.database && d.database.ok, d.database && d.database.ok ? `answered in ${fmt(d.database.ms, 0)} ms (PostgreSQL ${String(d.database.server_version || "").split(" ")[0]})` : (d.database || {}).error || ""),
      d.tables ? line("Tables", d.tables.ok, d.tables.ok ? `all ${d.tables.files} files applied (newest ${d.tables.newest})` : `not applied: ${d.tables.not_applied.join(", ")}`) : null,
      d.rules ? line("Database rules", d.rules.ok, d.rules.problems.length ? d.rules.problems.map(p => `${p.rule}: ${p.why}`).join("; ") : d.rules.pending.length ? `${d.rules.pending.length} still to be checked on the stored rows (in the background after a start)` : "every rule holds on every stored row") : null,
      d.brain ? line("The brain (every purchase costed)", d.brain.ok, d.brain.error ? d.brain.error : d.brain.working ? "working now" : d.brain.pending ? "a run is coming" : d.brain.last_done ? `up to date (last run ${when(d.brain.last_done.finished_at)})` : "no run yet") : null,
      d.errors ? line("Errors", !d.errors.last_24_hours, d.errors.last_24_hours ? `${d.errors.last_24_hours} in the last 24 hours (Error log)` : "none in the last 24 hours") : null,
      d.application_insights ? ["Application Insights", d.application_insights.active ? "On" : "Off", d.application_insights.why] : null,
    ].filter(Boolean);
    ROWS = rows.map(([part, state, detail]) => ({ part, state, detail: detail || "" }));
    for (const L of Object.values(T)) if (L.loaded) L.refresh();          // drawn again: the rows read again in place
    // GP, 17 Dec 2026 ("no explanation text"): no line under the title (it is the ⓘ's first); the list to the screen's foot; "All well." a small tag on the title row
    ctx.headActs(h("wa-tag", { size: "small", variant: d.ok ? "success" : "danger", appearance: "filled-outlined", class: "hl-state", role: "status" }, d.ok ? "All well" : "Something needs a look"));
    return [table().node()];
  });
})();
