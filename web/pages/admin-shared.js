/* Part F0 (3 Dec 2026): the admin's pages for the foundation, under Settings and account (admins: those who may see
   Users and roles). Each is the standard list: a heading with one plain line, a table, nothing to fill in except the
   feature switches.
     #audit     Change record: every admin change, newest first (who, when, what, before and after)
     #errors    Error log: server errors and background jobs that failed (no request body or figures are kept)
     #switches  Feature switches: a new part ships switched off and is switched on here, without a deploy
     #health    Database health: the database, its tables and rules, the brain, the errors (GET /api/health/deep)
   The server keeps and checks everything (foundation/); these pages only read, and send a switch's new state.
   Their small helpers are here (one block per page, GP, 7 Dec 2026: each page in its own file, web/pages/admin-<page>.js);
   each page reads them from window.RP_ADM. */
(function () {
  "use strict";
  const { h, fmt, getJSON, postJSON, toast, dataTable, pageHead, can } = RP.kit;
  const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  // "3 Dec 2026, 17:24": the time matters on these pages (a list of changes and errors)
  const when = iso => { const m = /^(\d{4})-(\d{2})-(\d{2})(?:T(\d{2}):(\d{2}))?/.exec(String(iso || "")); return m ? `${+m[3]} ${MON[+m[2] - 1]} ${m[1]}${m[4] ? `, ${m[4]}:${m[5]}` : ""}` : String(iso || ""); };
  const failed = (title, lead, e) => [...pageHead(title, lead), h("div", { class: "notice err", role: "alert" }, e.message)];
  // permissions off: the server refuses these pages (anyone could read them), so the page says why without asking it
  const shut = async (title, lead) => {
    if (typeof RPA !== "undefined" && RPA.ready) await RPA.ready;
    if (typeof RPA === "undefined" || !RPA.me || RPA.me.permissions_on) return null;
    return [...pageHead(title, lead), h("div", { class: "notice info" }, "Permissions are off, so this page is not shown: anyone signed in could read it. It opens to the admins once the app setting RIGHTPRICE_ADMINS is added in Azure (docs/AZURE_DEPLOY.md, \"Users and roles\").")];
  };
  window.RP_ADM = { when, failed, shut };
})();
