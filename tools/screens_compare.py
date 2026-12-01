"""Screens compared before and after a change (named blocks, step 2; GP, 1 Dec 2026). A change to an FE- block should
change only that block's pages: this takes a screenshot of every page of the shell and every tab of the New cost popup
(check_browser.py's smoke test's pages), on a computer (1440 x 900) and an iPhone 13, once on main and once on the
change, each app on a throwaway database of its own with the same data (the purchase file and the Fab library that come
with the code, loaded through the app, as check_browser.py does), and compares them pixel by pixel.

Run (GitHub's checks run it on a pull request that changes an FE- block):
    RIGHTPRICE_TEST_DATABASE_URL=... python tools/screens_compare.py --base <a checkout of main> --blocks FE-Fabric-Page [--out screens]
It prints each page that differs by more than --threshold of its pixels (default 0.2%), saying whether it is a page of
the blocks changed (expected) or not, and writes the two screenshots and a picture of the differences (the pixels that
differ in red over a faded copy) to --out for every page that differs. It fails (exit 1) when a page outside the blocks
changed differs, unless --report-only.

Kept the same on both sides: the same data, the app's own "today" (RIGHTPRICE_TODAY), the browser's clock, Python's hash
seed, no animation, no text caret, times of day written as 00:00 (an upload's time differs between the two runs), toasts
hidden, Right cost's verdicts worked out before the first page, each page's requests finished before its picture."""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.parse

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
CLOCK = "2026-11-28T12:00:00+05:30"
# every text of the page with its times of day written 00:00 (and "n minutes ago" as one), so two runs minutes apart match
STEADY = r"""() => { const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n = w.nextNode(); n; n = w.nextNode()) { const t = n.nodeValue;
    const u = t.replace(/\b\d{1,2}:\d{2}(:\d{2})?(\s?[AaPp][Mm])?\b/g, '00:00').replace(/\b\d+ (seconds?|minutes?|hours?) ago\b/g, 'a while ago');
    if (u !== t) n.nodeValue = u; }
  const s = document.createElement('style'); s.textContent = '#toast, .toast, .pgtip { visibility: hidden !important; }'; document.head.appendChild(s); }"""


def slug(addr, device):
    return re.sub(r"[^A-Za-z0-9._-]+", "_", f"{device}__{addr}")[:150]


def shoot(code, out):
    """One side: the app of the code in `code` on a database of its own, the data loaded, every page's screenshot in `out`."""
    import check_browser as cb
    from playwright.sync_api import sync_playwright
    os.makedirs(out, exist_ok=True)
    db = cb.TestDatabase(name=f"rp_screens_{os.getpid()}")
    cb.DB["url"] = db.url
    data = tempfile.mkdtemp(prefix="rightprice-screens-")
    app = None
    try:
        app = cb.App(data, {"PYTHONHASHSEED": "20261127"}, code=code)
        shipped = cb.load_shipped(app)
        library = cb.load_library(app)
        app.costs()
        rich = cb.rich_row(app)
        if shipped.get("status") != "done" or library.get("status") != "done" or not rich:
            raise SystemExit(f"{code}: the data did not load ({shipped.get('status')}, {library.get('status')}, {rich})")
        pages = cb.smoke_pages(app, rich)
        shots = []
        with sync_playwright() as p:
            browser = p.chromium.launch()
            for label, dev in cb.SMOKE_DEVICES:
                ctx = browser.new_context(**(p.devices[dev] if isinstance(dev, str) else dev))
                ctx.add_init_script(cb.INIT)
                ctx.clock.set_fixed_time(CLOCK)
                for addr, block, where in pages:
                    page = ctx.new_page()
                    page.errors = []
                    cb.open_ready(page, app.base, addr, where)
                    app.costs()             # nothing being worked out again in the background
                    page.wait_for_load_state("networkidle", timeout=30000)
                    page.evaluate(STEADY)
                    page.wait_for_timeout(300)
                    name = slug(addr, label) + ".png"
                    page.screenshot(path=os.path.join(out, name), full_page=True, animations="disabled", caret="hide")
                    shots.append({"addr": addr, "block": block, "device": label, "file": name, "errors": page.errors[:3]})
                    page.close()
                ctx.close()
            browser.close()
        with open(os.path.join(out, "shots.json"), "w") as f:
            json.dump(shots, f, indent=1)
    finally:
        if app:
            app.stop()
        shutil.rmtree(data, ignore_errors=True)
        db.drop()


def pixels(path):
    import pymupdf as fitz
    import numpy as np
    pm = fitz.Pixmap(path)
    if pm.alpha:
        pm = fitz.Pixmap(pm, 0)
    return np.frombuffer(pm.samples, dtype=np.uint8).reshape(pm.height, pm.width, pm.n)[:, :, :3]


def compare(a_path, b_path, diff_path=None, tolerance=24):
    """The share of pixels that differ (by more than `tolerance` in a colour); a picture of them if diff_path is given."""
    import pymupdf as fitz
    import numpy as np
    a, b = pixels(a_path), pixels(b_path)
    h, w = max(a.shape[0], b.shape[0]), max(a.shape[1], b.shape[1])
    pad = lambda x: np.pad(x, ((0, h - x.shape[0]), (0, w - x.shape[1]), (0, 0)), constant_values=255)
    a2, b2 = pad(a), pad(b)
    differ = (np.abs(a2.astype(int) - b2.astype(int)) > tolerance).any(axis=2)
    if a.shape != b.shape:          # a page that grew or shrank: the part only one has differs
        differ[min(a.shape[0], b.shape[0]):, :] = True
        differ[:, min(a.shape[1], b.shape[1]):] = True
    share = float(differ.mean())
    if diff_path and share:
        pic = (b2 * 0.3 + 178).astype(np.uint8)
        pic[differ] = (220, 30, 30)
        fitz.Pixmap(fitz.csRGB, w, h, np.ascontiguousarray(pic).tobytes(), 0).save(diff_path)
    return share


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--base", help="a checkout of main (the code before the change)")
    ap.add_argument("--blocks", default="", help="the blocks the change touches (comma-separated): their pages may differ")
    ap.add_argument("--out", default="screens")
    ap.add_argument("--threshold", type=float, default=0.002, help="the share of a page's pixels that may differ (0.002: 0.2%%)")
    ap.add_argument("--report-only", action="store_true", help="say what differs, never fail")
    ap.add_argument("--shoot", nargs=2, metavar=("CODE", "OUT"), help=argparse.SUPPRESS)
    args = ap.parse_args()
    if args.shoot:
        shoot(*args.shoot)
        return 0
    if not args.base:
        ap.error("--base is needed")
    out = os.path.abspath(args.out)
    shutil.rmtree(out, ignore_errors=True)
    sides = {"main": (os.path.abspath(args.base), os.path.join(out, "main")), "change": (HERE, os.path.join(out, "change"))}
    t0 = time.time()
    procs = {k: subprocess.Popen([sys.executable, os.path.abspath(__file__), "--shoot", code, folder], cwd=HERE,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for k, (code, folder) in sides.items()}
    for k, p_ in procs.items():
        text, _ = p_.communicate()
        if p_.returncode:
            print(f"The screenshots of {k} could not be taken:\n{text[-3000:]}")
            print("SOMETHING FAILED")
            return 1
    print(f"   (screenshots of both sides: {time.time() - t0:.0f} s)")
    with open(os.path.join(sides["main"][1], "shots.json")) as f:
        before = {(s["addr"], s["device"]): s for s in json.load(f)}
    with open(os.path.join(sides["change"][1], "shots.json")) as f:
        after = {(s["addr"], s["device"]): s for s in json.load(f)}
    changed = {x.strip() for x in args.blocks.split(",") if x.strip()}
    os.makedirs(os.path.join(out, "differences"), exist_ok=True)
    unexpected, expected, same = [], [], 0
    for key in sorted(set(before) | set(after)):
        a, b = before.get(key), after.get(key)
        if not a or not b:
            (unexpected if (a or b)["block"] not in changed else expected).append((key, 1.0, "only on one side"))
            continue
        share = compare(os.path.join(sides["main"][1], a["file"]), os.path.join(sides["change"][1], b["file"]),
                        os.path.join(out, "differences", b["file"]))
        if share <= args.threshold:
            same += 1
            try:
                os.remove(os.path.join(out, "differences", b["file"]))
            except OSError:
                pass
            continue
        (expected if b["block"] in changed else unexpected).append((key, share, b["block"]))
    for title, rows in (("Differs, in a block changed (expected)", expected), ("DIFFERS, outside the blocks changed", unexpected)):
        for (addr, dev), share, why in rows:
            print(f"{title}: {urllib.parse.unquote(addr)} on {dev}: {share:.2%} of its pixels ({why})")
    print(f"{same} of {len(set(before) | set(after))} screenshots the same (within {args.threshold:.1%} of their pixels); "
          f"{len(expected)} differ in the blocks changed, {len(unexpected)} outside them. Pictures: {out}")
    if unexpected and not args.report_only:
        print("SOMETHING FAILED")
        return 1
    print("ALL OK" if not unexpected else "ALL OK (report only: pages outside the blocks changed differ, see above)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
