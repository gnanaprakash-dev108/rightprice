"""Checks the screens in a browser: every page of the shell opens, in light and dark and at phone width, with no error
in the browser's console, the main paths work, and each role is offered only what it may do.

Run: RIGHTPRICE_TEST_DATABASE_URL=postgresql://postgres@127.0.0.1:54329/postgres python check_browser.py
It must print ALL OK. It needs Python's playwright package and its Chromium (on GitHub: pip install playwright;
python -m playwright install --with-deps chromium), and a test PostgreSQL (PostgreSQL is RightPrice's only store).

What it does: starts the app on a temporary data folder and a throwaway database made for the run on the test server
RIGHTPRICE_TEST_DATABASE_URL names (dropped at the end; the rate master that comes with the code; nothing in data/ is
touched, DATABASE_URL from the environment is never used, and a setting naming an Azure server is refused), then in
Chromium, each page and
each path opened in a fresh tab (a first load, as from a bookmark or a reload). First the purchase file that came with
the code is loaded through the app (stage 2's purchase history), so every page is checked with it in place.
1. every page of the shell (Home, Prices, Right cost, a fabric's page, a supplier's page) and every tab of the
   New cost popup, in light and in dark at 1366 x 900 and in light at 390 x 844: it draws (nothing left on "Loading...",
   no "could not be loaded"), carries its heading or its tab, shows the theme's colours (computed, not only the switch),
   on a phone nothing reaches past the screen's edge (the page, its own box, or a part cut off where it cannot be
   scrolled to), and the console stays empty; and stage 2's screens in the same three looks: a Fab group opened from
   Right cost's Fab group column (its chart drawn, its codes listed), the price popup from the same row (its chart with
   the group's other codes; Escape closes it), the list of Fab groups and Purchase files; the Fab library (GP, 28 Nov
   2026: a list made of the deployed extract loaded first) found by a code, and a code's page; on a phone Right cost shows
   cards first (each with the price, the should-cost, the gap and its verdict), the list chosen in its Sort and filter;
1b. Right cost made readable (GP's UI review, 30 Nov 2026): at 1280 x 800 the columns money first (fabric code, supplier,
   paid, should-cost, gap %, gap Rs, verdict) with Paid and Should-cost in view, the code and the supplier frozen when
   scrolled right, no header cut short, no column shown that is empty for every row; a column ticked under Columns and a
   saved order kept after a reload, Reset to default; the Suppliers tab's headers whole and its sort offering exactly its
   columns; on an iPhone SE, an iPhone 13 and a Pixel 7: cards first with no figure broken, the toolbar one row, the list
   freezing only the code with no Image column and Columns in the menu, the whole page scrolling with the table's header
   row pinned, the Suppliers tab as cards (name, metres, paid against should-cost, Push count), nothing sideways;
2. the main paths: Create cost (the example, Qlty-1, as /api/cost gives it: Rs 198.48 on a fresh made-up rate master, with the rates it is on under the figure; Add to list
   adds a row; Print prints the cost alone, the cost in light colours and the shell left in its theme); Right cost's Upload quotes
   (part F2: a mill sheet checked, then kept, its rows with their Items group, its alert and the rail's count; a sheet in
   its own layout mapped; the Negotiation desk, Mills and What-if, on a computer and an iPhone 13; Uploads and Plan
   purchases); Compare of two rows handed over, each side costed on today's rates; the pack of those rows and its A4 landscape print (the pack
   alone in light colours); a Right cost row opened in Create cost, from the fabric's page and from its Negotiation tab,
   at the row's should-cost; the keys (Ctrl+F is the browser's find except on the list; Escape closes a chart's tooltip
   before the popup); the supplier page and a Prices page printing at their own type size with no other page's print
   rules; a rate table saved; prices brought in; a cotton price added (with Enter); a mill cost sheet's draft applied
   (and after it every page answers at once: Right cost is worked out again in the background);
   the rate master's lists read afresh for each popup (a yarn added since shows without a reload); stage 5's dated yarn
   rates (a rate entered on Yarn prices shows in its card and moves the purchase orders of its month, and no other;
   Bring in prices adds its rows as dated rates after asking the month and GST); a bookmark of the retired /classic;
   stage 2: a purchase order's price popup from its page and the Fab group from the popup, a code's popup from the
   group's page, a group found on the list of Fab groups, an upload's detail on Purchase files and the purchase file
   loaded again from that page (read in the background, changing nothing), and a purchase-order file chosen and uploaded
   on that page; Create cost, the pack and a page of the shell printed in dark colours come out on white paper (no dark
   edge with background graphics ticked), and Yarn prices' table starts on page 1; the usual range over time: the group
   page's slider and the popup's (a period chosen works the figures out again, every purchase stays on the chart); the
   Fab library: a code found, its page and its Fab group, a list uploaded from the page;
3. with users and roles on (stage 3): a Viewer, a Buyer, a Rates editor and an Admin each see only the buttons their role
   may use; each walks every address (every page, every tab of the popup, Right cost, a fabric's page, a supplier's
   page, Users and roles, a Fab group, the list of Fab groups, Purchase files, the Fab library): what the role may open draws, what it may not says so, the menus offer exactly
   what it may open, and the server is asked for nothing it refuses; and the same walk for a Buyer with each page
   unticked in turn; someone signed in but never added gets no New cost popup from its address.
4. phones and offline (package C, 30 Nov 2026): the manifest and its icons; the side panel on a small phone (folds after a
   page is picked and at a tap beside it, its menus a sheet inside the screen, 44 px to tap, the right item lit); the
   price popup's heading and close staying in view, and the popup closing with the address; no page scrolling sideways
   on a small phone or a phone on its side; offline after one visit (the service worker of the deployed version, the
   last data shown with "You're offline – showing data from ...", a change saying it needs a connection).
5. block names (docs/BLOCKS.md, 1 Dec 2026): with users and roles on, an admin with "Show block names" on sees on every page
   of the map's table the block label it gives, and none in the side panel; off, none; a Buyer never (block_labels).
A crash fails the run like any check, and whenever something failed the data folder and the servers' logs are kept.

0. the smoke test (named blocks, step 2): every page of the shell and every tab of the New cost popup opened once on a
   computer (1440 x 900) and an iPhone 13: drawn, no error in the console, the page not scrolling sideways.
Section 2 runs in parts (2-create, 2-calc, 2-fabric, 2-supplier, 2-prices, 2-packageb, 2-forecast, 2-classic, 2-groups,
2-library, 2-pilot, 2-files), each setting up its own data, so that any of them can run without the others.

Some blocks only: RIGHTPRICE_CHECK_BLOCKS=FE-Fabric-Page runs the sections tagged with those blocks (CHECK_TAGS below) and
the smoke test; section 1 then opens only those blocks' pages (every page for FE-Shell, FE-Kit and a shared block). Not
set: every section.
One shard only: RIGHTPRICE_CHECK_SHARD=2/3 python check_browser.py runs the second of three shares of the sections above
(smoke, 1, 1b, 1c, 2's parts, package C's phones and offline, package D, package E, 3, blocks), shared out by the time each
takes (SECTIONS below); the shards of one n together run every section once. Each shard starts the app and loads the purchase file and the Fab library
first, and prints ALL OK or SOMETHING FAILED of its own. Not set: every section, as before. GitHub's full run uses six
shards, dealt by the fixed table SHARDS below (RIGHTPRICE_CHECK_SHARD=i/6); any other n is dealt by time (a run of a few
blocks uses up to three).
"""
import io
import json
import re
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import traceback
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
NEEDS_TEST_DB = ("check_browser.py runs the app on PostgreSQL (its only store): set RIGHTPRICE_TEST_DATABASE_URL to a test server "
                 "(never the live one), e.g. RIGHTPRICE_TEST_DATABASE_URL=postgresql://postgres@127.0.0.1:54329/postgres")


class TestDatabase:
    """A throwaway database for this run on the test server RIGHTPRICE_TEST_DATABASE_URL names; drop() removes it."""

    def __init__(self, name=None):
        self.admin = os.environ.get("RIGHTPRICE_TEST_DATABASE_URL", "").strip()
        if not self.admin:
            raise SystemExit(NEEDS_TEST_DB)
        if "azure.com" in self.admin.split("@")[-1] or self.admin == os.environ.get("DATABASE_URL", "").strip():
            raise SystemExit("RIGHTPRICE_TEST_DATABASE_URL names the live database: the checks never run on it")
        import psycopg
        from urllib.parse import urlsplit, urlunsplit
        self.name = name or f"rp_browser_{os.getpid()}"
        with psycopg.connect(self.admin, autocommit=True, connect_timeout=10) as conn:
            conn.execute(f'DROP DATABASE IF EXISTS "{self.name}" WITH (FORCE)')
            conn.execute(f'CREATE DATABASE "{self.name}"')
        u = urlsplit(self.admin)
        self.url = urlunsplit((u.scheme, u.netloc, "/" + self.name, u.query, u.fragment))

    def drop(self):
        import psycopg
        with psycopg.connect(self.admin, autocommit=True, connect_timeout=10) as conn:
            conn.execute(f'DROP DATABASE IF EXISTS "{self.name}" WITH (FORCE)')


DB = {"url": None}          # the run's database (main() makes it); every App started uses it
DESK, PHONE = {"width": 1366, "height": 900}, {"width": 390, "height": 844}
# a phone's tab row (GP, 13 Dec 2026, on IA v3 Q4): the page's main button (+ New cost, Upload purchase file) in the tab row at
# its right, the tabs alone sliding sideways in the room left: one line, every tab reachable by sliding and clear of the
# button, the tab picked in view, the button 44 px high with its name. Takes [the tabs' selector, the button's selector].
TABROW_BTN = """([rs, bs]) => { const row = document.querySelector(rs), btn = document.querySelector(bs);
  if (!row || !btn) return { found: false };
  const R = () => row.getBoundingClientRect(), b = btn.getBoundingClientRect(), r = R(), tabs = [...row.querySelectorAll('.tab')];
  const on = row.querySelector('.tab.on, [aria-selected="true"]'), o = on && on.getBoundingClientRect(), keep = row.scrollLeft;
  const tops = tabs.map(t => Math.round(t.getBoundingClientRect().top)), mid = (b.top + b.bottom) / 2;
  const reach = []; row.scrollLeft = 0;
  for (const t of tabs) { let q = t.getBoundingClientRect(), w = R(); if (q.right > w.right) { row.scrollLeft += q.right - w.right; q = t.getBoundingClientRect(); w = R(); }
    reach.push(q.left >= w.left - 1 && q.right <= w.right + 1 && q.right <= b.left + 1); }
  row.scrollLeft = keep;
  return { found: true, inRow: mid >= r.top && mid <= r.bottom && r.right <= b.left + 1 && b.right <= innerWidth + 1,
    oneLine: tops.every(t => Math.abs(t - tops[0]) <= 1), slides: /auto|scroll/.test(getComputedStyle(row).overflowX),
    reach: reach.every(Boolean) && reach.length > 0, onInView: !!o && o.left >= r.left - 1 && o.right <= r.right + 1,
    btnH: Math.round(b.height), name: (btn.getAttribute('aria-label') || btn.textContent || '').trim(), sideways: document.documentElement.scrollWidth - innerWidth }; }"""
# the space rule (GP, 17 Dec 2026, "Right cost is the model for space"): on a list page at 1366 x 800 the first table starts
# high (its top at 160 px or less) and no paragraph of more than one line stands between the title and it. Section 1 measures
# the pages anyone opens; the admin's own pages (Change record, Switches, Health, Errors) open only with users and roles on:
# checks/foundation_browser.py measures them, signed in as an admin
SPACE_RULE = """() => { const seen = e => e.getClientRects().length && e.getBoundingClientRect().height > 0;
  const t = [...document.querySelectorAll('.main :is(.ag-root-wrapper, table)')].find(seen) || [...document.querySelectorAll('.main .rpt')].find(seen);
  const h1 = document.querySelector('.main h1'), top = t ? Math.round(t.getBoundingClientRect().top) : null;
  const tall = [...document.querySelectorAll('.main p')].filter(p => seen(p) && h1 && !p.closest('.pginfo-pop, .ag-root-wrapper, table, .menu')
      && p.getBoundingClientRect().top >= h1.getBoundingClientRect().bottom - 1 && (top === null || p.getBoundingClientRect().bottom <= top + 1))
    .filter(p => { const cs = getComputedStyle(p), lh = parseFloat(cs.lineHeight) || parseFloat(cs.fontSize) * 1.5; return p.getBoundingClientRect().height > lh * 1.5; })
    .map(p => p.textContent.trim().slice(0, 60));
  return { top, tall }; }"""
TABROW_OK = lambda t: t.get("found") and t["inRow"] and t["oneLine"] and t["slides"] and t["reach"] and t["onInView"] and t["btnH"] >= 44 and t["name"] and t["sideways"] <= 1
# the pages of the shell: address, the heading it shows
# (IA v3: the heading is the section's, its tabs under it: Yarn prices holds Yarn forecast and Bring in prices; Mill rate card
# holds Rate card and Mill cost sheets; an old address opens in its new section. GP, 13 Dec 2026: Yarn forecast and Mill cost
# sheets carry their own titles, and Home's page is titled Home, as its menu)
PAGES = [("dashboard", "Home"), ("market", "Market prices"), ("yarn", "Yarn prices"), ("cotton", "Cotton prices"),
         ("intake", "Yarn prices"), ("rates", "Mill rate card"), ("ratecard", "Mill rate card"), ("settings", "Calculation settings"),
         ("costsheets", "Mill cost sheets"), ("fx", "Exchange rates"), ("forecast", "Yarn forecast"), ("budget", "Yarn forecast"),          # stage 6
         ("forecast/sources", "Yarn prices"), ("forecast/mills", "Yarn prices"), ("forecast/report", "Yarn forecast"), ("forecast/settings", "Yarn forecast"),
         ("uploads", "Quote uploads"), ("plan", "Plan purchases"),           # part F2: Right cost's uploads (IA v3 part G13: Quote uploads); Purchases > Plan purchases
         ("all-uploads", "Uploads"),           # IA v3 part H: the Uploads page (every upload's batch)
         ("cotton-in", "Cotton prices"), ("fx-in", "Exchange rates")]          # IA v3 part D: the Bring in tabs of Cotton prices and Exchange rates
POPUP_TABS = [("cost", "New cost"), ("bulk", "Bulk upload")]          # IA v3: New cost's popup (part H: Bulk upload, FE-BulkUpload)
# the colours each theme gives (computed): the page's background, a page's text, a card
THEME = {"light": ("rgb(242, 240, 235)", "rgb(15, 23, 42)", "rgb(255, 255, 255)"), "dark": ("rgb(11, 17, 32)", "rgb(229, 231, 235)", "rgb(21, 29, 46)")}          # IA v3 (FE-Kit's --rp-*)
# the browser may be offline from the web font; that is not a fault of the app
IGNORE = ("fonts.googleapis.com", "fonts.gstatic.com")
DRAWN = """sel => { const r = document.querySelector(sel); return !!r && r.textContent.trim() !== 'Loading...' && r.children.length > 0 && !r.querySelector('.skelpage') }"""          # a page's grey outline (package E) is not the page


def track_requests(page):
    """Keeps the page's requests in flight (page.pending; the web font's aside), for settle()."""
    page.pending = set()
    page.on("request", lambda r: page.pending.add(r) if not any(x in r.url for x in IGNORE) else None)
    page.on("requestfinished", lambda r: page.pending.discard(r))
    page.on("requestfailed", lambda r: page.pending.discard(r))
    return page


def until(page, js, arg=None, timeout=30000):
    """A condition wait that never raises (10 Dec 2026, in place of a fixed wait): whether `js` came true within `timeout` ms.
    The check that follows reports what it finds either way."""
    try:
        page.wait_for_function(js, arg=arg, timeout=timeout)
        return True
    except Exception:  # noqa: BLE001 - the check that follows says what was there
        return False


OFF_BAR = """re => { const o = document.querySelector('#offline'); return !!o && !o.hidden && new RegExp(re).test(o.innerText) }"""          # the offline line says this


def settle(page, quiet=0.1, limit=10.0):
    """A condition wait in place of a fixed one (10 Dec 2026): until the page (track_requests) has had no request in flight
    for `quiet` seconds, so every answer it asked for (a refusal too) is in; at most `limit` seconds."""
    if not hasattr(page, "pending"):        # a page made without track_requests: its requests from now on
        track_requests(page)
    end, calm = time.time() + limit, None
    while time.time() < end:
        if page.pending:
            calm = None
        elif calm is None:
            calm = time.time()
        elif time.time() - calm >= quiet:
            return True
        page.wait_for_timeout(25)
    return False


def wa_pick(page, sel, value):
    """Pick a value in a Web Awesome select (wa-select, the Market prices pages' new look of 13 Dec 2026), as a person's pick
    does: once Web Awesome has defined it, its value set and its change sent (Playwright's select_option reads a <select> only)."""
    page.wait_for_function("s => { const e = document.querySelector(s); return !!e && !!customElements.get('wa-select') && e.matches(':defined') }", arg=sel)
    page.evaluate("([s, v]) => { const e = document.querySelector(s); e.value = v; e.dispatchEvent(new Event('input', { bubbles: true })); e.dispatchEvent(new Event('change', { bubbles: true })); }", [sel, value])


def ready(page, quiet=0.3, limit=20.0):
    """A page opened (or a tab clicked) has drawn: no grey outline or "Loading..." left in .main, and its requests in
    (settle; the page made with track_requests). In place of a fixed 1.5 to 2.5 s (10 Dec 2026)."""
    until(page, """() => { const m = document.querySelector('.main'); return !!m && !m.querySelector('.skel, .skelpage')
        && !/^\\s*Loading\\.\\.\\.\\s*$/.test(m.innerText) }""", timeout=limit * 1000)
    return settle(page, quiet, limit)


# package A's cards on a phone are "Detailed" since package E (the compact rows are the first view): its checks ask for them
DETAILED = """try { localStorage.setItem('rc-density', '"detailed"'); } catch (e) {}"""
# how far anything reaches past what can be seen or scrolled to, with where: the document or the page's own box scrolling
# sideways; the box, or what holds it, past the screen's edge (the shell would cut it off); a part of the page cut off by
# something that hides what overflows it (a part that scrolls, or ends in "...", is reachable)
SIDEWAYS = """sel => { const b = document.querySelector(sel); if (!b) return [0, ''];
  let worst = [Math.max(document.documentElement.scrollWidth - innerWidth, b.scrollWidth - b.clientWidth), 'scrolls sideways'];
  const more = (v, what) => { if (v > worst[0]) worst = [v, what]; };
  for (let e = b; e && e !== document.body; e = e.parentElement) { const r = e.getBoundingClientRect(); more(r.right - innerWidth, 'past the right edge: ' + e.className); more(-r.left, 'past the left edge: ' + e.className); }
  for (const el of b.querySelectorAll('*')) {
    if (el.closest('svg')) continue;
    const r = el.getBoundingClientRect(); if (!r.width || !r.height) continue;
    for (let a = el.parentElement; a && a !== b; a = a.parentElement) {
      const cs = getComputedStyle(a), ox = cs.overflowX;
      if (ox === 'auto' || ox === 'scroll' || cs.textOverflow === 'ellipsis') break;
      if (ox === 'hidden' || ox === 'clip') { const ar = a.getBoundingClientRect(), what = 'cut off: ' + el.tagName.toLowerCase() + '.' + el.className + ' in .' + a.className;
        more(r.right - ar.right, what); more(ar.left - r.left, what); break; }
    }
  }
  return [Math.round(worst[0]), worst[1]]; }"""
PAGE_RULES = """() => [...document.styleSheets].some(ss => { try { return [...ss.cssRules].some(r => r instanceof CSSPageRule ||
    (r instanceof CSSMediaRule && [...r.cssRules].some(x => x instanceof CSSPageRule))); } catch (e) { return false; } })"""
# an element's own text and its type size on screen, in px
TYPE = """sels => sels.map(s => { const e = document.querySelector(s); if (!e) return [s, '', 0];
    return [s, [...e.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join('').trim(), parseFloat(getComputedStyle(e).fontSize)] })"""
# what each address needs (GP's permissions, rules/access.py): the shell's pages, and the New cost popup's tabs; a page
# or tab not named here needs nothing. Written out here, not read from web/access.js, so a wrong need there shows.
NEEDS = {"dashboard": "page:dashboard", "suppliers": "page:rightcost", "market": "page:prices", "yarn": "page:prices", "cotton": "page:prices", "rates": "page:rates", "freight": "page:rates", "samples": "page:groups",
         "ratecard": "page:rates", "settings": "page:rates", "costsheets": "page:costsheets",           # IA v3 part E7: Rates and settings
         "intake": ("do:edit_rates", "page:forecast"),          # IA v3 D8: the three ways in, or Data sources and Our mills' prices (either opens it)
         "rightcost": "page:rightcost", "item": "page:rightcost", "supplier": "page:rightcost", "users": "page:users",
         "cost": "page:cost", "compare": "page:cost", "uploads": "page:list", "plan": "page:plan_purchases", "pack": "page:pack",
         "group": "page:groups", "groups": "page:groups", "purchase-files": "page:purchase_files",         # stage 2 (web/pages/purchases-*.js)
         "fab-library": "page:fab_library",                                                               # the Fab library (web/pages/purchases-fab-library.js)
         "purchase-lines": "page:purchase_lines", "fx": "page:prices",                                     # every purchase line; Market prices > Exchange rates
         "forecast": "page:forecast", "budget": "page:forecast", "forecast/sources": "page:forecast", "forecast/mills": "page:forecast",
         "forecast/report": "page:forecast", "forecast/settings": "page:forecast"}                                         # stage 6 (web/pages/forecast.js)
NEEDS["blendyarns"] = "page:prices"          # Blend yarns' old address: Yarn prices, this month (D6, 14 Dec 2026)
NEEDS.update({"bulk": "do:upload", "cotton-in": {"all": ("page:prices", "do:edit_rates")}, "fx-in": {"all": ("page:prices", "do:edit_rates")}})          # IA v3: New cost > Bulk upload; the Bring in tabs
# what the menus offer (IA v3): Home's, Market prices' and Rates and settings' sections, each tab of them this person sees
# (not the ones not built yet), and the New cost popup's tabs
OFFERED = """() => [...Object.entries(CONFIG.sections).filter(([, s]) => ["home", "market", "rates"].includes(s.menu))
    .flatMap(([k]) => sectionTabs(k).filter(t => !(t[2] && t[2].soon)).map(t => t[0])), ...CONFIG.popupTabs.map(t => t[0])]"""
# how many of these elements have a box drawn round them (a border or a background): stage 2's .note stays on its pages
BOXED = """sel => [...document.querySelectorAll(sel)].map(e => getComputedStyle(e)).filter(c => c.borderTopWidth !== '0px' || c.backgroundColor !== 'rgba(0, 0, 0, 0)').length"""
# Right cost's cards: the labels of each card's figures and whether it says its verdict; any figure broken over two lines;
# every card inside the screen's width
CARDS = """() => { const cs = [...document.querySelectorAll('.cards .card')].slice(0, 30);
  const working = !!document.querySelector('.chips .working');
  return { labels: cs.map(c => [...[...c.querySelectorAll('.mv small')].map(s => s.textContent), !!c.querySelector('.fig.range') || working]),
    broken: [...document.querySelectorAll('.mv b, .grid td.n:not(.rpag-td), .suptab td.n:not(.rpag-td), .rpag .ag-cell.n .rpag-in')].filter(b => b.getBoundingClientRect().height > parseFloat(getComputedStyle(b).fontSize) * 2.4 && b.tagName === 'B').length,
    inside: cs.every(c => c.getBoundingClientRect().right <= innerWidth) } }"""
# a phone's compact rows (package E; IA v3 part G12, picture 08: one card per fabric): each card's code and should-cost, its
# quote, its verdict, figures whole, inside the screen
CROWS = """() => { const rs = [...document.querySelectorAll('.crows .crow')].slice(0, 30), working = !!document.querySelector('.chips .working');
  const bad = rs.map(r => { const box = r.getBoundingClientRect(), c3 = (r.querySelector('.c3') || {}).textContent || '';
      const ok = !!r.querySelector('.c1 .ccode') && !!r.querySelector('.c1 .rc-sh') && /^(Paid|Quoted) /.test(c3.trim())
        && (!!r.querySelector('.c3 .pill') || working || /Duplicate of|Older quote/.test(r.textContent)) && box.right <= innerWidth && box.left >= 0
        && [...r.querySelectorAll('.rc-sh, .rc-gap, .rc-fr')].every(b => b.getBoundingClientRect().height < parseFloat(getComputedStyle(b).fontSize) * 2.2);
      return ok ? null : r.textContent.slice(0, 80); }).filter(Boolean);
  return { ok: rs.length > 0 && !bad.length, bad: bad.slice(0, 3), n: rs.length,
    lines2: rs.every(r => { const c = r.querySelector('.c2'); return c.getBoundingClientRect().height < parseFloat(getComputedStyle(c).fontSize) * 2.2; }),
    heights: rs.slice(0, 6).map(r => Math.round(r.getBoundingClientRect().height)) } }"""
# Right cost's list: the columns in order, which are frozen, any header cut short, where Paid and Should-cost sit, and a
# column shown though empty for every row in view (its cells all blank)
GRID = """() => { const t = document.querySelector(':is(.gridscroll, .ag-grid-viewport)'), heads = [...document.querySelectorAll('.grid :is(thead th, .ag-header-cell)')], cols = heads.map(x => x.dataset.col || '');
  const box = (id, sel) => { const e = document.querySelector(sel || '.grid :is(thead th, .ag-header-cell)[data-col=' + id + ']'); if (!e) return null; const r = e.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.right)]; };
  const rows = [...document.querySelectorAll('.grid :is(tbody tr, .ag-row)')];
  const blank = cols.map((c, i) => c && !['status', 'remarks', 'rowstatus'].includes(c) && rows.length && rows.every(r => !((r.cells || r.querySelectorAll('.ag-cell'))[i] && (r.cells || r.querySelectorAll('.ag-cell'))[i].textContent.trim())) ? c : null).filter(Boolean);
  return { cols, pinned: heads.filter(x => (x.classList.contains('pin') || !!x.closest('.ag-grid-pinned-left-cells'))).map(x => x.dataset.col || 'select'), cut: [...document.querySelectorAll('.grid :is(th, .ag-header-cell) .hl')].filter(e => e.scrollHeight > e.clientHeight + 1).map(e => e.textContent),
    paid: box('price'), should: box('should'), code: box('code'), supplier: box('supplier'), box: t ? [Math.round(t.getBoundingClientRect().left), Math.round(t.getBoundingClientRect().right)] : null,
    blank, sideways: document.documentElement.scrollWidth - innerWidth, wide: t ? t.scrollWidth - t.clientWidth : 0 } }"""
# IA v3 part G8 (Right cost's Costing view): room for 13 rows in the list's box; a header word past its cell; a figure cut (a
# cell's line wider than the cell, the Fabric column's two lines and the mill's name under the quote aside); the cost groups'
# headers on the aqua band, saying "Cost break-up, Rs per metre"

# dec11 table step review (12 Dec 2026): AG Grid keeps its grid between drawings and updates the rows in place, so what a drawing
# gives a row or a cell must go with the next one: a row ticked then unticked loses "picked"; the whole text put in a cut cell's
# hover is worked out afresh after a drawing; no verdict cut (its words on two lines in both views); each heading keeps its own
# name for a screen reader, its help the description (C16)
AG_REDRAW = """async () => {
  const wait = ms => new Promise(r => setTimeout(r, ms));
  const drawn = async () => { for (let i = 0; i < 100 && document.querySelector('.rpag:not([data-drawn])'); i++) await wait(50); await wait(150); };
  const picked = () => document.querySelectorAll('.rpag .ag-row.picked').length;
  const box = () => document.querySelector(".rpag .ag-row[row-index='0'] input.cb");
  box().click(); await drawn(); const on = picked();
  box().click(); await drawn(); const off = picked();
  const cut = () => [...document.querySelectorAll('.rpag .rc-verdict .pt')].filter(e => e.scrollWidth > e.clientWidth + 1 || e.scrollHeight > e.clientHeight + 1).map(e => e.textContent);
  const words = [...new Set([...document.querySelectorAll('.rpag .rc-verdict .pt')].map(e => e.textContent))];
  // the whole text of a cut cell in its hover, gone with a later drawing (worked out afresh at the next hover)
  const cell = [...document.querySelectorAll('.rpag .ag-row .ag-cell')].find(c => !c.title && c.querySelector('.rpag-in') && [c.querySelector('.rpag-in'), ...c.querySelectorAll('.rpag-in *')].some(x => x.clientWidth && x.scrollWidth > x.clientWidth + 1));
  let tip = null;
  if (cell) {
    cell.querySelector('.rpag-in').dispatchEvent(new MouseEvent('mouseover', { bubbles: true }));
    const was = cell.title;
    render(); await drawn();
    tip = [!!was, !cell.getAttribute('title')];          // a cut cell had its hover text, and none is left after the drawing
  }
  // each heading keeps its own name; its help is its description
  const heads = [...document.querySelectorAll('.rpag .ag-header-cell[data-col]')];
  const named = heads.filter(g => g.getAttribute('aria-describedby')).map(g => [g.getAttribute('aria-label'), (document.getElementById(g.getAttribute('aria-describedby')) || {}).textContent || '']);
  return { picked: [on, off], cut: cut(), words, tip, help: named.length, labelled: named.filter(x => x[0] !== null).length, helpless: named.filter(x => !x[1]).length };
}"""

RC_FIT = """() => { const sc = document.querySelector(':is(.gridscroll, .ag-grid-viewport)'), tr = document.querySelector('.grid :is(tbody tr, .ag-row)'), head = document.querySelector('.grid :is(thead, .ag-header)');
  const fits13 = !!(sc && tr) && sc.clientHeight - (head && head.closest(':is(.gridscroll, .ag-grid-viewport)') === sc ? head.getBoundingClientRect().height : 0) >= 13 * tr.getBoundingClientRect().height - 1;
  const cutHead = [...document.querySelectorAll('.grid :is(thead th, .ag-header-cell)[data-col]')].filter(th => { const r = th.getBoundingClientRect();
    return [...th.querySelectorAll('.rc-w')].some(w => { const q = w.getBoundingClientRect(); return q.right > r.right + 0.5 || q.left < r.left - 0.5; }) || th.querySelector('.hl').scrollHeight > th.querySelector('.hl').clientHeight + 1; }).map(th => th.dataset.col);
  const cutFig = [];
  document.querySelectorAll('.grid :is(tbody, .ag-row) td').forEach(td => { if (td.classList.contains('rc-fab')) return;
    const parts = td.querySelectorAll(':scope > div, :scope > b, :scope > span');
    (parts.length ? [...parts] : [td.closest('.rpag-in') || td]).forEach((d, i) => { if (td.classList.contains('rc-two') && i > 0) return;
      if (d.scrollWidth > d.clientWidth + 1 || (d === td && td.scrollWidth > td.clientWidth + 1)) cutFig.push(td.dataset.col || td.className + ': ' + d.textContent.slice(0, 20)); }); });
  const cg = [...document.querySelectorAll('.grid :is(thead th, .ag-header-cell)[data-col^=cg]')];
  const band = cg.length === 8 && new Set(cg.map(t => getComputedStyle(t).backgroundColor)).size === 1 && cg.every(t => (t.getAttribute('aria-describedby') ? (document.getElementById(t.getAttribute('aria-describedby')) || {}).textContent : t.getAttribute('aria-label')) === 'Cost break-up, Rs per metre');          // AG Grid's heading: its help is its description (C16)
  return { fits13, cutHead, cutFig: cutFig.slice(0, 10), band }; }"""
# the new look (13 Dec 2026): a page drawing Web Awesome's controls is drawn again once they are in; a check acts after that
# the fabric page's Log tab (GP, 18 Dec 2026, as WFX's change log): a row whose Field, From and To are these
LOG_ROW = """([f, a, b]) => [...document.querySelectorAll('.main table.lg tbody tr')].some(t => t.querySelector('.lg-field').textContent === f
    && t.querySelector('.lg-from').textContent === a && t.querySelector('.lg-to').textContent === b)"""
WA_SETTLED = "() => !window.RP_WA || RP_WA.on()"
# a choice set in a select, a plain one or Web Awesome's, as a person's pick does (its change event)
SET_VALUE = "([sel, v]) => { const el = document.querySelector(sel); el.value = v; el.dispatchEvent(new Event('change', { bubbles: true })); return el.value; }"
# records whether Ctrl+F reached the browser (not prevented), and stands in for the print dialog
INIT = """addEventListener("keydown", e => { if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "f") setTimeout(() => { window.__ctrlF = e.defaultPrevented; }); });
window.__printed = 0; window.print = () => { window.__printed++; };"""


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def mill_sheet_file():
    """A mill's price sheet as it comes (the headings of mill_sheet.COLUMNS): two costed rows and one NYD row."""
    import pandas as pd
    base = {"Brand": "AS", "Fab Code": "B-1", "YD/NYD": "YD", "Material Type": "100% Cotton", "Warp": 40, "Weft": 40,
            "EPI": 136, "PPI": 90, "Variety": "YDS", "Weave": "2/1 RHT", "F.W.": 145, "Finish": "Normal",
            "MU Arc Ref": "x/1", "Total order qnty": 2255, "Base Price": 164, "Std EPI": 124, "Std PPI": 78,
            "Actual EPI": 136, "Actual PPI": 90, "Diff EPI": 12, "Diff PPI": 12, "EPI Upch": 8.4, "PPI Upch": 12.6,
            "Finish Upch": 0, "Dobby Upch": 0, "Upcharge/Print/Mcount": 0, "Double beam": 0, "Price": 185,
            "Upcharge for less qnty": 0, "Discoun>2000 mts": 0, "Total price with qnty disc/upcharge": 185,
            "Ex mill price": 185, "C2FO @2.84%": 190.254}
    hi = {"Price": 240, "Ex mill price": 240, "Total price with qnty disc/upcharge": 240, "Total order qnty": 5000}
    rows = [base, dict(base, **hi, **{"Fab Code": "B-2", "EPI": 144}), dict(base, **{"Fab Code": "B-3", "YD/NYD": "NYD"})]
    buf = io.BytesIO()
    pd.DataFrame(rows, columns=made_up.mill_sheet_columns()).to_excel(buf, index=False)
    return buf.getvalue()


def purchase_file(code):
    """Stage 2: a purchase-order file as SAP exports it (the columns Purchase files reads): two bulk order lines, made up,
    of a fabric code of the pilot, dated before the upload."""
    import pandas as pd
    row = lambda po, price: {"Purchasing Document": float(po), "Plant": "F007", "Document Date": pd.Timestamp("2026-11-24"), "Item": 10.0,
                             "Material": code, "Short Text": "made up for the browser check", "Purchasing Doc. Type": "BO", "Order Quantity": 800,
                             "Order Unit": "M", "Net Price": price, "Name of Supplier": "1290201    MU ARC LTD", "Currency": "INR", "Deletion Indicator": None}
    buf = io.BytesIO()
    pd.DataFrame([row(3317000001, 180), row(3317000002, 182)]).to_excel(buf, index=False)
    return buf.getvalue()


def cost_sheet_file(template):
    """Two mills' cost sheets on the template, differing from the rate master on overhead (as check_server.build does)."""
    import pandas as pd
    cs = pd.read_excel(io.BytesIO(template), sheet_name="Cost sheet")
    cs.loc[0, "Overhead %"] = 6
    cs.loc[0, "Mill"] = "Mill A"
    cs2 = cs.copy()
    cs2["Mill"] = "Mill B"
    cs2.loc[0, "Overhead %"] = 8
    buf = io.BytesIO()
    pd.concat([cs, cs2]).to_excel(buf, index=False)
    return buf.getvalue()


def _pdf(data):
    try:
        import pymupdf as fitz
    except ImportError:          # an older PyMuPDF
        import fitz
    return fitz.open(stream=data, filetype="pdf")


def pdf_text(data):
    """The pages of a PDF: (count, landscape?, text)."""
    doc = _pdf(data)
    return doc.page_count, all(p.rect.width > p.rect.height for p in doc), "\n".join(p.get_text() for p in doc)


def paper_edges(data):
    """The colours at the four corners of a PDF's first page (printed with "Background graphics" ticked): on white paper
    they are white, whatever the screen's theme."""
    pix = _pdf(data)[0].get_pixmap(dpi=36)
    return [tuple(pix.pixel(x, y)[:3]) for x, y in ((1, 1), (pix.width - 2, 1), (1, pix.height - 2), (pix.width - 2, pix.height - 2))]


def method_v2_answer(real, seen):
    """Create cost's answer for the example (Qlty-1, made-up rates) as the server gave it (Method v2), kept in `seen` for the
    print's checks, with one rate marked Placeholder when none is, so its badge is seen."""
    used = [dict(u) for u in real.get("rates_used") or []]
    if used and not any(u.get("placeholder") for u in used):
        used[-1]["placeholder"] = True
    out = dict(real, rates_used=used)
    seen.update(out)
    return out


def white(colours):
    return all(min(c) >= 245 for c in colours)


def type_on_paper(page, sels):
    """Each element's type on paper against its size on screen (a px is 0.75 pt), printed on paper as wide as the screen
    so the browser has no cause to shrink the page to fit: what is printed smaller or larger (a zoom, a scale, another
    size in print) is listed, as is an element not found."""
    want = page.evaluate(TYPE, sels)
    doc = _pdf(page.pdf(width=f"{DESK['width']}px", height="2000px", margin={"top": "0", "bottom": "0", "left": "0", "right": "0"}))
    spans = [(s["text"].strip(), s["size"]) for p in doc for b in p.get_text("dict")["blocks"] for line in b.get("lines", []) for s in line["spans"]]
    off = []
    for sel, text, px in want:
        # the spans of that text (the same words may print elsewhere too): one of them at the size on screen
        got = sorted({round(size, 2) for t, size in spans if text and t and (t[:20] == text[:20] or (len(t) >= 6 and text.startswith(t)))})
        if not any(abs(g - px * 0.75) <= 0.1 for g in got):
            off.append(f"{sel} {text[:20]!r}: {got or 'not found'} pt on paper against {px * 0.75:g} pt")
    return off


def load_shipped(app):
    """Part F1 (1 Dec 2026): the made-up purchase history (checks/fixtures/made_up.py: GP's files are no longer the checks'
    data), loaded through the app as GP loads his: the made-up PLM list into the Fab library, then the made-up purchase file
    (read in the background); its upload once it is read, and every purchase costed (rules/brain.py)."""
    lib = post_file(app, "/api/fab-library/upload", "made up PLM list.csv", made_up.library_csv())
    for _ in range(600):
        u = app.api(f"/api/fab-library/uploads/{lib['id']}")
        if u["status"] == "failed" or (u["status"] == "done" and (u["summary"] or {}).get("regroup")):
            break
        time.sleep(1)
    up = post_file(app, "/api/purchases/upload", "made up purchase orders.xlsx", made_up.po_xlsx())
    for _ in range(600):
        u = app.api(f"/api/purchases/uploads/{up['id']}")
        if u["status"] in ("done", "failed"):
            time.sleep(6)               # the brain starts a few seconds after a change (its debounce)
            app.costs()
            return u
        time.sleep(1)
    return {"status": "still being read after 10 minutes"}


def post_file(app, path, name, data, who=None):
    """A file sent as the page sends it (multipart form), its answer."""
    import uuid
    b = uuid.uuid4().hex
    body = (f"--{b}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{name}\"\r\nContent-Type: application/octet-stream\r\n\r\n").encode() + data + f"\r\n--{b}--\r\n".encode()
    headers = {"Content-Type": f"multipart/form-data; boundary={b}"}
    if who:
        headers["X-MS-CLIENT-PRINCIPAL-NAME"] = who
    req = urllib.request.Request(app.base + path, data=body, headers=headers)
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.loads(r.read())


def load_library(app):
    """The Fab library: the made-up PLM list again (its codes, as they are, so nothing in the purchase history changes),
    uploaded through the app as an admin would and read in the background."""
    up = post_file(app, "/api/fab-library/upload", "PLM list, as before.csv", made_up.library_csv())
    for _ in range(900):
        u = app.api(f"/api/fab-library/uploads/{up['id']}")
        if u["status"] == "failed" or (u["status"] == "done" and (u["summary"] or {}).get("regroup")):
            app.costs()
            return u
        time.sleep(1)
    return {"status": "still being read after 15 minutes"}


def rich_row(app):
    """A purchase order of Right cost in the Fab group with the most codes (and purchases): its code and its group. The
    group page and the price popup then have other codes and many dots to draw."""
    groups = {g["code"]: g for g in app.api("/api/groups")["groups"]}
    po = [r for r in app.costs() if r["source"] == "Purchase orders" and r.get("fab_group") in groups and r.get("price") is not None]
    if not po:
        return None
    r = min(po, key=lambda r: (-groups[r["fab_group"]]["codes"], -groups[r["fab_group"]]["purchases"], r["code"]))
    return {"code": r["code"], "group": r["fab_group"], "codes": groups[r["fab_group"]]["codes"]}


class App:
    """The app on a free port, on the given data folder and the run's database, with extra settings; stopped by stop().
    `code`: the folder of the code to run (this one; tools/screens_compare.py runs main's beside it)."""

    def __init__(self, data, extra=None, code=HERE):
        self.port = free_port()
        self.base = f"http://127.0.0.1:{self.port}"
        env = {k: v for k, v in os.environ.items() if k not in ("DATABASE_URL", "RIGHTPRICE_DATA", "ANTHROPIC_API_KEY", "RIGHTPRICE_MCP_TOKEN",
                                                                "RIGHTPRICE_ADMINS", "WEBSITE_SITE_NAME", "WEBSITE_AUTH_ENABLED")}
        # what we usually pay rests on the last 12 months ending today (GP, 28 Nov 2026): today fixed, so the pages read the same whenever this runs
        env.setdefault("RIGHTPRICE_TODAY", "2026-11-28")
        # part F0: the checks upload many files from one address; the limits themselves are checked by check_server.py
        env.setdefault("RIGHTPRICE_UPLOADS_PER_MIN", "100000")
        env.setdefault("RIGHTPRICE_MCP_PER_MIN", "100000")
        env.setdefault("RIGHTPRICE_FX_TIMER", "off")         # the exchange rates' daily fetch: never the real web from a check
        env["RIGHTPRICE_MADE_UP_DATA"] = "allow"      # the made-up market file may be loaded here (paths.made_up_refusal)
        # every request's time, and whether Right cost's background work was running, for a timing check that fails
        self.timings = os.path.join(data, f"timings-{self.port}.jsonl")
        env.update(RIGHTPRICE_DATA=data, DATABASE_URL=DB["url"], PYTHONUNBUFFERED="1",
                   RIGHTPRICE_CHECK_TIMINGS=self.timings, **(extra or {}))
        self.log = open(os.path.join(data, f"server-{self.port}.log"), "w")
        self.proc = subprocess.Popen([sys.executable, "-m", "uvicorn", "server:app", "--host", "127.0.0.1", "--port", str(self.port)],
                                     cwd=code, env=env, stdout=self.log, stderr=subprocess.STDOUT)
        for _ in range(240):
            try:
                if urllib.request.urlopen(self.base + "/api/me", timeout=5).status == 200:
                    return
            except OSError:
                time.sleep(0.5)
        self.stop()
        raise RuntimeError("The app did not start: see " + self.log.name)

    def api(self, path, body=None, who=None, method=None):
        headers = {"Content-Type": "application/json"}
        if who:
            headers["X-MS-CLIENT-PRINCIPAL-NAME"] = who
        req = urllib.request.Request(self.base + path, data=None if body is None else json.dumps(body).encode(), headers=headers,
                                     method=method or ("GET" if body is None else "POST"))
        with urllib.request.urlopen(req, timeout=120) as r:
            raw = r.read()
            return json.loads(raw) if r.headers.get("content-type", "").startswith("application/json") else raw

    def slow_requests(self, since, until, over=0.5, most=30):
        """The app server's own record of the requests that ended between since and until (epoch seconds) and took over
        `over` seconds, the slowest first: path, start, seconds, and whether Right cost's background pass and its verdict
        worker were running when each started and ended (server.py TimingLog)."""
        try:
            with open(self.timings) as f:
                rows = [json.loads(x) for x in f if x.strip()]
        except OSError as e:
            return f"(no timing record: {e})"
        hit = sorted((r for r in rows if since <= r["start"] + r["seconds"] and r["start"] <= until and r["seconds"] > over), key=lambda r: -r["seconds"])
        busy = lambda b: ",".join(k for k, v in (b or {}).items() if v) or "idle"
        return "\n".join(f"    {r['method']} {r['path']}: {r['seconds']:.2f} s from {time.strftime('%H:%M:%S', time.gmtime(r['start']))}"
                         f".{int(r['start'] % 1 * 1000):03d} UTC (status {r['status']}; at start {busy(r['at_start'])}, at end {busy(r['at_end'])}; "
                         f"{r.get('threads')} threads)" for r in hit[:most]) or f"    (no request over {over} s then)"

    def n_list(self):
        """How many fabric-list rows the server holds now: what Right cost lists (part F1)."""
        return sum(1 for r in self.costs() if r["source"] == "Fabric list")

    def costs(self, who=None):
        """Right cost's rows once their verdicts are worked out (in the background after a start or a change of rates;
        until then the dated rates' months wait for them too)."""
        for _ in range(240):
            d = self.api("/api/costs?source=*", who=who)        # every row (part F1: Right cost's own page reads the fabric list)
            if d["ready"]:
                return d["rows"]
            time.sleep(1)
        raise RuntimeError("Right cost's verdicts were not ready after 4 minutes")

    def stop(self):
        self.proc.terminate()
        try:
            self.proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            self.proc.kill()
        self.log.close()


# the smoke test (named blocks, step 2): every page of the shell and every tab of the New cost popup, opened once
SMOKE_DEVICES = (("desktop", {"viewport": {"width": 1440, "height": 900}, "device_scale_factor": 1}), ("iPhone 13", "iPhone 13"))
# a page has drawn: its own part of the screen holds more than a heading, with no grey outline or "Loading..." left
READY = """sel => { const m = document.querySelector(sel); if (!m) return false;
  return !m.querySelector('.skelpage') && !/Loading\\.\\.\\./.test(m.textContent) && m.textContent.trim().length > 20 }"""


def smoke_pages(app, rich):
    """(address, its block, the part of the screen it draws in) for every page of the shell (docs/BLOCKS.md's table, with a
    real fabric, supplier, Fab group and code) and the popup's tabs."""
    mill = urllib.parse.quote(app.api("/api/suppliers")["suppliers"][0]["key"], safe="")
    pages = ["dashboard", "rightcost", "item/Purchase orders|" + rich["code"], "suppliers", "supplier/" + mill, "yarn", "cotton", "fx", "intake",
             "rates", "ratecard", "costsheets", "settings", "cost-checks", "forecast", "forecast/sources", "forecast/mills", "forecast/report",
             "forecast/settings", "budget", "purchase-files", "purchase-lines", "order-groups", "groups", "group/" + rich["group"], "fab-library",
             "fab-library/" + rich["code"], "users", "uploads", "all-uploads", "plan", "audit", "errors", "switches", "health", "connections"]
    pages += ["blendyarns", "cotton-in", "fx-in"]          # Blend yarns' old address (now Yarn prices, this month: D6, 14 Dec 2026); IA v3 part D's Bring in tabs
    # IA v3: New cost (a popup), the Negotiation pack (its own popup over Right cost), Compare (a tab of Right cost)
    return [(a, page_block(a), ".main") for a in pages] + [(f"dashboard?new={t}", PAGE_BLOCK[t], ".popup .pgbox > .pg") for t in ("cost", "bulk", "pack")] + [
        ("dashboard?new=compare", PAGE_BLOCK["compare"], ".main .rc-compare > .pg")]


def open_ready(page, base, addr, where):
    """A full load of the app at this address (as a bookmark), waiting until the page has drawn and its requests are done."""
    page.goto(f"{base}/?at={time.time()}#{addr}")
    try:
        page.wait_for_function(READY, arg=where, timeout=60000)
        page.wait_for_load_state("networkidle", timeout=30000)
    except Exception as e:  # noqa: BLE001 - reported by the check that follows
        page.errors.append(f"never drew: {str(e)[:200]}")
    page.wait_for_timeout(300)


def smoke(browser, p, app, rich, check):
    """The smoke test every run runs, whichever blocks it checks: every page of the shell and every tab of the New cost popup,
    opened once on a computer (1440 x 900) and once on an iPhone 13: it draws, the browser's console has no error, and the page
    does not scroll sideways."""
    for label, dev in SMOKE_DEVICES:
        ctx = browser.new_context(**(p.devices[dev] if isinstance(dev, str) else dev))
        ctx.add_init_script(INIT)
        for addr, block, where in smoke_pages(app, rich):
            page = ctx.new_page()
            page.errors = []
            page.on("console", lambda m, pg_=page: pg_.errors.append(m.text) if m.type == "error" and not any(x in (m.text + str(m.location)) for x in IGNORE) else None)
            page.on("pageerror", lambda e, pg_=page: pg_.errors.append(str(e)))
            # a request that never finished is named in the detail, so a script cut off on GitHub says which one and why
            page.failed = []
            page.on("requestfailed", lambda r, pg_=page: pg_.failed.append(f"{urllib.parse.urlsplit(r.url).path} {r.failure}"))
            # dec11 check 12: no request to any other site (the libraries and their icons are the app's own files)
            page.away = set()
            page.on("request", lambda r, pg_=page: pg_.away.add(urllib.parse.urlsplit(r.url).netloc) if r.url.startswith("http") and not r.url.startswith(app.base) else None)
            page.set_default_timeout(30000)
            open_ready(page, app.base, addr, where)
            txt = page.inner_text(where) if page.locator(where).count() else ""
            if addr.endswith("new=pack") and "The list is empty" in txt:      # the pack of an empty list is refused (400), and the page says why
                page.errors = [e for e in page.errors if "status of 400" not in e]
            wide = page.evaluate("() => document.documentElement.scrollWidth - innerWidth")
            blank = page.evaluate(rp_ui.BLANK_ICONS_JS)          # every icon drawn (dec11 check 12)
            good = not page.errors and wide <= 1 and "could not be loaded" not in txt and bool(txt.strip()) and not page.away and not blank
            check(f"Smoke: {addr.split('|')[0] if addr.startswith('item/') else addr} opens on {label} ({block}): drawn, no error, nothing sideways, "
                  "no request to another site, every icon drawn", good,
                  "" if good else f"sideways {wide} px, console {page.errors[:3]}, other sites {sorted(page.away)}, blank icons {blank[:5]}, failed requests {page.failed[:5]}, text {txt[:120]!r}")
            page.close()
        ctx.close()
    look_c12(browser, app, check)
    uploaded_by_h11(browser, app, check)



def uploaded_by_h11(browser, app, check):
    """dec11 H11: Right cost's "Uploaded by" column and filter only for someone who may see everyone's rows; its values are
    e-mails in lower case (people told apart by e-mail), the signed-in person's own rows "Mine", rows of nobody "Nobody's";
    a filter's list and its chip show the person's name, not the e-mail. Made-up people on the rows in the page."""
    ctx = browser.new_context(viewport={"width": 1366, "height": 900})
    page = ctx.new_page()
    open_ready(page, app.base, "rightcost", ".main")
    got = page.evaluate("""() => { const allowed = (RPA.me.allowed || []).slice(); RPA.me.allowed = allowed.filter(x => x !== 'do:see_everyone');
        const had = colOrder().some(c => c.id === 'uploaded_by') || CONFIG.modules.costs.filterAttrs.some(a => a.id === 'uploaded_by_who');
        RPA.me.allowed = RPA.me.allowed.concat('do:see_everyone'); const was = RPA.me.email; RPA.me.email = 'Me@Made-Up.test';
        const keep = state.rows.map(r => [r.owner_email, r.owner_name]);
        state.rows.forEach((r, i) => { if (i % 3 === 0) { r.owner_email = 'me@made-up.test'; r.owner_name = 'Me'; } else if (i % 3 === 1) { r.owner_email = 'Asha@Made-Up.test'; r.owner_name = 'Asha (made up)'; } else { r.owner_email = ''; r.owner_name = ''; } });
        const vals = [...new Set(state.rows.map(r => val(r, 'uploaded_by_who')))].sort();
        const out = { had, shown: CONFIG.modules.costs.columns.some(c => c.id === 'uploaded_by') && colOrder().some(c => c.id === 'uploaded_by') !== undefined, filter: CONFIG.modules.costs.filterAttrs.some(a => a.id === 'uploaded_by_who'),
          vals, label: whoLabel('asha@made-up.test') };
        state.rows.forEach((r, i) => { [r.owner_email, r.owner_name] = keep[i]; }); RPA.me.allowed = allowed; RPA.me.email = was; return out; }""")
    check("dec11 H11: Right cost's Uploaded by column and filter only with \"see everyone's\"; its values e-mails in lower case, your own "
          "Mine, a row of nobody's Nobody's; the filter's chip shows the name",
          not got["had"] and got["filter"] and got["shown"] and got["vals"] == ["Mine", "Nobody's", "asha@made-up.test"] and got["label"] == "Asha (made up)", str(got))
    ctx.close()

# the CSP header as it stood before the libraries came (dec11 C3, check 12): Web Awesome and AG Grid need nothing more
CSP_BEFORE = ("default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
              "font-src 'self' data:; connect-src 'self'; worker-src 'self'; manifest-src 'self'; object-src 'none'; base-uri 'self'; "
              "form-action 'self'; frame-ancestors 'none'")
LOOK_PAGES = ["rightcost", "purchase-lines", "fab-library", "groups", "suppliers", "dashboard", "yarn", "ratecard", "all-uploads"]


def look_c12(browser, app, check):
    """dec11 check 12 (C, the look): the CSP header unchanged; Web Awesome in (its components defined) with no console
    error; on every list page and Home, light and dark, a computer (1366 x 900) and a phone (390 x 844), every word on
    screen 4.5:1 or more against what is behind it, with a menu, a pop-up and a toast open too (checks/rp_ui.py)."""
    with urllib.request.urlopen(app.base + "/", timeout=30) as r:
        csp = r.headers.get("Content-Security-Policy", "")
    check("dec11 check 12: the CSP header is unchanged by the libraries (Web Awesome and AG Grid from the app's own files)", csp == CSP_BEFORE, csp)
    low = {}
    for theme in ("light", "dark"):
        for size, look in (({"width": 1366, "height": 900}, "computer"), ({"width": 390, "height": 844}, "phone")):
            ctx = browser.new_context(viewport=size, device_scale_factor=1, color_scheme=theme)
            ctx.add_init_script(f"try {{ localStorage.setItem('rp-theme', '{theme}'); }} catch (e) {{}}")
            page = ctx.new_page(); page.errors = []
            page.on("console", lambda m, pg_=page: pg_.errors.append(m.text) if m.type == "error" and not any(x in (m.text + str(m.location)) for x in IGNORE) else None)
            page.on("pageerror", lambda e, pg_=page: pg_.errors.append(str(e)))
            for addr in LOOK_PAGES:
                open_ready(page, app.base, addr, ".main")
                page.wait_for_selector("html.wa-ready", state="attached", timeout=30000)
                bad = page.evaluate(rp_ui.CONTRAST_JS)
                if bad:
                    low[f"{addr} {theme} {look}"] = bad[:4]
            # the shared pieces open: Right cost's ⋮ menu, a confirm pop-up and a toast
            open_ready(page, app.base, "rightcost", ".main")
            page.click(".rctool button[aria-label=More]"); page.wait_for_timeout(500)
            bad = page.evaluate(rp_ui.CONTRAST_JS)
            if bad:
                low[f"menu {theme} {look}"] = bad[:4]
            page.keyboard.press("Escape"); page.wait_for_timeout(300)
            page.evaluate("() => { toast('Saved'); confirmBox('Remove this?', 'It goes for everyone.', 'Remove'); }"); page.wait_for_timeout(600)
            bad = page.evaluate(rp_ui.CONTRAST_JS)
            if bad:
                low[f"pop-up and toast {theme} {look}"] = bad[:4]
            wa = page.evaluate("() => document.documentElement.classList.contains('wa-ready') && !!customElements.get('wa-dialog')")
            if not wa or page.errors:
                low[f"Web Awesome {theme} {look}"] = [wa, page.errors[:3]]
            ctx.close()
    check("dec11 check 12: light and dark, on a computer and a phone, every word on Right cost, Home, the list pages, the rate card and Yarn prices, "
          "and in a menu, a pop-up and a toast, is 4.5:1 or more against what is behind it (3:1 large words); Web Awesome in, no console error",
          not low, f"{low}")


def phones_and_offline(browser, p, app, rich, check):
    """Package C (30 Nov 2026): the app on a phone's home screen. The manifest and its icons in the app's colours; the
    side panel on a phone (it folds after a page is picked and at a tap beside it, its menus a sheet inside the screen,
    44 px to tap; on Purchase lines and Users and roles no item of it is lit); the price popup's heading and close
    button staying in view as it scrolls, and the popup closing when the address changes; no page scrolling sideways on
    a small phone or a phone on its side; and offline, after one visit, the service worker (registered with the deployed
    version) opening the app and its last data with "You're offline – showing data from ..." and a change saying it
    needs a connection, never "Failed to fetch"."""
    import struct
    def get(path):
        with urllib.request.urlopen(app.base + path, timeout=30) as r:
            return r.read(), dict(r.headers)
    man = json.loads(get("/manifest.webmanifest")[0])
    sizes = {}
    for icon in man["icons"]:
        body = get("/" + icon["src"])[0]
        w, h = struct.unpack(">II", body[16:24]) if body[:8] == b"\x89PNG\r\n\x1a\n" else (0, 0)
        sizes[icon["src"]] = (f"{w}x{h}" == icon["sizes"], icon.get("purpose"))
    shell = get("/")[0].decode("utf8")
    check("Phones: the manifest is in the app's colours, with every icon (maskable too) of its size, and the iPhone's icon and meta",
          man["theme_color"].lower() == "#0f172a" and man["background_color"].lower() == "#f2f0eb" and man["start_url"] == "./#dashboard"          # IA v3: navy bar (Q19), Home first (Q5)
          and all(v[0] for v in sizes.values()) and any(v[1] == "maskable" for v in sizes.values())
          and 'rel="apple-touch-icon"' in shell and 'apple-mobile-web-app-capable' in shell and "fonts.googleapis" not in shell
          and re.search(r'data-v="[0-9a-f]{12}"', shell), f"{man.get('theme_color')} {man.get('background_color')} {sizes}")

    def phone(device="iPhone SE"):
        conf = dict(p.devices[device]); conf.pop("default_browser_type", None)
        ctx = browser.new_context(**conf)
        page = ctx.new_page(); page.errors = []
        page.on("console", lambda m: page.errors.append(m.text) if m.type == "error" and not any(x in (m.text + str(m.location)) for x in IGNORE) else None)
        page.on("pageerror", lambda e: page.errors.append(str(e)))
        page.set_default_timeout(60000)
        return track_requests(page)

    # the side panel on a phone: since package E a bar of tabs at the foot of the screen (Mailhub's), its menus bottom sheets
    page = phone()
    page.goto(f"{app.base}/#dashboard"); page.wait_for_function(DRAWN, arg=".pgbox > .pg", timeout=60000)
    sheet_up = lambda: not page.evaluate("document.querySelector('#flyout').hidden")
    page.click('.rail .item[data-id="rates"]'); page.wait_for_timeout(400)
    box = page.locator("#flyout").bounding_box()
    tall = page.evaluate("[...document.querySelectorAll('#flyout .lnk')].map(e => e.getBoundingClientRect().height)")
    page.click("#flyout .lnk >> text=Freight charges"); page.wait_for_timeout(600)
    picked = not sheet_up() and page.url.endswith("#freight")
    lit = {}
    for addr in ("purchase-lines", "fab-library", "dashboard"):
        page.evaluate(f"location.hash = '#{addr}'"); page.wait_for_timeout(500)
        lit[addr] = page.evaluate("[...document.querySelectorAll('.rail .item.active')].filter(b => b.offsetParent).map(b => b.dataset.id)")
    page.click('.rail .item[data-id="market"]'); page.wait_for_timeout(600)          # GP 17 Dec 2026 (stage 3): Prices opens Market prices' Dashboard, no sheet
    prices_dash = not sheet_up() and page.url.endswith("#market")
    page.evaluate("location.hash = '#dashboard'"); page.wait_for_timeout(400)
    check("Phones: Rates opens a sheet from the bottom edge across the screen, 52 px rows, and folds once a page is picked; Prices opens the Dashboard; Purchase lines and the Fab library light Purchases on the bar",
          picked and prices_dash and box["x"] == 0 and box["width"] == 320 and abs(box["y"] + box["height"] - 568) <= 1 and min(tall) >= 52
          and lit == {"purchase-lines": ["purchases"], "fab-library": ["purchases"], "dashboard": ["home"]} and not page.errors,
          f"picked {picked}, prices {prices_dash}, sheet {box}, heights {tall[:3]}, lit {lit}, console {page.errors[:3]}")

    # the price popup on a phone: its heading stays, its close is 44 px, it closes with the address
    page.evaluate(f"RP_PURCH.openHistory({json.dumps(rich['code'])})")
    page.wait_for_selector(".pdialog .pchart svg")
    close = page.locator(".pdialog .phead .ib").bounding_box()
    page.evaluate("document.querySelector('.pdialog').scrollTop = 2000"); page.wait_for_timeout(200)
    head, dlg = page.locator(".pdialog .phead").bounding_box(), page.locator(".pdialog").bounding_box()
    wide = page.evaluate("[document.documentElement.scrollWidth, innerWidth, document.querySelector('.pdialog').scrollWidth, document.querySelector('.pdialog').clientWidth]")
    page.evaluate("location.hash = '#yarn'"); page.wait_for_timeout(400)
    check("Phones: the price popup keeps its heading and a 44 px close in view as it scrolls, fits the screen, and closes when the address changes",
          abs(head["y"] - dlg["y"]) < 2 and close["width"] >= 44 and close["height"] >= 44 and wide[0] <= wide[1] and wide[2] <= wide[3] + 1
          and page.locator(".scrim.pdlg").count() == 0 and not page.errors, f"head {head} dialog {dlg} close {close} widths {wide} {page.errors[:3]}")
    page.context.close()

    # the cold review of 4442ecf (30 Nov 2026): taps, sheets, Back, touch areas, folds, tables and the chart's counts
    HIT = """sel => [...document.querySelectorAll(sel)].filter(e => e.offsetParent || e.getClientRects().length).map(e => {
        const r = e.getBoundingClientRect(), cx = r.left + r.width / 2, cy = r.top + r.height / 2;
        const at = (x, y) => { const t = document.elementFromPoint(x, y); return !!t && (t === e || e.contains(t)); };
        return (r.width >= 44 || (at(cx - 21, cy) && at(cx + 21, cy))) && (r.height >= 44 || (at(cx, cy - 21) && at(cx, cy + 21))); })"""
    for device in ("iPhone SE", "iPhone 13 landscape"):
        page = phone(device)
        vw, vh = page.viewport_size["width"], page.viewport_size["height"]
        page.goto(f"{app.base}/#rightcost"); page.wait_for_selector(".crows .crow")
        is_open = lambda: page.evaluate("document.body.classList.contains('rail-open')")          # never, since package E: the bar does not open
        sheet_open = lambda: not page.evaluate("document.querySelector('#flyout').hidden")
        acct = "#avatar"            # the account: the avatar at the top right on a phone (the cold review of 2 Dec 2026)
        # a tap on the dimmed page above the sheet folds it and opens nothing beneath (a row lies there)
        page.tap('.rail .item[data-id="rates"]'); page.wait_for_timeout(400)
        fly = page.locator("#flyout").bounding_box()
        page.touchscreen.tap(vw - 24, max(4, fly["y"] / 2)); page.wait_for_timeout(700)
        through = [sheet_open(), page.url.split("#")[1]]
        page.tap('.rail .item[data-id="rates"]'); page.wait_for_timeout(400)
        x = page.locator("#flyout .flyx").bounding_box()
        page.tap("#flyout .flyx"); page.wait_for_timeout(500)
        by_x = [sheet_open(), page.url.split("#")[1]]
        page.tap('.rail .item[data-id="rates"]'); page.wait_for_timeout(400)
        page.go_back(); page.wait_for_timeout(600)
        by_back = [sheet_open(), page.url.split("#")[1], page.locator(".crows .crow").count() > 0]
        page.tap(acct); page.wait_for_timeout(400)
        lit_menu = page.evaluate("document.querySelector('#avatar').classList.contains('here')")
        fly = page.locator("#flyout").bounding_box()
        page.touchscreen.tap(vw // 2, max(4, fly["y"] - 12)); page.wait_for_timeout(700)
        beside = [sheet_open(), page.url.split("#")[1]]
        check(f"Phones: a tap above a bottom sheet folds it and opens nothing beneath; the sheet has a 44 px close and Back closes it, staying on the page; the avatar (the account) is marked while its sheet is open ({device})",
              through == [False, "rightcost"] and x and x["width"] >= 44 and x["height"] >= 44 and by_x == [False, "rightcost"]
              and by_back == [False, "rightcost", True] and lit_menu and beside == [False, "rightcost"] and not page.errors,
              f"through {through} close {x} by× {by_x} back {by_back} lit {lit_menu} beside {beside} {page.errors[:3]}")
        # the dimmed strip a few px outside the sheet (above it): decided by where the finger is, so a touch Chromium
        # retargets onto the sheet still folds it, and nothing beneath opens, whatever lies there
        strip = []
        for menu in (acct, '.rail .item[data-id="rates"]'):
            page.tap(menu); page.wait_for_timeout(400)
            fly = page.locator("#flyout").bounding_box()
            spots = [("above", fly["x"] + fly["width"] / 2, fly["y"] - 4), ("above, at the edge", 4, fly["y"] - 4)]
            for side, sx, sy in spots:
                if not sheet_open(): page.tap(menu); page.wait_for_timeout(400)
                page.touchscreen.tap(sx, sy); page.wait_for_timeout(700)
                real = [sheet_open(), is_open(), page.url.split("#")[1], page.locator(".scrim").count()]
                # the same touch as Chromium may deliver it: aimed at the sheet's first link, the finger beside the sheet
                if sheet_open(): page.tap("#flyout .flyx"); page.wait_for_timeout(500)          # (the real tap failed: said above)
                page.tap(menu); page.wait_for_timeout(400)
                page.evaluate("""([x, y]) => { const t = document.querySelector('#flyout .lnk');
                    t.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, cancelable: true, composed: true, pointerType: 'touch', isPrimary: true, clientX: x, clientY: y }));
                    t.click(); }""", [sx, sy]); page.wait_for_timeout(700)
                aimed = [sheet_open(), is_open(), page.url.split("#")[1], page.locator(".scrim").count()]
                strip.append((menu[-12:], side, real, aimed))
            if sheet_open(): page.tap("#flyout .flyx"); page.wait_for_timeout(400)
        check(f"Phones: a tap on the dimmed strip a few px above the sheet folds the sheet and opens nothing, even when the touch lands on the sheet's own links ({device})",
              len(strip) >= 4 and all(r == [False, False, "rightcost", 0] and a == [False, False, "rightcost", 0] for _, _, r, a in strip) and not page.errors,
              f"{strip} {page.errors[:3]}")
        # the third cold review (9c19945), on package E's bar: a sheet is a step in the history, so Back closes it and stays on
        # the page; a page picked from the sheet takes its step (Back returns to the page before, no dead step)
        page.evaluate("location.hash = '#groups'"); page.wait_for_timeout(800)
        page.evaluate("location.hash = '#rightcost'"); page.wait_for_selector(".crows .crow"); page.wait_for_timeout(400)
        page.tap('.rail .item[data-id="rates"]'); page.wait_for_timeout(400)
        opened_b = sheet_open()
        page.go_back(); page.wait_for_timeout(600)
        back_sheet = [sheet_open(), page.url.split("#")[1]]
        page.tap('.rail .item[data-id="rates"]'); page.wait_for_timeout(400)
        page.tap("#flyout .lnk >> text=Freight charges"); page.wait_for_function(DRAWN, arg=".pgbox > .pg"); page.wait_for_timeout(600)
        picked_b = [sheet_open(), page.url.split("#")[1]]
        page.go_back(); page.wait_for_timeout(800)
        back_page = [sheet_open(), page.url.split("#")[1]]
        page.go_back(); page.wait_for_timeout(800)
        back_before = page.url.split("#")[1]
        page.evaluate("location.hash = '#rightcost'"); page.wait_for_selector(".crows .crow"); page.wait_for_timeout(400)
        check(f"Phones: Back with a sheet open closes it and stays on the page; a page picked from the sheet takes its step, so Back returns to the page before it, and once more to the one before that ({device})",
              opened_b and back_sheet == [False, "rightcost"] and picked_b == [False, "freight"] and back_page == [False, "rightcost"] and back_before == "groups" and not page.errors,
              f"open {opened_b} back {back_sheet} picked {picked_b} back {back_page} then {back_before} {page.errors[:3]}")
        # the price popup: a step in the history
        page.evaluate("location.hash = '#groups'"); page.wait_for_timeout(800)
        page.evaluate("location.hash = '#rightcost'"); page.wait_for_selector(".crows .crow")
        page.evaluate(f"RP_PURCH.openHistory({json.dumps(rich['code'])})"); page.wait_for_selector(".pdialog .pchart svg")
        counts = page.evaluate("""() => { const out = []; for (const s of document.querySelectorAll('.pdialog .pchart svg')) { const sb = s.getBoundingClientRect(), ml = [...s.querySelectorAll('.mlabel')].map(e => e.getBoundingClientRect());
            for (const e of s.querySelectorAll('.pcount')) { const q = e.getBoundingClientRect(); out.push(q.left >= sb.left - .5 && q.right <= sb.right + .5 && !ml.some(m => q.left < m.right && q.right > m.left && q.top < m.bottom && q.bottom > m.top)); } } return out; }""")
        hits = page.evaluate("[...document.querySelectorAll('.pdialog .pt .hit')].slice(0, 3).map(c => c.getBoundingClientRect().width)")
        hint = page.evaluate("(() => { const g = document.querySelector('.pdialog :is(.gridscroll, .ag-grid-viewport).sup'); if (!g || g.scrollWidth <= g.clientWidth + 4) return true; const h = g.previousElementSibling; return !!h && h.classList.contains('scrollhint') && !h.hidden && g.classList.contains('more-r'); })()")
        page.go_back(); page.wait_for_timeout(600)
        back1 = [page.locator(".scrim.pdlg").count(), page.url.split("#")[1]]
        page.evaluate(f"RP_PURCH.openHistory({json.dumps(rich['code'])})"); page.wait_for_selector(".pdialog .pchart svg")
        page.tap(".pdialog .phead .ib"); page.wait_for_timeout(500)
        closed = page.locator(".scrim.pdlg").count()
        page.go_back(); page.wait_for_timeout(800)
        back2 = page.url.split("#")[1]
        check(f"Phones: Back closes the price popup and only the popup; after × Back leaves the page as before; its counts of piled points sit inside the chart, clear of the lines' labels; points are 44 px to tap; a table wider than the screen says so ({device})",
              back1 == [0, "rightcost"] and closed == 0 and back2 == "groups" and all(counts) and all(w >= 43 for w in hits) and hint and not page.errors,
              f"back {back1} closed {closed} then {back2} counts {counts} hits {hits} hint {hint} {page.errors[:3]}")
        # touch areas, small text, folds, the account's pages lit, Create cost's tabs and form
        page.goto(f"{app.base}/?at={time.time()}#dashboard"); page.wait_for_selector(".rail .item")
        small_lib = page.evaluate(HIT, ".fab, #railToggle, .rail .item, #avatar")          # the hidden ones are left out
        page.evaluate("location.hash = '#groups'"); page.wait_for_selector(".main input.search")
        small_groups = page.evaluate(HIT, ".main .btn, .main input.search")
        folds, lit = {}, {}
        for addr in ("fab-library", "purchase-files", "purchase-lines"):
            page.evaluate(f"location.hash = '#{addr}'"); ready(page)
            folds[addr] = page.locator(".about-btn, .rp-purch .headrow .pginfo-btn").count()          # About: behind the ⓘ beside the title since look v2 (10 Dec 2026)
            lit[addr] = page.evaluate("document.querySelector('.rail .item[data-id=purchases]').classList.contains('active')")
        page.evaluate("location.hash = '#pilot'"); ready(page)
        pilot = page.evaluate("[...document.querySelectorAll('.pg .notice')].filter(n => n.offsetParent && n.textContent.length > 200).length === 0")          # no long note outside the fold
        page.evaluate("location.hash = '#dashboard'"); page.wait_for_function(DRAWN, arg=".pgbox > .pg"); ready(page)
        tiny = page.evaluate("[...document.querySelectorAll('.pg .stack-seg span')].filter(e => parseFloat(getComputedStyle(e).fontSize) < 12).length")
        page.evaluate("location.hash = '#dashboard?new=cost'"); page.wait_for_selector(".popup .ptab"); page.wait_for_timeout(800)
        tabs = page.evaluate("(() => { const x = document.querySelector('.popup .ph > .ib, .popup .ph .ib').getBoundingClientRect(); return [...document.querySelectorAll('.popup .ptab')].every(t => { const r = t.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth && (r.right <= x.left + 1 || r.top >= x.bottom - 1 || r.bottom <= x.top + 1) && r.height >= 44; }); })()")
        pane = page.evaluate("(() => { const p = document.querySelector('.pane-in'); return !p || parseFloat(getComputedStyle(p).paddingRight) >= 10 && p.getBoundingClientRect().right <= innerWidth; })()")
        check(f"Phones: 44 px to tap on the side panel, New cost and Fab groups' search; text 12 px or more; About folds on the Fab library and Purchase files, Pilot's note inside it; the purchase history's pages light Purchases (package D); Create cost's tabs all in view beside the close, its form's edge shown ({device})",
              all(small_lib) and all(small_groups) and all(folds.values()) and all(lit.values()) and pilot and tiny == 0 and tabs and pane and not page.errors,
              f"rail {small_lib} groups {small_groups} folds {folds} lit {lit} pilot {pilot} tiny {tiny} tabs {tabs} pane {pane} {page.errors[:3]}")
        # the second cold review (6a8c1a2): grids say there is more, Fab groups lights Settings, no rail tooltip left over a
        # card, 44 px on the crumb's home, Right cost's title, pickers and sliders, the chart's counts 12 px, the sheet's
        # links in columns on a phone on its side and the dimmed edge closing it
        grids = {}
        for addr in ("groups", "fab-library", "purchase-lines", "purchase-files"):
            page.evaluate(f"location.hash = '#{addr}'"); ready(page)
            grids[addr] = page.evaluate("[...document.querySelectorAll('.main :is(.gridscroll, .ag-grid-viewport).pgt')].filter(g => g.scrollWidth > g.clientWidth + 4 && g.scrollLeft < 4).every(g => g.classList.contains('more-r') && g.previousElementSibling && g.previousElementSibling.classList.contains('scrollhint') && !g.previousElementSibling.hidden)")
        page.evaluate("location.hash = '#groups'"); ready(page)
        groups_lit = page.evaluate("document.querySelector('.rail .item[data-id=purchases]').classList.contains('active') && [...document.querySelectorAll('.rail .item.active')].filter(e => e.offsetParent).length === 1")
        crumb = page.evaluate(HIT, ".crumb > a:first-child")
        page.evaluate("location.hash = '#rightcost'"); page.wait_for_selector(".crows .crow")
        title = page.evaluate(HIT, ".main.listpage .title")
        page.tap('.rail .item[data-id="home"]'); page.wait_for_function(DRAWN, arg=".pgbox > .pg"); page.wait_for_timeout(800)
        rtips = page.evaluate("[...document.querySelectorAll('.rail .rtip')].filter(t => getComputedStyle(t).display !== 'none').length")
        tall = page.evaluate("[...document.querySelectorAll('.pg select, .pg input[type=range]')].filter(e => e.offsetParent).map(e => e.getBoundingClientRect().height)")
        page.evaluate("location.hash = '#yarn'"); ready(page)
        tall += page.evaluate("[...document.querySelectorAll('.pg input.filter')].filter(e => e.offsetParent).map(e => e.getBoundingClientRect().height)")
        page.evaluate(f"RP_PURCH.openHistory({json.dumps(rich['code'])})"); page.wait_for_selector(".pdialog .pchart svg")
        sizes = page.evaluate("[...document.querySelectorAll('.pdialog .pcount')].map(e => parseFloat(getComputedStyle(e).fontSize))")
        page.go_back(); page.wait_for_timeout(500)
        page.tap('.rail .item[data-id="rates"]'); page.wait_for_timeout(400)
        cols = page.evaluate("(() => { const f = document.querySelector('#flyout'), l = [...f.querySelectorAll('.lnk')]; return [new Set(l.map(x => Math.round(x.getBoundingClientRect().left))).size, f.scrollWidth <= f.clientWidth + 1, l.every(x => { const q = x.getBoundingClientRect(); return q.bottom <= innerHeight && q.right <= innerWidth; })]; })()")
        fly = page.locator("#flyout").bounding_box()
        page.touchscreen.tap(vw - 3, max(3, fly["y"] / 2)); page.wait_for_timeout(500)
        edge = not sheet_open()
        wide_enough = vw >= 560
        check(f"Phones: the purchase-history grids say there is more beside them; Fab groups lights Purchases (package D); no rail tooltip stays; 44 px on the crumb's home, Right cost's title, pickers, sliders and filter; the chart's counts 12 px; the Prices sheet in columns on a phone on its side, all in view, and its dimmed edge closes it ({device})",
              all(grids.values()) and groups_lit and all(crumb) and all(title) and rtips == 0 and tall and min(tall) >= 44 and all(x >= 12 for x in sizes)
              and (cols[0] >= 2 if wide_enough else True) and cols[1] and (cols[2] if wide_enough else True) and edge and not page.errors,
              f"grids {grids} lit {groups_lit} crumb {crumb} title {title} tips {rtips} tall {tall} counts {sizes} cols {cols} edge {edge} {page.errors[:3]}")
        # GP, 7 Dec 2026: the account's round button never lies over a list's ⋮: each list on Right cost's table, its toolbar scrolled
        # to the top of the screen, has its ⋮ the element at its own centre (the button stepped aside); at the page's top the
        # account's button is there to tap
        tappable = """sel => { const m = [...document.querySelectorAll(sel)].find(b => b.offsetParent); if (!m) return null;
            const r = m.getBoundingClientRect(), e = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return !!e && (e === m || m.contains(e)); }"""
        dots = {}
        for addr in ("rightcost", "fab-library", "purchase-lines", "suppliers", "groups"):
            page.goto(f"{app.base}/?at={time.time()}#{addr}"); page.wait_for_selector(".rctool button[aria-label=More]"); ready(page)
            at_top = [page.evaluate(tappable, ".rctool button[aria-label=More]"), page.evaluate(tappable, "#avatar")]
            page.evaluate("() => { const t = [...document.querySelectorAll('.rctool')].find(b => b.offsetParent); scrollTo(0, Math.max(0, t.getBoundingClientRect().top + scrollY - 10)); }")
            page.wait_for_timeout(500)
            dots[addr] = at_top + [page.evaluate(tappable, ".rctool button[aria-label=More]"), round(page.evaluate("document.querySelector('.rctool button[aria-label=More]').getBoundingClientRect().top"))]
        check(f"Phones: on each list on Right cost's table (Right cost, Fab library, Purchase lines, Suppliers, Fab groups) the toolbar's ⋮ is never under the "
              f"account's round button: tappable at the top of the screen; at the page's top the account's button is tappable ({device})",
              all(v[1] and v[2] for v in dots.values()) and not page.errors, f"{dots} {page.errors[:3]}")
        page.context.close()

    # nothing scrolls sideways on a small phone or a phone on its side
    for device in ("iPhone SE", "iPhone 13 landscape"):
        page = phone(device); bad = []
        for addr in [a for a, _ in PAGES] + ["rightcost", "groups", "group/" + rich["group"], "purchase-lines", "purchase-files", "fab-library", "dashboard?new=cost"]:
            page.goto(f"{app.base}/?at={time.time()}#{addr}")
            until(page, "() => !document.querySelector('.boot') && !/^Loading/.test((document.querySelector('.main') || {}).innerText || '')")          # measured as it is
            ready(page)
            sw, iw = page.evaluate("[document.documentElement.scrollWidth, innerWidth]")
            if sw > iw:
                bad.append(f"{addr}: {sw} > {iw}")
        check(f"Phones: no page scrolls sideways ({device})", not bad and not page.errors, f"{bad} {page.errors[:3]}")
        page.context.close()

    # offline, after one visit
    page = phone()
    page.goto(f"{app.base}/#dashboard"); page.wait_for_function(DRAWN, arg=".pgbox > .pg", timeout=60000)
    page.evaluate("navigator.serviceWorker.ready.then(() => true)")
    page.reload(); page.wait_for_function(DRAWN, arg=".pgbox > .pg", timeout=60000); page.wait_for_timeout(1000)
    worker = page.evaluate("navigator.serviceWorker.controller ? navigator.serviceWorker.controller.scriptURL : ''")
    version = page.evaluate("document.documentElement.dataset.v")
    page.evaluate("location.hash = '#yarn'"); page.wait_for_selector(".pg .yp-bar .btn >> text=Upload", timeout=30000)          # seen once, so kept
    page.evaluate("location.hash = '#dashboard'"); page.wait_for_function(DRAWN, arg=".pgbox > .pg", timeout=60000); page.wait_for_timeout(500)
    page.context.set_offline(True)
    page.reload(); until(page, OFF_BAR, "showing data from"); until(page, DRAWN, ".pgbox > .pg")            # the app opened afresh with no connection
    # dec11 check 12: the libraries came from the worker's store too (/vendor/), their components defined and every icon drawn
    until(page, "() => document.documentElement.classList.contains('wa-ready') && typeof agGrid === 'object'", timeout=15000)
    vendor = page.evaluate("""async () => { const keys = []; for (const n of await caches.keys()) for (const r of await (await caches.open(n)).keys()) keys.push(new URL(r.url).pathname);
      return { wa: document.documentElement.classList.contains('wa-ready'), grid: typeof agGrid === 'object', kept: keys.filter(k => k.startsWith('/vendor/')).length }; }""")
    vendor["blank"] = page.evaluate(rp_ui.BLANK_ICONS_JS)
    line = page.evaluate("(document.querySelector('#offline') && !document.querySelector('#offline').hidden) ? document.querySelector('#offline').innerText : ''")
    opened = page.locator(".rail .item").count() > 0 and page.locator(".pgbox > .pg").count() > 0
    said = page.evaluate("""async () => { try { await fetch('/api/rates/cell', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' }); return 'sent'; } catch (e) { return e.message; } }""")
    text = page.inner_text("body")
    # Yarn prices' Upload (GP, 14 Dec 2026: the page's Edit is gone; its prices are typed in the table, Upload is its change button)
    page.evaluate("location.hash = '#yarn'"); until(page, "() => [...document.querySelectorAll('.pg .yp-bar .btn')].some(b => /Upload/.test(b.textContent))")
    edit = page.locator(".pg .yp-bar .btn", has_text="Upload")
    refused = edit.count() > 0
    if refused:
        edit.first.click(); page.wait_for_timeout(500)
        refused = "needs a connection" in page.inner_text("#offline") and page.locator(".scrim.yp-dialog").count() == 0
    room = page.evaluate("Math.max(...[document.querySelector('.main'), document.querySelector('.main .pgbox')].filter(Boolean).map(e => parseFloat(getComputedStyle(e).paddingBottom)))")
    page.context.set_offline(False)
    check("Offline: Upload (Yarn prices) says at once that the change needs a connection and opens nothing; the page leaves room under it for the offline line",
          refused and room >= 84, f"refused {refused} room {room}")
    check("Offline: after one visit the app opens with its last data, says \"You're offline – showing data from ...\" with Retry, and a change says it needs a connection (the worker is the deployed version's)",
          worker.endswith("/sw.js?v=" + version) and opened and "showing data from" in line and "Retry" in line and "needs a connection" in said
          and "Failed to fetch" not in text, f"worker {worker!r} version {version!r} line {line!r} said {said!r}")
    check("dec11 check 12: offline after one visit, the libraries open from the worker's store (Web Awesome's components and AG Grid in, "
          "the /vendor/ files kept, every icon drawn)", vendor["wa"] and vendor["grid"] and vendor["kept"] >= 10 and not vendor["blank"], f"{vendor}")
    page.context.close()
    # the Dashboard opened first, before the worker took charge, is kept all the same (asked for again once it has); a page
    # with nothing kept says only "You're offline" (no time); the selection bar of Right cost sits above the offline line
    page = phone("iPhone 13")
    page.goto(f"{app.base}/#dashboard"); page.wait_for_function(DRAWN, arg=".pgbox > .pg", timeout=60000)
    page.wait_for_function("() => !!navigator.serviceWorker.controller", timeout=60000); page.wait_for_timeout(2500)
    page.evaluate("location.hash = '#rightcost'"); page.wait_for_selector(".crows .crow"); page.wait_for_timeout(1500)
    page.evaluate("location.hash = '#dashboard'"); page.wait_for_function(DRAWN, arg=".pgbox > .pg", timeout=60000); page.wait_for_timeout(1000)
    page.context.set_offline(True)
    page.reload(); until(page, OFF_BAR, "You're offline"); until(page, DRAWN, ".pgbox > .pg")
    dash = page.inner_text(".main")
    page.evaluate("location.hash = '#rightcost'"); page.wait_for_selector(".crows .crow")
    page.locator(".crows .crow .ck").first.tap(); page.wait_for_timeout(500)
    sel = page.evaluate("(() => { const s = document.querySelector('#selbar').getBoundingClientRect(), o = document.querySelector('#offline').getBoundingClientRect(), r = document.querySelector('#rail').getBoundingClientRect(); return [s.bottom, o.top, o.bottom, r.top]; })()")
    page.evaluate("location.hash = '#users'"); until(page, "() => /^You're offline/.test(document.querySelector('#offline').innerText) && !/showing data/.test(document.querySelector('#offline').innerText)")
    plain = page.evaluate("document.querySelector('#offline').innerText")
    page.context.set_offline(False)
    check("Offline: the Dashboard opened first (before the worker) is kept; a page with nothing kept says only \"You're offline\"; Right cost's selection bar sits above the offline line, and the offline line above the bottom bar",
          "not been opened" not in dash and "not been kept" not in dash and sel[0] <= sel[1] and sel[2] <= sel[3] and plain.startswith("You're offline") and "showing data" not in plain
          and not [e for e in page.errors if "Failed to load resource" not in e],          # the browser's own lines for requests made offline
          f"dashboard {dash[:120]!r} selection {sel} users {plain!r} {page.errors[:3]}")
    page.context.close()
    # a first visit that loses its connection before the worker keeps anything: "You're offline", not the database
    conf = dict(p.devices["iPhone SE"]); conf.pop("default_browser_type", None)
    ctx = browser.new_context(**conf, service_workers="block"); page = ctx.new_page()
    page.route("**/api/me", lambda r: r.abort())
    page.clock.install()            # the page's own timers on a clock the check moves on (its 5 s asking again), not waited for
    page.goto(f"{app.base}/#dashboard"); until(page, "() => /database is slow|offline/i.test((document.querySelector('.main') || {}).innerText || '')")
    ctx.set_offline(True); page.clock.fast_forward(6500)
    until(page, "() => /You're offline/.test(document.querySelector('.main').innerText)")
    said = page.inner_text(".main")
    check("Offline: on a first visit with no connection the page says \"You're offline\", never that the database is slow",
          "You're offline" in said and "database" not in said, said[:120])
    ctx.close()
    signed_out(browser, p, app, check)


def signed_out(browser, p, app, check):
    """Azure's sign-in lapsing (the owner's iPhone, 30 Nov 2026): an /api/ address opened as a page goes to the app, never
    raw JSON; with the app open, Azure's redirect answering its requests shows "Your sign-in has ended" with Sign in
    (never "You're offline" from the kept answers, nor "Unexpected end of JSON input"), with the service worker and
    without; and back from signing in at "/", the page the person was on opens again."""
    conf = dict(p.devices["iPhone 13"]); conf.pop("default_browser_type", None)
    lapsed = lambda r: r.fulfill(status=302, headers={"Location": "https://login.microsoftonline.invalid/authorize"})
    for sw in ("allow", "block"):
        ctx = browser.new_context(**conf, service_workers=sw); page = track_requests(ctx.new_page()); errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(f"{app.base}/api/store"); page.wait_for_timeout(1500)
        landed = page.url
        page.goto(f"{app.base}/#rightcost"); page.wait_for_selector(".cards .card, .crows .crow", timeout=60000)
        if sw == "allow":
            page.wait_for_function("() => !!navigator.serviceWorker.controller", timeout=60000)
            page.evaluate("location.hash = '#yarn'"); page.wait_for_selector(".pg .yp-bar .btn >> text=Upload", timeout=30000)    # kept by the worker
            page.evaluate("location.hash = '#rightcost'"); page.wait_for_selector(".cards .card, .crows .crow", timeout=30000)
        ctx.route("**/api/**", lapsed)
        page.evaluate("location.hash = '#yarn'"); until(page, OFF_BAR, "sign-in has ended"); ready(page)
        page.evaluate("location.hash = '#rightcost/all'"); ready(page)
        page.evaluate("location.hash = '#users'"); ready(page)
        line = page.evaluate("(() => { const b = document.querySelector('#offline'); return b && !b.hidden ? b.innerText : ''; })()")
        # the bar sits above the phone's bottom tab bar (package E), not over it
        above = page.evaluate("(() => { const o = document.querySelector('#offline').getBoundingClientRect(), r = document.querySelector('#rail').getBoundingClientRect(); return o.bottom <= r.top + 1; })()")
        text = page.inner_text("body")
        # a page whose data the lapsed sign-in stopped: the shared state says so with Sign in, not "could not be loaded"
        page.evaluate("RP.state.meta = null; location.hash = '#cotton'"); ready(page)
        state_ = page.inner_text(".main")
        ctx.unroute("**/api/**", lapsed)
        back = ""
        if sw == "block":
            # Sign in reloads the page; Azure's sign-in page then comes back to "/" with no '#': the page opens again
            state = {"n": 0}

            def sign_in(r):
                if r.request.is_navigation_request() and not state["n"]:
                    state["n"] = 1
                    return r.fulfill(status=200, content_type="text/html", body=f'<a id="signed-in" href="{app.base}/">Continue</a>')
                return r.continue_()
            ctx.route(f"{app.base}/**", sign_in)
            page.locator("#offline button", has_text="Sign in").click()
            page.wait_for_selector("#signed-in", timeout=30000); page.click("#signed-in")
            page.wait_for_function("() => !document.querySelector('.boot')", timeout=60000); ready(page)
            back = page.url
        check(f"Signed out ({'service worker' if sw == 'allow' else 'no service worker'}): an /api/ address opened as a page goes to the app; "
              "the app's requests answered by Azure's sign-in say \"Your sign-in has ended\" with Sign in, never offline or a JSON error"
              + ("; back from signing in, the page the person was on opens again" if sw == "block" else ""),
              landed.rstrip("/") == app.base.rstrip("/") and "Your sign-in has ended" in line and "Sign in" in line and above
              and "Your sign-in has ended" in state_ and "could not be loaded" not in state_
              and "offline" not in line and "Unexpected end of JSON" not in text and "could not be loaded" not in text
              and '"store"' not in text and not errors and (sw == "allow" or back.endswith("/#cotton")),
              f"landed {landed} line {line!r} above {above} page {state_[:120]!r} back {back} errors {errors[:2]} text {text[:160]!r}")
        ctx.close()


def frame_pass(tab, open_at, app, rich, check):
    """The Look v2 frame pass (GP, 10 Dec 2026: "one page frame ... one left edge"): the title, tabs, toolbar and cards share
    one left edge on Home, Yarn prices, Freight charges and Purchase lines (a computer and a phone); Purchases has one tab row
    (a tab a page, under the title, the page shown lit, the tab picked in view on a phone; no second row of pills); a table
    asked for while the browser is offline says so ("You're offline: this list shows when you're back online"), not that the
    server refused a filter, and shows its rows again by itself once back online."""
    EDGE = """sel => { const L = s => { const e = [...document.querySelectorAll(s)].find(e => e.getClientRects().length && e.getBoundingClientRect().width > 0); return e ? Math.round(e.getBoundingClientRect().left) : null; };
      return [L('.main h1'), L('.main .crumb'), L(sel)]; }"""
    pages = (("dashboard", ".pgbox > .pg", ".main .pg .hm-tile, .main .pg .card"), ("yarn", ".pgbox > .pg", ".main .pg .rpt .rctool"),
             ("freight", ".pgbox > .pg", ".main .pg .card, .main .pg .table-wrap"), ("purchase-lines", None, ".main .rpt .rctool"))
    edges = {}
    for size, look in ((DESK, "computer"), (PHONE, "phone")):
        for addr, where, sel in pages:
            if not page_wanted(addr):
                continue
            page = tab("light", size)
            open_at(page, addr, where)
            page.wait_for_selector(sel.split(", ")[0], state="attached")
            page.wait_for_timeout(400)
            edges[f"{addr} {look}"] = page.evaluate(EDGE, sel) + [page.evaluate("document.documentElement.scrollWidth - innerWidth")] + page.errors[:2]
            page.context.close()
    if edges:
        check("Look v2 frame pass: one left edge: the title, the crumb and the first card (Home's tiles, Yarn prices' and Purchase lines' "
              "toolbars, Freight charges' card) start at the same x on a computer and a phone, nothing sideways",
              all(len(v) == 4 and v[0] is not None and v[0] == v[1] == v[2] and v[3] <= 1 for v in edges.values()), f"{edges}")

    if page_wanted("purchase-lines"):
        TABS = """() => { const rows = [...document.querySelectorAll('.main .purchtabs .tabs')], row = rows[0], h1 = document.querySelector('.main h1');
          const on = row && row.querySelector('.tab.on'), r = row && row.getBoundingClientRect(), o = on && on.getBoundingClientRect();
          // the sub-tab switch (GP, 17 Dec 2026): at the left of the table's toolbar, or in the head where the page has no toolbar
          const sw = document.querySelector('.main .subseg.purchchips'), chips = sw ? [...sw.querySelectorAll('.subseg-b')] : [];
          const tool = sw && sw.closest('.rctool'), inHead = !!(sw && sw.closest('.purchtabs'));
          return { rows: rows.length, pills: document.querySelectorAll('.main .purchtabs .purchsub').length,
            tabs: row ? [...row.querySelectorAll('.tab')].map(t => t.textContent) : [], on: on ? on.textContent : null,
            chips: chips.map(c => c.textContent), chipOn: chips.filter(c => c.classList.contains('on')).map(c => c.textContent),
            switches: document.querySelectorAll('.main .subseg.purchchips').length, oldChips: document.querySelectorAll('.main .pchip').length,
            inTool: !!tool && tool.firstElementChild === sw, inHead,
            fits: !sw || sw.getBoundingClientRect().right <= innerWidth + 1 || sw.scrollWidth > sw.clientWidth || (tool && tool.scrollWidth > tool.clientWidth),
            upload: !!document.querySelector('.main .purchtabs .purchup'),
            under: !!(row && h1) && r.top >= h1.getBoundingClientRect().bottom, inView: !!o && o.left >= r.left - 1 && o.right <= r.right + 1,
            sideways: document.documentElement.scrollWidth - innerWidth,
            // the compact page head (GP, 17 Dec 2026): on a computer the tabs (and a switch in the head) beside the title, in its row
            // (a code's, a group's or a mill's page: its own head, .dhead, holds the tab row on the title's row)
            compact: !!document.querySelector('.main .pghead, .main .dhead .purchtabs'),
            beside: !!(row && h1) && [row, ...(inHead ? [sw] : [])].every(e => { const b = e.getBoundingClientRect(), a = h1.getBoundingClientRect(); return Math.abs((b.top + b.bottom) / 2 - (a.top + a.bottom) / 2) < 16; }) }; }"""
        # dec11 J2, J3, J5, J6, J8: the tabs Order · Fabric · Supplier, the picked tab's chips under them (Order group's once
        # its page is registered), a page under a chip lights it, the pages left out of the tabs light their tab and no chip;
        # "Upload purchase file" on Order › Order only
        want = ["Order", "Fabric", "Supplier"]
        got = {}
        for size, look in ((DESK, "computer"), (PHONE, "phone")):
            for addr, lit, chip, upload in (("purchase-lines", "Order", "Order", True), ("purchase-files", "Order", None, True), ("plan", "Order", None, False),
                                            ("samples", "Fabric", None, False), ("fab-library", "Fabric", "Fabric list", False),
                                            (f"group/{rich['group']}" if rich else "groups", "Fabric", "Fabric group", False), ("suppliers", "Supplier", "Suppliers", False)):
                page = tab("light", size)
                open_at(page, addr, None)
                page.wait_for_selector(".main .purchtabs .tab.on")
                page.wait_for_timeout(600)          # the tab row settles the tab picked into view after a frame
                t = page.evaluate(TABS)
                reg = page.evaluate("() => !!(window.RP && RP.pages && RP.pages['order-groups']) || (typeof RP_PAGES !== 'undefined' && !!RP_PAGES['order-groups'])")
                chips = {"Order": ["Order"] + (["Order group"] if reg else []), "Fabric": ["Fabric list", "Fabric group"], "Supplier": ["Suppliers"]}[lit]
                chips = chips if len(chips) > 1 else []          # a tab with one chip has no switch: the tab says it
                row = page.evaluate(TABROW_BTN, [".main .purchtabs .tabs", ".main .purchtabs .purchup"]) if look == "phone" and upload else {}
                # the switch: at the toolbar's left on a page with a table toolbar (Order, Fabric list, Fabric group), else in the head;
                # never a row of pill chips (GP, 17 Dec 2026)
                in_tool = addr in ("purchase-lines", "fab-library", "groups")
                at = (t["inTool"] and not t["inHead"]) if in_tool else (t["inHead"] and not t["inTool"])
                placed = (t["switches"] == (1 if chips else 0) and t["oldChips"] == 0 and t["fits"] and (not chips or at)
                          and (t["beside"] if look == "computer" and t["compact"] else t["under"]))
                t["tabrow"] = row
                got[f"{addr} {look}"] = [(not row or TABROW_OK(row)) and t["rows"] == 1 and t["pills"] == 0 and t["tabs"] == want and t["on"] == lit and t["chips"] == chips and t["chipOn"] == ([chip] if chip and chips else [])
                                         and placed and t["upload"] == upload and t["inView"] and t["sideways"] <= 1, t, page.errors[:2]]
                page.context.close()
        check("dec11 J2, J3, J5, J6, J8: Purchases has one tab row (Order · Fabric · Supplier) and the picked tab's sub-tabs as one switch (GP, 17 Dec 2026): "
              "at the left of the table's toolbar on Order, Fabric list and Fabric group, in the head beside the tabs on a page with no toolbar, never a row "
              "of chips (Order, Order group once its page is there; Fabric list, Fabric group; Supplier's one chip: no switch); a page under a chip lights it (a Fab group's page: Fabric group), "
              "Purchase files, Plan purchases and Samples vs bulk light their tab and no chip; Upload purchase file on Order › Order and on Purchase files (its head row, GP 17 Dec 2026); in view on a phone, "
              "in the tab row at its right with the tabs sliding beside it (GP 13 Dec 2026, IA v3 Q4), nothing sideways",
              all(v[0] and not v[2] for v in got.values()), f"{ {k: v for k, v in got.items() if not v[0] or v[2]} }")

        # a table asked for while the browser is offline
        page = tab("light", DESK)
        open_at(page, "purchase-lines", None)
        page.wait_for_selector(".main .rpt .grid :is(tbody tr, .ag-row)")
        page.context.set_offline(True)
        page.fill(".main .rpt .rctool input.search", "MU")
        page.keyboard.press("Enter")
        try:
            page.wait_for_selector(".main .rpt .estate.err", timeout=15000)
        except Exception:  # noqa: BLE001 - said by the check
            pass
        said = page.evaluate("(document.querySelector('.main .rpt .estate.err .eline') || {}).textContent || ''")
        clear = page.locator(".main .rpt .rpt-clear").count()
        page.context.set_offline(False)
        try:
            page.wait_for_selector(".main .rpt .grid :is(tbody tr, .ag-row)", timeout=20000)
        except Exception:  # noqa: BLE001 - said by the check
            pass
        back = page.locator(".main .rpt .grid :is(tbody tr, .ag-row)").count()
        check("Look v2 frame pass: a table asked for while offline says \"You're offline: this list shows when you're back online\" (not that the "
              "server refused a filter, no Clear filters), and shows its rows by itself once back online",
              said == "You're offline: this list shows when you're back online" and clear == 0 and back > 0,
              f"said {said!r} clear {clear} rows back {back} {[e for e in page.errors if 'Failed to load resource' not in e and 'ERR_INTERNET' not in e][:3]}")
        page.context.close()

    # the space rule (SPACE_RULE): the admin's own pages are measured where an admin is signed in (checks/foundation_browser.py)
    space = {}
    for addr in ("rightcost", "purchase-lines", "fab-library", "groups", "suppliers", "all-uploads", "uploads"):
        if not page_wanted(addr):
            continue
        page = tab("light", {"width": 1366, "height": 800})
        open_at(page, addr, None)
        try:          # a page that asks the server first (Health's own checks) draws its list a moment later
            page.wait_for_function("() => [...document.querySelectorAll('.main :is(.ag-root-wrapper, table, .rpt)')].some(e => e.getClientRects().length && e.getBoundingClientRect().height > 0)", timeout=30000)
        except Exception:  # noqa: BLE001 - said by the check
            pass
        page.wait_for_timeout(1200)
        got = page.evaluate(SPACE_RULE)
        space[addr] = [got["top"] is not None and got["top"] <= 160 and not got["tall"], got, page.errors[:2]]
        page.context.close()
    if space:
        check("The space rule (GP, 17 Dec 2026): on each list page at 1366 x 800 (Right cost, Order, Fabric list, Fabric group, Suppliers, "
              "Uploads, Quote uploads; the admin's pages in part F0) the first table starts at 160 px or higher, with no paragraph "
              "of more than one line between the title and it",
              all(v[0] and not v[2] for v in space.values()), f"{ {k: v for k, v in space.items() if not v[0] or v[2]} }")


def package_d(browser, p, app, check):
    """Package D (30 Nov 2026), from the cold reviews of 30 Nov: the side panel's menu entries (Purchases with the purchase
    history; Yarn forecast, Budget and Exchange rates under Prices; no setup lists kept in a browser:
    deleted on 1 Dec 2026) and the item lit on every page; Create cost's messages for figures out of range, the cost waiting until
    they are put right; one quantity control said plainly; Purchase lines opening on the lines that count with "All lines"
    one click away; one style of figures and dates (en-IN, a true minus, "23 Nov 2026"); method folded under a one-line
    lead; the Dashboard's labels at 4.5:1; the crumbs; an empty Budget asked for without a refusal in the console."""
    def page_at(size=(1440, 900), device=None):
        if device:
            conf = dict(p.devices[device]); conf.pop("default_browser_type", None); ctx = browser.new_context(**conf)
        else:
            ctx = browser.new_context(viewport={"width": size[0], "height": size[1]}, locale="en-IN")
        pg = ctx.new_page(); pg.errors = []
        pg.on("console", lambda m: pg.errors.append(m.text) if m.type == "error" and not any(x in (m.text + str(m.location)) for x in IGNORE) else None)
        pg.on("pageerror", lambda e: pg.errors.append(str(e)))
        pg.set_default_timeout(60000)
        return track_requests(pg)

    # the side panel: its entries and the item lit
    page = page_at()
    page.goto(f"{app.base}/#dashboard"); page.wait_for_function(DRAWN, arg=".pgbox > .pg", timeout=60000)
    rail = page.evaluate("[...document.querySelectorAll('.rail .grp.menus .item')].filter(b => !b.hidden && b.offsetParent).map(b => b.dataset.id)")          # the menus; Uploads, Downloads, Notifications sit at the foot
    links = lambda: page.evaluate("[...document.querySelectorAll('#flyout .lnk')].map(b => b.textContent)")
    page.click('.rail .item[data-id="purchases"]'); page.wait_for_timeout(300)
    purch = links()
    purch_title = page.evaluate("(document.querySelector('#flyout .ttl') || {}).textContent || ''").strip()
    page.click('.rail .item[data-id="purchases"]'); page.wait_for_timeout(200)
    page.click('.rail .item[data-id="market"]'); page.wait_for_timeout(300)
    prices = links()
    page.click('.rail .item[data-id="market"]'); page.wait_for_timeout(200)
    page.click('.rail .item[data-id="rates"]'); page.wait_for_timeout(300)
    rates_ = links()
    page.click('.rail .item[data-id="rates"]'); page.wait_for_timeout(200)
    page.click("#avatar"); page.wait_for_timeout(300)
    account = links()
    acc_order = [x for x in account if x in ("Purchase files", "Purchase lines", "Fab library", "Fab groups")]
    page.click("#avatar"); page.wait_for_timeout(200)
    # the eight setup lists kept in a browser were deleted on 1 Dec 2026 (the costing never read them): none offered, and
    # an old address of one opens the Dashboard
    GONE = ["Rating scale types", "Rating scales", "Cost sheet types", "Material cost configuration", "Seasonal exchange rates", "Payment terms", "Delivery terms", "Sample type",
            "Show unused setup lists", "Hide unused setup lists"]
    page.evaluate("location.hash = '#lib/Payment terms'"); page.wait_for_timeout(900)
    old_lib = page.url.split("#")[1]
    check("IA v3 (B1-B4, B7): the side panel has Home, Right cost, Market prices, Rates and settings and Purchases; Market prices offers Dashboard, Yarn prices, Cotton prices "
          "and Exchange rates (Dashboard first, stage 3), Rates and settings Mill rate card, Freight charges and Calculation settings, nothing else; Purchases Order, Fabric and Supplier, "
          "nothing else (dec11 J1); no setup lists kept in a browser (deleted), an old "
          "address of one opens the Dashboard; the account menu shows nothing the menus have",
          rail == ["home", "costs", "market", "rates", "purchases"] and purch == ["Order", "Fabric", "Supplier"]
          and prices == ["Dashboard", "Yarn prices", "Cotton prices", "Exchange rates"] and rates_ == ["Mill rate card", "Freight charges", "Calculation settings"]
          and not any(x in prices + account for x in GONE) and old_lib == "dashboard" and not acc_order and not any(x in account for x in prices + rates_)
          and purch_title == "Purchases" and not page.errors,
          f"rail {rail} purchases {purch} market {prices} rates {rates_} old address {old_lib} account {account} {page.errors[:3]}")
    lit, crumbs = {}, {}
    for addr in ("dashboard", "freight", "rightcost", "yarn", "forecast", "budget", "fx", "groups", "group/" + app.rich_group, "purchase-files", "purchase-lines", "fab-library", "users"):
        page.evaluate(f"location.hash = {json.dumps('#' + addr)}"); page.wait_for_timeout(900)
        lit[addr] = page.evaluate("[...document.querySelectorAll('.rail .item.active')].map(b => b.dataset.id).join()")
        crumbs[addr] = page.evaluate("(document.querySelector('.main .crumb') || {}).textContent || ''").replace(" ", " ").strip()
    want = {"dashboard": "home", "freight": "rates", "rightcost": "costs", "yarn": "market", "forecast": "market", "budget": "market", "fx": "market",
            "groups": "purchases", "group/" + app.rich_group: "purchases", "purchase-files": "purchases", "purchase-lines": "purchases", "fab-library": "purchases", "users": ""}
    check("Package D: the rail lights the right item on every page (the purchase history lights Purchases; Users and roles none); "
          "the crumbs say where a page is (Home: \"› Home\", no menu before it; Purchase files: Purchases › Purchase files; Yarn forecast: "
          "Market prices › Yarn forecast, its own title; Right cost: › Right cost, GP 13 Dec 2026)",
          lit == want and crumbs["dashboard"] == "› Home" and crumbs["forecast"] == "› Market prices › Yarn forecast" and crumbs["rightcost"] == "› Right cost" and crumbs["purchase-files"] == "› Purchases › Purchase files" and crumbs["fx"] == "› Market prices › Exchange rates"
          and crumbs["groups"] == "› Purchases › Fabric group" and not page.errors, f"{ {k: v for k, v in lit.items() if want[k] != v} } {crumbs}")

    # Create cost: figures out of range said in words, the cost waiting until they are put right
    page.goto(f"{app.base}/#dashboard?new=cost"); page.wait_for_selector(".cost-split")
    page.click("text=Load the example"); page.wait_for_selector(".cost-out .hero"); page.wait_for_timeout(800)
    before = page.inner_text(".cost-out .hero .big")
    page.click("[data-step=cons]"); page.wait_for_timeout(300)
    for f, v in (("#f-epi", "5000"), ("#f-ppi", "-3"), ("#f-finished-width-in-", "0")):
        page.fill(f, v); page.keyboard.press("Tab"); page.wait_for_timeout(300)
    msgs = page.evaluate("[...document.querySelectorAll('.ferr')].filter(e => !e.hidden).map(e => e.textContent)")
    invalid = page.evaluate("['f-epi', 'f-ppi', 'f-finished-width-in-'].map(i => document.getElementById(i).getAttribute('aria-invalid'))")
    waiting = page.inner_text(".cost-out")
    for f, v in (("#f-epi", "132"), ("#f-ppi", "84"), ("#f-finished-width-in-", "58")):
        page.fill(f, v); page.keyboard.press("Tab"); page.wait_for_timeout(300)
    page.wait_for_selector(".cost-out .hero"); page.wait_for_timeout(500)
    back = page.inner_text(".cost-out .hero .big")
    check("Package D: Create cost says in words when EPI, PPI or the width is out of range (EPI 5000, PPI −3, width 0), marks the boxes, "
          "lists them where the cost would be, and costs again once they are put right (the example's figure again)",
          msgs == ["Ends per inch (EPI) is from 20 to 400", "Picks per inch (PPI) is from 20 to 400", "Finished width is from 30 to 130 inches (inches, not centimetres)"]
          and invalid == ["true", "true", "true"] and "Put these right first" in waiting and back == before and "Rs " in back and not page.errors,
          f"{msgs} {invalid} {waiting[:200]!r} {before!r} {back!r} {page.errors[:3]}")
    page.click("[data-step=terms]"); page.wait_for_timeout(300)
    qty = page.inner_text(".step.open:has([data-step=terms])")          # every stage is open (GP, 16 Dec 2026): the price terms' own
    labels = page.evaluate("[...document.querySelectorAll('.step.open:has([data-step=terms]) label')].map(l => [...l.childNodes].filter(n => !(n.classList && n.classList.contains('nc-fchips'))).map(n => n.textContent).join(''))")          # a label's words, without its S-chips (16 Dec 2026)
    sizes = page.evaluate("[...document.querySelectorAll('#f-order-size option')].map(o => o.textContent)")
    page.click("[data-step=weave]"); page.wait_for_timeout(300)
    weaves = page.evaluate("[...document.querySelectorAll('#f-weave option')].map(o => o.textContent)")
    check("Package D: Create cost's quantity is one clear choice (it says which of order size and quantity band the costing uses; no \"pilot slabs\"); "
          "the weave list shows both names of a pair not yet decided (GP: suggested, not merged) and leaves out the knit \"Rib Seamless Tubular\"; the order size "
          "slab that ends at 3,000 m is said as ending at 2,999 m",
          "Order quantity is charged once" in qty and "This costing uses the order size" in qty and "pilot" not in qty.lower() and "Order size" in labels
          and "Ripstop" in weaves and "Ribstop" in weaves and "Broken Twill" in weaves and "Twill-Broken" in weaves and "Rib Seamless Tubular" not in weaves
          and "1,000 to 2,999 m" in sizes and "1,000 to 3,000 m" not in sizes,
          f"{qty[:300]!r} {labels} {[w for w in weaves if 'ip' in w or 'Broken' in w]}")
    # a printed fabric's pattern
    page.click("text=New fabric"); page.wait_for_timeout(600)
    page.click("[data-step=yarn]"); page.wait_for_timeout(300)          # New cost on the path finder (16 Dec 2026): the content is in stage 2, the route in stage 3
    page.click("button.chip[data-v='100% cotton']"); page.wait_for_timeout(300)
    page.click("[data-step=colour]"); page.wait_for_timeout(300)
    page.click("button.chip[data-v='Printed']"); page.wait_for_timeout(300)
    pattern = page.evaluate("RP.state.sel.Pattern")
    page.click("text=Load the example"); page.wait_for_timeout(800)          # the example: yarn dyed, a check
    page.click("[data-step=colour]"); page.wait_for_timeout(300)
    page.click("button.chip[data-v='Printed']"); page.wait_for_timeout(300)
    from_check = page.evaluate("RP.state.sel.Pattern")
    check("Package D: a printed fabric's pattern starts as Print, not Solid; a yarn-dyed pattern (the example's Check) becomes Print when the route turns Printed",
          pattern == "Print" and from_check == "Print", f"{pattern!r} {from_check!r}")
    page.context.close()

    # Create cost checks (GP's decisions of 30 Nov 2026): weave merge suggestions and Create cost's limits, on their own page
    page = page_at()
    page.goto(f"{app.base}/#settings/checks"); page.wait_for_selector(".cc-pair")          # IA v3: the Create cost checks chip of Calculation settings
    pairs = page.locator(".cc-pair").count()
    rip = page.locator(".cc-pair[data-pair='Ribstop|Ripstop']")
    words = rip.inner_text()
    # the new look (13 Dec 2026): the name kept is Web Awesome's drop-down, picked as a person picks it; Merge its button
    rip.get_by_role("combobox", name="Name that stays: Ribstop or Ripstop").click(); rip.get_by_role("option", name="Ripstop", exact=True).click(); rip.get_by_role("button", name="Merge").click()
    page.wait_for_function("() => { const p = document.querySelector(\".cc-pair[data-pair='Ribstop|Ripstop']\"); return !!p && !p.querySelector('select, wa-select') && !!document.querySelector('.cc-limits'); }")
    limits = page.locator(".cc-limits :is(tbody tr, .ag-row)").count()
    decided = page.evaluate("(() => { const d = [...document.querySelectorAll('.pg details')].find(x => /^Decided/.test(x.querySelector('summary').textContent)); return !!d && d.open && /\\(not signed in\\), /.test(d.textContent) && !!d.querySelector('button, wa-button'); })()")
    row = page.locator(".cc-limits tr[data-field='EPI']")
    row.locator("input").nth(0).fill("30"); row.locator("input").nth(1).fill("350"); row.get_by_role("button", name="Save").click()
    page.wait_for_function("() => /Undo/.test((document.querySelector(\".cc-limits tr[data-field='EPI']\") || {}).textContent || '')")
    lit_cc = page.evaluate("[...document.querySelectorAll('.rail .item.active')].map(b => b.dataset.id).join()")
    crumb_cc = re.sub(r"\s+", " ", page.evaluate("document.querySelector('.main .crumb').textContent")).strip()
    tabs_cc = page.evaluate("[...document.querySelectorAll('.framehead .tab')].map(t => t.textContent)")
    on_cc = page.evaluate("(document.querySelector('.framehead .tab.on') || {}).textContent || ''")
    page.goto(f"{app.base}/#dashboard?new=cost"); page.wait_for_selector(".cost-split")
    page.click("text=Load the example"); page.wait_for_selector(".cost-out .hero")
    page.click("[data-step=weave]"); page.wait_for_timeout(300)
    weaves2 = page.evaluate("[...document.querySelectorAll('#f-weave option')].map(o => o.textContent)")
    page.click("[data-step=cons]"); page.wait_for_timeout(300)
    page.fill("#f-epi", "360"); page.keyboard.press("Tab"); page.wait_for_timeout(300)
    said = page.evaluate("[...document.querySelectorAll('.ferr')].filter(e => !e.hidden).map(e => e.textContent)")
    page.fill("#f-epi", "132"); page.keyboard.press("Tab"); page.wait_for_timeout(300)
    rec = app.api("/api/cost-checks")
    in_force = [p_["decision"]["name"] for p_ in rec["pairs"] if p_["decision"]] + [l_["changed"]["name"] for l_ in rec["limits"] if l_["changed"]]
    for n_ in in_force:
        app.api("/api/cost-checks/undo", {"name": n_})
    back = app.api("/api/meta")
    check("Package D: Create cost checks (from Calculation settings; Rates and settings lit, not a tab of its own) suggest each weave pair with what the two cost; a pair "
          "merged there is offered once in Create cost; a limit changed there is what Create cost says (EPI 30 to 350); both recorded with who and "
          "when, and undone (the defaults back)",
          pairs >= 15 and decided and "Cost the same" in words and "Ribstop" not in weaves2 and "Ripstop" in weaves2 and limits >= 9 and len(rec["limits"]) == len(back["cost_limits"]) and said == ["Ends per inch (EPI) is from 30 to 350"]
          and lit_cc == "rates" and crumb_cc == "› Rates and settings › Calculation settings" and "Create cost checks" not in tabs_cc and on_cc in ("", "Calculation settings")
          and len(in_force) == 2 and len(rec["log"]) >= 2 and not back["weave_merged"] and back["cost_limits"]["EPI"] == [20, 400] and not page.errors,
          f"{pairs} {words[:80]!r} {[w for w in weaves2 if 'stop' in w]} {limits} {said} {lit_cc} {crumb_cc!r} {page.errors[:3]}")
    page.context.close()

    # Purchase lines: Bulk first (GP, 17 Dec 2026: the Default view is the bulk orders), all lines one click away
    page = page_at()
    page.goto(f"{app.base}/#purchase-lines"); page.wait_for_selector(".plshown")
    page.wait_for_function("() => /\\d/.test((document.querySelector('.main .rpt .count') || {}).textContent || '')")      # part F3-C: Right cost's table's count ("Showing X of Y records") once its rows came
    # the compact page head (GP, 17 Dec 2026): the Bulk chip picked in the table's toolbar says what is shown
    first = [page.evaluate("() => [...document.querySelectorAll('.rctool .plshown .chip.on')].map(e => e.textContent.trim())"), page.inner_text(".main .rpt .count")]
    page.click(".plshown .chip[data-type=all]")
    page.wait_for_function("t => !!document.querySelector('.rctool .plshown .chip.on[data-type=all]') && /\\d/.test((document.querySelector('.main .rpt .count') || {}).textContent || '') && (document.querySelector('.main .rpt .count') || {}).textContent !== t", arg=first[1])
    after = [page.inner_text(".main .rpt .count"), page.url.split("#")[1]]
    total_ = lambda t: int(re.search(r"of ([\d,]+) records", t).group(1).replace(",", "")) if re.search(r"of ([\d,]+) records", t) else None
    every_ = app.api("/api/purchases/lines?limit=1")["facets"]["total"]          # every line stored (the filters' counts are over all of them)
    bulk_ = app.api("/api/purchases/lines?order_type=Bulk&limit=1")["total"]          # the bulk orders, as the server counts them
    a, b = total_(first[1]), total_(after[0])
    check("Package D: Purchase lines opens on the bulk orders (GP, 17 Dec 2026), its Bulk chip picked in the toolbar, and \"All lines\" shows every line",
          first[0] == ["Bulk"] and a is not None and a == bulk_ and a < every_ and b == every_ and after[1] == "purchase-lines/all" and not page.errors,
          f"{first} {after} bulk {bulk_} of {every_} {page.errors[:3]}")
    page.context.close()

    # one style of figures and dates
    page = page_at()
    seen, bad = {}, []
    for addr in ("dashboard", "freight", "yarn", "cotton", "rates", "groups", "purchase-lines", "purchase-files"):
        page.goto(f"{app.base}/#{addr}"); ready(page)
        page.evaluate("document.querySelectorAll('details').forEach(d => d.open = true)"); page.wait_for_timeout(300)
        t = page.evaluate("document.querySelector('.main').innerText")
        for line in t.splitlines():
            if (re.search(r"\b\d{4}-\d{2}-\d{2}\b", line) and "year-month-day" not in line) or re.search(r"(?<![\w/–-])-\d", line) or re.search(r"\b\d{3},\d{3}\b", line):
                bad.append(f"{addr}: {line[:90]}")
    lang = page.evaluate("document.documentElement.lang")
    check("Package D: one style of figures and dates (Indian grouping, a true minus \"−\", \"23 Nov 2026\", never an ISO date) on the Dashboard, Freight rates, "
          "Yarn prices, Cotton prices, Rate tables, Fab groups, Purchase lines and Purchase files; the page is en-IN",
          not bad and lang == "en-IN" and not page.errors, f"{lang} {bad[:6]} {page.errors[:3]}")

    # the cold review of f733785: wording left on four screens, dates, the tab strip, the account's entry, Pilot results
    texts = {}
    for addr in ("rates", "settings", "ratecard", "purchase-files", "freight"):
        # IA v3: #rates opens the Rate card; Dec 11 E5: its Weaving card shows the weaving rates, their Basis off the screen
        page.goto(f"{app.base}/#{'rates/Weaving_Types' if addr == 'rates' else addr}"); ready(page)
        # Purchase files' tiles keep their detail behind the ⓘ beside the label (the look of 13 Dec 2026): its words read whole
        texts[addr] = page.evaluate("document.querySelector('.main').innerText" if addr != "purchase-files" else "document.querySelector('.main').textContent")
    page.goto(f"{app.base}/#ratecard"); ready(page)
    wt = page.locator(".pg .chip", has_text="Weft (yarn dyed)")
    if wt.count():
        wt.first.click(); ready(page); texts["ratecard"] += page.evaluate("document.querySelector('.main').innerText")
    page.goto(f"{app.base}/#forecast"); ready(page)
    fc = ""
    for t in ("Data sources", "How well it predicted the past", "Settings"):
        loc = page.locator(".pg button", has_text=t)
        if loc.count():
            loc.first.click(); ready(page); fc += page.evaluate("document.querySelector('.pg').innerText")
    heads = page.evaluate("[...document.querySelectorAll('.pg th')].map(t => t.textContent)")
    page.goto(f"{app.base}/#pilot"); ready(page)
    crumb_pilot = re.sub(r"\s+", " ", page.evaluate("document.querySelector('.main .crumb').textContent")).strip()
    page.goto(f"{app.base}/#purchase-files"); page.wait_for_selector(".stile")
    counted = page.evaluate("[...document.querySelectorAll('.stile')].find(t => /Purchase lines that count/.test(t.textContent)).querySelector('.sb').textContent")
    page.goto(f"{app.base}/#purchase-lines"); page.wait_for_selector(".plshown")
    page.wait_for_function("() => /\\d/.test((document.querySelector('.main .rpt .count') || {}).textContent || '')")      # part F3-C: the table's count ("Showing X of Y records") once its rows came
    lines_count = (re.findall(r"of ([\d,]+) records", page.inner_text(".main .rpt .count")) or [page.inner_text(".main .rpt .count").split(" ")[0]])[0]
    page.goto(f"{app.base}/#users"); ready(page)
    av = page.evaluate("document.querySelector('#avatar').classList.contains('here')")
    page.goto(f"{app.base}/#rates"); page.wait_for_selector(".framehead .tab")
    tab_ratio = page.evaluate("""() => { const lum = c => { const m = c.match(/[\\d.]+/g).map(Number); const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }; return 0.2126 * f(m[0]) + 0.7152 * f(m[1]) + 0.0722 * f(m[2]); };
        // behind the words: the first box up with a background that is not see-through (dec11 C10: the tabs are underlined, on the page)
        const t = document.querySelector('.framehead .tab:not(.on)'); let e = t.parentElement; while (e && /rgba\(0, 0, 0, 0\)|transparent/.test(getComputedStyle(e).backgroundColor)) e = e.parentElement;
        const a = lum(getComputedStyle(t).color), b = lum(e ? getComputedStyle(e).backgroundColor : 'rgb(255, 255, 255)'); return (Math.max(a, b) + .05) / (Math.min(a, b) + .05); }""")
    strip = page.evaluate("(() => { const s = document.querySelector('.framehead .tabs'); return [...s.querySelectorAll('.tab')].every(t => t.getBoundingClientRect().right <= s.getBoundingClientRect().right + 1) })()")
    page.goto(f"{app.base}/#cotton-in"); page.wait_for_selector("#cot-date", state="attached")          # IA v3 D5: the form is Cotton prices > Bring in prices
    date_txt = page.evaluate("document.querySelector('#cot-date .datebox-t').value")
    bad_words = {k: [l[:90] for l in v.splitlines() if re.search(r"V1|Pilot calibration|Pilot-checked|Blend yarn placeholders added|inputs/|came with the code|Held-back|calibration draft|What the pilot", l)] for k, v in texts.items()}
    bad_fc = [l[:90] for l in fc.splitlines() if re.search(r"\bGP\b|Inteli|\d{4}-\d{2}-\d{2}|MAPE|baseline", l)]
    check("Package D, the review of f733785: no process words left on Rate tables (the Weaving card, its Basis off the screen since Dec 11 E5), Calculation settings (no \"V1\", the app's switch "
          "row only under Details), the Mill rate card, Purchase files (letters of intent; the bundled file not offered once the history holds one), Freight rates, "
          "Pilot results' old address opening the Dashboard (part F1) and the Yarn forecast's tabs (no initials, file names or ISO dates; MAPE in a tooltip only); Purchase lines "
          "and Purchase files count the same lines; Users and roles lights the account; inactive tabs at 4.5:1 and the Prices strip inside the page; "
          "a date typed dd/mm/yyyy",
          not any(bad_words.values()) and not bad_fc and "paise a pick" in texts["rates"] and "Set from past purchases" not in texts["rates"] and "letters of intent" in texts["purchase-files"]
          and crumb_pilot == "› Home" and counted == lines_count and av and tab_ratio >= 4.5 and strip
          and bool(re.fullmatch(r"\d{2}/\d{2}/\d{4}", date_txt or "")) and not page.errors,
          f"{ {k: v for k, v in bad_words.items() if v} } {bad_fc[:4]} {crumb_pilot!r} {counted} {lines_count} av {av} tab {tab_ratio:.2f} strip {strip} {date_txt!r} {heads[:6]}")

    # every page's words, its tables' tabs and folds opened, and every title (what shows on a hover): no process words, no
    # raw rate-master words, no file paths, no ISO dates, the overlapping slab, and "ZLOI" only with its plain words
    JARGON = re.compile(r"\bGP\b|V1 workbook|\bV1\b|Pilot calibration|Pilot-checked|plm_extract|RIGHTPRICE_|AZURE_DEPLOY|docs/|data/|inputs/|\.py\b|Inteliigence|"
                        r"1,000 to 3,000 m|usual range|pilot's figures|since the pilot|from the pilot's|ZLOI lines left out|pilot slab|pilot costing|model has been trained|\bPO\b|Backtest|Train now|Endpoint|should-cost workbook|own check|Held-back|purchase-order pilot|"
                        r"(?<![\w/.,:#-])\d{4,}(?= (?:lines|fabrics|codes|purchases|orders|rows|groups|mills)\b)|not used: the quantity band|\bMAPE\b|Remove this row to add|https?://\S+\.(?:xlsx|xls|pdf)")
    TEXT = """() => { document.querySelectorAll('.main details').forEach(d => d.open = true);
        const hid = [...document.querySelectorAll('.main code, .main select, .main textarea')].filter(e => e.style.display !== 'none');
        hid.forEach(e => { e.dataset.was = e.style.display; e.style.display = 'none'; });
        const t = document.querySelector('.main').innerText;
        hid.forEach(e => { e.style.display = e.dataset.was; });
        return t + '\\n' + [...document.querySelectorAll('.main [title], #flyout [title]')].map(e => 'title: ' + e.title).join('\\n'); }"""
    found = {}
    def scan(addr, extra=""):
        t = page.evaluate(TEXT) + extra
        for line in t.splitlines():
            iso = re.search(r"\b\d{4}-\d{2}-\d{2}\b", line)
            hit = JARGON.search(line) or (iso if iso and "year-month-day" not in line else None)
            zl = "ZLOI" in line and line.strip() != "ZLOI" and not line.startswith("ZLOI\t") and not re.search(r"(?:etters?|etter) of intent \(ZLOI", line) and "(ZLOI" not in line
            if hit or zl:
                at = hit.start() if hit else line.index("ZLOI")
                found.setdefault(addr, []).append(line.strip()[max(0, at - 40):at + 60])
    for addr in ("dashboard", "freight", "yarn", "cotton", "fx", "intake", "rates", "ratecard", "costsheets", "settings", "forecast", "budget",
                 "groups", "group/" + app.rich_group, "purchase-files", "purchase-lines", "fab-library", "users", "cost-checks", "rightcost"):
        page.goto(f"{app.base}/#{addr}"); ready(page)
        chips = page.locator(".pg .chips .chip, .pg .yf-tabs button, .pg [role=tablist] button")
        if chips.count() and addr in ("rates", "ratecard", "settings", "forecast"):
            for i in range(chips.count()):
                try:
                    chips.nth(i).click(); ready(page); scan(addr)
                except Exception:
                    pass
        else:
            scan(addr)
    # Right cost's Suppliers tab, a supplier's page and a purchase order's page (each of its tabs)
    page.goto(f"{app.base}/#suppliers"); page.wait_for_selector(".suptab td[data-col=name] .code, .rpt[data-table=suppliers] .card, .rpt[data-table=suppliers] .crow, .main .empty"); ready(page); scan("suppliers")      # Purchases > Supplier (part F1)
    rows_ = app.api("/api/costs?source=*")["rows"]
    po_ = next((r for r in rows_ if r["source"] == "Purchase orders" and r.get("price") is not None and r.get("mill")), None)
    if po_:
        page.goto(f"{app.base}/#supplier/{po_['mill']}"); page.wait_for_selector(".dhead h1"); ready(page); scan("supplier/" + po_["mill"])
        page.goto(f"{app.base}/#item/" + urllib.parse.quote(f"Purchase orders|{po_['code']}")); page.wait_for_selector(".main .tab")
        for t_ in ("Item", "Costing", "Negotiation", "Log"):
            page.locator(".main .tab", has_text=t_).first.click(); ready(page); scan("item " + t_)
    # package E's phone screens too: the bottom bar, the Account sheet, the Sort and filter sheet, its empty states
    conf_ = dict(p.devices["iPhone 13"]); conf_.pop("default_browser_type", None)
    ph = track_requests(browser.new_context(**conf_).new_page()); ph.errors = []
    ph.on("console", lambda m: ph.errors.append(m.text) if m.type == "error" and not any(x in (m.text + str(m.location)) for x in IGNORE) else None)
    PHONE_TEXT = TEXT.replace("document.querySelector('.main').innerText", "document.body.innerText").replace(".main [title], #flyout [title]", "[title]")
    for addr, opener in (("dashboard", None), ("rightcost", ".rctool .sfbtn"), ("purchase-lines", None), ("rightcost", "#avatar"),
                         ("yarn", '.rail .item[data-id="rates"]'), ("groups", None)):
        ph.goto(f"{app.base}/#{addr}"); ready(ph)
        if opener and ph.locator(opener).count():
            ph.tap(opener); ph.wait_for_timeout(800)
        t = ph.evaluate(PHONE_TEXT.replace("document.querySelectorAll('.main details')", "document.querySelectorAll('details')").replace("document.querySelectorAll('.main code, .main select, .main textarea')", "document.querySelectorAll('code, select, textarea')"))
        for line in t.splitlines():
            iso = re.search(r"\b\d{4}-\d{2}-\d{2}\b", line)
            hit = JARGON.search(line) or (iso if iso and "year-month-day" not in line else None)
            zl = "ZLOI" in line and line.strip() != "ZLOI" and not line.startswith("ZLOI\t") and not re.search(r"(?:etters?|etter) of intent \(ZLOI", line) and "(ZLOI" not in line
            if hit or zl:
                at = hit.start() if hit else line.index("ZLOI")
                found.setdefault("phone " + addr + (" " + opener if opener else ""), []).append(line.strip()[max(0, at - 40):at + 60])
    ph.goto(f"{app.base}/#cost-checks"); ready(ph)
    pick_cc = ph.evaluate("[(document.querySelector('.main .title') || {}).textContent, [...document.querySelectorAll('#rail .item.active')].map(b => b.dataset.id).join()]")
    check("IA v3: on a phone Create cost checks opens under Calculation settings (its heading), Rates lit on the bar", pick_cc == ["Calculation settings", "rates"], repr(pick_cc))
    check("Package D: no jargon on any page (its tables, folds and hover titles included; and package E's phone sheets and bar): no initials, no \"V1\" or pilot words for a rate's basis, no file "
          "paths or settings' names outside an admin's code box, no ISO dates, no raw file links, the slabs not overlapping, and \"ZLOI\" only beside "
          "\"letters of intent\"", not found and not page.errors and not ph.errors, str({k: v[:4] for k, v in found.items()})[:900])
    ph.context.close()

    # the Dashboard: one plain line a panel, the method folded; labels at 4.5:1; panel 1's headers stay in view
    page.goto(f"{app.base}/#dashboard"); page.wait_for_selector(".pg .stack-seg")
    # GP, 17 Dec 2026 (no explanation text on a page): each panel's plain line and method behind the ⓘ beside its heading, no
    # "How this is worked out" fold; panel 4's questions all folded
    folds = page.evaluate("[...document.querySelectorAll('.pg .howfold')].length")
    heads = page.evaluate("[...document.querySelectorAll('.pg .card-head .kit-head')].filter(k => k.querySelector('.pginfo-btn')).map(k => (k.querySelector('h2, h3') || {}).textContent || '')")
    asks = page.evaluate("[...document.querySelectorAll('.pg details.ask')].map(d => d.open)")
    lead = page.evaluate("(document.querySelector('.pg .db-lead') || {}).textContent || ''")          # GP, 17 Dec 2026: no line under the title; all behind the ⓘ
    ratios = page.evaluate("""() => { const lum = c => { const m = c.match(/[\\d.]+/g).map(Number); const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }; return 0.2126 * f(m[0]) + 0.7152 * f(m[1]) + 0.0722 * f(m[2]); };
        return [...document.querySelectorAll('.pg .stack-seg span')].map(e => { const a = lum(getComputedStyle(e).color), b = lum(getComputedStyle(e.parentElement).backgroundColor); return (Math.max(a, b) + .05) / (Math.min(a, b) + .05); }); }""")
    page.evaluate("document.querySelector('.pgbox').scrollTop = document.querySelector('.pg table.sticky').getBoundingClientRect().top - document.querySelector('.pgbox').getBoundingClientRect().top + 60"); page.wait_for_timeout(300)      # (part F1: the made-up data's table is short)
    stuck = page.evaluate("(() => { const th = document.querySelector('.pg table.sticky :is(thead th, .ag-header-cell)'), box = document.querySelector('.pgbox'); return Math.abs(th.getBoundingClientRect().top - box.getBoundingClientRect().top) < 3; })()")
    page.click(".framehead .pginfo-btn"); page.wait_for_timeout(200)
    info = page.evaluate("(document.querySelector('.framehead .pginfo-pop:not([hidden])') || {}).textContent || ''")
    page.keyboard.press("Escape")
    # (after the scroll: an ⓘ opened moves the page)
    page.evaluate("[...document.querySelectorAll('.pg .card-head .kit-head')].find(k => (k.querySelector('h2') || {}).textContent === 'If yarn prices move').querySelector('.pginfo-btn').click()"); page.wait_for_timeout(300)
    wi = page.evaluate("(document.querySelector('.pg .card-head .pginfo-pop:not([hidden])') || {}).textContent || ''")
    page.keyboard.press("Escape"); page.wait_for_timeout(200)
    check("Package D: the Dashboard opens with no line under the title (GP, 17 Dec 2026: the lead and the method behind the ⓘ), each panel's line and "
          "method behind the ⓘ beside its heading (GP, 17 Dec 2026: no fold of its own), panel 4's questions all folded; panel 2's labels at 4.5:1 or more; "
          "panel 1's headers stay in view as the page scrolls",
          lead == "" and "What you pay against what it should cost" in info and "where the money goes" in info and "Panels 1, 2 and 4" in info
          and folds == 0 and len(heads) >= 4 and any(t.startswith("1. ") for t in heads) and "4. Ask before you negotiate" in heads
          and "A yarn price move does not reach the fabric in full" in wi and "reference shirting" in wi
          and asks and not any(asks) and ratios and min(ratios) >= 4.5 and stuck and not page.errors,
          f"{lead!r} {info[:80]!r} folds {folds} heads {heads} asks {asks} what-if {wi[:80]!r} ratios {[round(r, 2) for r in ratios][:8]} stuck {stuck} {page.errors[:3]}")
    # Budget asked for with nothing chosen: said on the page, nothing refused in the console
    page.goto(f"{app.base}/#budget"); page.wait_for_selector("#bg-codes")
    page.click(".pg wa-button:has-text('Work out')")
    page.wait_for_timeout(800)
    said = page.evaluate("(document.querySelector('.pg [role=alert]') || {}).textContent || ''")
    check("Package D: Budget asked for with no fabric chosen says so on the page, with no refusal in the console", "Choose the fabrics first" in said and not page.errors, f"{said!r} {page.errors[:3]}")
    page.context.close()

    # phones: the lead in full and the method behind the ⓘ beside the title (look v2, 10 Dec 2026; was "About this page")
    page = page_at(device="iPhone SE")
    page.goto(f"{app.base}/#dashboard"); page.wait_for_selector(".pg .stack-seg")
    hid = page.evaluate("!document.querySelector('.pg .leadbox') && !document.querySelector('.pg .about-btn') && !!document.querySelector('.framehead .pginfo-btn')")
    page.tap(".framehead .pginfo-btn"); page.wait_for_timeout(300)
    opened = page.evaluate("(document.querySelector('.framehead .pginfo-pop:not([hidden])') || {}).textContent || ''")
    wide = page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    check("Package D: on a phone the Dashboard's lead and method are behind the ⓘ beside the title, nothing sideways", hid and "Panels 1, 2 and 4" in opened and wide and not page.errors, f"{hid} {opened[:80]!r} {wide} {page.errors[:3]}")


def look14_de(browser, p, app, check):
    """Look review packages D and E (GP, 13 Dec 2026). D1: on a phone every text box and drop-down shows its words at 16 px (iOS
    then never zooms in on a tap), plain boxes and Web Awesome's alike; a computer keeps its own sizes. D2: on a phone the
    page's buttons, tabs and boxes are 44 px to tap, nothing sideways. D3: the avatar shows the signed-in person's own initials
    (their name on Users and roles, else their e-mail's part before @), "RP" only for nobody. E: a fabric's page on a phone
    shows the quote, should-cost and the gap under the verdict on its first screen, as its Item tab writes them, and folds the
    head's actions into one Actions menu; a computer keeps its icon buttons and shows no strip."""
    def open_(device, addr, who=None, rows=None):
        conf = dict(p.devices[device]) if device else {"viewport": DESK, "device_scale_factor": 1}
        conf.pop("default_browser_type", None)
        ctx = browser.new_context(**conf, service_workers="block", extra_http_headers={"X-MS-CLIENT-PRINCIPAL-NAME": who} if who else None)
        page = ctx.new_page(); page.errors = []
        if rows:            # Right cost's rows as the server sends them, changed by rows(list) in the browser only (no data changed)
            def answer(route):
                res = route.fetch(); d = res.json()
                if isinstance(d, dict) and isinstance(d.get("rows"), list):
                    rows(d["rows"])
                route.fulfill(response=res, json=d)
            page.route("**/api/costs", answer)
        page.on("console", lambda m: page.errors.append(m.text) if m.type == "error" and not any(x in (m.text + str(m.location)) for x in IGNORE) else None)
        page.on("pageerror", lambda e: page.errors.append(str(e)))
        page.set_default_timeout(60000)
        page.goto(f"{app.base}/?at={time.time()}#{addr}")
        page.wait_for_function("() => typeof RPA !== 'undefined' && !!RPA.me && document.documentElement.classList.contains('wa-ready')")
        ready(page); page.wait_for_timeout(400)
        return page
    BOXES = """() => { const seen = e => e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden';
        const plain = [...document.querySelectorAll('.main input:not([type=checkbox]):not([type=radio]):not([type=range]):not([type=file]):not([type=hidden]), .main select, .main textarea')].filter(seen)
          .map(e => parseFloat(getComputedStyle(e).fontSize));
        const wa = [...document.querySelectorAll('.main wa-input, .main wa-select, .main wa-textarea')].filter(seen)
          .map(e => { const i = e.shadowRoot && e.shadowRoot.querySelector('[part~=input], [part~=display-input], [part~=textarea]'); return i ? parseFloat(getComputedStyle(i).fontSize) : 0; });
        return { plain, wa, sideways: document.documentElement.scrollWidth - innerWidth }; }"""
    TAPS = """() => [...document.querySelectorAll('.main .pg button:not(.code):not(.linkish):not(.chiplink), .main .pg wa-button, .main .tabs .tab, .main .dicons .ib')]
        .filter(e => e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden')
        .map(e => { const r = e.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height), (e.getAttribute('aria-label') || e.textContent).trim().slice(0, 30)]; })
        .filter(([w, h]) => w < 44 || h < 44)"""
    # D1 and D2: Calculation settings (plain drop-downs and number boxes), Bring in exchange rates (Web Awesome's boxes)
    font, small = {}, {}
    for addr in ("settings", "fx-in", "rightcost"):
        page = open_("iPhone 13", addr)
        if addr == "fx-in":         # GP, 17 Dec 2026: the boxes are folded behind Upload a file (old months)
            page.click("[data-fx='upload']")
            page.wait_for_timeout(300)
        font[addr] = page.evaluate(BOXES)
        small[addr] = page.evaluate(TAPS)
        page.context.close()
    desk = open_(None, "settings")
    desk_font = desk.evaluate(BOXES)
    desk.context.close()
    phone_ok = all(f["plain"] + f["wa"] and min(f["plain"] + f["wa"]) >= 16 and f["sideways"] <= 1 for f in font.values())
    check("Look review D1: on an iPhone 13 every text box and drop-down of Calculation settings, Bring in exchange rates and Right cost shows 16 px words "
          "(iOS does not zoom on a tap), nothing sideways; on a computer Calculation settings keeps its smaller boxes",
          phone_ok and desk_font["plain"] and max(desk_font["plain"]) < 16, f"phone {font} computer {desk_font}")
    check("Look review D2: on an iPhone 13 the buttons, tabs and icon buttons of Calculation settings, Bring in exchange rates and Right cost are 44 px or more both ways",
          not any(small.values()), str(small)[:600])
    # E: a fabric of the fabric list (a mill's quote), on a phone and on a computer
    row = next((r for r in app.costs() if r["source"] == "Fabric list" and r.get("price") and r.get("should") is not None and r.get("gap") is not None), None)
    if not row:
        check("Look review E: a fabric-list row with a quote and a should-cost to open", False, "none in the data")
        return
    addr = "item/" + urllib.parse.quote(f"Fabric list|{row['id']}", safe="")
    page = open_("iPhone 13", addr)
    first = page.evaluate("""() => { const d = document.querySelector('.dhead .dmoney'); if (!d || !d.getClientRects().length) return null;
        const r = d.getBoundingClientRect(), v = document.querySelector('.dhead .dtrust').getBoundingClientRect();
        const item = Object.fromEntries([...document.querySelectorAll('.form2 .f')].map(f => [...f.children].map(c => c.textContent.trim())));
        const strip = [...d.querySelectorAll('dt')].map(t => [t.textContent, t.nextElementSibling.textContent]);
        return { strip, same: strip.every(([k, v]) => item[k] === v), inView: r.bottom <= innerHeight && r.top >= v.bottom - 1,
          acts: [...document.querySelectorAll('.dhead .dicons .ib')].filter(b => b.getClientRects().length).map(b => b.getAttribute('aria-label')) }; }""")
    page.tap(".dhead .fp-acts"); page.wait_for_selector(".bsheet .msheet [role=menuitem]"); page.wait_for_timeout(400)
    items = page.evaluate("[...document.querySelectorAll('.bsheet .msheet [role=menuitem]')].map(b => [b.textContent.trim(), Math.round(b.getBoundingClientRect().height)])")
    page.locator(".bsheet .msheet [role=menuitem]", has_text="Remarks").tap(); page.wait_for_timeout(700)
    remarks = page.evaluate("(document.activeElement || {}).id === 'f-remarks' || !!(document.activeElement && document.activeElement.closest('#f-remarks'))")
    errs = page.errors[:3]
    page.context.close()
    labels = [k for k, _ in (first or {}).get("strip", [])]
    check("Look review E: a fabric's page on an iPhone 13 shows the mill's quote, should-cost and the gap under the verdict on its first screen, the same words "
          "and figures as its Item tab; its actions are one Actions menu (Show in the list, Print this page, Remarks, Open in New cost, Check the inputs; 44 px rows) and Remarks works",
          bool(first) and labels == ["Mill's quote Rs/m", "Should-cost Rs/m", "Against should-cost"] and first["same"] and first["inView"] and first["acts"] == ["Actions"]
          and [t for t, _ in items] == ["Show in the list", "Print this page", "Remarks", "Open in New cost", "Check the inputs"] and min(hh for _, hh in items) >= 44 and remarks and not errs,
          f"{first} {items} remarks {remarks} {errs}")
    # E, a fabric whose gap is against should-cost + freight: the strip shows that row too, as the Item tab, so its figures add
    # up. The freight is made up in the browser only (the made-up data sets no freight): Rs 3.50 a metre on this row
    def freighted(rows):
        for r in rows:
            if r.get("source") == "Fabric list" and r.get("id") == row["id"]:
                r.update(freight=3.5, should_delivered=round(r["should"] + 3.5, 2), basis_label="should-cost + freight",
                         gap=round(r["price"] - r["should"] - 3.5, 2), gap_pct=round(100 * (r["price"] - r["should"] - 3.5) / (r["should"] + 3.5), 1))
    page = open_("iPhone 13", addr, rows=freighted)
    fr = page.evaluate("""() => { const d = document.querySelector('.dhead .dmoney'); if (!d || !d.getClientRects().length) return null;
        const item = Object.fromEntries([...document.querySelectorAll('.form2 .f')].map(f => [...f.children].map(c => c.textContent.trim())));
        const strip = [...d.querySelectorAll('dt')].map(t => [t.textContent, t.nextElementSibling.textContent]);
        return { strip, same: strip.every(([k, v]) => item[k] === v) }; }""")
    errs = page.errors[:3]
    page.context.close()
    want = f"{row['should'] + 3.5:.2f}"
    check("Look review E: on an iPhone 13 a fabric whose gap is against should-cost + freight shows the quote, should-cost, should-cost + freight "
          "(with its freight) and the gap against should-cost + freight under the verdict, the same words and figures as its Item tab",
          bool(fr) and [k for k, _ in fr["strip"]] == ["Mill's quote Rs/m", "Should-cost Rs/m", "Should-cost + freight Rs/m", "Against should-cost + freight"]
          and fr["same"] and fr["strip"][2][1].replace(",", "").startswith(want) and "freight Rs 3.50" in fr["strip"][2][1] and not errs, f"{fr} {want} {errs}")
    page = open_(None, addr)
    desk_e = page.evaluate("""() => [!!(e => e && e.getClientRects().length)(document.querySelector('.dmoney')),
        [...document.querySelectorAll('.dhead .dicons .ib')].filter(b => b.getClientRects().length).map(b => b.getAttribute('aria-label'))]""")
    page.context.close()
    check("Look review E: on a computer a fabric's page shows no money strip in its head and keeps its five icon buttons, Check the inputs the fifth (no Actions menu)",
          desk_e == [False, ["Show in the list", "Print this page", "Remarks", "Open in New cost", "Check the inputs"]], str(desk_e))
    # D3: the avatar's letters, on a computer and a phone
    got = {}
    for device in (None, "iPhone 13"):
        page = open_(device, "rightcost", who="bea.buyer@example.com")
        mail = page.inner_text("#avatar").strip()
        named = page.evaluate("() => { RPA.me = Object.assign({}, RPA.me, { name: 'Asha Rao' }); meInitials(); return document.querySelector('#avatar').textContent; }")
        page.context.close()
        page = open_(device, "rightcost")
        nobody = page.inner_text("#avatar").strip()
        page.context.close()
        got[device or "computer"] = [mail, named, nobody]
    check("Look review D3: the avatar shows the signed-in person's initials: from the e-mail's part before @ (bea.buyer gives BB), from their name on Users "
          "and roles when it has one (Asha Rao gives AR), RP with nobody signed in; on a computer and an iPhone 13",
          all(v == ["BB", "AR", "RP"] for v in got.values()), str(got))


def package_e(browser, p, app, check):
    """Package E (30 Nov 2026, GP's choice: the phone app follows his Mailhub app). On a phone: the side panel is a bar of tabs
    at the foot (Home, Right cost, New cost, Prices, Account; 56 px, a 12 px name under each icon, the current one marked,
    clear of the home bar, never over the page's end); its menus, Sort and filter and the ⋮ menus are one bottom sheet
    (handle, title, 44 px ×, 52 px rows, at most 90% high, the page held still, Back closing only the sheet); Right cost's
    rows compact (four or more on an iPhone 13) with a Compact / Detailed switch kept in the browser. Everywhere: page-shaped
    grey outlines while a page comes, one empty and error state, toasts of about 10 seconds that wait under a finger or the
    pointer with Undo, and colours System / Light / Dark. On a computer the side panel is as it was (measured)."""
    def ctx_page(device=None, viewport=None, scheme=None, init=""):
        conf = dict(p.devices[device]) if device else {"viewport": viewport, "device_scale_factor": 1}
        conf.pop("default_browser_type", None)
        if scheme: conf["color_scheme"] = scheme
        ctx = browser.new_context(**conf, service_workers="block")
        if init: ctx.add_init_script(init)
        page = ctx.new_page(); page.errors = []
        page.on("console", lambda m: page.errors.append(m.text) if m.type == "error" and not any(x in (m.text + str(m.location)) for x in IGNORE) and "Failed to load resource" not in m.text else None)
        page.on("pageerror", lambda e: page.errors.append(str(e)))
        page.set_default_timeout(60000)
        return track_requests(page)
    BAR = """async () => { await document.fonts.ready; const r = document.querySelector('#rail').getBoundingClientRect(), tabs = [...document.querySelectorAll('#rail .item')].filter(t => t.offsetParent).sort((a, b) => a.getBoundingClientRect().left - b.getBoundingClientRect().left);
      return { rail: [Math.round(r.left), Math.round(r.right), Math.round(r.top), Math.round(r.bottom)], w: innerWidth, h: innerHeight,
        ids: tabs.map(t => t.dataset.id), tall: Math.min(...tabs.map(t => t.getBoundingClientRect().height)), wide: Math.min(...tabs.map(t => t.getBoundingClientRect().width)),
        font: Math.min(...tabs.map(t => parseFloat(getComputedStyle(t.querySelector('.lbl')).fontSize))),
        cut: tabs.filter(t => { const l = t.querySelector('.lbl'); return l.scrollWidth > l.clientWidth + 1; }).map(t => [t.dataset.id, t.querySelector('.lbl').scrollWidth, t.querySelector('.lbl').clientWidth, getComputedStyle(t.querySelector('.lbl')).fontFamily.slice(0, 20), document.fonts.check('600 12px Poppins')]),
        under: tabs.every(t => { const ic = t.querySelector('.ico').getBoundingClientRect(), l = t.querySelector('.lbl').getBoundingClientRect(); return ic.bottom <= l.top + 1; }),
        active: tabs.filter(t => t.classList.contains('active')).map(t => t.dataset.id),
        line: (a => a ? getComputedStyle(a, '::before').height : '')(document.querySelector('#rail .item.active')),
        margin: parseFloat(getComputedStyle(document.querySelector('.main')).marginLeft),
        sideways: document.documentElement.scrollWidth - innerWidth,
        fit: document.querySelector('meta[name=viewport]').content.includes('viewport-fit=cover'),
        // GP, 10 Dec 2026: the raised centre 44 px, about 8 px over the bar; the names 12/16 at 500; room for the iPhone's home bar
        // (the bar's own padding and height take env(safe-area-inset-bottom): read from the style sheet, as an emulated phone has no inset)
        circle: (c => [Math.round(c.width), Math.round(r.top - c.top)])(document.querySelector('#rail .item[data-id="costs"] .ico').getBoundingClientRect()),
        names: [...new Set(tabs.filter(t => !t.classList.contains('active')).map(t => getComputedStyle(t.querySelector('.lbl')).lineHeight + ' ' + getComputedStyle(t.querySelector('.lbl')).fontWeight))],
        safe: (() => { const all = []; const walk = rules => { for (const x of rules) { if (x.cssRules) walk(x.cssRules); if (x.selectorText) all.push(x); } };
          for (const sh of document.styleSheets) { try { walk(sh.cssRules); } catch (e) {} }
          return [all.some(x => x.selectorText.split(',').map(t => t.trim()).includes('.rail') && /safe-area-inset-bottom/.test(x.style.paddingBottom || x.style.padding || '')),
                  all.some(x => /safe-area-inset-bottom/.test(x.style.getPropertyValue('--tabbar')))]; })() } }"""
    # 1. the bottom bar on four phones; the page's end clear of it
    for dev in ("iPhone SE", "iPhone 13", "Pixel 7", "iPhone 13 landscape"):
        page = ctx_page(dev)
        page.goto(f"{app.base}/#rightcost"); page.wait_for_selector(".crows .crow")
        page.wait_for_timeout(500)
        page.wait_for_function("() => document.fonts.check('600 12px Poppins')", timeout=15000)
        b = page.evaluate(BAR)
        page.evaluate("scrollTo(0, document.documentElement.scrollHeight)"); page.wait_for_timeout(300)
        end = page.evaluate("(() => { const m = document.querySelector('.main'), kids = [...m.children].filter(e => e.getBoundingClientRect().height); const last = kids[kids.length - 1].getBoundingClientRect(); return [Math.round(last.bottom), Math.round(document.querySelector('#rail').getBoundingClientRect().top)]; })()")
        page.evaluate("location.hash = '#dashboard'"); page.wait_for_function(DRAWN, arg=".pgbox > .pg"); page.wait_for_timeout(800)
        page.evaluate("scrollTo(0, document.documentElement.scrollHeight)"); page.wait_for_timeout(300)
        end2 = page.evaluate("[Math.round(document.querySelector('.pgbox').getBoundingClientRect().bottom), Math.round(document.querySelector('#rail').getBoundingClientRect().top)]")
        home = page.evaluate("[...document.querySelectorAll('#rail .item.active')].map(t => t.dataset.id)")
        page.evaluate("location.hash = '#purchase-files'"); ready(page)
        purch_lit = page.evaluate("[...document.querySelectorAll('#rail .item.active')].filter(t => t.offsetParent).map(t => t.dataset.id)")
        av = page.evaluate("(() => { const a = document.querySelector('#avatar').getBoundingClientRect(); return [a.top < 80, a.right >= innerWidth - 24, Math.round(a.width) >= 44]; })()")
        page.evaluate("location.hash = '#rightcost'"); page.wait_for_selector(".crows .crow")
        # a toast sits 16 px or more above the bar (GP, 10 Dec 2026)
        page.evaluate("RP.shell.toast('Saved')"); page.wait_for_timeout(300)
        lifted = page.evaluate("(t => t ? Math.round(document.querySelector('#rail').getBoundingClientRect().top - t.getBoundingClientRect().bottom) : null)(document.querySelector('#toast:not([hidden]), .toast'))")
        page.tap(".main .fab")          # IA v3 (Q4): New cost stays on Right cost's page on a phone
        page.wait_for_timeout(800)
        popup = page.get_attribute(".scrim[data-popup]", "data-tab") if page.locator(".scrim[data-popup]").count() else None
        page.go_back(); page.wait_for_timeout(600)
        gone = page.locator(".scrim[data-popup]").count() == 0
        check(f"IA v3, the bottom bar on {dev}: Home, Prices, Right cost, Rates and Purchases across the foot (GP, 9 Dec 2026), each "
              f"56 px with its 12 px name (16 px line, 500) under its icon, never cut; Right cost raised in a 44 px circle about 8 px over the bar; the bar's "
              f"padding and height take the iPhone's home bar (safe area); a toast 16 px or more above the bar (GP, 10 Dec 2026); Right cost then Home marked, "
              f"a purchase page lighting Purchases; the account is the avatar at the "
              f"top right (44 px); the page takes the whole width and its end stays above the bar; New cost (on Right cost's page) opens the popup and Back closes it",
              b["ids"] == ["home", "market", "costs", "rates", "purchases"] and purch_lit == ["purchases"] and av == [True, True, True] and b["rail"][0] == 0 and b["rail"][1] == b["w"] and b["rail"][3] == b["h"]
              and b["tall"] >= 56 and b["wide"] >= 44 and b["font"] >= 12 and not b["cut"] and b["under"] and b["active"] == ["costs"] and b["line"] == "3px"
              and b["margin"] == 0 and b["sideways"] <= 0 and b["fit"] and end[0] <= end[1] and end2[0] <= end2[1] and home == ["home"] and popup == "cost" and gone
              and b["circle"][0] == 44 and 6 <= b["circle"][1] <= 10 and b["names"] == ["16px 500"] and b["safe"] == [True, True] and lifted is not None and lifted >= 16
              and not page.errors, f"{b} end {end} {end2} home {home} purchases {purch_lit} avatar {av} popup {popup} gone {gone} toast {lifted} {page.errors[:3]}")
        page.context.close()
    # an iPad Mini is not a phone: the side panel as on a computer, nothing sideways
    page = ctx_page("iPad Mini")
    page.goto(f"{app.base}/#dashboard"); page.wait_for_function(DRAWN, arg=".pgbox > .pg")
    ipad = page.evaluate("[getComputedStyle(document.querySelector('#rail')).flexDirection, !!document.querySelector('#avatar').offsetParent, [...document.querySelectorAll('#rail .item.ponly')].some(t => t.offsetParent), document.documentElement.scrollWidth - innerWidth]")
    # GP, 10 Dec 2026: a tablet's side panel items 44 px to tap, the panel still 48 px
    ipad_items = page.evaluate("[Math.round(document.querySelector('#rail').getBoundingClientRect().width), Math.min(...[...document.querySelectorAll('#rail .item')].filter(t => t.offsetParent).map(t => Math.round(t.getBoundingClientRect().height)))]")
    check("Package E: on an iPad Mini the side panel is the computer's (no bottom bar), nothing sideways; its items 44 px to tap, the panel 48 px (GP, 10 Dec 2026)",
          ipad == ["column", True, False, 0] and ipad_items == [48, 44] and not page.errors, f"{ipad} {ipad_items} {page.errors[:3]}")
    page.context.close()

    # 2. compact rows on an iPhone 13: four or more in view, a tap opens the fabric, the tick its own 44 px; the switch kept
    page = ctx_page("iPhone 13")
    page.goto(f"{app.base}/#rightcost"); page.wait_for_selector(".crows .crow .ccode"); page.wait_for_timeout(500)
    rows_ = page.evaluate(CROWS)
    seen = page.evaluate("(() => { const top = document.querySelector('#rail').getBoundingClientRect().top; return [...document.querySelectorAll('.crows .crow')].filter(r => { const b = r.getBoundingClientRect(); return b.top >= 0 && b.bottom <= top + 1; }).length; })()")
    ck = page.locator(".crows .crow .ck").first.bounding_box()
    small = page.evaluate("Math.min(...[...document.querySelectorAll('.crows .crow')].slice(0, 20).flatMap(r => [...r.querySelectorAll('*')]).filter(e => [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())).map(e => parseFloat(getComputedStyle(e).fontSize)))")
    page.locator(".crows .crow .ck").first.tap(); page.wait_for_timeout(400)
    ticked = [page.evaluate("state.selection.size"), page.url.split("#")[1]]
    page.locator(".crows .crow .ck").first.tap(); page.wait_for_timeout(300)
    code = page.inner_text(".crows .crow .ccode >> nth=1")
    page.locator(".crows .crow .c2").nth(1).tap(); page.wait_for_selector(".dhead h1")
    opened = page.url
    page.go_back(); page.wait_for_selector(".crows .crow")
    page.tap(".rctool button[aria-label='More']"); page.wait_for_selector(".bsheet .menu :is(button, wa-dropdown-item)")
    menu_rows = page.evaluate("[...document.querySelectorAll('.bsheet .menu :is(button, wa-dropdown-item)')].map(b => [b.textContent.replace('✓', '').trim(), Math.round(b.getBoundingClientRect().height)])")
    page.tap(".bsheet .menu :is(button, wa-dropdown-item):has-text('Detailed')"); page.wait_for_selector(".cards .card"); page.wait_for_timeout(300)
    kept = page.evaluate("localStorage.getItem('rc-density')")
    page.reload(); page.wait_for_selector(".cards .card, .crows .crow"); page.wait_for_timeout(500)
    after_reload = page.locator(".cards .card").count() > 0
    page.tap(".rctool button[aria-label='More']"); page.wait_for_selector(".bsheet .menu :is(button, wa-dropdown-item)")
    page.tap(".bsheet .menu :is(button, wa-dropdown-item):has-text('Compact')"); page.wait_for_selector(".crows .crow")
    back = page.evaluate("localStorage.getItem('rc-density')")
    page.tap(".rctool .sfbtn"); page.wait_for_selector(".bsheet"); page.wait_for_timeout(300)
    sf_view = page.locator(".bsheet .seg button:has-text('Cards'), .bsheet .seg button:has-text('Compact')").count()          # one control, in ⋮
    page.tap(".bsheet .bsx"); page.wait_for_timeout(700)
    check("Package E, compact rows on an iPhone 13 (IA v3 part G12, picture 08: one card per fabric): the code, name and should-cost; construction, mill and "
          "should-cost + freight; the quote, the gap and the verdict; the cost groups' bar (an unsure card adds \"Tool unsure: why\"), under 140 px, four or more in view above the bar (IA v3, Q4: New cost has its place on the tab row); the tick box 44 px and its own target; a tap on the row opens the fabric; ⋮ > Rows offers Compact, Detailed and Table (52 px rows), "
          "the one such control, kept in the browser",
          rows_["ok"] and all(70 <= h_ <= 140 for h_ in rows_["heights"]) and rows_["lines2"] and seen >= 4 and ck["width"] >= 44 and ck["height"] >= 44 and small >= 12
          and ticked == [1, "rightcost"] and "#item/" in opened and (code in opened.replace("%7C", "|") or "#item/Fabric%20list%7C" in opened) and [r[0] for r in menu_rows][-3:] == ["Compact", "Detailed", "Table"] and sf_view == 0
          and min(r[1] for r in menu_rows) >= 52 and kept == '"detailed"' and after_reload and back == '"compact"' and not page.errors,
          f"{rows_} in view {seen} tick {ck} text {small} ticked {ticked} opened {opened} {code} menu {menu_rows} sort sheet views {sf_view} kept {kept} {after_reload} {back} {page.errors[:3]}")

    # 3. the shared bottom sheet: Sort and filter on the same phone; Back closes only it; a tap above it closes it
    page.tap(".rctool .sfbtn"); page.wait_for_selector(".bsheet .bshead h2"); page.wait_for_timeout(400)
    sh = page.evaluate("""() => { const s = document.querySelector('.bsheet'), r = rpUI.box(s), x = s.querySelector('.bsx').getBoundingClientRect(), hd = s.querySelector('.bshandle').getBoundingClientRect(), body = s.querySelector('.bsbody');
        return { title: s.querySelector('.bshead h2').textContent, box: [Math.round(r.left), Math.round(r.right), Math.round(r.top), Math.round(r.bottom)], w: innerWidth, h: innerHeight,
          x: [Math.round(x.width), Math.round(x.height)], handle: [Math.round(hd.width), Math.round(hd.height)], scrolls: getComputedStyle(body).overflowY,
          held: getComputedStyle(document.documentElement).overflow === 'hidden', dim: rpUI.dim(s), modal: rpUI.modal(s),
          btns: Math.min(...[...s.querySelectorAll('.bsbody .btn, .bsbody select, .bsfoot .btn')].map(e => e.getBoundingClientRect().height)) } }""")
    page.go_back(); page.wait_for_timeout(600)
    by_back = [page.locator(".bsheet").count(), page.url.split("#")[1], page.evaluate("document.documentElement.classList.contains('sheet-open')")]
    page.tap(".rctool .sfbtn"); page.wait_for_selector(".bsheet"); page.wait_for_timeout(400)          # its slide in done
    top = page.evaluate("() => rpUI.box(document.querySelector('.bsheet')).top")          # the panel a person sees (rp_ui)
    page.touchscreen.tap(30, top - 6); page.wait_for_timeout(700)
    by_tap = [page.locator(".bsheet").count(), page.url.split("#")[1]]
    page.tap(".rctool .sfbtn"); page.wait_for_selector(".bsheet")
    page.tap(".bsheet .bsx"); page.wait_for_timeout(700)
    by_x = [page.locator(".bsheet").count(), page.url.split("#")[1]]
    page.go_back(); page.wait_for_timeout(800)
    left = page.url          # Back after × leaves Right cost (the sheet gave its step back)
    check("Package E, the shared bottom sheet (Sort and filter, iPhone 13): from the bottom edge across the screen, a handle, its title, a 44 px ×, at most 90% "
          "high with its own scroll, the page dimmed and held still, 44 px controls; Back closes only the sheet; a tap just above it and × close it",
          sh["title"] == "Sort and filter" and sh["box"][0] == 0 and sh["box"][1] == sh["w"] and sh["box"][3] == sh["h"] and sh["box"][3] - sh["box"][2] <= 0.9 * sh["h"] + 1
          and min(sh["x"]) >= 44 and sh["handle"] == [36, 4] and sh["scrolls"] == "auto" and sh["held"] and sh["dim"] not in ("", "rgba(0, 0, 0, 0)") and sh["modal"] == "true"
          and sh["btns"] >= 44 and by_back == [0, "rightcost", False] and by_tap == [0, "rightcost"] and by_x == [0, "rightcost"] and "#rightcost" not in left and not page.errors,
          f"{sh} back {by_back} tap {by_tap} × {by_x} then {left} {page.errors[:3]}")
    page.context.close()

    # 3b. after the cold review of 3cdd01e: Filters is the shared sheet (handle, Back closes only it and keeps the picks, a tap
    # above closes it); a failed costs request shows the error state with Try again and no count; 44 px targets; a fabric opens
    # at its top; the current tab says so; a sheet takes the focus and keeps it; no tooltip after a tap; the Account sheet's
    # title and "Colours"; New cost's popup leaves the bar in view with its tab marked
    page = ctx_page("iPhone 13")
    page.goto(f"{app.base}/#rightcost"); page.wait_for_selector(".crows .crow")
    opened_filters = lambda: (page.tap(".rctool .sfbtn"), page.wait_for_selector(".bsheet"), page.wait_for_timeout(400),
                              page.tap(".bsheet button:has-text('Filter the rows'), .bsheet button:has-text('Change the filters')"), page.wait_for_selector("#drawer:not([hidden]) .attr"), page.wait_for_timeout(400))
    opened_filters()
    fd = page.evaluate("""() => { const d = document.querySelector('#drawer'), r = d.getBoundingClientRect(); return { handle: !!d.querySelector('.bshandle'), role: d.getAttribute('role'), modal: d.getAttribute('aria-modal'),
        box: [Math.round(r.left), Math.round(r.right), Math.round(r.bottom)], w: innerWidth, h: innerHeight, rows: Math.min(...[...d.querySelectorAll('.attr > button')].map(b => b.getBoundingClientRect().height)),
        focus: d.contains(document.activeElement) } }""")
    page.tap("#drawer .attr > button:has-text('Supplier')"); page.wait_for_selector("#drawer .attr .vals label")
    picked = page.inner_text("#drawer .attr .vals label >> nth=0").rsplit(" (", 1)[0]
    page.tap("#drawer .attr .vals label >> nth=0"); page.wait_for_timeout(300)
    page.go_back(); page.wait_for_timeout(700)
    after_back = [page.is_visible("#drawer"), page.url.split("#")[1], page.locator(".crows .crow").count() > 0]
    opened_filters()
    if not page.locator("#drawer .attr .vals").count(): page.tap("#drawer .attr > button:has-text('Supplier')"); page.wait_for_timeout(300)
    still = page.evaluate("p => [...document.querySelectorAll('#drawer .attr .vals label')].some(l => l.textContent.startsWith(p) && l.querySelector('input').checked)", picked)
    top = page.locator("#drawer").bounding_box()["y"]
    page.touchscreen.tap(30, max(3, top / 2)); page.wait_for_timeout(700)
    by_tap = [page.is_visible("#drawer"), page.url.split("#")[1]]
    opened_filters()
    page.tap("#drawer .btn.fill:has-text('Apply')"); ready(page)
    applied = page.evaluate("JSON.stringify(state.filters.supplier || [])")
    check("Package E after review: on a phone Filters is the shared bottom sheet (a handle, a dialog, from the bottom edge, 44 px rows, the focus in it); Back closes only it, "
          "stays on Right cost and keeps a pick not yet applied; a tap above it closes it; Apply applies the pick",
          fd["handle"] and fd["role"] == "dialog" and fd["modal"] == "true" and fd["box"] == [0, fd["w"], fd["h"]] and fd["rows"] >= 44 and fd["focus"]
          and after_back == [False, "rightcost", True] and still and by_tap == [False, "rightcost"] and picked in applied and not page.errors,
          f"{fd} picked {picked!r} back {after_back} kept {still} tap {by_tap} applied {applied} {page.errors[:3]}")
    page.evaluate("state.filters = {}; render();")
    # 44 px targets, a fabric opened at its top, the current tab, no tooltip after a tap, a sheet's focus
    title = page.evaluate("Math.round(document.querySelector('.main.listpage .title').getBoundingClientRect().height)")
    cur = page.evaluate("[...document.querySelectorAll('#rail .item[aria-current=page]')].map(t => t.dataset.id)")
    page.tap(".rctool button[aria-label='More']"); page.wait_for_selector(".bsheet"); page.wait_for_timeout(400)
    tipped = page.is_visible("#tip")
    focus_in = page.evaluate("document.querySelector('.bsheet').contains(document.activeElement)")
    for _ in range(12): page.keyboard.press("Tab")
    trapped = page.evaluate("document.querySelector('.bsheet').contains(document.activeElement)")
    page.tap(".bsheet .bsx"); page.wait_for_timeout(700)
    page.evaluate("scrollTo(0, 1200)"); page.wait_for_timeout(300)
    page.locator(".crows .crow .c2").nth(8).tap(); page.wait_for_selector(".dhead h1"); page.wait_for_timeout(500)
    at_top = page.evaluate("scrollY")
    t = page.evaluate("""() => { const hgt = s => [...document.querySelectorAll(s)].filter(e => e.getClientRects().length).map(e => Math.round(e.getBoundingClientRect().height));
        return { tabs: hgt('.main .tabs .tab'), status: hgt('#f-status'), remarks: hgt('#f-remarks'), crumb: hgt('.main .crumb a, .main .crumb button') } }""")
    check("Package E after review: 44 px on Right cost's title, a fabric's tabs, its status and remarks and the crumb's links; a fabric opens at its top; "
          "the current tab is aria-current; a ⋮ sheet takes the focus and keeps it, and no tooltip stays after the tap",
          title >= 44 and min(t["tabs"]) >= 44 and min(t["status"]) >= 44 and min(t["remarks"]) >= 44 and t["crumb"] and min(t["crumb"]) >= 44 and at_top == 0
          and cur == ["costs"] and focus_in and trapped and not tipped and not page.errors,
          f"title {title} {t} top {at_top} current {cur} focus {focus_in} trapped {trapped} tip {tipped} {page.errors[:3]}")
    # the Account sheet; New cost's popup with the bar in view
    page.tap("#avatar"); page.wait_for_selector("#flyout .themeseg"); page.wait_for_timeout(400)
    acc = page.evaluate("[document.querySelector('#flyout .ttl').textContent, (e => e && e.offsetParent ? e.textContent : '')(document.querySelector('#flyout .themelbl')), document.querySelector('#flyout').getAttribute('role'), document.querySelector('#flyout').contains(document.activeElement)]")
    page.tap("#flyout .flyx"); page.wait_for_timeout(700)
    page.evaluate("location.hash = '#rightcost?new=cost'"); page.wait_for_selector(".popup .ptab"); page.wait_for_timeout(600)
    pop = page.evaluate("""() => { const p = document.querySelector('.popup').getBoundingClientRect(), r = document.querySelector('#rail').getBoundingClientRect();
        return [Math.round(p.bottom) <= Math.round(r.top) + 1, Math.round(r.bottom) === innerHeight, [...document.querySelectorAll('#rail .item.active')].filter(t => t.offsetParent).map(t => t.dataset.id)] }""")
    page.go_back(); page.wait_for_timeout(600)
    check("Package E after review: the Account sheet (from the avatar) is titled \"Account\" (a dialog with the focus in it) and its switch says \"Colours\"; New cost's popup leaves the bar in view",
          acc == ["Account", "Colours", "dialog", True] and pop[:2] == [True, True] and not page.errors, f"{acc} {pop} {page.errors[:3]}")
    page.context.close()
    # the costings cannot be loaded (500, nothing kept): the error state with Try again, no count, not grey rows for ever
    page = ctx_page("iPhone 13")
    page.route("**/api/costs", lambda r: r.fulfill(status=500, content_type="application/json", body=json.dumps({"detail": "the check's own failure"})))
    page.goto(f"{app.base}/#rightcost"); page.wait_for_selector(".main .estate.err", timeout=20000)
    failed = page.evaluate("[document.querySelector('.main .estate .etitle').textContent, [...document.querySelectorAll('.main .estate > .btn')].map(b => b.textContent), !!document.querySelector('.main .skelpage'), !!document.querySelector('.main .chips .count'), /0 of 0/.test(document.querySelector('.main').innerText)]")
    page.unroute("**/api/costs")
    page.tap(".main .estate > .btn"); page.wait_for_selector(".crows .crow", timeout=60000)
    check("Package E after review: when the costings cannot be loaded and none are kept, Right cost shows the error state with Try again (which works), no grey rows and no count",
          failed == ["The costings could not be loaded", ["Try again"], False, False, False] and not [e for e in page.errors if "500" not in e], f"{failed} {page.errors[:3]}")
    page.context.close()
    # an iPad (a touch screen at a computer's width): the table's headers 12 px
    page = ctx_page("iPad Mini")
    page.goto(f"{app.base}/#rightcost"); page.wait_for_selector(".grid :is(thead th, .ag-header-cell)")
    th = page.evaluate("Math.min(...[...document.querySelectorAll('.grid :is(thead th, .ag-header-cell)')].filter(e => e.textContent.trim()).map(e => parseFloat(getComputedStyle(e).fontSize)))")
    check("Package E after review: on an iPad Mini the table's headers are 12 px or more", th >= 12 and not page.errors, f"{th} {page.errors[:3]}")
    page.context.close()

    # 3c. the follow-up to the final review of 4abcd6c: the Filters sheet's controls and the list's chips 44 px; unapplied picks
    # counted in Sort and filter; the table's codes whole and its sort marks 12 px; a fabric's tabs say which is selected
    page = ctx_page("iPhone 13")
    page.goto(f"{app.base}/#rightcost"); page.wait_for_selector(".crows .crow:not(.skrow2)")          # the rows, not the grey ones while loading
    page.evaluate("state.filters = { route: [String(val(state.rows[0], 'route') ?? '')] }; state.search.active = { text: state.rows[0].code, mode: 'like' }; render();"); page.wait_for_timeout(500)
    chips = page.evaluate("""() => [...document.querySelectorAll('.chips .chip > button, .chips .chiplink')].map(b => { const r = b.getBoundingClientRect(); return [b.textContent.trim().slice(0, 20), Math.round(r.width), Math.round(r.height)]; })""")
    page.evaluate("state.filters = {}; state.search.active = null; state.search.text = ''; render();"); page.wait_for_timeout(400)
    page.tap(".rctool .sfbtn"); page.wait_for_selector(".bsheet"); page.wait_for_timeout(400)
    page.tap(".bsheet button:has-text('Filter the rows')"); page.wait_for_selector("#drawer:not([hidden]) .attr"); page.wait_for_timeout(400)
    page.tap("#drawer .attr > button:has-text('Supplier')"); page.wait_for_selector("#drawer .attr .vals label")
    sizes = page.evaluate("""() => { const hgt = s => [...document.querySelectorAll(s)].filter(e => e.getClientRects().length).map(e => [Math.round(e.getBoundingClientRect().width), Math.round(e.getBoundingClientRect().height)]);
        return { x: hgt('#drawer .hd .ib'), btns: hgt('#drawer .ft .btn'), search: hgt('#drawer .fs input'), mini: hgt('#drawer .attr .vals input[type=text]'), costed: hgt('#drawer .switch') } }""")
    page.tap("#drawer .attr .vals label >> nth=0"); page.wait_for_timeout(300)
    page.go_back(); page.wait_for_timeout(700)
    page.tap(".rctool .sfbtn"); page.wait_for_selector(".bsheet"); page.wait_for_timeout(400)
    said = page.inner_text(".bsheet .sfrow:has-text('Filters') .btn.line")
    page.tap(".bsheet .bsx"); page.wait_for_timeout(700)
    page.tap(".rctool button[aria-label='More']"); page.wait_for_selector(".bsheet .menu :is(button, wa-dropdown-item)")
    page.tap(".bsheet .menu :is(button, wa-dropdown-item):has-text('Table')"); page.wait_for_selector(".grid :is(tbody tr, .ag-row) td .code"); page.wait_for_timeout(500)
    table = page.evaluate("""() => [[...document.querySelectorAll('.grid :is(tbody, .ag-row) .pin .code')].slice(0, 40).filter(c => c.scrollWidth > c.clientWidth + 1).map(c => c.textContent),
        Math.min(...[...document.querySelectorAll('.grid :is(th, .ag-header-cell) .mark, .gridhead th .mark')].map(m => parseFloat(getComputedStyle(m).fontSize)).concat([99]))]""")
    page.tap(".grid :is(tbody tr, .ag-row) td .code >> nth=0"); page.wait_for_selector(".dhead h1")
    sel = page.evaluate("[document.querySelector('.tabs.dtabs').getAttribute('role'), [...document.querySelectorAll('.tabs.dtabs .tab')].map(t => [t.getAttribute('role'), t.getAttribute('aria-selected')])]")
    page.evaluate("localStorage.removeItem('rc-viewPhone')")
    check("Package E follow-up: on a phone the Filters sheet's ×, Clear, Apply, its search boxes and \"Costed only\" are 44 px; an applied filter's ✕ and \"Save this search\" 44 px; "
          "Sort and filter counts picks not applied; the table's codes whole, its sort marks 12 px; a fabric's tabs are tabs with the selected one marked",
          chips and all(w >= 44 and hh >= 44 for _, w, hh in chips) and any(c[0] == "Save this search" for c in chips)
          and all(d >= 44 for d in [hh for l in sizes.values() for _, hh in l] + [w for w, _ in sizes["x"]]) and all(v for k_, v in sizes.items() if k_ != "mini")     # (a short supplier list has no search of its own)
          and "(1 picked, not applied)" in said and not table[0] and table[1] >= 12
          and sel[0] == "tablist" and [x[1] for x in sel[1]] == ["true", "false", "false", "false"] and all(x[0] == "tab" for x in sel[1]) and not page.errors,
          f"chips {chips} sizes {sizes} said {said!r} table {table} tabs {sel} {page.errors[:3]}")
    page.context.close()
    # the whole app unanswered (every /api 500): the shared error design with Try again, still asking by itself; the first
    # load of Home or of a fabric's link: grey outlines, not "Loading..."; offline, a page's error clears itself once back online
    page = ctx_page(None, {"width": 1280, "height": 800})
    page.route("**/api/**", lambda r: r.fulfill(status=500, content_type="application/json", body=json.dumps({"detail": "down"})))
    page.goto(f"{app.base}/#dashboard"); page.wait_for_selector(".main .ua-nopage .estate.err", timeout=20000)
    down = page.evaluate("[document.querySelector('.main .estate .etitle').textContent, [...document.querySelectorAll('.main .estate > .btn')].map(b => b.textContent)]")
    page.unroute("**/api/**")
    page.wait_for_function(DRAWN, arg=".pgbox > .pg", timeout=30000)          # asked again by itself
    recovered = page.locator(".main .estate.err").count() == 0
    page.context.close()
    # the whole app answered by Azure's sign-in from the first request (PR 45): "Your sign-in has ended" with Sign in, never the
    # database's words nor offline; the sign-in bar above the bottom bar
    page = ctx_page("iPhone 13")
    page.route("**/api/**", lambda r: r.fulfill(status=302, headers={"Location": "https://login.microsoftonline.invalid/authorize"}))
    page.goto(f"{app.base}/#dashboard"); until(page, "() => !!document.querySelector('.main .estate .etitle') && !document.querySelector('#offline').hidden")
    lapsed = page.evaluate("""() => [(document.querySelector('.main .estate .etitle') || {}).textContent || '', /database|offline/i.test(document.querySelector('.main').innerText),
        [...document.querySelectorAll('.main .estate > .btn')].map(b => b.textContent), (b => b && !b.hidden ? b.innerText : '')(document.querySelector('#offline')),
        document.querySelector('#offline').getBoundingClientRect().bottom <= document.querySelector('#rail').getBoundingClientRect().top + 1]""")
    page.context.close()
    check("Package E follow-up with PR 45: when Azure's sign-in answers every request from the first, the page says \"Your sign-in has ended\" with Sign in (not the database, not offline), "
          "and the sign-in bar sits above the bottom bar", lapsed[0] == "Your sign-in has ended" and not lapsed[1] and lapsed[2] == ["Sign in"] and "sign-in has ended" in lapsed[3] and lapsed[4], str(lapsed))
    # the requests a state waits on are held (never answered) until it has been read, and the tab is then closed: a handler that
    # sleeps and then lets the request go raced the read that followed (main 0d69aad, "browser 3/3": the boot screen was gone
    # by the time it was read, the scripts let through while the check's own thread was still on its way to read it)
    def hold(held):
        def keep(route):            # (a function of its own: Playwright cannot wrap a bound method such as list.append)
            held.append(route)
        return keep
    waits = {}
    for addr in ("dashboard", "item/" + urllib.parse.quote("Purchase orders|" + next(r["code"] for r in app.costs() if r["source"] == "Purchase orders"))):
        page = ctx_page("iPhone 13")
        held = []
        page.route("**/api/me", hold(held)); page.route(re.compile(r"/api/costs(\?|$)"), hold(held)); page.route("**/api/meta", hold(held))     # (a purchase's page asks /api/costs?key=, part F1)
        page.goto(f"{app.base}/#{addr}", wait_until="commit")
        try:            # looked at while /api/me is still on its way (held): the outline, once the scripts have drawn it
            page.wait_for_selector(".main .skelpage", state="attached", timeout=20000)
        except Exception:  # noqa: BLE001 - no outline: the check below says so
            pass
        waits[addr.split("/")[0]] = page.evaluate("[!!document.querySelector('.main .skelpage'), /Loading/.test(document.querySelector('.main').innerText)]")
        page.context.close()
    # before the scripts run: the boot screen's words are for a screen reader only (the line and the outline for the eye)
    page = ctx_page("iPhone 13")
    page.route("**/*.js*", hold([]))           # no script runs while the boot screen is read (held, never answered)
    page.goto(f"{app.base}/#dashboard", wait_until="commit"); page.wait_for_selector(".boot p", state="attached", timeout=10000)      # (".boot" alone: its words not parsed yet on a busy machine)
    waits["boot"] = page.evaluate("[!!document.querySelector('.boot i'), document.querySelector('.boot p').getBoundingClientRect().width > 1]")          # the words: not seen
    page.context.close()
    page = ctx_page(None, {"width": 1280, "height": 800})
    page.goto(f"{app.base}/#dashboard"); page.wait_for_function(DRAWN, arg=".pgbox > .pg")
    page.context.set_offline(True)
    page.evaluate("location.hash = '#yarn'"); page.wait_for_selector(".pgbox .estate.err", timeout=20000)
    page.context.set_offline(False); page.evaluate("dispatchEvent(new Event('online'))")
    # (Yarn prices by month, 14 Dec 2026: the page is one AG Grid table, its rows drawn as .ag-row, no <table> and no card)
    page.wait_for_function("() => !document.querySelector('.pgbox .estate.err') && !document.querySelector('.pgbox .skelpage') && !!document.querySelector('.pgbox .pg table, .pgbox .pg .card, .pgbox .pg .rpt .ag-row')", timeout=30000)
    cleared = True
    check("Package E follow-up: with every request of the app failing it shows the shared error design with Try again and recovers by itself; the first load of Home and of a fabric's link "
          "shows grey outlines, not \"Loading...\"; a page that failed offline draws itself once back online",
          down == ["The database is slow or unreachable", ["Try again"]] and recovered and all(v == [True, False] for v in waits.values()) and len(waits) == 3 and cleared,
          f"{down} recovered {recovered} waits {waits}")
    page.context.close()

    # 3d. the combined review of 1 Dec 2026: an unsure compact row says why (no tooltips on a phone) and its verdict is whole;
    # the Account sheet on a phone on its side reaches everything up and down, each heading with its links
    for dev in ("iPhone SE", "iPhone 13"):
        page = ctx_page(dev)
        page.goto(f"{app.base}/#rightcost"); page.wait_for_selector(".crows .crow")
        page.evaluate("state.filters = { trust: ['Tool unsure'] }; render();"); page.wait_for_timeout(500)          # the filter's value (the server's word)
        # Stage 4 (GP, 16 Dec 2026): the card says the server's reason with "Not sure" for "Tool unsure"
        why = page.evaluate("""() => { const want = {}; for (const r of state.rows) want[r.code] = r.trust ? r.trust.label.replace(/^Tool unsure/, 'Not sure') : '';
            return [...document.querySelectorAll('.crows .crow')].slice(0, 20).map(row => { const code = row.querySelector('.ccode').textContent, c4 = row.querySelector('.c4'), pt = row.querySelector('.c3 .pill .pt');
              return [code, c4 ? c4.textContent : '', want[code], !pt || pt.scrollWidth <= pt.clientWidth + 1, row.getBoundingClientRect().right <= innerWidth]; }) }""")
        page.evaluate("state.filters = { trust: ['Firm'] }; render();"); page.wait_for_timeout(500)
        firm4 = page.locator(".crows .crow .c4").count()
        check(f"Package E, combined review: on {dev} a compact row the tool is unsure of says why (\"Not sure: placeholder rates\", Stage 4's words), its verdict whole; a firm row has no such line",
              why and all(c4 == w and w.startswith("Not sure") and whole and inside for _, c4, w, whole, inside in why) and firm4 == 0 and not page.errors,
              f"{why[:4]} firm lines {firm4} {page.errors[:3]}")
        page.context.close()
    for vp in ({"width": 664, "height": 390}, {"width": 844, "height": 390}):
        conf = {"viewport": vp, "device_scale_factor": 2, "is_mobile": True, "has_touch": True}
        ctx = browser.new_context(**conf, service_workers="block"); page = ctx.new_page(); page.errors = []
        page.on("pageerror", lambda e: page.errors.append(str(e)))
        page.goto(f"{app.base}/#dashboard"); page.wait_for_function(DRAWN, arg=".pgbox > .pg", timeout=60000)
        page.tap("#avatar"); page.wait_for_timeout(500)
        acc = page.evaluate("""() => { const f = document.querySelector('#flyout'), l = [...f.querySelectorAll('.lnk')];
            const sideways = f.scrollWidth > f.clientWidth + 1, off = l.filter(x => x.getBoundingClientRect().right > innerWidth + 1 || x.getBoundingClientRect().left < 0).map(x => x.textContent);
            const parted = [...f.querySelectorAll('.g')].filter(g => { const n = g.nextElementSibling; return n && Math.abs(n.getBoundingClientRect().left - g.getBoundingClientRect().left) > 30; }).map(g => g.textContent);
            const out = l.find(x => x.hasAttribute('data-logout')); out.scrollIntoView({ block: 'nearest' });
            const q = out.getBoundingClientRect(), fr = f.getBoundingClientRect();
            return { sideways, off, parted, logout: q.left >= 0 && q.right <= innerWidth && q.top >= fr.top - 1 && q.bottom <= fr.bottom + 1 } }""")
        check(f"Package E, combined review: the Account sheet on a phone on its side ({vp['width']} x {vp['height']}) never runs off sideways, keeps each heading with its links, "
              "and Log out is reached by scrolling up and down",
              not acc["sideways"] and not acc["off"] and not acc["parted"] and acc["logout"] and not page.errors, f"{acc} {page.errors[:3]}")
        ctx.close()

    # 4. colours: System (the device's, following it), Light, Dark, in the account's menu; on a phone and a computer
    for dev, viewport in (("iPhone 13", None), (None, {"width": 1440, "height": 900})):
        page = ctx_page(dev, viewport, scheme="dark")
        page.goto(f"{app.base}/#dashboard"); page.wait_for_function(DRAWN, arg=".pgbox > .pg")
        first = page.evaluate("document.documentElement.dataset.theme")
        (page.tap if dev else page.click)("#avatar" if dev else "#avatar"); page.wait_for_selector("#flyout .themeseg")
        opts = page.evaluate("[...document.querySelectorAll('#flyout .themeseg button')].map(b => [b.textContent, b.getAttribute('aria-checked'), Math.round(b.getBoundingClientRect().height)])")
        page.click("#flyout .themeseg button:has-text('Light')"); page.wait_for_timeout(300)
        light = [page.evaluate("document.documentElement.dataset.theme"), page.evaluate("localStorage.getItem('rp-theme')"), page.evaluate("[...document.querySelectorAll('#flyout .themeseg button')].filter(b => b.getAttribute('aria-checked') === 'true').map(b => b.textContent)")]
        page.reload(); page.wait_for_function(DRAWN, arg=".pgbox > .pg")
        kept = page.evaluate("document.documentElement.dataset.theme")
        (page.tap if dev else page.click)("#avatar" if dev else "#avatar"); page.wait_for_selector("#flyout .themeseg")
        page.click("#flyout .themeseg button:has-text('System')"); page.wait_for_timeout(300)
        system = [page.evaluate("document.documentElement.dataset.theme"), page.evaluate("localStorage.getItem('rp-theme')")]
        quiet = not page.is_visible("#toast")          # no message over the sheet: the switch shows the choice
        page.emulate_media(color_scheme="light"); page.wait_for_timeout(300)
        follows = page.evaluate("document.documentElement.dataset.theme")
        check(f"Package E, colours ({'a phone' if dev else 'a computer'}): System, Light and Dark in the account's menu, System at first (the device's dark), "
              f"Light chosen and kept, System again follows the device when it changes" + ("; 44 px to tap" if dev else ""),
              first == "dark" and [o[0] for o in opts] == ["System", "Light", "Dark"] and opts[0][1] == "true" and (min(o[2] for o in opts) >= 44 if dev else True)
              and light == ["light", "light", ["Light"]] and kept == "light" and system == ["dark", None] and follows == "light" and quiet and not page.errors,
              f"{first} {opts} {light} {kept} {system} {follows} quiet {quiet} {page.errors[:3]}")
        page.context.close()

    # 5. toasts: about 10 seconds, waiting while the pointer is on them, Undo where the change can be undone
    page = ctx_page(None, {"width": 1440, "height": 900})
    page.goto(f"{app.base}/#rightcost"); page.wait_for_selector(".grid :is(tbody tr, .ag-row) td .code")
    # Web Awesome comes once the page is idle (FE-Kit wa-kit.js) and its toast replaces today's: let it come first, then the
    # toast's 10 s on a clock the check moves on, not waited for (10 Dec 2026); a clock installed before the load held the
    # idle wait back, so the look changed in the middle of the toast check
    page.wait_for_function("() => document.documentElement.classList.contains('wa-ready')", timeout=30000)
    page.clock.install()
    key = page.evaluate("keyOf(state.rows[0])")
    was = (app.api("/api/item-status")["items"].get(key) or {}).get("status", "")
    want = "Dropped" if was != "Dropped" else "Agreed"
    page.evaluate(f"putItems({{ {json.dumps(key)}: {{ status: {json.dumps(want)} }} }})")
    page.wait_for_selector("#toast:not([hidden]) .tact")
    saved = (app.api("/api/item-status")["items"].get(key) or {}).get("status", "")
    page.hover("#toast .tmsg"); page.clock.fast_forward(10800)
    held = page.is_visible("#toast")
    page.click("#toast .tact"); until(page, "() => !document.querySelector('#toast').hidden && /Undone|Nothing changed|Not saved/.test(document.querySelector('#toast').innerText)")
    undone = (app.api("/api/item-status")["items"].get(key) or {}).get("status", "")
    said = page.inner_text("#toast") if page.is_visible("#toast") else ""
    page.mouse.move(700, 300); page.wait_for_timeout(50); page.clock.fast_forward(10800)
    until(page, "() => document.querySelector('#toast').hidden", timeout=2000)
    gone = not page.is_visible("#toast")
    # a first change undone leaves the fabric "Not set yet" (not "Last changed ...") when nothing was set before
    entry = app.api("/api/item-status")["items"].get(key) or {}
    unset = True
    if not entry.get("status") and not entry.get("remarks"):
        page.evaluate(f"location.hash = '#item/' + encodeURIComponent({json.dumps(key)})"); page.wait_for_selector("#f-status")
        unset = "Not set yet" in page.inner_text(".main") and "Last changed" not in page.inner_text(".main")
        page.evaluate("location.hash = '#rightcost'"); page.wait_for_selector(".grid :is(tbody tr, .ag-row) td .code")
    # the columns' Reset to default, undone
    page.evaluate("state.colHidden.add('metres'); store.set('colHidden', [...state.colHidden]); render(); columnChooser();")
    page.click(".colpanel .cpfoot .btn"); page.wait_for_selector("#toast:not([hidden]) .tact")
    reset = page.evaluate("state.colHidden.has('metres')")
    page.click("#toast .tact"); page.wait_for_timeout(500)
    back = page.evaluate("[state.colHidden.has('metres'), JSON.parse(localStorage.getItem('rc-colHidden')).includes('metres')]")
    page.evaluate("state.colHidden.delete('metres'); store.set('colHidden', [...state.colHidden]); render();")
    check("Package E, toasts: a status change says it was saved with Undo and a close button, stays while the pointer is on it (10.8 s), Undo puts the status "
          "back on the server, and a toast left alone goes after about 10 seconds; the columns' Reset to default can be undone",
          saved == want and held and undone == was and "Undone" in said and gone and unset and not reset and back == [True, True] and not page.errors,
          f"{was} -> {saved} -> {undone} held {held} said {said!r} gone {gone} unset {unset} reset {reset} back {back} {page.errors[:3]}")
    page.context.close()

    # 6. while a page comes: its shape in grey, not "Loading..." (the Dashboard, a Prices page, Right cost); 7. the shared error state
    # (the data the pages wait on is held, never answered, until the outline is read: see hold above)
    shapes = {}
    for addr, sel in (("dashboard", ".pgbox .skelpage .sktiles"), ("yarn", ".pgbox .skelpage .skchips"), ("rightcost", ".main .skelpage")):
        page = ctx_page(None, {"width": 1280, "height": 800})
        page.route("**/api/meta", hold([])); page.route("**/api/costs", hold([]))
        page.goto(f"{app.base}/?at={time.time()}#{addr}")
        try:
            page.wait_for_selector(sel, timeout=8000); shapes[addr] = page.evaluate("[document.querySelector('.skelpage').getAttribute('aria-busy'), /Loading\\.\\.\\./.test(document.querySelector('.main').innerText)]")
        except Exception as e:  # noqa: BLE001 - reported below
            shapes[addr] = str(e)[:80]
        page.context.close()
    page = ctx_page("iPhone 13")
    page.route("**/api/costs", hold([]))
    page.goto(f"{app.base}/#rightcost")
    page.wait_for_selector(".main .crows.skelpage .crow", timeout=8000)
    shapes["rightcost, phone"] = ["true", False]
    page.context.close()
    check("Package E: while a page comes its shape shows in grey (the Dashboard's tiles, a Prices page's chips and table, Right cost's rows; on a phone its compact rows), "
          "busy for a screen reader, with no \"Loading...\"", all(v == ["true", False] for v in shapes.values()) and len(shapes) == 4, str(shapes))
    page = ctx_page(None, {"width": 1280, "height": 800})
    page.route("**/api/meta", lambda r: r.fulfill(status=500, content_type="application/json", body=json.dumps({"detail": "the check's own failure"})))
    page.goto(f"{app.base}/?at={time.time()}#yarn"); page.wait_for_selector(".pgbox .estate.err")
    es = page.evaluate("""() => { const e = document.querySelector('.pgbox .estate'); return [!!e.querySelector('.eicon svg'), e.querySelector('.etitle').textContent, !!e.querySelector('.eline').textContent,
        [...e.querySelectorAll(':scope > .btn')].map(b => b.textContent), e.querySelector('details summary').textContent, e.querySelector('details').open, e.querySelector('details pre').textContent, e.getAttribute('role')] }""")
    page.unroute("**/api/meta")
    page.click(".pgbox .estate .btn"); page.wait_for_function(DRAWN, arg=".pgbox > .pg")
    again = page.locator(".pgbox .estate").count() == 0
    page.evaluate("location.hash = '#rightcost'"); page.wait_for_selector(".grid :is(tbody tr, .ag-row) td .code")
    page.fill("#search", "zzqq-nothing-like-this"); page.press("#search", "Enter"); page.wait_for_selector(".main .estate")
    none = page.evaluate("""() => { const e = document.querySelector('.main .estate'); return [e.querySelector('.etitle').textContent, [...e.querySelectorAll(':scope > .btn')].map(b => b.textContent)] }""")
    page.click(".main .estate > .btn"); page.wait_for_selector(".grid :is(tbody tr, .ag-row) td .code")
    check("Package E, one empty and error state: a page that cannot load shows an icon, a title, one line, one button (Try again, which works) and the detail behind "
          "\"Details\"; Right cost finding nothing says so with one button that clears the search",
          es[0] and es[1] == "The page could not be loaded" and es[2] and es[3] == ["Try again"] and es[4] == "Details" and es[5] is False and "the check's own failure" in es[6]
          and es[7] == "alert" and again and none == ["No records to view", ["Clear the search and filters"]] and not [e for e in page.errors if "500" not in e],
          f"{es} again {again} none {none} {page.errors[:3]}")
    page.context.close()

    # 8. the side panel (IA v3 C10, GP 9 Dec 2026; GP 10 Dec 2026): ink navy, flush to the screen's edge, 48 px folded, opens
    # over the page to 232 px after a short pause on hover (never on a quick pass) and by keyboard, no toggle; the page starts
    # at 72 px; Downloads' note to the right of the open panel; words on the navy, on aqua and on the page 4.5:1 or more, light
    # and dark; no "Soon" until hovered or clicked; no request to Google's fonts (Poppins is the app's own); Look v2: no 800
    # weight on Home or Right cost, nothing under 12 px on Home; pictures of it folded, open and on a phone, light and dark
    shots = os.environ.get("RIGHTPRICE_SHOTS") or tempfile.mkdtemp(prefix="rightprice-panel-")
    os.makedirs(shots, exist_ok=True)
    PANEL = """() => { const box = s => { const e = document.querySelector(s); if (!e) return null; const r = e.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)]; };
      const fly = document.querySelector('#flyout');
      return { rail: box('#rail'), open: document.body.classList.contains('rail-open'), main: Math.round(parseFloat(getComputedStyle(document.querySelector('.main')).marginLeft)),
        left: Math.round(Math.min(...[...document.querySelector('.main').children].filter(e => e.getBoundingClientRect().height).map(e => e.getBoundingClientRect().left))),
        item: (b => b ? [Math.round(b.getBoundingClientRect().width), Math.round(b.getBoundingClientRect().height), Math.round(b.querySelector('svg').getBoundingClientRect().width)] : null)(document.querySelector('#rail .grp.menus .item')),
        edge: getComputedStyle(document.querySelector('#rail')).borderRightWidth, logo: Math.round(document.querySelector('#rail .logo').getBoundingClientRect().width),
        items: [...document.querySelectorAll('#rail .grp.menus .item')].filter(t => !t.hidden).map(t => t.dataset.id),
        foot: [...document.querySelectorAll('#rail .item.foot')].map(t => t.dataset.id),
        names: [...document.querySelectorAll('#rail .grp.menus .item .lbl')].map(l => +getComputedStyle(l).opacity),
        toggle: document.querySelectorAll('#railToggle, .rtoggle').length,
        fly: fly.hidden ? null : [fly.querySelector('.ttl') ? fly.querySelector('.ttl').textContent.trim() : '', [...fly.querySelectorAll('.lnk')].map(l => l.textContent.trim()), fly.querySelectorAll('.g').length] } }"""
    # the contrast of an element's words on what is behind them (the first box up with a background that is not see-through)
    CONTRAST = """sels => { const rgb = c => (c.match(/[\\d.]+/g) || []).map(Number);
      const lum = c => { const [r, g, b] = rgb(c).slice(0, 3).map(v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }); return .2126 * r + .7152 * g + .0722 * b; };
      const back = e => { for (; e; e = e.parentElement) { const c = getComputedStyle(e).backgroundColor, a = rgb(c); if (a.length === 3 || (a.length === 4 && a[3] > .9)) return c; } return getComputedStyle(document.body).backgroundColor; };
      return sels.map(s => { const e = document.querySelector(s); if (!e) return [s, 0]; const L1 = lum(getComputedStyle(e).color), L2 = lum(back(e));
        return [s, Math.round((Math.max(L1, L2) + .05) / (Math.min(L1, L2) + .05) * 100) / 100]; }) }"""
    SOON_SHOWN = """() => [...document.querySelectorAll('body *')].filter(e => e.offsetParent && /\\bSoon\\b/i.test([...e.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join(''))).map(e => e.className || e.tagName)"""
    panel = {}
    for theme in ("light", "dark"):
        page = ctx_page(None, DESK, init=f"try {{ localStorage.setItem('rp-theme', '{theme}'); }} catch (e) {{}}")
        google = []
        page.on("request", lambda r: google.append(r.url) if "fonts.googleapis.com" in r.url or "fonts.gstatic.com" in r.url else None)
        page.goto(f"{app.base}/#yarn"); page.wait_for_function(DRAWN, arg=".pgbox > .pg")
        page.mouse.move(900, 600); page.wait_for_timeout(400)
        folded = page.evaluate(PANEL)
        # the pause (GP, 10 Dec 2026): a quick pass over the folded panel opens nothing; resting on it opens it after about 180 ms
        page.mouse.move(24, 300); page.wait_for_timeout(60); page.mouse.move(900, 300); page.wait_for_timeout(400)
        passed = page.evaluate(PANEL)["open"]
        page.mouse.move(24, 300); page.wait_for_timeout(90)
        early = page.evaluate(PANEL)["open"]
        page.wait_for_timeout(300)
        rested = page.evaluate(PANEL)["open"]
        page.mouse.move(900, 600); page.wait_for_timeout(600)
        page.screenshot(path=os.path.join(shots, f"desktop-{theme}-folded.png"))
        page.hover('#rail .item[data-id="market"]'); page.wait_for_timeout(500)
        hovered = page.evaluate(PANEL)
        page.screenshot(path=os.path.join(shots, f"desktop-{theme}-open-market-prices.png"))
        on_navy = page.evaluate(CONTRAST, ['#rail .item[data-id="home"] .lbl', '#rail .rname', '#rail .item.foot .lbl'])
        page.mouse.move(900, 600); page.wait_for_timeout(600)
        left = page.evaluate(PANEL)
        # the keyboard: the first menu reached opens the panel, Escape folds it
        page.evaluate("document.querySelector('#rail .item[data-id=\"home\"]').focus()"); page.wait_for_timeout(300)
        keyed = page.evaluate(PANEL)
        page.keyboard.press("Escape"); page.wait_for_timeout(300)
        escaped = page.evaluate(PANEL)
        # where you are (aqua) and the page's own words and links
        on_aqua = page.evaluate(CONTRAST, ['#rail .item.active', '#rail .logo', '#avatar'])
        on_page = page.evaluate(CONTRAST, ['.main .title', '.crumb', '.main .tabs .tab:not(.on)', '.main .tabs .tab.on'])
        page.evaluate("""() => { const a = document.createElement('a'); a.href = '#yarn'; a.id = 'contrast-link'; a.textContent = 'a link'; document.querySelector('.main .headrow').append(a); }""")
        on_page += page.evaluate(CONTRAST, ['#contrast-link'])
        # Coming soon: nothing says Soon until Group items (Right cost) or Downloads is hovered or clicked
        page.goto(f"{app.base}/#rightcost"); page.wait_for_selector('.main .tabs .tab[data-tab="groups"]'); page.wait_for_timeout(300)
        before = page.evaluate(SOON_SHOWN)
        page.hover('.main .tabs .tab[data-tab="groups"]'); page.wait_for_timeout(300)
        tip = page.evaluate("(t => t && !t.hidden ? t.textContent : '')(document.querySelector('#tip'))")
        page.mouse.move(900, 600); page.wait_for_timeout(300)
        page.hover("#rail"); page.wait_for_timeout(400)
        page.click('#rail .item.foot[data-id="downloads"]'); page.wait_for_timeout(300)
        note = page.evaluate("(n => n ? n.textContent : '')(document.querySelector('.footnote'))")
        # the note to the right of the open panel: it covers neither the panel's names nor Notifications
        note_at = page.evaluate("(n => n ? [Math.round(n.getBoundingClientRect().left), Math.round(document.querySelector('#rail').getBoundingClientRect().left) + 232] : null)(document.querySelector('.footnote'))")
        page.mouse.move(900, 600); page.mouse.click(900, 600); page.wait_for_timeout(400)
        page.click("#avatar"); page.wait_for_timeout(400)
        page.screenshot(path=os.path.join(shots, f"desktop-{theme}-account-menu.png"))
        acct = page.evaluate(PANEL)
        poppins = page.evaluate("document.fonts.check('600 13px Poppins') && getComputedStyle(document.body).fontFamily.startsWith('Poppins')")
        # the mouse (the review of IA v3 track 1): hovering Home closes Market prices' pop-up; a click folds the panel, moving
        # on it opens it again; leaving folds it though the clicked item keeps the focus
        page.keyboard.press("Escape"); page.mouse.move(900, 600); page.wait_for_timeout(400)
        page.hover('#rail .item[data-id="market"]'); page.wait_for_timeout(400)
        page.hover('#rail .item[data-id="home"]'); page.wait_for_timeout(300)
        home_shut = page.evaluate(PANEL)["fly"] is None
        page.click('#rail .item[data-id="home"]'); page.wait_for_timeout(500)
        clicked = page.evaluate(PANEL)["open"]
        box_ = page.locator('#rail .item[data-id="home"]').bounding_box()
        page.mouse.move(box_["x"] + 20, box_["y"] + 12); page.mouse.move(box_["x"] + 24, box_["y"] + 14); page.wait_for_timeout(300)
        moved = page.evaluate(PANEL)["open"]
        page.mouse.move(900, 600); page.wait_for_timeout(600)
        mouse = [home_shut, clicked, moved, page.evaluate(PANEL)["open"]]
        # GP, 17 Dec 2026: a menu opens beside its item (its top level with the item's, on the screen), touching the open panel's
        # edge; leaving waits 0.4 s; on the way from an item to its menu, crossing another item neither closes nor swaps it (the
        # safe triangle); a click keeps the menu open until a click elsewhere or Esc
        FLY = """() => { const f = document.querySelector('#flyout'); if (f.hidden) return null; const r = f.getBoundingClientRect();
          return [Math.round(r.left), Math.round(r.top), Math.round(r.bottom), (f.querySelector('.ttl') || {}).textContent.trim()]; }"""
        aim = {}
        if theme == "light":
            page.mouse.move(900, 600); page.wait_for_timeout(600)
            page.hover('#rail .item[data-id="purchases"]'); page.wait_for_timeout(500)
            it = page.locator('#rail .item[data-id="purchases"]').bounding_box()
            aim["beside"] = [page.evaluate(FLY), round(it["y"]), page.evaluate("Math.round(document.querySelector('#rail').getBoundingClientRect().right)"), page.evaluate("innerHeight")]
            page.mouse.move(900, 600); page.wait_for_timeout(250)
            aim["at250"] = page.evaluate(FLY) is not None
            page.wait_for_timeout(450)
            aim["at700"] = page.evaluate(FLY) is not None
            # the safe triangle: Market prices' menu open, the pointer heads for its lower part across Rates and settings
            page.mouse.move(24, 300); page.wait_for_timeout(500)
            page.hover('#rail .item[data-id="market"]'); page.wait_for_timeout(400)
            m = page.locator('#rail .item[data-id="market"]').bounding_box(); r_ = page.locator('#rail .item[data-id="rates"]').bounding_box()
            fb = page.evaluate(FLY)
            x0, y0 = m["x"] + m["width"] / 2, m["y"] + m["height"] / 2
            page.mouse.move(x0, y0)
            page.mouse.move(r_["x"] + r_["width"] - 20, r_["y"] + r_["height"] / 2, steps=6); page.wait_for_timeout(120)
            mid = page.evaluate(FLY)
            page.mouse.move(fb[0] + 30, min(fb[2] - 10, r_["y"] + 30), steps=4); page.wait_for_timeout(500)
            aim["triangle"] = [mid and mid[3], (page.evaluate(FLY) or [None] * 4)[3]]
            # a click pins it: the pointer leaves, it stays; Esc closes it; a click elsewhere closes it
            page.mouse.move(900, 600); page.wait_for_timeout(600)
            page.mouse.move(24, 300); page.wait_for_timeout(400)
            page.click('#rail .item[data-id="purchases"]'); page.wait_for_timeout(200)
            page.mouse.move(900, 600); page.wait_for_timeout(900)
            pinned = page.evaluate(FLY)
            page.keyboard.press("Escape"); page.wait_for_timeout(300)
            esc = page.evaluate(FLY)
            page.mouse.move(24, 300); page.wait_for_timeout(400)
            page.click('#rail .item[data-id="purchases"]'); page.wait_for_timeout(200)
            page.mouse.move(900, 600); page.wait_for_timeout(700)
            still = page.evaluate(FLY)
            page.mouse.click(900, 600); page.wait_for_timeout(400)
            aim["pin"] = [pinned and pinned[3], esc, still and still[3], page.evaluate(FLY)]
            page.mouse.move(900, 600); page.wait_for_timeout(600)
        # Look v2 (GP, 10 Dec 2026): no 800 weight on Home or Right cost (the shell and the shared look), nothing under 12 px on Home
        HEAVY = "[...document.querySelectorAll('body *')].filter(e => e.getClientRects().length && +getComputedStyle(e).fontWeight >= 800).map(e => e.tagName + '.' + e.className).slice(0, 5)"
        SMALL = """[...document.querySelectorAll('body *')].filter(e => e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden'
          && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()) && parseFloat(getComputedStyle(e).fontSize) < 12).map(e => e.tagName + '.' + e.className + ' ' + e.textContent.trim().slice(0, 20)).slice(0, 5)"""
        page.keyboard.press("Escape"); page.mouse.move(900, 600)
        page.goto(f"{app.base}/#dashboard"); page.wait_for_function(DRAWN, arg=".pgbox > .pg"); page.wait_for_timeout(600)
        look = [page.evaluate(HEAVY), page.evaluate(SMALL)]
        page.goto(f"{app.base}/#rightcost"); page.wait_for_selector('.main .tabs .tab.on'); page.wait_for_timeout(600)
        look.append(page.evaluate(HEAVY))
        panel[theme] = dict(aim=aim, folded=folded, hovered=hovered, left=left, keyed=keyed, escaped=escaped, acct=acct, before=before, tip=tip, note=note, mouse=mouse,
                            pause=[passed, early, rested], note_at=note_at, look=look,
                            contrast=on_navy + on_aqua + on_page, google=google, poppins=poppins, errors=page.errors[:3])
        page.context.close()
        # a phone: the bar Home · Prices · Right cost (raised, in the centre) · Rates · Purchases
        page = ctx_page(None, PHONE, init=f"try {{ localStorage.setItem('rp-theme', '{theme}'); }} catch (e) {{}}")
        page.goto(f"{app.base}/#rightcost"); page.wait_for_selector("#rail .item"); page.wait_for_timeout(800)
        panel[theme]["bar"] = page.evaluate("""() => { const items = [...document.querySelectorAll('#rail .item')].filter(t => t.offsetParent && getComputedStyle(t).visibility !== 'hidden')
            .sort((a, b) => a.getBoundingClientRect().left - b.getBoundingClientRect().left);
          const bar = document.querySelector('#rail').getBoundingClientRect(), mid = document.querySelector('#rail .item[data-id="costs"] .ico').getBoundingClientRect();
          return [items.map(t => t.innerText.trim()).join(' · '), mid.top < bar.top, Math.round(mid.left + mid.width / 2 - innerWidth / 2), !!document.querySelector('.main .fab') && !!document.querySelector('.main .fab').offsetParent] }""")
        page.screenshot(path=os.path.join(shots, f"phone-{theme}-bar.png"))
        page.context.close()
    aim = panel["light"]["aim"]
    fb_, top_, edge_, tall_ = aim["beside"]
    check("GP's side panel of 17 Dec 2026: a menu opens beside its item, touching the open panel's edge (no gap), its top level with the item "
          "(kept on the screen); after the pointer leaves it waits 0.4 s; crossing Rates and settings on the way to Market prices' menu neither "
          "closes nor swaps it (the safe triangle); a click keeps Purchases' menu open after the pointer leaves, until Esc or a click elsewhere",
          bool(fb_) and fb_[0] == edge_ and (fb_[1] == top_ or (fb_[2] >= tall_ - 9 and fb_[1] < top_)) and fb_[2] <= tall_ and fb_[3] == "Purchases"
          and aim["at250"] and not aim["at700"] and aim["triangle"] == ["Market prices", "Market prices"]
          and aim["pin"] == ["Purchases", None, "Purchases", None], str(aim))
    bad = {t: [(s, c) for s, c in v["contrast"] if c < 4.5] for t, v in panel.items()}
    ok_ = all(
        v["folded"]["rail"] == [0, 0, 48, 900] and not v["folded"]["open"] and v["folded"]["main"] == 48 and v["folded"]["left"] >= 72 and v["folded"]["toggle"] == 0
        and v["folded"]["item"] == [36, 36, 18] and v["folded"]["edge"] == "1px" and v["folded"]["logo"] == 32
        and v["pause"] == [False, False, True] and v["note_at"] and v["note_at"][0] >= v["note_at"][1] and v["look"] == [[], [], []]
        and v["folded"]["items"] == ["home", "costs", "market", "rates", "purchases"] and v["folded"]["foot"] == ["uploads", "downloads", "notifications"]
        and max(v["folded"]["names"]) == 0
        and v["hovered"]["open"] and v["hovered"]["rail"] == [0, 0, 232, 900] and v["hovered"]["main"] == 48 and min(v["hovered"]["names"]) == 1
        and v["hovered"]["fly"] == ["Market prices", ["Dashboard", "Yarn prices", "Cotton prices", "Exchange rates"], 0]
        and not v["left"]["open"] and v["keyed"]["open"] and not v["escaped"]["open"]
        and v["acct"]["fly"] and "Log out" in v["acct"]["fly"][1] and v["mouse"] == [True, False, True, False]
        and not v["before"] and "Coming soon" in v["tip"] and "Coming soon" in v["note"]
        and not v["google"] and v["poppins"] and not v["errors"]
        and re.sub(r"\n\d+", "", v["bar"][0]) == "Home · Prices · Right cost · Rates · Purchases" and v["bar"][1] and abs(v["bar"][2]) <= 2 and v["bar"][3]
        for v in panel.values()) and not any(bad.values())
    check("IA v3 C10 and GP's side panel of 10 Dec 2026: the side panel is ink navy, flush to the screen's edge (x 0, full height, a 1 px line on its right), "
          "48 px folded with 36 px items, 18 px icons and a 32 px logo; it opens to 232 px over the page after a short pause on hover (not at 90 ms, "
          "open by 390 ms, never on a quick pass) and by keyboard (Escape folds it), no toggle; the page starts at 72 px or more; Downloads' note to the right "
          "of the open panel; no 800 weight on Home or Right cost, nothing under 12 px on Home (Look v2); "
          "hovering Home closes an open pop-up, a click folds it, moving on it opens it again and leaving folds it; "
          "Market prices' pop-up has its four links (Dashboard first, stage 3) and no heading; words on the navy, on aqua and on the page 4.5:1 or more, light and dark; "
          "no Soon until Group items or Downloads is hovered or clicked; Poppins, no request to Google's fonts; the phone's bar Home · Prices · "
          "Right cost (raised, centre) · Rates · Purchases with New cost on Right cost's page",
          ok_, f"pictures in {shots}; low contrast {bad}; {panel}")


# The sections of main(), in the order they run, with the seconds each took (measured in a build container on 1 Dec 2026;
# a run prints each section's time, so these can be measured again), so that a run of a few blocks can be dealt its shards
# by time (DEALT_LAST below). Every run first starts the app and loads the purchase file and the Fab library, whatever its
# sections. GitHub's full run does not use these weights: it runs the six shards of SHARDS (below), whose times were
# measured on GitHub. (The smoke test and section 2's parts measured on 1 Dec 2026 on a loaded machine, each part run
# without the others.)
def block_labels(data, check):
    """Block names (docs/BLOCKS.md, step 1 of the named blocks, GP 1 Dec 2026), with users and roles on: an admin with "Show
    block names" on sees, on every page of the map's table "Pages and their blocks", the label that table gives (and on the
    New cost popup's tabs, the price popup and the Filters drawer), and web/pages/blocks.js names no page the table does
    not; none in the side panel or its menus. With it off, no label anywhere, and the account menu's entry turns it on and
    off again. A Buyer with it on in the browser sees no label and no entry."""
    from playwright.sync_api import sync_playwright
    with open(os.path.join(HERE, "docs", "BLOCKS.md"), encoding="utf8") as f:
        text = f.read()
    names = set(re.findall(r"^### ((?:FE|BE|DB)-[A-Za-z-]+)\s*$", text, re.M))
    table = text.split("## Pages and their blocks", 1)[1].split("\n## ", 1)[0]
    rows = re.findall(r"^\|[ \t]*(.+?)[ \t]*\|[ \t]*(.+?)[ \t]*\|[ \t]*((?:FE|BE|DB)-[A-Za-z-]+)[ \t]*\|[ \t]*$", table, re.M)
    admin, buyer = "gp@example.com", "blocks.buyer@example.com"
    app = App(data, {"RIGHTPRICE_ADMINS": admin})
    try:
        try:
            app.api("/api/users/add", {"email": buyer, "role": "Buyer", "name": "Buyer"}, who=admin)
        except Exception:  # noqa: BLE001 - already added by an earlier run on this data
            pass
        rows_ = app.costs(who=admin)
        po = next((r for r in rows_ if r["source"] == "Purchase orders" and r.get("fab_group")), rows_[0])
        mill = next(r["mill"] for r in rows_ if r.get("mill") and r.get("supplier"))
        fill = {"<a fabric>": urllib.parse.quote(f"{po['source']}|{po.get('id') or po['code']}", safe=""), "<a mill>": urllib.parse.quote(mill, safe=""),
                "<a Fab group>": urllib.parse.quote(po.get("fab_group") or "", safe="")}
        labels = "() => [...document.querySelectorAll('.rp-block')].map(e => [e.dataset.block, e.parentElement.id || e.parentElement.className])"
        with sync_playwright() as p:
            browser = rp_ui.launch(p)

            def person(who, on):
                ctx = browser.new_context(viewport=DESK, extra_http_headers={"X-MS-CLIENT-PRINCIPAL-NAME": who})
                ctx.add_init_script(INIT + ("\ntry { localStorage.setItem('rp-show-blocks', '1'); } catch (e) {}" if on else ""))
                page = ctx.new_page()
                page.set_default_timeout(60000)
                page.errors = []
                page.on("pageerror", lambda e: page.errors.append(str(e)))
                page.on("console", lambda m: page.errors.append(m.text) if m.type == "error" and not any(x in (m.text + str(m.location)) for x in IGNORE) else None)
                return page

            def go(page, address):
                page.goto(f"{app.base}/?at={time.time()}#{address}")
                page.wait_for_function("() => typeof RPA !== 'undefined' && !!RPA.me")
                page.wait_for_timeout(600)

            # ---- an admin with the names on: each page of the table, its label
            page, wrong, seen = person(admin, True), [], 0
            for addr, what, block in rows:
                want = "page" if addr.startswith("`#") else "popup" if addr.startswith("`?new=") else what
                try:
                    if addr.startswith("`#"):
                        hsh = addr.split("`")[1][1:]
                        for k, v in fill.items():
                            hsh = hsh.replace(k, v)
                        go(page, hsh)
                        tab = next((t for t in ("Suppliers", "Compare", "Negotiation desk", "What-if") if f"{t} tab" in addr), None)
                        if tab:             # a tab on the list's own address (Suppliers; IA v3's Compare, the Negotiation desk and What-if)
                            page.click(f".main .tabs .tab:has-text('{tab}')")
                            page.wait_for_function(f"() => (document.getElementById('rp-block-page') || {{}}).dataset?.block === {json.dumps(block)}", timeout=15000)
                        page.wait_for_selector("#rp-block-page", state="attached")
                        got = page.get_attribute("#rp-block-page", "data-block")
                    elif addr.startswith("`?new="):
                        go(page, "dashboard" + addr.split("`")[1])
                        page.wait_for_selector(".scrim[data-popup] .popup > .rp-block", state="attached")
                        got = page.get_attribute(".scrim[data-popup] .popup > .rp-block", "data-block")
                    elif "price popup" in what:
                        go(page, "dashboard")          # (part F1: Right cost lists the fabric list; the popup opened as a Fab group's code opens it)
                        page.wait_for_function("() => !!window.RP_PURCH")
                        page.evaluate(f"RP_PURCH.openHistory({json.dumps(po['code'])})")
                        page.wait_for_selector(".scrim.pdlg .pdialog > .rp-block", state="attached")
                        got = page.get_attribute(".scrim.pdlg .pdialog > .rp-block", "data-block")
                    elif "Filters drawer" in what:
                        go(page, "rightcost")
                        page.click(".rctool button[aria-label=Filters]")
                        page.wait_for_selector("#drawer > .rp-block", state="attached")
                        got = page.get_attribute("#drawer > .rp-block", "data-block")
                    elif "side panel" in what:
                        go(page, "dashboard")
                        page.click("#avatar")
                        page.wait_for_selector(".flyout:not([hidden]) button[aria-pressed]")
                        got = "FE-Shell" if page.locator(".rail .rp-block, .flyout .rp-block").count() == 0 else "a label in the side panel"
                    else:
                        continue            # a panel the check cannot open from an address (the quick view): its name is checked in blocks.js below
                    seen += 1
                    if got != block or block not in names:
                        wrong.append(f"{addr} ({want}): {got} for {block}")
                except Exception as e:  # noqa: BLE001 - reported with the check
                    wrong.append(f"{addr}: {str(e).splitlines()[0]}")
            in_js = page.evaluate("() => ({ pages: RP_BLOCKS.pages, popup: RP_BLOCKS.popup, panels: RP_BLOCKS.panels })")
            # every `#page` named in a row's address (an alias such as "(`#budget` opens it)" too); a fixed "/" address such
            # as `#forecast/ahead` is a page drawn under another page's address (blocks.js's SUB_PAGES), not a page of its own
            table_pages = {t[1:].split("/")[0]: b for a, _, b in rows if a.startswith("`#") and " tab" not in a
                           for t in re.findall(r"`(#[^`]+)`", a) if "/" not in t or "/<" in t}
            if in_js["pages"] != table_pages:
                wrong.append(f"web/pages/blocks.js's pages differ from the table: {sorted(set(in_js['pages'].items()) ^ set(table_pages.items()))}")
            table_popup = {a.split("`")[1].split("=")[1]: b for a, _, b in rows if a.startswith("`?new=")}
            if in_js["popup"] != table_popup:
                wrong.append(f"web/pages/blocks.js's popup tabs differ from the table: {in_js['popup']} {table_popup}")
            if not {b for _, b in in_js["panels"]} <= {b for a, _, b in rows if a == "(panel)"}:
                wrong.append(f"web/pages/blocks.js's panels name a block the table does not: {in_js['panels']}")
            check(f"Block names: with \"Show block names\" on, an admin sees on each of the {seen} pages and panels of docs/BLOCKS.md's table the label it gives, "
                  "none in the side panel or its menus, and web/pages/blocks.js names the same", not wrong and seen >= 25 and not page.errors,
                  "; ".join(wrong[:5]) + f" {page.errors[:3]}")
            page.context.close()

            # ---- an admin with the names off (the first time): no label; the account menu's entry turns them on and off
            page, found = person(admin, False), []
            for hsh in ("dashboard", "rightcost", "item/" + fill["<a fabric>"], "yarn", "dashboard?new=cost"):
                go(page, hsh)
                if hsh.endswith("new=cost"):
                    page.wait_for_selector(".scrim[data-popup] .popup .pgbox")
                    page.wait_for_timeout(500)
                found += [f"{hsh}: {x}" for x in page.evaluate(labels)]
            go(page, "rightcost")
            page.click("#avatar")
            entry = page.locator(".flyout button[aria-pressed]", has_text="block names")
            first = (entry.inner_text(), entry.get_attribute("aria-pressed"))
            entry.click()
            page.wait_for_selector("#rp-block-page", state="attached")
            on_now = (page.get_attribute("#rp-block-page", "data-block"), page.evaluate("() => localStorage.getItem('rp-show-blocks')"),
                      page.locator(".flyout button[aria-pressed]", has_text="block names").get_attribute("aria-pressed"))
            page.locator(".flyout button[aria-pressed]", has_text="block names").click()
            page.wait_for_timeout(500)
            off_again = (page.locator(".rp-block").count(), page.evaluate("() => localStorage.getItem('rp-show-blocks')"))
            check("Block names: off at first, an admin sees no label on any page or popup; the account menu's \"Show block names\" shows them "
                  "(kept in the browser) and \"Hide block names\" takes them away", not found and first == ("Show block names", "false")
                  and on_now == ("FE-RightCost-List", "1", "true") and off_again == (0, None) and not page.errors,
                  f"{found[:3]} {first} {on_now} {off_again} {page.errors[:3]}")
            page.context.close()

            # ---- a Buyer, even with the setting left on in the browser: nothing, and no entry in the account menu
            page, found = person(buyer, True), []
            for hsh in ("dashboard", "rightcost", "dashboard?new=cost"):
                go(page, hsh)
                found += [f"{hsh}: {x}" for x in page.evaluate(labels)]
            go(page, "dashboard")
            page.click("#avatar")
            page.wait_for_selector(".flyout:not([hidden]) [data-logout]")
            entries = page.locator(".flyout button", has_text="block names").count()
            check("Block names: a Buyer (not an admin) sees no label and no \"Show block names\", even with it left on in the browser",
                  not found and entries == 0 and not page.errors, f"{found[:3]} entries {entries} {page.errors[:3]}")
            page.context.close()
            browser.close()
    finally:
        app.stop()


SECTIONS = {"smoke": 150, "1": 80, "1b": 11, "1c": 25, "2-create": 6, "2-calc": 22, "2-fabric": 4, "2-supplier": 4, "2-prices": 25,
            "2-packageb": 16, "2-forecast": 9, "2-classic": 1, "2-groups": 5, "2-library": 3, "2-pilot": 5, "2-files": 11,
            "phones": 180, "package_d": 140, "package_e": 85, "3": 265, "admin": 11, "blocks": 45,
            "home_money": 10,       # part Home money (checks/home_money_browser.py)
            "f25": 9,              # part F2.5 (checks/negotiate_browser.py)
            "p2": 25,               # part P2 (checks/p2_browser.py)
            "rates": 33,            # IA v3 part E, Rates and settings (checks/rates_browser.py)
            "millcards": 11,        # IA v3 part F's screens, a rate card per mill (checks/millcards_browser.py)
            "p1": 10,               # part P1 (checks/p1_browser.py)
            "f3": 38,               # part F3 (checks/f3_browser.py)
            "f3b": 160,             # part F3-B (checks/f3b_browser.py)
            "fablib": 45,           # the Fab library on the one table (checks/fablib_browser.py)
            "suppliers": 35,        # part F3-C: the Supplier list on Right cost's table (checks/suppliers_browser.py)
            "plines": 48,           # part F3-C: Purchase lines on Right cost's table (checks/plines_browser.py)
            "ordergroups": 20,      # Dec 11 J9-J13: Order › Order group (checks/ordergroups_browser.py)
            "localtable": 28,       # Right cost's table with the rows in the browser (checks/localtable_browser.py)
            "fabgroups": 37,        # part F3-C: the Fab groups on Right cost's table (checks/fabgroups_browser.py)
            "connector": 8,        # Claude's own sign-in: "Allow Claude?" and Claude connections (checks/connector_browser.py)
            "notify": 18,           # the Notifications sheet, the bell (checks/notify_browser.py)
            "messages": 40,         # GP, 18 Dec 2026: person-to-person messages, on the real server (checks/messages_browser.py)
            "uploads": 13,          # IA v3 part H: Bulk upload and the Uploads page (checks/all_uploads_browser.py)
            "market": 45,           # IA v3 part D: Market prices (checks/market_browser.py)
            "check-inputs": 40,     # GP, 16 Dec 2026 (Stage 2): Check the inputs of a Right cost line (checks/check_inputs_browser.py)
            "share": 30,            # GP, 17 Dec 2026: Admin shares Right cost lines to look at (checks/share_browser.py)
            "g-rc": 7,              # IA v3 part G: Right cost's Costing view, the ⋮ menus, the phone's cards (checks/rcviews_browser.py)
            "speed": 75}            # track 5: the pages' own looks, the worker's cap and fonts, the start's Reload line (checks/speed_browser.py)
# Sections placed after all the others, each to the shard with the least time then, so adding one never moves another
# section to another shard: some lean on what an earlier one in their shard did (3 Dec 2026, part Home money: with
# "home_money" dealt like the rest, "2-supplier" lost "2-bulk"'s quote alert and "2-packageb" found no unsure rupees).
DEALT_LAST = ("check-inputs", "share", "home_money", "f25", "p2", "f3", "f3b", "p1", "fablib", "suppliers", "plines", "ordergroups", "localtable", "fabgroups", "connector", "notify", "messages", "uploads", "market", "speed")
# A section that rests on what another did, dealt (a run of a few blocks) to the shard that other went to (10 Dec 2026: with
# the seconds measured again they could be dealt apart); the other is the longer, so it is dealt first.
WITH = {"2-supplier": "2-calc"}
# GitHub's full run in six shards (GP, 4 Dec 2026: six instead of three, to shorten the run). A fixed table, not dealt by
# time, so that the order dependencies stay as they were proved. Each shard is cut from the three shards that ran green on
# main (0d69aad, eb15d44: 2-packageb, 2-forecast, 2-groups, 2-pilot, 3, home_money, f3 | 1, 2-create, 2-calc, 2-supplier,
# 2-prices, 2-classic, 2-files, phones, admin, f3b | smoke, 1b, 1c, 2-fabric, 2-library, package_d, package_e, blocks, f25,
# p2), keeping their order, so no section has a section before it that it did not have then. Known dependencies, kept:
# - "2-supplier" waits for the quote alert "2-calc" raises (it was "2-bulk"): 2/6, "2-calc" first;
# - "2-packageb" finds no unsure rupees after "1", "2-calc" and "2-prices": first in 6/6;
# - "phones" keeps every section it had before it (1 and all of 2-create .. 2-files): with "1" alone before it (PR 67's
#   first run, d10a7db), a price chart's counts of piled points on an iPhone SE fell on a line's label: the chart's lines
#   and piles come from the data the 2- parts leave (rates, quotes, the purchase file loaded again), so its layout there is
#   the one that was proved.
# Sections that lost sections before them, and why that is safe as far as traced: "3" (it sends section 2's mill sheet and
# cost sheets itself when the shard has no section 2, and runs alone for a BE-Access change); "package_e", "blocks", "f25",
# "p2" (package_e reads the setup's rows and the shell; blocks, f25 and p2 each start their own app, p2 adding its own
# quotes; all four green in 5/6 on PR 67 and here); "admin", "home_money", "f3" (home_money and f3 start their own app;
# green in 6/6 on PR 67); "f3b" (starts its own app; green after the 2- parts on PR 67, and alone here). Seconds measured on GitHub, 4 Dec 2026 (runs 47303130215, 47314415181), plus about 20 s of setup and about 70 s of
# the job's own start each: 351 | 394 | 239 | 293 | 309 | 249 s of sections.
# 10 Dec 2026 (Track 7): GitHub's medians of runs 251, 257, 258 gave 501 | 427 | 293 | 344 | 251 | 122 s; with the fixed
# waits turned into condition waits (section 3 ran 625 -> 422 s here) "plines" moved to 6/6 (it starts its own app):
# about 302 | 320 | 290 | 300 | 205 | 170 s expected (SECTIONS has the seconds).
# A new section goes in SECTIONS, CHECK_TAGS and one of these (the shortest, unless it leans on another section);
# tools/blocks_check.py fails unless the six together hold every section of SECTIONS exactly once.
SHARDS = (("3", "fabgroups", "messages"),          # fabgroups (part F3-C) and messages (18 Dec 2026) start their own apps
          ("1", "2-create", "2-calc", "2-supplier", "2-prices", "2-classic", "2-files", "phones"),
          ("f3b", "p1", "fablib", "connector", "notify", "rates", "millcards", "speed"),          # speed (track 5) starts its own app          # p1 (part P1) starts its own app: in the shortest shard (run before f3b, in SECTIONS order); fablib, connector and rates too
          ("smoke", "1b", "1c", "2-fabric", "2-library", "package_d", "market", "check-inputs"),          # market (IA v3 part D) and check-inputs (16 Dec 2026) start their own apps
          ("package_e", "blocks", "f25", "p2", "suppliers", "uploads", "g-rc", "ordergroups", "share"),          # share (17 Dec 2026) starts its own app          # ordergroups (Dec 11 J9-J13) starts its own app        # suppliers (part F3-C), uploads (part H) and g-rc (IA v3 part G) start their own apps
          ("2-packageb", "2-forecast", "2-groups", "2-pilot", "admin", "home_money", "f3", "localtable", "plines"))          # localtable and plines start their own apps
# Named blocks, step 2 (GP, 1 Dec 2026): each section and the blocks of docs/BLOCKS.md it covers (every check belongs to the
# section it is made in; "setup", the app started and the purchase file and the Fab library loaded, runs for every run).
# RIGHTPRICE_CHECK_BLOCKS=FE-Fabric-Page,BE-RightCost runs only the sections tagged with one of them, and the smoke test;
# section 1 then opens only the pages of the blocks chosen (all of them for FE-Shell, FE-Kit and a shared block). One block
# per page since 7 Dec 2026: a section is tagged with the page blocks whose pages it opens or drives, with the shared blocks
# of those pages (FE-<Area>-Shared), and FE-Shell and FE-Kit, which every page uses.
# Not set: every section, as before. tools/blocks_check.py checks these tables against the map.
CHECK_TAGS = {
    "setup": ["SMOKE", "BE-Purchases", "BE-FabLibrary", "DB-Store"],
    "smoke": ["SMOKE", "FE-Shell", "FE-Kit"],
    "1": ["FE-Shell", "FE-Kit", "FE-Home", "FE-RightCost-List", "FE-Fabric-Page", "FE-CreateCost", "FE-RightCost-Shared",
          "FE-RightCost-Uploads", "FE-Purchases-Plan", "FE-Compare", "FE-Pack", "FE-Market-Shared", "FE-Market-Yarn", "FE-Market-Cotton",
          "FE-Market-FX", "FE-Market-BringIn", "FE-Market-CottonIn", "FE-Market-FXIn", "FE-Rates-Shared", "FE-Rates-RateCard", "FE-Rates-CostSheets", "FE-Rates-Settings",
          "FE-Market-YarnForecast", "FE-Market-CostAhead", "FE-Purchases-Shared", "FE-Purchases-PricePopup", "FE-Purchases-FabGroup", "FE-Purchases-FabGroups",
          "FE-Purchases-Files", "FE-Purchases-Lines", "FE-Purchases-FabLibrary", "FE-BulkUpload", "FE-Uploads", "FE-Rates-Freight",
          "FE-Purchases-SamplesBulk"],
    "1b": ["FE-Shell", "FE-Kit", "FE-RightCost-List", "FE-Suppliers", "FE-RightCost-Shared", "FE-Purchases-Shared"],
    "1c": ["FE-Shell", "FE-Kit", "FE-RightCost-List", "FE-Suppliers", "FE-Supplier-Page", "FE-Fabric-Page", "FE-RightCost-Shared",
           "FE-Purchases-Shared", "FE-Purchases-FabGroup", "FE-Purchases-SamplesBulk"],
    "2-create": ["FE-Shell", "FE-Kit", "FE-CreateCost", "BE-Engine", "BE-RightCost"],
    "2-calc": ["FE-Shell", "FE-Kit", "FE-Fabric-Page", "FE-RightCost-Shared", "FE-RightCost-WhatIf",
               "FE-RightCost-Uploads", "FE-NegoDesk", "FE-Purchases-Plan", "FE-Compare", "FE-Pack", "FE-BulkUpload", "BE-Calculator",
               "BE-NegoDesk", "BE-Pack", "BE-RightCost"],
    "2-fabric": ["FE-Shell", "FE-Kit", "FE-RightCost-List", "FE-Fabric-Page", "FE-CreateCost", "FE-RightCost-Shared"],
    "2-supplier": ["FE-Shell", "FE-Kit", "FE-Home", "FE-Supplier-Page", "FE-Market-Shared", "FE-Market-Yarn", "FE-Purchases-Shared",
                   "BE-Suppliers"],
    "2-prices": ["FE-Shell", "FE-Kit", "FE-CreateCost", "FE-Market-Shared", "FE-Market-Yarn", "FE-Market-Cotton", "FE-Market-CottonIn",
                 "FE-Market-BringIn", "FE-Market-FXIn", "FE-Rates-Shared", "FE-Rates-RateCard", "FE-Rates-CostSheets", "BE-Rates", "BE-RightCost", "BE-Purchases"],
    "2-packageb": ["FE-Shell", "FE-Kit", "FE-RightCost-List", "FE-Suppliers", "FE-Fabric-Page", "FE-RightCost-Shared", "FE-Market-Shared",
                   "FE-Rates-Settings", "FE-Market-YarnForecast", "FE-Market-CostAhead", "FE-Purchases-Shared", "FE-Purchases-FabGroup", "BE-RightCost",
                   "BE-Settings", "BE-Suppliers", "BE-FabGroups"],
    "2-forecast": ["FE-Shell", "FE-Kit", "FE-Market-Shared", "FE-Market-YarnForecast", "FE-Market-CostAhead", "BE-Forecast"],
    "2-classic": ["FE-Shell", "FE-Kit", "BE-Server"],
    "2-groups": ["FE-Shell", "FE-Kit", "FE-Fabric-Page", "FE-RightCost-Shared", "FE-Purchases-Shared", "FE-Purchases-PricePopup",
                 "FE-Purchases-FabGroup", "FE-Purchases-Files", "BE-Purchases", "BE-FabGroups"],
    "2-library": ["FE-Shell", "FE-Kit", "FE-Purchases-Shared", "FE-Purchases-FabGroup", "FE-Purchases-FabLibrary", "BE-FabLibrary"],
    "2-pilot": ["FE-Shell", "FE-Kit", "FE-Home"],
    "2-files": ["FE-Shell", "FE-Kit", "FE-Purchases-Shared", "FE-Purchases-FabGroup", "FE-Purchases-FabGroups", "FE-Purchases-Files",
                "BE-Purchases"],
    "phones": ["FE-Shell", "FE-Kit", "FE-Home", "FE-RightCost-List", "FE-Suppliers", "FE-RightCost-Shared", "FE-Market-Shared",
               "FE-Market-Yarn", "FE-Purchases-Shared", "FE-Purchases-PricePopup", "FE-Purchases-FabGroups", "FE-Purchases-Files",
               "FE-Purchases-Lines", "FE-Purchases-FabLibrary"],
    "package_d": ["FE-Shell", "FE-Kit", "FE-Home", "FE-RightCost-List", "FE-Suppliers", "FE-Supplier-Page", "FE-Fabric-Page",
                  "FE-CreateCost", "FE-RightCost-Shared", "FE-Market-Shared", "FE-Market-Yarn", "FE-Market-Cotton", "FE-Market-CottonIn",
                  "FE-Market-FX", "FE-Market-FXIn", "FE-Rates-Freight", "FE-Market-BringIn", "FE-Rates-Shared", "FE-Rates-RateCard", "FE-Rates-CostSheets",
                  "FE-Rates-Settings", "FE-Rates-CostChecks", "FE-Market-YarnForecast", "FE-Market-CostAhead", "FE-Purchases-Shared", "FE-Purchases-FabGroup",
                  "FE-Purchases-FabGroups", "FE-Purchases-Files", "FE-Purchases-Lines", "FE-Purchases-FabLibrary", "FE-Users", "BE-Settings"],
    "package_e": ["FE-Shell", "FE-Kit", "FE-Home", "FE-RightCost-List", "FE-Fabric-Page", "FE-RightCost-Shared", "FE-Market-Shared",
                  "FE-Market-Yarn", "FE-Rates-Shared", "FE-Rates-RateCard", "FE-Rates-Settings", "FE-Market-FXIn"],
    "3": ["FE-Shell", "FE-Kit", "FE-Users", "BE-Access"],
    "admin": ["FE-Shell", "FE-Kit", "FE-Users", "FE-Admin-Shared", "FE-Admin-ChangeRecord", "FE-Admin-ErrorLog", "FE-Admin-Switches", "FE-Admin-Health",
              "BE-Platform"],
    "home_money": ["FE-Shell", "FE-Kit", "FE-Home", "FE-Fabric-Page", "FE-RightCost-Shared", "BE-Dashboard"],
    "f25": ["FE-Shell", "FE-Kit", "FE-Supplier-Page", "FE-Fabric-Page", "FE-RightCost-Shared", "FE-NegoDesk", "FE-Meeting", "FE-Club",
            "FE-Purchases-Shared", "BE-NegoDesk"],
    "p2": ["FE-Shell", "FE-Kit", "FE-Home", "FE-RightCost-List", "FE-Suppliers", "FE-Fabric-Page", "FE-RightCost-Shared",
           "FE-Rates-Shared", "FE-Rates-RateCard", "FE-Rates-Settings", "FE-Purchases-Shared", "BE-RightCost", "BE-Rates"],
    "p1": ["FE-Shell", "FE-Kit", "FE-RightCost-List", "FE-Fabric-Page", "FE-RightCost-Shared", "FE-NegoDesk", "FE-Meeting", "FE-Club",
           "BE-RightCost", "BE-Calculator", "BE-NegoDesk"],
    "f3": ["FE-Shell", "FE-Kit", "FE-RightCost-List", "FE-RightCost-Shared", "FE-Purchases-Shared", "FE-Purchases-FabGroups",
           "FE-Purchases-FabLibrary", "BE-Server", "BE-Suppliers", "BE-FabGroups", "BE-FabLibrary", "BE-Purchases", "BE-RightCost"],
    "f3b": ["FE-Shell", "FE-Kit", "FE-Fabric-Page", "FE-RightCost-Shared", "FE-RightCost-Uploads", "FE-NegoDesk",
            "FE-Meeting", "FE-Market-Shared", "FE-Market-YarnForecast", "FE-Purchases-Shared", "FE-Purchases-Lines", "BE-Server", "BE-Calculator",
            "BE-NegoDesk", "BE-Forecast"],
    "blocks": ["FE-Shell", "FE-Kit"],
    # part F3-C: the pages on the one table (RP.table, web/pages/rightcost-table.js, and RP.grid.server and RP.grid.save,
    # web/pages/grid.js: FE-Kit; the server's search, sort and downloads, rules/table_tool.py: BE-Server), each set beside
    # Right cost's own list (FE-RightCost-List)
    "fablib": ["FE-Shell", "FE-Kit", "FE-RightCost-List", "FE-RightCost-Shared", "FE-Purchases-Shared", "FE-Purchases-FabLibrary",
               "BE-FabLibrary", "BE-Server"],
    "suppliers": ["FE-Shell", "FE-Kit", "FE-RightCost-List", "FE-Suppliers", "FE-Supplier-Page", "FE-RightCost-Shared",
                  "FE-Purchases-Shared", "BE-Suppliers", "BE-Server"],
    "plines": ["FE-Shell", "FE-Kit", "FE-RightCost-List", "FE-RightCost-Shared", "FE-Purchases-Shared", "FE-Purchases-Files",
               "FE-Purchases-Lines", "BE-Purchases", "BE-Server"],
    # Dec 11 J9-J13: Order › Order group, a row's click to Order › Order filtered by that order (checks/ordergroups_browser.py)
    "ordergroups": ["FE-Shell", "FE-Kit", "FE-RightCost-List", "FE-RightCost-Shared", "FE-Purchases-Shared", "FE-Purchases-Lines",
                    "FE-Purchases-OrderGroups", "BE-Purchases", "BE-Server", "FE-Market-YarnForecast", "FE-Market-Yarn"],          # + the chip rows on a phone (13 Dec 2026)
    # RP.table with the rows in the browser (cfg.local): made-up rows on a page of the check's own; the export POSTs to
    # Right cost's own address (rules/table_tool.py shown_file: BE-Server)
    "localtable": ["FE-Shell", "FE-Kit", "FE-RightCost-List", "FE-RightCost-Shared", "BE-Server"],
    "fabgroups": ["FE-Shell", "FE-Kit", "FE-RightCost-List", "FE-RightCost-Shared", "FE-Purchases-Shared", "FE-Purchases-FabGroup",
                  "FE-Purchases-FabGroups", "BE-FabGroups", "BE-Server"],
    # Claude's own sign-in (BE-Connect, 8 Dec 2026): the "Allow Claude?" page and Claude connections
    "connector": ["FE-Shell", "FE-Kit", "FE-Connect-Allow", "FE-Connections", "BE-Connect"],
    "check-inputs": ["FE-Shell", "FE-Kit", "FE-RightCost-List", "FE-Fabric-Page", "BE-RightCost"],
    "share": ["FE-Shell", "FE-Kit", "FE-RightCost-List", "FE-Fabric-Page", "FE-Meeting", "FE-CreateCost", "BE-RightCost"],
    "g-rc": ["FE-Shell", "FE-Kit", "FE-RightCost-List", "FE-RightCost-Shared", "FE-RightCost-WhatIf", "FE-NegoDesk", "FE-Compare", "FE-Pack", "BE-RightCost", "BE-Calculator"],
    # the Notifications sheet the bell opens (IA v3 part I): a fake Push API in the page, a fake push service in the server
    "notify": ["FE-Shell", "FE-Kit", "FE-Notifications", "BE-Notifications"],
    # person-to-person messages (GP, 18 Dec 2026): the inbox, New message, Apply to Yarn prices, the fabric page's card
    "messages": ["FE-Shell", "FE-Kit", "FE-Messages", "FE-Fabric-Page", "BE-Messages"],
    # IA v3 part H (9 Dec 2026): New cost > Bulk upload and the Uploads page, with a batch's side panel
    "uploads": ["FE-Shell", "FE-Kit", "FE-BulkUpload", "FE-Uploads", "FE-RightCost-Shared", "FE-RightCost-List", "BE-Uploads"],          # dec11 H11-H13: Right cost per person too
    # IA v3 part E (track 3): Rates and settings' pages, the Mill picker, the old table addresses, page:rates for each role
    "rates": ["FE-Shell", "FE-Kit", "FE-Rates-Shared", "FE-Rates-RateCard", "FE-Rates-Settings", "FE-Rates-Freight", "FE-Rates-CostSheets",
              "FE-Rates-CostChecks", "BE-Access", "BE-Rates"],
    # IA v3 part D (checks/market_browser.py): Market prices' pages, with users and roles on (an admin and a Viewer)
    "market": ["FE-Shell", "FE-Kit", "FE-Market-Shared", "FE-Market-Dashboard", "FE-Market-Yarn", "FE-Market-Cotton", "FE-Market-CottonIn", "FE-Market-FX",
               "FE-Market-FXIn", "FE-Market-BringIn", "FE-Market-YarnForecast", "FE-Market-CostAhead", "BE-Access"],
    # IA v3 part F's screens (track 4): the Mill picker's cards, a mill's card beside Standard, its Edit and Remove, Freight's picker
    "millcards": ["FE-Shell", "FE-Kit", "FE-Rates-Shared", "FE-Rates-RateCard", "FE-Rates-Freight", "BE-Rates"],
    # track 5 (checks/speed_browser.py): Home's and Right cost's looks while the costings are worked out, the worker's cap and fonts
    "speed": ["FE-Shell", "FE-Kit", "FE-Home", "FE-RightCost-List", "BE-Server"],
}
CHECK_NEEDS = {}
# the block of each page section 1 and the smoke test open (docs/BLOCKS.md, "Pages and their blocks")
PAGE_BLOCK = {"dashboard": "FE-Home", "rightcost": "FE-RightCost-List", "item": "FE-Fabric-Page", "uploads": "FE-RightCost-Uploads",
              "meeting": "FE-Meeting", "club": "FE-Club", "plan": "FE-Purchases-Plan", "cost": "FE-CreateCost", "compare": "FE-Compare", "pack": "FE-Pack",
              "market": "FE-Market-Dashboard", "yarn": "FE-Market-Yarn", "cotton": "FE-Market-Cotton", "fx": "FE-Market-FX", "freight": "FE-Rates-Freight", "blendyarns": "FE-Market-Yarn",
              "cotton-in": "FE-Market-CottonIn", "fx-in": "FE-Market-FXIn",
              "intake": "FE-Market-BringIn", "rates": "FE-Rates-RateCard", "ratecard": "FE-Rates-RateCard", "costsheets": "FE-Rates-CostSheets",
              "settings": "FE-Rates-Settings", "cost-checks": "FE-Rates-CostChecks", "forecast": "FE-Market-YarnForecast", "budget": "FE-Market-CostAhead",
              "purchase-files": "FE-Purchases-Files", "purchase-lines": "FE-Purchases-Lines", "order-groups": "FE-Purchases-OrderGroups", "groups": "FE-Purchases-FabGroups", "group": "FE-Purchases-FabGroup",
              "samples": "FE-Purchases-SamplesBulk", "fab-library": "FE-Purchases-FabLibrary", "suppliers": "FE-Suppliers", "supplier": "FE-Supplier-Page",
              "users": "FE-Users", "audit": "FE-Admin-ChangeRecord", "errors": "FE-Admin-ErrorLog", "switches": "FE-Admin-Switches", "health": "FE-Admin-Health",
              "connections": "FE-Connections", "all-uploads": "FE-Uploads", "bulk": "FE-BulkUpload"}
sys.path.insert(0, os.path.join(HERE, "tools"))
import blocks_check  # noqa: E402
sys.path.insert(0, os.path.join(HERE, "checks", "fixtures"))
import made_up  # noqa: E402     the made-up purchases and PLM list (part F1)
sys.path.insert(0, os.path.join(HERE, "checks"))
import rp_ui  # noqa: E402     dec11 C17: the checks' readers of the shared pieces and tables (checks/rp_ui.py)
import foundation_browser  # noqa: E402     part F0's pages (a later part adds its own module the same way)
import connector_browser  # noqa: E402     Claude's own sign-in: "Allow Claude?" and Claude connections
import notify_browser  # noqa: E402     the Notifications sheet (IA v3 part I)
import messages_browser  # noqa: E402     person-to-person messages (GP, 18 Dec 2026)
import home_money_browser  # noqa: E402     part Home money: Home's money row and Negotiate first
import negotiate_browser  # noqa: E402     part F2.5: the walk-away ladder, meeting sheets, quote history, club orders
import p2_browser  # noqa: E402     part P2: cost lines, quotes side by side, the confirm box, the bands, the rates' versions
import rates_browser  # noqa: E402     IA v3 part E: Rates and settings (Rate card, Calculation settings, Freight charges, page:rates)
import millcards_browser  # noqa: E402     IA v3 part F's screens: a rate card per mill, Freight charges' mills and default
import f3_browser  # noqa: E402     part F3: the one table tool on the five big lists
import f3b_browser  # noqa: E402    part F3-B: the same table tool on the small lists
import fablib_browser  # noqa: E402     the Fab library on the one table (RP.table)
import p1_browser  # noqa: E402     part P1: one mill one record, one basis, totals that open their rows, honest quotes, the side panel
import suppliers_browser  # noqa: E402     part F3-C: the Supplier list on Right cost's table
import plines_browser  # noqa: E402     part F3-C: Purchase lines on Right cost's table (RP.table)
import ordergroups_browser  # noqa: E402     Dec 11 J9-J13: Order › Order group
import localtable_browser  # noqa: E402     Right cost's table with the rows in the browser (RP.table, cfg.local)
import fabgroups_browser  # noqa: E402     part F3-C: the Fab groups on Right cost's table (RP.table)
import check_inputs_browser  # noqa: E402     GP, 16 Dec 2026 (Stage 2): Check the inputs of a Right cost line
import share_browser  # noqa: E402     GP, 17 Dec 2026: Admin shares Right cost lines to look at
import rcviews_browser  # noqa: E402     IA v3 part G: Right cost's Costing view, its ⋮ menus and the phone's cards
import all_uploads_browser  # noqa: E402     IA v3 part H: New cost > Bulk upload and the Uploads page
import market_browser  # noqa: E402     IA v3 part D: Market prices
import speed_browser  # noqa: E402     track 5: the pages' own looks, the service worker's cap and fonts
TAGS = blocks_check.Tags(CHECK_TAGS, CHECK_NEEDS)


def page_wanted(addr):
    """Whether this run opens this page: every page in a run of every block, of FE-Shell or FE-Kit (which every page uses) or
    of a shared block (FE-<Area>-Shared: several pages use it); otherwise the pages of the blocks chosen."""
    return (TAGS.chosen is None or bool(TAGS.chosen & {"FE-Shell", "FE-Kit"}) or any(b.endswith("-Shared") for b in TAGS.chosen)
            or TAGS.block(page_block(addr)))


def page_block(addr):
    """The block of the page at this address ("item/...", "group/...": the page's kind)."""
    return PAGE_BLOCK.get(addr) or PAGE_BLOCK[addr.split("/")[0]]


def shard_sections(spec=None):
    """The sections this run runs. RIGHTPRICE_CHECK_SHARD="i/n" (GitHub's checks run n of them side by side) gives shard i
    of n its share: n = 6 (GitHub's full run) the fixed table SHARDS; any other n each section to the shard with the least
    time so far, the longest first, so the n shards take about the same time. Either way the n shards together run every
    section exactly once. Not set: every section (a full run, as before)."""
    spec = (os.environ.get("RIGHTPRICE_CHECK_SHARD", "") if spec is None else spec).strip()
    chosen = [x for x in SECTIONS if TAGS.wanted(x)]          # RIGHTPRICE_CHECK_BLOCKS: the sections tagged with a block chosen
    if not spec:
        return chosen
    m = re.fullmatch(r"(\d+)/(\d+)", spec)
    if not m or not 1 <= int(m.group(1)) <= int(m.group(2)):
        raise SystemExit(f"RIGHTPRICE_CHECK_SHARD must be i/n with 1 <= i <= n, not {spec!r}")
    i, n = int(m.group(1)), int(m.group(2))
    if n == len(SHARDS):
        wrong = shards_problems()
        if wrong:
            raise SystemExit("check_browser.py's SHARDS: " + "; ".join(wrong))
        return [s for s in chosen if s in SHARDS[i - 1]]           # in the order of a full run
    load = [0.0] * n
    mine, dealt = set(), {}
    for name in sorted(chosen, key=lambda s: (s in DEALT_LAST, -SECTIONS[s], list(SECTIONS).index(s))):
        to = min(range(n), key=lambda k: (load[k], k))
        if WITH.get(name) in dealt:         # a section that rests on another goes where that one went (10 Dec 2026)
            to = dealt[WITH[name]]
        dealt[name] = to
        load[to] += SECTIONS[name]
        if to == i - 1:
            mine.add(name)
    return [s for s in chosen if s in mine]        # in the order of a full run


# Isolation (10 Dec 2026): sections that change the made-up rates on purpose (2-prices edits a rate table, applies a cost-sheet
# draft and adds a yarn); when one ends, the rates it found are written back as a new version (put_rates_back).
RATES_PUT_BACK = ("2-prices", "messages")          # messages (18 Dec 2026): Apply to Yarn prices saves yarn prices


def rates_in_use():
    """(id, hash) of the rate master's version in use in this run's database, or None."""
    import psycopg
    with psycopg.connect(DB["url"], connect_timeout=10) as conn:
        return conn.execute("SELECT id, sha256 FROM rate_version ORDER BY id DESC LIMIT 1").fetchone()


def put_rates_back(version_id, section):
    """The rate master of version version_id written again as the newest version, and the rates' store_state moved on, as
    the app's own save does (store.write_rates), so every app on this database reads them afresh. Not Rates and settings' Go
    back (/api/rates/restore): that is refused while user roles are off, as they are in these checks."""
    import psycopg
    with psycopg.connect(DB["url"], connect_timeout=10) as conn:
        conn.execute("INSERT INTO rate_version (created_at, created_by, reason, workbook, sha256) SELECT now(), '', %s, workbook, sha256 "
                     "FROM rate_version WHERE id = %s", (f"Checks: the rates put back as they were before the section {section}", version_id))
        conn.execute("UPDATE store_state SET version = version + 1 WHERE kind = 'rates'")


def made_up_master_in_use():
    """Whether the rates in use are the made-up master this run's database began with (its first version's, or the same
    written back by put_rates_back): the golden figures (made_up.QLTY1) then hold, besides /api/cost's."""
    import psycopg
    with psycopg.connect(DB["url"], connect_timeout=10) as conn:
        return conn.execute("SELECT (SELECT sha256 FROM rate_version ORDER BY id DESC LIMIT 1) = "
                            "(SELECT sha256 FROM rate_version ORDER BY id LIMIT 1)").fetchone()[0] is True


def qlty1_in_database(kept={}):
    """Isolation (10 Dec 2026): the example fabric (Qlty-1) on the rate master in use in this run's database, to the paisa,
    costed here on that version's workbook (the sections stop and start apps of their own; the database is the one they
    share). Kept by the version's hash."""
    import io
    import psycopg
    import pandas as pd
    import masters
    with psycopg.connect(DB["url"], connect_timeout=10) as conn:
        row = conn.execute("SELECT workbook, sha256 FROM rate_version ORDER BY id DESC LIMIT 1").fetchone()
    if row is None:
        return None
    if row[1] not in kept:
        m = pd.read_excel(io.BytesIO(bytes(row[0])), sheet_name=None)
        # the app's own fill-in (masters._add_missing_tables reads through up_to_date, then saves; here nothing is saved)
        masters.up_to_date(m, None)
        kept[row[1]] = round(masters.cost(dict(masters.EXAMPLE_ROW), m)["total_per_m"], 2)
    return kept[row[1]]


def shards_problems(shards=SHARDS, sections=SECTIONS):
    """What is wrong with the six shards' table: a section in none of them, in two, or not a section at all."""
    seen = [x for sh in shards for x in sh]
    out = [f"{x} is in {seen.count(x)} shards" for x in sorted(set(seen)) if seen.count(x) > 1]
    out += [f"{x} is in no shard" for x in sections if x not in seen]
    out += [f"{x} is not a section of SECTIONS" for x in sorted(set(seen) - set(sections))]
    return out


def main():
    sys.path.insert(0, HERE)
    import masters
    from playwright.sync_api import sync_playwright

    ok = True

    def check(name, good, detail=""):
        nonlocal ok
        TAGS.seen(name)
        ok &= bool(good)
        print(f"{name}: {'OK' if good else 'MISMATCH'} {detail}")

    mine = shard_sections()
    shard = os.environ.get("RIGHTPRICE_CHECK_SHARD", "").strip()
    print(TAGS.describe())
    print(f"Shard {shard}: sections {', '.join(mine) or '(none)'}" if shard else "Sections: " + ", ".join(mine))
    if not mine:            # a shard with nothing to run (a run of a few blocks): nothing to start
        print("ALL OK")
        return 0
    clock = {"name": "setup", "t": time.time(), "qlty1": None}
    TAGS.unit("setup")

    def run_section(name):
        """Whether this run runs the section; prints how long the one before took. Its checks are tagged with its blocks.
        Isolation (10 Dec 2026): a section that leaves the example fabric (Qlty-1) costing other than before it fails, by name."""
        if clock["name"]:
            print(f"   ({clock['name']}: {time.time() - clock['t']:.0f} s)")
            now = None
            try:
                was, now_v = clock.get("rates"), rates_in_use()
                if was is not None and now_v is not None and now_v[1] != was[1]:
                    put_rates_back(was[0], clock["name"])
                    print(f"   (the rates put back as they were before {clock['name']})")
                now = qlty1_in_database() if DB["url"] else None
            except Exception as e:  # noqa: BLE001 - failed, never skipped: the next section would be judged on unknown rates
                check(f"Isolation: after the section {clock['name']} the rates could be neither put back nor read", False, repr(e)[:300])
            if clock["qlty1"] is not None and now is not None and now != clock["qlty1"]:
                check(f"Isolation: the section {clock['name']} left the example fabric (Qlty-1) at Rs {now}, not Rs {clock['qlty1']:.2f} as "
                      "before it (it changed a rate and did not put it back)", False)
            clock["qlty1"] = now
        clock.update(name=name if name in mine else None, t=time.time())
        clock["rates"] = rates_in_use() if clock["name"] in RATES_PUT_BACK and DB["url"] else None
        if name is not None:
            TAGS.unit(name)
        return name in mine

    db = TestDatabase()
    DB["url"] = db.url
    data = tempfile.mkdtemp(prefix="rightprice-browser-")
    files = {"sheet": os.path.join(data, "mill sheet.xlsx"), "prices": os.path.join(data, "yarn prices.csv"), "costsheet": os.path.join(data, "cost sheets.xlsx"),
             "orders": os.path.join(data, "purchase orders for the check.xlsx")}
    app = None
    try:
        with open(files["sheet"], "wb") as f:
            f.write(mill_sheet_file())
        with open(files["prices"], "w") as f:
            f.write("Count,Rate,Yarn\n40s,352,Combed compact\n60s,430,Combed compact\n")
        app = App(data)
        check("The app starts on a temporary folder and a database of its own on the test PostgreSQL", app.api("/api/store")["store"] == "postgres")
        with open(files["costsheet"], "wb") as f:
            f.write(cost_sheet_file(app.api("/api/costsheet/template")))
        # stage 2: the purchase history, as on the live site once GP loads it: the purchase file that came with the code,
        # read in the background; every page below is checked with it in place
        shipped = load_shipped(app)
        rich = rich_row(app)
        # part F1: Right cost's own page lists the fabric list (the purchases are on Purchases): twenty-four of the made-up purchases
        # quoted again by their mills, added to the list as Create cost would, so the list's screens have rows to show
        pool_ = [r for r in app.costs() if r["source"] == "Purchase orders" and r.get("choices") and r.get("price")]
        for r_ in pool_[::max(1, len(pool_) // 24)][:24]:         # spread over the purchases: firm and unsure verdicts, several mills
            sup_ = re.sub(r"^\d+\s+", "", str(r_["choices"].get("Supplier") or "")).title()          # the mill's name, as a sheet writes it
            app.api("/api/list/add", dict(r_["choices"], **{"Supplier": sup_, "Quoted price (Rs/m)": round(r_["price"] * 1.04, 2), "Order quantity (m)": r_["metres"]}))
        al_ = app.api("/api/alerts")            # their quote alerts marked seen: the list opens with no alert to look at, as before
        if al_.get("ids"):
            app.api("/api/alerts/seen", {"ids": sorted(al_["ids"])})
        check("Stage 2 and part F1: the made-up PLM list and purchase file load through the app, and every purchase is costed with its Fab group",
              shipped["status"] == "done" and shipped["rows_loaded"] and rich, f"{shipped.get('status')} {shipped.get('error') or ''} {rich}")
        n_groups = app.api("/api/groups")["counts"]["groups"]
        library = load_library(app)
        check("The Fab library: the PLM fabric code list loaded again through the app, and the Fab groups stay as they were",
              library["status"] == "done" and library["codes_total"] == len(made_up.library_rows()) and app.api("/api/groups")["counts"]["groups"] == n_groups,
              f"{library.get('status')} {library.get('error') or ''} {library.get('codes_total')}")
        where = {"group": "group/" + rich["group"]}           # a fabric's page, a supplier's page and a Fab group, for the walks of section 3
        with sync_playwright() as p:
            browser = rp_ui.launch(p)

            def tab(theme="light", size=DESK, who=None):
                """A fresh tab: its own context (nothing kept from another tab), the console watched."""
                ctx = browser.new_context(viewport=size, device_scale_factor=1, extra_http_headers={"X-MS-CLIENT-PRINCIPAL-NAME": who} if who else None)
                ctx.add_init_script(f"try {{ localStorage.setItem('rp-theme', '{theme}'); }} catch (e) {{}}\n" + INIT)
                page = ctx.new_page()
                page.errors = []
                page.on("console", lambda m: page.errors.append(m.text) if m.type == "error" and not any(x in (m.text + str(m.location)) for x in IGNORE) else None)
                page.on("pageerror", lambda e: page.errors.append(str(e)))
                page.set_default_timeout(30000)
                return track_requests(page)

            def open_at(page, address, where=".pgbox > .pg"):
                """Load the app afresh at this address (a full load, as a bookmark), and wait for the page to draw."""
                page.goto(f"{app.base}/?at={time.time()}#{address}")
                if where:
                    try:
                        page.wait_for_function(DRAWN, arg=where, timeout=60000)
                        page.wait_for_timeout(500)
                    except Exception as e:  # noqa: BLE001 - reported by the check that follows
                        page.errors.append(f"never drew: {e}")

            def colours(page, theme, sel):
                got = page.evaluate("""sel => { const pg = document.querySelector(sel), card = pg && pg.querySelector('.card, .pack-tile, .pane-in');
                    return [getComputedStyle(document.body).backgroundColor, pg ? getComputedStyle(pg).color : '', card ? getComputedStyle(card).backgroundColor : null] }""", sel)
                want = THEME[theme]
                return got[0] == want[0] and got[1] == want[1] and (got[2] is None or got[2] == want[2]), got

            def stage2_colours(page, theme, sel, card):
                """Stage 2's pages draw straight into the shell's page (no box of their own), and the price popup over it:
                the theme's colours on the page, its text and its tiles."""
                got = page.evaluate("""([sel, card]) => { const el = document.querySelector(sel), c = card && document.querySelector(card);
                    return [getComputedStyle(document.body).backgroundColor, getComputedStyle(el).color, c ? getComputedStyle(c).backgroundColor : null,
                            sel === '.main' ? null : getComputedStyle(el).backgroundColor] }""", [sel, card])
                want = THEME[theme]
                return got[0] == want[0] and got[1] == want[1] and got[2] in (None, want[2]) and got[3] in (None, want[2]), got

            def to_list(page):
                """On a phone Right cost shows cards first: the list is chosen in its Sort and filter sheet (and kept)."""
                page.wait_for_selector(".grid :is(tbody tr, .ag-row) td .code, .cards .card .code, .crows .crow .ccode")
                if page.locator(".cards .card, .crows .crow").count():
                    page.click(".rctool button[aria-label='More']")          # a phone: ⋮ > Rows > Table (package E)
                    page.click(".bsheet .menu :is(button, wa-dropdown-item):has-text('Table')")
                    page.wait_for_function("() => !document.querySelector('.bsheet')")

            def right_cost_row(page, code, fresh=True):
                """Right cost found by a code in its search box (a fresh load at #rightcost first): that code's row."""
                if fresh:
                    open_at(page, "rightcost", None)
                    to_list(page)
                    page.wait_for_selector(".grid :is(tbody tr, .ag-row) td .code")
                    page.fill("#search", code)
                    page.press("#search", "Enter")
                page.wait_for_function("c => [...document.querySelectorAll('.grid :is(tbody tr, .ag-row)')].some(tr => tr.textContent.includes(c) && tr.querySelector('.fgcell'))", arg=code)
                return page.locator(".grid :is(tbody tr, .ag-row)", has_text=code).first

            active_rail = lambda page: page.evaluate("() => [...document.querySelectorAll('.rail .item.active')].map(b => b.dataset.id)")

            def device(dev):
                ctx = browser.new_context(**p.devices[dev]) if isinstance(dev, str) else browser.new_context(viewport=dev, device_scale_factor=1)
                ctx.add_init_script(INIT + ("\n" + DETAILED if isinstance(dev, str) else ""))
                pg_ = ctx.new_page()
                pg_.errors = []
                pg_.on("console", lambda m: pg_.errors.append(m.text) if m.type == "error" and not any(x in (m.text + str(m.location)) for x in IGNORE) else None)
                pg_.on("pageerror", lambda e: pg_.errors.append(str(e)))
                pg_.set_default_timeout(30000)
                return pg_

            def search_cards(page, code):
                """Right cost's cards on a fresh load, searched for one code, the searched card itself waited for. The list draws its
                toolbar again (a new search box) as each of its first answers comes in (alerts, statuses, settings), the cards already
                drawn; words filled in at that moment went with the old box, Enter then searched for nothing and the first card read
                was the list's first, firm one (GitHub's browser 6/6 on PR 96, 13 Dec 2026; 2 of 25 local loads with those answers
                a little late). So: typed once the page is quiet, typed again if a redraw took the words."""
                page.wait_for_selector(".cards .card .code")
                try:
                    page.wait_for_load_state("networkidle", timeout=10000)
                except Exception:  # noqa: BLE001 - a page still busy after 10 s: typed all the same, the words checked below
                    pass
                for _ in range(3):
                    page.fill("#search", code)
                    if page.input_value("#search") == code:
                        break
                page.press("#search", "Enter")
                page.wait_for_function("c => (document.querySelector('.cards .card') || {}).textContent?.startsWith(c)", arg=code, timeout=20000)

            # ---------------------------------------------------------------- the smoke test: every page once, on a computer and a phone
            if run_section("smoke"):
                smoke(browser, p, app, rich, check)

            # ---------------------------------------------------------------- 1. every page, in each look
            if run_section("1"):
                for theme, size, look in (("light", DESK, "light"), ("dark", DESK, "dark"), ("light", PHONE, "phone")):
                    for addr, heading in PAGES:
                        if not page_wanted(addr):       # a run of some blocks: only their pages
                            continue
                        page = tab(theme, size)
                        open_at(page, addr)
                        txt = page.inner_text(".pgbox")
                        title = page.inner_text(".main .title") if page.locator(".main .title").count() else ""
                        wide = page.evaluate(SIDEWAYS, ".pgbox") if size is PHONE else [0, ""]
                        hue, got = colours(page, theme, ".pgbox > .pg")
                        good = not page.errors and "could not be" not in txt and title == heading and wide[0] <= 1 and hue
                        check(f"{heading} opens ({look})", good, "" if good else f"heading {title!r}, sideways {wide}, colours {got}, console {page.errors[:3]}, text {txt[:100]!r}")
                        page.context.close()
                    for tab_id, label in POPUP_TABS:
                        if not page_wanted(tab_id):
                            continue
                        page = tab(theme, size)
                        open_at(page, f"dashboard?new={tab_id}", ".popup .pgbox > .pg")
                        on = page.locator(".popup .ptab.on").inner_text() if page.locator(".popup .ptab.on").count() else ""
                        txt = page.inner_text(".popup .pgbox")
                        if tab_id == "pack" and txt.startswith("The list is empty"):
                            # with nothing in the list the server refuses a pack (400) and the page says why: that refusal is expected
                            page.errors = [e for e in page.errors if "status of 400" not in e]
                        wide = page.evaluate(SIDEWAYS, ".popup .pgbox") if size is PHONE else [0, ""]
                        hue, got = colours(page, theme, ".popup .pgbox > .pg")
                        good = not page.errors and on == label and "could not be" not in txt and wide[0] <= 1 and hue
                        check(f"New cost > {label} opens ({look})", good, "" if good else f"tab {on!r}, sideways {wide}, colours {got}, console {page.errors[:3]}, text {txt[:100]!r}")
                        page.context.close()
                    if page_wanted("rightcost") or page_wanted("item"):
                        page = tab(theme, size)
                        open_at(page, "rightcost", None)
                        if size is PHONE:
                            # a phone: compact rows first (package E), each with the price, the should-cost, the gap and the verdict, no figure broken
                            page.wait_for_selector(".crows .crow .ccode")
                            page.wait_for_timeout(500)
                            wide = page.evaluate(SIDEWAYS, ".main")
                            rows_ = page.evaluate(CROWS)
                            good = not page.errors and page.locator(".crows .crow").count() == app.n_list() and wide[0] <= 1 and rows_["ok"]
                            check(f"Right cost lists the costings as compact rows on a phone, each with the price, the should-cost, the gap and its verdict ({look})", good,
                                  "" if good else f"{wide} {rows_} {page.errors[:3]}")
                            page.locator(".crows .crow .ctext").first.click()
                        else:
                            page.wait_for_selector(".grid :is(tbody tr, .ag-row) td .code")
                            page.wait_for_timeout(500)
                            wide = page.evaluate(SIDEWAYS, ".main")
                            check(f"Right cost lists the costings ({look})", not page.errors and page.locator(".grid :is(tbody tr, .ag-row)").count() == app.n_list() and wide[0] <= 1, f"{wide} {page.locator('.grid :is(tbody tr, .ag-row)').count()} of {app.n_list()} {page.errors[:3]}")
                            page.locator(".grid :is(tbody tr, .ag-row) td .code").first.click()
                        page.wait_for_selector(".dhead h1")
                        wide = page.evaluate(SIDEWAYS, ".main")
                        check(f"A fabric's page opens ({look})", not page.errors and page.locator(".main .tabs .tab").count() == 4 and wide[0] <= 1, f"{wide} {page.errors[:3]}")
                        page.context.close()

                    if page_wanted("group") or TAGS.block("FE-Purchases-PricePopup"):
                        # stage 2 (web/pages/purchases-*.js), in the shell with no frame: a Fab group opened from Right cost's Fab group column,
                        # the price popup from the same row, the list of Fab groups, Purchase files
                        page = tab(theme, size)
                        # part F1: Right cost's own page lists the fabric list; a purchase's Fab group is found on Purchases > Fab groups
                        open_at(page, "groups", None)
                        page.wait_for_selector(".main .rpt[data-table='groups'] .rctool input.search")
                        page.fill(".main .rpt[data-table='groups'] .rctool input.search", rich["group"])
                        page.press(".main .rpt[data-table='groups'] .rctool input.search", "Enter")
                        link = page.locator(f".main .rpt .grid :is(tbody tr, .ag-row) button.code:has-text('{rich['group']}'), .main .rpt .crow .ccode:has-text('{rich['group']}')").first      # part F3-C: Right cost's table (a phone: its compact rows)
                        link.wait_for()
                        in_cell = link.inner_text()
                        link.click()
                        page.wait_for_function("g => (document.querySelector('.main .dhead h1') || {}).textContent === g", arg=in_cell)
                        page.wait_for_selector(".main .pchart svg circle.dotm")
                        page.wait_for_timeout(400)
                        dots = page.locator(".main .pchart svg circle.dotm").count()
                        wide = page.evaluate(SIDEWAYS, ".main") if size is PHONE else [0, ""]
                        hue, got = stage2_colours(page, theme, ".main", ".main .stile")
                        good = (in_cell == rich["group"] and page.inner_text(".main .dhead h1") == rich["group"] and page.url.endswith("#group/" + rich["group"])
                                and "the last 12 months" in page.inner_text(".main .pbar .pwords")
                                and page.title() == rich["group"] + " - RightPrice" and active_rail(page) == ["purchases"] and dots >= 2          # a phone: the purchase history is in the Account sheet (package E)
                                and rich["code"] in page.inner_text(".main") and not page.errors and wide[0] <= 1 and hue)
                        check(f"Stage 2: a Fab group opens from the list of Fab groups (F0001 ...), its chart drawn and its codes listed ({look})", good,
                              "" if good else f"cell {in_cell!r}, {page.url}, {page.title()!r}, rail {active_rail(page)}, {dots} dots, sideways {wide}, colours {got}, console {page.errors[:3]}")
                        page.locator(f".main button.code[title='Price over time for this code']:has-text('{rich['code']}') >> visible=true").first.click()
                        page.wait_for_selector(".pdialog .pchart svg circle.dotm")
                        page.wait_for_timeout(400)
                        dots = page.locator(".pdialog .pchart svg circle.dotm").count()
                        head = page.inner_text(".pdialog .phead h2")
                        wide = page.evaluate(SIDEWAYS, ".pdialog") if size is PHONE else [0, ""]
                        hue, got = stage2_colours(page, theme, ".pdialog", ".pdialog .stile")
                        page.keyboard.press("Escape")
                        page.wait_for_function("() => !document.querySelector('.pdialog')")
                        good = head == "Price over time: " + rich["code"] and dots >= 2 and page.locator(".pdialog .stile").count() == 0 and not page.errors and wide[0] <= 1 and hue
                        check(f"Stage 2: the price popup opens from the group's code, its chart drawn with the group's other codes, and Escape closes it ({look})", good,
                              "" if good else f"{head!r}, {dots} dots, sideways {wide}, colours {got}, console {page.errors[:3]}")
                        page.context.close()
                    if page_wanted("fab-library"):
                        # the Fab library (web/pages/purchases-fab-library.js): its page, a search, a code's page
                        page = tab(theme, size)
                        open_at(page, "fab-library", None)
                        page.wait_for_selector(".main .rp-lib .stiles")
                        hits = ".main .libfound .crow" if size is PHONE else ".main .libfound .grid :is(tbody tr, .ag-row)"     # part F3-C: Right cost's table (a phone: its compact rows)
                        code_at = ".ccode" if size is PHONE else "button.code"
                        for attempt in range(3):            # (a busy machine can drop the first search's answer, as in section 2-fabric)
                            page.fill(".main .toolbar input.search", rich["code"])
                            page.press(".main .toolbar input.search", "Enter")
                            try:
                                page.wait_for_selector(f"{hits} {code_at}:has-text('{rich['code']}')", timeout=20000 if attempt < 2 else 30000)
                                break
                            except Exception:
                                if attempt == 2:
                                    raise
                        first_hit = page.locator(hits).first.inner_text().strip()          # part F3-C: the row's first cell is its tick box
                        wide = page.evaluate(SIDEWAYS, ".main") if size is PHONE else [0, ""]
                        hue, got = stage2_colours(page, theme, ".main", ".main .stile")
                        good = (page.inner_text(".main .ptitle") == "Purchases" and page.title() == "Fabric list · Purchases - RightPrice" and first_hit.startswith(rich["code"])          # Dec 11 J4
                                and rich["group"] in first_hit and f"{len(made_up.library_rows()):,}" in page.inner_text(".main .stiles") and not page.errors and wide[0] <= 1 and hue)
                        check(f"The Fab library opens, and finds a code with its construction, Fab group and purchases ({look})", good,
                              "" if good else f"{page.title()!r} {first_hit[:200]!r}, sideways {wide}, colours {got}, console {page.errors[:3]}")
                        page.click(f"{hits} {code_at}:has-text('{rich['code']}')")
                        page.wait_for_function("c => (document.querySelector('.main .dhead h1') || {}).textContent === c", arg=rich["code"])
                        page.wait_for_timeout(300)
                        wide = page.evaluate(SIDEWAYS, ".main") if size is PHONE else [0, ""]
                        hue, got = stage2_colours(page, theme, ".main", ".main .stile")
                        good = (page.url.endswith("#fab-library/" + rich["code"]) and page.locator(".main .gfields dt").count() == 26 and rich["group"] in page.inner_text(".main .stiles")
                                and page.title() == rich["code"] + " - RightPrice" and not page.errors and wide[0] <= 1 and hue)
                        check(f"The Fab library: a code's page, its 26 values and its Fab group ({look})", good,
                              "" if good else f"{page.url} {page.locator('.main .gfields dt').count()} values, sideways {wide}, colours {got}, console {page.errors[:3]}")
                        page.context.close()
                    for addr, title, sel in (("groups", "Fab groups", ".main .rpt[data-table='groups'] .rctool"), ("purchase-files", "Purchase files", ".main .kpistrip"),
                                             ("purchase-lines", "Purchase lines", ".main .rpt[data-table='purchase-lines'] .rctool")):
                        if not page_wanted(addr):
                            continue
                        page = tab(theme, size)
                        open_at(page, addr, None)
                        page.wait_for_selector(sel, state="attached")       # on a phone the filters are folded behind "Filters (n)"
                        rows_at = ".main .rpt .crow" if size is PHONE and addr != "purchase-files" else ".main .grid :is(tbody tr, .ag-row)"      # part F3-C: Right cost's table (a phone: its compact rows)
                        page.wait_for_selector(rows_at)
                        page.wait_for_timeout(400)
                        wide = page.evaluate(SIDEWAYS, ".main") if size is PHONE else [0, ""]
                        hue, got = stage2_colours(page, theme, ".main", ".main .stile" if addr != "groups" else None)
                        count_at = ".main .rpt .count" if addr != "purchase-files" else ".main .toolbar .count"            # part F3-C: the table's count (a phone: under its toolbar)
                        # Dec 11 J2/J4 (GP, 12 Dec 2026): a Purchases chip's page is titled Purchases, its browser tab "<chip> · Purchases"
                        on_screen, in_tab = {"groups": ("Purchases", "Fabric group · Purchases"), "purchase-lines": ("Purchases", "Order · Purchases")}.get(addr, (title, title))
                        good = (page.inner_text(".main .ptitle") == on_screen and page.title() == in_tab + " - RightPrice" and not page.errors and wide[0] <= 1 and hue
                                and (page.inner_text(count_at).endswith(f" of {n_groups:,} records") if addr == "groups"
                                     else re.search(r"\d of [\d,]+ records", page.inner_text(count_at)) is not None and page.locator(rows_at).count() >= 10 if addr == "purchase-lines"
                                     else page.locator(".main .grid .upst.done").count() >= 1))
                        check(f"Stage 2: {title} opens ({look})", good, "" if good else f"{page.title()!r}, sideways {wide}, colours {got}, console {page.errors[:3]}")
                        page.context.close()
                frame_pass(tab, open_at, app, rich, check)          # Look v2 frame pass (10 Dec 2026): one left edge, Purchases' tab row, offline

            # ---------------------------------------------------------------- 1b. Right cost made readable (GP's UI review, 30 Nov 2026)
            if run_section("1b"):
                # IA v3 (GP, 9 Dec 2026, part G5-G9): the Costing view at 1366 x 900 (picture 04): every column whole, no sideways scroll,
                # 13 rows on screen; the List view (picture 05): the quote template's columns, the code frozen, asked for only when shown;
                # each view its own column choices; the column choices kept before IA v3 dropped once (GP's answer 13)
                page = tab(size=DESK)
                page.add_init_script("try { localStorage.removeItem('rc-viewsV3'); localStorage.setItem('rc-colOrder', JSON.stringify(['select', 'image', 'code', 'band'])); } catch (e) {}")
                open_at(page, "rightcost", None)
                page.wait_for_selector(".grid :is(tbody tr, .ag-row) td .code")
                page.wait_for_timeout(500)
                page.evaluate("() => { state.shown = 100000; render(); }")         # every row in view drawn
                page.wait_for_function("() => !document.querySelector('.rpag:not([data-drawn])')")          # dec11 C15: AG Grid's table drawn (a moment after the list)
                g = page.evaluate(GRID)
                fit = page.evaluate(RC_FIT)
                COSTING = ["fabric", "cg0", "cg1", "cg2", "cg3", "cg4", "cg5", "cg6", "cg7", "should", "price", "gap_pct", "excess", "band"]
                lead = lambda cols: [c for c in cols if c and c != "rowstatus"]
                check("Right cost's Costing view at 1366 x 900 (IA v3 part G6-G8): Fabric (frozen), the 8 cost groups, Should-cost, Quoted, Gap %, Gap Rs, "
                      "Verdict; every column in full with no sideways scroll; room for 13 rows; no header word and no figure cut (only the Fabric column's "
                      "two lines may end in \"…\"); the cost groups' headers on one aqua band saying \"Cost break-up, Rs per metre\"; the old column order dropped once",
                      lead(g["cols"]) == COSTING and g["pinned"] == ["select", "fabric"] and not g["cut"] and g["wide"] <= 0 and g["sideways"] == 0
                      and fit["fits13"] and not fit["cutHead"] and not fit["cutFig"] and fit["band"] and page.evaluate("localStorage.getItem('rc-colOrder')") is None
                      and not page.errors, f"{lead(g['cols'])} {g['pinned']} {g['cut']} wide {g['wide']} {fit} {page.errors[:3]}")
                again = {"costing": page.evaluate(AG_REDRAW)}
                asked_before = page.evaluate("() => performance.getEntriesByType('resource').some(e => e.name.includes('/api/costs/template'))")
                page.click(".rctool button:has-text('Costing view')")
                in_menu = page.locator(rp_ui.MENU_ITEM).all_inner_texts()
                page.click(".menu :is(button, wa-dropdown-item):has-text('List view')")
                page.wait_for_function("() => !!document.querySelector('.grid :is(th, .ag-header-cell)[data-col=\"t:Description\"]') && Object.keys(rcTpl.data || {}).length > 0 && !document.querySelector('.grid :is(tbody tr, .ag-row).skel')")
                page.wait_for_timeout(300)
                g2 = page.evaluate(GRID)
                asked_after = page.evaluate("() => performance.getEntriesByType('resource').some(e => e.name.includes('/api/costs/template'))")
                tpl = page.evaluate("() => { const i = [...document.querySelectorAll('.grid :is(thead th, .ag-header-cell)')].findIndex(t => t.dataset.col === 't:Description'); return [...document.querySelectorAll('.grid :is(tbody tr, .ag-row)')].filter(tr => (tr.cells || tr.querySelectorAll('.ag-cell'))[i] && (tr.cells || tr.querySelectorAll('.ag-cell'))[i].textContent.trim()).length; }")
                check("Right cost's view menu (picture 05): Costing view, List view, then the saved views; List view: the fabric code frozen, then the quote "
                      "template's columns in its order, then the 8 cost groups, Should-cost, Should-cost + freight, Quoted, Gap %, Gap Rs and Verdict; "
                      "it scrolls sideways; the template's values asked for only once List view is shown",
                      in_menu[:2] == ["Costing view", "List view"] and lead(g2["cols"])[:3] == ["code", "t:Description", "t:Supplier"]
                      and lead(g2["cols"])[-7:] == ["cg7", "should", "should_delivered", "price", "gap_pct", "excess", "band"] and g2["pinned"] == ["select", "code"]
                      and g2["wide"] > 0 and not asked_before and asked_after and tpl > 0 and not page.errors, f"{in_menu} {lead(g2['cols'])[:5]} {lead(g2['cols'])[-7:]} {g2['pinned']} {asked_before} {asked_after} {tpl}")
                page.evaluate("document.querySelector(':is(.gridscroll, .ag-grid-viewport)').scrollLeft = 100000")
                page.wait_for_timeout(200)
                g3 = page.evaluate(GRID)
                check("Right cost's List view scrolled to the far right: the fabric code stays where it was", g3["code"] == g2["code"], f"{g2['code']} -> {g3['code']}")
                page.evaluate("document.querySelector(':is(.gridscroll, .ag-grid-viewport)').scrollLeft = 0")
                again["list"] = page.evaluate(AG_REDRAW)
                check("Right cost's table drawn again in place (Costing view and List view, 1366 x 900): a row ticked then unticked loses \"picked\"; "
                      "no verdict cut (\"Ask break-up, above range\" whole, on two lines); a cut cell found, its hover text gone after a "
                      "drawing; each heading with help keeps its own name, the help its description",
                      all(a["picked"] == [1, 0] and not a["cut"] and "Ask break-up, above range" in a["words"] and a["tip"] == [True, True]
                          and a["help"] > 0 and a["labelled"] == 0 and a["helpless"] == 0 for a in again.values()) and not page.errors,
                      f"{again} {page.errors[:3]}")
                # each view its own column choices: Description unticked in List view stays unticked there (and after a reload), the
                # Costing view untouched; Reset to default brings it back
                page.click(".colside button")
                page.locator(".colpanel label", has_text="Description").first.locator("input").uncheck()
                page.wait_for_function("() => !document.querySelector('.grid :is(th, .ag-header-cell)[data-col=\"t:Description\"]')")
                page.keyboard.press("Escape")
                page.evaluate("() => rcPickView('costing')")
                page.wait_for_function("() => !!document.querySelector('.grid :is(th, .ag-header-cell)[data-col=fabric]')")
                costing_again = lead(page.evaluate(GRID)["cols"])
                open_at(page, "rightcost", None)
                page.wait_for_selector(".grid :is(tbody tr, .ag-row) td .code")
                page.evaluate("() => rcPickView('list')")
                page.wait_for_function("() => !!document.querySelector('.grid :is(th, .ag-header-cell)[data-col=\"t:Supplier\"]')")
                kept = page.locator(".grid :is(th, .ag-header-cell)[data-col='t:Description']").count()
                page.click(".colside button")
                page.click(".colpanel button:has-text('Reset to default')")
                page.wait_for_function("() => !!document.querySelector('.grid :is(th, .ag-header-cell)[data-col=\"t:Description\"]')")
                page.keyboard.press("Escape")
                check("Right cost: each view keeps its own column choices (a column unticked in List view stays so after a reload; the Costing view "
                      "untouched); Reset to default brings it back",
                      costing_again == COSTING and kept == 0 and not page.errors, f"{costing_again} {kept} {page.errors[:3]}")
                page.evaluate("() => rcPickView('costing')")
                page.wait_for_function("() => !!document.querySelector('.grid :is(th, .ag-header-cell)[data-col=fabric]')")
                # GP, 7 Dec 2026: a filter value no row has is dropped from the reader's own saved search, never from a built-in
                # view (CONFIG.modules.costs.savedSearches): one no row matches shows 0 records
                views = page.evaluate("""async () => {
                    const f = { supplier: ['No such mill (made up)'] }, mine = { name: 'Mine, made up', filters: JSON.parse(JSON.stringify(f)) };
                    const built = { name: 'Built-in, made up', filters: JSON.parse(JSON.stringify(f)) };
                    const settle = () => new Promise(r => setTimeout(r, 900));
                    applySaved(mine); await settle();
                    const own = { filters: Object.keys(state.filters), n: filtered().length, all: state.rows.filter(r => state.cls === '*' || r.source === state.cls).length };
                    CONFIG.modules.costs.savedSearches.push(built);
                    try { applySaved(built); await settle(); } finally { CONFIG.modules.costs.savedSearches.pop(); }
                    const b = { filters: state.filters.supplier || null, n: filtered().length, count: (document.querySelector('.rctool .count') || {}).textContent || '' };
                    applySaved(CONFIG.modules.costs.savedSearches[0]); await settle();
                    return { own, b }; }""")
                check("Right cost's saved searches: a filter value no row has is dropped from the reader's own saved search (every row shown), "
                      "never from a built-in view, which keeps it and shows 0 records",
                      views["own"]["filters"] == [] and views["own"]["n"] == views["own"]["all"] > 0 and views["b"]["filters"] == ["No such mill (made up)"]
                      and views["b"]["n"] == 0 and not page.errors, str(views)[:400])
                # a cell edited, then the edit discarded: the cell loses "changed" (the grid kept, the cell drawn again in place)
                page.click(".colside button")
                page.locator(".colpanel label", has_text="Remarks").first.locator("input").check()
                page.keyboard.press("Escape")
                rem = ".rpag .ag-row[row-index='0'] .ag-cell[col-id=remarks]"
                page.wait_for_selector(rem)
                page.evaluate(f"() => document.querySelector(\"{rem} td\").click()")
                page.fill(f"{rem} input", "Made-up note")
                page.evaluate(f"() => document.querySelector(\"{rem} input\").blur()")
                page.wait_for_selector(".rpag .ag-cell.changed")
                edited = page.locator(".rpag .ag-cell.changed").count()
                page.locator("button:has-text('Discard')").first.click()
                page.wait_for_function("() => !Object.keys(state.pending).length && !document.querySelector('.rpag:not([data-drawn])')")
                page.wait_for_timeout(300)
                left = page.locator(".rpag .ag-cell.changed").count()
                check("Right cost: a Remarks cell edited shows as changed; the edit discarded, the cell loses \"changed\"",
                      edited == 1 and left == 0 and not page.errors, f"{edited} {left} {page.errors[:3]}")
                page.click(".colside button")
                page.locator(".colpanel label", has_text="Remarks").first.locator("input").uncheck()
                page.keyboard.press("Escape")
                open_at(page, "suppliers", None)            # part F1: the Suppliers tab is Purchases > Supplier now
                page.wait_for_selector(".suptab :is(tbody, .ag-row) td[data-col=name] .code")
                # part F3-C: Right cost's table (the tick column first; a header's two lines, the band bar's words, checked whole too)
                SUP = """() => ({ heads: [...document.querySelectorAll('.suptab :is(thead th, .ag-header-cell)[data-col]')].map(t => t.textContent.replace(/[▲▼]/g, '').trim()),
                    cut: [...document.querySelectorAll('.suptab :is(th, .ag-header-cell), .suptab td, .suptab .rpag-in, .suptab td .code, .suptab :is(th, .ag-header-cell) .hl, .suptab .bb-words > span')].filter(e => e.scrollWidth > e.clientWidth + 1 || e.scrollHeight > e.clientHeight + 1).map(e => e.textContent.slice(0, 30)),
                    metres: [...document.querySelectorAll('.suptab :is(tbody, .ag-row) td[data-col=metres]')].map(td => Number(td.textContent.replace(/,/g, ''))),
                    sideways: document.documentElement.scrollWidth - innerWidth })"""
                sup = page.evaluate(SUP)
                page.click(".suptab :is(thead th, .ag-header-cell)[data-col=metres]")
                page.wait_for_function("() => document.querySelector('.suptab :is(th, .ag-header-cell)[data-col=metres]').getAttribute('aria-sort') && supList.L.loaded && !supList.L.loading && !document.querySelector('.suptab tr.skel, .rpag.suptab:not([data-drawn])')")
                sup2 = page.evaluate(SUP)
                check("Purchases > Supplier at 1280 px (moved from Right cost's Suppliers tab, part F1): Purchases' tabs with Supplier lit, a header for "
                      "every column, nothing cut short (names and headers whole), and a click on Metres sorts the rows by it",
                      all(sup["heads"]) and 12 <= len(sup["heads"]) <= 16 and not sup["cut"] and sup2["metres"] == sorted(sup2["metres"], reverse=True)
                      and page.locator(".purchtabs .tab.on", has_text="Supplier").count() == 1 and sup["sideways"] == 0 and not page.errors, f"{sup['heads']} {sup['cut'][:5]}")
                # the recheck of 2 Dec 2026: on every row the gap follows from the paid and should-cost beside it (the same costed metres)
                gaps = page.evaluate("""() => { const hd = [...document.querySelectorAll('.suptab :is(thead th, .ag-header-cell)')].map(t => t.textContent.trim());
                    const at = w => hd.findIndex(t => t.startsWith(w)), num = t => Number(String(t).replace(/,/g, '').replace('\u2212', '-').replace(/[^0-9.+-]/g, ''));
                    return [...document.querySelectorAll('.suptab :is(tbody tr, .ag-row)')].map(tr => [(tr.cells || tr.querySelectorAll('.ag-cell'))[at('Paid Rs/m')].textContent, (tr.cells || tr.querySelectorAll('.ag-cell'))[at('Should-cost Rs/m')].textContent, (tr.cells || tr.querySelectorAll('.ag-cell'))[at('Average gap')].textContent])
                      .filter(([p, s_, g]) => /[0-9]/.test(s_) && /[0-9]/.test(g)).map(([p, s_, g]) => [num(p), num(s_), num(g)]); }""")
                bad_gap = [g for g in gaps if abs((g[0] / g[1] - 1) * 100 - g[2]) > 0.051]
                check("Purchases > Supplier (recheck): on every row the average gap is the paid against the should-cost beside it, on the same costed metres",
                      bool(gaps) and not bad_gap, f"{len(gaps)} rows, off: {bad_gap[:5]}")
                page.context.close()
                # phones: cards first; the toolbar one row; the list freezes only the code, has no Image column, Columns is in the
                # menu, the page scrolls with the header row pinned; the Suppliers tab as cards
                for dev in ("iPhone SE", "iPhone 13", "Pixel 7"):
                    ctx = browser.new_context(**p.devices[dev])
                    ctx.add_init_script(INIT + "\n" + DETAILED)
                    page = ctx.new_page()
                    page.errors = []
                    page.on("console", lambda m: page.errors.append(m.text) if m.type == "error" and not any(x in (m.text + str(m.location)) for x in IGNORE) else None)
                    page.on("pageerror", lambda e: page.errors.append(str(e)))
                    page.set_default_timeout(30000)
                    open_at(page, "rightcost", None)
                    page.wait_for_selector(".cards .card .code")
                    page.wait_for_timeout(500)
                    cards = page.evaluate(CARDS)
                    bar = page.evaluate("""() => { const t = document.querySelector('.rctool'), r = t.getBoundingClientRect(), s = t.querySelector('.search').getBoundingClientRect(), b = t.querySelector('.sfbtn').getBoundingClientRect();
                        return [Math.round(r.height), Math.round(s.width), Math.abs(s.top - b.top) < 8, !document.querySelector('.colside')] }""")
                    check(f"Right cost on {dev}: cards first, each with the price, the should-cost, the gap and its verdict, inside the screen, no figure broken over "
                          f"two lines; the toolbar one row (the search and Sort and filter); the page not scrolling sideways",
                          page.locator(".cards .card").count() == app.n_list() and cards["broken"] == 0 and cards["inside"] and bar[0] < 60 and bar[1] >= 60 and bar[2] and bar[3]
                          and all(c[0] in ("Paid Rs/m", "Quoted Rs/m") and c[1] in ("Should-cost", "Should-cost + freight") and c[2] == "Gap %" and c[3] in ("Overpaid, Rs total", "Gap Rs, total", "Gap Rs, total (quote)") and c[4] for c in cards["labels"])
                          and page.evaluate("document.documentElement.scrollWidth === innerWidth"), f"{cards} {bar}")
                    to_list(page)
                    page.wait_for_selector(".grid :is(tbody tr, .ag-row) td .code")
                    page.click(".rctool button[aria-label='More']")
                    in_menu = page.locator(rp_ui.MENU_ITEM, has_text="Columns").count()
                    page.keyboard.press("Escape")
                    page.mouse.wheel(0, 700)
                    page.wait_for_timeout(400)
                    gp = page.evaluate("""() => ({ y: scrollY, head: Math.round(document.querySelector('.gridhead').getBoundingClientRect().top), bar: [Math.round(document.querySelector('.rctool').getBoundingClientRect().top), Math.round(document.querySelector('.rctool').getBoundingClientRect().bottom)], title: Math.round(document.querySelector('.main .title').getBoundingClientRect().bottom),
                        pinned: [...document.querySelectorAll('.gridhead :is(th.pin, .ag-grid-pinned-left-cells .ag-header-cell)')].map(t => t.dataset.col), image: !!document.querySelector('.grid :is(th, .ag-header-cell)[data-col=image]'),
                        sideways: document.documentElement.scrollWidth - innerWidth })""")
                    check(f"Right cost on {dev}, the list: only the fabric (its code) frozen, no Image column, Columns in the menu; the whole page scrolls (the title "
                          f"goes off the top) with the one-row toolbar pinned at the top and the table's header row pinned under it",
                          gp["pinned"] in (["code"], ["fabric"]) and not gp["image"] and in_menu == 1 and gp["y"] > 300 and gp["bar"][0] == 0 and abs(gp["head"] - gp["bar"][1]) <= 8 and gp["title"] < 0 and gp["sideways"] == 0, str(gp))
                    page.evaluate("scrollTo(0, 0)")
                    open_at(page, "suppliers", None)
                    page.wait_for_selector(".rpt[data-table=suppliers] .crow")          # part F3-C: Right cost's compact rows (⋮ Rows > Detailed: its cards)
                    sc = page.evaluate("""() => [...document.querySelectorAll('.rpt[data-table=suppliers] .crow')].slice(0, 20).map(c => [c.querySelector('.ccode') ? c.querySelector('.ccode').textContent : '',
                        [...c.querySelectorAll('.cf small')].map(s => s.textContent).join('|'), /Push(, firm)? \\d/.test(c.textContent), /\\d m$/.test((c.querySelector('.csup2') || {}).textContent || ''), c.getBoundingClientRect().right <= innerWidth])""")
                    check(f"Purchases > Supplier on {dev}: a card per supplier with its name, metres, average paid against should-cost and its Push count",
                          sc and all(c[0] and c[1].startswith("Paid Rs/m|Should-cost") and c[2] and c[3] and c[4] for c in sc)
                          and page.evaluate("document.documentElement.scrollWidth === innerWidth") and not page.errors, f"{sc[:3]} {page.errors[:3]}")
                    ctx.close()

            # ---------------------------------------------------------------- 1c. Right cost after the cold reviews of package A (30 Nov 2026)
            if run_section("1c"):
                # desktop: header sorts name what they sort and start largest first on figures; the toolbar wraps rather than
                # spill; Filters' Apply asks nothing (Save this search is a link); a search finding nothing offers filters; the
                # supplier links to its page; the selection bar's sum, its tick and the room under the list; the fabric list in
                # the address and its empty state; the Columns panel's title and Reset stay in view; Gap Rs is "(total)"
                page = device({"width": 1280, "height": 720})
                open_at(page, "rightcost", None)
                page.wait_for_selector(".grid :is(tbody tr, .ag-row) td .code")
                # IA v3 (part G6): the Costing view's other columns are in the Columns panel, unticked: Weave, Metres and Supplier ticked here
                page.evaluate("() => { ['weave', 'metres', 'supplier'].forEach(c => state.colShown.add(c)); render(); }")
                page.wait_for_selector(".grid :is(th, .ag-header-cell)[data-col=weave]")
                page.evaluate("document.querySelector(':is(.gridscroll, .ag-grid-viewport)').scrollLeft = 100000")
                page.click(".grid :is(th, .ag-header-cell)[data-col=weave]")
                page.wait_for_timeout(500)
                weave_label = page.inner_text(".rctool button[aria-label^='Sort by']").replace("▾", "").strip()
                page.click(".grid :is(th, .ag-header-cell)[data-col=metres]")
                page.wait_for_timeout(500)
                metres_dir = page.evaluate("state.sort")
                route = page.evaluate("state.rows.find(r => r.route).route")
                page.fill("#search", route.lower() + " qqzzqq")
                page.press("#search", "Enter")
                page.wait_for_selector(".main .empty .offers button")
                offers = page.locator(".main .empty .offers button").all_inner_texts()
                spill = page.evaluate("() => { const t = document.querySelector('.rctool').getBoundingClientRect(); return [...document.querySelectorAll('.rctool > *')].filter(e => e.getBoundingClientRect().right > t.right + 1).length }")
                save_over_none = page.locator(".chips .chiplink").count()
                page.locator(".main .empty .offers button", has_text=f"Process = {route}").click()          # "Route" until Stage 4 (GP, 16 Dec 2026)
                page.wait_for_selector(".grid :is(tbody tr, .ag-row) td .code")
                page.click(".rctool button[aria-label=Filters]")
                page.click("#drawer button:has-text('Apply')")
                page.wait_for_timeout(900)
                asked = page.locator(".scrim .dialog").count()
                link = page.locator(".chips .chiplink", has_text="Save this search").count()
                check("Right cost at 1280 px: a header click names its column in the sort (\"Weave\", not a key) and sorts figures largest first; a search finding "
                      "nothing offers the filters whose values hold its words; the toolbar keeps everything inside it; Apply in Filters asks nothing and "
                      "\"Save this search\" is offered as a link",
                      weave_label == "Weave" and metres_dir == {"field": "metres", "dir": "desc"} and any(o.startswith(f"Process = {route}") for o in offers) and spill == 0
                      and asked == 0 and link == 1 and save_over_none == 0 and page.locator(".chips .chip", has_text=f"Process: {route}").count() == 1,
                      f"{weave_label!r} {metres_dir} {offers[:4]} spill {spill} asked {asked} link {link}")
                page.locator(".grid :is(tbody tr, .ag-row) td .cb").nth(0).check()
                page.locator(".grid :is(tbody tr, .ag-row) td .cb").nth(1).check()
                sel = page.evaluate("""() => { const b = document.querySelector('#selbar'), c = b.querySelector('.clear').getBoundingClientRect(), rows = [...document.querySelectorAll('.grid :is(tbody tr, .ag-row)')].slice(0, 2);
                    return [b.querySelector('.selsum') ? b.querySelector('.selsum').textContent : '', Math.round(c.width), Math.round(c.height), b.querySelector('.clear .box').textContent,
                            parseFloat(getComputedStyle(document.querySelector('.main')).paddingBottom), document.querySelector('.grid :is(thead, .ag-header) .cb').indeterminate || document.querySelector('.grid :is(thead, .ag-header) .cb').checked] }""")
                picked = page.evaluate("() => state.rows.filter(r => state.selection.has(keyOf(r)))")
                want_gap = "Gap Rs " + f"{round(sum(r['excess'] for r in picked if r['excess'] is not None)):,}".replace("-", "−")
                check("Right cost: the selection bar shows the selection's total gap and metres, its Clear is a tick in a 44 px target, the list's own box shows "
                      "the selection, and the page leaves room under the list for the bar",
                      sel[0].startswith("Gap Rs") and " m" in sel[0] and sel[1] >= 44 and sel[2] >= 44 and sel[3] == "✓" and sel[4] >= 80 and sel[5]
                      and (len(picked) != 2 or abs(int(sel[0].split("·")[0].replace("Gap Rs", "").replace(",", "").replace("−", "-").strip()) - round(sum(r["excess"] for r in picked if r["excess"] is not None))) <= 1),
                      f"{sel} want {want_gap}")
                page.click("#selbar .clear")
                heads = page.evaluate("() => [...document.querySelectorAll('.grid :is(thead th, .ag-header-cell)')].map(t => t.textContent.replace(/[▲▼▾]/g, '').trim())")
                mill = page.locator(".grid :is(tbody tr, .ag-row) td .code.mill").first
                mill.click()
                page.wait_for_selector(".dhead h1")
                check("Right cost: the supplier in a row opens its supplier page; Gap Rs is headed \"Gap Rs (total)\"",
                      "#supplier/" in page.url and "Gap Rs (total)" in heads, f"{page.url} {heads[:8]}")
                open_at(page, "rightcost", None)
                page.wait_for_selector(".grid :is(tbody tr, .ag-row) td .code")
                old_addr = {}
                for a_ in ("rightcost/purchase-orders", "rightcost/fabric-list"):
                    open_at(page, a_, None)
                    page.wait_for_selector(".grid :is(tbody tr, .ag-row) td .code")
                    old_addr[a_] = page.evaluate("[state.cls, state.rows.every(r => r.source === 'Fabric list')]")
                check("Right cost lists the fabric list (part F1: the purchases are read on Purchases); an old address (#rightcost/purchase-orders, "
                      "#rightcost/fabric-list) opens it", all(v == ["Fabric list", True] for v in old_addr.values()) and not page.errors, f"{old_addr} {page.errors[:3]}")
                open_at(page, "rightcost", None)
                page.wait_for_selector(".grid :is(tbody tr, .ag-row) td .code")
                page.click(".colside button")
                cp = page.evaluate("""() => { const p = document.querySelector('.colpanel').getBoundingClientRect(), f = document.querySelector('.colpanel .cpfoot').getBoundingClientRect(), h = document.querySelector('.colpanel .cphead').getBoundingClientRect();
                    return [h.top >= p.top - 1, f.bottom <= Math.min(p.bottom, innerHeight) + 1, document.querySelector('.colpanel .cplist').scrollHeight > document.querySelector('.colpanel .cplist').clientHeight] }""")
                check("Right cost at 1280 x 720: the Columns panel keeps its title and Reset to default in view while its list scrolls", cp[0] and cp[1], str(cp))
                # a fabric's page: price and should-cost first, the verdict's range in rupees and the Fab group's price range named apart; supplier and
                # Fab group linked
                po_all = [r for r in app.costs() if r["source"] == "Purchase orders"]      # a purchase's own page (#item/Purchase orders|code, part F1)
                code = next(r for r in po_all if r.get("fab_group") and r.get("range") and r.get("price"))["code"]
                open_at(page, "item/" + urllib.parse.quote("Purchase orders|" + code), None)
                page.wait_for_selector(".form2 .f")
                page.wait_for_function("() => [...document.querySelectorAll('.form2 .f')].some(f => /Fab group price range/.test(f.textContent) && /Rs \\d|Too few/.test(f.textContent))")
                f = page.locator(".form2 .f").all_inner_texts()
                labels = [x.split("\n")[0].strip() for x in f]
                verdict = next((x for x in f if x.startswith("Verdict (range against should-cost)")), "")
                check("A fabric's page: Paid and Should-cost come first (after the code and source), the verdict gives its range against should-cost in rupees "
                      "(\"fair from Rs\"), the Fab group price range is shown apart under its own name, and the supplier and the Fab group (\"Similar fabrics\", Stage 4) are links",
                      labels[2:6] == ["Fabric code", "Source", "Price paid Rs/m", "Should-cost Rs/m"] and "fair from Rs" in verdict and "Fab group price range" in labels
                      and page.locator(".form2 .f", has_text="Supplier").locator("button.code").count() == 1 and page.locator(".form2 .f", has_text="Similar fabrics").locator("button.code").count() >= 1
                      and not page.errors, f"{labels[:8]} {verdict!r} {page.errors[:3]}")
                # GP's decision of 30 Nov 2026: a purchase order whose PLM pattern says print, costed as Printed, says why on its page
                pcode = next((r["code"] for r in po_all if r.get("route_note")), None)
                if pcode:
                    open_at(page, "item/" + urllib.parse.quote("Purchase orders|" + pcode), None)
                    page.wait_for_selector(".form2 .f")
                route_f = next((x for x in page.locator(".form2 .f").all_inner_texts() if x.startswith("Process")), "") if pcode else ""          # "Route" until Stage 4
                check("A purchase order whose PLM pattern says print is costed with printing and its page says why (\"Costed as Printed: the order's pattern is ...\")",
                      bool(pcode) and re.search(r"Costed as (Printed|Yarn Dyed with printing): the order's pattern is", route_f) is not None and not page.errors, f"{pcode} {route_f!r} {page.errors[:3]}")
                # the cold review of 9aa559a: the list's route cell is marked (Printed*, Yarn Dyed + print) with the reason as its title; a Yarn Dyed
                # print's Costing tab gives "Printing (Rotary)" its own line; its Pattern shows the PLM's beside the one costed
                ycode = next((r["code"] for r in po_all if r.get("route_note") and r.get("route") == "Yarn Dyed" and r.get("print_line")), None)
                marks = page.evaluate("""rows => { const p = rows.find(r => r.route_note && r.route === 'Printed'), y = rows.find(r => r.route_note && r.route === 'Yarn Dyed');
                    const td = r => r ? cellFor(r, { id: 'route' }, () => '', () => null) : null;
                    return [p && td(p).textContent, p && td(p).title === p.route_note, y && td(y).textContent] }""", [r for r in po_all if r.get("route_note")])
                ytext, ypat = "", ""
                if ycode:
                    open_at(page, "item/" + urllib.parse.quote("Purchase orders|" + ycode), None)
                    page.wait_for_selector(".form2 .f")
                    ypat = next((x for x in page.locator(".form2 .f").all_inner_texts() if x.startswith("Pattern")), "")
                    page.locator(".main .tab", has_text="Costing").first.click(); page.wait_for_selector(".main .empty, .buckets .bk")
                    ytext = page.inner_text(".main")          # recheck 4: a code costed on another route than its own shows no should-cost
                check("A purchase order costed with printing is marked in the list's Route cell (\"Printed*\", \"Yarn Dyed + print\") with the reason on hover; a "
                      "Yarn Dyed print's Costing tab says it is not reliable (the data conflict) and shows no should-cost (recheck 4)",
                      marks[0] == "Printed*" and marks[1] is True and (marks[2] in (None, "Yarn Dyed + print")) and bool(ycode) and "Not reliable (data conflict)" in ytext
                      and "Printing (Rotary)" not in ytext and not page.errors,
                      f"{marks} {ycode} {ytext[:200]!r} {ypat!r} {page.errors[:3]}")
                page.context.close()
                # the supplier list's Rs paid above range (Push) adds up to what rules/supplier.py counts (Purchases > Supplier, part F1)
                page = device({"width": 1280, "height": 800})
                open_at(page, "suppliers", None)
                page.wait_for_selector(".suptab :is(tbody, .ag-row) td[data-col=name] .code")
                col = page.evaluate("() => [...document.querySelectorAll('.suptab :is(thead th, .ag-header-cell)')].findIndex(t => /above range \\(Push, firm\\)/.test(t.textContent))")
                tab_rs = page.evaluate("i => [...document.querySelectorAll('.suptab :is(tbody tr, .ag-row)')].map(r => Number((r.cells || r.querySelectorAll('.ag-cell'))[i].textContent.replace(/,/g, '')))", col)
                api_rs = [x["bought_above_range"] for x in app.api("/api/suppliers")["suppliers"]]      # the Purchase orders view: purchases, firm verdicts
                sup_heads = page.evaluate("() => [...document.querySelectorAll('.suptab :is(thead th, .ag-header-cell)')].map(t => t.textContent.replace(/[▲▼]/g, '').trim())")
                check("Purchases > Supplier (Right cost's Suppliers tab until part F1): a sortable \"Rs paid above range (Push, firm)\" column, adding up to the supplier list's own figure; \"Average gap %\"; "
                      "the verdicts named as in the Items tab (Push, Ask break-up, above range, Ask break-up)",
                      col > 0 and abs(sum(tab_rs) - sum(api_rs)) <= len(api_rs) and "Average gap %" in sup_heads
                      and all(x in sup_heads for x in ("Push, firm", "Ask break-up, above range", "Ask break-up")), f"{col} {sum(tab_rs)} {sum(api_rs)} {sup_heads}")
                page.context.close()
                # the second review (30 Nov 2026): the two ranges named apart on the supplier page, its questions and the Fab group page
                # ("usual range" gone); the supplier page and the Suppliers tab agree on the rupees above the range; a search finds a
                # Fab group; a price below the range says so; the supplier styled as a link; the Suppliers table whole at 1280 px
                page = device({"width": 1280, "height": 800})
                open_at(page, "rightcost", None)
                page.wait_for_selector(".grid :is(tbody tr, .ag-row) td .code")
                facts = page.evaluate("""() => { const po = state.rows.filter(r => r.price && r.should && r.range);
                    const below = po.find(r => r.price < r.should * (1 + r.range[0] / 100) - 0.01 && r.band !== 'Check quote');
                    return { group: (state.rows.find(r => r.fab_group) || {}).fab_group || null, below: below ? below.code : null,
                      link: [getComputedStyle(document.querySelector('.grid td .code.mill')).color, getComputedStyle(document.querySelector('.grid td[data-col], .grid td .code:not(.mill)')).color] } }""")
                by_group = 1
                if facts["group"]:              # a fabric-list row's Fab group (part F1: Right cost lists the fabric list)
                    page.fill("#search", facts["group"])
                    page.press("#search", "Enter")
                    page.wait_for_timeout(700)
                    by_group = page.locator(".grid :is(tbody tr, .ag-row)").count()
                sups_ = app.api("/api/suppliers")["suppliers"]
                facts["mill"] = max(sups_, key=lambda x: (x["bought_above_range"], x["bought"]))["key"]
                facts["group"] = facts["group"] or next(r["fab_group"] for r in app.costs() if r["source"] == "Purchase orders" and r.get("fab_group"))
                below_ok = True
                if facts["below"]:
                    page.fill("#search", facts["below"])
                    page.press("#search", "Enter")
                    page.wait_for_timeout(500)
                    page.evaluate("() => setView('card')")
                    page.wait_for_selector(".cards .card")
                    below_ok = "below range" in page.inner_text(".cards .card") and "check the spec or the should-cost" in page.inner_text(".cards .card")
                    page.evaluate("() => setView('list')")
                open_at(page, "suppliers", None)
                page.wait_for_selector(".suptab :is(tbody, .ag-row) td[data-col=name] .code")
                whole = page.evaluate("() => document.documentElement.scrollWidth <= innerWidth + 1 && !!document.querySelector('.rpt[data-table=suppliers] :is(.gridscroll, .ag-grid-viewport)')")     # its own box scrolls (14 columns, part F1)
                check("Right cost at 1280 px: a Fab group code finds its fabrics; a price below the range says \"below range: check the spec or the should-cost\"; "
                      "the supplier is coloured as a link; the supplier list (Purchases > Supplier) scrolls in its own box, the page not sideways",
                      by_group >= 1 and below_ok and facts["link"][0] == facts["link"][1] and whole, f"{facts} {by_group} {below_ok} {whole}")
                sp = app.api(f"/api/supplier?mill={urllib.parse.quote(facts['mill'])}")
                listed = next((x for x in app.api("/api/suppliers")["suppliers"] if x["key"] == facts["mill"]), {})
                side_sum = sum(sp[k]["above_range"] + sp[k]["agreed_above_range"] for k in ("bought", "quoted"))
                open_at(page, "supplier/" + urllib.parse.quote(facts["mill"]), None)
                page.wait_for_selector(".main .stiles")
                sup_text = page.text_content(".main")
                open_at(page, "group/" + facts["group"], None)
                page.wait_for_selector(".main .stiles")
                page.wait_for_timeout(500)
                grp_text = page.text_content(".main")
                check("The supplier page and its questions say \"range against should-cost\", the Fab group page \"Fab group price range\" (its median and the "
                      "percentages either side), and neither says \"usual range\"; the supplier page's rupees above the range agree with the Suppliers tab's",
                      "usual range" not in sup_text.lower() and "range against should-cost" in sup_text and "usual range" not in grp_text.lower() and "Fab group price range" in grp_text
                      and ("round the median" in grp_text or "needs at least" in grp_text) and abs(side_sum - listed.get("above_range", -99)) <= 1 and not page.errors,
                      f"{facts['mill']} {side_sum} {listed.get('above_range')} {[l for l in (sup_text + grp_text).splitlines() if 'usual range' in l.lower()][:3]}")
                page.context.close()
                # phones and landscape phones: the phone layout up to 700 px wide or under 500 px high; cards open their fabric and carry the Fab
                # group, metres, the order month and the range in rupees; the first card high on the screen; the toolbar pinned, its search at 16 px;
                # the selection bar inside the screen with 44 px targets; touch targets on the tabs and toolbar; a narrow frozen code
                for dev in ("iPhone SE", "iPhone 13", "iPhone 13 landscape", "Pixel 7 landscape"):
                    page = device(dev)
                    open_at(page, "rightcost", None)
                    page.wait_for_selector(".cards .card .code")
                    page.wait_for_timeout(400)
                    land = "landscape" in dev
                    c0 = page.evaluate("""() => { const c = document.querySelector('.cards .card'), t = document.querySelector('.rctool');
                        return { top: Math.round(c.getBoundingClientRect().top), h: innerHeight, fab: !!(document.querySelector('.main .fab') || {}).offsetParent, fg: !!c.querySelector('.fgcell'),
                          meta: (c.querySelector('.fig.meta') || {}).textContent || '', range: (c.querySelector('.fig.range') || {}).textContent || '', desc: !!c.querySelector('.desc2'),
                          font: getComputedStyle(document.querySelector('#search')).fontSize, ph: document.querySelector('#search').placeholder,
                          small: [...t.querySelectorAll('button, input')].filter(e => e.getBoundingClientRect().height < 44).length,
                          tabs: [...document.querySelectorAll('.main .tabs .tab')].every(e => e.getBoundingClientRect().height >= 44),
                          ck: Math.round(c.querySelector('.ck').getBoundingClientRect().width), labels: Math.min(...[...c.querySelectorAll('.mv small, .fgline small')].map(s => parseFloat(getComputedStyle(s).fontSize))),
                          links: [...c.querySelectorAll('.csup .code, .fgline .code, .fgline .pib')].map(e => Math.round(Math.min(e.getBoundingClientRect().height, e.getBoundingClientRect().width))) } }""")
                    page.mouse.wheel(0, 1500)
                    page.wait_for_timeout(400)
                    pinned = page.evaluate("[Math.round(document.querySelector('.rctool').getBoundingClientRect().top), scrollY, document.documentElement.scrollHeight > innerHeight]")
                    po_cards = page.evaluate("state.rows.some(r => r.source === 'Purchase orders')")      # part F1: the fabric list's cards (no Fab group or order month)
                    n_cards = page.locator(".cards .card").count()          # the fixture's every fabric-list row is a card (the cold review of 2 Dec 2026)
                    good = (n_cards == app.n_list() and n_cards >= 24 and c0["top"] <= (220 if land else 300) and c0["fab"] and (c0["fg"] or not po_cards) and " m" in c0["meta"] and ("order month" in c0["meta"] or not po_cards) and c0["desc"]
                            and ("fair up to Rs" in c0["range"] or "fair from Rs" in c0["range"] or page.locator(".chips .working").count()) and c0["links"] and min(c0["links"]) >= 44 and c0["font"] == "16px" and c0["ph"] == "Search" and c0["small"] == 0 and c0["tabs"]
                            and c0["ck"] >= 44 and c0["labels"] >= 12 and (pinned[0] < 0 if land else pinned[0] == 0) and pinned[1] > 500 and pinned[2] and page.evaluate("document.documentElement.scrollWidth === innerWidth"))
                    check(f"Right cost on {dev}: the phone layout (cards, the whole page scrolling), the first card high on the screen with New cost on the tab row (IA v3 C10), each card "
                          f"with its Fab group, metres, order month, a two-line description and the range in rupees; the toolbar pinned (scrolling away on a landscape "
                          f"phone's short screen), its search 16 px; 44 px targets, the card's links and chart button included; "
                          f"labels 12 px and up", good, f"{c0} {pinned}")
                    page.evaluate("scrollTo(0, 0)")
                    page.wait_for_timeout(200)
                    row = page.evaluate(TABROW_BTN, [".main.listpage .tabsrow .tabs", ".main.listpage .tabsrow > .fab"])
                    check(f"Right cost on {dev}: + New cost in the tab row at its right (IA v3 Q4, GP 13 Dec 2026), the tabs alone sliding sideways in one line "
                          f"beside it: every tab reachable by sliding and clear of the button, the tab picked in view, the button 44 px with its name",
                          TABROW_OK(row), f"{row}")
                    page.locator(".cards .card .ck").nth(0).click()
                    page.locator(".cards .card .ck").nth(1).click()
                    bar = page.evaluate("() => [...document.querySelectorAll('#selbar button')].map(b => { const r = b.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.right), Math.round(r.width), Math.round(r.height)]; })")
                    sums = page.evaluate("() => { const s = document.querySelector('#selbar .selsum'), b = document.querySelector('#selbar').getBoundingClientRect(); return [s && s.getBoundingClientRect().width > 0 ? s.textContent : '', Math.round(b.height), Math.round(b.right)] }")
                    page.click("#selbar button[aria-label^='Actions']")
                    acts = page.locator(rp_ui.MENU_ITEM).all_inner_texts()
                    page.keyboard.press("Escape")
                    check(f"Right cost on {dev}: the selection bar stays inside the screen and shows the selection's Gap Rs, Clear and the actions 44 px, "
                          f"Edit and Share in its menu" + ("; on a landscape phone the bar is no taller than 52 px" if land else ""),
                          sums[0].startswith("Gap Rs") and sums[2] <= page.evaluate("innerWidth") and (sums[1] <= 52 if land else True) and bar and all(b[0] >= 0 and b[1] <= page.evaluate("innerWidth") and b[2] >= 44 and b[3] >= 44 for b in bar) and "Edit status" in acts and "Share" in acts, f"{sums} {bar} {acts[:4]}")
                    page.click("#selbar .clear")
                    page.locator(".cards .card").nth(1).locator(".figs").click()
                    page.wait_for_selector(".dhead h1")
                    opened = page.url
                    page.go_back()
                    to_list(page)
                    page.wait_for_selector(".grid :is(tbody tr, .ag-row) td .code")
                    cw = page.evaluate("Math.round(document.querySelector('.gridhead :is(th, .ag-header-cell)[data-col=code], .gridhead :is(th, .ag-header-cell)[data-col=fabric]').getBoundingClientRect().width)")
                    cut_codes = page.evaluate("[...document.querySelectorAll('.grid :is(tbody, .ag-row) .pin .code')].slice(0, 40).filter(c => c.scrollWidth > c.clientWidth + 1).map(c => c.textContent)")          # package E follow-up: whole
                    check(f"Right cost on {dev}: a tap anywhere on a card opens its fabric; the list's frozen code (Fabric) column is narrow ({cw} px)",
                          "#item/" in opened and cw <= 140 and not cut_codes and not page.errors, f"{opened} {cw} cut {cut_codes[:3]} {page.errors[:3]}")
                    page.context.close()
                page = device("iPhone SE")
                open_at(page, "rightcost", None)
                page.wait_for_selector(".cards .card .code")
                code = page.evaluate("state.rows[0].code")
                page.click(".rctool .sfbtn")
                page.click(".bsheet .seg button:has-text('Exact code')")
                page.click(".bsheet button:has-text('Done')")
                page.wait_for_function("() => !document.querySelector('.bsheet')")
                page.fill("#search", code)
                page.press("#search", "Enter")
                page.wait_for_function("() => /record/.test((document.querySelector('.chips .count') || {}).textContent || '')")
                one = page.inner_text(".chips .count")
                open_at(page, "suppliers", None)
                page.wait_for_selector(".rpt[data-table=suppliers] .crow, .rpt[data-table=suppliers] .card")
                sorted_note = page.locator(".rpt[data-table=suppliers] .crow, .rpt[data-table=suppliers] .card").count()
                check("Right cost on an iPhone SE: one record found says \"1 record\"; the supplier list (Purchases > Supplier) shows its mills as cards", one == "1 record" and sorted_note >= 1, f"{one!r} {sorted_note!r}")
                page.context.close()

                # ---- the cold UI review of 2 Dec 2026 (goldfish F1): Right cost at a realistic size, empty, and failing; the group's
                # should-cost from one source; Samples vs bulk on a phone; "priced well above" with its rule
                tmpl = [r for r in app.api("/api/costs")["rows"] if r["source"] == "Fabric list"]
                big = {"ready": True, "updating": False, "counts": {"Fabric list": 6000, "Purchase orders": 0},
                       "rows": [dict(tmpl[i % len(tmpl)], id=f"big{i}", code=f"BIG{i:05d}") for i in range(6000)]}
                big_body = json.dumps(big)
                page = device({"width": 1440, "height": 900})
                page.route(re.compile(r"/api/costs$"), lambda route: route.fulfill(status=200, content_type="application/json", body=big_body))
                # timed from the moment the list's answer has reached the page, as the check's words say: handing the 6,000 rows from
                # the check to the browser alone took 2-3 s (16 Dec 2026), more on GitHub's slower machines, and is not the page's time
                arrived = []
                page.on("requestfinished", lambda r: arrived.append(time.time()) if re.search(r"/api/costs$", r.url) else None)
                t_big = time.time()
                open_at(page, "rightcost", None)
                page.wait_for_selector(".grid :is(tbody tr, .ag-row) td .code", timeout=20000)
                loaded_in = time.time() - t_big
                drawn_in = time.time() - arrived[-1] if arrived else loaded_in
                shown_big = page.evaluate("[document.querySelectorAll('.grid :is(tbody tr, .ag-row)').length, (document.querySelector('.rctool .count, .chips .count') || {}).textContent || '']")
                page.context.close()
                page = device({"width": 1440, "height": 900})
                page.route(re.compile(r"/api/costs$"), lambda route: route.fulfill(status=200, content_type="application/json",
                                                                               body=json.dumps({"ready": True, "updating": False, "counts": {"Fabric list": 0}, "rows": []})))
                open_at(page, "rightcost", None)
                page.wait_for_selector(".main .estate, .main .empty", timeout=10000)
                empty_words = page.inner_text(".main")
                skel = page.locator(".main .sk").count()
                page.context.close()
                page = device({"width": 1440, "height": 900})
                page.route(re.compile(r"/api/costs$"), lambda route: route.abort("timedout"))
                open_at(page, "rightcost", None)
                page.wait_for_selector(".main .estate.err, .main [role=alert]", timeout=15000)
                failed_words = page.inner_text(".main")
                page.context.close()
                t_api = time.time(); app.api("/api/costs"); api_s = time.time() - t_api
                check("Cold review, Right cost at a realistic size: 6,000 fabric-list rows draw their first rows within 2 s of the answer (the list pages them), "
                      "the server answers its list within 2 s; an empty list says so with its way in (no grey outline for ever); a list that cannot be "
                      "loaded shows the error with Try again",
                      drawn_in < 2 and loaded_in < 20 and shown_big[0] >= 50 and api_s < 2 and "No lines of yours yet" in empty_words and skel == 0          # dec11 H12 (GP, 12 Dec 2026): the empty state's words
                      and "Bulk upload" in empty_words and "Try again" in failed_words,
                      f"drawn in {drawn_in:.1f} s after the answer arrived ({loaded_in:.1f} s from the start) {shown_big} api {api_s:.2f} s empty {empty_words[-160:]!r} skeleton {skel} failed {failed_words[-120:]!r}")
                sm = app.api("/api/purchases/samples")
                g_c = sm["groups"][0]["code"] if sm.get("groups") else None
                page = device({"width": 1440, "height": 900})
                if g_c:
                    open_at(page, "samples", None)
                    page.wait_for_selector(".main .stiles .stile")
                    smp_should = page.evaluate("(() => { const t = [...document.querySelectorAll('.main .stile')].find(e => /Should-cost/.test(e.textContent)); return t ? t.querySelector('.sb').textContent : ''; })()")
                    open_at(page, "group/" + g_c, None)
                    page.wait_for_selector(".main .stiles .stile")
                    grp_should = page.evaluate("(() => { const t = [...document.querySelectorAll('.main .stile')].find(e => /^Should-cost/.test(e.textContent.trim())); return t ? t.querySelector('.sb').textContent : ''; })()")
                    above_tile = page.evaluate("(() => { const t = [...document.querySelectorAll('.main .stile')].find(e => /Priced well above/.test(e.textContent)); return t ? t.textContent : ''; })()")
                else:
                    smp_should = grp_should = above_tile = ""
                page.context.close()
                num_ = lambda t: re.sub(r"[^0-9.]", "", t.split("/")[0])
                check(f"Cold review: Samples vs bulk and the Fab group page show the same should-cost for {g_c} ({smp_should!r}, {grp_should!r}); the group page's "
                      "\"Priced well above the group\" leads with rupees (or None) and says from what it counts",
                      bool(g_c) and num_(smp_should) and num_(smp_should) == num_(grp_should) and (("well above" in above_tile) or "No range yet" in above_tile),
                      f"{smp_should!r} {grp_should!r} {above_tile[:160]!r}")
                # recheck 2: a group with a purchase above its range's top never says "every purchase is at or below" it
                pick_g = None
                for g_ in app.api("/api/groups")["groups"][:40]:
                    gd = app.api("/api/groups/" + g_["code"])
                    if gd["range"]["enough"] and any(l["inside"] and not l.get("implausible") and l["price"] > gd["range"]["upper"] for l in gd["lines"]):
                        pick_g = gd
                        break
                said_ab = ""
                if pick_g:
                    page = device({"width": 1440, "height": 900})
                    open_at(page, "group/" + pick_g["code"], None)
                    page.wait_for_selector(".main .stiles .stile")
                    said_ab = page.evaluate("(() => { const s = [...document.querySelectorAll('.main .sec')].find(e => /Priced well above the group/.test((e.querySelector('h2') || {}).textContent || '')); return s ? s.textContent : ''; })()")
                    page.context.close()
                check(f"Recheck 2: a group with a purchase above its range's top ({(pick_g or {}).get('code')}) never says every purchase is at or below it; "
                      "those above the top only are said, with their count",
                      pick_g is None or ("every purchase is at or below" not in said_ab and ((pick_g["above"] and pick_g["above"][0]["code"] in said_ab)
                                                                                          or f"{len(pick_g['above_range_only'])} " in said_ab)),
                      f"{said_ab[:300]!r}")
                page = device("iPhone 13")
                open_at(page, "samples", None)
                page.wait_for_selector(".main .smpsel")
                page.wait_for_timeout(800)
                ph_s = page.evaluate("""() => ({ sel: [...document.querySelectorAll('.main .smpsel')].map(e => Math.round(e.getBoundingClientRect().right)), w: innerWidth,
                    side: document.documentElement.scrollWidth - innerWidth, per: [...document.querySelectorAll('.main .stile .sb')].filter(e => /^Rs/.test(e.textContent)).every(e => e.textContent.trim().endsWith('/m')),
                    legend: (document.querySelector('.main .plegend') || {}).textContent || '', inplot: document.querySelectorAll('.main .pchart .mlabel').length,
                    counts: document.querySelectorAll('.main .pchart .pcount').length, tap: (document.querySelector('.main .chartcap') || {}).textContent || '' })""")
                page.tap(".main .smpview :is(a, button, wa-button):has-text('By mill')"); page.wait_for_selector(".main .sec table, .main .sec .muted, .main p.muted", timeout=20000); ready(page)
                mill_view = page.inner_text(".main")
                check("Cold review, Samples vs bulk on an iPhone 13: its pickers inside the screen, nothing sideways; every price \"/m\"; the lines named in the legend "
                      "with their values, none written on the plot; no pile counts over the dots on a phone; \"Tap a dot\"; a mill's view across its Fab groups",
                      all(x <= ph_s["w"] for x in ph_s["sel"]) and ph_s["side"] <= 0 and ph_s["per"] and "/m" in ph_s["legend"] and ph_s["inplot"] == 0
                      and ph_s["counts"] == 0 and ph_s["tap"].startswith("Tap a dot") and ("by Fab group" in mill_view or "has no Fab group" in mill_view) and not page.errors,
                      f"{ph_s} {mill_view[-200:]!r} {page.errors[:3]}")
                # the cold review of 13 Dec 2026: Web Awesome's controls named for a screen reader (a select by its own label; the
                # picked view's button pressed, on the button a screen reader reads)
                page.wait_for_function(WA_SETTLED, timeout=60000)
                page.wait_for_selector(".main .smpview wa-button", timeout=60000)
                page.wait_for_timeout(500)
                smp_names = [page.get_by_role("button", name="By mill", pressed=True).count(), page.get_by_role("button", name="By Fab group", pressed=False).count(),
                             page.get_by_role("combobox", name="Mill").count()]
                check("Samples vs bulk: its view buttons say which is picked (By mill pressed, By Fab group not) and its picker is named (Mill), as a screen reader reads them",
                      smp_names == [1, 1, 1] and not page.errors, f"{smp_names} {page.errors[:3]}")
                page.context.close()

            # ---------------------------------------------------------------- 2. the main paths, each in a fresh tab
            # 2. the main paths, in parts that each set up their own data (so that a run of some blocks, or a shard, can run any of
            # them alone); the colours a print of Create cost or of the pack leaves on the page, read the same way by both
            look = """() => [document.documentElement.dataset.theme, getComputedStyle(document.body).backgroundColor,
                getComputedStyle(document.querySelector('.popup .pgbox > .pg')).color]"""
            if run_section("2-create"):
                # Create cost: the example and the rates it is on; a chart's tooltip and Escape; Print (in dark: only the cost turns light)
                q1 = f"{app.api('/api/cost', app.api('/api/meta')['example'])['total_per_m']:.2f}"      # the shard's database: /api/cost's figure, never a fixed one
                page = tab("dark")
                open_at(page, "rightcost", None)          # New cost is only on Right cost (IA v3 Q8)
                page.wait_for_selector(".main .fab")
                page.click(".fab")
                page.wait_for_selector(".popup .step")
                check("New cost opens on Create cost", page.get_attribute(".scrim[data-popup]", "data-tab") == "cost" and "new=cost" in page.url)
                page.click(".popup button:has-text('Load the example')")
                page.wait_for_selector(".popup .hero .big")
                big = page.inner_text(".popup .hero .big")
                fresh = made_up_master_in_use()
                check(f"Create cost: the example (Qlty-1) costs Rs {q1} a metre, as /api/cost gives it (Rs {made_up.QLTY1:.2f} on the made-up master the "
                      f"database began with: in use now {fresh})", big.strip() == f"Rs {q1} / m" and (not fresh or q1 == f"{made_up.QLTY1:.2f}"), big)
                rates_of = page.inner_text(".popup .hero .rates-of") if page.locator(".popup .hero .rates-of").count() else ""
                check("Create cost: under the figure, the rates it is on (stage 5)", rates_of.startswith("Today's rates"), repr(rates_of))
                page.click(".popup .seg button:has-text('Waterfall')")
                page.click(".popup .seg button:has-text('All sub-costs')")
                check("Create cost: the waterfall opens into every sub-cost", page.locator(".popup .wf .wf-label.step").count() >= 10)
                page.locator(".popup .wf .wf-row").nth(1).hover()
                shown = rp_ui.wait_shown(page, rp_ui.TIP)
                page.keyboard.press("Escape")
                check("Escape closes a chart's tooltip first, and leaves the popup and the fabric open",
                      shown and not rp_ui.shown(page, rp_ui.TIP) and page.locator(".scrim[data-popup]").count() == 1 and page.inner_text(".popup .hero .big").strip() == f"Rs {q1} / m")
                page.mouse.move(5, 5)
                page.click(".popup .nc-head button:has-text('Print')")
                page.wait_for_function("() => window.__printed === 1")
                during = page.evaluate("""() => [document.body.classList.contains('printing'), !!document.querySelector('.cost-out .print-report'),
                    [...document.querySelectorAll('style')].some(s => /@page \\{ size: A4 portrait; margin: 12mm/.test(s.textContent))]""") + page.evaluate(look)
                count, _, text = pdf_text(page.pdf())
                edges = paper_edges(page.pdf(print_background=True))
                page.evaluate("dispatchEvent(new Event('afterprint'))")
                after = page.evaluate("""() => [document.body.classList.contains('printing'), [...document.querySelectorAll('style')].some(s => /@page/.test(s.textContent))]""") + page.evaluate(look)
                check("Create cost: Print lays out the should-cost report alone (A4 portrait, its footer with the date it was printed), in light colours on white "
                      "paper (no dark edge with background graphics ticked) while the screen stays dark, then puts the page back",
                      during == [True, True, True, "dark", THEME["dark"][0], THEME["light"][1]] and f"Rs {q1}" in text and "printed" in text and "Load the example" not in text
                      and "Settings and account" not in text and "Cost lines" in text and "Table of every line" not in text and white(edges)
                      and after == [False, False, "dark", THEME["dark"][0], THEME["dark"][1]],
                      f"{during} {count} pages, paper's corners {edges}, {after}")
                check("No error in the console in Create cost", not page.errors, str(page.errors[:3]))
                page.context.close()

                # Print / PDF, the should-cost report laid out as GP's reference (docs/reference/create-cost-print.pdf; GP, 8 and 9 Dec
                # 2026), on Method v2's answer for Qlty-1 (method_v2_answer: the made-up metre): GP's sections in GP's order, the page
                # set up (A4, 12 mm, the footer with page n of N), a table's header row repeated and no row cut, the 8 constant tiles,
                # the share strip over the cost lines, the rates in 5 columns with warp and weft on one row when they share a rate, a
                # line at Rs 0 left out, a placeholder rate marked, two A4 pages at most; "Paid for similar cloth" and the chart only
                # with their tick boxes beside Print
                page = tab()
                seen = {}
                page.route("**/api/cost", lambda route: (lambda r: route.fulfill(response=r, json=method_v2_answer(r.json(), seen)))(route.fetch()))
                open_at(page, "dashboard?new=cost", ".popup .pgbox > .pg")
                page.click(".popup button:has-text('Load the example')")
                page.wait_for_selector(".popup .hero .big")
                page.wait_for_timeout(800)             # "Paid for similar cloth" read
                ticks = page.evaluate("() => [...document.querySelectorAll('.popup .nc-head .pr-with')].map(l => [l.textContent.trim(), l.querySelector('input').checked])")
                page.click(".popup .nc-head button:has-text('Print')")
                page.wait_for_function("() => window.__printed === 1")
                page.emulate_media(media="print")
                rep = page.evaluate("""() => { const r = document.querySelector('.cost-out .print-report'), cs = (sel, p) => r.querySelector(sel) ? getComputedStyle(r.querySelector(sel))[p] : null;
                    // each cost line as [#, line, calculation, Rs/m, running total, share] (the base and the should-cost: ['', name, ...])
                    const lines = [...r.querySelectorAll('.pr-lines :is(tbody tr, .ag-row):not(.pr-gap)')].map(tr => { const c = [...tr.children].filter(td => !td.classList.contains('g')).map(td => td.textContent.trim());
                      return tr.closest('.pr-base, .pr-total') ? [''].concat(c) : c; });
                    return { order: [...r.children].map(e => e.classList.contains('pr-hero') ? 'hero' : (e.querySelector('h2') || {}).textContent || ''),
                      screen: [...document.querySelectorAll('.cost-out > :not(.print-report)')].every(e => getComputedStyle(e).display === 'none'),
                      thead: cs('.pr-lines thead', 'display'), row: cs('.pr-lines :is(tbody tr, .ag-row)', 'breakInside'), group: cs('.pr-lines tbody.pr-keep', 'breakInside'),
                      sec: cs('.pr-lines', 'breakInside'), head: cs('.pr-lines .pr-h', 'breakAfter'), layout: cs('.pr-lines table', 'tableLayout'),
                      cols: [...r.querySelectorAll('.pr-lines :is(thead th, .ag-header-cell)')].map(th => th.textContent), nowrap: cs('.pr-rates td.nw', 'whiteSpace'), num: cs('.pr-lines td.n', 'fontVariantNumeric'),
                      lines, ph: [...r.querySelectorAll('.pr-rates .pr-ph')].map(e => e.textContent),
                      tiles: [...r.querySelectorAll('.pr-constants .pr-tile')].map(t => [t.querySelector('b').textContent, t.querySelector('span').textContent]),
                      groups: [...r.querySelectorAll('.pr-lines td.g b')].map(e => e.textContent),
                      strip: r.querySelectorAll('.pr-lines .pr-strip > span').length, legend: [...r.querySelectorAll('.pr-lines .pr-legend > span')].map(e => e.textContent),
                      stripFirst: !!r.querySelector('.pr-lines > .pr-h + .pr-strip-wrap + table'),
                      rateCols: [...r.querySelectorAll('.pr-rates :is(thead th, .ag-header-cell)')].map(th => th.textContent), rates: [...r.querySelectorAll('.pr-rates :is(tbody tr, .ag-row)')].map(tr => tr.children[0].firstChild.textContent),
                      yarn: r.querySelector('.pr-yarn') ? r.querySelector('.pr-yarn').textContent : '',
                      page: [...document.querySelectorAll('style')].map(s => s.textContent).find(t => /@page/.test(t)) || '' } }""")
                pdf = page.pdf(prefer_css_page_size=True, print_background=True)
                count, _, text = pdf_text(pdf)
                names = [x[1] for x in rep["lines"]]
                fig = f"{seen.get('total_per_m', 0):.2f}"
                want = ["hero", "Inputs", "Constants it uses", "Yarn weight per metre", "Cost lines (Rs per metre)", "Rates used and where each came from"]
                check("Print / PDF: the should-cost report of Qlty-1 (Method v2) has GP's sections in GP's order, alone on paper; \"with chart\" and "
                      "\"with paid for similar\" beside Print, both unticked, so neither section prints",
                      rep["order"] == want and rep["screen"] and f"Rs {fig} / m" in text and fig == q1
                      and ticks == [["with chart", False], ["with paid for similar", False]] and "Paid for similar cloth" not in text and "Where the price comes from" not in text,
                      f"{rep['order']} {rep['screen']} {ticks}")
                check("Print / PDF: A4 portrait at 12 mm; a footer on every page with the fabric, its should-cost, when it was printed and page n of N (no method version)",
                      "size: A4 portrait; margin: 12mm" in rep["page"] and "counter(pages)" in rep["page"] and f"Qlty-1 · Should-cost Rs {fig}/m · printed" in rep["page"]
                      and f"Page {count} of {count}" in text and f"Qlty-1 · Should-cost Rs {fig}/m" in text and "Method" not in text, rep["page"][:300])
                check("Print / PDF: a table's header row repeats on every page, no row is cut, a cost group never splits, a section moves whole with its heading, "
                      "fixed column widths, figures in even columns, units kept on one line",
                      rep["thead"] == "table-header-group" and rep["row"] == "avoid" and rep["group"] == "avoid" and rep["sec"] == "avoid" and rep["head"] == "avoid"
                      and rep["layout"] == "fixed" and rep["cols"] == ["Group", "#", "Line", "Calculation", "Rs/m", "Running total", "Share"]
                      and rep["nowrap"] == "nowrap" and "tabular-nums" in (rep["num"] or ""),
                      str({k: rep[k] for k in ("thead", "row", "group", "sec", "head", "layout", "cols", "nowrap", "num")}))
                check("Print / PDF: the cost lines with their calculation and running total, each group named on its first line, the base after the direct costs, "
                      "then wastage, overhead and margin, and the should-cost; no \"Losses\"; a line at Rs 0 left out; a placeholder rate marked; the yarn weight step by step, the warp in steps a-e with no '/ (1 - finishing shrinkage)' (GP, 12 Dec 2026: no finishing shrinkage on the warp)",
                      "Losses" not in text and "Base" in names and "Mill margin" in names and names.index("Base") < names.index("Weaving wastage") < names.index("Mill overhead")
                      < names.index("Mill margin") and names[-1] == "Should-cost" and rep["lines"][-1][3] == fig and "Piece dyeing" not in names
                      and "Extra charge" not in names and "Volume discount" not in names and any(x[2].startswith("84 picks x Rs ") and x[2].endswith("/pick") for x in rep["lines"])
                      and rep["groups"][:3] == ["Yarn", "Yarn dyeing", "Sizing and weaving"] and "Margin" in rep["groups"]
                      and rep["ph"] == ["Placeholder"] and "kg/m" in rep["yarn"] and "/ (1 - finishing shrinkage)" not in rep["yarn"] and "x (1 + warp wastage)" in rep["yarn"] and "39.37 in/m x 0.0254 m/in = 1" in rep["yarn"],
                      f"{names} {rep['groups']} {rep['ph']} {[x[2] for x in rep['lines']]} {rep['yarn'][:400]}")
                check("Print / PDF: the constants as 7 tiles, value and name only (GP, 9 Dec 2026; no Finishing shrinkage tile with PPI Finished, GP, 12 Dec 2026: no finishing shrinkage on the warp); the share strip above the cost lines, a segment and a legend entry a group",
                      [t[1] for t in rep["tiles"]] == ["K (kg per m of Ne 1)", "Warp crimp", "Warp wastage", "Weft wastage", "Weaving wastage", "Overhead", "Margin"]
                      and rep["tiles"][0][0] == "0.00059" and rep["tiles"][1][0] == "5%" and rep["tiles"][4][0] == "6.5%" and "Settings" not in "".join(t[1] for t in rep["tiles"])
                      and rep["stripFirst"] and rep["strip"] == len(rep["groups"]) == len(rep["legend"]) and rep["legend"][0].startswith("Yarn ") and rep["legend"][0].endswith("%"),
                      f"{rep['tiles']} {rep['stripFirst']} {rep['strip']} {rep['groups']} {rep['legend']}")
                check("Print / PDF: the rates in 5 columns (no basis or date, GP, 9 Dec 2026), warp and weft on one row when they share a rate",
                      rep["rateCols"] == ["Rate", "Choice", "Value", "Unit", "Rate table"] and "Warp and weft yarn" in rep["rates"] and "Warp and weft yarn dyeing" in rep["rates"]
                      and "Warp yarn" not in rep["rates"] and "Weft yarn" not in rep["rates"] and "Weaving" in rep["rates"], f"{rep['rateCols']} {rep['rates']}")
                check("Print / PDF: Qlty-1 prints on two A4 pages at most", count <= 2 and all(abs(p.rect.width - 595.3) < 2 and abs(p.rect.height - 841.9) < 2 for p in _pdf(pdf)),
                      f"{count} pages; on each page the content's lowest block (pt from the top, its words): "
                      + str([max(([round(b[3]), b[4][:60]] for b in p.get_text("blocks") if "printed" not in b[4] and "Page " not in b[4]),
                                 default=None) for p in _pdf(pdf)])
                      + ("; page 2's blocks: " + str([[round(b[1]), b[4].replace("\n", " / ")[:50]] for b in _pdf(pdf)[1].get_text("blocks")]) if count > 2 else ""))
                # both boxes ticked: "Paid for similar cloth" after the rates, the chart at the very end
                page.evaluate("dispatchEvent(new Event('afterprint'))")
                page.emulate_media(media="screen")
                page.check(".popup .nc-head .pr-with-paid input")
                page.check(".popup .nc-head .pr-with-chart input")
                page.click(".popup .nc-head button:has-text('Print')")
                page.wait_for_function("() => window.__printed === 2")
                page.emulate_media(media="print")
                order = page.evaluate("() => [...document.querySelector('.cost-out .print-report').children].map(e => e.classList.contains('pr-hero') ? 'hero' : (e.querySelector('h2') || {}).textContent || '')")
                count2, _, text2 = pdf_text(page.pdf(prefer_css_page_size=True, print_background=True))
                check("Print / PDF: with both boxes ticked, \"Paid for similar cloth\" prints after the rates and the chart at the very end",
                      order == want + ["Paid for similar cloth", "Where the price comes from"] and "Paid for similar cloth" in text2 and "Where the price comes from" in text2,
                      f"{order} {count2} pages")
                check("No error in the console in Create cost's print", not page.errors, str(page.errors[:3]))
                page.context.close()

                page = tab()
                open_at(page, "dashboard?new=cost", ".popup .pgbox > .pg")
                before = len(app.api("/api/list", {})["rows"])
                page.click(".popup button:has-text('Load the example')")
                page.wait_for_selector(".popup .hero .big")
                page.click(".popup .nc-head .nc-save")
                page.wait_for_function("() => !!document.querySelector('.popup .nc-head .nc-save').dataset.saved")
                rows = app.api("/api/list", {})["rows"]
                check("New cost: Save adds the fabric to the list (GP, 16 Dec 2026: one Save, in the head)", len(rows) == before + 1 and "Added to Right cost" in page.inner_text("#toast")
                      and any((r["inputs"] or {}).get("Fabric code") == "Qlty-1" for r in rows))
                page.context.close()

                # New cost on GP's 24 elements (GP, 15 and 16 Dec 2026): the Elements column and the Path map list E1 to E24, each cost line
                # names the elements it follows, a rate in the Maths opens read-only, and the Count breakup and Dyed coverage breakup
                # pop-ups write back and recost (a second warp yarn of another count changes the figure; the example's figure is not changed by opening them)
                page = tab()
                open_at(page, "dashboard?new=cost", ".popup .pgbox > .pg")
                page.click(".popup button:has-text('Load the example')")
                page.wait_for_selector(".popup .nc-break .e-chip")
                strip = page.locator(".popup .nc-els .nc-el").count()
                lit_ = page.locator(".popup .nc-els .nc-el.on, .popup .nc-els .nc-el.as").count()
                # the layout (GP, 16 Dec 2026): Elements 25% · Inputs 25% · Right price 50% under the head and the tabs; the six steps all open
                cols = page.evaluate("() => ['.pane-els', '.pane-in', '.pane-out'].map(c => document.querySelector('.popup ' + c).getBoundingClientRect()).map(r => [Math.round(r.left), Math.round(r.width)])")
                opened = page.locator(".popup .step.open").count()
                page.click(".popup .nc-el[data-e='5']")
                # GP, 19 Dec 2026: an element opens its panel for this fabric; its inputs on the page are links there
                page.wait_for_selector(".nc-dlg-own")
                page.locator(".nc-dlg-own .nc-own-links button:text-is('Warp yarn')").click()
                page.wait_for_function("() => document.activeElement && document.activeElement.id === 'f-warp-yarn'")
                try:  # the light comes on in the next frame after the focus (cost.js drawEls: requestAnimationFrame), so wait for it, briefly
                    page.wait_for_function("() => !!document.querySelector('.popup .nc-el.hot[data-e=\"5\"]')", timeout=3000)
                except Exception:
                    pass
                hot = page.evaluate("() => [document.querySelectorAll('.popup .e-chip.hot[data-e=\"5\"]').length, !!document.querySelector('.popup .nc-el.hot[data-e=\"5\"]')]")
                # E3 (no maths yet): its panel, with Add to this fabric; a cost added is its own line "E3 Unusual density: <note>"
                before_add = page.evaluate("RP.state.res.total_per_m")
                page.click(".popup .nc-el[data-e='3']")
                page.wait_for_selector(".nc-dlg-own")
                soon = page.inner_text(".nc-dlg-own")
                page.locator(".nc-dlg-own button:has-text('+ Add a cost to E3')").click()
                page.locator(".nc-dlg-own input[type=text]").last.fill("density stripes")
                page.locator(".nc-dlg-own input[aria-label='Rs a metre']").last.fill("2.5")
                page.locator(".nc-dlg-own button:has-text('Apply and recost')").click()
                page.wait_for_function("() => [...document.querySelectorAll('.popup .nc-ct td.nm')].some(t => t.textContent.includes('E3 Unusual density'))")
                added_ = round(page.evaluate("RP.state.res.total_per_m") - before_add, 2)
                # a cost line's name (an added cost's note is part of it) is shown as words in a chart's tooltip, never read as HTML
                page.evaluate("() => { const l = RP.state.res.buckets.flatMap(b => b.lines).find(l => l.name.startsWith('E3 Unusual density')); l.name = '<img id=xss-probe src=x>'; }")
                page.locator(".popup .seg button:text-is('All sub-costs')").click()
                page.locator(".popup .seg button:text-is('Bars')").click()
                page.locator(".popup .bar-row.sub-row", has_text="xss-probe").first.hover()
                page.wait_for_function("() => { const t = document.querySelector('.pgtip'); return t && !t.hidden && t.textContent.includes('xss-probe'); }", timeout=5000)
                xss = page.evaluate("() => [!!document.getElementById('xss-probe'), document.querySelector('.pgtip').textContent.includes('<img id=xss-probe')]")
                page.mouse.move(0, 0)
                # E16 with nothing typed: the rate card's weaving rate (here below the lowest a person may type) does not block Apply
                page.evaluate("() => { RP.state.meta.cost_limits['Weaving rate override (Rs/pick)'] = [5, 9]; }")
                page.click(".popup .nc-el[data-e='16']")
                page.wait_for_selector(".nc-dlg-own tr[data-own='Weaving rate override (Rs/pick)'] input")
                untouched_err = page.locator(".nc-dlg-own tr[data-own='Weaving rate override (Rs/pick)'] .ferr:not([hidden])").count()
                page.locator(".nc-dlg-own button:has-text('Apply and recost')").click()
                page.wait_for_function("() => !document.querySelector('.nc-dlg-own')", timeout=5000)
                untouched = [untouched_err, page.evaluate("() => RP.state.sel['Weaving rate override (Rs/pick)'] || ''")]
                page.evaluate("() => { delete RP.state.meta.cost_limits['Weaving rate override (Rs/pick)']; }")
                # E2: a warp crimp typed for this fabric (8%): the remark says so; then cleared back to the rate card's
                page.click(".popup .nc-el[data-e='2']")
                page.wait_for_selector(".nc-dlg-own tr[data-own='Own warp crimp (%)'] input")
                page.fill(".nc-dlg-own tr[data-own='Own warp crimp (%)'] input", "8")
                page.locator(".nc-dlg-own button:has-text('Apply and recost')").click()
                page.wait_for_function("() => document.querySelector('.popup .nc-ct') && document.querySelector('.popup .nc-ct').textContent.includes('Typed for this fabric: warp crimp 8%')")
                page.evaluate("RP.state.ncPop.own(2)")
                page.wait_for_selector(".nc-dlg-own tr[data-own='Own warp crimp (%)'] input")
                page.fill(".nc-dlg-own tr[data-own='Own warp crimp (%)'] input", "")
                page.locator(".nc-dlg-own button:has-text('Apply and recost')").click()
                page.wait_for_function("() => !document.querySelector('.popup .nc-ct').textContent.includes('Typed for this fabric')")
                page.evaluate("RP.state.sel['Added costs'] = ''; RP.state.setChoice('Fabric code', RP.state.sel['Fabric code'])")
                page.wait_for_function("() => ![...document.querySelectorAll('.popup .nc-ct td.nm')].some(t => t.textContent.includes('E3 Unusual density'))")
                laid = (cols[0][0] < cols[1][0] < cols[2][0] and abs(cols[0][1] - cols[1][1]) <= 2 and abs(cols[2][1] - 2 * cols[0][1]) <= 40 and opened == 6
                        and hot[0] >= 1 and hot[1] and "coming soon" not in soon.lower() and "Add to this fabric" in soon and added_ == 2.5
                        and xss == [False, True] and untouched == [0, ""]
                        and abs(page.evaluate("RP.state.res.total_per_m") - before_add) < 1e-6)
                check("New cost: three columns, Elements · Inputs · Right price at 25 / 25 / 50, the six steps open; an element clicked opens its "
                      "panel (its input a link there, lit in the other columns); E3 adds a cost as its own line, E2's crimp typed is said in the "
                      "Remarks and cleared back to the rate card's (GP, 19 Dec 2026); a line's name in a tooltip is words, never HTML; an untouched "
                      "figure never blocks Apply", laid, f"{cols} open {opened} hot {hot} added {added_} xss {xss} untouched {untouched} {soon[:200]!r}")
                line_s = page.evaluate("() => [...document.querySelectorAll('.popup .nc-ct tr')].filter(tr => tr.querySelector('.e-chip')).map(tr => tr.textContent)")
                # Stage 4: each yarn line's chain (one yarn a side here, before Count breakup makes the warp two)
                chains = page.evaluate("""() => [...document.querySelectorAll('.popup .nc-ct td.mx details.nc-mxmore')].map(d => [d.open, d.querySelector('summary').textContent, d.querySelector('small').textContent])""")
                tab_chip = page.inner_text(".popup .nc-tab[data-tab=map] .nc-cnt")
                page.click(".popup .nc-tab:has-text('Path map')")
                page.wait_for_selector(".popup .nc-guide .e-chip")
                guide = page.locator(".popup .nc-guide .e-chip").count()
                acts = page.locator(".popup .nc-guide button:text-is('Edit for this fabric')").count()
                old_words = page.locator(".popup .nc-guide button:text-is('Change'), .popup .nc-guide button:text-is('Set'), .popup .nc-guide :text('Make it the rule')").count()
                folded = page.inner_text(".popup .nc-guide details.nc-off > summary")
                badge = page.locator(".popup .nc-guide :text-is('Coming soon')").count()
                page.click(".popup .nc-tab:has-text('Inputs and cost')")
                page.locator(".popup .nc-ct button.linkish:has-text('Rs ')").first.click()
                rate_dlg = rp_ui.wait_shown(page, "wa-dialog[open], dialog[open]")
                page.keyboard.press("Escape"); page.wait_for_timeout(400)
                check("New cost: the Elements column and the Path map list the 24 elements (E1 to E24), each with Edit for this fabric, the ones not "
                      "in this fabric folded, no Coming soon badge; the cost lines name their elements; a rate in the Maths opens the rate read-only",
                      strip == 24 and guide == 24 and tab_chip == "E1–E24" and lit_ >= 6 and acts == 24 and old_words == 0 and folded.startswith("Not in this fabric (")
                      and badge == 0 and any("Warp yarn" in t for t in line_s) and len(line_s) >= 6 and rate_dlg,
                      f"strip {strip} lit {lit_} guide {guide} chip {tab_chip!r} actions {acts} old words {old_words} folded {folded!r} badges {badge} lines {len(line_s)} rate pop-up {rate_dlg}")
                big0 = page.inner_text(".popup .hero .big")
                page.click(".popup .step-head[data-step=yarn]")
                page.click(".popup button:has-text('Count breakup')")
                page.wait_for_selector(".nc-dlg .nc-ratio-row")
                page.click(".nc-dlg button:has-text('+ Add a warp yarn')")
                page.locator(".nc-dlg tbody tr").nth(1).locator("select").first.select_option(label="Cotton 30S")
                page.fill(".nc-dlg .nc-ratio-row input", "2:1")
                page.click(".nc-dlg button:has-text('Fill the warp shares')")
                shares = page.evaluate("() => [...document.querySelectorAll('.nc-dlg tbody tr')].slice(0, 2).map(tr => tr.querySelector('input[type=number]:not([readonly])') && [...tr.querySelectorAll('input[type=number]')].pop().value)")
                page.click("button:has-text('Apply and recost')")
                page.wait_for_function("b => document.querySelector('.popup .hero .big').textContent !== b", arg=big0)
                lines_ = page.evaluate("JSON.parse(RP.state.sel['Warp yarn lines'] || '[]').map(l => [l.yarn, l.share, !!l.ne])")
                big1 = page.inner_text(".popup .hero .big")
                page.click(".popup .step-head[data-step=colour]")
                page.click(".popup button:has-text('Dyed coverage breakup')")
                page.wait_for_selector(".nc-dlg .nc-togrow")
                page.click("button:has-text('Apply and recost')")
                page.wait_for_timeout(1500)
                shaded = page.evaluate("JSON.parse(RP.state.sel['Warp yarn lines'] || '[]').map(l => l.shade || '')")
                check("New cost: Count breakup writes a two-yarn warp (2:1 by ends) as the warp's yarn lines and recosts; Dyed coverage breakup writes each yarn's shade",
                      shares == ["66.7", "33.3"] and [x[:2] for x in lines_] == [["Cotton 40S", 66.7], ["Cotton 30S", 33.3]] and all(x[2] for x in lines_)
                      and big1 != big0 and "Rs " in big1 and len(shaded) == 2 and all(shaded) and not page.errors,
                      f"{shares} {lines_} {big0!r} -> {big1!r} shades {shaded} {page.errors[:3]}")
                # Stage 4, plain words (GP, 16 Dec 2026): the cost break-up says Today's rates; each yarn line's weight chain is
                # folded behind "Show maths" (the first line stays), its factors named; Dyed coverage breakup opens on what is
                # costed (a stripe with the weft "As the pattern": the weft costed undyed, so unticked and Undyed) and shows the
                # dye rate the costing used, never "on recost"
                head_rates = page.inner_text(".popup .nc-break .nc-ct-head .nc-sp")
                big2 = page.inner_text(".popup .hero .big")
                page.click(".popup .step-head[data-step=colour]")
                page.select_option("#f-weft-yarn-dyed-", "")
                page.select_option("#f-pattern", "Stripe")
                page.wait_for_function("b => document.querySelector('.popup .hero .big').textContent !== b", arg=big2)
                weft_dye = page.evaluate("RP.state.res.buckets.flatMap(b => b.lines).filter(l => l.name.startsWith('Weft yarn dyeing')).reduce((a, l) => a + l.amount, 0)")
                page.click(".popup button:has-text('Dyed coverage breakup')")
                page.wait_for_selector(".nc-dlg .nc-togrow")
                dyed_ = page.evaluate("""() => { const t = [...document.querySelectorAll('.nc-dlg .nc-tog')].map(l => [l.textContent.trim(), l.querySelector('input').checked]);
                    const sides = [...document.querySelectorAll('.nc-dlg .nc-side')].map(s => [s.querySelector('h3').textContent, [...s.querySelectorAll('td[data-l="Dye Rs/kg"]')].map(td => td.textContent)]);
                    return { t, sides, text: document.querySelector('.nc-dlg').textContent } }""")
                page.keyboard.press("Escape"); page.wait_for_timeout(300)
                check("New cost, Stage 4's words: the cost break-up is on \"Today's rates\"; each yarn's weight chain sits behind Show maths, folded, with "
                      "\"yarn constant\", \"crimp\" and \"wastage\" named; Dyed coverage breakup opens a stripe's weft (costed undyed) unticked and "
                      "Undyed, the warp's dye rate shown, never \"on recost\"",
                      head_rates.endswith("Today's rates") and len(chains) == 2 and all(not o and sm == "Show maths" and "yarn constant" in t and "wastage" in t for o, sm, t in chains)
                      and " crimp" in chains[0][2] and abs(weft_dye) < 0.005 and ["Warp", True] in dyed_["t"] and ["Weft", False] in dyed_["t"]
                      and "Weftnot dyed" in "".join(x[0] for x in dyed_["sides"]) and "on recost" not in dyed_["text"]
                      and all(c and c != "after you press Apply and recost" for x in dyed_["sides"] if x[0].startswith("Warp") for c in x[1]) and not page.errors,
                      f"{head_rates!r} {chains[:2]} weft dyeing {weft_dye} {dyed_['t']} {dyed_['sides']} {page.errors[:3]}")
                page.context.close()

            if run_section("2-calc"):
                __import__("checks.calculator_browser").calculator_browser.section(dict(globals(), **locals()))   # part F2 (checks/calculator_browser.py)

            if run_section("2-fabric"):
                # Right cost, in a fresh tab at its old address: a row opened in Create cost, from its page and its Negotiation tab
                page = tab()
                page.goto(f"{app.base}/rightcost")
                page.wait_for_selector(".grid :is(tbody tr, .ag-row) td .code")
                page.locator(".grid :is(tbody tr, .ag-row) td .code").first.click()
                page.wait_for_selector(".dhead h1")
                fabric_page = page.url
                where["item"] = fabric_page.split("#", 1)[1]
                # Stage 4 (GP, 16 Dec 2026, the buyer walk-through): one line of what to do under the verdict, by the verdict
                todo = page.evaluate("""() => { const r = state.rows.find(x => keyOf(x) === state.detail.key), t = document.querySelector('.dhead .fp-todo');
                    return [r ? r.band : null, t ? t.textContent : null, document.querySelectorAll('.dhead .fp-todo').length] }""")
                todo_want = {"Push": "Counter at should-cost; the mill is above the fair range.", "Fair": "Inside the fair range; aim at should-cost.",
                             "Below": "Below the fair range; check the quote is complete.",
                             "Ask break-up": "The tool is not sure of this fabric: ask the mill for its cost sheet before you counter.",
                             "Ask break-up, above range": "The tool is not sure of this fabric: ask the mill for its cost sheet before you counter.",
                             "Check quote": "More than 30% under should-cost: probably a mistake; check the quote.",
                             "Not costed": "Something is missing: open Check the inputs."}
                check("A fabric's page says in one line what to do under its verdict (Stage 4's words: Push, Fair, Below, Ask break-up, Check quote, Not costed)",
                      todo[0] in todo_want and todo[1] == todo_want[todo[0]] and todo[2] == 1 and not page.errors, f"{todo} {page.errors[:3]}")
                should = float(page.locator(".form2 .f", has_text="Should-cost Rs/m").locator("span").nth(1).inner_text().replace(",", ""))
                page.click(".dicons button[aria-label='Open in New cost']")
                page.wait_for_selector(".popup .hero .big")
                got = float(page.inner_text(".popup .hero .big").replace("Rs", "").replace("/ m", "").replace(",", ""))
                check("Right cost: Open in New cost, on a first load, costs the row in the popup at its should-cost",
                      page.get_attribute(".scrim[data-popup]", "data-tab") == "cost" and abs(got - should) < 0.02, f"{got} against {should}")
                page.context.close()
                # GP, 16 Dec 2026 (Stage 1): the line's EPI changed in New cost and saved is that same line: same address, status and
                # remarks kept, the toast's before and after, the page's should-cost New cost's figure, its Log tab naming the change
                key_ = urllib.parse.unquote(where["item"].split("/", 1)[1])
                line_ = key_.split("|", 1)[1]
                row0 = next(r for r in app.api("/api/list", {})["rows"] if r["id"] == line_)
                epi0 = float(row0["inputs"]["EPI"])
                st0 = app.api("/api/item-status")["items"].get(key_) or {}
                app.api("/api/item-status", {"changes": {key_: {"status": "In negotiation", "remarks": "made-up remark"}}})
                page = tab()
                page.goto(fabric_page.replace("/#", f"/?at={time.time()}#"))
                page.wait_for_selector(".dhead h1")
                page.click(".dicons button[aria-label='Open in New cost']")
                page.wait_for_selector(".popup .hero .big")
                big0 = page.inner_text(".popup .hero .big")
                if not page.is_visible(".popup #f-epi"):
                    page.click(".popup .step-head[data-step=cons]")
                page.fill(".popup #f-epi", f"{epi0 - 12:g}")
                page.wait_for_function("b => document.querySelector('.popup .hero .big').textContent !== b", arg=big0)
                new_fig = float(page.inner_text(".popup .hero .big").replace("Rs", "").replace("/ m", "").replace(",", ""))
                page.click(".popup .nc-head .nc-save")
                page.wait_for_function("() => /Saved: should-cost/.test((document.querySelector('#toast') || {}).textContent || '')")
                toast_ = page.inner_text("#toast")
                page.go_back()
                page.wait_for_function("() => !document.querySelector('.scrim[data-popup]')")
                fig_ = f"{new_fig:,.2f}"
                try:
                    page.wait_for_function("f => [...document.querySelectorAll('.form2 .f')].some(e => /Should-cost Rs\\/m/.test(e.textContent) && e.textContent.includes(f))", arg=fig_, timeout=60000)
                    shown_ = True
                except Exception:
                    shown_ = False
                page.click(".main .tabs .tab:has-text('Log')")
                words_ = f"EPI {epi0:g} → {epi0 - 12:g}"
                try:
                    page.wait_for_function(LOG_ROW, arg=["EPI", f"{epi0:g}", f"{epi0 - 12:g}"], timeout=30000)        # GP, 18 Dec 2026: the WFX-style table
                    logged_ = True
                except Exception:
                    logged_ = False
                st_ = app.api("/api/item-status")["items"].get(key_) or {}
                check("New cost: a line saved again is that same line (GP, 16 Dec 2026): its page's address, status and remarks stay, the toast gives the "
                      "should-cost before and after, the page shows New cost's figure without a reload, and its Log tab names the change",
                      urllib.parse.unquote(page.url).endswith(key_) and st_.get("status") == "In negotiation" and st_.get("remarks") == "made-up remark"
                      and "→" in toast_ and fig_ in toast_ and shown_ and logged_ and not page.errors,
                      f"{toast_!r} shown {shown_} logged {logged_} {st_} {page.url} {page.errors[:3]}")
                page.context.close()
                app.api("/api/list/add", dict(row0["inputs"], _id=line_))          # back as it was (the checks below rest on its figures)
                app.api("/api/item-status", {"changes": {key_: {"status": st0.get("status") or "", "remarks": st0.get("remarks") or ""}}})
                page = tab()
                page.goto(fabric_page.replace("/#", f"/?at={time.time()}#"))
                page.wait_for_selector(".dhead h1")
                page.click(".main .tabs .tab:has-text('Negotiation')")
                try:
                    page.wait_for_function("() => { const b = document.querySelector('.brief:not(.flagged):not(.tracker)'); return b && /should-cost is Rs/.test(b.textContent) }", timeout=60000)
                except Exception:
                    print("   (the Negotiation tab shows:", repr(page.evaluate("(document.querySelector('.main') || {}).innerText || ''")[-600:]), page.errors[:3], ")")
                    raise
                brief = page.inner_text(".brief:not(.flagged):not(.tracker)")      # (a fabric-list row's quote alert is a .brief too)
                should = float(brief.split("should-cost is Rs ")[1].split(";")[0].replace(",", ""))
                page.click(".brief:not(.flagged):not(.tracker) :is(.btn.fill, wa-button.brief-open)")          # the new look (13 Dec 2026): a Web Awesome button once it is in
                page.wait_for_selector(".popup .hero .big")
                got = float(page.inner_text(".popup .hero .big").replace("Rs", "").replace("/ m", "").replace(",", ""))
                check("Right cost: the Negotiation tab's Create cost, after a reload on the fabric's page, opens the popup at the brief's should-cost",
                      page.get_attribute(".scrim[data-popup]", "data-tab") == "cost" and abs(got - should) < 0.005, f"{got} against {should}")
                page.go_back()
                page.wait_for_function("() => !document.querySelector('.scrim[data-popup]')")
                check("Back closes the popup", "#item/" in page.url)
                # the keys: Ctrl+F on the list, over the popup, on a fabric's page
                page.goto(f"{app.base}/?at={time.time()}#rightcost")
                page.wait_for_selector(".grid :is(tbody tr, .ag-row) td .code")
                page.click(".main .title")
                page.keyboard.press("Escape")
                page.keyboard.press("Control+f")
                page.wait_for_function("() => window.__ctrlF !== undefined")
                on_list = [page.evaluate("window.__ctrlF"), page.evaluate("document.activeElement.id")]
                page.evaluate("window.__ctrlF = undefined")
                page.click(".fab")
                page.wait_for_selector(".popup .step")
                page.click(".popup .pane-in")
                page.keyboard.press("Control+f")
                page.wait_for_function("() => window.__ctrlF !== undefined")
                over_popup = [page.evaluate("window.__ctrlF"), page.evaluate("document.activeElement.id")]
                check("Ctrl+F: on the list it goes to the list's search; over the New cost popup it is the browser's own find",
                      on_list == [True, "search"] and over_popup[0] is False and over_popup[1] != "search", f"{on_list} {over_popup}")
                check("No error in the console in Right cost", not page.errors, str(page.errors[:3]))
                page.context.close()
                for addr in ("yarn", "dashboard"):
                    page = tab()
                    open_at(page, addr)
                    # into the page, on its title: no control there (the compact head, GP 17 Dec 2026, puts Yarn prices' Year box at
                    # the page box's top left corner, where a click opened it)
                    page.click(".main .framehead .title")
                    page.keyboard.press("Control+f")
                    page.wait_for_function("() => window.__ctrlF !== undefined")
                    check(f"Ctrl+F on {addr}: the browser's own find", page.evaluate("window.__ctrlF") is False)
                    page.context.close()

            if run_section("2-supplier"):
                # the Dashboard's mill names, and the supplier page and a Prices page on paper
                page = tab()
                open_at(page, "dashboard")
                page.wait_for_selector(".pg .alert-head .linkish")
                page.locator(".pg .alert-head .linkish").first.click()
                page.wait_for_selector(".dhead h1")
                page.wait_for_timeout(500)
                where["supplier"] = page.url.split("#", 1)[1]
                count, _, text = pdf_text(page.pdf())
                check("Dashboard: a mill's name opens its supplier page", "#supplier/" in page.url and "Questions for the next meeting" in page.inner_text(".main"))
                check("The supplier page prints with no page's print rules but its own (no @page set anywhere)", not page.evaluate(PAGE_RULES)
                      and "Questions for the next meeting" in text and count >= 1, f"{count} pages")
                off = type_on_paper(page, [".dhead h1", ".stile .sb"])
                check("The supplier page prints its type at the size it has on screen (nothing zooms or scales it in print)", not off, "; ".join(off))
                page.context.close()
                # the questions' rupee figures (the cold review of 13 Dec 2026: never the same money twice): the server's answer
                # as it can come, made up in the browser (nothing saved): two purchases, one asked about in three questions, each
                # carrying its figure, the first with a twin at the same price added in; three quoted codes, the first question
                # naming two of them ("the same holds for"), then more questions on each
                sup_key = urllib.parse.unquote(where["supplier"].split("/", 1)[1])
                real_sp = app.api("/api/supplier?mill=" + urllib.parse.quote(sup_key, safe=""))

                def sup_answer(route):
                    d = json.loads(json.dumps(real_sp))
                    rows = d["bought"]["rows"]
                    # as rules/supplier.py writes them: each question of a purchase carries its figure, the first also its twin's
                    d["questions"]["bought"] = [
                        {"code": "MU-P1", "also": ["MU-TWIN"], "above_range": 20000 + 1111, "text": "Bought at Rs 150.00 a metre (1,000 m). First ask?"},
                        {"code": "MU-P1", "also": [], "above_range": 20000, "text": "Bought at Rs 150.00 a metre (1,000 m). Second ask?"},
                        {"code": "MU-P1", "also": [], "above_range": 20000, "text": "Bought at Rs 150.00 a metre (1,000 m). Third ask?"},
                        {"code": "MU-P2", "also": [], "above_range": 5000, "text": "Bought at Rs 120.00 a metre (500 m). Its ask?"},
                        {"code": "MU-P2", "also": [], "above_range": 5000, "text": "Bought at Rs 120.00 a metre (500 m). Another ask?"}]
                    made = {"source": "Fabric list", "id": None, "description": None, "route": None, "weave": None, "warp": None, "weft": None, "epi": None,
                            "ppi": None, "width": None, "should": 100.0, "price": 110.0, "gap": 10.0, "gap_pct": 10.0, "metres": 1000, "excess": 10000, "band": "Push",
                            "range": None, "problems": [], "why_unsure": None, "placeholders": [], "sheet_price": None, "first_quote": None, "rates": None,
                            "trust": None, "above_range_unsure": 0}
                    base = dict((rows or d["quoted"]["rows"] or [made])[0], source="Fabric list", tracked=None, duplicate_of=None)
                    d["quoted"]["rows"] = [dict(base, code="MU-QA", above_range=5000), dict(base, code="MU-QB", above_range=7000), dict(base, code="MU-QC", above_range=0)]
                    d["questions"]["quoted"] = [{"code": "MU-QA", "also": ["MU-QB"], "text": "MU-QA: first ask. (The same holds for MU-QB.)"},
                                                {"code": "MU-QA", "also": [], "text": "MU-QA: second ask."}, {"code": "MU-QB", "also": [], "text": "MU-QB: its own ask."},
                                                {"code": "MU-QC", "also": [], "text": "MU-QC: nothing above the range."}]
                    route.fulfill(status=200, content_type="application/json", body=json.dumps(d))
                page = tab()
                page.route(re.compile(r".*/api/supplier\?.*"), sup_answer)
                open_at(page, where["supplier"], None)
                page.wait_for_selector(".sp-page .spq .qs")
                figs = page.evaluate("() => [...document.querySelectorAll('.sp-page .spq ol.qs')].map(ol => [...ol.querySelectorAll('.spq-fig')].map(b => b.textContent))")
                want_b = [page.evaluate("v => lakh(v)", 21111), page.evaluate("v => lakh(v)", 5000)]
                want_q = [page.evaluate("v => lakh(v)", 12000)]
                n_items = page.evaluate("() => [...document.querySelectorAll('.sp-page .spq ol.qs')].map(ol => ol.children.length)")
                check("The supplier page's questions: a rupee figure only on the first question of each purchase (its twin at the same price "
                      "added in, as the server gives it) and of each quoted code (codes asked together summed), so no purchase's or quote's "
                      "rupees are shown twice", figs[:2] == [want_q, want_b] and not any(figs[2:]) and n_items[:2] == [4, 5] and not page.errors, f"{figs} want {want_q} {want_b} items {n_items} {page.errors[:3]}")
                page.context.close()
                page = tab()
                open_at(page, "yarn")
                off = type_on_paper(page, [".main .title", ".pg .rpt .count"])          # IA v3 D2: the table's count
                check("Yarn prices prints its type at the size it has on screen", not off, "; ".join(off))
                # the first yarn as the month's table shows it (GP, 14 Dec 2026): its Yarn first
                first = app.api("/api/yarn-prices")["rows"][0]["key"]
                doc = _pdf(page.pdf())
                check("Yarn prices on paper: the yarn master's table starts on page 1 (a card with a table is not pushed whole to the next page)",
                      first in doc[0].get_text(), f"{doc.page_count} pages; page 1: {doc[0].get_text()[-160:]!r}")
                page.context.close()
                page = tab("dark")
                open_at(page, where["supplier"], None)
                page.wait_for_selector(".dhead h1")
                edges = paper_edges(page.pdf(print_background=True))
                check("A page of the shell printed in dark colours with background graphics ticked prints on white paper (the supplier page)", white(edges), str(edges))
                page.context.close()

            if run_section("2-prices"):
                # a rate table saved (Dec 11 E: a figure on the one sheet, then the rates put back as they were), prices brought in, a
                # cotton price added with Enter
                page = tab()
                open_at(page, "ratecard/Quantity_Terms")          # Dec 11 E8: the sheet scrolled to Order quantity
                terms0 = app.api("/api/table/Quantity_Terms")          # as read: put back below, Basis too (no placeholder cleared)
                qbox = page.locator(".pg .rs-table[data-table='Quantity_Terms'] :is(tbody tr, .ag-row)").first.locator("input.rs-in").first
                q_col, q_was = qbox.get_attribute("data-col"), qbox.input_value()
                qbox.fill(f"{float(q_was.replace(',', '')) + 1:g}")
                if page.locator(".pg .rs-source").is_visible():
                    page.fill(".pg .rs-source", "Checked in the browser")
                page.click(".pg [data-act=save]")
                page.wait_for_function("() => document.querySelector('.scrim.confirm') || /one rate version/.test((document.querySelector('#toast') || {}).textContent || '')")
                if page.locator(".scrim.confirm").count():
                    page.click(".scrim.confirm button.fill")
                page.wait_for_function("() => /one rate version/.test((document.querySelector('#toast') || {}).textContent || '')")
                terms = app.api("/api/table/Quantity_Terms")
                saved_q = terms["rows"][0][terms["columns"].index(q_col)]
                app.api("/api/table/Quantity_Terms", {"columns": terms0["columns"], "rows": terms0["rows"],          # as it was (going back to a
                                                      "base_version": app.api("/api/table/Quantity_Terms")["rate_version"]}, method="PUT")   # version needs roles on)
                check("Rate tables: a figure typed on the sheet is saved to the rate master (one rate version); the table put back as it was",
                      abs(float(saved_q) - float(q_was.replace(",", "")) - 1) < 1e-9 and "Saved: 1 table, one rate version" in page.inner_text("#toast")
                      and app.api("/api/table/Quantity_Terms")["rows"] == terms0["rows"] and not page.errors,
                      f"{q_col} {q_was} {saved_q} {page.errors[:3]}")
                page.context.close()

                def bring_in(page):
                    """Bring in prices: the yarn prices file read and its rows sent to review."""
                    open_at(page, "intake")
                    page.set_input_files("#in-file", files["prices"])
                    page.wait_for_selector(".pg table.edit :is(tbody tr, .ag-row), #map-count")
                    if page.locator("#map-count").count():          # a table was read: say which column is which, then review
                        wa_pick(page, "#map-count", "Count")          # the new look (13 Dec 2026): Web Awesome's selects
                        named.append(page.get_by_role("combobox", name="Count column").count() == 1 and page.get_by_role("combobox", name="Yarn description column").count() == 1)
                        wa_pick(page, "#map-low", "Rate")
                        wa_pick(page, "#map-yarn", "Yarn")
                        page.click(".pg wa-button:has-text('Send to review')")
                        page.wait_for_selector(".pg table.edit :is(tbody tr, .ag-row)")
                page = tab()
                market = len(app.api("/api/table/Market_Yarn")["rows"])
                named = []          # the cold review (13 Dec 2026): each Web Awesome control named for a screen reader
                bring_in(page)
                page.click(".pg wa-button:has-text('Add to market reference')")
                page.wait_for_function("() => location.hash === '#yarn'")
                check("Bring in prices: the reviewed rows reach the market reference, and Yarn prices opens",
                      len(app.api("/api/table/Market_Yarn")["rows"]) == market + 2 and "2 rows added" in page.inner_text("#toast") and not page.errors, str(page.errors[:3]))
                check("Bring in prices: the column pickers are named for a screen reader (their label, not only the one drawn above them)", named == [True], str(named))
                page.context.close()
                page = tab()
                open_at(page, "cotton-in")          # IA v3 D5: the form is Cotton prices > Bring in prices; saved, Cotton prices opens
                page.evaluate("document.querySelector('.cotin-add').open = true")          # GP 17 Dec 2026 (stage 3): the form is folded under Add a price
                page.fill("#cot-price input", "55800")          # the new look (13 Dec 2026): Web Awesome's boxes (their input inside)
                page.fill("#cot-source input", "browser check")
                page.press("#cot-price input", "Enter")
                page.wait_for_function("() => location.hash === '#cotton'")
                page.wait_for_function("() => /55,800/.test((document.querySelector('.pg .cot-big') || {}).textContent || '')")
                check("Cotton prices: a price added with Enter is saved and shown", app.api("/api/cotton")["points"][-1][1] == 55800
                      and "Cotton price added" in page.inner_text("#toast") and not page.errors, str(page.errors[:3]))
                page.context.close()
                # the cold review (13 Dec 2026): Exchange rates > Bring in: the source cleared ("No source (a Placeholder)") is saved
                # as a Placeholder, never under the first source (its value attribute); and every box is named for a screen reader
                page = tab()
                open_at(page, "cotton-in")
                page.evaluate("document.querySelector('.cotin-add').open = true")          # GP 17 Dec 2026 (stage 3): the form is folded under Add a price
                page.wait_for_function("() => !!customElements.get('wa-input') && document.querySelector('#cot-price').matches(':defined')")
                cot_named = [page.get_by_role(r, name=n).count() for r, n in (("spinbutton", "Rs per candy"), ("textbox", "Source"))]
                open_at(page, "fx-in")
                page.click("[data-fx='upload']")         # GP, 17 Dec 2026: the two forms are folded behind Upload a file (old months)
                page.wait_for_function("() => !!customElements.get('wa-select') && document.querySelector('#fx-source').matches(':defined')")
                fx_named = [page.get_by_role(r, name=n).count() for r, n in (("textbox", "Currency"), ("spinbutton", "Rupees per unit"), ("combobox", "Source"),
                                                                            ("textbox", "Where the figure is from"))]
                first_src = page.evaluate("document.querySelector('#fx-source').value")
                page.fill("#fx-cur input", "EUR")
                page.fill("#fx-month", "2026-10")
                page.fill("#fx-rate input", "91.5")
                page.locator("#fx-source").hover()
                page.locator("#fx-source").get_by_role("button", name="Clear entry").click()          # as a person clears it
                page.click(".pg wa-button:has-text('Enter the rate')")
                page.wait_for_function("() => location.hash === '#fx'")
                eur = [r for r in app.api("/api/fx-rates")["rates"] if r["currency"] == "EUR" and r["month"][:7] == "2026-10" and not r.get("removed_at")]
                check("Exchange rates: a rate entered with the source cleared is saved as a Placeholder (no source), never under the first source; "
                      "the Bring in boxes of Exchange rates and Cotton prices are named for a screen reader",
                      bool(first_src) and [r["source"] for r in eur] == ["Placeholder"] and fx_named == [1, 1, 1, 1] and cot_named == [1, 1] and not page.errors,
                      f"{first_src!r} {eur} {fx_named} {cot_named} {page.errors[:3]}")
                page.context.close()

                # a mill cost sheet's draft applied
                page = tab()
                open_at(page, "costsheets")
                page.set_input_files("#cs-file", files["costsheet"])
                page.wait_for_selector(".pg tbody input[type=checkbox]")
                draft = app.api("/api/costsheet")["drafts"][0]
                page.locator(".pg tbody input[type=checkbox]").first.check()
                apply = page.locator(".pg .card-head .cs-apply")          # the new look (13 Dec 2026): Web Awesome's button
                apply.click()           # part P2's review: asked in the one confirm box (it was a press-twice button)
                page.wait_for_selector(".scrim.confirm")
                asked = page.inner_text(".scrim.confirm .dialog")
                page.keyboard.press("Escape")
                page.wait_for_timeout(300)
                kept = draft["id"] in {d["id"] for d in app.api("/api/costsheet")["drafts"]} and page.locator(".scrim.confirm").count() == 0
                apply.click()
                page.wait_for_selector(".scrim.confirm")
                page.locator(".scrim.confirm").get_by_role("button", name="Change 1 rate").click()
                page.wait_for_selector(".pg .notice.info:has-text('Applied.')")
                check("Mill cost sheets: a ticked draft is applied after asking in the one confirm box (Escape keeps it; the box's own button applies it)",
                      "Change 1 rate in the rate master?" in asked and kept and draft["id"] not in {d["id"] for d in app.api("/api/costsheet")["drafts"]}
                      and not page.errors, f"{asked!r} {kept} {page.errors[:3]}")
                # a change of rates (the draft just applied) holds up no page: Right cost is worked out again in the background,
                # showing the rows last worked out meanwhile, so Create cost, Right cost and the Dashboard answer at once
                took, t_from = {}, time.time()
                for name, path, body in (("Create cost's costing", "/api/cost", masters.EXAMPLE_ROW), ("Right cost", "/api/costs", None),
                                         ("the Dashboard", "/api/insights", None), ("the quote alerts", "/api/alerts", None)):
                    t0 = time.time()
                    app.api(path, body)
                    took[name] = round(time.time() - t0, 1)
                fast = max(took.values()) <= 10
                check("After a change of rates every page answers at once (within 10 s each; Right cost is worked out again in the background)",
                      fast, str(took) + ("" if fast else "\n  the app server's slow requests then (its own record):\n" + app.slow_requests(t_from - 60, time.time() + 1)))
                page.context.close()

                # the rate master's lists are read afresh for each popup: a yarn added since (by someone else) shows without a reload
                page = tab()
                open_at(page, "rightcost", None)          # New cost is only on Right cost (IA v3 Q8)
                page.wait_for_selector(".main .fab")

                def warp_yarns():
                    page.click(".fab")
                    page.wait_for_selector(".popup .step")
                    page.click(".popup button:has-text('Load the example')")
                    page.wait_for_selector(".popup .hero .big")
                    page.click(".popup .step-head[data-step=yarn]")
                    page.wait_for_selector(".popup #f-warp-yarn")
                    got = page.locator(".popup #f-warp-yarn option").all_inner_texts()
                    page.keyboard.press("Escape")
                    page.wait_for_function("() => !document.querySelector('.scrim[data-popup]')")
                    return got
                first = warp_yarns()
                yarn_table = app.api("/api/table/Yarn_Rates")
                app.api("/api/table/Yarn_Rates", {"columns": yarn_table["columns"], "rows": yarn_table["rows"] + [["Cotton 99S", "Cotton", "99S", 99, 500, time.strftime("%Y-%m-%d"), "Browser check"]],
                                                    "base_version": yarn_table["rate_version"]}, method="PUT")
                second = warp_yarns()
                app.api("/api/table/Yarn_Rates", {"columns": yarn_table["columns"], "rows": yarn_table["rows"],
                                                  "base_version": app.api("/api/table/Yarn_Rates")["rate_version"]}, method="PUT")     # as it was
                check("Create cost reads the rate master's lists afresh each time the popup opens: a yarn added since shows without a reload",
                      not any("Cotton 99S" in o for o in first) and any("Cotton 99S" in o for o in second) and not page.errors, f"{len(first)} then {len(second)} yarns, {page.errors[:3]}")
                page.context.close()

                # stage 5: a dated yarn rate entered on Yarn prices shows in its card and moves the purchase orders of that month
                rows = app.costs()
                pos = [r for r in rows if r["source"] == "Purchase orders" and (r.get("rates") or {}).get("month") and r["warp"] == r["weft"]]
                po = pos[0]
                yarn, month, label = po["warp"], po["rates"]["month"], po["rates"]["label"]
                other = next((r for r in rows if r["source"] == "Purchase orders" and yarn in (r["warp"], r["weft"])
                              and (r.get("rates") or {}).get("month") not in (None, month)), None)
                rate = round(next(y["rate"] for y in app.api("/api/meta")["yarns"] if y["key"] == yarn) * 1.2, 2)
                # GP, 14 Dec 2026: Yarn prices no longer has the dated rates card ("Enter a dated rate" not required: prices are
                # typed in the month's table); the dated rate is entered through its own address, as the card sent it
                said_ = app.api("/api/dated-rates", {"yarn_key": yarn, "month": month, "rate": rate, "low": None, "high": None, "note": "browser check",
                                                     "rests_on": "circular", "gst": False})
                kept_ = [e for e in app.api("/api/dated-rates")["entries"] if e.get("yarn_key", e.get("key")) == yarn and str(e.get("month", ""))[:7] == str(month)[:7]]
                check("Dated yarn rates: a dated rate entered (POST /api/dated-rates) is kept for its yarn and month",
                      bool(said_) and len(kept_) == 1, f"{said_} {kept_[:2]}")
                moved = None
                for _ in range(120):
                    rows = app.costs()
                    moved = next(r for r in rows if r["source"] == "Purchase orders" and r["code"] == po["code"])
                    if moved["rates"].get("dated"):
                        break
                    time.sleep(1)
                still = other and next(r for r in rows if r["source"] == "Purchase orders" and r["code"] == other["code"])
                check("The dated rate moves the purchase orders of that month (on the dated rate, at a higher should-cost), and no other month's",
                      moved["rates"].get("dated") and moved["should"] > po["should"] and (not other or abs(still["should"] - other["should"]) < 0.005),
                      f"{po['code']} {po['should']} -> {moved['should']} ({moved['rates_of']}); other month {other and other['should']} -> {still and still['should']}")

                # stage 5: Bring in prices adds the reviewed rows as dated yarn rates, after asking the month and whether GST is in
                month2 = next(o["month"] for o in app.api("/api/dated-rates")["orders"] if o["month"] != month)
                page = tab()
                bring_in(page)
                page.click(".pg wa-button:has-text('Add as dated yarn rates')")
                page.wait_for_selector(".pg .dr-card .dr-months")
                say = lambda: page.inner_text(".pg .dr-card [aria-live]")
                unasked = page.locator(".pg .dr-card .dr-months").all_inner_texts()
                for row, key in ((1, "Cotton 40S"), (2, "Cotton 60S")):
                    page.select_option(f".pg .dr-card select[aria-label='Yarn of the yarn master for row {row}']", key)
                add = page.locator(".pg .dr-card button:has-text('Add the dated rates')")
                add.click()
                page.wait_for_function("() => /Choose the month/.test(document.querySelector('.pg .dr-card [aria-live]').textContent)")
                no_month = say()
                page.fill("#dr-in-month", month2)
                page.dispatch_event("#dr-in-month", "change")
                label2 = next(o["label"] for o in app.api("/api/dated-rates")["orders"] if o["month"] == month2)
                page.wait_for_function("l => [...document.querySelectorAll('.pg .dr-card .dr-months')].every(td => td.textContent === l)", arg=label2)
                add.click()
                page.wait_for_function("() => /include GST/.test(document.querySelector('.pg .dr-card [aria-live]').textContent)")
                no_gst = say()
                page.check("#dr-in-gst-no")
                add.click()
                page.wait_for_function("() => /dated rates added/.test(document.querySelector('.pg .dr-card [aria-live]').textContent)")
                added = say()
                entries = {(e["yarn_key"], e["month"], e["rate"]) for e in app.api("/api/dated-rates")["entries"]}
                check("Bring in prices: Add as dated yarn rates asks the month, then whether the prices include GST",
                      set(unasked) == {"choose the month above"} and "Choose the month" in no_month and "include GST" in no_gst, f"{unasked} {no_month!r} {no_gst!r}")
                check("Bring in prices: the rows are added as dated yarn rates of the month chosen", added.startswith("2 dated rates added from 2 rows")
                      and {("Cotton 40S", month2, 352), ("Cotton 60S", month2, 430)} <= entries and not page.errors, f"{added!r} {page.errors[:3]}")
                page.context.close()

            if run_section("2-packageb"):
                # UI package B (the cold UI reviews of 30 Nov 2026): numbers that could mislead a buyer
                # 1. each row says whether the tool is sure of its verdict, and the default ranking keeps the unsure ones apart
                rows_b = app.costs()
                page = tab()
                open_at(page, "rightcost", None)
                page.wait_for_selector(".grid :is(tbody tr, .ag-row) td .code")
                # IA v3 (part G6): the Costing view says Firm or Tool unsure under each verdict (its reasons on hover)
                shown_b = page.evaluate("""() => { const at = [...document.querySelectorAll('.grid :is(thead th, .ag-header-cell)')].findIndex(t => t.dataset.col === 'band');
                    return { at, sort: ([...document.querySelectorAll('.selbtn')].map(b => b.textContent).find(t => t.startsWith('Push on sure')) || [...document.querySelectorAll('.selbtn')].map(b => b.textContent).join(' | ')),
                             rows: [...document.querySelectorAll('.grid :is(tbody tr, .ag-row)')].map(tr => [(tr.querySelector('td .code') || {}).textContent || '', (((tr.cells || tr.querySelectorAll('.ag-cell'))[at] || tr).querySelector('.rc-l2') || {}).textContent || '']) } }""")
                by_code_b = {r["code"]: r for r in rows_b if r["source"] == "Fabric list"}      # Right cost's own page: the fabric list (part F1)

                def tier_b(c):
                    r = by_code_b.get(c) or {}
                    t = r.get("trust")
                    return 3 if not t else 2 if t["level"] != "firm" else 0 if r["band"] == "Push" else 1
                tiers = [tier_b(c) for c, _ in shown_b["rows"]]
                # Stage 4 (GP, 16 Dec 2026): the server's Firm / Tool unsure read Sure / Not sure
                plain_b = {"Firm": "Sure", "Tool unsure": "Not sure"}
                # the line's second row may start with "Check first" (GP, 16 Dec 2026, Stage 2: a quote more than 10% off
                # should-cost), its own tag ahead of the trust word, once the marks have come: the trust word follows it
                word_b = lambda b: re.sub(r"^\s*Check first\s*", "", b)
                badges = all(plain_b.get(((by_code_b.get(c) or {}).get("trust") or {}).get("label", "").split(":")[0], "") == word_b(b) for c, b in shown_b["rows"])
                firm_push = [r for r in rows_b if r["source"] == "Fabric list" and (r.get("trust") or {}).get("level") == "firm" and r["band"] == "Push"]
                unsure_any = any((r.get("trust") or {}).get("level") == "unsure" for r in rows_b if r["source"] == "Fabric list")
                check("Package B: each Right cost row says whether the tool is sure of its verdict (Sure, or Not sure and why: Stage 4's words), as the server worked it out",
                      shown_b["at"] >= 0 and bool(shown_b["rows"]) and badges and (unsure_any or not any(word_b(b).startswith("Not sure") for _, b in shown_b["rows"])),
                      f"{shown_b['at']} {shown_b['rows'][:4]}")
                check("Package B: the default sort is Push on sure verdicts first (Stage 4's words), then the other firm ones, then the unsure ones, then those with no verdict",
                      shown_b["sort"].startswith("Push on sure verdicts first") and tiers == sorted(tiers) and (not firm_push or tiers[0] == 0) and not page.errors,
                      f"{shown_b['sort']!r} {tiers[:30]} {page.errors[:3]}")
                page.context.close()
                # 2. the Fab group page: the cheapest regular mill as a benchmark beside the usual range
                grp_b = app.api("/api/groups/" + rich["group"])
                page = tab()
                open_at(page, "group/" + rich["group"], None)
                page.wait_for_selector(".main .dhead h1")
                page.wait_for_selector(".main .sec h2:has-text('By mill')")
                gtext = page.evaluate("() => document.querySelector('.main').textContent")      # as written (headings are shown in capitals)
                bm = grp_b["benchmark"]
                check("Package B: the Fab group page shows each mill's median against the cheapest regular mill beside its median against the group, and the saving as an upper bound",
                      "Median against the cheapest regular mill" in gtext and "Median against the group" in gtext
                      and ((bm["mill"] and f"Cheapest regular mill: {bm['mill']}" in gtext and ("upper bound" in gtext.lower() or bm["why"])) or (not bm["mill"] and "Cheapest regular mill: none" in gtext))
                      and not page.errors, f"{bm} {page.errors[:3]}")
                page.context.close()
                # 3. no training yet: the forecast says so plainly and shows no figure ahead; Budget too
                page = tab()
                open_at(page, "forecast")
                page.wait_for_selector(".pg #yf-yarn")
                page.wait_for_selector(".pg .stat:has-text('In 12 months')")
                ft = page.inner_text(".pgbox > .pg")
                in12 = page.inner_text(".pg .stat:has-text('In 12 months')")
                check("Package B: with no training the Yarn forecast says 'No forecast yet — the forecast has not been worked out', offers \"Work out the forecast\", and shows no figure ahead or interval",
                      "No forecast yet — the forecast has not been worked out" in ft and page.locator(".pg .yf-empty wa-button:has-text('Work out the forecast')").count() == 1
                      and "Rs" not in in12 and "No forecast yet" in in12 and "95% low" not in ft and "12 months ahead" not in ft and not page.errors,
                      f"{in12!r} {ft[:300]!r} {page.errors[:3]}")
                page.context.close()
                code_b = next(r["code"] for r in rows_b if r["source"] == "Purchase orders" and r.get("choices") and r["warp"])
                want_b = app.api("/api/budget", {"codes": [code_b]})
                page = tab()
                open_at(page, "budget")
                page.fill(".pg #bg-codes textarea", code_b)
                page.click(".pg wa-button:has-text('Work out')")
                page.wait_for_selector(".pg .yf-rests .notice", timeout=120000)
                bt_b = page.inner_text(".pgbox > .pg")
                pred_b = page.inner_text(".pg .stat:has-text('Predicted')")
                check("Package B: with no training Budget says there is no forecast, gives no predicted figure, and says when the previous month is today's only for want of dated rates",
                      want_b["no_forecast"] and want_b["total"]["predicted"] is None and "No forecast yet" in bt_b and "Rs" not in pred_b
                      and (not want_b["total"]["previous_is_today"] or "The same as today's: there is no dated yarn rate" in bt_b) and not page.errors,
                      f"{pred_b!r} {want_b['total']} {bt_b[:300]!r} {page.errors[:3]}")
                page.context.close()
                # 4. status and remarks are kept on the server, and a browser's own (kept there before) are moved in once
                key_b = "Purchase orders|" + rich["code"]
                page = tab(who="buyer.b@example.com")
                page.context.add_init_script("try { if (!sessionStorage.getItem('rc-seeded')) { sessionStorage.setItem('rc-seeded', '1'); localStorage.setItem('rc-edits', "
                                             + json.dumps(json.dumps({key_b: {"status": "To negotiate", "remarks": "kept in this browser"}})) + "); } } catch (e) {}")
                open_at(page, "item/" + key_b, None)
                page.wait_for_selector("#f-status")
                page.wait_for_function("k => { try { return !localStorage.getItem('rc-edits') && !!localStorage.getItem('rc-edits-moved'); } catch (e) { return false; } }", arg=key_b, timeout=30000)
                moved_b = app.api("/api/item-status")["items"].get(key_b) or {}
                itext = page.inner_text(".main")
                check("Package B: status and remarks kept in a browser are moved to the server once (with who and when), and the Item tab says they are kept on the server",
                      moved_b.get("status") == "To negotiate" and moved_b.get("remarks") == "kept in this browser" and moved_b.get("by") == "buyer.b@example.com"
                      and "kept on the server" in itext and "this browser only" not in itext and not page.errors, f"{moved_b} {page.errors[:3]}")
                page.wait_for_function(WA_SETTLED)          # the new look: the page is drawn again once Web Awesome is in; act after that
                page.click(".main :is(button, wa-button):has-text('Edit status and remarks')")
                page.evaluate(SET_VALUE, ["#f-status", "In negotiation"])
                page.fill(":is(input#f-remarks, #f-remarks input)", "asked for the break-up")
                page.click(".main .d-acts :is(button.btn.fill, wa-button[variant=brand]):has-text('Save')")
                # (the moved values already say "Last changed by buyer.b@example.com": wait for the save itself to land on the server;
                # on GitHub's run of ff0908c the check read the server before it had)
                for _ in range(120):
                    now_b = app.api("/api/item-status")["items"].get(key_b) or {}
                    if now_b.get("status") == "In negotiation":
                        break
                    time.sleep(0.25)
                page.wait_for_function("k => document.querySelector('.main').textContent.includes('Last changed by buyer.b@example.com')", arg=key_b, timeout=30000)
                log_b = app.api("/api/item-status/log?key=" + urllib.parse.quote(key_b))["log"]
                page.context.close()
                other = tab()
                open_at(other, "item/" + key_b, None)
                other.wait_for_selector("#f-status")
                other.wait_for_function("() => document.querySelector('#f-status').value === 'In negotiation'", timeout=30000)
                check("Package B: a status and remark saved on the Item tab are on the server for everyone (another browser shows them), with each change recorded",
                      now_b.get("status") == "In negotiation" and now_b.get("remarks") == "asked for the break-up" and other.input_value(":is(input#f-remarks, #f-remarks input)") == "asked for the break-up"
                      and [e["how"] for e in log_b] == ["typed", "moved from a browser"] and not other.errors, f"{now_b} {log_b} {other.errors[:3]}")
                # 5. the Log tab (the second review of package B): each change once, in a browser that never kept status and remarks of
                # its own too, with who made it ("not signed in" where the sign-in names no one, as off Azure) and the app's date form
                other.wait_for_function(WA_SETTLED)
                other.click(".main :is(button, wa-button):has-text('Edit status and remarks')")
                other.evaluate(SET_VALUE, ["#f-status", "Agreed"])
                other.click(".main .d-acts :is(button.btn.fill, wa-button[variant=brand]):has-text('Save')")
                other.wait_for_function("() => document.querySelector('.main').textContent.includes('Last changed')", timeout=30000)
                other.click(".main .tabs .tab:has-text('Log')")
                other.wait_for_function("() => [...document.querySelectorAll('.main table.lg tbody tr')].some(t => /Status/.test(t.querySelector('.lg-field').textContent) && /^Agreed/.test(t.querySelector('.lg-to').textContent))", timeout=30000)
                log_lines = other.evaluate("() => [...document.querySelectorAll('.main table.lg tbody tr')].map(t => [...t.cells].map(c => c.textContent))")
                agreed = [x for x in log_lines if "Status" in x[3] and x[5].startswith("Agreed")]
                check("Package B: the Log tab (GP, 18 Dec 2026: a table as WFX's, When · Action · Changed by · Field · From · To · Where) shows each change of "
                      "status and remarks once, with who made it and when as the app writes a time (\"30 Nov 26 11:43 AM\", India time), and never a change of "
                      "this browser as if it were from before the server kept them",
                      len(agreed) == 1 and not any(x[6] == "This browser only" for x in log_lines) and any(x[2] == "buyer.b@example.com" for x in log_lines)
                      and any(x[2] == "Not signed in" for x in agreed) and all(re.match(r"^\d\d [A-Z][a-z]{2} \d\d \d{1,2}:\d\d [AP]M$", x[0]) for x in log_lines)
                      and not other.errors, f"{log_lines[:6]} {other.errors[:3]}")
                other.context.close()
                app.api("/api/item-status", {"changes": {key_b: {"status": "", "remarks": ""}}})
                # 6. the Suppliers tab counts firm Push rows and their rupees, the unsure ones apart, as each supplier's page does
                page = tab()
                open_at(page, "suppliers", None)          # Purchases > Supplier (part F1)
                page.wait_for_selector(".suptab :is(tbody, .ag-row) td[data-col=name] .code")
                sup_rows = page.evaluate("""() => { const head = [...document.querySelectorAll('.suptab :is(thead th, .ag-header-cell)')].map(t => t.textContent.replace(/[▲▼]/g, '').trim());
                    const at = w => head.findIndex(t => t.startsWith(w)), num = t => Number(String(t).replace(/[^0-9.]/g, '') || 0);
                    return { head, rows: [...document.querySelectorAll('.suptab :is(tbody tr, .ag-row)')].map(tr => ({ name: tr.querySelector('td[data-col=name] .code').textContent,
                      push: num((tr.cells || tr.querySelectorAll('.ag-cell'))[at('Push, firm')].textContent), rs: num((tr.cells || tr.querySelectorAll('.ag-cell'))[at('Rs paid above range (Push, firm)')].textContent),
                      unsure: (tr.cells || tr.querySelectorAll('.ag-cell'))[at('Push, tool unsure')].textContent })) } }""")
                api_s = {x["name"]: x for x in app.api("/api/suppliers")["suppliers"]}
                agree = [r for r in sup_rows["rows"] if r["name"] in api_s]
                page.click(".suptab :is(thead th, .ag-header-cell)[data-col=bought_above_range]")
                page.wait_for_function("() => document.querySelector('.suptab :is(th, .ag-header-cell)[data-col=bought_above_range]').getAttribute('aria-sort') && supList.L.loaded && !supList.L.loading && !document.querySelector('.suptab tr.skel, .rpag.suptab:not([data-drawn])')")
                first = page.evaluate("() => [...document.querySelectorAll('.suptab :is(tbody tr, .ag-row)')].map(tr => tr.querySelector('td[data-col=name] .code').textContent)")
                check("Package B: the Suppliers tab gives each mill's firm Push fabrics and their rupees above the range (the unsure ones in a column apart), "
                      "equal to the supplier page's figures, and sorts by them",
                      agree and all(r["push"] == api_s[r["name"]]["bought_push"] and abs(r["rs"] - api_s[r["name"]]["bought_above_range"]) <= 1
                                    and (r["unsure"].strip() == "0") == (api_s[r["name"]]["bought_push_unsure"] == 0) for r in agree)
                      and "Push, tool unsure: fabrics, Rs above range (not in the totals)" in sup_rows["head"] and len(first) == len(sup_rows["rows"]) and not page.errors,
                      f"{sup_rows['head']} {[(r, api_s.get(r['name'], {}).get('bought_push'), api_s.get(r['name'], {}).get('bought_above_range')) for r in sup_rows['rows'][:3]]} {page.errors[:3]}")
                page.context.close()
                # 8. the second review: on a phone an unsure row's gap is not called "Overpaid"; the saved searches name each once
                uns = next((r for r in app.costs() if r["source"] == "Fabric list" and (r.get("trust") or {}).get("level") == "unsure" and (r.get("excess") or 0) > 0), None)
                if uns:
                    page = device("iPhone SE")
                    open_at(page, "rightcost", None)
                    # the cards drawn, not their grey outline (.skcards, no code yet): typed while the first answer was still being
                    # drawn, the search could be lost as the toolbar was drawn again (a solo run, 12 Dec 2026); search_cards
                    search_cards(page, uns["code"])
                    ctext = page.inner_text(".cards .card")
                    names = page.evaluate("() => CONFIG.modules.costs.savedSearches.map(x => x.name)")
                    check("Package B: on a phone a row the tool is unsure of shows its gap as \"Gap Rs (total)\", not \"Overpaid\", and its badge whole; each saved search is offered once",
                          ("Gap Rs (total)" in ctext or "Gap Rs, total (quote)" in ctext) and "Overpaid" not in ctext and re.sub(r"^Tool unsure", "Not sure", uns["trust"]["label"]) in ctext and len(names) == len(set(names)) and not page.errors,
                          f"{uns['code']} {ctext[:300]!r} {names}")
                    page.context.close()
                # 10. the third cold review (9c19945)
                # a. the Suppliers tab's unsure rupees are the supplier page's and the Dashboard's to the rupee (each row to the
                #    paisa as Python rounds, summed unrounded, rounded once); with "Tool sure?: Firm" on, the tab says the unsure are left out
                page = tab()
                open_at(page, "suppliers", None)          # Purchases > Supplier (part F1)
                page.wait_for_selector(".suptab :is(tbody, .ag-row) td[data-col=name] .code")
                uns_rows = page.evaluate("""() => { const head = [...document.querySelectorAll('.suptab :is(thead th, .ag-header-cell)')].map(t => t.textContent.replace(/[▲▼]/g, '').trim());
                    const at = head.findIndex(t => t.startsWith('Push, tool unsure'));
                    return [...document.querySelectorAll('.suptab :is(tbody tr, .ag-row)')].map(tr => [tr.querySelector('td[data-col=name] .code').textContent, (tr.cells || tr.querySelectorAll('.ag-cell'))[at].textContent.trim()]); }""")
                rounding = page.evaluate("() => [paisa(174.35 * 1.1), paisa(0.125), paisa(0.375), paisa(2.675), paisa(-1.005), paisa(191.785)]")
                want_r = [round(174.35 * 1.1, 2), round(0.125, 2), round(0.375, 2), round(2.675, 2), round(-1.005, 2), round(191.785, 2)]
                unsure_rs = {n: int(re.sub(r"[^0-9]", "", t.split("Rs")[1])) if "Rs" in t else 0 for n, t in uns_rows}
                check("Package B, third review: the supplier list's unsure rupees equal the supplier page's and the Dashboard's to the rupee (to the paisa as the server rounds)",
                      rounding == want_r and unsure_rs and all(unsure_rs[n] == api_s[n]["bought_above_range_unsure"] for n in unsure_rs if n in api_s)
                      and any(api_s[n]["bought_above_range_unsure"] for n in unsure_rs if n in api_s) and not page.errors,
                      f"rounding {rounding} vs {want_r}; tab {unsure_rs} api {[(n, api_s[n]['bought_above_range_unsure']) for n in unsure_rs if n in api_s]}; {page.errors[:3]}")
                page.context.close()
                # b. on a phone: an unsure row's card has its gap figures grey and its band's stripe muted; a fabric's page fits
                #    the iPhone SE (title, badge and tabs wrap inside it); the supplier page says the unsure rupees as it says the firm
                if uns:
                    page = device("iPhone SE")
                    open_at(page, "rightcost", None)
                    # the searched card itself (search_cards), never a fixed 800 ms: the card read is the unsure code's (code below)
                    search_cards(page, uns["code"])
                    soft = page.evaluate("""() => { const c = document.querySelector('.cards .card'), mv = [...c.querySelectorAll('.figs .mv')], b = c.querySelector('.bar');
                        const col = e => getComputedStyle(e.querySelector('b')).color;
                        return { soft: mv.filter(m => m.classList.contains('soft')).map(m => m.querySelector('small').textContent), price: col(mv[0]), gap: mv.filter(m => m.classList.contains('soft')).map(col),
                                 bar: b.classList.contains('soft') && parseFloat(getComputedStyle(b).opacity) <= .5, code: c.querySelector('.code').textContent }; }""")
                    open_at(page, "item/" + "Purchase orders|" + uns["code"], None)
                    page.wait_for_selector(".dhead h1")
                    page.wait_for_timeout(500)
                    fits = page.evaluate("""() => [...document.querySelectorAll('.dhead, .dhead *, .tabs.dtabs, .tabs.dtabs .tab')].filter(e => e.getClientRects().length)
                        .filter(e => e.getBoundingClientRect().right > innerWidth + .5).map(e => e.tagName + '.' + e.className + ' ' + Math.round(e.getBoundingClientRect().right))""")
                    tabs_b = page.evaluate("[...document.querySelectorAll('.tabs.dtabs .tab')].map(t => t.getBoundingClientRect().height)")
                    mill_u = next((x for x in api_s.values() if x["bought_push_unsure"]), None)
                    apart = short = ""
                    if mill_u:
                        page.evaluate(f"location.hash = '#supplier/' + encodeURIComponent({json.dumps(mill_u['key'])})")
                        page.wait_for_selector(".stiles .stile .ss")
                        page.wait_for_timeout(600)
                        # the tile's detail is behind the ⓘ beside its label since the look of 13 Dec 2026 (its words in the tile all the same)
                        apart = page.evaluate("() => { const s = [...document.querySelectorAll('.stile .ss, .stile .pginfo-pop')].find(e => e.textContent.includes('apart: ')); return s ? [s.textContent, !!s.querySelector('.figshort')] : null; }")
                    short = page.evaluate("() => { const e = rsShort(1234567); return [e.textContent, e.dataset ? e.dataset.full : '']; }")
                    # the unsure rupees are written as the firm figure is (lakh: "Rs 1.03 lakh" from one lakh up), never the tap-for-full
                    # figure (rsShort); the made-up data first reached one lakh with the costing method of 8 Dec 2026
                    big = (mill_u or {}).get("bought_above_range_unsure", 0) >= 100000
                    check("Package B, third review: on a phone an unsure row's gap % and rupees are grey and its stripe muted; a fabric's page fits the iPhone SE, its tabs 44 px; "
                          "the supplier page says the unsure rupees short as it does the firm figure (Rs 12.3 lakh, the full figure a tap away)",
                          soft["code"] == uns["code"] and len(soft["soft"]) == 2 and all(g != soft["price"] for g in soft["gap"]) and soft["bar"] and not fits and min(tabs_b) >= 44
                          and short == ["Rs 12.3 lakh", "Rs 12,34,567"] and (not mill_u or (apart and ("lakh" in apart[0].split("apart: ")[1].split(" on ")[0]) == big)) and not page.errors,
                          f"card {soft} overflow {fits} tabs {tabs_b} short {short} apart {apart} ({mill_u and mill_u['bought_above_range_unsure']}) {page.errors[:3]}")
                    page.context.close()
                # c. a price chart's counts of piled points never sit on a line's label nor on one another (measured, not guessed)
                for size in (DESK, {"width": 1280, "height": 800}):
                    page = tab(size=size)
                    open_at(page, "rightcost", None)
                    page.wait_for_selector(".grid :is(tbody tr, .ag-row) td .code")
                    page.evaluate(f"RP_PURCH.openHistory({json.dumps(rich['code'])})")
                    page.wait_for_selector(".pdialog .pchart svg")
                    page.wait_for_timeout(600)
                    clash_c = page.evaluate("""() => { const out = []; const hit = (a, b) => a.left < b.right && a.right > b.left && a.top < b.bottom && a.bottom > b.top;
                        for (const s of document.querySelectorAll('.pdialog .pchart svg')) { const ml = [...s.querySelectorAll('.mlabel')].map(e => e.getBoundingClientRect()), pc = [...s.querySelectorAll('.pcount')].map(e => e.getBoundingClientRect());
                          pc.forEach((q, i) => { if (ml.some(m => hit(q, m)) || pc.some((o, j) => j !== i && hit(q, o))) out.push([Math.round(q.left), Math.round(q.top)]); }); } return [out, document.querySelectorAll('.pdialog .pcount').length]; }""")
                    check(f"Package B, third review: a price chart's counts of piled points (\u00D7n) clear its lines' labels and one another ({size['width']} px)",
                          not clash_c[0] and not page.errors, f"{clash_c} {page.errors[:3]}")
                    page.context.close()
                # 9. package C's offline guard covers B's changes: offline, "Edit status and remarks" and the settings' Save change nothing
                page = tab()
                open_at(page, "item/" + key_b, None)
                page.wait_for_selector("#f-status")
                page.context.set_offline(True)
                page.evaluate("() => dispatchEvent(new Event('offline'))")
                # the browser's own offline event comes a moment later and puts back the bar's plain "You're offline": let it come
                # first, or it can cover the refusal the click shows (a race seen on 12 Dec 2026)
                page.wait_for_function("() => navigator.onLine === false"); page.wait_for_timeout(500)
                page.click(".main :is(button, wa-button):has-text('Edit status and remarks')")
                page.wait_for_timeout(300)
                item_off = page.inner_text("#offline") if page.locator("#offline").count() else ""
                item_closed = page.locator("#f-status[disabled]").count() == 1
                page.context.set_offline(False)
                open_at(page, "settings/unsure")          # Dec 11 G: the sheet scrolled to Tool unsure
                page.wait_for_selector("#trust-settings input[data-name]")
                before_s = app.api("/api/app-settings")["log"]
                page.context.set_offline(True)
                page.evaluate("() => dispatchEvent(new Event('offline'))")
                page.wait_for_function("() => navigator.onLine === false"); page.wait_for_timeout(500)
                page.fill("#trust-settings input[data-name=trust_gap_pct]", "45")
                page.click(".pg [data-act=save]")          # Dec 11 G11: the sheet's one Save
                page.wait_for_timeout(500)
                set_off = page.inner_text("#offline") if page.locator("#offline").count() else ""
                page.context.set_offline(False)
                check("Package B with package C: offline, \"Edit status and remarks\" and the Calculation settings' Save say a connection is needed and change nothing",
                      "needs a connection" in item_off and item_closed and "needs a connection" in set_off and app.api("/api/app-settings")["log"] == before_s
                      and app.api("/api/app-settings")["settings"][2]["value"] == 30, f"{item_off!r} {item_closed} {set_off!r}")
                page.context.close()
                # 7. the trust flag's thresholds are on Rates and settings > Calculation settings, with the defaults as built
                page = tab()
                open_at(page, "settings/unsure")
                page.wait_for_selector("#trust-settings input[data-name]")
                vals = page.evaluate("() => Object.fromEntries([...document.querySelectorAll('#trust-settings input[data-name]')].map(i => [i.dataset.name, Number(i.value)]))")
                check("Package B: Rates and settings > Calculation settings shows Right cost's \"Tool unsure\" thresholds with the defaults as built, editable by an admin",
                      vals == {"trust_group_far": 1.5, "trust_group_orders": 3, "trust_gap_pct": 30, "trust_gap_purchases": 3, "above_min_pct": 1, "above_min_rs": 1, "outlier_far": 3}
                      and page.locator(".pg [data-act=save]").count() == 1 and not page.errors, f"{vals} {page.errors[:3]}")
                page.context.close()

            if run_section("2-forecast"):
                # stage 6: a source read from its saved copy into the review table and kept; the training that follows; a yarn's
                # forecast with its chart, months ahead and backtest; the budget view of a purchase-order fabric; our mills' prices
                page = tab()
                open_at(page, "forecast/sources")
                # stage 4 (GP, 17 Dec 2026): Data sources are folded under Bring in prices > Web sites
                page.wait_for_selector(".pg details.ib-allsrc > summary")
                if not page.evaluate("() => document.querySelector('.pg details.ib-allsrc').open"):
                    page.click(".pg details.ib-allsrc > summary")
                card = page.locator(".pg .yf-src", has_text="World Bank")
                card.locator("wa-button", has_text="Read the saved copy").click()
                page.wait_for_selector(".pg wa-button:has-text('Keep these figures')", timeout=120000)
                review = page.inner_text(".pg .yf-body")
                held_before = app.api("/api/yarn-data")["sources"][0]["held"]["points"]
                page.click(".pg wa-button:has-text('Keep these figures')")
                page.wait_for_function("() => { const b = document.querySelector('.pg .yf-body'); return !!b && /2 series, 404 monthly figures/.test(b.textContent); }", timeout=60000)
                check("Yarn forecast: a source's saved copy is read on the server into a review table (nothing kept until Keep), then kept",
                      "404 new" in review and held_before == 0 and app.api("/api/yarn-data")["sources"][0]["held"]["points"] == 404 and not page.errors,
                      f"{review[:200]!r} {page.errors[:3]}")
                page.context.close()
                for _ in range(600):
                    st6 = app.api("/api/forecast/status")
                    if not st6["training"]:
                        break
                    time.sleep(1)
                page = tab("dark")
                open_at(page, "forecast")
                page.wait_for_selector(".pg #yf-yarn")
                wa_pick(page, ".pg #yf-yarn", "Cotton 40S")
                page.wait_for_selector(".pg .card h2:has-text('Cotton 40S: the 12 months ahead')")
                text6 = page.evaluate("document.querySelector('.pg .yf-body').textContent")          # why and what it rests on: behind the ⓘ (GP, 17 Dec 2026)
                check("Yarn forecast: after the training a yarn shows its rate today and ahead, the model used or 'price stays as today' with why, "
                      "what it rests on (behind the ⓘ by its heading) and through which month, its 12 months ahead (in dark)",
                      st6["runs"][0]["status"] == "done" and "Rests on" in text6 and ("Price stays as today" in text6 or "clearly better" in text6)
                      and "Data through" in text6 and "Today's rate" in text6 and not page.errors, f"{st6['runs'][:1]} {text6[:300]!r} {page.errors[:3]}")
                page.context.close()
                fc_b = app.api("/api/forecast")
                flat_b = next((y for y in fc_b["yarns"] if y.get("flat") and y["yarn"] != "Cotton 40S"), None)
                if flat_b:
                    page = tab()
                    open_at(page, "forecast")
                    page.wait_for_selector(".pg #yf-yarn")
                    wa_pick(page, ".pg #yf-yarn", flat_b["yarn"])
                    page.wait_for_selector(f".pg .card h2:has-text('{flat_b['yarn']}: the 12 months ahead')")
                    ftext = page.inner_text(".pg .yf-body")
                # the live review (13 Dec 2026): the label said once above the list of every yarn (the card's heading; the list's
                # "Used" column says it of each flat yarn); the tiles ahead say "flat" beside their month
                tiles_b = page.inner_text(".pg .stat:has-text('In 6 months')") + page.inner_text(".pg .stat:has-text('In 12 months')") if flat_b else ""
                check("Package B: after a training, a yarn no model beat 'price stays as today' for is labelled 'No better than today's price: shown flat' in the main text, once, and its tiles ahead say flat",
                      fc_b["trained"] and (flat_b is None or (fc_b["flat_label"] == "No better than today's price: shown flat" and fc_b["flat_label"] in page.inner_text(".pg .yf-body .card h2")
                                                                and page.inner_text(".pg .yf-body > div:nth-child(2)").count(fc_b["flat_label"]) == 1 and "flat: today's rate" in tiles_b and not page.errors)),
                      f"{(flat_b or {}).get('yarn')} {page.errors[:3]}")
                if flat_b:
                    page.context.close()
                page = tab()
                code6 = next(r["code"] for r in app.costs() if r["source"] == "Purchase orders" and r["warp"] == "Cotton 40S")
                open_at(page, "budget")
                page.fill(".pg #bg-codes textarea", code6)
                page.click(".pg wa-button:has-text('Work out')")
                page.wait_for_selector(".pg .yf-rests .notice", timeout=120000)
                bt = page.inner_text(".pgbox > .pg")
                check("Budget: a purchase-order fabric costed on a previous month, today and a month ahead, with what each figure rests on",
                      "Predicted" in bt and code6 in bt and "Cotton 40S" in page.inner_text(".pg .yf-rests") and "With the mill cost sheets" in bt and not page.errors,
                      f"{bt[:300]!r} {page.errors[:3]}")
                bg_named = [page.get_by_role(r, name=n).count() for r, n in (("textbox", "Fabric codes"), ("combobox", "Month ahead"), ("combobox", "Previous month"),
                                                                            ("combobox", "or a Fab group"))]
                page.context.close()
                # the cold review (13 Dec 2026): Yarn forecast's Web Awesome controls named for a screen reader: a source's switch by
                # the source's name, each fibre's scope by its fibre, the yarn picked, Fabric cost ahead's boxes (above)
                page = tab()
                open_at(page, "forecast")
                page.wait_for_function("() => !!customElements.get('wa-select') && document.querySelector('.pg #yf-yarn').matches(':defined')")
                yf_named = [page.get_by_role("combobox", name="Yarn", exact=True).count()]
                open_at(page, "forecast/settings")
                page.wait_for_function("() => !!customElements.get('wa-switch') && !!document.querySelector('.pg wa-switch:defined')")
                yf_named += [page.get_by_role("switch", name="World Bank").count(), page.get_by_role("combobox", name="Scope for cotton").count(),
                             page.get_by_role("textbox", name="Add a fibre").count()]
                doc = page.evaluate("() => document.documentElement.scrollHeight - innerHeight")          # the hidden names never a second scroll
                check("Yarn forecast and Fabric cost ahead: the Web Awesome controls are named for a screen reader (a source's switch by its name), "
                      "and the hidden names give the page no second scroll",
                      yf_named == [1, 1, 1, 1] and bg_named == [1, 1, 1, 1] and doc <= 0 and not page.errors, f"{yf_named} {bg_named} {doc} {page.errors[:3]}")
                page.context.close()
                page = tab("light", PHONE)
                open_at(page, "forecast/mills")          # IA v3: Bring in prices > Our mills' prices; the form opens on "+ Add prices"
                page.click(".pg #ib-mills wa-button:has-text('+ Add prices')")
                page.select_option(".pg table.edit select[aria-label='Yarn']", "Polyester 75D")
                page.fill(".pg table.edit input[aria-label='Month']", "2026-10")
                page.fill(".pg table.edit input[aria-label='Rs/kg']", "151")
                page.fill(".pg table.edit input[aria-label='Mill']", "Browser Mill")
                page.click(".pg wa-button[data-add='prices']")
                page.wait_for_selector(".pg td:has-text('Browser Mill'), .pg .rpg-card:has-text('Browser Mill')", timeout=60000)          # part F3-B: a phone's prices as cards
                wide = page.evaluate("document.documentElement.scrollWidth")
                check("Our mills' prices: a price typed on a phone is added and listed (it feeds the fibres whose scope is our mills' prices)",
                      any(r["mill"] == "Browser Mill" for r in app.api("/api/yarn-data/prices")["rows"]) and wide <= 390 and not page.errors, f"{wide} {page.errors[:3]}")
                page.context.close()

            if run_section("2-classic"):
                # a bookmark of the retired earlier screens
                page = tab()
                page.goto(f"{app.base}/classic/")
                page.wait_for_function(DRAWN, arg=".pgbox > .pg", timeout=60000)
                check("A bookmark of the retired /classic opens the app at Home", page.url.rstrip("/").split("#")[0] == app.base and page.inner_text(".main .title") == "Home"
                      and not page.errors, page.url)
                page.context.close()

            if run_section("2-groups"):
                # stage 2's main paths: on a purchase order's page the price popup, and from it the Fab group; on the group's page a
                # code's price popup; the list of Fab groups searched and a group opened; Purchase files: an upload's detail, and
                # the purchase file that came with the code loaded again from the page (it changes nothing)
                page = tab()
                open_at(page, "item/Purchase orders|" + rich["code"], None)
                page.wait_for_selector(".dhead h1")
                page.click(".dicons button[aria-label='Price over time (purchase history)']")
                page.wait_for_selector(".pdialog .pchart svg circle.dotm")
                head = page.inner_text(".pdialog .phead h2")
                page.click(f".pdialog .acts :is(button, wa-button):has-text('Open Fab group {rich['group']}')")          # a wa-button since the look of 13 Dec 2026
                # the fabric's page has a heading of the same kind: wait for the group's own
                page.wait_for_function("g => (document.querySelector('.main .dhead h1') || {}).textContent === g", arg=rich["group"])
                check("Stage 2: a purchase order's page opens its price popup, and the popup opens its Fab group's page",
                      head == "Price over time: " + rich["code"] and page.locator(".pdialog").count() == 0 and page.inner_text(".main .dhead h1") == rich["group"]
                      and page.url.endswith("#group/" + rich["group"]) and not page.errors, f"{head!r} {page.url} {page.errors[:3]}")
                other = page.locator(".main button.code[title='Price over time for this code'] >> visible=true").first
                code = other.inner_text()
                other.click()
                page.wait_for_selector(".pdialog .pchart svg circle.dotm")
                check("Stage 2: on a Fab group's page, a code of the group opens its price popup", page.inner_text(".pdialog .phead h2") == "Price over time: " + code
                      and rich["codes"] >= 2 and not page.errors, f"{code} {page.errors[:3]}")
                page.context.close()
                # the usual range over time (GP, 28 Nov 2026): on the group page, a period chosen with the slider works the figures
                # out again (a view only), every purchase stays on the chart (those outside faded); "Last 12 months" puts it back; the
                # price popup has the same slider
                page = tab()
                open_at(page, where["group"], None)
                page.wait_for_selector(".main .pbar input[type=range]")
                page.wait_for_selector(".main .pchart svg circle.dotm")
                tile = lambda: page.inner_text(".main .stiles .stile:first-child .sb")
                dots0, n0_ = page.locator(".main .pchart svg circle.dotm").count(), tile()
                months = page.evaluate("() => +document.querySelector(\".main .pbar input[aria-label='From the month']\").max + 1")
                slide = """([label, v]) => { const i = document.querySelector(`.main .pbar input[aria-label='${label}']`); i.value = String(v);
                    i.dispatchEvent(new Event('input', { bubbles: true })); i.dispatchEvent(new Event('change', { bubbles: true })); }"""
                page.evaluate(slide, ["From the month", months - 1])
                page.wait_for_function("() => /the period chosen/.test((document.querySelector('.main .pbar .pwords') || {}).textContent || '')")
                page.wait_for_selector(".main .pchart svg circle.dotm")
                page.wait_for_timeout(300)
                dots1, n1_, faded = page.locator(".main .pchart svg circle.dotm").count(), tile(), page.locator(".main .pchart svg g.pt.out").count()
                last_m = app.api(f"/api/groups/{rich['group']}")["months"][-1]
                wanted = app.api(f"/api/groups/{rich['group']}?from={last_m}&to={last_m}")
                page.click(".main .pbar button:has-text('Last 12 months')")
                page.wait_for_function("() => /the last 12 months/.test((document.querySelector('.main .pbar .pwords') || {}).textContent || '')")
                page.wait_for_selector(".main .pchart svg circle.dotm")
                back_ = tile()
                check("The usual range over time: the group page's slider chooses a period (its last month) and the figures are worked out again for it; "
                      "every purchase stays on the chart, those outside faded; Last 12 months puts it back",
                      months >= 2 and n1_ == f"{wanted['purchases']:,}" and dots1 == dots0 and (faded > 0) == (wanted["outside_period"] > 0) and back_ == n0_ and not page.errors,
                      f"{months} months, {n0_} then {n1_} (want {wanted['purchases']}), dots {dots0}/{dots1}, faded {faded}, back {back_}, {page.errors[:3]}")
                other = page.locator(".main button.code[title='Price over time for this code'] >> visible=true").first
                code = other.inner_text()
                other.click()
                page.wait_for_selector(".pdialog .pbar input[type=range]")
                page.evaluate(slide.replace(".main .pbar", ".pdialog .pbar"), ["From the month", months - 1])
                page.wait_for_function("() => /the period chosen/.test((document.querySelector('.pdialog .pbar .pwords') || {}).textContent || '')")
                page.wait_for_selector(".pdialog .pchart svg circle.dotm")
                check("The usual range over time: the price popup has the same slider; a period chosen redraws it for that period, every purchase still on its chart",
                      page.inner_text(".pdialog .phead h2") == "Price over time: " + code and page.locator(".pdialog .pchart svg circle.dotm").count() >= 1 and not page.errors,
                      str(page.errors[:3]))
                page.context.close()
                # every row of a purchase file stored (GP, 28 Nov 2026): a code with sample or yardage orders (or deleted lines) shows them
                # in its price popup by type, in no figure, those in rupees per metre as hollow dots; Purchase files says what was stored
                gp_ = app.api(f"/api/groups/{rich['group']}")
                with_other = next((o["code"] for o in gp_.get("others", []) if o.get("plotted")), None) or next((o["code"] for o in gp_.get("others", [])), None)
                if with_other is None:          # the busiest group has none: any code of the history that has one
                    for g_ in app.api("/api/groups")["groups"][:200]:
                        page_ = app.api(f"/api/groups/{g_['code']}")
                        if page_.get("others"):
                            with_other = page_["others"][0]["code"]
                            break
                hx = app.api(f"/api/purchases/history?code={with_other}") if with_other else {"others": []}
                page = tab()
                open_at(page, "dashboard", ".pgbox > .pg")
                page.evaluate("c => RP_PURCH.openHistory(c)", with_other)
                page.wait_for_selector(".pdialog .othl :is(tbody tr, .ag-row)")
                rows_o = page.locator(".pdialog .othl :is(tbody tr, .ag-row)").count()
                hollow = page.locator(".pdialog .pchart circle.dotm.oth").count()
                plotted = sum(1 for o in hx["others"] if o["plotted"])
                open_at(page, "purchase-files", None)
                page.wait_for_selector(".main .grid :is(tbody tr, .ag-row)")
                page.click(".main .grid :is(tbody tr, .ag-row) button.code:has-text('#')")
                page.wait_for_selector(".main .updetail h3")
                stored_words = page.inner_text(".main .updetail")
                check("Every purchase-order line stored: a code's price popup lists its other order lines (sample, yardage, deleted ...) by type, in no "
                      "figure, and draws those in rupees per metre as hollow dots; an upload's page says how many rows were stored and how many count",
                      with_other and rows_o == len(hx["others"]) and (hollow >= 1) == (plotted >= 1) and "Stored: " in stored_words and "in no figure" in stored_words
                      and not page.errors, f"{with_other} {rows_o}/{len(hx['others'])} hollow {hollow} plotted {plotted} {page.errors[:3]}")
                page.context.close()
            if run_section("2-library"):
                # the Fab library: a code found, its page, its Fab group; a list uploaded from the page and read in the background
                page = tab()
                open_at(page, "fab-library", None)
                page.wait_for_selector(".main .rp-lib .uprow input[type=file]")
                # a search typed while the page is still drawing itself again (its uploads' state, on a busy runner) can be lost
                # with the redraw (GitHub's run of ff0908c): type it again until its results show, at most three times
                for attempt in range(3):
                    page.fill(".main .toolbar input.search", rich["code"].lower())
                    page.click(".main .toolbar button[aria-label='Search']")          # part F3-C: Right cost's toolbar, its Search an arrow
                    try:
                        page.wait_for_selector(".main .libfound .grid :is(tbody tr, .ag-row) button.code", timeout=20000 if attempt < 2 else 30000)
                        break
                    except Exception:
                        print(f"   (the Fab library's search for {rich['code']}, try {attempt + 1}: no result shown; the page says: "
                              f"{page.inner_text('.main')[:400]!r})")
                        if attempt == 2:
                            raise
                page.click(f".main .libfound .grid :is(tbody tr, .ag-row) button.code:has-text('{rich['code']}')")
                page.wait_for_function("c => (document.querySelector('.main .dhead h1') || {}).textContent === c", arg=rich["code"])
                page.click(f".main .dicons wa-button:has-text('Open Fab group {rich['group']}')")          # in the header, a wa-button since the look of 13 Dec 2026
                page.wait_for_function("g => (document.querySelector('.main .dhead h1') || {}).textContent === g", arg=rich["group"])
                via = page.url
                import pandas as pd
                one = pd.read_csv(io.BytesIO(made_up.library_csv()), dtype=str, keep_default_na=False).fillna("")      # the made-up PLM list (part F1)
                one = one[one["article_code"] == rich["code"]]
                open_at(page, "fab-library", None)
                page.wait_for_selector(".main .rp-lib .uprow input[type=file]")
                n_ups = len(app.api("/api/fab-library")["uploads"])          # (part F1: the made-up list was uploaded twice by the set-up)
                page.set_input_files(".main .rp-lib .uprow input[type=file]", files=[{"name": "PLM list, one code.csv", "mimeType": "text/csv", "buffer": one.to_csv(index=False).encode("utf-8-sig")}])
                page.click(".main .rp-lib .uprow button:has-text('Upload')")
                page.wait_for_function("n => { const t = document.querySelector('.main .libups .grid'); return !!t && t.tBodies[0].rows.length === n && t.querySelectorAll('.upst.done').length === n && /one code/.test(t.tBodies[0].rows[0].textContent) && /grouped again/.test(t.tBodies[0].rows[0].textContent) }", arg=n_ups + 1, timeout=300000)
                newest = page.locator(".main .libups .grid :is(tbody tr, .ag-row)").first.inner_text()
                check("The Fab library: a code found by its code in small letters opens its page, and from it its Fab group; a list uploaded from the page is "
                      "read in the background, its counts shown (one code, the same)",
                      via.endswith("#group/" + rich["group"]) and "Uploaded" in page.inner_text("#toast") and "1 code ·" in newest and "0 new, 0 corrected, 1 the same" in newest
                      and not page.errors, f"{via} {newest[:200]!r} {page.errors[:3]}")
                page.context.close()
            if run_section("2-pilot"):
                # part F1: Pilot results is retired; the Dashboard's fit rests on every purchase costed and says so
                page = tab()
                open_at(page, "pilot")
                gone = page.evaluate("location.hash")
                open_at(page, "dashboard")
                txt = page.inner_text(".main")
                check("Part F1: Pilot results is retired (its address opens the Dashboard), and the Dashboard's panels rest on every purchase costed",
                      gone == "#dashboard" and "1. Cost per metre by fabric type" in txt and "Pilot results" not in txt and not page.errors, f"{gone} {page.errors[:3]}")
                page.context.close()
            if run_section("2-files"):
                page = tab()
                open_at(page, "groups", None)
                page.wait_for_selector(".main .rpt[data-table='groups'] .rctool")          # part F3-C: Right cost's table
                page.fill(".main .rpt[data-table='groups'] .rctool input.search", rich["group"])
                page.press(".main .rpt[data-table='groups'] .rctool input.search", "Enter")
                # the group's own row (other groups may hold the same letters: how many there are depends on the sections run before, part F0)
                page.wait_for_function("g => [...document.querySelectorAll('.main .rpt .grid :is(tbody tr, .ag-row) button.code')].some(b => b.textContent.trim() === g)", arg=rich["group"])
                page.evaluate("g => [...document.querySelectorAll('.main .rpt .grid :is(tbody tr, .ag-row) button.code')].find(b => b.textContent.trim() === g).click()", rich["group"])
                page.wait_for_function("g => (document.querySelector('.main .dhead h1') || {}).textContent === g", arg=rich["group"])
                check("Stage 2: the list of Fab groups finds a group by its code and opens its page", page.inner_text(".main .dhead h1") == rich["group"]
                      and not page.errors, str(page.errors[:3]))
                page.context.close()
                page = tab()
                open_at(page, "purchase-files", None)
                page.wait_for_selector(".main .grid :is(tbody tr, .ag-row)")
                page.click(".main .grid :is(tbody tr, .ag-row) button.code:has-text('#')")
                page.wait_for_selector(".main .updetail h3")
                detail = page.inner_text(".main .updetail h3")
                before = app.api("/api/purchases/status")["counts"]
                # package D: once the history holds a file the page no longer offers the file that came with the code; loaded again
                # (by its address, as an admin still can) it is read in the background and changes nothing
                offered = page.locator(".main button:has-text('Load these purchase orders')").count() + page.locator(".main h3:has-text('Or start from')").count()
                post_file(app, "/api/purchases/upload", "made up purchase orders, again.xlsx", made_up.po_xlsx())      # (part F1: the made-up file again; the shipped file retired)
                page.reload()
                # the uploads are the page's first table (an upload's detail below it has tables of its own)
                page.wait_for_function("() => { const t = document.querySelector('.main .grid'); return !!t && t.tBodies[0].rows.length === 2 && t.querySelectorAll('.upst.done').length === 2 }", timeout=600000)
                newest = page.locator(".main .grid :is(tbody tr, .ag-row)").first.inner_text()
                after = app.api("/api/purchases/status")["counts"]
                check("Purchase files: an upload opens to what it held; no file that came with the code is offered (part F1: retired); the same file uploaded again is read in the background and changes nothing",
                      detail.startswith(f"Upload #{shipped['id']}: ") and offered == 0 and "already in" in newest
                      and after == before and not page.errors, f"{detail!r} offered {offered} {newest[:160]!r} {page.errors[:3]}")
                # the page's own upload: Upload purchase file in the head row (GP, 17 Dec 2026, the space rule) opens the chooser; the
                # file chosen is named beside Upload, which sends it (two steps, as before); the job is read in the background, its counts show
                with open(files["orders"], "wb") as f:
                    f.write(purchase_file(rich["code"]))
                with page.expect_file_chooser() as fc:
                    page.click(".main .pf-acts .purchup")
                fc.value.set_files(files["orders"])
                page.wait_for_selector(".main .pf-acts .pf-chosen:has-text('purchase orders for the check.xlsx')")
                page.click(".main .pf-acts .pf-send")
                # read (three uploads, all read), or the page said why not (a refusal on the page, or a toast that nothing was sent)
                page.wait_for_function("""() => { const t = document.querySelector('.main .grid'), toast = document.querySelector('#toast');
                    return (!!t && t.tBodies[0].rows.length === 3 && t.querySelectorAll('.upst.done').length === 3) || !!document.querySelector('.main [role=alert]')
                        || (!!toast && !toast.hidden && /^Choose the purchase-order file first|refused|could not/i.test(toast.textContent)) }""", timeout=300000)
                newest = page.locator(".main .grid :is(tbody tr, .ag-row)").first.inner_text()
                if "purchase orders for the check.xlsx" not in newest:
                    newest = f"not uploaded: the page says {(page.inner_text('.main [role=alert]') if page.locator('.main [role=alert]').count() else '')[:120]!r}, toast {page.inner_text('#toast')[:120]!r}"
                got = app.api("/api/purchases/status")["counts"]
                check("Purchase files: a file chosen on the page and uploaded is read in the background and its counts show (2 order lines kept, 2 new)",
                      "purchase orders for the check.xlsx" in newest and "2 order lines kept (2 new" in newest and got["lines"] == after["lines"] + 2 and not page.errors,
                      f"{newest[:200]!r} lines {after['lines']} then {got['lines']} {page.errors[:3]}")
                page.context.close()
                app.costs()             # Right cost worked out again after the load, before the next checks
            if run_section("phones"):
                phones_and_offline(browser, p, app, rich, check)
            if run_section("package_d"):
                app.rich_group = rich.get("group") or ""
                package_d(browser, p, app, check)
            if run_section("package_e"):
                package_e(browser, p, app, check)
                look14_de(browser, p, app, check)
            browser.close()
        app.stop()

        # ---------------------------------------------------------------- 3. users and roles on (stage 3)
        if run_section("3"):
            app = App(data, {"RIGHTPRICE_ADMINS": "gp@example.com"})
            people = (("v@example.com", "Viewer"), ("b@example.com", "Buyer"), ("r@example.com", "Rates editor"), ("gp@example.com", "Admin"))
            for email, role in people[:3]:
                app.api("/api/users/add", {"email": email, "role": role, "name": role}, who="gp@example.com")
            if "2" not in mine:
                # a shard without section 2: what section 2 leaves for a role to be offered, sent as its pages send it (its Bulk
                # upload's mill sheet, whose quote alert gives "mark seen"; its mill cost sheets, whose drafts give "apply drafts"),
                # and a fabric's page and a supplier's page that section 2 finds on the screens
                with open(files["sheet"], "rb") as f:
                    sent = post_file(app, "/api/list/upload", "mill sheet.xlsx", f.read(), who="gp@example.com")
                with open(files["costsheet"], "rb") as f:
                    post_file(app, "/api/costsheet/upload", "cost sheets.xlsx", f.read(), who="gp@example.com")
                check("Roles (a shard without section 2): section 2's mill sheet joins the list with a quote alert, and its cost sheets give drafts (2 added: B-3, not costed, is not added, dec11 part I)",
                      sent.get("added") == 2 and app.api("/api/alerts", who="gp@example.com")["count"] >= 1
                      and app.api("/api/costsheet", who="gp@example.com")["drafts"], str(sent)[:200])
            # dec11 part H (GP, 12 Dec 2026): Right cost is each person's own: the Buyer and the Rates editor upload the same
            # made-up mill sheet as their own lines (its quote alert gives them "mark seen"); the Viewer may not upload, so has
            # none and its Right cost shows "No lines of yours yet"
            for email in ("b@example.com", "r@example.com"):
                with open(files["sheet"], "rb") as f:
                    own = post_file(app, "/api/list/upload", "mill sheet.xlsx", f.read(), who=email)
                check(f"Roles: {email} uploads the made-up mill sheet as their own lines (2 added, as for gp: dec11 part I), with a quote alert",
                      own.get("added") == 2 and app.api("/api/alerts", who=email)["count"] >= 1, str(own)[:200])
            app.costs(who="gp@example.com")         # the server's work after a start done, so a page's wait is the page's own
            if "item" not in where or "supplier" not in where:          # a shard without section 2, which finds them on the screens
                first = app.costs(who="gp@example.com")[0]
                where.setdefault("item", "item/" + urllib.parse.quote(f"{first['source']}|{first.get('id') or first['code']}", safe=""))
                mill = next(r["mill"] for r in app.costs(who="gp@example.com") if r.get("mill") and r.get("supplier"))
                where.setdefault("supplier", "supplier/" + urllib.parse.quote(mill, safe=""))
            with sync_playwright() as p:
                browser = rp_ui.launch(p)

                def person(who):
                    """A tab as this person, with every refusal of the server and every script error kept."""
                    ctx = browser.new_context(viewport=DESK, extra_http_headers={"X-MS-CLIENT-PRINCIPAL-NAME": who})
                    ctx.add_init_script(INIT)
                    page = ctx.new_page()
                    page.set_default_timeout(30000)
                    page.refused, page.errors = [], []
                    page.on("response", lambda r: page.refused.append(f"{r.status} {r.request.method} {r.url.split(app.base)[-1]}") if r.status in (401, 403) else None)
                    page.on("pageerror", lambda e: page.errors.append(str(e)))
                    return track_requests(page)

                # a page has drawn, or says it is not open to the role
                shut = """sel => /not open to your role/.test((document.querySelector('.main .ua-nopage') || {}).textContent || '')
                    || (sel === '.pgbox > .pg' ? (r => !!r && r.textContent.trim() !== 'Loading...' && r.children.length > 0 && !r.querySelector('.skelpage'))(document.querySelector(sel)) : !!document.querySelector(sel))"""
                popup_drawn = """() => document.querySelector('.popup .ptab.on') && (r => !!r && r.textContent.trim() !== 'Loading...' && r.children.length > 0)(document.querySelector('.popup .pgbox > .pg'))"""

                # a Viewer's phone bar (GP, 18 Dec 2026): Rates is not theirs, it stays greyed out and Right cost stays the centre tab
                vctx = browser.new_context(**p.devices["Galaxy S24"], extra_http_headers={"X-MS-CLIENT-PRINCIPAL-NAME": "v@example.com"})
                vpage = vctx.new_page()
                vpage.goto(f"{app.base}/?at={time.time()}#dashboard")
                vpage.wait_for_selector('.rail .item[data-id="costs"]', state="visible", timeout=60000)
                vpage.wait_for_function("() => { const r = document.querySelector('.rail .item[data-id=rates]'); return !!r && r.hidden; }", timeout=60000)          # the menus follow the role once /me is in
                vbar = vpage.evaluate("""() => { const r = s => document.querySelector(`.rail .item[data-id="${s}"]`), rates = r('rates'), c = r('costs').getBoundingClientRect();
                    return { hidden: rates.hidden, kept: getComputedStyle(rates).display !== 'none' && getComputedStyle(rates).visibility === 'visible' && +getComputedStyle(rates).opacity < 0.5 && getComputedStyle(rates).pointerEvents === 'none', off: Math.abs(c.left + c.width / 2 - innerWidth / 2) }; }""")
                check("Roles: a Viewer's phone bar shows Rates greyed out, Right cost in the centre (GP, 18 Dec 2026)",
                      vbar["hidden"] and vbar["kept"] and vbar["off"] < 1.5, str(vbar))
                vctx.close()
                vctx = browser.new_context(viewport=DESK, extra_http_headers={"X-MS-CLIENT-PRINCIPAL-NAME": "v@example.com"})
                vpage = vctx.new_page()
                vpage.goto(f"{app.base}/?at={time.time()}#dashboard")
                vpage.wait_for_function("() => { const r = document.querySelector('.rail .item[data-id=rates]'); return !!r && r.hidden; }", timeout=60000)
                vdesk = vpage.evaluate("() => getComputedStyle(document.querySelector('.rail .item[data-id=rates]')).display")
                check("Roles: on a computer a Viewer's side panel does not show Rates at all (GP, 18 Dec 2026)", vdesk == "none", vdesk)
                vctx.close()

                def offered(who):
                    """What a person sees offered on each page that has something to change."""
                    page = person(who)
                    seen = {}

                    def at(address, where=".pgbox > .pg"):
                        page.goto(f"{app.base}/?at={time.time()}#{address}")
                        page.wait_for_function(shut, arg=where, timeout=60000)          # IA v3: a Viewer is told Rates and settings is not open (GP's answer 34)
                        settle(page, quiet=0.5)
                        return page.locator(where)

                    box = at("yarn")
                    page.wait_for_selector(".pg .yp-bar .yp-month", timeout=120000)
                    seen["edit rates"] = box.locator(".yp-bar .yp-upload:visible").count() > 0          # GP, 14 Dec 2026: prices typed in the month's table, Upload
                    seen["rate tables edit"] = at("ratecard").locator(".rs-sheet input.rs-in").first.is_visible()          # Dec 11 E9: every figure a box
                    page.goto(f"{app.base}/?at={time.time()}#cotton-in")          # IA v3 D5: Cotton prices > Bring in prices
                    page.wait_for_function(shut, arg=".pgbox > .pg", timeout=60000)
                    seen["add cotton"] = page.locator(".pg #cot-price").count() > 0
                    box = at("costsheets")
                    seen["cost sheet upload"] = page.locator(".main #cs-file").count() > 0          # GP, 17 Dec 2026: the upload on the title row
                    seen["apply drafts"] = box.locator(".card-head .cs-apply").count() > 0
                    box = at("dashboard")
                    seen["mark seen"] = box.locator(".alert-head .btn").count() > 0
                    at("rightcost?new=bulk", ".main .tabs .tab")          # IA v3 (part G3): Upload quotes is New cost > Bulk upload's
                    try:
                        page.wait_for_selector(".popup .bulk-zone", timeout=8000)          # part H: Bulk upload's drop zone
                        seen["list upload"] = True
                    except Exception:
                        seen["list upload"] = False
                    # GP, 17 Dec 2026 (the space rule): Quote uploads' buttons in its table's toolbar, Clear all in the table's ⋮ (no
                    # upload yet: no table, the buttons on the title row and nothing to clear)
                    at("uploads", ".main .rpt[data-table='uploads'] .rctool, .main .estate, .main .notice, .main .ua-nopage")            # the notice: shown to admins first (the feature switch)
                    seen["clear uploads"] = False
                    if page.locator(".main .rpt[data-table='uploads'] .rctool").count():
                        page.locator(".main .rpt[data-table='uploads'] .rctool button[aria-label='More']").first.click()
                        page.wait_for_selector(".menu", timeout=5000)
                        seen["clear uploads"] = page.locator(".menu :is(button, wa-dropdown-item)", has_text="Clear all").count() > 0            # an admin's only (fixed)
                        page.keyboard.press("Escape")
                    box = at("dashboard?new=cost", ".popup .pgbox > .pg")
                    page.click(".popup button:has-text('Load the example')")
                    page.wait_for_selector(".popup .hero .big")
                    seen["add to list"] = page.locator(".popup .nc-head .nc-save:not([hidden])").count() > 0
                    page.goto(f"{app.base}/?at={time.time()}#intake")
                    page.wait_for_function(shut, arg=".pgbox > .pg", timeout=60000)
                    seen["intake page"] = page.locator(".main .ua-nopage", has_text="not open to your role").count() == 0
                    seen["bring in prices"] = page.locator(".pg .ib-way").count() + page.locator(".pg .ib-target").count() == 3          # IA v3 D8; stage 4: the yarn prices file's card, a file, a web page (the API on its own switch)
                    seen["merge groups"] = at("groups", ".main .toolbar").locator("xpath=ancestor::div[contains(concat(' ', @class, ' '), ' rp-purch ')]").locator(".mergerow").count() > 0          # stage 2 (part F3: the toolbar is the table's, inside the page)
                    seen["purchase upload"] = at("purchase-files", ".main .kpistrip").locator("xpath=..").locator(".pf-acts input[type=file]").count() > 0          # GP, 17 Dec 2026: Upload purchase file in the head row
                    seen["library upload"] = at("fab-library", ".main .rp-lib .kpistrip").locator("xpath=ancestor::div[contains(concat(' ', @class, ' '), ' rp-lib ')]").locator(".uprow input[type=file]").count() > 0   # the Fab library (on a wide screen its strip sits in the head row: GP, 17 Dec 2026)
                    seen["order types"] = at("purchase-lines", ".main .rpt[data-table='purchase-lines'] .rctool").locator("xpath=ancestor::div[contains(concat(' ', @class, ' '), ' rp-purch ')]").locator("select[aria-label^='Order type of']").count() > 0     # (part F3: the filters are the table's, inside the page)
                    page.goto(f"{app.base}/?at={time.time()}#fx-in")          # IA v3 D6: Exchange rates > Bring in exchange rates
                    page.wait_for_function(shut, arg=".pgbox > .pg", timeout=60000)
                    seen["exchange rate entry"] = page.locator(".pg #fx-rate").count() > 0
                    page.context.close()
                    return seen, page.refused + page.errors

                # every address the shell has: how to reach it, and what shows once it has drawn
                addresses = [(a, a, ".pgbox > .pg") for a, _ in PAGES] + [("rightcost", "rightcost", ".grid :is(tbody tr, .ag-row) td .code"),
                             ("item", where["item"], ".dhead h1"), ("supplier", where["supplier"], ".dhead h1"),
                             ("users", "users", ".main .ua-card"), ("group", where["group"], ".main .dhead h1"), ("groups", "groups", ".main .toolbar"),
                             ("purchase-files", "purchase-files", ".main .kpistrip"), ("fab-library", "fab-library", ".main .rp-lib .kpistrip"),          # GP, 17 Dec 2026: the key figures one slim strip
                             ("purchase-lines", "purchase-lines", ".main .rpt[data-table='purchase-lines'] .rctool")] + [(t, f"dashboard?new={t}", None) for t, _ in POPUP_TABS]

                def walk(who):
                    """Every address as this person, each from a fresh load: what the role may open draws, what it may not says so
                    (a popup tab is not offered), the menus offer exactly what it may open, and the server refuses nothing asked."""
                    allowed = set(app.api("/api/me", who=who)["allowed"])
                    # part H: a person with no lines of their own (the Viewer) is shown Right cost's empty state, never another's rows
                    try:
                        none = not any(r.get("source") == "Fabric list" for r in app.costs(who=who))
                    except urllib.error.HTTPError:          # Right cost closed to the role: its address says so (below)
                        none = False
                    rc_sel = """() => (t => !!t && /No lines of yours yet/.test(t.textContent))(document.querySelector('.main .estate .etitle'))
                        && !document.querySelector('.grid :is(tbody tr, .ag-row) td .code')"""

                    def may(addr):
                        need = NEEDS.get(addr)
                        if isinstance(need, dict):          # {"all": (...)}: every one of them
                            return set(need["all"]) <= allowed
                        return need is None or bool(({need} if isinstance(need, str) else set(need)) & allowed)          # a tuple: any one of them
                    page, wrong = person(who), []
                    for addr, hsh, sel in addresses:
                        page.goto(f"{app.base}/?at={time.time()}#{hsh}")
                        try:
                            if addr == "dashboard" and not may(addr):
                                # Home closed to the role (part B9): RightPrice opens on the first menu the role may open instead
                                page.wait_for_function("() => typeof RPA !== 'undefined' && !!RPA.me && !/^#dashboard/.test(location.hash)", timeout=60000)
                            elif addr == "rightcost" and none and may(addr):
                                page.wait_for_function(rc_sel, timeout=60000)
                            elif sel:
                                page.wait_for_function(shut, arg=sel, timeout=60000)
                                said = page.locator(".main .ua-nopage", has_text="not open to your role").count() > 0
                                if said == may(addr):
                                    wrong.append(f"{hsh}: {'says not open' if said else 'opens'}")
                            elif not may(addr):
                                # a screen of the popup closed to the role: nothing opens, no other screen in its place
                                page.wait_for_function("() => typeof RPA !== 'undefined' && !!RPA.me", timeout=60000)
                                settle(page, quiet=0.5)
                                if page.locator(".scrim[data-popup]").count() or "new=" in page.url:
                                    wrong.append(f"{hsh}: a popup opened ({page.url})")
                            else:
                                page.wait_for_function(popup_drawn, timeout=60000)
                                tabs = page.locator(".popup .ptab").all_inner_texts()
                                label = dict(POPUP_TABS)[addr]
                                if (label in tabs) != may(addr) or (may(addr) and page.inner_text(".popup .ptab.on") != label):
                                    wrong.append(f"{hsh}: tabs {tabs}")
                            settle(page, quiet=0.5)
                        except Exception as e:  # noqa: BLE001 - a page that never draws is reported like any other fault
                            wrong.append(f"{hsh}: never drew ({str(e).splitlines()[0]})")
                        if addr == "dashboard":
                            page.wait_for_function("() => typeof RPA !== 'undefined' && !!RPA.me")
                            menus = set(page.evaluate(OFFERED))
                            want = {a for a in ["dashboard", "market", "freight", "yarn", "cotton", "intake", "ratecard", "costsheets", "settings", "fx", "forecast", "cost", "bulk",
                                                "cotton-in", "fx-in"] if may(a)}
                            if menus != want:
                                wrong.append(f"the menus offer {sorted(menus - want)} too, and not {sorted(want - menus)}")
                            # the panel's Home and Right cost: there only for whoever may open their page (part B9)
                            shown = page.evaluate("() => ['home', 'costs'].map(k => !document.querySelector(`#rail .item[data-id='${k}']`).hidden)")
                            if shown != [may("dashboard"), may("rightcost")]:
                                wrong.append(f"the panel shows Home, Right cost: {shown}")
                    page.context.close()
                    return wrong + page.refused + page.errors

                # IA v3 D8: Bring in prices opens for page:forecast too (Data sources and Our mills' prices), its three ways in for do:edit_rates only
                want = {"Viewer": {"intake page"}, "Buyer": {"mark seen", "list upload", "add to list", "cost sheet upload", "intake page"}}
                # GP, 17 Dec 2026 ("Every rate edit is an Admin's alone"): the Rates editor keeps its uploads and Purchases' admin
                # actions but is offered no rate edit (Yarn prices' Upload, the rate card's boxes, cotton, exchange rates, Bring in
                # prices' three ways in, order types) and no Apply drafts; the Admin is offered every one of them
                rate_edits = {"edit rates", "bring in prices", "rate tables edit", "add cotton", "apply drafts", "order types", "exchange rate entry"}
                want["Rates editor"] = {"cost sheet upload", "mark seen", "list upload", "add to list", "intake page",
                                        "merge groups", "purchase upload", "library upload"}
                want["Admin"] = want["Rates editor"] | rate_edits | {"clear uploads"}            # part F2: Clear is an admin's only
                for who, role in people:
                    seen, refused = offered(who)
                    got = {k for k, v in seen.items() if v}
                    an = "an" if role[0] in "AEIOU" else "a"
                    check(f"Roles: {an} {role} is offered exactly what the role may do, and no page asks the server for what it refuses",
                          got == want[role] and not refused, f"offered {sorted(got)}, refused {refused[:3]}")
                    wrong = walk(who)
                    check(f"Roles: {an} {role} walks every address ({len(addresses)}): each opens or says it is not open as the role says, the menus agree, nothing refused",
                          not wrong, "; ".join(wrong[:4]))
                # someone signed in but never added (permissions on): at a popup screen's address no popup opens over the page that
                # says so, nothing is asked of the server that it refuses, and the address keeps no popup
                page = person("stranger@example.com")
                page.goto(f"{app.base}/?at={time.time()}#dashboard?new=compare")
                page.wait_for_function("() => /not been given access/.test((document.querySelector('.main .ua-nopage') || {}).textContent || '')", timeout=60000)
                settle(page, quiet=0.5)
                check("Someone not let in, at the address of a New cost screen, gets no popup: only the page that says they have no access, nothing refused asked, no popup in the address",
                      page.locator(".scrim[data-popup]").count() == 0 and "new=" not in page.url and not page.refused and not page.errors,
                      f"{page.url} popups {page.locator('.scrim[data-popup]').count()} refused {page.refused[:3]} {page.errors[:3]}")
                page.context.close()
                # the profile's notes (the e-mail, the role) stay as the shell draws them: stage 2's .note is its pages' own
                page = person("gp@example.com")
                page.goto(f"{app.base}/?at={time.time()}#dashboard")
                page.wait_for_function("() => typeof RPA !== 'undefined' && !!RPA.me")
                page.click("#avatar")
                page.wait_for_selector(".flyout:not([hidden]) .note")
                notes, boxed = page.locator(".flyout .note").count(), page.evaluate(BOXED, ".flyout .note")
                check("The profile's notes (the role; the e-mail on Azure) have no box round them: stage 2's look stays on its own pages", notes >= 1 and boxed == 0 and not page.errors,
                      f"{boxed} of {notes} boxed {page.errors[:3]}")
                page.context.close()
                # each page unticked in turn, for a Buyer: that page goes, every other still works, and nothing is refused
                for perm in [k for k in sorted({x for v in NEEDS.values() for x in ((v,) if isinstance(v, str) else v["all"] if isinstance(v, dict) else v)}) if k.startswith("page:") and k != "page:users"]:
                    app.api("/api/users/permissions", {"changes": [{"role": "Buyer", "permission": perm, "allowed": False}]}, who="gp@example.com")
                    wrong = walk("b@example.com")
                    app.api("/api/users/permissions", {"changes": [{"role": "Buyer", "permission": perm, "allowed": True}]}, who="gp@example.com")
                    check(f"Roles: a Buyer with {perm} unticked walks every address as the role now says, nothing refused", not wrong, "; ".join(wrong[:4]))
                browser.close()

        # ---------------------------------------------------------------- admin: part F0's pages (web/pages/admin-*.js)
        if run_section("admin"):
            if app:
                app.stop()          # an app of its own, with users and roles on
                app = None
            foundation_browser.run(data, check, sys.modules[__name__])

        # ---------------------------------------------------------------- home_money: Home's money row (web/pages/home-money.js)
        if run_section("home_money"):
            if app:
                app.stop()          # an app of its own, on the purchases the setup loaded
                app = None
            home_money_browser.run(data, check, sys.modules[__name__])

        # ---------------------------------------------------------------- f25: part F2.5 (web/pages/rightcost-meeting.js, rightcost-club.js, the desk's and a fabric's parts)
        if run_section("f25"):
            if app:
                app.stop()          # an app of its own, on the purchases the setup loaded and its own made-up quotes
                app = None
            negotiate_browser.run(data, check, sys.modules[__name__])
        # ---------------------------------------------------------------- p2: part P2 (checks/p2_browser.py)
        if run_section("p2"):
            if app:
                app.stop()          # an app of its own, with user roles on, on the purchases the setup loaded
                app = None
            p2_browser.run(data, check, sys.modules[__name__])
        # ---------------------------------------------------------------- rates: IA v3 part E (checks/rates_browser.py)
        if run_section("rates"):
            if app:
                app.stop()          # an app of its own, with user roles on, on the made-up data the setup loaded
                app = None
            rates_browser.run(data, check, sys.modules[__name__])
        # ---------------------------------------------------------------- millcards: IA v3 part F's screens (checks/millcards_browser.py)
        if run_section("millcards"):
            if app:
                app.stop()          # an app of its own, with user roles on, on the made-up data the setup loaded
                app = None
            millcards_browser.run(data, check, sys.modules[__name__])
        # ---------------------------------------------------------------- p1: part P1 (checks/p1_browser.py)
        if run_section("p1"):
            if app:
                app.stop()          # an app of its own, on the purchases the setup loaded and its own made-up quotes
                app = None
            p1_browser.run(data, check, sys.modules[__name__])
        # ---------------------------------------------------------------- f3: part F3 (checks/f3_browser.py)
        if run_section("f3"):
            if app:
                app.stop()          # an app of its own, on the purchases, the Fab library and the fabric list the setup loaded
                app = None
            f3_browser.run(data, check, sys.modules[__name__])
        # ---------------------------------------------------------------- f3b: part F3-B (checks/f3b_browser.py)
        if run_section("f3b"):
            if app:
                app.stop()          # an app of its own, on the setup's data, with quotes made up of its own
                app = None
            f3b_browser.run(data, check, sys.modules[__name__])
        # ---------------------------------------------------------------- fablib: the Fab library on the one table (checks/fablib_browser.py)
        if run_section("fablib"):
            if app:
                app.stop()          # an app of its own, on the setup's data
                app = None
            fablib_browser.run(data, check, sys.modules[__name__])
        # ---------------------------------------------------------------- suppliers: part F3-C (checks/suppliers_browser.py)
        if run_section("suppliers"):
            if app:
                app.stop()          # an app of its own, on the purchases the setup loaded
                app = None
            suppliers_browser.run(data, check, sys.modules[__name__])
        # ---------------------------------------------------------------- plines: part F3-C, Purchase lines (checks/plines_browser.py)
        if run_section("plines"):
            if app:
                app.stop()          # an app of its own, on the purchases the setup loaded
                app = None
            plines_browser.run(data, check, sys.modules[__name__])
        # ---------------------------------------------------------------- speed: track 5, the pages' own looks and the worker's cap (checks/speed_browser.py)
        if run_section("speed"):
            if app:
                app.stop()          # an app of its own, on an empty data folder
                app = None
            speed_browser.run(data, check, sys.modules[__name__])
        # ---------------------------------------------------------------- localtable: RP.table with the rows in the browser
        if run_section("localtable"):
            if app:
                app.stop()          # an app of its own (its rows are made up in the page)
                app = None
            localtable_browser.run(data, check, sys.modules[__name__])
        # ---------------------------------------------------------------- ordergroups: Dec 11 J9-J13, Order › Order group (checks/ordergroups_browser.py)
        if run_section("ordergroups"):
            if app:
                app.stop()          # an app of its own, on the purchases the setup loaded
                app = None
            ordergroups_browser.run(data, check, sys.modules[__name__])
        # ---------------------------------------------------------------- fabgroups: part F3-C, the Fab groups (checks/fabgroups_browser.py)
        if run_section("fabgroups"):
            if app:
                app.stop()          # an app of its own, on the purchases the setup loaded
                app = None
            fabgroups_browser.run(data, check, sys.modules[__name__])
        # ---------------------------------------------------------------- check-inputs: GP, 16 Dec 2026, Stage 2 (checks/check_inputs_browser.py)
        if run_section("check-inputs"):
            if app:
                app.stop()          # an app of its own, with users and roles on (a Buyer who owns the lines, a Viewer who sees everyone's)
                app = None
            check_inputs_browser.run(data, check, sys.modules[__name__])
        # ---------------------------------------------------------------- share: GP, 17 Dec 2026 (checks/share_browser.py)
        if run_section("share"):
            if app:
                app.stop()          # an app of its own, with users and roles on (a Buyer who owns the lines, the Admin, a Viewer)
                app = None
            share_browser.run(data, check, sys.modules[__name__])
        # ---------------------------------------------------------------- g-rc: IA v3 part G, Right cost (checks/rcviews_browser.py)
        if run_section("g-rc"):
            if app:
                app.stop()          # an app of its own, on the setup's data, with Qlty-1 added as Create cost's Add to list adds it
                app = None
            rcviews_browser.run(data, check, sys.modules[__name__])
        # ---------------------------------------------------------------- connector: Claude's own sign-in (checks/connector_browser.py)
        if run_section("connector"):
            if app:
                app.stop()          # an app of its own, with users and roles on and the MCP token set
                app = None
            connector_browser.run(data, check, sys.modules[__name__])
        # ---------------------------------------------------------------- notify: the Notifications sheet (checks/notify_browser.py)
        if run_section("notify"):
            if app:
                app.stop()          # an app of its own, with users and roles on and a fake push service
                app = None
            notify_browser.run(data, check, sys.modules[__name__])
        # ---------------------------------------------------------------- messages: person-to-person messages (checks/messages_browser.py)
        if run_section("messages"):
            if app:
                app.stop()          # an app of its own, with users and roles on and made-up people
                app = None
            messages_browser.run(data, check, sys.modules[__name__])
        # ---------------------------------------------------------------- uploads: IA v3 part H, Bulk upload and the Uploads page (checks/all_uploads_browser.py)
        if run_section("uploads"):
            if app:
                app.stop()          # an app of its own, with users and roles on (an admin and a Buyer)
                app = None
            all_uploads_browser.run(data, check, sys.modules[__name__])
        # ---------------------------------------------------------------- market: IA v3 part D, Market prices (checks/market_browser.py)
        if run_section("market"):
            if app:
                app.stop()          # an app of its own, with users and roles on (an admin and a Viewer)
                app = None
            market_browser.run(data, check, sys.modules[__name__])

        # ---------------------------------------------------------------- blocks: the admins' block names (docs/BLOCKS.md)
        if run_section("blocks"):
            if app:
                app.stop()          # section 3's app (or the first one, already stopped): one app on the data at a time
                app = None
            block_labels(data, check)
    except BaseException:           # a crash fails the run like any check, and keeps what it needs to be looked into
        ok = False
        print("CRASHED:")
        traceback.print_exc()
    finally:
        run_section(None)
        TAGS.report(check)
        if app:
            app.stop()
        if ok:
            shutil.rmtree(data, ignore_errors=True)
            db.drop()
        else:
            print(f"The servers' logs and the data are kept in {data}; the database in {db.name} on the test server")
    print("ALL OK" if ok else "SOMETHING FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
