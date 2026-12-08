"""Claude's own sign-in to RightPrice, its addresses (BE-Connect, 8 Dec 2026). The rules are rules/connector.py.

    GET  /.well-known/oauth-protected-resource[/mcp]   where /mcp is signed in to (RFC 9728)        public
    GET  /.well-known/oauth-authorization-server       what the sign-in supports (RFC 8414)          public
    GET  /oauth/authorize                              the "Allow Claude?" page (Microsoft sign-in)  member
    POST /oauth/consent                                its Allow or Deny                             member
    POST /oauth/token                                  a code or a refresh token for tokens          public
    POST /oauth/revoke                                 Claude's "disconnect" (RFC 7009)              public
    GET  /api/connections                              the Claude connections page's list           member
    POST /api/connections/withdraw                     withdraw one                                  member

The public ones are the only ones App Service sign-in lets through without the Microsoft screen (its excluded paths,
docs/AZURE_DEPLOY.md); they carry no data and need no person. Every address but the connections page's answers 404
while the app setting RIGHTPRICE_MCP_TOKEN is not set: the one switch for all of Claude's access."""
import json
import urllib.parse

import anyio
from fastapi import Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response

from foundation.parts import Router
from rules import access, connector

router = Router("Connect")
OFF = {"detail": "Claude's sign-in to RightPrice is switched off on this server."}
FORM = "application/x-www-form-urlencoded"
MAX_FORM = 16 * 1024


def _off():
    return JSONResponse(OFF, status_code=404, headers={"Cache-Control": "no-store"})


def _base(request):
    return connector.base_url(str(request.base_url))


def _metadata(body):
    return JSONResponse(body, headers={"Cache-Control": "public, max-age=300"})


@router.get("/.well-known/oauth-protected-resource", access.PUBLIC)
def protected_resource(request: Request):
    return _metadata(connector.resource_metadata(_base(request))) if connector.switched_on() else _off()


@router.get("/.well-known/oauth-protected-resource/mcp", access.PUBLIC)
def protected_resource_mcp(request: Request):
    return _metadata(connector.resource_metadata(_base(request))) if connector.switched_on() else _off()


@router.get("/.well-known/oauth-authorization-server", access.PUBLIC)
def authorization_server(request: Request):
    return _metadata(connector.metadata(_base(request))) if connector.switched_on() else _off()


def _page(out):
    """The answer of connector.authorize() or answer(): the page, or the way back to Claude."""
    headers = connector.page_headers(out.get("form_to", ""))
    if "redirect" in out:
        return RedirectResponse(out["redirect"], status_code=303, headers=headers)
    return HTMLResponse(out["page"], status_code=out["status"], headers=headers)


@router.get("/oauth/authorize", access.MEMBER)
def authorize(request: Request):
    if not connector.switched_on():
        return _off()
    params = urllib.parse.parse_qsl(request.url.query, keep_blank_values=True, max_num_fields=30)
    return _page(connector.authorize(params, request.headers, _base(request), request.headers.get("user-agent", "")))


async def _form(request):
    """The form's fields, each at most once: a dict, or None (not a form, too long, or a field given twice)."""
    if (request.headers.get("content-type") or "").split(";")[0].strip().lower() != FORM:
        return None
    body = await request.body()
    if len(body) > MAX_FORM:
        return None
    try:
        pairs = urllib.parse.parse_qsl(body.decode("utf8"), keep_blank_values=True, max_num_fields=20, strict_parsing=False)
    except (ValueError, UnicodeDecodeError):
        return None
    keys = [k for k, _ in pairs]
    return dict(pairs) if len(keys) == len(set(keys)) else None


@router.post("/oauth/consent", access.MEMBER)
async def consent(request: Request):
    if not connector.switched_on():
        return _off()
    form = await _form(request) or {}
    out = await anyio.to_thread.run_sync(connector.answer, form, request.headers, _base(request), request.headers.get("user-agent", ""))
    return _page(out)


def _oauth_json(status, body):
    headers = {"Cache-Control": "no-store", "Pragma": "no-cache"}
    if status == 503:
        headers["Retry-After"] = "5"
    return Response(json.dumps(body), status_code=status, media_type="application/json", headers=headers)


@router.post("/oauth/token", access.PUBLIC)
async def token(request: Request):
    if not connector.switched_on():
        return _off()
    form = await _form(request)
    if form is None:
        return _oauth_json(400, {"error": "invalid_request"})
    return _oauth_json(*await anyio.to_thread.run_sync(connector.token, form))


@router.post("/oauth/revoke", access.PUBLIC)
async def revoke(request: Request):
    if not connector.switched_on():
        return _off()
    form = await _form(request)
    if form is None:
        return _oauth_json(400, {"error": "invalid_request"})
    return _oauth_json(*await anyio.to_thread.run_sync(connector.revoke, form))


@router.get("/api/connections", access.MEMBER)
def connections(request: Request):
    return connector.connections(request.headers)


@router.post("/api/connections/withdraw", access.MEMBER)
def withdraw(request: Request, body: dict):
    return connector.withdraw(request.headers, body.get("id"))
