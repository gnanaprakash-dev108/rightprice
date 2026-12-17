/* Block names (step 1 of rebuilding the app as named blocks, GP's approval of 1 Dec 2026): each part of the app has a
   name (docs/BLOCKS.md), so a change can be asked for by it ("FE-Fabric-Page: ...") and touch only that block. Since
   7 Dec 2026 each page is a block of its own, with its own file (GP's list of pages and their names: docs/PAGES.md).
   For an admin only, and only while "Show block names" is on (the account menu; off at first, kept in this browser), a
   small label names the block of the page shown (top right) and of the big panels over it (the New cost popup's tab,
   the price popup, the quick view, the Filters drawer). Nobody else sees anything, and nothing else changes: no label
   is drawn in the side panel, and the labels are not part of any page's layout (they sit over it).
   The names are docs/BLOCKS.md's; check_browser.py checks each page's label against its table "Pages and their blocks".
   Loaded with the pages (before rightcost.js); it reads the shell's names (state, RPA, can) only when it draws. */
"use strict";
window.RP_BLOCKS = (() => {
  const KEY = "rp-show-blocks";
  // the first part of the address -> the block that draws the page (docs/BLOCKS.md, "Pages and their blocks")
  const PAGES = {
    dashboard: "FE-Home",
    rightcost: "FE-RightCost-List", item: "FE-Fabric-Page", uploads: "FE-RightCost-Uploads", meeting: "FE-Meeting", club: "FE-Club",
    market: "FE-Market-Dashboard", yarn: "FE-Market-Yarn", cotton: "FE-Market-Cotton", fx: "FE-Market-FX", freight: "FE-Rates-Freight",
    intake: "FE-Market-BringIn", "cotton-in": "FE-Market-CottonIn", "fx-in": "FE-Market-FXIn", ratecard: "FE-Rates-RateCard", costsheets: "FE-Rates-CostSheets",
    settings: "FE-Rates-Settings", "cost-checks": "FE-Rates-CostChecks", forecast: "FE-Market-YarnForecast", budget: "FE-Market-CostAhead",
    "purchase-files": "FE-Purchases-Files", "purchase-lines": "FE-Purchases-Lines", "order-groups": "FE-Purchases-OrderGroups", groups: "FE-Purchases-FabGroups", group: "FE-Purchases-FabGroup",
    samples: "FE-Purchases-SamplesBulk", "fab-library": "FE-Purchases-FabLibrary", plan: "FE-Purchases-Plan",
    suppliers: "FE-Suppliers", supplier: "FE-Supplier-Page", users: "FE-Users",
    audit: "FE-Admin-ChangeRecord", errors: "FE-Admin-ErrorLog", switches: "FE-Admin-Switches", health: "FE-Admin-Health",
    connections: "FE-Connections", "all-uploads": "FE-Uploads",
  };
  // a page drawn under another page's address (IA v3 part D3: Fabric cost ahead under Yarn forecast's chips, #forecast/ahead)
  const SUB_PAGES = { "forecast/ahead": "FE-Market-CostAhead" };
  // Right cost's Suppliers tab is drawn by FE-Suppliers, on the list's own address
  const SUPPLIERS_TAB = "FE-Suppliers";
  // Right cost's tabs on the list's own address (IA v3): Compare, the Negotiation desk and What-if, each its own block
  // (Items is the list's own; Group items is not built)
  const CALC_TABS = { compare: "FE-Compare", desk: "FE-NegoDesk", whatif: "FE-RightCost-WhatIf" };
  // Calculation settings' chips drawn by another block (IA v3 part E5): Create cost checks
  const SETTINGS_CHIPS = { checks: "FE-Rates-CostChecks" };
  // the New cost popup's tabs (New cost, Bulk upload), and the Negotiation pack's popup
  const POPUP = { cost: "FE-CreateCost", bulk: "FE-BulkUpload", pack: "FE-Pack" };
  // the big panels drawn over a page, and the block that draws each
  const PANELS = [[".scrim.pdlg .pdialog", "FE-Purchases-PricePopup"], ["aside.side", "FE-Fabric-Page"], ["#drawer:not([hidden])", "FE-RightCost-List"],
    [".nt-sheet", "FE-Notifications"]];          // the bell's sheet (IA v3 part I)

  const on = () => { try { return localStorage.getItem(KEY) === "1"; } catch (e) { return false; } };
  // an admin: this person may manage users (with permissions off everyone may, as everywhere in the app)
  const admin = () => typeof RPA !== "undefined" && !!RPA.me && typeof can === "function" && can("do:manage_users");
  const shown = () => on() && admin();

  function pageBlock() {
    const id = decodeURIComponent(location.hash.slice(1)).split("?")[0].split("/")[0] || "dashboard";
    if (id === "rightcost" && typeof state !== "undefined" && state && state.tab === "suppliers") return SUPPLIERS_TAB;
    if (id === "rightcost" && typeof state !== "undefined" && state && CALC_TABS[state.tab]) return CALC_TABS[state.tab];
    const chip = decodeURIComponent(location.hash.slice(1)).split("?")[0].split("/")[1];
    if (id === "settings" && SETTINGS_CHIPS[chip]) return SETTINGS_CHIPS[chip];
    const sub = decodeURIComponent(location.hash.slice(1)).split("?")[0].split("/").slice(0, 2).join("/");
    if (SUB_PAGES[sub]) return SUB_PAGES[sub];
    if (PAGES[id]) return PAGES[id];
    // an old address that now opens in a new place (IA v3: #blendyarns, #rates) is that place's block
    const mv = typeof CONFIG !== "undefined" && CONFIG.moved ? CONFIG.moved.find(m => m[0] === id) : null, to = mv && mv[1]("");
    if (to && PAGES[to.split("/")[0]]) return PAGES[to.split("/")[0]];
    return "FE-Home";          // an address the shell does not know opens Home (the Dashboard)
  }
  const tag = (name, cls) => { const s = document.createElement("span"); s.className = "rp-block " + cls; s.dataset.block = name; s.textContent = name;
    s.title = "Block " + name + ": ask for a change as “" + name + ": …”"; return s; };
  function put(host, name) {
    if (!host) return;
    let t = host.querySelector(":scope > .rp-block");
    if (!t) { if (getComputedStyle(host).position === "static") host.style.position = "relative"; t = host.appendChild(tag(name, "rp-block-panel")); }
    else if (t.dataset.block !== name) { t.dataset.block = name; t.textContent = name; t.title = tag(name, "").title; }
  }
  let queued = false;
  function draw() {
    queued = false;
    const want = shown();
    let page = document.getElementById("rp-block-page");
    if (!want) { document.querySelectorAll(".rp-block").forEach(e => e.remove()); return; }
    const name = pageBlock();
    if (!page) { page = tag(name, "rp-block-page"); page.id = "rp-block-page"; document.body.append(page); }
    else if (page.dataset.block !== name) { page.dataset.block = name; page.textContent = name; page.title = tag(name, "").title; }
    const pop = document.querySelector(".scrim[data-popup] .popup"), tab = pop && pop.parentElement.dataset.tab;
    if (pop && POPUP[tab]) put(pop, POPUP[tab]);
    for (const [sel, name_] of PANELS) put(document.querySelector(sel), name_);
  }
  const soon = () => { if (!queued) { queued = true; requestAnimationFrame(draw); } };
  let watching = null;
  function watch() {
    if (on() && !watching) {
      watching = new MutationObserver(soon);
      watching.observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ["hidden", "data-tab"] });
      addEventListener("hashchange", soon);
    }
    else if (!on() && watching) { watching.disconnect(); watching = null; removeEventListener("hashchange", soon); }
    soon();
  }
  function set(v) { try { if (v) localStorage.setItem(KEY, "1"); else localStorage.removeItem(KEY); } catch (e) { /* this browser keeps nothing: on for this visit only */ } watch(); }

  // the look: small, quiet, over the page (never in its flow), and not in the way of a click
  const css = document.createElement("style");
  css.textContent = `.rp-block { position: absolute; top: 3px; right: 56px; z-index: 5; font: 600 10px/1.5 var(--font, sans-serif); letter-spacing: .02em;
      padding: 0 6px; border-radius: 6px; background: var(--panel, #fff); color: var(--text2, #66706A); border: 1px dashed var(--border, #E5E1D6);
      opacity: .92; pointer-events: none; white-space: nowrap; }
    .rp-block-page { position: fixed; top: 4px; right: 10px; z-index: 25; }
    #drawer > .rp-block, aside.side > .rp-block { right: 44px; }
    @media print { .rp-block { display: none !important; } }`;
  document.head.append(css);
  if (document.readyState === "loading") addEventListener("DOMContentLoaded", watch); else watch();

  // the account menu's entry (web/access.js profileExtras): admins only; the menu is drawn again with the new word
  function menuEntry(redraw) {
    if (!admin()) return null;
    const b = document.createElement("button");
    b.type = "button"; b.className = "lnk"; b.setAttribute("aria-pressed", String(on()));
    b.textContent = on() ? "Hide block names" : "Show block names";
    b.title = "Shows the name of each part of the app on the page, to ask for a change by its name; these menus and the side panel are FE-Shell. Admins only; kept in this browser";
    b.addEventListener("click", () => { set(!on()); if (redraw) redraw(); });
    return b;
  }
  return { pages: PAGES, popup: POPUP, panels: PANELS, suppliersTab: SUPPLIERS_TAB, on, set, shown, pageBlock, menuEntry, draw };
})();
