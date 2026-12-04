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
  if (r.unsure.length) out.push(`Tool unsure: ${r.unsure.join(", ")}`);
  if (!r.live) out.push(`Uploads cleared: the figures as last seen${r.seen_at ? " on " + RP.kit.day(r.seen_at.slice(0, 10)) : ""}`);
  return out;
}
function deskBody() {
  if (!DESK.data) { if (!DESK.error) deskLoad(); return h("div", { class: "empty" }, DESK.error || "Loading…"); }
  const rows = DESK.data.rows;
  if (!rows.length) return RP.kit.emptyState({ icon: "inbox", title: "Nothing on the desk yet", line: "Each Items group and mill an upload brings gets a row here, kept for good." });
  const c = DESK.data.counts;
  const head = h("p", { class: "sub desk-sum" }, `${n0(rows.length)} ${rows.length === 1 ? "row" : "rows"}: ${n0(c.Open)} open, ${n0(c["Negotiation completed"])} negotiation completed, ${n0(c.Agreed)} agreed. ` +
    "The quote is delivered, before GST; it is set against should-cost + freight. Only an admin marks a row Agreed; it then moves to Purchases › Plan purchases.");
  const bar = typeof negoDeskHead === "function" ? negoDeskHead() : null, lad = r => typeof negoDeskLadders === "function" ? negoDeskLadders(r) : null;     // part F2.5
  if (phone()) return h("div", {}, head, bar, h("div", { class: "crows" }, rows.map(r => {
    const k = deskControls(r), notes = deskNotes(r);
    return h("div", { class: "calc-crow desk-crow" },
      h("div", {}, h("b", {}, r.items_group), " · ", h("b", {}, r.mill)), r.group_name ? h("div", { class: "muted" }, r.group_name) : null,
      h("div", { class: "muted" }, r.codes_text), lad(r),
      r.quote !== null ? h("div", {}, `Quote Rs ${n2(r.quote)} · should-cost + freight ${r.should_delivered === null ? "not shown" : "Rs " + n2(r.should_delivered)}`) : null,
      r.gap !== null ? h("div", { class: deskAbove(r) ? "calc-up" : "" }, `Gap Rs ${n2(r.gap)}/m` + (r.metres ? ` on ${n0(r.metres)} m` : "") + (r.stake ? ` · ${lakh(r.stake)}` : "")) : null,
      notes.length ? h("div", { class: "calc-why" }, notes.join(". ")) : null,
      h("div", { class: "desk-ctl" }, k.step, k.status), k.remarks, k.acts,
      h("div", { class: "muted" }, `Changed by ${r.updated_by || "someone"} ${RP.kit.day(String(r.updated_at).slice(0, 10))}`));
  })));
  const cols = ["Items group", "Mill", "Fabric codes", "Quote Rs/m", "Should-cost + freight Rs/m", "Gap Rs/m", "Metres", "Gap Rs", "Step", "Status", "Remarks", "Last changed", ""];
  return h("div", {}, head, bar, h("div", { class: "gridwrap calc-grid" }, h("div", { class: "gridscroll", tabindex: "0", role: "region", "aria-label": "Negotiation desk" }, h("table", { class: "grid rc desk-table" },
    h("thead", {}, h("tr", {}, cols.map((t, i) => h("th", { class: i >= 3 && i <= 7 ? "n" : null }, t)))),
    h("tbody", {}, rows.map(r => {
      const k = deskControls(r), notes = deskNotes(r);
      return h("tr", { class: r.status === "Agreed" ? "desk-agreed" : null },
        h("td", { title: r.group_name || "" }, h("b", {}, r.items_group), r.group_name ? h("div", { class: "muted desk-gname" }, r.group_name) : null),
        h("td", {}, r.mill), h("td", { class: "wrap" }, r.codes_text, lad(r), notes.length ? h("div", { class: "calc-why" }, notes.join(". ")) : null),
        h("td", { class: "n" }, deskFig(r.quote)), h("td", { class: "n" }, deskFig(r.should_delivered)),
        h("td", { class: "n" + (deskAbove(r) ? " calc-up" : "") }, deskFig(r.gap)), h("td", { class: "n" }, r.metres ? n0(r.metres) : ""), h("td", { class: "n" }, r.stake ? n0(r.stake) : ""),
        h("td", {}, k.step), h("td", {}, k.status), h("td", {}, k.remarks),
        h("td", { class: "muted" }, (r.updated_by || "someone") + ", " + RP.kit.day(String(r.updated_at).slice(0, 10))), h("td", {}, k.acts));
    }))))));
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
      h("div", { class: "muted" }, `${c.by_whom || "someone"}, ${RP.kit.day(String(c.at).slice(0, 10))} ${String(c.at).slice(11, 16)}`)))) : h("p", { class: "muted" }, "No change yet."));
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
