"""The browser checks' readers for the shared pieces and the tables (dec11 C17, CHECKS).

The app draws its menus, pop-ups, side sheets, toasts and tips with Web Awesome once its components are in
(web/pages/wa-kit.js), and with today's markup until then; its tables are today's <table class="grid"> and later AG Grid's
rows of divs. The checks read both through this one place, so a piece drawn another way changes one line here, not every
check:

- the selectors below match today's markup and Web Awesome's (the pieces keep their class names: .menu, .scrim .dialog,
  .scrim.confirm, .bsheet, #toast, .pgtip, .pginfo-pop; a desktop menu's rows are wa-dropdown-item, not button);
- launch(p) starts Chromium with UI_JS in every page it opens: window.rpUI, whose readers find a piece, say whether it is
  on screen (a Web Awesome host's own box is not what is seen: its part is), and read any table's headings, rows and
  cells, today's or AG Grid's;
- heads, rows, cells, row_count and shown are the same readers from Python.
"""
import json

# ------------------------------------------------------------------ the shared pieces (web/shell-base.js, FE-Kit)
MENU = ".menu"                                              # div.menu (a phone's sheet holds one) or wa-dropdown.menu
MENU_ITEM = ".menu :is(button, wa-dropdown-item)"           # a menu's rows
DIALOG = ".scrim .dialog"                                   # div.dialog in its .scrim, or wa-dialog.dialog in .scrim.wa
CONFIRM = ".scrim.confirm"                                  # confirmBox
SHEET = ".bsheet"                                           # div.bsheet or wa-drawer.bsheet
TOAST = "#toast"                                            # div#toast or wa-toast#toast
TIP = ".pgtip"                                              # showTip's tip: div.pgtip or wa-tooltip.pgtip


def menu_item(words):
    """A menu row holding these words (Playwright's :has-text)."""
    return f"{MENU_ITEM}:has-text({json.dumps(words)})"


# ------------------------------------------------------------------ the list tables (dec11 C15, track 1 step 2)
# AG Grid draws RP.table and RP.grid on a computer (web/pages/ag-table.js); a phone and the plain tables keep today's <table>.
# Each cell is still the page's own <td> (inside AG Grid's cell), so td[data-col=...], button.code and td.pin input.cb stay; a
# row, a heading and the table itself are AG Grid's. These name both, for the checks' selectors:
TABLE = ":is(table, .rpag)"                                  # TABLE + ".grid": today's table.grid or AG Grid's box
ROW = ":is(tbody tr, .ag-row)"                               # a row (AG Grid: one .ag-row holds its pinned cells too)
HEAD = ":is(thead th, .ag-header-cell)"                      # a heading
SCROLL = ":is(.gridscroll, .ag-grid-viewport)"               # the box the rows scroll in


# ------------------------------------------------------------------ in the page: window.rpUI
UI_JS = r"""(() => {
  const HOSTS = { "WA-DIALOG": '[part~="dialog"]', "WA-DRAWER": '[part~="dialog"]', "WA-TOOLTIP": '[part~="body"]', "WA-DROPDOWN": '[part~="menu"]', "WA-TOAST-ITEM": '[part~="toast-item"]' };
  // the box a person sees: a Web Awesome host's part (its own box is empty or the whole screen), else the element's
  const seen = el => { const p = el && HOSTS[el.tagName] && el.shadowRoot && el.shadowRoot.querySelector(HOSTS[el.tagName]); return p || el; };
  const box = el => { const b = seen(el).getBoundingClientRect(); return { x: b.x, y: b.y, width: b.width, height: b.height, top: b.top, left: b.left, right: b.right, bottom: b.bottom }; };
  const shown = el => { if (!el || !el.isConnected || el.closest("[hidden]")) return false;
    if (el.tagName === "WA-TOOLTIP" || el.tagName === "WA-DROPDOWN" || el.tagName === "WA-DIALOG" || el.tagName === "WA-DRAWER") { if (!el.open) return false; }
    const s = seen(el), b = s.getBoundingClientRect(), cs = getComputedStyle(s); return b.width > 0 && b.height > 0 && cs.visibility !== "hidden" && cs.display !== "none"; };
  const first = sel => [...document.querySelectorAll(sel)].find(shown) || null;
  // a table: today's <table> (its thead th and tbody tr), or AG Grid's (36: .ag-root-wrapper; one .ag-row a row, its pinned and
  // scrolled cells inside it; .ag-header-cell a heading); a selector may name AG Grid's box (.rpag) or anything round it
  const grid = sel => { const t = typeof sel === "string" ? document.querySelector(sel) : sel; if (!t) return null;
    if (t.matches("table")) return { el: t, ag: false };
    const ag = t.matches(".ag-root-wrapper") ? t : t.querySelector(".ag-root-wrapper"); return ag ? { el: ag, ag: true } : { el: t, ag: false }; };
  const agRows = g => [...g.el.querySelectorAll(".ag-row")].sort((a, b) => (+a.getAttribute("row-index")) - (+b.getAttribute("row-index")));
  const agCells = (g, r) => { const cols = [...g.el.querySelectorAll(".ag-header-row-column .ag-header-cell")].map(c => c.getAttribute("col-id"));
    const all = [...r.querySelectorAll(".ag-cell")]; return cols.map(id => all.find(c => c.getAttribute("col-id") === id)).filter(Boolean); };
  window.rpUI = {
    box, shown, first,
    menu: () => first(".menu"), menuItems: () => { const m = first(".menu"); return m ? [...m.querySelectorAll("button, wa-dropdown-item")] : []; },
    dialog: () => first(".scrim .dialog"), sheet: () => first(".bsheet"), toast: () => { const t = document.getElementById("toast"); return t && shown(t) ? t : null; },
    toastText: () => { const t = document.getElementById("toast"); if (!t || t.hidden) return ""; const m = t.querySelector(".tmsg"); return (m ? m.textContent : t.textContent || "").trim(); },
    tip: () => first(".pgtip"),
    // whether a piece holds the page (aria-modal, or a Web Awesome part opened as a modal <dialog>): "true" or null
    modal: el => !el ? null : el.getAttribute("aria-modal") === "true" || (seen(el) !== el && seen(el).matches(":modal")) ? "true" : null,
    // the dimming behind an open sheet or pop-up: today's body::after, or the Web Awesome part's ::backdrop
    dim: el => { const p = el && seen(el); return p && p !== el ? getComputedStyle(p, "::backdrop").backgroundColor : getComputedStyle(document.body, "::after").backgroundColor; },
    // a piece's role for a screen reader: its own, or its Web Awesome part's (wa-dialog's <dialog>)
    role: el => !el ? null : el.getAttribute("role") || (() => { const p = seen(el); return p !== el ? p.getAttribute("role") || (p.localName === "dialog" ? "dialog" : null) : null; })(),
    heads: sel => { const g = grid(sel); if (!g) return [];
      return g.ag ? [...g.el.querySelectorAll(".ag-header-row-column .ag-header-cell")].map(c => (c.querySelector(".rpag-head, .ag-header-cell-text") || c).textContent.trim())
        : [...g.el.querySelectorAll(":scope > thead th")].map(c => c.textContent.trim()); },
    rows: sel => { const g = grid(sel); if (!g) return []; return g.ag ? agRows(g) : [...g.el.querySelectorAll(":scope > tbody > tr")]; },
    cells: (sel, i) => { const g = grid(sel); if (!g) return []; const r = (g.ag ? agRows(g) : [...g.el.querySelectorAll(":scope > tbody > tr")])[i]; if (!r) return [];
      return g.ag ? agCells(g, r) : [...r.children]; },
    table: sel => { const g = grid(sel); if (!g) return null; const out = window.rpUI;
      return { heads: out.heads(sel), rows: out.rows(sel).map((_, i) => out.cells(sel, i).map(c => c.textContent.trim())) }; },
  };
})();"""


def launch(p, **kw):
    """Chromium with rpUI in every page of every context it opens (the checks make their contexts in many places)."""
    browser = p.chromium.launch(**kw)
    made = browser.new_context

    def new_context(*a, **k):
        ctx = made(*a, **k)
        ctx.add_init_script(UI_JS)
        return ctx
    browser.new_context = new_context
    made_page = browser.new_page

    def new_page(*a, **k):
        pg = made_page(*a, **k)
        pg.add_init_script(UI_JS)
        return pg
    browser.new_page = new_page
    return browser


# ------------------------------------------------------------------ from Python
def heads(page, table="table.grid"):
    """A table's headings, today's or AG Grid's."""
    return page.evaluate("s => window.rpUI.heads(s)", table)


def rows(page, table="table.grid"):
    """A table's rows as lists of their cells' words."""
    got = page.evaluate("s => window.rpUI.table(s)", table)
    return got["rows"] if got else []


def row_count(page, table="table.grid"):
    return page.evaluate("s => window.rpUI.rows(s).length", table)


def shown(page, sel):
    """Whether a piece is on screen as a person sees it (a Web Awesome host by its part's box)."""
    return page.evaluate("s => !!window.rpUI.first(s)", sel)


def role(page, sel):
    """The role a screen reader is told for a piece (a Web Awesome host: its part's)."""
    return page.evaluate("s => window.rpUI.role(document.querySelector(s))", sel)


def wait_shown(page, sel, timeout=3000):
    """Whether a piece comes on screen within `timeout` ms (a Web Awesome piece draws a frame after it is asked)."""
    try:
        page.wait_for_function("s => !!window.rpUI.first(s)", arg=sel, timeout=timeout)
        return True
    except Exception:  # noqa: BLE001 - the check that follows says what was there
        return False


def toast_text(page):
    return page.evaluate("() => window.rpUI.toastText()")


# ------------------------------------------------------------------ the look (dec11 check 12)
# the words on screen below 4.5:1 against what is behind them (3:1 for large words: 24 px, or 18.66 px bold), each as
# [element, words, ratio, colour, background]; behind = the first solid background up the tree, through a Web Awesome
# part when the words are slotted into one (a toast's words sit on its ink box, not on the page). Words over a picture or
# a gradient, faded, hidden or off screen are not measured.
CONTRAST_JS = r"""() => {
  const rgb = s => { const m = String(s).match(/rgba?\(([^)]+)\)/); if (!m) return null; const p = m[1].split(/[ ,\/]+/).filter(Boolean).map(Number); return { r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1 }; };
  const lum = c => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b); };
  const mix = (top, bot) => ({ r: top.r * top.a + bot.r * (1 - top.a), g: top.g * top.a + bot.g * (1 - top.a), b: top.b * top.a + bot.b * (1 - top.a), a: 1 });
  const up = e => e.assignedSlot || e.parentElement || (e.getRootNode && e.getRootNode().host) || null;
  const bgOf = el => { const layers = [];
    for (let e = el; e; e = up(e)) { const cs = getComputedStyle(e);
      if (cs.backgroundImage && cs.backgroundImage !== "none") return null;
      const c = rgb(cs.backgroundColor); if (c && c.a > 0) { layers.push(c); if (c.a >= 1) break; } }
    let out = { r: 255, g: 255, b: 255, a: 1 }; for (const c of layers.reverse()) out = mix(c, out); return out; };
  const bad = [], seen = new Set(), walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (walk.nextNode()) {
    const t = walk.currentNode, el = t.parentElement; if (!t.textContent.trim() || !el || seen.has(el)) continue; seen.add(el);
    if (el.closest("[hidden], [aria-hidden=true], :disabled, [aria-disabled=true], svg, script, style, noscript, option, .sr-only, .vh")) continue;
    const r = el.getBoundingClientRect(); if (!r.width || !r.height || r.bottom < 0 || r.top > innerHeight || r.right < 0 || r.left > innerWidth) continue;
    const cs = getComputedStyle(el); if (cs.visibility === "hidden") continue;
    let op = 1; for (let e = el; e; e = up(e)) op *= +getComputedStyle(e).opacity; if (op < 0.99) continue;
    const bg = bgOf(el); if (!bg) continue; let fg = rgb(cs.color); if (!fg) continue; fg = mix(fg, bg);
    const L1 = lum(fg), L2 = lum(bg), ratio = (Math.max(L1, L2) + 0.05) / (Math.min(L1, L2) + 0.05);
    const size = parseFloat(cs.fontSize), large = size >= 24 || (+cs.fontWeight >= 700 && size >= 18.66);
    if (ratio < (large ? 3 : 4.5)) bad.push([el.tagName.toLowerCase() + (el.className && typeof el.className === "string" ? "." + el.className.trim().split(/\s+/).join(".") : ""), t.textContent.trim().slice(0, 40), Math.round(ratio * 100) / 100, cs.color, `rgb(${Math.round(bg.r)}, ${Math.round(bg.g)}, ${Math.round(bg.b)})`]);
  }
  return bad;
}"""

# Web Awesome icons with nothing drawn (no <svg> in the icon's shadow root): a missing file or a library not registered
BLANK_ICONS_JS = """() => [...document.querySelectorAll('wa-icon')].concat(...[...document.querySelectorAll('*')].filter(e => e.shadowRoot).map(e => [...e.shadowRoot.querySelectorAll('wa-icon')]))
  .filter(i => !(i.shadowRoot && i.shadowRoot.querySelector('svg'))).map(i => (i.getAttribute('library') || 'default') + ':' + (i.getAttribute('name') || i.getAttribute('src') || '?'))"""


# Dec 11 C20-C27: an AG Grid table's columns fit their content: for each column (not the tick box) the room left beside
# its widest content (the heading as drawn, on two lines at most, or a cell's words) and whether its heading is cut;
# the box's width against its card's
FIT = """sel => { const host = document.querySelector(sel + ' .rpag'); if (!host) return null;
  const range = document.createRange(), wide = n => { range.selectNodeContents(n); return range.getBoundingClientRect().width; };
  const cols = [...host.querySelectorAll('.ag-header-cell[col-id]')].filter(h => !h.querySelector('input.cb')).map(h => {
    const id = h.getAttribute('col-id'), cs = getComputedStyle(h), pad = parseFloat(cs.paddingLeft) + parseFloat(cs.paddingRight);
    const g = h.querySelector('.rpag-head'), hl = h.querySelector('.hl') || g;
    let need = g ? g.getBoundingClientRect().width : 0;
    for (const c of host.querySelectorAll('.ag-cell[col-id="' + CSS.escape(id) + '"]')) {
      const td = c.querySelector('.rpag-td') || c.querySelector('.rpag-in'); if (td) { const p = getComputedStyle(c); need = Math.max(need, wide(td) + parseFloat(p.paddingLeft) + parseFloat(p.paddingRight) - pad); } }
    const w = h.getBoundingClientRect().width;
    return { id, w: Math.round(w), slack: Math.round(w - pad - need), cut: !!hl && (hl.scrollHeight > hl.clientHeight + 1 || hl.scrollWidth > hl.clientWidth + 1) }; });
  const wrap = host.closest('.gridwrap'), card = wrap ? wrap.parentElement : host.parentElement;
  return { cols, box: Math.round(host.getBoundingClientRect().width), card: Math.round(card.getBoundingClientRect().width) }; }"""
