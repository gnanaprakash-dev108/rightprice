/* FE-Connections (BE-Connect, 8 Dec 2026): Claude connections, under the user icon's menu, for anyone let in.
     #connections   the Claude apps you allowed into RightPrice (web, phone, desktop, Claude Code), and Withdraw for each;
                    an admin sees everyone's and may withdraw any
   A short list, not a table page: a person has a few connections at most. The server decides who sees and withdraws
   what (rules/connector.py); this page only shows it and sends a withdrawal. Its style: web/pages/connections.css. */
(function () {
  "use strict";
  const { h, getJSON, postJSON, toast, pageHead } = RP.kit;
  // "8 Dec 2026, 09:30" in this browser's time
  const when = iso => { const d = new Date(iso || ""); return !iso || isNaN(d) ? "never" : RP.kit.when(iso); };          // India time, the app's one style
  const LEAD = "The Claude apps you allowed to use RightPrice as you, with your role. Withdraw one and it stops at its next request; connect again from Claude to allow it again.";

  async function withdraw(row, ctx) {
    const sure = typeof confirmBox === "function"
      ? await confirmBox("Withdraw this connection?", `${row.app}${row.mine ? "" : ` (${row.email})`} will no longer reach RightPrice. It stops at its next request.`, "Withdraw", { danger: true })
      : window.confirm(`Withdraw ${row.app}? It stops at its next request.`);          // never withdrawn without asking
    if (!sure) return;
    try { await postJSON("/api/connections/withdraw", { id: row.id }); toast("Connection withdrawn"); }
    catch (e) { toast(e.message, false); }
    ctx.reload();
  }

  // the new look (13 Dec 2026): each list (yours; an admin's everyone else's) on the one table (RP.table with the rows held
  // in the browser, as Right cost's list), Withdraw a Web Awesome button; whom a connection works as by name where Users
  // and roles knows it (an admin's list, GET /api/users), the e-mail in its hover. Each row keeps .cn-item, its button .cn-out.
  let D = { connections: [] }, NAMES = new Map();
  const P = {}, T = {};
  const whereOf = row => row.host === "claude.ai" ? "Claude on the web, phone or desktop" : row.host ? `A program on ${row.host === "127.0.0.1" || row.host === "localhost" ? "your own computer" : row.host}` : "";
  const nameOf = row => NAMES.get(String(row.email || "").toLowerCase()) || row.email;
  const asNode = row => nameOf(row) === row.email ? row.email : h("span", { title: row.email }, nameOf(row));
  const ends = row => when(row.until).split(",")[0];
  const out = row => {
    const tap = typeof phone === "function" && phone();
    const b = h("wa-button", { class: "cn-out", size: tap ? "medium" : "small", variant: "danger", appearance: "outlined", style: tap ? "--wa-form-control-height:44px" : null },
      "Withdraw", h("span", { class: "cn-vh" }, ` ${row.app}, allowed ${when(row.allowed_at)}`));          // its name for a screen reader (wa-button takes no aria-label)
    b.addEventListener("click", () => withdraw(row, P.ctx));
    b.addEventListener("keydown", e => e.stopPropagation());          // the button's key, not the table's
    return b;
  };
  const card = (row, others) => h("div", { class: "cn-main" },
    h("div", { class: "cn-app" }, row.app, row.device ? h("span", { class: "cn-dev" }, ` · allowed in ${row.device}`) : null),
    whereOf(row) ? h("div", { class: "cn-sub" }, whereOf(row)) : null,
    others ? h("div", { class: "cn-sub" }, "Works as ", h("strong", {}, asNode(row))) : null,
    h("div", { class: "cn-sub" }, `Allowed ${when(row.allowed_at)} · last used ${when(row.last_used_at)} · ends by ${ends(row)}`), out(row));
  const list = others => T[others ? "all" : "mine"] || (T[others ? "all" : "mine"] = RP.table({ id: others ? "connections-others" : "connections-mine", label: others ? "Everyone else's connections" : "Your connections",
    code: "app", key: r => r.id, title: r => `${r.app}, allowed ${when(r.allowed_at)}`, rowClass: () => "cn-item",
    local: { rows: () => D.connections.filter(x => others ? !x.mine : x.mine) }, sort: { field: "allowed_at", dir: "desc" },
    search: { placeholder: others ? "Search an app or a person" : "Search an app", label: "Search the connections", like: "Search: contains the words", exact: "Exact search: the app is one of those typed", exactWord: "Exact app" },
    filters: [{ id: "app", label: "App" }],
    columns: [
      { id: "app", header: "App", pin: true, width: 140, cell: r => h("b", {}, r.app) },
      { id: "device", header: "Allowed in", width: 160 },
      { id: "where", header: "Where", width: 220, value: r => whereOf(r) || null, cell: whereOf },
      ...(others ? [{ id: "email", header: "Works as", width: 180, value: nameOf, cell: asNode }] : []),
      { id: "allowed_at", header: "Allowed", width: 150, value: r => String(r.allowed_at || "") || null, cell: r => when(r.allowed_at) },
      { id: "last_used_at", header: "Last used", width: 150, keepEmpty: true, value: r => String(r.last_used_at || "") || null, cell: r => when(r.last_used_at) },
      { id: "until", header: "Ends by", width: 120, value: r => String(r.until || "") || null, cell: ends },
      { id: "acts", header: "Actions", width: 120, cap: 0, sort: false, export: false, cell: out }],
    card: r => card(r, others), empty: () => "No connection here." }));

  RP.page("connections", { title: "Claude connections" }, async (arg, ctx) => {
    // look v2 (GP, 10 Dec 2026): one line under the title; the full lead behind the ⓘ (FE-Kit's ctx.info)
    const line = "The Claude apps you allowed to use RightPrice as you, with your role.";
    ctx.info(LEAD);
    let d;
    try { d = await getJSON("/api/connections"); }
    catch (e) { return [...pageHead("Claude connections", line), h("div", { class: "notice err", role: "alert" }, e.message)]; }
    const head = pageHead("Claude connections", line);
    if (!d.on) return [...head, h("div", { class: "notice info" }, d.why)];
    const fold = [LEAD, "In Claude, open Settings, then Connectors, add RightPrice's address and press Connect."];
    if (d.admin) fold.push("As an admin you see everyone's connections and may withdraw any.");
    ctx.info(...fold);
    // an admin's list names whom each works as: by name where Users and roles knows it (the e-mail as before otherwise);
    // Web Awesome's buttons in before the table fits its columns (a first visit: a few seconds at most)
    const names = d.admin ? getJSON("/api/users").then(u => new Map((u.people || []).filter(x => x.name).map(x => [String(x.email).toLowerCase(), x.name])), () => new Map()) : Promise.resolve(new Map());
    const wa = window.RP_WA ? Promise.race([RP_WA.ready.catch(() => null), new Promise(ok => setTimeout(ok, 4000))]) : null;
    [NAMES] = await Promise.all([names, wa]);
    D = d; P.ctx = ctx;
    for (const L of Object.values(T)) if (L.loaded) L.refresh();          // drawn again (a withdrawal): the rows read again in place
    const off = d.switched_on ? null : h("div", { class: "notice info" }, "Claude's access is switched off on this server just now, so no connection works. An admin switches it on with the app setting RIGHTPRICE_MCP_TOKEN.");
    const mine = d.connections.filter(x => x.mine), others = d.connections.filter(x => !x.mine);
    return [...head, off,
      h("section", { class: "cn-sec", "aria-labelledby": "cn-mine" }, h("h2", { id: "cn-mine" }, "Yours"),
        mine.length ? list(false).node() : h("p", { class: "cn-none" }, "You have not allowed Claude yet.")),
      d.admin ? h("section", { class: "cn-sec", "aria-labelledby": "cn-all" }, h("h2", { id: "cn-all" }, "Everyone else's"),
        others.length ? list(true).node() : h("p", { class: "cn-none" }, "Nobody else has allowed Claude.")) : null];
  });
})();
