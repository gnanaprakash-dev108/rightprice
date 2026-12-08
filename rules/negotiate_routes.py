"""Part F2.5's addresses and assistant tools (GP, 4 Dec 2026): the walk-away price (rules/walkaway.py), the meeting sheet
per mill (rules/meeting.py), quote history and re-quote (rules/quote_history.py), and clubbing orders to the next band
(rules/club.py). One part (foundation/parts.py): server.py includes it with one line, mcp_server.py adds its tools with
one. Each address waits for the Calculator's feature switch (admins first, calculator.feature_or_403), as the Negotiation
desk does. The settings it reads (re-quote after N days, the re-quote band) are the Calculator's, changed on Uploads >
Settings by an admin (POST /api/calculator/settings)."""
from fastapi import Body, Request

from foundation.parts import Router
from rules import calculator, calculator_routes

router = Router("Negotiation F2.5")
READS = ("GET /api/walkaway", "GET /api/meeting", "GET /api/meeting/mills", "GET /api/meeting/download", "GET /api/quotes/history",
         "GET /api/quotes/requote", "GET /api/club")


def _shown(request):
    calculator.feature_or_403(request.headers if request is not None else {})


def install(app):
    """What Right cost's pages read (the desk, fabric and supplier pages, and the pages #meeting and #club: web/pages/rightcost-desk.js,
    rightcost-item.js, rightcost-shared.js, rightcost-meeting.js and rightcost-club.js, which load the drop-down lists first as every page does), so the check that access.PAGE_USES is
    what each page's code calls holds. The agreed prices' POST is a change (do:record_steps), not a read: not listed."""
    from rules import access
    uses = access.PAGE_USES.setdefault("page:rightcost", [])
    for r in READS + ("GET /api/meta",):
        if r not in uses:
            uses.append(r)


@router.get("/api/walkaway", "page:rightcost")
def walkaway_view(mill: str = "", code: str = "", key: str = "", request: Request = None):
    _shown(request)
    from rules import walkaway
    return walkaway.view(mill, code, key)


@router.get("/api/meeting/mills", "page:rightcost")
def meeting_mills(request: Request = None):
    _shown(request)
    from rules import meeting
    return {"mills": meeting.mills_view()}


@router.get("/api/meeting", "page:rightcost")
def meeting_view(mill: str = "", request: Request = None):
    _shown(request)
    from rules import meeting
    return meeting.sheet(mill)


@router.get("/api/meeting/download", "page:rightcost")
def meeting_download(mill: str = "", request: Request = None):
    _shown(request)
    from rules import meeting
    return calculator_routes._file(meeting.download(mill))


@router.post("/api/meeting/agreed", "do:record_steps")
def meeting_agreed(payload: dict = Body(default={}), request: Request = None):
    _shown(request)
    from rules import meeting
    return meeting.agreed(payload, who=calculator_routes._who(request))


@router.get("/api/quotes/history", "page:rightcost")
def quotes_history(code: str = "", request: Request = None):
    _shown(request)
    from rules import quote_history
    return quote_history.history_view(code)


@router.get("/api/quotes/requote", "page:rightcost")
def quotes_requote(mill: str = "", request: Request = None):
    _shown(request)
    from rules import quote_history
    return quote_history.requote_view(mill)


@router.get("/api/club", "page:rightcost")
def club_view(group: str = "", mill: str = "", request: Request = None):
    _shown(request)
    from rules import club
    return club.view(group, mill)


def tools(tool, assistant):
    """The assistant's tools of part F2.5, each mirroring one address (docs/adr/0017)."""
    from rules import club, meeting, quote_history, walkaway

    @tool(mirrors="GET /api/walkaway")
    def walkaway_prices(mill: str = "", code: str = "", key: str = "") -> dict:
        """The counter ladder of each fabric in negotiation (each mill's latest quote of each code), as the Negotiation desk,
        the fabric's Negotiation tab and the meeting sheet show it: opening (the tool's counter), aim (should-cost plus a fair
        margin: the top of the range against should-cost) and walk-away (the best price another mill quotes for the same code
        or Items group, on the same footing, never below the should-cost; naming that mill and quote; with no other mill, the
        top of the usual range). None is above the mill's own quote. Rs a metre, delivered, before GST. Filter by mill, code,
        or one row's key ("Fabric list|<id>"). A fabric whose should-cost is not to be relied on has no ladder, and says why.
        Read only."""
        return walkaway.view(mill, code, key)

    @tool(mirrors="GET /api/meeting/mills")
    def meeting_sheet_mills() -> dict:
        """The mills with a quote in Right cost, each with how many fabrics: the meeting sheets there are. Read only."""
        return {"mills": meeting.mills_view()}

    @tool(mirrors="GET /api/meeting")
    def meeting_sheet(mill: str) -> dict:
        """One mill's meeting sheet: each of its fabrics (latest quote of each code), the most rupees above the range first,
        with the quote, should-cost + freight, the gap, the counter ladder (opening, aim, walk-away and what it rests on), the
        asks (cost lines to question: where the mill's own break-up is above ours, else our largest lines), and the agreed price
        if one is recorded; sure and unsure rupees above the range apart; and the sheet's stamp, which meeting_agreed_prices
        needs. Read only."""
        return meeting.sheet(mill)

    @tool(mirrors="POST /api/meeting/agreed", writes=True)
    def meeting_agreed_prices(mill: str, stamp: str, prices: dict, date: str = "", note: str = "") -> dict:
        """Keep the prices agreed at a meeting with a mill, as typed back on its meeting sheet: prices is {row key: Rs a metre}
        (the keys of meeting_sheet's rows); date the meeting's (blank: today); stamp the sheet's (refused when the desk or the
        tracker changed since: read the sheet again and tell the person). Each becomes an Agreed step in the negotiation tracker
        (with the mill's quote as its first step when none is recorded) and a line on the Negotiation desk row's history (its
        step moves to Confirm), in one transaction. THIS CHANGES WHAT EVERYONE SEES; the person must confirm each price.
        Recorded as "AI assistant"."""
        out = meeting.agreed({"mill": mill, "stamp": stamp, "prices": prices, "date": date or None, "note": note}, who=assistant())
        return dict(out, recorded_as=assistant())

    @tool(mirrors="GET /api/quotes/history")
    def quote_history_of(code: str) -> dict:
        """Every quote of a fabric code, every mill, the newest first (kept after Clear too, with its figures then): the day,
        the price on GP's terms and as written, the metres, the upload, should-cost + freight and the gap; each mill's latest
        marked, with its re-quote flag and the reasons in words. Read only."""
        return quote_history.history_view(code)

    @tool(mirrors="GET /api/quotes/requote")
    def quotes_to_requote(mill: str = "") -> dict:
        """Each mill's latest quote of each code, those to re-quote first: older than the setting (90 days by default), or the
        yarn rates it rests on (RightPrice's own dated rates of its warp and weft) or a published index moved beyond the band
        (3% by default) since its date, with the rupees a metre that move is worth (the index clause's rule). Read only."""
        return quote_history.requote_view(mill)

    @tool(mirrors="GET /api/club")
    def club_orders(group: str = "", mill: str = "") -> dict:
        """Fabrics of one Items group from one mill whose metres together reach a better quantity band (the rate master's order
        size, or the mill's rate card band): which codes to club, each code's band alone and together, and the saving a metre
        and in rupees (the upcharge is on conversion only); sure and unsure rupees apart. Filter by Items group or mill. Read only."""
        return club.view(group, mill)

    return [walkaway_prices, meeting_sheet_mills, meeting_sheet, meeting_agreed_prices, quote_history_of, quotes_to_requote, club_orders]
