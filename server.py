"""RightPrice web server: the web requests layer.

Run: python -m uvicorn server:app --port 8000

Three layers since stage 1 of the rebuild (27 Nov 2026):
- the costing engine: engine.py and masters.py (every number, from the rate master's rates);
- the business rules: rules/ (briefs, the fabric list, the pack, Right cost, the tracker, supplier pages, alerts, drafts,
  the dashboard, rate edits), which read and write only through the data layer, store.py (the PostgreSQL database the
  app setting DATABASE_URL names: without it every page says that RightPrice needs one, see NeedsDatabase);
- the web requests: this file. It reads the request, calls one rule, and turns the answer into the response: a refusal
  into its status and words, a download into a file, an unreachable database into 503. It decides nothing itself.

The front end is one shell (web/rightcost.html, its pages in web/pages/) since stage 4 (27 Nov 2026); the earlier
front end and the Streamlit screens (/classic) are retired.
"""
import asyncio
import datetime as dt
import hashlib
import json
import os
import re
import sys
import threading
import time
from contextlib import asynccontextmanager
from urllib.parse import parse_qs

import anyio.to_thread
from fastapi import Body, FastAPI, File, Query, Request, UploadFile
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles

import store
from rules import (alerts, common, costing, costsheets, dashboard, drafts, fabric_list, pack as pack_rules, rates, rightcost,
                   supplier as supplier_rules, tracker)
from rules import dated as dated_rules      # stage 5
from rules import forecast as forecast_rules, yarn_data      # stage 6
from rules import access
from rules import connector                 # Claude's own sign-in to RightPrice (BE-Connect)
from rules import items as item_rules       # each fabric's status and remarks, kept on the server
from rules import app_settings              # the trust flag's thresholds (GP, 30 Nov 2026)
from rules import yarn_prices               # Yarn prices by month (GP, 14 Dec 2026): sets masters.AUTO_YARN (R4)

HERE = os.path.dirname(os.path.abspath(__file__))


WEB = os.path.join(HERE, "web")


@asynccontextmanager
async def lifespan(_app):
    # more worker threads than the default 40, so that requests waiting on a slow database cannot hold up the pages and files
    import anyio.to_thread
    anyio.to_thread.current_default_thread_limiter().total_tokens = 120
    await asyncio.to_thread(store.get)      # connect, add any new tables, copy the data files in on a fresh install's first start
    if not store.missing():
        from rules import mill_rekey as _rekey          # part P1: mill keys stored with SAP's vendor number re-keyed, once (never raises)
        await asyncio.to_thread(_rekey.run_once)
        from rules import mill_cards as _cards          # the mill cards onto GP's cost table (14 Dec 2026), once (never raises)
        await asyncio.to_thread(_cards.run_once)
        from rules import purchases as _purchases       # stage 2: purchase files left half-read by a restart are read again
        threading.Thread(target=_purchases.resume_at_start, daemon=True).start()
        from rules import fab_library as _library        # the Fab library: a list left half-read by a restart is read again
        threading.Thread(target=_library.resume_at_start, daemon=True).start()
        from rules import brain as _brain               # the brain (part F1): every purchase costed, carried on where a restart left it
        _brain.watch()
        threading.Thread(target=calculator_routes.at_start, daemon=True).start()      # part F2: the fabric list's rows given their uploads
        from rules import notify as _notify             # BE-Notifications: the timer of the 7 AM yarn prices (every 5 minutes)
        _notify.start_timer()
        from rules import quote_job as _quote_job      # IA v3 part H: quote batches left half-costed by a restart go on; held ones expire
        threading.Thread(target=_quote_job.resume_at_start, daemon=True).start()
        # Yarn prices by month (GP, 14 Dec 2026): the current month filled once from today's yarn master, while no month has prices
        threading.Thread(target=yarn_prices.first_fill_at_start, daemon=True).start()
        from rules import yarn_web as _yarn_web        # stage 4 (GP, 17 Dec 2026): the yarn web sites that are on, read once a week into review
        _yarn_web.start_timer()
    try:
        if _mcp_app is not None:
            async with mcp_server.mcp.session_manager.run():       # the MCP endpoint's own machinery, for as long as the app runs
                yield
        else:
            yield
    finally:
        if "rules.quote_job" in sys.modules:           # IA v3 part H: the quote job's timer cancelled
            sys.modules["rules.quote_job"].stop()


app = FastAPI(title="RightPrice", lifespan=lifespan, docs_url=None, redoc_url=None)


# ------------------------------------------------------------------ MCP: an AI assistant's way in, behind a secret token
try:
    import mcp_server
    from mcp.server.transport_security import TransportSecuritySettings
    # one JSON answer per request and no sessions kept: nothing to lose on a restart. The token is the protection,
    # so the host check meant for servers on a developer's own machine is off.
    # requests up to mcp_server.MAX_REQUEST_BYTES (a file of MAX_FILE_MB as base64), not the package's 4 MiB: the package
    # still refuses anything larger with 413, also a body sent without a Content-Length (McpGate words that refusal)
    _mcp_app = mcp_server.mcp.streamable_http_app(streamable_http_path="/mcp", json_response=True, stateless_http=True,
                                                  max_request_body_size=mcp_server.MAX_REQUEST_BYTES,
                                                  transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False))
except Exception as _e:        # the package missing or changed must never take the site down: MCP is simply off
    mcp_server, _mcp_app = None, None
    print(f"RightPrice: MCP is off ({type(_e).__name__}: {_e})", file=sys.stderr)


class McpGate:
    """Everything under /mcp. Switched off (404) unless the app setting RIGHTPRICE_MCP_TOKEN is set; with it, every
    request must carry "Authorization: Bearer <token>" (401 otherwise, saying where Claude signs in): the fixed token
    (the AI assistant, the Admin role's permissions), or an access token from Claude's own sign-in (rules/connector.py),
    which acts as the person who allowed it, with their role. /mcp/health tells a caller holding the token
    that the site is up and which code it runs. Nothing else on the site is touched by this."""

    def __init__(self, inner):
        self.inner = inner

    async def __call__(self, scope, receive, send):
        path = scope.get("path", "")
        if scope["type"] != "http" or not (path == "/mcp" or path.startswith("/mcp/")):
            return await self.inner(scope, receive, send)

        async def answer(status, body, extra=()):
            data = json.dumps(body).encode()
            await send({"type": "http.response.start", "status": status,
                        "headers": [(b"content-type", b"application/json"), (b"cache-control", b"no-store"), (b"content-length", str(len(data)).encode()), *extra]})
            await send({"type": "http.response.body", "body": data})

        if mcp_server is None or mcp_server.token() is None:
            return await answer(404, {"detail": "The MCP endpoint is switched off on this server."})
        auth = dict(scope.get("headers") or []).get(b"authorization", b"").decode("latin1")
        caller = None           # the fixed token: the AI assistant (access.TOKEN_CALLER)
        if not mcp_server.allowed(auth):
            # or Claude's own sign-in (BE-Connect): an access token that acts as the person who allowed it, read afresh
            base = connector.base_url(str(Request(scope).base_url))
            got = auth[7:].strip() if auth[:7].lower() == "bearer " else ""
            caller = await asyncio.to_thread(connector.caller_for, got, base) if got else None
            if caller is None:
                return await answer(401, {"detail": "A token is needed: send the header Authorization: Bearer <token>."},
                                    [(b"www-authenticate", connector.challenge_header(base, presented=bool(got)).encode())])
        if path != "/mcp/health" and scope.get("method") != "POST":
            # one JSON answer per POST and no sessions: there is no stream to open and nothing to delete
            return await answer(405, {"detail": "The MCP endpoint takes POST requests only."}, [(b"allow", b"POST")])
        if path == "/mcp/health":
            def rates_version():        # in a worker thread: a slow database must not hold up the web server's own loop
                try:
                    return store.get().version("rates"), None
                except store.StoreUnavailable as e:
                    return None, str(e)
            version, unavailable = await asyncio.to_thread(rates_version)
            return await answer(200, {"ok": True, "app": "RightPrice", "code": _code_version(), "store": store.get().kind,
                                      "rate_master_version": version, "store_unavailable": unavailable,
                                      "tools": len(await mcp_server._every_tool())})     # every tool the server has, whoever asks
        limit = mcp_server.MAX_REQUEST_BYTES
        too_big = {"detail": f"The request is larger than the MCP endpoint takes ({limit / 1048576:.1f} MB: a file of up to "
                             f"{mcp_server.MAX_FILE_MB} MB as base64). Nothing was done."}
        declared = dict(scope.get("headers") or []).get(b"content-length", b"")
        if declared.strip().isdigit() and int(declared) > limit:        # refused before its body is read
            return await answer(413, too_big)
        state = {"replaced": False}

        async def send_worded(message):         # the package's own 413 (a body without a Content-Length), in these words
            if message["type"] == "http.response.start" and message.get("status") == 413:
                state["replaced"] = True
                return await answer(413, too_big)
            if state["replaced"]:
                return
            await send(message)
        mark = access.assistant_as(caller or access.TOKEN_CALLER)      # the tools act for this caller in this request
        try:
            return await _mcp_app(dict(scope, path="/mcp", raw_path=b"/mcp"), receive, send_worded)
        finally:
            access.assistant_reset(mark)


def _code_version():
    """Which code is running: the newest change time among the app's own files (a deploy has no git folder)."""
    try:
        newest = max(os.path.getmtime(os.path.join(HERE, f)) for f in ("server.py", "engine.py", "masters.py", "mcp_server.py", "draft.py"))
        return dt.datetime.fromtimestamp(newest, dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    except OSError:
        return "unknown"


app.add_middleware(McpGate)


# ------------------------------------------------------------------ stage 3: who may use what, checked here for every request
def _route_for(scope):
    """The route that will answer this request, found the way the router finds it (the first full match, in order)."""
    from starlette.routing import Match
    partial = None
    for route in app.router.routes:
        match, _ = route.matches(scope)
        if match == Match.FULL:
            return route
        if match == Match.PARTIAL and partial is None:
            partial = route
    return partial


def _route_key(route, method):
    """How rules/access.py ROUTES names a route: "GET /api/costs", "WS /path" (a web socket), "MOUNT /"."""
    from starlette.routing import Mount, WebSocketRoute
    if isinstance(route, Mount):
        return f"MOUNT {route.path or '/'}"
    if isinstance(route, WebSocketRoute):
        return f"WS {route.path}"
    return f"{'GET' if method == 'HEAD' else method} {route.path}"


def route_keys():
    """Every address the app answers, as ROUTES names them, with the permission each needs (None: none assigned)."""
    from starlette.routing import Mount, WebSocketRoute
    out = {}
    for route in app.router.routes:
        methods = [None] if isinstance(route, (Mount, WebSocketRoute)) else sorted((getattr(route, "methods", None) or {"GET"}) - {"HEAD"})
        for m in methods:
            key = _route_key(route, m)
            out[key] = access.permission_for(key, getattr(route, "path", ""))
    return out


def _refusal_page(status, words, title=None):
    """What a browser is shown when RightPrice will not open for this person: plain words, in RightPrice's colours."""
    import html
    title = title or {400: "RightPrice cannot tell who is asking", 401: "Sign in first", 503: "RightPrice cannot let you in just now"}.get(
        status, "Not open to your role" if words.startswith("Your role") else "Your access is switched off"
        if "switched off" in words else "You have not been given access yet")
    # signing out helps only when the refusal is about who the person is (with sign-in off, /.auth/logout leads nowhere)
    link = ('<a href="/.auth/login/aad?post_login_redirect_uri=/">Sign in</a>' if status == 401
            else '<a href="/.auth/logout">Sign out, to sign in with another account</a>' if status == 403 else "")
    return (f'<!doctype html><html lang="en-IN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>RightPrice</title><style>body{{margin:0;font:15px/1.5 Poppins,"Segoe UI",system-ui,sans-serif;background:#F6F4EE;color:#1D2521}}'
            f'main{{max-width:34rem;margin:12vh auto;padding:0 16px}}h1{{font-size:22px;color:#1B4D3E;margin:0 0 12px}}'
            f'a{{color:#1B4D3E}}.mark{{display:inline-block;width:36px;height:36px;border-radius:10px;background:#1B4D3E;margin-bottom:16px}}'
            f'@media (prefers-color-scheme: dark){{body{{background:#0F1513;color:#E8EDE9}}h1,a{{color:#F2B23E}}}}</style></head>'
            f'<body><main><div class="mark" aria-hidden="true"></div><h1>{html.escape(title)}</h1><p>{html.escape(words)}</p>'
            f'{f"<p>{link}</p>" if link else ""}</main></body></html>')


class AccessGate:
    """Every request, before it reaches its route: off unless the app setting RIGHTPRICE_ADMINS is set (then the app is
    as it was). With it on, the address's permission (rules/access.py ROUTES) is checked against the signed-in person;
    an address with none assigned is refused. /mcp is the AI assistant's way in, checked by McpGate and its token.
    A request carrying a sign-in header twice is refused (400), so this check and the routes always read the same person.
    The shell page (GET /) is decided without the database: it carries no data, and its data is guarded here."""

    def __init__(self, inner):
        self.inner = inner

    async def __call__(self, scope, receive, send):
        if scope["type"] not in ("http", "websocket") or not access.enforced():
            return await self.inner(scope, receive, send)
        path = scope.get("path", "")
        if path == "/mcp" or path.startswith("/mcp/"):
            return await self.inner(scope, receive, send)
        if access.duplicated(scope.get("headers") or []):
            refused = 400, "This request carries the sign-in twice, so RightPrice cannot tell who is asking. It is refused."
        else:
            route = _route_for(scope)
            key = _route_key(route, scope.get("method", "")) if route is not None else f"{scope.get('method', 'WS')} {path}"
            need = access.permission_for(key, getattr(route, "path", path))
            if need == access.PUBLIC:
                return await self.inner(scope, receive, send)
            headers = {}
            for k, v in scope.get("headers") or []:
                headers.setdefault(k.decode("latin1").lower(), v.decode("latin1"))
            # it may read the database: in a worker thread (the app's own pool of 120), never on the server's own loop
            refused = await anyio.to_thread.run_sync(access.check, headers, need)
        if refused is None:
            return await self.inner(scope, receive, send)
        status, words = refused
        if scope["type"] == "websocket":
            return await send({"type": "websocket.close", "code": 1008})
        if path.startswith("/api/") or path == "/openapi.json":
            body, kind = json.dumps({"detail": words}).encode(), b"application/json"
        else:
            body, kind = _refusal_page(status, words).encode("utf8"), b"text/html; charset=utf-8"
        await send({"type": "http.response.start", "status": status,
                    "headers": [(b"content-type", kind), (b"cache-control", b"no-store"), (b"content-length", str(len(body)).encode())]})
        await send({"type": "http.response.body", "body": body})


app.add_middleware(AccessGate)      # outside McpGate: it sees every request first, and lets /mcp through to it


class TimingLog:
    """For the checks only: with the setting RIGHTPRICE_CHECK_TIMINGS (a file's path), each request is written to that
    file as one JSON line when it ends: its path, when it started (epoch seconds), how long it took, its status, and
    whether Right cost's background pass (purchases) and its verdict worker (rightcost) were running when it started and
    when it ended. check_browser.py prints the slow ones around a timing check that fails, so a failure explains itself
    (a CI run of 28 Nov 2026: Right cost took 13.8 s once on a 2-CPU runner, and nothing said why). Off when not set."""

    def __init__(self, inner):
        self.inner, self.path = inner, os.environ.get("RIGHTPRICE_CHECK_TIMINGS", "").strip()
        self.lock = threading.Lock()

    @staticmethod
    def _busy():
        try:
            from rules import brain
            return {"brain": brain._job.get("run") is not None}         # the brain's job (part F1) running
        except Exception:
            return {}

    async def __call__(self, scope, receive, send):
        if not self.path or scope["type"] != "http":
            return await self.inner(scope, receive, send)
        start, t0, at_start, status = time.time(), time.monotonic(), self._busy(), {}

        async def note(message):
            if message["type"] == "http.response.start":
                status["code"] = message.get("status")
            await send(message)
        try:
            await self.inner(scope, receive, note)
        finally:
            line = json.dumps({"path": scope.get("path"), "method": scope.get("method"), "start": round(start, 3),
                               "seconds": round(time.monotonic() - t0, 3), "status": status.get("code"), "at_start": at_start, "at_end": self._busy(),
                               "threads": threading.active_count()})
            with self.lock:
                with open(self.path, "a") as f:
                    f.write(line + "\n")


app.add_middleware(TimingLog)       # the whole time a request takes (the checks only)


class ApiInTheAddressBar:
    """A person never lands on raw JSON: a browser opening an /api/ address as a page (typed, a bookmark, a tab Safari
    kept, or Azure's sign-in sending them back to it afterwards: the owner's iPhone on 30 Nov 2026, from the deploy steps'
    /api/store) is sent to the app, "/", with 303. Only a good JSON answer is replaced: a download (Excel, a template:
    the links and buttons that open /api/... addresses) and an error keep their answer. The app's own requests (fetch:
    Sec-Fetch-Mode cors or same-origin) and tools (curl, the checks: no Sec-Fetch-Mode, no text/html in Accept) are
    untouched; ?raw=1 shows the answer anyway (docs/AZURE_DEPLOY.md)."""

    def __init__(self, inner):
        self.inner = inner

    @staticmethod
    def page_load(scope):
        if scope["type"] != "http" or scope.get("method") != "GET" or not scope.get("path", "").startswith(("/api/", "/mcp")):
            return False
        if b"raw=1" in scope.get("query_string", b"").split(b"&"):
            return False
        hd = {k.lower(): v for k, v in scope.get("headers", [])}
        mode, accept = hd.get(b"sec-fetch-mode"), hd.get(b"accept", b"")
        if mode is not None:
            return mode == b"navigate" and hd.get(b"sec-fetch-dest", b"document") in (b"document", b"iframe")
        return b"text/html" in accept and b"x-requested-with" not in hd

    async def __call__(self, scope, receive, send):
        if not self.page_load(scope):
            return await self.inner(scope, receive, send)
        swallow = {}

        async def answer(message):
            if message["type"] == "http.response.start":
                kind = dict((k.lower(), v) for k, v in message.get("headers", [])).get(b"content-type", b"")
                if message.get("status") == 200 and kind.startswith(b"application/json"):
                    swallow["yes"] = True
                    await send({"type": "http.response.start", "status": 303,
                                "headers": [(b"location", b"/"), (b"cache-control", b"no-store"), (b"content-length", b"0")]})
                    return await send({"type": "http.response.body", "body": b""})
            elif message["type"] == "http.response.body" and swallow:
                return
            await send(message)
        await self.inner(scope, receive, answer)


app.add_middleware(ApiInTheAddressBar)


class NeedsDatabase:
    """With no PostgreSQL named (no DATABASE_URL, or an old sqlite:/// one), RightPrice has nowhere to keep anything
    (PostgreSQL is its only store since 1 Dec 2026): every page answers 503 with one plain page, "RightPrice needs a
    PostgreSQL database: set DATABASE_URL (see README)", and every /api and /mcp address the same words as JSON, except
    /mcp/health, left to McpGate so that it still answers (with store_unavailable saying the same). The outermost layer:
    nothing else is asked, not even who is signed in, and no rule runs."""

    def __init__(self, inner):
        self.inner = inner

    async def __call__(self, scope, receive, send):
        path = scope.get("path", "")
        if scope["type"] != "http" or not store.missing() or path == "/mcp/health":
            return await self.inner(scope, receive, send)
        if path.startswith(("/api/", "/mcp")) or path == "/openapi.json":
            body, kind = json.dumps({"detail": store.NEEDS_POSTGRES}).encode(), b"application/json"
        else:
            body = _refusal_page(503, store.NEEDS_POSTGRES, title="RightPrice needs a PostgreSQL database").encode("utf8")
            kind = b"text/html; charset=utf-8"
        await send({"type": "http.response.start", "status": 503,
                    "headers": [(b"content-type", kind), (b"cache-control", b"no-store"), (b"content-length", str(len(body)).encode())]})
        await send({"type": "http.response.body", "body": body})


app.add_middleware(NeedsDatabase)   # the outermost: with no PostgreSQL named, nothing else runs


def _read_build_id(path=os.path.join(HERE, "BUILD")):
    """The build this code came from: the file BUILD the deploy writes (GitHub's commit id), or None (no file: a laptop, the
    checks). Only letters, digits, dot, dash and underscore, at most 64, so it is safe in a header."""
    try:
        with open(path, encoding="utf8") as f:
            got = f.read().strip()
    except OSError:
        return None
    return got if re.fullmatch(r"[A-Za-z0-9._-]{1,64}", got) else None


BUILD_ID = _read_build_id()          # read once, at start


class BuildHeader:
    """Every answer says which build is running (X-RightPrice-Build), so the deploy's check after a deploy (the token-free 401
    of /mcp/health included) can tell the new instance from the old one. No BUILD file: no header."""

    def __init__(self, inner):
        self.inner = inner

    async def __call__(self, scope, receive, send):
        build = BUILD_ID
        if scope["type"] != "http" or not build:
            return await self.inner(scope, receive, send)

        async def send_marked(message):
            if message["type"] == "http.response.start":
                message = dict(message, headers=[*message.get("headers", []), (b"x-rightprice-build", build.encode())])
            await send(message)
        return await self.inner(scope, receive, send_marked)


app.add_middleware(BuildHeader)     # outside even NeedsDatabase: every answer of this process carries it

# part F0 (foundation/): request ids and the JSON log, the error log, security headers, rate and size limits (outside the
# layers above), and its addresses (the change record, the error log, feature switches, /api/health/deep)
import foundation  # noqa: E402
foundation.install(app)


# track 5 (10 Dec 2026): answers of 1 KB or more go compressed (gzip) to a browser that takes it: the page, its scripts and
# stylesheets, the JSON and CSV answers. Starlette's own GZipMiddleware, which leaves alone what is compressed already
# (fonts, pictures, zip files) and a stream of events; the Excel files (a zip inside) are left alone too, and /mcp (the
# AI assistant's own streamed answers, behind its token) is never touched.
from starlette.middleware.gzip import GZipMiddleware  # noqa: E402
try:
    from starlette.middleware.gzip import DEFAULT_EXCLUDED_CONTENT_TYPES as _NOT_GZIPPED  # noqa: E402
except ImportError:          # an older Starlette: it has no such setting
    _NOT_GZIPPED = None


class Compressed:
    def __init__(self, inner):
        self.inner = inner
        more = {} if _NOT_GZIPPED is None else {"exclude_content_types": (*_NOT_GZIPPED, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                                                                        "application/vnd.ms-excel", "application/pdf")}
        self.gzip = GZipMiddleware(inner, minimum_size=1024, compresslevel=6, **more)

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope.get("path", "").startswith("/mcp"):
            return await self.inner(scope, receive, send)
        return await self.gzip(scope, receive, send)


app.add_middleware(Compressed)


# the addresses App Service's sign-in lets through without the Microsoft screen (docs/AZURE_DEPLOY.md, excludedPaths;
# it matches an address that only begins with one): there no sign-in header comes from Azure, so any that arrives was
# sent by the caller, and it is dropped before anything reads it. Every other address is left exactly as it was.
SIGN_IN_SKIPPED = ("/mcp", "/.well-known/oauth-", "/oauth/token", "/oauth/revoke")


class ViewerContext:
    """Part H (12 Dec 2026): each screen request's sign-in headers, held for rightcost.viewer_now() while the request runs,
    so every address that shows quote lines sends the person's own (one rule, in BE-RightCost: costs_for)."""

    def __init__(self, inner):
        self.inner = inner

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.inner(scope, receive, send)
        headers = {}
        for k, v in scope.get("headers") or []:
            headers.setdefault(k.decode("latin1").lower(), v.decode("latin1"))
        mark = rightcost.set_request(headers)
        try:
            return await self.inner(scope, receive, send)
        finally:
            rightcost.reset_request(mark)


class YarnsAddedByCostings:
    """R4 (GP, 14 Dec 2026): the yarns a request's costings named that were not on the list (rules/yarn_prices.py) are added in
    one rate version before its answer goes out."""

    def __init__(self, inner):
        self.inner = inner

    async def __call__(self, scope, receive, send):
        # only an API answer waits for the flush: a page's own files (scripts, styles) never wait on a database write, so a
        # page never stops loading half-way because a costing elsewhere named a new yarn (browser 4/6 on PR 105)
        if scope["type"] != "http" or not scope.get("path", "").startswith(("/api/", "/mcp")):
            return await self.inner(scope, receive, send)

        async def first(message):
            if message["type"] == "http.response.start" and yarn_prices.pending():
                await asyncio.to_thread(yarn_prices.flush_quietly)
            await send(message)
        return await self.inner(scope, receive, first)


app.add_middleware(YarnsAddedByCostings)     # inside ViewerContext (added after it): the person is known while the costing runs
app.add_middleware(ViewerContext)       # inside NoSignInHeadersWhereSkipped (added after it): the headers it leaves


class NoSignInHeadersWhereSkipped:
    def __init__(self, inner):
        self.inner = inner

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope.get("path", "").startswith(SIGN_IN_SKIPPED):
            scope = dict(scope, headers=[(k, v) for k, v in scope.get("headers") or [] if not k.lower().startswith(b"x-ms-client-principal")])
        return await self.inner(scope, receive, send)


app.add_middleware(NoSignInHeadersWhereSkipped)     # the outermost of all: added last
import foundation.parts; foundation.parts.include(app, "rules.home_money")  # noqa: E402,E702  part Home money: Home's money tiles and Negotiate first
import foundation.parts; foundation.parts.include(app, "rules.negotiate_routes")  # noqa: E402,E702  part F2.5: walk-away, meeting sheet, quote history, club orders
import foundation.parts; foundation.parts.include(app, "rules.fabric_detail")  # noqa: E402,E702  part P2: cost lines, quotes side by side, cost groups
import foundation.parts; foundation.parts.include(app, "rules.rate_versions")  # noqa: E402,E702  part P2: the rates' versions, go back to one
import foundation.parts; foundation.parts.include(app, "rules.table_tool")  # noqa: E402,E702  part F3: the big lists' downloads as shown
import foundation.parts; foundation.parts.include(app, "rules.mill_card_routes")  # noqa: E402,E702  IA v3 part F: a rate card per mill, Standard's default freight
import foundation.parts; foundation.parts.include(app, "rules.connector_routes")  # noqa: E402,E702  BE-Connect: Claude's own sign-in, the Claude connections page
import foundation.parts; foundation.parts.include(app, "rules.notify_routes")  # noqa: E402,E702  BE-Notifications: yarn prices at 7 AM (Web Push)
import foundation.parts; foundation.parts.include(app, "rules.uploads_routes")  # noqa: E402,E702  BE-Uploads: the Uploads page, Bulk upload's background check
import foundation.parts; foundation.parts.include(app, "rules.delete_forever")  # noqa: E402,E702  Admin may delete anything forever (GP, 15-16 Dec 2026)
import foundation.parts; foundation.parts.include(app, "rules.yarn_sheet_routes")  # noqa: E402,E702  stage 4 (GP, 17 Dec 2026): yarn mill sheets, From the web, Suggestions, Web sites
import foundation.parts; foundation.parts.include(app, "rules.check_inputs")  # noqa: E402,E702  Check the inputs of a Right cost line (GP, 16 Dec 2026, Stage 2)
import foundation.parts; foundation.parts.include(app, "rules.line_share")  # noqa: E402,E702  Admin shares Right cost lines to look at (GP, 17 Dec 2026)
import foundation.parts; foundation.parts.include(app, "rules.messages_routes")  # noqa: E402,E702  BE-Messages: messages between people (GP, 18 Dec 2026)


@app.exception_handler(store.StoreUnavailable)
async def _store_unavailable(_request, e):
    from fastapi.responses import JSONResponse
    return JSONResponse({"detail": str(e)}, status_code=503)


@app.get("/api/store")
def store_status():
    """The database the app keeps its data in and what it holds; never a password."""
    return store.get().describe()


@app.get("/rightcost")
def rightcost_page():
    """The earlier address of Right cost: it is now a page of the shell."""
    from fastapi.responses import RedirectResponse
    # no '#' in the address given: the browser keeps the one asked for (/rightcost#group/Fab-0001), and the shell opens
    # Right cost when there is none
    return RedirectResponse("/?from=rightcost", status_code=307)


@app.get("/classic")
@app.get("/classic/{path:path}")
def classic_retired(path: str = ""):
    """The earlier Streamlit screens are retired (stage 4, 27 Nov 2026): a bookmark of them leads to the app."""
    from fastapi.responses import RedirectResponse
    return RedirectResponse("/", status_code=307)


def _who(request):
    """The signed-in person, as the permission check reads them (rules/access.py identity: the sign-in's name, lower case,
    without live.com#, or its claims when the name is absent); nothing off Azure."""
    return access.identity(request.headers)["email"][:120] if request is not None else ""


# ------------------------------------------------------------------ quote alerts
"""A mill sheet is uploaded: every row that needs a look before the price is accepted is flagged at once.
Four kinds: priced above its usual range, the mill's own sums are off, the row repeats an order already on the
list, or the quote is far below should-cost. An alert stays until someone marks it seen, the row is removed, or
its negotiation is agreed in the tracker (recording the mill's quote alone does not clear it). No e-mail or push: they show on the Dashboard, on the Right cost rail
item and on the Bulk upload screen."""


@app.exception_handler(common.Refused)
async def _refused(_request, e):
    """A refusal from the rules: its status and its words, as {"detail": ...}."""
    return JSONResponse({"detail": e.detail}, status_code=e.status_code)


def _file(d):
    """A download from the rules, as the browser receives it (part F3: one written to a file is sent from the file)."""
    from rules import table_tool
    return table_tool.respond(d)


def _plain(o):
    """Numbers from the rate master arrive as numpy types: plain ones for JSON."""
    return o.item() if hasattr(o, "item") else str(o)


# ------------------------------------------------------------------ one fabric
# ------------------------------------------------------------------ Create cost checks (UI package D): weave merges and limits
from rules import choices  # noqa: E402


@app.get("/api/cost-checks")
def cost_checks():
    return choices.view()


@app.post("/api/cost-checks/weave")
def cost_checks_weave(payload: dict = Body(...), request: Request = None):
    return choices.decide_weave(payload, who=_who(request))


@app.post("/api/cost-checks/limits")
def cost_checks_limits(payload: dict = Body(...), request: Request = None):
    return choices.set_limit(payload, who=_who(request))


@app.post("/api/cost-checks/undo")
def cost_checks_undo(payload: dict = Body(...), request: Request = None):
    return choices.undo(payload, who=_who(request))


@app.get("/api/meta")
def meta():
    return costing.meta()


@app.post("/api/cost")
def cost(sel: dict = Body(...)):
    return costing.cost(sel)


@app.post("/api/cost-sheet")
def cost_sheet(sel: dict = Body(...)):
    return _file(costing.cost_sheet(sel))


# ------------------------------------------------------------------ the fabric list
@app.post("/api/save")
@app.post("/api/list/add")
def list_add(sel: dict = Body(...), request: Request = None):
    return fabric_list.list_add(sel, who=_who(request))


@app.post("/api/list/upload")
async def list_upload(request: Request, file: UploadFile = File(...)):
    data = await file.read()
    return await asyncio.to_thread(fabric_list.list_upload, file.filename, data, _who(request))


@app.post("/api/list")
def list_view(options: dict = Body(default={})):
    return fabric_list.list_view(options, rightcost.viewer_now())     # part H: the person's own lines


@app.post("/api/list/remove")
def list_remove(payload: dict = Body(...), request: Request = None):
    return fabric_list.list_remove(payload, who=_who(request))


@app.post("/api/list/download")
def list_download(options: dict = Body(default={})):
    return _file(fabric_list.list_download(options))


@app.delete("/api/saved/{saved_id}")
def delete_saved(saved_id: str, request: Request = None):
    return fabric_list.delete_saved(saved_id, who=_who(request))


# ------------------------------------------------------------------ negotiation pack and Right cost
@app.post("/api/pack")
def pack(options: dict = Body(default={})):
    return pack_rules.pack(options)


_costs_body = [(None, None)]           # (the last answer, its JSON), replaced whole


@app.get("/api/costs")
def costs(source: str = "", key: str = ""):
    # Right cost's own page reads the fabric list; source="*": every row (the purchases too: rules/brain.py costs them);
    # key: one row (a purchase's page). The answer is kept while nothing it rests on changes (rightcost.costs): its JSON is
    # kept with it, so a page asking every few seconds while the costings are worked out does not turn it into JSON each
    # time (on a slow machine that took the background work's time: the CI run of 4e1f6f0)
    full = rightcost.costs()
    viewer = rightcost.viewer_now()     # part H: the person's own quote lines (the JSON kept per viewer)
    if key:
        return rightcost.costs_view(key=key, viewer=viewer)
    kept, body = _costs_body[0]
    # the answer it was made from is held (not its id: a new answer could take a freed one's id and serve the old JSON)
    if kept is None or kept[0] is not full or kept[1] != source or kept[2] != viewer:
        body = JSONResponse(jsonable_encoder(rightcost.costs_view(source or None, viewer=viewer))).body
        _costs_body[0] = ((full, source, viewer), body)
    return Response(body, media_type="application/json")


@app.get("/api/costs/status")
def costs_status():
    # track 5 (10 Dec 2026): whether the costings are being brought up to date, without the rows. The pages other than
    # Right cost's own ask this while the work runs (web/rightcost.js), instead of the whole list. Read-only: what
    # /api/costs says as its ready and updating, from the same rule (rules/brain.py busy)
    from rules import brain
    busy = brain.busy()
    return {"ready": not busy, "updating": busy}


@app.post("/api/costs/recalculate")
def costs_recalculate():
    # Right cost's refresh button (GP, 17 Dec 2026): the costings looked at now (rules/rightcost.py recalculate)
    return rightcost.recalculate()


@app.post("/api/costs/download")
def costs_download(payload: dict = Body(default={})):
    return _file(rightcost.costs_download(payload))


# ------------------------------------------------------------------ mill cost sheets
@app.get("/api/costsheet/template")
def costsheet_template():
    return _file(costsheets.costsheet_template())


@app.get("/api/costsheet")
def costsheet_view():
    return Response(json.dumps(costsheets.costsheet_view(), default=_plain), media_type="application/json")


@app.post("/api/costsheet/upload")
async def costsheet_upload(request: Request, file: UploadFile = File(...)):
    data = await file.read()
    return await asyncio.to_thread(costsheets.costsheet_upload, file.filename, data, _who(request))


@app.post("/api/costsheet/remove")
def costsheet_remove(payload: dict = Body(...)):
    return costsheets.costsheet_remove(payload)


@app.post("/api/costsheet/apply")
def costsheet_apply(payload: dict = Body(...), request: Request = None):
    return costsheets.costsheet_apply(payload, who=_who(request))


# ------------------------------------------------------------------ negotiation tracker
@app.get("/api/negotiations")
def negotiations():
    return tracker.negotiations()


@app.post("/api/negotiations/event")
def negotiation_event(payload: dict = Body(...), request: Request = None):
    return tracker.negotiation_event(payload, who=_who(request))


@app.post("/api/negotiations/remove")
def negotiation_remove(payload: dict = Body(...), request: Request = None):
    return tracker.negotiation_remove(payload, who=_who(request))


@app.get("/api/negotiations/summary")
def negotiations_summary():
    return tracker.negotiations_summary()


# ------------------------------------------------------------------ each fabric's status and remarks (Right cost)
@app.get("/api/item-status")
def item_status():
    return item_rules.items()


@app.get("/api/item-status/log")
def item_status_log(key: str = Query("")):
    return item_rules.item_log(key)


@app.post("/api/item-status")
def item_status_change(payload: dict = Body(...), request: Request = None):
    return item_rules.change(payload, who=_who(request))


# ------------------------------------------------------------------ the app's own settings (Rates and settings > Calculation settings)
@app.get("/api/app-settings")
def app_settings_view():
    return app_settings.view()


@app.post("/api/app-settings")
def app_settings_change(payload: dict = Body(...), request: Request = None):
    return app_settings.change(payload, who=_who(request))


# ------------------------------------------------------------------ supplier page, quote alerts, drafts
@app.get("/api/suppliers")
def suppliers(request: Request):
    # part F3: with the table tool's q, sort, dir, offset, limit (and against) a page of the list; without, every mill as before
    from rules import table_tool
    return table_tool.suppliers_view(dict(request.query_params))


@app.get("/api/supplier")
def supplier(mill: str):
    return supplier_rules.supplier(mill)


@app.get("/api/alerts")
def alerts_view():
    return alerts.alerts()


@app.post("/api/alerts/seen")
def alerts_seen(payload: dict = Body(...), request: Request = None):
    return alerts.alerts_seen(payload, who=_who(request))


@app.post("/api/draft")
def draft_message(payload: dict = Body(...)):
    return drafts.draft_message(payload)


# ------------------------------------------------------------------ dashboard, tables
@app.get("/api/dashboard")
def dashboard_view():
    return dashboard.dashboard()


@app.get("/api/insights")
def insights():
    return dashboard.insights()


@app.get("/api/table/{sheet}")
def table(sheet: str):
    return dashboard.table(sheet)


@app.get("/api/cotton")
def cotton():
    return dashboard.cotton()


# ------------------------------------------------------------------ bulk costing, editing the rate master, yarn price intake
@app.get("/api/template")
def template():
    return _file(rates.template())


@app.post("/api/bulk")
async def bulk(request: Request, file: UploadFile = File(...)):
    data = await file.read()
    return await asyncio.to_thread(rates.bulk, file.filename, data, _who(request))     # the uploader, for the Uploads page's row


@app.post("/api/bulk-download")
def bulk_download(payload: dict = Body(...)):
    return _file(rates.bulk_download(payload))


@app.put("/api/table/{sheet}")
def save_table(sheet: str, payload: dict = Body(...), request: Request = None):
    return rates.save_table(sheet, payload, who=_who(request), require_base=True)      # a page sends the version it read


@app.put("/api/tables")
def save_tables(payload: dict = Body(...), request: Request = None):
    return rates.save_tables(payload, who=_who(request))      # D1 (11 Dec 2026): several tables in one rate version, all or none


@app.post("/api/cotton")
def add_cotton(payload: dict = Body(...), request: Request = None):
    return rates.add_cotton(payload, who=_who(request))


@app.post("/api/intake/file")
async def intake_file(file: UploadFile = File(...)):
    data = await file.read()
    return await asyncio.to_thread(rates.intake_file, file.filename, data)


@app.post("/api/intake/link")
def intake_link(payload: dict = Body(...)):
    return rates.intake_link(payload)


@app.post("/api/intake/api")
def intake_api(payload: dict = Body(...)):
    return rates.intake_api(payload)


@app.post("/api/intake/map")
def intake_map(payload: dict = Body(...)):
    return rates.intake_map(payload)


@app.post("/api/intake/add")
def intake_add(payload: dict = Body(...), request: Request = None):
    return rates.intake_add(payload, who=_who(request))


# ------------------------------------------------------------------ dated yarn rates (stage 5)
@app.get("/api/dated-rates")
def dated_rates():
    return dated_rules.page()


@app.post("/api/dated-rates")
def dated_rate_add(payload: dict = Body(...), request: Request = None):
    return dated_rules.add(payload, who=_who(request))


@app.post("/api/dated-rates/remove")
def dated_rate_remove(payload: dict = Body(...), request: Request = None):
    return dated_rules.remove(payload, who=_who(request))


@app.get("/api/dated-rates/market")
def dated_market_preview():
    return dated_rules.market_preview()


@app.post("/api/dated-rates/market")
def dated_market_load(request: Request = None):
    return dated_rules.market_load(who=_who(request))


@app.post("/api/intake/add-dated")
def intake_add_dated(payload: dict = Body(...), request: Request = None):
    return dated_rules.intake_add(payload, who=_who(request))


# ------------------------------------------------------------------ stage 6: the yarn forecast and the budget view (a database only)
@app.get("/api/forecast")
def forecast_page():
    return forecast_rules.page()


@app.get("/api/forecast/status")
def forecast_status():
    return forecast_rules.status()


@app.get("/api/forecast/series")
def forecast_series(key: str):
    return forecast_rules.series_detail(key)


@app.post("/api/forecast/train")
def forecast_train(request: Request = None):
    return forecast_rules.start("asked for", who=_who(request))


@app.get("/api/forecast/report")
def forecast_report():
    return forecast_rules.report()


@app.get("/api/forecast/report/download")
def forecast_report_download():
    return _file(forecast_rules.report_xlsx())


@app.get("/api/budget/choices")
def budget_choices():
    return forecast_rules.budget_choices()


@app.post("/api/budget")
def budget(payload: dict = Body(...)):
    return forecast_rules.budget(payload)


@app.get("/api/yarn-data")
def yarn_data_page():
    return yarn_data.page()


@app.get("/api/yarn-data/settings")
def yarn_data_settings():
    return yarn_data.settings_view()


@app.post("/api/yarn-data/settings")
def yarn_data_change(payload: dict = Body(...), request: Request = None):
    return yarn_data.change_settings(payload, who=_who(request))


@app.post("/api/yarn-data/fetch")
def yarn_data_fetch(payload: dict = Body(...), request: Request = None):
    return yarn_data.start_fetch(payload, who=_who(request))


@app.get("/api/yarn-data/fetch/{fetch_id}")
def yarn_data_review(fetch_id: int):
    return yarn_data.review(fetch_id)


@app.post("/api/yarn-data/keep")
def yarn_data_keep(payload: dict = Body(...), request: Request = None):
    return yarn_data.keep(payload, who=_who(request))


@app.post("/api/yarn-data/discard")
def yarn_data_discard(payload: dict = Body(...), request: Request = None):
    return yarn_data.discard(payload, who=_who(request))


@app.get("/api/yarn-data/prices")
def yarn_data_prices(scope: str = "mills"):
    return yarn_data.prices(scope)


@app.post("/api/yarn-data/prices")
def yarn_data_add_prices(payload: dict = Body(...), request: Request = None):
    return yarn_data.add_prices(payload, who=_who(request))


@app.post("/api/yarn-data/prices/remove")
def yarn_data_remove_price(payload: dict = Body(...), request: Request = None):
    return yarn_data.remove_price(payload, who=_who(request))


# ------------------------------------------------------------------ stage 3: users, roles and permissions (rules/access.py)
@app.get("/api/me")
def me(request: Request):
    return access.me(request.headers)


@app.get("/api/users")
def users_view(request: Request):
    return access.users_view(request.headers)


@app.post("/api/users/add")
def users_add(payload: dict = Body(...), request: Request = None):
    return access.add_person(payload, request.headers)


@app.post("/api/users/change")
def users_change(payload: dict = Body(...), request: Request = None):
    return access.change_person(payload, request.headers)


@app.post("/api/users/permissions")
def users_permissions(payload: dict = Body(...), request: Request = None):
    return access.set_permissions(payload, request.headers)


# ------------------------------------------------------------------ stage 2: purchase history, Fab groups (on a database only)
# Who may look and who may upload or merge: rules/access.py (ROUTES).
from rules import fab_groups, purchases  # noqa: E402


@app.get("/api/purchases/status")
def purchases_status():
    return purchases.status()


@app.get("/api/purchases/uploads")
def purchase_uploads():
    return purchases.uploads()


@app.post("/api/purchases/upload")
async def purchase_upload(request: Request, file: UploadFile = File(...)):
    data = await file.read(purchases.MAX_BYTES + 1)        # never more than the most that is read: a larger file is refused unread
    return await asyncio.to_thread(purchases.upload, file.filename, data, _who(request))


@app.get("/api/purchases/purge")
def purchase_purge_plan():
    # GP, 1 Dec 2026: the lines of series not kept (only bulk 331/M33 and sample 321/M70): the dry run, changes nothing
    return purchases.purge_plan()


PURGE_ROLES_OFF = ("Turn on user roles to use this; until then the owner asks Claude to run it (the assistant's tool "
                   "purge_other_series, after its dry run). Nothing was deleted.")


@app.post("/api/purchases/purge")
def purchase_purge(payload: dict = Body(None), request: Request = None):
    # deleted for good, after a backup kept in the database; only with the dry run's plan and {"confirm": "DELETE"} (else the
    # dry run). An admin's alone (do:purge_purchases), and refused while user roles are off: then anyone could (2 Dec 2026)
    if not access.enforced():
        raise common.Refused(403, PURGE_ROLES_OFF)
    return purchases.purge_other_series(payload, who=_who(request))


@app.get("/api/purchases/purge/backup/{backup_id}")
def purchase_purge_backup(backup_id: int):
    return _file(purchases.purge_backup_file(backup_id))


@app.get("/api/purchases/plm-missing")
def purchase_plm_missing():
    # GP, 1 Dec 2026: the purchase codes the Fab library lacks, or holds without their construction (Excel for GP)
    return _file(purchases.plm_missing_download())


@app.get("/api/purchases/samples")
def purchase_samples(group: str = "", mill: str = ""):
    # samples (321, M70) against bulk and should-cost over time, by Fab group and mill (GP, 1 Dec 2026): never in prices
    return purchases.samples_vs_bulk(group, mill)


@app.get("/api/purchases/costing")
def purchase_costing():
    # the brain (part F1): how far the background costing of every purchase is
    from rules import brain
    return brain.status()


@app.post("/api/purchases/read-again")
def purchase_read_again(payload: dict = Body(None), request: Request = None):
    return purchases.read_again(payload, who=_who(request))


@app.get("/api/purchases/uploads/{upload_id}")
def purchase_upload_detail(upload_id: int):
    return purchases.upload_detail(upload_id)


@app.post("/api/purchases/disagreements")
def purchase_settle(payload: dict = Body(...), request: Request = None):
    return purchases.settle(payload, who=_who(request))


@app.post("/api/purchases/price-check")
def purchase_price_check(payload: dict = Body(...), request: Request = None):
    return purchases.count_held_price(payload, who=_who(request))


@app.get("/api/purchases/skipped/{upload_id}")
def purchase_upload_skipped(upload_id: int):
    return _file(purchases.skipped_download(upload_id))


@app.get("/api/purchases/history")
def purchase_history(code: str, frm: str = Query(None, alias="from"), to: str = None):
    # from / to: the period "what we usually pay" rests on (the popup's time slider); none: the last 12 months
    return purchases.history(code, frm, to)


@app.get("/api/groups")
def groups_list(request: Request):
    # part F3: with the table tool's q, sort, dir, offset, limit (and recent) a page of the list; without, every group as before
    from rules import table_tool
    return table_tool.groups_view(dict(request.query_params))


@app.get("/api/groups/similar")
def groups_similar(request: Request):
    # Create cost's "Paid for similar cloth" (read only): the Fab groups of the construction being costed
    return fab_groups.similar(dict(request.query_params))


@app.get("/api/groups/{code}")
def group_page(code: str, frm: str = Query(None, alias="from"), to: str = None):
    # from / to: the period "what we usually pay" rests on (the page's time slider); none: the last 12 months
    return fab_groups.page(code, frm, to)


@app.post("/api/groups/merge")
def groups_merge(payload: dict = Body(...), request: Request = None):
    return fab_groups.merge(payload, who=_who(request))


@app.post("/api/groups/unmerge")
def groups_unmerge(payload: dict = Body(...), request: Request = None):
    return fab_groups.unmerge(payload, who=_who(request))



# ------------------------------------------------------------------ every purchase line (GP, 28 Nov 2026): the list, the order types
from rules import purchase_lines  # noqa: E402


@app.get("/api/purchases/lines")
def purchase_lines_page(request: Request):
    return purchase_lines.listing(dict(request.query_params))


@app.get("/api/purchases/lines/download")
def purchase_lines_download(request: Request):
    return _file(purchase_lines.download(dict(request.query_params)))


# Purchases › Order › Order group (Dec 11 J12, 12 Dec 2026): one row per purchase order, its lines added up, on the same filters
from rules import order_groups  # noqa: E402


@app.get("/api/purchases/orders")
def purchase_orders_page(request: Request):
    return order_groups.listing(dict(request.query_params))


@app.get("/api/purchases/orders/download")
def purchase_orders_download(request: Request):
    return _file(order_groups.download(dict(request.query_params)))


@app.get("/api/purchases/order-types")
def order_types_page():
    return purchases.order_types_page()


@app.post("/api/purchases/order-types")
def order_type_set(payload: dict = Body(...), request: Request = None):
    return purchases.set_order_type(payload, who=_who(request))


# ------------------------------------------------------------------ exchange rates by month (GP, 28 Nov 2026), on a database only
from rules import fx as fx_rules  # noqa: E402


@app.get("/api/fx-rates")
def fx_rates():
    return fx_rules.rates()


@app.post("/api/fx-rates")
def fx_rate_add(payload: dict = Body(...), request: Request = None):
    return fx_rules.add(payload, who=_who(request))


# exchange rates fetched every working day (GP, 17 Dec 2026): FBIL's USD and EUR, ECB as a marked backup (rules/fx_daily.py)
from rules import fx_daily  # noqa: E402


@app.get("/api/fx-daily")
def fx_daily_page():
    return fx_daily.page()


@app.post("/api/fx-daily/settings")
def fx_daily_settings(payload: dict = Body(...), request: Request = None):
    return fx_daily.set_settings(payload, who=_who(request))


@app.post("/api/fx-daily/fetch")
async def fx_daily_fetch(request: Request):
    return await asyncio.to_thread(fx_daily.fetch_now, _who(request))


# Market prices like a trading app (GP, 17 Dec 2026, stage 3): the Dashboard's series, the bell's Market today and the 7 AM
# message from one set of figures (rules/market.py); Cotton > Bring in prices' sites read every day (rules/cotton_sites.py)
from rules import market as market_rules  # noqa: E402
from rules import cotton_sites  # noqa: E402


@app.get("/api/market")
def market_page(view: str = "", request: Request = None):
    return market_rules.dashboard(_who(request), view=view or None)


@app.get("/api/market/changes")
def market_changes():
    """The bell's Market changes (GP, 18 Dec 2026): every change of the Dashboard's series in the last month."""
    return market_rules.changes()


def _may_edit_rates(request):
    if request is None:
        return False
    p = access.person(request.headers)
    return bool(p.get("let_in")) and access.opens("do:edit_rates", p.get("allowed") or [])


@app.get("/api/cotton-sites")
def cotton_sites_page(request: Request = None):
    return cotton_sites.page(can_edit=_may_edit_rates(request))


@app.post("/api/cotton-sites/switch")
def cotton_sites_switch(payload: dict = Body(...), request: Request = None):
    return cotton_sites.set_switch(payload, who=_who(request))


@app.post("/api/cotton-sites/read")
async def cotton_sites_read(payload: dict = Body(...), request: Request = None):
    return await asyncio.to_thread(cotton_sites.read_now, payload, _who(request))


@app.post("/api/cotton-sites/decide")
def cotton_sites_decide(payload: dict = Body(...), request: Request = None):
    return cotton_sites.decide(payload, who=_who(request))


# ------------------------------------------------------------------ freight rates by lane (GP, 1 Dec 2026)
from rules import freight as freight_rules  # noqa: E402


@app.get("/api/freight-rates")
def freight_rates(mill: str = ""):
    return freight_rules.page(mill or None)


@app.post("/api/freight-rates")
def freight_rate_add(payload: dict = Body(...), request: Request = None):
    return freight_rules.add(payload, who=_who(request))


@app.post("/api/freight-rates/location")
def freight_location(payload: dict = Body(...), request: Request = None):
    return freight_rules.set_location(payload, who=_who(request))


@app.get("/api/freight-rates/template")
def freight_template():
    return _file(freight_rules.template())


@app.post("/api/freight-rates/upload")
async def freight_upload(request: Request, file: UploadFile = File(...)):
    data = await file.read(5 * 1024 * 1024 + 1)
    if len(data) > 5 * 1024 * 1024:
        return JSONResponse({"detail": "The freight rates template is a small file: this one is over 5 MB."}, status_code=413)
    return await asyncio.to_thread(freight_rules.upload, file.filename, data, _who(request))


__import__("foundation.parts", fromlist=["include"]).include(app, "rules.blend_routes")      # Market prices > Yarn prices (3 Dec 2026)


@app.post("/api/fx-rates/import")
async def fx_rates_import(request: Request, file: UploadFile = File(...)):
    data = await file.read(5 * 1024 * 1024 + 1)
    if len(data) > 5 * 1024 * 1024:
        return JSONResponse({"detail": "A table of exchange rates is a small file: this one is over 5 MB."}, status_code=413)
    return await asyncio.to_thread(fx_rules.import_file, file.filename, data, _who(request))


# ------------------------------------------------------------------ the Fab library: the PLM fabric code list (on a database only)
# Who may look and who may upload: rules/access.py (ROUTES).
from rules import fab_library  # noqa: E402


@app.get("/api/fab-library")
def fab_library_status():
    return fab_library.status()


@app.get("/api/fab-library/search")
def fab_library_search(q: str = "", limit: int = 50, offset: int = 0, sort: str = "", dir: str = "desc", bought: str = "", match: str = "like"):
    # part F3: a page of the codes (offset, limit), sorted (bought first, or by code), filtered (bought or not), with total;
    # part F3-C: match "exact" (the codes typed, exactly) or "like" (Right cost's two searches)
    from rules import table_tool
    return fab_library.search(str(q or "")[:table_tool.Q_MAX], limit, offset=offset, sort=sort, dir=dir, bought=bought or None, match=match or "like")


@app.get("/api/fab-library/code/{code}")
def fab_library_code(code: str):
    return fab_library.code_page(code)


@app.get("/api/fab-library/uploads/{upload_id}")
def fab_library_upload_detail(upload_id: int):
    return fab_library.upload_detail(upload_id)


@app.post("/api/fab-library/upload")
async def fab_library_upload(request: Request, file: UploadFile = File(...)):
    # the file as the browser sent it (kept on disk by the server while it comes): read, checked and kept in a worker
    # thread, a .csv compressed as it is read, so a large list is never held whole; over the limit, refused at once
    return await asyncio.to_thread(fab_library.upload, file.filename, file.file, _who(request))


from rules import calculator_routes; calculator_routes.attach(app)   # noqa: E402,E702  part F2's routes (rules/calculator_routes.py)


# ------------------------------------------------------------------ the front end
_stamps = {}            # {file: ((its change time, its size), its stamp)}: a file is read again only when it changed


def _stamp(name):
    """A script's or stylesheet's version stamp (?v=): the first 12 hex of its content's SHA-256 (track 5, 10 Dec 2026).
    Its content alone decides it, so the address changes exactly when the file does, whatever a deploy does to the files'
    times (a zip's times, a copy), and a file a deploy leaves as it was keeps its address and the browser's copy."""
    path = os.path.join(WEB, name)
    st = os.stat(path)
    seen = (st.st_mtime_ns, st.st_size)
    kept = _stamps.get(name)
    if kept and kept[0] == seen:
        return kept[1]
    with open(path, "rb") as f:
        stamp = hashlib.sha256(f.read()).hexdigest()[:12]
    _stamps[name] = (seen, stamp)
    return stamp


IMMUTABLE = "public, max-age=31536000, immutable"


class FreshFiles(StaticFiles):
    """The front end's files. A script or stylesheet asked for with the ?v= the page gave it (its content's stamp) never
    changes at that address: kept by the browser for a year and never asked again (immutable). Everything else (no ?v=,
    an earlier stamp, the service worker itself) the browser checks before reusing, so a new version shows without a
    hard refresh."""
    async def get_response(self, path, scope):
        r = await super().get_response(path, scope)
        r.headers["Cache-Control"] = "no-cache"
        # the libraries copied into web/vendor/ (Web Awesome, AG Grid; dec11 C3): the folder's name carries the version, a
        # new version is a new folder, so every file there never changes at its address, with or without ?v=
        if r.status_code in (200, 304) and path.replace("\\", "/").startswith("vendor/"):
            r.headers["Cache-Control"] = IMMUTABLE
            return r
        if r.status_code in (200, 304) and path.endswith((".js", ".css")) and path != "sw.js":
            got = parse_qs((scope.get("query_string") or b"").decode("latin-1")).get("v", [])
            try:
                if got and got[0] == _stamp(path):
                    r.headers["Cache-Control"] = IMMUTABLE
            except OSError:
                pass
        return r


def _page(file, assets):
    # the script and stylesheet addresses carry their content's stamp: a changed file is a new address, an unchanged one keeps its own
    html = open(os.path.join(WEB, file), encoding="utf8").read()
    for name in assets:
        html = html.replace(f'"{name}"', f'"{name}?v={_stamp(name)}"')
    return Response(html, media_type="text/html", headers={"Cache-Control": "no-cache"})


def _web_version():
    """The deployed version of the front end, for the service worker (web/sw.js): the code's version and the newest change
    time among the files in web/, and the build (BUILD, GitHub's commit id, written by every deploy). A deploy changes it,
    so the worker is replaced and its caches start afresh."""
    newest = 0
    for folder, dirs, files in os.walk(WEB):
        if folder == WEB and "vendor" in dirs:
            dirs.remove("vendor")          # web/vendor/ (dec11 C3): 740 files that never change in place; walked on every load of "/"
        for f in files:
            try:
                newest = max(newest, int(os.path.getmtime(os.path.join(folder, f))))
            except OSError:
                pass
    return hashlib.sha256(f"{BUILD_ID}|{_code_version()}|{newest}".encode()).hexdigest()[:12]


# the file of web/vendor/ that web/rightcost.html names (dec11 C6): stamped as every page file; the rest of the folder
# (Web Awesome's modules, AG Grid) is loaded by web/pages/wa-kit.js once the page is idle, under the folder's version
VENDOR_STAMPED = ("vendor/webawesome-3.15.0/styles/themes/default.css",)


@app.get("/")
def index():
    """The app: one shell (left rail, Right cost, the "+" popup) with every page in it; each page is a file in web/pages/."""
    pages = sorted("pages/" + f for f in os.listdir(os.path.join(WEB, "pages")) if f.endswith((".js", ".css")))
    r = _page("rightcost.html", ("rightcost.css", "rightcost.js", "shell-base.js", "access.css", "access.js", "dated.css", "dated.js",
                                 "fonts.css", "phone.css", "offline.js", "phone.js", *pages, *VENDOR_STAMPED))
    # the version the service worker is registered with (web/offline.js reads it from <html data-v>)
    r.body = r.body.replace(b'data-v=""', f'data-v="{_web_version()}"'.encode(), 1)
    r.headers["content-length"] = str(len(r.body))
    return r


app.mount("/", FreshFiles(directory=WEB), name="web")

if [k for k, need in route_keys().items() if need is None]:        # check_server.py fails on this too
    print("RightPrice: addresses with no permission assigned (refused to everyone while permissions are on): "
          + ", ".join(k for k, need in route_keys().items() if need is None), file=sys.stderr)
