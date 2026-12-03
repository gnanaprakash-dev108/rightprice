"""Prices > Blend yarns' addresses (3 Dec 2026, blends.py, rules/blend_rates.py), in their own module: server.py adds them to
the app with one line (add(app): each an ordinary route of the app, as server.route_keys reads them). The permission check, the error answers and the sign-in are the app's own (server.py's middleware and handlers
run for these as for every address); rules/access.py maps each address to its permission."""
import asyncio

from fastapi import Body, File, Request, UploadFile
from fastapi.responses import JSONResponse, Response

from rules import access
from rules import blend_rates

LIMIT = 5 * 1024 * 1024


def _who(request):
    # as server._who: the signed-in person, as the permission check reads them
    return access.identity(request.headers)["email"][:120] if request is not None else ""


def blend_yarns():
    return blend_rates.page()


def blend_yarn_set(payload: dict = Body(...), request: Request = None):
    return blend_rates.set_rate(payload, who=_who(request))


def blend_yarns_template():
    d = blend_rates.template()
    return Response(d.data, media_type=d.media_type, headers={"Content-Disposition": f'attachment; filename="{d.filename}"'})


async def blend_yarns_upload(request: Request, file: UploadFile = File(...), large_change_confirmed: bool = False):
    data = await file.read(LIMIT + 1)
    if len(data) > LIMIT:
        return JSONResponse({"detail": "The blend yarn prices template is a small file: this one is over 5 MB."}, status_code=413)
    return await asyncio.to_thread(blend_rates.upload, file.filename, data, _who(request), large_change_confirmed)


def add(app):
    """The four addresses, added to the app in this order (rules/access.py maps each to its permission)."""
    app.add_api_route("/api/blend-yarns", blend_yarns, methods=["GET"])
    app.add_api_route("/api/blend-yarns", blend_yarn_set, methods=["POST"])
    app.add_api_route("/api/blend-yarns/template", blend_yarns_template, methods=["GET"])
    app.add_api_route("/api/blend-yarns/upload", blend_yarns_upload, methods=["POST"])
