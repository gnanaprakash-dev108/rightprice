/* The shell's base (split from web/rightcost.js on 1 Dec 2026, moved as it was): CONFIG (Right cost's columns and the
   side panel's menus), the icons, the state and what keeps it in this browser, the DOM helpers, toasts, tooltips, the
   bottom sheets, menus and dialogs, and the colours (System / Light / Dark). Loaded after the pages and before
   web/pages/rightcost-*.js and web/rightcost.js; all of them are plain scripts sharing one global scope. */
"use strict";

// ================================================================== CONFIG
// Stage 4, plain words (GP, 16 Dec 2026): on Right cost and its fabric page "Firm" reads "Sure" and "Tool unsure" reads "Not sure";
// the server's words (r.trust.label, the filter's values Firm and Tool unsure, the assistant's answers) stay as they are
const TRUST_WORDS = { "Firm": "Sure", "Tool unsure": "Not sure" };
const plainTrust = s => String(s ?? "").replace(/^(Firm|Tool unsure)\b/, w => TRUST_WORDS[w]);
// a line added from New cost: its upload is stored as "Added from Create cost · <day>" (rules/calculator.py ONE_AT_A_TIME, also
// its kind and the Upload filter's value); shown as "Added from New cost · <day>"
const plainUpload = s => String(s ?? "").replace(/^Added from Create cost\b/, "Added from New cost");
const BAND_COLOR = { "Fair": "#2E9E5B", "Below": "#3D8BFD", "Ask break-up": "#F5C542", "Ask break-up, above range": "#EF7D32", "Push": "#E5484D", "Not costed": "#B9BEC7", "No price": "#B9BEC7", "Check quote": "#B98900", "Working it out": "#DADADA", "Not reliable (data conflict)": "#B98900" };
const ROUTE_COLOR = { "Yarn Dyed": "#3F6E9E", "Piece Dyed": "#25744F", "Printed": "#A35A17", "RFD / Bleached": "#5F6B65" };          // white tag text on each at 4.5:1 or more
const STATUS = ["Not started", "To negotiate", "In negotiation", "Agreed", "Dropped"];
// SAP's "Name of Supplier" stops at 24 characters ("MU Ridgeway Mills Limite"): the cut word is put whole where it can only be
// one word (Limited, Private, Industries, Enterprises), for the eye only; the name as written stays the mill's spelling and key
const MILL_ENDS = [[/\bLimit?e?$|\bLimi$/, "Limited"], [/\bPrivat?e?$|\bPriva$/, "Private"], [/\bPvt\.? ?Lt?d?\.?$/, "Pvt. Ltd."], [/\bIndustri?e?s?$/, "Industries"], [/\bEnterpr(i|is|ise|ises)?$/, "Enterprises"]];
const millName = n => { let s = String(n ?? ""); if (s.length < 22) return s; for (const [re, w] of MILL_ENDS) if (re.test(s)) return s.replace(re, w); return s; };
const n0 = v => v === null || v === undefined || v === "" ? "" : Number(v).toLocaleString("en-IN", { maximumFractionDigits: 0 }).replace("-", "\u2212");
const n2 = v => v === null || v === undefined || v === "" ? "" : Number(v).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 }).replace("-", "\u2212");
const pc = v => v === null || v === undefined || v === "" ? "" : (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(v).toFixed(1) + "%";
// part P2 (gap study row 10): the should-cost's cost groups (rules/dashboard.py BUCKETS, in its order) as Right cost's optional
// columns. GET /api/costs/groups is asked for once a column of them is ticked, and again when the list is read again
const COST_GROUPS = [["Yarn", "Yarn Rs/m"], ["Yarn dyeing", "Yarn dyeing Rs/m"], ["Sizing and weaving", "Sizing and weaving Rs/m"], ["Dyeing and finishing", "Dyeing and finishing Rs/m"],
  ["Process wastage", "Wastage Rs/m"], ["Overhead", "Overhead Rs/m"], ["Margin", "Margin Rs/m"], ["Upcharges and quantity terms", "Upcharges Rs/m"]];
const cgMemo = { rows: null, data: null, asking: false };
function costGroup(r, i) {
  if (cgMemo.rows !== state.rows && !cgMemo.asking && COST_GROUPS.some((_, j) => state.colShown.has("cg" + j))) {
    cgMemo.asking = true; const rows = state.rows;
    fetch("/api/costs/groups").then(x => x.ok ? x.json() : null).then(d => { cgMemo.rows = rows; cgMemo.data = d && d.rows || {}; cgMemo.asking = false; render(); })
      .catch(() => { cgMemo.rows = rows; cgMemo.data = {}; cgMemo.asking = false; });
  }
  const got = cgMemo.data && cgMemo.data[`${r.source}|${r.id || r.code}`];
  return got ? got[i] : null;
}

const CONFIG = {
  appName: "Right cost",
  pageSize: 100,
  modules: {
    costs: {
      crumbs: ["Costing", "Right cost"],
      // part F1 (GP, 1 Dec 2026): Right cost's own page lists the fabric list (part F2 rebuilds it as the calculator); the
      // purchases are costed by the brain and read on Purchases (Order, Fabric, Supplier) and the supplier pages
      classes: [["Fabric list", "Fabric list (mill sheets)"]],
      // IA v3 (GP, 9 Dec 2026, part G1): Items · Group items · Compare · Negotiation desk · What-if. The Mills tab is gone (a
      // tab kept from an earlier visit opens Items). Every tab after Items follows the Calculator's switch (GP's answer 3:
      // shown to admins first while it is on "admins"). Each tab: [id, label, options]: soon (not built: "Coming soon" when
      // hovered or clicked, opens nothing), need (a permission it needs besides the switch). web/rightcost.js rcTabStrip
      // draws them; rcTabBody draws Compare (today's Compare page, web/pages/compare.js, in the tab)
      tabs: [["items", "Items"], ["groups", "Group items", { soon: true }], ["compare", "Compare", { need: "page:cost" }], ["desk", "Negotiation desk"], ["whatif", "What-if"]],
      // id, header (head: a header that depends on the view), width, pinned, hidden (at first), type (num, link, band, edit-dd, edit-text,
      // thumb, select, status), value. The order here is the default: money first (GP's UI review, 30 Nov 2026)
      columns: [
        { id: "select", header: "", width: 40, pinned: true, type: "select" },
        { id: "code", header: "Fabric code", width: 130, pinned: true, type: "link" },
        { id: "supplier", header: "Supplier", width: 170, pinned: true, type: "mill", help: "The mill: click for its supplier page" },
        { id: "price", header: "Paid or quoted Rs/m", head: () => priceHead(), width: 104, type: "num", fmt: n2, help: "Purchase orders: the price paid, averaged over the purchases of the last 12 months ending today (as the ranges and Home; older purchases are on the price popup's chart). Fabric list: the mill's quote, not yet paid" },
        { id: "should", header: "Should-cost Rs/m", width: 104, type: "num", fmt: n2 },
        // part P1 (4 Dec 2026): the one basis every gap, verdict, brief and ladder is against, labelled
        { id: "should_delivered", header: "Should-cost + freight Rs/m", width: 136, type: "num", fmt: n2, help: "What the price is set against: the should-cost plus the lane's freight (a quote on GP's terms and a price paid include freight and leave GST out). The gap, the verdict, the brief and the counter ladder are all against it" },
        { id: "gap_pct", header: "Gap %", width: 90, type: "num", fmt: pc, help: "Gap to should-cost + freight: the price above (+) or below (\u2212) should-cost + freight, as a share of it" },
        { id: "excess", header: "Gap Rs (total)", width: 110, type: "num", fmt: n0, help: "Gap to should-cost in rupees: price minus should-cost, times the metres. Purchase orders: money paid above should-cost. Fabric list: on a quote, not yet paid" },
        { id: "band", header: "Verdict (range against should-cost)", width: 200, type: "band", help: "The price on the row (the mill's quote, or the price paid) against the range against should-cost for this fabric type (a band of percentages around should-cost, not the Fab group's price range in rupees) (measured on today's rates; a quote is costed on today's rates, a purchase order on the yarn rates of its order month where a dated rate exists, see Rates of): in it, above it, below it, or unsure (a type the tool fits poorly, or placeholder rates). Where the talks have reached since is in the Negotiation column" },
        { id: "trust", header: "How sure is the figure", width: 290, type: "trust", help: "How sure is the figure? Sure, or Not sure and why: placeholder rates, a fabric type it fits poorly or has too few purchases of, a placeholder that could change the advice, a quote far below should-cost, a Fab group whose every purchase was far above the should-cost, or a price far above should-cost with few purchases of its Fab group behind it (the two Fab group rules' thresholds are settings: Rates and settings > Calculation settings). Unsure rows are ranked after the firm ones by default, and their rupees are kept apart on the supplier pages and the Suppliers tab" },
        { id: "metres", header: "Metres", width: 80, type: "num", fmt: n0, help: "Purchase orders: the metres bought in the last 12 months ending today (ZLOI left out). Fabric list: as the list gives it" },
        { id: "description", header: "Description", width: 230, wrap: true },
        { id: "nego", header: "Negotiation", width: 270, help: "From the tracker on the fabric's Negotiation tab: the agreed price, or while it is open the mill's latest price (our counter if the mill has not quoted)" },
        { id: "alert", header: "Quote alert", width: 290, help: "Why a newly quoted fabric needs a look before its price is accepted: above its range against should-cost, the mill's figures don't add up, it repeats an order, or the quote is far below should-cost. It goes when marked seen (the cell then says Seen), or when the price is agreed in the tracker" },
        { id: "items_group", header: "Upload group", width: 130, type: "itemsgroup", help: "The fabric's Fab group (F0001 ...): the same construction in any colour, across mills, grouped as the purchase history is. A code bought before is in its own group; any other is placed by its construction, or given a new group. The Negotiation desk has one row per Upload group and mill" },
        { id: "c2fo", header: "C2FO price Rs/m", width: 100, type: "num", fmt: n2, help: "The price on the mill's payment terms (C2FO): as the mill's sheet gives it, else ex-mill + the C2FO % (Right cost › Quote uploads › Settings). Its own column: never in the gap, unless the price basis is set to C2FO (the page says which basis is in use)" },
        { id: "sheet_info", header: "From the mill's sheet", width: 240, wrap: true, help: "The mill sheet's own notes on the row: its status, quality comment, the merchandiser's comment, the delivery date, and any column no field took. Shown, never costed; carried into the Negotiation desk's remarks" },
        { id: "freight", header: "Freight Rs/m", width: 96, type: "num", fmt: n2, help: "The lane's freight a metre (Rates and settings › Freight charges: the mill to the receiving plant, Rs a kg times the cloth's kg a metre), added to should-cost before the quote is set against it. Blank: freight not set, so the difference includes freight" },
        // dec11 H11 (D4): who brought the row in, only for whoever sees everyone's Right cost (need: the column is left out
        // of the list and the Columns panel for anyone else, web/pages/rightcost-table.js colOrder)
        { id: "uploaded_by", header: "Uploaded by", width: 160, hidden: true, need: "do:see_everyone", value: r => r.owner_name || r.owner_email || "Nobody's",
          help: "Who brought the row in: the person's name as Users and roles has it, else their e-mail; Nobody's for rows no one owns" },
        { id: "upload", header: "Upload", width: 200, wrap: true, hidden: true, fmt: plainUpload, help: "The quote sheet the row came in with, and the terms its prices were written on (Right cost › Quote uploads)" },
        { id: "rates_of", header: "Rates of", width: 200, wrap: true, hidden: true, help: "Which rates the costing is on: a quote on today's rates; a purchase order on the yarn rates of its order month where a dated rate exists, else today's (stage 5)" },
        { id: "status", header: "Status", width: 120, type: "edit-dd", options: STATUS, help: "A label for the fabric. Kept on the server: everyone sees the same, with who changed it and when (the Item tab)" },
        { id: "remarks", header: "Remarks", width: 170, type: "edit-text", help: "A note on the fabric. Kept on the server: everyone sees the same, with who changed it and when (the Item tab)" },
        { id: "route", header: "Process", width: 90 },
        { id: "weave", header: "Weave", width: 90 },
        { id: "finish", header: "Finish", width: 140 },
        { id: "pattern", header: "Pattern", width: 80 },
        { id: "warp", header: "Warp", width: 100 },
        { id: "weft", header: "Weft", width: 100 },
        { id: "epippi", header: "EPI × PPI", width: 80, value: r => r.epi ? `${n0(r.epi)} × ${n0(r.ppi)}` : "" },
        { id: "width", header: "Width (in)", width: 70, type: "num", fmt: v => v ? Number(v).toFixed(1) : "" },
        { id: "order_size", header: "Order size", width: 110, wrap: true, fmt: v => v === null || v === undefined ? "" : RP.kit.sizeLabel(v) },          // the slab ending at 3,000 m said as 2,999 (package D)
        { id: "source", header: "Source", width: 110, wrap: true },
        { id: "image", header: "Process tag", width: 60, type: "thumb", hidden: true, help: "The process, as a coloured tag (there is no picture of the cloth). Hidden at first; never on a phone" },
        // part P2 (gap study row 10): the should-cost's eight cost groups, Rs a metre each, hidden at first (tick them under
        // Columns); asked for from the server only once one is shown, so the list stays as quick as before
        ...COST_GROUPS.map((g, i) => ({ id: "cg" + i, header: g[1], width: 100, type: "num", fmt: n2, hidden: true, value: r => costGroup(r, i),
          help: `${g[0]}: this cost group of the should-cost, Rs a metre (the fabric's Costing tab shows each line in it). Hidden at first: tick it under Columns` })),
        { id: "rowstatus", header: "", width: 50, type: "status" },
      ],
      savedSearches: [
        // part G5 (IA v3): the view menu names this "Costing view" on Right cost only; "Default" stays its name inside (kept views and
        // filters refer to it). viewLabel is the hook the view menu reads (web/pages/rightcost-list.js, track 5); List view is part G's
        { name: "Default", viewLabel: "Costing view", filters: {} },
        { name: "Firm verdicts only", viewLabel: "Sure verdicts only", filters: { trust: ["Firm"] } },
        { name: "Above the range against should-cost", filters: { band: ["Push", "Ask break-up, above range"] } },
        { name: "Ask for the break-up", filters: { band: ["Ask break-up"] } },
        { name: "More than 20% above should-cost (any verdict)", filters: { gap_pct: { min: "20", max: "" } } },
        { name: "Third kept aside (fair test)", filters: { held_back: ["Yes"] } },
        { name: "Orders of 3,000 m and above", filters: { order_size: ["3,000 m and above"] } },
      ],
      sortFields: [["code", "Fabric code"], ["description", "Description"], ["supplier", "Supplier"], ["should", "Should-cost"], ["price", "Paid Rs/m"], ["gap_pct", "Gap % (any verdict)"], ["push_first", "Push on sure verdicts first"], ["excess", "Gap Rs (total, sure first)"], ["excess_all", "Gap Rs (total, sure and not sure together)"], ["band", "Verdict (most to ask about first)"], ["nego", "Negotiation (agreed first, then open)"], ["metres", "Metres"], ["added", "Added on"]],
      // an attribute with need is offered only to whoever has that permission (dec11 H11: Uploaded by)
      get filterAttrs() { return this._filterAttrs.filter(a => !a.need || typeof can !== "function" || can(a.need)); },
      _filterAttrs: [
        { id: "supplier", label: "Supplier" }, { id: "mill", label: "Mill (every spelling)" }, { id: "route", label: "Process" }, { id: "weave_group", label: "Weave type" }, { id: "weave", label: "Weave" },
        { id: "finish", label: "Finish" }, { id: "pattern", label: "Pattern" }, { id: "warp", label: "Warp yarn" }, { id: "weft", label: "Weft yarn" },
        { id: "order_size", label: "Order size" }, { id: "items_group", label: "Upload group" }, { id: "upload", label: "Upload" }, { id: "nego_status", label: "Negotiation" }, { id: "has_alert", label: "Quote alert to look at" }, { id: "band", label: "Verdict (range against should-cost)" }, { id: "trust", label: "How sure is the figure" }, { id: "tally", label: "In the totals" }, { id: "status", label: "Status" }, { id: "held_back", label: "Kept aside as a fair test" },
        { id: "placeholder", label: "Placeholder rates used" }, { id: "should", label: "Should-cost Rs/m", num: true }, { id: "price", get label() { return priceHead(); }, num: true },
        { id: "gap_pct", label: "Gap %", num: true }, { id: "metres", label: "Metres", num: true }, { id: "added", label: "Added on", date: true },
        { id: "uploaded_by_who", label: "Uploaded by", need: "do:see_everyone" },          // Mine, each person with rows, Nobody's (dec11 H11)
      ],
      // part G3 (IA v3): the ⋮ holds Quote uploads (n) and Download Excel (its menu as today); Upload quotes, Create cost,
      // Compare and Negotiation pack left it (New cost's Bulk upload, the Compare tab, the Negotiation desk's ⋮)
      moreActions: ["Quote uploads", "Download Excel"],
    },
  },
  /* The side panel (GP, 9 Dec 2026, IA v3 part B; CLAUDE.md rule 5): Home, Right cost, Market prices, Rates and settings,
     Purchases. An item with fly opens its pop-up (a small ▸ after its name); short is its word on a phone's bottom bar; an
     item with page shows only to whoever may open that page (part B9, web/access.js pageOpen). */
  rail: [
    { id: "home", icon: "home", label: "Home", hash: "dashboard", page: "dashboard" },
    { id: "costs", icon: "list", label: "Right cost", hash: "rightcost", page: "rightcost" },
    { id: "market", icon: "chart", label: "Market prices", short: "Prices", fly: "market", phoneHash: "market" },          // a phone's Prices opens the Dashboard (GP, 17 Dec 2026, stage 3)
    { id: "rates", icon: "table", label: "Rates and settings", short: "Rates", fly: "rates" },
    { id: "purchases", icon: "box", label: "Purchases", fly: "purchases" },          // purchase history (GP, 30 Nov 2026: its own entry)
  ],
  // the panel's foot, above a thin line: Uploads (the Uploads page, part H; its ring fills while one of yours is In
  // Progress: RP.shell.uploadsBusy), Downloads (not built: one line when clicked), Notifications (part I: RP_NOTIFY), then
  // the initials (the account menu)
  foot: [
    { id: "uploads", icon: "upload", label: "Uploads", hash: "all-uploads" },
    { id: "downloads", icon: "download", label: "Downloads", soon: "Coming soon: every Excel and PDF you make, kept here to download again." },
    { id: "notifications", icon: "bell", label: "Notifications", notify: true, need: "page:prices" },          // the bell: only for a role that may open Market prices (I, Q52)
  ],
  /* Each menu's pop-up: a title, then its links. Market prices and Rates and settings have no group headings (GP's answer
     1); Purchases' as it was. A link names a section (below) by its first tab's address. */
  flyouts: {
    market: { title: "Market prices", icon: "chart", groups: [
      ["", [["Dashboard", "#market"], ["Yarn prices", "#yarn"], ["Cotton prices", "#cotton"], ["Exchange rates", "#fx"]]]] },          // Dashboard first (GP, 17 Dec 2026, stage 3)
    rates: { title: "Rates and settings", icon: "table", groups: [
      ["", [["Mill rate card", "#ratecard"], ["Freight charges", "#freight"], ["Calculation settings", "#settings"]]]] },
    // dec11 J1: Order, Fabric, Supplier, nothing else. A tab's links are its chips' pages in order: web/access.js keeps those
    // this person may open, and the menu shows each label once, on its first link left (purchTabs' chips, PURCH_TABS)
    purchases: { title: "Purchases", icon: "box", groups: [
      ["", [["Order", "#purchase-lines"], ["Fabric", "#fab-library"], ["Fabric", "#groups"], ["Supplier", "#suppliers"]]]] },
  },
  /* Menu › Section › Tab (IA v3). Each section of Market prices and Rates and settings: its menu, its title, and its tabs
     ([page id, the tab's label, options]); its address is its first tab's. A tab's page is a page of web/pages/ registered
     with RP.page(id, ...) (its section there is not read: this table places it). A tab whose page is not registered is
     not shown, unless it is soon (not built: "Coming soon" when hovered or clicked). A later track plugs a page in by
     registering it under the id named here. A tab with { own: true } titles its page with its own label, not the section's
     (GP, 13 Dec 2026: Yarn forecast, Mill cost sheets); its crumb is then Menu › Tab. */
  sections: {
    dashboard: { menu: "home", title: "Home", tabs: [["dashboard", "Home"]] },          // GP, 13 Dec 2026: Home, as its menu (the address stays #dashboard)
    market: { menu: "market", title: "Market prices", tabs: [["market", "Dashboard"]] },          // GP, 17 Dec 2026 (stage 3): Market prices opens on its Dashboard
    yarn: { menu: "market", title: "Yarn prices", tabs: [["yarn", "Yarn prices"], ["forecast", "Yarn forecast", { own: true }], ["intake", "Bring in prices"]] },
    cotton: { menu: "market", title: "Cotton prices", tabs: [["cotton", "Cotton prices"], ["cotton-forecast", "Cotton forecast", { soon: true }], ["cotton-in", "Bring in prices"]] },
    fx: { menu: "market", title: "Exchange rates", tabs: [["fx", "Exchange rates"], ["fx-forecast", "Exchange rate forecast", { soon: true }], ["fx-in", "Bring in exchange rates"]] },
    ratecard: { menu: "rates", title: "Mill rate card", tabs: [["ratecard", "Rate card", { doc: "Mill rate card" }], ["costsheets", "Mill cost sheets", { own: true }]] },
    freight: { menu: "rates", title: "Freight charges", tabs: [["freight", "Freight charges"]] },
    settings: { menu: "rates", title: "Calculation settings", tabs: [["settings", "Calculation settings"]] },
  },
  /* Old addresses and their new place (part B6, GP's answer 16): [old page, its new address from the part after its "/"
     (null: the address stays)]. The page of the new address holds it once it says so (RP.page(id, { v3: true, ... }), the
     page rebuilt for IA v3) or once the old page is no longer registered; until then the old page opens as before, inside
     the new address's section (that tab lit). #cotton, #fx and every other address are as they were. */
  moved: [
    ["blendyarns", () => "yarn/blends"],
    ["budget", t => t ? "forecast/ahead/" + t : "forecast/ahead"],
    ["rates", t => t && CALC_SETTINGS_TABLES.includes(t) ? "settings/" + t : "ratecard" + (t ? "/" + t : "")],
    ["cost-checks", () => "settings/checks"],
    // sub-addresses whose table or tab moved to another page (the page itself stays)
    ["settings", t => RATE_CARD_TABLES.includes(t) ? "ratecard/" + t : null],
    ["forecast", t => ["sources", "mills"].includes(t) ? "intake/" + t : null],
  ],
  // the New cost pop-up's tabs (part G2): New cost (Create cost) and Bulk upload (part H, web/pages registers "bulk")
  popupTabs: [["cost", "New cost"], ["bulk", "Bulk upload"]],
  frames: {},          // filled at the start (web/rightcost.js): each page of the shell's [menu's name, the page's title]
};
// the rate master's tables by their new place (IA v3 part E2 and E5): an old #rates/<table> or #settings/<table> opens there
const RATE_CARD_TABLES = ["Warp_Crimp", "Dye_Wastage", "Reed_Width", "Weaving_Types", "Warp_Sizing", "Yarn_Dyeing", "Piece_Dye_Shades", "Dye_Process",
  "Print_Methods", "Finishing_Base", "Finishing_Rates", "Dobby_Charges", "Class_Defaults", "Weft_Options", "Mill_Tier", "Quantity_Terms", "Order_Slab",
  "Mill_Sheet_Terms"];
const CALC_SETTINGS_TABLES = ["Settings", "Supplier_Benchmarks", "Weaves", "Content_Groups"];
// each menu's name, as the crumb, the browser's title and the section line say it
const MENU_NAME = { home: "Home", costs: "Right cost", market: "Market prices", rates: "Rates and settings", purchases: "Purchases" };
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
  upload: '<path d="M7 18a4.5 4.5 0 0 1-.5-9A6 6 0 0 1 18 9.5a4 4 0 0 1-.5 8.5"/><path d="M12 20v-9m0 0-3 3m3-3 3 3"/>',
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
  refresh: '<path d="M20 11a8 8 0 0 0-14.6-4.4L4 8"/><path d="M4 4v4h4"/><path d="M4 13a8 8 0 0 0 14.6 4.4L20 16"/><path d="M20 20v-4h-4"/>',
  inbox: '<path d="M4 13 6.5 5h11L20 13v6H4z"/><path d="M4 13h5l1 2h4l1-2h5"/>',
};
const svg = (name, extra = "") => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" ${extra}>${ICONS[name] || ""}</svg>`;

// ================================================================== STATE
// part F3: the columns kept in this browser, as written or not at all: a damaged or older value is the default, without a word
const keptIds = (v, d) => Array.isArray(v) && v.every(x => typeof x === "string") ? v : d;
const keptWidths = v => v && typeof v === "object" && !Array.isArray(v) ? Object.fromEntries(Object.entries(v).filter(([, w]) => Number.isFinite(w) && w >= 40 && w <= 1200)) : {};
const store = {
  get(k, d) { try { const v = localStorage.getItem("rc-" + k); return v === null ? d : JSON.parse(v); } catch (e) { return d; } },
  set(k, v) { try { localStorage.setItem("rc-" + k, JSON.stringify(v)); } catch (e) { /* private window: kept for this visit only */ } },
};
// a phone (under 700 px wide or 500 px high): the page scrolls as a whole, cards are the first view, only the fabric code stays put in the list
const PHONE_Q = matchMedia("(max-width: 699.98px), (max-height: 499.98px)"), phone = () => PHONE_Q.matches;      // landscape phones too
const priceHead = () => ({ "Purchase orders": "Paid Rs/m", "Fabric list": "Quoted Rs/m" })[state.cls] || "Paid or quoted Rs/m";
// a phone (GP, 7 Dec 2026): the account's round button floats at the top right of the screen; once the page is scrolled it
// steps aside (phone.css, body.scrolled), so it never lies over a control scrolled under it (a list's ⋮), and comes back at
// the top of the page, where the page leaves it room. A computer's side panel is untouched.
const scrolledMark = () => document.body && document.body.classList.toggle("scrolled", scrollY > 4);
addEventListener("scroll", scrolledMark, { passive: true });
addEventListener("hashchange", () => setTimeout(scrolledMark, 0));
const viewKey = () => phone() ? "viewPhone" : "view", viewFirst = () => store.get(viewKey(), phone() ? "card" : "list");
const state = {
  module: "costs", cls: store.get("cls", "Purchase orders"), tab: "items", view: viewFirst(), supSort: { field: "n", dir: "desc" },
  search: { text: "", mode: store.get("searchMode", "like"), active: null }, filters: {}, costedOnly: false,
  sort: { field: "push_first", dir: "desc" }, saved: "Default", selection: new Set(), shown: CONFIG.pageSize, cardSize: store.get("cardSize", 115),
  colOrder: keptIds(store.get("colOrder", null), null), colHidden: new Set(keptIds(store.get("colHidden", []), [])), colShown: new Set(keptIds(store.get("colShown", []), [])), colWidth: keptWidths(store.get("colWidth", {})),
  negos: {}, negoKinds: [], alerts: { count: 0, ids: {}, kinds: {} }, edits: {}, pending: {}, userSearches: store.get("searches", []), recent: store.get("recent", []), bookmarks: store.get("bookmarks", []),
  me: { initials: "RP", name: "Signed-in user", email: "" },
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
/* Purchases' tab row and chips (dec11 J1-J3, J5-J8, GP 11 Dec 2026): the title "Purchases", the tabs Order · Fabric · Supplier
   and under them the picked tab's chips, a chip a page: Order › Order (#purchase-lines), Order group (#order-groups, once its
   page is there); Fabric › Fabric list (#fab-library), Fabric group (#groups); Supplier › Suppliers (#suppliers). A code's,
   a group's and a mill's page light their chip (#fab-library/<code>, #group/<g>, #supplier/<mill>). Purchase files, Plan
   purchases and Samples vs bulk are in no tab and no menu: opened by address they light the tab they belonged to and no
   chip. A chip shows only to whoever may open its page; a tab with no chip left goes (and the menu's item with it). On
   Order › Order, "Upload purchase file" sits right of the tabs (where Right cost has + New cost), for do:upload_purchases
   with page:purchase_files: it opens #purchase-files. The tab row is FE-Kit's (it slides on a phone); the chips wrap. */
const PURCH_TABS = [
  // [tab, its label, its chips: [page id, the chip's label, the permission, [pages under it]], pages that light the tab only]
  ["order", "Order", [["purchase-lines", "Order", "page:purchase_lines"], ["order-groups", "Order group", "page:purchase_lines"]], ["purchase-files", "plan", "item"]],
  ["fabric", "Fabric", [["fab-library", "Fabric list", "page:fab_library"], ["groups", "Fabric group", "page:groups", ["group"]]], ["samples"]],
  ["supplier", "Supplier", [["suppliers", "Suppliers", "page:rightcost", ["supplier"]]], []],
];
// Order group's page comes with its own block (track 5): its chip waits until that page is registered
const purchPageThere = id => id !== "order-groups" || !!((typeof RP_PAGES !== "undefined" && RP_PAGES[id]) || (window.RP && RP.pages && RP.pages[id]));
const purchChips = t => t[2].filter(c => (typeof can !== "function" || can(c[2])) && purchPageThere(c[0]));
const purchTabsShown = () => PURCH_TABS.filter(t => purchChips(t).length);
// the tab and the chip a page lights (by the address's first part): { tab, chip } or null
function purchPlace(first) {
  for (const t of PURCH_TABS) {
    const c = t[2].find(x => x[0] === first || (x[3] || []).includes(first));
    if (c) return { tab: t, chip: c };
    if (t[3].includes(first)) return { tab: t, chip: null };
  }
  return null;
}
// a tab's address: its first chip this person may open
const purchTabHref = t => { const c = purchChips(t)[0]; return c ? "#" + c[0] : null; };
/* Purchases' sub-tabs (GP, 17 Dec 2026, "sub tab, sub of sub tab ... take table toolbar"; Right cost is the model for space):
   the picked tab's chips are one small switch (FE-Kit's subSwitch), never a row of their own. A page with a table toolbar
   holds it at the toolbar's left (its RP.table's toolLead: purchSwitch()); a page with none (a code's, a group's or a mill's
   page, Purchase files, Plan purchases, Samples vs bulk) has it in the head row beside the tabs. A tab with one chip (Supplier) has no switch:
   the tab says it. */
const PURCH_SWITCH_IN_TOOLBAR = ["purchase-lines", "order-groups", "groups"];
const purchAddress = () => decodeURIComponent(location.hash.slice(1)).split("?")[0].split("/");
const purchSwitchInToolbar = () => { const [first, arg] = purchAddress(); return PURCH_SWITCH_IN_TOOLBAR.includes(first) || (first === "fab-library" && !arg); };
function purchSwitch() {
  const first = purchAddress()[0], place = purchPlace(first), on = place && purchTabsShown().find(t => t[0] === place.tab[0]);
  const chips = on ? purchChips(on) : [];
  if (chips.length < 2) return null;
  return RP.kit.subSwitch(on[1], chips.map(c => ["#" + c[0], c[1], c === place.chip, { "data-chip": c[0] }]), "purchchips noprint");
}
// lead (the page's title row, FE-Purchases-Shared's head) and more (a count, e.g. Fab groups'): the compact page head (GP,
// 17 Dec 2026, "use page efficiently"): the title, the tabs, the count and the page's button in one row; the sub-tab switch
// in the table's toolbar (purchSwitch), or here when the page has no toolbar
function purchTabs(lead, more) {
  const first = purchAddress()[0];
  const tabs = purchTabsShown();
  if (!tabs.length) return null;
  const place = purchPlace(first), on = place && tabs.find(t => t[0] === place.tab[0]), chipOn = place && place.chip;
  const ok = perm => typeof can !== "function" || can(perm);
  const upload = chipOn && chipOn[0] === "purchase-lines" && ok("do:upload_purchases") && ok("page:purchase_files")
    ? h("button", { type: "button", class: "fab purchup", onclick: () => { location.hash = "#purchase-files"; } }, h("span", { html: svg("upload") }), "Upload purchase file") : null;
  const tabRow = RP.kit.tabRow(h("div", { class: "tabs", role: "tablist", "aria-label": "Purchases" }, tabs.map(t => h("button", { type: "button", role: "tab", class: "tab" + (t === on ? " on" : ""), "aria-selected": String(t === on), "data-tab": t[0],
    onclick: () => { const to = purchTabHref(t); if (to && location.hash !== to) location.hash = to; } }, t[1]))));          // the one tab row (FE-Kit)
  const sw = purchSwitchInToolbar() ? null : purchSwitch();
  if (lead) {
    tabRow.classList.add("noprint"); if (upload) upload.classList.add("noprint");
    return h("div", { class: "tabsrow pghead purchtabs" }, h("div", {}, lead, tabRow, sw, more || null), upload);
  }
  return h("div", { class: "purchtabs noprint" },
    h("div", { class: "purchrow" }, h("div", { class: "purchrow-l" }, tabRow, sw), upload));
}
const negoOf = k => { const n = state.negos[k]; return n && n.events && n.events.length ? n : null; };      // a fabric whose steps were all removed keeps only its log
// "Uploaded by" values are e-mails (val below), lower case; a filter's chip and its list show the person's name, from a row of
// theirs; two people of one name are told apart by e-mail ("Name (e-mail)"). The one label for Right cost's owner (dec11 H11).
const whoLabel = v => {
  if (v === "Mine" || v === "Nobody's") return v;
  const names = {};
  for (const r of state.rows || []) { const e = String(r.owner_email || "").toLowerCase(); if (e && !(e in names)) names[e] = r.owner_name || r.owner_email; }
  const n = names[v] || v;
  return n !== v && Object.keys(names).some(e => e !== v && names[e] === n) ? `${n} (${v})` : n;
};
const val = (r, id) => {
  const col = CONFIG.modules.costs.columns.find(c => c.id === id);
  if (id === "status") return (state.pending[keyOf(r)] || {}).status ?? ((state.edits[keyOf(r)] || {}).status || "Not started");
  if (id === "remarks") return (state.pending[keyOf(r)] || {}).remarks ?? (state.edits[keyOf(r)] || {}).remarks ?? "";
  if (id === "held_back") return r.held_back === null || r.held_back === undefined ? "" : r.held_back ? "Yes" : "No";
  if (id === "placeholder") return r.placeholders ? "Yes" : "No";
  if (id === "trust") return !r.trust ? "" : r.trust.level === "firm" ? "Firm" : "Tool unsure";
  if (id === "excess_all") return r.excess;
  if (id === "uploaded_by_who") { const me = String(((typeof RPA !== "undefined" && RPA.me) || {}).email || "").toLowerCase();          // told apart by e-mail (the signed-in person: access.js); your own rows are Mine
    const e = String(r.owner_email || "").toLowerCase(); return me && e === me ? "Mine" : e || "Nobody's"; }
  if (id === "added") return r.id || r.added || "";            // list ids carry the time they were added
  if (id === "nego" || id === "nego_status") { const n = negoOf(keyOf(r)); if (!n) return id === "nego" ? "" : "Not tracked"; const s_ = n.summary;
    if (id === "nego_status") return s_.status;
    const d = s_.won_per_m, chk = s_.warnings.length ? "Check a step \u00B7 " : "";
    if (s_.status === "Agreed") return chk + `Agreed Rs ${n2(s_.agreed)}` + (s_.first === null ? " (no mill quote)" : d === 0 ? " (the first quote)" : ` (${n2(Math.abs(d))} ${d > 0 ? "below" : "above"} first quote)`);
    return chk + (s_.reopened !== null ? "Open again, " : "Open, ") + (s_.latest !== null ? `mill at Rs ${n2(s_.latest)}` : `our counter Rs ${n2(s_.counter)}`); }
  if (id === "alert" || id === "has_alert") { const a = r.source === "Fabric list" ? (state.alerts.all || {})[r.id] : null, live = a && a.state === "live";
    if (id === "has_alert") return live ? "Yes" : a ? (a.state === "seen" ? "Seen" : "Agreed since") : "No";
    return a ? (live ? "" : a.state === "seen" ? "Seen \u00B7 " : "Agreed since \u00B7 ") + [...new Set(a.flags.map(f => alertKindWord(f.kind)))].join("; ") : ""; }
  if (id === "band_rank") return { "Push": 0, "Ask break-up, above range": 1, "Check quote": 2, "Ask break-up": 3, "Below": 4, "Fair": 5 }[r.band] ?? 6;
  if (col && col.value) return col.value(r);
  return r[id];
};
/* One toast at a time (package E, as Mailhub's): it stays about 10 seconds, waits while a finger or the pointer is on it
   or it has the focus, has a close button, and an Undo where the change can be undone: toast(msg, ok, { undo, label }).
   It is a polite status line (role="status"), never in the way of the page's own buttons. */
const TOAST_MS = 10000;
// Web Awesome's pieces are drawn once its components are in (web/pages/wa-kit.js, dec11 C11); until then, and where they
// could not be loaded, today's markup. Either way the same names, arguments and results for the pages that call them
const waOn = () => !!(window.RP_WA && RP_WA.on());
function toast(msg, ok = true, opts = {}) {
  const t = $("#toast");
  if (waOn() && t.localName === "wa-toast") return waToast(t, msg, ok, opts);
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
/* The toast in Web Awesome (wa-toast with one wa-toast-item; dec11 C11): the same words, tick, Undo and 10 seconds; it waits
   while the pointer or the focus is on it (Web Awesome's own) or a finger (here); its × is Web Awesome's. Over a pop-up
   opened since, it is raised to the top. #toast is hidden again once its message has gone. */
function waToast(t, msg, ok, opts) {
  t.querySelectorAll("wa-toast-item").forEach(x => x.remove());          // one at a time
  const item = h("wa-toast-item", { variant: ok ? "brand" : "danger", class: "rp-toast" + (opts.undo ? " withact" : "") },
    ok ? h("span", { class: "ok", slot: "icon", "aria-hidden": "true" }, "\u2713") : null, h("span", { class: "tmsg" }, msg),
    opts.undo ? h("button", { type: "button", class: "tact", onclick: async () => { item.hide(); try { await opts.undo(); } catch (e) { toast(e.message || String(e), false); } } }, opts.label || "Undo") : null);
  item.duration = TOAST_MS;
  item.addEventListener("touchstart", () => item.pauseTimer(), { passive: true });
  item.addEventListener("touchend", () => { if (!item.contains(document.activeElement)) item.resumeTimer(); }, { passive: true });
  item.addEventListener("wa-after-hide", e => { if (e.target === item) setTimeout(() => { if (!t.querySelector("wa-toast-item")) t.hidden = true; }, 0); });
  t.classList.toggle("withact", !!opts.undo);
  t.hidden = false;
  try { if (t.matches(":popover-open")) t.hidePopover(); } catch (e) { /* not open */ }          // shown again on top of any pop-up opened since
  t.append(item);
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
  if (el.localName !== "wa-drawer") {          // Web Awesome's sheet holds its own modal dialog
    if (!el.getAttribute("role")) el.setAttribute("role", "dialog");
    el.setAttribute("aria-modal", "true");
  }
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
  if (waOn()) return waSheet(title, body, foot, cls);
  const el = h("div", { class: "bsheet" + (cls ? " " + cls : ""), role: "dialog", "aria-modal": "true", "aria-label": title },
    h("div", { class: "bshandle", "aria-hidden": "true" }),
    h("div", { class: "bshead" }, h("h2", {}, title), h("button", { type: "button", class: "bsx", "aria-label": "Close", onclick: () => shutSheet(), html: svg("x") })),
    h("div", { class: "bsbody" }, body), foot ? h("div", { class: "bsfoot" }, foot) : null);
  document.body.append(el);
  sheetOpened(el, () => el.remove());
  return el;
}
/* The phone's sheet in Web Awesome (wa-drawer from the bottom edge; dec11 C11): the same handle, title, 44 px × and body; it
   keeps today's behaviour (a step in the history, the focus kept inside, a tap beside it closes it: web/rightcost.js), so
   Web Awesome's own ways of closing it (Escape, its backdrop) go through shutSheet. */
function waSheet(title, body, foot, cls) {
  const x = h("button", { type: "button", class: "bsx", "aria-label": "Close", autofocus: true, onclick: () => shutSheet(), html: svg("x") });
  const el = h("wa-drawer", { class: "bsheet" + (cls ? " " + cls : ""), placement: "bottom", "without-header": true, label: title },
    h("div", { class: "bshandle", "aria-hidden": "true" }),
    h("div", { class: "bshead" }, h("h2", {}, title), x),
    h("div", { class: "bsbody" }, body), foot ? h("div", { class: "bsfoot" }, foot) : null);
  el.addEventListener("wa-hide", e => { if (e.target !== el) return; e.preventDefault(); if (liveSheet && liveSheet.el === el) shutSheet(); else el.remove(); });
  document.body.append(el);
  el.open = true;
  sheetOpened(el, () => el.remove());
  return el;
}
// the box a person sees of a shared piece: a Web Awesome pop-up's or sheet's own panel (it lies in the top layer), else the element
function seenBox(el) {
  const part = el && el.shadowRoot && /^wa-(drawer|dialog)$/.test(el.localName) ? el.shadowRoot.querySelector('[part~="dialog"]') : null;
  return (part || el).getBoundingClientRect();
}
function menu(anchor, items, opts = {}) {
  document.querySelectorAll(".menu").forEach(e => e.remove());
  if (phone()) {
    // a phone: the menu is a bottom sheet, its title the button's name; a choice closes it (its step given back) first
    const rows = items.map(it => it === "-" ? h("hr") : it.head ? h("div", { class: "mh" }, it.head) : h("button", { type: "button", role: "menuitem", class: it.on ? "on" : null, "aria-current": it.on ? "true" : null, onclick: () => { shutSheet().then(() => it.run()); } }, it.label, it.on ? h("span", { class: "mon", "aria-hidden": "true" }, "\u2713") : null));
    return bottomSheet(opts.title || anchor.getAttribute("aria-label") || anchor.textContent.trim() || "Menu", h("div", { class: "menu msheet", role: "menu" }, rows));
  }
  if (waOn()) return waMenu(anchor, items, opts);
  const m = h("div", { class: "menu", role: "menu" }, items.map(it => it === "-" ? h("hr") : it.head ? h("div", { class: "mh" }, it.head) : h("button", { type: "button", role: "menuitem", class: it.on ? "on" : null, onclick: () => { m.remove(); it.run(); } }, it.label)));
  document.body.append(m);
  const r = anchor.getBoundingClientRect();
  m.style.top = Math.min(r.bottom + 4, innerHeight - m.offsetHeight - 8) + "px";
  m.style.left = Math.max(8, Math.min(opts.right ? r.right - m.offsetWidth : r.left, innerWidth - m.offsetWidth - 8)) + "px";
  const first = m.querySelector("button"); if (first) first.focus();
  setTimeout(() => addEventListener("mousedown", function off(e) { if (!m.contains(e.target)) { m.remove(); removeEventListener("mousedown", off); } }), 0);
  return m;
}
/* A menu in Web Awesome (wa-dropdown of wa-dropdown-item; 3.15 has no wa-menu; dec11 C11). wa-dropdown opens from a trigger
   of its own: a hidden one is laid over the page's button (the decisions file), so the menu sits under it, flips and stays
   on the screen as Web Awesome places it. A choice closes the menu first, then runs; a click beside it or Escape closes it. */
function waMenu(anchor, items, opts) {
  const r = anchor.getBoundingClientRect();
  const at = h("span", { slot: "trigger", class: "menu-at", "aria-hidden": "true", tabindex: "-1",
    style: { position: "fixed", left: r.left + "px", top: r.top + "px", width: r.width + "px", height: r.height + "px", pointerEvents: "none", opacity: "0" } });
  const m = h("wa-dropdown", { class: "menu", placement: opts.right ? "bottom-end" : "bottom-start", distance: "4" }, at,
    items.map((it, i) => it === "-" ? h("wa-divider") : it.head ? h("div", { class: "mh" }, it.head)
      : h("wa-dropdown-item", { class: it.on ? "on" : null, "data-i": String(i), "aria-current": it.on ? "true" : null }, it.label)));
  m.addEventListener("wa-select", e => {
    const it = items[Number(e.detail.item.dataset.i)];
    e.preventDefault(); m.remove();
    if (it && it.run) it.run();
  });
  m.addEventListener("wa-after-hide", e => { if (e.target === m) m.remove(); });
  document.body.append(m);
  m.open = true;
  return m;
}
/* A pop-up (wa-dialog; dec11 C11): the same title, body and buttons (.acts, its foot); a click beside it or Escape closes
   it. It returns the element the callers hold (.scrim, in #layer), whose removal closes it. The first field has the focus. */
function waDialog(title, body, actions) {
  const d = h("wa-dialog", { class: "dialog", "light-dismiss": true }, h("h2", { slot: "label" }, title), body, h("div", { class: "acts", slot: "footer" }, actions));          // the title in its label slot: an h2, as today's
  const s = h("div", { class: "scrim wa" }, d);
  d.addEventListener("wa-after-hide", e => { if (e.target === d) s.remove(); });
  if (!d.querySelector("[autofocus]")) { const f = d.querySelector("input, select, textarea, button"); if (f) f.setAttribute("autofocus", ""); }
  $("#layer").append(s);
  d.open = true;
  return s;
}
function dialog(title, body, actions) {
  if (waOn()) return waDialog(title, body, actions);
  const d = h("div", { class: "dialog", role: "dialog", "aria-modal": "true", "aria-label": title }, h("h2", {}, title), body, h("div", { class: "acts" }, actions));
  const s = h("div", { class: "scrim", onmousedown: e => { if (e.target === s) s.remove(); } }, d);
  $("#layer").append(s);
  const f = d.querySelector("input, select, textarea, button"); if (f) f.focus();
  return s;
}
/* part P2 (gap study row 15): the one way the app asks before anything that removes, clears or changes for everyone. A promise
   of true (the action's own button) or false (Cancel, Escape, a tap beside it). Cancel has the focus, so Enter does not
   confirm by accident. body: words or a node; opts.danger paints the action red; opts.wrap: a class for the body's styles. */
function confirmBox(title, body, yes, opts) {
  opts = opts || {};
  return new Promise(done => {
    let over = false, s = null;
    const end = v => { if (over) return; over = true; if (s) s.remove(); done(v); };
    const no = h("button", { type: "button", class: "btn", autofocus: true, onclick: () => end(false) }, opts.no || "Cancel");
    const go = h("button", { type: "button", class: "btn fill" + (opts.danger ? " danger" : ""), onclick: () => end(true) }, yes);
    const words = typeof body === "string" ? h("p", { class: "confirm-words" }, body) : body;
    s = dialog(title, opts.wrap ? h("div", { class: opts.wrap }, words) : words, [no, go]);
    s.classList.add("confirm");
    s.dataset.confirm = "1";
    const d = s.querySelector(".dialog");
    if (d.localName !== "wa-dialog") d.setAttribute("role", "alertdialog");
    else d.updateComplete.then(() => { const x = d.shadowRoot && d.shadowRoot.querySelector('[part~="dialog"]'); if (x) x.setAttribute("role", "alertdialog"); });          // Web Awesome's own <dialog> inside
    d.addEventListener("keydown", e => { if (e.key === "Escape") { e.stopPropagation(); e.preventDefault(); end(false); } });
    s.addEventListener("mousedown", e => { if (e.target === s) end(false); });
    // Escape handled by the shell (focus outside the box) removes the scrim: answered as Cancel
    new MutationObserver((_, ob) => { if (!s.isConnected) { ob.disconnect(); end(false); } }).observe($("#layer"), { childList: true });
    no.focus();
  });
}
function addLog(text, server) { state.log.unshift(Object.assign({ at: new Date().toISOString(), text }, server ? { server: true } : {})); state.log = state.log.slice(0, 300); store.set("log", state.log); }
const ago = iso => { const s = (Date.now() - new Date(iso)) / 1000; return s < 60 ? "just now" : s < 3600 ? `${Math.round(s / 60)} minutes ago` : s < 86400 ? `${Math.round(s / 3600)} hours ago` : `${Math.round(s / 86400)} days ago`; };
// a quote alert's kind in words: the server's (rules/alerts.py ALERT_KINDS), but "Mill's sums off" reads "Mill's figures don't add
// up" on Right cost and the fabric page (Stage 4, GP, 16 Dec 2026); the kinds the assistant reads stay as they are
const alertKindWord = k => k === "sums" ? "Mill's figures don't add up" : (state.alerts.kinds || {})[k] || k;
// is the tool sure of the verdict (rules/rightcost.py trust): a badge for the row, the card and the supplier page
// part P1: a firm verdict on a placeholder rate says why it is still firm ("Firm · 1 placeholder rate, does not change the advice")
// plain: Right cost's words (Sure / Not sure); without it (the supplier page) the words as before
const trustBadge = (r, full, wrap, plain) => !r.trust ? null : h("span", { class: "trust " + r.trust.level, title: [(plain ? plainTrust : String)(r.trust.label) + (r.trust.note ? " · " + r.trust.note : "")].concat(r.trust.reasons || [], r.trust.note_why ? [r.trust.note_why] : []).join(". "),
  style: `display:inline-block;max-width:100%;overflow:hidden;${wrap ? "white-space:normal;" : "text-overflow:ellipsis;white-space:nowrap;"}vertical-align:middle;padding:0 6px;border-radius:8px;font-size:12px;font-weight:700;line-height:18px;border:1px solid currentColor;color:${r.trust.level === "firm" ? "var(--link)" : "var(--amber)"}` },
  (plain ? plainTrust : String)(r.trust.level === "firm" ? (full && r.trust.note ? "Firm · " + r.trust.note : "Firm") : full ? r.trust.label : "Tool unsure"));
const extras = rows => Object.fromEntries(rows.map(r => [keyOf(r), { status: val(r, "status"), remarks: val(r, "remarks") }]));
async function download(path, body, name) {
  const r = await fetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  if (!r.ok) throw new Error(r.statusText);
  const url = URL.createObjectURL(await r.blob()), a = h("a", { href: url, download: name });
  document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(url), 3000);
  state.downloads.unshift({ name, at: new Date().toISOString() });
}

/* Colours (package E): System (the default: as the phone or computer is set, and following it when it changes), Light or
   Dark. The choice is kept in this browser ("rp-theme": "light", "dark", or nothing for System); rightcost.html sets it
   before the first paint. */
const DARK_Q = matchMedia("(prefers-color-scheme: dark)");
let themeHere = null;          // the choice for this visit when the browser keeps nothing (a private window)
function themeChoice() { let t = themeHere; try { t = localStorage.getItem("rp-theme"); } catch (e) { /* kept for this visit */ } return t === "light" || t === "dark" ? t : "system"; }
function applyTheme() { const c = themeChoice(), t = c === "system" ? (DARK_Q.matches ? "dark" : "light") : c; document.documentElement.dataset.theme = t;
  document.documentElement.classList.toggle("wa-dark", t === "dark"); document.documentElement.classList.toggle("wa-light", t !== "dark");          // Web Awesome's own (dec11 C9)
  dispatchEvent(new CustomEvent("rp-theme", { detail: t }));          // AG Grid's colour scheme follows (FE-Kit)
  const m = document.querySelector('meta[name="theme-color"]'); if (m) m.setAttribute("content", "#0f172a"); }          // the browser's bar ink navy in both (GP's answer 19)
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
