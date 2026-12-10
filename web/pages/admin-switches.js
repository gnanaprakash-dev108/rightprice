/* Part F0 (3 Dec 2026): an admin's page under Settings and account (admins: those who may see Users and roles).
     #switches  Feature switches: a new part ships switched off and is switched on here, without a deploy
   Moved as it was from web/pages/admin.js (one block per page, GP, 7 Dec 2026); its helpers shared with the other
   admin pages are in web/pages/admin-shared.js. */
(function () {
  "use strict";
  const { h, fmt, getJSON, postJSON, toast, dataTable, pageHead, can } = RP.kit;
  const { when, failed, shut } = RP_ADM;

  RP.page("switches", { title: "Feature switches" }, async (arg, ctx) => {
    // look v2 (GP, 10 Dec 2026): one line under the title; the full lead and the method behind the ⓘ (FE-Kit's ctx.info)
    const full = "A new part of RightPrice can reach the live site switched off, and be switched on (or off again) here, at once, without a new version. Every change is in the change record.", lead = "A new part of RightPrice can be switched on (or off again) here, at once.";
    ctx.info(full);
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
    ctx.info(full, d.note);
    return [...pageHead("Feature switches", lead),
      h("div", { class: "card" }, h("div", { class: "table-wrap", tabindex: "0", role: "region", "aria-label": "Feature switches" },
        h("table", {}, h("thead", {}, h("tr", {}, ["Switch", "Now", "Set by", ...(edit ? [""] : [])].map(t => h("th", { scope: "col" }, t)))), h("tbody", {}, rows))))];
  });
})();
