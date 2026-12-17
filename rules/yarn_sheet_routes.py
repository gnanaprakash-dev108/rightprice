"""Yarn prices' In-house mill sheets, From the web, Suggestions and Bring in prices > Web sites: their addresses (GP, 17 Dec 2026,
stage 4; rules/yarn_sheets.py, rules/yarn_web.py), a part's Router put on the app by one line of server.py. Reads with Prices
(page:prices; the web sites' table with page:forecast, as Data sources beside it); every change with do:edit_rates, an Admin's alone (GP, 17 Dec 2026, "Every rate edit")."""
import asyncio

from fastapi import Body, File, Request, UploadFile
from fastapi.responses import JSONResponse, Response

from foundation.parts import Router
from rules import access

router = Router("Yarn sheets")
LIMIT = 5 * 1024 * 1024


def _who(request):
    return access.identity(request.headers)["email"][:120] if request is not None else ""


def _can_edit(request):
    if request is None:
        return False
    p = access.person(request.headers)
    return bool(p.get("let_in")) and access.opens("do:edit_rates", p.get("allowed") or [])


@router.get("/api/yarn-sheets", "page:prices")
def yarn_sheets_list(request: Request = None):
    from rules import yarn_sheets
    return yarn_sheets.listing(_can_edit(request))


@router.post("/api/yarn-sheets", "do:edit_rates")
def yarn_sheets_create(payload: dict = Body(...), request: Request = None):
    from rules import yarn_sheets
    return yarn_sheets.create(payload, who=_who(request))


@router.get("/api/yarn-sheets/{sheet_id}", "page:prices")
def yarn_sheet_page(sheet_id: str, month: str = "", request: Request = None):
    from rules import yarn_sheets
    return yarn_sheets.page(sheet_id, month or None, _can_edit(request))


@router.post("/api/yarn-sheets/{sheet_id}/{month}", "do:edit_rates")
def yarn_sheet_save(sheet_id: str, month: str, payload: dict = Body(...), request: Request = None):
    from rules import yarn_sheets
    return yarn_sheets.save(sheet_id, month, payload, who=_who(request))


@router.get("/api/yarn-sheets/{sheet_id}/{month}/template", "page:prices")
def yarn_sheet_template(sheet_id: str, month: str):
    """A mill sheet's own template: its prices of the month (blank where none), never Standard's."""
    from rules import yarn_sheets
    d = yarn_sheets.template(sheet_id, month)
    return Response(d.data, media_type=d.media_type, headers={"Content-Disposition": f'attachment; filename="{d.filename}"'})


@router.post("/api/yarn-sheets/{sheet_id}/{month}/upload", "do:edit_rates")
async def yarn_sheet_upload(sheet_id: str, month: str, request: Request, file: UploadFile = File(...)):
    from rules import yarn_sheets
    data = await file.read(LIMIT + 1)
    if len(data) > LIMIT:
        return JSONResponse({"detail": "A yarn prices file is a small file: this one is over 5 MB."}, status_code=413)
    return await asyncio.to_thread(yarn_sheets.upload, sheet_id, month, file.filename, data, _who(request))


@router.get("/api/yarn-upload-targets", "do:edit_rates")
def yarn_upload_targets():
    """Bring in prices > Upload's targets (an Admin's): Standard and each mill's sheet, this month, and the template's address."""
    from rules import yarn_prices, yarn_sheets
    return {"sheets": yarn_sheets.sheets(), "this_month": yarn_prices.this_month(), "first_month": yarn_prices.FIRST_MONTH,
            "template": "/api/yarn-prices/{month}/template", "sheet_template": "/api/yarn-sheets/{sheet}/{month}/template"}


@router.get("/api/yarn-web", "page:prices")
def yarn_web_prices(month: str = ""):
    from rules import yarn_sheets
    return yarn_sheets.web_page(month or None)


@router.get("/api/yarn-suggestions", "page:prices")
def yarn_suggestions(month: str = "", request: Request = None):
    from rules import yarn_sheets
    return yarn_sheets.suggestions(month or None, _can_edit(request))


@router.post("/api/yarn-suggestions/keep", "do:edit_rates")
def yarn_suggestion_keep(payload: dict = Body(...), request: Request = None):
    from rules import yarn_sheets
    return yarn_sheets.keep_web(payload, who=_who(request))


@router.get("/api/yarn-web/sites", "page:forecast")
def yarn_web_sites(request: Request = None):
    from rules import yarn_web
    return yarn_web.sites_page(_can_edit(request))


@router.post("/api/yarn-web/sites", "do:edit_rates")
def yarn_web_add(payload: dict = Body(...), request: Request = None):
    from rules import yarn_web
    return yarn_web.add_site(payload, who=_who(request))


@router.post("/api/yarn-web/sites/switch", "do:edit_rates")
def yarn_web_switch(payload: dict = Body(...), request: Request = None):
    from rules import yarn_web
    return yarn_web.switch(payload, who=_who(request))


@router.post("/api/yarn-web/keep", "do:edit_rates")
def yarn_web_keep(payload: dict = Body(...), request: Request = None):
    from rules import yarn_web
    return yarn_web.keep(payload, who=_who(request))


@router.post("/api/yarn-web/skip", "do:edit_rates")
def yarn_web_skip(payload: dict = Body(...), request: Request = None):
    from rules import yarn_web
    return yarn_web.skip(payload, who=_who(request))
