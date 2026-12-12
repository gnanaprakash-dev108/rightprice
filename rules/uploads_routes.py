"""The Uploads page's and Bulk upload's addresses (IA v3 part H, BE-Uploads), in a module of their own as part F0 asks of a part
(docs/adr/0017): server.py puts them on the app with one line, mcp_server.py the AI assistant's read-only tools with one line.

    GET  /api/uploads                     the list (anyone let in: each person their own uploads, an admin everyone's)
    GET  /api/uploads/working             whether one of yours is In Progress (the Uploads icon's ring)
    GET  /api/uploads/{batch}             one batch, line by line (the side panel)
    GET  /api/uploads/{batch}/failed-rows a quote batch's failed rows, an Excel in the file's layout with a Reason column
    POST /api/uploads/quotes/read         Bulk upload: the file read when dropped (layout, mill, the column form); keeps nothing
    POST /api/uploads/quotes              Bulk upload's Check the file: the batch, costed in the background
    POST /api/uploads/{batch}/import      Import (the uploader or an admin)
    POST /api/uploads/{batch}/discard     Discard (the uploader or an admin)

Dropping a file, checking it, Import and Discard need do:upload, as Right cost's upload does today."""
import asyncio

from fastapi import File, Request, UploadFile

from foundation.parts import Router
from rules import access, quote_job, uploads

router = Router("Uploads")
MEMBER = access.MEMBER
NOT_MIRRORED = {
    "POST /api/uploads/quotes/read": "Bulk upload reads a file dropped on the screen to know its layout and columns; the assistant's "
                                     "calculator_upload keeps a quote file at once (GP's answer 47)",
    "POST /api/uploads/quotes": "Bulk upload's background check of a file dropped on the screen; the assistant's calculator_upload keeps a "
                                "quote file at once (GP's answer 47), and uploads_log and upload_batch show every batch",
    "POST /api/uploads/{batch}/import": "Import of a batch checked on Bulk upload is the person's step on the screen (its file was dropped "
                                        "there); calculator_upload keeps a file at once",
    "POST /api/uploads/{batch}/discard": "Discard of a batch checked on Bulk upload is the person's step on the screen",
}


def _who(request):
    # as server._who: the signed-in person, as the permission check reads them
    return access.identity(request.headers)["email"][:120] if request is not None else ""


def _headers(request):
    return request.headers if request is not None else {}


async def _file(file):
    return await file.read(quote_job.LIMIT + 1)        # never more than a quote sheet may be: a larger file is refused unread


@router.get("/api/uploads", MEMBER)
def uploads_list(request: Request = None):
    quote_job.tend()                                    # stopped jobs taken up, holds ended (as the purchase-file jobs from their lists)
    return uploads.page(dict(request.query_params) if request is not None else {}, _headers(request))


@router.get("/api/uploads/working", MEMBER)
def uploads_working(request: Request = None):
    quote_job.tend()
    return uploads.working_mine(_headers(request))


@router.get("/api/uploads/{batch}", MEMBER)
def uploads_batch(batch: str, offset: int = 0, limit: int = 500, request: Request = None):
    quote_job.tend()
    return uploads.batch(batch, _headers(request), offset=offset, limit=limit)


@router.get("/api/uploads/{batch}/failed-rows", MEMBER)
def uploads_failed_rows(batch: str, request: Request = None):
    from rules import table_tool
    return table_tool.respond(quote_job.failed_download(batch, _headers(request)))


@router.post("/api/uploads/quotes/read", "do:upload")
async def uploads_quotes_read(request: Request, file: UploadFile = File(...)):
    data, form = await _file(file), await request.form()
    return await asyncio.to_thread(quote_job.read_on_drop, file.filename, data, dict(form), _who(request))


@router.post("/api/uploads/quotes", "do:upload")
async def uploads_quotes_check(request: Request, file: UploadFile = File(...)):
    data, form = await _file(file), await request.form()
    return await asyncio.to_thread(quote_job.start, file.filename, data, dict(form), _who(request))


@router.post("/api/uploads/{batch}/import", "do:upload")
def uploads_import(batch: str, request: Request = None):
    return quote_job.import_batch(batch, _headers(request), _who(request))


@router.post("/api/uploads/{batch}/discard", "do:upload")
def uploads_discard(batch: str, request: Request = None):
    return quote_job.discard(batch, _headers(request), _who(request))


def tools(tool, assistant):
    """The AI assistant's read-only tools for the Uploads page (docs/adr/0017), and why the screen's steps have none."""
    import sys
    ms = sys.modules.get(getattr(tool, "__module__", ""))           # mcp_server, whose tool() this is
    if ms is not None and hasattr(ms, "NOT_MIRRORED"):
        for k, v in NOT_MIRRORED.items():
            ms.NOT_MIRRORED.setdefault(k, v)

    @tool(mirrors="GET /api/uploads")
    def uploads_log(q: str = "", object: str = "", status: str = "", offset: int = 0, limit: int = 50, uploaded_by: str = "") -> dict:
        """The Uploads page: every file brought in (Right cost quotes, Fabric list, Cost template, Purchase file, Fab library,
        Mill cost sheet, Yarn prices, Blend yarn template, Freight charges, Exchange rates), newest first, each a batch (U-0001
        on) with its status (Queued, In Progress, Ready to import, Completed, Validation Failed, Expired, Discarded), file name,
        object, when it was brought in and completed (UTC and India time), Records Processed (done | total) and Summary
        (failed | passed); a Right cost quotes file's lines that pass are added at once (Added, Partly added, Not added).
        Through Claude's sign-in a person sees their own uploads (whoever sees everyone's: everyone's, each with owner_email
        and owner_name). q: a batch ID or file name; object, status: one value each; uploaded_by (whoever sees everyone's
        only): "Mine", "Nobody's", or a person's e-mail. Read only."""
        return uploads.page({"q": q, "object": object, "status": status, "offset": offset, "limit": limit, "uploaded_by": uploaded_by})

    @tool(mirrors="GET /api/uploads/{batch}")
    def upload_batch(batch: str, offset: int = 0, limit: int = 200) -> dict:
        """One upload batch line by line, as the Uploads page's side panel shows it: the file, the object, "86 of 86 lines ·
        84 costed · 1 not costed · 1 left out" (a Right cost quotes file: "9 lines · 2 not added · 7 added to Right cost"),
        and each line (its row, fabric code, should-cost Rs/m, status: Added, Not added: why in plain words, Already in your
        Right cost). batch: its ID, e.g. U-0007. Read only: Import and Discard are the person's steps on the screen (Import
        only for an older batch still Ready to import)."""
        return uploads.batch(batch, offset=offset, limit=limit)
