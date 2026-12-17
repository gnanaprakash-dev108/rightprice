/* Right cost > Negotiation desk (part F2, GP's decisions of 3 Dec 2026): one row per Items group and mill, kept for good and
   shared, with its step (Sourcing leads, Negotiate, Confirm), its status (Open, Negotiation completed; Agreed by an admin,
   which moves it to Purchases > Plan purchases), remarks, every change with who and when, and a draft mail and WhatsApp in
   GP's voice. Data: /api/desk (rules/desk.py). */
"use strict";
const DESK = { data: null, error: null, asked: 0 };

async function deskLoad() {
  if (!can("page:rightcost")) return;
  const asked = ++DESK.asked;
  try { const d = await calcJSON("/api/desk"); if (asked !== DESK.asked) return; DESK.data = d; DESK.error = null; }
  catch (e) { DESK.error = e.message; }
  if (onRightCost() && state.tab === "desk") render();
}
const jsonBody = b => ({ headers: { "Content-Type": "application/json" }, body: JSON.stringify(b) });
async function deskChange(row, field, value) {
  // part F2 (the security review of 3 Dec 2026): the row's stamp as shown, so a change made by someone since is said, not overwritten
  try { const got = await calcJSON("/api/desk/change", { method: "POST", ...jsonBody({ id: row.id, [field]: value, stamp: row.stamp }) }); if (got && got.row) row.stamp = got.row.stamp; toast(`${row.items_group}, ${row.mill}: ${field === "remarks" ? "remarks saved" : field + " " + value}`); }
  catch (e) { toast(e.message, false); }
  deskLoad();
}
const DESK_STATUS_COLOR = { Open: "#B9BEC7", "Negotiation completed": "#E0A526", Agreed: "#2E8B57" };
const deskAbove = r => (r.codes || []).some(c => c.band === "Push" || c.band === "Ask break-up, above range");
const deskFig = v => v === null || v === undefined ? "" : n2(v);

function deskControls(r) {
  const edit = can("do:record_steps"), agreed = r.status === "Agreed";
  const step = h("select", { "aria-label": `Step, ${r.items_group} ${r.mill}`, disabled: !edit || agreed || null, onchange: e => deskChange(r, "step", e.target.value) },
    DESK.data.steps.map(s => h("option", { value: s, selected: s === r.step || null }, s)));
  const status = agreed ? h("span", { class: "pill" }, h("i", { style: { background: DESK_STATUS_COLOR.Agreed } }), h("span", { class: "pt" }, "Agreed" + (r.agreed_price !== null ? ` at Rs ${n2(r.agreed_price)}` : "")))
    : h("select", { "aria-label": `Status, ${r.items_group} ${r.mill}`, disabled: !edit || null, onchange: e => deskChange(r, "status", e.target.value) },
      ["Open", "Negotiation completed"].map(s => h("option", { value: s, selected: s === r.status || null }, s)));
  const remarks = h("input", { type: "text", value: r.remarks || "", maxlength: "2000", placeholder: edit ? "Add a remark" : "", disabled: !edit || null, "aria-label": `Remarks, ${r.items_group} ${r.mill}` });
  remarks.addEventListener("change", () => deskChange(r, "remarks", remarks.value));
  const acts = h("span", { class: "desk-acts" },
    can("do:draft") ? h("button", { type: "button", class: "btn small", onclick: () => deskDraft(r) }, "Draft") : null,
    h("button", { type: "button", class: "btn small", onclick: () => deskHistory(r) }, `History (${r.changes})`),
    typeof negoMeetingLink === "function" ? negoMeetingLink(r) : null,          // part F2.5: the mill's meeting sheet
    can("do:agree") ? (agreed ? h("button", { type: "button", class: "btn small", onclick: () => deskAgree(r, true) }, "Open again") : h("button", { type: "button", class: "btn small fill", onclick: () => deskAgree(r) }, "Agree")) : null);
  return { step, status, remarks, acts };
}
function deskNotes(r) {
  const out = [];
  if (r.not_reliable.length) out.push(`Not reliable (data conflict), no should-cost shown: ${r.not_reliable.join(", ")}`);
  if ((r.blend_unsure || []).length) out.push(`Blend: fibre rates not confirmed yet, no should-cost shown: ${r.blend_unsure.join(", ")}`);
  if (r.freight_not_set.length) out.push(`Freight not set: the difference includes freight (${r.freight_not_set.join(", ")})`);
  if (r.unsure.length) out.push(`Not sure: ${r.unsure.join(", ")}`);          // Stage 4's words (GP, 16 Dec 2026)
  if (!r.live) out.push(`Uploads cleared: the figures as last seen${r.seen_at ? " on " + RP.kit.day(r.seen_at) : ""}`);
  return out;
}
// GP, 7 Dec 2026 (every list page on Right cost's table): the desk's rows in Right cost's own table (RP.table, the rows
// held in the browser: web/pages/rightcost-table.js cfg.local), the answer of /api/desk read as before: the toolbar (like
// and exact search, "Showing X of Y records", cards or list, saved views, sort, Filters, ⋮ with Export as shown, POST
// /api/lists/rightcost/download), the tick box column, the Columns panel; Status, Step, Mill and Against the range in the
// Filters panel; the card view and a phone's rows: the desk's own card, its controls kept; the view kept in this browser
const DESK_GRID = { g: null, data: null };
// who changed a row: by name (Users and roles), the address in its hover; the address where there is no name; "someone" when
// this viewer may not see who (GP, 13 Dec 2026: names, not e-mails)
const deskWho = (who, name) => who ? RP.kit.byWho(who, name) : "someone";
function deskCard(r) {
  const k = deskControls(r), notes = deskNotes(r), lad = typeof negoDeskLadders === "function" ? negoDeskLadders(r) : null;
  return h("div", { class: "calc-crow desk-crow" },
    h("div", {}, h("b", {}, r.items_group), " · ", h("b", {}, r.mill)), r.group_name ? h("div", { class: "muted" }, r.group_name) : null,
    h("div", { class: "muted" }, r.codes_text), lad,
    r.quote !== null ? h("div", {}, `Quote Rs ${n2(r.quote)} · should-cost + freight ${r.should_delivered === null ? "not shown" : "Rs " + n2(r.should_delivered)}`) : null,
    r.gap !== null ? h("div", { class: deskAbove(r) ? "calc-up" : "" }, `Gap Rs ${n2(r.gap)}/m` + (r.metres ? ` on ${n0(r.metres)} m` : "") + (r.stake ? ` · ${lakh(r.stake)} above should-cost + freight, sure` : "") + (r.stake_unsure ? ` · apart: ${lakh(r.stake_unsure)} unsure` : "")) : null,
    notes.length ? h("div", { class: "calc-why" }, notes.join(". ")) : null,
    h("div", { class: "desk-ctl" }, k.step, k.status), k.remarks, k.acts,
    h("div", { class: "muted" }, "Changed by ", deskWho(r.updated_by, r.updated_by_name), ` ${RP.kit.day(r.updated_at)}`));
}
function deskGrid() {
  if (DESK_GRID.g) return DESK_GRID.g;
  const lad = r => typeof negoDeskLadders === "function" ? negoDeskLadders(r) : null;
  const when = r => [deskWho(r.updated_by, r.updated_by_name), ", " + RP.kit.day(r.updated_at)];
  const g = RP.table({ id: "desk", label: "Negotiation desk", code: "items_group", key: r => r.id, tableClass: "desk-table", cardMin: 330,
    // GP, 7 Dec 2026: an exact search finds a row by its Items group or by any of its fabric codes ("N0003 MUS11")
    local: { rows: () => (DESK.data && DESK.data.rows) || [], exact: r => (r.codes || []).map(c => c && c.code) },
    // IA v3 (GP's answers 2 and 3, 9 Dec 2026): the desk's own ⋮ holds the Negotiation pack and Download Excel (today's menu)
    more: L => [can("page:pack") ? { label: "Negotiation pack", run: () => openPopup("pack") } : null,
      { label: "Download Excel", run: () => { const at = (L.el && L.el.querySelector('button[aria-label="More"]')) || document.body; calcDownloadMenu(at); } }, "-"],
    sort: { field: "gap", dir: "desc" },          // GP, 7 Dec 2026: the biggest Gap Rs/m first, a blank gap last; a sort the reader chose wins
    exportShown: { url: "/api/lists/rightcost/download", method: "POST", name: "Negotiation desk" },          // the method named for check_server's reading of the calls
    search: { placeholder: "Search Upload group, mill, code, remarks", label: "Search the Negotiation desk", like: "Search: Upload group, mill, code or remarks contains",
      exact: "Exact search: the Upload group or a fabric code matches exactly", exactWord: "Exact Upload group or code" },
    filters: [
      { id: "status", label: "Status", options: [["Open", "Open"], ["Negotiation completed", "Negotiation completed"], ["Agreed", "Agreed"]], test: (r, v) => r.status === v },          // the status itself, not "Agreed at Rs …" shown
      { id: "step", label: "Step", options: () => ((DESK.data && DESK.data.steps) || []).map(x => [x, x]) },
      { id: "mill", label: "Mill" },          // its values and counts from the rows
      { id: "above", label: "Against the range", options: [["above", "Above the range"], ["not", "Not above"]], test: (r, v) => deskAbove(r) === (v === "above") }],
    columns: [
      { id: "items_group", header: "Upload group", pin: true, width: 170, cell: r => [h("b", {}, r.items_group), r.group_name ? h("div", { class: "muted desk-gname" }, r.group_name) : null] },
      { id: "mill", header: "Mill", width: 150 },
      { id: "codes", header: "Fabric codes", width: 280, tdClass: "wrap", value: r => r.codes_text, cell: r => { const n = deskNotes(r); return [r.codes_text, lad(r), n.length ? h("div", { class: "calc-why" }, n.join(". ")) : null]; } },
      { id: "quote", header: "Quote Rs/m", num: true, width: 100, cell: r => deskFig(r.quote) },
      { id: "should_delivered", header: "Should-cost + freight Rs/m", num: true, width: 130, cell: r => deskFig(r.should_delivered) },
      { id: "gap", header: "Gap Rs/m", num: true, width: 100, cell: r => h("span", { class: deskAbove(r) ? "calc-up" : null }, deskFig(r.gap)) },
      { id: "metres", header: "Metres", num: true, width: 100, value: r => r.metres || null, cell: r => r.metres ? n0(r.metres) : "" },
      { id: "rs_above_range", header: "Rs above the top of the range (sure)", num: true, width: 150, value: r => r.rs_above_range || null, cell: r => r.rs_above_range ? n0(r.rs_above_range) : "" },
      { id: "stake", header: "Rs above should-cost + freight, quotes above the range (sure)", num: true, width: 190, value: r => r.stake || null, cell: r => r.stake ? n0(r.stake) : "" },
      { id: "stake_unsure", header: "Rs above should-cost + freight, quotes above the range (unsure, apart)", num: true, width: 200, value: r => r.stake_unsure || null, cell: r => r.stake_unsure ? h("span", { class: "muted" }, n0(r.stake_unsure)) : "" },
      { id: "step", header: "Step", width: 180, cell: r => deskControls(r).step },
      { id: "status", header: "Status", width: 200, value: r => r.status === "Agreed" && r.agreed_price !== null ? `Agreed at Rs ${n2(r.agreed_price)}` : r.status, cell: r => deskControls(r).status },
      { id: "remarks", header: "Remarks", width: 190, keepEmpty: true, cell: r => deskControls(r).remarks },
      { id: "updated_at", header: "Last changed", width: 160, tdClass: "wrap", value: r => String(r.updated_at || "") || null, cell: r => h("span", { class: "muted" }, when(r)) },
      { id: "acts", header: "Actions", sort: false, export: false, width: 280, tdClass: "wrap", cell: r => deskControls(r).acts }],
    rowClass: r => r.status === "Agreed" ? "desk-agreed" : null,
    card: deskCard,
    empty: () => "No row matches: clear the search or a filter." });
  DESK_GRID.g = g;
  return g;
}
function deskBody() {
  if (!DESK.data) { if (!DESK.error) deskLoad(); return h("div", { class: "empty" }, DESK.error || "Loading…"); }
  const rows = DESK.data.rows;
  if (!rows.length) return RP.kit.emptyState({ icon: "inbox", title: "Nothing on the desk yet", line: "Each Upload group and mill an upload brings gets a row here, kept for good." });
  const c = DESK.data.counts;
  // GP, 17 Dec 2026 (no explanation text on a page): the counts on one row with the links, the rest behind the ⓘ
  const bar = typeof negoDeskHead === "function" ? negoDeskHead() : null;     // part F2.5
  const head = h("div", { class: "desk-top" }, h("span", { class: "sub desk-sum" }, `${n0(rows.length)} ${rows.length === 1 ? "row" : "rows"}: ${n0(c.Open)} open, ${n0(c["Negotiation completed"])} negotiation completed, ${n0(c.Agreed)} agreed`),
    RP.kit.infoBtn(["The quote is delivered, before GST; it is set against should-cost + freight. Only an admin marks a row Agreed; it then moves to Purchases › Plan purchases."], "About the Negotiation desk"), bar);
  const g = deskGrid();
  // the desk's answer changed (a change saved, the ladders come): its rows read again in place (the rows drawn, the ticks and the scroll kept)
  if (DESK_GRID.data !== DESK.data || DESK_GRID.ladders !== (typeof NEGO === "object" ? NEGO.ladders : null)) {
    DESK_GRID.data = DESK.data; DESK_GRID.ladders = typeof NEGO === "object" ? NEGO.ladders : null; g.refresh();
  }
  return h("div", {}, head, g.node());
}

async function deskDraft(r) {
  const to = h("input", { type: "text", placeholder: "First name (blank: Dear team)", "aria-label": "Their first name" });
  const subject = h("input", { type: "text", readonly: true, "aria-label": "Subject" });
  const mail = h("textarea", { rows: "12", "aria-label": "E-mail" }), wa = h("textarea", { rows: "3", "aria-label": "WhatsApp" });
  const note = h("p", { class: "note", hidden: true });
  const get = async () => {
    try {
      const d = await calcJSON("/api/desk/draft", { method: "POST", ...jsonBody({ id: r.id, to: to.value }) });
      subject.value = d.subject; mail.value = d.email; wa.value = d.whatsapp;
      note.hidden = !d.note; note.textContent = d.note || "";
    } catch (e) { toast(e.message, false); }
  };
  to.addEventListener("change", get);
  const copy = (el, what) => h("button", { type: "button", class: "btn small", onclick: async () => { try { await navigator.clipboard.writeText(el === mail ? `${subject.value}\n\n${mail.value}` : el.value); toast(what + " copied"); } catch (e) { el.select(); toast("Select and copy the text", false); } } }, "Copy " + what.toLowerCase());
  const d = dialog(`Draft to ${r.mill} (${r.items_group})`, [h("p", { class: "sub" }, "Nothing is sent: copy it into your mail or WhatsApp."), to, note,
    h("h3", {}, "E-mail"), subject, mail, copy(mail, "E-mail"), h("h3", {}, "WhatsApp"), wa, copy(wa, "WhatsApp")],
    [h("button", { type: "button", class: "btn", onclick: () => d.remove() }, "Close")]);
  d.classList.add("calc-dlg");
  get();
}
async function deskHistory(r) {
  const box = h("div", { class: "desk-hist" }, h("p", { class: "muted" }, "Loading…"));
  const d = dialog(`History: ${r.items_group}, ${r.mill}`, [box], [h("button", { type: "button", class: "btn", onclick: () => d.remove() }, "Close")]);
  d.classList.add("calc-dlg");
  try {
    const x = await calcJSON("/api/desk/log?id=" + encodeURIComponent(r.id));
    fill(box, x.changes.length ? h("ul", { class: "desk-log" }, x.changes.map(c => h("li", {}, h("b", {}, c.what), c.old || c.new ? `: ${c.old ? c.old + " → " : ""}${c.new}` : "",
      h("div", { class: "muted" }, deskWho(c.by_whom, c.by_whom_name), `, ${RP.kit.when(c.at)}`)))) : h("p", { class: "muted" }, "No change yet."));
  } catch (e) { fill(box, h("p", { class: "note" }, e.message)); }
}
function deskAgree(r, undo) {
  const price = h("input", { type: "number", step: "0.01", min: "1", inputmode: "decimal", placeholder: r.quote !== null ? n2(r.quote) : "Rs a metre", "aria-label": "Agreed price Rs/m" });
  const go = async () => {
    try {
      const x = await calcJSON("/api/desk/agree", { method: "POST", ...jsonBody(undo ? { id: r.id, undo: true } : { id: r.id, price: price.value }) });
      d.remove(); toast(undo ? "Opened again" : `Agreed: ${x.planned.length} fabric ${x.planned.length === 1 ? "code" : "codes"} in Plan purchases`); deskLoad();
    } catch (e) { toast(e.message, false); }
  };
  const d = dialog(undo ? "Open this row again?" : `Agree ${r.items_group}, ${r.mill}`,
    undo ? [h("p", {}, "Its step and status can then change again. Plan purchases keeps its rows.")]
      : [h("p", {}, `Its fabric codes (${r.codes_text}) move to Purchases › Plan purchases, one row per code and mill.`), h("label", { class: "calc-f" }, h("span", { class: "cl" }, "Agreed price Rs/m (delivered, before GST; blank: the quote)"), price)],
    [h("button", { type: "button", class: "btn", onclick: () => d.remove() }, "Cancel"), h("button", { type: "button", class: "btn fill", onclick: go }, undo ? "Open again" : "Agree")]);
}

// part F2.5 (moved here on 7 Dec 2026, as it was, from web/pages/rightcost-nego.js)
const NEGO = { ladders: null, requote: null, asked: false };

// ---------------------------------------------------------------- the Negotiation desk: the ladders, links, the re-quote count
async function negoDeskLoad() {
  if (NEGO.asked) return;
  NEGO.asked = true;
  try { const [w, q] = await Promise.all([calcJSON("/api/walkaway"), calcJSON("/api/quotes/requote")]); NEGO.ladders = Object.fromEntries(w.rows.map(x => [x.key, x])); NEGO.requote = q; }
  catch (e) { NEGO.ladders = {}; NEGO.requote = { count: null, error: e.message }; }
  if (onRightCost() && state.tab === "desk") render();
}
function negoDeskHead() {
  if (!NEGO.asked) negoDeskLoad();
  const q = NEGO.requote;
  return h("div", { class: "ng-deskbar noprint" }, h("a", { class: "btn line small", href: "#meeting" }, "Meeting sheets"), h("a", { class: "btn line small", href: "#club" }, "Club orders"),
    q && q.count !== null && q.count !== undefined ? h("a", { class: "ng-requote" + (q.count ? " warn" : ""), href: "#meeting", title: q.line }, `${n0(q.count)} ${q.count === 1 ? "quote" : "quotes"} to re-quote`) : null);
}
function negoDeskLadders(r) {
  if (!NEGO.ladders) return null;
  const xs = (r.codes || []).map(c => NEGO.ladders[c.key]).filter(x => x && !x.none);
  if (!xs.length) return null;
  return h("div", { class: "ng-dl" }, xs.map(x => h("div", {}, h("b", {}, x.code), ` open ${n2(x.opening)} · aim ${n2(x.aim)} · highest you should pay ${n2(x.walk_away)}`)));
}
const negoMeetingLink = r => h("a", { class: "btn small", href: "#meeting/" + encodeURIComponent(r.mill_key) }, "Meeting sheet");
