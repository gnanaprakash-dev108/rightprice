"""Yarn prices at 7 AM, its addresses (BE-Notifications, IA v3 part I, 9 Dec 2026). The rules are rules/notify.py; the
Notifications sheet (FE-Notifications, the bell) calls these, and the service worker (web/sw.js) the "shown" one.

    GET  /api/notifications/key                     the server's public key (a page compares it with its subscription's)
    GET  /api/notifications/yarn[?endpoint=...]     the sheet: this device on?, this person's devices, picks, choices, preview
    POST /api/notifications/yarn/on                 Turn on this device: {subscription: {endpoint, keys: {p256dh, auth}},
                                                    public_key, replaces?}
    POST /api/notifications/yarn/off                Turn off: {endpoint} (this device) or {id} (one of this person's)
    POST /api/notifications/yarn/picks              which figures: {picks: ["yarn:Cotton 40S", "cotton:Shankar-6", "fx:USD"]}
    POST /api/notifications/yarn/test               Send a test to this device: {endpoint}; one per 10 seconds
    GET  /api/notifications/yarn/test/{token}       what became of it: refused | taken | shown
    POST /api/notifications/yarn/test/shown         the service worker: {token} shown on this device

Every address needs page:prices (anyone who may open Market prices) and is that person's own: nothing here changes
anything another person sees. Answers are never kept by the service worker (Cache-Control: no-store)."""
import anyio
from fastapi import Request
from fastapi.responses import JSONResponse

from foundation.parts import Router
from rules import common, notify

router = Router("Notifications")
PERM = "page:prices"


def _answer(fn, *a):
    try:
        out = fn(*a)
    except common.Refused as e:
        return JSONResponse({"detail": e.detail}, status_code=e.status_code, headers={"Cache-Control": "no-store"})
    return JSONResponse(out, headers={"Cache-Control": "no-store"})


async def _off_loop(fn, *a):
    """A rule that reads the database or calls a push service, run in a worker thread (never on the event loop)."""
    return await anyio.to_thread.run_sync(lambda: _answer(fn, *a))


async def _body(request):
    try:
        got = await request.json()
    except Exception:
        got = None
    return got if isinstance(got, dict) else {}


def _site(request):
    base = str(request.base_url).rstrip("/")
    proto = request.headers.get("x-forwarded-proto", "")
    return ("https://" + base.split("://", 1)[1]) if proto == "https" and base.startswith("http://") else base


@router.get("/api/notifications/key", PERM)
def key(request: Request):
    return _answer(notify.public_key)


@router.get("/api/notifications/yarn", PERM)
def overview(request: Request, endpoint: str = ""):
    return _answer(notify.overview, request.headers, endpoint or None)


@router.post("/api/notifications/yarn/on", PERM)
async def turn_on(request: Request):
    return await _off_loop(notify.turn_on, request.headers, await _body(request), _site(request))


@router.post("/api/notifications/yarn/off", PERM)
async def turn_off(request: Request):
    return await _off_loop(notify.turn_off, request.headers, await _body(request))


@router.post("/api/notifications/yarn/picks", PERM)
async def picks(request: Request):
    return await _off_loop(notify.set_picks, request.headers, await _body(request))


@router.post("/api/notifications/yarn/test", PERM)
async def test(request: Request):
    return await _off_loop(notify.send_test, request.headers, await _body(request))


@router.get("/api/notifications/yarn/test/{token}", PERM)
def test_status(request: Request, token: str):
    return _answer(notify.test_status, request.headers, token)


@router.post("/api/notifications/yarn/test/shown", PERM)
async def test_shown(request: Request):
    return await _off_loop(notify.test_shown, request.headers, await _body(request))


def tools(tool, assistant):
    """No AI assistant tool: each address is one person's own device (a browser's push subscription, made and shown in that
    browser), so the screen keeps them all (mcp_server.NOT_MIRRORED says so)."""
    import sys
    ms = sys.modules.get(getattr(tool, "__module__", ""))
    if ms is None or not hasattr(ms, "NOT_MIRRORED"):
        return
    why = ("the 7 AM yarn prices are turned on in the browser of the device that gets them (its push subscription, made "
           "and kept by that browser), so the Notifications sheet keeps it; nothing here changes what anyone else sees")
    for k in ("GET /api/notifications/key", "GET /api/notifications/yarn", "POST /api/notifications/yarn/on",
              "POST /api/notifications/yarn/off", "POST /api/notifications/yarn/picks", "POST /api/notifications/yarn/test",
              "GET /api/notifications/yarn/test/{token}", "POST /api/notifications/yarn/test/shown"):
        ms.NOT_MIRRORED.setdefault(k, why)
