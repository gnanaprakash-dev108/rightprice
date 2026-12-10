"""check_server.py's part "speed" (track 5, 10 Dec 2026): what the app sends and how the browser may keep it. Run inside
check_server.py's suite (TAGS.unit("speed")) through its TestClient `c` (which asks for gzip, as a browser does).

- compression: the page, a script, a stylesheet and a JSON answer of 1 KB or more come gzipped (Vary: Accept-Encoding);
  a smaller answer, a font and a client that does not take gzip get them as they are;
- the page's scripts and stylesheets carry ?v=<their content's stamp> (the first 12 hex of its SHA-256), served
  "public, max-age=31536000, immutable"; the same file with no ?v=, an earlier stamp, and the service worker stay
  no-cache; the stamp follows the content (a changed file a new stamp, the same content its old one again);
- GET /api/costs/status: read-only, on Right cost's permission, says what /api/costs says as its ready and updating."""
import hashlib
import os
import re
import tempfile
import time


def run(c, check, server):
    from rules import access
    k = "Speed:"
    page = c.get("/")
    assets = re.findall(r'(?:src|href)="([^"#:]+)\?v=([^"]+)"', page.text)
    web = server.WEB
    stamped = [(a, v, hashlib.sha256(open(os.path.join(web, a), "rb").read()).hexdigest()[:12]) for a, v in assets]
    check(f"{k} every script and stylesheet the page names carries its content's stamp (?v= the first 12 hex of its SHA-256), "
          "so the address changes exactly when the file does, whatever a deploy does to the files' times",
          len(assets) >= 60 and all(v == want for _, v, want in stamped), str([x for x in stamped if x[1] != x[2]][:3]) + f" {len(assets)} files")

    js = next(a for a, _ in assets if a == "rightcost.js")
    css = next(a for a, _ in assets if a == "rightcost.css")
    v = dict(assets)
    got = {a: c.get(f"/{a}", params={"v": v[a]}) for a in (js, css)}
    plain = c.get("/" + js)
    old = c.get("/" + js, params={"v": "000000000000"})
    sw = c.get("/sw.js", params={"v": "abc"})
    check(f"{k} a script or stylesheet asked with its stamp is kept for a year and never asked again (public, max-age=31536000, "
          "immutable); the same file with no stamp or an earlier one, and the service worker, are checked before reuse (no-cache); "
          "the page itself no-cache",
          all(r.status_code == 200 and r.headers["cache-control"] == server.IMMUTABLE for r in got.values())
          and plain.headers["cache-control"] == "no-cache" and old.headers["cache-control"] == "no-cache"
          and sw.status_code == 200 and sw.headers["cache-control"] == "no-cache" and page.headers["cache-control"] == "no-cache",
          str({a: r.headers.get("cache-control") for a, r in got.items()}) + f" plain {plain.headers.get('cache-control')} old {old.headers.get('cache-control')} sw {sw.headers.get('cache-control')}")

    meta = c.get("/api/meta")
    small = c.get("/api/costs/status")
    font = c.get("/fonts/poppins-latin-400.woff2")
    raw = c.get("/" + js, params={"v": v[js]}, headers={"Accept-Encoding": "identity"})
    zipped = lambda r: r.headers.get("content-encoding") == "gzip" and "accept-encoding" in r.headers.get("vary", "").lower()
    check(f"{k} gzip: the page, a script, a stylesheet and a JSON answer of 1 KB or more come compressed (Vary: Accept-Encoding); "
          "an answer under 1 KB, a font (compressed already) and a client that does not take gzip get them as they are",
          zipped(page) and all(zipped(r) for r in got.values()) and zipped(meta) and len(meta.content) >= 1024
          and "content-encoding" not in small.headers and "content-encoding" not in font.headers and font.status_code == 200
          and "content-encoding" not in raw.headers and raw.content == got[js].content and len(raw.content) > 1024,
          f"page {page.headers.get('content-encoding')} js {got[js].headers.get('content-encoding')} css {got[css].headers.get('content-encoding')} "
          f"meta {meta.headers.get('content-encoding')} small {small.headers.get('content-encoding')} font {font.headers.get('content-encoding')} raw {raw.headers.get('content-encoding')}")

    # the stamp follows the content: a changed file a new stamp, the same content its stamp again
    was = server.WEB
    with tempfile.TemporaryDirectory() as d:
        try:
            server.WEB = d
            f = os.path.join(d, "x.js")
            open(f, "w").write("one();")
            s1 = server._stamp("x.js")
            time.sleep(0.01)
            open(f, "w").write("two(2);")
            s2 = server._stamp("x.js")
            open(f, "w").write("one();")
            os.utime(f, ns=(time.time_ns() + 10**9, time.time_ns() + 10**9))
            s3 = server._stamp("x.js")
        finally:
            server.WEB = was
            server._stamps.pop("x.js", None)
    check(f"{k} the stamp is the content's: a changed file gets a new one, the same content its earlier one again (a later change time alone moves nothing)",
          s1 != s2 and s1 == s3 and len(s1) == 12, f"{s1} {s2} {s3}")

    end = time.time() + 120
    while time.time() < end:
        full = c.get("/api/costs").json()
        st = c.get("/api/costs/status").json()
        if full["ready"] and st["ready"]:
            break
        time.sleep(1)
    check(f"{k} GET /api/costs/status says whether the costings are being worked out ({{ready, updating}}, a few bytes) as /api/costs says it, "
          "read-only on Right cost's permission (each page other than Right cost's asks it instead of the whole list)",
          set(st) == {"ready", "updating"} and st["ready"] == full["ready"] and st["updating"] == full["updating"]
          and access.ROUTES.get("GET /api/costs/status") == "page:rightcost" and "GET /api/costs/status" in access.PAGE_USES["page:rightcost"]
          and len(small.content) < 100, f"{st} costs ready {full['ready']} updating {full['updating']}")
