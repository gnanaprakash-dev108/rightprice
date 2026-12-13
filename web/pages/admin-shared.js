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
  // "3 Dec 2026, 17:24": the time matters on these pages (a list of changes and errors)
  const when = iso => RP.kit.when(iso || "");          // India time, the app's one style
  const failed = (title, lead, e) => [...pageHead(title, lead), h("div", { class: "notice err", role: "alert" }, e.message)];
  // permissions off: the server refuses these pages (anyone could read them), so the page says why without asking it
  const shut = async (title, lead) => {
    if (typeof RPA !== "undefined" && RPA.ready) await RPA.ready;
    if (typeof RPA === "undefined" || !RPA.me || RPA.me.permissions_on) return null;
    return [...pageHead(title, lead), h("div", { class: "notice info" }, "Permissions are off, so this page is not shown: anyone signed in could read it. It opens to the admins once the app setting RIGHTPRICE_ADMINS is added in Azure (docs/AZURE_DEPLOY.md, \"Users and roles\").")];
  };
  /* the new look (13 Dec 2026): Web Awesome's button. Its name for a screen reader is its words (wa-button passes no
     aria-label to its own button), so words only a screen reader needs go in a visually hidden part: btn("Switch off",
     { hidden: "rate_limits", ... }) is read "Switch rate_limits off" and shows "Switch off". */
  const btn = (words, o = {}) => {
    const [first, ...rest] = String(words).split(" ");
    // a phone: 44 px to tap (Look v2)
    const tap = typeof phone === "function" && phone();
    const b = h("wa-button", { size: tap ? "medium" : o.size || "small", style: tap ? "--wa-form-control-height:44px" : null, variant: o.variant || "neutral", appearance: o.appearance || (o.variant === "brand" ? "accent" : "outlined"), class: o.class || null },
      o.hidden ? [first + " ", h("span", { class: "visually-hidden" }, o.hidden + " "), rest.join(" ")] : words);
    if (o.onclick) b.addEventListener("click", o.onclick);
    // a key pressed on a button inside a table is the button's, not the table's (AG Grid moves between cells)
    b.addEventListener("keydown", e => e.stopPropagation());
    return b;
  };
  /* who did something: the person's name where Users and roles knows it, the e-mail in its hover (GP, 13 Dec 2026). The
     names come from the same list Users and roles shows (GET /api/users, open to whoever sees these pages); without it the
     e-mail is shown as before. "<e-mail> via Claude" keeps its "via Claude". The list is kept 30 s, and let go at once
     when Users and roles saves a change (forgetNames), so a new name shows on the next page. */
  let namesAsk = null;
  const names = () => namesAsk || (namesAsk = getJSON("/api/users").then(d => new Map((d.people || []).filter(p => p.name).map(p => [String(p.email).toLowerCase(), p.name])), () => new Map())
    .finally(() => { const mine = namesAsk; setTimeout(() => { if (namesAsk === mine) namesAsk = null; }, 30000); }));
  const forgetNames = () => { namesAsk = null; };
  const whoText = (who, map) => {
    const m = /^(\S+@\S+?)( via Claude)?$/.exec(String(who || "")), name = m && map && map.get(m[1].toLowerCase());
    return name ? name + (m[2] || "") : who;
  };
  const whoNode = (who, map, none = "(not signed in)") => {
    if (!who) return none;
    const t = whoText(who, map);
    return t === who ? who : h("span", { title: who }, t);
  };
  /* Web Awesome's components in before a table with its buttons is drawn: the table fits its columns to what it draws
     first, and a button not yet upgraded is narrower than it will be (at most a few seconds, on a first visit) */
  const waReady = () => window.RP_WA ? Promise.race([RP_WA.ready.catch(() => null), new Promise(ok => setTimeout(ok, 4000))]) : Promise.resolve();
  window.RP_ADM = { when, failed, shut, btn, waReady, names, forgetNames, whoText, whoNode };
})();
