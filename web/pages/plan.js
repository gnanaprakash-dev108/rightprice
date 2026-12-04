/* Purchases > Plan purchases (part F2, GP's decisions of 3 Dec 2026): what was agreed on Right cost's Negotiation desk, one
   row per fabric code and mill, with the agreed price (delivered, before GST), the metres, who agreed it and when, and every
   change since. Data: /api/plan (rules/desk.py). */
(function () {
  "use strict";
  const { h, fmt, day, getJSON, toast, pageHead, api } = RP.kit;
  const lakhs = v => { const a = Math.abs(v || 0); return a >= 1e7 ? `Rs ${(v / 1e7).toFixed(2)} crore` : a >= 1e5 ? `Rs ${(v / 1e5).toFixed(2)} lakh` : `Rs ${fmt(v || 0, 0)}`; };

  RP.page("plan", { title: "Plan purchases", section: "Purchases", rail: "purchases" }, async (arg, ctx) => {
    let d;
    try {        // the feature switch (admins first): nothing is asked of /api/plan until the page is shown to this person
      const c = await getJSON("/api/calculator");
      if (c.feature && !c.feature.shown) return [...pageHead("Plan purchases", "What was agreed, to buy."),
        h("div", { class: "notice info" }, "Plan purchases, with the Negotiation desk, is shown to admins first.")];
    } catch (e) { /* no answer: ask for the plan as before */ }
    try { d = await getJSON("/api/plan"); }
    catch (e) { return [...pageHead("Plan purchases", "What was agreed, to buy."), h("div", { class: "notice" }, e.message)]; }
    const get = async () => {
      try { const r = await api("/api/plan/download"); const url = URL.createObjectURL(await r.blob()), a = h("a", { href: url, download: "RightPrice_plan_purchases.xlsx" }); document.body.append(a); a.click(); a.remove(); }
      catch (e) { toast(e.message, false); }
    };
    const tabs = typeof purchTabs === "function" ? purchTabs() : null;
    const hist = r => r.history.length ? h("details", { class: "plan-hist" }, h("summary", {}, `History (${r.history.length})`),
      h("ul", {}, r.history.map(c => h("li", {}, `${c.what}: ${c.old ? c.old + " → " : ""}${c.new}`, h("span", { class: "muted" }, ` · ${c.by_whom || "someone"}, ${day(String(c.at).slice(0, 10))}`))))) : null;
    const body = !d.rows.length ? RP.kit.emptyState({ icon: "inbox", title: "Nothing planned yet", line: "A row an admin marks Agreed on Right cost's Negotiation desk comes here, one row per fabric code and mill." })
      : h("div", { class: "plan-list" }, d.rows.map(r => h("div", { class: "upl" },
        h("div", { class: "upl-top" }, h("b", {}, r.fabric_code), " · ", r.mill, r.items_group ? h("span", { class: "muted" }, ` · ${r.items_group}`) : null),
        h("div", {}, r.price === null ? "No price" : `Rs ${fmt(r.price)} a metre`, r.metres ? ` · ${fmt(r.metres, 0)} m` : "", r.value ? ` · ${lakhs(r.value)}` : ""),
        h("div", { class: "muted" }, `Agreed by ${r.added_by || "someone"}, ${day(String(r.added_at).slice(0, 10))}` + (r.updated_at !== r.added_at ? ` · changed by ${r.updated_by || "someone"}, ${day(String(r.updated_at).slice(0, 10))}` : "")),
        hist(r))));
    return [tabs, ...pageHead("Plan purchases", `${fmt(d.count, 0)} ${d.count === 1 ? "fabric" : "fabrics"} agreed` + (d.total ? `, ${lakhs(d.total)} at the agreed prices` : "") + ". Prices are delivered, before GST.",
      "A row of the Negotiation desk (an Items group and a mill) that an admin marks Agreed brings each of its fabric codes here, one row per code and mill. Agreeing the same code from the same mill again changes that row; its history says from what."),
      h("div", { class: "calc-acts" }, h("button", { type: "button", class: "btn", onclick: get }, "Download Excel")), body];
  });
})();
