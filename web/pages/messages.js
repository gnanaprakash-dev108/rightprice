/* Messages (FE-Messages, GP's plan of 18 Dec 2026): person-to-person messages. Not a page: no address of its own.
   window.RP_MESSAGES = { mountInbox(el), compose(opts), lineBox(el, lineKey), unread() }:
   - mountInbox(el): the list of this person's messages (avatar, name, "to you" / "to everyone" / "on <code>", time, unread
     dot, the words with each @Name marked, a table's first 4 rows then "+ N more rows"), Apply to Yarn prices (Admin, a table
     of yarn prices) with its "N found · M new", Reply, Open line, and Admin's Delete forever behind a small ⋮; "more" pages on.
     The messages shown are marked read (POST read); the unread count goes out as the event "rp:messages-unread".
   - compose(opts): New message (To with chips and the people picker, Everyone only when the server offers it, Ctrl+V of
     Excel cells as a table under the words, a phone's Paste table, N of 2,000 letters, Send). opts: { to:[{email,name}],
     line, reply_to, text, title, host, onSent, onBack }.
   - lineBox(el, lineKey): "Messages on this line", for the Right cost fabric page; its @ list greys out who cannot see it.
   - unread(): a promise of this person's unread count.
   The server is BE-Messages (/api/messages...). Loaded with the pages, before rightcost.js; it uses the shell's phone(),
   bottomSheet(), shutSheet(), menu() and toast() only when used. */
(function () {
  "use strict";
  const { h, fill, fmt } = RP.kit;
  const API = "/api/messages";
  const MAX_WORDS = 2000, MAX_ROWS = 200, MAX_COLS = 15, MAX_CELL = 200, PREVIEW = 4;
  const isPhone = () => typeof phone === "function" && phone();
  const say = (msg, ok) => { if (typeof toast === "function") toast(msg, ok !== false); };
  const me = () => (typeof RPA !== "undefined" && RPA.me) || {};
  const myEmail = () => String(me().email || "").toLowerCase();
  const X_SVG = '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg>';
  const BACK_SVG = '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19 12H5m6-6-6 6 6 6"/></svg>';

  // ------------------------------------------------------------------ the server
  // the server's plain words on a refusal ({"error": ...}, or FastAPI's {"detail": ...}) become the error's message
  async function call(path, method, body) {
    const o = { method: method || "GET", cache: "no-store" };
    if (body !== undefined) { o.headers = { "Content-Type": "application/json" }; o.body = JSON.stringify(body); }
    const r = await fetch(API + path, o);
    let d = null; try { d = await r.json(); } catch (e) { /* no JSON */ }
    if (!r.ok) { const e = new Error((d && (d.error || d.detail)) || `The server answered ${r.status}.`); e.status = r.status; throw e; }
    return d || {};
  }
  let lastUnread = null;
  function tellUnread(n) {
    if (typeof n !== "number") return;
    lastUnread = n;
    document.dispatchEvent(new CustomEvent("rp:messages-unread", { detail: { unread: n } }));
  }
  async function unread() {
    // offline: no ask (it is never kept, so it would make the offline bar say a page part is missing); the last count stands
    if (navigator.onLine === false) return lastUnread || 0;
    try { const d = await call("?box=inbox&limit=1"); tellUnread(d.unread); return d.unread || 0; }
    catch (e) { return lastUnread || 0; }
  }

  // ------------------------------------------------------------------ small pieces
  // today: the time; yesterday: "Yesterday"; before: the day (India time, FE-Kit's one style)
  function stamp(iso) {
    const w = RP.kit.when(iso), today = RP.kit.day(new Date()), yday = RP.kit.day(new Date(Date.now() - 864e5));
    if (w.startsWith(today + " ")) return w.slice(today.length + 1);
    if (w.startsWith(yday + " ")) return "Yesterday";
    return RP.kit.day(iso);
  }
  // an avatar's colour, the same for a person every time (FE-Kit's soft colours)
  const tone = s => { let n = 0; for (const c of String(s || "")) n = (n * 31 + c.charCodeAt(0)) >>> 0; return n % 4; };
  const avatar = (p, small) => h("span", { class: "msg-av msg-av" + tone(p && (p.email || p.name)) + (small ? " msg-av-s" : ""), "aria-hidden": "true" },
    (p && (p.initials || initialsOf(p.name))) || "?");
  const initialsOf = name => String(name || "").trim().split(/\s+/).slice(0, 2).map(w => w[0] || "").join("").toUpperCase();
  const reEsc = s => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  // the words, each "@Name" of a person the message names marked
  function words(text, people) {
    const names = [...new Set((people || []).map(p => p.name).filter(Boolean))].sort((a, b) => b.length - a.length);
    if (!names.length || !text) return [text || ""];
    const re = new RegExp("@(" + names.map(reEsc).join("|") + ")(?![\\w])", "g"), out = [];
    let at = 0, m;
    while ((m = re.exec(text))) { out.push(text.slice(at, m.index), h("span", { class: "msg-at" }, m[0])); at = m.index + m[0].length; }
    out.push(text.slice(at));
    return out;
  }
  const isNum = v => /^\s*[-+]?[\d,]*\.?\d+\s*%?\s*$/.test(String(v || ""));
  // a table: its first row the headings; figures to the right
  function tableEl(rows, opts) {
    opts = opts || {};
    const head = rows[0] || [], body = rows.slice(1), cols = Math.max(...rows.map(r => r.length), 0);
    const numCol = [...Array(cols)].map((_, c) => body.length > 0 && body.every(r => !String(r[c] || "").trim() || isNum(r[c])));
    const cell = (tag, v, c) => h(tag, { class: numCol[c] ? "n" : null, title: String(v || "").length > 24 ? String(v) : null }, String(v ?? ""));
    const shown = opts.limit ? body.slice(0, opts.limit) : body;
    return h("table", { class: "msg-t" },
      h("thead", {}, h("tr", {}, [...Array(cols)].map((_, c) => cell("th", head[c], c)))),
      h("tbody", {}, shown.map(r => h("tr", {}, [...Array(cols)].map((_, c) => cell("td", r[c], c))))));
  }
  const bodyRows = t => Math.max(0, (t.total_rows || (t.rows || []).length) - 1);         // the heading row is not counted
  function tablePreview(m) {
    const t = m.table; if (!t || !t.rows || !t.rows.length) return null;
    const more = bodyRows(t) - Math.min(PREVIEW, t.rows.length - 1);
    const box = h("div", { class: "msg-tbox" }, tableEl(t.rows, { limit: PREVIEW }),
      more > 0 ? h("button", { type: "button", class: "msg-more-rows", onclick: () => wholeTable(m) }, `+ ${fmt(more, 0)} more ${more === 1 ? "row" : "rows"}`) : null);
    return box;
  }
  // the whole table: a pop-up on a computer, a sheet on a phone
  function wholeTable(m) {
    const t = m.table, body = h("div", { class: "msg-whole" }, tableEl(t.rows));
    const title = `${m.from.name}'s table · ${fmt(bodyRows(t), 0)} rows`;
    if (isPhone() && typeof bottomSheet === "function") return bottomSheet(title, body, null, "msg-sheet");
    modal(title, body, null, "msg-whole-dlg");
  }
  // a pop-up of this block's own (a scrim, a card, a head with ×): Escape, a click beside it or × closes it
  function modal(title, body, foot, cls, headExtra) {
    const close = () => { s.remove(); removeEventListener("keydown", esc, true); };
    const esc = e => { if (e.key === "Escape" && s.isConnected && s === [...document.querySelectorAll(".msg-scrim")].pop()) { e.stopPropagation(); close(); } };
    const d = h("div", { class: "msg-dlg " + (cls || ""), role: "dialog", "aria-modal": "true", "aria-label": title },
      h("div", { class: "msg-dhead" }, h("h2", {}, title), headExtra || null, h("button", { type: "button", class: "msg-x", "aria-label": "Close", onclick: close, html: X_SVG })),
      h("div", { class: "msg-dbody" }, body), foot ? h("div", { class: "msg-dfoot" }, foot) : null);
    const s = h("div", { class: "msg-scrim", onmousedown: e => { if (e.target === s) close(); } }, d);
    document.body.append(s);
    addEventListener("keydown", esc, true);
    d.tabIndex = -1; d.focus({ preventScroll: true });          // the pop-up itself has the focus: Tab goes on to its first control
    return { el: s, dlg: d, close };
  }

  // ------------------------------------------------------------------ the inbox
  const IN = { el: null, list: [], more: false, busy: false, err: "", newIds: new Set() };
  function whoLine(m) {
    if (m.line) return h("span", { class: "msg-to" }, "on ", h("a", { class: "msg-code", href: "#item/" + encodeURIComponent(m.line.key), title: m.line.title || null, onclick: closeHosts }, m.line.code || m.line.key));
    if (m.everyone) return h("span", { class: "msg-to" }, "to everyone");
    const mine = myEmail(), others = (m.to || []).filter(p => String(p.email || "").toLowerCase() !== mine);
    if (m.from && String(m.from.email || "").toLowerCase() === mine) return h("span", { class: "msg-to" }, "to " + ((m.to || []).map(p => p.name).join(", ") || "—"));
    return h("span", { class: "msg-to" }, others.length ? `to you and ${others.length} more` : "to you");
  }
  // the bell's sheet (or this block's own panel) closed when a link leads to another page
  function closeHosts() {
    if (COMP.close) COMP.close();
    document.querySelectorAll(".msg-scrim").forEach(e => e.remove());
    if (window.RP_NOTIFY && typeof RP_NOTIFY.close === "function") RP_NOTIFY.close();
  }
  function itemEl(m, opts) {
    opts = opts || {};
    const unreadNow = IN.newIds.has(m.id) && !opts.thread;
    const acts = [];
    if (!opts.thread) {
      if (m.can_apply && !m.applied) acts.push(h("button", { type: "button", class: "btn fill msg-b", onclick: () => openApply(m) }, "Apply to Yarn prices"));
      acts.push(h("button", { type: "button", class: "btn line msg-b", onclick: () => reply(m) }, "Reply"));
      if (m.line) acts.push(h("button", { type: "button", class: "btn line msg-b", onclick: () => { closeHosts(); location.hash = "#item/" + encodeURIComponent(m.line.key); } }, "Open line"));
      if (m.yarn && m.can_apply && !m.applied) acts.push(h("span", { class: "msg-pill" }, `${fmt(m.yarn.found, 0)} found · ${fmt(m.yarn.new, 0)} new`));
    }
    const del = m.can_delete && !opts.thread ? h("button", { type: "button", class: "msg-dots", "aria-label": "More actions", "aria-haspopup": "menu",
      html: '<svg viewBox="0 0 24 24" width="16" height="16" fill="currentColor" aria-hidden="true"><circle cx="12" cy="5" r="1.8"/><circle cx="12" cy="12" r="1.8"/><circle cx="12" cy="19" r="1.8"/></svg>',
      onclick: e => menu(e.currentTarget, [{ label: "Delete forever", run: () => remove(m) }], { right: true, title: "Message" }) }) : null;
    return h("article", { class: "msg-item" + (unreadNow ? " unread" : ""), "data-id": m.id },
      avatar(m.from),
      h("div", { class: "msg-main" },
        h("div", { class: "msg-top" }, h("b", { class: "msg-who" }, m.from.name), opts.thread ? null : whoLine(m),
          h("span", { class: "msg-when" }, unreadNow ? h("span", { class: "msg-dot", "aria-label": "New" }) : null, stamp(m.at)), del),
        m.text ? h("div", { class: "msg-words" }, words(m.text, m.to)) : null,
        tablePreview(m),
        m.applied ? h("div", { class: "msg-applied" }, `✓ Applied by ${m.applied.by} · ${RP.kit.day(m.applied.at)}` + (m.applied.count ? ` · ${fmt(m.applied.count, 0)} prices` : "")) : null,
        acts.length ? h("div", { class: "msg-acts" }, acts) : null));
  }
  function drawInbox() {
    if (!IN.el || !IN.el.isConnected) return;
    fill(IN.el, h("div", { class: "msg-list" },
      IN.err ? h("p", { class: "msg-line msg-bad", role: "alert" }, IN.err) : null,
      !IN.list.length && !IN.busy && !IN.err ? h("p", { class: "msg-line msg-empty" }, "No messages yet.") : null,
      IN.list.map(m => itemEl(m)),
      IN.busy && !IN.list.length ? h("p", { class: "msg-line" }, "Loading…") : null,
      IN.more ? h("div", { class: "msg-morebar" }, h("button", { type: "button", class: "btn line msg-b", disabled: IN.busy ? true : null, onclick: () => loadInbox(true) }, IN.busy ? "Loading…" : "More")) : null));
  }
  async function loadInbox(more) {
    if (IN.busy) return;
    IN.busy = true; IN.err = ""; drawInbox();
    try {
      const before = more && IN.list.length ? "&before=" + encodeURIComponent(IN.list[IN.list.length - 1].id) : "";
      const d = await call("?box=inbox&limit=50" + before);
      const got = d.messages || [];
      got.filter(m => !m.read).forEach(m => IN.newIds.add(m.id));
      IN.list = more ? IN.list.concat(got) : got; IN.more = !!d.more;
      tellUnread(d.unread);
      const ids = got.filter(m => !m.read).map(m => m.id);
      if (ids.length) call("/read", "POST", { ids }).then(r => { got.forEach(m => { if (ids.includes(m.id)) m.read = true; }); tellUnread(r.unread); }).catch(() => null);
    } catch (e) { IN.err = e.message; }
    IN.busy = false; drawInbox();
  }
  function mountInbox(el) {
    IN.el = el; IN.list = []; IN.more = false; IN.newIds = new Set();
    el.classList.add("msg-inbox");
    loadInbox(false);
    return { reload: () => loadInbox(false) };
  }
  async function remove(m) {
    try {
      await call("/" + encodeURIComponent(m.id), "DELETE");
      IN.list = IN.list.filter(x => x.id !== m.id); drawInbox();
      Object.values(LINES).forEach(L => { L.list = L.list.filter(x => x.id !== m.id); drawLine(L); });
      say("Deleted forever.");
    } catch (e) { say(e.message, false); }
  }
  function reply(m) {
    const mine = myEmail(), seen = new Set([mine]), to = [];
    for (const p of [m.from].concat(m.to || [])) { const e = String(p.email || "").toLowerCase(); if (e && !seen.has(e)) { seen.add(e); to.push({ email: p.email, name: p.name }); } }
    compose({ to, line: m.line ? m.line.key : null, reply_to: m.id, title: "Reply", everyone: !!m.everyone && !to.length });
  }

  // ------------------------------------------------------------------ the people picker
  // a list under a box: arrows move, Enter picks, Escape closes; a person who cannot see the line is greyed and not pickable
  function picker(host, opts) {
    const P = { items: [], at: 0, el: h("div", { class: "msg-pick", role: "listbox", hidden: true }) };
    host.append(P.el);
    const pickable = it => it.everyone || it.can_see !== false;
    P.show = (people, q) => {
      q = String(q || "").toLowerCase();
      const found = people.filter(p => !q || String(p.name || "").toLowerCase().includes(q) || String(p.email || "").toLowerCase().startsWith(q));
      const items = found.filter(pickable).concat(found.filter(p => !pickable(p)));      // who can see the line first, the greyed after
      P.items = items; P.at = Math.max(0, items.findIndex(pickable));
      if (!items.length) { P.hide(); return; }
      fill(P.el, opts.head ? h("div", { class: "msg-pick-h" }, opts.head) : null,
        items.map((p, i) => h("div", { class: "msg-pick-r" + (i === P.at ? " on" : "") + (pickable(p) ? "" : " off"), role: "option", "aria-disabled": pickable(p) ? null : "true",
          "aria-selected": i === P.at ? "true" : "false",
          onmousedown: e => { e.preventDefault(); if (pickable(p)) opts.pick(p); } },
        p.everyone ? h("span", { class: "msg-av msg-av-s msg-av-all", "aria-hidden": "true" }, "All") : avatar(p, true),
        h("span", { class: "msg-pick-n" }, p.name), h("span", { class: "msg-pick-role" }, pickable(p) ? (p.role || "") : "Can't see this line"))));
      P.el.hidden = false;
    };
    P.hide = () => { P.el.hidden = true; P.items = []; };
    P.open = () => !P.el.hidden && P.items.length > 0;
    P.key = e => {
      if (!P.open()) return false;
      const step = d => { let i = P.at; for (let n = 0; n < P.items.length; n++) { i = (i + d + P.items.length) % P.items.length; if (pickable(P.items[i])) break; } P.at = i;
        [...P.el.querySelectorAll(".msg-pick-r")].forEach((r, j) => { r.classList.toggle("on", j === i); r.setAttribute("aria-selected", j === i ? "true" : "false"); }); };
      if (e.key === "ArrowDown") { step(1); e.preventDefault(); return true; }
      if (e.key === "ArrowUp") { step(-1); e.preventDefault(); return true; }
      if (e.key === "Enter" || e.key === "Tab") { const p = P.items[P.at]; if (p && pickable(p)) { e.preventDefault(); opts.pick(p); return true; } }
      if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); P.hide(); return true; }
      return false;
    };
    return P;
  }
  // "@word" just before the caret in a box: [where the @ is, the word], or null
  function atWord(box) {
    const v = box.value.slice(0, box.selectionStart || 0), m = /(^|\s)@([^\s@]{0,30})$/.exec(v);
    return m ? [v.length - m[2].length - 1, m[2]] : null;
  }
  function putMention(box, p) {
    const w = atWord(box); if (!w) return;
    const end = box.selectionStart, ins = "@" + p.name + " ";
    box.value = box.value.slice(0, w[0]) + ins + box.value.slice(end);
    const at = w[0] + ins.length; box.setSelectionRange(at, at);
    box.dispatchEvent(new Event("input"));
  }
  const peopleCache = {};
  function people(line) {
    const k = line || "";
    if (!peopleCache[k]) peopleCache[k] = call("/people" + (line ? "?line=" + encodeURIComponent(line) : "")).catch(e => { delete peopleCache[k]; throw e; });
    return peopleCache[k];
  }

  // ------------------------------------------------------------------ pasted Excel cells
  // tab-separated text (Excel's text/plain): a cell in quotes may hold tabs, new lines and "" for a quote
  function parseTsv(text) {
    const rows = []; let row = [], cell = "", q = false, i = 0;
    text = String(text).replace(/\r\n?/g, "\n");
    while (i < text.length) {
      const c = text[i];
      if (q) { if (c === '"' && text[i + 1] === '"') { cell += '"'; i += 2; continue; } if (c === '"') { q = false; i++; continue; } cell += c; i++; continue; }
      if (c === '"' && cell === "") { q = true; i++; continue; }
      if (c === "\t") { row.push(cell); cell = ""; i++; continue; }
      if (c === "\n") { row.push(cell); rows.push(row); row = []; cell = ""; i++; continue; }
      cell += c; i++;
    }
    if (cell !== "" || row.length) { row.push(cell); rows.push(row); }
    return rows;
  }
  function parseHtml(html) {
    const doc = new DOMParser().parseFromString(html, "text/html"), t = doc.querySelector("table");
    if (!t) return null;
    return [...t.rows].map(tr => [...tr.cells].map(td => td.textContent.replace(/\s+/g, " ").trim()));
  }
  // rows of cells tidied: blank rows and blank trailing columns dropped, each cell at most 200 letters.
  // -> { rows, cols, total, cut, refused }
  function tidyTable(raw) {
    let rows = (raw || []).map(r => r.map(c => String(c ?? "").trim().slice(0, MAX_CELL))).filter(r => r.some(c => c !== ""));
    if (rows.length < 2) return null;
    let cols = Math.max(...rows.map(r => r.length));
    while (cols > 0 && rows.every(r => !r[cols - 1])) cols--;
    if (cols < 2) return null;
    rows = rows.map(r => { const x = r.slice(0, cols); while (x.length < cols) x.push(""); return x; });
    if (cols > MAX_COLS) return { refused: `That table has ${cols} columns: a message may hold at most ${MAX_COLS}. Use Upload for wider tables.` };
    const total = rows.length, cut = total - 1 > MAX_ROWS;          // rows[0] is the heading: up to 200 rows under it
    return { rows: cut ? rows.slice(0, MAX_ROWS + 1) : rows, cols, total, cut };
  }
  // what a paste holds: a table (Excel's cells), or null for plain words (pasted as they are)
  function tableFromClipboard(text, html) {
    if (text && /\t/.test(text)) return tidyTable(parseTsv(text));
    if (html && /<table/i.test(html)) return tidyTable(parseHtml(html));
    return null;
  }

  // ------------------------------------------------------------------ New message
  const COMP = { close: null };
  function compose(opts) {
    opts = opts || {};
    if (COMP.close) COMP.close();
    const C = { to: (opts.to || []).map(p => ({ email: p.email, name: p.name, role: p.role || "" })), everyone: !!opts.everyone, table: null, note: "", err: "", busy: false, ppl: null, offerAll: false };
    const phoneNow = isPhone();
    const toIn = h("input", { type: "text", class: "msg-toin", placeholder: phoneNow ? "@ or a name" : "Type @ or a name", "aria-label": "To", autocomplete: "off" });
    const chips = h("div", { class: "msg-chips" });
    const toBox = h("div", { class: "msg-tofield", onclick: e => { if (e.target === toBox || e.target === chips) toIn.focus(); } }, chips, toIn);
    const toWrap = h("div", { class: "msg-pickhost" }, toBox);
    const box = h("textarea", { class: "msg-text", rows: "3", maxlength: String(MAX_WORDS), "aria-label": "Message", placeholder: "Write a message. Ctrl+V pastes Excel cells as a table." });
    box.value = opts.text || "";
    const tslot = h("div", { class: "msg-tslot" });
    // the @ list opens right under the words (above a pasted table), so it never covers the counter or Send
    const textWrap = h("div", { class: "msg-pickhost" }, box);
    const msgBox = h("div", { class: "msg-box", onclick: e => { if (e.target === msgBox) box.focus(); } }, textWrap, tslot);
    const counter = h("span", { class: "msg-count" });
    const errLine = h("p", { class: "msg-line msg-bad", role: "alert", hidden: true });
    const sendBtn = h("button", { type: "button", class: "btn fill msg-send", onclick: () => send() }, "Send");

    const drawChips = () => fill(chips,
      C.everyone ? h("span", { class: "msg-chip" }, "Everyone", h("button", { type: "button", "aria-label": "Remove Everyone", onclick: () => { C.everyone = false; drawChips(); } }, "×")) : null,
      C.to.map(p => h("span", { class: "msg-chip" }, p.name + (p.role ? " · " + p.role : ""),
        h("button", { type: "button", "aria-label": "Remove " + p.name, onclick: () => { C.to = C.to.filter(x => x.email !== p.email); drawChips(); } }, "×"))));
    const addTo = p => {
      if (p.everyone) C.everyone = true;
      else if (!C.to.some(x => x.email === p.email)) C.to.push({ email: p.email, name: p.name, role: p.role || "" });
      drawChips();
    };
    const drawCount = () => { fill(counter, `${fmt(box.value.length, 0)} of ${fmt(MAX_WORDS, 0)} letters` + (phoneNow ? "" : " · tables up to 200 rows")); };
    const drawTable = () => {
      if (!C.table) { fill(tslot, C.note ? h("p", { class: "msg-line msg-bad" }, C.note) : null); return; }
      const t = C.table;
      fill(tslot, h("div", { class: "msg-tbox msg-tbox-c" }, tableEl(t.rows)),
        h("div", { class: "msg-tfoot" }, h("span", {}, `${phoneNow ? "" : "Pasted from Excel: "}${fmt(t.rows.length - 1, 0)}${t.cut ? " of " + fmt(t.total - 1, 0) : ""} rows × ${fmt(t.cols, 0)} columns` + (t.cut ? ". Use Upload for more" : "")),
          h("button", { type: "button", class: "msg-link", onclick: () => { C.table = null; C.note = ""; drawTable(); box.focus(); } }, "Remove table")));
    };
    const takeTable = t => {
      if (!t) return false;
      if (t.refused) { C.note = t.refused; C.table = null; drawTable(); return true; }
      C.table = t; C.note = ""; drawTable(); return true;
    };
    // the people: the server's list for this message (a line's: who can see it); Everyone first where it is offered
    const loadPeople = () => people(opts.line).then(d => { C.ppl = d.people || []; C.offerAll = !!d.everyone && !opts.line; return C.ppl; });
    const choices = () => (C.offerAll && !C.everyone ? [{ everyone: true, name: "Everyone", role: "The whole team", email: "*" }] : []).concat((C.ppl || []).filter(p => !C.to.some(x => x.email === p.email)));
    const toPick = picker(toWrap, { pick: p => { addTo(p); toIn.value = ""; toPick.hide(); toIn.focus(); } });
    const boxPick = picker(textWrap, { head: opts.line ? "Can see this line" : null, pick: p => { putMention(box, p); addTo(p); boxPick.hide(); box.focus(); } });
    toIn.addEventListener("input", () => { const q = toIn.value.replace(/^@/, "").trim(); if (!toIn.value) { toPick.hide(); return; } loadPeople().then(() => toPick.show(choices(), q)).catch(e => showErr(e.message)); });
    toIn.addEventListener("keydown", e => {
      if (toPick.key(e)) return;
      if (e.key === "Backspace" && !toIn.value && (C.to.length || C.everyone)) { if (C.to.length) C.to.pop(); else C.everyone = false; drawChips(); }
    });
    toIn.addEventListener("blur", () => setTimeout(() => toPick.hide(), 120));
    const mentionCheck = () => { const w = atWord(box); if (!w) { boxPick.hide(); return; } loadPeople().then(() => boxPick.show((C.ppl || []), w[1])).catch(() => null); };
    box.addEventListener("input", () => { drawCount(); mentionCheck(); });
    box.addEventListener("keydown", e => { if (boxPick.key(e)) return; if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); send(); } });
    box.addEventListener("blur", () => setTimeout(() => boxPick.hide(), 120));
    box.addEventListener("paste", e => {
      const cd = e.clipboardData; if (!cd) return;
      const text = cd.getData("text/plain"), html = cd.getData("text/html");
      if (!text && !html) { if ([...(cd.items || [])].some(i => i.kind === "file")) e.preventDefault(); return; }          // a picture: left out
      const t = tableFromClipboard(text, html);
      if (t) { e.preventDefault(); takeTable(t); }
    });
    // a phone: Paste table reads the clipboard where the browser allows it
    const pasteBtn = phoneNow ? h("button", { type: "button", class: "btn line msg-b", onclick: async () => {
      try {
        if (!navigator.clipboard || !navigator.clipboard.readText) throw new Error("no clipboard");
        const t = tableFromClipboard(await navigator.clipboard.readText(), "");
        if (!takeTable(t)) { C.note = "No table on the clipboard: copy the cells in Excel first."; C.table = null; drawTable(); }
      } catch (err) { C.note = "This browser does not let RightPrice read the clipboard: long-press in the message box and Paste."; drawTable(); }
    } }, "Paste table") : null;
    const mentionBtn = phoneNow ? h("button", { type: "button", class: "btn line msg-b", onclick: () => {
      const p = box.selectionStart || box.value.length, pre = box.value.slice(0, p), add = (pre && !/\s$/.test(pre) ? " " : "") + "@";
      box.value = pre + add + box.value.slice(p); box.focus(); box.setSelectionRange(p + add.length, p + add.length); box.dispatchEvent(new Event("input"));
    } }, "@ Mention") : null;
    const showErr = msg => { errLine.textContent = msg; errLine.hidden = !msg; };

    async function send() {
      if (C.busy) return;
      const text = box.value.trim();
      if (!C.to.length && !C.everyone && !opts.line) return showErr("Pick who it is to.");
      if (!text && !C.table) return showErr("Write a message or paste a table.");
      C.busy = true; sendBtn.disabled = true; showErr("");
      try {
        const m = await call("", "POST", { to: C.to.map(p => p.email), everyone: C.everyone, line: opts.line || null, text, table: C.table ? C.table.rows : null, reply_to: opts.reply_to || null });
        say("Sent.");
        close();
        if (typeof opts.onSent === "function") opts.onSent(m);
        if (m && m.line) { const L = LINES[m.line.key]; if (L) { L.list.push(m); drawLine(L); } }
      } catch (e) { showErr(e.message); }
      finally { C.busy = false; sendBtn.disabled = false; }
    }

    const title = opts.title || "New message";
    const form = h("div", { class: "msg-compose" },
      h("label", { class: "msg-lbl" }, "To"), toWrap,
      h("label", { class: "msg-lbl" }, "Message"), msgBox,
      h("div", { class: "msg-under" }, counter, phoneNow ? h("span", {}, "Up to 200 rows") : h("span", {}, "Ctrl+V pastes a table")),
      phoneNow ? h("div", { class: "msg-tools" }, pasteBtn, mentionBtn) : null,
      errLine,
      phoneNow ? null : h("div", { class: "msg-foot" }, h("button", { type: "button", class: "btn line msg-b2", onclick: () => close() }, "Cancel"), sendBtn));
    let el, close;
    const back = typeof opts.onBack === "function" ? () => { close(); opts.onBack(); } : null;
    if (opts.host) {
      el = opts.host;
      fill(el, h("div", { class: "msg-chead" }, back ? h("button", { type: "button", class: "msg-x", "aria-label": "Back", onclick: back, html: BACK_SVG }) : null, h("h2", {}, title)), form);
      close = () => { COMP.close = null; fill(el); if (typeof opts.onClose === "function") opts.onClose(); };
    } else if (phoneNow && typeof bottomSheet === "function") {
      el = bottomSheet(title, form, null, "msg-sheet msg-csheet");
      const head = el.querySelector(".bshead"), x = head && head.querySelector(".bsx");
      if (head) head.insertBefore(sendBtn, x);
      close = () => { COMP.close = null; if (el.isConnected) { if (typeof shutSheet === "function") shutSheet(); else el.remove(); } };
    } else {
      const s = h("div", { class: "msg-scrim msg-side-scrim", onmousedown: e => { if (e.target === s) close(); } },
        el = h("div", { class: "msg-panel", role: "dialog", "aria-modal": "true", "aria-label": title },
          h("div", { class: "msg-chead" }, back ? h("button", { type: "button", class: "msg-x", "aria-label": "Back", onclick: back, html: BACK_SVG }) : null, h("h2", {}, title),
            h("button", { type: "button", class: "msg-x", "aria-label": "Close", onclick: () => close(), html: X_SVG })), form));
      const esc = e => { if (e.key === "Escape" && s.isConnected && !toPick.open() && !boxPick.open()) { e.stopPropagation(); close(); } };
      document.body.append(s); addEventListener("keydown", esc, true);
      close = () => { COMP.close = null; s.remove(); removeEventListener("keydown", esc, true); };
    }
    COMP.close = close;
    drawChips(); drawCount(); drawTable();
    loadPeople().catch(e => showErr(e.message));
    setTimeout(() => { try { (C.to.length || C.everyone ? box : toIn).focus({ preventScroll: true }); } catch (e) { /* gone */ } }, 0);
    return { el, close, pasteTable: t => takeTable(tidyTable(t)) };
  }

  // ------------------------------------------------------------------ Messages on this line (the fabric page)
  const LINES = {};
  function drawLine(L) {
    if (!L.el) return;          // drawn before its page puts the slot in place, too
    if (L.hidden) { fill(L.el); L.el.hidden = true; return; }
    L.el.hidden = false;
    if (!L.card) {
      L.box = h("input", { type: "text", class: "msg-linein", maxlength: String(MAX_WORDS), placeholder: isPhone() ? "Message · @ a name" : "Write a message; @ names a person", "aria-label": "Message on this line", autocomplete: "off" });
      L.box.value = L.draft || "";
      L.err = h("p", { class: "msg-line msg-bad", role: "alert", hidden: true });
      L.send = h("button", { type: "button", class: "btn fill msg-send", onclick: () => lineSend(L) }, "Send");
      L.thread = h("div", { class: "msg-thread" });
      L.count = h("span", { class: "msg-lcount" });
      L.form = h("div", { class: "msg-pickhost msg-lform" }, h("div", { class: "msg-lrow" }, L.box, L.send), L.err);
      L.pick = picker(L.form, { head: "Can see this line", pick: p => { putMention(L.box, p); L.named.set(p.email, p.name); L.pick.hide(); L.box.focus(); } });
      L.box.addEventListener("input", () => { L.draft = L.box.value; const w = atWord(L.box); if (!w) { L.pick.hide(); return; }
        people(L.key).then(d => { L.ppl = d.people || []; L.pick.show(L.ppl, w[1]); }).catch(() => null); });
      L.box.addEventListener("keydown", e => { if (L.pick.key(e)) return; if (e.key === "Enter") { e.preventDefault(); lineSend(L); } });
      L.box.addEventListener("blur", () => setTimeout(() => L.pick.hide(), 120));
      L.card = h("section", { class: "msg-lcard", "aria-label": "Messages on this line" }, h("div", { class: "msg-lhead" }, h("h3", {}, "Messages on this line"), L.count), L.thread, L.form);
    }
    fill(L.count, L.list.length ? fmt(L.list.length, 0) : "");
    fill(L.thread, L.loading && !L.list.length ? h("p", { class: "msg-line" }, "Loading…") : L.list.length ? L.list.map(m => itemEl(m, { thread: true })) : h("p", { class: "msg-line msg-empty" }, "No messages on this line yet."));
    L.form.hidden = !L.canPost;
    if (L.el.firstChild !== L.card) fill(L.el, L.card);
    L.thread.scrollTop = L.thread.scrollHeight;
  }
  async function lineSend(L) {
    const text = L.box.value.trim();
    if (!text || L.busy) return;
    // the people named: each picked whose "@Name" is still in the words
    const to = [...L.named].filter(([, name]) => text.includes("@" + name)).map(([email]) => email);
    L.busy = true; L.send.disabled = true; L.err.hidden = true;
    try {
      const m = await call("", "POST", { to, everyone: false, line: L.key, text, table: null, reply_to: null });
      L.list.push(m); L.box.value = ""; L.draft = ""; L.named.clear(); drawLine(L);
    } catch (e) { L.err.textContent = e.message; L.err.hidden = false; }
    finally { L.busy = false; L.send.disabled = false; }
  }
  function lineBox(el, lineKey) {
    const L = LINES[lineKey] = LINES[lineKey] || { key: lineKey, list: [], named: new Map(), canPost: false, draft: "", hidden: false };
    // drawn again by its page: the card, its words typed and the focus kept (the same element moves into the new place)
    const hadFocus = L.box && document.activeElement === L.box;
    L.el = el; el.classList.add("msg-lslot");
    L.loading = !L.loaded;
    drawLine(L);
    if (hadFocus) try { L.box.focus({ preventScroll: true }); } catch (e) { /* gone */ }
    const now = Date.now();
    if (!L.asked || now - L.asked > 15000) {
      L.asked = now;
      call("/line/" + encodeURIComponent(lineKey)).then(d => { L.list = d.messages || []; L.canPost = !!d.can_post; L.hidden = false; })
        .catch(e => { if (e.status === 403 || e.status === 404) L.hidden = true; else { L.list = L.list || []; } })
        .finally(() => { L.loading = false; L.loaded = true; drawLine(L); });
    }
    return el;
  }

  // ------------------------------------------------------------------ Apply to Yarn prices (Admin)
  const monthWords = (ym, short) => { const [y, mo] = String(ym).split("-").map(Number); if (!y || !mo) return String(ym);
    return new Date(Date.UTC(y, mo - 1, 1)).toLocaleString("en-GB", { month: short ? "short" : "long", timeZone: "UTC" }) + " " + y; };
  const sign = v => (v > 0 ? "+" : v < 0 ? "−" : "") + fmt(Math.abs(v), Math.abs(v) % 1 ? 2 : 0);
  async function openApply(m) {
    const A = { m, d: null, rows: [], month: null, busy: false, err: "", yarns: null };
    const phoneNow = isPhone();
    const monthSel = h("select", { class: "msg-month", "aria-label": "Month" });
    const body = h("div", { class: "msg-apply" }, h("p", { class: "msg-line" }, "Loading…"));
    const note = h("span", { class: "msg-anote" });
    const save = h("button", { type: "button", class: "btn fill msg-b2", onclick: () => doSave() }, "Save");
    const cancel = h("button", { type: "button", class: "btn line msg-b2", onclick: () => shut() }, "Cancel");
    const errLine = h("p", { class: "msg-line msg-bad", role: "alert", hidden: true });
    const foot = [h("div", { class: "msg-afoot" }, note, h("span", { class: "msg-asp" }), cancel, save), errLine];
    const from = `${phoneNow ? "" : "from "}${m.from.name} · ${stamp(m.at)}`;
    let shut;
    if (phoneNow && typeof bottomSheet === "function") {
      const top = h("div", { class: "msg-atop" }, h("span", { class: "msg-afrom" }, from), monthSel);
      const sh = bottomSheet("Apply to Yarn prices", [top, body], foot, "msg-sheet msg-asheet");
      shut = () => { if (sh.isConnected) { if (typeof shutSheet === "function") shutSheet(); else sh.remove(); } };
    } else {
      const md = modal("Apply to Yarn prices", body, foot, "msg-apply-dlg", [h("span", { class: "msg-afrom" }, from), h("span", { class: "msg-asp" }), h("span", { class: "msg-mlbl" }, "Month"), monthSel]);
      shut = md.close;
    }
    monthSel.addEventListener("change", () => load(monthSel.value));
    const ticked = () => A.rows.filter(r => r.tick);
    const drawFoot = () => {
      const n = ticked().length;
      fill(note, `${fmt(n, 0)} ticked` + (phoneNow ? "" : ` · saved as one rate version, by you, noted "From ${m.from.name}'s message"`));
      save.textContent = `Save ${fmt(n, 0)} ${n === 1 ? "price" : "prices"}`;
      save.disabled = !n || A.busy ? true : null;
    };
    const change = r => r.change === null || r.change === undefined ? h("span", { class: "msg-dash" }, "—")
      : r.change === 0 ? h("span", { class: "msg-same" }, "same")
      : h("span", { class: (r.change > 0 ? "msg-up" : "msg-down") + (r.big ? " msg-big" : ""), title: r.big ? "A change of more than 10%" : null },
        sign(r.change) + (r.pct !== null && r.pct !== undefined && !phoneNow ? ` · ${fmt(Math.abs(r.pct), 1)}%` : ""), r.big ? h("span", { class: "msg-bigtag" }, ">10%") : null);
    const yarnList = async () => {
      if (A.yarns) return A.yarns;
      try { const d = await (await fetch("/api/yarn-prices?month=" + encodeURIComponent(A.month), { cache: "no-store" })).json(); A.yarns = (d.rows || []).map(x => x.key); }
      catch (e) { A.yarns = []; }
      return A.yarns;
    };
    const pickYarn = async (r, cell) => {
      const list = await yarnList(), id = "msg-yl-" + Math.random().toString(36).slice(2);
      const inp = h("input", { type: "text", class: "msg-ypick", list: id, placeholder: "Pick a yarn", "aria-label": "Yarn for " + r.given });
      const done = () => { const v = inp.value.trim(); if (list.includes(v)) { r.yarn = v; r.via = "picked"; r.add_new = false; r.tick = true; } draw(); };
      inp.addEventListener("change", done); inp.addEventListener("keydown", e => { if (e.key === "Enter") done(); if (e.key === "Escape") draw(); });
      fill(cell, inp, h("datalist", { id }, list.map(k => h("option", { value: k }))));
      inp.focus();
    };
    const yarnCell = r => {
      const cell = h("td", { class: "msg-ay" });
      if (r.yarn) fill(cell, r.yarn, r.via === "similar" ? h("span", { class: "msg-sim" }, phoneNow ? "" : " (similar name)") : r.via === "picked" ? h("span", { class: "msg-sim" }, " (picked)") : null);
      else if (r.add_new) fill(cell, h("span", { class: "msg-pill" }, "New yarn"), " ", h("button", { type: "button", class: "msg-link", onclick: () => { r.add_new = false; r.tick = false; draw(); } }, "Undo"));
      else fill(cell, h("span", { class: "msg-grey" }, "Not in the list"), phoneNow ? null : [" ",
        h("button", { type: "button", class: "msg-link", onclick: () => pickYarn(r, cell) }, "Pick a yarn"), h("span", { class: "msg-sep" }, " · "),
        h("button", { type: "button", class: "msg-link", onclick: () => { r.add_new = true; r.tick = true; draw(); } }, "Add as new")]);
      return cell;
    };
    const canTick = r => !!(r.yarn || r.add_new);
    const tickBox = r => h("input", { type: "checkbox", class: "msg-cb", checked: r.tick ? true : null, disabled: canTick(r) ? null : true, "aria-label": "Save " + r.given,
      onchange: e => { r.tick = e.target.checked; drawFoot(); syncAll(); } });
    let allBox = null;
    const syncAll = () => { if (!allBox) return; const ok = A.rows.filter(canTick); allBox.checked = ok.length > 0 && ok.every(r => r.tick); allBox.indeterminate = !allBox.checked && ok.some(r => r.tick); };
    function draw() {
      if (A.err) { fill(body, h("p", { class: "msg-line msg-bad", role: "alert" }, A.err)); drawFoot(); return; }
      if (!A.d) return;
      allBox = h("input", { type: "checkbox", class: "msg-cb", "aria-label": "Tick every row", onchange: e => { A.rows.filter(canTick).forEach(r => { r.tick = e.target.checked; }); draw(); } });
      const rows = A.rows;
      if (phoneNow) {
        fill(body, h("table", { class: "msg-ytab msg-ytab-p" },
          h("thead", {}, h("tr", {}, h("th", {}, ""), h("th", {}, "Yarn"), h("th", { class: "n" }, "Now"), h("th", { class: "n" }, "New"))),
          h("tbody", {}, rows.map(r => h("tr", { class: r.big ? "big" : null },
            h("td", { class: "msg-acb" }, tickBox(r)),
            h("td", {}, h("div", {}, r.yarn || r.given), r.yarn && r.yarn !== r.given ? h("div", { class: "msg-given" }, `“${r.given}”`) : null,
              !r.yarn ? h("div", {}, r.add_new ? h("span", { class: "msg-pill" }, "New yarn") : [h("span", { class: "msg-grey" }, "Not in the list"), " ",
                h("button", { type: "button", class: "msg-link", onclick: () => { r.add_new = true; r.tick = true; draw(); } }, "Add as new")]) : null),
            h("td", { class: "n" }, r.now === null || r.now === undefined ? "—" : fmt(r.now, 0)),
            h("td", { class: "n" }, h("div", { class: "msg-new" }, fmt(r.price, 0)), h("div", {}, change(r))))))));
      } else {
        fill(body, h("table", { class: "msg-ytab" },
          h("thead", {}, h("tr", {}, h("th", { class: "msg-acb" }, allBox), h("th", {}, "In the message"), h("th", {}, "Yarn in the list"), h("th", { class: "n" }, "Rs/kg now"), h("th", { class: "n" }, "New"), h("th", { class: "n" }, "Change"))),
          h("tbody", {}, rows.map(r => h("tr", { class: r.big ? "big" : null },
            h("td", { class: "msg-acb" }, tickBox(r)), h("td", {}, r.given), yarnCell(r),
            h("td", { class: "n" }, r.now === null || r.now === undefined ? "—" : fmt(r.now, 0)),
            h("td", { class: "n msg-new" }, fmt(r.price, 0)), h("td", { class: "n" }, change(r)))))));
      }
      syncAll(); drawFoot();
    }
    async function load(month) {
      A.err = ""; A.yarns = null;
      const keep = new Map(A.rows.map(r => [r.given, r]));
      try {
        const d = await call("/" + encodeURIComponent(m.id) + "/yarn" + (month ? "?month=" + encodeURIComponent(month) : ""));
        A.d = d; A.month = d.month;
        A.rows = (d.rows || []).map(r => { const was = keep.get(r.given), o = Object.assign({ add_new: false }, r);
          if (was && was.via === "picked" && !o.yarn) { o.yarn = was.yarn; o.via = "picked"; }
          if (was && was.add_new && !o.yarn) o.add_new = true;
          o.tick = was ? was.tick && (!!o.yarn || o.add_new) : !!o.yarn; return o; });
        fill(monthSel, (d.months && d.months.length ? d.months : [d.month]).map(x => h("option", { value: x, selected: x === d.month ? true : null }, monthWords(x, phoneNow))));
        monthSel.value = d.month;
      } catch (e) { A.err = e.message; }
      draw();
    }
    async function doSave() {
      const rows = ticked(); if (!rows.length || A.busy) return;
      A.busy = true; drawFoot(); errLine.hidden = true;
      try {
        const res = await call("/" + encodeURIComponent(m.id) + "/yarn", "POST", { month: A.month, rows: rows.map(r => ({ given: r.given, price: r.price, yarn: r.yarn || null, add_new: !r.yarn && !!r.add_new })) });
        m.applied = { by: me().name || me().email || "you", at: new Date().toISOString(), count: res.saved + (res.added || 0) };
        shut();
        say(`Saved ${fmt(res.saved, 0)} ${res.saved === 1 ? "price" : "prices"}` + (res.added ? `, added ${fmt(res.added, 0)} ${res.added === 1 ? "yarn" : "yarns"}` : "") + ` to ${monthWords(A.month)}.`);
        drawInbox();
      } catch (e) { errLine.textContent = e.message; errLine.hidden = false; }
      finally { A.busy = false; drawFoot(); }
    }
    drawFoot();
    load(null);
  }

  window.RP_MESSAGES = { mountInbox, compose, lineBox, unread, _parse: { tableFromClipboard, parseTsv, tidyTable } };
})();
