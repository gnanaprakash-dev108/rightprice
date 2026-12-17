/* Right cost: every fabric costed, in one list page laid out after the PLM list screens.
   Data: /api/costs (the fabric list; part F1, 1 Dec 2026: the purchases are on Purchases and the supplier pages). Nothing is costed here;
   "+ New cost" opens Create cost itself, in a popup. Sections: CONFIG, STATE, UTILS, RENDER, EVENTS.
   Since 1 Dec 2026 this file is the shell (the side panel / phone bottom bar, routing, the page frame, quote alerts, the
   New cost popup, the events and the start); CONFIG, STATE, UTILS, sheets and colours are in web/shell-base.js
   and Right cost's own screens in web/pages/rightcost-*.js (filters, table, list, suppliers, item), all loaded before it.
   IA v3 (GP, 9 Dec 2026, parts B and C): the slim navy side panel that opens over the page on hover (no toggle), the menus
   Home, Right cost, Market prices, Rates and settings, Purchases, Menu › Section › Tab on every page, the old addresses
   opening their new place, the phone's bottom bar with Right cost raised in the centre. */
"use strict";

// ================================================================== RENDER
/* ------------------------------------------------------------------ where a page sits (Menu › Section › Tab)
   placeOf(id): { menu, key (the section), title (the section's, or the tab's own: { own: true }), tab (the tab lit), label (that tab's) } for a page of a
   section in CONFIG.sections; an old page still registered (CONFIG.moved) sits in its new address's section; any other
   page names its own menu (RP.page's rail, or its section: "Purchases", "Right cost", "Home"). */
const SECTION_MENU = { Home: "home", "Right cost": "costs", Purchases: "purchases", "Market prices": "market", "Rates and settings": "rates" };
function placeOf(id) {
  for (const [key, sec] of Object.entries(CONFIG.sections)) {
    const t = sec.tabs.find(x => x[0] === id);
    if (t) return { menu: sec.menu, key, title: t[2] && t[2].own ? t[1] : sec.title, tab: id, label: t[1], doc: t[2] && t[2].doc, own: !!(t[2] && t[2].own) };
  }
  const mv = CONFIG.moved.find(m => m[0] === id), to = mv && mv[1]("");
  if (to) { const p = placeOf(to.split("/")[0]); if (p && p.key) return Object.assign({}, p, { label: RP.pages[id] ? RP.pages[id].title : p.label }); }
  const p = RP.pages[id] || (typeof RP_PAGES !== "undefined" && RP_PAGES[id]) || null;
  return p ? { menu: p.rail || SECTION_MENU[p.section] || null, key: null, title: p.title, tab: id, label: p.title } : null;
}
// who may open a page of the shell (web/access.js pageOpen) and whether it is there to open
const tabOpen = id => !!RP.pages[id] && (typeof pageOpen !== "function" || pageOpen(id));
// a section's tabs this person sees: the pages registered and open to them, and the ones not built yet (Coming soon)
function sectionTabs(key) {
  const sec = CONFIG.sections[key]; if (!sec) return [];
  const real = sec.tabs.filter(([id, , o]) => !(o && o.soon) && tabOpen(id));
  return real.length ? sec.tabs.filter(([id, , o]) => (o && o.soon) || tabOpen(id)) : [];
}
// a section's address: its first tab this person may open
const sectionHref = key => { const t = sectionTabs(key).find(x => !(x[2] && x[2].soon)); return t ? "#" + t[0] : null; };

/* ------------------------------------------------------------------ "Coming soon" (CLAUDE.md rule 5: never a badge)
   A feature not built yet says Coming soon only when it is hovered or clicked: a small dark bubble under it. */
function soonOn(el, words) {
  const text = words || "Coming soon";
  el.dataset.soon = text;
  el.setAttribute("aria-disabled", "true");
  const show = () => { if (!el.isConnected) return; tip.textContent = text; tip.classList.add("soontip"); tip.hidden = false; const r = el.getBoundingClientRect();
    tip.style.left = Math.max(8, Math.min(r.left, innerWidth - tip.offsetWidth - 8)) + "px"; tip.style.top = (r.bottom + 6) + "px"; };
  const hide = () => { tip.hidden = true; tip.classList.remove("soontip"); };
  el.addEventListener("mouseenter", () => { if (!NO_HOVER.matches) show(); });
  el.addEventListener("mouseleave", hide);
  el.addEventListener("blur", hide);
  el.addEventListener("click", e => { e.preventDefault(); e.stopPropagation(); show(); clearTimeout(soonOn.t); soonOn.t = setTimeout(hide, 2500); });
  return el;
}

/* ------------------------------------------------------------------ the side panel
   A computer (IA v3 part C; GP, 10 Dec 2026): a navy panel flush to the screen's edge, folded 48 px (icons), open 232 px (icon and name),
   lying over the page (the page never moves). No toggle: the pointer resting on the folded panel opens it, leaving folds it; Tab
   into it opens it, Escape folds it; on a touch screen a first tap opens it, the next tap opens the page. The page you are
   on: an aqua pill. A phone: the bar at the foot (web/phone.css), Home · Prices · Right cost (raised centre) · Rates ·
   Purchases; the initials at the top right open the account sheet. */
// which menu a page is under: its own (placeOf), Purchases for the purchase history, Right cost for a fabric; Users and
// roles and the other account pages light none (they are the account's); the Uploads page lights the Uploads icon at the foot
const ACCOUNT_PAGES = ["users", "audit", "errors", "switches", "health", "connections"];
function menuOf(first) {
  if (ACCOUNT_PAGES.includes(first)) return null;
  if (first === "all-uploads") return "uploads";
  if (first === "item") return /^Purchase orders\|/.test(decodeURIComponent(location.hash.slice(1)).split("/").slice(1).join("/")) ? "purchases" : "costs";
  if (first === "rightcost") return "costs";
  if (first === "supplier" || first === "suppliers" || purchPlace(first)) return "purchases";
  const p = placeOf(first);
  return p && p.menu ? p.menu : "home";
}
function railActive(id) {
  const first = decodeURIComponent(location.hash.slice(1)).split("?")[0].split("/")[0] || "dashboard";
  const now = id || menuOf(first);
  document.querySelectorAll(".rail .item").forEach(b => { const on = b.dataset.id === now; b.classList.toggle("active", on); if (on) b.setAttribute("aria-current", "page"); else b.removeAttribute("aria-current"); });
  // the account's entry lit on its own page (Users and roles) and while its menu is open
  const av = $("#avatar"); if (av) av.classList.toggle("here", id === "profile" || (!id && first === "users"));
}
const RAIL_CARET = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m9 6 6 6-6 6"/></svg>';
function renderRail() {
  const item = it => {
    const b = h("button", { type: "button", class: "item" + (it.fly ? " hasfly" : ""), "data-id": it.id, "aria-label": it.label, "aria-haspopup": it.fly ? "menu" : null,
      hidden: (it.fly && CONFIG.flyouts[it.fly] && !CONFIG.flyouts[it.fly].groups.length) || (it.page && typeof pageOpen === "function" && !pageOpen(it.page)) ? true : null,          // a menu that offers this person nothing, or a page closed to them (part B9)
      onclick: e => {
        if (railTapOpens(e)) return;
        // a phone's Prices opens Market prices' Dashboard, not its menu (GP, 17 Dec 2026, stage 3: its tab row leads on)
        const hash = it.hash || (onPhone() && it.phoneHash && (typeof pageOpen !== "function" || pageOpen(it.phoneHash)) ? it.phoneHash : null);
        if (hash && onPhone() && sheetStep()) {
          if (holdFor("#" + hash)) return;
          // the page picked takes the open sheet's step in the history, so Back returns to the page before it
          closeLayers(true); history.replaceState(null, "", "#" + hash); dispatchEvent(new HashChangeEvent("hashchange")); return;
        }
        if (hash) { closeLayers(); railFold(); if (location.hash.slice(1) === hash) route(); else location.hash = "#" + hash; }
        else { openFly.event = e; openFly(it.fly, e.currentTarget); }
      },
      onmouseenter: it.fly ? e => { if (document.body.classList.contains("rail-open")) railAim(e.currentTarget, () => openFly(it.fly, e.currentTarget, true)); } : null },
      h("span", { class: "ico", html: svg(it.icon) }), h("span", { class: "lbl" }, it.short ? [h("span", { class: "lng" }, it.label), h("span", { class: "sht" }, it.short)] : it.label),          // the phone bar says the short word (Prices, Rates)
      it.fly ? h("span", { class: "caret", html: RAIL_CARET }) : null);
    return b;
  };
  // the foot: Uploads (a page), Downloads (not built: one line when clicked), Notifications (part I's sheet, when it is there)
  const footItem = it => {
    const b = h("button", { type: "button", class: "item foot", "data-id": it.id, "aria-label": it.label, hidden: it.need && !can(it.need) ? true : null,
      onclick: e => {
        if (railTapOpens(e)) return;
        if (it.soon) return footNote(e.currentTarget, it.label, it.soon);
        if (it.notify) return openNotifications(e.currentTarget);
        closeLayers(); railFold(); if (location.hash.slice(1) === it.hash) route(); else location.hash = "#" + it.hash;
      } },
      h("span", { class: "ico", html: svg(it.icon) }, it.id === "uploads" ? h("span", { class: "ring", "aria-hidden": "true" }) : null), h("span", { class: "lbl" }, it.label));
    return b;
  };
  const items = CONFIG.rail.map(item);
  fill($("#rail"),
    h("div", { class: "rhead" }, h("div", { class: "logo", "aria-hidden": "true" }, "R"), h("b", { class: "lbl rname" }, "RightPrice")),
    h("div", { class: "grp menus" }, items),
    h("div", { class: "grp bottom" }, CONFIG.foot.map(footItem),
      h("div", { class: "acctrow" }, h("button", { type: "button", class: "avatar", id: "avatar", "aria-label": "Profile: your account and settings", onclick: e => { if (railTapOpens(e)) return; openFly("profile", e.currentTarget); } }, state.me.initials),
        h("button", { type: "button", class: "lbl racct", tabindex: "-1", "aria-hidden": "true", onclick: () => $("#avatar").click() }, "Profile"))));
  railWire();
  uploadsRing();
  railActive();
}
// a touch screen that is not a phone (a tablet): the first tap on the folded panel opens it; the next tap opens the page
function railTapOpens(e) {
  if (onPhone() || !NO_HOVER.matches || document.body.classList.contains("rail-open")) return false;
  railUnfold(); return true;
}
function railUnfold() { if (!onPhone()) document.body.classList.add("rail-open"); }
function railFold() { railFold.at = Date.now(); railPin(null); railAim.cancel(); document.body.classList.remove("rail-open"); const f = $("#flyout"); if (f && !f.hidden && !onPhone()) { f.hidden = true; railActive(); } footNoteGone(); }
/* The menus beside the side panel (GP, 17 Dec 2026, "Market prices like a trading app"): a menu opens beside the item that
   opened it, touching the panel's edge; the pointer leaving waits RAIL_CLOSE before it closes; a menu clicked open stays open
   (pinned) until a click elsewhere or Esc; and on the way from an item to its menu the pointer may cross other items without
   closing or swapping the menu (the safe triangle, as Amazon's menus do it: railAim). The keyboard and the phone's bar are as
   they were. */
const RAIL_CLOSE = 400;          // ms the pointer may be off the panel and its menu before they close
// the menu clicked open (its name), or null: kept open until a click outside the panel and the menu, or Esc
function railPin(name) { railPin.on = name || null; }
// the safe triangle: the pointer's last places over the panel; while it is heading for the open menu (inside the triangle
// from where it was to the menu's near corners), an item it crosses waits (AIM_WAIT) before it swaps or closes the menu, and
// does so only if the pointer has stopped there
const AIM_WAIT = 300;
const railTrail = [];
addEventListener("mousemove", e => { railTrail.push([e.clientX, e.clientY]); if (railTrail.length > 4) railTrail.shift(); }, { passive: true });
function towardFly() {
  const fly = $("#flyout");
  if (!fly || fly.hidden || onPhone() || railTrail.length < 2) return false;
  const r = fly.getBoundingClientRect(), [px, py] = railTrail[0], [x, y] = railTrail[railTrail.length - 1];
  if (x >= r.left) return false;
  // the triangle from where the pointer was to the menu's top-left and bottom-left corners (with a little slack)
  const a = [px, py], b = [r.left, r.top - 20], c = [r.left, r.bottom + 20];
  const side = (p, q, t) => (t[0] - q[0]) * (p[1] - q[1]) - (p[0] - q[0]) * (t[1] - q[1]);
  const d1 = side([x, y], a, b), d2 = side([x, y], b, c), d3 = side([x, y], c, a);
  return !((d1 < 0 || d2 < 0 || d3 < 0) && (d1 > 0 || d2 > 0 || d3 > 0)) && x > px - 1;
}
// do(): what the item the pointer reached does (open its menu, or close the open one); at once, unless the pointer is on its
// way to the open menu, or the menu is pinned (then nothing: a click on the item still does what a click does)
function railAim(item, act) {
  railAim.cancel();
  if (railPin.on) return;
  if (!towardFly()) return act();
  const at = railTrail[railTrail.length - 1];
  railAim.t = setTimeout(() => {
    railAim.t = null;
    const now = railTrail[railTrail.length - 1];
    if (item.matches(":hover") && !$("#flyout").matches(":hover")) { if (now === at || !towardFly()) act(); else railAim(item, act); }
  }, AIM_WAIT);
}
railAim.cancel = () => { clearTimeout(railAim.t); railAim.t = null; };
// the panel and its pop-up are one place for the pointer and the keyboard: it folds once both are left
const RAIL_PAUSE = 180;          // ms the pointer rests on the folded panel before it opens
function railWire() {
  const rail = $("#rail"), fly = $("#flyout");
  if (rail.dataset.wired) return; rail.dataset.wired = "1";
  // the keyboard's focus keeps it open; the focus a mouse click leaves on an item does not (leaving folds it, part C2)
  const ae = () => document.activeElement, within = () => rail.contains(ae()) || fly.contains(ae());
  const inside = () => (!!railPin.on && !fly.hidden) || rail.matches(":hover") || fly.matches(":hover") || (within() && ae().matches(":focus-visible")) || !!document.querySelector(".footnote:hover");
  const later = () => { clearTimeout(railWire.t); railWire.t = setTimeout(() => { if (!onPhone() && !inside()) { if (within()) ae().blur(); railFold(); } }, RAIL_CLOSE); };
  // the pointer opens it after a short pause on it (GP, 10 Dec 2026), never on a quick pass over it; the menu under the
  // pointer then opens its pop-up, as if just hovered
  const soon = () => {
    if (railWire.o) return;
    railWire.o = setTimeout(() => {
      railWire.o = null;
      if (onPhone() || !rail.matches(":hover") || document.body.classList.contains("rail-open")) return;
      railUnfold();
      const b = rail.querySelector(".item.hasfly:hover"); if (b) b.dispatchEvent(new MouseEvent("mouseenter"));
    }, RAIL_PAUSE);
  };
  const notSoon = () => { clearTimeout(railWire.o); railWire.o = null; };
  rail.addEventListener("mouseenter", () => { if (!NO_HOVER.matches) { clearTimeout(railWire.t); soon(); } });
  // folded by a click with the pointer still on it: moving the pointer opens it again, with no need to leave and come back
  rail.addEventListener("mousemove", () => { if (!NO_HOVER.matches && !onPhone() && !document.body.classList.contains("rail-open") && Date.now() - (railFold.at || 0) > 300) { clearTimeout(railWire.t); soon(); } });
  // an item with no pop-up of its own, hovered, closes the pop-up that is open
  // (GP, 17 Dec 2026) not while the pointer is on its way to the menu, nor while the menu is pinned
  rail.addEventListener("mouseover", e => { const b = e.target.closest(".item"); if (b && !b.classList.contains("hasfly") && !fly.hidden && !onPhone()) railAim(b, () => { if (!railPin.on) { fly.hidden = true; railActive(); } }); });
  rail.addEventListener("mouseleave", () => { notSoon(); later(); });
  fly.addEventListener("mouseenter", () => { clearTimeout(railWire.t); railAim.cancel(); });
  fly.addEventListener("mouseleave", () => { if (!onPhone()) later(); });
  // a touch screen focuses on the tap itself (Android Chrome): there only the keyboard's focus opens it, so the first tap does
  rail.addEventListener("focusin", e => { if (NO_HOVER.matches && !e.target.matches(":focus-visible")) return; clearTimeout(railWire.t); railUnfold(); });
  rail.addEventListener("focusout", () => setTimeout(() => { if (!onPhone() && !inside()) railFold(); }, 0));
  fly.addEventListener("focusout", () => setTimeout(() => { if (!onPhone() && !inside()) railFold(); }, 0));
  rail.addEventListener("keydown", e => { if (e.key === "Escape" && !onPhone()) { e.stopPropagation(); railFold(); if (document.activeElement && rail.contains(document.activeElement)) document.activeElement.blur(); } });
  fly.addEventListener("keydown", e => { if (e.key === "Escape" && !onPhone()) { e.stopPropagation(); railPin(null); const at = rail.querySelector(`.item[data-id="${openFly.last}"]`); fly.hidden = true; railActive(); if (at) at.focus(); } });
  // a pinned menu: Esc anywhere closes it
  document.addEventListener("keydown", e => { if (e.key === "Escape" && railPin.on && !onPhone() && !rail.contains(e.target) && !fly.contains(e.target)) railFold(); });
  // a tap anywhere else on a touch screen folds it; a click anywhere else closes a pinned menu
  document.addEventListener("pointerdown", e => { if (!onPhone() && (document.body.classList.contains("rail-open") || railPin.on) && !rail.contains(e.target) && !fly.contains(e.target) && !e.target.closest(".footnote")) railFold(); }, true);
  // Back or Forward (or any change of address) folds a pinned menu: the page it was opened on is gone
  addEventListener("hashchange", () => { if (railPin.on && !onPhone()) railFold(); });
}
// Downloads (not built): one line, shown when clicked, to the right of the panel (open or folded), so it never covers the
// panel's names nor the Notifications under it
function footNote(anchor, title, words) {
  footNoteGone();
  const n = h("div", { class: "footnote", role: "status" }, h("b", {}, title), h("p", {}, words));
  if (onPhone()) { closeLayers(true); return bottomSheet(title, h("p", { class: "footnote-words" }, words)); }
  document.body.append(n);
  const r = anchor.getBoundingClientRect(), rail = $("#rail").getBoundingClientRect();
  const open = parseFloat(getComputedStyle(document.body).getPropertyValue("--rail-open")) || rail.width;
  n.style.left = (Math.max(rail.right, rail.left + open) + 8) + "px"; n.style.top = Math.max(8, Math.min(r.top - 8, innerHeight - n.offsetHeight - 8)) + "px";
  setTimeout(() => addEventListener("pointerdown", function off(e) { if (!n.contains(e.target) && !anchor.contains(e.target)) { n.remove(); removeEventListener("pointerdown", off, true); } }, true), 0);
  return n;
}
function footNoteGone() { document.querySelectorAll(".footnote").forEach(e => e.remove()); }
/* Notifications (part I): the bell opens the Notifications sheet that web/pages registers as window.RP_NOTIFY = { open(anchor) }
   (FE-Notifications). Until it is there, the bell says what is coming, when clicked. */
function openNotifications(anchor) {
  if (window.RP_NOTIFY && typeof RP_NOTIFY.open === "function") { if (!onPhone()) railFold(); return RP_NOTIFY.open(anchor); }
  return footNote(anchor, "Notifications", "Coming soon: yarn prices at 7 AM on this device.");
}
// the Uploads icon's ring fills while one of this person's uploads is In Progress (part H calls RP.shell.uploadsBusy(true/false))
let uploadsBusyNow = false;
function uploadsRing() { const b = document.querySelector('.rail .item[data-id="uploads"]'); if (b) { b.classList.toggle("busy", uploadsBusyNow); b.setAttribute("aria-label", uploadsBusyNow ? "Uploads: one of yours is being read" : "Uploads"); } }
/* On a phone the side panel's menus (Market prices, Rates and settings, Purchases, the account) open as one kind of sheet
   from the bottom edge (package E); on a computer none of that applies. */
const onPhone = phone;          // one meaning of "a phone" for the shell and Right cost: under 700 px wide or 500 px high (PHONE_Q)
// a tap beside the open sheet closes it, and only that: the click it makes is not let through to the page beneath
let swallowTap = 0;
// inside or beside is decided by where the finger is, not by e.target: a touch on the dimmed strip just outside the sheet
// can be retargeted onto the sheet (GP, 30 Nov 2026, as in Mailhub; phones only)
const under = (el, e) => { if (!el || el.hidden) return false; const b = seenBox(el);          // a Web Awesome sheet: its panel's box (dec11 C11)
  return b.width > 0 && b.height > 0 && e.clientX >= b.left && e.clientX < b.right && e.clientY >= b.top && e.clientY < b.bottom; };
document.addEventListener("pointerdown", e => {
  if (!onPhone()) return;
  // a sheet of its own (Sort and filter, a ⋮ menu): a touch outside its box closes it, and only that
  if (liveSheet && liveSheet.el !== $("#flyout")) { if (under(liveSheet.el, e)) return; swallowTap = Date.now() + 800; shutSheet(); return; }
  const fly = $("#flyout"), onFly = under(fly, e);
  if (!onFly && under($("#rail"), e)) { swallowTap = 0; return; }          // a new tap on the bar: its click is its own
  if (fly.hidden || onFly) return;
  swallowTap = Date.now() + 800;
  closeSheet();
}, true);
document.addEventListener("click", e => {
  if (!swallowTap) return;
  const late = Date.now() > swallowTap; swallowTap = 0;
  // the click of a tap beside the sheet is swallowed even where Chromium moves it onto a nearby item of the bar
  // (touch adjustment), which would open its sheet again; a tap on the bar itself cleared swallowTap above
  if (!late) { e.preventDefault(); e.stopPropagation(); }
}, true);
// a sheet (the side panel's menu on a phone) is a step in the history: Back closes it, and closing it gives the step back
const sheetStep = () => !!(history.state && history.state.rpSheet);
function closeSheet() { const fly = $("#flyout"); if (fly.hidden) return; if (liveSheet && liveSheet.el === fly) return shutSheet(); fly.hidden = true; railActive(); if (sheetStep()) history.back(); }
addEventListener("popstate", e => {
  if (e.state && e.state.rpSheet) return;
  if (liveSheet) return shutSheet(false);          // Back: the sheet closes, the page stays
  if (!$("#flyout").hidden && onPhone()) { $("#flyout").hidden = true; railActive(); }
});
// a sheet with unsaved boxes asks before a page picked in the phone's menu sheet (web/pages/rates-shared.js): the menu sheet
// closed (its step given back), the address left as it is, so no page not yet visited lands in the history
function holdFor(href) {
  if (RP.beforeLeave || typeof RP.holdRoute !== "function" || !RP.holdRoute.wants || !RP.holdRoute.wants(href)) return false;
  closeLayers(); RP.holdRoute(href, true); return true;
}
function go(href) {
  const sheet = !$("#flyout").hidden && sheetStep();
  if (href.startsWith("#") && sheet && holdFor(href)) return;
  closeLayers(true); railFold();
  if (href === "theme:toggle") { if (sheet) history.back(); return toggleTheme(); }
  // from a phone's sheet the page picked takes the sheet's step, so Back returns to the page before it
  if (href.startsWith("#")) { if (sheet) { history.replaceState(null, "", href); routeGuarded(); } else if (location.hash === href) route(); else location.hash = href; return; }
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
/* A menu's pop-up (Market prices, Rates and settings, Purchases) or the account menu ("profile"). A computer: a white card
   beside the open panel, a title in every pop-up (GP's answer 1), no group headings in Market prices or Rates and settings.
   A phone: the shared bottom sheet. */
function openFly(name, anchor, hover, keep) {
  const fly = $("#flyout");
  if (hover && onPhone()) return;          // a phone has no pointer to rest: its menus open on a tap, as a sheet
  // a pointer's click (not the keyboard's Enter, whose click has no detail) pins a menu of the panel open (GP, 17 Dec 2026)
  const clicked = !hover && !keep && !onPhone() && name !== "profile" && openFly.event && openFly.event.detail > 0;
  openFly.event = null;
  if (!keep && !fly.hidden && openFly.last === name && !hover) {
    if (openFly.hover || (clicked && !railPin.on)) { openFly.hover = false; if (clicked) railPin(name); return; }         // a click on what the pointer opened: keep it open
    railPin(null); closeSheet(); return;
  }
  if (!hover && !keep) railPin(clicked ? name : null);
  openFly.last = name; railActive(name === "profile" ? "profile" : name);
  const cfg = CONFIG.flyouts[name], kids = [], here = location.hash.split("?")[0], hereId = decodeURIComponent(here.slice(1)).split("/")[0];
  // a link to a section is lit on any of its tabs; its address is the first tab this person may open
  const link = (label, href) => {
    const sec = Object.entries(CONFIG.sections).find(([, s]) => "#" + s.tabs[0][0] === href);
    const to = sec ? sectionHref(sec[0]) || href : href, on = sec ? placeOf(hereId) && placeOf(hereId).key === sec[0] : here === href || here === encodeURI(href);
    return h("button", { type: "button", class: "lnk" + (on ? " on" : ""), "aria-current": on ? "page" : null, onclick: () => go(to) }, label);
  };
  // Purchases (dec11 J1): a tab's label once, on its first link left; lit on any page of its tab (PURCH_TABS)
  const pTab = name === "purchases" && purchPlace(hereId);
  const plink = (label, href) => { const on = !!pTab && pTab.tab[1] === label;
    return h("button", { type: "button", class: "lnk" + (on ? " on" : ""), "aria-current": on ? "page" : null, onclick: () => go(href) }, label); };
  if (cfg) {
    kids.push(h("div", { class: "ttl", html: svg(cfg.icon) + `<span>${cfg.title}</span>` }));
    const seen = new Set(), once = links => name !== "purchases" ? links : links.filter(([l]) => !seen.has(l) && seen.add(l));
    for (const [g, links] of cfg.groups) kids.push(g ? h("div", { class: "g" }, g) : null, once(links).map(([l, href]) => name === "purchases" ? plink(l, href) : link(l, href)));
  }
  else if (name === "profile") {
    // the account menu (part B7): name and e-mail, role, Colours, Users and roles, Claude connections, the admin pages, Show
    // block names, Log out, each for whoever has it today; on a phone also Uploads, Downloads and Notifications (part B8)
    const named = state.me.name && state.me.name !== "Signed-in user";
    const foot = onPhone() ? CONFIG.foot.filter(it => !it.need || can(it.need)).map(it => h("button", { type: "button", class: "lnk", "data-foot": it.id, onclick: e => {
      if (it.soon) return footNote(e.currentTarget, it.label, it.soon);
      if (it.notify) { closeLayers(true); return openNotifications(e.currentTarget); }
      go("#" + it.hash); } }, h("span", { class: "lico", html: svg(it.icon) }), it.label)) : [];
    kids.push(h("div", { class: "ttl" }, h("span", {}, onPhone() ? "Account" : named ? state.me.name : "Profile")), onPhone() && named ? h("div", { class: "note" }, state.me.name) : null, state.me.email ? h("div", { class: "note" }, state.me.email) : null,
      profileExtras().slice(0, 1),
      h("div", { class: "themerow" }, h("span", { class: "themelbl", id: "themelbl" }, "Colours"), themePicker(() => openFly("profile", null, false, true))),
      foot.length ? h("div", { class: "fsep", role: "separator" }) : null, foot,
      profileExtras().slice(1),
      h("button", { type: "button", class: "lnk", "data-logout": "", onclick: () => { location.href = "/.auth/logout"; } }, "Log out"));
  }
  // on a phone the menu is a sheet with its own close button, and a step in the history (Back closes it)
  if (onPhone()) kids.unshift(h("div", { class: "bshandle", "aria-hidden": "true" }), h("button", { type: "button", class: "flyx", "aria-label": "Close", onclick: () => closeSheet(), html: svg("x") }));
  const wasOpen = !fly.hidden;
  fill(fly, ...(onPhone() ? phoneGroups(kids) : kids)); fly.hidden = false;
  fly.classList.toggle("acctfly", name === "profile");
  // a phone on its side lays the sheet out in columns; where they would run off the screen sideways (the Account sheet at
  // 664 x 390), one column that scrolls up and down instead (the combined review of 1 Dec 2026)
  if (onPhone()) { fly.classList.remove("onecol"); if (fly.scrollWidth > fly.clientWidth + 1) fly.classList.add("onecol"); }
  if (onPhone()) { fly.scrollTop = wasOpen ? fly.scrollTop : 0; fly.removeAttribute("aria-label"); sheetOpened(fly, () => { fly.hidden = true; railActive(); }); }
  else {
    fly.removeAttribute("role"); fly.removeAttribute("aria-modal"); fly.setAttribute("aria-label", cfg ? cfg.title : "Profile");
    // beside the open panel, touching its edge, its top level with the item that opened it and kept on the screen (GP,
    // 17 Dec 2026); the account menu: at the panel's foot
    const at = anchor && anchor.getBoundingClientRect ? anchor.getBoundingClientRect() : null;
    fly.style.top = ""; fly.style.bottom = "";
    if (name === "profile" && at) { fly.style.top = "auto"; fly.style.bottom = "10px"; }
    else if (at) fly.style.top = Math.max(8, Math.min(Math.round(at.top), innerHeight - fly.offsetHeight - 8)) + "px";
    if (!hover && !keep) { const f = fly.querySelector(".lnk, button"); if (f && anchor && anchor.matches && anchor.matches(":focus-visible")) f.focus(); }
  }
  openFly.hover = !!hover;
}

// ------------------------------------------------------------------ pages: the address decides
/* An old address opens its new place (part B6; CONFIG.moved): the new address replaces it in the history. */
function movedTo(full) {
  const [base, q] = full.split("?"), [id, ...rest] = base.split("/"), m = CONFIG.moved.find(x => x[0] === id);
  if (!m) return null;
  const to = m[1](rest.join("/")); if (!to) return null;
  const holder = to.split("/")[0], p = RP.pages[holder];
  // the page that holds it now says so (rebuilt for IA v3), or the old page is gone
  if (!(p && p.v3) && RP.pages[id]) return null;
  return to + (q ? "?" + q : "");
}
// where RightPrice opens (part B9): Home, or for a role Home is closed to, the first menu of the panel it may open
function landing() {
  const open = id => typeof pageOpen !== "function" || pageOpen(id);
  if (open("dashboard")) return "dashboard";
  for (const it of CONFIG.rail) {
    if (it.page) { if (open(it.page)) return it.hash; continue; }
    const g = it.fly && CONFIG.flyouts[it.fly] && CONFIG.flyouts[it.fly].groups[0], l = g && g[1][0];
    if (l) { const sec = Object.entries(CONFIG.sections).find(([, s]) => "#" + s.tabs[0][0] === l[1]); return ((sec && sectionHref(sec[0])) || l[1]).slice(1); }
  }
  return "dashboard";
}
// Right cost's own views, drawn from the costings the shell holds: the list (each tab), a fabric's page, a mill's page
const rcOnScreen = () => !state.frame && !state.page && !state.users;
// a request the page makes on its own on a timer, not one the person asked for: the service worker never keeps its answer
// (web/sw.js), so a look every few seconds does not write a copy of the answer to the phone's storage each time (track 5)
const POLL = { "X-RP-Poll": "1" };
function route() {
  // a sheet with unsaved boxes holds the address change until its question is answered (web/pages/rates-shared.js; gone
  // once the router's own RP.beforeLeave is there)
  if (!RP.beforeLeave && typeof RP.holdRoute === "function" && RP.holdRoute()) return;
  let full = decodeURIComponent(location.hash.slice(1)) || "dashboard";
  // Home closed to this role: its first menu instead
  if (full.split("?")[0] === "dashboard" && landing() !== "dashboard") { full = landing() + (full.includes("?") ? "?" + full.split("?")[1] : ""); history.replaceState(null, "", "#" + full); }
  // the earlier addresses of the costing screens (#cost, #compare, #pack, #bulk): Right cost, with the screen asked for
  const bare = full.split("?")[0].split("/")[0];
  if (["cost", "compare", "pack", "bulk"].includes(bare)) { full = "rightcost?new=" + bare; history.replaceState(null, "", "#" + full); }
  const moved = movedTo(full); if (moved) { full = moved; history.replaceState(history.state, "", "#" + moved); }
  let [hsh, q] = full.split("?"), want = new URLSearchParams(q || "").get("new"), open = document.querySelector(".scrim[data-popup]");
  // ?new=compare: Right cost's Compare tab; ?new=pack: the Negotiation desk with the Negotiation pack open over it (part B6)
  if (want === "compare") { rcWant("compare"); want = null; hsh = "rightcost"; history.replaceState(null, "", "#rightcost"); }
  if (want === "pack" && hsh.split("/")[0] !== "rightcost") { hsh = "rightcost"; history.replaceState(null, "", "#rightcost?new=pack"); }
  if (want === "pack") rcWant("desk");
  const tabs = CONFIG.popupTabs.map(t => t[0]).concat(want === "pack" && can("page:pack") ? ["pack"] : []);
  // a screen of the popup this person may not open (web/access.js): nothing opens, and no other screen in its place
  if (want && !tabs.includes(want)) { want = null; history.replaceState(null, "", "#" + hsh); }
  if (want && !open) openPopup(want, undefined, true);
  else if (!want && open) { open.remove(); load(); }
  else if (want && open && open.dataset.tab !== want) { if (want === "pack" || open.dataset.tab === "pack") { open.remove(); openPopup(want, undefined, true); } else open.switchTo(want, true); }
  if (route.page === hsh && (want || open)) { railActive(); if (state.tabWanted && hsh === "rightcost") render(); return; }            // only the popup changed (and the tab under it: ?new=pack opens over the Desk)
  route.page = hsh;
  railFold();
  const [id, ...rest] = hsh.split("/");
  document.querySelectorAll(".menu, .side, .colpanel").forEach(e => e.remove()); $("#drawer").hidden = true; $("#flyout").hidden = true;
  state.frame = null; state.supplier = id === "supplier" && rest.join("/") ? { key: rest.join("/"), data: state.supplier && state.supplier.key === rest.join("/") ? state.supplier.data : null } : null;
  if (id === "item") { state.detail = { key: rest.join("/"), tab: (state.detail && state.detail.key === rest.join("/") && state.detail.tab) || tabMemo(rest.join("/")) || "item", editing: false }; }
  else state.detail = null;
  if (id === "rightcost" && CLS_OF[rest[0]]) { state.cls = CLS_OF[rest[0]]; store.set("cls", state.cls); }       // #rightcost/fabric-list, #rightcost/all
  state.users = id === "users";            // Users and roles (web/access.js)
  state.page = typeof RP_PAGES !== "undefined" && RP_PAGES[id] ? { id, arg: rest.join("/") } : null;      // stage 2: web/pages/purchases-*.js, the Fab library among them
  if (CONFIG.frames[id]) state.frame = hsh;
  else if (id !== "rightcost" && id !== "item" && !state.supplier && !state.users && !state.page) {
    const home = landing(); if (home !== "dashboard" && home !== hsh) { history.replaceState(null, "", "#" + home); route.page = null; return route(); }
    state.frame = "dashboard"; if (hsh !== "dashboard") history.replaceState(null, "", "#dashboard");
  }
  $("#main").className = "main" + (state.frame ? " fixed framepage" : !state.detail && !state.supplier && !state.users && !state.page ? " fixed listpage" : "");
  // Right cost's views opened from another page: the rows read again if the costings moved meanwhile (or are moving: the
  // looks then start again at 8 s), as the other pages only asked whether the work was done (track 5)
  const wasRc = route.rc; route.rc = rcOnScreen();
  if (route.rc && !wasRc && state.loaded && (state.costsStale || state.updating)) load();
  railActive(); render();
  if (id !== "rightcost") scrollTo(0, 0);          // a page opened (a fabric, a supplier...) starts at its top, wherever the list was
  if (state.supplier) loadSupplier();
  if (state.users) loadUsers();
  if (state.page) RP_PAGES[state.page.id].enter(state.page);
  if ((id === "rightcost" || id === "item") && state.rows.length) loadNegos();
  document.title = pageTitle(rest) + " - RightPrice";
}
// the browser's title (GP's answer 22): "Yarn prices · Market prices"; a page of no menu, its own name
function pageTitle(rest) {
  if (state.users) return "Users and roles";
  if (state.frame) {
    const id = state.frame.split("/")[0], p = placeOf(id), name = p && p.key ? p.doc || p.label : CONFIG.frames[id][1];   // doc: the browser tab's own name
    return p && p.key && MENU_NAME[p.menu] && p.menu !== "home" ? `${name} · ${MENU_NAME[p.menu]}` : name;
  }
  if (state.supplier) return state.supplier.data ? state.supplier.data.name : "Supplier";
  if (state.page) return RP_PAGES[state.page.id].title(state.page);
  if (state.detail) return rest.join("/").split("|").pop();
  return CONFIG.appName;
}
// New cost (part G2): only on Right cost's page (CLAUDE.md rule 5); it opens the popup straight away, no menu
const newCostButton = () => !CONFIG.popupTabs.length ? null : h("button", { type: "button", class: "fab", onclick: () => openPopup((CONFIG.popupTabs[0] || ["cost"])[0]) }, h("span", { html: svg("plus") }), "New cost");

// ------------------------------------------------------------------ Right cost's tabs (part G1; drawn by renderRightCost)
/* rcTabStrip(): the tabs this person sees (Items always; every tab after it follows the Calculator's switch, GP's answer 3;
   a tab's need besides), Group items as "Coming soon" (hovered or clicked; it opens nothing). A tab kept from an earlier
   visit that is gone (Mills) or not shown opens Items. rcWant(tab): the tab an address asked for (?new=compare, ?new=pack),
   taken once the switch is known. rcTabBody(): the body of a tab the shell draws (Compare). */
const rcTabShown = ([k, , o]) => k === "items" || (calcShown() && (!o || !o.need || can(o.need)));
function rcWant(tab) { state.tabWanted = tab; }
function rcTabStrip() {
  const tabs = CONFIG.modules.costs.tabs;
  if (state.tabWanted && (CALC.data || CALC.error)) {
    const t = tabs.find(x => x[0] === state.tabWanted && !(x[2] && x[2].soon));
    state.tab = t && rcTabShown(t) ? t[0] : "items"; state.tabWanted = null;
    if (state.tab === "desk" && typeof deskLoad === "function") deskLoad();
  }
  const cur = tabs.find(x => x[0] === state.tab);
  if (!cur || (cur[2] && cur[2].soon) || !rcTabShown(cur)) state.tab = "items";
  return RP.kit.tabRow(h("div", { class: "tabs", role: "tablist", "aria-label": "Right cost" }, tabs.filter(rcTabShown).map(([k, label, o]) => {
    const soon = !!(o && o.soon);
    const b = h("button", { type: "button", role: "tab", class: "tab" + (state.tab === k ? " on" : "") + (soon ? " soon" : ""), "aria-selected": String(state.tab === k), "data-tab": k,
      onclick: soon ? null : () => { state.tab = k; if (k === "desk") deskLoad(); render(); } }, label);
    return soon ? soonOn(b) : b;
  })));          // the one tab row (FE-Kit): on a phone it slides sideways, the tab picked kept in view
}
/* The Compare box is built once per visit to the tab and kept across renders (the costing poll, the alerts, the catch-up),
   so a choice being made is not lost; it is built again when the tab is entered again (the old box has left the page). */
let rcCompareBox = null;
function rcTabBody() {
  if (state.tab === "compare") {
    if (rcCompareBox && rcCompareBox.isConnected) return rcCompareBox;
    const box = rcCompareBox = h("div", { class: "pgbox rc-compare" });
    RP.show("compare", "", box, { inPopup: false, tab: t => openPopup(t) });
    return box;
  }
  return null;
}
// the ⋮'s words for an action (part G3): Quote uploads with its count
const actionLabel = a => a === "Quote uploads" && CALC.data && CALC.data.uploads ? `Quote uploads (${CALC.data.uploads.length})` : a;

// ------------------------------------------------------------------ the pages of the shell (web/pages/*.js)
/* A page registered with RP.page() (web/pages/common.js says how) is drawn under its heading: the crumb (Menu › Section,
   and the tab when it is not the first), the section's title and its tabs. The page itself is in its own box, which
   scrolls while the heading stays; asked for again at the same address, it keeps what it shows. */
for (const p of Object.values(RP.pages)) if (!p.popup && !CONFIG.frames[p.id]) { const pl = placeOf(p.id); CONFIG.frames[p.id] = [(pl && MENU_NAME[pl.menu]) || p.section, p.title]; }
// the Uploads page (part H, #all-uploads) until its page is registered (FE-Uploads)
if (!RP.pages["all-uploads"]) {
  RP.page("all-uploads", { title: "Uploads" }, async () => [RP.kit.emptyState({ icon: "inbox", title: "Uploads", line: "Coming soon: every file brought in, from every place that takes one." })]);
  CONFIG.frames["all-uploads"] = [null, "Uploads"];
}
// the sections whose tabs are a switch in the head, not a tab row (renderPage)
const SECTION_SWITCH = ["fx"];
// the sections whose pages draw their own switch (Yarn prices: In-house · From the web · Suggestions · Yarn forecast · Bring in
// prices at its table toolbar's left or beside the tabs, web/pages/yarn.js and intake.js; Yarn forecast its own): none from here
const SECTION_OWN_SWITCH = ["yarn"];
function renderPage(main) {
  const [id, ...rest] = state.frame.split("/"), place = placeOf(id) || {}, title = place.key ? place.title : CONFIG.frames[id][1];
  const tabsOf = place.key ? sectionTabs(place.key) : [];
  // Market prices (GP, 17 Dec 2026, stage 3, GP's pictures 1 and 6): one tab row of its sections (Dashboard · Yarn prices ·
  // Cotton prices · Exchange rates) on each of its pages, beside the title
  const marketRow = place.menu === "market" && place.key ? Object.entries(CONFIG.sections).filter(([k, sec]) => sec.menu === "market" && sectionHref(k)) : [];
  /* the section's own tabs (GP, 17 Dec 2026, "Right cost is the model for space"): one small switch beside the tab row
     (FE-Kit's subSwitch, as Purchases' Order · Order group), never a row of their own; a tab not built says Coming soon
     only when hovered or clicked */
  const asSwitch = (marketRow.length > 1 || SECTION_SWITCH.includes(place.key)) && tabsOf.length > 1;
  const ownSwitch = asSwitch && SECTION_OWN_SWITCH.includes(place.key);
  const sw = asSwitch && !ownSwitch ? RP.kit.subSwitch(CONFIG.sections[place.key].title, tabsOf.map(([k, label, o]) => [o && o.soon ? null : "#" + k, label, k === place.tab,
    { "data-tab": k, "data-chip": k, class: "subseg-b secseg-b" + (k === place.tab ? " on" : "") + (o && o.soon ? " soon" : ""), tabindex: o && o.soon ? "0" : null }]), "secseg mkchips noprint") : null;
  if (sw) sw.querySelectorAll(".soon").forEach(a => soonOn(a));
  const tabs = marketRow.length > 1
    ? h("div", { class: "tabs", role: "tablist", "aria-label": MENU_NAME.market }, marketRow.map(([k, sec]) => {
      const on = k === place.key;
      return h("button", { type: "button", role: "tab", class: "tab" + (on ? " on" : ""), "aria-selected": String(on), "data-tab": k,
        onclick: () => { const to = sectionHref(k); if (to && location.hash !== to) location.hash = to; } }, k === "market" ? "Dashboard" : sec.title);
    }))
    : asSwitch ? null : tabsOf.length > 1 ? h("div", { class: "tabs", role: "tablist", "aria-label": CONFIG.sections[place.key].title }, tabsOf.map(([k, label, o]) => {
      const soon = !!(o && o.soon), on = k === place.tab;
      const b = h("button", { type: "button", role: "tab", class: "tab" + (on ? " on" : "") + (soon ? " soon" : ""), "aria-selected": String(on), "data-tab": k,
        onclick: soon ? null : () => { location.hash = "#" + k; } }, label);
      return soon ? soonOn(b) : b;
    })) : null;
  const menuName = MENU_NAME[place.menu];
  const firstTab = tabsOf.length && tabsOf[0][0] === place.tab && id === place.tab;          // a page under a tab (Create cost checks) names itself
  // the frame's pieces are FE-Kit's (Look v2): one breadcrumb, one title row (its ⓘ put in by placeInfo), one tab row
  // a tab titling its own page (own: Yarn forecast, Mill cost sheets): Menu › Tab, and › its page when another page sits under it
  const crumb = RP.kit.crumb(place.menu && place.menu !== "home" && menuName ? menuName : null,
    ...(place.key === "market" ? ["Dashboard"] : place.own ? (id === place.tab ? [title] : [[title, "#" + place.tab], place.label])
      : place.key && !firstTab ? [[title, sectionHref(place.key) || "#" + id], place.label] : [title]));
  const head = h("div", { class: "framehead" }, crumb,
    h("div", { class: "tabsrow" }, h("div", {}, RP.kit.titleRow(title), tabs, sw)));
  const old = main.querySelector(":scope > .pgbox");
  $("#selbar").hidden = true;
  if (old && old.dataset.address === state.frame && main.firstElementChild && main.firstElementChild.classList.contains("framehead")) { main.firstElementChild.replaceWith(head); RP.kit.placeInfo(old); RP.kit.placeSwitch(old); RP.kit.placeActs(old); }      // the page's ⓘ and its switch kept (FE-Kit)
  else {
    const box = h("div", { class: "pgbox", "data-address": state.frame });
    fill(main, head, box);
    if (RP.pages[id]) RP.show(id, rest.join("/"), box, { freshMeta: true });
    else fill(box, h("div", { class: "empty" }, "This page could not be loaded: its file is missing from web/pages/."));
  }
  main.querySelectorAll(".framehead .tabs").forEach(t => RP.kit.tabRow(t));          // the tab picked kept in view (FE-Kit)
}
// what a page may ask of the shell
RP.shell = { toast, go: hash => { location.hash = "#" + hash; }, showAlerts, alertsChanged: () => loadAlerts(), alerts: () => !alertsAsk || alertsAsk.failed ? (loadAlerts(), alertsAsk) : alertsAsk, listChanged: () => { load(); loadAlerts(); }, popup: (tab, r) => openPopup(tab, r),
  uploadsBusy: on => { uploadsBusyNow = !!on; uploadsRing(); }, soon: soonOn, openNotifications };
// the class of costings shown is in the address: #rightcost (purchase orders), #rightcost/fabric-list, #rightcost/all
const CLS_SLUG = { "Fabric list": "" }, CLS_OF = { "fabric-list": "Fabric list", "all": "Fabric list", "purchase-orders": "Fabric list" };
function clsAddress() {
  const [base, q] = location.hash.slice(1).split("?"), want = "rightcost" + (CLS_SLUG[state.cls] ? "/" + CLS_SLUG[state.cls] : "");
  if (base.split("/")[0] === "rightcost" && decodeURIComponent(base) !== want) { history.replaceState(null, "", "#" + want + (q ? "?" + q : "")); route.page = want; }
}
function render() {
  const main = $("#main");
  if (!pageOk()) return noPage(main);          // a page this person's role may not see (the server refuses its data too)
  if (state.users) return renderUsers(main);
  if (state.frame) return renderPage(main);
  if (state.supplier) return renderSupplier(main);
  if (state.page) return RP_PAGES[state.page.id].render(main);
  if (state.detail) return renderDetail(main);
  clsAddress();
  renderRightCost(main);
}

// ------------------------------------------------------------------ quote alerts: the count on the rail, the column and the filter
function showAlerts() { state.cls = "Fabric list"; store.set("cls", state.cls); state.filters = { has_alert: ["Yes"] }; state.saved = "Default"; state.tab = "items"; state.search.active = null; state.search.text = ""; if (decodeURIComponent(location.hash.slice(1)).split("?")[0] !== "rightcost") location.hash = "#rightcost"; else rerunWithSkeleton(); }
function paintBadge() {
  const b = document.querySelector('.rail .item[data-id="costs"]'); if (!b) return;
  b.querySelectorAll(".badge").forEach(e => e.remove());
  const n = state.alerts.count;
  b.setAttribute("aria-label", n ? `Right cost, ${n} quote ${n === 1 ? "alert" : "alerts"} to look at` : "Right cost");
  if (n) b.append(h("span", { class: "badge", title: `${n} newly quoted ${n === 1 ? "fabric needs" : "fabrics need"} a look: above the range against should-cost, the mill's figures don't add up, a repeated order, or far below should-cost` }, n > 99 ? "99+" : String(n)));
}
// the latest ask of the alerts: Home shows the same answer (RP.shell.alerts, and the event "rp-alerts" for each new one) and
// asks for none of its own (track 5, 10 Dec 2026)
let alertsAsk = null;
function loadAlerts(poll) {
  const ask = alertsAsk = (async () => {
    await RPA.ready; if (!canAny("page:rightcost", "page:dashboard")) return null;
    const res = await fetch("/api/alerts", poll === true ? { headers: POLL } : undefined);
    if (!res.ok) throw new Error(res.statusText || String(res.status));
    return res.json();
  })();
  return ask.then(a => {
    if (!a || ask !== alertsAsk) return;            // a newer ask is on its way: it paints
    const wasAll = JSON.stringify(state.alerts.all);
    state.alerts = a; paintBadge();
    dispatchEvent(new CustomEvent("rp-alerts", { detail: a }));
    if (wasAll !== JSON.stringify(a.all) && !state.frame && !state.supplier && !document.querySelector(".grid td.edit select, .grid td.edit input")) render();
  }, () => { ask.failed = true; /* the next look will try again */ });
}
async function markSeen(ids, undo) {
  try {
    const res = await fetch("/api/alerts/seen", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ids, undo: !!undo }) });
    if (!res.ok) throw new Error(res.statusText);
    state.alerts = await res.json(); paintBadge(); toast(`${undo ? "Brought back" : "Marked seen"}: ${ids.length}`); state.selection.clear(); render();
    alertsAsk = Promise.resolve(state.alerts); dispatchEvent(new CustomEvent("rp-alerts", { detail: state.alerts }));          // Home shows them marked too
  } catch (e) { toast(e.message, false); }
}
async function loadNegos(always, poll) {
  await RPA.ready; if (!can("page:rightcost")) return;
  try {
    const ng = await (await fetch("/api/negotiations", poll === true ? { headers: POLL } : undefined)).json(), was = JSON.stringify(state.negos);
    state.negos = ng.items || {}; state.negoKinds = ng.kinds || state.negoKinds;
    if ((always || was !== JSON.stringify(state.negos)) && !state.frame && !document.querySelector(".grid td.edit select, .grid td.edit input")) render();
  } catch (e) { /* the next look will try again */ }
}

// ------------------------------------------------------------------ the New cost popup: New cost and Bulk upload
/* One window over the page (part G2): its tabs New cost (today's Create cost, web/pages/cost.js) and Bulk upload (part H:
   the page web/pages registers as "bulk"; until it is there, today's Upload quotes), drawn in the popup's own box. They
   share what is open (RP.state). Each opening starts afresh. The Negotiation pack (part G1) opens in a popup of its own,
   the same frame with no tabs, over Right cost's Negotiation desk (?new=pack). openPopup("compare") opens Right cost's
   Compare tab (the ticked-rows bar's Compare). */
function popupHash(tab) { return "#" + (decodeURIComponent(location.hash.slice(1)).split("?")[0] || "dashboard") + (tab ? "?new=" + tab : ""); }
function openPopup(tab = "cost", r = null, fromAddress = false) {
  if (tab === "compare") { closeLayers(); rcWant("compare"); if (decodeURIComponent(location.hash.slice(1)).split("?")[0] !== "rightcost") location.hash = "#rightcost"; else render(); return; }
  const pack = tab === "pack";
  if (pack && !fromAddress && decodeURIComponent(location.hash.slice(1)).split("?")[0].split("/")[0] !== "rightcost") { location.hash = "#rightcost?new=pack"; return; }
  if (!pack && !CONFIG.popupTabs.some(t => t[0] === tab)) return;          // a screen closed to this role: no dialog, no step in the history
  closeLayers();
  document.querySelectorAll(".scrim[data-popup]").forEach(e => e.remove());
  if (!fromAddress) history.pushState({ popup: tab }, "", popupHash(tab));          // Back closes the popup
  RP.fresh();
  const box = h("div", { class: "pgbox" }, h("div", { class: "pg" }, h("p", { class: "empty" }, "Loading...")));
  const close = () => { if (history.state && history.state.popup) history.back(); else { history.replaceState(null, "", popupHash(null)); s.remove(); load(); } };
  const tabs = h("div", { class: "ptabs", role: "tablist", "aria-label": "New cost" });
  const mark = id => { s.dataset.tab = id; tabs.querySelectorAll(".ptab").forEach(b => { const on = b.dataset.tab === id; b.classList.toggle("on", on); b.setAttribute("aria-selected", String(on)); }); };
  const switchTo = (id, fromAddr) => {
    if (RP.pages[id]) RP.show(id, "", box, { inPopup: true, tab: t => switchTo(t) });
    else if (id === "bulk") fill(box, bulkStandIn(close));
    else fill(box, h("div", { class: "empty" }, "This tab could not be loaded: its file is missing from web/pages/."));
    mark(id); if (!fromAddr) history.replaceState(history.state, "", popupHash(id));
  };
  const title = pack ? "Negotiation pack" : "New cost";
  const note = r ? h("span", { class: "pnote" }, `${r.code}${r.source === "Purchase orders" ? ": a purchase order (its price was paid); Add to list copies it into the fabric list" : ""}`) : null;
  const pop = h("div", { class: "popup" + (pack ? " packpop" : ""), role: "dialog", "aria-modal": "true", "aria-label": title },
    h("div", { class: "ph" }, h("h2", {}, title), pack ? h("span", { class: "spacer" }) : h("div", { class: "ptabwrap" }, tabs), note, ib("x", "Close", close)), box);
  const s = h("div", { class: "scrim", onmousedown: e => { if (e.target === s) close(); } }, pop);
  s.dataset.popup = "1"; s.dataset.tab = tab; s.switchTo = pack ? () => {} : switchTo; s.close = close;
  $("#layer").append(s); railActive();
  // first what this person may use (web/access.js) and the rate master's lists, read afresh: a fabric opened from Right
  // cost needs the lists to find its yarns, and a yarn added by someone else since shows without a reload
  (async () => {
    try { if (RP.known()) await RP.known(); } catch (e) { /* asked again by web/access.js */ }
    if (!s.isConnected) return;
    // the pack: for whoever may make one and sees the Negotiation desk (the Calculator's switch, GP's answer 3)
    if (pack) {
      let shown = calcShown();
      if (!CALC.data) { try { const d = await calcJSON("/api/calculator"); shown = !!(d.feature && d.feature.shown); } catch (e) { shown = false; } }
      if (!s.isConnected) return;
      if (shutOut() || !can("page:pack") || !shown) { s.remove(); history.replaceState(null, "", popupHash(null)); return; }
      try { await RP.loadMeta(); } catch (e) { /* the pack says what it could not read */ }
      if (s.isConnected) RP.show("pack", "", box, { inPopup: true, tab: t => { close(); setTimeout(() => openPopup(t), 0); } });
      return;
    }
    // not let in, or the screen asked for not open to this role: no popup (no other screen in its place), and nothing asked
    // of the server (the page says why)
    if (shutOut() || !CONFIG.popupTabs.some(t => t[0] === s.dataset.tab)) { s.remove(); history.replaceState(null, "", popupHash(null)); return; }
    try { await RP.loadMeta(); } catch (e) { /* the tab says the rate master could not be read */ }
    if (!s.isConnected) return;
    const now = s.dataset.tab;                       // the address may have moved to another tab meanwhile
    for (const [id, label] of CONFIG.popupTabs) tabs.append(h("button", { type: "button", role: "tab", class: "ptab", "data-tab": id, onclick: () => switchTo(id) }, label));
    if (tab === "cost" && r !== undefined && RP.cost && RP.state.meta) RP.cost.open(r ? r.choices : null, r && r.source === "Fabric list" ? r.id : null);
    switchTo(now, fromAddress && s.dataset.tab === now);
  })();
}
// Bulk upload until part H's page is there: today's Upload quotes, from the tab
function bulkStandIn(close) {
  return h("div", { class: "pg" }, h("div", { class: "card" }, h("h2", {}, "Bulk upload"),
    h("p", { class: "sub" }, "A mill's own price sheet as it comes, or the RightPrice template: checked first, kept when you press Import."),
    h("button", { type: "button", class: "btn primary", onclick: () => { close(); setTimeout(() => calcUpload(), 0); } }, "Upload quotes")));
}
const openCostPopup = r => can("page:cost") ? openPopup("cost", r || null) : toast(`Your role (${RPA.me.role}) may not use Create cost`, false);

async function whoAmI() {
  // Azure's sign-in answers /.auth/me with the signed-in person's claims; off Azure there is none
  if (/^(localhost|127\.|0\.0\.0\.0)/.test(location.hostname)) return;      // no sign-in when run on this computer
  try {
    const r = await fetch("/.auth/me", { credentials: "same-origin" }); if (!r.ok) return;
    const d = await r.json(), u = Array.isArray(d) ? d[0] : null; if (!u) return;
    const claim = t => ((u.user_claims || []).find(c => c.typ === t || c.typ.endsWith("/" + t)) || {}).val;
    const name = claim("name") || u.user_id || "", email = claim("preferred_username") || claim("emailaddress") || u.user_id || "";
    state.me = { name: name || "Signed-in user", email, initials: state.me.initials };
    renderRail(); meInitials();
  } catch (e) { /* not on Azure: keep the default */ }
}
/* the avatar's letters (look review package D3, 13 Dec 2026): the signed-in person's own initials, from their name on Users
   and roles (/api/me, access.js), else the sign-in's own name, else the e-mail's part before @ ("bea.buyer" gives BB); "RP"
   only while nobody is known. Only the letters change: the avatar's look is the side panel's. */
const initialsOf = s => { const parts = String(s || "").replace(/@.*/, "").split(/[\s._-]+/).filter(Boolean);
  return parts.length ? (parts.length > 1 ? parts[0][0] + parts[parts.length - 1][0] : parts[0].slice(0, 2)).toUpperCase() : ""; };
function meInitials() {
  const me = (typeof RPA !== "undefined" && RPA.me) || {}, named = state.me.name !== "Signed-in user" ? state.me.name : "";
  const ini = initialsOf(me.name) || initialsOf(named) || initialsOf(me.email) || initialsOf(state.me.email) || "RP";
  state.me.initials = ini;
  const av = $("#avatar"); if (av && av.textContent !== ini) av.textContent = ini;
}

addEventListener("keydown", e => {
  if (e.key === "Escape") { const pop = document.querySelector(".scrim"); if (pop) { if (pop.dataset.popup) pop.close(); else if (pop.classList.contains("pdlg") && history.state && history.state.rpPop) history.back(); else pop.remove(); return; } closeLayers(); }
  // Ctrl+F finds in the list when the list is what is in view; everywhere else it is the browser's own find
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "f" && !state.detail && !state.frame && !state.supplier && !state.users && !document.querySelector(".scrim")) {
    const s = $("#search"); if (s && s.offsetParent) { e.preventDefault(); s.focus(); } }
});
// part P2 (gap study row 16): the skip link, the first thing Tab reaches, puts the keyboard on the page past the rail. The
// address is the page's own (#list, #item/...), so it moves the focus and leaves the address alone
{ const sk = document.getElementById("skip");
  if (sk) sk.addEventListener("click", e => { e.preventDefault(); const m = $("#main"); m.setAttribute("tabindex", "-1"); m.focus({ preventScroll: false }); m.scrollIntoView({ block: "start" }); }); }
// the address follows the page: #item/<source|code> is a fabric's detail page; Back returns to the list
/* dec11 E15: ask before leaving a page with unsaved changes. RP.beforeLeave(fn) adds a guard and gives back its remover; fn()
   answers null when nothing is unsaved, else { label: "<what is unsaved>", save: async () => true|false }. Every change of
   address asks the guards first; with anything unsaved one box asks Save (stays if a save answers false), Discard or Stay
   (the old address put back, with no new step in the history). RP.confirmLeave() asks the same, for a page's own switches. */
const leaveGuards = new Set();
const unsavedNow = () => [...leaveGuards].map(fn => { try { return fn(); } catch (e) { return null; } }).filter(Boolean);
function askLeave(list) {
  return new Promise(done => {
    let over = false, s = null;
    const end = v => { if (over) return; over = true; if (s) s.remove(); done(v); };
    const stay = h("button", { type: "button", class: "btn", autofocus: true, onclick: () => end(false) }, "Stay");
    const drop = h("button", { type: "button", class: "btn", onclick: () => end(true) }, "Discard");
    const keep = h("button", { type: "button", class: "btn fill", onclick: async () => {
      keep.disabled = drop.disabled = true;
      let ok = true;
      for (const u of list) { try { ok = (await u.save()) !== false; } catch (e) { ok = false; toast(e.message || String(e), false); } if (!ok) break; }
      if (ok) end(true); else { keep.disabled = drop.disabled = false; end(false); }
    } }, "Save");
    const what = list.map(u => u.label).filter(Boolean).join(", ");
    s = dialog("Unsaved changes", h("p", { class: "confirm-words" }, (what || "Your changes") + " not saved yet."), [stay, drop, keep]);
    s.classList.add("confirm", "leave");
    s.querySelector(".dialog").addEventListener("keydown", e => { if (e.key === "Escape") { e.stopPropagation(); e.preventDefault(); end(false); } });
    s.addEventListener("mousedown", e => { if (e.target === s) end(false); });
    new MutationObserver((_, ob) => { if (!s.isConnected) { ob.disconnect(); end(false); } }).observe($("#layer"), { childList: true });
  });
}
if (window.RP) {
  RP.beforeLeave = fn => { leaveGuards.add(fn); return () => leaveGuards.delete(fn); };
  RP.confirmLeave = () => { const list = unsavedNow(); return list.length ? askLeave(list) : Promise.resolve(true); };
}
let shownHash = location.hash, leaveAsking = false, skipHash = null, lastNav = null, leaveFrom = null;
// how the address changed (the Navigation API, where the browser has it): the step it left (its index in the history), so Stay
// returns there however many steps were taken while the box asked (a second Back), and the next Back asks again. A popup's
// own step (pushState, no hashchange) is the step left when the person leaves from it, so Stay keeps it.
if (window.navigation && navigation.addEventListener) navigation.addEventListener("navigate", e => {
  const from = navigation.currentEntry;
  lastNav = { type: e.navigationType, from: from && typeof from.index === "number" && from.index >= 0 ? from.index : null };
});
function routeGuarded() {
  if (skipHash !== null && location.hash === skipHash) { skipHash = null; return; }          // Stay's own step back: nothing to draw
  const nav = lastNav; lastNav = null;
  if (leaveAsking) return;          // a box already asks: a second change waits for its answer (Stay returns past it too)
  const to = location.hash, list = to === shownHash ? [] : unsavedNow();
  if (!list.length) { route(); shownHash = location.hash; return; }
  leaveAsking = true;
  leaveFrom = nav ? nav.from : null;
  askLeave(list).then(go => {
    leaveAsking = false;
    const from = leaveFrom; leaveFrom = null;
    if (go) { if (location.hash !== to) history.replaceState(history.state, "", to); route(); shownHash = location.hash; return; }
    // Stay: back to the page's own step in the history (every step taken since undone, a new one or Back / Forward, by the index
    // difference), so the history holds no second copy of the page and the next Back asks again; without the Navigation API, or
    // with no step taken (an address replaced), the address is put back in place
    const cur = window.navigation && navigation.currentEntry, steps = from !== null && cur && cur.index >= 0 ? cur.index - from : 0;
    const back = steps ? navigation.entries()[from] : null;
    if (back) {
      const hash = new URL(back.url).hash;
      skipHash = hash === location.hash ? null : hash;          // the same address: no hashchange comes
      history.go(-steps);
    } else history.replaceState(history.state, "", shownHash || location.pathname + location.search);
  });
}
addEventListener("hashchange", routeGuarded);
// Right cost's list and a fabric's page (drawn from the rows the shell holds): their steps and statuses looked at again on
// coming back to the window and every 30 s, only while one of them is on screen (track 5); the alerts' count on every page
const catchUp = poll => { if (!document.hidden && rcOnScreen() && !state.supplier && state.rows.length && !document.querySelector(".scrim")) { loadNegos(false, poll === true); if (!Object.keys(state.pending).length) loadItems(poll === true ? { headers: POLL } : undefined); } };
const alertsUp = poll => { if (!document.hidden) loadAlerts(poll === true); };
addEventListener("focus", alertsUp); setInterval(() => alertsUp(true), 30000);
addEventListener("focus", catchUp); document.addEventListener("visibilitychange", catchUp); setInterval(() => catchUp(true), 30000);
// a phone: the page scrolls as a whole, and brings in the next rows near its end; turning the phone or resizing past 600 px
// draws the page for its new width (cards first on a phone, unless a view was chosen there)
const onList = () => !state.detail && !state.frame && !state.supplier && !state.users && !state.page && state.tab === "items" && state.rows.length;
addEventListener("scroll", () => { if (phone() && onList() && innerHeight + scrollY > document.documentElement.scrollHeight - 300) more(state.inView || 0); }, { passive: true });
PHONE_Q.addEventListener("change", () => { state.view = viewFirst(); document.querySelectorAll(".colpanel").forEach(e => e.remove()); if (!state.frame && !state.page) render(); });
addEventListener("beforeunload", e => { if (Object.keys(state.pending).length || unsavedNow().length) { e.preventDefault(); e.returnValue = ""; } });

const LOAD_LIMIT = 20000;          // ms: Right cost's list answers in well under a second; past this, say so
/* While the costings are being worked out (rules/brain.py), the shell looks again after 8 s, then 30 s, then every 60 s
   (track 5, 10 Dec 2026). With Right cost's own views on screen (rcOnScreen) it reads the rows themselves; on any other page
   only whether the work is done (GET /api/costs/status, a few bytes), and the rows are read again once Right cost is opened.
   These looks are the page's own (POLL): the service worker never keeps their answers (web/sw.js). */
const COSTS_WAIT = [8000, 30000, 60000];
function costsLater(ready) {
  clearTimeout(load.t); load.t = 0;
  if (ready) { load.n = 0; return; }
  const n = load.n || 0; load.n = n + 1;
  load.t = setTimeout(costsLook, COSTS_WAIT[Math.min(n, COSTS_WAIT.length - 1)]);
}
async function costsLook() {
  load.t = 0;
  if (document.hidden) { load.t = setTimeout(costsLook, COSTS_WAIT[COSTS_WAIT.length - 1]); return; }          // a tab out of sight: once a minute
  if (rcOnScreen()) return load(true);
  try {
    const res = await fetch("/api/costs/status", { headers: POLL });
    if (res.status === 401 || res.status === 403) return;          // signed out, or no longer allowed: no more looks
    if (!res.ok) throw new Error(res.statusText || String(res.status));
    const s = await res.json();
    state.updating = !!s.updating;
    if (s.ready) { state.costsStale = true; return costsLater(true); }
  } catch (e) { /* asked again later */ }
  costsLater(false);
}
async function load(poll) {
  await RPA.ready; if (!can("page:rightcost")) return;           // a role without Right cost has no costings to load
  poll = poll === true;
  if (!poll) load.n = 0;          // asked by the person or after a change: the looks start again at 8 s
  try {
    // a page never waits for ever: after LOAD_LIMIT the error state with Try again (the cold review of 2 Dec 2026)
    const ctl = new AbortController(), cut = setTimeout(() => ctl.abort(), LOAD_LIMIT);
    let res;
    try { res = await fetch("/api/costs", { signal: ctl.signal, headers: poll ? POLL : {} }); }
    catch (e) { throw new Error(e.name === "AbortError" ? `the server took more than ${LOAD_LIMIT / 1000} seconds to answer` : e.message); }
    finally { clearTimeout(cut); }
    if (!res.ok) throw new Error((await res.json().catch(() => ({}))).detail || `the server answered ${res.status} ${res.statusText || ""}`.trim());
    const [d, ng] = await Promise.all([res.json(), fetch("/api/negotiations", poll ? { headers: POLL } : undefined).then(x => x.json()).catch(() => ({ items: {}, kinds: [] }))]);
    if (!d || !Array.isArray(d.rows)) throw new Error("the costings came back incomplete");
    state.loadError = null;
    state.negos = ng.items || {}; state.negoKinds = ng.kinds || [];
    state.rows = d.rows; state.counts = d.counts; state.updating = !!d.updating; state.loaded = true; state.costsStale = false;      // the rows last worked out, while new ones are
    costsLater(d.ready);       // the purchases are costed in the background (rules/brain.py): looked at again until they are
    state.cls = "Fabric list";          // part F1: Right cost's own page lists the fabric list
    if (!state.frame) render();
    calcLoad(); if (state.tab === "desk") deskLoad();            // part F2: the tiles and the desk follow the rows
    if (state.supplier && !d.ready) loadSupplier();
  } catch (err) {
    if (poll && state.rows.length && err.name !== "SignedOut") { costsLater(false); return; }         // a look of its own that failed: the rows shown stay, asked again later
    state.loadError = err.message || String(err); state.signedOut = err.name === "SignedOut"; if (shutOut() || !state.frame) render();
  }
}
if (new URLSearchParams(location.search).get("from") === "rightcost") history.replaceState(null, "", "/" + (location.hash || "#rightcost"));     // the earlier address /rightcost
applyTheme(); renderRail(); route(); shownHash = location.hash; load(); loadAlerts(); whoAmI(); loadItems();
if (typeof RPA !== "undefined" && RPA.ready) RPA.ready.then(meInitials, () => null);          // the avatar's letters once /api/me answers (D3)
