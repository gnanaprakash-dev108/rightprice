/* Purchases > Plan purchases (part F2, GP's decisions of 3 Dec 2026): what was agreed on Right cost's Negotiation desk, one
   row per fabric code and mill, with the agreed price (delivered, before GST), the metres, who agreed it and when, and every
   change since. Data: /api/plan (rules/desk.py).
   The look of 13 Dec 2026: the one page frame (Purchases' tab row under the title, one line, the method behind the ⓘ), the
   rows in the one table design (Right cost's table, RP.table with the rows held in the browser: its toolbar, the Columns
   panel, a phone's cards), Download Excel a Web Awesome button. The figures are as before. */
(function () {
  "use strict";
  const { h, fmt, day, getJSON, toast, api } = RP.kit;
  const lakhs = v => { const a = Math.abs(v || 0); return a >= 1e7 ? `Rs ${(v / 1e7).toFixed(2)} crore` : a >= 1e5 ? `Rs ${(v / 1e5).toFixed(2)} lakh` : `Rs ${fmt(v || 0, 0)}`; };
  let D = { rows: [] }, T = null;
  // who agreed or changed a row: by name (Users and roles), the address in its hover; the address where there is no name;
  // "someone" when this viewer may not see who (GP, 13 Dec 2026: names, not e-mails)
  const who = (by, name) => by ? RP.kit.byWho(by, name) : "someone";
  const hist = r => r.history.length ? h("details", { class: "plan-hist" }, h("summary", {}, `History (${r.history.length})`),
    h("ul", {}, r.history.map(c => h("li", {}, `${c.what}: ${c.old ? c.old + " → " : ""}${c.new}`, h("span", { class: "muted" }, " · ", who(c.by_whom, c.by_whom_name), `, ${day(c.at)}`))))) : "";
  const changed = r => r.updated_at !== r.added_at;
  const table = () => T || (T = RP.table({
    id: "plan", label: "Plan purchases", code: "fabric_code", exactWhole: true, key: r => r.id ?? `${r.fabric_code}|${r.mill}`, title: r => r.fabric_code,
    local: { rows: () => D.rows },          // no sort of its own: the rows in the server's order, as before
    search: { placeholder: "Search a fabric code or mill", label: "Search the plan", like: "Search: the code, the mill or the Items group contains the words",
      exact: "Exact search: the fabric code is one of those typed", exactWord: "Exact code" },
    filters: [{ id: "mill", label: "Mill", options: L => [...new Set(L.all.map(r => r.mill).filter(Boolean))].sort().map(x => [x, x]) }],
    columns: [
      { id: "fabric_code", header: "Fabric code", pin: true, cell: r => h("b", {}, r.fabric_code) },
      { id: "mill", header: "Mill" },
      { id: "items_group", header: "Items group", value: r => r.items_group || null },
      { id: "price", header: "Agreed Rs/m", num: true, value: r => r.price, cell: r => r.price === null ? h("span", { class: "muted" }, "No price") : fmt(r.price) },
      { id: "metres", header: "Metres", num: true, value: r => r.metres || null, cell: r => r.metres ? fmt(r.metres, 0) : "" },
      { id: "value", header: "Value", num: true, value: r => r.value || null, cell: r => r.value ? lakhs(r.value) : "" },
      { id: "added_by", header: "Agreed by", value: r => r.added_by_name || r.added_by || "someone", cell: r => who(r.added_by, r.added_by_name) },
      { id: "agreed_at", header: "Agreed on", value: r => String(r.added_at || "") || null, cell: r => day(r.added_at) },
      { id: "updated_by", header: "Changed by", hidden: true, value: r => changed(r) ? r.updated_by_name || r.updated_by || "someone" : null, cell: r => changed(r) ? who(r.updated_by, r.updated_by_name) : "" },
      { id: "updated_at", header: "Changed on", value: r => changed(r) ? String(r.updated_at || "") || null : null, cell: r => changed(r) ? day(r.updated_at) : "" },
      // in the table, the count of changes and an ⓘ beside it that opens each one (a click, a tap or Enter: FE-Kit's infoBtn;
      // a folded list would be cut by the row); a card folds them
      { id: "history", header: "History", sort: false, export: false, value: r => r.history.length || null,
        cell: r => r.history.length ? h("span", { class: "plan-hcount" }, `${r.history.length} ${r.history.length === 1 ? "change" : "changes"} `,
          RP.kit.infoBtn(r.history.map(c => h("p", {}, `${c.what}: ${c.old ? c.old + " → " : ""}${c.new} · `, who(c.by_whom, c.by_whom_name), `, ${day(c.at)}`)), `History of ${r.fabric_code}, ${r.mill}`)) : "" }],
    // a phone's card (and the card view): as the page's cards were
    card: r => ({ code: r.fabric_code, side: r.mill, icon: "fabric", desc: r.items_group || null,
      figs: [["Agreed Rs/m", r.price === null ? "No price" : fmt(r.price)], ["Metres", r.metres ? fmt(r.metres, 0) : ""], ["Value", r.value ? lakhs(r.value) : ""]],
      lines: [["Agreed by ", who(r.added_by, r.added_by_name), `, ${day(r.added_at)}`, changed(r) ? [" · changed by ", who(r.updated_by, r.updated_by_name), `, ${day(r.updated_at)}`] : ""], hist(r) || null] }),
    empty: () => "No row agreed yet.",
  }));

  RP.page("plan", { title: "Plan purchases", section: "Purchases", rail: "purchases" }, async (arg, ctx) => {
    let d;
    const tabs = typeof purchTabs === "function" ? purchTabs() : null;
    const method = "A row of the Negotiation desk (an Items group and a mill) that an admin marks Agreed brings each of its fabric codes here, one row per code and mill. Agreeing the same code from the same mill again changes that row; its history says from what.";
    try {        // the feature switch (admins first): nothing is asked of /api/plan until the page is shown to this person
      const c = await getJSON("/api/calculator");
      if (c.feature && !c.feature.shown) { ctx.info(method); return [tabs, h("p", { class: "sub" }, "What was agreed, to buy."),
        h("div", { class: "notice info" }, "Plan purchases, with the Negotiation desk, is shown to admins first.")]; }
    } catch (e) { /* no answer: ask for the plan as before */ }
    try { d = await getJSON("/api/plan"); }
    catch (e) { return [tabs, h("p", { class: "sub" }, "What was agreed, to buy."), h("div", { class: "notice" }, e.message)]; }
    D = d;
    if (T && T.loaded) T.refresh();          // drawn again: the rows read again in place
    const get = async () => {
      try { const r = await api("/api/plan/download"); const url = URL.createObjectURL(await r.blob()), a = h("a", { href: url, download: "RightPrice_plan_purchases.xlsx" }); document.body.append(a); a.click(); a.remove(); }
      catch (e) { toast(e.message, false); }
    };
    // the one line under the title; how a row comes here behind the ⓘ beside it (CLAUDE.md rule 5)
    ctx.info(method);
    const body = !d.rows.length ? RP.kit.emptyState({ icon: "inbox", title: "Nothing planned yet", line: "A row an admin marks Agreed on Right cost's Negotiation desk comes here, one row per fabric code and mill." })
      : h("div", { class: "plan-list" }, table().node());
    return [tabs, h("div", { class: "plan-head" }, h("p", { class: "sub" }, `${fmt(d.count, 0)} ${d.count === 1 ? "fabric" : "fabrics"} agreed` + (d.total ? `, ${lakhs(d.total)} at the agreed prices` : "") + ". Prices are delivered, before GST."),
      // Download Excel: Web Awesome's button once its components are in, a plain one until then (or if they never come)
      window.RP_PUR ? RP_PUR.waBtn("Download Excel", get, { icon: "download", cls: "plan-dl" }) : h("button", { type: "button", class: "btn line plan-dl", onclick: get }, "Download Excel")), body];
  });
})();
