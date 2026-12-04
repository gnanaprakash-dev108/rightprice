/* Users and roles (stage 3 of the rebuild): who may use RightPrice, and what each role may do.
   /api/me says what this person may do, and the shell hides what they may not use. The server is what enforces it: it
   refuses every request the person's role does not allow, whatever the page shows.
   The admin page (#users, reached from the user icon's menu) adds people, changes their role, switches them off, and
   changes what each role may do; every change is kept in the record at the foot of the page.
   Loaded before rightcost.js; it uses that file's helpers (h, fill, toast, svg, state, render) only when called. */
"use strict";

const RPA = { me: null, retrying: false, view: null, error: null, pending: {}, msg: "", orig: null };
let meKnown;
RPA.ready = new Promise(resolve => { meKnown = resolve; });       // the shell's own data waits for this: no call a role may not make
const can = perm => !RPA.me || (RPA.me.allowed || []).includes(perm);
const canAny = (...perms) => perms.some(can);
// which permission each page of the shell, and each costing screen of the "New cost" popup, needs
const PAGE_NEEDS = { dashboard: "page:dashboard", yarn: "page:prices", cotton: "page:prices", rates: "page:prices", ratecard: "page:prices",
  settings: "page:prices", costsheets: "page:costsheets", intake: "do:edit_rates", rightcost: "page:rightcost", item: "page:rightcost", supplier: "page:rightcost", suppliers: "page:rightcost", users: "page:users", freight: "page:prices", blendyarns: "page:prices",
  group: "page:groups", groups: "page:groups", samples: "page:groups", "purchase-files": "page:purchase_files",       // stage 2: web/purchases.js
  "fab-library": "page:fab_library",                                                           // the Fab library: web/library.js
  "purchase-lines": "page:purchase_lines", fx: "page:prices",          // every purchase line (web/purchases.js); Prices > Exchange rates (web/pages/fx.js)
  forecast: "page:forecast", budget: "page:forecast",                                          // stage 6: web/pages/forecast.js
  "cost-checks": "do:edit_rates",
  uploads: "page:list", plan: "page:plan_purchases", meeting: "page:rightcost", club: "page:rightcost",   // part F2.5: web/pages/rightcost-nego.js                 // part F2: Right cost > Uploads, Purchases > Plan purchases                                    // Create cost checks (web/pages/costchecks.js): admin, rates editor                                        // stage 6: web/pages/forecast.js
  audit: "page:users", errors: "page:users", switches: "page:users", health: "page:users" };   // part F0: web/pages/admin.js                                    // Create cost checks (web/pages/costchecks.js): admin, rates editor                                        // stage 6: web/pages/forecast.js
const TAB_NEEDS = { cost: "page:cost", compare: "page:cost", pack: "page:pack" };
const ACTION_TABS = { "Create cost": "cost", "Compare": "compare", "Negotiation pack": "pack" };
const ACTION_NEEDS = { "Upload quotes": "do:upload", "Uploads": "page:list" };        // part F2: Right cost's ⋮ actions

async function loadMe() {
  let me = null;
  try { const r = await fetch("/api/me"); if (r.ok) me = await r.json(); }
  catch (e) { if (e.name === "SignedOut") { RPA.signedOut = true; RPA.retrying = false; render(); clearTimeout(loadMe.t); loadMe.t = setTimeout(loadMe, 5000); return; } /* asked again below */ }      // signed out: the bar says so, not "the database"
  // the database slow or unreachable (or no answer at all): say so and ask again; never take it for "not let in"
  if (!me || (me.permissions_on && !me.let_in && me.why_kind === "database")) {
    RPA.retrying = true; render(); clearTimeout(loadMe.t); loadMe.t = setTimeout(loadMe, 5000); return;
  }
  RPA.retrying = false; RPA.signedOut = false; RPA.me = me;
  applyMenus(); render(); meKnown();
}
function applyMenus() {
  // the menus offer only what this person may use: the Prices links, the tabs above a page, the popup's screens, the list's ⋮ actions
  const mod = CONFIG.modules.costs, flys = CONFIG.flyouts;
  if (!RPA.orig) RPA.orig = { groups: Object.fromEntries(Object.entries(flys).map(([k, f]) => [k, f.groups])), popupTabs: CONFIG.popupTabs, sections: Object.assign({}, CONFIG.sections), moreActions: mod.moreActions };
  const o = RPA.orig, pageOkFor = id => !PAGE_NEEDS[id] || can(PAGE_NEEDS[id]);
  for (const [k, f] of Object.entries(flys)) {
    f.groups = o.groups[k].map(([g, links]) => [g, links.filter(([, href]) => !href.startsWith("#") || pageOkFor(href.slice(1)))]).filter(([, links]) => links.length);
    // a rail item whose menu offers this person nothing is not shown (Purchases for a role without the purchase history)
    const b = document.querySelector(`.rail .item[data-id="${k}"]`); if (b) b.hidden = !f.groups.length;
  }
  CONFIG.popupTabs = o.popupTabs.filter(([id]) => can(TAB_NEEDS[id]));
  for (const sec of Object.keys(o.sections)) CONFIG.sections[sec] = o.sections[sec].filter(pageOkFor);
  mod.moreActions = o.moreActions.filter(a => (!ACTION_TABS[a] || can(TAB_NEEDS[ACTION_TABS[a]])) && (!ACTION_NEEDS[a] || can(ACTION_NEEDS[a])));
}
function pageNeed() {
  const id = state.users ? "users" : state.page ? state.page.id : state.frame ? state.frame.split("/")[0] : state.supplier ? "supplier" : state.detail ? "item" : "rightcost";
  return id ? PAGE_NEEDS[id] : null;
}
// not let in at all (the server serves the shell without asking the database, then refuses every call for data):
// every page says why, in the server's words
const shutOut = () => !!(RPA.me && RPA.me.permissions_on && !RPA.me.let_in);
function pageOk() { if (!RPA.me || shutOut()) return false; const need = pageNeed(); return !need || can(need); }
function noPage(main) {
  $("#selbar").hidden = true;
  // who this is not known yet: the page's grey outline while asking; the shared error design while the server does not
  // answer (package E follow-up), still asking again by itself every few seconds
  if (!RPA.me) {
    if (RPA.signedOut) return fill(main, h("div", { class: "ua-nopage" }, RP.kit.signedOutState()));          // PR 45: not the database, not offline
    if (!RPA.retrying) return fill(main, h("div", { class: "ua-nopage" }, waitShape()));
    const off = navigator.onLine === false;          // no connection at all (package C): not the database's fault
    return fill(main, h("div", { class: "ua-nopage" }, RP.kit.emptyState({ error: true, icon: off ? "offline" : "alert",
      title: off ? "You're offline" : "The database is slow or unreachable",
      line: off ? "This page has not been kept on this phone or computer yet. It opens by itself when you're back online."
        : "RightPrice is trying again every few seconds; this page opens by itself when it answers.",
      button: ["Try again", () => { clearTimeout(loadMe.t); loadMe(); }] })));
  }
  if (shutOut()) {
    const me = RPA.me, k = me.why_kind;
    const title = k === "sign_in" ? "Sign in first" : k === "person" ? (/switched off/.test(me.why || "") ? "Your access is switched off" : "You have not been given access yet")
      : "RightPrice cannot let you in just now";
    // a way out only when the refusal is about who the person is
    const link = k === "sign_in" ? h("a", { href: "/.auth/login/aad?post_login_redirect_uri=/" }, "Sign in")
      : k === "person" ? h("a", { href: "/.auth/logout" }, "Sign out, to sign in with another account") : null;
    return fill(main, h("div", { class: "empty ua-nopage" }, h("b", {}, title), h("p", {}, me.why || ""), link ? h("p", {}, link) : null));
  }
  fill(main, h("div", { class: "crumb" }, h("a", { href: "#dashboard", html: svg("home", 'width="12" height="12"') })),
    h("div", { class: "empty ua-nopage" }, h("b", {}, "This page is not open to your role"), h("p", {},
      `Your role (${(RPA.me && RPA.me.role) || "none"}) may not use it. Ask an admin if you need to.`)));
}
// the grey outline of the page being opened (RP.kit.skeleton; Right cost's own rows)
function waitShape() {
  if (state.frame) return RP.kit.skeleton(state.frame.split("/")[0]);
  if (!state.detail && !state.supplier && !state.page && !state.users) return skeletonRows();
  return RP.kit.skeleton("page");
}
function profileExtras() {
  // under the user icon: the role, and the admin page for those who may see it
  const me = RPA.me; if (!me) return [];
  return [me.permissions_on && me.role ? h("div", { class: "note" }, "Role: " + me.role + (me.from_setting ? " (from the app setting)" : "")) : null,
    can("page:users") ? h("button", { type: "button", class: "lnk", onclick: () => go("#users") }, "Users and roles") : null,
    // part F0 (web/pages/admin.js): the change record, the error log, the feature switches, the database's health
    ...(can("page:users") ? [["Change record", "#audit"], ["Error log", "#errors"], ["Feature switches", "#switches"], ["Database health", "#health"]]
      .map(([t, a]) => h("button", { type: "button", class: "lnk", onclick: () => go(a) }, t)) : []),
    // admins: "Show block names" (web/pages/blocks.js, docs/BLOCKS.md)
    window.RP_BLOCKS ? RP_BLOCKS.menuEntry(() => openFly("profile", null, false, true)) : null];
}

// ------------------------------------------------------------------ the admin page
const uaWhen = iso => { if (!iso) return ""; const d = new Date(iso); return isNaN(d) ? String(iso) : d.toLocaleString("en-IN", { day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" }); };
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
    RPA.view = d; RPA.error = null;
  } catch (e) { RPA.view = null; RPA.error = e.message; }
  if (state.users) render();
}
async function uaChange(path, body, done) {
  try { await uaPost(path, body); RPA.msg = ""; toast(done); }
  catch (e) { RPA.msg = e.message; toast(e.message, false); }
  await loadUsers();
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
function renderUsers(main) {
  $("#selbar").hidden = true;
  const v = RPA.view, crumbs = h("div", { class: "crumb" }, h("a", { href: "#dashboard", html: svg("home", 'width="12" height="12"') }), " › ", "Settings and account", " › ", h("span", {}, "Users and roles"));
  const head = h("div", { class: "headrow" }, h("h1", { class: "title", style: "cursor:default" }, "Users and roles"));
  // the technical part (app settings, the deployment notes) is for an admin, folded under "Details"
  const details = (...kids) => h("details", { class: "howfold" }, h("summary", {}, "Details for an admin"), kids.map(k => typeof k === "string" ? h("p", {}, k) : k));
  if (!v && RPA.error === "off") return fill(main, crumbs, head, h("div", { class: "ua-card warn" },
    h("p", {}, h("b", {}, "Users and roles is switched off. "), "Everyone who signs in may use every page, so nobody can be added or given a role here yet."),
    h("p", {}, "To switch it on, an admin names the first admins in the web app's settings; from then on only the people added on this page get in."),
    details(h("p", {}, "In Azure, open the web app's settings and add the app setting ", h("code", {}, "RIGHTPRICE_ADMINS"), " with the first admins' sign-in addresses, separated by commas; then restart the app. The deployment guide's section “Users and roles” has the steps."))));
  if (!v) return fill(main, crumbs, head, h("div", { class: "empty" }, RPA.error || "Loading…"));
  const editable = v.permissions_on, me = (RPA.me && RPA.me.email) || "";
  const status = h("div", { class: "ua-card" + (editable ? "" : " warn") },
    editable ? [h("p", {}, h("b", {}, "Permissions are on. "), "Nobody can use RightPrice until they are added here. The server checks every request against the person's role, whatever the screens show."),
      h("p", {}, "Always Admin, named in the web app's settings: ", h("b", {}, v.setting_admins.join(", ") || "(no address)"), ". Add yourself below as Admin too, so you stay an admin if that setting is changed."),
      v.setting_ignored.length ? h("p", { class: "ua-bad" }, `Not read as an e-mail address in that setting, so ignored: ${v.setting_ignored.join(", ")}`) : null]
      : [h("p", {}, h("b", {}, "Users and roles is switched off. "), "Until it is on, RightPrice cannot tell an admin from anyone else, so nothing can be changed on this page: what is shown is how it will start.")],
    h("p", { class: "muted" }, v.marks_note),
    details(editable ? h("p", {}, "The always-admins are listed in the web app's settings in Azure, in the app setting ", h("code", {}, "RIGHTPRICE_ADMINS"), ".")
      : h("p", {}, "In Azure, open the web app's settings and add the app setting ", h("code", {}, "RIGHTPRICE_ADMINS"), " with the first admins' sign-in addresses, separated by commas; then restart the app."),
      "The deployment guide's section “Users and roles” has the steps."));
  // add a person
  const email = h("input", { type: "email", placeholder: "name@company.com", "aria-label": "E-mail address", autocomplete: "off", disabled: !editable || null });
  const name = h("input", { type: "text", placeholder: "Name", "aria-label": "Name", maxlength: "120", disabled: !editable || null });
  const role = h("select", { "aria-label": "Role", disabled: !editable || null }, v.roles.map(r => h("option", {}, r))); role.value = "Buyer";
  const add = h("button", { type: "button", class: "btn fill", disabled: !editable || null, onclick: () => { if (!email.value.trim()) { email.focus(); return; } uaChange("/api/users/add", { email: email.value, name: name.value, role: role.value }, "Added"); } }, "Add");
  [email, name].forEach(el => el.addEventListener("keydown", e => { if (e.key === "Enter") add.click(); }));
  const addBox = h("div", { class: "ua-card" }, h("h2", {}, "Add a person"), h("p", { class: "muted" }, "The address they sign in to Microsoft with. They must also be allowed to sign in to the site, which an admin sets up with Microsoft sign-in."),
    h("div", { class: "ua-form" }, email, name, role, add), RPA.msg ? h("p", { class: "ua-bad", role: "alert" }, RPA.msg) : null);
  // the people
  const lastAdmin = v.admins_in_list.length === 1 ? v.admins_in_list[0] : null;
  const swipe = h("p", { class: "ua-swipe" }, "Swipe the table sideways for the rest.");
  const people = h("div", { class: "ua-card" }, h("h2", {}, `People (${v.people.length})`), v.people.length ? swipe.cloneNode(true) : null,
    v.people.length ? h("div", { class: "ua-scroll" }, h("table", { class: "ua-table" }, h("thead", {}, h("tr", {}, ["E-mail", "Name", "Role", "Access", "Added", "Last change"].map(t => h("th", {}, t)))),
      h("tbody", {}, v.people.map(p => {
        const sel = h("select", { "aria-label": "Role of " + p.email, disabled: !editable || null }, v.roles.map(r => h("option", {}, r))); sel.value = p.role;
        sel.addEventListener("change", () => uaChange("/api/users/change", { email: p.email, role: sel.value }, `${p.email} is now ${sel.value}`));
        const nm = h("input", { type: "text", value: p.name, maxlength: "120", "aria-label": "Name of " + p.email, disabled: !editable || null });
        nm.addEventListener("change", () => uaChange("/api/users/change", { email: p.email, name: nm.value }, "Name saved"));
        const sw = h("button", { type: "button", class: "btn line ua-sm", disabled: !editable || (p.active && p.email === lastAdmin) || null, title: p.active && p.email === lastAdmin ? "The last admin in the list stays on" : null, onclick: async () => {
          if (!(await confirmBox(p.active ? `Switch ${p.email} off?` : `Switch ${p.email} on?`, p.active ? "They can no longer open RightPrice until an admin switches them on again. Nothing of theirs is removed." : "They can open RightPrice again, with their role.", p.active ? "Switch off" : "Switch on", { danger: p.active }))) return;
          uaChange("/api/users/change", { email: p.email, active: !p.active }, `${p.email} switched ${p.active ? "off" : "on"}`); } }, p.active ? "Switch off" : "Switch on");
        return h("tr", { class: p.active ? null : "off" }, h("td", {}, p.email, p.email === me ? h("span", { class: "muted" }, " (you)") : null), h("td", {}, nm),
          h("td", {}, sel, v.setting_admins.includes(p.email) && p.role !== "Admin" ? h("div", { class: "muted" }, "Admin while in the app setting") : null),
          h("td", {}, h("span", { class: "ua-state" }, p.active ? "On" : "Switched off"), " ", sw), h("td", { class: "muted" }, uaWhen(p.added_at), p.added_by ? h("div", {}, "by " + p.added_by) : null),
          h("td", { class: "muted" }, p.changed_at ? [uaWhen(p.changed_at), h("div", {}, "by " + p.changed_by)] : ""));
      })))) : h("p", { class: "muted" }, "Nobody is in the list yet."));
  // what each role may do
  const roles = [...v.roles, v.assistant.name], pend = RPA.pending, nPend = Object.keys(pend).length;
  const cell = (role, p) => {
    if (role === v.assistant.name) return h("td", { class: "c" }, h("span", { class: "ua-tick", "aria-label": v.assistant.allowed.includes(p.key) ? "yes" : "no" }, v.assistant.allowed.includes(p.key) ? "✓" : "–"));
    const g = v.grid[role][p.key], k = role + "|" + p.key, on = k in pend ? pend[k] : g.allowed;
    const fixed = role === "Admin" || p.fixed;
    const box = h("input", { type: "checkbox", class: "cb", "aria-label": `${role}: ${p.label}`, disabled: fixed || !editable || null }); box.checked = on;
    box.addEventListener("change", () => { if (box.checked === g.allowed) delete pend[k]; else pend[k] = box.checked; render(); });
    return h("td", { class: "c" + (on !== g.default ? " differs" : "") + (k in pend ? " pending" : ""), title: on !== g.default ? "Differs from the default" : null }, box);
  };
  const groups = ["Pages", "Actions"].map(gname => [h("tr", { class: "grp" }, h("td", { colspan: String(roles.length + 1) }, gname === "Pages" ? "Pages (to see)" : "Actions (to change)")),
    v.permissions.filter(p => p.group === gname).map(p => h("tr", {}, h("td", { class: "lbl" }, p.label, p.fixed ? h("span", { class: "muted" }, " (Admin only)") : null,
      p.unticked ? h("div", { class: "muted ua-note" }, p.unticked) : null), roles.map(r => cell(r, p))))]);
  const grid = h("div", { class: "ua-card" }, h("h2", {}, "What each role may do"),
    h("p", {}, v.grid_note), h("p", { class: "muted" }, "Admin always has everything. A shaded box differs from the role's default. ", v.assistant.name, ": ", v.assistant.note,
      Object.keys(v.assistant.tools).length ? ` Its tools: ${Object.keys(v.assistant.tools).join(", ")}.` : ""),
    swipe.cloneNode(true), h("div", { class: "ua-scroll" }, h("table", { class: "ua-table ua-grid" }, h("thead", {}, h("tr", {}, h("th", {}, ""), roles.map(r => h("th", { class: "c" }, r)))), h("tbody", {}, groups))),
    h("div", { class: "ua-acts" }, h("button", { type: "button", class: "btn fill", disabled: !nPend || !editable || null, onclick: async () => {
      const changes = Object.entries(pend).map(([k, allowed]) => { const [role, permission] = k.split("|"); return { role, permission, allowed }; });
      RPA.pending = {}; await uaChange("/api/users/permissions", { changes }, `${changes.length} ${changes.length === 1 ? "change" : "changes"} saved`); } }, nPend ? `Save ${nPend} ${nPend === 1 ? "change" : "changes"}` : "Save changes"),
      h("button", { type: "button", class: "btn", disabled: !nPend || null, onclick: () => { RPA.pending = {}; render(); } }, "Discard")));
  // the record of changes
  const log = h("div", { class: "ua-card" }, h("h2", {}, "Record of changes"), v.audit.length ? h("div", { class: "ua-scroll" }, h("table", { class: "ua-table" }, h("thead", {}, h("tr", {}, ["When", "Who", "What"].map(t => h("th", {}, t)))),
    h("tbody", {}, v.audit.map(a => h("tr", {}, h("td", { class: "muted nowrap" }, uaWhen(a.at)), h("td", {}, a.who), h("td", {}, auditWords(a))))))) : h("p", { class: "muted" }, "No changes yet."));
  fill(main, crumbs, head, status, addBox, people, grid, log);
}
addEventListener("DOMContentLoaded", loadMe);
// back online while the page waits for the server: ask at once (package E follow-up)
addEventListener("online", () => { if (RPA.retrying) { clearTimeout(loadMe.t); loadMe(); } });      // after rightcost.js has run: its menus and render() exist then
