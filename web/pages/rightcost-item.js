/* Right cost: a fabric's page (detail page, its tabs, quick view), the negotiation tracker and the draft to the mill.
   Split from web/rightcost.js on 1 Dec 2026, moved as it was. */
"use strict";
/* The new look (13 Dec 2026, track 3): Web Awesome's controls once its components are in (RP_WA, web/pages/wa-kit.js),
   today's plain ones until then (the page is drawn again once they are in). Figure boxes (a price, the mill's cost lines)
   stay plain boxes. fpButton(words, onclick, {primary, cls, href}), fpSelect([[value, words]], value, {id, aria, disabled}),
   fpText({id, aria, placeholder, value, maxlength, disabled}). A Web Awesome control is named by its own label (aria: the
   words), kept out of sight (rightcost-item.css .fp-ql): a name on the host alone does not reach the box inside it. */
const fpWA = () => !!(window.RP_WA && RP_WA.on());
function fpButton(label, onclick, o = {}) {
  return fpWA() ? h("wa-button", { variant: o.primary ? "brand" : "neutral", appearance: o.primary ? "accent" : "outlined", size: "s", class: o.cls || null, href: o.href || null, disabled: o.disabled || null, onclick }, label)
    : h("button", { type: "button", class: "btn " + (o.primary ? "fill" : "line") + (o.cls ? " " + o.cls : ""), disabled: o.disabled || null, onclick }, label);
}
function fpSelect(choices, value, o = {}) {
  const el = fpWA() ? h("wa-select", { id: o.id || null, label: o.aria || null, class: "fp-ql", size: "s", value, disabled: o.disabled || null }, choices.map(([v, t]) => h("wa-option", { value: v }, t)))
    : h("select", { id: o.id || null, "aria-label": o.aria || null, disabled: o.disabled || null }, choices.map(([v, t]) => h("option", { value: v }, t)));
  el.value = value;
  return el;
}
function fpText(o = {}) {
  return fpWA() ? h("wa-input", { type: "text", id: o.id || null, size: "s", label: o.aria || null, class: "fp-ql", placeholder: o.placeholder || null, maxlength: o.maxlength || null, value: o.value || "", disabled: o.disabled || null })
    : h("input", { type: "text", id: o.id || null, "aria-label": o.aria || null, placeholder: o.placeholder || null, maxlength: o.maxlength || null, value: o.value || "", disabled: o.disabled || null });
}
// drawn again once they are in, unless the reader is at work on the page (a box or a button of it focused, or words typed
// in a box): the plain controls stay until the page is next drawn, so nothing typed is lost and nothing is asked again
const fpBusy = () => { const m = document.getElementById("main"), a = document.activeElement;
  return !!m && ((a && a !== document.body && m.contains(a)) || [...m.querySelectorAll("input[type=text], input:not([type]), textarea")].some(x => x.value !== x.defaultValue)); };
if (window.RP_WA) RP_WA.ready.then(() => { if (state.detail && typeof render === "function" && !fpBusy()) render(); }, () => null);
// ------------------------------------------------------------------ detail page and quick view
// a purchase's row (part F1, 1 Dec 2026): Right cost's own page lists the fabric list only, so a purchase's page (opened
// from a supplier page, the Dashboard or an address) asks the server for its one row: /api/costs?key=<source|code>
state.poRows = state.poRows || {};
function rowByKey(k) { return state.rows.find(x => keyOf(x) === k) || state.poRows[k] || null; }
async function loadRow(k) {
  if (state.poRows[k] !== undefined) return;
  state.poRows[k] = null;            // asked for
  try { const res = await fetch("/api/costs?key=" + encodeURIComponent(k)); const d = res.ok ? await res.json() : null; state.poRows[k] = d && d.rows && d.rows[0] ? d.rows[0] : false; }
  catch (e) { state.poRows[k] = false; }
  if (state.detail && state.detail.key === k) render();
}
// the Fab group's price range, for a fabric's page (its group's page and the price popup show the same): fetched once
const groupRanges = {};
function groupRangeCell(r) {
  if (!r.fab_group || r.source !== "Purchase orders") return "";
  const out = h("span", { class: "grange" }, "Working it out…"), g = r.fab_group;
  // round 7: a reliable code in a group marked not reliable keeps its own should-cost, and says so where its group is named
  const show = d => fill(out, !d ? "Could not be read" : d.enough ? `Rs ${n2(d.lower)} to Rs ${n2(d.upper)}: the median, Rs ${n2(d.median)}, ${pc(d.lo)} to ${pc(d.hi)} (${g}, the last 12 months)` + (d.one_mill ? "; one mill only: no cross-mill check" : "") : `Too few purchases in ${g} for a price range`,
    d && d.unreliable && r.should !== null && r.should !== undefined ? h("div", { class: "note grpconf" }, "Its Fab group is marked not reliable (data conflict); this fabric's own costing is fine.") : null);
  if (g in groupRanges) { show(groupRanges[g]); return out; }
  // the price popup's own reading (the code's history with its group), which Right cost may ask for
  fetch("/api/purchases/history?code=" + encodeURIComponent(r.code)).then(x => x.ok ? x.json() : null).then(d => { groupRanges[g] = d && d.group ? Object.assign({}, d.group.range, { one_mill: (d.group.mills || []).filter(m => m.lines).length === 1, unreliable: !!d.group.unreliable }) : null; show(groupRanges[g]); }).catch(() => show(null));
  return out;
}
// the price, should-cost and the gap as the page writes them: [label, value] each; fields() lists them, and on a phone the
// page's head shows them under the verdict too (look review package E, 13 Dec 2026), the same words and figures
function moneyFields(r) {
  const po = r.source === "Purchase orders";
  return { price: [po ? "Price paid Rs/m" : "Mill's quote Rs/m", po && r.price === null && (r.outliers || []).length ? "None: bought only on letters of intent (ZLOI; listed below)" : po && r.price === null && /^not in the purchase history/.test(r.worked_out_again || "") ? "None: not in the purchase history (see Worked out again)" : n2(r.price)],
    should: ["Should-cost Rs/m", n2(r.should)],
    // part P1 (4 Dec 2026): one basis per fabric, labelled: the gap, the verdict, the brief and the ladder are all against it
    delivered: r.basis_label === "should-cost + freight" ? ["Should-cost + freight Rs/m", `${n2(r.should_delivered)} (freight Rs ${n2(r.freight)})`] : ["", ""],
    gap: [`Against ${r.basis_label || "should-cost"}`, r.price && r.gap !== null && r.gap !== undefined ? `Rs ${n2(Math.abs(r.gap))} ${r.gap >= 0 ? "above" : "below"} (${pc(r.gap_pct)})` : ""] };
}
// a phone's first screen (package E): the quote (or the price paid), should-cost (and should-cost + freight where the gap is
// against it, so the figures add up) and the gap under the verdict; hidden on a computer (rightcost-item.css), where the Item
// tab shows them as before
function moneyStrip(r) {
  const m = moneyFields(r), rows = [m.price, m.should, m.delivered, m.gap].filter(([, v]) => v !== "" && v !== null && v !== undefined);
  return rows.length ? h("dl", { class: "dmoney", "aria-label": "Price, should-cost and gap" }, rows.map(([k, v]) => [h("dt", {}, k), h("dd", {}, String(v))])) : null;
}
// Stage 4, plain words (GP, 16 Dec 2026): the server's "Today's rates: the rate master in use" (and "(the rate master in use)")
// reads "Today's rates"; the server's words, which the assistant reads too, stay as they are
const plainRatesWords = t => String(t || "").replace(/^Today's rates: the rate master in use\b/, "Today's rates").replace(/ \(the rate master in use\)/g, "");
// Stage 4 (GP, 16 Dec 2026, the buyer walk-through): one line of what to do under the verdict, on the fabric's page
const VERDICT_TODO = {
  "Push": "Counter at should-cost; the mill is above the fair range.",
  "Fair": "Inside the fair range; aim at should-cost.",
  "Below": "Below the fair range; check the quote is complete.",
  "Ask break-up": "The tool is not sure of this fabric: ask the mill for its cost sheet before you counter.",
  "Check quote": "More than 30% under should-cost: probably a mistake; check the quote.",
  "Not costed": "Something is missing: open Check the inputs." };
VERDICT_TODO["Ask break-up, above range"] = VERDICT_TODO["Ask break-up"];
const verdictTodo = r => VERDICT_TODO[r.band] && !r.duplicate_of && !r.replaced_words ? h("p", { class: "fp-todo" }, VERDICT_TODO[r.band]) : null;
function fields(r) {
  const fair = fairRs(r), po = r.source === "Purchase orders", money = moneyFields(r);
  return [["Fabric code", r.code], ["Source", r.source],
    // money first, as in the list: the price, should-cost, the gap, the verdict and both ranges
    money.price,
    money.should,
    money.delivered,
    money.gap,
    r.open_at !== null && r.open_at !== undefined && r.band === "Push" ? ["Opening and aim", `Open at Rs ${n2(r.open_at)}; aim Rs ${n2(r.top_of_range)} (the top of the range against ${r.basis_label || "should-cost"}; as in Counter offers, step by step)`] : ["", ""],
    ["Verdict (range against should-cost)", r.band === "Working it out" ? "Being worked out" : r.band + (fair ? `: fair from Rs ${n2(fair[0])} to Rs ${n2(fair[1])} (${pc(r.range[0])} to ${pc(r.range[1])} of should-cost, for this fabric type)` + (belowRange(r) ? ". Below range: check the spec or the should-cost" : "") : "")],
    ["Fab group price range", groupRangeCell(r)],
    ["How sure is the figure", r.trust ? [plainTrust(r.trust.label) + (r.trust.note ? " · " + r.trust.note : "")].concat(r.trust.reasons || [], r.trust.note_why ? [r.trust.note_why] : []).join(". ") : (r.band === "Ask break-up" && r.why_unsure || []).join("; ")], ["Metres", n0(r.metres)],
    [po ? `Paid against ${r.basis_label || "should-cost"}, Rs (total)` : `Quote ${r.excess < 0 ? "below" : "above"} ${r.basis_label || "should-cost"}, Rs on the order`, r.excess === null || r.excess === undefined ? "" : `${n0(Math.abs(r.excess))} ${r.excess >= 0 ? "above" : "below"}`],
    [po ? "Paid above the top of the range, Rs (total)" : "Quote above the top of the range, Rs (total)", r.above_range_rs ? n0(r.above_range_rs) : ""],
    ["Supplier", millButton(r)],
    ["Similar fabrics", r.fab_group ? h("span", {}, "(group ", can("page:groups") ? h("button", { type: "button", class: "code", onclick: () => { location.hash = "#group/" + encodeURIComponent(r.fab_group); } }, r.fab_group) : r.fab_group, `)${r.fab_group_name ? ": " + r.fab_group_name : ""}`) : r.fab_group_name ? "Not grouped: " + r.fab_group_name : ""],
    ["Description", r.description], ["Process", r.route_note ? `${r.route}. ${r.route_note}` : r.route], ["Weave", r.weave], ["Weave type", r.weave_group],
    ["Finish", r.finish], ["Pattern", r.pattern_costed && r.pattern && String(r.pattern_costed).toLowerCase() !== String(r.pattern).toLowerCase() ? `${r.pattern} (the PLM's pattern; costed as ${r.pattern_costed}, as it is not on the tool's list of patterns)` : r.pattern], ["Warp yarn", r.warp], ["Weft yarn", r.weft], ["Fibres costed", r.fibres || ""], ["EPI × PPI", r.epi ? `${n0(r.epi)} × ${n0(r.ppi)}` : ""], ["Finished width (in)", r.width],
    ["Weight (g/m²)", r.gsm ? Number(r.gsm).toFixed(0) : ""], ["Should-cost Rs/kg", r.per_kg ? n0(r.per_kg) : ""],
    [r.replaced_words ? "Older quote" : "Duplicate of", r.replaced_words || r.duplicate_of || ""], ["Order size", r.qty_band && r.qty_band !== "Not applied" ? `${RP.kit.sizeLabel(r.order_size || "")} (not used: quantity is charged by the band below)` : RP.kit.sizeLabel(r.order_size || "")], ["Quantity band (mill rate card)", r.qty_band && r.qty_band !== "Not applied" ? r.qty_band : "None (quantity charged by the order size)"], ["Placeholder rates used", r.placeholders || "None"], ["Kept aside as a fair test", val(r, "held_back")],
    ["Added on", r.added || ""], ["Not costed because", (r.problems || []).join("; ")],
    ["Worked out again", r.worked_out_again ? r.worked_out_again.charAt(0).toUpperCase() + r.worked_out_again.slice(1) : ""], ["Letters of intent (ZLOI)", (r.outliers || []).length ? `${n0(r.outliers.length)}, left out of every figure (listed below)` : ""]].filter(([, v]) => v !== "" && v !== null && v !== undefined);
}
function quickView(r) {
  document.querySelectorAll(".side").forEach(e => e.remove());
  const p = h("aside", { class: "side", "aria-label": "Quick view" }, h("div", { style: "display:flex;justify-content:space-between;align-items:center" }, h("h2", {}, r.code), ib("x", "Close", () => p.remove())),
    h("div", { style: "color:var(--text2);font-size:12px" }, r.description || ""), h("dl", { class: "kv" }, fields(r).map(([k, v]) => [h("dt", {}, k), h("dd", {}, v instanceof Node ? v : String(v))])),
    h("div", { class: "qv-acts" }, fpButton("Open", () => { p.remove(); openDetail(r); }, { primary: true }), fpButton("Open in Create cost", () => openCostPopup(r))));
  document.body.append(p);
}
// the tab a fabric was left on, so a reload or Back returns to it (this browser tab only)
function tabMemo(key, tab) {
  try { const m = JSON.parse(sessionStorage.getItem("rc-tabs") || "{}"); if (tab === undefined) return m[key]; m[key] = tab; sessionStorage.setItem("rc-tabs", JSON.stringify(m)); } catch (e) { /* no memory */ }
}
function openDetail(r) {
  closeLayers(); state.frame = null;
  state.detail = { key: keyOf(r), tab: "item", editing: false }; tabMemo(keyOf(r), "item");
  if (decodeURIComponent(location.hash.slice(1)) !== "item/" + keyOf(r)) { location.hash = "#item/" + encodeURIComponent(keyOf(r)); return; }
  state.recent = [{ key: keyOf(r), code: r.code, at: new Date().toISOString() }, ...state.recent.filter(v => v.key !== keyOf(r))].slice(0, 12); store.set("recent", state.recent);
  scrollTo(0, 0); render();
}
/* Right cost lines shared to look at (GP, 17 Dec 2026; rules/line_share.py): a line an Admin shared with this person is
   marked "Shared by <Admin>" and read only (the server refuses every change on it); an Admin sees who it is shared with. */
const lineCan = (r, perm) => can(perm) && !r.shared_by;
const SHARES = {};
function shareLine(r) {
  if (r.shared_by) return h("div", { class: "fp-share" }, h("span", { class: "fp-shared-chip", title: "Shared with you to look at: only its owner or an Admin can change it" }, `Shared by ${r.shared_by}`));
  if (r.source !== "Fabric list" || !r.id || !can("do:share_lines")) return null;
  const k = keyOf(r);
  if (!(k in SHARES)) {
    SHARES[k] = null;
    fetch("/api/lines/shares?keys=" + encodeURIComponent(k)).then(x => x.ok ? x.json() : null).then(d => { SHARES[k] = ((d && d.shares) || {})[k] || []; if (state.detail && state.detail.key === k) render(); })
      .catch(() => { SHARES[k] = []; });
  }
  const got = SHARES[k];
  return got && got.length ? h("div", { class: "fp-share" }, h("span", { class: "fp-share-with" }, "Shared with: " + got.map(x => x.name || x.email).join(", "))) : null;
}
/* Messages on this line (GP, 18 Dec 2026; FE-Messages draws the card, web/pages/messages.js): a Right cost line's Item tab
   holds its messages beside the inputs on a computer, below them on a phone (rightcost-item.css .fp-itemcols). Only a
   line of the fabric list; nothing else on the page changes. */
function fpWithMessages(r, form) {
  if (!window.RP_MESSAGES || r.source !== "Fabric list" || !r.id) return form;
  return h("div", { class: "fp-itemcols" }, form, RP_MESSAGES.lineBox(h("div", { class: "fp-msgs" }), keyOf(r)));
}
function renderDetail(main) {
  const r = rowByKey(state.detail.key);
  if (!r && state.detail.key.startsWith("Purchase orders|") && state.poRows[state.detail.key] !== false) { loadRow(state.detail.key); return fill(main, RP.kit.skeleton("page")); }
  if (!r) { if (!state.loaded) return fill(main, state.loadError ? loadFailed() : RP.kit.skeleton("page")); location.hash = "#rightcost"; return; }          // a fabric's link opened first: its outline while the costings come
  const d = state.detail, k = keyOf(r);
  // the one page frame (the new look, 13 Dec 2026): FE-Kit's breadcrumb, the title on the type scale, one tab row
  const crumbs = r.source === "Purchase orders" ? RP.kit.crumb(["Purchases: suppliers", "#suppliers"], [r.supplier, "#supplier/" + encodeURIComponent(r.mill || "")], r.code)
    : RP.kit.crumb([CONFIG.appName, "#rightcost"], r.code);
  const ib = (icon, label, run) => { const b = ibIcon(icon, label, run); b.append(h("span", { class: "lbl2" }, label)); return b; };      // words beside the icons on a touch screen
  // the page's actions: icon buttons on a computer; on a phone one "Actions" button opens them as a menu (package E)
  const acts = [r.source === "Purchase orders" ? null : ["pin", "Show in the list", () => { state.search.active = { text: r.code, mode: "exact" }; state.search.text = r.code; state.cls = r.source; location.hash = "#rightcost"; }],
    ["pdf", "Print this page", () => print()], r.shared_by ? null : ["comment", "Remarks", () => { d.tab = "item"; d.editing = true; render(); setTimeout(() => { const el = $("#f-remarks"); if (el) el.focus(); }, 0); }],
    ["open", "Open in New cost", () => openCostPopup(r)],
    r.source === "Fabric list" && r.id && !r.shared_by ? ["edit", "Check the inputs", () => openCheck(r)] : null,          // GP, 16 Dec 2026 (Stage 2); not on a line shared to look at
    r.source === "Purchase orders" && typeof RP_PURCH !== "undefined" ? ["chart", "Price over time (purchase history)", () => RP_PURCH.openHistory(r.code)] : null].filter(Boolean);
  const actsBtn = ib("dots", "Actions", e => menu(e.currentTarget, acts.map(([, label, run]) => ({ label, run })), { right: true, title: "Actions" }));
  actsBtn.classList.add("fp-acts"); actsBtn.setAttribute("aria-haspopup", "menu");
  const headIcons = h("div", { class: "dicons fp-icons" }, acts.map(([icon, label, run]) => ib(icon, label, run)), actsBtn);
  const head = h("div", { class: "dhead" }, h("div", { class: "bigimg", style: { background: ROUTE_COLOR[r.route] || "#B9BEC7" } }, (r.route || "").split(/[ /]/)[0].toUpperCase()), h("div", {}, h("div", { class: "small" }, `${r.code} · ${r.source}`), h("h1", {}, r.description || r.code), shareLine(r), r.trust ? h("div", { class: "dtrust", style: "margin-top:6px" }, bandPill(r.band), " ", trustBadge(r, true, true, true), typeof chkTag === "function" ? [" ", chkTag(r)] : null) : null, verdictTodo(r), moneyStrip(r)), headIcons);
  const tabs = RP.kit.tabRow(h("div", { class: "tabs dtabs", role: "tablist", "aria-label": r.code }, [["item", "Item"], ["costing", "Costing"], ["negotiation", "Negotiation"], ["log", "Log"]].map(([t, l]) => h("button", { type: "button", role: "tab", "aria-selected": String(d.tab === t), class: "tab" + (d.tab === t ? " on" : ""), onclick: () => { d.tab = t; tabMemo(k, t); render(); if (t === "negotiation" || t === "log") loadNegos(); } }, l))));
  let content, tabActs = null;          // tabActs: the tab's buttons, on the tab row's right (GP, 17 Dec 2026, the space rule)
  if (d.tab === "item") {
    const edit = state.edits[k] || {};
    const statusIn = fpSelect(STATUS.map(o => [o, o]), edit.status || "Not started", { id: "f-status", aria: "Status", disabled: !d.editing });
    const remIn = fpText({ id: "f-remarks", aria: "Remarks", value: edit.remarks || "", disabled: !d.editing });
    const checking = r.source === "Fabric list" && r.id && state.checkOpen === k;          // Check the inputs (GP, 16 Dec 2026)
    const checkBtn = r.source === "Fabric list" && r.id && !r.shared_by && !checking ? fpButton("Check the inputs", () => openCheck(r), { cls: "chk-open" }) : null;
    content = [checking ? checkPanel(r) : null, tabActs = h("div", { class: "d-acts" }, checkBtn, d.editing ? [fpButton("Save", async () => { if (await putItems({ [k]: { status: statusIn.value, remarks: remIn.value } })) { d.editing = false; render(); } }, { primary: true }), fpButton("Discard", () => { d.editing = false; render(); })] : lineCan(r, "do:record_steps") ? fpButton("Edit status and remarks", () => { d.editing = true; render(); }) : null),
      fpWithMessages(r, h("div", { class: "form2" }, h("div", { class: "f" }, h("span", {}, "Status"), statusIn), h("div", { class: "f" }, h("label", { for: "f-remarks" }, "Remarks"), remIn), fields(r).map(([k2, v]) => h("div", { class: "f" }, h("span", {}, k2), h("span", {}, v instanceof Node ? v : String(v)))))),
      h("p", { class: "d-note" }, "Status and remarks are kept on the server: everyone who opens this fabric sees the same, with who changed them and when" + (edit.at && (edit.status || edit.remarks) ? `. Last changed ${edit.by ? "by " + edit.by : "(not signed in)"} on ${whenOf(edit.at)}.` : ". Not set yet.") + (lineCan(r, "do:record_steps") ? "" : r.shared_by ? " Shared with you to look at: only its owner or an Admin changes them." : " Your role may not change them.")),
      typeof RP_PURCH !== "undefined" ? RP_PURCH.outliers(r.outliers, "this fabric") : null];       // stage 2: ZLOI lines, shown apart
  } else if (d.tab === "costing") {
    if (r.band === "Not reliable (data conflict)") content = h("div", { class: "empty" }, (r.worked_out_again || "Not reliable (data conflict)") + ". No should-cost is shown for it until the Fab library is corrected.");
    else if (r.buckets) content = costingTab(r);
    else if (r.source === "Fabric list" && r.should != null && r.costed_on) { content = h("div", { class: "buckets" }, "Working it out…"); fullRowCosting(r, content); }   // part F2: the list leaves the cost lines out
    else if (r.problems && r.problems.length) content = h("div", { class: "empty" }, "Not costed yet: " + r.problems.join("; ") + ".", h("div", { style: "margin-top:10px" }, fpButton("Open in New cost", () => openCostPopup(r), { primary: true })));
    else { content = h("div", { class: "buckets" }, "Working it out…"); liveCosting(r, content); }
  } else if (d.tab === "negotiation") {
    const brief = h("div", { class: "brief" }, "Working it out\u2026"), slot = h("div", {}, trackerCard(r));
    const al = r.source === "Fabric list" ? (state.alerts.all || {})[r.id] : null;
    const flagged = al ? h("div", { class: "brief flagged" }, h("h3", {}, "Flagged on this quote" + (al.state === "seen" ? " (marked seen)" : al.state === "agreed" ? " (agreed since)" : "")),
      h("ul", {}, al.flags.map(f => h("li", {}, h("b", {}, alertKindWord(f.kind) + ": "), f.text))),
      !lineCan(r, "do:mark_seen") ? null : al.state === "live" ? fpButton("Mark seen (for everyone)", () => markSeen([r.id])) : al.state === "seen" ? fpButton("Bring the alert back", () => markSeen([r.id], true)) : null) : null;
    const was = briefShould[k]; negotiationTab(r, brief).then(() => { if (briefShould[k] !== was && slot.isConnected) fill(slot, trackerCard(r)); });        // the tracker measures against the brief's should-cost
    content = [flagged, brief, typeof negoLadderCard === "function" ? negoLadderCard(r) : null,          // part F2.5: the counter ladder
      quotesCard(r),                                                            // part P2: every mill's quote, side by side
      typeof calcBreakup === "function" ? calcBreakup(r) : null, slot,          // part F2 stage two: the mill's own cost break-up
      typeof negoHistoryCard === "function" ? negoHistoryCard(r) : null];       // part F2.5: every quote of the code, every mill, over time
  } else {
    // this browser's own record of a status or remarks change, only from before they were kept on the server (each later
    // change is in the server's record, and is marked so in the browser's log, so it is never shown twice)
    const movedAt = (store.get("edits-moved", null) || {}).at || "9999";
    const mine = state.log.filter(x => !x.server && x.text.startsWith(r.code + ": status") && x.at < movedAt).map(x => ({ at: x.at, text: x.text.slice(r.code.length + 2) }));
    // asked again once the line's choices change (saved from New cost, GP 16 Dec 2026): its Log then names each choice changed
    const sig = JSON.stringify([r.choices || null, r.should]), sigs = state.itemLogSig = state.itemLogSig || {};
    if (sigs[k] !== undefined && sigs[k] !== sig && (state.itemLog || {})[k]) delete state.itemLog[k];
    sigs[k] = sig;
    const kept = (state.itemLog || {})[k];
    if (kept === undefined) loadItemLog(k);
    // GP, 18 Dec 2026: the Log as WFX's change log: When · Action · Changed by · Field · From · To · Where, newest first
    const how = e => e.how && e.how !== "typed" ? e.how : "";
    const changes = (kept || []).map(e => ({ at: e.at, kind: e.kind || (e.change ? "inputs" : "status"), action: e.action || "Changed", by: e.hidden ? "\u2014" : e.by_name || e.by || "",
      field: e.field != null ? e.field : e.change ? "" : "Status", from: e.from || "", to: e.to != null ? e.to : e.change || e.status || "Not started", how: how(e) }));
    const ng = state.negos[k] || {}, stepText = e => `${e.kind} Rs ${n2(e.price)}, dated ${dayOf(e.date)}${e.note ? ` \u2013 ${e.note}` : ""}`;
    const nego = (at, action, by, e) => ({ at, kind: "nego", action, by: r.shared_by ? "\u2014" : by || "", field: "Negotiation step", from: action === "Removed" ? stepText(e) : "", to: action === "Removed" ? "" : stepText(e), how: "" });
    const steps = [...(ng.events || []).map(e => nego(e.at, "Recorded", e.by, e)),
      ...(ng.removed || []).flatMap(e => [nego(e.at, "Recorded", e.by, e), nego(e.removed_at, "Removed", e.removed_by, e)])];
    const old = mine.map(x => ({ at: x.at, kind: "status", action: "Changed", by: "", field: "", from: "", to: x.text, how: "This browser only" }));
    const all = [...old, ...changes, ...steps].sort((a, b) => String(b.at).localeCompare(String(a.at)));
    const SHOW = [["all", "All"], ["inputs", "Inputs"], ["status", "Status"], ["nego", "Negotiation"]];
    const show = SHOW.some(([v]) => v === d.logShow) ? d.logShow : "all";
    const inShow = x => show === "all" || (show === "inputs" ? ["inputs", "cost", "check"].includes(x.kind) : x.kind === show);
    const rows = all.filter(inShow);
    tabActs = h("div", { class: "d-acts lg-acts" }, h("div", { class: "lg-seg", role: "group", "aria-label": "Show log for" }, SHOW.map(([v, l]) =>
      h("button", { type: "button", "aria-pressed": String(show === v), onclick: () => { d.logShow = v; render(); } }, l))));
    const cell = (cls, v, blank) => h("td", { class: cls, title: v || null }, v ? v : blank ? h("span", { class: "lg-blank" }, blank) : "");
    content = [tabActs, !kept && !all.length ? h("div", { class: "empty" }, "Loading\u2026")
      : !rows.length ? h("div", { class: "empty" }, show === "all" ? "Nothing recorded yet." : "Nothing of this kind recorded yet.")
      : h("div", { class: "lg-wrap" }, h("table", { class: "lg" }, h("thead", {}, h("tr", {}, ["When", "Action", "Changed by", "Field", "From", "To", "Where"].map(t => h("th", {}, t)))),
        h("tbody", {}, rows.map(x => h("tr", { class: "lg-" + x.kind }, cell("lg-when", whenOf(x.at)), cell("lg-act", x.action), cell("lg-by", x.by, "Not signed in"),
          cell("lg-field", x.field), cell("lg-from", x.from, x.action === "Changed" && x.field ? "(blank)" : ""), cell("lg-to", x.to), cell("lg-how", x.how))))))];
  }
  // the tabs and the tab's buttons on one row (GP, 17 Dec 2026, "Right cost is the model for space")
  if (tabActs) content = content.filter(x => x !== tabActs);
  fill(main, crumbs, head, h("div", { class: "dtabrow" }, tabs, tabActs), content);
  renderSelbar();
}
function costingTab(r, when) {
  // a print method's charge per metre is its own line, "Printing (Rotary)", not lost in the upcharges (the cold review of 9aa559a)
  const pl = r.print_line && r.print_line.amount ? r.print_line : null, up = "Upcharges and quantity terms";
  const b = pl && up in r.buckets ? Object.assign({}, r.buckets, { [up]: (r.buckets[up] || 0) - pl.amount, [pl.label]: pl.amount }) : r.buckets;
  const top = Math.max(...Object.values(b).map(v => Math.abs(v || 0)), 1);
  return h("div", { class: "buckets" }, Object.entries(b).map(([name, v]) => h("div", { class: "bk" }, h("span", {}, name), h("div", {}, h("div", { class: "b", style: { width: Math.abs(v || 0) / top * 100 + "%" } })), h("span", { style: "text-align:right" }, n2(v)), h("span", { style: "text-align:right;color:var(--text2)" }, r.should ? (100 * (v || 0) / r.should).toFixed(1).replace("-", "\u2212") + "%" : ""))),
    h("div", { class: "bk tot" }, h("span", {}, "Should-cost"), h("span"), h("span", { style: "text-align:right" }, n2(r.should)), h("span", { style: "text-align:right" }, "100%")),
    // freight (GP, 1 Dec 2026): a price paid includes it (and excludes GST), so it is set against should-cost plus freight
    r.freight_line && when !== "today" ? h("div", { class: "bk freight" }, h("span", { title: r.freight_line.text }, r.freight_line.text), h("span"), h("span", { style: "text-align:right" }, "+" + n2(r.freight_line.amount)), h("span")) : null,
    r.freight_line && when !== "today" ? h("div", { class: "bk tot" }, h("span", {}, "Should-cost delivered (with freight)"), h("span"), h("span", { style: "text-align:right" }, n2(r.should + r.freight_line.amount)), h("span")) : null,
    r.price ? h("div", { class: "bk" }, h("span", {}, r.source === "Purchase orders" ? "Price paid" : "Mill's quote"), h("span"), h("span", { style: "text-align:right" }, n2(r.price)), h("span", { style: "text-align:right" }, pc(r.gap_pct))) : null,
    h("p", { class: "d-note" }, when === "today" ? "Rs per metre, on today's rates." : r.rates && r.rates.dated ? "Rs per metre, with the yarn on the dated rates of the order month (below) and every other rate today's. New cost works on today's rates." : "Rs per metre, as first costed for this purchase order (worked out again from the purchase lines where letters of intent (ZLOI) or later purchases change its metres), on today's rates. The Negotiation tab and New cost give the same should-cost."),
    when !== "today" && r.rates ? h("p", { class: "rates-note d-note" }, "Rates: " + plainRatesWords(r.rates.note)) : null,         // stage 5: which month's rates
    fpButton("Open in New cost", () => openCostPopup(r), { primary: true }),
    costLines(r));
}
// part P2 (gap study rows 7 and 12): every cost line under the groups, how it is worked out and its share of the price, then
// the price a kilo, the weight beside the spec sheet's and the yarn a metre (GET /api/costs/lines, costed as the should-cost was)
const linesKept = {};
function costLines(r) {
  const k = keyOf(r), box = h("section", { class: "clines", "aria-label": "Cost lines" }, h("h3", {}, "Cost lines"), h("p", { class: "clsub" }, "Working out the cost lines…"));
  const show = d => {
    if (!d || d.error) return fill(box, h("h3", {}, "Cost lines"), h("p", { class: "clsub" }, "The cost lines could not be read" + (d && d.error ? ": " + d.error : "") + "."));
    if (!d.lines) return fill(box, h("h3", {}, "Cost lines"), h("p", { class: "clsub" }, "No cost lines: " + (d.why || "not costed") + "."));
    const how = t => (RP.kit && RP.kit.plainBasis ? RP.kit.plainBasis(t) : t).replace(/ x /g, " × ");
    const share = v => v === null || v === undefined ? "" : v.toFixed(1).replace("-", "−") + "%";
    const g = d.gsm_check, yarn = `${(d.warp_kg * 1000).toFixed(1)} g warp + ${(d.weft_kg * 1000).toFixed(1)} g weft = ${(d.yarn_kg * 1000).toFixed(1)} g a metre`;
    fill(box, h("h3", {}, "Cost lines", RP.kit.infoBtn(["How each part of the should-cost is worked out: Rs a metre and its share of the should-cost (before freight). Lines at Rs 0.00 are left out."], "About the cost lines")),
      d.note ? h("p", { class: "p2note" }, d.note) : null,
      d.lines.filter(b => b.lines.length || Math.abs(b.amount) >= 0.005).map(b => h("div", { class: "clg" },
        h("div", { class: "clh" }, h("span", {}, b.name), h("span", { class: "a" }, n2(b.amount)), h("span", { class: "s" }, share(b.share))),
        b.lines.map(x => h("div", { class: "cl" + (x.placeholder ? " ph" : "") }, h("span", { class: "nm" }, x.name, x.placeholder ? h("span", { class: "p2tag warn" }, "Placeholder rate") : null),
          h("span", { class: "a" }, n2(x.amount)), h("span", { class: "s" }, share(x.share)), h("span", { class: "how" }, how(x.basis)))))),
      h("div", { class: "clh tot" }, h("span", {}, "Should-cost"), h("span", { class: "a" }, n2(d.total)), h("span", { class: "s" }, "100%")),
      h("dl", { class: "clfacts" },
        h("dt", {}, "Should-cost a kilo"), h("dd", {}, "Rs " + n2(d.per_kg)),
        h("dt", {}, "Weight (worked out)"), h("dd", {}, `${Number(d.gsm).toFixed(0)} g/m², ${Number(d.finished_g_per_m).toFixed(0)} g a metre`),
        g ? [h("dt", {}, g.source === "plm" ? "Weight in the Fab library" : "GSM on the spec sheet"), h("dd", { class: g.warn ? "gsmwarn" : null }, `${Number(g.spec).toFixed(0)} g/m²: worked out ${pc(g.gap_pct)} against it`)] : null,
        h("dt", {}, "Yarn a metre"), h("dd", {}, yarn)),
      g && g.warn ? h("p", { class: "p2note gsmnote", role: "note" }, g.words) : null,
      h("p", { class: "clsub" }, plainRatesWords(d.rates)));
  };
  const memo = linesKept[k];
  if (memo && memo.should === r.should) show(memo.d);
  else fetch("/api/costs/lines?key=" + encodeURIComponent(k)).then(async x => { const d = await x.json().catch(() => null); return x.ok ? d : { error: (d && d.detail) || x.statusText }; })
    .then(d => { if (!d.error) linesKept[k] = { should: r.should, d }; show(d); }).catch(e => show({ error: e.message }));
  return box;
}
// part P2 (gap study row 8): every mill's latest quote for this code and its Items group, side by side, on the same terms as
// the should-cost; the lowest only among those the tool is sure of (GET /api/costs/quotes)
function quotesCard(r) {
  const box = h("section", { class: "brief qside", "aria-label": "Every mill's quote" }, h("h3", {}, "Every mill's quote"), h("p", { class: "clsub" }, "Working it out…"));
  fetch("/api/costs/quotes?key=" + encodeURIComponent(keyOf(r))).then(async x => { const d = await x.json().catch(() => null); if (!x.ok) throw new Error((d && d.detail) || x.statusText); return d; }).then(d => {
    const qs = d.quotes || [];
    if (!qs.length || (qs.length === 1 && qs[0].this)) return fill(box, h("h3", {}, "Every mill's quote"), h("p", { class: "clsub" }, "No other mill has quoted this fabric or its Upload group yet. Quotes come in from Right cost > Quote uploads or New cost's Add to list."));
    const gapTxt = q => q.gap === null || q.gap === undefined ? "" : `Rs ${n2(Math.abs(q.gap))} ${q.gap >= 0 ? "above" : "below"} (${pc(q.gap_pct)})`;
    // part P1 (4 Dec 2026): the quotes that count first, the ones set aside (unsure, stale) apart under their own heading; the
    // server's summary says how many of each; "Lowest" only among two or more that count, never on a higher price
    const card = q => h("article", { class: "qcard" + (q.lowest ? " low" : "") + (q.this ? " this" : "") + (q.sure ? "" : " unsure") },
        h("div", { class: "qtop" }, h("b", {}, q.mill), q.lowest ? h("span", { class: "p2tag ok", title: q.lowest_words || null }, q.lowest_label || "Lowest") : null, q.this ? h("span", { class: "p2tag" }, "This quote") : null, !q.sure && !q.not_reliable ? h("span", { class: "p2tag warn" }, "Tool unsure") : q.stale ? h("span", { class: "p2tag warn" }, "Stale") : null),
        h("div", { class: "qcode" }, `${q.code}${q.same_code ? "" : " (same Upload group)"}${q.added ? " · added " + dayOf(q.added) : ""}`),
        h("dl", { class: "qfig" },
          h("dt", {}, q.price_label || "Quote, delivered, without GST"), h("dd", { class: "big" }, q.price === null || q.price === undefined ? "No price" : "Rs " + n2(q.price)),
          q.written_words ? [h("dt", {}, "As the mill wrote it"), h("dd", {}, q.written_words)] : null,
          q.not_reliable ? [h("dt", {}, "Should-cost"), h("dd", {}, "None: " + q.not_reliable)] : [
            h("dt", {}, q.freight ? "Should-cost + freight" : "Should-cost"), h("dd", {}, q.should === null || q.should === undefined ? "Not costed" : "Rs " + n2(q.should_delivered ?? q.should)),
            h("dt", {}, "Against it"), h("dd", { class: q.gap > 0 ? "up" : null }, gapTxt(q) || "—"),
            q.excess !== null && q.excess !== undefined && q.metres ? [h("dt", {}, `On ${n0(q.metres)} m`), h("dd", {}, `Rs ${n0(Math.abs(q.excess))} ${q.excess >= 0 ? "above" : "below"}`)] : null,
            q.above_lowest ? [h("dt", {}, "Above the lowest"), h("dd", {}, "Rs " + n2(q.above_lowest) + " a metre")] : null,
            q.not_compared ? h("dd", { class: "qwhy" }, q.not_compared) : null],
          h("dt", {}, "Verdict"), h("dd", {}, q.band || "")),
        q.lowest_words ? h("p", { class: "qwhy" }, q.lowest_words + ".") : null,
        q.this ? null : fpButton("Open this quote", () => { const row = rowByKey(q.key); if (row) openDetail(row); else { location.hash = "#item/" + encodeURIComponent(q.key); } }));
    const counted = qs.filter(q => q.counts || q.this), apart = qs.filter(q => !q.counts && !q.this);
    fill(box, h("h3", {}, "Every mill's quote", d.how ? RP.kit.infoBtn([d.how], "How the quotes are set side by side") : null),
      d.summary ? h("p", { class: "clsub qsummary" }, d.summary) : null,
      h("div", { class: "qgrid" }, counted.map(card)),
      apart.length ? [h("h4", { class: "qapart" }, `Set aside, not counted: ${apart.length} ${apart.length === 1 ? "quote" : "quotes"} from ${d.set_aside_mills} ${d.set_aside_mills === 1 ? "mill" : "mills"}`),
        h("div", { class: "qgrid qgrid-apart" }, apart.map(card))] : null);
  }).catch(e => fill(box, h("h3", {}, "Every mill's quote"), h("p", { class: "clsub" }, "Could not be read: " + e.message)));
  return box;
}
// part F2: a Calculator row's cost lines are the brain's (as its should-cost); Right cost's list leaves them out (6,000 quotes
// draw as quickly as before), so the Costing tab asks for the one row, which has them
async function fullRowCosting(r, box) {
  try {
    const d = await (await fetch("/api/costs?key=" + encodeURIComponent(keyOf(r)))).json();
    const full = d && d.rows && d.rows[0];
    if (full && full.buckets) { r.buckets = full.buckets; fill(box, costingTab(Object.assign({}, r, full))); return; }
  } catch (e) { /* costed again below */ }
  liveCosting(r, box);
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
  if (r.band === "Not reliable (data conflict)") { box.textContent = (r.worked_out_again || "Not reliable (data conflict)") + ". No should-cost or brief until the Fab library is corrected."; return; }
  if (r.problems && r.problems.length) { box.textContent = "Not costed yet: " + r.problems.join("; ") + ". Open it in New cost to finish it."; return; }
  // the price the brief judges: the agreed price or the mill's latest in the tracker, else the price on the row
  const ng = negoOf(keyOf(r)), s_ = ng && ng.summary, tracked = s_ ? (s_.status === "Agreed" ? s_.agreed : s_.latest) : null, price = tracked ?? r.price;
  if (!r.choices || !price) { box.textContent = "No price on this row and no mill price in the tracker yet, so there is nothing to judge."; return; }
  const what = tracked === null ? "the price" : s_.status === "Agreed" ? "the agreed price" : "the mill's latest price";
  try {
    // part P1 (4 Dec 2026): the brief on the one basis of this fabric, should-cost + freight, worked out on the server
    // (GET /api/costs/brief): for a quote at its own price the very brief its counter ladder and meeting sheet use; a purchase
    // order on the yarn rates of its order month (stage 5), a quote on today's
    const x = await (await fetch("/api/costs/brief?key=" + encodeURIComponent(keyOf(r)) + (tracked !== null ? "&price=" + encodeURIComponent(price) : ""))).json();
    const ro = x.rates_of || {}, ratesWords = ro.month ? (ro.dated ? `On the yarn rates of ${ro.label} (the order month) and today's other rates` : `On today's rates (there is no dated yarn rate for the order month, ${ro.label})`) : "On today's rates";
    const b = x.brief; if (!b) { box.textContent = "No brief: " + (x.why || x.detail || "the price is not usable") + "."; return; }
    briefShould[keyOf(r)] = b.should;
    const basisWords = x.basis_label === "should-cost + freight" ? `the should-cost + freight (Rs ${n2(x.should)} + Rs ${n2(x.freight)} freight) is Rs ${n2(b.should)}` : `the should-cost is Rs ${n2(b.should)}`;
    const label = { push: ["Push", "#E5484D"], fair: ["Fair", "#2E9E5B"], below: ["Below", "#3D8BFD"], ask: ["Ask for the break-up", "#B98900"] }[b.stance];
    const done = s_ && s_.status === "Agreed";
    fill(box, h("div", {}, h("span", { class: "st", style: { background: label[1] + "22", color: label[1] } }, b.implausible ? "Check the quote first" : done ? { push: "Agreed above the range against should-cost", fair: "Agreed in the range against should-cost", below: "Agreed below the range against should-cost", ask: "Agreed; the tool is unsure of this fabric" }[b.stance] : label[0]),
        ` ${ratesWords} ${basisWords}; ${what} is Rs ${n2(b.quote)}, Rs ${n2(Math.abs(b.gap))} ${b.gap >= 0 ? "above" : "below"}.`,
        tracked !== null && r.price && Math.abs(tracked - r.price) >= 0.005 ? ` (The ${r.source === "Purchase orders" ? "purchase order" : "fabric list"} has Rs ${n2(r.price)}; this brief follows the tracker below.)` : ""),
      h("ul", {}, h("li", {}, `Range against ${x.basis_label || "should-cost"} for this fabric: Rs ${n2(b.lower)} to Rs ${n2(b.settle_up_to)} (${b.band.why}).`), b.stance === "push" && !done ? h("li", {}, s_ && s_.counter !== null ? `You have countered at Rs ${n2(s_.counter)}` + (s_.counter <= b.settle_up_to ? `: do not open above it. Aim for Rs ${n2(s_.counter)} to Rs ${n2(b.settle_up_to)}, the top of the range against should-cost.` : `, which is above the top of the range against should-cost (Rs ${n2(b.settle_up_to)}).`) : `Open at Rs ${n2(b.open_at)}; aim for Rs ${n2(b.settle_up_to)}.`) : null,
        b.weak.length ? h("li", {}, "Why no target: " + b.weak.join("; ") + ".") : null, (b.caveats || []).map(c => h("li", {}, c)),
        x.above_should_rs !== null && x.above_should_rs !== undefined ? h("li", {}, `On ${n0(x.metres)} m that is Rs ${n0(Math.abs(x.above_should_rs))} ${x.above_should_rs >= 0 ? "above" : "below"} ${x.basis_label || "should-cost"}` + (x.above_range_rs > 0 ? `; Rs ${n0(x.above_range_rs)} of it above the top of the range.` : ".")) : null),
      h("div", { class: "d-acts" }, fpButton(tracked !== null && r.price && Math.abs(tracked - r.price) >= 0.005 ? "Open in New cost (on the row's own price)" : "Full brief in New cost", () => openCostPopup(r), { primary: true, cls: "brief-open" }),
        r.supplier && !done && can("do:draft") ? fpButton("Draft a message to the mill", () => draftDialog({ type: "fabric", key: keyOf(r) }, r.supplier, r.mill)) : null));
  } catch (e) { box.textContent = "Could not work it out: " + e.message; }
}

// ------------------------------------------------------------------ negotiation tracker
/* Each step with the mill, in order: its quote, our counter, a revised quote, the agreed price. What was
   won is the first quote less the agreed price, times the metres. Kept on the server for everyone. */
const briefShould = {}, drafts = {};
const today = () => RP.kit.todayIso();          // India's today
// "3 Sep 2026": the month written the same way everywhere (the browser's en-IN writes "Sept"; the server writes "Sep")
// "30 Nov 2026 at 06:13", as the app writes a time: the server's times as they are kept (its own clock), a browser's (UTC, "Z") in local time
const whenOf = iso => RP.kit.when(iso || "");          // "09 Dec 26 9:05 PM", India time (FE-Kit)
const dayTime = whenOf;          // package D's name for it
const dayOf = iso => iso ? RP.kit.day(iso) : "";          // "09 Dec 26", India time (FE-Kit)
function negoWords(rec, should, label) {
  const basis = label || "should-cost";          // part P1: the one basis of the fabric, said (should-cost + freight)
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
  if (ref !== null && should) { const g = ref - should, w = s_.status === "Agreed" ? "the agreed price is" : "the mill's price is"; out.push(Math.abs(g) < 0.005 ? `${w} today's ${basis} of Rs ${n2(should)}` : `${w} Rs ${n2(Math.abs(g))} a metre ${g > 0 ? "above" : "below"} today's ${basis} of Rs ${n2(should)}`); }
  return [head, out];
}
function trackerCard(r) {
  const k = keyOf(r), rec = negoOf(k), s_ = rec && rec.summary, should = briefShould[k] || r.should_delivered || r.should;
  const box = h("div", { class: "brief tracker" });
  const steps = rec ? rec.events : [];           // in the server's order: by date, the agreed price last on its day
  const lastKind = steps.length ? steps[steps.length - 1].kind : null, dr = drafts[k] || {};
  const kind = fpSelect(state.negoKinds.map(x => [x, x]), dr.kind || (!lastKind ? "Mill's quote" : lastKind === "Our counter" || lastKind === "Agreed" ? "Mill's revised quote" : "Our counter"), { aria: "What happened" });
  const minDay = (() => { const d = new Date(today() + "T00:00:00Z"); d.setUTCDate(d.getUTCDate() - 730); return d.toISOString().slice(0, 10); })();
  const price = h("input", { type: "number", step: "0.01", min: "0", inputmode: "decimal", placeholder: "Rs per metre", "aria-label": "Price, Rs per metre", value: dr.price ?? (!rec && r.price ? r.price : "") });
  const date = RP.kit.dateBox({ value: dr.date || today(), max: today(), min: minDay, label: "Date (dd/mm/yyyy)" });          // dd/mm/yyyy whatever the browser's language
  const note = fpText({ maxlength: "500", placeholder: "Note (optional): what was said", aria: "Note", value: dr.note || "" });
  const msg = h("p", { class: "formmsg", role: "alert", hidden: true }), say = t => { msg.textContent = t; msg.hidden = !t; };
  const asked = { stamp: null, at: 0 }; let busy = false;
  const btn = fpButton("Record", null, { primary: true, cls: "rec" });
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
  const words = rec ? negoWords(rec, should, briefShould[k] || r.should_delivered ? r.basis_label : null) : null;
  const other = r.duplicate_of ? state.rows.find(x => x.source === r.source && x.code === r.duplicate_of && !x.duplicate_of) : null, otherN = other && negoOf(keyOf(other));
  fill(box, h("h3", {}, "Where it stands with the mill", RP.kit.infoBtn(["Kept on the server: everyone using RightPrice sees the same steps (this page looks for new ones every half minute). Steps run in date order; on one day the agreed price comes last. What was won is the mill's first quote less the agreed price, times the metres; a fabric with a step to check is not counted until it is put right."], "About the steps")),
    !rec && r.duplicate_of ? null : !rec ? h("p", { style: "margin:4px 0 10px;color:var(--text2)" }, "Nothing recorded yet. Record the mill's quote, then each counter and revision, and the agreed price.")
      : h("p", { style: "margin:4px 0 10px" }, h("b", { class: s_.status === "Agreed" && s_.won_per_m < 0 ? "loss" : null }, words[0]), words[1].map(w => " · " + w)),
    rec && s_.warnings.length ? h("ul", { class: "warns" }, s_.warnings.map(w => h("li", {}, w))) : null,
    steps.length ? h("table", { class: "steps" }, h("tbody", {}, steps.map(e => h("tr", {}, h("td", { class: "d" }, dayOf(e.date)), h("td", { class: "k" }, e.kind), h("td", { class: "n" }, "Rs " + n2(e.price)),
      h("td", { class: "note" }, e.note || ""),
      !lineCan(r, "do:record_steps") ? null : h("td", { class: "x" }, h("button", { type: "button", class: "btn rm", "aria-label": `Remove this step: ${e.kind} Rs ${n2(e.price)}`, title: "Remove this step", onclick: async () => { if (!(await confirmBox("Remove this step?", `${e.kind}, Rs ${n2(e.price)}, ${dayOf(e.date)}: taken out of the steps. The Log tab keeps a record of it.`, "Remove", { danger: true }))) return;
        try { const res = await fetch("/api/negotiations/remove", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ key: k, id: e.id }) }); if (!res.ok) throw new Error((await res.json()).detail || res.statusText); toast("Removed (the Log tab keeps a record)"); } catch (err) { toast(err.message, false); }
        await loadNegos(true); loadAlerts(); } }, "Remove")),
      // an admin's Delete forever (GP, 15-16 Dec 2026): the step goes, the Log keeps no record of it; one click
      !RP.kit.mayDeleteForever() ? null : h("td", { class: "x" }, h("button", { type: "button", class: "btn rm del-forever", "data-del": "step", "aria-label": `Delete this step forever: ${e.kind} Rs ${n2(e.price)}`, title: "Delete this step forever", onclick: async () => {
        try { await RP.kit.deleteForever("step", [{ key: k, id: e.id }]); } catch (err) { toast(err.message, false); }
        await loadNegos(true); loadAlerts(); } }, "Delete forever")))))) : null,
    r.duplicate_of && !rec ? h("p", { style: "margin:4px 0 0" }, `This row repeats the order of ${r.duplicate_of}, so its negotiation is kept there and the order is counted once. `,
        otherN ? h("b", {}, `On ${r.duplicate_of}: ${val(other, "nego")}. `) : `Nothing is recorded on ${r.duplicate_of} yet. `, other ? h("button", { type: "button", class: "code", onclick: () => { openDetail(other); state.detail.tab = "negotiation"; tabMemo(keyOf(other), "negotiation"); } }, `Open ${r.duplicate_of}`) : null)
      : !lineCan(r, "do:record_steps") ? h("p", { style: "margin:4px 0 0;color:var(--text2)" }, r.shared_by ? `Shared with you by ${r.shared_by} to look at: only its owner or an Admin records its steps.` : `Your role (${RPA.me.role}) may look at the steps but not record them.`)
      : s_ && s_.status === "Agreed" && !(state.detail && state.detail.further) && !drafts[k] ? h("div", {}, fpButton("The price was reopened: record a further step", () => { state.detail.further = true; render(); }))
      : [h("div", { class: "stepform" }, kind, price, date, note, btn), msg],
    r.duplicate_of && rec ? h("p", { style: "margin:8px 0 0;font-size:12px" }, `This row repeats the order of ${r.duplicate_of}: it is not counted in what was won. Keep the steps on ${r.duplicate_of}.`) : null);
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


// The parts of a fabric's Negotiation tab drawn with the Calculator's switch (moved here on 7 Dec 2026, as they were, from
// web/pages/rightcost-calc.js and rightcost-nego.js): the mill's own cost break-up, the counter ladder and the quote history.
// ------------------------------------------------------------------ a fabric's page: the mill's own cost break-up (iFactory v2)
/* On a Right cost fabric's Negotiation tab: the should-cost's lines beside the mill's own Rs a metre, typed line by line; the
   gap per line (red where the mill is higher, green where lower); the totals over the lines given only; saved with the
   mill's quote, with who and when (rules/whatif.py breakup_*). */
const CALC_BU = {};
function calcBreakup(r) {
  if (!calcShown() || r.source !== "Fabric list" || !r.choices || r.band === NOT_RELIABLE_BAND) return null;
  const k = keyOf(r), box = h("section", { class: "brief calc-bu" }, h("h3", {}, "Mill's own cost break-up"), h("p", { class: "muted" }, "Loading…"));
  const draw = v => {
    const typed = CALC_BU[k] || (CALC_BU[k] = {});
    const last = v.saved[0] ? v.saved[0].lines : {};
    const val = name => name in typed ? typed[name] : (last[name] ?? "");
    const gapCell = l => { const m = val(l.name); if (m === "" || isNaN(Number(m))) return h("span", { class: "muted" }, "–"); const g = Number(m) - l.should; return h("span", { class: g > 0.004 ? "calc-up" : g < -0.004 ? "calc-down" : "" }, calcSign(g)); };
    const given = v.lines.filter(l => val(l.name) !== "" && !isNaN(Number(val(l.name))));
    const tm = given.reduce((a, l) => a + Number(val(l.name)), 0), ts = given.reduce((a, l) => a + l.should, 0);
    const inputs = v.lines.map(l => { const inp = h("input", { type: "number", step: "0.01", inputmode: "decimal", value: val(l.name), "aria-label": `${l.name}: the mill's Rs a metre`, disabled: !lineCan(r, "do:record_steps") || null });
      inp.addEventListener("change", () => { typed[l.name] = inp.value; fill(box, ...draw(v)); }); return inp; });
    const save = lineCan(r, "do:record_steps") ? fpButton(`Save with ${v.mill || "the mill"}'s quote`, async () => {
      try { const lines = Object.fromEntries(given.map(l => [l.name, Number(val(l.name))]));
        const nv = await calcJSON("/api/calculator/breakup", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ key: k, lines }) });
        delete CALC_BU[k]; fill(box, ...draw(nv)); toast("Break-up saved with " + (v.mill || "the mill") + "'s quote"); } catch (e) { toast(e.message, false); } }, { primary: true, cls: "bu-save", disabled: !given.length }) : null;
    const rows = v.lines.map((l, i) => phone()
      ? h("div", { class: "calc-burow" }, h("div", {}, h("b", {}, l.name), h("small", { class: "muted" }, ` ${l.group} · should-cost Rs ${n2(l.should)}`)), h("div", { class: "calc-row" }, inputs[i], gapCell(l)))
      : h("tr", {}, h("td", {}, l.name, h("small", { class: "muted" }, ` ${l.group}`)), h("td", { class: "n" }, n2(l.should)), h("td", { class: "n" }, inputs[i]), h("td", { class: "n" }, gapCell(l))));
    const tot = given.length ? `Lines given (${given.length} of ${v.lines.length}): the mill Rs ${n2(tm)} against should-cost Rs ${n2(ts)}, ${calcSign(tm - ts)} a metre` : "Type the mill's Rs a metre on the lines it gave: the totals cover those lines only.";
    return [h("h3", {}, "Mill's own cost break-up"),
      h("p", { class: "muted" }, `${v.mill || "The mill"}'s quote` + (v.quote != null ? ` Rs ${n2(v.quote)} a metre` : "") + ": its cost lines as the mill gives them, against the should-cost's (Rs a metre)."),
      phone() ? h("div", { class: "calc-bulist" }, rows) : h("div", { class: "calc-tablebox" }, h("table", { class: "grid rc calc-butable" }, h("thead", {}, h("tr", {}, ["Cost line", "Should-cost Rs/m", "Mill Rs/m", "Gap Rs/m"].map((c, i) => h("th", { class: i ? "n" : null }, c)))), h("tbody", {}, rows))),
      h("p", { class: "calc-butot" + (given.length && tm - ts > 0.004 ? " red" : "") }, tot), save,
      v.saved.length ? h("p", { class: "muted" }, `Saved ${v.saved.length} ${v.saved.length === 1 ? "time" : "times"}; last by ${v.saved[0].by_whom || "someone"} on ${calcDay(v.saved[0].at)}.`) : null];
  };
  calcJSON("/api/calculator/breakup?key=" + encodeURIComponent(k)).then(v => fill(box, ...draw(v))).catch(e => fill(box, h("h3", {}, "Mill's own cost break-up"), h("p", { class: "muted" }, e.message)));
  return box;
}
const NOT_RELIABLE_BAND = "Not reliable (data conflict)";

// ---------------------------------------------------------------- the ladder, as words and three figures
function negoLadderFigs(x) {
  const step = (label, v, sub) => h("div", { class: "ng-step" }, h("span", { class: "ng-l" }, label), h("b", {}, `Rs ${n2(v)}`), sub ? h("small", { class: "muted" }, sub) : null);
  return h("div", { class: "ng-ladder" }, step("Opening", x.opening, "the tool's counter"), h("span", { class: "ng-arrow", "aria-hidden": "true" }, "→"),
    step("Aim", x.aim, x.capped.includes("aim") ? "held at the highest you should pay" : "top of the range"), h("span", { class: "ng-arrow", "aria-hidden": "true" }, "→"),
    step("Highest you should pay", x.walk_away, x.walk_from.kind === "other mill" ? (x.walk_from.over_range ? `top of the range: ${x.walk_from.mill}'s quote is itself above its range` : `${x.walk_from.mill}'s ${x.walk_from.same === "code" ? "quote" : "quote, same group"}`) : "no other quote the tool is sure of: top of the range"));
}
// Stage 4, plain words (GP, 16 Dec 2026): the counter ladder reads "Counter offers, step by step" and its walk-away "Highest you
// should pay"; the server's words (rules/walkaway.py, which the assistant reads too) are shown with the same word
const LADDER_TITLE = "Counter offers, step by step";
const plainWalk = s => String(s || "").replace(/\bwalk-away\b/g, "highest you should pay").replace(/\bWalk-away\b/g, "Highest you should pay")
  .replace(/\bwalk away above\b/g, "pay no more than").replace(/\bItems group\b/g, "Upload group");
function negoLadderCard(r) {
  if (r.source !== "Fabric list") return null;
  return negoWhenShown(() => negoLadder(r));
}
function negoLadder(r) {
  const box = h("section", { class: "brief ng-card" }, h("h3", {}, LADDER_TITLE), h("p", { class: "muted" }, "Loading…"));
  calcJSON("/api/walkaway?key=" + encodeURIComponent(keyOf(r))).then(v => {
    const x = v.rows[0];
    fill(box, h("h3", {}, LADDER_TITLE), x.none ? h("p", { class: "muted" }, `No counter offers: ${x.none}.`) : [negoRival(x), negoLadderFigs(x), h("p", { class: "ng-words" }, plainWalk(negoWordsAfterRival(x))), negoApart(x),
      h("p", { class: "muted" }, `Rs a metre, delivered, before GST, as the quote; against ${x.basis_label || "should-cost + freight"} Rs ${n2(x.should_delivered)}. ` + (x.sure ? "" : "The tool is unsure of this fabric's verdict: its rupees are kept apart from the sure ones."))]);
  }).catch(e => fill(box, h("h3", {}, LADDER_TITLE), h("p", { class: "muted" }, e.message)));
  return box;
}

// ---------------------------------------------------------------- a fabric's quote history
function negoHistoryCard(r) {
  if (r.source !== "Fabric list" || !r.code || r.code === "(no code)") return null;
  return negoWhenShown(() => negoHistory(r));
}
function negoHistory(r) {
  const box = h("section", { class: "brief ng-card" }, h("h3", {}, "Quote history"), h("p", { class: "muted" }, "Loading…"));
  calcJSON("/api/quotes/history?code=" + encodeURIComponent(r.code)).then(v => {
    const flag = x => x.requote ? h("span", { class: "tag warn", title: x.reasons.map(y => y.words).join(" ") }, "Re-quote") : x.latest ? h("span", { class: "tag" }, "Latest") : !x.in_right_cost ? h("span", { class: "muted" }, "cleared") : null;
    const why = x => [x.requote ? h("div", { class: "calc-why" }, x.reasons.map(y => y.words).join(" ")) : null, (x.notes || []).length ? h("div", { class: "muted" }, x.notes.map(y => y.words).join(" ")) : null];
    const fig = (x, k) => x[k] === null || x[k] === undefined ? "" : n2(x[k]);
    // part F3-B: the quotes in RP.grid held in the browser (this answer): sort, Columns…, Export as shown, a phone's rows
    const list = RP.grid({ id: "quote-history", label: "Quote history", unit: ["quote", "quotes"], local: { rows: () => v.rows },
      export: { url: "/api/lists/rightcost/download", method: "POST", name: `Quote history ${v.code}` },
      classes: { table: "rc ng-htable", cards: "ng-hist" },
      filters: [{ id: "mill", label: "Mill", options: g => [...new Set(g.all.map(x => x.mill))].sort().map(x => [x, x]) }],
      columns: [
        { id: "mill", head: "Mill", pin: true },
        { id: "quoted_on", head: "Quoted on", cell: x => x.quoted_on ? RP.kit.day(x.quoted_on) : "" },
        { id: "price", head: "Quote Rs/m", num: true, cell: x => fig(x, "price") },
        { id: "should_delivered", head: "Should-cost + freight Rs/m", num: true, cell: x => fig(x, "should_delivered") },
        { id: "gap", head: "Gap Rs/m", num: true, cell: x => fig(x, "gap") },
        { id: "metres", head: "Metres", num: true, value: x => x.metres || null, cell: x => x.metres ? n0(x.metres) : "" },
        { id: "upload", head: "Upload", cell: x => h("span", { class: "muted" }, plainUpload(x.upload || "")) },
        { id: "flag", head: "Flag", value: x => x.requote ? "Re-quote" : x.latest ? "Latest" : !x.in_right_cost ? "cleared" : null, cell: x => [flag(x), why(x)] }],
      rowClass: x => x.key === keyOf(r) ? "on" : null,
      card: x => h("div", { class: "ng-hrow" + (x.key === keyOf(r) ? " on" : "") },
        h("div", {}, h("b", {}, x.mill), " · ", x.quoted_on ? RP.kit.day(x.quoted_on) : "no date", " ", flag(x)),
        h("div", {}, `Rs ${n2(x.price)}` + (x.should_delivered !== null ? ` · should-cost + freight Rs ${n2(x.should_delivered)} · gap Rs ${n2(x.gap)}` : "") + (x.metres ? ` · ${n0(x.metres)} m` : "")), why(x)) }).node();
    fill(box, h("h3", {}, "Quote history", RP.kit.infoBtn([`A quote cleared from Right cost stays here with its figures then. A mill's latest quote is flagged Re-quote when it is older than ${v.days} days, or the yarn rates or an index it rests on moved beyond ±${v.band_pct}% since.`], "About the quote history")),
      h("p", { class: "muted" }, `Every quote of ${v.code} from ${v.mills} ${v.mills === 1 ? "mill" : "mills"}, the newest first.`), list);
  }).catch(e => fill(box, h("h3", {}, "Quote history"), h("p", { class: "muted" }, e.message)));
  return box;
}

// ---------------------------------------------------------------- Check the inputs (GP, 16 Dec 2026, Stage 2)
/* "When the mill's quote is more than 10% off, the input is surely not correct: I edit it, save, review and close it then and
   there." A Right cost line's page: the inputs that move the cost most, the mill sheet's own figure beside ours where the
   line came from one (GET /api/check-inputs/line), the should-cost worked out again at once (POST /api/cost: the line's
   choices with the change), Save on this same line (POST /api/list/add with _id: its Log names each change) and Close with a
   reason (POST /api/check-inputs/close). Its owner and Admin may change it; anyone else sees it read only. */
const CHECK_INPUTS = [["EPI", "num"], ["PPI", "num"], ["Finished width (in)", "num"], ["Reed space (in)", "num"],
  ["Warp yarn", "Yarn"], ["Weft yarn", "Yarn"], ["Weave", "Weave"], ["Route", "Route", "Process"], ["Finish", "Finish"], ["Quoted price (Rs/m)", "num"]];
const CHECK_STANCE = { push: "Push", fair: "Fair", below: "Below", ask: "Ask break-up", error: "Not costed" };
function openCheck(r) {
  state.checkOpen = keyOf(r);
  if (state.detail && state.detail.key === keyOf(r)) { state.detail.tab = "item"; tabMemo(keyOf(r), "item"); render(); }
  else { tabMemo(keyOf(r), "item"); openDetail(r); }
}
// the panel's own state, one line at a time: the changes typed, the line's server facts, the last recost
function checkState(r) {
  const k = keyOf(r);
  if (!state.check || state.check.key !== k) state.check = { key: k, changes: {}, line: null, res: null, err: null, n: 0, asked: false };
  const c = state.check;
  if (!c.asked) { c.asked = true;
    fetch("/api/check-inputs/line?key=" + encodeURIComponent(k)).then(x => x.ok ? x.json() : x.json().then(d => { throw new Error(d.detail || x.statusText); }))
      .then(d => { c.line = d; if (state.check === c && state.checkOpen === k) render(); }).catch(e => { c.line = { may_change: false, mill: {}, closed: null, failed: e.message }; if (state.checkOpen === k) render(); }); }
  return c;
}
// what the panel costs: the line's choices with the changes typed (a box emptied leaves the choice out)
function checkSel(r, c) {
  const sel = Object.assign({}, r.choices || {}, c.changes);
  for (const [key, v] of Object.entries(sel)) if (v === "" || v === null || v === undefined) delete sel[key];
  return sel;
}
// the Ne a side is costed on, as the costing reads the yarn (its step "/ warp Ne")
function checkNe(res, side) {
  const st = res && res.yarn_steps && (res.yarn_steps[side] || []).find(x => x.step === "c");
  const ne = st ? Number(String(st.calc).split(" / ")[1]) : NaN;
  return isFinite(ne) && ne > 0 ? ne : null;
}
// the new figures, on the line's own basis (should-cost, or should-cost + the lane's freight as the list sets the quote against)
function checkAfter(r, c) {
  const res = c.res; if (!res) return null;
  const should = res.total_per_m, fr = r.basis_label === "should-cost + freight" ? (r.freight || 0) : 0, basis = should + fr;
  const typed = c.changes["Quoted price (Rs/m)"], quote = typed !== undefined && typed !== "" ? Number(typed) : r.price;
  const b = res.brief, gap = quote && basis ? quote / basis - 1 : null;
  let band = quote ? "Not costed" : "No price";
  if (b && gap !== null) band = gap < -0.30 ? "Check quote" : b.stance === "ask" ? "Ask break-up" : gap > b.band.hi + 1e-9 ? "Push" : gap < b.band.lo - 1e-9 ? "Below" : "Fair";
  else if (b) band = CHECK_STANCE[b.stance] || band;
  return { should, gap_pct: gap === null ? null : gap * 100, band };
}
function checkPanel(r) {
  const k = keyOf(r), c = checkState(r), info = c.line, meta = RP.state && RP.state.meta;
  if (!meta && !checkPanel.asking) { checkPanel.asking = true; RP.loadMeta().then(() => { checkPanel.asking = false; render(); }, () => { checkPanel.asking = false; }); }
  const ro = !info || !info.may_change, mill = (info && info.mill) || {}, hasMill = Object.keys(mill).length > 0;
  const choice = name => name in c.changes ? c.changes[name] : (r.choices || {})[name] ?? "";
  const result = h("div", { class: "chk-res", "aria-live": "polite" });
  const counts = { "Warp yarn": h("small", { class: "chk-ne" }), "Weft yarn": h("small", { class: "chk-ne" }) };
  const showRes = () => {
    const a = checkAfter(r, c), moved = Object.keys(c.changes).length > 0;
    for (const [name, side] of [["Warp yarn", "warp"], ["Weft yarn", "weft"]]) { const ne = checkNe(c.res, side); fill(counts[name], ne ? `Costed as Ne ${Number(ne.toFixed(2))}` : ""); }
    if (c.err) return fill(result, h("span", { class: "chk-err" }, "Not costed: " + c.err));
    const now = h("span", { class: "chk-fig" }, h("span", { class: "chk-l" }, "Should-cost"), h("b", {}, `Rs ${n2(r.should)}`), bandPill(r.band), r.gap_pct != null ? h("span", { class: "chk-gap" }, pc(r.gap_pct)) : null);
    if (!moved || !a) return fill(result, now, moved && !a ? h("span", { class: "chk-l" }, "Working it out…") : null);
    fill(result, now, h("span", { class: "chk-arrow", "aria-hidden": "true" }, "→"),
      h("span", { class: "chk-fig chk-new" }, h("span", { class: "chk-l" }, "With your change"), h("b", {}, `Rs ${n2(a.should)}`), bandPill(a.band), a.gap_pct != null ? h("span", { class: "chk-gap" }, pc(a.gap_pct)) : null));
  };
  const recost = (wait) => {
    clearTimeout(c.t); const n = ++c.n;
    c.t = setTimeout(async () => {
      try {
        const res = await fetch("/api/cost", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(checkSel(r, c)) });
        const d = await res.json(); if (n !== c.n) return;
        if (!res.ok) { c.err = d.detail || res.statusText; c.res = null; } else { c.err = null; c.res = d; }
      } catch (e) { if (n !== c.n) return; c.err = e.message; c.res = null; }
      if (result.isConnected) { showRes(); saveBtn.disabled = ro || !Object.keys(c.changes).length || !!c.err || null; }
    }, wait);
  };
  const changed = (name, v) => {
    const was = (r.choices || {})[name] ?? "";
    if (String(v) === String(was)) delete c.changes[name]; else c.changes[name] = v;
    recost(350); if (result.isConnected) showRes();
  };
  const control = ([name, kind]) => {
    const id = "chk-" + name.replace(/\W+/g, "-").toLowerCase(), v = choice(name);
    let el;
    if (kind === "num") el = h("input", { type: "text", inputmode: "decimal", id, class: "chk-in", value: v === "" ? "" : String(v), "aria-label": name, disabled: ro || null });
    else {
      const opts = ((meta && meta.lists && meta.lists[kind]) || []).slice();
      if (v !== "" && !opts.includes(v)) opts.unshift(v);
      el = h("select", { id, class: "chk-in", "aria-label": name, disabled: ro || null }, (v === "" ? [""] : []).concat(opts).map(o => h("option", { value: o }, o || "(none)")));
      el.value = v;
    }
    el.addEventListener(kind === "num" ? "input" : "change", () => changed(name, el.value.trim()));
    return el;
  };
  const rows = CHECK_INPUTS.map(x => h("div", { class: "chk-row" + (x[0] in c.changes ? " chk-moved" : "") },
    h("label", { class: "chk-name", for: "chk-" + x[0].replace(/\W+/g, "-").toLowerCase() }, x[2] || x[0]),          // x[2]: the word shown (Stage 4: Route reads Process)
    h("div", { class: "chk-ours" }, control(x), counts[x[0]] || null),
    hasMill ? h("div", { class: "chk-mill" }, mill[x[0]] !== undefined ? [h("span", { class: "chk-l" }, "Mill sheet "), mill[x[0]]] : "") : null));
  const saveBtn = fpButton("Save", () => checkSave(r, c), { primary: true, cls: "chk-save", disabled: ro || !Object.keys(c.changes).length || !!c.err });
  const closed = info && info.closed;
  const reasons = (info && info.reasons) || ["Input corrected", "Mill is high", "Agreed"];
  const reasonSel = h("select", { class: "chk-reason", "aria-label": "Why it is closed", disabled: ro || null }, reasons.map(x => h("option", { value: x }, x)));
  if (c.reason) reasonSel.value = c.reason;
  reasonSel.addEventListener("change", () => { c.reason = reasonSel.value; });
  const acts = ro ? null : h("div", { class: "chk-acts" }, saveBtn,
    Object.keys(c.changes).length ? fpButton("Discard", () => { c.changes = {}; c.res = null; c.err = null; render(); recost(0); }) : null,
    h("span", { class: "chk-sp" }),
    closed ? fpButton("Open again", () => checkClose(r, null)) : [reasonSel, fpButton("Close", () => checkClose(r, reasonSel.value), { cls: "chk-close" })]);
  const line = !info ? "Loading…" : info.failed ? "Could not be read: " + info.failed
    : closed ? `Closed: ${closed.reason}, by ${closed.by || "someone"} on ${whenOf(closed.at)}.`
    : ro ? "Only the line's owner or an Admin may change it." : "Change an input: the should-cost is worked out again at once.";
  const box = h("section", { class: "chk-panel", "aria-label": "Check the inputs" },
    h("div", { class: "chk-head" }, h("h3", {}, "Check the inputs", RP.kit.infoBtn([
      "The inputs that move the cost most. Change one and the should-cost and verdict are worked out again at once, on today's rates.",
      "Save keeps the change on this same line: its Log tab names each change, with who and when.",
      "Close marks the line checked, with why: Input corrected, Mill is high or Agreed. A line whose quote is more than 10% above or below should-cost is marked Check first in the list until it is closed.",
      "Where the line came from a mill's own sheet, the mill's figure is shown beside ours."], "About Check the inputs")),
      ib0("x", "Close the panel", () => { state.checkOpen = null; render(); })),
    h("p", { class: "chk-line" }, line), result, h("div", { class: "chk-grid" + (hasMill ? " chk-has-mill" : "") }, rows), acts);
  showRes();
  if (!c.res && !c.err) recost(0);
  return box;
}
const ib0 = (icon, label, run) => ibIcon(icon, label, run);
async function checkSave(r, c) {
  const body = Object.assign(checkSel(r, c), { _id: r.id, _via: "Check the inputs" });
  try {
    const res = await fetch("/api/list/add", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    const d = await res.json(); if (!res.ok) throw new Error(d.detail || res.statusText);
    toast(d.updated && d.before != null && d.after != null ? `Saved: should-cost Rs ${n2(d.before)} → Rs ${n2(d.after)}` : "Saved");
    c.changes = {}; c.res = null; c.err = null; c.asked = false;
    if (state.itemLog) delete state.itemLog[c.key];
    RP.shell.listChanged();          // the list and this page read the line again: its new figure, without a reload
  } catch (e) { toast("Not saved: " + e.message, false); }
}
async function checkClose(r, reason) {
  const c = state.check;
  try {
    const res = await fetch("/api/check-inputs/close", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ key: keyOf(r), reason }) });
    const d = await res.json(); if (!res.ok) throw new Error(d.detail || res.statusText);
    if (typeof chkTake === "function") chkTake(d);
    if (c && c.line) c.line.closed = (d.closed || {})[keyOf(r)] || null;
    if (state.itemLog) delete state.itemLog[keyOf(r)];
    toast(reason ? `Closed: ${reason}` : "Opened again: to check"); render();
  } catch (e) { toast("Not closed: " + e.message, false); }
}
