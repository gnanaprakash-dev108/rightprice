"""Part F0's layers round every request, and its addresses. server.py calls foundation.install(app) once.

The layers (outermost first; each plain ASGI, as server.py's own):
- RequestLog: gives each request an id (X-Request-ID: the caller's if it sent a sane one, else a new one; sent back on
  the answer), knows who is signed in (for the error log and the change record: foundation/context.py), times it, writes
  one JSON line per request to the log ("rightprice.request": method, path without the query, status, ms, id), and keeps
  an answer of 500 or more, or an error no route caught, in the error log (foundation/errors.py). The JSON lines go to
  stdout (Azure's log stream) unless RIGHTPRICE_REQUEST_LOG=off (the checks set it).
- SecurityHeaders: on every answer that does not set them itself: Content-Security-Policy (only this site's own scripts,
  styles, fonts and images; inline ones allowed, as the shell page has one; no framing), X-Content-Type-Options,
  Referrer-Policy, X-Frame-Options, Permissions-Policy, Cross-Origin-Opener-Policy, and on https Strict-Transport-Security.
  A stricter policy (no inline script) is sent as Report-Only, so a browser's console says what it would stop; the
  feature switch "security_headers_strict" enforces it instead.
- RateLimit: /mcp at most MCP_PER_MIN requests a minute, Claude's sign-in (/oauth/, BE-Connect) at most OAUTH_PER_MIN,
  and the uploads (UPLOADS) at most UPLOADS_PER_MIN, per caller
  (its address, as Azure's front end passes it): 429 with Retry-After after that. In-process, per worker. Switch
  "rate_limits".
- BodyLimit: a request body larger than its address takes is refused with 413 before it is read (Content-Length), or
  as soon as it passes the limit (a body sent in chunks). /mcp keeps its own limit (server.py McpGate).

The addresses (each with its permission in rules/access.py ROUTES, registered here):
  GET /api/admin/audit, /api/admin/errors, /api/admin/flags (page:users); POST /api/admin/flags (do:manage_users);
  GET /api/flags (anyone let in: the pages read the switches); GET /api/health/deep (the MCP token, or an admin; with
  users and roles off, as every page, anyone signed in)."""
import json
import logging
import os
import re
import sys
import threading
import time
import uuid

import anyio.to_thread
from fastapi import HTTPException, Query, Request
from fastapi.responses import JSONResponse

from foundation import audit, context, errors, flags, health

MB = 1024 * 1024
BODY_DEFAULT = 30 * MB
BODY_LIMITS = {"/api/fab-library/upload": 210 * MB, "/api/purchases/upload": 41 * MB}     # their own limits are 200 and 40 MB
# per caller and minute; RIGHTPRICE_MCP_PER_MIN / RIGHTPRICE_UPLOADS_PER_MIN change them (the checks, which upload hundreds
# of files from one caller, raise them; checks/foundation_checks.py checks the limit itself)
MCP_PER_MIN = int(os.environ.get("RIGHTPRICE_MCP_PER_MIN") or 600)
UPLOADS_PER_MIN = int(os.environ.get("RIGHTPRICE_UPLOADS_PER_MIN") or 30)
OAUTH_PER_MIN = int(os.environ.get("RIGHTPRICE_OAUTH_PER_MIN") or 120)
UPLOADS = re.compile(r"^/api/(.*/)?(upload|import|file)$|^/api/bulk$|^/api/list/upload$|^/api/calculator/check$")     # (F2: Check the file reads a whole sheet too)
CSP = ("default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
       "font-src 'self' data:; connect-src 'self'; worker-src 'self'; manifest-src 'self'; object-src 'none'; base-uri 'self'; "
       "form-action 'self'; frame-ancestors 'none'")
CSP_STRICT = CSP.replace("script-src 'self' 'unsafe-inline'", "script-src 'self'")
HEADERS = [(b"x-content-type-options", b"nosniff"), (b"referrer-policy", b"same-origin"), (b"x-frame-options", b"DENY"),
           (b"permissions-policy", b"camera=(), microphone=(), geolocation=(), payment=()"),
           (b"cross-origin-opener-policy", b"same-origin")]
HSTS = (b"strict-transport-security", b"max-age=31536000")

log = logging.getLogger("rightprice.request")


class _Json(logging.Formatter):
    def format(self, record):
        body = getattr(record, "fields", None) or {"message": record.getMessage()}
        return json.dumps(dict({"time": self.formatTime(record, "%Y-%m-%dT%H:%M:%S"), "level": record.levelname, "logger": record.name}, **body),
                          default=str)


def _logging():
    if getattr(log, "_rp_ready", False):
        return
    log._rp_ready = True
    log.propagate = True            # Application Insights (if on) reads the "rightprice" loggers
    if os.environ.get("RIGHTPRICE_REQUEST_LOG", "").strip().lower() in ("off", "0", "no"):
        log.setLevel(logging.WARNING)
        return
    h = logging.StreamHandler(sys.stdout)
    h.setFormatter(_Json())
    log.addHandler(h)
    log.setLevel(logging.INFO)
    logging.getLogger("rightprice").propagate = False if not os.environ.get("APPLICATIONINSIGHTS_CONNECTION_STRING") else True


def _headers(scope):
    out = {}
    for k, v in scope.get("headers") or []:
        out.setdefault(k.decode("latin1").lower(), v.decode("latin1"))
    return out


TRUSTED_PROXIES = 1        # App Service's front end; one more if Front Door or an Application Gateway is ever put in front


def _client(scope, hd):
    """The caller's address for the rate limits. App Service's front end appends the address it saw to the END of
    X-Forwarded-For, so the entries before it are whatever the caller typed: take the one the trusted proxies added,
    counted from the right, never the first. "1.2.3.4:5678" and "[::1]:5678" lose their port."""
    parts = [p.strip() for p in hd.get("x-forwarded-for", "").split(",") if p.strip()]
    if parts:
        fwd = parts[-TRUSTED_PROXIES] if len(parts) >= TRUSTED_PROXIES else parts[0]
        if fwd.startswith("["):
            return fwd[1:].split("]", 1)[0]
        return fwd.rsplit(":", 1)[0] if fwd.count(":") == 1 else fwd
    c = scope.get("client")
    return c[0] if c else "?"


async def _json(send, status, body, extra=()):
    data = json.dumps(body).encode()
    await send({"type": "http.response.start", "status": status,
                "headers": [(b"content-type", b"application/json"), (b"cache-control", b"no-store"), (b"content-length", str(len(data)).encode()), *extra]})
    await send({"type": "http.response.body", "body": data})


# errors are written by a worker thread of their own, so an answer never waits on the error log (nor on a database away)
_queue, _qlock = [], threading.Condition()


def _writer():
    while True:
        with _qlock:
            while not _queue:
                _qlock.wait()
            item = _queue.pop(0)
        errors.note(item.pop("exc", None), **item)


def _later(**item):
    with _qlock:
        if len(_queue) < 1000:
            _queue.append(item)
            _qlock.notify()


async def _flag(name):
    """A switch: from what was read within the last TTL seconds, else read in a worker thread (never on the loop)."""
    v = flags.peek(name)
    return v if v is not None else await anyio.to_thread.run_sync(flags.on, name)


class RequestLog:
    def __init__(self, inner):
        self.inner = inner

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.inner(scope, receive, send)
        hd = _headers(scope)
        rid = hd.get("x-request-id", "")
        rid = rid if re.fullmatch(r"[A-Za-z0-9._\-]{6,64}", rid) else uuid.uuid4().hex[:16]
        try:
            from rules import access
            who = access.identity(hd)["email"][:120]
        except Exception:
            who = ""
        t_rid, t_who = context.request_id.set(rid), context.who.set(who)
        t0, status = time.monotonic(), {}
        path, method = scope.get("path", ""), scope.get("method", "")

        async def note(message):
            if message["type"] == "http.response.start":
                status["code"] = message.get("status")
                message = dict(message, headers=list(message.get("headers") or []) + [(b"x-request-id", rid.encode())])
            await send(message)
        try:
            await self.inner(scope, receive, note)
        except Exception as e:
            status.setdefault("code", 500)
            _later(exc=e, source="request", path=path, method=method, status=500, request_id=rid, who=who)
            raise
        else:
            if (status.get("code") or 0) >= 500 and status.get("code") != 503:     # 503: the gate or Busy, said already
                _later(exc=None, source="request", path=path, method=method, status=status["code"], request_id=rid, who=who,
                       message=f"The answer was {status['code']}", trace="")
        finally:
            ms = round((time.monotonic() - t0) * 1000, 1)
            if log.isEnabledFor(logging.INFO) or (status.get("code") or 500) >= 500:
                log.log(logging.ERROR if (status.get("code") or 500) >= 500 else logging.INFO, "request",
                        extra={"fields": {"method": method, "path": path, "status": status.get("code"), "ms": ms, "request_id": rid}})
            context.request_id.reset(t_rid)
            context.who.reset(t_who)


class SecurityHeaders:
    def __init__(self, inner):
        self.inner = inner

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.inner(scope, receive, send)
        hd = _headers(scope)
        https = scope.get("scheme") == "https" or hd.get("x-forwarded-proto", "").lower() == "https" or hd.get("x-arr-ssl")
        strict = await _flag("security_headers_strict")

        async def add(message):
            if message["type"] == "http.response.start":
                have = {k.lower() for k, _ in message.get("headers") or []}
                extra = [(k, v) for k, v in HEADERS if k not in have]
                if b"content-security-policy" not in have:
                    extra.append((b"content-security-policy", (CSP_STRICT if strict else CSP).encode()))
                    if not strict:
                        extra.append((b"content-security-policy-report-only", CSP_STRICT.encode()))
                if https and HSTS[0] not in have:
                    extra.append(HSTS)
                message = dict(message, headers=list(message.get("headers") or []) + extra)
            await send(message)
        await self.inner(scope, receive, add)


class RateLimit:
    def __init__(self, inner):
        self.inner, self.hits, self.lock = inner, {}, threading.Lock()

    def _take(self, bucket, who, limit):
        """True when this call is within the limit (a fixed window of a minute)."""
        now = int(time.time() // 60)
        with self.lock:
            if len(self.hits) > 10000:
                self.hits = {k: v for k, v in self.hits.items() if v[0] == now}
                if len(self.hits) > 10000:          # a flood of addresses inside one minute: start the minute afresh
                    self.hits = {}
            w, n = self.hits.get((bucket, who), (now, 0))
            if w != now:
                w, n = now, 0
            self.hits[(bucket, who)] = (w, n + 1)
            return n + 1 <= limit, 60 - int(time.time() % 60)

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.inner(scope, receive, send)
        path = scope.get("path", "")
        bucket = ("mcp", MCP_PER_MIN) if path == "/mcp" or (path.startswith("/mcp/") and path != "/mcp/health") else \
            ("sign-in", OAUTH_PER_MIN) if path.startswith("/oauth/") else \
            ("upload", UPLOADS_PER_MIN) if scope.get("method") == "POST" and UPLOADS.match(path) else None
        if bucket is None or not await _flag("rate_limits"):
            return await self.inner(scope, receive, send)
        ok, wait = self._take(bucket[0], _client(scope, _headers(scope)), bucket[1])
        if ok:
            return await self.inner(scope, receive, send)
        what = {"mcp": "the AI assistant's address", "sign-in": "Claude's sign-in"}.get(bucket[0], "uploads")
        return await _json(send, 429, {"detail": f"Too many requests to {what} in a minute (at most {bucket[1]}): try again in {wait} s."},
                           [(b"retry-after", str(wait).encode())])


class BodyLimit:
    def __init__(self, inner):
        self.inner = inner

    async def __call__(self, scope, receive, send):
        path = scope.get("path", "")
        if scope["type"] != "http" or path == "/mcp" or path.startswith("/mcp/") or scope.get("method") in ("GET", "HEAD", "OPTIONS"):
            return await self.inner(scope, receive, send)
        limit = BODY_LIMITS.get(path, BODY_DEFAULT)
        words = {"detail": f"The request is larger than this address takes ({limit // MB} MB). Nothing was done."}
        declared = _headers(scope).get("content-length", "").strip()
        if declared.isdigit() and int(declared) > limit:
            return await _json(send, 413, words)
        seen, state = {"n": 0}, {"started": False, "refused": False}

        async def counted():
            if state["refused"]:
                return {"type": "http.disconnect"}
            message = await receive()
            if message["type"] == "http.request":
                seen["n"] += len(message.get("body") or b"")
                if seen["n"] > limit:
                    # answered here, at once: the route only sees the caller gone (whatever it makes of that is dropped),
                    # so no route's own error handling can turn this into another answer
                    state["refused"] = True
                    if not state["started"]:
                        state["started"] = True
                        await _json(send, 413, words)
                    return {"type": "http.disconnect"}
            return message

        async def track(message):
            if state["refused"]:
                return
            if message["type"] == "http.response.start":
                state["started"] = True
            await send(message)
        try:
            await self.inner(scope, counted, track)
        except Exception:
            if not state["refused"]:
                raise


# ------------------------------------------------------------------ the addresses
from foundation.parts import Router   # noqa: E402  (the pattern every later part uses: docs/adr/0017)

# permissions: "member" and "public" stand for access.MEMBER and access.PUBLIC, read when the app is put together
router = Router("F0")


def _admins_only():
    """These pages hold people's addresses, the record of changes and the switches: with permissions off anyone could
    read or flip them, so they are refused then, as the Users and roles page is (rules/access.py users_view)."""
    from rules import access
    if not access.enforced():
        raise HTTPException(403, f"Permissions are off, so this page is not shown: anyone signed in could read it. It opens to "
                                 f"the admins once the app setting {access.ADMINS_ENV} is added (docs/AZURE_DEPLOY.md, \"Users and roles\").")


def _who(request):
    from rules import access
    return access.identity(request.headers)["email"][:120] if request is not None else ""


@router.get("/api/admin/audit", "page:users")
def admin_audit(limit: int = Query(200), entity: str = Query(""), entity_id: str = Query(""), before_id: int | None = Query(None), since: str = Query("")):
    _admins_only()
    return audit.rows(limit, entity, entity_id, before_id, since)


@router.get("/api/admin/errors", "page:users")
def admin_errors(limit: int = Query(100), since: str = Query("")):
    _admins_only()
    return errors.recent(limit, since)


@router.get("/api/admin/flags", "page:users")
def admin_flags():
    _admins_only()
    return flags.view()


@router.post("/api/admin/flags", "do:manage_users")
def admin_flags_change(payload: dict, request: Request):
    _admins_only()
    return flags.change(payload, who=_who(request))


@router.get("/api/flags", "member")
def feature_flags():
    return flags.values()


@router.get("/api/health/deep", "public")  # the route checks the token or the admin itself
def health_deep(request: Request):
    from rules import access
    try:
        import mcp_server
        by_token = mcp_server.allowed(request.headers.get("authorization", ""))
    except Exception:
        by_token = False
    if not by_token and not access.enforced():
        return JSONResponse({"detail": "The deep health check is for the AI assistant's token while permissions are off "
                                       f"(it names the database): add the app setting {access.ADMINS_ENV} to open it to the admins."}, status_code=403)
    if not by_token:
        hd = {k.lower(): v for k, v in request.headers.items()}
        refused = access.check(hd, "do:manage_users")
        if refused:
            return JSONResponse({"detail": "The deep health check is for an admin, or the AI assistant's token: " + refused[1]}, status_code=refused[0])
    return health.deep()


def install(app):
    """Part F0 on the app: the layers, the addresses and their permissions, the background checks. Called once, by
    server.py, before its own routes and the static files."""
    from rules import access
    from foundation import integrity, telemetry
    _logging()
    words = {"member": access.MEMBER, "public": access.PUBLIC}
    router.items = [(m, p, fn, words.get(perm, perm)) for m, p, fn, perm in router.items]
    # what the admin's foundation pages read (web/pages/admin.js, shown with Users and roles; the drop-down lists every page
    # loads first included), so the check that PAGE_USES is what each page's code calls holds
    uses = access.PAGE_USES.setdefault("page:users", [])
    uses += [a for a in ("GET /api/meta", "GET /api/admin/audit", "GET /api/admin/errors", "GET /api/admin/flags") if a not in uses]
    router.install(app)
    app.add_middleware(BodyLimit)
    app.add_middleware(RateLimit)
    app.add_middleware(SecurityHeaders)
    app.add_middleware(RequestLog)        # the outermost: it sees every request, and every error
    telemetry.setup(app)
    threading.Thread(target=_writer, name="rightprice-error-writer", daemon=True).start()
    errors.thread_hook()
    import store
    if not store.missing() and not os.environ.get("RIGHTPRICE_F0_BACKGROUND", "").strip().lower() in ("off", "0", "no"):
        errors.watch_jobs()
        integrity.start()

