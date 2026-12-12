"""check_server.py's part "f3b" (part F3-B, GP 4 Dec 2026: the one table tool on the small lists too): the small lists'
downloads as shown. A list held in the browser (the Negotiation desk, Mills, the meeting sheets and a fabric's quote
history on Right cost; Uploads; Yarn forecast's lists) sends what it shows to its own page's address, which writes it as
CSV or Excel: the headings and rows as sent, a text starting like a formula never run, at most MAX_ROWS rows and 24 MB, a
file name of plain words, and each address refused for a role without its page. Run inside check_server.py's suite
(TAGS.unit("f3b")) through its TestClient `c`. Every name and value here is made up."""
import csv
import io
import os

GP = {"X-MS-CLIENT-PRINCIPAL-NAME": "gp@example.com"}
VIEWER = {"X-MS-CLIENT-PRINCIPAL-NAME": "f3b-viewer@example.com"}     # a made-up Viewer, its role's pages unticked for a moment
ROUTES = {"/api/lists/rightcost/download": "page:rightcost", "/api/lists/uploads/download": "page:list", "/api/lists/forecast/download": "page:forecast",
          # part F3-C (7 Dec 2026): the rows ticked on Purchase lines and the Fab library
          "/api/lists/purchase-lines/download": "page:purchase_lines", "/api/lists/fab-library/download": "page:fab_library",
          "/api/lists/fab-groups/download": "page:groups"}          # the ticked Fab groups (7 Dec 2026)


def _csv(resp):
    return list(csv.reader(io.StringIO(resp.content.decode("utf-8-sig"))))


def _xlsx(resp):
    import openpyxl
    ws = openpyxl.load_workbook(io.BytesIO(resp.content)).worksheets[0]
    return [[c.value for c in row] for row in ws.iter_rows()], ws


def run(c, check, server):
    from rules import access, table_tool
    k = "F3-B small lists:"
    heads = ["Mill", "Quote Rs/m", "Remarks", "Blank"]
    rows = [["MU Small Mill", 262.5, "=HYPERLINK(\"http://example.com\",\"x\")", None], ["MU Other Mill", 241, "-1 -2", None], ["MU Third Mill", -12.5, "@cmd", "Plain"]]
    out = {}
    for path in ROUTES:
        rc = c.post(path, json={"shown": {"fmt": "csv", "name": "Negotiation desk", "heads": heads, "rows": rows}})
        rx = c.post(path, json={"shown": {"fmt": "xlsx", "name": "Bad\"name\r\n=x/..", "heads": heads, "rows": rows}})
        got_c, (got_x, ws) = _csv(rc), _xlsx(rx)
        bad = [c.post(path, json=b).status_code for b in ({"shown": {"fmt": "pdf", "heads": ["a"], "rows": []}}, {"shown": {"fmt": "csv", "heads": ["a", "b"], "rows": [["x"]]}},
                                                         {"shown": {"fmt": "csv", "heads": ["a"], "rows": [[{"x": 1}]]}}, {"shown": "x"}, {})]
        out[path] = (rc.status_code, rx.status_code, got_c, got_x, ws, bad, rc.headers.get("content-disposition", ""), rx.headers.get("content-disposition", ""))
    check(f"{k} each page's download as shown writes the headings and rows sent, in their order: CSV (a text starting like a formula with a ' "
          "before it; a number as a number) and Excel (a formula as text); the file named in plain words; a wrong format, row or cell refused (400)",
          all(v[0] == 200 and v[1] == 200 and v[2][0] == heads and v[2][1] == ["MU Small Mill", "262.5", "'=HYPERLINK(\"http://example.com\",\"x\")", ""]
              and v[2][2][2] == "'-1 -2" and v[2][3][:3] == ["MU Third Mill", "-12.5", "'@cmd"]
              and v[3][0] == heads and v[3][1][1] == 262.5 and v[4].cell(row=2, column=3).data_type == "s" and str(v[3][1][2]).startswith("=")
              and v[5] == [400, 400, 400, 400, 400] and 'filename="Negotiation desk.csv"' in v[6] and 'filename="Bad name x.xlsx"' in v[7]
              for v in out.values()), str({p: (v[0], v[1], v[2][:2], v[5], v[6], v[7]) for p, v in out.items()})[:900])
    # the cap: more rows than a download holds, refused in words; a body larger than the address takes, refused before it is read
    many = c.post("/api/lists/forecast/download", json={"shown": {"fmt": "csv", "heads": ["a"], "rows": [[1]] * (table_tool.MAX_ROWS + 1)}})
    big = {p: c.post(p, content=b'{"shown": {"fmt": "csv", "heads": ["a"], "rows": [["' + b"x" * (25 * 1024 * 1024) + b'"]]}}',
                     headers={"Content-Type": "application/json"}) for p in ROUTES}
    check(f"{k} more rows than a download holds ({table_tool.MAX_ROWS:,}) are refused (413) in words; a body over 24 MB is refused (413) before it is read",
          many.status_code == 413 and "filter the list first" in many.json().get("detail", "")
          and all(r.status_code == 413 and "larger than this address takes" in r.json().get("detail", "") for r in big.values()),
          f"{many.status_code} {[r.status_code for r in big.values()]}")
    # each address is its page's: in ROUTES with the page's permission, in that page's PAGE_USES, and refused (403) to a role without it
    check(f"{k} each address keeps its page's permission (Right cost, Uploads' fabric list, Yarn forecast) and is in what that page reads",
          all(access.ROUTES.get(f"POST {p}") == perm and f"POST {p}" in access.PAGE_USES.get(perm, []) for p, perm in ROUTES.items()),
          str({p: access.ROUTES.get(f"POST {p}") for p in ROUTES}))

    def on():
        c.post("/api/users/add", json={"email": VIEWER["X-MS-CLIENT-PRINCIPAL-NAME"], "name": "Made-up viewer", "role": "Viewer"}, headers=GP)
        got = {}
        body = {"shown": {"fmt": "csv", "name": "x", "heads": ["a"], "rows": [["b"]]}}
        for path, perm in ROUTES.items():
            yes = c.post(path, json=body, headers=VIEWER).status_code
            c.post("/api/users/permissions", json={"changes": [{"role": "Viewer", "permission": perm, "allowed": False}]}, headers=GP)
            try:
                no = c.post(path, json=body, headers=VIEWER)
            finally:
                c.post("/api/users/permissions", json={"changes": [{"role": "Viewer", "permission": perm, "allowed": True}]}, headers=GP)
            got[path] = (yes, no.status_code, "detail" in no.json() if no.headers.get("content-type", "").startswith("application/json") else False)
        return got
    keep = os.environ.get("RIGHTPRICE_ADMINS")
    os.environ["RIGHTPRICE_ADMINS"] = "gp@example.com"
    try:
        got = on()
    finally:
        if keep is None:
            os.environ.pop("RIGHTPRICE_ADMINS", None)
        else:
            os.environ["RIGHTPRICE_ADMINS"] = keep
    check(f"{k} a Viewer downloads a list as shown; with the list's page unticked for its role, refused (403, in words)",
          all(v == (200, 403, True) for v in got.values()), str(got))
    # a download's folder: when it cannot be made (a file in its place), a private folder of the process's own instead
    import tempfile
    was = table_tool.TEMP_DIR
    tmp = tempfile.mkdtemp(prefix="f3b-")
    blocker = os.path.join(tmp, "rightprice-downloads")
    open(blocker, "w").close()
    keep_tmp = tempfile.tempdir
    try:
        tempfile.tempdir = tmp
        table_tool.TEMP_DIR = os.path.join(tmp, "rightprice-downloads")
        d = table_tool.write(["a"], [["=1"]], "csv", "x")
        where = os.path.dirname(d.path)
        fine = where != blocker and os.path.isdir(where) and open(d.path, "rb").read() == "﻿a\r\n'=1\r\n".encode("utf-8")
        os.remove(d.path)
    finally:
        tempfile.tempdir = keep_tmp
        table_tool.TEMP_DIR = was
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)
    check(f"{k} the downloads' folder: where it cannot be made (a file in its place), a private folder of the process's own is used instead",
          fine, f"{where}")
    # the service worker counts only the big lists' answers as lists (the latest kept, the older dropped): its addresses
    # are those of every RP.grid.server in the pages (the 1st review of F3-B: an answer with a limit is not a list)
    import glob
    import re
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sw = open(os.path.join(here, "web", "sw.js"), encoding="utf-8").read()
    m = re.search(r"const LIST_PATHS = \[([^\]]*)\]", sw)
    kept = set(re.findall(r'"([^"]+)"', m.group(1))) if m else set()
    used = set()
    for f in glob.glob(os.path.join(here, "web", "**", "*.js"), recursive=True):
        if os.path.join(here, "web", "vendor") + os.sep in f:
            continue          # the libraries as released (web/vendor/, dec11 C2): no page of ours
        used |= set(re.findall(r'RP\.grid\.server\("([^"?]+)', open(f, encoding="utf-8").read()))
    check(f"{k} the service worker's list addresses (LIST_PATHS, web/sw.js) are every big list's (RP.grid.server in the pages), and no other",
          bool(used) and kept == used, f"{sorted(kept)} vs {sorted(used)}")
