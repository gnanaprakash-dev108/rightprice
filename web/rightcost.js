/* Right cost: every fabric costed, in one list page laid out after the PLM list screens.
   Data: /api/costs (the 1,696 purchase-order costings and the fabric list). Nothing is costed here;
   the "+" opens Cost a fabric itself, in a popup. Sections: CONFIG, STATE, UTILS, RENDER, EVENTS.
   Since 1 Dec 2026 this file is the shell (the side panel / phone bottom bar, routing, the page frame, quote alerts, the
   "+" popup, setup lists, the events and the start); CONFIG, STATE, UTILS, sheets and colours are in web/shell-base.js
   and Right cost's own screens in web/pages/rightcost-*.js (filters, table, list, suppliers, item), all loaded before it. */
"use strict";

// ================================================================== RENDER
function railActive(id) {
  const first = decodeURIComponent(location.hash.slice(1)).split("?")[0].split("/")[0] || "dashboard";
  // a page says which item it is under (RP_PAGES' rail: Purchases for the purchase history); Users and roles lights none: it is the account's
  const own = typeof RP_PAGES !== "undefined" && RP_PAGES[first] && "rail" in RP_PAGES[first] ? RP_PAGES[first].rail : undefined;
  const now = id || (own !== undefined ? own : first === "users" ? null : first === "rightcost" || first === "item" || first === "supplier" ? "costs" : first === "lib" || (CONFIG.frames[first] || [])[0] === "Prices" ? "prices" : "home");
  // on a phone New cost's popup leaves the bar in view, its tab marked (package E)
  const popupOpen = onPhone() && !!document.querySelector(".scrim[data-popup]");
  document.querySelectorAll(".rail .item").forEach(b => { const on = popupOpen ? b.dataset.id === "new" : b.dataset.id === now; b.classList.toggle("active", on); if (on) b.setAttribute("aria-current", "page"); else b.removeAttribute("aria-current"); });
  // on a phone the account's pages and its open menu light "Settings and account" (on a computer: as it always was)
  // Users and roles (the account's page) lights the account's entry on a computer too (package D)
  const av = $("#avatar"); if (av) av.classList.toggle("here", (onPhone() && (now === null || now === "profile")) || (!id && first === "users" && !onPhone()));
  // the phone's bottom bar (package E): the Account tab stands for the account's pages and its sheet, and for a page whose
  // own item is not on the bar
  const acct = $('.rail .item[data-id="account"]');
  if (acct && !popupOpen) { const lit = $(".rail .item.active"), on = onPhone() && (now === null || now === "profile" || (!!lit && lit !== acct && !lit.offsetParent));
    acct.classList.toggle("active", on); if (on) { acct.setAttribute("aria-current", "page"); if (lit && lit !== acct) { lit.classList.remove("active"); lit.removeAttribute("aria-current"); } } else acct.removeAttribute("aria-current"); }
}
function renderRail() {
  const item = it => (h("button", { type: "button", class: "item", "data-id": it.id, "aria-label": it.label, hidden: it.fly && CONFIG.flyouts[it.fly] && !CONFIG.flyouts[it.fly].groups.length ? true : null, onclick: e => {
    if (it.hash && onPhone() && (railStep() || sheetStep())) {
      // the page picked takes the open panel's (or sheet's) step in the history, so Back returns to the page before it
      closeLayers(true); railOpen(false); history.replaceState(null, "", "#" + it.hash); dispatchEvent(new HashChangeEvent("hashchange")); return;
    }
    if (it.hash) { closeLayers(); if (location.hash.slice(1) === it.hash) route(); else location.hash = "#" + it.hash; }
    else openFly(it.fly, e.currentTarget);
  }, onmouseenter: it.fly ? e => openFly(it.fly, e.currentTarget, true) : null,
    onmouseleave: () => setTimeout(() => { const f = $("#flyout"); if (openFly.hover && !f.matches(":hover") && !document.querySelector(".rail .item:hover")) { f.hidden = true; railActive(); } }, 250) },
    h("span", { class: "ico", html: svg(it.icon) }), h("span", { class: "lbl" }, it.label),
    it.fly ? null : h("span", { class: "rtip", "aria-hidden": "true" }, it.label)));
  // the panel floats beside the page: folded it shows icons, the arrow opens it to icons with their names
  const toggle = h("button", { type: "button", class: "rtoggle", id: "railToggle", onclick: () => { const open = !document.body.classList.contains("rail-open"); if (!onPhone()) store.set("railOpen", open); closeLayers(); if (onPhone()) { if (open) { railOpen(true); if (!railStep()) history.pushState({ rpRail: 1 }, "", location.href); } else foldRail(); } else railOpen(open); },
    html: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m9 6 6 6-6 6"/></svg>' });
  /* on a phone the panel is a bar of tabs at the bottom (package E, GP's choice of 30 Nov 2026, as in Mailhub): Home, Right
     cost, New cost, Prices and Account (its sheet also holds the purchase history). The two phone-only tabs are never shown
     on a computer (web/phone.css), so the side panel there is as it was. */
  const phoneTab = (id, icon, label, onclick, cls) => h("button", { type: "button", class: "item ponly" + (cls ? " " + cls : ""), "data-id": id, "aria-label": label, onclick },
    h("span", { class: "ico", html: svg(icon) }), h("span", { class: "lbl" }, label === "Settings and account" ? "Account" : label));
  const items = CONFIG.rail.map(item);
  items.splice(Math.min(2, items.length), 0, phoneTab("new", "plus", "New cost", () => { closeLayers(true); openPopup("cost"); }, "pnew"));
  items.push(phoneTab("account", "user", "Settings and account", e => openFly("profile", e.currentTarget)));
  fill($("#rail"), h("div", { class: "rhead" }, h("div", { class: "logo", html: svg("logo"), title: "RightPrice" }), h("b", { class: "lbl rname" }, "RightPrice"), toggle), h("div", { class: "grp" }, items),
    h("div", { class: "grp bottom" }, h("button", { type: "button", class: "avatar", id: "avatar", "aria-label": "Settings and account", onclick: e => openFly("profile", e.currentTarget) }, state.me.initials),
      h("button", { type: "button", class: "lbl racct", tabindex: "-1", "aria-hidden": "true", onclick: () => $("#avatar").click() }, "Settings and account")));
  railOpen(store.get("railOpen", false) && !onPhone());        // on a phone it starts folded: open, it lies over the page
  railActive();
}
function railOpen(open) { document.body.classList.toggle("rail-open", open); const t = $("#railToggle"); if (t) { t.setAttribute("aria-expanded", String(open)); t.setAttribute("aria-label", open ? "Fold the side panel" : "Open the side panel"); } }
/* On a phone (package C, allowed by GP on 30 Nov 2026 for the panel's phone behaviour only) the open panel lies over the
   page: it folds again once a page is picked and at a tap outside it; a menu of it (Prices, Settings and account) is a
   sheet across the screen (web/phone.css); on a computer nothing of this applies. */
const onPhone = phone;          // one meaning of "a phone" for the shell and Right cost: under 700 px wide or 500 px high (PHONE_Q)
// a tap beside the open panel or sheet folds it, and only that: the click it makes is not let through to the page beneath
let swallowTap = 0;
// inside or beside is decided by where the finger is, not by e.target: a touch on the dimmed strip just outside the sheet
// can be retargeted onto the sheet (GP, 30 Nov 2026, as in Mailhub; phones only)
const under = (el, e) => { if (!el || el.hidden) return false; const b = el.getBoundingClientRect();
  return b.width > 0 && b.height > 0 && e.clientX >= b.left && e.clientX < b.right && e.clientY >= b.top && e.clientY < b.bottom; };
document.addEventListener("pointerdown", e => {
  if (!onPhone()) return;
  // a sheet of its own (Sort and filter, a ⋮ menu): a touch outside its box closes it, and only that
  if (liveSheet && liveSheet.el !== $("#flyout")) { if (under(liveSheet.el, e)) return; swallowTap = Date.now() + 800; shutSheet(); return; }
  const fly = $("#flyout"), onFly = under(fly, e);
  if (!onFly && under($("#rail"), e)) { swallowTap = 0; return; }          // a new tap on the panel: its click is its own
  const flyOpen = !fly.hidden && !onFly, railIsOpen = document.body.classList.contains("rail-open") && !onFly;
  if (!flyOpen && !railIsOpen) return;
  swallowTap = Date.now() + 800;
  if (flyOpen) closeSheet();
  if (railIsOpen) foldRail();
}, true);
document.addEventListener("click", e => {
  if (!swallowTap) return;
  const late = Date.now() > swallowTap; swallowTap = 0;
  // the click of a tap beside the sheet is swallowed even where Chromium moves it onto a nearby item of the panel
  // (touch adjustment), which would open its sheet again; a tap on the panel itself cleared swallowTap above
  if (!late) { e.preventDefault(); e.stopPropagation(); }
}, true);
// a sheet (the side panel's menu on a phone) is a step in the history: Back closes it, and closing it gives the step back
const sheetStep = () => !!(history.state && history.state.rpSheet);
// on a phone the open side panel is a step in the history too (cold review of 9c19945): Back folds it and stays on the page
const railStep = () => !!(history.state && history.state.rpRail);
function foldRail() { railOpen(false); if (onPhone() && railStep() && !sheetStep()) history.back(); }
function closeSheet() { const fly = $("#flyout"); if (fly.hidden) return; if (liveSheet && liveSheet.el === fly) return shutSheet(); fly.hidden = true; railActive(); if (sheetStep()) history.back(); }
addEventListener("popstate", e => {
  if (e.state && e.state.rpSheet) return;
  if (liveSheet) return shutSheet(false);          // Back: the sheet closes, the page stays
  if (!$("#flyout").hidden && onPhone()) { $("#flyout").hidden = true; railActive(); }
});
function go(href) {
  const sheet = !$("#flyout").hidden && sheetStep();
  closeLayers(true);
  if (href === "theme:toggle") { if (sheet) history.back(); return toggleTheme(); }
  // from a phone's sheet the page picked takes the sheet's step, so Back returns to the page before it
  if (href.startsWith("#")) { if (sheet) { history.replaceState(null, "", href); route(); } else if (location.hash === href) route(); else location.hash = href; return; }
  if (href.startsWith("detail:")) { const r = state.rows.find(x => keyOf(x) === href.slice(7)); if (r) return openDetail(r); }
  location.href = href;
}
// a phone's sheet: each heading with its links in one box, so a column never parts a heading from what is under it
function phoneGroups(kids) {
  const out = []; let grp = null;
  for (const k of kids.flat(Infinity)) {
    if (!k) continue;
    if (k.classList && k.classList.contains("g")) { grp = h("div", { class: "fgrp" }, k); out.push(grp); }
    else if (grp && k.classList && !k.classList.contains("ttl") && !k.classList.contains("flyx") && !k.classList.contains("bshandle")) grp.append(k);
    else out.push(k);
  }
  return out;
}
function openFly(name, anchor, hover, keep) {
  const fly = $("#flyout");
  if (hover && onPhone()) return;          // a phone has no pointer to rest: its menus open on a tap, as a sheet
  if (!keep && !fly.hidden && openFly.last === name && !hover) {
    if (openFly.hover) { openFly.hover = false; return; }         // a click on what the pointer opened: keep it open
    closeSheet(); return;
  }
  openFly.last = name; railActive(name === "profile" ? (onPhone() ? "profile" : null) : name);
  const cfg = CONFIG.flyouts[name], kids = [], here = location.hash;
  const link = (label, href) => h("button", { type: "button", class: "lnk" + (here === href || here === encodeURI(href) ? " on" : ""), onclick: () => go(href) }, label);
  if (cfg) {
    kids.push(h("div", { class: "ttl", html: svg(cfg.icon) + `<span>${cfg.title}</span>` }));
    const unused = CONFIG.unusedGroups, showUnused = store.get("showUnused", false) && can("page:users");
    for (const [g, links] of cfg.groups) if (showUnused || !unused.includes(g)) kids.push(h("div", { class: "g" }, g), links.map(([l, href]) => link(l, href)));
    // an admin may show the setup lists the costing does not read yet (kept in this browser only)
    if (name === "prices" && can("page:users") && cfg.groups.some(([g]) => unused.includes(g)))
      kids.push(h("button", { type: "button", class: "lnk", "aria-pressed": String(showUnused), onclick: () => { store.set("showUnused", !showUnused); openFly("prices", anchor, false, true); } }, showUnused ? "Hide unused setup lists" : "Show unused setup lists"));
  }
  else if (name === "profile") {
    const named = state.me.name && state.me.name !== "Signed-in user";
    kids.push(h("div", { class: "ttl" }, h("span", {}, onPhone() ? "Account" : state.me.name)), onPhone() && named ? h("div", { class: "note" }, state.me.name) : null, state.me.email ? h("div", { class: "note" }, state.me.email) : null,
      h("div", { class: "g" }, "Settings"),
      h("div", { class: "themerow" }, h("span", { class: "themelbl", id: "themelbl" }, "Colours"), themePicker(() => openFly("profile", null, false, true))),
      can("page:prices") ? [link("Calculation settings", "#settings"), link("Rate tables", "#rates")] : null,
      canAny("page:groups", "page:purchase_files", "page:fab_library", "page:purchase_lines") ? h("div", { class: "g" }, "Purchase history") : null,      // stage 2: web/purchases.js (also the rail's Purchases)
      // in the order of the rail's Purchases menu (package D)
      can("page:purchase_files") ? link("Purchase files", "#purchase-files") : null,
      can("page:purchase_lines") ? link("Purchase lines", "#purchase-lines") : null,         // every purchase line (GP, 28 Nov 2026)
      can("page:fab_library") ? link("Fab library", "#fab-library") : null, can("page:groups") ? link("Fab groups", "#groups") : null,   // web/library.js
      h("div", { class: "g" }, "Account"), profileExtras(),
      h("button", { type: "button", class: "lnk", "data-logout": "", onclick: () => { location.href = "/.auth/logout"; } }, "Log out"));
  }
  // on a phone the menu is a sheet with its own close button, and a step in the history (Back closes it)
  if (onPhone()) kids.unshift(h("div", { class: "bshandle", "aria-hidden": "true" }), h("button", { type: "button", class: "flyx", "aria-label": "Close", onclick: () => closeSheet(), html: svg("x") }));
  const wasOpen = !fly.hidden;
  fill(fly, ...(onPhone() ? phoneGroups(kids) : kids)); fly.hidden = false;
  // a phone on its side lays the sheet out in columns; where they would run off the screen sideways (the Account sheet at
  // 664 x 390), one column that scrolls up and down instead (the combined review of 1 Dec 2026)
  if (onPhone()) { fly.classList.remove("onecol"); if (fly.scrollWidth > fly.clientWidth + 1) fly.classList.add("onecol"); }
  if (onPhone()) { fly.scrollTop = wasOpen ? fly.scrollTop : 0; fly.removeAttribute("aria-label"); sheetOpened(fly, () => { fly.hidden = true; railActive(); }); }
  else { fly.removeAttribute("role"); fly.removeAttribute("aria-modal"); fly.removeAttribute("aria-label"); }
  if (!openFly.bound) { openFly.bound = true; fly.addEventListener("mouseleave", () => { if (openFly.hover) { fly.hidden = true; railActive(); } }); }
  openFly.hover = !!hover;
}

// ------------------------------------------------------------------ pages: the address decides
const LIB_NAMES = () => CONFIG.flyouts.prices.groups.flatMap(g => g[1]).map(x => x[1]).filter(x => x.startsWith("#lib/")).map(x => x.slice(5));
function route() {
  let full = decodeURIComponent(location.hash.slice(1)) || "dashboard";
  // the earlier addresses of the costing screens open them in the popup, over the Dashboard
  if (CONFIG.popupTabs.some(t => t[0] === full.split("/")[0])) { history.replaceState(null, "", "#dashboard?new=" + full.split("/")[0]); full = "dashboard?new=" + full.split("/")[0]; }
  let [hsh, q] = full.split("?"), want = new URLSearchParams(q || "").get("new"), open = document.querySelector(".scrim[data-popup]");
  if (want && !CONFIG.popupTabs.length) { want = null; history.replaceState(null, "", "#" + hsh); }      // no screen of the popup open to this person (web/access.js)
  else if (want && !CONFIG.popupTabs.some(t => t[0] === want)) { want = "cost"; history.replaceState(null, "", "#" + hsh + "?new=cost"); }
  if (want && !open) openPopup(want, undefined, true);
  else if (!want && open) { open.remove(); load(); }
  else if (want && open && open.dataset.tab !== want) open.switchTo(want, true);
  if (route.page === hsh && (want || open)) { railActive(); return; }            // only the popup changed
  route.page = hsh;
  if (onPhone()) railOpen(false);          // a page picked on a phone: the panel folds away from over it
  const [id, ...rest] = hsh.split("/");
  document.querySelectorAll(".menu, .side, .colpanel").forEach(e => e.remove()); $("#drawer").hidden = true; $("#flyout").hidden = true;
  state.frame = null; state.library = null; state.supplier = id === "supplier" && rest.join("/") ? { key: rest.join("/"), data: state.supplier && state.supplier.key === rest.join("/") ? state.supplier.data : null } : null;
  if (id === "item") { state.detail = { key: rest.join("/"), tab: (state.detail && state.detail.key === rest.join("/") && state.detail.tab) || tabMemo(rest.join("/")) || "item", editing: false }; }
  else state.detail = null;
  if (id === "rightcost" && CLS_OF[rest[0]]) { state.cls = CLS_OF[rest[0]]; store.set("cls", state.cls); }       // #rightcost/fabric-list, #rightcost/all
  state.users = id === "users";            // Users and roles (web/access.js)
  state.page = typeof RP_PAGES !== "undefined" && RP_PAGES[id] ? { id, arg: rest.join("/") } : null;      // stage 2: web/purchases.js; the Fab library: web/library.js
  if (id === "lib" && LIB_NAMES().includes(rest.join("/"))) state.library = { name: rest.join("/"), page: 0, size: 20 };
  else if (CONFIG.frames[id]) state.frame = hsh;
  else if (id !== "rightcost" && id !== "item" && !state.supplier && !state.users && !state.page) { state.frame = "dashboard"; if (hsh !== "dashboard") history.replaceState(null, "", "#dashboard"); }
  $("#main").className = "main" + (state.frame ? " fixed framepage" : !state.detail && !state.library && !state.supplier && !state.users && !state.page ? " fixed listpage" : "");
  railActive(); render();
  if (id !== "rightcost") scrollTo(0, 0);          // a page opened (a fabric, a supplier...) starts at its top, wherever the list was
  if (state.supplier) loadSupplier();
  if (state.users) loadUsers();
  if (state.page) RP_PAGES[state.page.id].enter(state.page);
  if ((id === "rightcost" || id === "item") && state.rows.length) loadNegos();
  document.title = (state.users ? "Users and roles" : state.frame ? CONFIG.frames[state.frame.split("/")[0]][1] : state.library ? state.library.name : state.supplier ? (state.supplier.data ? state.supplier.data.name : "Supplier") : state.page ? RP_PAGES[state.page.id].title(state.page) : state.detail ? rest.join("/").split("|").pop() : CONFIG.appName) + " - RightPrice";
}
const newCostButton = () => tipOn(h("button", { type: "button", class: "fab", onclick: () => openPopup("cost") }, h("span", { html: svg("plus") }), "New cost"), "Create cost, bulk upload, compare, negotiation pack");

// ------------------------------------------------------------------ the pages of the shell (web/pages/*.js)
/* A page registered with RP.page() (web/pages/common.js says how) is drawn under its heading: the crumb, the title, its
   section's tabs and New cost. The page itself is in its own box, which scrolls while the heading stays; asked for again
   at the same address, it keeps what it shows. A page that names a section is added at the end of that section's tabs. */
for (const p of Object.values(RP.pages)) if (!p.popup && !CONFIG.frames[p.id]) { CONFIG.frames[p.id] = [p.section, p.title]; if (CONFIG.sections[p.section] && p.tab !== false) CONFIG.sections[p.section].push(p.id); }        // tab: false: under its section, reached from another page
// the Prices tabs in the order of the side panel's Prices menu (package D: the strip and the menu list them alike)
{ const order = CONFIG.flyouts.prices.groups.flatMap(g => g[1]).map(x => x[1].slice(1)); const at = k => { const i = order.indexOf(k); return i < 0 ? 999 : i; };
  CONFIG.sections.Prices.sort((a, b) => at(a) - at(b)); }
function renderPage(main) {
  const [id, ...rest] = state.frame.split("/"), [section, title] = CONFIG.frames[id], inSection = CONFIG.sections[section] || [];
  // a page that is not a tab of its own (Create cost checks: parent "settings") lights its parent's tab, and the phone's
  // drop-down lists it under its parent
  const parent = RP.pages[id] && RP.pages[id].parent, tabOn = inSection.includes(id) ? id : parent || id;
  const picks = inSection.includes(id) || !parent ? inSection : inSection.flatMap(k => k === parent ? [k, id] : [k]);
  const tabs = inSection.length ? h("div", { class: "tabs", role: "tablist" }, inSection.map(k => h("button", { type: "button", role: "tab", class: "tab" + (k === tabOn ? " on" : ""), "aria-selected": String(k === tabOn), onclick: () => { location.hash = "#" + k; } }, CONFIG.frames[k][1]))) : null;
  // on a phone the section's pages are a drop-down with whole names, not a strip cut mid-word (web/phone.css shows one or the other)
  const pick = inSection.length > 1 ? h("select", { class: "tabpick", "aria-label": (section || "Section") + ": pages", onchange: e => { location.hash = "#" + e.target.value; } },
    picks.map(k => h("option", { value: k, selected: k === id || null }, CONFIG.frames[k][1]))) : null;
  const head = h("div", { class: "framehead" }, h("div", { class: "crumb" }, h("a", { href: "#dashboard", "aria-label": "Home", html: svg("home", 'width="12" height="12"') }), section && section !== "Home" ? ["\u00A0\u203A\u00A0", section] : section === "Home" && id !== "dashboard" ? ["\u00A0\u203A\u00A0", h("a", { href: "#dashboard" }, "Dashboard")] : null, "\u00A0\u203A\u00A0", h("span", {}, title)),
    h("div", { class: "tabsrow" }, h("div", {}, h("div", { class: "headrow" }, h("h1", { class: "title", style: "cursor:default" }, title)), tabs, pick), newCostButton()));
  const old = main.querySelector(":scope > .pgbox");
  $("#selbar").hidden = true;
  if (old && old.dataset.address === state.frame && main.firstElementChild && main.firstElementChild.classList.contains("framehead")) main.firstElementChild.replaceWith(head);
  else {
    const box = h("div", { class: "pgbox", "data-address": state.frame });
    fill(main, head, box);
    if (RP.pages[id]) RP.show(id, rest.join("/"), box, { freshMeta: true });
    else fill(box, h("div", { class: "empty" }, "This page could not be loaded: its file is missing from web/pages/."));
  }
  const on = main.querySelector(".tab.on"); if (on) on.scrollIntoView({ block: "nearest", inline: "nearest" });
}
// what a page may ask of the shell
RP.shell = { toast, go: hash => { location.hash = "#" + hash; }, showAlerts, alertsChanged: () => loadAlerts(), listChanged: () => { load(); loadAlerts(); }, popup: (tab, r) => openPopup(tab, r) };

// the class of costings shown is in the address: #rightcost (purchase orders), #rightcost/fabric-list, #rightcost/all
const CLS_SLUG = { "Purchase orders": "", "Fabric list": "fabric-list", "*": "all" }, CLS_OF = { "fabric-list": "Fabric list", "all": "*", "purchase-orders": "Purchase orders" };
function clsAddress() {
  const [base, q] = location.hash.slice(1).split("?"), want = "rightcost" + (CLS_SLUG[state.cls] ? "/" + CLS_SLUG[state.cls] : "");
  if (base.split("/")[0] === "rightcost" && decodeURIComponent(base) !== want) { history.replaceState(null, "", "#" + want + (q ? "?" + q : "")); route.page = want; }
}
function render() {
  const main = $("#main");
  if (!pageOk()) return noPage(main);          // a page this person's role may not see (the server refuses its data too)
  if (state.users) return renderUsers(main);
  if (state.frame) return renderPage(main);
  if (state.library) return renderLibrary(main);
  if (state.supplier) return renderSupplier(main);
  if (state.page) return RP_PAGES[state.page.id].render(main);
  if (state.detail) return renderDetail(main);
  clsAddress();
  const mod = CONFIG.modules.costs, rows = filtered(), cls = mod.classes.find(c => c[0] === state.cls) || mod.classes[0];
  const crumbs = h("div", { class: "crumb" }, h("a", { href: "#dashboard", html: svg("home", 'width="12" height="12"') }), "\u00A0\u203A\u00A0", CONFIG.appName, "\u00A0\u203A\u00A0", h("span", {}, cls[1]));
  const title = h("button", { type: "button", class: "title", "aria-haspopup": "menu", onclick: e => menu(e.currentTarget, mod.classes.map(([k, label]) => ({ label: `${label} (${k === "*" ? state.rows.length : state.counts[k] || 0})`, on: k === state.cls, run: () => { state.cls = k; store.set("cls", k); state.selection.clear(); rerunWithSkeleton(); } }))) },
    CONFIG.appName, h("span", { class: "caret" }, "▾"));
  const tabs = h("div", { class: "tabs", role: "tablist" }, mod.tabs.map(([k, label]) => h("button", { type: "button", role: "tab", class: "tab" + (state.tab === k ? " on" : ""), "aria-selected": String(state.tab === k), onclick: () => { state.tab = k; render(); } }, label)));
  fill(main, crumbs, h("div", { class: "tabsrow" }, h("div", {}, h("div", { class: "headrow" }, title, h("span", { class: "headsub" }, cls[1] + (state.updating ? " · being brought up to date (a minute or two after a change; the figures shown are the last worked out)" : ""))), tabs), newCostButton()), toolbar(rows), chipsRow(rows), state.tab === "items" ? body(rows) : state.tab === "suppliers" ? suppliersTab(rows) : h("div", { class: "empty" }, "No records to view"));
  renderSelbar();
}

// ------------------------------------------------------------------ quote alerts: the count on the rail, the column and the filter
function showAlerts() { state.cls = "Fabric list"; store.set("cls", state.cls); state.filters = { has_alert: ["Yes"] }; state.saved = "Default"; state.tab = "items"; state.search.active = null; state.search.text = ""; if (decodeURIComponent(location.hash.slice(1)).split("?")[0] !== "rightcost") location.hash = "#rightcost"; else rerunWithSkeleton(); }
function paintBadge() {
  const b = document.querySelector('.rail .item[data-id="costs"]'); if (!b) return;
  b.querySelectorAll(".badge").forEach(e => e.remove());
  const n = state.alerts.count;
  b.setAttribute("aria-label", n ? `Right cost, ${n} quote ${n === 1 ? "alert" : "alerts"} to look at` : "Right cost");
  if (n) b.append(h("span", { class: "badge", title: `${n} newly quoted ${n === 1 ? "fabric needs" : "fabrics need"} a look: above the range against should-cost, sums off, a repeated order, or far below should-cost` }, n > 99 ? "99+" : String(n)));
}
async function loadAlerts() {
  await RPA.ready; if (!canAny("page:rightcost", "page:dashboard")) return;
  try {
    const a = await (await fetch("/api/alerts")).json(), wasAll = JSON.stringify(state.alerts.all);
    state.alerts = a; paintBadge();
    if (wasAll !== JSON.stringify(a.all) && !state.frame && !state.library && !state.supplier && !document.querySelector(".grid td.edit select, .grid td.edit input")) render();
  } catch (e) { /* the next look will try again */ }
}
async function markSeen(ids, undo) {
  try {
    const res = await fetch("/api/alerts/seen", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ids, undo: !!undo }) });
    if (!res.ok) throw new Error(res.statusText);
    state.alerts = await res.json(); paintBadge(); toast(`${undo ? "Brought back" : "Marked seen"}: ${ids.length}`); state.selection.clear(); render();
  } catch (e) { toast(e.message, false); }
}
async function loadNegos(always) {
  await RPA.ready; if (!can("page:rightcost")) return;
  try {
    const ng = await (await fetch("/api/negotiations")).json(), was = JSON.stringify(state.negos);
    state.negos = ng.items || {}; state.negoKinds = ng.kinds || state.negoKinds;
    if ((always || was !== JSON.stringify(state.negos)) && !state.frame && !state.library && !document.querySelector(".grid td.edit select, .grid td.edit input")) render();
  } catch (e) { /* the next look will try again */ }
}

// ------------------------------------------------------------------ the "+" popup: create cost, bulk upload, compare, negotiation pack
/* One window over the page with the four costing screens as tabs (web/pages/cost.js, bulk.js, compare.js, pack.js),
   drawn in the popup's own box. They share what is open (RP.state), so a fabric opened from the list in Bulk upload
   carries on in Create cost. Each opening starts afresh. */
function popupHash(tab) { return "#" + (decodeURIComponent(location.hash.slice(1)).split("?")[0] || "dashboard") + (tab ? "?new=" + tab : ""); }
function openPopup(tab = "cost", r = null, fromAddress = false) {
  closeLayers();
  document.querySelectorAll(".scrim[data-popup]").forEach(e => e.remove());
  if (!fromAddress) history.pushState({ popup: tab }, "", popupHash(tab));          // Back closes the popup
  RP.fresh();
  const box = h("div", { class: "pgbox" }, h("div", { class: "pg" }, h("p", { class: "empty" }, "Loading...")));
  const close = () => { if (history.state && history.state.popup) history.back(); else { history.replaceState(null, "", popupHash(null)); s.remove(); load(); } };
  const tabs = h("div", { class: "ptabs", role: "tablist" });
  const mark = id => { s.dataset.tab = id; tabs.querySelectorAll(".ptab").forEach(b => { const on = b.dataset.tab === id; b.classList.toggle("on", on); b.setAttribute("aria-selected", String(on)); }); };
  const switchTo = (id, fromAddr) => {
    if (RP.pages[id]) RP.show(id, "", box, { inPopup: true, tab: t => switchTo(t) });
    else fill(box, h("div", { class: "empty" }, "This tab could not be loaded: its file is missing from web/pages/."));
    mark(id); if (!fromAddr) history.replaceState(history.state, "", popupHash(id));
  };
  const note = r ? h("span", { class: "pnote" }, `${r.code}${r.source === "Purchase orders" ? ": a purchase order (its price was paid); Add to list copies it into the fabric list" : ""}`) : null;
  const pop = h("div", { class: "popup", role: "dialog", "aria-modal": "true", "aria-label": "New cost" },
    h("div", { class: "ph" }, h("h2", {}, "New cost"), h("div", { class: "ptabwrap" }, tabs), note, ib("x", "Close", close)), box);
  const s = h("div", { class: "scrim", onmousedown: e => { if (e.target === s) close(); } }, pop);
  s.dataset.popup = "1"; s.dataset.tab = tab; s.switchTo = switchTo; s.close = close;
  $("#layer").append(s); railActive();
  // first what this person may use (web/access.js) and the rate master's lists, read afresh: a fabric opened from Right
  // cost needs the lists to find its yarns, and a yarn added by someone else since shows without a reload
  (async () => {
    try { if (RP.known()) await RP.known(); } catch (e) { /* asked again by web/access.js */ }
    if (!s.isConnected) return;
    // not let in, or no screen of the popup open to this role: no popup, and nothing asked of the server (the page says why)
    if (shutOut() || !CONFIG.popupTabs.length) { s.remove(); history.replaceState(null, "", popupHash(null)); return; }
    try { await RP.loadMeta(); } catch (e) { /* the tab says the rate master could not be read */ }
    if (!s.isConnected) return;
    let now = s.dataset.tab;                       // the address may have moved to another tab meanwhile
    if (!CONFIG.popupTabs.some(t => t[0] === now)) now = (CONFIG.popupTabs[0] || ["cost"])[0];
    for (const [id, label] of CONFIG.popupTabs) tabs.append(h("button", { type: "button", role: "tab", class: "ptab", "data-tab": id, onclick: () => switchTo(id) }, label));
    if (tab === "cost" && r !== undefined && RP.cost && RP.state.meta) RP.cost.open(r ? r.choices : null, r && r.source === "Fabric list" ? r.id : null);
    switchTo(now, fromAddress && s.dataset.tab === now);
  })();
}
const openCostPopup = r => can("page:cost") ? openPopup("cost", r || null) : toast(`Your role (${RPA.me.role}) may not use Create cost`, false);

// ------------------------------------------------------------------ Library: setup lists (kept in this browser)
function libSeed(name) {
  if (name === "Suppliers") return [...new Set(state.rows.map(r => r.supplier).filter(Boolean))].sort().map(n => ({ name: n, active: true }));
  if (name === "Material Contents") return ["100% cotton", "Poly cotton", "Linen"].map(n => ({ name: n, active: true }));
  if (name === "Constructions") return [...new Set(state.rows.map(r => r.weave).filter(Boolean))].sort().map(n => ({ name: n, active: true }));
  if (name === "Units of measurement") return ["Metre", "Kilogram", "Yard"].map(n => ({ name: n, active: true }));
  return [];
}
function renderLibrary(main) {
  const L = state.library, saved = state.libs[L.name], base = () => JSON.parse(JSON.stringify(saved || libSeed(L.name)));
  const rows = L.draft || (L.draft = base());
  const pages = Math.max(1, Math.ceil(rows.length / L.size)); L.page = Math.min(L.page, pages - 1);
  const shown = rows.slice(L.page * L.size, (L.page + 1) * L.size);
  const clean = x => x.map(r => ({ name: r.name, active: r.active }));
  const changed = JSON.stringify(clean(rows)) !== JSON.stringify(clean(base()));
  const crumbs = h("div", { class: "crumb" }, h("a", { href: "#dashboard", html: svg("home", 'width="12" height="12"') }), "\u00A0\u203A\u00A0", "Prices", "\u00A0\u203A\u00A0", h("span", {}, L.name));
  const tools = h("div", { class: "toolbar" },
    h("button", { type: "button", class: "btn fill", disabled: !changed || null, onclick: () => { state.libs[L.name] = clean(rows).filter(r => r.name.trim()); store.set("libs", state.libs); L.draft = null; toast("Saved"); render(); } }, "Save"),
    h("button", { type: "button", class: "btn line", onclick: () => { rows.push({ name: "", active: true }); L.page = Math.ceil(rows.length / L.size) - 1; render(); const ins = document.querySelectorAll(".libname"); if (ins.length) ins[ins.length - 1].focus(); } }, "Add"),
    h("button", { type: "button", class: "btn line", disabled: !rows.some(r => r.picked) || null, onclick: () => { L.draft = rows.filter(r => !r.picked); render(); } }, "Delete"),
    h("span", { class: "spacer" }), h("span", { class: "count" }, `${rows.length} ${rows.length === 1 ? "entry" : "entries"}${changed ? " · unsaved changes" : ""}`));
  const table = h("table", { class: "grid", style: { width: "100%" } }, h("thead", {}, h("tr", {}, h("th", { style: { width: "40px" } }, ""), h("th", {}, "Name"), h("th", { style: { width: "90px" } }, "Active"))),
    h("tbody", {}, shown.length ? shown.map(r => {
      const pick = h("input", { type: "checkbox", class: "cb", "aria-label": "Select " + (r.name || "new entry") }); pick.checked = !!r.picked; pick.addEventListener("change", () => { r.picked = pick.checked; render(); });
      const name = h("input", { type: "text", class: "libname", value: r.name, "aria-label": "Name" }); name.addEventListener("change", () => { r.name = name.value; render(); });
      const act = h("input", { type: "checkbox", class: "cb", "aria-label": "Active" }); act.checked = r.active; act.addEventListener("change", () => { r.active = act.checked; render(); });
      return h("tr", { class: r.picked ? "picked" : null }, h("td", {}, pick), h("td", {}, name), h("td", {}, act));
    }) : h("tr", {}, h("td", { colspan: "3", class: "empty" }, "No records to view"))));
  const pager = h("div", { class: "toolbar", style: "justify-content:flex-end" },
    h("button", { type: "button", class: "btn", "aria-label": "Previous page", disabled: L.page === 0 || null, onclick: () => { L.page--; render(); } }, "‹"),
    h("span", { class: "count" }, `Page ${L.page + 1} of ${pages}`),
    h("button", { type: "button", class: "btn", "aria-label": "Next page", disabled: L.page >= pages - 1 || null, onclick: () => { L.page++; render(); } }, "\u00A0\u203A\u00A0"),
    [20, 50, 100].map(n => h("button", { type: "button", class: "btn" + (L.size === n ? " fill" : ""), onclick: () => { L.size = n; L.page = 0; render(); } }, String(n))));
  fill(main, crumbs, h("div", { class: "tabsrow" }, h("div", { class: "headrow" }, h("h1", { class: "title", style: "cursor:default" }, L.name)), newCostButton()),
    h("p", { style: "color:var(--text2);font-size:11px" }, "A setup list kept in this browser. RightPrice's costing does not read it yet."), tools, table, pager);
  $("#selbar").hidden = true;
}
async function whoAmI() {
  // Azure's sign-in answers /.auth/me with the signed-in person's claims; off Azure there is none
  if (/^(localhost|127\.|0\.0\.0\.0)/.test(location.hostname)) return;      // no sign-in when run on this computer
  try {
    const r = await fetch("/.auth/me", { credentials: "same-origin" }); if (!r.ok) return;
    const d = await r.json(), u = Array.isArray(d) ? d[0] : null; if (!u) return;
    const claim = t => ((u.user_claims || []).find(c => c.typ === t || c.typ.endsWith("/" + t)) || {}).val;
    const name = claim("name") || u.user_id || "", email = claim("preferred_username") || claim("emailaddress") || u.user_id || "";
    const parts = name.replace(/@.*/, "").split(/[\s._-]+/).filter(Boolean);
    state.me = { name: name || "Signed-in user", email, initials: (parts.length > 1 ? parts[0][0] + parts[parts.length - 1][0] : (parts[0] || "RP").slice(0, 2)).toUpperCase() };
    renderRail();
  } catch (e) { /* not on Azure: keep the default */ }
}

addEventListener("keydown", e => {
  if (e.key === "Escape") { const pop = document.querySelector(".scrim"); if (pop) { if (pop.dataset.popup) pop.close(); else if (pop.classList.contains("pdlg") && history.state && history.state.rpPop) history.back(); else pop.remove(); return; } closeLayers(); }
  // Ctrl+F finds in the list when the list is what is in view; everywhere else it is the browser's own find
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "f" && !state.detail && !state.frame && !state.library && !state.supplier && !state.users && !document.querySelector(".scrim")) {
    const s = $("#search"); if (s && s.offsetParent) { e.preventDefault(); s.focus(); } }
});
// the address follows the page: #item/<source|code> is a fabric's detail page; Back returns to the list
addEventListener("hashchange", route);
const catchUp = () => { if (!document.hidden && !state.frame && !state.library && !state.supplier && state.rows.length && !document.querySelector(".scrim")) { loadNegos(); if (!Object.keys(state.pending).length) loadItems(); } };
const alertsUp = () => { if (!document.hidden) loadAlerts(); };
addEventListener("focus", alertsUp); setInterval(alertsUp, 30000);
addEventListener("focus", catchUp); document.addEventListener("visibilitychange", catchUp); setInterval(catchUp, 30000);
// a phone: the page scrolls as a whole, and brings in the next rows near its end; turning the phone or resizing past 600 px
// draws the page for its new width (cards first on a phone, unless a view was chosen there)
const onList = () => !state.detail && !state.frame && !state.library && !state.supplier && !state.users && !state.page && state.tab === "items" && state.rows.length;
addEventListener("scroll", () => { if (phone() && onList() && innerHeight + scrollY > document.documentElement.scrollHeight - 300) more(state.inView || 0); }, { passive: true });
PHONE_Q.addEventListener("change", () => { state.view = viewFirst(); document.querySelectorAll(".colpanel").forEach(e => e.remove()); if (!state.frame && !state.page) render(); });
addEventListener("beforeunload", e => { if (Object.keys(state.pending).length) { e.preventDefault(); e.returnValue = ""; } });

async function load() {
  await RPA.ready; if (!can("page:rightcost")) return;           // a role without Right cost has no costings to load
  try {
    const res = await fetch("/api/costs");
    if (!res.ok) throw new Error((await res.json().catch(() => ({}))).detail || `the server answered ${res.status} ${res.statusText || ""}`.trim());
    const [d, ng] = await Promise.all([res.json(), fetch("/api/negotiations").then(x => x.json()).catch(() => ({ items: {}, kinds: [] }))]);
    if (!d || !Array.isArray(d.rows)) throw new Error("the costings came back incomplete");
    state.loadError = null;
    state.negos = ng.items || {}; state.negoKinds = ng.kinds || [];
    state.rows = d.rows; state.counts = d.counts; state.updating = !!d.updating;      // the rows last worked out, while new ones are
    clearTimeout(load.t); if (!d.ready) load.t = setTimeout(load, 4000);       // the verdicts are worked out in the background
    if (!state.counts[state.cls] && state.cls !== "*") state.cls = state.counts["Purchase orders"] ? "Purchase orders" : "Fabric list";
    if (!state.frame) render();
    if (state.supplier && !d.ready) loadSupplier();
  } catch (err) { state.loadError = err.message || String(err); state.signedOut = err.name === "SignedOut"; if (shutOut() || !state.frame) render(); }
}
if (new URLSearchParams(location.search).get("from") === "rightcost") history.replaceState(null, "", "/" + (location.hash || "#rightcost"));     // the earlier address /rightcost
applyTheme(); renderRail(); route(); load(); loadAlerts(); whoAmI(); loadItems();
