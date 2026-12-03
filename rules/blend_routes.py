"""Prices > Blend yarns' addresses (3 Dec 2026, blends.py, rules/blend_rates.py), as their own router: server.py includes it
with one line. The permission check, the error answers and the sign-in are the app's own (server.py's middleware and handlers
run for these as for every address); rules/access.py maps each address to its permission."""
import asyncio

from fastapi import APIRouter, Body, File, Request, UploadFile
from fastapi.responses import JSONResponse, Response

from rules import access
from rules import blend_rates

router = APIRouter()
LIMIT = 5 * 1024 * 1024


def _who(request):
    # as server._who: the signed-in person, as the permission check reads them
    return access.identity(request.headers)["email"][:120] if request is not None else ""


@router.get("/api/blend-yarns")
def blend_yarns():
    return blend_rates.page()


@router.post("/api/blend-yarns")
def blend_yarn_set(payload: dict = Body(...), request: Request = None):
    return blend_rates.set_rate(payload, who=_who(request))


@router.get("/api/blend-yarns/template")
def blend_yarns_template():
    d = blend_rates.template()
    return Response(d.data, media_type=d.media_type, headers={"Content-Disposition": f'attachment; filename="{d.filename}"'})


@router.post("/api/blend-yarns/upload")
async def blend_yarns_upload(request: Request, file: UploadFile = File(...), large_change_confirmed: bool = False):
    data = await file.read(LIMIT + 1)
    if len(data) > LIMIT:
        return JSONResponse({"detail": "The blend yarn prices template is a small file: this one is over 5 MB."}, status_code=413)
    return await asyncio.to_thread(blend_rates.upload, file.filename, data, _who(request), large_change_confirmed)
