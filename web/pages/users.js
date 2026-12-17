/* Users and roles (stage 3 of the rebuild): who may use RightPrice, and what each role may do.
   The admin page (#users, reached from the user icon's menu) adds people, changes their role, switches them off, and
   changes what each role may do; every change is kept in the record at the foot of the page.
   Moved as it was from web/access.js (one block per page, GP, 7 Dec 2026), which keeps who this person is and what
   they may do (RPA, can, the shell's menus). Loaded after access.js and before rightcost.js; it uses their helpers
   (RPA, can, h, fill, toast, svg, state, render) only when called. */
"use strict";

// ------------------------------------------------------------------ the admin page
const uaWhen = iso => iso ? RP.kit.when(iso) : "";          // India time, the app's one style (FE-Kit)
async function uaPost(path, body) {
  const r = await fetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const d = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(d.detail || r.statusText);
  return d;
}
async function loadUsers() {
  await RPA.ready; if (!can("page:users")) return;
  // permissions off: the page says so in plain words without asking the server (which refuses the list then)
  if (RPA.me && !RPA.me.permissions_on) { RPA.view = null; RPA.error = "off"; if (state.users) render(); return; }
  try {
    const r = await fetch("/api/users"), d = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(d.detail || r.statusText);
    // Web Awesome's boxes and buttons in before the people's table fits its columns to them (a first visit: a few seconds at most)
    if (window.RP_WA) await Promise.race([RP_WA.ready.catch(() => null), new Promise(ok => setTimeout(ok, 4000))]);
    RPA.view = d; RPA.error = null;
  } catch (e) { RPA.view = null; RPA.error = e.message; }
  if (state.users) render();
}
async function uaChange(path, body, done) {
  // the person's box or drop-down in use keeps the focus once the page is drawn again with the change (data-ua-key)
  const at = document.activeElement && document.activeElement.closest ? document.activeElement.closest("[data-ua-key]") : null, key = at && at.dataset.uaKey;
  try {
    await uaPost(path, body); RPA.msg = ""; toast(done);
    if (window.RP_ADM) RP_ADM.forgetNames();          // the other admin pages read the names again (a rename shows at once)
  } catch (e) { RPA.msg = e.message; toast(e.message, false); }
  await loadUsers();
  if (key) uaRefocus(key);
}
function uaRefocus(key, tries = 20) {
  requestAnimationFrame(() => {
    const el = [...document.querySelectorAll(".ua-page [data-ua-key]")].find(e => e.dataset.uaKey === key);
    if (el) { if (document.activeElement !== el) el.focus(); } else if (tries) uaRefocus(key, tries - 1);
  });
}
function auditWords(a) {
  const d = a.detail || {};
  if (a.action === "person added") return `Added ${a.subject} as ${d.role}${d.name ? ` (${d.name})` : ""}`;
  if (a.action === "role changed") return `${a.subject}: role ${d.from} → ${d.to}`;
  if (a.action === "name changed") return `${a.subject}: name “${d.from}” → “${d.to}”`;
  if (a.action === "switched off") return `${a.subject}: switched off`;
  if (a.action === "switched on") return `${a.subject}: switched on again`;
  if (a.action === "permission given") return `${a.subject}: may now ${d.verb || d.label}${d.default ? " (back to the default)" : " (differs from the default)"}`;
  if (a.action === "permission taken away") return `${a.subject}: may no longer ${d.verb || d.label}${d.default ? " (differs from the default)" : " (back to the default)"}`;
  return `${a.action}: ${a.subject}`;
}
/* The new look (13 Dec 2026, look only: every behaviour and every permission check as before). The one page frame
   (breadcrumb, title with its ⓘ, one line); the people and the record of changes on the one table (RP.table with the
   rows held in the browser, as Right cost's list); Web Awesome's text boxes, drop-downs, buttons and tick boxes; who added
   or changed a person by name where the list knows it, the e-mail in its hover. Each list is made once and reads the
   latest answer (RPA.view) when it changed. */
const UA = { T: {}, view: null, names: new Map() };
// a Web Awesome control's name for a screen reader: its label, hidden (wa-input and wa-select take no aria-label)
function uaCtl(tag, attrs, kids) {
  const el = h(tag, Object.assign({ class: "ua-ctl" }, attrs), kids);
  el.addEventListener("keydown", e => e.stopPropagation());          // a key in a box inside a table is the box's, not the table's
  return el;
}
const uaTap = () => typeof phone === "function" && phone();
function uaBtn(words, o = {}) {
  const b = h("wa-button", { size: uaTap() ? "medium" : o.size || "small", variant: o.variant || "neutral", appearance: o.appearance || (o.variant === "brand" ? "accent" : "outlined"),
    disabled: o.disabled || null, title: o.title || null, class: o.class || null, style: uaTap() ? "--wa-form-control-height:44px" : null },
    o.hidden ? [words.split(" ")[0] + " ", h("span", { class: "ua-vh" }, o.hidden + " "), words.split(" ").slice(1).join(" ")] : words);
  if (o.onclick) b.addEventListener("click", () => { if (!b.disabled) o.onclick(); });
  b.addEventListener("keydown", e => e.stopPropagation());
  return b;
}
// who did it: the admin pages' one reading (FE-Admin-Shared), so "<e-mail> via Claude" keeps its "via Claude" here too
const uaWho = who => RP_ADM.whoNode(who, UA.names, who);
const uaWhoText = who => RP_ADM.whoText(who, UA.names) || "";
function uaPeopleTable() {
  return UA.T.people || (UA.T.people = RP.table({ id: "users-people", label: "People", code: "email", exactWhole: true, key: p => p.email, title: p => p.email,
    local: { rows: () => (UA.view || {}).people || [] }, sort: { field: "email", dir: "asc" },
    search: { placeholder: "Search a person or role", label: "Search the people", like: "Search: contains the words", exact: "Exact search: the e-mail is one of those typed", exactWord: "Exact e-mail" },
    filters: [{ id: "role", label: "Role" }, { id: "access", label: "Access", value: p => p.active ? "On" : "Switched off" }],
    columns: [
      { id: "email", header: "E-mail", pin: true, width: 220, cell: p => h("span", { class: "ua-mail" }, p.email, p.email === ((RPA.me && RPA.me.email) || "") ? h("span", { class: "muted" }, " (you)") : null) },
      { id: "name", header: "Name", width: 180, cap: 0, value: p => p.name || null, cell: p => uaName(p) },
      { id: "role", header: "Role", width: 170, cap: 0, cell: p => uaRole(p) },
      { id: "access", header: "Access", width: RP.kit.mayDeleteForever() ? 330 : 190, cap: 0, value: p => p.active ? "On" : "Switched off", cell: p => uaAccess(p) },
      { id: "added_at", header: "Added", width: 170, value: p => String(p.added_at || "") || null, cell: p => h("span", { class: "muted" }, uaWhen(p.added_at), p.added_by ? h("div", {}, "by ", uaWho(p.added_by)) : null) },
      { id: "changed_at", header: "Last change", width: 170, value: p => String(p.changed_at || "") || null, cell: p => p.changed_at ? h("span", { class: "muted" }, uaWhen(p.changed_at), h("div", {}, "by ", uaWho(p.changed_by))) : "" }],
    rowClass: p => p.active ? null : "off",
    card: p => h("div", { class: "ua-pcard" + (p.active ? "" : " off") }, h("div", {}, h("b", {}, p.email), p.email === ((RPA.me && RPA.me.email) || "") ? h("span", { class: "muted" }, " (you)") : null),
      uaName(p), uaRole(p), uaAccess(p),
      h("div", { class: "muted" }, `Added ${uaWhen(p.added_at)}`, p.added_by ? [" by ", uaWho(p.added_by)] : null, p.changed_at ? [` · last change ${uaWhen(p.changed_at)} by `, uaWho(p.changed_by)] : null)),
    empty: () => "Nobody matches." }));
}
function uaName(p) {
  const v = UA.view, nm = uaCtl("wa-input", { size: "small", value: p.name, maxlength: "120", label: "Name of " + p.email, placeholder: "Name", disabled: !v.permissions_on || null, "data-ua-key": "name|" + p.email });
  nm.addEventListener("change", () => uaChange("/api/users/change", { email: p.email, name: nm.value }, "Name saved"));
  return nm;
}
function uaRole(p) {
  const v = UA.view, sel = uaCtl("wa-select", { size: "small", label: "Role of " + p.email, value: p.role, disabled: !v.permissions_on || null, "data-ua-key": "role|" + p.email }, v.roles.map(r => h("wa-option", { value: r }, r)));
  sel.addEventListener("change", () => { if (sel.value && sel.value !== p.role) uaChange("/api/users/change", { email: p.email, role: sel.value }, `${p.email} is now ${sel.value}`); });
  return h("div", { class: "ua-role" }, sel, v.setting_admins.includes(p.email) && p.role !== "Admin" ? h("div", { class: "muted" }, "Admin while in the app setting") : null);
}
function uaAccess(p) {
  const v = UA.view, lastAdmin = v.admins_in_list.length === 1 ? v.admins_in_list[0] : null, keep = p.active && p.email === lastAdmin;
  const sw = uaBtn(p.active ? "Switch off" : "Switch on", { hidden: p.email, variant: p.active ? "danger" : "neutral", disabled: !v.permissions_on || keep, title: keep ? "The last admin in the list stays on" : null, onclick: async () => {
    if (!(await confirmBox(p.active ? `Switch ${p.email} off?` : `Switch ${p.email} on?`, p.active ? "They can no longer open RightPrice until an admin switches them on again. Nothing of theirs is removed." : "They can open RightPrice again, with their role.", p.active ? "Switch off" : "Switch on", { danger: p.active }))) return;
    uaChange("/api/users/change", { email: p.email, active: !p.active }, `${p.email} switched ${p.active ? "off" : "on"}`); } });
  // an admin's Delete forever (GP, 15-16 Dec 2026): one click; never the last admin; their Right cost lines and uploads stay
  const lastOn = p.role === "Admin" && p.active && v.admins_in_list.length === 1 && v.admins_in_list[0] === p.email;
  const del = RP.kit.mayDeleteForever() ? uaBtn("Delete forever", { hidden: p.email, variant: "danger", class: "del-forever", disabled: !v.permissions_on || lastOn,
    title: lastOn ? "The last admin in the list stays" : null, onclick: () => uaChange("/api/delete-forever", { kind: "person", ids: [p.email] }, `${p.email} deleted forever`) }) : null;
  return h("div", { class: "ua-access" }, h("span", { class: "ua-state" }, p.active ? "On" : "Switched off"), sw, del);
}
function uaRecordTable() {
  return UA.T.record || (UA.T.record = RP.table({ id: "users-record", label: "Record of changes", code: "what", key: a => `${a.at}|${a.action}|${a.subject}|${JSON.stringify(a.detail || {})}`, title: a => auditWords(a),
    local: { rows: () => (UA.view || {}).audit || [] }, sort: { field: "at", dir: "desc" },
    search: { placeholder: "Search a change or a person", label: "Search the record of changes", like: "Search: contains the words", exact: "Exact search: the change is one of those typed", exactWord: "Exact change" },
    filters: [{ id: "action", label: "Change" }, { id: "who", label: "Who", value: a => uaWhoText(a.who) }],
    columns: [
      { id: "at", header: "When", width: 150, value: a => String(a.at || "") || null, cell: a => uaWhen(a.at) },
      { id: "who", header: "Who", width: 160, value: a => uaWhoText(a.who) || null, cell: a => uaWho(a.who) || "" },
      { id: "what", header: "What", width: 420, value: auditWords, cell: auditWords },
      { id: "action", header: "Change", width: 130, hidden: true }],
    card: a => h("div", { class: "ua-pcard" }, h("div", {}, auditWords(a)), h("div", { class: "muted" }, uaWhen(a.at), a.who ? [" · ", uaWho(a.who)] : null)),
    empty: () => "No change matches." }));
}
function renderUsers(main) {
  $("#selbar").hidden = true;
  const v = RPA.view;
  // the one page frame (FE-Kit's pieces, as every page's): the breadcrumb, the title with its ⓘ, one line under it
  const frame = (...info) => h("div", { class: "framehead" }, RP.kit.crumb("Settings and account", "Users and roles"),
    h("div", { class: "tabsrow" }, h("div", {}, RP.kit.titleRow("Users and roles", ...info))));
  const page = (...kids) => h("div", { class: "pg ua-page" }, kids);
  const setting = h("p", {}, "In Azure, open the web app's settings and add the app setting ", h("code", {}, "RIGHTPRICE_ADMINS"), " with the first admins' sign-in addresses, separated by commas; then restart the app. The deployment guide's section “Users and roles” has the steps.");
  if (!v && RPA.error === "off") return fill(main, frame("Everyone who signs in may use every page, so nobody can be added or given a role here yet.",
      "To switch it on, an admin names the first admins in the web app's settings; from then on only the people added on this page get in.", setting),
    page(h("div", { class: "notice info ua-card" }, h("b", {}, "Users and roles is switched off. "), "Everyone who signs in may use every page.")));
  if (!v) return fill(main, frame(), page(h("div", { class: "empty" }, RPA.error || "Loading…")));
  const editable = v.permissions_on;
  if (UA.view !== v) {          // a new answer: the lists read it again in place, the names from it
    UA.view = v; UA.names = new Map((v.people || []).filter(p => p.name).map(p => [String(p.email).toLowerCase(), p.name]));
    for (const L of Object.values(UA.T)) if (L.loaded) L.refresh();
  }
  // one line under the title; the rest behind the ⓘ beside it (CLAUDE.md rule 5)
  const info = editable ? ["Permissions are on. Nobody can use RightPrice until they are added here. The server checks every request against the person's role, whatever the screens show.",
    h("p", {}, "Always Admin, named in the web app's settings: ", h("b", {}, v.setting_admins.join(", ") || "(no address)"), ". Add yourself below as Admin too, so you stay an admin if that setting is changed."),
    v.marks_note, h("p", {}, "The always-admins are listed in the web app's settings in Azure, in the app setting ", h("code", {}, "RIGHTPRICE_ADMINS"), ". The deployment guide's section “Users and roles” has the steps.")]
    : ["Until it is on, RightPrice cannot tell an admin from anyone else, so nothing can be changed on this page: what is shown is how it will start.", v.marks_note, setting];
  // no line under the title (GP, 17 Dec 2026, "no explanation text"): it is the ⓘ's first line
  if (editable) info.unshift("Who may use RightPrice, and what each role may do.");
  const line = editable ? null
    : h("div", { class: "notice info" }, h("b", {}, "Users and roles is switched off. "), "Nothing can be changed here yet.");
  const ignored = v.setting_ignored.length ? h("p", { class: "ua-bad", role: "alert" }, `Not read as an e-mail address in the app setting, so ignored: ${v.setting_ignored.join(", ")}`) : null;
  // add a person
  const email = uaCtl("wa-input", { type: "email", placeholder: "name@company.com", label: "E-mail address", autocomplete: "off", disabled: !editable || null, class: "ua-ctl ua-email" });
  const name = uaCtl("wa-input", { type: "text", placeholder: "Name", label: "Name", maxlength: "120", disabled: !editable || null });
  const role = uaCtl("wa-select", { label: "Role", value: "Buyer", disabled: !editable || null }, v.roles.map(r => h("wa-option", { value: r }, r)));
  const add = uaBtn("Add", { variant: "brand", size: "medium", disabled: !editable, onclick: () => { if (!String(email.value || "").trim()) { email.focus(); return; } uaChange("/api/users/add", { email: email.value, name: name.value, role: role.value || "Buyer" }, "Added"); } });
  [email, name].forEach(el => el.addEventListener("keydown", e => { if (e.key === "Enter") add.click(); }));
  const addBox = h("section", { class: "card ua-card" }, h("h2", { class: "ua-h2i" }, "Add a person", RP.kit.infoBtn(["The address they sign in to Microsoft with. They must also be allowed to sign in to the site, which an admin sets up with Microsoft sign-in."], "About adding a person")),
    h("div", { class: "ua-form" }, email, name, role, add), RPA.msg ? h("p", { class: "ua-bad", role: "alert" }, RPA.msg) : null);
  // the people, on the one table
  const people = h("section", { class: "ua-card ua-sec" }, h("h2", {}, `People (${v.people.length})`),
    v.people.length ? uaPeopleTable().node() : h("p", { class: "muted" }, "Nobody is in the list yet."));
  // what each role may do: a sheet of tick boxes (not a list of records), its first column kept in view sideways
  const roles = [...v.roles, v.assistant.name], pend = RPA.pending, nPend = Object.keys(pend).length;
  const cell = (role, p) => {
    if (role === v.assistant.name) return h("td", { class: "c" }, h("span", { class: "ua-tick", "aria-label": v.assistant.allowed.includes(p.key) ? "yes" : "no" }, v.assistant.allowed.includes(p.key) ? "✓" : "–"));
    const g = v.grid[role][p.key], k = role + "|" + p.key, on = k in pend ? pend[k] : g.allowed;
    const fixed = role === "Admin" || p.fixed;
    const box = h("wa-checkbox", { class: "ua-cb", disabled: fixed || !editable || null, checked: on || null }, h("span", { class: "ua-vh" }, `${role}: ${p.label}`)); box.checked = on;
    box.addEventListener("change", () => { if (box.checked === g.allowed) delete pend[k]; else pend[k] = box.checked; render(); });
    return h("td", { class: "c" + (on !== g.default ? " differs" : "") + (k in pend ? " pending" : ""), title: on !== g.default ? "Differs from the default" : null }, box);
  };
  const groups = ["Pages", "Actions"].map(gname => [h("tr", { class: "grp" }, h("td", { colspan: String(roles.length + 1) }, gname === "Pages" ? "Pages (to see)" : "Actions (to change)")),
    v.permissions.filter(p => p.group === gname).map(p => h("tr", {}, h("td", { class: "lbl" }, p.label, p.fixed ? h("span", { class: "muted" }, " (Admin only)") : null,
      p.unticked ? h("div", { class: "muted ua-note" }, p.unticked) : null), roles.map(r => cell(r, p))))]);
  const grid = h("section", { class: "card ua-card" }, h("div", { class: "ua-gridhead" }, h("h2", { class: "ua-h2i" }, "What each role may do", RP.kit.infoBtn([v.grid_note, h("p", {}, "Admin always has everything. A shaded box differs from the role's default. ", v.assistant.name, ": ", v.assistant.note,
      Object.keys(v.assistant.tools).length ? ` Its tools: ${Object.keys(v.assistant.tools).join(", ")}.` : "")], "About what each role may do")),
    h("div", { class: "ua-acts" }, uaBtn(nPend ? `Save ${nPend} ${nPend === 1 ? "change" : "changes"}` : "Save changes", { variant: "brand", size: "medium", disabled: !nPend || !editable, onclick: async () => {
      const changes = Object.entries(pend).map(([k, allowed]) => { const [role, permission] = k.split("|"); return { role, permission, allowed }; });
      RPA.pending = {}; await uaChange("/api/users/permissions", { changes }, `${changes.length} ${changes.length === 1 ? "change" : "changes"} saved`); } }),
      uaBtn("Discard", { size: "medium", disabled: !nPend, onclick: () => { RPA.pending = {}; render(); } }))),
    h("div", { class: "ua-scroll", tabindex: "0", role: "region", "aria-label": "What each role may do" }, h("table", { class: "ua-table ua-grid" }, h("thead", {}, h("tr", {}, h("th", { class: "lbl" }, "Permission"), roles.map(r => h("th", { class: "c" }, r)))), h("tbody", {}, groups))));
  // the record of changes, on the one table
  const log = h("section", { class: "ua-card ua-sec" }, h("h2", {}, "Record of changes"), v.audit.length ? uaRecordTable().node() : h("p", { class: "muted" }, "No changes yet."));
  fill(main, frame(...info), page(line, ignored, addBox, people, grid, log));
}
