/* Part F0 (3 Dec 2026): an admin's page under Settings and account (admins: those who may see Users and roles).
     #switches  Feature switches: a new part ships switched off and is switched on here, without a deploy
   Moved as it was from web/pages/admin.js (one block per page, GP, 7 Dec 2026); its helpers shared with the other
   admin pages are in web/pages/admin-shared.js. */
(function () {
  "use strict";
  const { h, getJSON, postJSON, toast, pageHead, can } = RP.kit;
  const { when, failed, shut } = RP_ADM;

  // the new look (13 Dec 2026): the switches on the one table (RP.table with the rows held in the browser, as Right cost's
  // list: like and exact search, "Showing X of Y records", the sort, the filters, the Columns panel, a phone's cards);
  // its buttons Web Awesome's. Made once; it reads the page's latest answer (D) and acts through its latest drawing (P).
  let D = { flags: [] }, NAMES = new Map();
  const P = {}, T = {};
  const set = async (name, enabled) => {
    try { const r = await postJSON("/api/admin/flags", { name, enabled }); if (!r.ok) throw new Error((await r.json()).detail || r.statusText);
      toast(`${name}: ${enabled === null ? "back to its default" : enabled ? "on" : "off"}`); P.ctx.reload(); } catch (e) { toast(e.message, false); }
  };
  const nowWords = f => (f.enabled ? "On" : "Off") + (f.set ? "" : " (default)");
  const acts = f => h("div", { class: "adm-acts", style: "display:flex;gap:6px;flex-wrap:nowrap;align-items:center;white-space:nowrap" }, RP_ADM.btn(f.enabled ? "Switch off" : "Switch on", { hidden: f.name, onclick: () => set(f.name, !f.enabled) }),
    f.set ? RP_ADM.btn("Back to default", { appearance: "plain", onclick: () => set(f.name, null) }) : null);
  const table = () => T.flags || (T.flags = RP.table({ id: "feature-switches", label: "Feature switches", code: "name", exactWhole: true, key: f => f.name, title: f => f.name,
    local: { rows: () => D.flags }, fillPage: true,
    search: { placeholder: "Search a switch", label: "Search the switches", like: "Search: contains the words", exact: "Exact search: the switch is one of those typed", exactWord: "Exact switch" },
    filters: [{ id: "now", label: "Now", value: nowWords }],
    columns: [
      { id: "name", header: "Switch", pin: true, width: 200, cell: f => h("b", {}, f.name) },
      { id: "about", header: "What it does", width: 360 },
      { id: "now", header: "Now", width: 110, value: nowWords, cell: nowWords },
      { id: "changed_by", header: "Set by", width: 150, value: f => f.set ? RP_ADM.whoText(f.changed_by, NAMES) || "(not signed in)" : null, cell: f => f.set ? RP_ADM.whoNode(f.changed_by, NAMES) : "" },
      { id: "changed_at", header: "Set on", width: 150, value: f => f.set ? String(f.changed_at || "") || null : null, cell: f => f.set ? when(f.changed_at) : "" },
      { id: "acts", header: "Actions", width: 220, cap: 0, sort: false, export: false, can: () => can("do:manage_users"), cell: acts }],
    card: f => h("div", { class: "adm-card", style: "display:grid;gap:4px" }, h("div", {}, h("b", {}, f.name), " · ", nowWords(f)), h("div", { class: "muted" }, f.about),
      f.set ? h("div", { class: "muted" }, "Set by ", RP_ADM.whoNode(f.changed_by, NAMES), ", ", when(f.changed_at)) : null, can("do:manage_users") ? acts(f) : null),
    empty: () => "No switch here." }));

  RP.page("switches", { title: "Feature switches" }, async (arg, ctx) => {
    // look v2 (GP, 10 Dec 2026): one line under the title; the full lead and the method behind the ⓘ (FE-Kit's ctx.info)
    const full = "A new part of RightPrice can reach the live site switched off, and be switched on (or off again) here, at once, without a new version. Every change is in the change record.", lead = "A new part of RightPrice can be switched on (or off again) here, at once.";
    ctx.info(full);
    const off = await shut("Feature switches", lead); if (off) return off;
    let d;
    try { [d, NAMES] = await Promise.all([getJSON("/api/admin/flags"), RP_ADM.names(), RP_ADM.waReady()]); } catch (e) { return failed("Feature switches", lead, e); }
    D = d; P.ctx = ctx;
    for (const L of Object.values(T)) if (L.loaded) L.refresh();          // drawn again (a switch flipped): the rows read again in place
    ctx.info(full, d.note);
    // GP, 17 Dec 2026 ("no explanation text"): no line under the title (it is the ⓘ's first); the list to the screen's foot
    return [table().node()];
  });
})();
