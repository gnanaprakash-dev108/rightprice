/* Right cost: every fabric costed, in one list page laid out after the PLM list screens.
   Data: /api/costs (the 1,696 purchase-order costings and the fabric list). Nothing is costed here;
   the "+" opens Cost a fabric itself, in a popup. Sections: CONFIG, STATE, UTILS, RENDER, EVENTS. */
"use strict";

// ================================================================== CONFIG
const BAND_COLOR = { "Fair": "#2E9E5B", "Below": "#3D8BFD", "Ask break-up": "#F5C542", "Ask break-up, above range": "#EF7D32", "Push": "#E5484D", "Not costed": "#B9BEC7", "No price": "#B9BEC7", "Check quote": "#B98900", "Working it out": "#DADADA" };
const ROUTE_COLOR = { "Yarn Dyed": "#3F6E9E", "Piece Dyed": "#25744F", "Printed": "#A35A17", "RFD / Bleached": "#5F6B65" };          // white tag text on each at 4.5:1 or more
const STATUS = ["Not started", "To negotiate", "In negotiation", "Agreed", "Dropped"];
const n0 = v => v === null || v === undefined || v === "" ? "" : Number(v).toLocaleString("en-IN", { maximumFractionDigits: 0 }).replace("-", "\u2212");
const n2 = v => v === null || v === undefined || v === "" ? "" : Number(v).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 }).replace("-", "\u2212");
const pc = v => v === null || v === undefined || v === "" ? "" : (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(v).toFixed(1) + "%";

const CONFIG = {
  appName: "Right cost",
  pageSize: 100,
  modules: {
    costs: {
      crumbs: ["Costing", "Right cost"],
      classes: [["Purchase orders", "Purchase-order costings"], ["Fabric list", "Fabric list (mill sheets)"], ["*", "All costings"]],
      tabs: [["items", "Items"], ["suppliers", "Suppliers"]],
      // id, header (head: a header that depends on the view), width, pinned, hidden (at first), type (num, link, band, edit-dd, edit-text,
      // thumb, select, status), value. The order here is the default: money first (GP's UI review, 30 Nov 2026)
      columns: [
        { id: "select", header: "", width: 40, pinned: true, type: "select" },
        { id: "code", header: "Fabric code", width: 130, pinned: true, type: "link" },
        { id: "supplier", header: "Supplier", width: 170, pinned: true, type: "mill", help: "The mill: click for its supplier page" },
        { id: "price", header: "Paid or quoted Rs/m", head: () => priceHead(), width: 104, type: "num", fmt: n2, help: "Purchase orders: the price paid, averaged over the purchases of the last 12 months ending today (as the ranges and the Dashboard; older purchases are on the price popup's chart). Fabric list: the mill's quote, not yet paid" },
        { id: "should", header: "Should-cost Rs/m", width: 104, type: "num", fmt: n2 },
        { id: "gap_pct", header: "Gap %", width: 90, type: "num", fmt: pc, help: "Gap to should-cost: the price above (+) or below (\u2212) should-cost, as a share of should-cost" },
        { id: "excess", header: "Gap Rs (total)", width: 110, type: "num", fmt: n0, help: "Gap to should-cost in rupees: price minus should-cost, times the metres. Purchase orders: money paid above should-cost. Fabric list: on a quote, not yet paid" },
        { id: "band", header: "Verdict (range against should-cost)", width: 200, type: "band", help: "The price on the row (the mill's quote, or the price paid) against the range against should-cost for this fabric type (a band of percentages around should-cost, not the Fab group's price range in rupees) (measured on today's rates; a quote is costed on today's rates, a purchase order on the yarn rates of its order month where a dated rate exists, see Rates of): in it, above it, below it, or unsure (a type the tool fits poorly, or placeholder rates). Where the talks have reached since is in the Negotiation column" },
        { id: "trust", header: "Tool sure?", width: 290, type: "trust", help: "Is the tool sure of the verdict? Firm, or Tool unsure and why: placeholder rates, a fabric type it fits poorly or has too few purchases of, a placeholder that could change the advice, a quote far below should-cost, a Fab group whose every purchase was far above the should-cost, or a price far above should-cost with few purchases of its Fab group behind it (the two Fab group rules' thresholds are settings: Prices > Calculation settings). Unsure rows are ranked after the firm ones by default, and their rupees are kept apart on the supplier pages and the Suppliers tab" },
        { id: "metres", header: "Metres", width: 80, type: "num", fmt: n0, help: "Purchase orders: the metres bought in the last 12 months ending today (ZLOI left out). Fabric list: as the list gives it" },
        { id: "description", header: "Description", width: 230, wrap: true },
        { id: "nego", header: "Negotiation", width: 270, help: "From the tracker on the fabric's Negotiation tab: the agreed price, or while it is open the mill's latest price (our counter if the mill has not quoted)" },
        { id: "alert", header: "Quote alert", width: 290, help: "Why a newly quoted fabric needs a look before its price is accepted: above its range against should-cost, the mill's sums are off, it repeats an order, or the quote is far below should-cost. It goes when marked seen (the cell then says Seen), or when the price is agreed in the tracker" },
        { id: "fab_group", header: "Fab group", width: 130, type: "fabgroup", help: "Purchase orders: the fabric's Fab group (the same construction in any colour, across mills), from the purchase history. Click it for the group's page; the chart button shows the price over time" },
        { id: "rates_of", header: "Rates of", width: 200, wrap: true, hidden: true, help: "Which rates the costing is on: a quote on today's rates; a purchase order on the yarn rates of its order month where a dated rate exists, else today's (stage 5)" },
        { id: "status", header: "Status", width: 120, type: "edit-dd", options: STATUS, help: "A label for the fabric. Kept on the server: everyone sees the same, with who changed it and when (the Item tab)" },
        { id: "remarks", header: "Remarks", width: 170, type: "edit-text", help: "A note on the fabric. Kept on the server: everyone sees the same, with who changed it and when (the Item tab)" },
        { id: "route", header: "Route", width: 90 },
        { id: "weave", header: "Weave", width: 90 },
        { id: "finish", header: "Finish", width: 140 },
        { id: "pattern", header: "Pattern", width: 80 },
        { id: "warp", header: "Warp", width: 100 },
        { id: "weft", header: "Weft", width: 100 },
        { id: "epippi", header: "EPI × PPI", width: 80, value: r => r.epi ? `${n0(r.epi)} × ${n0(r.ppi)}` : "" },
        { id: "width", header: "Width (in)", width: 70, type: "num", fmt: v => v ? Number(v).toFixed(1) : "" },
        { id: "order_size", header: "Order size", width: 110, wrap: true, fmt: v => v === null || v === undefined ? "" : RP.kit.sizeLabel(v) },          // the slab ending at 3,000 m said as 2,999 (package D)
        { id: "source", header: "Source", width: 110, wrap: true },
        { id: "image", header: "Route tag", width: 60, type: "thumb", hidden: true, help: "The route, as a coloured tag (there is no picture of the cloth). Hidden at first; never on a phone" },
        { id: "rowstatus", header: "", width: 50, type: "status" },
      ],
      savedSearches: [
        { name: "Default", filters: {} },
        { name: "Firm verdicts only", filters: { trust: ["Firm"] } },
        { name: "Above the range against should-cost", filters: { band: ["Push", "Ask break-up, above range"] } },
        { name: "Ask for the break-up", filters: { band: ["Ask break-up"] } },
        { name: "More than 20% above should-cost (any verdict)", filters: { gap_pct: { min: "20", max: "" } } },
        { name: "Third kept aside (fair test)", filters: { held_back: ["Yes"] } },
        { name: "Orders of 3,000 m and above", filters: { order_size: ["3,000 m and above"] } },
      ],
      sortFields: [["code", "Fabric code"], ["description", "Description"], ["supplier", "Supplier"], ["should", "Should-cost"], ["price", "Paid Rs/m"], ["gap_pct", "Gap % (any verdict)"], ["push_first", "Push on firm verdicts first"], ["excess", "Gap Rs (total, firm first)"], ["excess_all", "Gap Rs (total, firm and unsure together)"], ["band", "Verdict (most to ask about first)"], ["nego", "Negotiation (agreed first, then open)"], ["metres", "Metres"], ["added", "Added on"]],
      filterAttrs: [
        { id: "supplier", label: "Supplier" }, { id: "mill", label: "Mill (every spelling)" }, { id: "route", label: "Route" }, { id: "weave_group", label: "Weave group" }, { id: "weave", label: "Weave" },
        { id: "finish", label: "Finish" }, { id: "pattern", label: "Pattern" }, { id: "warp", label: "Warp yarn" }, { id: "weft", label: "Weft yarn" },
        { id: "order_size", label: "Order size" }, { id: "fab_group", label: "Fab group" }, { id: "nego_status", label: "Negotiation" }, { id: "has_alert", label: "Quote alert to look at" }, { id: "band", label: "Verdict (range against should-cost)" }, { id: "trust", label: "Tool sure?" }, { id: "status", label: "Status" }, { id: "held_back", label: "Kept aside as a fair test" },
        { id: "placeholder", label: "Placeholder rates used" }, { id: "should", label: "Should-cost Rs/m", num: true }, { id: "price", get label() { return priceHead(); }, num: true },
        { id: "gap_pct", label: "Gap %", num: true }, { id: "metres", label: "Metres", num: true }, { id: "added", label: "Added on", date: true },
      ],
      moreActions: ["Download Excel", "Create cost", "Bulk upload", "Compare", "Negotiation pack"],
    },
  },
  // the left rail: Home, Right cost and one Prices menu. Everything about costing a fabric is in the "+" popup.
  rail: [
    { id: "home", icon: "home", label: "Home", hash: "dashboard" },
    { id: "costs", icon: "list", label: "Right cost", hash: "rightcost" },
    { id: "prices", icon: "chart", label: "Prices", fly: "prices" },
    { id: "purchases", icon: "box", label: "Purchases", fly: "purchases" },          // purchase history (GP, 30 Nov 2026: its own entry)
  ],
  flyouts: {
    prices: { title: "Prices and rates", icon: "chart", groups: [
      ["Market prices", [["Yarn prices", "#yarn"], ["Cotton prices", "#cotton"], ["Exchange rates", "#fx"], ["Bring in prices", "#intake"]]],
      ["Forecast and budget", [["Yarn forecast", "#forecast"], ["Budget", "#budget"]]],
      ["Rate master", [["Rate tables", "#rates"], ["Mill rate card", "#ratecard"], ["Mill cost sheets", "#costsheets"], ["Calculation settings", "#settings"]]],
      ["Costing setup", ["Rating scale types", "Rating scales", "Cost sheet types", "Material cost configuration", "Seasonal exchange rates"].map(n => [n, "#lib/" + n])],
      ["Sourcing setup", ["Payment terms", "Delivery terms", "Sample type"].map(n => [n, "#lib/" + n])]] },
    purchases: { title: "Purchases", icon: "box", groups: [
      ["Orders", [["Purchase files", "#purchase-files"], ["Purchase lines", "#purchase-lines"]]],
      ["Fabrics", [["Fab library", "#fab-library"], ["Fab groups", "#groups"]]]] },
  },
  // setup lists kept in this browser that the costing does not read yet: hidden from the Prices menu until they are used
  // (their pages and code stay; an admin can show them with "Show unused lists" at the foot of the menu)
  unusedGroups: ["Costing setup", "Sourcing setup"],
  // the pages of the shell under Home and Prices (their code is in web/pages/): section and title, and each section's tabs
  frames: {
    dashboard: ["Home", "Dashboard"], pilot: ["Home", "Pilot results"],
    yarn: ["Prices", "Yarn prices"], cotton: ["Prices", "Cotton prices"], intake: ["Prices", "Bring in prices"],
    rates: ["Prices", "Rate tables"], ratecard: ["Prices", "Mill rate card"], costsheets: ["Prices", "Mill cost sheets"], settings: ["Prices", "Calculation settings"],
  },
  sections: { Home: ["dashboard", "pilot"], Prices: ["yarn", "cotton", "intake", "rates", "ratecard", "costsheets", "settings"] },
  popupTabs: [["cost", "Create cost"], ["bulk", "Bulk upload"], ["compare", "Compare"], ["pack", "Negotiation pack"]],
};
const ICONS = {
  logo: '<path d="M7 19V5h6.5a4.5 4.5 0 0 1 0 9H10m3.5 0 4.5 5"/>',
  home: '<path d="M4 11 12 4l8 7v8a1 1 0 0 1-1 1h-4v-6h-6v6H5a1 1 0 0 1-1-1z"/>',
  list: '<path d="M8 6h12M8 12h12M8 18h12M4 6h.01M4 12h.01M4 18h.01"/>',
  fabric: '<path d="M4 6c3-2 5 2 8 0s5-2 8 0v12c-3 2-5-2-8 0s-5 2-8 0z"/>',
  chart: '<path d="M4 17l5-5 4 4 7-8M15 8h5v5"/>',
  table: '<rect x="4" y="4" width="16" height="16" rx="2"/><path d="M4 10h16M10 4v16"/>',
  box: '<path d="M12 3 20 7.5v9L12 21l-8-4.5v-9z"/><path d="M4 7.5 12 12l8-4.5M12 12v9"/>',
  tools: '<circle cx="6" cy="6" r="2.5"/><circle cx="6" cy="18" r="2.5"/><path d="M8 7.5 20 18M8 16.5 20 6"/>',
  bell: '<path d="M6 16V11a6 6 0 0 1 12 0v5l2 2H4z"/><path d="M10 20a2 2 0 0 0 4 0"/>',
  clock: '<circle cx="12" cy="12" r="8.5"/><path d="M12 7v5l3 2"/>',
  bookmark: '<path d="M6 3h12v18l-6-4-6 4z"/>',
  download: '<path d="M7 18a4.5 4.5 0 0 1-.5-9A6 6 0 0 1 18 9.5a4 4 0 0 1-.5 8.5"/><path d="M12 11v9m0 0-3-3m3 3 3-3"/>',
  gear: '<circle cx="12" cy="12" r="3"/><path d="M12 3v3M12 18v3M3 12h3M18 12h3M5.6 5.6l2.1 2.1M16.3 16.3l2.1 2.1M18.4 5.6l-2.1 2.1M7.7 16.3l-2.1 2.1"/>',
  search: '<circle cx="11" cy="11" r="6"/><path d="m20 20-4.5-4.5"/>',
  exact: '<circle cx="11" cy="11" r="6"/><circle cx="11" cy="11" r="2"/><path d="m20 20-4.5-4.5"/>',
  arrow: '<path d="M5 12h14m-5-5 5 5-5 5"/>',
  cards: '<rect x="4" y="4" width="7" height="7" rx="1"/><rect x="13" y="4" width="7" height="7" rx="1"/><rect x="4" y="13" width="7" height="7" rx="1"/><rect x="13" y="13" width="7" height="7" rx="1"/>',
  rows: '<path d="M4 6h16M4 12h16M4 18h16"/>',
  filter: '<path d="M4 5h16l-6 7v6l-4 2v-8z"/>',
  dots: '<circle cx="12" cy="5" r="1.4"/><circle cx="12" cy="12" r="1.4"/><circle cx="12" cy="19" r="1.4"/>',
  sort: '<path d="M8 4v16m0 0-3-3m3 3 3-3M16 20V4m0 0-3 3m3-3 3 3"/>',
  cols: '<path d="M4 5h16v14H4zM10 5v14M15 5v14"/>',
  x: '<path d="M6 6l12 12M18 6 6 18"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  img: '<rect x="3" y="5" width="18" height="14" rx="2"/><circle cx="9" cy="10" r="2"/><path d="m21 16-5-5-8 8"/>',
  edit: '<path d="M4 20h4L19 9l-4-4L4 16z"/>',
  share: '<circle cx="6" cy="12" r="2.5"/><circle cx="18" cy="6" r="2.5"/><circle cx="18" cy="18" r="2.5"/><path d="m8.2 11 7.6-4M8.2 13l7.6 4"/>',
  pin: '<path d="M12 21s-6-5.5-6-11a6 6 0 0 1 12 0c0 5.5-6 11-6 11z"/><circle cx="12" cy="10" r="2"/>',
  pdf: '<path d="M6 3h9l4 4v14H6z"/><path d="M15 3v4h4M9 13h6M9 17h4"/>',
  comment: '<path d="M4 5h16v11H9l-5 4z"/>',
  open: '<path d="M14 4h6v6M20 4l-9 9M18 14v6H4V6h6"/>',
  user: '<circle cx="12" cy="8" r="3.6"/><path d="M4.5 20a7.5 7.5 0 0 1 15 0"/>',
  alert: '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5v5.5M12 16.5h.01"/>',
  inbox: '<path d="M4 13 6.5 5h11L20 13v6H4z"/><path d="M4 13h5l1 2h4l1-2h5"/>',
};
const svg = (name, extra = "") => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" ${extra}>${ICONS[name] || ""}</svg>`;

// ================================================================== STATE
const store = {
  get(k, d) { try { const v = localStorage.getItem("rc-" + k); return v === null ? d : JSON.parse(v); } catch (e) { return d; } },
  set(k, v) { try { localStorage.setItem("rc-" + k, JSON.stringify(v)); } catch (e) { /* private window: kept for this visit only */ } },
};
// a phone (under 700 px wide or 500 px high): the page scrolls as a whole, cards are the first view, only the fabric code stays put in the list
const PHONE_Q = matchMedia("(max-width: 699.98px), (max-height: 499.98px)"), phone = () => PHONE_Q.matches;      // landscape phones too
const priceHead = () => ({ "Purchase orders": "Paid Rs/m", "Fabric list": "Quoted Rs/m" })[state.cls] || "Paid or quoted Rs/m";
const viewKey = () => phone() ? "viewPhone" : "view", viewFirst = () => store.get(viewKey(), phone() ? "card" : "list");
const state = {
  module: "costs", cls: store.get("cls", "Purchase orders"), tab: "items", view: viewFirst(), supSort: { field: "n", dir: "desc" },
  search: { text: "", mode: store.get("searchMode", "like"), active: null }, filters: {}, costedOnly: false,
  sort: { field: "push_first", dir: "desc" }, saved: "Default", selection: new Set(), shown: CONFIG.pageSize, cardSize: store.get("cardSize", 115),
  colOrder: store.get("colOrder", null), colHidden: new Set(store.get("colHidden", [])), colShown: new Set(store.get("colShown", [])), colWidth: store.get("colWidth", {}),
  negos: {}, negoKinds: [], alerts: { count: 0, ids: {}, kinds: {} }, edits: {}, pending: {}, userSearches: store.get("searches", []), recent: store.get("recent", []), bookmarks: store.get("bookmarks", []),
  me: { initials: "RP", name: "Signed-in user", email: "" }, library: null, libs: store.get("libs", {}),
  downloads: [], log: store.get("log", []), rows: [], counts: {}, detail: null, loading: false,
};

// ================================================================== UTILS
const $ = (s, el = document) => el.querySelector(s);
function h(tag, attrs, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "class") el.className = v; else if (k === "html") el.innerHTML = v; else if (k === "style" && typeof v === "object") Object.assign(el.style, v);
    else if (k.startsWith("on")) el.addEventListener(k.slice(2), v); else el.setAttribute(k, v === true ? "" : v);
  }
  for (const kid of kids.flat(Infinity)) if (kid !== null && kid !== undefined && kid !== false) el.append(kid);
  return el;
}
// replaceChildren turns an array or a null into text: flatten and drop the empties first
const fill = (el, ...kids) => { el.replaceChildren(...kids.flat(Infinity).filter(k => k !== null && k !== undefined && k !== false)); return el; };
const keyOf = r => `${r.source}|${r.id || r.code}`;
const negoOf = k => { const n = state.negos[k]; return n && n.events && n.events.length ? n : null; };      // a fabric whose steps were all removed keeps only its log
const val = (r, id) => {
  const col = CONFIG.modules.costs.columns.find(c => c.id === id);
  if (id === "status") return (state.pending[keyOf(r)] || {}).status ?? ((state.edits[keyOf(r)] || {}).status || "Not started");
  if (id === "remarks") return (state.pending[keyOf(r)] || {}).remarks ?? (state.edits[keyOf(r)] || {}).remarks ?? "";
  if (id === "held_back") return r.held_back === null || r.held_back === undefined ? "" : r.held_back ? "Yes" : "No";
  if (id === "placeholder") return r.placeholders ? "Yes" : "No";
  if (id === "trust") return !r.trust ? "" : r.trust.level === "firm" ? "Firm" : "Tool unsure";
  if (id === "excess_all") return r.excess;
  if (id === "added") return r.id || r.added || "";            // list ids carry the time they were added
  if (id === "nego" || id === "nego_status") { const n = negoOf(keyOf(r)); if (!n) return id === "nego" ? "" : "Not tracked"; const s_ = n.summary;
    if (id === "nego_status") return s_.status;
    const d = s_.won_per_m, chk = s_.warnings.length ? "Check a step \u00B7 " : "";
    if (s_.status === "Agreed") return chk + `Agreed Rs ${n2(s_.agreed)}` + (s_.first === null ? " (no mill quote)" : d === 0 ? " (the first quote)" : ` (${n2(Math.abs(d))} ${d > 0 ? "below" : "above"} first quote)`);
    return chk + (s_.reopened !== null ? "Open again, " : "Open, ") + (s_.latest !== null ? `mill at Rs ${n2(s_.latest)}` : `our counter Rs ${n2(s_.counter)}`); }
  if (id === "alert" || id === "has_alert") { const a = r.source === "Fabric list" ? (state.alerts.all || {})[r.id] : null, live = a && a.state === "live";
    if (id === "has_alert") return live ? "Yes" : a ? (a.state === "seen" ? "Seen" : "Agreed since") : "No";
    return a ? (live ? "" : a.state === "seen" ? "Seen \u00B7 " : "Agreed since \u00B7 ") + [...new Set(a.flags.map(f => (state.alerts.kinds || {})[f.kind] || f.kind))].join("; ") : ""; }
  if (id === "band_rank") return { "Push": 0, "Ask break-up, above range": 1, "Check quote": 2, "Ask break-up": 3, "Below": 4, "Fair": 5 }[r.band] ?? 6;
  if (col && col.value) return col.value(r);
  return r[id];
};
/* One toast at a time (package E, as Mailhub's): it stays about 10 seconds, waits while a finger or the pointer is on it
   or it has the focus, has a close button, and an Undo where the change can be undone: toast(msg, ok, { undo, label }).
   It is a polite status line (role="status"), never in the way of the page's own buttons. */
const TOAST_MS = 10000;
function toast(msg, ok = true, opts = {}) {
  const t = $("#toast");
  const shut = () => { clearTimeout(toast.t); toast.left = 0; t.hidden = true; };
  fill(t, ok ? h("span", { class: "ok" }, "✓") : null, h("span", { class: "tmsg" }, msg),
    opts.undo ? h("button", { type: "button", class: "tact", onclick: async () => { shut(); try { await opts.undo(); } catch (e) { toast(e.message || String(e), false); } } }, opts.label || "Undo") : null,
    h("button", { type: "button", class: "tx", "aria-label": "Close the message", onclick: shut }, "\u2715"));
  t.classList.toggle("withact", !!opts.undo);
  t.hidden = false; toast.left = TOAST_MS; toastRun();
  if (!toast.bound) {
    toast.bound = true;
    const hold = () => { if (toast.left > 0 && toast.t) { clearTimeout(toast.t); toast.t = null; toast.left = Math.max(1500, toast.left - (Date.now() - toast.from)); } };
    const go = () => { if (!t.hidden && !toast.t && toast.left > 0 && !t.matches(":hover") && !t.contains(document.activeElement)) toastRun(); };
    for (const ev of ["pointerenter", "pointerdown", "touchstart", "focusin"]) t.addEventListener(ev, hold, { passive: true });
    for (const ev of ["pointerleave", "touchend", "touchcancel", "focusout"]) t.addEventListener(ev, () => setTimeout(go, 0), { passive: true });
  }
}
function toastRun() { const t = $("#toast"); clearTimeout(toast.t); toast.from = Date.now(); toast.t = setTimeout(() => { toast.t = null; toast.left = 0; t.hidden = true; }, toast.left); }
const tip = $("#tip");
const NO_HOVER = matchMedia("(hover: none)");          // a touch screen: no tooltips (a tapped button's would stay over a sheet)
function tipOn(el, text) {
  el.setAttribute("aria-label", text);
  el.addEventListener("mouseenter", () => { if (NO_HOVER.matches) return; tip.textContent = text; tip.hidden = false; const r = el.getBoundingClientRect(); tip.style.left = Math.min(r.left, innerWidth - tip.offsetWidth - 8) + "px"; tip.style.top = (r.bottom + 6) + "px"; });
  el.addEventListener("mouseleave", () => { tip.hidden = true; });
  el.addEventListener("focus", () => { if (!NO_HOVER.matches) el.dispatchEvent(new Event("mouseenter")); });
  el.addEventListener("blur", () => { tip.hidden = true; });
  return el;
}
const ib = (icon, label, onclick, extra = {}) => ibIcon(icon, label, onclick, extra);
const ibIcon = (icon, label, onclick, extra = {}) => tipOn(h("button", Object.assign({ type: "button", class: "ib", onclick, html: svg(icon) }, extra)), label);      // tipOn names it (aria-label); on a touch screen a fabric's page adds its words (.lbl2)
function closeLayers(going) { const sheet = (!$("#flyout").hidden || !!liveSheet) && sheetStep(); sheetGone(); document.querySelectorAll(".menu, .scrim, .side, .colpanel, .bsheet").forEach(e => e.remove()); $("#drawer").hidden = true; $("#flyout").hidden = true; tip.hidden = true; railActive(); if (sheet && !going) history.back(); }
/* ------------------------------------------------------------------ bottom sheets (package E, phones only)
   On a phone the side panel's menus (Prices, Settings and account), Right cost's Sort and filter and every ⋮ menu open as
   one kind of sheet from the bottom edge (Mailhub's): a handle, a title, a 44 px ×, rows of 52 px or more, at most 90% of
   the screen high with its own scroll, the page beneath dimmed and held still. A tap beside it is decided by where the
   finger is (the pointerdown below); Back closes only the sheet (it is a step in the history, package C); a page picked in
   it takes the sheet's step. On a computer none of this applies: the menus and the side panel are as they were. */
let liveSheet = null;          // { el, shut, from }: the sheet open now (one at a time)
function sheetOpened(el, shut) {
  if (liveSheet && liveSheet.el !== el) { const old = liveSheet; liveSheet = null; old.shut(); }
  const fresh = !liveSheet;
  liveSheet = { el, shut, from: liveSheet ? liveSheet.from : document.activeElement };
  document.documentElement.classList.add("sheet-open");
  if (!el.getAttribute("role")) el.setAttribute("role", "dialog");
  el.setAttribute("aria-modal", "true");
  if (!el.getAttribute("aria-label") && !el.getAttribute("aria-labelledby")) { const t = el.querySelector(".ttl, .bshead h2, .hd"); if (t) el.setAttribute("aria-label", t.textContent.trim()); }
  if (fresh || !el.contains(document.activeElement)) { const x = el.querySelector(".flyx, .bsx, .hd .ib, button"); if (x) try { x.focus({ preventScroll: true }); } catch (e) { /* not focusable */ } }
  if (!sheetStep()) history.pushState({ rpSheet: 1 }, "", location.href);
}
// the focus stays in the open sheet (Tab and Shift+Tab go round it)
addEventListener("keydown", e => {
  if (e.key !== "Tab" || !liveSheet) return;
  const f = [...liveSheet.el.querySelectorAll("button, select, input, textarea, a[href], [tabindex]:not([tabindex='-1'])")].filter(x => !x.disabled && x.getClientRects().length);
  if (!f.length) return;
  const first = f[0], last = f[f.length - 1];
  if (!liveSheet.el.contains(document.activeElement)) { e.preventDefault(); first.focus(); }
  else if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
  else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
}, true);
// the sheet's state is let go (the element is left to the caller); the focus goes back to what opened it
function sheetGone() {
  const s = liveSheet; liveSheet = null; document.documentElement.classList.remove("sheet-open");
  if (s && s.from && s.from.isConnected && s.from.focus && !s.from.closest(".bsheet, #flyout")) { try { s.from.focus({ preventScroll: true }); } catch (e) { /* not focusable */ } }
  return s;
}
// close the sheet open now: × , a tap beside it, Escape, a choice made in it (back: give its history step back)
// (a promise that is kept once Back has given the step back, so what the choice does next lands after it)
function shutSheet(back = true) {
  const s = sheetGone(); if (s) s.shut();
  if (!(s && back && sheetStep())) return Promise.resolve();
  return new Promise(done => { const f = () => { removeEventListener("popstate", f); clearTimeout(t); done(); }; const t = setTimeout(f, 500); addEventListener("popstate", f); history.back(); });
}
// a sheet of its own (Sort and filter, a ⋮ menu): handle, title and ×, a body that scrolls, an optional foot
function bottomSheet(title, body, foot, cls) {
  const el = h("div", { class: "bsheet" + (cls ? " " + cls : ""), role: "dialog", "aria-modal": "true", "aria-label": title },
    h("div", { class: "bshandle", "aria-hidden": "true" }),
    h("div", { class: "bshead" }, h("h2", {}, title), h("button", { type: "button", class: "bsx", "aria-label": "Close", onclick: () => shutSheet(), html: svg("x") })),
    h("div", { class: "bsbody" }, body), foot ? h("div", { class: "bsfoot" }, foot) : null);
  document.body.append(el);
  sheetOpened(el, () => el.remove());
  return el;
}
function menu(anchor, items, opts = {}) {
  document.querySelectorAll(".menu").forEach(e => e.remove());
  if (phone()) {
    // a phone: the menu is a bottom sheet, its title the button's name; a choice closes it (its step given back) first
    const rows = items.map(it => it === "-" ? h("hr") : it.head ? h("div", { class: "mh" }, it.head) : h("button", { type: "button", role: "menuitem", class: it.on ? "on" : null, "aria-current": it.on ? "true" : null, onclick: () => { shutSheet().then(() => it.run()); } }, it.label, it.on ? h("span", { class: "mon", "aria-hidden": "true" }, "\u2713") : null));
    return bottomSheet(opts.title || anchor.getAttribute("aria-label") || anchor.textContent.trim() || "Menu", h("div", { class: "menu msheet", role: "menu" }, rows));
  }
  const m = h("div", { class: "menu", role: "menu" }, items.map(it => it === "-" ? h("hr") : it.head ? h("div", { class: "mh" }, it.head) : h("button", { type: "button", role: "menuitem", class: it.on ? "on" : null, onclick: () => { m.remove(); it.run(); } }, it.label)));
  document.body.append(m);
  const r = anchor.getBoundingClientRect();
  m.style.top = Math.min(r.bottom + 4, innerHeight - m.offsetHeight - 8) + "px";
  m.style.left = Math.max(8, Math.min(opts.right ? r.right - m.offsetWidth : r.left, innerWidth - m.offsetWidth - 8)) + "px";
  const first = m.querySelector("button"); if (first) first.focus();
  setTimeout(() => addEventListener("mousedown", function off(e) { if (!m.contains(e.target)) { m.remove(); removeEventListener("mousedown", off); } }), 0);
  return m;
}
function dialog(title, body, actions) {
  const d = h("div", { class: "dialog", role: "dialog", "aria-modal": "true", "aria-label": title }, h("h2", {}, title), body, h("div", { class: "acts" }, actions));
  const s = h("div", { class: "scrim", onmousedown: e => { if (e.target === s) s.remove(); } }, d);
  $("#layer").append(s);
  const f = d.querySelector("input, select, textarea, button"); if (f) f.focus();
  return s;
}
function addLog(text, server) { state.log.unshift(Object.assign({ at: new Date().toISOString(), text }, server ? { server: true } : {})); state.log = state.log.slice(0, 300); store.set("log", state.log); }
const ago = iso => { const s = (Date.now() - new Date(iso)) / 1000; return s < 60 ? "just now" : s < 3600 ? `${Math.round(s / 60)} minutes ago` : s < 86400 ? `${Math.round(s / 3600)} hours ago` : `${Math.round(s / 86400)} days ago`; };
// is the tool sure of the verdict (rules/rightcost.py trust): a badge for the row, the card and the supplier page
const trustBadge = (r, full, wrap) => !r.trust ? null : h("span", { class: "trust " + r.trust.level, title: [r.trust.label].concat(r.trust.reasons || []).join(". "),
  style: `display:inline-block;max-width:100%;overflow:hidden;${wrap ? "white-space:normal;" : "text-overflow:ellipsis;white-space:nowrap;"}vertical-align:middle;padding:0 6px;border-radius:8px;font-size:12px;font-weight:700;line-height:18px;border:1px solid currentColor;color:${r.trust.level === "firm" ? "var(--link)" : "#B07A00"}` },
  r.trust.level === "firm" ? "Firm" : full ? r.trust.label : "Tool unsure");
const extras = rows => Object.fromEntries(rows.map(r => [keyOf(r), { status: val(r, "status"), remarks: val(r, "remarks") }]));
async function download(path, body, name) {
  const r = await fetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  if (!r.ok) throw new Error(r.statusText);
  const url = URL.createObjectURL(await r.blob()), a = h("a", { href: url, download: name });
  document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(url), 3000);
  state.downloads.unshift({ name, at: new Date().toISOString() });
}

// ------------------------------------------------------------------ the rows shown: class, search, filters, sort
function terms(text) { return (/[\n,\t]/.test(text) ? text.split(/[\n,\t]+/) : text.split(/ +/)).map(t => t.trim()).filter(Boolean); }
function filtered() {
  let rows = state.rows.filter(r => state.cls === "*" || r.source === state.cls);
  const s = state.search.active;
  if (s) {
    const ts = terms(s.text).map(t => t.toLowerCase());
    if (s.mode === "exact") rows = rows.filter(r => ts.includes(String(r.code).toLowerCase()));
    else {
      // a pasted list (commas or new lines) finds any of its entries; words typed with spaces must all match
      const list = /[\n,\t]/.test(s.text), hay = r => [r.code, r.description, r.supplier, r.fab_group].map(v => String(v || "").toLowerCase()).join(" \u0001 ");
      rows = rows.filter(r => list ? ts.some(t => hay(r).includes(t)) : ts.every(t => hay(r).includes(t)));
    }
  }
  for (const [id, f] of Object.entries(state.filters)) {
    if (id === "_codes") { const set = new Set(f); rows = rows.filter(r => set.has(keyOf(r))); continue; }
    if (Array.isArray(f)) { if (f.length) rows = rows.filter(r => f.includes(String(val(r, id) ?? ""))); }
    else if (f.date) rows = rows.filter(r => { const v = String(r[id] || "").slice(0, 10); return v && (!f.from || v >= f.from) && (!f.to || v <= f.to); });
    else rows = rows.filter(r => { const v = Number(val(r, id)); return val(r, id) !== null && val(r, id) !== "" && (f.min === "" || f.min === undefined || v >= Number(f.min)) && (f.max === "" || f.max === undefined || v <= Number(f.max)); });
  }
  if (state.costedOnly) rows = rows.filter(r => r.should !== null && r.should !== undefined);
  const { field, dir } = state.sort, k = dir === "asc" ? 1 : -1, f2 = field === "band" ? "band_rank" : field === "push_first" ? "excess" : field;
  // the rupee ranking keeps the verdicts the tool is unsure of apart (UI review, 30 Nov 2026): firm rows first (by default
  // Push first among them), then the unsure ones, then rows with no verdict; within each, by the field chosen
  const tier = field === "push_first" ? r => !r.trust ? 3 : r.trust.level !== "firm" ? 2 : r.band === "Push" ? 0 : 1
    : field === "excess" ? r => !r.trust ? 2 : r.trust.level !== "firm" ? 1 : 0 : null;
  return [...rows].sort((a, b) => {
    if (tier) { const ta = tier(a), tb = tier(b); if (ta !== tb) return ta - tb; }
    const x = val(a, f2), y = val(b, f2);
    if (x === null || x === undefined || x === "") return 1; if (y === null || y === undefined || y === "") return -1;
    return (typeof x === "number" && typeof y === "number" ? x - y : String(x).localeCompare(String(y), "en", { numeric: true })) * k;
  });
}
function missingCodes() {
  // codes not in this view: either in another view (say which) or nowhere
  const s = state.search.active; if (!s) return [];
  const here = new Set(state.rows.filter(r => state.cls === "*" || r.source === state.cls).map(r => String(r.code).toLowerCase()));
  const where = {}; for (const r of state.rows) where[String(r.code).toLowerCase()] = r.source;
  const ts = /[\n,\t]/.test(s.text) || s.mode === "exact" ? terms(s.text) : [];
  return ts.filter(t => s.mode === "exact" ? !here.has(t.toLowerCase()) : !state.rows.some(r => (state.cls === "*" || r.source === state.cls) && [r.code, r.description, r.supplier, r.fab_group].some(v => String(v || "").toLowerCase().includes(t.toLowerCase()))))
    .map(t => ({ t, elsewhere: here.has(t.toLowerCase()) ? null : where[t.toLowerCase()] || null }));
}
// COLUMNS. The default (no order saved) is CONFIG's order, money first. A saved order is kept (the frozen columns lead it);
// a column is shown unless it was unticked, or it is hidden at first or empty for every row in view and was not ticked since.
// A phone freezes only the fabric code and never shows the Image column.
const headOf = c => c.head ? c.head() : c.header;
const isPin = c => phone() ? c.id === "code" : !!c.pinned;
const fixedCol = c => c.pinned || c.type === "status";
function emptyCols(rows) {
  const out = new Set();
  for (const c of CONFIG.modules.costs.columns) {
    if (fixedCol(c) || (c.type || "").startsWith("edit")) continue;
    const has = c.type === "fabgroup" ? r => r.fab_group || r.fab_group_name : c.type === "thumb" ? r => r.route : r => { const v = val(r, c.id); return v !== null && v !== undefined && String(c.fmt ? c.fmt(v) : v) !== ""; };
    if (!rows.some(has)) out.add(c.id);
  }
  return out;
}
function colShown(c, empty) {
  if (fixedCol(c)) return true;
  if (c.id === "image" && phone()) return false;
  if (state.colHidden.has(c.id)) return false;
  if (state.colShown.has(c.id)) return true;
  return !c.hidden && !empty.has(c.id);
}
function colOrder() {
  const all = CONFIG.modules.costs.columns, order = state.colOrder || all.map(c => c.id);
  const cols = order.map(id => all.find(c => c.id === id)).filter(Boolean);
  for (const c of all) if (!cols.includes(c)) cols.splice(cols.length - (cols[cols.length - 1] && cols[cols.length - 1].type === "status" ? 1 : 0), 0, c);
  const lead = all.filter(c => c.pinned);
  return [...lead, ...cols.filter(c => !lead.includes(c))];
}
function columns(rows) {
  const empty = emptyCols(rows || filtered());
  return colOrder().filter(c => colShown(c, empty));
}
function resetColumns() {
  state.colOrder = null; state.colHidden.clear(); state.colShown.clear(); state.colWidth = {};
  store.set("colOrder", null); store.set("colHidden", []); store.set("colShown", []); store.set("colWidth", {});
}
// END COLUMNS
const widthOf = c => state.colWidth[c.id] || (phone() && c.id === "code" ? 132 : c.width);          // a phone: the frozen code just wide enough to be read whole (package E follow-up)        // a phone: a narrow frozen code (the full code on its page)
function rerunWithSkeleton() { state.loading = true; state.shown = CONFIG.pageSize; render(); setTimeout(() => { state.loading = false; render(); }, 400); }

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

// the sort fields of the tab in view: the Items tab's, or the Suppliers tab's own columns
const supSortFields = () => SUP_COLS.filter(c => c.id).map(c => [c.id, c.sort || c.label()]);
const sortState = () => state.tab === "suppliers" ? state.supSort : state.sort;
const sortFields = () => state.tab === "suppliers" ? supSortFields() : CONFIG.modules.costs.sortFields.map(([k, l]) => [k, k === "price" ? priceHead() : l]);
// the name of what the list is sorted by: a sort field's, else the header of the column clicked (never a bare key)
const sortName = () => { const st = sortState(), f = sortFields().find(x => x[0] === st.field); if (f) return f[1];
  const c = CONFIG.modules.costs.columns.find(x => x.id === st.field || (x.id === "epippi" && st.field === "epi")); return c ? headOf(c) : st.field; };
function setSort(k) {
  if (state.tab === "suppliers") { state.supSort = { field: k, dir: k === "s" ? "asc" : "desc" }; return render(); }
  state.sort.field = k; if (k === "band" || k === "nego") state.sort.dir = "asc"; rerunWithSkeleton();
}
function flipSort() { const st = sortState(); st.dir = st.dir === "asc" ? "desc" : "asc"; if (state.tab === "suppliers") render(); else rerunWithSkeleton(); }
const filtersOn = () => Object.keys(state.filters).filter(k => k !== "_codes").length > 0 || state.costedOnly;
const moreMenu = rows => e => menu(e.currentTarget, [...CONFIG.modules.costs.moreActions.map(a => ({ label: a, run: () => moreAction(a, rows) })),
  state.tab === "items" && state.view === "list" ? { label: "Columns…", run: () => columnChooser() } : null,
  // a phone's rows: compact (three lines, Mailhub-like) or detailed (the cards as they were); kept in this browser
  // a phone's one control for how the rows look (package E): compact rows, the detailed cards, or the table
  ...(phone() && state.tab === "items" ? ["-", { head: "Rows" }, { label: "Compact", on: state.view === "card" && density() === "compact", run: () => { store.set("density", "compact"); setView("card"); } },
    { label: "Detailed", on: state.view === "card" && density() === "detailed", run: () => { store.set("density", "detailed"); setView("card"); } },
    { label: "Table", on: state.view === "list", run: () => setView("list") }] : [])].filter(Boolean), { right: true, title: "More" });
/* a phone's Right cost rows (package E): "compact" (default) or "detailed" (package A's cards), per browser */
const density = () => { const d = store.get("density", "compact"); return d === "detailed" ? "detailed" : "compact"; };
function toolbar(rows) {
  const mod = CONFIG.modules.costs, s = state.search, st = sortState(), items = state.tab === "items";
  const input = h("input", { class: "search", id: "search", type: "search", enterkeyhint: "search", placeholder: phone() ? "Search" : "Search code, name, supplier or Fab group", value: s.text, "aria-label": "Search code, name, supplier or Fab group" });
  input.addEventListener("input", () => { s.text = input.value; });
  input.addEventListener("keydown", e => { if (e.key === "Enter") runSearch(s.mode); });
  input.addEventListener("paste", e => { const t = e.clipboardData.getData("text"); if (/[\n\t]/.test(t)) { e.preventDefault(); s.text = terms(t).join(", "); input.value = s.text; } });
  const sch = s.active ? h("span", { class: "chip" }, `${s.active.mode === "exact" ? "Exact" : "Search"}: ${s.active.text.length > 40 ? s.active.text.slice(0, 40) + "…" : s.active.text}`, tipOn(h("button", { type: "button", onclick: () => { s.active = null; s.text = ""; rerunWithSkeleton(); } }, "✕"), "Clear the search")) : null;
  const more = ib("dots", "More", moreMenu(rows));
  if (phone()) {
    // a phone: one row, the search and a button for the rest; the count and the search's chip go on the line below
    const sf = h("button", { type: "button", class: "selbtn sfbtn", "aria-haspopup": "dialog", onclick: sortSheet, "aria-label": "Sort and filter" }, h("span", { html: svg("filter") }), h("span", { class: "sft" }, "Sort and filter"), filtersOn() ? h("span", { class: "dot" }) : null);
    return h("div", { class: "toolbar rctool" }, input, sf, more);      // New cost is in the ⋮ menu (Create cost)
  }
  const views = items ? [ib("cards", "Cards", () => setView("card"), { class: "ib" + (state.view === "card" ? " on" : ""), "aria-pressed": String(state.view === "card") }),
    ib("rows", "List", () => setView("list"), { class: "ib" + (state.view === "list" ? " on" : ""), "aria-pressed": String(state.view === "list") })] : [];
  const slider = items && state.view === "card" ? h("input", { type: "range", class: "slider", min: "80", max: "200", value: String(state.cardSize), "aria-label": "Card size", oninput: e => { state.cardSize = Number(e.target.value); store.set("cardSize", state.cardSize); const c = $(".cards"); if (c) c.style.gridTemplateColumns = `repeat(auto-fill, minmax(${Math.round(state.cardSize * 1.3)}px, 1fr))`; } }) : null;
  const saved = h("button", { type: "button", class: "selbtn", "aria-haspopup": "menu", onclick: e => menu(e.currentTarget, [...mod.savedSearches, ...state.userSearches].map(x => ({ label: x.name, on: state.saved === x.name, run: () => applySaved(x) })).concat(state.userSearches.length ? ["-", { label: "Delete a saved search…", run: deleteSaved }] : [])) }, state.saved, h("span", {}, "▾"));
  const sortNm = sortName();
  const sortIcon = tipOn(h("button", { type: "button", class: "selbtn", html: svg("sort"), onclick: flipSort }), st.dir === "asc" ? (st.field === "added" ? "Oldest to latest" : "Ascending") + ": click for descending" : (st.field === "added" ? "Latest to oldest" : "Descending") + ": click for ascending");
  const sortSel = h("button", { type: "button", class: "selbtn", "aria-haspopup": "menu", "aria-label": "Sort by: " + sortNm, onclick: e => menu(e.currentTarget, sortFields().map(([k, l]) => ({ label: l, on: st.field === k, run: () => setSort(k) }))) }, sortNm, h("span", {}, "▾"));
  const filt = ib("filter", "Filters", () => openDrawer()); if (filtersOn()) filt.append(h("span", { class: "dot" }));
  return h("div", { class: "toolbar rctool" },
    ib("search", "Search: code, description or supplier contains", () => runSearch("like"), { class: "ib" + (s.mode === "like" ? " on" : "") }),
    ib("exact", "Exact search: the fabric code matches exactly", () => runSearch("exact"), { class: "ib" + (s.mode === "exact" ? " on" : "") }),
    h("span", { class: "vdiv" }), input, ib("arrow", "Search", () => runSearch(s.mode)),
    !items || !state.rows.length ? null : h("span", { class: "count", "aria-live": "polite" }, countWords(rows.length, true)), sch,
    h("span", { class: "spacer" }), slider, ...views, saved, h("span", { style: "display:inline-flex;align-items:center" }, sortIcon, sortSel), filt, more);
}
// picks made in the phone's Filters sheet and not applied yet (kept for its next opening): said beside its button
function unappliedWords() {
  const k = openDrawer.kept; if (!k) return "";
  const norm = f => JSON.stringify(Object.keys(f).filter(x => x !== "_codes").sort().map(x => [x, f[x]]));
  if (norm(k.draft) === norm(state.filters) && k.costed === state.costedOnly) return "";
  const n = Object.values(k.draft).reduce((t, f) => t + (Array.isArray(f) ? f.length : 1), 0) + (k.costed ? 1 : 0);
  return ` (${n} picked, not applied)`;
}
// a phone's "Sort and filter": the view, how the search matches, the saved searches, the sort and the filters, in one sheet
function sortSheet() {
  const mod = CONFIG.modules.costs, items = state.tab === "items";
  const row = (label, ...kids) => h("label", { class: "row sfrow" }, h("span", {}, label), ...kids);
  const pick = (label, opts, value, onchange) => { const sel = h("select", { "aria-label": label, onchange: e => onchange(e.target.value) }, opts.map(([v, l]) => h("option", { value: v }, l))); sel.value = value; return row(label, sel); };
  const seg = (label, opts, value, onpick) => h("div", { class: "row sfrow" }, h("span", {}, label), h("div", { class: "seg", role: "group", "aria-label": label },
    opts.map(([v, l]) => h("button", { type: "button", class: "btn line" + (v === value ? " on" : ""), "aria-pressed": String(v === value), onclick: () => { onpick(v); paint(); } }, l))));
  const body = h("div", { class: "sfsheet" });
  const paint = () => fill(body,
    items && !phone() ? seg("View", [["card", "Cards"], ["list", "List"]], state.view, v => setView(v)) : null,          // a phone: ⋮ > Rows
    seg("Search", [["like", "Contains"], ["exact", "Exact code"]], state.search.mode, v => { state.search.mode = v; store.set("searchMode", v); if (state.search.active) runSearch(v); }),
    items ? pick("Saved search", [...mod.savedSearches, ...state.userSearches].map(x => [x.name, x.name]), state.saved, v => applySaved([...mod.savedSearches, ...state.userSearches].find(x => x.name === v))) : null,
    pick("Sort by", sortFields().some(f => f[0] === sortState().field) ? sortFields() : [...sortFields(), [sortState().field, sortName()]], sortState().field, v => { setSort(v); paint(); }),
    seg("Order", [["asc", "Ascending"], ["desc", "Descending"]], sortState().dir, v => { if (sortState().dir !== v) flipSort(); }),
    h("div", { class: "row sfrow" }, h("span", {}, "Filters"), h("button", { type: "button", class: "btn line", onclick: () => leave(openDrawer) }, (filtersOn() ? "Change the filters…" : "Filter the rows…") + unappliedWords()),
      canSave(filtered().length) ? h("button", { type: "button", class: "btn", onclick: () => leave(saveSearchPrompt) }, "Save this search…") : null));
  paint();
  // a phone: the shared bottom sheet (package E); anywhere else (a screen that stopped being a phone meanwhile) the dialog
  let s = null;
  const leave = then => { if (s) { s.remove(); then(); } else shutSheet().then(then); };
  if (phone()) { bottomSheet("Sort and filter", body, h("button", { type: "button", class: "btn fill", onclick: () => shutSheet() }, "Done"), "sfbs"); return; }
  s = dialog("Sort and filter", body, [h("button", { type: "button", class: "btn fill", onclick: () => s.remove() }, "Done")]);
  s.firstElementChild.classList.add("sheet");
}
// "Showing 100 of 1,696 records", "1 record"
const countWords = (n, showing) => n === 1 ? "1 record" : `${showing ? "Showing " : ""}${Math.min(state.shown, n).toLocaleString("en-IN")} of ${n.toLocaleString("en-IN")} records`;
// filters or a search not yet saved under a name: offered as a link, never asked for
const canSave = n => state.tab === "items" && state.saved === "Default" && n > 0 && (Object.keys(state.filters).some(k => k !== "_codes") || !!state.search.active);
function chipsRow(rows) {
  const chips = [], s = state.search;
  if (phone()) {
    if (!state.rows.length) { /* no count while the costings come, or when they could not be loaded */ }
    else if (state.tab === "items") chips.push(h("span", { class: "count", "aria-live": "polite" }, countWords(rows.length, false)));
    else chips.push(h("span", { class: "count" }, `Sorted by ${sortName()} ${state.supSort.dir === "asc" ? "\u25B2" : "\u25BC"}`));
    if (s.active) chips.push(h("span", { class: "chip" }, `${s.active.mode === "exact" ? "Exact" : "Search"}: ${s.active.text.length > 24 ? s.active.text.slice(0, 24) + "…" : s.active.text}`, tipOn(h("button", { type: "button", onclick: () => { s.active = null; s.text = ""; rerunWithSkeleton(); } }, "✕"), "Clear the search")));
  }
  for (const m of missingCodes()) chips.push(m.elsewhere ? h("span", { class: "chip" }, `${m.t} is under ${m.elsewhere === "Fabric list" ? "Fabric list" : "Purchase-order costings"}`, h("button", { type: "button", title: "Show all costings", onclick: () => { state.cls = "*"; store.set("cls", "*"); rerunWithSkeleton(); } }, "\u2192")) : h("span", { class: "chip bad" }, `No Results For: ${m.t}`));
  for (const [id, f] of Object.entries(state.filters)) {
    const a = CONFIG.modules.costs.filterAttrs.find(x => x.id === id);
    const text = id === "_codes" ? `${state.saved}: ${f.length} items` : Array.isArray(f) ? `${a.label}: ${(id === "order_size" ? f.map(RP.kit.sizeLabel) : f).join(", ")}` : f.date ? `${a.label}: ${f.from || "…"} to ${f.to || "…"}` : `${a.label}: ${f.min === "" || f.min === undefined ? "…" : f.min} to ${f.max === "" || f.max === undefined ? "…" : f.max}`;
    chips.push(h("span", { class: "chip" }, text.length > 70 ? text.slice(0, 70) + "…" : text, tipOn(h("button", { type: "button", onclick: () => { delete state.filters[id]; state.saved = "Default"; rerunWithSkeleton(); } }, "✕"), "Remove this filter")));
  }
  if (state.alerts.count && !state.filters.has_alert) chips.push(tipOn(h("button", { type: "button", class: "chip alertchip", onclick: showAlerts }, `${state.alerts.count} quote ${state.alerts.count === 1 ? "alert" : "alerts"} to look at \u2192`), "Show only the fabrics with a quote alert"));
  if (state.costedOnly) chips.push(h("span", { class: "chip" }, "Costed only", h("button", { type: "button", onclick: () => { state.costedOnly = false; rerunWithSkeleton(); } }, "✕")));
  if (canSave(rows.length)) chips.push(h("button", { type: "button", class: "chiplink", onclick: saveSearchPrompt }, "Save this search"));
  if (state.tab === "items" && state.rows.some(r => r.band === "Working it out")) chips.push(h("span", { class: "chip working" }, "Verdicts are being worked out (about 20 seconds); the figures show meanwhile"));
  return chips.length ? h("div", { class: "chips" }, chips) : h("div");
}

function body(rows) {
  state.inView = rows.length;
  if (!state.rows.length && state.loadError) return loadFailed();
  if (!state.rows.length) return skeletonRows();
  if (state.loading) return state.view === "list" ? gridView(rows, true) : skeletonRows();
  if (!rows.length) return emptyState();
  return state.view === "list" ? gridView(rows) : cardView(rows);
}
// the costings could not be loaded and none are kept: the shared error state with Try again (not grey rows for ever)
function loadFailed() {
  if (state.signedOut) return RP.kit.signedOutState();          // Azure's sign-in lapsed: say so, with Sign in (web/offline.js)
  const off = navigator.onLine === false;
  return RP.kit.emptyState({ error: true, icon: off ? "offline" : "alert", title: "The costings could not be loaded",
    line: off ? "You're offline, and no copy of the costings was kept on this device." : "Try again; if it keeps happening, the detail below says why.",
    button: ["Try again", () => { state.loadError = null; render(); load(); }], detail: state.loadError });
}
// back online after the costings failed: ask again by itself
addEventListener("online", () => { if (state.loadError && !state.rows.length) { state.loadError = null; render(); load(); } });
// while the costings come: grey rows in the shape of the cards or the compact rows (package E), not "Loading…"
function skeletonRows() {
  const compact = phone() && density() === "compact", bar = (w, ht = 11) => h("i", { class: "sk", style: `width:${w};height:${ht}px` });
  if (state.view === "list") return h("div", { class: "sklist skelpage", role: "status", "aria-busy": "true", "aria-label": "Loading" },
    Array.from({ length: 10 }, (_, i) => h("div", { class: "skline" }, ["9%", "16%", "8%", "8%", "6%", "7%", "12%", "20%"].map((w, j) => bar(j === 7 ? ["24%", "18%", "21%"][i % 3] : w)))));
  return h("div", { class: (compact ? "crows" : "cards skcards") + " skelpage", role: "status", "aria-busy": "true", "aria-label": "Loading" },
    Array.from({ length: compact ? 6 : 4 }, (_, i) => compact
      ? h("div", { class: "crow skrow2" }, h("span", { class: "ck" }), h("div", { class: "ctext" }, bar(["58%", "64%", "52%"][i % 3], 13), bar("82%"), bar("36%")))
      : h("div", { class: "card skc" }, h("div", { class: "txt" }, bar("60%", 13), bar("85%"), bar("70%", 18), bar("40%")))));
}
// nothing to show: say why, and offer what would find something (a filter whose values hold the words searched for;
// the fabric list's own way in). The look is the shared empty state (RP.kit.emptyState, package E).
function emptyState() {
  const s = state.search.active, kids = [];
  if (state.cls === "Fabric list" && !state.counts["Fabric list"]) return RP.kit.emptyState({ title: "No fabric-list rows yet", line: "The fabric list is made of mills' price sheets.",
    button: ["New cost \u203A Bulk upload", () => openPopup("bulk")] });
  if (s && s.mode === "like") {
    const pool = state.rows.filter(r => state.cls === "*" || r.source === state.cls), ts = terms(s.text).map(t => t.toLowerCase().replace(/(ed|s)$/, ""));
    const offers = [];
    for (const a of CONFIG.modules.costs.filterAttrs.filter(a => !a.num && !a.date && ["route", "weave", "weave_group", "finish", "pattern", "warp", "weft", "supplier", "order_size"].includes(a.id))) {
      const counts = {}; for (const r of pool) { const v = String(val(r, a.id) ?? ""); if (v && ts.some(t => t.length > 2 && v.toLowerCase().includes(t))) counts[v] = (counts[v] || 0) + 1; }
      for (const [v, n] of Object.entries(counts).sort((x, y) => y[1] - x[1]).slice(0, 3)) offers.push([a, v, n]);
    }
    if (offers.length) kids.push(h("p", { class: "muted" }, `The search looks in the code, the description, the supplier and the Fab group. These filters match \u201C${s.text}\u201D:`),
      h("div", { class: "offers" }, offers.slice(0, 8).map(([a, v, n]) => h("button", { type: "button", class: "btn line", onclick: () => { state.filters[a.id] = [v]; state.search.active = null; state.search.text = ""; state.saved = "Default"; rerunWithSkeleton(); } }, `${a.label} = ${a.id === "order_size" ? RP.kit.sizeLabel(v) : v} (${n.toLocaleString("en-IN")})`))));
  }
  const narrowed = !!s || filtersOn();
  return RP.kit.emptyState({ icon: s ? "search" : "inbox", title: "No records to view", line: narrowed ? "Nothing here matches the search or the filters." : "There are no costings in this view.",
    button: narrowed ? ["Clear the search and filters", () => { state.search.active = null; state.search.text = ""; const codes = state.filters._codes; state.filters = {}; if (codes) state.filters._codes = codes; state.costedOnly = false; state.saved = "Default"; rerunWithSkeleton(); }] : null,
    extra: kids });
}
// the next rows, as the list or the cards near their end (a phone: as the page does); the sideways place is kept
function more(rows) {
  if (state.shown >= rows) return;
  const sc = $(".gridscroll"), lft = sc ? sc.scrollLeft : 0, top = sc && !phone() ? sc.scrollTop : 0, cards = $(".cards"), ct = cards ? cards.scrollTop : 0;
  state.shown += CONFIG.pageSize; render();
  const s2 = $(".gridscroll"); if (s2) { s2.scrollLeft = lft; if (!phone()) s2.scrollTop = top; const hd = $(".gridhead"); if (hd) hd.scrollLeft = lft; }
  const g = $(".cards"); if (g && !phone()) g.scrollTop = ct;
}
function gridView(rows, skeleton) {
  const cols = columns(rows), mod = CONFIG.modules.costs;
  let left = 0; const lefts = {}; const pinned = cols.filter(isPin);
  for (const c of pinned) { lefts[c.id] = left; left += widthOf(c); }
  const shown = skeleton ? [] : rows.slice(0, state.shown);
  const allBox = h("input", { type: "checkbox", class: "cb", "aria-label": "Select all loaded rows" });
  allBox.checked = shown.length > 0 && shown.every(r => state.selection.has(keyOf(r)));
  allBox.indeterminate = !allBox.checked && shown.some(r => state.selection.has(keyOf(r)));
  allBox.addEventListener("change", () => { shown.forEach(r => allBox.checked ? state.selection.add(keyOf(r)) : state.selection.delete(keyOf(r))); render(); });
  const pinStyle = c => isPin(c) ? { left: lefts[c.id] + "px" } : null;
  const cls = (c, extra) => [c.type === "num" ? "n" : "", isPin(c) ? "pin" : "", c === pinned[pinned.length - 1] ? "pinlast" : "", extra || ""].join(" ").trim();
  const head = h("tr", {}, cols.map(c => {
    if (c.type === "select") return h("th", { class: cls(c), style: pinStyle(c) }, allBox);
    const sorted = state.sort.field === c.id || (c.id === "epippi" && state.sort.field === "epi");
    const th = h("th", { class: cls(c), style: pinStyle(c), scope: "col", "data-col": c.id, "aria-sort": sorted ? (state.sort.dir === "asc" ? "ascending" : "descending") : null, onclick: e => {
      if (e.target.classList.contains("rs") || !headOf(c) || ["image", "rowstatus"].includes(c.id)) return;
      const f = c.id === "epippi" ? "epi" : c.id;
      const big = c.type === "num";          // money and metres: largest first, then the other way
      state.sort = { field: f, dir: state.sort.field === f ? (state.sort.dir === "asc" ? "desc" : "asc") : big ? "desc" : "asc" }; rerunWithSkeleton();
    } }, h("span", { class: "hl" }, headOf(c), sorted ? h("span", { class: "sorted" }, state.sort.dir === "asc" ? "▲" : "▼") : null), c.type && c.type.startsWith("edit") ? h("span", { class: "mark", title: "Editable" }, "▾") : null,
      c.type !== "select" ? h("span", { class: "rs", onmousedown: e => startResize(e, c) }) : null);
    if (c.help) tipOn(th, c.help);
    return th;
  }));
  const bodyRows = skeleton ? Array.from({ length: 12 }, () => h("tr", { class: "skel" }, cols.map(c => h("td", { class: cls(c), style: pinStyle(c) }, h("span", { class: "b", style: { width: Math.min(widthOf(c) - 16, 30 + Math.random() * 60) + "px" } }))))) :
    shown.map(r => {
      const k = keyOf(r), pend = state.pending[k];
      return h("tr", { class: state.selection.has(k) ? "picked" : null }, cols.map(c => cellFor(r, c, cls, pinStyle, pend)));
    });
  const width = { width: cols.reduce((a, c) => a + widthOf(c), 0) + "px" }, colgroup = () => h("colgroup", {}, cols.map(c => h("col", { style: { width: widthOf(c) + "px" } })));
  const tail = !skeleton && rows.length > state.shown ? h("div", { class: "more" }, `Scroll for the next ${Math.min(CONFIG.pageSize, rows.length - state.shown)}…`) : null;
  if (phone()) {
    // a phone: the page scrolls, the header row stays at the top of the screen (a table of its own, moved sideways with the rows)
    const headBox = h("div", { class: "gridhead", "aria-hidden": "false" }, h("table", { class: "grid rc", style: width }, colgroup(), h("thead", {}, head)));
    const scroller = h("div", { class: "gridscroll", tabindex: "0", role: "region", "aria-label": "Costings" }, h("table", { class: "grid rc", style: width }, colgroup(), h("tbody", {}, bodyRows)), tail);
    scroller.addEventListener("scroll", () => { headBox.scrollLeft = scroller.scrollLeft; });
    return h("div", { class: "gridwrap paged" }, h("div", { class: "gridcol" }, headBox, scroller));
  }
  const table = h("table", { class: "grid rc", style: width }, colgroup(), h("thead", {}, head), h("tbody", {}, bodyRows));
  const scroller = h("div", { class: "gridscroll", tabindex: "0", role: "region", "aria-label": "Costings" }, table, tail);
  scroller.addEventListener("scroll", () => { if (scroller.scrollTop + scroller.clientHeight > scroller.scrollHeight - 60) more(rows.length); });
  return h("div", { class: "gridwrap" }, scroller, h("div", { class: "colside" }, tipOn(h("button", { type: "button", onclick: e => columnChooser(e.currentTarget) }, h("span", { html: svg("cols") }), "Columns"), "Show, hide or reorder columns")));
}
function cellFor(r, c, cls, pinStyle, pend) {
  const k = keyOf(r), st = pinStyle(c);
  if (c.type === "select") { const b = h("input", { type: "checkbox", class: "cb", "aria-label": `Select ${r.code}` }); b.checked = state.selection.has(k); b.addEventListener("change", () => { b.checked ? state.selection.add(k) : state.selection.delete(k); render(); }); return h("td", { class: cls(c), style: st }, b); }
  if (c.type === "fabgroup") return h("td", { class: cls(c), style: st }, typeof RP_PURCH !== "undefined" ? RP_PURCH.cell(r) : "");     // stage 2: web/purchases.js
  if (c.type === "thumb") return h("td", { class: cls(c), style: st }, h("div", { class: "thumb", style: { background: ROUTE_COLOR[r.route] || "#B9BEC7" }, title: r.route || "" }, (r.route || "—").split(/[ /]/)[0].slice(0, 5).toUpperCase()));
  if (c.type === "link") return h("td", { class: cls(c), style: st, title: r.code }, h("button", { type: "button", class: "code", onclick: () => openDetail(r) }, r.code));
  if (c.type === "mill") return h("td", { class: cls(c), style: st, title: r.supplier || null }, millButton(r));
  if (c.type === "band" && r.band === "Working it out") return h("td", { class: cls(c), style: st });        // said once, above the list
  if (c.type === "band" && r.duplicate_of) return h("td", { class: cls(c), style: st }, h("span", { class: "pill", title: "Same order as " + r.duplicate_of + ": counted once in the negotiation pack" }, h("i", { style: { background: "#B9BEC7" } }), h("span", { class: "pt" }, "Duplicate of " + r.duplicate_of)));
  if (c.type === "band") return h("td", { class: cls(c), style: st }, h("span", { class: "pill", title: r.band === "Ask break-up" && r.why_unsure ? r.why_unsure.join("; ") : null }, h("i", { style: { background: BAND_COLOR[r.band] || "#B9BEC7" } }), h("span", { class: "pt" }, r.band)));
  if (c.type === "trust") return h("td", { class: cls(c), style: st }, trustBadge(r, true));
  if (c.type === "status") return h("td", { class: cls(c), style: st }, pend ? tipOn(h("button", { type: "button", class: "discard", onclick: () => { delete state.pending[k]; render(); } }, "✕"), "Discard the unsaved change") : "");
  if (c.type === "edit-dd" || c.type === "edit-text") {
    const changed = pend && pend[c.id] !== undefined;
    const td = h("td", { class: cls(c, "edit" + (c.type === "edit-dd" ? " dd" : "") + (changed ? " changed" : "")), style: st, tabindex: "0" }, String(val(r, c.id) || ""));
    const startEdit = () => {
      if (td.querySelector("input, select")) return;
      const inp = c.type === "edit-dd" ? h("select", {}, c.options.map(o => h("option", {}, o))) : h("input", { type: "text" });
      inp.value = val(r, c.id) || (c.type === "edit-dd" ? c.options[0] : "");
      const done = keep => { if (keep && inp.value !== String(val(r, c.id) || "")) { state.pending[k] = Object.assign(state.pending[k] || {}, { [c.id]: inp.value }); toast("Changed: press Save on the bar below to keep it", false); } render(); };
      inp.addEventListener("keydown", e => { if (e.key === "Enter") done(true); if (e.key === "Escape") { e.stopPropagation(); done(false); } });
      inp.addEventListener("blur", () => done(true)); if (c.type === "edit-dd") inp.addEventListener("change", () => done(true));
      fill(td, inp); inp.focus();
    };
    td.addEventListener("click", startEdit); td.addEventListener("keydown", e => { if (e.key === "Enter") startEdit(); });
    return td;
  }
  if (c.id === "route" && r.route_note) return h("td", { class: cls(c), style: st, title: r.route_note },
    h("button", { type: "button", class: "routemark", "aria-label": `${r.route}: ${r.route_note}`, onclick: e => { e.stopPropagation(); toast(r.route_note, true); } }, routeMark(r)));
  const v = val(r, c.id), text = c.fmt ? c.fmt(v) : v === null || v === undefined ? "" : String(v);
  return h("td", { class: cls(c, c.wrap ? "wrap" : ""), style: st, title: typeof v === "string" && v.length > 18 ? v : null }, c.wrap ? h("span", { class: "c2" }, text) : text);
}
const priceWord = r => r.source === "Purchase orders" ? "Paid" : "Quoted";
// a figure with its label, kept on one line
const fig = (label, v, cls) => h("span", { class: "mv" + (cls ? " " + cls : "") }, h("small", {}, label), h("b", {}, v === "" || v === null || v === undefined ? "—" : v));
// the supplier, to its page (a row with no mill: the name only)
const millButton = r => r.mill && r.supplier ? h("button", { type: "button", class: "code mill", onclick: e => { e.stopPropagation(); location.hash = "#supplier/" + encodeURIComponent(r.mill); } }, r.supplier) : (r.supplier || "");
// THE TWO RANGES. The verdict's range is a band of percentages around should-cost for the fabric type (r.range): "range
// against should-cost", shown in rupees as "fair from Rs a to Rs b". The Fab group's price range is the middle of what
// was paid for the group (its page and the price popup): "Fab group price range". Neither is worked out here.
const fairRs = r => r.range && r.should !== null && r.should !== undefined ? [r.should * (1 + r.range[0] / 100), r.should * (1 + r.range[1] / 100)] : null;
// below the range (whatever the verdict says, e.g. "Ask break-up" on a type the tool is unsure of) it says so: the cheap
// price is the thing to check, not to push on
const belowRange = r => { const f = fairRs(r); return !!f && r.price !== null && r.price !== undefined && r.price < f[0] - 0.005 && r.band !== "Check quote"; };
const shouldRangeWords = r => { const f = fairRs(r); if (!f) return "";
  return belowRange(r) ? `below range (fair from Rs ${n2(f[0])}): check the spec or the should-cost` : `fair up to Rs ${n2(f[1])} (range against should-cost ${pc(r.range[0])} to ${pc(r.range[1])})`; };
const ABOVE = new Set(["Push", "Ask break-up, above range"]);
// a purchase order whose PLM pattern says print, costed with printing (decided on 30 Nov 2026): its route marked so in the list
// ("Printed*", "Yarn Dyed + print") and a short line on a phone's row, the reason on hover or a tap (the cold review of 9aa559a)
const routeMark = r => !r.route_note ? (r.route || "") : r.route === "Printed" ? "Printed*" : `${r.route} + print`;
const routeShort = r => !r.route_note ? "" : r.route === "Printed" ? "Costed as Printed: its pattern says print" : `Costed as ${r.route} with printing: its pattern says print`;
/* A phone's compact rows (package E, GP's choice of 30 Nov 2026, as Mailhub's list): flush rows with dividers, about 100 px
   each, so four or more show on an iPhone 13. Line 1 the code and the supplier; line 2 Paid, Should-cost and the gap (%
   and Rs); line 3 the verdict and whether the tool is sure. A tap anywhere opens the fabric; the tick box is its own 44 px
   target. The figures are the cards' (the same fields, the same formats); "Detailed" in ⋮ gives the cards back. */
function compactView(rows) {
  const shown = rows.slice(0, state.shown);
  const list = h("div", { class: "crows", role: "list" }, shown.map(r => {
    const k = keyOf(r), ck = h("input", { type: "checkbox", class: "cb", "aria-label": `Select ${r.code}` }); ck.checked = state.selection.has(k);
    ck.addEventListener("change", () => { ck.checked ? state.selection.add(k) : state.selection.delete(k); render(); });
    const costed = r.should !== null && r.should !== undefined, priced = r.price !== null && r.price !== undefined && r.price !== "";
    // as the cards (PR 43): a row the tool is unsure of has its gap figures grey
    const up = ABOVE.has(r.band) && isFirm(r) ? " up" : r.trust && !isFirm(r) ? " soft" : "", working = r.band === "Working it out";
    const part = (label, v, cls) => h("span", { class: "cf" + (cls || "") }, h("small", {}, label), " ", h("b", {}, v));
    // the gap in rupees on the verdict's line, said short as the tiles say it (Rs 4.9 lakh; package C's RPPhone.short), the full figure in its title
    const gapFull = priced && costed && r.excess !== null && r.excess !== undefined ? "Rs " + n0(r.excess) : "";
    const gapRs = gapFull && typeof RPPhone !== "undefined" ? RPPhone.short(gapFull) || gapFull : gapFull;
    const row = h("div", { class: "crow" + (state.selection.has(k) ? " picked" : ""), role: "listitem", "data-key": k },
      h("label", { class: "ck", onclick: e => e.stopPropagation() }, ck),
      h("div", { class: "ctext", role: "link", tabindex: "0", "aria-label": `Open ${r.code}`, onclick: () => openDetail(r), onkeydown: e => { if (e.key === "Enter") openDetail(r); } },
        h("div", { class: "c1" }, h("b", { class: "ccode" }, r.code), r.supplier ? h("span", { class: "csup2" }, r.supplier) : null),
        h("div", { class: "c2" }, part(priceWord(r), priced ? n2(r.price) : "no price"), part("Should", costed ? n2(r.should) : "not costed"),
          priced && costed ? h("span", { class: "cf gap" + up }, h("small", {}, "Gap"), " ", h("b", {}, pc(r.gap_pct))) : null),
        h("div", { class: "c3" }, working ? h("span", { class: "cmuted" }, "Verdict being worked out") : r.duplicate_of ? h("span", { class: "cmuted" }, "Duplicate of " + r.duplicate_of) : bandPill(r.band),
          r.trust && !working && !r.duplicate_of && r.trust.level === "firm" ? h("span", { class: "ctrust", title: [r.trust.label].concat(r.trust.reasons || []).join(". ") }, "Firm") : null,
          val(r, "nego") ? h("span", { class: "cnego" }, val(r, "nego")) : null,
          gapRs ? h("span", { class: "cgrs" + up, title: (r.source === "Purchase orders" ? "Gap Rs (total): " : "Gap Rs, total (quote): ") + gapFull }, gapRs) : null),
        // a row the tool is unsure of says why, as the computer's list does ("Tool unsure: placeholder rates"): a phone shows no
        // tooltips, so the reason is a line of its own on these rows only (the combined review of 1 Dec 2026)
        r.trust && !working && !r.duplicate_of && r.trust.level !== "firm" ? h("div", { class: "c4" }, h("span", { class: "ctrust unsure" }, r.trust.label || "Tool unsure")) : null,
        r.route_note ? h("div", { class: "c4 croute", title: r.route_note }, routeShort(r)) : null));
    row.addEventListener("click", e => { if (!e.target.closest(".ck, .ctext")) openDetail(r); });
    return row;
  }), rows.length <= state.shown ? null : h("div", { class: "more" }, `Scroll for the next ${Math.min(CONFIG.pageSize, rows.length - state.shown)}…`));
  return list;
}
function cardView(rows) {
  if (phone() && density() === "compact") return compactView(rows);
  const shown = rows.slice(0, state.shown);
  const grid = h("div", { class: "cards", style: { gridTemplateColumns: `repeat(auto-fill, minmax(${Math.round(state.cardSize * 1.3)}px, 1fr))` } }, shown.map(r => {
    const k = keyOf(r), ck = h("input", { type: "checkbox", class: "cb", "aria-label": `Select ${r.code}` }); ck.checked = state.selection.has(k);
    ck.addEventListener("change", () => { ck.checked ? state.selection.add(k) : state.selection.delete(k); render(); });
    const tick = h("label", { class: "ck", onclick: e => e.stopPropagation() }, ck);           // its own 44 px target
    const fair = shouldRangeWords(r), working = r.band === "Working it out";
    // a row the tool is unsure of: its band's colour muted, its gap figures grey (the cold review of 9c19945)
    const soft = !!r.trust && !isFirm(r);
    const bar = tipOn(h("div", { class: "bar" + (soft ? " soft" : ""), tabindex: "0", style: { background: BAND_COLOR[r.band] || "#B9BEC7" } }), r.band + (fair ? `: ${fair}` : "") + (soft ? " (tool unsure)" : ""));
    const costed = r.should !== null && r.should !== undefined, priced = r.price !== null && r.price !== undefined && r.price !== "";
    const month = r.source === "Purchase orders" && r.rates && r.rates.label ? r.rates.label : "";
    const fg = typeof RP_PURCH !== "undefined" ? RP_PURCH.cell(r) : "";
    const card = h("div", { class: "card" + (state.selection.has(k) ? " picked" : ""), "data-key": k, role: "link", tabindex: "0", "aria-label": `Open ${r.code}`, onclick: () => openDetail(r), onkeydown: e => { if (e.key === "Enter" && e.target === card) openDetail(r); } },
      h("div", { class: "img", style: { background: (ROUTE_COLOR[r.route] || "#B9BEC7") + "22" }, html: svg("fabric") }), bar,
      h("div", { class: "txt" }, h("div", { class: "ctop" }, h("button", { type: "button", class: "code", onclick: e => { e.stopPropagation(); openDetail(r); } }, r.code), h("span", { class: "csup" }, millButton(r))),
        r.description ? h("div", { class: "desc2", title: r.description }, r.description) : null,
        h("div", { class: "figs" }, fig(priceWord(r) + " Rs/m", priced ? n2(r.price) : "no price"), fig("Should-cost", costed ? n2(r.should) : "not costed"),
          fig("Gap %", priced && costed ? pc(r.gap_pct) : "", ABOVE.has(r.band) && isFirm(r) ? "up" : soft ? "soft" : null),
          // "Overpaid" (in red) only where the tool is sure of the verdict; an unsure row's gap is just a gap (second review of package B)
          fig(r.source === "Purchase orders" ? (r.excess > 0 && isFirm(r) ? "Overpaid, Rs total" : "Gap Rs (total)") : "Gap Rs, total (quote)", priced && costed && r.excess !== null && r.excess !== undefined ? n0(r.excess) : "", ABOVE.has(r.band) && isFirm(r) ? "up" : soft ? "soft" : null)),
        h("div", { class: "fig meta" }, r.metres ? h("span", { class: "nw" }, `${n0(r.metres)} m`) : null, r.metres && month ? " · " : null, month ? h("span", { class: "nw" }, `order month ${month}`) : null),
        working ? null : h("div", { class: "fig range" }, r.duplicate_of ? "Duplicate of " + r.duplicate_of : [bandPill(r.band), fair ? h("div", { class: "fairw" }, fair) : null]),
        r.trust && !working && !r.duplicate_of ? h("div", { class: "fig trustl" }, trustBadge(r, true, true)) : null,
        r.route_note ? h("div", { class: "fig croute", title: r.route_note }, routeShort(r)) : null,
        fg ? h("div", { class: "fig fgline", onclick: e => e.stopPropagation() }, h("small", {}, "Fab group "), fg) : null,
        val(r, "nego") ? h("div", { class: "fig nego" }, val(r, "nego")) : null),
      tick, h("button", { type: "button", class: "qv", onclick: e => { e.stopPropagation(); quickView(r); } }, "Quick view"));
    return card;
  }), !phone() || rows.length <= state.shown ? null : h("div", { class: "more" }, `Scroll for the next ${Math.min(CONFIG.pageSize, rows.length - state.shown)}…`));
  grid.addEventListener("scroll", () => { if (grid.scrollTop + grid.clientHeight > grid.scrollHeight - 80) more(rows.length); });
  return grid;
}
// SUPPLIER COUNTS: what the Suppliers tab counts for each mill, as /api/suppliers counts it (rules/supplier.py): a
// purchase-order code only with a price paid (one bought only on ZLOI orders is never counted: GP, 27 Nov 2026); a
// fabric-list row unless it repeats another. Beside them, each mill's codes it sold on ZLOI orders and is not counted
// for, named by the ZLOI lines' own mill (not the row's supplier). check_server.py runs this function on the server's
// rows and compares it with /api/suppliers.
function supplierCounts(rows) {
  const by = {}, at = k => by[k] = by[k] || { counted: [], zloi: [], names: {}, ids: new Set() };
  for (const r of rows) {
    if (r.source === "Purchase orders" ? r.price !== null && r.price !== undefined : !r.duplicate_of) { const x = at(r.mill || "(none)"); x.counted.push(r); x.ids.add(r); }
  }
  for (const r of rows) {
    if (r.source !== "Purchase orders") continue;
    const seen = new Set();
    for (const o of r.outliers || []) {
      const k = o.mill_key || "(none)", x = at(k);
      x.names[o.mill] = (x.names[o.mill] || 0) + 1;
      if (!seen.has(k) && !x.ids.has(r)) x.zloi.push(r);
      seen.add(k);
    }
  }
  return by;
}
// END SUPPLIER COUNTS
// the Suppliers tab's columns: id (also its sort), header, and how a supplier's figure is shown
const paidWord = () => ({ "Purchase orders": "Paid", "Fabric list": "Quoted" })[state.cls] || "Paid or quoted";
const SUP_COLS = [
  { id: "s", label: () => "Supplier (opens its page)", sort: "Supplier" },
  { id: "n", label: () => "Fabrics", n: true, show: x => n0(x.n) },
  { id: "met", label: () => "Metres", n: true, show: x => n0(x.met) },
  { id: "paid", label: () => paidWord() + " Rs/m, average over metres", sort: paidWord() + " Rs/m", n: true, show: x => n2(x.paid) },
  { id: "should", label: () => "Should-cost Rs/m, same metres", sort: "Should-cost Rs/m", n: true, show: x => n2(x.should) },
  { id: "gap", label: () => "Average gap %", n: true, show: x => x.gap === null ? "" : pc(x.gap) },
  { id: "above_rs", label: () => "Rs " + paidWord().toLowerCase() + " above range (Push, firm)", n: true, show: x => n0(x.above_rs) },
  { id: "above", label: () => "Push, firm", sort: "Push, firm (fabrics)", n: true, show: x => n0(x.above) },
  { id: "above_rs_unsure", label: () => "Push, tool unsure: fabrics, Rs above range (apart)", sort: "Push, tool unsure (Rs above range)", n: true, show: x => unsureOut() ? h("span", { class: "muted" }, "filtered out") : x.push_unsure ? h("span", { class: "nw" }, `${n0(x.push_unsure)} \u00B7 Rs ${n0(x.above_rs_unsure)}`) : "0" },
  { id: "high", label: () => "Ask break-up, above range", n: true, show: x => n0(x.high) },
  { id: "unsure", label: () => "Ask break-up", n: true, show: x => n0(x.unsure) },
  { id: null, label: () => "In the list" },
];
// rupees above the top of the range against should-cost on a Push row, as rules/supplier.py _above_range works it out
// (price less the top, both to the paisa, times the metres); a repeated fabric-list row counts nothing. Only on a row
// whose verdict is firm; with unsure, only on a Push row the tool is unsure of (kept apart, as the supplier page does)
// to the paisa exactly as Python's round(v, 2) does it on the server (the number's exact decimal value, a tie to even),
// so the Suppliers tab, the supplier page and the Dashboard give the same rupee (174.35 x 1.1 is 191.78, not 191.79)
function paisa(v) {
  if (!isFinite(v)) return v;
  const neg = v < 0, [ip, fp = ""] = Math.abs(v).toFixed(100).split("."), d3 = +fp[2], rest = /[1-9]/.test(fp.slice(3));
  let n = BigInt(ip + fp.slice(0, 2));
  if (d3 > 5 || (d3 === 5 && (rest || n % 2n === 1n))) n += 1n;
  const out = Number(n) / 100;
  return neg ? -out : out;
}
const isFirm = r => !!r.trust && r.trust.level === "firm";
function aboveRange(r, unsure = false) {
  if (r.band !== "Push" || r.duplicate_of || !r.range || !r.metres || r.should === null || r.should === undefined || r.price === null || r.price === undefined) return 0;
  if (isFirm(r) === unsure) return 0;
  return Math.max(0, paisa(paisa(r.price) - paisa(paisa(r.should) * (1 + r.range[1] / 100)))) * r.metres;
}
// the list's "Tool sure?" filter leaves out the rows the tool is unsure of: the Suppliers tab says so, not "0" (cold review of 9c19945)
const unsureOut = () => { const t = state.filters.trust; return !!t && t.length > 0 && !t.includes("Tool unsure"); };
// a rupee figure said as phone.js says a tile's big figure (Rs 28.5 lakh on a phone, the full figure a tap away), so a
// tile's line beside its big figure reads the same way (cold review of 9c19945)
const rsShort = v => { const full = `Rs ${n0(v)}`, s = phone() && window.RPPhone ? RPPhone.short(full) : null;
  return s ? h("span", { class: "figshort", "data-full": full, "data-abbr": s, title: full + " (tap for the full figure)" }, s) : full; };
function suppliersTab(rows) {
  if (!rows.length) return h("div", { class: "empty" }, "No records to view");
  const by = supplierCounts(rows);
  const nameOf = rs => { const n = {}; rs.forEach(r => { if (r.supplier) n[r.supplier] = (n[r.supplier] || 0) + 1; }); return (Object.entries(n).sort((a, b) => b[1] - a[1] || b[0].length - a[0].length)[0] || ["(no supplier)"])[0]; };
  const list = Object.entries(by).filter(([, x]) => x.counted.length).map(([k, x]) => { const rs = x.counted, m = rs.filter(r => r.metres && r.price && r.should && !r.duplicate_of); const met = m.reduce((a, r) => a + r.metres, 0); const paid = met ? m.reduce((a, r) => a + r.price * r.metres, 0) / met : null, should = met ? m.reduce((a, r) => a + r.should * r.metres, 0) / met : null; return { k, s: nameOf(rs), n: rs.length, zloi: x.zloi.length, met, paid, should, gap: paid ? (paid / should - 1) * 100 : null, above_rs: Math.round(rs.reduce((a, r) => a + aboveRange(r), 0)), above_rs_unsure: Math.round(rs.reduce((a, r) => a + aboveRange(r, true), 0)), above: rs.filter(r => r.band === "Push" && !r.duplicate_of && isFirm(r)).length, push_unsure: rs.filter(r => r.band === "Push" && !r.duplicate_of && !isFirm(r)).length, high: rs.filter(r => r.band === "Ask break-up, above range").length, unsure: rs.filter(r => r.band === "Ask break-up").length }; });
  const { field, dir } = state.supSort, sgn = dir === "asc" ? 1 : -1;
  list.sort((a, b) => { const x = a[field], y = b[field]; if (x === null || x === undefined) return 1; if (y === null || y === undefined) return -1; return (typeof x === "string" ? x.localeCompare(y, "en", { numeric: true }) : x - y) * sgn || b.n - a.n; });
  const zName = x => (Object.entries(x.names).sort((a, b) => b[1] - a[1] || b[0].length - a[0].length)[0] || ["(no supplier)"])[0];
  const zOnly = Object.entries(by).filter(([, x]) => !x.counted.length && x.zloi.length).map(([k, x]) => ({ k, s: zName(x), n: x.zloi.length })).sort((a, b) => b.n - a.n);
  const anyZ = list.some(x => x.zloi) || zOnly.length;
  const millLink = x => x.k === "(none)" ? x.s : h("button", { type: "button", class: "code", onclick: () => { location.hash = "#supplier/" + encodeURIComponent(x.k); } }, x.s);
  const zNote = x => x.zloi ? h("div", { class: "muted znote" }, `+ ${n0(x.zloi)} bought only on letters of intent (ZLOI), not counted`) : null;
  const inList = x => h("button", { type: "button", class: "btn line inlist", "aria-label": `Show ${x.s}'s fabrics in the list`, onclick: () => { state.filters.mill = [x.k]; state.tab = "items"; rerunWithSkeleton(); } }, "Its fabrics");
  const sortBy = id => { if (!id) return; state.supSort = { field: id, dir: state.supSort.field === id ? (state.supSort.dir === "asc" ? "desc" : "asc") : id === "s" ? "asc" : "desc" }; render(); };
  let shown;
  if (!list.length) shown = h("div", { class: "empty" }, "No fabric bought (with a price paid) or quoted among these rows");
  else if (phone()) {
    // a phone: one card per supplier, its money first
    shown = h("div", { class: "supcards" }, list.map(x => h("div", { class: "card supcard" }, h("div", { class: "txt" },
      h("div", { class: "ctop" }, millLink(x), inList(x)), zNote(x),
      h("div", { class: "fig" }, h("span", { class: "nw" }, `${n0(x.n)} ${x.n === 1 ? "fabric" : "fabrics"}`), " · ", h("span", { class: "nw" }, `${n0(x.met)} m`)),
      h("div", { class: "figs" }, fig(paidWord() + " Rs/m", n2(x.paid)), fig("Should-cost", n2(x.should)), fig("Average gap %", x.gap === null ? "" : pc(x.gap))),
      h("div", { class: "fig" }, h("span", { class: "nw" }, h("b", {}, `Push, firm ${n0(x.above)}`)), x.above_rs ? [" · ", h("span", { class: "nw" }, `Rs ${n0(x.above_rs)} above range`)] : null),
      unsureOut() ? h("div", { class: "fig muted" }, "Push, tool unsure: filtered out") : x.push_unsure ? h("div", { class: "fig" }, h("span", { class: "nw" }, `Push, tool unsure ${n0(x.push_unsure)}`), " · ", h("span", { class: "nw" }, `Rs ${n0(x.above_rs_unsure)} apart`)) : null,
      h("div", { class: "fig" }, h("span", { class: "nw" }, `Ask break-up, above range ${n0(x.high)}`), " · ", h("span", { class: "nw" }, `Ask break-up ${n0(x.unsure)}`))))));
  } else {
    shown = h("div", { class: "gridscroll supscroll" }, h("table", { class: "grid suptab" }, h("thead", {}, h("tr", {}, SUP_COLS.map(c => {
      const on = c.id && state.supSort.field === c.id;
      return h("th", { class: (c.n ? "n" : "") + (c.id === "s" ? " name" : ""), scope: "col", "aria-sort": on ? (state.supSort.dir === "asc" ? "ascending" : "descending") : null, onclick: () => sortBy(c.id) },
        c.label(), on ? h("span", { class: "sorted" }, state.supSort.dir === "asc" ? "▲" : "▼") : null);
    }))),
      h("tbody", {}, list.map(x => h("tr", {}, SUP_COLS.map(c => c.id === "s" ? h("td", { class: "name" }, millLink(x), zNote(x)) : c.id ? h("td", { class: "n" }, c.show(x)) : h("td", {}, inList(x))))))));
  }
  return h("div", { class: "suppage" }, unsureOut() && list.length ? h("p", { class: "muted unsureout", role: "note", style: "margin:0 0 10px;font-size:13px;font-weight:600" }, "The filter \u201CTool sure?: Firm\u201D is on, so the rows the tool is unsure of are left out of these figures (the column \u201CPush, tool unsure\u201D says filtered out). Clear that filter to count them apart.") : null, shown,
    list.length ? h("p", { class: "muted", style: "margin-top:10px;font-size:12px" }, "Push, firm: the Push rows whose verdict the tool is sure of; their rupees above the range are the figure to negotiate on, as on each supplier's page. Push rows the tool is unsure of (point at the badge in the Items tab for why) are counted apart and are in neither firm figure.") : null,
    anyZ ? h("p", { class: "muted", style: "margin-top:10px;font-size:12px" }, "A fabric bought from a mill only on letters of intent (ZLOI) is not counted for that mill: the figure under a mill's name is how many it sold only on letters of intent, named by the mill on those lines; its page lists them apart." +
      (zOnly.length ? " Bought only on letters of intent, so not in the table: " : ""), zOnly.map((x, i) => [i ? ", " : "", millLink(x), ` (${n0(x.n)} ${x.n === 1 ? "fabric" : "fabrics"})`])) : null);
}

// ------------------------------------------------------------------ supplier page: one mill, for the meeting with it
async function loadSupplier() {
  await RPA.ready; if (!can("page:rightcost")) return;            // who may see it is known first (web/access.js)
  const sp = state.supplier; if (!sp) return;
  try {
    const res = await fetch("/api/supplier?mill=" + encodeURIComponent(sp.key));
    if (!res.ok) throw new Error((await res.json()).detail || res.statusText);
    const d = await res.json(); if (state.supplier !== sp) return;
    sp.data = d; sp.error = null; document.title = d.name + " - RightPrice";
  } catch (e) { if (state.supplier !== sp) return; sp.error = e.message; }
  render();
}
const bandPill = band => h("span", { class: "pill" }, h("i", { style: { background: BAND_COLOR[band] || "#B9BEC7" } }), h("span", { class: "pt" }, band));
const BAND_WORDS = [["Push", "above the range against should-cost (Push)"], ["Ask break-up, above range", "above the range, but the tool is unsure"], ["Ask break-up", "tool unsure (ask for the break-up)"], ["Check quote", "price far below should-cost (check it)"], ["Fair", "in the range against should-cost"], ["Below", "below the range against should-cost"], ["Not costed", "not costed"], ["No price", "no price"], ["Working it out", "being worked out"]];
function renderSupplier(main) {
  const sp = state.supplier, d = sp.data;
  $("#selbar").hidden = true;
  const crumbs = h("div", { class: "crumb noprint" }, h("a", { href: "#dashboard", html: svg("home", 'width="12" height="12"') }), " › ", h("button", { type: "button", onclick: () => { state.tab = "suppliers"; location.hash = "#rightcost"; } }, "Right cost: suppliers"), " › ", h("span", {}, d ? d.name : sp.key));
  if (sp.error) return fill(main, crumbs, h("div", { class: "empty" }, sp.error));
  if (!d) return fill(main, crumbs, h("div", { class: "empty" }, "Loading…"));
  const B = d.bought, Q = d.quoted, T = d.tracker, qs = d.questions;
  const openRow = r => { const row = state.rows.find(x => x.source === r.source && (r.id ? x.id === r.id : x.code === r.code)); if (row) { openDetail(row); state.detail.tab = "negotiation"; tabMemo(keyOf(row), "negotiation"); } };
  const code = r => h("button", { type: "button", class: "code", onclick: () => openRow(r) }, r.code);
  const tile = (label, big, sub, cls) => h("div", { class: "stile" + (cls ? " " + cls : "") }, h("div", { class: "sl" }, label), h("div", { class: "sb" }, big), sub ? h("div", { class: "ss" }, sub) : null);
  const counts = side => BAND_WORDS.filter(([b]) => side.counts[b]).map(([b, w]) => `${n0(side.counts[b])} ${w}`).join("; ");
  const firmPush = side => (side.counts.Push || 0) - (side.push_unsure || 0);
  const money = (side, bought) => [
    firmPush(side) ? h("li", {}, h("b", {}, `Rs ${n0(side.above_range)} above the top of the range against should-cost`), ` on ${n0(firmPush(side))} Push ${firmPush(side) === 1 ? "fabric" : "fabrics"} the tool is sure of (Rs ${n0(side.push_excess)} above should-cost on them). `,
        bought ? "These are paid: the figure is the case for a better price on the next order of the same cloth. " + (side.rates ? side.rates.text : "It is on today's rates, not the rates of the order date.") : "This is the figure the mill has to explain" + (side.moved ? "; where the mill has moved since its sheet, it is on the price it is at now." : "."))
      : h("li", {}, side.unsure_high || side.push_unsure ? "None the tool is sure of is above its range against should-cost." : "No fabric is above its range against should-cost."),
    side.push_unsure ? h("li", {}, h("b", {}, `${n0(side.push_unsure)} more Push ${side.push_unsure === 1 ? "fabric" : "fabrics"} the tool is unsure of`), `: Rs ${n0(side.above_range_unsure)} above the top of the range against should-cost (Rs ${n0(side.push_unsure_excess)} above should-cost), shown apart and not in the figure above. Its Fab group always paid far more than the should-cost, or a placeholder rate could change the advice (point at the badge in the table for why): ask for the break-up before pushing.`) : null,
    side.unsure_high ? h("li", {}, h("b", {}, `${n0(side.unsure_high)} ${side.counts.Push ? "more " : ""}${side.unsure_high === 1 ? "looks" : "look"} high`), ` (Rs ${n0(side.unsure_high_excess)} above should-cost), but the tool is unsure of ${side.unsure_high === 1 ? "it" : "them"} (placeholder rates, or a fabric type it fits poorly): get the break-up before pushing. Not counted in the figure above.`) : null,
    side.unsure_other ? h("li", {}, `${n0(side.unsure_other)} more the tool is unsure of, in or below the range: no rupee figure is given for them.`) : null,
    side.agreed ? h("li", {}, `${n0(side.agreed)} already agreed in the tracker: closed, and not in the figures above` + (side.agreed_above_range ? ` (those the tool is sure of were agreed Rs ${n0(side.agreed_above_range)} above the top of the range against should-cost in all` : " (none above the top of its range against should-cost") + (side.agreed_unsure ? `; ${n0(side.agreed_unsure)} of the agreed ${side.agreed_unsure === 1 ? "is a fabric" : "are fabrics"} the tool is unsure of, with no figure).` : ").")) : null,
    side.below_saving > 0 ? h("li", {}, `Below the range against should-cost: Rs ${n0(side.below_saving)} under should-cost. A saving only if the specification held; never netted off the figure above.`) : null,
    side.counts["Check quote"] ? h("li", {}, `${n0(side.counts["Check quote"])} priced more than 30% below should-cost: check the price and the specification; counted nowhere.`) : null,
    side.no_metres ? h("li", {}, `${n0(side.no_metres)} with no metres: no rupee figure for them.`) : null];
  const swipe = () => h("p", { class: "muted swipe noprint" }, "Swipe the table sideways for the verdict and the money.");
  const table = (rows, paidWord, withNego) => h("div", { class: "gridscroll sup" }, h("table", { class: "grid", style: { width: "100%" } }, h("thead", {}, h("tr", {}, ["Fabric", "Description", "Should-cost", paidWord, "Against", "Metres", "Verdict", "Above range, Rs", withNego ? "Negotiation" : null].filter(Boolean).map((t, i) => h("th", { class: [2, 3, 4, 5, 7].includes(i) ? "n" : i === 1 ? "desc" : "" }, t)))),
    h("tbody", {}, rows.map(r => h("tr", {}, h("td", {}, code(r)), h("td", { class: "w desc" }, r.description || ""), h("td", { class: "n" }, n2(r.should)), h("td", { class: "n" }, n2(r.price), r.tracked && r.sheet_price && Math.abs(r.sheet_price - r.price) >= 0.005 ? h("div", { class: "muted" }, `${r.tracked === "Agreed" ? "agreed" : "now"}; sheet ${n2(r.sheet_price)}`) : null), h("td", { class: "n" }, pc(r.gap_pct)), h("td", { class: "n" }, n0(r.metres)),
      h("td", { class: "w" }, r.duplicate_of ? "Repeats " + r.duplicate_of : [r.tracked === "Agreed" ? h("b", {}, "Agreed \u00B7 ") : null, bandPill(r.band), r.trust ? h("div", {}, trustBadge(r, true)) : null]), h("td", { class: "n" }, r.above_range ? n0(r.above_range) : r.above_range_unsure ? h("span", { class: "muted", title: "The tool is unsure of this verdict: not in the totals" }, `(${n0(r.above_range_unsure)}, unsure)`) : ""),
      withNego ? h("td", { class: "w" }, (() => { const row = state.rows.find(x => x.source === r.source && x.id === r.id); return row ? val(row, "nego") : ""; })()) : null)))));
  const qlist = (items, empty) => items.length ? h("ol", { class: "qs" }, items.map(q => h("li", {}, q.text || q))) : h("p", { class: "muted" }, empty);
  const shown = sp.all ? B.rows : B.rows.slice(0, 25);
  const trackWords = t => (t.warnings.length ? "Check a step · " : "") + (t.status === "Agreed" ? `Agreed Rs ${n2(t.agreed)}` + (t.first === null ? " (no mill quote recorded)" : t.won_per_m === 0 ? " (the first quote)" : ` (${n2(Math.abs(t.won_per_m))} ${t.won_per_m > 0 ? "below" : "above"} the first quote of ${n2(t.first)})`)
    : (t.reopened !== null ? "Open again: " : "Open: ") + (t.latest !== null ? `mill at Rs ${n2(t.latest)}` : "no mill quote yet") + (t.counter !== null ? `, our counter Rs ${n2(t.counter)}` : ""));
  fill(main, crumbs,
    h("div", { class: "dhead" }, h("div", {}, h("div", { class: "small" }, "Supplier" + (d.names.length > 1 ? " \u00B7 also written " + d.names.slice(1).join(", ") : "")), h("h1", {}, d.name), h("div", { class: "muted" }, `As of ${d.today}: quotes on that day's rates, purchases on the rates said at the foot of the page.`)),
      h("div", { class: "dicons noprint" }, can("do:draft") ? h("button", { type: "button", class: "btn line", onclick: () => draftDialog({ type: "supplier", mill: d.key }, d.name, d.key) }, "Draft a message to the mill") : null, ib("pdf", "Print this page", () => print()), ib("pin", "Show this mill's fabrics in the list", () => { state.filters.mill = [d.key]; state.cls = "*"; store.set("cls", "*"); state.tab = "items"; location.hash = "#rightcost"; }))),
    !d.ready ? h("p", { class: "muted" }, "The verdicts on the purchase orders are still being worked out; this page fills in when they are ready (about 20 seconds).") : null,
    h("div", { class: "stiles" },
      tile("Bought (purchase orders)", `${n0(B.fabrics)} ${B.fabrics === 1 ? "fabric" : "fabrics"}`, B.fabrics ? `${n0(B.metres)} m · Rs ${n0(B.value)} paid` : "none on record"),
      tile("Paid above the range against should-cost", !B.above_range && (B.unsure_high || B.push_unsure) ? "Not sure yet" : `Rs ${n0(B.above_range)}`, [(firmPush(B) ? `on ${n0(firmPush(B))} Push ${firmPush(B) === 1 ? "fabric" : "fabrics"} the tool is sure of, on ${B.rates && B.rates.dated ? "the order months' yarn rates where dated" : "today's rates"}` : B.unsure_high || B.push_unsure ? "none the tool is sure of" : "no fabric above its range"), B.push_unsure ? [" \u00B7 apart: ", rsShort(B.above_range_unsure), ` on ${n0(B.push_unsure)} Push the tool is unsure of`] : null, (B.unsure_high ? ` \u00B7 ${n0(B.unsure_high)} more "Ask break-up, above range" (high, the verdict itself unsure)` : "")], B.above_range ? "red" : B.unsure_high || B.push_unsure ? "amber" : ""),
      tile("Quoted now (fabric list)", `${n0(Q.fabrics)} ${Q.fabrics === 1 ? "fabric" : "fabrics"}`, Q.fabrics ? `Rs ${n0(Q.above_range)} above the range against should-cost, still to settle` + (Q.unsure_high ? ` \u00B7 ${n0(Q.unsure_high)} more "Ask break-up, above range" (high, the verdict itself unsure)` : "") + (Q.agreed ? ` \u00B7 ${Q.agreed} agreed` : "") + (Q.duplicates ? ` \u00B7 ${Q.duplicates} repeated ${Q.duplicates === 1 ? "row" : "rows"} left out` : "") : "no quote in the fabric list"),
      tile("Its sheets' sums", d.sums.length ? `${d.sums.length} off` : Q.sheets ? "none off" : "not checked", d.sums.length ? "see below" : Q.sheets ? "the mill's arithmetic agrees" : "no price sheet from this mill has been uploaded"),
      tile("Negotiation tracker", T.fabrics ? `${T.agreed} agreed, ${T.open} open` : "nothing tracked", T.agreed ? (T.won < 0 ? `Rs ${n0(Math.abs(T.won))} lost against first quotes` : `Rs ${n0(T.won)} won against first quotes` + (T.lost ? `, after Rs ${n0(T.lost)} lost` : "")) : "", T.won < 0 ? "red" : "")),
    h("section", { class: "sec" }, h("h2", {}, "Questions for the next meeting"),
      h("h3", { class: Q.fabrics ? null : "noprint" }, "On the quotes in hand"), qs.quoted.length ? qlist(qs.quoted, "") : h("p", { class: "muted" + (Q.fabrics ? "" : " noprint") }, Q.fabrics ? "Nothing to ask on the quotes in hand." : "No quote from this mill is in the fabric list. Upload its price sheet (New cost > Bulk upload) to get questions on it."),
      h("h3", {}, "From past purchases (already paid: use them for the next order of the same cloth)"), qlist(qs.bought, !B.fabrics ? "No purchase on record." : B.unsure_high ? "No purchase the tool is sure of was above its range against should-cost; those that look high are asked about under Also." : "No purchase from this mill was above its range against should-cost."),
      qs.general.length ? [h("h3", {}, "Also"), qlist(qs.general, "")] : null,
      d.hint ? h("p", { class: "muted noprint" }, d.hint) : null),
    Q.rows.length ? h("section", { class: "sec" }, h("h2", {}, "Quoted now"), h("p", { class: "muted" }, counts(Q) + "."), h("ul", { class: "mon" }, money(Q, false)), swipe(), table(Q.rows, "Quote", true),
      Q.not_costed.length ? h("p", { class: "muted" }, "Not costed: " + Q.not_costed.map(n => `${n.code} (${n.why})`).join("; ") + ".") : null) : null,
    d.sums.length ? h("section", { class: "sec" }, h("h2", {}, "The mill's own sums that are off"), h("ul", { class: "mon" }, d.sums.map(x => h("li", {}, h("b", {}, x.code), ": " + x.sums.join("; ") + (x.own_gap !== null && x.own_gap !== undefined && Math.abs(x.own_gap) >= 0.01 ? `. Its own build-up comes to Rs ${n2(x.own_price)}, Rs ${n2(Math.abs(x.own_gap))} ${x.own_gap > 0 ? "less than" : "more than"} the price it asks` + (x.own_at_stake ? ` (Rs ${n0(Math.abs(x.own_at_stake))} on the order)` : "") : "") + ".")))) : null,
    T.items.length ? h("section", { class: "sec" }, h("h2", {}, "Negotiations with this mill"), h("div", { class: "gridscroll sup" }, h("table", { class: "grid", style: { width: "100%" } }, h("thead", {}, h("tr", {}, ["Fabric", "Where it stands", "Last step", "Won, Rs"].map((t, i) => h("th", { class: i === 3 ? "n" : "" }, t)))),
      h("tbody", {}, T.items.map(t => h("tr", {}, h("td", {}, (() => { const row = state.rows.find(x => keyOf(x) === t.key); return row ? h("button", { type: "button", class: "code", onclick: () => { openDetail(row); state.detail.tab = "negotiation"; tabMemo(t.key, "negotiation"); } }, t.code) : t.code; })()), h("td", { class: "w" }, trackWords(t)), h("td", {}, t.last_date ? dayOf(t.last_date) : ""),
        h("td", { class: "n" + (t.won < 0 ? " loss" : "") }, t.status !== "Agreed" ? "open" : !t.counted ? "not counted" : t.won < 0 ? `${n0(Math.abs(t.won))} lost` : n0(t.won)))))))) : null,
    B.rows.length ? h("section", { class: "sec" }, h("h2", {}, "Bought"), h("p", { class: "muted" }, counts(B) + "."), h("ul", { class: "mon" }, money(B, true)), swipe(), table(shown, "Paid", false),
      B.rows.length > shown.length ? h("p", { class: "noprint" }, h("button", { type: "button", class: "btn line", onclick: () => { sp.all = true; render(); } }, `Show all ${n0(B.rows.length)} (the ${shown.length} with the most money above the range are shown)`)) : null,
      B.rows.length > shown.length ? h("p", { class: "muted printonly" }, `The ${shown.length} purchases with the most money above the range are printed, of ${n0(B.rows.length)}.`) : null) : null,
    typeof RP_PURCH !== "undefined" && (d.outliers || []).length ? h("section", { class: "sec" }, RP_PURCH.outliers(d.outliers, "this mill", true)) : null,      // stage 2
    typeof RP_PURCH !== "undefined" && (d.to_check || []).length ? h("section", { class: "sec" }, RP_PURCH.toCheck(d.to_check, "this mill", true, () => loadSupplier())) : null,
    d.history_only ? h("p", { class: "note" }, "Nothing bought from this mill in rupees per metre, and nothing quoted: its lines in the purchase history are " + ((d.imports || []).length ? "imports (below) or " : "") + "orders that count in no rupee figure (see Purchase lines, under your initials, filtered by this mill).") : null,
    typeof RP_PURCH !== "undefined" && (d.imports || []).length ? h("section", { class: "sec rp-purch" }, RP_PURCH.imports(d.imports, "this mill")) : null,      // imports, apart (GP, 28 Nov 2026)
    h("p", { class: "muted", style: "margin-top:18px" }, "Quotes: should-cost and verdicts on today's rates. " + (B.rates && B.rates.text ? B.rates.text + " " : "") + "“Above the range against should-cost” is the price less the top of the range for that fabric type, times the metres; it is counted only where the tool is sure of the fabric."));
}
function renderSelbar() {
  const bar = $("#selbar"), n = state.selection.size, pend = Object.keys(state.pending).length;
  document.body.classList.toggle("selbar-on", !!(n || pend));
  if (!n && !pend) { bar.hidden = true; return; }
  bar.hidden = false;
  const picked = state.rows.filter(r => state.selection.has(keyOf(r)));
  // the selection's money: its total gap to should-cost and its metres (rows with both)
  const withGap = picked.filter(r => r.excess !== null && r.excess !== undefined), gapRs = withGap.reduce((a, r) => a + r.excess, 0), met = picked.reduce((a, r) => a + (r.metres || 0), 0);
  const actions = () => [
    { label: "Edit status", run: () => bulkEdit(picked) }, { label: "Share", run: () => share(picked) }, "-",
        { label: "Add to a saved search", run: () => addToSaved(picked) },
        { label: "Download selected", run: () => download("/api/costs/download", { keys: picked.map(keyOf), extra: extras(picked) }, "RightCost selected.xlsx").then(() => toast("Downloaded")).catch(err => toast(err.message, false)) },
        { label: picked.length === 1 ? "Open in Create cost" : "Open in Create cost (tick one)", run: () => picked.length === 1 ? openCostPopup(picked[0]) : toast("Tick one row to open it", false) },
        { label: "Negotiation pack for the ticked rows", run: () => moreAction("Negotiation pack", picked) },
        !can("do:draft") ? null : { label: "Draft a message to the mill on the ticked rows", run: () => draftDialog({ type: "rows", keys: picked.map(keyOf) }, [...new Set(picked.map(r => r.supplier).filter(Boolean))][0] || "the mill", (picked.find(r => r.mill) || {}).mill) },
        !can("do:mark_seen") ? null : { label: "Mark quote alerts seen (for everyone)", run: () => { const ids = picked.filter(r => val(r, "has_alert") === "Yes").map(r => r.id); if (!ids.length) return toast("None of the ticked rows has a quote alert to look at", false); markSeen(ids); } },
        !can("do:mark_seen") ? null : { label: "Bring back quote alerts marked seen", run: () => { const ids = picked.filter(r => val(r, "has_alert") === "Seen").map(r => r.id); if (!ids.length) return toast("None of the ticked rows has an alert marked seen", false); markSeen(ids, true); } },
      ].filter(Boolean);
  const narrow = phone() || innerWidth < 900;
  fill(bar,
    n ? [tipOn(h("button", { type: "button", class: "clear", "aria-label": "Clear the selection", onclick: () => { state.selection.clear(); render(); } }, h("span", { class: "box" }, "✓")), "Clear the selection"),
      h("span", { class: "n" }, String(n)), h("span", { class: "lbl" }, narrow ? "selected" : n === 1 ? "row selected" : "rows selected"),
      withGap.length ? h("span", { class: "lbl selsum" }, h("span", { class: "nw" }, `Gap Rs ${n0(gapRs)}`), h("span", { class: "nw selm" }, ` · ${n0(met)} m`)) : null] : null,
    pend ? h("span", { class: "lbl", style: "margin-left:8px" }, `${pend} unsaved`) : null,
    pend ? h("button", { type: "button", class: "btn fill", onclick: saveEdits }, "Save") : null,
    pend ? h("button", { type: "button", class: "btn", onclick: () => { state.pending = {}; render(); } }, "Discard") : null,
    h("span", { class: "spacer" }),
    n ? [narrow ? null : [h("button", { type: "button", class: "btn", onclick: () => bulkEdit(picked) }, "Edit"), h("button", { type: "button", class: "btn", onclick: () => share(picked) }, "Share")],
      ib("dots", "Actions on the selected rows", e => menu(e.currentTarget, narrow ? actions() : actions().slice(3), { right: true }))] : null);
}
// ------------------------------------------------------------------ detail page and quick view
// the Fab group's price range, for a fabric's page (its group's page and the price popup show the same): fetched once
const groupRanges = {};
function groupRangeCell(r) {
  if (!r.fab_group || r.source !== "Purchase orders") return "";
  const out = h("span", { class: "grange" }, "Working it out…"), g = r.fab_group;
  const show = d => fill(out, !d ? "Could not be read" : d.enough ? `Rs ${n2(d.lower)} to Rs ${n2(d.upper)}: the median, Rs ${n2(d.median)}, ${pc(d.lo)} to ${pc(d.hi)} (${g}, the last 12 months)` + (d.one_mill ? "; one mill only: no cross-mill check" : "") : `Too few purchases in ${g} for a price range`);
  if (g in groupRanges) { show(groupRanges[g]); return out; }
  // the price popup's own reading (the code's history with its group), which Right cost may ask for
  fetch("/api/purchases/history?code=" + encodeURIComponent(r.code)).then(x => x.ok ? x.json() : null).then(d => { groupRanges[g] = d && d.group ? Object.assign({}, d.group.range, { one_mill: (d.group.mills || []).filter(m => m.lines).length === 1 }) : null; show(groupRanges[g]); }).catch(() => show(null));
  return out;
}
function fields(r) {
  const fair = fairRs(r), po = r.source === "Purchase orders";
  return [["Fabric code", r.code], ["Source", r.source],
    // money first, as in the list: the price, should-cost, the gap, the verdict and both ranges
    [po ? "Price paid Rs/m" : "Mill's quote Rs/m", po && r.price === null && (r.outliers || []).length ? "None: bought only on letters of intent (ZLOI; listed below)" : po && r.price === null && /^not in the purchase history/.test(r.worked_out_again || "") ? "None: not in the purchase history (see Worked out again)" : n2(r.price)],
    ["Should-cost Rs/m", n2(r.should)],
    ["Against should-cost", r.price && r.gap !== null && r.gap !== undefined ? `Rs ${n2(Math.abs(r.gap))} ${r.gap >= 0 ? "above" : "below"} (${pc(r.gap_pct)})` : ""],
    ["Verdict (range against should-cost)", r.band === "Working it out" ? "Being worked out" : r.band + (fair ? `: fair from Rs ${n2(fair[0])} to Rs ${n2(fair[1])} (${pc(r.range[0])} to ${pc(r.range[1])} of should-cost, for this fabric type)` + (belowRange(r) ? ". Below range: check the spec or the should-cost" : "") : "")],
    ["Fab group price range", groupRangeCell(r)],
    ["Is the tool sure", r.trust ? [r.trust.label].concat(r.trust.reasons || []).join(". ") : (r.band === "Ask break-up" && r.why_unsure || []).join("; ")], ["Metres", n0(r.metres)],
    [po ? "Paid against should-cost, Rs (total)" : "Quote against should-cost, Rs (total, not paid)", r.excess === null || r.excess === undefined ? "" : `${n0(Math.abs(r.excess))} ${r.excess >= 0 ? "above" : "below"}`],
    ["Supplier", millButton(r)],
    ["Fab group", r.fab_group ? h("span", {}, can("page:groups") ? h("button", { type: "button", class: "code", onclick: () => { location.hash = "#group/" + encodeURIComponent(r.fab_group); } }, r.fab_group) : r.fab_group, `: ${r.fab_group_name || ""}`) : r.fab_group_name ? "Not grouped: " + r.fab_group_name : ""],
    ["Description", r.description], ["Route", r.route_note ? `${r.route}. ${r.route_note}` : r.route], ["Weave", r.weave], ["Weave group", r.weave_group],
    ["Finish", r.finish], ["Pattern", r.pattern_costed && r.pattern && String(r.pattern_costed).toLowerCase() !== String(r.pattern).toLowerCase() ? `${r.pattern} (the PLM's pattern; costed as ${r.pattern_costed}, as it is not on the tool's list of patterns)` : r.pattern], ["Warp yarn", r.warp], ["Weft yarn", r.weft], ["EPI × PPI", r.epi ? `${n0(r.epi)} × ${n0(r.ppi)}` : ""], ["Finished width (in)", r.width],
    ["Weight (g/m²)", r.gsm ? Number(r.gsm).toFixed(0) : ""], ["Should-cost Rs/kg", r.per_kg ? n0(r.per_kg) : ""],
    ["Duplicate of", r.duplicate_of || ""], ["Order size", r.qty_band && r.qty_band !== "Not applied" ? `${RP.kit.sizeLabel(r.order_size || "")} (not used: quantity is charged by the band below)` : RP.kit.sizeLabel(r.order_size || "")], ["Quantity band (mill rate card)", r.qty_band && r.qty_band !== "Not applied" ? r.qty_band : "None (quantity charged by the order size)"], ["Placeholder rates used", r.placeholders || "None"], ["Kept aside as a fair test", val(r, "held_back")],
    ["Added on", r.added || ""], ["Not costed because", (r.problems || []).join("; ")],
    ["Worked out again", r.worked_out_again ? r.worked_out_again.charAt(0).toUpperCase() + r.worked_out_again.slice(1) : ""], ["Letters of intent (ZLOI)", (r.outliers || []).length ? `${n0(r.outliers.length)}, left out of every figure (listed below)` : ""]].filter(([, v]) => v !== "" && v !== null && v !== undefined);
}
function quickView(r) {
  document.querySelectorAll(".side").forEach(e => e.remove());
  const p = h("aside", { class: "side", "aria-label": "Quick view" }, h("div", { style: "display:flex;justify-content:space-between;align-items:center" }, h("h2", {}, r.code), ib("x", "Close", () => p.remove())),
    h("div", { style: "color:var(--text2);font-size:12px" }, r.description || ""), h("dl", { class: "kv" }, fields(r).map(([k, v]) => [h("dt", {}, k), h("dd", {}, v instanceof Node ? v : String(v))])),
    h("div", { style: "margin-top:14px;display:flex;gap:8px" }, h("button", { type: "button", class: "btn fill", onclick: () => { p.remove(); openDetail(r); } }, "Open"), h("button", { type: "button", class: "btn line", onclick: () => openCostPopup(r) }, "Open in Create cost")));
  document.body.append(p);
}
// the tab a fabric was left on, so a reload or Back returns to it (this browser tab only)
function tabMemo(key, tab) {
  try { const m = JSON.parse(sessionStorage.getItem("rc-tabs") || "{}"); if (tab === undefined) return m[key]; m[key] = tab; sessionStorage.setItem("rc-tabs", JSON.stringify(m)); } catch (e) { /* no memory */ }
}
function openDetail(r) {
  closeLayers(); state.library = null; state.frame = null;
  state.detail = { key: keyOf(r), tab: "item", editing: false }; tabMemo(keyOf(r), "item");
  if (decodeURIComponent(location.hash.slice(1)) !== "item/" + keyOf(r)) { location.hash = "#item/" + encodeURIComponent(keyOf(r)); return; }
  state.recent = [{ key: keyOf(r), code: r.code, at: new Date().toISOString() }, ...state.recent.filter(v => v.key !== keyOf(r))].slice(0, 12); store.set("recent", state.recent);
  scrollTo(0, 0); render();
}
function renderDetail(main) {
  const r = state.rows.find(x => keyOf(x) === state.detail.key);
  if (!r) { if (!state.rows.length) return fill(main, state.loadError ? loadFailed() : RP.kit.skeleton("page")); location.hash = "#rightcost"; return; }          // a fabric's link opened first: its outline while the costings come
  const d = state.detail, k = keyOf(r);
  const crumbs = h("div", { class: "crumb" }, h("a", { href: "#dashboard", html: svg("home", 'width="12" height="12"') }), "\u00A0\u203A\u00A0", h("button", { type: "button", onclick: () => { location.hash = "#rightcost"; } }, CONFIG.appName), "\u00A0\u203A\u00A0", h("span", {}, r.code));
  const ib = (icon, label, run) => { const b = ibIcon(icon, label, run); b.append(h("span", { class: "lbl2" }, label)); return b; };      // words beside the icons on a touch screen
  const headIcons = h("div", { class: "dicons" }, ib("pin", "Show in the list", () => { state.search.active = { text: r.code, mode: "exact" }; state.search.text = r.code; state.cls = r.source; location.hash = "#rightcost"; }),
    ib("pdf", "Print this page", () => print()), ib("comment", "Remarks", () => { d.tab = "item"; d.editing = true; render(); setTimeout(() => { const el = $("#f-remarks"); if (el) el.focus(); }, 0); }),
    ib("open", "Open in Create cost", () => openCostPopup(r)), r.source === "Purchase orders" && typeof RP_PURCH !== "undefined" ? ib("chart", "Price over time (purchase history)", () => RP_PURCH.openHistory(r.code)) : null);
  const head = h("div", { class: "dhead" }, h("div", { class: "bigimg", style: { background: ROUTE_COLOR[r.route] || "#B9BEC7" } }, (r.route || "").split(/[ /]/)[0].toUpperCase()), h("div", {}, h("div", { class: "small" }, `${r.code} · ${r.source}`), h("h1", {}, r.description || r.code), r.trust ? h("div", { class: "dtrust", style: "margin-top:6px" }, bandPill(r.band), " ", trustBadge(r, true, true)) : null), headIcons);
  const tabs = h("div", { class: "tabs dtabs", role: "tablist" }, [["item", "Item"], ["costing", "Costing"], ["negotiation", "Negotiation"], ["log", "Log"]].map(([t, l]) => h("button", { type: "button", role: "tab", "aria-selected": String(d.tab === t), class: "tab" + (d.tab === t ? " on" : ""), onclick: () => { d.tab = t; tabMemo(k, t); render(); if (t === "negotiation" || t === "log") loadNegos(); } }, l)));
  let content;
  if (d.tab === "item") {
    const edit = state.edits[k] || {};
    const statusIn = h("select", { id: "f-status", disabled: !d.editing || null }, STATUS.map(o => h("option", {}, o))); statusIn.value = edit.status || "Not started";
    const remIn = h("input", { id: "f-remarks", type: "text", value: edit.remarks || "", disabled: !d.editing || null });
    content = [h("div", { style: "margin-top:12px;display:flex;gap:8px" }, d.editing ? [h("button", { type: "button", class: "btn fill", onclick: async () => { if (await putItems({ [k]: { status: statusIn.value, remarks: remIn.value } })) { d.editing = false; render(); } } }, "Save"), h("button", { type: "button", class: "btn", onclick: () => { d.editing = false; render(); } }, "Discard")] : can("do:record_steps") ? h("button", { type: "button", class: "btn line", onclick: () => { d.editing = true; render(); } }, "Edit status and remarks") : null),
      h("div", { class: "form2" }, h("div", { class: "f" }, h("span", {}, "Status"), statusIn), h("div", { class: "f" }, h("label", { for: "f-remarks" }, "Remarks"), remIn), fields(r).map(([k2, v]) => h("div", { class: "f" }, h("span", {}, k2), h("span", {}, v instanceof Node ? v : String(v))))),
      h("p", { style: "color:var(--text2);font-size:12px;margin-top:10px" }, "Status and remarks are kept on the server: everyone who opens this fabric sees the same, with who changed them and when" + (edit.at && (edit.status || edit.remarks) ? `. Last changed ${edit.by ? "by " + edit.by : "(not signed in)"} on ${whenOf(edit.at)}.` : ". Not set yet.") + (can("do:record_steps") ? "" : " Your role may not change them.")),
      typeof RP_PURCH !== "undefined" ? RP_PURCH.outliers(r.outliers, "this fabric") : null];       // stage 2: ZLOI lines, shown apart
  } else if (d.tab === "costing") {
    if (r.buckets) content = costingTab(r);
    else if (r.problems && r.problems.length) content = h("div", { class: "empty" }, "Not costed yet: " + r.problems.join("; ") + ".", h("div", { style: "margin-top:10px" }, h("button", { type: "button", class: "btn fill", onclick: () => openCostPopup(r) }, "Open in Create cost")));
    else { content = h("div", { class: "buckets" }, "Working it out…"); liveCosting(r, content); }
  } else if (d.tab === "negotiation") {
    const brief = h("div", { class: "brief" }, "Working it out\u2026"), slot = h("div", {}, trackerCard(r));
    const al = r.source === "Fabric list" ? (state.alerts.all || {})[r.id] : null;
    const flagged = al ? h("div", { class: "brief flagged" }, h("h3", { style: "margin:0 0 6px;font-size:15px" }, "Flagged on this quote" + (al.state === "seen" ? " (marked seen)" : al.state === "agreed" ? " (agreed since)" : "")),
      h("ul", {}, al.flags.map(f => h("li", {}, h("b", {}, ((state.alerts.kinds || {})[f.kind] || f.kind) + ": "), f.text))),
      !can("do:mark_seen") ? null : al.state === "live" ? h("button", { type: "button", class: "btn line", onclick: () => markSeen([r.id]) }, "Mark seen (for everyone)") : al.state === "seen" ? h("button", { type: "button", class: "btn line", onclick: () => markSeen([r.id], true) }, "Bring the alert back") : null) : null;
    const was = briefShould[k]; negotiationTab(r, brief).then(() => { if (briefShould[k] !== was && slot.isConnected) fill(slot, trackerCard(r)); });        // the tracker measures against the brief's should-cost
    content = [flagged, brief, slot];
  } else {
    // this browser's own record of a status or remarks change, only from before they were kept on the server (each later
    // change is in the server's record, and is marked so in the browser's log, so it is never shown twice)
    const movedAt = (store.get("edits-moved", null) || {}).at || "9999";
    const mine = state.log.filter(x => !x.server && x.text.startsWith(r.code + ": status") && x.at < movedAt).map(x => ({ at: x.at, text: x.text.slice(r.code.length + 2) + " (kept in this browser only, before status and remarks were kept on the server)" }));
    const kept = (state.itemLog || {})[k];
    if (kept === undefined) loadItemLog(k);
    const changes = (kept || []).map(e => ({ at: e.at, text: `Status ${e.status || "Not started"}${e.remarks ? `, remarks “${e.remarks}”` : ", no remarks"} (${e.by || "not signed in"})${e.how && e.how !== "typed" ? ` – ${e.how}` : ""}` }));
    const ng = state.negos[k] || {}, who = x => x ? ` (${x})` : "", stepText = e => `${e.kind} Rs ${n2(e.price)}, dated ${dayOf(e.date)}${e.note ? ` \u2013 ${e.note}` : ""}`;
    const steps = [...(ng.events || []).map(e => ({ at: e.at, text: `Negotiation step recorded${who(e.by)}: ${stepText(e)}` })),
      ...(ng.removed || []).flatMap(e => [{ at: e.at, text: `Negotiation step recorded${who(e.by)}, since removed: ${stepText(e)}` }, { at: e.removed_at, text: `Negotiation step removed${who(e.removed_by)}: ${stepText(e)}` }])];
    const all = [...mine, ...changes, ...steps].sort((a, b) => String(b.at).localeCompare(String(a.at)));
    content = h("div", { class: "log" }, all.length ? all.map(x => h("div", {}, `${whenOf(x.at)} · ${x.text}`)) : h("div", { class: "empty" }, !kept ? "Loading\u2026" : "Nothing recorded yet: no negotiation steps (recorded or removed), and no change of status or remarks."));
  }
  fill(main, crumbs, head, tabs, content);
  renderSelbar();
}
function costingTab(r, when) {
  // a print method's charge per metre is its own line, "Printing (Rotary)", not lost in the upcharges (the cold review of 9aa559a)
  const pl = r.print_line && r.print_line.amount ? r.print_line : null, up = "Upcharges and quantity terms";
  const b = pl && up in r.buckets ? Object.assign({}, r.buckets, { [up]: (r.buckets[up] || 0) - pl.amount, [pl.label]: pl.amount }) : r.buckets;
  const top = Math.max(...Object.values(b).map(v => Math.abs(v || 0)), 1);
  return h("div", { class: "buckets" }, Object.entries(b).map(([name, v]) => h("div", { class: "bk" }, h("span", {}, name), h("div", {}, h("div", { class: "b", style: { width: Math.abs(v || 0) / top * 100 + "%" } })), h("span", { style: "text-align:right" }, n2(v)), h("span", { style: "text-align:right;color:var(--text2)" }, r.should ? (100 * (v || 0) / r.should).toFixed(1).replace("-", "\u2212") + "%" : ""))),
    h("div", { class: "bk tot" }, h("span", {}, "Should-cost"), h("span"), h("span", { style: "text-align:right" }, n2(r.should)), h("span", { style: "text-align:right" }, "100%")),
    r.price ? h("div", { class: "bk" }, h("span", {}, r.source === "Purchase orders" ? "Price paid" : "Mill's quote"), h("span"), h("span", { style: "text-align:right" }, n2(r.price)), h("span", { style: "text-align:right" }, pc(r.gap_pct))) : null,
    h("p", { style: "color:var(--text2);font-size:11px" }, when === "today" ? "Rs per metre, on today's rates." : r.rates && r.rates.dated ? "Rs per metre, with the yarn on the dated rates of the order month (below) and every other rate today's. Create cost works on today's rates." : "Rs per metre, as first costed for this purchase order (worked out again from the purchase lines where letters of intent (ZLOI) or later purchases change its metres), on today's rates. The Negotiation tab and Create cost give the same should-cost."),
    when !== "today" && r.rates ? h("p", { class: "rates-note", style: "color:var(--text2);font-size:11px" }, "Rates: " + r.rates.note) : null,         // stage 5: which month's rates
    h("button", { type: "button", class: "btn fill", onclick: () => openCostPopup(r) }, "Open in Create cost"));
}
async function liveCosting(r, box) {
  // a fabric-list row is costed on today's rates, as the list does
  try {
    const res = await (await fetch("/api/cost", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(r.choices) })).json();
    const b = Object.fromEntries(res.buckets.map(x => [x.name, x.amount]));
    const pm = res.buckets.flatMap(x => x.lines || []).find(l => l.name === "Print method" && l.amount);
    fill(box, costingTab(Object.assign({}, r, { buckets: b, should: res.total_per_m, print_line: pm ? { label: `Printing (${String(pm.basis).split(",")[0]})`, amount: pm.amount } : r.print_line }), "today"));
  } catch (e) { box.textContent = "Could not cost it: " + e.message; }
}
async function negotiationTab(r, box) {
  if (r.problems && r.problems.length) { box.textContent = "Not costed yet: " + r.problems.join("; ") + ". Open it in Create cost to finish it."; return; }
  // the price the brief judges: the agreed price or the mill's latest in the tracker, else the price on the row
  const ng = negoOf(keyOf(r)), s_ = ng && ng.summary, tracked = s_ ? (s_.status === "Agreed" ? s_.agreed : s_.latest) : null, price = tracked ?? r.price;
  if (!r.choices || !price) { box.textContent = "No price on this row and no mill price in the tracker yet, so there is nothing to judge."; return; }
  const what = tracked === null ? "the price" : s_.status === "Agreed" ? "the agreed price" : "the mill's latest price";
  try {
    // stage 5: a purchase order is judged on the yarn rates of its order month (GP's decision), a quote on today's
    const onMonth = r.source === "Purchase orders" && r.rates && r.rates.month ? { _rates_on: r.rates.month } : {};
    const res = await (await fetch("/api/cost", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(Object.assign({}, r.choices, { "Quoted price (Rs/m)": price }, r.metres ? { "Order quantity (m)": r.metres } : {}, onMonth)) })).json();
    const ratesWords = res.rates_of && res.rates_of.month ? (res.rates_of.dated ? `On the yarn rates of ${res.rates_of.label} (the order month) and today's other rates` : `On today's rates (there is no dated yarn rate for the order month, ${res.rates_of.label})`) : "On today's rates";
    if (res.total_per_m) briefShould[keyOf(r)] = res.total_per_m;
    const b = res.brief; if (!b) { box.textContent = "No brief: the price is not usable."; return; }
    const label = { push: ["Push", "#E5484D"], fair: ["Fair", "#2E9E5B"], below: ["Below", "#3D8BFD"], ask: ["Ask for the break-up", "#B98900"] }[b.stance];
    const done = s_ && s_.status === "Agreed";
    fill(box, h("div", {}, h("span", { class: "st", style: { background: label[1] + "22", color: label[1] } }, b.implausible ? "Check the quote first" : done ? { push: "Agreed above the range against should-cost", fair: "Agreed in the range against should-cost", below: "Agreed below the range against should-cost", ask: "Agreed; the tool is unsure of this fabric" }[b.stance] : label[0]),
        ` ${ratesWords} the should-cost is Rs ${n2(b.should)}; ${what} is Rs ${n2(b.quote)}, Rs ${n2(Math.abs(b.gap))} ${b.gap >= 0 ? "above" : "below"}.`,
        tracked !== null && r.price && Math.abs(tracked - r.price) >= 0.005 ? ` (The ${r.source === "Purchase orders" ? "purchase order" : "fabric list"} has Rs ${n2(r.price)}; this brief follows the tracker below.)` : ""),
      h("ul", {}, h("li", {}, `Range against should-cost for this fabric: Rs ${n2(b.lower)} to Rs ${n2(b.settle_up_to)} (${b.band.why}).`), b.stance === "push" && !done ? h("li", {}, s_ && s_.counter !== null ? `You have countered at Rs ${n2(s_.counter)}` + (s_.counter <= b.settle_up_to ? `: do not open above it. Aim for Rs ${n2(s_.counter)} to Rs ${n2(b.settle_up_to)}, the top of the range against should-cost.` : `, which is above the top of the range against should-cost (Rs ${n2(b.settle_up_to)}).`) : `Open at Rs ${n2(b.open_at)}; aim for Rs ${n2(b.settle_up_to)}.`) : null,
        b.weak.length ? h("li", {}, "Why no target: " + b.weak.join("; ") + ".") : null, (b.caveats || []).map(c => h("li", {}, c)),
        b.at_stake !== null && b.quantity ? h("li", {}, `On ${n0(b.quantity)} m that is Rs ${n0(Math.abs(b.at_stake))} ${b.gap >= 0 ? "above" : "below"} should-cost.`) : null),
      h("div", { style: "display:flex;gap:8px;flex-wrap:wrap" }, h("button", { type: "button", class: "btn fill", onclick: () => openCostPopup(r) }, tracked !== null && r.price && Math.abs(tracked - r.price) >= 0.005 ? "Open in Create cost (on the row's own price)" : "Full brief in Create cost"),
        r.supplier && !done && can("do:draft") ? h("button", { type: "button", class: "btn line", onclick: () => draftDialog({ type: "fabric", key: keyOf(r) }, r.supplier, r.mill) }, "Draft a message to the mill") : null));
  } catch (e) { box.textContent = "Could not work it out: " + e.message; }
}

// ------------------------------------------------------------------ negotiation tracker
/* Each step with the mill, in order: its quote, our counter, a revised quote, the agreed price. What was
   won is the first quote less the agreed price, times the metres. Kept on the server for everyone. */
const briefShould = {}, drafts = {};
const today = () => { const d = new Date(); return new Date(d - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10); };
// "3 Sep 2026": the month written the same way everywhere (the browser's en-IN writes "Sept"; the server writes "Sep")
const MONTHS3 = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
// "30 Nov 2026 at 06:13", as the app writes a time: the server's times as they are kept (its own clock), a browser's (UTC, "Z") in local time
const whenOf = iso => { const t = String(iso || ""); if (/(Z|[+-]\d\d:\d\d)$/.test(t)) { const d = new Date(t); if (!isNaN(d)) return `${d.getDate()} ${MONTHS3[d.getMonth()]} ${d.getFullYear()} at ${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`; } return t.length >= 16 ? `${dayOf(t)} at ${t.slice(11, 16)}` : dayOf(t); };
const dayTime = whenOf;          // package D's name for it
const dayOf = iso => { const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(iso || "")); return m ? `${+m[3]} ${MONTHS3[+m[2] - 1]} ${m[1]}` : String(iso || ""); };
function negoWords(rec, should) {
  const s_ = rec.summary, ref = s_.status === "Agreed" ? s_.agreed : s_.latest, out = [];
  let head = s_.status === "Agreed" ? `Agreed at Rs ${n2(s_.agreed)}` : s_.latest !== null ? `Open: the mill is at Rs ${n2(s_.latest)}` + (s_.counter !== null ? `, our counter Rs ${n2(s_.counter)}` : "")
    : `Open: our counter is Rs ${n2(s_.counter)}; no mill quote recorded yet`;
  if (s_.reopened !== null && s_.reopened !== undefined) head += ` (open again after an agreement at Rs ${n2(s_.reopened)})`;
  if (s_.won_per_m !== null && (s_.status === "Agreed" || s_.won_per_m !== 0)) {
    const d = s_.won_per_m, money = s_.status === "Agreed" && s_.warnings.length ? " (no rupee total, and not counted as won, until the step flagged below is put right)" : s_.won === null ? " (no metres on this fabric, so no rupee total)"
      : d === 0 ? "" : s_.status === "Agreed" ? ` (Rs ${n0(Math.abs(s_.won))} ${d > 0 ? "saved" : "more"} on ${n0(rec.metres)} m${d > 0 ? "" : ": a loss"})` : ` (Rs ${n0(Math.abs(s_.won))} ${d > 0 ? "less" : "more"} on ${n0(rec.metres)} m if agreed there)`;
    out.push(d === 0 ? `the same as the first quote of Rs ${n2(s_.first)}` : `Rs ${n2(Math.abs(d))} a metre ${d > 0 ? "below" : "above"} the first quote of Rs ${n2(s_.first)}${money}`);

  }
  if (s_.status === "Agreed" && s_.first === null) out.push("no mill quote is recorded, so nothing is counted as won: record the mill's first quote, with its date");
  if (ref !== null && should) { const g = ref - should, w = s_.status === "Agreed" ? "the agreed price is" : "the mill's price is"; out.push(Math.abs(g) < 0.005 ? `${w} today's should-cost of Rs ${n2(should)}` : `${w} Rs ${n2(Math.abs(g))} a metre ${g > 0 ? "above" : "below"} today's should-cost of Rs ${n2(should)}`); }
  return [head, out];
}
function trackerCard(r) {
  const k = keyOf(r), rec = negoOf(k), s_ = rec && rec.summary, should = briefShould[k] || r.should;
  const box = h("div", { class: "brief tracker" });
  const steps = rec ? rec.events : [];           // in the server's order: by date, the agreed price last on its day
  const lastKind = steps.length ? steps[steps.length - 1].kind : null, dr = drafts[k] || {};
  const kind = h("select", { "aria-label": "What happened" }, state.negoKinds.map(x => h("option", {}, x)));
  kind.value = dr.kind || (!lastKind ? "Mill's quote" : lastKind === "Our counter" || lastKind === "Agreed" ? "Mill's revised quote" : "Our counter");
  const minDay = (() => { const d = new Date(); d.setDate(d.getDate() - 730); return new Date(d - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10); })();
  const price = h("input", { type: "number", step: "0.01", min: "0", inputmode: "decimal", placeholder: "Rs per metre", "aria-label": "Price, Rs per metre", value: dr.price ?? (!rec && r.price ? r.price : "") });
  const date = RP.kit.dateBox({ value: dr.date || today(), max: today(), min: minDay, label: "Date (dd/mm/yyyy)" });          // dd/mm/yyyy whatever the browser's language
  const note = h("input", { type: "text", maxlength: "500", placeholder: "Note (optional): what was said", "aria-label": "Note", value: dr.note || "" });
  const msg = h("p", { class: "formmsg", role: "alert", hidden: true }), say = t => { msg.textContent = t; msg.hidden = !t; };
  const asked = { stamp: null, at: 0 }; let busy = false;
  const btn = h("button", { type: "button", class: "btn fill" }, "Record");
  const keep = () => { drafts[k] = { kind: kind.value, price: price.value, date: date.value, note: note.value }; };
  [kind, price, date, note].forEach(el => { el.addEventListener("input", keep); el.addEventListener("change", keep); });
  const add = async () => {
    const p = Number(price.value);
    if (!price.value || !(p > 0)) { say("Type the price in rupees per metre."); price.focus(); return; }
    if (!date.value) { say(date.typed ? "Type the date as dd/mm/yyyy (23/11/2026), or choose it on the calendar." : "Choose the date."); date.focus(); return; }
    if (date.value > today()) { say("The date is in the future."); date.focus(); return; }
    if (date.value < minDay) { say(`The date is ${dayOf(date.value)}, more than two years ago: check the year.`); date.focus(); return; }
    if (p < 1 || p > 50000) { say("A price per metre is between Rs 1 and Rs 50,000: check what was typed."); price.focus(); return; }
    // a figure that looks mistyped is asked about once: against the should-cost (or the row's price), and against the first quote
    const base = should || r.price, first = s_ && s_.first;
    const odd = base && (p > 1.5 * base || p < 0.67 * base) ? `${should ? "the should-cost" : "the price on the row"} of Rs ${n2(base)}` : first && (p > 1.25 * first || p < 0.75 * first) ? `the mill's first quote of Rs ${n2(first)}` : null;
    const stamp = `${kind.value}|${price.value}`;
    if (odd && (asked.stamp !== stamp || Date.now() - asked.at < 700)) { if (asked.stamp !== stamp) { asked.stamp = stamp; asked.at = Date.now(); } say(`Rs ${n2(p)} is a long way from ${odd}. If it is right, press Record again.`); price.focus(); return; }
    if (busy) return; busy = true; btn.disabled = true; say("");
    try {
      const res = await fetch("/api/negotiations/event", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({
        key: k, kind: kind.value, price: price.value, date: date.value, note: note.value, code: r.code, supplier: r.supplier, description: r.description, source: r.source, metres: r.metres, should, row_price: r.price, seen: steps.length }) });
      if (res.status === 409) { const t = (await res.json()).detail; await loadNegos(true); toast(t, false); return; }
      if (!res.ok) throw new Error((await res.json()).detail || res.statusText);
      state.negos[k] = await res.json(); delete drafts[k]; if (state.detail) state.detail.further = false; toast("Recorded"); render(); loadAlerts();
    } catch (e) { say(e.message); toast(e.message, false); } finally { busy = false; btn.disabled = false; }
  };
  const words = rec ? negoWords(rec, should) : null;
  const other = r.duplicate_of ? state.rows.find(x => x.source === r.source && x.code === r.duplicate_of && !x.duplicate_of) : null, otherN = other && negoOf(keyOf(other));
  fill(box, h("h3", { style: "margin:0 0 6px;font-size:15px" }, "Where it stands with the mill"),
    !rec && r.duplicate_of ? null : !rec ? h("p", { style: "margin:4px 0 10px;color:var(--text2)" }, "Nothing recorded yet. Record the mill's quote, then each counter and revision, and the agreed price.")
      : h("p", { style: "margin:4px 0 10px" }, h("b", { class: s_.status === "Agreed" && s_.won_per_m < 0 ? "loss" : null }, words[0]), words[1].map(w => " · " + w)),
    rec && s_.warnings.length ? h("ul", { class: "warns" }, s_.warnings.map(w => h("li", {}, w))) : null,
    steps.length ? h("table", { class: "steps" }, h("tbody", {}, steps.map(e => h("tr", {}, h("td", { class: "d" }, dayOf(e.date)), h("td", { class: "k" }, e.kind), h("td", { class: "n" }, "Rs " + n2(e.price)),
      h("td", { class: "note" }, e.note || ""),
      !can("do:record_steps") ? null : h("td", { class: "x" }, h("button", { type: "button", class: "btn rm", "aria-label": `Remove this step: ${e.kind} Rs ${n2(e.price)}`, title: "Remove this step", onclick: async ev => { const b = ev.currentTarget; if (b.dataset.sure !== "1") { b.dataset.sure = "1"; b.textContent = "Sure?"; setTimeout(() => { if (b.isConnected) { b.dataset.sure = ""; b.textContent = "Remove"; } }, 4000); return; }
        try { const res = await fetch("/api/negotiations/remove", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ key: k, id: e.id }) }); if (!res.ok) throw new Error((await res.json()).detail || res.statusText); toast("Removed (the Log tab keeps a record)"); } catch (err) { toast(err.message, false); }
        await loadNegos(true); loadAlerts(); } }, "Remove")))))) : null,
    r.duplicate_of && !rec ? h("p", { style: "margin:4px 0 0" }, `This row repeats the order of ${r.duplicate_of}, so its negotiation is kept there and the order is counted once. `,
        otherN ? h("b", {}, `On ${r.duplicate_of}: ${val(other, "nego")}. `) : `Nothing is recorded on ${r.duplicate_of} yet. `, other ? h("button", { type: "button", class: "code", onclick: () => { openDetail(other); state.detail.tab = "negotiation"; tabMemo(keyOf(other), "negotiation"); } }, `Open ${r.duplicate_of}`) : null)
      : !can("do:record_steps") ? h("p", { style: "margin:4px 0 0;color:var(--text2)" }, `Your role (${RPA.me.role}) may look at the steps but not record them.`)
      : s_ && s_.status === "Agreed" && !(state.detail && state.detail.further) && !drafts[k] ? h("div", {}, h("button", { type: "button", class: "btn line", onclick: () => { state.detail.further = true; render(); } }, "The price was reopened: record a further step"))
      : [h("div", { class: "stepform" }, kind, price, date, note, btn), msg],
    r.duplicate_of && rec ? h("p", { style: "margin:8px 0 0;font-size:12px" }, `This row repeats the order of ${r.duplicate_of}: it is not counted in what was won. Keep the steps on ${r.duplicate_of}.`) : null,
    h("p", { style: "margin:8px 0 0;font-size:12px;color:var(--text2)" }, "Kept on the server: everyone using RightPrice sees the same steps (this page looks for new ones every half minute). Steps run in date order; on one day the agreed price comes last. What was won is the mill's first quote less the agreed price, times the metres; a fabric with a step to check is not counted until it is put right."));
  btn.addEventListener("click", add);
  [price, note].forEach(el => el.addEventListener("keydown", e => { if (e.key === "Enter") add(); }));
  return box;
}
/* The steps are shared, so another person (or another tab) may have added one: read them again when the
   Negotiation tab or the list opens and when the window is looked at again. Only a change redraws the page. */
// ------------------------------------------------------------------ a draft to the mill: e-mail and WhatsApp, edited and copied here, never sent
/* scope: {type: "fabric", key} | {type: "rows", keys} | {type: "supplier", mill}. Each press of Draft writes a fresh one. */
function draftDialog(scope, title, millKey) {
  const me = store.get("draftMe", { writer: "", contact: {} }), millId = millKey || scope.mill || title;
  const ask = h("select", { "aria-label": "What to ask for" }, [["both", "The break-up and a revised price"], ["breakup", "The cost break-up only"], ["price", "A revised price"]].map(([v, l]) => h("option", { value: v }, l)));
  const writer = h("input", { type: "text", maxlength: "60", placeholder: "Your name, as you sign", value: me.writer || "", "aria-label": "Your name" });
  const contact = h("input", { type: "text", maxlength: "60", placeholder: "Who it goes to at the mill", value: (me.contact || {})[millId] || "", "aria-label": "Contact at the mill" });
  const out = h("div", { class: "draftout" }), go = h("button", { type: "button", class: "btn fill" }, "Write the draft");
  let dirty = false, armed = false;
  const copy = (el, what) => h("button", { type: "button", class: "btn line", onclick: async () => {
    try { await navigator.clipboard.writeText(el.value); } catch (e) { el.select(); document.execCommand("copy"); }
    const left = (el.value.match(/\[(Name|Your name)\]/g) || []).length;
    toast(left ? `${what} copied, but it still has ${left === 1 ? "a blank" : "blanks"} to fill: ${[...new Set(el.value.match(/\[(Name|Your name)\]/g))].join(", ")}` : what + " copied", !left); } }, "Copy " + what.toLowerCase());
  const run = async () => {
    if (dirty && !armed) { armed = true; go.textContent = "Your edits will be replaced: press again"; setTimeout(() => { if (armed) { armed = false; go.textContent = "Write another"; } }, 5000); return; }
    armed = false; dirty = false;
    store.set("draftMe", { writer: writer.value, contact: Object.assign({}, me.contact, { [millId]: contact.value }) });
    go.disabled = true; go.textContent = "Writing…"; fill(out, h("p", { class: "muted" }, "Writing a fresh draft: this can take up to half a minute."));
    try {
      const res = await fetch("/api/draft", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ scope, ask: ask.value, writer: writer.value, contact: contact.value }) });
      const d = await res.json(); if (!res.ok) throw new Error(d.detail || res.statusText);
      const subj = h("input", { type: "text", value: d.subject, "aria-label": "Subject" }), mail = h("textarea", { rows: "12", "aria-label": "E-mail" }), wa = h("textarea", { rows: "4", "aria-label": "WhatsApp message" });
      mail.value = d.email; wa.value = d.whatsapp;
      [subj, mail, wa].forEach(el => el.addEventListener("input", () => { dirty = true; if (armed) { armed = false; go.textContent = "Write another"; } }));
      fill(out, h("p", { class: "draftnote" + (d.source === "claude" ? "" : " warn") }, d.note),
        h("p", { class: "muted" }, `To ${d.mill}, about ${d.fabrics.join(", ")}.`,
          d.left_out.length ? ` Left for a second message (one stays readable with at most 12 fabrics): ${d.left_out.length > 12 ? d.left_out.length + " more fabrics; tick the ones you want in Right cost and draft on those" : d.left_out.join(", ")}.` : "",
          d.skipped.length ? " Not in this message: " + d.skipped.map(x => `${x.code} (${x.why})`).join("; ") + "." : ""),
        d.adjusted.length ? h("p", { class: "muted" }, "What is asked differs by fabric: " + d.adjusted.join("; ") + ".") : null,
        h("label", {}, "Subject", subj), h("label", {}, "E-mail, for the mill (edit it here before copying)", mail), h("div", { class: "acts2" }, copy(mail, "E-mail"), copy(subj, "Subject")),
        h("label", {}, "WhatsApp, for the mill", wa), h("div", { class: "acts2" }, copy(wa, "WhatsApp")),
        h("div", { class: "mynotes" }, h("b", {}, "Your notes, not for the mill"), h("p", { class: "muted", style: "margin:2px 0 6px" }, "The working behind this message. It is never copied. It may name figures you would not show a mill (the top of your range, your counter)."),
          h("ul", {}, d.notes.map(pt => h("li", {}, pt)))));
      go.textContent = d.source === "claude" ? "Write another (a fresh draft)" : "Fill the template again";
    } catch (e) { fill(out, h("p", { class: "draftnote warn" }, e.message)); go.textContent = "Write the draft"; }
    go.disabled = false;
  };
  go.addEventListener("click", run);
  ask.addEventListener("change", () => { if (out.firstChild) go.textContent = "Write it again for this choice"; });
  [writer, contact].forEach(el => el.addEventListener("keydown", e => { if (e.key === "Enter") run(); }));
  const s = dialog("Draft a message to " + title, h("div", { class: "draftbox" },
    h("p", { class: "muted" }, "An e-mail and a WhatsApp-length message asking the mill for the break-up or a better price, with the figures of the fabrics chosen and nothing else. You edit and copy it; RightPrice sends nothing. Closing this window discards the draft."),
    h("div", { class: "draftform" }, ask, writer, contact, go), out),
    [h("button", { type: "button", class: "btn", onclick: () => s.remove() }, "Close")]);
  s.querySelector(".dialog").classList.add("wide");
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
/* Colours (package E): System (the default: as the phone or computer is set, and following it when it changes), Light or
   Dark. The choice is kept in this browser ("rp-theme": "light", "dark", or nothing for System); rightcost.html sets it
   before the first paint. */
const DARK_Q = matchMedia("(prefers-color-scheme: dark)");
let themeHere = null;          // the choice for this visit when the browser keeps nothing (a private window)
function themeChoice() { let t = themeHere; try { t = localStorage.getItem("rp-theme"); } catch (e) { /* kept for this visit */ } return t === "light" || t === "dark" ? t : "system"; }
function applyTheme() { const c = themeChoice(), t = c === "system" ? (DARK_Q.matches ? "dark" : "light") : c; document.documentElement.dataset.theme = t;
  const m = document.querySelector('meta[name="theme-color"]'); if (m) m.setAttribute("content", t === "dark" ? "#0C1A15" : "#1B4D3E"); }
function setTheme(c) {
  themeHere = c === "light" || c === "dark" ? c : null;
  try { if (themeHere) localStorage.setItem("rp-theme", themeHere); else localStorage.removeItem("rp-theme"); } catch (e) { /* kept for this visit */ }
  applyTheme();          // no message: the switch itself shows the choice (a toast would lie over the Account sheet)
}
DARK_Q.addEventListener("change", () => { if (themeChoice() === "system") applyTheme(); });
function toggleTheme() { setTheme(document.documentElement.dataset.theme === "dark" ? "light" : "dark"); }
// the three-way choice, where the two-way switch was (the account's menu)
function themePicker(after) {
  const now = themeChoice();
  return h("div", { class: "themeseg", role: "radiogroup", "aria-label": "Colours" }, [["system", "System"], ["light", "Light"], ["dark", "Dark"]].map(([v, l]) =>
    h("button", { type: "button", role: "radio", "aria-checked": String(v === now), class: v === now ? "on" : null, title: v === "system" ? "As the device is set" : null, onclick: () => { setTheme(v); if (after) after(); } }, l)));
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

// ================================================================== EVENTS (actions)
function runSearch(mode) { state.search.mode = mode; store.set("searchMode", mode); const t = state.search.text.trim(); state.search.active = t ? { text: t, mode } : null; rerunWithSkeleton(); }
function setView(v) { state.view = v; store.set(viewKey(), v); state.shown = CONFIG.pageSize; render(); }
function applySaved(x) { state.saved = x.name; state.filters = JSON.parse(JSON.stringify(x.filters || {})); if (x.codes) state.filters._codes = x.codes; if (x.search) { state.search.active = x.search; state.search.text = x.search.text; } rerunWithSkeleton(); }
function deleteSaved() {
  const sel = h("select", {}, state.userSearches.map(s => h("option", {}, s.name)));
  const d = dialog("Delete a saved search", sel, [h("button", { type: "button", class: "btn", onclick: () => d.remove() }, "Cancel"), h("button", { type: "button", class: "btn fill", onclick: () => { state.userSearches = state.userSearches.filter(s => s.name !== sel.value); store.set("searches", state.userSearches); if (state.saved === sel.value) state.saved = "Default"; d.remove(); toast("Deleted"); render(); } }, "Delete")]);
}
function saveSearchPrompt() {
  const name = h("input", { type: "text", placeholder: "For example: MU Arc twills above range" });
  const d = dialog("Save search", [h("p", { class: "sub" }, "Keep these filters and the search under a name, to choose again from the saved search list."), name],
    [h("button", { type: "button", class: "btn", onclick: () => d.remove() }, "Not now"), h("button", { type: "button", class: "btn fill", onclick: () => {
      const n = name.value.trim(); if (!n) return name.focus();
      const f = Object.assign({}, state.filters); delete f._codes;
      state.userSearches = [...state.userSearches.filter(s => s.name !== n), { name: n, filters: f, search: state.search.active }]; store.set("searches", state.userSearches);
      state.saved = n; d.remove(); toast("Saved"); render();
    } }, "Save")]);
  name.addEventListener("keydown", e => { if (e.key === "Enter") d.querySelector(".btn.fill").click(); });
}
function addToSaved(picked) {
  const mine = state.userSearches;
  const rNew = h("input", { type: "radio", name: "how", checked: true }), rOld = h("input", { type: "radio", name: "how", disabled: !mine.length || null });
  const name = h("input", { type: "text", placeholder: "Name of the new search" }), old = h("select", { disabled: !mine.length || null }, mine.map(s => h("option", {}, s.name)));
  const d = dialog("Add to a saved search", [h("label", { class: "row" }, rNew, "Create a new search"), name, h("label", { class: "row" }, rOld, "Add to an existing search"), old, !mine.length ? h("p", { class: "sub" }, "No saved search yet.") : null],
    [h("button", { type: "button", class: "btn", onclick: () => d.remove() }, "Cancel"), h("button", { type: "button", class: "btn fill", onclick: () => {
      const codes = picked.map(keyOf);
      if (rNew.checked) { const n = name.value.trim(); if (!n) return name.focus(); state.userSearches = [...mine.filter(s => s.name !== n), { name: n, codes }]; }
      else { const s = mine.find(x => x.name === old.value); s.codes = [...new Set([...(s.codes || []), ...codes])]; }
      store.set("searches", state.userSearches); d.remove(); toast("Saved"); render();
    } }, "Save")]);
}
// ------------------------------------------------------------------ status and remarks: kept on the server (rules/items.py)
// Each fabric's status and remarks, everyone's the same, with who changed them and when. Until 30 Nov 2026 they were
// kept in each browser (localStorage "rc-edits"): those are moved to the server once, the next time Right cost opens,
// never over a value the server already holds; the browser keeps its copy as "rc-edits-moved" so nothing is lost.
async function putItems(changes, fromBrowser, undoing) {
  if (!Object.keys(changes).length) { toast("Nothing to save", false); return false; }
  // what each fabric held before, for Undo (package E): the server's values, put back as they were
  const before = {}; for (const k of Object.keys(changes)) { const e = state.edits[k] || {}; before[k] = { status: e.status || "", remarks: e.remarks || "" }; }
  try {
    const res = await fetch("/api/item-status", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ changes, from_browser: !!fromBrowser }) });
    if (!res.ok) throw new Error((await res.json().catch(() => ({}))).detail || res.statusText);
    const d = await res.json(); state.edits = d.items || {}; state.itemLog = {};
    if (!fromBrowser) { for (const k of d.changed) { const r = state.rows.find(x => keyOf(x) === k), e = state.edits[k] || {}; addLog(`${r ? r.code : k}: status ${e.status || "Not started"}${e.remarks ? `, remarks "${e.remarks}"` : ""}`, true); } const n = d.changed.length;
      toast(undoing ? (n ? "Undone: status and remarks as they were" : "Nothing changed") : n ? `Saved for everyone${n > 1 ? ` (${n.toLocaleString("en-IN")} fabrics)` : ""}` : "Nothing changed", true,
        n && !undoing ? { undo: () => putItems(Object.fromEntries(d.changed.map(k => [k, before[k]])), false, true) } : undefined);
      render(); }
    return d;
  } catch (e) { toast("Not saved: " + e.message, false); return false; }
}
async function loadItemLog(k) {
  state.itemLog = state.itemLog || {}; state.itemLog[k] = null;          // asked for: not asked again while it comes
  // only the latest request's answer counts: an older one (asked before a change was saved) may come back after it
  const ask = loadItemLog.n = (loadItemLog.n || 0) + 1;
  let log = [];
  try { const d = await (await fetch("/api/item-status/log?key=" + encodeURIComponent(k))).json(); log = d.log || []; } catch (e) { /* none */ }
  if (ask !== loadItemLog.n) return;
  state.itemLog = state.itemLog || {}; state.itemLog[k] = log;
  if (state.detail && state.detail.key === k && state.detail.tab === "log") render();
}
async function loadItems() {
  await RPA.ready; if (!can("page:rightcost")) return;
  try {
    const was = JSON.stringify(state.edits), d = await (await fetch("/api/item-status")).json(); state.edits = d.items || {};
    const mine = store.get("edits", null);
    if (mine && Object.keys(mine).length && can("do:record_steps")) {
      const changes = {};
      for (const [k, e] of Object.entries(mine)) if (e && (e.status || e.remarks)) changes[k] = { status: e.status || "", remarks: e.remarks || "" };
      const moved = Object.keys(changes).length ? await putItems(changes, true) : { changed: [], kept: [] };
      if (moved) {
        store.set("edits-moved", { at: new Date().toISOString(), values: mine, moved: moved.changed, kept: moved.kept });
        try { localStorage.removeItem("rc-edits"); } catch (e) { /* kept as it was */ }
        if (moved.changed.length || moved.kept.length) toast(`Status and remarks kept in this browser: ${moved.changed.length} moved to the server` + (moved.kept.length ? `; ${moved.kept.length} not moved, as the server already had a value for those fabrics (this browser's copy is kept)` : ""), !moved.kept.length);
      }
    }
    if (was !== JSON.stringify(state.edits) && !state.frame && !state.library && !document.querySelector(".grid td.edit select, .grid td.edit input")) render();
  } catch (e) { /* the next opening will try again */ }
}
function bulkEdit(picked) {
  const st = h("select", {}, h("option", { value: "" }, "(leave as it is)"), STATUS.map(o => h("option", {}, o))), rem = h("input", { type: "text", placeholder: "Leave blank to keep each row's remarks" });
  const d = dialog(`Edit ${picked.length} ${picked.length === 1 ? "item" : "items"}`, [h("label", { class: "row" }, "Status"), st, h("label", { class: "row" }, "Remarks"), rem, h("p", { class: "sub" }, "Kept on the server: everyone sees the same, with who changed it and when. Costing figures cannot be edited here; open a fabric in Create cost to change its choices.")],
    [h("button", { type: "button", class: "btn", onclick: () => d.remove() }, "Cancel"), h("button", { type: "button", class: "btn fill", onclick: async () => {
      const changes = {};
      for (const r of picked) { const e = {}; if (st.value) e.status = st.value; if (rem.value.trim()) e.remarks = rem.value.trim(); if (Object.keys(e).length) changes[keyOf(r)] = e; }
      if (await putItems(changes)) d.remove();
    } }, "Save")]);
}
function share(picked) {
  const msg = h("textarea", { rows: "4" }, `${picked.length} fabrics from Right cost: ${picked.map(r => r.code).join(", ")}`);
  const d = dialog("Share", [h("p", { class: "sub" }, "There are no user accounts in RightPrice to send to. Copy the codes and paste them where you need them; Exact Search finds them again."), msg],
    [h("button", { type: "button", class: "btn", onclick: () => d.remove() }, "Close"), h("button", { type: "button", class: "btn fill", onclick: async () => { try { await navigator.clipboard.writeText(msg.value); toast("Copied"); } catch (e) { msg.select(); toast("Select and copy the text", false); } } }, "Copy")]);
}
function saveEdits() {
  const changes = Object.assign({}, state.pending);
  putItems(changes).then(ok => { if (ok) { for (const k of Object.keys(changes)) delete state.pending[k]; render(); } });
}
function moreAction(a, rows) {
  if (a === "Download Excel") return download("/api/costs/download", { keys: rows.map(keyOf), extra: extras(rows) }, "RightCost.xlsx").then(() => toast("Excel downloaded")).catch(e => toast(e.message, false));
  const tab = { "Create cost": "cost", "Bulk upload": "bulk", "Compare": "compare", "Negotiation pack": "pack" }[a];
  if (tab === "pack") {
    // the pack is made from the fabric list (mill sheets): ticked fabric-list rows go with it
    const ids = state.rows.filter(r => r.source === "Fabric list" && state.selection.has(keyOf(r)) && r.id).map(r => r.id);
    if (state.selection.size && !ids.length) return toast("The pack is made from fabric-list rows (mill sheets); none of the ticked rows is one. Untick them for the whole list", false);
    try { if (ids.length) sessionStorage.setItem("rp-pack-ids", JSON.stringify(ids)); else sessionStorage.removeItem("rp-pack-ids"); } catch (e) { /* no handover */ }
  }
  if (tab === "compare") {
    const ticked = state.rows.filter(r => state.selection.has(keyOf(r)));
    const listed = ticked.filter(r => r.source === "Fabric list" && r.id);
    try { if (listed.length === 2) sessionStorage.setItem("rp-compare-ids", JSON.stringify(listed.map(r => r.id))); else sessionStorage.removeItem("rp-compare-ids"); } catch (e) { /* no handover */ }
    if (ticked.length && listed.length !== 2) return toast("Compare takes exactly two fabric-list rows. To compare a purchase order, open it in Create cost and press Add to list first", false);
  }
  if (tab) openPopup(tab);
}
function startResize(e, c) {
  e.preventDefault(); e.stopPropagation();
  const x0 = e.clientX, w0 = widthOf(c), cols = columns();
  const move = ev => { state.colWidth[c.id] = Math.max(40, w0 + ev.clientX - x0); const tbl = $("table.grid"); if (tbl) { const i = cols.indexOf(c); tbl.querySelectorAll("col")[i].style.width = state.colWidth[c.id] + "px"; tbl.style.width = cols.reduce((a, x) => a + widthOf(x), 0) + "px"; } };
  const up = () => { removeEventListener("mousemove", move); removeEventListener("mouseup", up); store.set("colWidth", state.colWidth); render(); };
  addEventListener("mousemove", move); addEventListener("mouseup", up);
}
function columnChooser() {
  document.querySelectorAll(".colpanel").forEach(e => e.remove());
  const all = CONFIG.modules.costs.columns, empty = emptyCols(filtered());
  let dragId = null;
  const p = h("div", { class: "colpanel" }, h("div", { class: "cphead" }, h("div", { style: "display:flex;justify-content:space-between;align-items:center;margin-bottom:6px" }, h("b", {}, "Columns"), ib("x", "Close", () => p.remove())),
    h("div", { style: "color:var(--text2);font-size:11px;margin-bottom:6px" }, "Tick to show. Drag to reorder. " + (phone() ? "Fabric code stays put." : "Fabric code and Supplier stay put.") + " A column empty for every row in view is hidden until ticked.")),
    h("div", { class: "cplist" }, colOrder().filter(c => !fixedCol(c) && !(c.id === "image" && phone())).map(c => {
      const box = h("input", { type: "checkbox", class: "cb" }); box.checked = colShown(c, empty);
      box.addEventListener("change", () => {
        if (box.checked) { state.colHidden.delete(c.id); state.colShown.add(c.id); } else { state.colHidden.add(c.id); state.colShown.delete(c.id); }
        store.set("colHidden", [...state.colHidden]); store.set("colShown", [...state.colShown]); render(); const w = $(".gridwrap"); if (w) w.append(p);
      });
      const lab = h("label", { draggable: "true" }, box, headOf(c), empty.has(c.id) ? h("span", { class: "muted", style: "font-size:11px" }, "(empty here)") : null, h("span", { class: "grip" }, "≡"));
      lab.addEventListener("dragstart", () => { dragId = c.id; });
      lab.addEventListener("dragover", e => { e.preventDefault(); lab.classList.add("drop"); });
      lab.addEventListener("dragleave", () => lab.classList.remove("drop"));
      lab.addEventListener("drop", e => { e.preventDefault(); const o = colOrder().map(x => x.id); o.splice(o.indexOf(dragId), 1); o.splice(o.indexOf(c.id), 0, dragId); state.colOrder = o; store.set("colOrder", o); render(); columnChooser(); });
      return lab;
    })),
    h("div", { class: "cpfoot" }, h("button", { type: "button", class: "btn", onclick: () => {
      // Undo puts back the order, the ticks and the widths as they were (package E)
      const was = { colOrder: state.colOrder, colHidden: [...state.colHidden], colShown: [...state.colShown], colWidth: Object.assign({}, state.colWidth) };
      resetColumns(); render(); columnChooser();
      toast("Columns set back to the default", true, { undo: () => {
        state.colOrder = was.colOrder; state.colHidden = new Set(was.colHidden); state.colShown = new Set(was.colShown); state.colWidth = was.colWidth;
        store.set("colOrder", was.colOrder); store.set("colHidden", was.colHidden); store.set("colShown", was.colShown); store.set("colWidth", was.colWidth);
        const open = !!$(".colpanel"); render(); if (open) columnChooser(); toast("Columns as they were");
      } });
    } }, "Reset to default")));
  const wrap = $(".gridwrap"); if (wrap) wrap.append(p);
}
function openDrawer() {
  closeLayers();
  // a phone: the filters are the shared bottom sheet (package E, after its cold review): a step in the history, Back or a tap
  // beside it closes it and keeps the picks not yet applied (they are there when it opens again, until Apply or Clear)
  const sheet = phone(), kept = sheet && openDrawer.kept;
  const dr = $("#drawer"), attrs = CONFIG.modules.costs.filterAttrs, draft = JSON.parse(JSON.stringify(kept ? kept.draft : state.filters)); delete draft._codes;
  let costed = kept ? kept.costed : state.costedOnly;
  let applied = false;
  const shut = done => { applied = !!done; if (sheet && liveSheet && liveSheet.el === dr) shutSheet(); else { openDrawer.kept = null; dr.hidden = true; } };
  // each attribute counts the rows the other filters (as drafted) leave
  const poolFor = id => { const keep = state.filters; state.filters = Object.fromEntries(Object.entries(draft).filter(([k]) => k !== id)); const sAct = state.search.active; const rows = filtered(); state.filters = keep; state.search.active = sAct; return rows; };
  const open = new Set(Object.keys(draft));
  const list = h("div", { class: "body" });
  const paintList = q => fill(list, ...attrs.filter(a => !q || a.label.toLowerCase().includes(q)).map(a => {
    const cnt = Array.isArray(draft[a.id]) ? draft[a.id].length : draft[a.id] ? 1 : 0;
    const box = h("div", { class: "attr" }, h("button", { type: "button", "aria-expanded": String(open.has(a.id)), onclick: () => { open.has(a.id) ? open.delete(a.id) : open.add(a.id); paintList(q); } }, h("span", {}, a.label, cnt ? h("span", { class: "cnt" }, `(${cnt})`) : null), h("span", {}, open.has(a.id) ? "⌄" : "\u00A0\u203A\u00A0")));
    if (open.has(a.id)) {
      if (a.num || a.date) {
        const f = draft[a.id] || (a.date ? { date: true, from: "", to: "" } : { min: "", max: "" });
        const i1 = h("input", { type: a.date ? "date" : "number", value: a.date ? f.from : f.min, "aria-label": a.label + (a.date ? " from" : " minimum"), placeholder: a.date ? null : "Min" });
        const i2 = h("input", { type: a.date ? "date" : "number", value: a.date ? f.to : f.max, "aria-label": a.label + (a.date ? " to" : " maximum"), placeholder: a.date ? null : "Max" });
        const upd = () => { const v = a.date ? { date: true, from: i1.value, to: i2.value } : { min: i1.value, max: i2.value }; if ((a.date ? v.from || v.to : v.min !== "" || v.max !== "")) draft[a.id] = v; else delete draft[a.id]; };
        i1.addEventListener("input", upd); i2.addEventListener("input", upd);
        box.append(h("div", { class: "vals" }, a.date ? [h("span", {}, "From"), i1, h("span", {}, "To"), i2] : h("div", { class: "mm" }, i1, i2)));
      } else {
        const counts = {}; for (const r of poolFor(a.id)) { const v = String(val(r, a.id) ?? ""); if (v) counts[v] = (counts[v] || 0) + 1; }
        const values = Object.keys(counts).sort((x, y) => counts[y] - counts[x]);
        const mini = h("input", { type: "text", placeholder: "Search", "aria-label": `Search ${a.label}` });
        const vals = h("div");
        const paintVals = () => fill(vals, ...values.filter(v => !mini.value || v.toLowerCase().includes(mini.value.toLowerCase())).slice(0, 200).map(v => {
          const cb = h("input", { type: "checkbox", class: "cb" }); cb.checked = (draft[a.id] || []).includes(v);
          cb.addEventListener("change", () => { const cur = new Set(draft[a.id] || []); cb.checked ? cur.add(v) : cur.delete(v); if (cur.size) draft[a.id] = [...cur]; else delete draft[a.id]; const keep = list.scrollTop; paintList(search.value.toLowerCase()); list.scrollTop = keep; });
          return h("label", {}, cb, `${a.id === "order_size" ? RP.kit.sizeLabel(v) : v} (${counts[v]})`);
        }));
        mini.addEventListener("input", paintVals); paintVals();
        box.append(h("div", { class: "vals" }, values.length > 8 ? mini : null, vals, values.length ? null : h("span", { style: "color:var(--text2)" }, "No values")));
      }
    }
    return box;
  }));
  const search = h("input", { type: "text", placeholder: "Search the filters", "aria-label": "Search the filter attributes" });
  search.addEventListener("input", () => paintList(search.value.toLowerCase()));
  const sw = h("input", { type: "checkbox", class: "cb" }); sw.checked = costed; sw.addEventListener("change", () => { costed = sw.checked; });
  fill(dr, sheet ? h("div", { class: "bshandle", "aria-hidden": "true" }) : null, h("div", { class: "hd" }, h("span", { id: "drawer-title" }, "Filters"), ib("x", "Close", () => shut(false))), h("div", { class: "fs", html: svg("search", 'width="14" height="14"') }, search), list,
    h("div", { class: "ft" }, h("label", { class: "switch" }, "Costed only (leave out rows not costed)", sw), h("div", { style: "display:flex;justify-content:space-between" },
      h("button", { type: "button", class: "btn", onclick: () => { for (const k of Object.keys(draft)) delete draft[k]; costed = false; sw.checked = false; open.clear(); paintList(""); } }, "Clear"),
      h("button", { type: "button", class: "btn fill", onclick: () => { const codes = state.filters._codes; state.filters = draft; if (codes) state.filters._codes = codes; state.costedOnly = costed; state.saved = "Default"; shut(true); rerunWithSkeleton(); } }, "Apply"))));
  paintList(""); dr.hidden = false;
  if (sheet) { dr.setAttribute("role", "dialog"); dr.setAttribute("aria-modal", "true"); dr.setAttribute("aria-labelledby", "drawer-title"); sheetOpened(dr, () => { openDrawer.kept = applied ? null : { draft, costed }; dr.hidden = true; }); }
  if (!matchMedia("(pointer: coarse)").matches) search.focus();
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
