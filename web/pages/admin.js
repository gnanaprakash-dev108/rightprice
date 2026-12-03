/* Part F0 (3 Dec 2026): the admin's pages for the foundation, under Settings and account (admins: those who may see
   Users and roles). Each is the standard list: a heading with one plain line, a table, nothing to fill in except the
   feature switches.
     #audit     Change record: every admin change, newest first (who, when, what, before and after)
     #errors    Error log: server errors and background jobs that failed (no request body or figures are kept)
     #switches  Feature switches: a new part ships switched off and is switched on here, without a deploy
     #health    Database health: the database, its tables and rules, the brain, the errors (GET /api/health/deep)
   The server keeps and checks everything (foundation/); these pages only read, and send a switch's new state. */
(function () {
  "use strict";
  const { h, fmt, getJSON, postJSON, toast, dataTable, pageHead, can } = RP.kit;
  const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  // "3 Dec 2026, 17:24": the time matters on these pages (a list of changes and errors)
  const when = iso => { const m = /^(\d{4})-(\d{2})-(\d{2})(?:T(\d{2}):(\d{2}))?/.exec(String(iso || "")); return m ? `${+m[3]} ${MON[+m[2] - 1]} ${m[1]}${m[4] ? `, ${m[4]}:${m[5]}` : ""}` : String(iso || ""); };
  const short = v => v === null || v === undefined ? "" : typeof v === "string" ? v : JSON.stringify(v).replace(/[{}"]/g, "").replace(/,/g, ", ").replace(/:/g, ": ").slice(0, 200);
  const failed = (title, lead, e) => [...pageHead(title, lead), h("div", { class: "notice err", role: "alert" }, e.message)];
  // permissions off: the server refuses these pages (anyone could read them), so the page says why without asking it
  const shut = async (title, lead) => {
    if (typeof RPA !== "undefined" && RPA.ready) await RPA.ready;
    if (typeof RPA === "undefined" || !RPA.me || RPA.me.permissions_on) return null;
    return [...pageHead(title, lead), h("div", { class: "notice info" }, "Permissions are off, so this page is not shown: anyone signed in could read it. It opens to the admins once the app setting RIGHTPRICE_ADMINS is added in Azure (docs/AZURE_DEPLOY.md, \"Users and roles\").")];
  };

  RP.page("audit", { title: "Change record" }, async () => {
    const lead = "Every change an admin, a rates editor or the AI assistant made to settings, freight rates, order types, users and roles, feature switches and the purchase lines deleted: who, when, what it was and what it became. Only added to.";
    const off = await shut("Change record", lead); if (off) return off;
    let d;
    try { d = await getJSON("/api/admin/audit?limit=500"); } catch (e) { return failed("Change record", lead, e); }
    return [...pageHead("Change record", lead, "Rate tables need no row here: every save of the rate master is a version of its own (Prices > Rate tables). Dated yarn rates, exchange rates and Fab group merges keep who and when in their own lists."),
      d.entities.length ? h("p", { class: "sub" }, d.entities.map(e => `${e.label}: ${fmt(e.rows, 0)}`).join(" · ")) : null,
      h("div", { class: "card" }, dataTable({ columns: ["When", "Who", "What", "Which", "Change", "Was", "Now"],
        rows: d.rows.map(r => [when(r.at), r.who || "(not signed in)", (d.entities.find(e => e.entity === r.entity) || {}).label || r.entity, r.entity_id, r.action, short(r.before), short(r.after)]) },
        { label: "Change record", filter: true, empty: "No change has been recorded yet." })),
      d.more ? h("p", { class: "sub" }, "The newest 500 are shown.") : null];
  });

  RP.page("errors", { title: "Error log" }, async () => {
    const lead = "Server errors and background jobs that failed, newest first, so a fault is seen without the Azure portal. Kept 90 days; no request body or figures are kept.";
    const off = await shut("Error log", lead); if (off) return off;
    let d;
    try { d = await getJSON("/api/admin/errors?limit=300"); } catch (e) { return failed("Error log", lead, e); }
    const rows = d.rows.map(r => [when(r.at), r.source, `${r.method || ""} ${r.path || ""}`.trim(), r.status ?? "", r.error_type, r.message, r.request_id, r.who]);
    return [...pageHead("Error log", lead, "Each row's request id is also on the answer (X-Request-ID) and in the server's log line, to find it in Azure. The AI assistant reads the same list (recent_errors)."),
      h("div", { class: d.last_24_hours ? "notice err" : "notice info" }, d.last_24_hours ? `${fmt(d.last_24_hours, 0)} in the last 24 hours.` : "No error in the last 24 hours."),
      h("div", { class: "card" }, dataTable({ columns: ["When", "Where", "Address", "Status", "Error", "Message", "Request id", "Signed in"], rows },
        { label: "Error log", filter: true, empty: "No error has been kept." })),
      d.rows.length ? h("details", { class: "card" }, h("summary", {}, "The newest error's last steps (for the build)"), h("pre", { style: "white-space:pre-wrap;font-size:12px" }, d.rows[0].trace || "(none kept)")) : null];
  });

  RP.page("switches", { title: "Feature switches" }, async (arg, ctx) => {
    const lead = "A new part of RightPrice can reach the live site switched off, and be switched on (or off again) here, at once, without a new version. Every change is in the change record.";
    const off = await shut("Feature switches", lead); if (off) return off;
    let d;
    try { d = await getJSON("/api/admin/flags"); } catch (e) { return failed("Feature switches", lead, e); }
    const edit = can("do:manage_users");
    const set = async (name, enabled) => {
      try { const r = await postJSON("/api/admin/flags", { name, enabled }); if (!r.ok) throw new Error((await r.json()).detail || r.statusText);
        toast(`${name}: ${enabled === null ? "back to its default" : enabled ? "on" : "off"}`); ctx.reload(); } catch (e) { toast(e.message, false); }
    };
    const rows = d.flags.map(f => h("tr", {}, h("td", { class: "wrap", style: "white-space:normal;min-width:240px" }, h("b", {}, f.name), h("div", { class: "sub", style: "margin:0;white-space:normal" }, f.about)),
      h("td", {}, f.enabled ? "On" : "Off", f.set ? "" : " (default)"),
      h("td", {}, f.set ? `${f.changed_by || "(not signed in)"}, ${when(f.changed_at)}` : ""),
      edit ? h("td", { class: "nw" }, h("button", { type: "button", class: "btn small", "aria-label": `Switch ${f.name} ${f.enabled ? "off" : "on"}`, onclick: () => set(f.name, !f.enabled) }, f.enabled ? "Switch off" : "Switch on"),
        f.set ? [" ", h("button", { type: "button", class: "btn small ghost", onclick: () => set(f.name, null) }, "Back to default")] : null) : null));
    return [...pageHead("Feature switches", lead, d.note),
      h("div", { class: "card" }, h("div", { class: "table-wrap", tabindex: "0", role: "region", "aria-label": "Feature switches" },
        h("table", {}, h("thead", {}, h("tr", {}, ["Switch", "Now", "Set by", ...(edit ? [""] : [])].map(t => h("th", { scope: "col" }, t)))), h("tbody", {}, rows))))];
  });

  RP.page("health", { title: "Database health" }, async () => {
    const lead = "Whether everything behind the site is well: the database, its tables and rules, the brain's costings and the errors. Nothing here changes anything.";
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
