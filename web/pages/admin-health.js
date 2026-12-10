/* Part F0 (3 Dec 2026): an admin's page under Settings and account (admins: those who may see Users and roles).
     #health    Database health: the database, its tables and rules, the brain, the errors (GET /api/health/deep)
   Moved as it was from web/pages/admin.js (one block per page, GP, 7 Dec 2026); its helpers shared with the other
   admin pages are in web/pages/admin-shared.js. */
(function () {
  "use strict";
  const { h, fmt, getJSON, postJSON, toast, dataTable, pageHead, can } = RP.kit;
  const { when, failed, shut } = RP_ADM;

  RP.page("health", { title: "Database health" }, async (arg, ctx) => {
    // look v2 (GP, 10 Dec 2026): one line under the title; the full lead and the method behind the ⓘ (FE-Kit's ctx.info)
    const full = "Whether everything behind the site is well: the database, its tables and rules, the brain's costings and the errors. Nothing here changes anything.", lead = "Whether everything behind the site is well. Nothing here changes anything.";
    ctx.info(full);
    const off = await shut("Database health", lead); if (off) return off;
    let d;
    try { d = await getJSON("/api/health/deep"); } catch (e) { return failed("Database health", lead, e); }
    const line = (what, ok, words) => [what, ok ? "Well" : "Look at this", words];
    const rows = [
      line("Database", d.database && d.database.ok, d.database && d.database.ok ? `answered in ${fmt(d.database.ms, 0)} ms (PostgreSQL ${String(d.database.server_version || "").split(" ")[0]})` : (d.database || {}).error || ""),
      d.tables ? line("Tables", d.tables.ok, d.tables.ok ? `all ${d.tables.files} files applied (newest ${d.tables.newest})` : `not applied: ${d.tables.not_applied.join(", ")}`) : null,
      d.rules ? line("Database rules", d.rules.ok, d.rules.problems.length ? d.rules.problems.map(p => `${p.rule}: ${p.why}`).join("; ") : d.rules.pending.length ? `${d.rules.pending.length} still to be checked on the stored rows (in the background after a start)` : "every rule holds on every stored row") : null,
      d.brain ? line("The brain (every purchase costed)", d.brain.ok, d.brain.error ? d.brain.error : d.brain.working ? "working now" : d.brain.pending ? "a run is coming" : d.brain.last_done ? `up to date (last run ${when(d.brain.last_done.finished_at)})` : "no run yet") : null,
      d.errors ? line("Errors", !d.errors.last_24_hours, d.errors.last_24_hours ? `${d.errors.last_24_hours} in the last 24 hours (Error log)` : "none in the last 24 hours") : null,
      d.application_insights ? ["Application Insights", d.application_insights.active ? "On" : "Off", d.application_insights.why] : null,
    ].filter(Boolean);
    return [...pageHead("Database health", lead), h("div", { class: d.ok ? "notice info" : "notice err" }, d.ok ? "All well." : "Something needs a look: see below."),
      h("div", { class: "card" }, dataTable({ columns: ["Part", "State", "Detail"], rows }, { label: "Database health" }))];
  });
})();
