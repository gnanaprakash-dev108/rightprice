/* Users and roles (stage 3 of the rebuild): who may use RightPrice, and what each role may do.
   /api/me says what this person may do, and the shell hides what they may not use. The server is what enforces it: it
   refuses every request the person's role does not allow, whatever the page shows.
   The admin page (#users, Users and roles) is web/pages/users.js (one block per page, GP, 7 Dec 2026).
   Loaded before rightcost.js; it uses that file's helpers (h, fill, toast, svg, state, render) only when called. */
"use strict";

const RPA = { me: null, retrying: false, view: null, error: null, pending: {}, msg: "", orig: null };
let meKnown;
RPA.ready = new Promise(resolve => { meKnown = resolve; });       // the shell's own data waits for this: no call a role may not make
const can = perm => !RPA.me || (RPA.me.allowed || []).includes(perm);
const canAny = (...perms) => perms.some(can);
// IA v3 part E7: Rates and settings (rates, ratecard, freight, settings below) opens with its own permission, page:rates
// (BE-Access); Market prices with page:prices. Written out, as check_server reads it.
// which permission each page of the shell, and each costing screen of the "New cost" popup, needs; a list: any one of them;
// { all: [...] }: every one of them
const PAGE_NEEDS = { dashboard: "page:dashboard", yarn: "page:prices", cotton: "page:prices", market: "page:prices", rates: "page:rates", ratecard: "page:rates",
  settings: "page:rates", costsheets: "page:costsheets", intake: ["do:edit_rates", "page:forecast"], rightcost: "page:rightcost", item: "page:rightcost", supplier: "page:rightcost", suppliers: "page:rightcost", users: "page:users", freight: "page:rates",
  // IA v3 part D5, D6: the Bring in tabs of Cotton prices and Exchange rates: { all: [...] } needs every one of them (they read
  // their list page's addresses and return to it, so page:prices as well as do:edit_rates; the first named is the one
  // check_server reads their calls under)
  "cotton-in": { all: ["page:prices", "do:edit_rates"] }, "fx-in": { all: ["page:prices", "do:edit_rates"] },
  // (Yarn prices' Bring in prices, intake above: do:edit_rates for its three ways in, or page:forecast for Data sources and Our
  // mills' prices, part D8; the first named is the one check_server reads its calls under)
  group: "page:groups", groups: "page:groups", samples: "page:groups", "purchase-files": "page:purchase_files",       // stage 2: web/pages/purchases-*.js
  "fab-library": "page:fab_library",                                                           // the Fab library: web/pages/purchases-fab-library.js
  "order-groups": "page:purchase_lines",          // Purchases › Order › Order group (web/pages/purchases-order-groups.js)
  "purchase-lines": "page:purchase_lines", fx: "page:prices",          // every purchase line (web/pages/purchases-lines.js); Market prices > Exchange rates (web/pages/fx.js)
  forecast: "page:forecast", budget: "page:forecast",                                          // stage 6: web/pages/forecast.js
  "cost-checks": "do:edit_rates",
  uploads: "page:list", plan: "page:plan_purchases", meeting: "page:rightcost", club: "page:rightcost",   // part F2.5: web/pages/rightcost-meeting.js, rightcost-club.js                 // part F2: Right cost > Quote uploads, Purchases > Plan purchases                                    // Create cost checks (web/pages/costchecks.js): admin, rates editor                                        // stage 6: web/pages/forecast.js
  audit: "page:users", errors: "page:users", switches: "page:users", health: "page:users" };   // part F0: web/pages/admin-*.js                                    // Create cost checks (web/pages/costchecks.js): admin, rates editor                                        // stage 6: web/pages/forecast.js
// pages open to anyone let in, with no permission of their own (their addresses are open to anyone let in too; the
// checks hold them to it): Claude connections (web/pages/connections.js, BE-Connect)
const OPEN_PAGES = ["connections", "all-uploads"];          // and the Uploads page (IA v3 part H4: anyone let in; each sees their own)
// the New cost popup's tabs (IA v3 part G2), and the Negotiation pack's popup of its own
const TAB_NEEDS = { cost: "page:cost", bulk: "do:upload", compare: "page:cost", pack: "page:pack" };
const ACTION_TABS = { "Create cost": "cost", "Compare": "compare", "Negotiation pack": "pack" };
const ACTION_NEEDS = { "Upload quotes": "do:upload", "Uploads": "page:list", "Quote uploads": "page:list" };        // part F2: Right cost's ⋮ actions
const needMet = need => !need || (Array.isArray(need) ? need.some(can) : need.all ? need.all.every(can) : can(need));
// whether this person may open a page of the shell (the menus, a section's tabs)
const pageOpen = id => needMet(PAGE_NEEDS[id]);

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
  dispatchEvent(new CustomEvent("rp-me", { detail: me }));          // the person is known: the bell's dot asks once (FE-Notifications)
}
function applyMenus() {
  // the menus offer only what this person may use (IA v3 part B9): the menus' links, a section's tabs (drawn through
  // pageOpen), the popup's screens, the list's ⋮ actions; a menu with nothing to offer is hidden, on a phone's bar too
  const mod = CONFIG.modules.costs, flys = CONFIG.flyouts;
  if (!RPA.orig) RPA.orig = { groups: Object.fromEntries(Object.entries(flys).map(([k, f]) => [k, f.groups])), popupTabs: CONFIG.popupTabs, moreActions: mod.moreActions };
  const o = RPA.orig;
  // a link to a section (its first tab's address) is offered when any of its tabs is open to this person
  const linkOk = id => { const sec = Object.entries(CONFIG.sections).find(([, s]) => s.tabs[0][0] === id);
    return sec && typeof sectionTabs === "function" ? sectionTabs(sec[0]).some(t => !(t[2] && t[2].soon)) : pageOpen(id); };
  for (const [k, f] of Object.entries(flys)) {
    f.groups = o.groups[k].map(([g, links]) => [g, links.filter(([, href]) => !href.startsWith("#") || linkOk(href.slice(1)))]).filter(([, links]) => links.length);
    // a rail item whose menu offers this person nothing is not shown (Purchases for a role without the purchase history)
    const b = document.querySelector(`.rail .item[data-id="${k}"]`); if (b) b.hidden = !f.groups.length;
  }
  // the panel's foot: an item with a need of its own (the bell: page:prices) only for a role that has it
  for (const it of CONFIG.foot) { const b = document.querySelector(`.rail .item[data-id="${it.id}"]`); if (b && it.need) b.hidden = !can(it.need); }
  // Home and Right cost show only to whoever may open their page; a role Home is closed to opens on its first menu
  for (const it of CONFIG.rail) if (it.page) { const b = document.querySelector(`.rail .item[data-id="${it.id}"]`); if (b) b.hidden = !pageOpen(it.page); }
  if (state.frame === "dashboard" && !pageOpen("dashboard") && typeof route === "function") { route.page = null; route(); }
  CONFIG.popupTabs = o.popupTabs.filter(([id]) => can(TAB_NEEDS[id]));
  mod.moreActions = o.moreActions.filter(a => (!ACTION_TABS[a] || can(TAB_NEEDS[ACTION_TABS[a]])) && (!ACTION_NEEDS[a] || can(ACTION_NEEDS[a])));
}
function pageNeed() {
  const id = state.users ? "users" : state.page ? state.page.id : state.frame ? state.frame.split("/")[0] : state.supplier ? "supplier" : state.detail ? "item" : "rightcost";
  return id ? PAGE_NEEDS[id] : null;
}
// not let in at all (the server serves the shell without asking the database, then refuses every call for data):
// every page says why, in the server's words
const shutOut = () => !!(RPA.me && RPA.me.permissions_on && !RPA.me.let_in);
function pageOk() { if (!RPA.me || shutOut()) return false; return needMet(pageNeed()); }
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
    // Claude's own sign-in (BE-Connect): everyone let in sees their own connections (with Users and roles on)
    me.permissions_on && me.let_in && OPEN_PAGES.includes("connections") ? h("button", { type: "button", class: "lnk", onclick: () => go("#connections") }, "Claude connections") : null,
    // part F0 (web/pages/admin-*.js): the change record, the error log, the feature switches, the database's health
    ...(can("page:users") ? [["Change record", "#audit"], ["Error log", "#errors"], ["Feature switches", "#switches"], ["Database health", "#health"]]
      .map(([t, a]) => h("button", { type: "button", class: "lnk", onclick: () => go(a) }, t)) : []),
    // admins: "Show block names" (web/pages/blocks.js, docs/BLOCKS.md)
    window.RP_BLOCKS ? RP_BLOCKS.menuEntry(() => openFly("profile", null, false, true)) : null];
}

addEventListener("DOMContentLoaded", loadMe);
// back online while the page waits for the server: ask at once (package E follow-up)
addEventListener("online", () => { if (RPA.retrying) { clearTimeout(loadMe.t); loadMe(); } });      // after rightcost.js has run: its menus and render() exist then
