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
      : true;
    if (!sure) return;
    try { await postJSON("/api/connections/withdraw", { id: row.id }); toast("Connection withdrawn"); }
    catch (e) { toast(e.message, false); }
    ctx.reload();
  }

  function item(row, d, ctx) {
    const where = row.host === "claude.ai" ? "Claude on the web, phone or desktop" : row.host ? `A program on ${row.host === "127.0.0.1" || row.host === "localhost" ? "your own computer" : row.host}` : "";
    return h("li", { class: "cn-item" },
      h("div", { class: "cn-main" },
        h("div", { class: "cn-app" }, row.app, row.device ? h("span", { class: "cn-dev" }, ` · allowed in ${row.device}`) : null),
        where ? h("div", { class: "cn-sub" }, where) : null,
        d.admin && !row.mine ? h("div", { class: "cn-sub" }, "Works as ", h("strong", {}, row.email)) : null,
        h("div", { class: "cn-sub" }, `Allowed ${when(row.allowed_at)} · last used ${when(row.last_used_at)} · ends by ${when(row.until).split(",")[0]}`)),
      h("button", { type: "button", class: "btn cn-out", onclick: () => withdraw(row, ctx), "aria-label": `Withdraw ${row.app}, allowed ${when(row.allowed_at)}` }, "Withdraw"));
  }

  RP.page("connections", { title: "Claude connections" }, async (arg, ctx) => {
    // look v2 (GP, 10 Dec 2026): one line under the title; the full lead behind the ⓘ (FE-Kit's ctx.info)
    const line = "The Claude apps you allowed to use RightPrice as you, with your role.";
    ctx.info(LEAD);
    let d;
    try { d = await getJSON("/api/connections"); }
    catch (e) { return [...pageHead("Claude connections", line), h("div", { class: "notice err", role: "alert" }, e.message)]; }
    if (d.admin) ctx.info(LEAD, "As an admin you see everyone's connections and may withdraw any.");
    const head = pageHead("Claude connections", line);
    if (!d.on) return [...head, h("div", { class: "notice info" }, d.why)];
    const off = d.switched_on ? null : h("div", { class: "notice info" }, "Claude's access is switched off on this server just now, so no connection works. An admin switches it on with the app setting RIGHTPRICE_MCP_TOKEN.");
    const mine = d.connections.filter(x => x.mine), others = d.connections.filter(x => !x.mine);
    const list = rows => h("ul", { class: "cn-list" }, rows.map(r => item(r, d, ctx)));
    return [...head, off,
      h("section", { class: "cn-card", "aria-labelledby": "cn-mine" }, h("h2", { id: "cn-mine" }, "Yours"),
        mine.length ? list(mine) : h("p", { class: "cn-none" }, "You have not allowed Claude yet. In Claude, open Settings, then Connectors, add RightPrice's address and press Connect.")),
      d.admin ? h("section", { class: "cn-card", "aria-labelledby": "cn-all" }, h("h2", { id: "cn-all" }, "Everyone else's"),
        others.length ? list(others) : h("p", { class: "cn-none" }, "Nobody else has allowed Claude.")) : null];
  });
})();
