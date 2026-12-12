"""Part F2's web routes: the Calculator (Right cost's uploads), the Negotiation desk and Plan purchases. Kept in a module of
their own (the merge-safety rule of 3 Dec 2026): server.py includes this router with one line, and starts at_start once.
The permission check (rules/access.py) reads the request's path, as for every other route."""
import asyncio
import re
import sys

from fastapi import APIRouter, Body, File, Request, UploadFile
from fastapi.responses import Response

from rules import access, calculator, common, desk

router = APIRouter()
UPLOAD_LIMIT = 10 * 1024 * 1024
CLEAR_ROLES_OFF = ("Turn on user roles to use this; until then the owner asks Claude to run it (the assistant's tool calculator_clear). "
                   "Nothing was cleared.")
SETTINGS_ROLES_OFF = ("Turn on user roles to change the Calculator's settings: until then anyone could. Nothing was changed.")


def attach(app):
    """Put these routes on the app as its own (each an ordinary route of app.router, so the permission check and the list
    of addresses see them as they see server.py's), in the place server.py calls this: before the front end's files."""
    app.router.routes.extend(router.routes)


def _who(request):
    """The signed-in person, as server.py reads them (rules/access.py identity)."""
    return access.identity(request.headers)["email"][:120] if request is not None else ""


def _file(d):
    """A download, its name said twice (RFC 6266 / 5987): plain ASCII for old browsers, and as typed (UTF-8) for the rest; a
    name with quotes, a return or a Tamil letter never breaks the header (the security review of 3 Dec 2026)."""
    from urllib.parse import quote
    name = calculator.clean_name(d.filename) or "download"
    plain = re.sub(r"[^A-Za-z0-9._ ()-]", "_", name) or "download"
    return Response(d.data, media_type=d.media_type,
                    headers={"Content-Disposition": f"attachment; filename=\"{plain}\"; filename*=UTF-8''{quote(name, safe='')}"})


def at_start():
    """The fabric list's rows from before F2 given their uploads, and the tracker's entries copied to the desk (once each).
    A start-up placing that fails never stops the start: it is in the error log, and tried again on the next upload kept or
    the brain's next run (calculator.start_placing; GETs never place anything)."""
    if not calculator.start_placing():
        print("RightPrice: the Calculator's first placing failed (in the error log): tried again on the next upload or brain run", file=sys.stderr)
    from rules import quote_history             # part F2.5: the quotes from before quote history, kept once (idempotent)
    quote_history.backfill()


async def _sheet(file):
    data = await file.read(UPLOAD_LIMIT + 1)
    if len(data) > UPLOAD_LIMIT:
        raise common.Refused(413, "A quote sheet is a small file: this one is over 10 MB.")
    return data


def _form_terms(form):
    return {k: form.get(k) for k in ("freight_included", "gst_included", "gst_pct", "per_kg", "mill", "plant", "sha256", "mapping", "remap", "template")
            if form.get(k) is not None}


def _shown(request):
    """The feature switch (GP, 3 Dec 2026): the Negotiation desk, Mills, What-if, Uploads and Plan purchases are shown to admins
    first (calculator.feature_for); refused to anyone else until an admin shows them to everyone."""
    calculator.feature_or_403(request.headers if request is not None else {})


@router.get("/api/calculator")
def calculator_view(request: Request = None):
    feature = calculator.feature_for(request.headers if request is not None else {})
    v = calculator.view()
    if not feature["shown"]:            # Right cost's tiles stay; the mills, uploads and templates wait for the switch
        v = dict(v, mills=[], uploads=[], rate_cards=[], mappings=[])
    return dict(v, feature=feature)


@router.get("/api/calculator/template")
def calculator_template():
    return _file(calculator.template())


@router.get("/api/calculator/uploads/{upload_id}/file")
def calculator_upload_file(upload_id: int, request: Request = None):
    _shown(request)
    return _file(calculator.upload_file(upload_id))


@router.post("/api/calculator/check")
async def calculator_check(request: Request, file: UploadFile = File(...)):
    data, form = await _sheet(file), await request.form()
    return await asyncio.to_thread(calculator.check, file.filename, data, _form_terms(form), _who(request))


@router.post("/api/calculator/upload")
async def calculator_upload(request: Request, file: UploadFile = File(...)):
    data, form = await _sheet(file), await request.form()
    from rules import quote_job        # I9: only the complete, costed lines, as the caller's own (no screen calls it now)
    return await asyncio.to_thread(quote_job.keep_passed, file.filename, data, _form_terms(form), _who(request))


@router.post("/api/calculator/download")
def calculator_download(payload: dict = Body(default={}), request: Request = None):
    if (payload or {}).get("kind") in ("mills", "whatif", "desk"):
        _shown(request)
    return _file(calculator.download(payload))


@router.post("/api/calculator/whatif")
def calculator_whatif(payload: dict = Body(default={}), request: Request = None):
    _shown(request)
    return calculator.whatif(payload)


# ---- part F2 stage two (iFactory v2, GP 3 Dec 2026): the reference indexes of the What-if's step 5, the mill's own cost
# break-up on a fabric's page, the conversion price by construction on Mills (rules/whatif.py)
@router.get("/api/calculator/indexes")
def calculator_indexes(request: Request = None):
    _shown(request)
    from rules import whatif
    return whatif.indexes_view()


@router.post("/api/calculator/indexes")
def calculator_index_add(payload: dict = Body(...), request: Request = None):
    _shown(request)
    from rules import whatif
    return whatif.index_add(payload, who=_who(request))


@router.post("/api/calculator/indexes/reading")
def calculator_index_reading(payload: dict = Body(...), request: Request = None):
    _shown(request)
    from rules import whatif
    return whatif.reading_add(payload, who=_who(request))


@router.post("/api/calculator/indexes/reading/remove")
def calculator_index_reading_remove(payload: dict = Body(...), request: Request = None):
    _shown(request)
    from rules import whatif
    return whatif.reading_remove(payload, who=_who(request))


@router.get("/api/calculator/breakup")
def calculator_breakup(key: str = "", request: Request = None):
    _shown(request)
    from rules import whatif
    return whatif.breakup_view(key)


@router.post("/api/calculator/breakup")
def calculator_breakup_save(payload: dict = Body(...), request: Request = None):
    _shown(request)
    from rules import whatif
    return whatif.breakup_save(payload, who=_who(request))


@router.get("/api/calculator/conversion")
def calculator_conversion(request: Request = None):
    _shown(request)
    return calculator.conversion()


@router.post("/api/calculator/clear")
def calculator_clear(payload: dict = Body(...), request: Request = None):
    # an admin's alone (do:clear_uploads), and refused while user roles are off: then anyone could (as the purge)
    if not access.enforced():
        raise common.Refused(403, CLEAR_ROLES_OFF)
    return calculator.clear(payload, who=_who(request))


@router.get("/api/calculator/clear/backups")
def calculator_clear_backups(request: Request = None):
    if not access.enforced():
        raise common.Refused(403, CLEAR_ROLES_OFF)
    return calculator.clear_backups()


@router.get("/api/calculator/clear/backups/{backup_id}")
def calculator_clear_backup_file(backup_id: int, request: Request = None):
    if not access.enforced():
        raise common.Refused(403, CLEAR_ROLES_OFF)
    return _file(calculator.clear_backup_file(backup_id))


@router.get("/api/calculator/settings")
def calculator_settings_view():
    return calculator.settings_view()


@router.post("/api/calculator/settings")
def calculator_settings_change(payload: dict = Body(...), request: Request = None):
    # an admin's alone (do:calculator_settings), and refused while user roles are off (as the other admin settings)
    if not access.enforced():
        raise common.Refused(403, SETTINGS_ROLES_OFF)
    return calculator.settings_change(payload, who=_who(request))


@router.get("/api/desk")
def desk_view(request: Request = None):
    _shown(request)
    return desk.view()


@router.get("/api/desk/log")
def desk_log(id: str = "", request: Request = None):
    _shown(request)
    return desk.log(id or None)


@router.post("/api/desk/change")
def desk_change(payload: dict = Body(...), request: Request = None):
    _shown(request)
    return desk.change(payload, who=_who(request))


@router.post("/api/desk/draft")
def desk_draft(payload: dict = Body(...), request: Request = None):
    _shown(request)
    return desk.draft(payload)


@router.post("/api/desk/agree")
def desk_agree(payload: dict = Body(...), request: Request = None):
    # an admin's alone (do:agree), and refused while user roles are off (GP: only an admin marks Agreed)
    if not access.enforced():
        raise common.Refused(403, desk.AGREE_ROLES_OFF)
    return desk.agree(payload, who=_who(request))


@router.get("/api/plan")
def plan_view(request: Request = None):
    _shown(request)
    return desk.plan_view()


@router.get("/api/plan/download")
def plan_download(request: Request = None):
    _shown(request)
    return _file(desk.plan_download())
