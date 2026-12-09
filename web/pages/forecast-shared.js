/* Market prices > Yarn prices > Yarn forecast (web/pages/forecast.js) and Market prices > Yarn prices > Yarn forecast > Fabric cost ahead (web/pages/budget.js): the small helpers both pages
   use, moved here as they were from web/pages/forecast.js (one block per page, GP, 7 Dec 2026). Each page reads them from
   window.RP_FC. */
(function () {
  "use strict";
  const { h, fill, fmt } = RP.kit;
  // part F3-B (GP, 4 Dec 2026: every list the same table tool): the lists here (every yarn, our mills' and the price sites'
  // prices, the report's lists, Budget's fabrics) in the shared table, held in the browser; Export as shown writes them on
  // this page's own address
  const exp = name => ({ url: "/api/lists/forecast/download", method: "POST", name });
  const sgn = v => v === null || v === undefined ? "—" : (v > 0 ? "+" : v < 0 ? "−" : "") + fmt(Math.abs(v), 1);
  const err = (box, e) => fill(box, h("div", { class: "notice err", role: "alert" }, e.message || String(e)));
  const note = (text, kind) => h("div", { class: "notice" + (kind ? " " + kind : "") }, text);
  const stat = (lbl, val, sub) => h("div", { class: "card stat" }, h("div", { class: "lbl" }, lbl), h("div", { class: "val num" }, val), sub ? h("div", { class: "note" }, sub) : null);
  window.RP_FC = { exp, sgn, err, note, stat };
})();
