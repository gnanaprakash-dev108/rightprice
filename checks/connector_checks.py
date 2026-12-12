"""Claude's own sign-in to RightPrice (BE-Connect, 8 Dec 2026): the checks of check_server.py's "connector" part.

Made-up people only (b@example.com, v@example.com), on the part's own throwaway database, and a fake client-document
fetcher (no network). Run by check_server.py connector_checks(): run(c, check, server)."""
import asyncio
import base64
import contextvars
import hashlib
import json
import os
import re
import secrets
import time
import urllib.parse

CLAUDE = "https://claude.ai/oauth/mcp-oauth-client-metadata"
CODE = "https://claude.ai/oauth/claude-code-client-metadata"
EVIL = "https://claude.ai/oauth/lists-another-address"
CALLBACK = "https://claude.ai/api/mcp/auth_callback"
DOCS = {
    CLAUDE: {"client_id": CLAUDE, "client_name": "Claude", "redirect_uris": [CALLBACK], "token_endpoint_auth_method": "none"},
    CODE: {"client_id": CODE, "client_name": "Claude Code", "redirect_uris": ["http://localhost/callback", "http://127.0.0.1/callback"]},
    EVIL: {"client_id": EVIL, "redirect_uris": ["https://evil.example/callback"]},
}
BASE = "http://testserver"
TOKEN = "c" * 40
GP, BEA, VIC = "gp@example.com", "b@example.com", "v@example.com"
TWIN = "b2@example.com"            # a second person with the same display name as BEA


def H(email):
    return {"X-MS-CLIENT-PRINCIPAL-NAME": email}


def pkce():
    v = secrets.token_urlsafe(48)
    return v, base64.urlsafe_b64encode(hashlib.sha256(v.encode()).digest()).rstrip(b"=").decode()


def run(c, check, server):
    from rules import access, connector
    fetched = []

    def fake(url):
        fetched.append(url)
        if url not in DOCS:
            raise connector.ClientError("fetch_http_404")
        return DOCS[url]
    kept_fetcher, kept_now = connector.FETCHER, connector.now
    connector.FETCHER = fake
    connector.forget_clients()
    for k in ("RIGHTPRICE_ADMINS", "RIGHTPRICE_MCP_TOKEN", "WEBSITE_SITE_NAME", "WEBSITE_AUTH_ENABLED", "WEBSITE_HOSTNAME",
              "RIGHTPRICE_PUBLIC_URL", "RIGHTPRICE_CLAUDE_CLIENT_HOSTS", "RIGHTPRICE_CLAUDE_REDIRECTS"):
        os.environ.pop(k, None)
    try:
        _run(c, check, server, access, connector, fetched)
    finally:
        connector.FETCHER, connector.now = kept_fetcher, kept_now
        connector.forget_clients()
        for k in ("RIGHTPRICE_ADMINS", "RIGHTPRICE_MCP_TOKEN"):
            os.environ.pop(k, None)


def _run(c, check, server, access, connector, fetched):
    real_now = connector.now
    excluded = ["/.well-known/oauth-protected-resource", "/.well-known/oauth-protected-resource/mcp", "/.well-known/oauth-authorization-server"]

    # ---- the one switch: without RIGHTPRICE_MCP_TOKEN everything of Claude's sign-in answers 404
    off = [c.get(p).status_code for p in excluded] + [c.get("/oauth/authorize", headers=H(GP)).status_code,
                                                      c.post("/oauth/token", data={"grant_type": "x"}).status_code,
                                                      c.post("/oauth/revoke", data={"token": "x"}).status_code, c.post("/mcp", json={}).status_code]
    check("Claude sign-in: switched off with /mcp (no RIGHTPRICE_MCP_TOKEN): the metadata, the sign-in, the token, the revoke and /mcp all answer 404",
          off == [404] * len(off), str(off))
    # nobody named as the caller (a path that forgot to set one) is refused, never taken for the fixed key
    bare = contextvars.Context().run(lambda: (access.assistant_refusal("GET /api/costs"), access.assistant_caller()["kind"]))
    check("Claude sign-in: a tool call with nobody named as its caller is refused (it is not taken for the fixed key)",
          bare[1] == "none" and "Nobody is named" in (bare[0] or ""), str(bare))
    # sign-in headers sent to an address App Service lets through without its sign-in are dropped; elsewhere kept
    def seen_by_app(path):
        got = []

        async def inner(scope, receive, send):
            got.extend(k for k, _ in scope["headers"])
        hd = [(b"x-ms-client-principal-name", GP.encode()), (b"X-MS-CLIENT-PRINCIPAL", b"e30="), (b"x-ms-client-principal-idp", b"aad"),
              (b"accept", b"*/*")]
        asyncio.run(server.NoSignInHeadersWhereSkipped(inner)({"type": "http", "path": path, "headers": hd}, None, None))
        return got
    skipped = [seen_by_app(p) for p in ("/mcp", "/mcp/health", "/.well-known/oauth-authorization-server", "/oauth/token", "/oauth/revoke")]
    kept_on = [seen_by_app(p) for p in ("/oauth/authorize", "/oauth/consent", "/api/connections", "/")]
    check("Claude sign-in: on the addresses let through without the Microsoft sign-in, sign-in headers a caller sends are dropped; "
          "every other address keeps them as Azure sets them",
          all(s == [b"accept"] for s in skipped) and all(len(k) == 4 for k in kept_on), str(skipped + kept_on)[:300])
    # the real fetcher's overall deadline: a fetch still going after it is given up (no network: the fetch itself is stood in)
    kept = connector._fetch, connector.CIMD_DEADLINE
    connector._fetch, connector.CIMD_DEADLINE = (lambda url, deadline: time.sleep(1.5) or {}), 0.3
    t0 = time.monotonic()
    try:
        connector.fetch_document(CLAUDE)
        slow = "fetched"
    except connector.ClientError as e:
        slow = e.reason
    finally:
        connector._fetch, connector.CIMD_DEADLINE = kept
    took = time.monotonic() - t0
    time.sleep(1.4)                     # the stood-in fetch ends and gives its place back
    check("Claude sign-in: fetching an app's identity document has one deadline for the whole fetch, not only for each wait on the socket",
          slow == "fetch_timeout" and took < 1.0 and connector._fetching._value == connector.CIMD_AT_ONCE, f"{slow} {took:.2f}s")

    # the real fetch names itself: claude.ai answers 403 to Python's own "Python-urllib/3.x" (no network: the opener is stood in)
    seen = {}

    class _Opener:
        def open(self, req, timeout=None):
            seen["agent"] = req.get_header("User-agent")
            raise OSError("stood in")
    kept_build = connector.urllib.request.build_opener
    connector.urllib.request.build_opener = lambda *a: _Opener()
    try:
        connector._fetch(CLAUDE, time.monotonic() + 5)
    except connector.ClientError:
        pass
    finally:
        connector.urllib.request.build_opener = kept_build
    check("Claude sign-in: fetching an app's identity document sends RightPrice's own User-Agent, not Python's (refused by claude.ai)",
          (seen.get("agent") or "").startswith("RightPrice/"), seen.get("agent"))

    os.environ["RIGHTPRICE_MCP_TOKEN"] = TOKEN
    fixed = {"Authorization": "Bearer " + TOKEN, "Accept": "application/json, text/event-stream", "Content-Type": "application/json"}

    # ---- the metadata (no person, no data) and /mcp's 401
    prm, prm_mcp, asm = (c.get(p) for p in excluded)
    a = asm.json()
    check("Claude sign-in: RFC 9728 metadata names /mcp and this site as its sign-in; RFC 8414 metadata: client documents (CIMD), no "
          "secret, S256 only, iss in the answer, one scope; both kept 5 minutes",
          prm.json() == prm_mcp.json() == {"resource": BASE + "/mcp", "authorization_servers": [BASE], "scopes_supported": ["rightprice"],
                                           "bearer_methods_supported": ["header"], "resource_name": "RightPrice"}
          and a["issuer"] == BASE and a["authorization_endpoint"] == BASE + "/oauth/authorize" and a["token_endpoint"] == BASE + "/oauth/token"
          and a["revocation_endpoint"] == BASE + "/oauth/revoke" and a["client_id_metadata_document_supported"] is True
          and a["token_endpoint_auth_methods_supported"] == ["none"] and a["code_challenge_methods_supported"] == ["S256"]
          and a["authorization_response_iss_parameter_supported"] is True and a["scopes_supported"] == ["rightprice"]
          and "registration_endpoint" not in a and asm.headers["cache-control"] == "public, max-age=300", json.dumps(a)[:300])
    bare, wrong = c.post("/mcp", json={}), c.post("/mcp", json={}, headers={"Authorization": "Bearer rpc_at_" + "A" * 43})
    want = f'Bearer resource_metadata="{BASE}/.well-known/oauth-protected-resource/mcp", scope="rightprice"'
    check("Claude sign-in: /mcp without a token answers 401 saying where to sign in (WWW-Authenticate resource_metadata); with an unknown "
          "token, error=\"invalid_token\" too; the words stay as before",
          bare.status_code == 401 and bare.headers["www-authenticate"] == want and wrong.status_code == 401
          and wrong.headers["www-authenticate"] == want + ', error="invalid_token"'
          and bare.json()["detail"] == "A token is needed: send the header Authorization: Bearer <token>.", bare.headers.get("www-authenticate", ""))

    # ---- permissions off: nobody can allow Claude (RightPrice cannot tell whose role it would be)
    v0, ch0 = pkce()
    q0 = {"response_type": "code", "client_id": CLAUDE, "redirect_uri": CALLBACK, "code_challenge": ch0, "code_challenge_method": "S256",
          "state": "s0", "resource": BASE + "/mcp", "scope": "rightprice"}
    r = c.get("/oauth/authorize", params=q0, headers=H(GP))
    check("Claude sign-in: with Users and roles off, the \"Allow Claude?\" page refuses in plain words; the connections page says so too",
          r.status_code == 403 and "needs Users and roles switched on" in r.text and c.get("/api/connections", headers=H(GP)).json()["on"] is False
          and c.post("/api/connections/withdraw", json={"id": 1}, headers=H(GP)).status_code == 409)

    # ---- people: made up, with their roles
    os.environ["RIGHTPRICE_ADMINS"] = GP
    for email, name, role in ((BEA, "Bea Buyer", "Buyer"), (VIC, "Vic Viewer", "Viewer")):
        c.post("/api/users/add", json={"email": email, "name": name, "role": role}, headers=H(GP))

    def authorize(who, **over):
        v, ch = pkce()
        q = {"response_type": "code", "client_id": CLAUDE, "redirect_uri": CALLBACK, "code_challenge": ch, "code_challenge_method": "S256",
             "state": "st-" + secrets.token_hex(4), "resource": BASE + "/mcp", "scope": "rightprice"}
        q.update(over)
        q = {k: v_ for k, v_ in q.items() if v_ is not None}
        return c.get("/oauth/authorize", params=q, headers=H(who), follow_redirects=False), v, q

    def form_of(page):
        return dict(re.findall(r'name="(req|csrf)" value="([^"]*)"', page.text))

    def allow(who, choice="allow", **over):
        page, v, q = authorize(who, **over)
        f = form_of(page)
        r = c.post("/oauth/consent", data=dict(f, choice=choice), headers=H(who), follow_redirects=False)
        back = urllib.parse.urlsplit(r.headers.get("location", ""))
        return page, r, dict(urllib.parse.parse_qsl(back.query)), v, q

    def tokens(code, v, q, **over):
        body = {"grant_type": "authorization_code", "code": code, "redirect_uri": q["redirect_uri"], "code_verifier": v,
                "client_id": q["client_id"], "resource": BASE + "/mcp"}
        body.update(over)
        return c.post("/oauth/token", data={k: x for k, x in body.items() if x is not None})

    def refresh(rt, client_id=CLAUDE):
        return c.post("/oauth/token", data={"grant_type": "refresh_token", "refresh_token": rt, "client_id": client_id, "resource": BASE + "/mcp"})

    def mcp(at, method, params):
        hd = {"Authorization": "Bearer " + at, "Accept": "application/json, text/event-stream", "Content-Type": "application/json"}
        return c.post("/mcp", headers=hd, json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params})

    def names(at):
        return {t["name"] for t in mcp(at, "tools/list", {}).json()["result"]["tools"]}

    def call(at, name, **args):
        return json.loads(mcp(at, "tools/call", {"name": name, "arguments": args}).json()["result"]["content"][0]["text"])

    # ---- the "Allow Claude?" page
    page, v, q = authorize(BEA)
    f = form_of(page)
    csp = page.headers.get("content-security-policy", "")
    check("Claude sign-in: the \"Allow Claude?\" page shows who is signed in, the app and where it sends back, and what the person's role may "
          "do; it has Allow and Deny; it cannot be framed, is not kept, sends a Referer only here (header and page: no-referrer made Allow post Origin null, which Azure refused), and its form may go only here and back to Claude",
          page.status_code == 200 and "Bea Buyer" in page.text and BEA in page.text and "Buyer:" in page.text and "claude.ai" in page.text
          and "Recorded as “Bea Buyer via Claude”" in page.text and 'value="allow"' in page.text and 'value="deny"' in page.text
          and len(f.get("req", "")) == 32 and len(f.get("csrf", "")) >= 40 and "frame-ancestors 'none'" in csp
          and "form-action 'self' https://claude.ai" in csp and "script-src" not in csp and page.headers["x-frame-options"] == "DENY"
          and page.headers["cache-control"] == "no-store" and page.headers["referrer-policy"] == "same-origin"
          and "no-referrer" not in page.text
          and page.headers["cross-origin-opener-policy"] == "unsafe-none" and fetched == [CLAUDE], csp)
    stolen = c.post("/oauth/consent", data=dict(f, choice="allow"), headers=H(VIC), follow_redirects=False)
    forged = c.post("/oauth/consent", data=dict(f, csrf="x" * 43, choice="allow"), headers=H(BEA), follow_redirects=False)
    check("Claude sign-in: the page's answer is refused from another person, or without its own form key (CSRF), and is still there after",
          stolen.status_code == 400 and forged.status_code == 400 and "run out" in stolen.text)
    r = c.post("/oauth/consent", data=dict(f, choice="allow"), headers=H(BEA), follow_redirects=False)
    back = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(r.headers["location"]).query))
    again = c.post("/oauth/consent", data=dict(f, choice="allow"), headers=H(BEA), follow_redirects=False)
    check("Claude sign-in: Allow sends the person back to Claude's callback with a code, Claude's state, and iss (RFC 9207); the page "
          "answers once",
          r.status_code == 303 and r.headers["location"].startswith(CALLBACK + "?") and back.get("state") == q["state"]
          and back.get("iss") == BASE and re.match(r"^rpc_cd_[A-Za-z0-9_-]{43}$", back.get("code", "")) and again.status_code == 400, str(back))
    code = back["code"]
    bad_pkce = tokens(code, "w" * 50, q)
    bad_redirect = tokens(code, v, q, redirect_uri="https://claude.ai/api/mcp/other")
    bad_resource = tokens(code, v, q, resource="https://elsewhere.example/mcp")
    bad_client = tokens(code, v, q, client_id=CODE)
    t = tokens(code, v, q)
    tj = t.json()
    check("Claude sign-in: a wrong PKCE verifier, a wrong redirect, a wrong resource (invalid_target) or another client do not spend the code; "
          "the right one gives an access token (an hour) and a refresh token, never kept",
          bad_pkce.json() == {"error": "invalid_grant"} and bad_redirect.json() == {"error": "invalid_grant"}
          and bad_resource.json() == {"error": "invalid_target"} and bad_client.json() == {"error": "invalid_grant"} and t.status_code == 200
          and re.match(r"^rpc_at_", tj.get("access_token", "")) and re.match(r"^rpc_rt_", tj.get("refresh_token", ""))
          and tj["token_type"] == "Bearer" and tj["expires_in"] == 3600 and tj["scope"] == "rightprice"
          and t.headers["cache-control"] == "no-store" and t.headers["pragma"] == "no-cache", t.text[:200])
    at, rt = tj["access_token"], tj["refresh_token"]

    # ---- /mcp as the person, with their role
    full = names(TOKEN)
    mine = names(at)
    check("Claude sign-in: tools/list shows only what the person's role may use (a Buyer: adding to the fabric list, no rate edits, no users); "
          "the fixed key still lists every tool",
          full == set(server.mcp_server.MIRRORS) and mine < full and "add_fabric_to_list" in mine and "edit_rate_table" not in mine
          and "cost_fabric" in mine,
          f"{len(mine)} of {len(full)}")
    ex = call(at, "list_choices")["example"]
    added = call(at, "add_fabric_to_list", choices=dict(ex, **{"Fabric code": "CL-1", "Supplier": "MU Claude", "Quoted price (Rs/m)": 190,
                                                               "Order quantity (m)": 1000}))
    refused = call(at, "edit_rate_table", sheet="Settings", changes=[])
    by_key = call(TOKEN, "add_fabric_to_list", choices=dict(ex, **{"Fabric code": "CL-2", "Supplier": "MU Claude", "Quoted price (Rs/m)": 191,
                                                                   "Order quantity (m)": 1000}))
    check("Claude sign-in: a change through Claude is recorded under the person's name (\"Bea Buyer via Claude\"); a tool their role may "
          "not use is refused in plain words; the fixed key's changes stay \"AI assistant\"",
          added.get("added") is True and added.get("recorded_as") == "Bea Buyer via Claude"
          and refused.get("error", "").startswith("Your role (Buyer) may not") and by_key.get("recorded_as") == "AI assistant",
          f"{added} {refused}")
    # the Calculator's "shown to admins first" switch counts for Claude as on the person's own screens
    c.post("/api/calculator/settings", json={"values": {"calc_feature": "everyone"}}, headers=H(GP))
    to_all = names(at)
    c.post("/api/calculator/settings", json={"values": {"calc_feature": "admins"}}, headers=H(GP))
    to_admins = names(at)
    overview = call(at, "calculator_overview")
    desk = call(at, "negotiation_desk")
    moved = call(at, "desk_change", id=1, step="Negotiate")
    screen = c.get("/api/desk", headers=H(BEA)).status_code
    check("Claude sign-in: with the Calculator shown to admins first, a Buyer's Claude is refused the Negotiation desk (reading it and "
          "changing a row) as their own screen is, and does not list it; shown to everyone, it is listed; the fixed key keeps it",
          {"negotiation_desk", "desk_change"} <= to_all and not {"negotiation_desk", "desk_change"} & to_admins
          and "shown to admins first" in desk.get("error", "") and "shown to admins first" in moved.get("error", "")
          and "Nothing was done" in moved.get("error", "") and screen == 403 and "negotiation_desk" in names(TOKEN)
          and "calculator_overview" in to_admins and "kpis" in overview and overview["uploads"] == [] and "shown to admins first" in overview.get("hidden", ""),
          str([desk, moved, screen, sorted(overview)]))
    # the switch's list of addresses is the one the routes hold back (each calls _shown)
    from rules import calculator
    held = set()
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for name in ("calculator_routes.py", "negotiate_routes.py"):
        text = open(os.path.join(root, "rules", name), encoding="utf8").read()
        for block in text.split("@router.")[1:]:
            m = re.match(r'(get|post)\("([^"]+)"', block)
            if m and "_shown(request)" in block:
                held.add(f"{m.group(1).upper()} {m.group(2)}")
    check("Claude sign-in: the Calculator switch's list for Claude's tools is the very list of addresses its screens hold back",
          held == set(calculator.FEATURE_ROUTES), str(held ^ set(calculator.FEATURE_ROUTES)))
    # two people with the same name: each one's Claude removes only that person's own steps
    c.post("/api/users/add", json={"email": TWIN, "name": "Bea Buyer", "role": "Buyer"}, headers=H(GP))
    _, _, back, v, q = allow(TWIN)
    twin = tokens(back["code"], v, q).json()["access_token"]
    step = call(at, "record_tracker_step", key=added.get("key", ""), kind="Mill's quote", price_per_m=190)
    not_theirs = call(twin, "remove_my_tracker_step", key=added.get("key", ""), kind="Mill's quote", price_per_m=190)
    own = call(at, "remove_my_tracker_step", key=added.get("key", ""), kind="Mill's quote", price_per_m=190)
    # GP, 12 Dec 2026: part H9: the line is Bea's own, so to another person it is not found at all
    check("Claude sign-in: a step recorded through Claude is kept with the person's sign-in address beside \"<name> via Claude\": "
          "another person of the same name cannot remove it as their own (the line is not theirs: not found); its own person can",
          step.get("recorded") is True and "not found" in str(not_theirs.get("error", "")).lower() and own.get("removed") is True,
          str([step, not_theirs, own])[:400])

    # ---- refresh: rotated every time, the same pair within a minute, taken as stolen after
    r1 = refresh(rt)
    r1j = r1.json()
    r1b = refresh(rt).json()
    check("Claude sign-in: a refresh token gives a new pair once; asked again within the minute it gives the same new pair",
          r1.status_code == 200 and r1j["refresh_token"] != rt and r1j["access_token"] != at and r1b.get("refresh_token") == r1j["refresh_token"]
          and r1b.get("access_token") == r1j["access_token"] and "add_fabric_to_list" in names(r1j["access_token"]), str(r1b)[:200])
    connector.now = lambda: real_now() + 120
    try:
        stolen = refresh(rt)
        after = mcp(r1j["access_token"], "tools/list", {})
        later = refresh(r1j["refresh_token"])
    finally:
        connector.now = real_now
    check("Claude sign-in: the old refresh token after the minute is taken as stolen: refused, and the whole connection is withdrawn (its new "
          "tokens stop working too)",
          stolen.json() == {"error": "invalid_grant"} and after.status_code == 401 and later.json() == {"error": "invalid_grant"})

    # ---- RFC 7009 revoke, and a code used twice
    _, r, back, v, q = allow(BEA)
    tj = tokens(back["code"], v, q).json()
    replay = tokens(back["code"], v, q)
    check("Claude sign-in: a code used twice is refused and withdraws the connection it made",
          replay.json() == {"error": "invalid_grant"} and mcp(tj["access_token"], "tools/list", {}).status_code == 401)
    _, r, back, v, q = allow(BEA)
    tj = tokens(back["code"], v, q).json()
    ok_before = mcp(tj["access_token"], "tools/list", {}).status_code
    rv = c.post("/oauth/revoke", data={"token": tj["refresh_token"]})
    unknown = c.post("/oauth/revoke", data={"token": "rpc_rt_" + "B" * 43})
    check("Claude sign-in: Claude's disconnect (RFC 7009 revoke) withdraws the connection; an unknown token is answered 200 and nothing else",
          ok_before == 200 and rv.status_code == 200 and rv.json() == {} and mcp(tj["access_token"], "tools/list", {}).status_code == 401
          and refresh(tj["refresh_token"]).json() == {"error": "invalid_grant"} and unknown.status_code == 200 and unknown.json() == {})

    # ---- Deny, a code run out, Claude Code on the person's own computer
    _, r, back, _, q = allow(BEA, choice="deny")
    check("Claude sign-in: Deny sends the person back with access_denied, Claude's state and iss, and no code",
          r.status_code == 303 and back == {"error": "access_denied", "state": q["state"], "iss": BASE})
    _, r, back, v, q = allow(BEA)
    connector.now = lambda: real_now() + 61
    try:
        late = tokens(back["code"], v, q)
    finally:
        connector.now = real_now
    check("Claude sign-in: a code older than a minute is refused", late.json() == {"error": "invalid_grant"})
    _, r, back, v, q = allow(BEA, client_id=CODE, redirect_uri="http://127.0.0.1:53111/callback")
    loop = tokens(back.get("code", ""), v, q)
    check("Claude sign-in: Claude Code goes back to a /callback on the person's own computer (any port); its connection is labelled Claude Code",
          r.headers["location"].startswith("http://127.0.0.1:53111/callback?") and loop.status_code == 200
          and any(x["app"] == "Claude Code" for x in c.get("/api/connections", headers=H(BEA)).json()["connections"]))
    loop_tokens = loop.json()

    # ---- what is refused before any page is shown
    cases = {
        "not a client document": authorize(BEA, client_id="my-client")[0],
        "a host not allowed": authorize(BEA, client_id="https://evil.example/client")[0],
        "a redirect the document does not list": authorize(BEA, redirect_uri="https://claude.ai/api/mcp/other")[0],
        "a redirect not Claude's": authorize(BEA, client_id=EVIL, redirect_uri="https://evil.example/callback")[0],
        "a part given twice": c.get("/oauth/authorize?client_id=" + urllib.parse.quote(CLAUDE) + "&client_id=" + urllib.parse.quote(CLAUDE), headers=H(BEA)),
    }
    check("Claude sign-in: a client_id that is not an allowed client document, a redirect not listed or not Claude's, or a link with a part "
          "twice is refused with a plain page, never sent back",
          all(x.status_code == 400 and "location" not in x.headers and "RightPrice" in x.text for x in cases.values()),
          str({k: x.status_code for k, x in cases.items()}))
    sent_back = {"resource": authorize(BEA, resource="https://elsewhere.example/mcp")[0],
                 "pkce": authorize(BEA, code_challenge=None)[0], "plain": authorize(BEA, code_challenge_method="plain")[0],
                 "type": authorize(BEA, response_type="token")[0], "scope": authorize(BEA, scope="everything")[0]}
    errs = {k: dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(x.headers.get("location", "")).query)).get("error") for k, x in sent_back.items()}
    check("Claude sign-in: once the redirect is safe, a wrong resource, no PKCE or a plain one, another response type or scope go back to "
          "Claude with the error (invalid_target, invalid_request, unsupported_response_type, invalid_scope)",
          errs == {"resource": "invalid_target", "pkce": "invalid_request", "plain": "invalid_request", "type": "unsupported_response_type",
                   "scope": "invalid_scope"}, str(errs))
    stranger = authorize("someone@example.com")[0]
    check("Claude sign-in: a person not in Users and roles is refused before any page (the site's own check)", stranger.status_code == 403
          and "req" not in form_of(stranger))

    # ---- the token and revoke addresses take only a form, each field once
    odd = [c.post("/oauth/token", json={"grant_type": "authorization_code"}).json(),
           c.post("/oauth/token", content="grant_type=refresh_token&grant_type=refresh_token", headers={"Content-Type": "application/x-www-form-urlencoded"}).json(),
           c.post("/oauth/token", data={"grant_type": "password"}).json(), c.post("/oauth/revoke", json={"token": "x"}).json()]
    check("Claude sign-in: /oauth/token and /oauth/revoke take a form only, each field once; an unknown grant type is named",
          odd == [{"error": "invalid_request"}, {"error": "invalid_request"}, {"error": "unsupported_grant_type"}, {"error": "invalid_request"}]
          and c.get("/oauth/token").status_code in (404, 405) and c.get("/oauth/revoke").status_code in (404, 405), str(odd))
    # App Service sign-in lets these through without the Microsoft screen, and may match an address that only begins with
    # one: such addresses answer nothing (no page, no data)
    beyond = [c.get(p + "x").status_code for p in excluded + ["/oauth/token", "/oauth/revoke"]] + \
             [c.get(p + "/x").status_code for p in excluded + ["/oauth/token", "/oauth/revoke"]] + \
             [c.post("/oauth/token/x", data={}).status_code, c.post("/oauth/revoke/x", data={}).status_code]
    check("Claude sign-in: an address that only begins with one let through without the Microsoft sign-in answers 404 or 405, nothing more",
          all(x in (404, 405) for x in beyond), str(beyond))

    # ---- the connections page: own, all for an admin, withdraw
    _, r, back, v, q = allow(VIC)
    vic = tokens(back["code"], v, q).json()
    mine_b = c.get("/api/connections", headers=H(BEA)).json()
    all_gp = c.get("/api/connections", headers=H(GP)).json()
    vic_row = next(x for x in all_gp["connections"] if x["email"] == VIC)
    not_hers = c.post("/api/connections/withdraw", json={"id": vic_row["id"]}, headers=H(BEA))
    check("Claude sign-in: Claude connections lists a person's own connections in force (app, when allowed, last used); an admin sees "
          "everyone's; nobody else can withdraw one that is not theirs",
          mine_b["admin"] is False and mine_b["connections"] and all(x["email"] == BEA for x in mine_b["connections"])
          and all_gp["admin"] is True and {BEA, VIC} <= {x["email"] for x in all_gp["connections"]} and vic_row["allowed_at"]
          and vic_row["last_used_at"] and not_hers.status_code == 404, json.dumps(mine_b)[:300])
    gone = c.post("/api/connections/withdraw", json={"id": vic_row["id"]}, headers=H(VIC))
    check("Claude sign-in: withdrawing on the page stops the connection at its next request, and it leaves the list",
          gone.status_code == 200 and mcp(vic["access_token"], "tools/list", {}).status_code == 401
          and refresh(vic["refresh_token"]).json() == {"error": "invalid_grant"}
          and all(x["id"] != vic_row["id"] for x in c.get("/api/connections", headers=H(VIC)).json()["connections"]))
    audit_rows = c.get("/api/admin/audit", params={"entity": "claude_connection"}, headers=H(GP))
    words = audit_rows.text
    check("Claude sign-in: allowing and withdrawing are kept in the change record, with who did it",
          audit_rows.status_code == 200 and "allowed" in words and "withdrawn" in words and VIC in words, words[:300])

    # ---- the person's role and switch count at the next request
    lt = loop_tokens["access_token"]
    c.post("/api/users/change", json={"email": BEA, "role": "Viewer"}, headers=H(GP))
    as_viewer = names(lt)
    c.post("/api/users/change", json={"email": BEA, "role": "Buyer"}, headers=H(GP))
    check("Claude sign-in: a person's role changed on Users and roles counts at Claude's next request: that role's tools",
          "add_fabric_to_list" not in as_viewer and "cost_fabric" in as_viewer and "add_fabric_to_list" in names(lt))
    _, _, back, v, q = allow(BEA)
    spare = tokens(back["code"], v, q).json()
    c.post("/api/users/change", json={"email": BEA, "active": False}, headers=H(GP))
    off_now = [mcp(lt, "tools/list", {}).status_code, mcp(spare["access_token"], "tools/list", {}).status_code]
    c.post("/api/users/change", json={"email": BEA, "active": True}, headers=H(GP))
    back_on = [mcp(lt, "tools/list", {}).status_code, mcp(spare["access_token"], "tools/list", {}).status_code,
               refresh(spare["refresh_token"]).json()]
    left = c.get("/api/connections", headers=H(BEA)).json()["connections"]
    gone_why = c.get("/api/admin/audit", params={"entity": "claude_connection"}, headers=H(GP)).text
    check("Claude sign-in: switching a person off withdraws every Claude connection of theirs for good: switched on again, the old "
          "tokens stay refused and none is listed (they allow Claude again); the change record says why",
          off_now == [401, 401] and back_on == [401, 401, {"error": "invalid_grant"}] and left == [] and "person switched off" in gone_why,
          str([off_now, back_on, left]))
    _, _, back, v, q = allow(BEA, client_id=CODE, redirect_uri="http://127.0.0.1:53111/callback")
    loop_tokens = tokens(back["code"], v, q).json()
    lt = loop_tokens["access_token"]
    os.environ.pop("RIGHTPRICE_ADMINS")
    perms_off = mcp(lt, "tools/list", {}).status_code
    os.environ["RIGHTPRICE_ADMINS"] = GP
    check("Claude sign-in: with Users and roles switched off, Claude's sign-in tokens stop working (the fixed key goes on)",
          perms_off == 401 and c.post("/mcp", headers=fixed, json={"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}).status_code == 200)

    # ---- the one switch, with live tokens
    os.environ.pop("RIGHTPRICE_MCP_TOKEN")
    switched = [mcp(lt, "tools/list", {}).status_code, refresh(loop_tokens["refresh_token"], CODE).status_code, c.get(excluded[2]).status_code]
    os.environ["RIGHTPRICE_MCP_TOKEN"] = TOKEN
    resumed = mcp(lt, "tools/list", {}).status_code
    check("Claude sign-in: removing RIGHTPRICE_MCP_TOKEN pauses all of Claude's access at once (/mcp, the tokens and the metadata answer "
          "404); putting it back resumes the connections still in force",
          switched == [404, 404, 404] and resumed == 200, str([switched, resumed]))
    check("Claude sign-in: the client documents were fetched once each (kept a day), never by the token or revoke addresses",
          sorted(set(fetched)) == sorted(fetched) and set(fetched) <= set(DOCS) | {"https://evil.example/client"}, str(fetched))
