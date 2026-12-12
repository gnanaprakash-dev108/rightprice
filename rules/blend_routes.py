"""Market prices > Yarn prices' addresses (3 Dec 2026, blends.py, rules/blend_rates.py), in their own module as part F0 asks of a
part (foundation/parts.py): server.py puts them on the app with one line (foundation.parts.include), each with its
permission (read with Prices; changed by an admin or a rates editor). The permission check, the error answers and the
sign-in are the app's own. The assistant's tools for them are in mcp_blends.py."""
import asyncio

from fastapi import Body, File, Form, Request, UploadFile
from fastapi.responses import JSONResponse, Response

from foundation.parts import Router
from rules import access
from rules import blend_rates

router = Router("Blends")
LIMIT = 5 * 1024 * 1024


def _who(request):
    # as server._who: the signed-in person, as the permission check reads them
    return access.identity(request.headers)["email"][:120] if request is not None else ""


@router.get("/api/blend-yarns", "page:prices")
def blend_yarns():
    return blend_rates.page()


@router.post("/api/blend-yarns", "do:edit_rates")
def blend_yarn_set(payload: dict = Body(...), request: Request = None):
    return blend_rates.set_rate(payload, who=_who(request))


@router.get("/api/blend-yarns/template", "page:prices")
def blend_yarns_template():
    d = blend_rates.template()
    return Response(d.data, media_type=d.media_type, headers={"Content-Disposition": f'attachment; filename="{d.filename}"'})


@router.post("/api/yarn-list/upload", "do:edit_rates")
async def yarn_list_upload(request: Request, file: UploadFile = File(...), source: str = Form("")):
    """GP's yarn list (12 Dec 2026, K16-K17; rules/yarn_list.py): the yarns the yarn master has not got, added in one rate version."""
    from rules import yarn_list
    data = await file.read(LIMIT + 1)
    if len(data) > LIMIT:
        return JSONResponse({"detail": "A yarn list is a small file: this one is over 5 MB."}, status_code=413)
    return await asyncio.to_thread(yarn_list.upload, file.filename, data, _who(request), source)


@router.post("/api/blend-yarns/upload", "do:edit_rates")
async def blend_yarns_upload(request: Request, file: UploadFile = File(...), large_change_confirmed: bool = False):
    data = await file.read(LIMIT + 1)
    if len(data) > LIMIT:
        return JSONResponse({"detail": "The blend yarn prices template is a small file: this one is over 5 MB."}, status_code=413)
    return await asyncio.to_thread(blend_rates.upload, file.filename, data, _who(request), large_change_confirmed)
