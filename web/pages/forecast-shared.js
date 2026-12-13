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
  // the new look (13 Dec 2026): Web Awesome's controls on the Market prices pages. wv: a control's value, read from its value
  // attribute until Web Awesome has defined it (its components come once the page is idle: web/pages/wa-kit.js); btn: a
  // wa-button, "primary" aqua with navy words, else outlined ("small" a small one)
  // (once defined and on the page, a cleared control reads empty: never its first value from the attribute; a select left off
  // the page, as the one sheet of a file, keeps its attribute's value)
  const wv = el => customElements.get(el.localName) && el.isConnected ? (el.value ?? "") : (el.getAttribute("value") || "");
  const btn = (label, attrs, kind) => h("wa-button", Object.assign({ variant: kind === "primary" ? "brand" : "neutral", appearance: kind === "primary" ? "accent" : "outlined",
    size: kind === "small" ? "small" : null, type: "button" }, attrs || {}), label);
  // a wa-select of [value, words] pairs, the value given picked (the empty value is the placeholder: Web Awesome has no empty option)
  const pick = (attrs, opts, value) => h("wa-select", Object.assign({ value: value === undefined || value === null || value === "" ? null : value }, attrs),
    opts.filter(o => o[0] !== "" && o[0] !== null && o[0] !== undefined).map(([v, words]) => h("wa-option", { value: v }, words)));
  window.RP_FC = { exp, sgn, err, note, stat, wv, btn, pick };
})();
