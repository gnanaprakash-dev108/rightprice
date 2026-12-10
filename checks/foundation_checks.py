"""check_server.py's part "foundation" (part F0, 3 Dec 2026): the database's own rules (db/030), the change record, the
feature switches, the error log, the deep health check, the layers round every request (request id, security headers,
size and rate limits) and the AI assistant's tools for them. Run inside check_server.py's suite (TAGS.unit("foundation")),
on its test database, through its TestClient `c`; each line goes through its `check(name, good, detail)`."""
import json
import os
import time


def _rpc(c, tok):
    hd = {"Authorization": "Bearer " + tok, "Accept": "application/json, text/event-stream", "Content-Type": "application/json"}

    def call(tool_, **args):
        r = c.post("/mcp", headers=hd, json={"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": tool_, "arguments": args}}).json()
        return json.loads(r["result"]["content"][0]["text"])
    return call


def _wait(until, limit=10.0):
    end = time.time() + limit
    while time.time() < end:
        if until():
            return True
        time.sleep(0.1)
    return until()


def run(c, check, server):
    import store
    from foundation import flags, integrity, web
    st = store.get()

    # ------------------------------------------------------------ the database's own rules
    with st.tx() as cx:
        applied = {r[0] for r in cx.all("SELECT name FROM schema_migration")}
        rules = {r[0] for r in cx.all("SELECT conname FROM pg_constraint WHERE conname LIKE 'f0\\_%%'")}
        idx = {r[0] for r in cx.all("SELECT indexname FROM pg_indexes WHERE indexname LIKE 'f0\\_%%'")}
    check("F0: the two table files are applied (030 the database's rules, 031 the change record, switches and error log)",
          {"030_integrity.sql", "031_audit_flags_errors.sql"} <= applied, str(sorted(applied))[-120:])
    check("F0: the database's rules are there (references, statuses, positive rates, ISO dates) and the indexes",
          len(rules) >= 20 and {"f0_purchase_line_state_upload", "f0_upload_status", "f0_fx_rate_positive", "f0_purchase_line_doc_date"} <= rules
          and {"f0_purchase_line_listing", "f0_purchase_line_held", "f0_purchase_line_removed", "f0_upload_sha256"} <= idx, f"{len(rules)} rules, {sorted(idx)}")
    got = integrity.run()
    check("F0: every rule holds on the rows the checks stored, and the unique rule is added (in the background, CONCURRENTLY)",
          not got["problems"] and integrity.pending() == [] and _index_valid(st, "f0_yarn_rate_dated_live"), str(got)[:400])
    check("F0: run again, nothing is left to do", not integrity.run()["validated"])
    refused = []
    for sql, args in (("UPDATE upload SET status = %s WHERE id = (SELECT min(id) FROM upload)", ("half read",)),
                      ("INSERT INTO fx_rate (currency, month, rate, source, entered_at) VALUES ('USD', '2026-09-01', %s, 'x', 'x')", (0,)),
                      ("INSERT INTO fx_rate (currency, month, rate, source, entered_at) VALUES ('USD', %s, 84, 'x', 'x')", ("Sep 2026",)),
                      ("UPDATE purchase_line SET state_upload_id = %s WHERE id = (SELECT min(id) FROM purchase_line)", (987654321,))):
        try:
            with st.tx(write="errors") as cx:       # (a write of no kind: no version moves, and it is always undone)
                raise _Undo(cx.run(sql, args).cur.rowcount)
        except _Undo as u:
            refused.append(u.n == 0)        # no row to break it on: nothing would be stored, as good as refused
        except Exception:
            refused.append(True)
    check("F0: the database refuses a status not in the code's list, a rate of 0, a month not YYYY-MM-01, a line naming no upload",
          all(refused), str(refused))

    # ------------------------------------------------------------ the layers round every request
    r = c.get("/api/meta", headers={"X-Request-ID": "check-f0-0001"})
    h = {k.lower(): v for k, v in r.headers.items()}
    check("F0: every answer carries the security headers (CSP with no framing, nosniff, same-origin referrer, DENY) and its request id",
          "frame-ancestors 'none'" in h.get("content-security-policy", "") and h.get("x-content-type-options") == "nosniff"
          and h.get("referrer-policy") == "same-origin" and h.get("x-frame-options") == "DENY" and h.get("x-request-id") == "check-f0-0001"
          and "script-src 'self';" in h.get("content-security-policy-report-only", "") and "strict-transport-security" not in h, str(h)[:400])
    page = c.get("/")
    check("F0: the shell page has them too, and a new request id when none is sent; HSTS only on https",
          "content-security-policy" in {k.lower() for k in page.headers} and len(page.headers.get("x-request-id", "")) == 16
          and "max-age=31536000" in c.get("/api/meta", headers={"X-Forwarded-Proto": "https"}).headers.get("strict-transport-security", ""))
    big = c.post("/api/costsheet/upload", content=b"x", headers={"Content-Length": str(31 * 1024 * 1024), "Content-Type": "multipart/form-data; boundary=x"})
    old = web.BODY_DEFAULT
    web.BODY_DEFAULT = 1000
    try:
        chunked = c.post("/api/list/remove", content=(b"x" * 400 for _ in range(5)), headers={"Content-Type": "application/json"})
    finally:
        web.BODY_DEFAULT = old
    check("F0: a body larger than its address takes is refused with 413, declared or sent in chunks; nothing was done",
          big.status_code == 413 and "30 MB" in big.json()["detail"] and chunked.status_code == 413, f"{big.status_code} {chunked.status_code}")
    limiter = next(m for m in _layers(server.app) if isinstance(m, web.RateLimit))
    old = web.UPLOADS_PER_MIN
    web.UPLOADS_PER_MIN = 2
    try:
        limiter.hits.clear()
        codes = [c.post("/api/freight-rates/upload", files={"file": ("f.xlsx", b"not a workbook")}).status_code for _ in range(3)]
        other = c.get("/api/meta").status_code
    finally:
        web.UPLOADS_PER_MIN = old
        limiter.hits.clear()
    check("F0: uploads beyond the limit in a minute get 429 with when to try again; other addresses are untouched",
          codes[:2] != [429, 429] and codes[2] == 429 and other == 200, str(codes))

    # ------------------------------------------------------------ with permissions off, the admin pages are shut
    shut = [c.get(a).status_code for a in ("/api/admin/audit", "/api/admin/errors", "/api/admin/flags", "/api/health/deep")]
    shut.append(c.post("/api/admin/flags", json={"name": "rate_limits", "enabled": False}).status_code)
    check("F0: with permissions off (no RIGHTPRICE_ADMINS) the change record, error log, switches and deep health are refused (403), "
          "and no switch can be flipped", shut == [403] * 5 and flags.on("rate_limits") is True, str(shut))
    fake = web._client({"client": ("10.0.0.9", 1)}, {"x-forwarded-for": "6.6.6.6, 203.0.113.7:51000"})
    check("F0: the rate limits count the address App Service's front end added (the last), not one the caller typed; the port goes",
          fake == "203.0.113.7" and web._client({}, {"x-forwarded-for": "[2001:db8::1]:443"}) == "2001:db8::1", fake)
    from foundation.errors import _scrub
    kept = _scrub('new row for relation "fx_rate" violates check constraint "f0_fx_rate_positive"\nDETAIL:  Failing row contains (7, USD, 0, 2026-01-01).')
    check("F0: the error log keeps the database's words but not the row (no prices or rates)", "Failing row" not in kept and "USD" not in kept
          and "f0_fx_rate_positive" in kept, kept)

    # ------------------------------------------------------------ the change record (permissions on, gp.check an admin)
    os.environ["RIGHTPRICE_ADMINS"] = "gp.check@example.com"
    me = {"X-MS-CLIENT-PRINCIPAL-NAME": "gp.check@example.com"}
    try:
        _admin_part(c, check, me)
    finally:
        os.environ.pop("RIGHTPRICE_ADMINS", None)
    _assistant_part(c, check)
    import clock_checks             # the app's one clock (10 Dec 2026): India's today, India time shown (checks/clock_checks.py)
    clock_checks.run(c, check)


def _admin_part(c, check, me):
    import store
    from fastapi.testclient import TestClient
    import server
    from foundation import audit, errors, flags
    st = store.get()
    name = _setting_names()[0]
    val = _a_valid_value(name)
    r1 = c.post("/api/app-settings", json={"values": {name: val}}, headers=me)
    rows = c.get("/api/admin/audit?entity=setting", headers=me).json()["rows"]
    check("F0: a settings change is in the change record: who (the signed-in person), which setting, what it was and became",
          r1.status_code == 200 and rows and rows[0]["entity_id"] == name and rows[0]["who"] == "gp.check@example.com" and rows[0]["after"] == val,
          str(rows[:1])[:300])
    r2 = c.post("/api/purchases/order-types", json={"sap_type": "ZZF0", "category": "Sampling"}, headers=me)
    ot = audit.rows(5, "order_type", "ZZF0")["rows"]
    check("F0: an order type set is recorded with the change, in its transaction",
          r2.status_code == 200 and ot and ot[0]["after"] == {"category": "Sampling"} and ot[0]["before"] is None and ot[0]["who"] == "gp.check@example.com", str(ot)[:300])
    flags_before = flags.on("rate_limits")
    f1 = c.post("/api/admin/flags", json={"name": "rate_limits", "enabled": False}, headers=me)
    off = flags.on("rate_limits")
    f2 = c.post("/api/admin/flags", json={"name": "rate_limits", "enabled": None}, headers=me)
    bad = c.post("/api/admin/flags", json={"name": "no_such_switch", "enabled": True}, headers=me)
    fr = audit.rows(5, "feature_flag", "rate_limits")["rows"]
    check("F0: a feature switch flipped takes effect at once, goes back to its default, refuses an unknown name, and each flip is recorded",
          f1.status_code == 200 and off is False and f2.status_code == 200 and flags.on("rate_limits") is flags_before is True and bad.status_code == 400
          and [x["action"] for x in fr[:2]] == ["back to its default", "switched off"] and c.get("/api/flags", headers=me).json()["rate_limits"] is True, str(fr)[:300])
    view = c.get("/api/admin/flags", headers=me).json()
    check("F0: the switches list says each one's default and what it does", all({"name", "default", "about", "enabled"} <= set(f) for f in view["flags"])
          and {f["name"] for f in view["flags"]} == set(flags.FLAGS))

    # ------------------------------------------------------------ the error log
    import foundation.health as fh
    real = fh.deep
    fh.deep = lambda: (_ for _ in ()).throw(RuntimeError("made up for the check: password=postgres"))
    try:
        raw = TestClient(server.app, raise_server_exceptions=False)
        boom = raw.get("/api/health/deep", headers={"X-Request-ID": "check-f0-boom", **me})
    finally:
        fh.deep = real
    found = _wait(lambda: any(x["request_id"] == "check-f0-boom" for x in errors.recent(20)["rows"]))
    row = next((x for x in errors.recent(20)["rows"] if x["request_id"] == "check-f0-boom"), {})
    check("F0: an error no route caught answers 500 and is kept in the error log: address, status, type, message, steps, who; no query, no body",
          boom.status_code == 500 and found and row["path"] == "/api/health/deep" and row["status"] == 500 and row["error_type"] == "RuntimeError"
          and "made up for the check" in row["message"] and "RuntimeError" in row["trace"] and row["who"] == "gp.check@example.com", str(row)[:400])
    with st.tx(write="costing_status") as cx:
        cx.run("INSERT INTO po_costing_run (reason, status, started_at, finished_at, error) VALUES ('check f0', 'failed', %s, %s, 'made up for the check')",
               (store._now(), store._now()))
    n1, n2 = errors.copy_failed_jobs(), errors.copy_failed_jobs()
    check("F0: a background job that failed (a brain run) is copied into the error log once", n1 >= 1 and n2 == 0
          and any(x["source"] == "background: the brain" and "made up for the check" in x["message"] for x in errors.recent(50)["rows"]), f"{n1} {n2}")
    with st.tx(write="errors") as cx:
        cx.run("INSERT INTO error_log (at, source, message) VALUES ('2020-01-01T00:00:00', 'check', 'old')")
    gone = errors.trim()
    check("F0: the error log keeps 90 days (an older row is trimmed)", gone >= 1 and not any(x["message"] == "old" for x in errors.recent(500)["rows"]))
    lst = c.get("/api/admin/errors?limit=5", headers=me).json()
    check("F0: GET /api/admin/errors lists the newest first, with the count of the last 24 hours", lst["rows"] and lst["last_24_hours"] >= 2
          and lst["rows"] == sorted(lst["rows"], key=lambda x: -x["id"]))

    # ------------------------------------------------------------ the deep health check
    d = c.get("/api/health/deep", headers=me).json()
    check("F0: /api/health/deep says the database, every table file applied, the rules holding, the brain, the errors",
          d["database"]["ok"] and d["tables"]["ok"] and d["tables"]["not_applied"] == [] and d["rules"]["pending"] == [] and "brain" in d
          and "last_24_hours" in d["errors"] and d["application_insights"]["active"] is False, json.dumps(d)[:500])



def _assistant_part(c, check):
    from foundation import audit
    # ------------------------------------------------------------ the AI assistant's tools
    tok = "f" * 40
    keep = os.environ.get("RIGHTPRICE_MCP_TOKEN")
    os.environ["RIGHTPRICE_MCP_TOKEN"] = tok
    try:
        call = _rpc(c, tok)
        e = call("recent_errors", limit=5)
        a = call("change_record", entity="feature_flag", limit=5)
        hd = call("deep_health")
        sw = call("set_feature_switch", name="security_headers_strict", enabled=True)
        strict = c.get("/api/meta").headers.get("content-security-policy", "")
        back = call("set_feature_switch", name="security_headers_strict", enabled=None)
        by_token = c.get("/api/health/deep", headers={"Authorization": "Bearer " + tok}).status_code
    finally:
        if keep is None:
            os.environ.pop("RIGHTPRICE_MCP_TOKEN", None)
        else:
            os.environ["RIGHTPRICE_MCP_TOKEN"] = keep
    check("F0: the assistant reads the error log, the change record and the deep health; flips a switch, recorded as \"AI assistant\"",
          e["rows"] and a["rows"] and hd["database"]["ok"] and sw.get("recorded_as") == "AI assistant" and "script-src 'self';" in strict
          and back.get("recorded_as") == "AI assistant" and audit.rows(1, "feature_flag")["rows"][0]["who"] == "AI assistant" and by_token == 200,
          str([e.get("error"), a.get("error"), sw.get("error")])[:300])

    # ------------------------------------------------------------ how a later part plugs in (foundation/parts.py, docs/adr/0017)
    import types
    from fastapi import FastAPI
    from fastapi.testclient import TestClient as _TC
    from rules import access
    from foundation import parts
    mod = types.ModuleType("f0_made_up_part")
    mod.router = parts.Router("made up")
    mod.router.get("/api/f0-made-up", "page:users")(lambda: {"ok": True})
    mod.tools = lambda tool, assistant: seen.append(assistant)
    seen, a2 = [], FastAPI()
    try:
        parts.include(a2, mod)
        parts.tools(None, "AI assistant", mod)
        got = _TC(a2).get("/api/f0-made-up").json()
        keys = [r.path for r in a2.router.routes if getattr(r, "path", None) == "/api/f0-made-up"]
        check("F0: a part plugs in with one line each: its route on the app as a route of its own, its permission in access.ROUTES, its tools added",
              got == {"ok": True} and keys and access.ROUTES.get("GET /api/f0-made-up") == "page:users" and seen == ["AI assistant"], str([got, keys, seen]))
    finally:
        access.ROUTES.pop("GET /api/f0-made-up", None)


class _Undo(Exception):
    def __init__(self, n):
        super().__init__(n)
        self.n = n


def _index_valid(st, name):
    with st.tx() as cx:
        r = cx.one("SELECT indisvalid FROM pg_index WHERE indexrelid = to_regclass(%s)", (name,))
    return bool(r and r[0])


def _layers(app):
    """The app's middleware instances, outermost first."""
    m = app.middleware_stack
    out = []
    while m is not None and len(out) < 50:
        out.append(m)
        m = getattr(m, "inner", None) or getattr(m, "app", None)
    return out


def _setting_names():
    from rules import app_settings
    return list(app_settings.DEFS)


def _a_valid_value(name):
    from rules import app_settings
    default, kind, lo, hi, _, _ = app_settings.DEFS[name]
    v = hi if default != hi else lo
    return int(v) if kind is int else round(float(v), 4)
