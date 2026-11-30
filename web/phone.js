/* Phones and touch screens (package C, 30 Nov 2026), for every page; its look is web/phone.css. Loaded after
   web/offline.js and before the pages; it only reads what the pages draw, and never changes a figure:
   - "Rs" and its figure are kept on one line wherever they are written (a span that does not wrap);
   - on a phone a big figure in a tile is said short in the Indian way (Rs 52.1 lakh, Rs 28.6 cr), the full figure in
     its title and a tap away;
   - on a touch screen a tap anywhere in a row's tick-box cell ticks it (the box itself is 16 px);
   - RPPhone.about(text) and RPPhone.fold(label, body) give a page its "About this page" and "Filters (n)" folds: open
     on a computer, folded on a phone. */
"use strict";
window.RPPhone = (function () {
  const PHONE = "(max-width: 699.98px), (max-height: 499.98px)";          // as Right cost (PHONE_Q in web/rightcost.js)
  const phone = () => matchMedia(PHONE).matches;
  const touch = () => matchMedia("(pointer: coarse)").matches;

  // ---------------------------------------------------------------- folds
  function button(label, body) {
    const b = document.createElement("button");
    b.type = "button"; b.className = body.classList.contains("about-txt") ? "about-btn" : "fold-btn"; b.textContent = label;
    b.setAttribute("aria-expanded", "false");
    b.addEventListener("click", () => { const open = !body.classList.contains("open"); body.classList.toggle("open", open); b.setAttribute("aria-expanded", String(open)); });
    return b;
  }
  // the page's explanation, behind "About this page" on a phone; the same paragraph as before on a computer
  function about(p) { p.classList.add("about-txt"); return [button("About this page", p), p]; }
  // a method, folded under its lead on every screen ("How this is worked out"): for the pages drawn outside web/pages/
  function how(...kids) {
    const d = document.createElement("details"), s = document.createElement("summary");
    d.className = "howfold"; s.textContent = "How this is worked out"; d.append(s);
    for (const k of kids.flat(Infinity)) if (k) d.append(typeof k === "string" ? Object.assign(document.createElement("p"), { textContent: k }) : k);
    return d;
  }
  // a part of a page (the filters) behind a button on a phone
  function fold(label, body) { body.classList.add("fold-body"); return [button(label, body), body]; }

  // ---------------------------------------------------------------- figures
  const MONEY = /(?:−|-)?Rs\s[0-9][0-9,]*(?:\.[0-9]+)?(?:\s(?:lakh|cr|crore)\b)?/g;
  const SKIP = new Set(["SCRIPT", "STYLE", "TEXTAREA", "INPUT", "SELECT", "OPTION", "BUTTON"]);
  function moneyIn(root) {
    // every "Rs 1,23,456" in the text, wrapped so it cannot break between "Rs" and the figure
    if (!root || root.nodeType !== 1 && root.nodeType !== 3) return;
    const texts = [];
    if (root.nodeType === 3) texts.push(root);
    else {
      if (root.closest && root.closest("svg, .money, textarea")) return;
      const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, { acceptNode: n => {
        const p = n.parentElement; if (!p || SKIP.has(p.tagName) || p.closest("svg, .money")) return NodeFilter.FILTER_REJECT;
        return /Rs\s[0-9]/.test(n.data) ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_SKIP; } });
      while (w.nextNode()) texts.push(w.currentNode);
    }
    for (const t of texts) {
      const p = t.parentElement; if (!p || SKIP.has(p.tagName) || p.closest("svg, .money")) continue;
      const s = t.data; MONEY.lastIndex = 0;
      if (!MONEY.test(s)) continue;
      // a cell that is only the figure: the cell itself stays on one line
      if (s.trim().match(MONEY) && s.trim().match(MONEY)[0] === s.trim() && p.childNodes.length === 1) { p.classList.add("money"); continue; }
      const frag = document.createDocumentFragment(); let at = 0; MONEY.lastIndex = 0; let m;
      while ((m = MONEY.exec(s))) {
        if (m.index > at) frag.append(s.slice(at, m.index));
        const span = document.createElement("span"); span.className = "money"; span.textContent = m[0]; frag.append(span);
        at = m.index + m[0].length;
      }
      if (at < s.length) frag.append(s.slice(at));
      t.replaceWith(frag);
    }
  }
  // Rs 45,67,891 -> Rs 52.1 lakh; Rs 12,34,56,789 -> Rs 28.6 cr (one decimal; none from 100 up)
  function short(text) {
    const m = String(text).trim().match(/^(−|-)?Rs\s?([0-9][0-9,]*)(?:\.[0-9]+)?$/); if (!m) return null;
    const v = Number(m[2].replace(/,/g, "")); if (!(v >= 1e5)) return null;
    const one = x => (x >= 100 ? x.toFixed(0) : x.toFixed(1)).replace(/\.0$/, "");
    return (m[1] ? "−" : "") + "Rs " + (v >= 1e7 ? one(v / 1e7) + " cr" : one(v / 1e5) + " lakh");
  }
  function tiles(root) {
    if (!phone() || !root.querySelectorAll) return;
    const els = root.matches && root.matches(".stile .sb, .pg .stat .val") ? [root] : root.querySelectorAll(".stile .sb, .pg .stat .val");
    for (const el of els) {
      const text = el.textContent.trim();
      if (text === el.dataset.full || text === el.dataset.abbr) continue;          // already done (shown short or in full)
      const s = short(text); if (!s) continue;
      el.dataset.full = text; el.dataset.abbr = s; el.title = text + " (tap for the full figure)";
      el.classList.add("figshort"); el.textContent = s;
    }
  }
  // a tap on a shortened figure shows it in full, and back
  document.addEventListener("click", e => {
    const el = e.target.closest && e.target.closest(".figshort"); if (!el) return;
    el.textContent = el.textContent.trim() === el.dataset.abbr ? el.dataset.full : el.dataset.abbr;
  });

  // ---------------------------------------------------------------- tables wider than a phone's screen
  // a line above says the figures are beside it ("Swipe sideways for the figures →"), the right edge fades while there is
  // more, and long names (a supplier, a mill) end in "…" with the whole name in their title, so figures come into view sooner
  const SCROLLERS = ".pg .table-wrap, .pdialog .gridscroll.sup, .pg .gridscroll.sup, .main .gridscroll.pgt";          // not Right cost's own list (package A)
  function edges(el) {
    const more = phone() && el.scrollWidth - el.clientWidth - el.scrollLeft > 4;
    el.classList.toggle("more-r", more);
    let hint = el.previousElementSibling && el.previousElementSibling.classList.contains("scrollhint") ? el.previousElementSibling : null;
    if (!hint && phone() && el.scrollWidth - el.clientWidth > 4) { hint = document.createElement("p"); hint.className = "scrollhint"; hint.textContent = "Swipe sideways for the figures →"; el.before(hint); }
    if (hint) hint.hidden = !(phone() && el.scrollWidth - el.clientWidth > 4 && el.scrollLeft < 4);
  }
  function cutNames(el) {
    if (!phone()) return;
    for (const td of el.querySelectorAll("td:not(.n):not(.wrap):not(.w)")) {
      if (td.dataset.cut) continue; td.dataset.cut = "1";
      const kids = [...td.childNodes];
      if (kids.length === 1 && kids[0].nodeType === 3 && kids[0].data.trim().length > 14) {
        const sp = document.createElement("span"); sp.className = "cut"; sp.textContent = kids[0].data; sp.title = kids[0].data.trim(); td.replaceChildren(sp);
      } else if (kids.length === 1 && kids[0].nodeType === 1 && kids[0].matches("button.code, a") && kids[0].textContent.trim().length > 14) {
        kids[0].classList.add("cut"); if (!kids[0].title) kids[0].title = kids[0].textContent.trim();
      }
    }
  }
  function tables(root) {
    if (!root.querySelectorAll) return;
    const els = root.matches && root.matches(SCROLLERS) ? [root] : [...root.querySelectorAll(SCROLLERS)];
    const up = root.closest && root.closest(SCROLLERS); if (up) els.push(up);
    for (const el of els) { cutNames(el); edges(el); }
  }
  document.addEventListener("scroll", e => { const t = e.target; if (t && t.matches && t.matches(SCROLLERS)) edges(t); }, true);
  addEventListener("resize", () => { for (const el of document.querySelectorAll(SCROLLERS)) edges(el); });
  document.addEventListener("toggle", e => { if (e.target.querySelectorAll) requestAnimationFrame(() => tables(e.target)); }, true);          // a table in a fold just opened

  let queued = new Set(), timer = 0;
  const run = () => { timer = 0; const list = [...queued]; queued = new Set(); for (const n of list) { if (!n.isConnected) continue; moneyIn(n); if (n.nodeType === 1) { tiles(n); tables(n); } } };
  new MutationObserver(recs => {
    for (const r of recs) for (const n of r.addedNodes) if (n.nodeType === 1 || n.nodeType === 3) queued.add(n.nodeType === 3 ? n.parentElement || n : n);
    if (queued.size && !timer) timer = requestAnimationFrame(run);
  }).observe(document.body, { childList: true, subtree: true });

  // ---------------------------------------------------------------- a tick-box's whole cell, on a touch screen
  document.addEventListener("click", e => {
    if (!touch() || (e.target.matches && e.target.matches("input, label, button, a, select"))) return;
    const cell = e.target.closest && e.target.closest("td"); if (!cell) return;
    const box = cell.querySelector(":scope > input.cb[type=checkbox]"); if (box && !box.disabled) box.click();
  });

  return { about, fold, how, phone, touch, short };
})();
