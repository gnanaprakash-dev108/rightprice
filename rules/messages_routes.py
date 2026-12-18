"""Messages between people, its addresses (BE-Messages, GP 18 Dec 2026). The rules are rules/messages.py; the screens
(FE-Messages, the fabric page's "Messages on this line") call these.

    GET    /api/messages?box=inbox|sent&before=<id>&limit=50    {messages, unread, more}
    GET    /api/messages/line/{line_key}                       {messages, can_post} (403: the person cannot see the line)
    GET    /api/messages/people?line=<line_key>                {people: [{email, name, role, initials, can_see}], everyone}
    POST   /api/messages                                       {to, everyone, line, text, table, reply_to} -> the message
    POST   /api/messages/read                                  {ids} -> {unread}
    DELETE /api/messages/{id}                                  Admin's (do:delete_forever) -> {ok}
    GET    /api/messages/{id}/yarn?month=YYYY-MM               Admin's (do:edit_rates): the preview
    POST   /api/messages/{id}/yarn                             Admin's (do:edit_rates) {month, rows} -> {saved, added, version}

Reading and sending need only to be let in (each person's own messages); who sees what is the rules'. A refusal answers
{"error": <plain words>, "detail": <the same>} with its status. Answers are never kept by the service worker (no-store)."""
import anyio
from fastapi import Request
from fastapi.responses import JSONResponse

from foundation.parts import Router
from rules import access, common, messages

router = Router("Messages")
EVERYONE = access.MEMBER


def _answer(fn, *a):
    try:
        out = fn(*a)
    except common.Refused as e:
        return JSONResponse({"error": e.detail, "detail": e.detail}, status_code=e.status_code, headers={"Cache-Control": "no-store"})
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


@router.get("/api/messages", EVERYONE)
def inbox(request: Request, box: str = "inbox", before: str = "", limit: str = ""):
    return _answer(messages.box, request.headers, box, before or None, limit or messages.PAGE)


@router.get("/api/messages/people", EVERYONE)
def people(request: Request, line: str = ""):
    return _answer(messages.people, request.headers, line or None)


@router.get("/api/messages/line/{line_key}", EVERYONE)
def line_box(request: Request, line_key: str):
    return _answer(messages.line_box, request.headers, line_key)


@router.post("/api/messages", EVERYONE)
async def send(request: Request):
    return await _off_loop(messages.send, request.headers, await _body(request))


@router.post("/api/messages/read", EVERYONE)
async def read(request: Request):
    return await _off_loop(messages.mark_read, request.headers, await _body(request))


@router.delete("/api/messages/{message_id}", "do:delete_forever")
def delete(request: Request, message_id: str):
    return _answer(messages.delete, request.headers, message_id)


@router.get("/api/messages/{message_id}/yarn", "do:edit_rates")
def yarn_preview(request: Request, message_id: str, month: str = ""):
    return _answer(messages.yarn_preview, request.headers, message_id, month or None)


@router.post("/api/messages/{message_id}/yarn", "do:edit_rates")
async def yarn_apply(request: Request, message_id: str):
    return await _off_loop(messages.yarn_apply, request.headers, message_id, await _body(request))


NOT_MIRRORED = {
    "DELETE /api/messages/{message_id}": "Delete forever of a message, an Admin's one click on the Messages list (GP, 16 Dec 2026); "
                                         "no tool until GP asks for one",
    "GET /api/messages/{message_id}/yarn": "the Apply to Yarn prices dialog's preview of a message's table, an Admin's on the screen",
    "POST /api/messages/{message_id}/yarn": "Apply to Yarn prices from a message, an Admin's ticks and Save on the screen (never by "
                                            "itself); a rate change, so no tool until GP asks for one",
}


def tools(tool, assistant):
    """No AI assistant tool: messages are between the people signed in on the screens (a question for GP)."""
    import sys
    ms = sys.modules.get(getattr(tool, "__module__", ""))
    if ms is not None and hasattr(ms, "NOT_MIRRORED"):
        for k, v in NOT_MIRRORED.items():
            ms.NOT_MIRRORED.setdefault(k, v)
