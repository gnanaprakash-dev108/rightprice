"""Market prices > Yarn prices' addresses (3 Dec 2026, blends.py, rules/blend_rates.py), in their own module as part F0 asks of a
part (foundation/parts.py): server.py puts them on the app with one line (foundation.parts.include), each with its
permission (read with Prices; changed by an admin or a rates editor). The permission check, the error answers and the
sign-in are the app's own. The assistant's tools for them are in mcp_blends.py."""
import asyncio

from fastapi import Body, File, Form, Query, Request, UploadFile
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


# ------------------------------------------------------------------ Yarn prices by month (GP, 14 Dec 2026; rules/yarn_prices.py)
def _can_edit(request):
    if request is None:
        return False
    p = access.person(request.headers)
    return bool(p.get("let_in")) and access.opens("do:edit_rates", p.get("allowed") or [])


@router.get("/api/yarn-prices", "page:prices")
def yarn_prices_page(month: str = "", request: Request = None):
    """The month's table (default: this month, the server's clock): every yarn of the list with that month's Rs/kg."""
    from rules import yarn_prices
    return yarn_prices.page(month or None, _can_edit(request))


@router.post("/api/yarn-prices/{month}", "do:edit_rates")
def yarn_prices_save(month: str, payload: dict = Body(...), request: Request = None):
    """One Save of the month's changes (409 when the stamp is out of date)."""
    from rules import yarn_prices
    return yarn_prices.save(month, payload, who=_who(request))


@router.post("/api/yarn-prices/{month}/migrate", "do:edit_rates")
def yarn_prices_migrate(month: str, payload: dict = Body(...), request: Request = None):
    """Migrate yarn price data: a month with prices copied into this month, which has none."""
    from rules import yarn_prices
    return yarn_prices.migrate(month, payload, who=_who(request))


@router.get("/api/yarn-prices/{month}/template", "page:prices")
def yarn_prices_template(month: str):
    from rules import yarn_prices
    d = yarn_prices.template(month)
    return Response(d.data, media_type=d.media_type, headers={"Content-Disposition": f'attachment; filename="{d.filename}"'})


@router.post("/api/yarn-prices/{month}/upload", "do:edit_rates")
async def yarn_prices_upload(month: str, request: Request, file: UploadFile = File(...)):
    """The month's template filled in: good rows taken in one save, the others listed by row number."""
    from rules import yarn_prices
    data = await file.read(LIMIT + 1)
    if len(data) > LIMIT:
        return JSONResponse({"detail": "A yarn prices file is a small file: this one is over 5 MB."}, status_code=413)
    return await asyncio.to_thread(yarn_prices.upload, month, file.filename, data, _who(request))


# ------------------------------------------------------------------ past months from web indices (GP, 18 Dec 2026; rules/yarn_backfill.py)
@router.get("/api/yarn-backfill", "do:edit_rates")
def yarn_backfill_preview(first: str = Query("", alias="from"), to: str = "", request: Request = None):
    """What "Fill from web indices" would write for a month or a range (from, to: YYYY-MM). Writes nothing."""
    from rules import yarn_backfill
    return yarn_backfill.preview(first, to or None, _can_edit(request))


@router.post("/api/yarn-backfill", "do:edit_rates")
def yarn_backfill_save(payload: dict = Body(...), request: Request = None):
    """The chosen past months' proposals written in one transaction (an Admin's alone)."""
    from rules import yarn_backfill
    return yarn_backfill.save(payload, who=_who(request))
