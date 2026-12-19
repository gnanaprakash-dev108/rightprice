"""RightPrice as an MCP server, so an AI assistant (Claude Desktop, for one) can use it.

Two ways in, the same tools:
- On the web app at /mcp (streamable HTTP). Off unless the app setting RIGHTPRICE_MCP_TOKEN is set (24 characters or
  more); every request must carry "Authorization: Bearer <that token>". server.py does the token check and the mount.
- On a laptop: `python mcp_server.py` (stdio), working on that machine's own data folder.

The tools call the same rule functions the screens' addresses call (rules/), so an assistant sees the buyer's figures,
never a second version, and every change it makes goes through the same checks and refusals as on the screen.

GP's decision, 27 Nov 2026: "if I ask something through the MCP connector it should execute everything including the
admin role". The token is an admin key: its fixed role, "AI assistant" (rules/access.py ASSISTANT_ALLOWED), holds the
Admin role's permissions. So there is a tool for every change an Admin can make in the app: rate tables, cotton prices,
Bring in prices, dated yarn rates (stage 5), purchase files and Fab group merges (stage 2), the PLM fabric code list to the
Fab library (GP, 28 Nov 2026), uploads to the fabric list and
removing its rows, mill cost sheets and their drafts, quote alerts seen, tracker steps, drafts to mills, and users and
roles. Two things stay with a person (GP, 28 Nov 2026): switching off an admin or taking Admin away (rules/access.py
change_person), and bringing in prices from a price service, which takes the service's key, and a key is never given in a
chat (NOT_MIRRORED below). The price-service card is not on the screen now (Bring in prices > API: Coming soon).
Every change is recorded as "AI assistant" (or, through Claude's own sign-in, BE-Connect, as "<the person> via Claude",
with only that person's role: rules/access.py assistant_caller) where the screens record
the signed-in person (rate versions, list rows added or removed, cost sheet rows, alerts seen, tracker steps, the users'
change record). Every tool that changes shared data is marked as writing and destructive, so a client asks the person
before it runs, and its description says what it changes and that the person must confirm. A tool that changes a rate
says the rule that holds for it: only when the person explicitly asks for that change, saying the old and new figure first.

Adding a tool for a new address (a later stage's upload, merge or dated rate), in four steps:
1. The address is in rules/access.py ROUTES with its permission (check_server.py fails until it is).
2. Here, a function that calls the rule function the web route calls, with the same payload, passing who=caller_name()
   where the route passes the signed-in person (`_who(request)`). Decorate it @tool(mirrors="POST /api/<address>")
   and add writes=True if it changes anything. A file the person gives comes as base64 with its name: _file_bytes().
   A refusal (rules.common.Refused) comes back to the assistant as {"error": <its words>} by itself.
3. Its docstring says what it changes, for whom, and that the person must confirm first, as the others do.
4. Add a line for it in check_server.py's assistant section (assistant_checks): call it through /mcp and compare what
   it stored with what the web route stores. check_server.py fails while an address that needs an action permission
   (do:...) has no tool mirroring it, unless NOT_MIRRORED below says why.
"""
import base64
import datetime as dt
import functools
import hmac
import math
import os
import re

import anyio
from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

from foundation import clock

TOKEN_ENV = "RIGHTPRICE_MCP_TOKEN"
ASSISTANT = "AI assistant"          # how every change made through these tools is recorded (rules/access.py ASSISTANT)
MAX_FILE_MB = 25
# the largest request /mcp takes: a file of MAX_FILE_MB as base64 (4 bytes for every 3) plus 1 MiB for the rest of the
# request. The mcp package's own limit is 4 MiB (max_request_body_size of streamable_http_app), which refused GP's year of
# purchase files and his PLM list well under MAX_FILE_MB (28 Nov 2026); server.py passes this to it instead, and refuses
# a larger request before reading its body, saying the limit.
MAX_REQUEST_BYTES = MAX_FILE_MB * 1024 * 1024 * 4 // 3 + 1024 * 1024
# rule 2 (never change a rate unless GP asks), as every tool that changes the rate master says it
RATE_RULE = ("RULE: change a rate only when the person has explicitly asked for this change. Before calling, tell them each "
             "figure you will change, the old figure and the new one, and get their yes. Never change a rate to make a costing "
             "match a price, and never on your own initiative.")

FORECAST_RULE_TEXT = ("A forecast never changes a rate or a verdict. Today's should-cost follows each fibre's scope in the forecast's "
                      "Settings only where the scope holds a price in rupees a kilo (our mills' or a price site's), else the "
                      "rate master's rate; the rate master is never changed. "
                      "Say so when you quote a forecast, with the model used (or 'price stays as today') and its interval.")

mcp = MCPServer(
    "RightPrice", version="2",
    instructions=(
        "RightPrice works out what a woven fabric should cost ex-mill, in rupees per metre, and compares it with a mill's "
        "quote or a purchase-order price, to prepare a fabric buyer for negotiation with the mill. Money is in Indian rupees; "
        "quantities in metres. Verdicts: 'Push' = priced above the range against should-cost for that fabric type (a band of percentages round should-cost); 'Fair' = inside it; "
        "'Below' = under it; 'Ask break-up' = the tool is unsure of this fabric (placeholder rates or a poorly fitted type), "
        "so do not quote a target on it ('Ask break-up, above range' = it also looks high: ask for the break-up); 'Check quote' = more than "
        "30% under should-cost, probably a mistake; 'Not costed' / 'No price' = nothing to judge yet. "
        "TWO KINDS OF PRICE: a fabric-list row carries the price on the mill's sheet; the negotiation tracker may hold a newer price "
        "(the mill's latest, our counter, or the agreed price). fabric_brief and supplier_summary follow the tracker and are the ones to "
        "answer from for 'where do we stand' and 'how much is at stake with this mill'. find_fabrics and negotiation_pack show the sheet's "
        "price and say, per row, what the tracker holds: never quote their rupee totals for a fabric the tracker has moved or agreed. "
        "A fabric that repeats another order (repeats_order_of) is the same order: do not count it twice. "
        "Never net savings against overcharges. Rates marked Placeholder have no data behind them: say so when a figure rests "
        "on them. Use find_fabrics to get a fabric's key before fabric_brief, tracker_steps or record_tracker_step. "
        "WITH RIGHTPRICE'S FIXED KEY THIS CONNECTION HOLDS AN ADMIN'S PERMISSIONS: it can change rates, the fabric list, mill cost sheets, "
        "alerts, the tracker and who may use RightPrice, for everyone; signed in through Claude's connector it holds the signed-in "
        "person's role, and lists only the tools that role may use. Every tool that changes something is marked as such; before calling one, tell the "
        "person exactly what will change and get their yes. NEVER CHANGE A RATE (edit_rate_table, add_cotton_price, intake_add_rows, "
        "apply_cost_sheet_drafts, and the dated yarn rates: add_dated_rate, remove_dated_rate, load_market_dated_rates, "
        "intake_add_dated_rates, yarn_backfill_save) unless the person has explicitly asked for that change, and state the old and the new figure first; "
        "never change a rate to make a costing match a price. Every change is recorded as \"AI assistant\" (the fixed key) or as "
        "\"<the person> via Claude\" (Claude's sign-in). "
        "Never ask for or take a key or password in this chat (not in a web address either): prices from a price service, which "
        "needs its key, are not brought in here; the price-service card is Coming soon, not on the screen now."))


MIRRORS = {}        # each tool and the screen's address it mirrors: its permission is that address's (rules/access.py)
# the addresses that need an action permission (do:...) and have no tool of their own here, and why. check_server.py
# fails on any other such address without a tool, so a later stage's new action reaches the assistant too.
NOT_MIRRORED = {
    # GP, 15-16 Dec 2026: an Admin deletes forever with one click on the screens; no tool until GP asks for one (a question for GP)
    # GP, 17 Dec 2026: the exchange rates are fetched by the app; its two switches and Fetch now are an Admin's clicks on the
    # screen (Market prices > Exchange rates > Bring in exchange rates); exchange_rates_daily reads what they did
    "POST /api/fx-daily/settings": "the two switches (fetch every working day, the 7 AM notification), an Admin's on the screen",
    "POST /api/fx-daily/fetch": "Fetch now, an Admin's click on the screen; the app fetches by itself every working day",
    # GP, 17 Dec 2026 (stage 3): Cotton > Bring in prices' sites; the switches, Read now and a reading's OK are an Admin's clicks
    "POST /api/cotton-sites/switch": "a cotton price site's on/off switch, an Admin's on the screen (Cotton prices > Bring in prices)",
    "POST /api/cotton-sites/read": "Read now, an Admin's click on the screen; the app reads a site switched on by itself every day",
    "POST /api/cotton-sites/decide": "a site's reading kept or discarded: a person's OK on the screen, never the assistant's",
    # GP, 17 Dec 2026 (stage 4): Yarn prices' mill sheets, From the web and Suggestions are a person's on the screen (Market prices >
    # Yarn prices); a web price reaches a costing only by a person's Keep, never by itself; a tool of their own waits for GP's word
    "GET /api/yarn-upload-targets": "the sheets a yarn prices file can go into, for the screen's Upload (Bring in prices)",
    "POST /api/yarn-sheets": "+ Create new: a mill's yarn sheet, an Admin's click on the screen (Market prices > Yarn prices > In-house)",
    "POST /api/yarn-sheets/{sheet_id}/{month}": "one Save of a mill's sheet for a month, typed in the table on the screen",
    "POST /api/yarn-sheets/{sheet_id}/{month}/upload": "a mill's yarn prices file brought in on the screen (Bring in prices > Upload)",
    "POST /api/yarn-suggestions/keep": "a web price kept into a mill's sheet: a person's Keep on the screen (Suggestions), never the assistant's",
    "POST /api/yarn-web/keep": "a web site's reading kept: a person's OK on the screen (Bring in prices > Web sites), never the assistant's",
    "POST /api/yarn-web/skip": "a web site's reading skipped: a person's click on the screen (Bring in prices > Web sites)",
    "POST /api/yarn-web/sites": "a web address added, an Admin's on the screen (Bring in prices > Web sites)",
    "POST /api/yarn-web/sites/switch": "a yarn price site's on/off switch, an Admin's on the screen (Bring in prices > Web sites)",
    "POST /api/delete-forever": "Delete forever (Admin's alone, GP 15-16 Dec 2026) is a click on the screens; no assistant tool deletes for good",
    # Yarn prices by month (GP, 14 Dec 2026): the month's table is edited, migrated and uploaded on the screen; the dated rate tools
    # (add_dated_rate, dated_rates) and yarn_master read and set the same figures. A tool of their own waits for GP's word.
    "POST /api/yarn-prices/{month}": "one Save of a month's yarn prices, typed in the table on the screen (Market prices > Yarn prices)",
    "POST /api/yarn-prices/{month}/migrate": "a month's yarn prices copied from another month, on the screen's Migrate popup",
    "POST /api/yarn-prices/{month}/upload": "a month's yarn prices file (the page's template) brought in on the screen",
    "POST /api/yarn-list/upload": "a yarn list file GP brings in on the screen (Market prices > Yarn prices > Edit, Bring in a yarn list; 12 Dec 2026)",
    "POST /api/lists/yarn-prices/download": "Yarn prices as the screen shows it, sent by the page and given back as a CSV or Excel file; yarn_master gives the yarns",
    "GET /api/meeting/download": "a mill's meeting sheet as an Excel file, to download on the screen; meeting_sheet gives the same figures",
    "GET /api/calculator/clear/backups": "the backups of uploads cleared, for an admin to download on the screen; calculator_clear says the backup it kept",
    "GET /api/calculator/clear/backups/{backup_id}": "a backup (a .zip of CSV files) of the rows cleared, a file for an admin to download",
    "POST /api/save": "the earlier name of POST /api/list/add, which add_fabric_to_list mirrors",
    "DELETE /api/saved/{saved_id}": "removes one list row, as POST /api/list/remove does (remove_fabric_list_rows)",
    "GET /api/forecast/report/download": "the report as Excel, for the screen; yarn_forecast_report gives the same figures",
    "POST /api/intake/api": "bringing in prices from a price service takes the service's key, and a key is never given in a chat "
                            "(GP, 28 Nov 2026): a person does it on the screen (Market prices > Yarn prices > Bring in prices)",
    "POST /api/freight-rates/upload": "the freight template filled in Excel, a file for the screen (Rates and settings > Freight charges); set_freight_rate "
                                      "enters the same rates one by one",
    "GET /api/purchases/purge/backup/{backup_id}": "the backup (a .zip of CSV files) of the rows deleted for good, a file for GP to download; "
                                                    "purge_other_series answers with its address",
    # part F3: the big lists' downloads as shown, files for the screen; the lists' own tools give the same rows
    "GET /api/suppliers/download": "the Supplier list as shown, a CSV or Excel file for the screen; list_suppliers gives the same rows",
    "GET /api/groups/download": "the Fab groups as shown, a CSV or Excel file for the screen; GET /api/groups (the page's list) gives the same rows",
    "GET /api/fab-library/download": "the Fab library as shown, a CSV or Excel file for the screen; find_in_fab_library gives the same codes",
    # part F3-B: the small lists' downloads as shown: the page sends the rows it shows and gets them back as a file; the
    # lists' own tools (negotiation_desk, calculator_overview, meeting_sheet_mills, quote_history_of, yarn_forecast, yarn_scope_prices ...) give the same rows
    "POST /api/lists/rightcost/download": "a Right cost list as the screen shows it (the Negotiation desk, Mills, meeting sheets, quote history), "
                                          "sent by the page and given back as a CSV or Excel file; nothing in it the page did not have",
    "POST /api/lists/uploads/download": "the Uploads page's lists as the screen shows them, sent by the page and given back as a CSV or Excel file",
    "POST /api/lists/forecast/download": "a Yarn forecast list as the screen shows it, sent by the page and given back as a CSV or Excel file",
    # part F3-C: the rows ticked on Purchase lines and the Fab library, sent by the page and given back as a file;
    # purchase_lines and find_in_fab_library give the same rows
    "POST /api/lists/purchase-lines/download": "the Purchase lines ticked on the screen, sent by the page and given back as a CSV or Excel file",
    "POST /api/lists/fab-library/download": "the Fab library codes ticked on the screen, sent by the page and given back as a CSV or Excel file",
    # IA v3 part F: a rate card per mill. The Claude connector's tools for a mill's card come later (GP's spec, "Later, asked
    # one at a time"); until then a card is seen and changed on the screen (Rates and settings > Mill rate card), and every
    # costing tool already says which card it used
    "GET /api/mill-cards": "the Mill picker's cards (later: the Claude connector's tools for a mill's card, GP's spec)",
    "POST /api/mill-cards": "adding a mill's card (later: the Claude connector's tools for a mill's card, GP's spec)",
    "GET /api/mill-cards/{key}": "a mill's card beside Standard (later: the Claude connector's tools for a mill's card, GP's spec)",
    "POST /api/mill-cards/{key}/chip/{chip}": "editing a mill's card (later: the Claude connector's tools for a mill's card, GP's spec)",
    "POST /api/mill-cards/{key}/remove": "removing a mill's card (later: the Claude connector's tools for a mill's card, GP's spec)",
    "GET /api/mill-cards/{key}/versions": "a mill's card's versions (later: the Claude connector's tools for a mill's card, GP's spec)",
    "POST /api/mill-cards/{key}/restore": "going back on a mill's card (later: the Claude connector's tools for a mill's card, GP's spec)",
    "POST /api/freight-rates/default": "Standard rates' default freight, set on the screen (Rates and settings > Freight charges); later with "
                                       "the Claude connector's tools for the mill cards",
    # Dec 11 part D6: the three sheets' one Save each
    "PUT /api/tables": "the assistant saves one table at a time (edit_rate_table)",
    "POST /api/mill-cards/{key}/save": "the assistant's mill-card tools: Later",
    "POST /api/freight-rates/batch": "set_freight_rate adds one rate at a time",
}


def caller_name():
    """The name every change these tools make is recorded under: "AI assistant" for the fixed token (and a laptop's
    stdio), "<name> via Claude" for a person who allowed Claude (rules/access.py assistant_caller, set per request by
    server.py's McpGate)."""
    from rules import access
    return access.assistant_caller()["name"]


def caller_email():
    """The sign-in address of the person Claude acts for, or "" for the fixed token (and a laptop's stdio). Which steps
    are "mine" is told by the name and this address together: two people may share a display name."""
    from rules import access
    who = access.assistant_caller()
    return who["email"] if who["kind"] == "person" else ""


def _recorded():
    """What the answer says about who made the change: the name the database records it under (caller_name)."""
    return caller_name()


def _plain(o):
    """An answer as plain JSON values: numbers from the rate master arrive as numpy types (an int64 would reach the
    assistant as text), a missing figure as NaN (not JSON)."""
    if isinstance(o, dict):
        return {str(k): _plain(v) for k, v in o.items()}
    if isinstance(o, (list, tuple, set, frozenset)):
        return [_plain(v) for v in o]
    if isinstance(o, (dt.datetime, dt.date)) or type(o).__name__ == "Timestamp":
        return o.isoformat()
    if hasattr(o, "item") and not isinstance(o, (str, bytes)):
        o = o.item()
    if isinstance(o, float) and not math.isfinite(o):
        return None
    return o


def _guarded(f, *args, **kwargs):
    """Run a tool: a refusal from the rules, or a store that cannot be reached just now, comes back as its words."""
    import store
    from rules import common
    try:
        return _plain(f(*args, **kwargs))
    except common.Refused as e:
        return {"error": e.detail}
    except store.StoreUnavailable as e:
        return {"error": str(e)}


def _as_caller(caller, f, *args, **kwargs):
    from rules import access
    mark = access.assistant_as(caller)
    try:
        return _guarded(f, *args, **kwargs)
    finally:
        access.assistant_reset(mark)


def tool(*, mirrors, writes=False, destructive=None, outside=False):
    """Register a tool. The app's functions are ordinary blocking ones (the first Right cost answer after a restart takes
    about 20 seconds), so each runs in a worker thread and the web app stays responsive meanwhile. `mirrors` names the
    address of the screens the tool does the work of ("POST /api/negotiations/event"): before it runs, the caller (the AI
    assistant's fixed role, or the person who allowed Claude) must hold that address's permission (rules/access.py
    assistant_refusal), so a tool cannot do more than its address allows. A tool that `writes` is marked so (not read-only, and destructive unless said otherwise), so a client
    asks the person before it runs; `outside` marks a tool that reaches beyond RightPrice (a web page, Claude's API)."""
    def register(f):
        MIRRORS[f.__name__] = mirrors
        f.__doc__ = (f.__doc__ or "").replace("[RATE RULE]", RATE_RULE).replace("[FORECAST RULE]", FORECAST_RULE_TEXT)

        @functools.wraps(f)
        async def run(*args, **kwargs):
            from rules import access
            refused = await anyio.to_thread.run_sync(_refusal, mirrors, access.assistant_caller())
            if refused:
                return {"error": refused}
            # the worker thread acts for the same caller, said outright (not left to contextvars reaching the thread)
            return await anyio.to_thread.run_sync(functools.partial(_as_caller, access.assistant_caller(), f, *args, **kwargs))
        return mcp.tool(annotations=ToolAnnotations(read_only_hint=not writes, destructive_hint=writes if destructive is None else destructive,
                                                    open_world_hint=outside))(run)
    return register


_every_tool = mcp.list_tools


def _refusal(route, caller):
    """Why this caller may not use a tool mirroring `route`, or None: the address's permission (rules/access.py), then the
    Calculator's feature switch (rules/calculator.py feature_refusal), each as the screens decide it."""
    from rules import access, calculator
    mark = access.assistant_as(caller)
    try:
        return access.assistant_refusal(route) or calculator.feature_refusal(route, caller)
    finally:
        access.assistant_reset(mark)


async def _tools_for_caller():
    """tools/list: only the tools the caller may use (BE-Connect: a person through Claude sees their role's tools, with the
    Calculator's switch as their screens have it; the fixed token, every tool). A tool not listed is refused all the same if
    called (tool() above)."""
    from rules import access, calculator
    caller = access.assistant_caller()
    tools = await _every_tool()

    def allowed():
        shown = calculator.feature_shown_to(caller)         # the switch read once for the whole list
        mark = access.assistant_as(caller)
        try:
            return [t for t in tools if access.assistant_refusal(MIRRORS.get(t.name, "")) is None
                    and (shown or MIRRORS.get(t.name, "") not in calculator.FEATURE_ROUTES)]
        finally:
            access.assistant_reset(mark)
    return await anyio.to_thread.run_sync(allowed)       # the switch is a setting in the database: not on the server's own loop


mcp.list_tools = _tools_for_caller          # MCPServer answers tools/list with self.list_tools()


def token():
    """The token the web endpoint asks for, or None when it is switched off (unset, or too short to be a secret)."""
    t = os.environ.get(TOKEN_ENV, "").strip()
    return t if len(t) >= 24 else None


def allowed(header):
    """True when the Authorization header carries the token. Constant-time, so the token cannot be guessed by timing."""
    t = token()
    got = header[7:].strip() if isinstance(header, str) and header[:7].lower() == "bearer " else ""
    return bool(t) and bool(got) and hmac.compare_digest(got.encode(), t.encode())


class _Rules:
    """The business rules the tools use (rules/), and the costing engine. The same functions the screens' requests call."""

    def __init__(self):
        import masters
        from rules import alerts, common, costing, mills, pack, rightcost, supplier, tracker
        from rules import costsheets, dashboard, drafts, fabric_list, mill_cards, rates
        self.masters, self.alerts, self.common, self.costing, self.mills = masters, alerts, common, costing, mills
        self.mill_cards = mill_cards
        self.pack, self.rightcost, self.supplier, self.tracker = pack, rightcost, supplier, tracker
        self.costsheets, self.dashboard, self.drafts, self.fabric_list, self.rates = costsheets, dashboard, drafts, fabric_list, rates
        self.NEGO_KINDS = tracker.NEGO_KINDS


@functools.cache
def _s():
    return _Rules()         # late: the tools run inside the web app, or load the rules once for stdio


def _fail(e):
    """A refusal from the app, as words for the assistant to pass on."""
    return {"error": str(getattr(e, "detail", None) or e)}


def _r2(v):
    return None if v is None else round(float(v), 2)


def _track(key):
    """What the tracker holds on a fabric, in a few words an assistant cannot misread."""
    s = _s()
    rec = s.tracker._negos().get(key)
    if not rec or not rec.get("events"):
        return None
    m = s.tracker.nego_summary(rec)
    return {"status": m["status"], "mill_latest_per_m": m["latest"], "our_counter_per_m": m["counter"], "agreed_per_m": m["agreed"],
            "note": "agreed: closed, nothing left to push" if m["status"] == "Agreed" else "open: the price on this row may be out of date; use fabric_brief"}


def _row(r):
    key = f"{r['source']}|{r.get('id') or r['code']}"
    return {"key": key, "source": r["source"], "code": r["code"], "description": r.get("description"),
            "supplier": r.get("supplier"), "route": r.get("route"), "weave": r.get("weave"), "should_cost_per_m": _r2(r.get("should")),
            "price_per_m": _r2(r.get("price")), "price_is": "paid (purchase order)" if r["source"] == "Purchase orders" else "quoted on the mill's sheet (fabric list)",
            "above_should_cost_pct": _r2(r.get("gap_pct")), "metres": r.get("metres"), "verdict_on_that_price": r.get("band"),
            "rupees_above_should_cost": None if r.get("band") == "Check quote" else r.get("excess"),
            "placeholder_rates_used": r.get("placeholders"), "repeats_order_of": r.get("duplicate_of"),
            # part P1: the one basis (should-cost + freight, against the quote delivered before GST), and where the row stands
            # in the totals (an older quote, replaced by a newer one of the same mill and code, is in no total)
            "should_cost_plus_freight_per_m": _r2(r.get("should_delivered")), "basis": r.get("basis_label"),
            "rupees_above_top_of_range": r.get("above_range_rs"), "older_quote": r.get("replaced_words"), "in_the_totals": r.get("tally"),
            "tracker": _track(key)}


def _find(key):
    rc = _s().rightcost          # H6/H9: a line the person may not see is no fabric with that key
    return next((r for r in rc.costs_for(rc.viewer_now())["rows"] if f"{r['source']}|{r.get('id') or r['code']}" == key), None)


def _fields():
    s = _s()
    L = s.masters.lists(s.common.get_masters())
    typed = ["Fabric code", "Description", "Supplier", "Content", "EPI", "PPI", "Finished width (in)", "Reed space (in)", "Quoted price (Rs/m)", "Order quantity (m)"]
    fields = {name: {"choose_from": list(L[lst])[:400] if lst in L else None, "required": bool(req)} for name, lst, req in s.masters.TEMPLATE_COLUMNS}
    for t in typed:
        fields.setdefault(t, {"choose_from": None, "required": False})
    return fields


@tool(mirrors="GET /api/meta")
def list_choices() -> dict:
    """Every field RightPrice accepts when costing a fabric, with the values to choose from (choose_from is null for a
    field that is typed: a number or free text). Call this before cost_fabric and use field names and values exactly."""
    s = _s()
    return {"fields": _fields(), "example": {k: v for k, v in s.masters.EXAMPLE_ROW.items()},
            "note": "A field left out takes the rate master's default (for example medium shade, order size 3,000 m and above). "
                    "cost_fabric refuses a field name it does not know, so a misspelt field cannot be silently ignored."}


@tool(mirrors="POST /api/cost")
def cost_fabric(choices: dict) -> dict:
    """Work out the should-cost of one fabric, ex-mill, in rupees per metre and per kilo, from its construction.
    `choices` uses the field names and values of list_choices (see its example). Add "Quoted price (Rs/m)" and
    "Order quantity (m)" to get the negotiation brief as well. Nothing is saved."""
    s = _s()
    known = _fields()
    words = _check_choices(choices)
    if words:
        return {"error": words}
    try:
        out = s.costing.cost(dict(choices))
    except Exception as e:
        return _fail(e)
    b = out.get("brief")
    res = {"should_cost_per_m": _r2(out["total_per_m"]), "should_cost_per_kg": _r2(out["per_kg"]), "gsm": _r2(out.get("gsm")),
           "cost_groups_rs_per_m": {x["name"]: _r2(x["amount"]) for x in out.get("buckets", [])},
           "placeholder_rates_used": out.get("placeholders") or [], "warnings": out.get("warnings") or [],
           "costed_on": dict(choices), "rates_card": out.get("rates_card") or "Standard rates", "fields_left_to_default": [k for k, f in known.items() if f["choose_from"] and k not in choices]}
    if b:
        res["brief"] = _brief(b)
    return res


def _brief(b, summ=None):
    out = _brief0(b)
    if summ and summ["status"] == "Agreed":
        out["verdict"] = {"Push": "Agreed above the range against should-cost", "Fair": "Agreed in the range against should-cost", "Below": "Agreed below the range against should-cost",
                          "Ask break-up": "Agreed; the tool is unsure of this fabric"}.get(out["verdict"], out["verdict"])
        out.update(open_at_per_m=None, aim_for_per_m=None, advice="Agreed in the tracker: closed. The verdict says where the agreed price sits against the range against should-cost; there is nothing left to open or aim for.")
    elif summ and summ["status"] == "Open" and b["stance"] == "fair":
        c = summ["counter"]
        out["advice"] = ("The mill's price is now inside the range against should-cost: close it" + (f" at the mill's Rs {b['quote']:,.2f}, which is at or below our counter of Rs {c:,.2f}." if c is not None and b["quote"] <= c + 0.005
                         else f" at or near our counter of Rs {c:,.2f}." if c is not None else "."))
    elif summ and summ["counter"] is not None and b["stance"] == "push":
        c = summ["counter"]
        out.update(open_at_per_m=None, our_counter_per_m=c, advice=f"We have countered at Rs {c:,.2f}: do not open above it." + (
            f" Aim for Rs {c:,.2f} to Rs {b['settle_up_to']:,.2f}." if c <= b["settle_up_to"] else f" That counter is above the top of the range against should-cost (Rs {b['settle_up_to']:,.2f})."))
    return out


def _brief0(b):
    stance = "Check quote" if b["implausible"] else {"push": "Push", "fair": "Fair", "below": "Below", "ask": "Ask break-up"}[b["stance"]]
    return {"verdict": stance, "price_per_m": b["quote"], "should_cost_per_m": b["should"], "price_above_should_cost_per_m": b["gap"],
            "usual_range_per_m": [b["lower"], b["settle_up_to"]], "why_this_range": b["band"]["why"],
            "open_at_per_m": b["open_at"] if b["stance"] == "push" else None, "aim_for_per_m": b["settle_up_to"] if b["stance"] == "push" else None,
            "why_no_target": b["weak"], "caveats": b["caveats"], "quantity_m": b["quantity"],
            "rupees_above_should_cost_on_the_quantity": None if b["implausible"] else b["at_stake"]}


@tool(mirrors="GET /api/costs")
def find_fabrics(search: str = "", mill: str = "", verdict: str = "", source: str = "", limit: int = 20) -> dict:
    """Find costings in Right cost: purchase-order fabrics (price paid) and fabric-list rows (price quoted).
    search: words in the fabric code, description or supplier. mill: a mill's name, any spelling. verdict: Push, Fair,
    Below, Ask break-up, Check quote. source: "Purchase orders" or "Fabric list". Sorted by rupees above should-cost,
    largest first. Returns each fabric's key, needed by the other tools."""
    s = _s()
    d = s.rightcost.costs_for(s.rightcost.viewer_now())        # H6: the person's own quote lines
    rows, words = d["rows"], [w for w in search.lower().split() if w]
    if mill:
        rows = [r for r in rows if r["mill"] == s.mills.mill_key(mill)]
    if source:
        rows = [r for r in rows if r["source"].lower() == source.lower()]
    notes = []
    if mill and not rows:
        notes.append(f"No mill matches '{mill}'. Mills are matched by name whatever the spelling of Ltd or Limited, but not by a misspelt name.")
    if source and source.lower() not in ("purchase orders", "fabric list"):
        notes.append('source must be "Purchase orders" or "Fabric list".')
    if verdict:
        rows = [r for r in rows if str(r.get("band") or "").lower().startswith(verdict.lower())]
        if not any(v.lower().startswith(verdict.lower()) for v in ("Push", "Fair", "Below", "Ask break-up", "Ask break-up, above range", "Check quote", "Not costed", "No price")):
            notes.append("verdict must be one of Push, Fair, Below, Ask break-up (both kinds), Ask break-up, above range, Check quote, Not costed, No price.")
    if words:
        rows = [r for r in rows if all(w in " ".join(str(r.get(k) or "") for k in ("code", "description", "supplier")).lower() for w in words)]
    rows = sorted(rows, key=lambda r: -(r.get("excess") or 0))
    n = max(1, min(int(limit or 20), 100))
    return {"found": len(rows), "shown": min(n, len(rows)), "verdicts_ready": d["ready"],
            "note": " ".join(notes + ([] if d["ready"] else ["The purchase-order verdicts are still being worked out (about 20 seconds after a restart): ask again shortly."])) or None,
            "reading_the_figures": "price_per_m and verdict_on_that_price are the row's own price (the sheet, or the price paid). `tracker` says what has "
                                   "happened since: for a row with a tracker entry, answer from fabric_brief, not from this row. Rows with repeats_order_of are the same order as another row.",
            "fabrics": [_row(r) for r in rows[:n]]}


@tool(mirrors="GET /api/costs")
def fabric_brief(key: str) -> dict:
    """The negotiation brief for one fabric (key from find_fabrics): verdict, should-cost, range against should-cost, where to open and
    what to aim for, why the tool is unsure if it is, the quote alerts on it, and where its negotiation stands. The brief
    is on the mill's latest price in the tracker (or the agreed price) when there is one, else the price on the row."""
    s = _s()
    r = _find(key)
    if r is None:
        return {"error": "No fabric with that key. Use find_fabrics to get the key."}
    out = {"fabric": _row(r)}
    if r.get("band") == "Not reliable (data conflict)":           # no should-cost for it, here as on every page (recheck 4)
        out["brief"] = None
        out["why_no_brief"] = r.get("worked_out_again") or "Not reliable (data conflict)"
        return out
    rec = s.tracker._negos().get(key)
    summ = s.tracker.nego_summary(rec) if rec and rec.get("events") else None
    price = (summ["agreed"] if summ and summ["status"] == "Agreed" else summ["latest"] if summ else None) or r.get("price")
    if r.get("problems"):
        out["not_costed_because"] = r["problems"]
    elif price and r.get("choices"):
        try:
            m = s.mill_cards.masters_for_row(r, s.common.get_masters())    # the row's mill's rate card, else Standard (IA v3 F)
            # a purchase order on the yarn rates of its order month, a quote on today's (stage 5, GP's decision)
            res = s.masters.cost(dict(r["choices"], **{"Quoted price (Rs/m)": price}), m, on=(r.get("rates") or {}).get("month"))
            b = s.costing.brief(res, m, r.get("metres"), (), r["choices"])
            out["rates_are"] = (r.get("rates") or {}).get("note") or "today's rates"
            out["rates_card"] = s.mill_cards.label_of_masters(m)
            if b:
                out["brief"] = _brief(b, summ)
                out["brief_is_on"] = "the agreed price in the tracker" if summ and summ["status"] == "Agreed" else "the mill's latest price in the tracker" if summ and summ["latest"] else "the price on the row"
        except Exception as e:
            out["brief_error"] = str(e)
    else:
        out["brief"] = None
        out["why_no_brief"] = "No price on this row and no mill price in the tracker."
    if summ:
        out["negotiation"] = _nego(rec, summ)
    if r["source"] == "Fabric list":
        a = s.alerts.alerts()["all"].get(r.get("id"))
        if a:
            out["quote_alerts"] = {"state": a["state"], "flags": [f["text"] for f in a["flags"]],
                                   "note": "These flags are on the price of the mill's sheet" + (f" (Rs {r['price']:,.2f}); the tracker has since moved to Rs {price:,.2f}, so read them as history." if r.get("price") and abs(price - r["price"]) >= 0.005 else ".")}
    if r.get("duplicate_of"):
        twin = next((x for x in s.rightcost.costs_for(s.rightcost.viewer_now())["rows"] if x["source"] == r["source"] and x["code"] == r["duplicate_of"] and not x.get("duplicate_of")), None)
        tk = _track(f"{twin['source']}|{twin.get('id') or twin['code']}") if twin else None
        out["repeats_order_of"] = {"code": r["duplicate_of"], "key": f"{twin['source']}|{twin.get('id') or twin['code']}" if twin else None, "tracker": tk,
                                   "note": "This row is the same order as that one: answer from that fabric's brief and negotiation, and do not count this row's rupees as well."}
        if out.get("brief"):
            out["brief"].update(open_at_per_m=None, aim_for_per_m=None, advice=f"Same order as {r['duplicate_of']}" + (f", which is {tk['status'].lower()} in the tracker" + (f" at Rs {tk['agreed_per_m']:,.2f}" if tk.get("agreed_per_m") else "") if tk else "") + ": use that fabric's brief.")
    if out.get("brief") and r.get("band") and out["brief"]["verdict"] != r["band"]:
        out["fabric"]["note"] = "verdict_on_that_price is on the row's own price; the brief below is on the tracker's price and is the one to answer from."
    return out


def _nego(rec, summ):
    return {"status": summ["status"], "first_mill_quote": summ["first"], "mill_latest": summ["latest"], "our_counter": summ["counter"],
            "agreed": summ["agreed"], "won_per_m_against_first_quote": summ["won_per_m"], "won_rupees": summ["won"] if summ["counted"] else None,
            "counted_as_won": summ["counted"], "to_check": summ["warnings"],
            "steps": [{"date": e["date"], "kind": e["kind"], "price_per_m": e["price"], "note": e.get("note") or "", "by": e.get("by") or "", "id": e["id"]}
                      for e in _s().tracker._nego_order(rec.get("events", []))]}


@tool(mirrors="GET /api/supplier")
def supplier_summary(mill: str) -> dict:
    """One mill, for the meeting with it: what was bought and what is quoted with verdict counts, the rupees above the
    range against should-cost (counted only where the tool is sure), its sheets' sums that are off, negotiations and what was won,
    and the questions to take to the meeting. mill: the mill's name in any spelling."""
    s = _s()
    try:
        d = s.supplier.supplier(mill)
    except Exception as e:
        return _fail(e)
    side = lambda x: {k: v for k, v in x.items() if k not in ("rows",)} | {"largest": [
        {"code": r["code"], "price_per_m": _r2(r["price"]), "should_cost_per_m": _r2(r["should"]), "metres": r["metres"], "verdict": r["band"],
         "rupees_above_range": r["above_range"]} for r in x["rows"][:15]]}
    return {"mill": d["name"], "also_written": d["names"][1:], "as_of": d["today"], "verdicts_ready": d["ready"],
            "bought": side(d["bought"]), "quoted": side(d["quoted"]), "sums_off": d["sums"],
            "negotiations": d["tracker"], "questions": d["questions"],
            "reading_the_figures": "This follows the tracker and is the tool to answer 'how much is at stake with this mill'. above_range = rupees above the top of the "
                                   "range against should-cost on Push fabrics still to settle (the figure to push on). push_excess = rupees above should-cost on those same fabrics. "
                                   "unsure_high / unsure_high_excess = fabrics that look high but the tool is unsure of: ask for their break-up, never push a figure. "
                                   "below_saving, fair_excess, check_excess are shown apart and never netted. agreed / agreed_above_range = closed in the tracker. "
                                   "moved = open fabrics judged on a newer mill price than the sheet's. negotiations.won is ALREADY NET of negotiations.lost (lost is shown so a loss inside a gain is not hidden): "
                                   "report 'won X, after Y lost', never subtract again. sums_off compares the mill's own build-up with the price it asks now. Codes can repeat across rows: "
                                   "use find_fabrics for keys. Purchases are already paid: use them for the next order of the same cloth."}


@tool(mirrors="POST /api/pack")
def negotiation_pack(mill: str = "", keys: list[str] | None = None) -> dict:
    """The negotiation pack for a mill's quoted fabrics (fabric-list rows): totals, the rows to lead with, every row with
    its verdict, open and aim prices, rupees at stake, the mill's own sums done again, and the questions per row.
    Give a mill name, or the keys of fabric-list rows from find_fabrics."""
    s = _s()
    rows = [r for r in s.rightcost.costs_for(s.rightcost.viewer_now().own())["rows"] if r["source"] == "Fabric list"]      # H6; never a shared line
    want = set(keys or [])
    ids = [r["id"] for r in rows if (f"Fabric list|{r['id']}" in want if want else (mill and r["mill"] == s.mills.mill_key(mill)))]
    if not ids:
        return {"error": "No fabric-list rows for that mill or those keys. The pack is made from quoted fabrics (the fabric list), not purchase orders."}
    try:
        p = s.pack.pack({"ids": ids})
    except Exception as e:
        return _fail(e)
    words = {"push": "Push", "fair": "Fair", "below": "Below", "ask": "Ask break-up", "check": "Check quote"}
    rows_out = []
    for r in p["rows"]:
        key = f"Fabric list|{r['id']}"
        rows_out.append({"key": key, "code": r["code"], "description": r["description"], "quantity_m": r["quantity"], "sheet_price_per_m": r["quote"],
                         "should_cost_per_m": r["should"], "verdict_on_sheet_price": words.get(r["stance"], r["stance"]), "top_of_usual_range_per_m": r["upper"],
                         "open_at_per_m": r["open_at"] if r["stance"] == "push" else None,
                         "rupees_above_should_cost": None if r["stance"] == "check" else r["at_stake"], "rupees_above_range": (r["above_range_money"] if r["quantity"] else None) if r["stance"] == "push" else None,
                         "sheet_sums_off": r["sums"], "mills_own_build_up_per_m": r["own_price"], "repeats_order_of": r["duplicate_of"],
                         "why_no_target": r["weak"], "caveats": r["caveats"], "questions": r["questions"], "tracker": _track(key)})
    moved = [x["code"] for x in rows_out if x["tracker"]]
    t = p["totals"]
    return {"on": "THE PRICES OF THE MILL'S SHEET, as uploaded. " + (f"The tracker holds newer prices or agreements for: {', '.join(moved)}; for those, and for the mill's "
                  "total still at stake, use supplier_summary and fabric_brief." if moved else "No fabric here has a tracker entry yet."),
            "totals_on_sheet_prices": {"rows": t["rows"], "costed": t["costed"], "not_costed": t["not_costed"], "metres": t["metres"],
                                       "push_rows": t["count"]["push"], "rupees_above_range_on_push_rows": t["push_above_range"],
                                       "rupees_above_should_cost_on_push_and_fair_rows": t["counted_stake"],
                                       "rupees_on_rows_the_tool_is_unsure_of_not_counted": t["flagged_stake"], "rupees_below_should_cost_on_below_rows_not_netted": t["savings"],
                                       "rows_with_sums_off": t["sums_off"], "repeated_rows_counted_once": t["duplicates"]},
            "lead_with": p["lead"], "rows": rows_out, "not_costed": p["not_costed"]}


@tool(mirrors="GET /api/negotiations")
def tracker_steps(key: str) -> dict:
    """The negotiation recorded on one fabric (key from find_fabrics): each step with the mill (with its id, for
    remove_tracker_step, and who recorded it) and where it stands."""
    s = _s()
    if _find(key) is None:
        return {"error": "No fabric with that key. Use find_fabrics to get the key."}
    rec = s.tracker._negos().get(key)
    if not rec or not rec.get("events"):
        return {"status": "Not tracked", "steps": [], "kinds_you_can_record": s.NEGO_KINDS}
    return dict(_nego(rec, s.tracker.nego_summary(rec)), kinds_you_can_record=s.NEGO_KINDS)


@tool(mirrors="POST /api/negotiations/event", writes=True)
def record_tracker_step(key: str, kind: str, price_per_m: float, date: str = "", note: str = "") -> dict:
    """Record one negotiation step on a fabric. THIS CHANGES DATA EVERYONE SHARES: confirm with the person first.
    key: from find_fabrics. kind: exactly one of "Mill's quote", "Our counter", "Mill's revised quote", "Agreed".
    price_per_m: rupees per metre. date: YYYY-MM-DD (today if empty).
    Order matters: what was won is measured from the mill's FIRST quote, so record "Mill's quote" (usually the price on the
    mill's sheet) before a revised quote or an agreement; this tool refuses a revised quote or an agreement with no quote
    before it and tells you the sheet's price. It also refuses the same step twice, a counter on a fabric already agreed,
    a price outside Rs 1 to 50,000, a date in the future or over two years back, and a row that repeats another order.
    The answer's `warnings_on_this_step` are things that look wrong about what was just recorded (a price far from
    should-cost or the first quote, a counter above the mill's price): read them to the person; if the step was a mistake,
    undo it with remove_my_tracker_step."""
    s = _s()
    r = _find(key)
    if r is None:
        return {"error": "No fabric with that key. Use find_fabrics to get the key."}
    if kind not in s.NEGO_KINDS:
        return {"error": f"kind must be exactly one of: {', '.join(s.NEGO_KINDS)}. Nothing was recorded."}
    rec0 = s.tracker._negos().get(key) or {}
    ev0 = s.tracker._nego_order(rec0.get("events", []))
    before = s.tracker.nego_summary(rec0) if ev0 else None
    try:
        p = round(float(price_per_m), 2)
    except (TypeError, ValueError):
        return {"error": "price_per_m must be a number of rupees per metre. Nothing was recorded."}
    same = [e for e in ev0 if e["kind"] == kind and abs(e["price"] - p) < 0.005]
    if same:
        return {"error": f"That step is already recorded ({kind} Rs {p:,.2f}, dated {same[-1]['date']}). Nothing was recorded again."}
    quotes0 = [e for e in ev0 if e["kind"] in ("Mill's quote", "Mill's revised quote")]
    if date and quotes0 and date < quotes0[0]["date"]:
        return {"error": f"That date ({date}) is before the mill's first quote on this fabric (Rs {quotes0[0]['price']:,.2f}, dated {quotes0[0]['date']}). What is won is measured from the first "
                         "quote, so a step cannot be slipped in before it here. If the first quote itself is wrong, it is corrected on the fabric's Negotiation tab. Nothing was recorded."}
    if date and not quotes0 and kind == "Our counter":
        pass
    if kind == "Agreed" and before and before["status"] == "Agreed":
        return {"error": f"This fabric is already agreed at Rs {before['agreed']:,.2f}. If the agreement has changed, the person should correct it on the fabric's Negotiation tab "
                         "(or record the mill's new quote first if the price was reopened). Nothing was recorded."}
    if kind == "Agreed" and quotes0 and p > quotes0[-1]["price"] + 0.005:
        return {"error": f"Agreed at Rs {p:,.2f} would be above the mill's latest price of Rs {quotes0[-1]['price']:,.2f}. Check the figure with the person; if the mill has "
                         "raised its price, record that as a revised quote first. Nothing was recorded."}
    if kind in ("Mill's revised quote", "Agreed") and not any(e["kind"] in ("Mill's quote", "Mill's revised quote") for e in ev0):
        sheet = (f" The price on this row is Rs {r['price']:,.2f}: ask the person whether that was the mill's first quote, and its date; only with "
                 "their yes, record it as \"Mill's quote\" first." if r.get("price") else " Ask the person for the mill's first quote and its date.")
        return {"error": f"No mill quote is recorded on this fabric yet, and what is won is measured from the mill's first quote.{sheet} Nothing was recorded."}
    if kind == "Our counter" and before and before["status"] == "Agreed":
        return {"error": f"This fabric is agreed at Rs {before['agreed']:,.2f}. A counter would reopen it. If the mill has reopened the price, record its new quote first. Nothing was recorded."}
    try:
        # seen: the steps read above. Another step recorded meanwhile (by a person, or a second call at the same moment)
        # and the store refuses this one, as it refuses a page that has not seen the latest step
        rec = s.tracker.negotiation_event({"key": key, "kind": kind, "price": p, "date": date or None, "seen": len(rec0.get("events", [])),
                                   "note": (str(note or "").strip()[:440] + " (recorded through the AI assistant)").strip(), "code": r["code"],
                                   "supplier": r.get("supplier"), "description": r.get("description"), "source": r["source"],
                                   "metres": r.get("metres"), "should": r.get("should"), "row_price": r.get("price")}, who=caller_name(),
                                   by_email=caller_email())
    except Exception as e:
        return _fail(e)
    new = [w for w in rec["summary"]["warnings"] if not before or w not in before["warnings"]]
    return {"recorded": True, "warnings_on_this_step": new, "now": _nego(rec, rec["summary"]),
            "effects": "Everyone using RightPrice sees this step." + (" An agreed price also clears the fabric's quote alert and is counted in what was won." if kind == "Agreed" else "")}


@tool(mirrors="POST /api/negotiations/remove", writes=True)
def remove_my_tracker_step(key: str, kind: str, price_per_m: float, date: str = "") -> dict:
    """Undo a step THIS ASSISTANT recorded by mistake. Give the fabric's key and the kind and price of the step (and its
    date, YYYY-MM-DD, if two match). The mill's first quote cannot be removed here while later steps rest on it. THIS
    CHANGES DATA EVERYONE SHARES: confirm with the person first. The removal is kept in the fabric's Log. A step a person
    recorded is removed with remove_tracker_step, as an admin can on the fabric's Negotiation tab."""
    s = _s()
    s.rightcost.owned_or_404([key])         # H9: another person's line is not found
    rec = s.tracker._negos().get(key) or {}
    me, my_email = caller_name(), caller_email()
    mine = [e for e in rec.get("events", []) if e.get("by") == me and (e.get("by_email") or "") == my_email and e["kind"] == kind and abs(e["price"] - float(price_per_m)) < 0.005 and (not date or e["date"] == date)]
    if not mine:
        return {"error": "No step with that kind and price recorded by the assistant on this fabric. Steps a person recorded are removed on the fabric's Negotiation tab."}
    ordered = s.tracker._nego_order(rec.get("events", []))
    quotes = [e for e in ordered if e["kind"] in ("Mill's quote", "Mill's revised quote")]
    if quotes and mine[-1]["id"] == quotes[0]["id"] and len(ordered) > 1:
        return {"error": "That is the mill's first quote, and the later steps are measured from it. Remove the later steps first (those the assistant recorded), "
                         "or have the person correct it on the fabric's Negotiation tab. Nothing was removed."}
    try:
        s.tracker.negotiation_remove({"key": key, "id": mine[-1]["id"]}, who=caller_name())
    except Exception as e:
        return _fail(e)
    rec = s.tracker._negos().get(key) or {}
    return {"removed": True, "removed_step": {"kind": mine[-1]["kind"], "price_per_m": mine[-1]["price"], "date": mine[-1]["date"]}, "now": _nego(rec, s.tracker.nego_summary(rec)) if rec.get("events") else {"status": "Not tracked", "steps": []}}


@tool(mirrors="GET /api/alerts")
def quote_alerts() -> dict:
    """Newly quoted fabrics that need a look before their price is accepted: above the range against should-cost, the mill's own sums
    off, repeating an order already on the list, or far below should-cost. Newest upload first."""
    a = _s().alerts.alerts()
    t = a.get("totals") or {}
    nm = lambda n: f" ({n} without metres, not in the Rs)" if n else ""
    # part P1 (the cold review of PR 68): led by Right cost's reconciled totals (rules/quote_totals.py: current quotes only), Home's
    # and the cards' figure; the alerts' own rupees (on the alert rows, older quotes included) come after, named as such
    return {"right_cost_totals": t,
            "right_cost_in_words": (f"Rs {t.get('rs_above_range_sure', 0):,} above the top of the range on {t.get('above_sure', 0)} current quotes the tool is sure of"
                                    f"{nm(t.get('above_sure_no_metres'))}; apart, Rs {t.get('rs_above_range_unsure', 0):,} on {t.get('above_unsure', 0)} it is unsure of"
                                    f"{nm(t.get('above_unsure_no_metres'))}. Older quotes ({t.get('older', 0)}) are in no figure."),
            "count": a["count"], "by_kind": {a["kinds"][k]: n for k, n in a["by_kind"].items()},
            "alert_rows_rupees_above_ranges": a["above_money"], "rupees_the_mills_own_sums_are_out": a["sums_money"],
            "note": "Quote the right_cost_totals: they are the figure on Right cost's cards and Home. The alert rows' rupees are on the unseen alert "
                    "rows only, and they and the mills' own sums largely overlap: do not add them. ALERTS ARE ON THE PRICES OF THE MILLS' SHEETS, as uploaded: where a fabric has a `tracker` entry the "
                    "mill has moved since, so its rupees here are history; use fabric_brief for where it stands. An alert clears when marked seen, or when the price is agreed.",
            "uploads": [{"mill": g["supplier"], "upload": g["upload"],
                         "fabrics": [{"key": r["key"], "code": r["code"], "flags": [f["text"] for f in r["flags"]], "tracker": _track(r["key"])} for r in g["rows"]]} for g in a["groups"]]}


# ================================================================== what an Admin can see that the tools above do not show
def _file_bytes(file_base64, file_name):
    """A file the person gave, sent as base64 (a "data:...;base64," start is allowed) with its name; or a refusal."""
    from rules.common import Refused
    if not str(file_name or "").strip():
        raise Refused(400, "Give the file's name with its ending (.xlsx, .csv, .pdf ...): the ending says how to read it. Nothing was done.")
    text = re.sub(r"\s+", "", re.sub(r"^data:[^,]*,", "", str(file_base64 or "").strip()))
    if not text:
        raise Refused(400, "No file came with this: send the file's contents as base64, with its name. Nothing was done.")
    if len(text) > MAX_FILE_MB * 1024 * 1024 * 4 // 3 + 4:
        raise Refused(400, f"That file is larger than {MAX_FILE_MB} MB. Nothing was done.")
    try:
        return base64.b64decode(text.replace("-", "+").replace("_", "/") + "=" * (-len(text) % 4), validate=True)
    except ValueError:
        raise Refused(400, "file_base64 is not base64: send the file's bytes encoded as base64. Nothing was done.")


def _id_of(key):
    """A fabric-list row's id from its key ("Fabric list|<id>", as find_fabrics and quote_alerts give it) or the id itself."""
    k = str(key or "").strip()
    return k.split("|", 1)[1] if k.startswith("Fabric list|") else k


def _stamp(records):
    """A short fingerprint of a table as read: edit_rate_table's whole-table save needs it, so it never overwrites a table
    that changed after the assistant read it."""
    import hashlib
    import json
    return hashlib.sha256(json.dumps(_plain({"columns": records["columns"], "rows": records["rows"]}), sort_keys=True).encode()).hexdigest()[:16]


def _rows_as_dicts(records, first=1):
    return [dict({"row": first + n}, **dict(zip(records["columns"], r))) for n, r in enumerate(records["rows"])]


@tool(mirrors="GET /api/store")
def store_status() -> dict:
    """Where RightPrice keeps its data (its PostgreSQL database) and what it holds: how many rate versions, fabric-list rows,
    tracker steps, alerts seen and mill cost sheet rows; the rate master in use (which version, saved when and by whom);
    the copying in of the data files at a fresh install's first start; or, when it cannot be used, the error and the advice. Never a password."""
    import store
    return store.get().describe()


@tool(mirrors="GET /api/table/{sheet}")
def rate_table(sheet: str = "", max_rows: int = 300) -> dict:
    """The rate master's tables, as Rates and settings > Mill rate card shows them. Without `sheet`: every table, what it holds, its row
    count, and whether it can be edited (edit_rate_table). With `sheet` (a name from that list, for example "Yarn_Rates",
    "Weaving_Types", "Class_Defaults", "Settings"): its columns and rows, numbered from 1 as edit_rate_table refers to them
    (a long table shows its last `max_rows` rows; their numbers stay those of the whole table), and rate_version: the version
    of the rates it was read at, to give as base_version when saving (edit_rate_table). A Basis that starts
    "Placeholder" means the rate has no data behind it: say so when a figure rests on it."""
    s = _s()
    m = s.common.get_masters()
    if not str(sheet or "").strip():
        return {"tables": [{"sheet": k, "holds": label, "rows": len(m[k]) if k in m else 0, "editable": k in s.rates.EDITABLE}
                           for k, label in s.rates.TABLES.items()],
                "note": "Cotton prices are added one at a time (add_cotton_price); Content groups are not edited here."}
    t = s.dashboard.table(sheet)
    n = max(1, min(int(max_rows or 300), 5000))
    rows = t["rows"][-n:]
    first = len(t["rows"]) - len(rows) + 1
    return {"sheet": sheet, "holds": t["label"], "editable": sheet in s.rates.EDITABLE, "columns": t["columns"], "stamp": _stamp(t),
            "rate_version": t["rate_version"],
            "rows_in_table": len(t["rows"]), "rows_shown": f"{first} to {len(t['rows'])}" if t["rows"] else "none",
            "rows": _rows_as_dicts({"columns": t["columns"], "rows": rows}, first)}


@tool(mirrors="GET /api/dashboard")
def yarn_master() -> dict:
    """The yarn master, as Market prices > Yarn prices shows it: every yarn with its rate in use (Rs per kg), its date and its
    Basis, and for each cotton yarn where that rate sits against the market reference (inside, above or below the
    market's low to high); the latest cotton price; how many rates are placeholders."""
    s = _s()
    d = s.dashboard.dashboard()
    t = s.dashboard.table("Yarn_Rates")
    return {"yarns": _rows_as_dicts(t), "cotton_yarns_against_the_market": d["yarns"], "latest_cotton_price": d["cotton"],
            "placeholder_rates": d["placeholders"],
            "note": "The market reference is the table Market_Yarn (rate_table), filled by Bring in prices. A yarn's rate is changed with edit_rate_table on Yarn_Rates."}


@tool(mirrors="GET /api/insights")
def dashboard() -> dict:
    """The Dashboard's own-data panels: what was paid against what it should cost, by fabric type and by supplier (from
    every purchase of the last 12 months, costed by the brain on its order month's yarn rates), with how far the should-cost can be leaned on for each ('firm' or
    'weak'); where the rupee goes by route; prices paid by order size; the cotton price by year; how far a yarn price move
    carries into a fabric; and what negotiation has won so far (from the tracker)."""
    s = _s()
    return {"panels": s.dashboard.insights(), "negotiation_won": s.tracker.negotiations_summary(),
            "note": "The 'fit' figures are the purchases of the last 12 months, each costed on the yarn rates of its order month. 'weak' means the gap says more about the tool than the supplier."}


@tool(mirrors="GET /api/purchases/costing")
def purchase_costing_status() -> dict:
    """The brain (part F1, GP 1 Dec 2026): how far the background costing of every purchase of the last 12 months is: the
    run going (its step and counts), the last run that ended (when, how long, how many fabric codes and constructions it
    costed), and what the tables hold. Every verdict, supplier page and Dashboard figure rests on these costings."""
    from rules import brain
    return brain.status()


@tool(mirrors="GET /api/cotton")
def cotton_prices(last: int = 60) -> dict:
    """Cotton prices held in the rate master (Shankar-6, rupees per candy), oldest to newest: the last `last` of them, how
    many there are, the unit and the latest source. Any other variety kept (a CCI floor price, Cotlook's A Index in US
    cents/lb) is under other_varieties, each with its own unit: never compare it with Shankar-6. A price is added with
    add_cotton_price."""
    c = _s().dashboard.cotton()
    n = max(1, min(int(last or 60), 5000))
    return {"prices": [{"date": d, "price": p} for d, p in c["points"][-n:]], "held": len(c["points"]),
            "first_date": c["points"][0][0] if c["points"] else None, "unit": c["unit"], "latest_source": c["source"],
            "other_varieties": [{"variety": o["variety"], "unit": o["unit"], "latest_source": o["source"], "held": len(o["points"]),
                                 "prices": [{"date": d, "price": p} for d, p in o["points"][-n:]]} for o in c.get("others", [])]}


@tool(mirrors="GET /api/suppliers")
def list_suppliers() -> dict:
    """Every mill bought from or quoted by, one line each (a mill written two ways is one mill), as Right cost's
    Suppliers tab shows them: fabrics bought and quoted, Push fabrics, rupees above the range against should-cost, negotiations open and
    agreed, and what was won. The most money above the range first. supplier_summary gives one mill in full."""
    return _s().supplier.suppliers()


@tool(mirrors="POST /api/list")
def fabric_list(search: str = "", limit: int = 50, yarn_move_pct: dict | None = None) -> dict:
    """The fabric list (Bulk upload): every fabric added from Cost a fabric or an upload, newest first, each costed again
    on today's rates: its key (for remove_fabric_list_rows, mark_alerts_seen, the tracker), code, supplier, the upload it
    came in with, the price on the mill's sheet, should-cost, the gap, the verdict, why it could not be costed, the mill's
    own sums that are off, and placeholder rates used. search: words in the code, description, supplier or upload.
    yarn_move_pct: {"*": 5} (every yarn) or {"Cotton 40S": -3}: also costs each row with those yarn rates moved, to show
    what a yarn price move would do (nothing is saved): then should-cost, gap, verdict and rupees are on the moved yarn rates,
    as Bulk upload shows them, and on_todays_yarn_rates gives today's."""
    s = _s()
    v = s.fabric_list.list_view({"yarn_pct": yarn_move_pct} if yarn_move_pct else {}, s.rightcost.viewer_now())     # H6
    words = [w for w in str(search or "").lower().split() if w]
    out = []
    for i in v["rows"]:
        mill = i.get("mill") or {}
        code = mill.get("Fab Code") or (i.get("inputs") or {}).get("Fabric code")
        text = " ".join(str(x or "") for x in (code, i.get("description"), i.get("supplier"), i.get("upload"))).lower()
        if words and not all(w in text for w in words):
            continue
        moved = bool(yarn_move_pct) and i.get("simulated") is not None
        b = (i.get("sim_brief") if moved else i.get("brief")) or {}
        verdict = ("Check quote" if b.get("implausible") else {"push": "Push", "fair": "Fair", "below": "Below", "ask": "Ask break-up"}.get(b.get("stance"))) if b else None
        row = {"key": f"Fabric list|{i['id']}", "code": code, "supplier": i.get("supplier"), "description": i.get("description"),
               "upload": i.get("upload") or "Added on screen", "added": i.get("added"), "sheet_price_per_m": s.common._num_or_none(mill.get("Ex mill price")),
               "should_cost_per_m": _r2(i.get("simulated") if moved else i.get("should_cost")), "gap_per_m": _r2(i.get("sim_gap") if moved else i.get("gap")),
               "gap_pct": (lambda g: None if g is None else round(g * 100, 1))(i.get("sim_gap_pct") if moved else i.get("gap_pct")), "quantity_m": i.get("quantity"),
               "verdict": verdict, "rupees_above_should_cost": None if verdict == "Check quote" or not b else b.get("at_stake"),
               "not_costed_because": i.get("problems") or [], "notes": i.get("notes") or [],
               "mills_sums_off": i.get("sums") or [], "placeholder_rates_used": i.get("placeholders") or []}
        if yarn_move_pct:
            row["on_todays_yarn_rates"] = {"should_cost_per_m": _r2(i.get("should_cost")), "gap_per_m": _r2(i.get("gap")),
                                           "gap_pct": None if i.get("gap_pct") is None else round(i["gap_pct"] * 100, 1)}
        out.append(row)
    n = max(1, min(int(limit or 50), 1000))
    return {"rows_on_list": len(v["rows"]), "found": len(out), "shown": min(n, len(out)), "rows": out[:n],
            "note": "The price here is the mill's sheet's; the tracker may hold a newer one (fabric_brief)."}


@tool(mirrors="GET /api/costsheet")
def mill_cost_sheets() -> dict:
    """Mill cost sheets (Rates and settings > Mill rate card > Mill cost sheets): every row a mill sent with its own figures, set beside the rate
    master (the should-cost on our rates, the mill's own build-up, its price), with who brought it in; and the drafts
    that follow: for a rate, the figure the mills' sheets point to beside the rate in use. A draft changes nothing until
    apply_cost_sheet_drafts, which only an explicit request from the person may trigger."""
    a = _s().costsheets.costsheet_view()
    rows = [{"id": r.get("id"), "mill": r.get("mill"), "fabric_code": r.get("code"), "upload": r.get("upload"), "added": r.get("added"),
             "by": r.get("by"), "should_cost_per_m": _r2(r.get("should")), "mills_own_build_up_per_m": _r2(r.get("own")),
             "mills_price_per_m": _r2(r.get("price")), "price_above_own_build_up_per_m": _r2(r.get("own_gap")),
             "not_read_because": r.get("problems") or [], "notes": r.get("notes") or [], "placeholder_rates_used": r.get("placeholders") or [],
             "figures": [{"column": f["column"], "unit": f["unit"], "mills_figure": f["mill"], "rate_master_now": f["now"], "rate": f["target"],
                          "ignored": bool(f.get("ignored"))} for f in r.get("figures") or []]} for r in a["rows"]]
    drafts = [{"id": d["id"], "rate": d["label"], "table": d["table"], "column": d["col"], "now": d["now"], "proposed": d["proposed"],
               "is_a_share": bool(d["pct"]), "basis_now": d["basis"], "from_mills": sorted(set(d.get("mills") or [])), "sheets": d["sheets"],
               "scope": d.get("scope"), "rows": d.get("rows")} for d in a["drafts"]]
    return {"rows": rows, "drafts": drafts, "note": "A share (is_a_share) is a fraction: 0.08 is 8%. Each draft is the middle of the mills' figures, each mill counted once."}


@tool(mirrors="POST /api/bulk")
def cost_template_file(file_base64: str, file_name: str) -> dict:
    """Cost a filled RightPrice template (Bulk upload > cost a filled template): an .xlsx with a 'Fabrics' sheet, sent as
    base64 with its name. Every row is costed on today's rates and the results come back; NOTHING IS KEPT (to add the
    fabrics to the list, use upload_to_fabric_list)."""
    s = _s()
    out = s.rates.bulk(file_name, _file_bytes(file_base64, file_name))
    rows = _rows_as_dicts(out["results"])
    return {"rows": rows[:300], "rows_costed": len(rows), "rows_refused": out["rejected"],
            "note": "A row with an Error was not costed; the error says why." + (" Only the first 300 rows are shown." if len(rows) > 300 else "")}


@tool(mirrors="GET /api/users")
def users_and_roles(record_limit: int = 50) -> dict:
    """Users and roles (under the user icon): the people let in (address, name, role, switched on or off, who added and
    changed them), the admins named in the app setting RIGHTPRICE_ADMINS, what each role may do and what an admin changed
    from the defaults, this assistant's own fixed role, and the record of changes, newest first (who, when, what it was
    and what it became). Shown only while permissions are on (the app setting RIGHTPRICE_ADMINS) and on a database."""
    from rules import access
    v = access.users_view(assistant=True)
    label = {p["key"]: p["label"] for p in v["permissions"]}
    roles = {role: {"may": [label[k] for k, g in grid.items() if g["allowed"]],
                    "differs_from_default": [f"{label[k]}: {'given' if g['allowed'] else 'taken away'}" for k, g in grid.items() if g["allowed"] != g["default"]]}
             for role, grid in v["grid"].items()}
    n = max(1, min(int(record_limit or 50), 300))
    return {"people": v["people"], "admins_named_in_the_setting": v["setting_admins"], "setting_entries_ignored": v["setting_ignored"],
            "roles": roles, "permission_keys": [{"key": p["key"], "what": p["label"], "admin_only": p["fixed"]} for p in v["permissions"]],
            "assistant": {"name": v["assistant"]["name"], "note": v["assistant"]["note"]}, "how_ticks_work": v["grid_note"],
            "change_record": v["audit"][:n], "changes_held": len(v["audit"])}


# ================================================================== the changes an Admin can make, each as on the screen
def _same(a, b):
    """Two cell values the same, as the person reads them: numbers by value, words without the spaces around them."""
    blank = lambda v: v is None or (isinstance(v, float) and v != v) or str(v).strip() == ""
    if blank(a) or blank(b):
        return blank(a) and blank(b)
    try:
        return abs(float(a) - float(b)) < 1e-9
    except (TypeError, ValueError):
        return str(a).strip() == str(b).strip()


TWO_KEYS = ("Weaving_Uplifts", "Class_Defaults", "Dobby_Charges", "Reed_Width", "Warp_Sizing")   # as rates.save_table
LARGE = 2.0         # a figure moved to more than twice, or under half, what it was needs large_change_confirmed


def _table_changes(sheet, before, after):
    """What a save changes. A table with a key (its first column, or first two: the key the screen refuses twice): each
    cell changed, old and new, rows matched by key and numbered as in the table after; and the rows added and removed (a
    row whose key changed is one removed and one added). Market_Yarn has no key (a count is priced many times): its
    changes are the whole rows removed and added, and the answer says so."""
    from collections import Counter
    cols = after["columns"]
    if sheet == "Market_Yarn":
        whole = lambda r: tuple(str(x) for x in r)
        b_, a_ = Counter(whole(r) for r in before["rows"]), Counter(whole(r) for r in after["rows"])
        gone, new = b_ - a_, a_ - b_
        removed = [r for r in before["rows"] if gone[whole(r)] and not gone.subtract([whole(r)])]
        added = [r for r in after["rows"] if new[whole(r)] and not new.subtract([whole(r)])]
        return {"cells": [], "rows_added": [dict(zip(cols, r)) for r in added], "rows_removed": [dict(zip(cols, r)) for r in removed],
                "rows_before": len(before["rows"]), "rows_after": len(after["rows"]),
                "note": "This table has no key (a yarn count is priced many times), so a changed row shows as removed and added."}
    k = 2 if sheet in TWO_KEYS else 1
    key = lambda r: tuple(str(x).strip() for x in r[:k])
    bi, ai = {key(r): i for i, r in enumerate(before["rows"])}, {key(r): i for i, r in enumerate(after["rows"])}
    pairs = [(bi[x], ai[x]) for x in ai if x in bi]
    added, removed = [after["rows"][ai[x]] for x in ai if x not in bi], [before["rows"][bi[x]] for x in bi if x not in ai]
    cells = [{"row": j + 1, "key": " / ".join(key(after["rows"][j])), "column": c, "old": x, "new": y}
             for i, j in pairs for c, x, y in zip(cols, before["rows"][i], after["rows"][j]) if not _same(x, y)]
    return {"cells": cells, "rows_added": [dict(zip(cols, r)) for r in added], "rows_removed": [dict(zip(cols, r)) for r in removed],
            "rows_before": len(before["rows"]), "rows_after": len(after["rows"])}


def _num(v):
    try:
        x = float(v)
        return x if math.isfinite(x) else None
    except (TypeError, ValueError):
        return None


def _far(x, y):
    """y more than twice, or under half, of x (or away from zero)."""
    return (x == 0 and y != 0) or (x != 0 and not (1 / LARGE <= y / x <= LARGE))


def _large(diff, before):
    """The figures a save would move to more than twice, or under half, what they were: each changed cell; a row whose
    key changed (a row removed and one added, taken in order) figure by figure against the row it was; and a new row's
    figures against the lowest and highest of that column in the table now."""
    out = []
    for c in diff["cells"]:
        x, y = _num(c["old"]), _num(c["new"])
        if x is not None and y is not None and _far(x, y):
            out.append(f"row {c['row']} ({c['key']}), {c['column']}: {x:g} to {y:g}")
    cols = before["columns"]
    span = {}
    for i, col in enumerate(cols):
        vals = [v for v in (_num(r[i]) for r in before["rows"]) if v is not None and v > 0]
        if vals:
            span[col] = (min(vals), max(vals))
    paired = list(zip(diff["rows_removed"], diff["rows_added"]))
    for was, now in paired:
        for col in cols:
            x, y = _num(was.get(col)), _num(now.get(col))
            if x is not None and y is not None and _far(x, y):
                out.append(f"a row changed ({was.get(cols[0])} to {now.get(cols[0])}), {col}: {x:g} to {y:g}")
    for now in diff["rows_added"][len(paired):]:
        for col, (lo, hi) in span.items():
            y = _num(now.get(col))
            if y is not None and not (lo / LARGE <= y <= hi * LARGE):
                out.append(f"a new row ({now.get(cols[0])}), {col}: {y:g}, beside {lo:g} to {hi:g} in the table now")
    return out


@tool(mirrors="PUT /api/table/{sheet}", writes=True)
def edit_rate_table(sheet: str, changes: list[dict] | None = None, rows: list | None = None, based_on: str = "",
                    large_change_confirmed: bool = False, base_version: int | None = None) -> dict:
    """Edit a table of the rate master and save it, as Rates and settings > Mill rate card does when a person edits a table and presses
    Save. THIS CHANGES THE RATES EVERY COSTING USES, FOR EVERYONE, from the moment it is saved; the person must confirm
    first. [RATE RULE]
    Give either `changes` or `rows`:
    - changes: the cells to change, each {"row": 12, "column": "Rate Rs/kg", "old": 345, "new": 352}, with the row number
      and the old figure as rate_table shows them now, one change per cell. A change whose old figure is not what the
      table holds now is refused (someone may have changed it since), and nothing is saved.
    - rows: the whole table, every row in order, each a list in rate_table's column order or an object with every column;
      a row left out is removed, a new row added. Use it to add or remove rows. based_on: the `stamp` rate_table gave
      with the table you read; if the table has changed since, nothing is saved.
    A figure moved to more than twice, or under half, what it was (or away from zero), a row whose key changed taken
    against the row it was, or a new row's figure beyond twice the table's highest or under half its lowest, is refused
    unless large_change_confirmed is true: set it only after telling the person the old and the new figure of each such cell and
    hearing them confirm that figure. The save is checked as on the screen: numbers where numbers belong, no rate below
    zero (or zero, for a rate always paid), no blank or repeated key, and the example fabric must still cost; anything
    wrong and nothing is saved. base_version (optional): the rate_version rate_table gave; if anyone saved the rates since,
    nothing is saved (409): read the table again. Without it, the save is still refused if the rates change between this
    call's own read and its write. The rate master as it was is kept (the database keeps every
    version). The answer lists every cell that changed, old and new, and the rows added and removed. Recorded as
    "AI assistant" on the database."""
    s = _s()
    from rules.common import Refused
    at, m = s.common.get_masters_at()
    s.rates.check_base(s.rates.base_seen({"base_version": base_version}), at)      # given and stale: "since you opened" words
    if sheet not in s.rates.EDITABLE or sheet not in m:
        s.rates.save_table(sheet, {"columns": [], "rows": []}, who=caller_name())        # the screen's own refusal, in its words
    if (changes is None) == (rows is None):
        raise Refused(400, "Give either `changes` (the cells to change) or `rows` (the whole table), not both and not neither. Nothing was saved.")
    before = s.common.records(m[sheet])
    cols = before["columns"]
    if changes is not None:
        new_rows, wrong, seen = [list(r) for r in before["rows"]], [], set()
        if not changes:
            raise Refused(400, "No change was given. Nothing was saved.")
        for ch in changes:
            if not isinstance(ch, dict) or "row" not in ch or "column" not in ch or "new" not in ch:
                raise Refused(400, 'Each change needs "row", "column", "old" and "new". Nothing was saved.')
            try:
                n = int(ch["row"])
            except (TypeError, ValueError):
                n = 0
            if not 1 <= n <= len(new_rows):
                raise Refused(400, f"Row {ch['row']} is not in {sheet} (rows 1 to {len(new_rows)}). Nothing was saved.")
            if ch["column"] not in cols:
                raise Refused(400, f"'{ch['column']}' is not a column of {sheet}: {', '.join(cols)}. Nothing was saved.")
            if (n, ch["column"]) in seen:
                raise Refused(400, f"Row {n}, {ch['column']} is changed twice in one call: give one change per cell, from the figure the table "
                                   "holds now to the new one. Nothing was saved.")
            seen.add((n, ch["column"]))
            i = cols.index(ch["column"])
            if "old" not in ch:
                raise Refused(400, f'Say the figure row {n}, {ch["column"]} holds now ("old"), as you told the person. Nothing was saved.')
            if not _same(new_rows[n - 1][i], ch["old"]):
                wrong.append(f"row {n}, {ch['column']}: the table holds {new_rows[n - 1][i]!r} now, not {ch['old']!r}")
            new_rows[n - 1][i] = ch["new"]
        if wrong:
            raise Refused(409, "The table does not hold the old figures given (" + "; ".join(wrong) + "). Read it again with rate_table and "
                               "tell the person the figures as they are now. Nothing was saved.")
    else:
        if not based_on:
            raise Refused(400, "To save the whole table, give based_on: the stamp rate_table gave with the table you read and "
                               "showed the person. Nothing was saved.")
        if based_on != _stamp(before):
            raise Refused(409, f"{sheet} has changed since the table you read (its stamp is not {based_on} any more). Read it again with "
                               "rate_table, and tell the person what changed. Nothing was saved.")
        new_rows = []
        for n, r in enumerate(rows, start=1):
            if isinstance(r, dict):
                gone = [c for c in cols if c not in r]
                if gone:
                    raise Refused(400, f"Row {n} has no {', '.join(repr(c) for c in gone)}: every row gives every column, as rate_table "
                                       "gave it (a column left out would be emptied). Nothing was saved.")
                new_rows.append([r[c] for c in cols])
            elif isinstance(r, list) and len(r) == len(cols):
                new_rows.append(list(r))
            else:
                raise Refused(400, f"Each row is a list of {len(cols)} values in this order: {', '.join(cols)} (or an object with every "
                                   "column). Nothing was saved.")
    large = _large(_table_changes(sheet, before, {"columns": cols, "rows": new_rows}), before)
    if large and not large_change_confirmed:
        raise Refused(409, "These figures move to more than twice, or under half, what they are now: " + "; ".join(large) + ". Tell the "
                           "person the old and the new figure; only if they confirm it, call again with large_change_confirmed true. Nothing was saved.")
    # the version the old figures and the stamp were checked on: a save by anyone since is refused (409), never overwritten
    out = s.rates.save_table(sheet, {"columns": cols, "rows": new_rows, "base_version": base_version}, who=caller_name(), base=at)
    return dict(out, sheet=sheet, changed=_table_changes(sheet, before, s.common.records(s.common.get_masters()[sheet])), recorded_as=_recorded(),
                kept="The rate master as it was before this save is kept: put it back by saving the old figures again.")


@tool(mirrors="POST /api/cotton", writes=True)
def add_cotton_price(date: str, price_per_candy: float, source: str = "", large_change_confirmed: bool = False,
                     base_version: int | None = None) -> dict:
    """Add one cotton price to the rate master (Shankar-6, rupees per candy), as Market prices > Cotton prices does. THIS CHANGES
    THE RATE MASTER FOR EVERYONE; the person must confirm first. [RATE RULE] Tell them the date, the price, and
    the latest price held now (cotton_prices). date: YYYY-MM-DD. source: where the price is from (for example
    "CAI, 27 Nov 2026"); "Typed in the tool" when empty. A date still to come is refused (on the screen too). A price more
    than twice, or under half, the newest one held is refused unless large_change_confirmed is true: set it only after
    telling the person both figures and hearing them confirm this one. base_version (optional): the rate_version rate_table
    gave; if anyone saved the rates since, nothing is added (409). Recorded as "AI assistant" on the database."""
    import pandas as pd
    s = _s()
    cot = s.common.get_masters()["Cotton_Prices"].reset_index(drop=True)
    s6 = s.common.shankar6_prices(cot)          # the newest Shankar-6 price: never a CCI or Cotlook row kept beside it
    newest = None if s6.empty else int(s6.index[-1])
    was = None if newest is None else _rows_as_dicts(s.common.records(cot.iloc[[newest]]), newest + 1)[0]
    x, y = _num((was or {}).get("Price")), _num(price_per_candy)
    try:            # a bad date, a date to come, or a price of 0 or below: the rule's own refusal comes first
        sound = pd.Timestamp(date).date() <= clock.today_india() and x and y and x > 0 and y > 0
    except Exception:
        sound = False
    if sound and _far(x, y) and not large_change_confirmed:
        from rules.common import Refused
        raise Refused(409, f"Rs {y:,.0f} a candy is more than twice, or under half, the newest price held (Rs {x:,.0f} on {was['Date']}). Tell the "
                           "person both figures; only if they confirm this one, call again with large_change_confirmed true. Nothing was added.")
    out = s.rates.add_cotton({"date": date, "price": price_per_candy, "source": source, "base_version": base_version}, who=caller_name())
    now = s.common.get_masters()["Cotton_Prices"]
    return dict(out, added=_rows_as_dicts(s.common.records(now.tail(1)), len(now))[0], latest_before=was, recorded_as=_recorded())


def _intake(out):
    """Bring in prices: what was read, and the next step."""
    if out.get("kind") == "tables":
        return {"kind": "tables", "token": out["token"], "source": out["source"],
                "tables": {k: {"columns": v["columns"], "first_rows": v["rows"]} for k, v in out["sheets"].items()},
                "next": "Choose the table and its columns with intake_map_columns (this token, the table's name, and the columns holding the "
                        "count and the rate; the high rate, yarn and date columns if there are any). Nothing has been added."}
    return dict(out, next="These rows are read but not added. Show them to the person; with their yes, add the ones to keep with intake_add_rows "
                          "(each row in this column order) to the market reference, or as dated yarn rates with intake_add_dated_rates "
                          "(each row given its yarn of the yarn master and whether its price includes GST, with this read_token). Nothing has been added.")


@tool(mirrors="POST /api/intake/file", writes=True, destructive=False)
def intake_file(file_base64: str, file_name: str) -> dict:
    """Bring in prices (Market prices > Yarn prices > Bring in prices), step 1, from a file the person gives: an Excel or CSV price list, a PDF,
    or a picture, sent as base64 with its name (the ending says how to read it). An Excel or CSV file comes back as its
    tables (first 15 rows of each) with a token for intake_map_columns; a PDF as the price lines read from it; a picture as
    an empty table (its rates are typed in). NOTHING IS ADDED TO THE RATES here: that is intake_add_rows. A PDF or picture
    is kept on the server as the source, so a rate can be traced back to it; that is all this step keeps (the copy is
    named by its time, not by who brought it, on the screen too). Confirm the file with the person first."""
    return _intake(_s().rates.intake_file(file_name, _file_bytes(file_base64, file_name)))


@tool(mirrors="POST /api/intake/link", writes=True, destructive=False, outside=True)
def intake_page(url: str) -> dict:
    """Bring in prices, step 1, from a public web page (its address): its tables come back with a token for
    intake_map_columns, or, with no tables, the price-like lines in its text. RIGHTPRICE'S SERVER FETCHES THAT ADDRESS
    ITSELF: confirm the address with the person first. Only public http or https addresses are read (never this machine,
    a private network or the cloud's own link-local addresses); a page behind a login cannot be read. Nothing is added to
    the rates here. Never put a key in the address: a price service that needs a key is brought in by the person on the
    screen (a key is never given in a chat)."""
    return _intake(_s().rates.intake_link({"url": url}))


@tool(mirrors="POST /api/intake/map")
def intake_map_columns(token: str, table: str, count_column: str, rate_column: str, high_rate_column: str = "",
                       yarn_column: str = "", date_column: str = "") -> dict:
    """Bring in prices, step 2: which columns of a table read by intake_file or intake_page hold the count and
    the rate (Rs per kg; with a high rate column, the rate column is the low end), and the yarn and the date if the table
    has them. The rows read come back to check with the person (a row without a rate is dropped). Nothing is added here.
    token and table: as step 1 gave them."""
    return _intake(_s().rates.intake_map({"token": token, "sheet": table, "count": count_column, "low": rate_column,
                                          "high": high_rate_column or None, "yarn": yarn_column or None, "date": date_column or None}))


@tool(mirrors="POST /api/intake/add", writes=True)
def intake_add_rows(rows: list, source: str = "", base_version: int | None = None) -> dict:
    """Bring in prices, last step: add the checked rows to the rate master's market reference (the table Market_Yarn,
    which the Yarn prices page sets the yarn master against). THIS CHANGES THE RATE MASTER FOR EVERYONE; the person must
    confirm first. [RATE RULE] Show them the rows to be added and get their yes.
    rows: as intake_map_columns (or step 1, for a PDF) returned them, each a list in the order Date, Yarn, Count,
    Low Rs/kg, High Rs/kg, Source (or an object by those names); a row needs at least a count and a low rate. source: the
    file or page they came from, for rows without one. base_version (optional): the rate_version rate_table gave; if anyone
    saved the rates since, nothing is added (409). Recorded as "AI assistant" on the database."""
    s = _s()
    cols = s.rates.pi.STAGE_COLS
    shaped = [[r.get(c) for c in cols] if isinstance(r, dict) else r for r in rows or []]
    return dict(s.rates.intake_add({"rows": shaped, "source": source, "base_version": base_version}, who=caller_name()), recorded_as=_recorded())


# ------------------------------------------------------------------ dated yarn rates (stage 5; a database only)
def _dated():
    from rules import dated
    return dated


@tool(mirrors="GET /api/dated-rates")
def dated_rates() -> dict:
    """Dated yarn rates (Market prices > Yarn prices): a yarn's rate for a month, so a purchase order is costed on the yarn rates
    of its order month (quotes and Cost a fabric stay on today's rates). Gives the rule they follow, every rate in force
    (yarn, month, rate, low and high, what it rests on, who entered it, its id for remove_dated_rate), the ones removed
    or replaced lately, the yarn master's yarns with today's rate, and how many purchase-order fabrics each month has a
    dated rate for. Kept in the database."""
    p = _dated().page()
    return {"rule": p["rule"], "this_month": p["this_month"], "in_force": p["entries"], "removed_or_replaced_lately": p["history"],
            "yarns": p["yarns"], "rests_on_choices": p["rests_on"], "orders_by_month": p["orders"], "rate_limits_rs_per_kg": p["limits"],
            "first_month": p["first_month"], "market_file": p["market_file"]}


@tool(mirrors="GET /api/dated-rates/market")
def dated_market_preview() -> dict:
    """What loading the market history in hand (Yarn_Inteliigence_Master.xlsx) as dated yarn rates would do: each monthly
    rate it gives (only yarns surely in the yarn master), whether it is new, changed, unchanged, kept (a person's rate
    stays) or held (a person removed it), and every row it leaves out, with why. Changes nothing."""
    return _dated().market_preview()


@tool(mirrors="POST /api/dated-rates", writes=True)
def add_dated_rate(yarn_key: str, month: str, rests_on: str, rate: float | None = None, low: float | None = None,
                   high: float | None = None, gst: bool = False, note: str = "") -> dict:
    """Enter a dated yarn rate, as Market prices > Yarn prices does: a yarn of the yarn master, a month (YYYY-MM, one that has
    begun), what it rests on ("circular", "price list", "quote", "invoice", "other" with the document named in `note`, or
    "none": then it is kept as a placeholder), whether the price includes GST, and the rate in rupees a kilo (or a low and
    a high: their midpoint). It takes the place of any earlier rate for that yarn and month (kept, marked replaced); a
    rate with GST never takes the place of one without GST. THIS CHANGES THE YARN RATES PURCHASE ORDERS OF THAT MONTH ARE
    COSTED ON, FOR EVERYONE; the person must confirm first. [RATE RULE] Recorded as entered by "AI assistant"."""
    payload = {"yarn_key": yarn_key, "month": month, "rests_on": rests_on, "rate": rate, "low": low, "high": high, "gst": gst, "note": note}
    return dict(_dated().add(payload, who=caller_name()), recorded_as=caller_name())


@tool(mirrors="POST /api/dated-rates/remove", writes=True)
def remove_dated_rate(rate_id: int) -> dict:
    """Take one dated yarn rate out, as Market prices > Yarn prices does (rate_id from dated_rates). Purchase orders of that month
    then use today's rate for that yarn, unless another rate is entered. THIS CHANGES HOW THOSE ORDERS ARE COSTED, FOR
    EVERYONE; the person must confirm the yarn, the month and the rate first. [RATE RULE] The rate is kept, marked removed
    by "AI assistant", and loading the market history does not bring it back."""
    return dict(_dated().remove({"id": rate_id}, who=caller_name()), recorded_as=caller_name())


@tool(mirrors="POST /api/dated-rates/market", writes=True)
def load_market_dated_rates() -> dict:
    """Load the market history's monthly rates as dated yarn rates, as Market prices > Yarn prices does (see dated_market_preview
    first, and show the person what it would add). Only the yarns surely in the yarn master; a rate a person entered
    stays, a rate a person removed is not brought back, and a load that changes nothing writes nothing. THIS CHANGES THE
    YARN RATES PURCHASE ORDERS ARE COSTED ON, FOR EVERYONE; the person must confirm first. [RATE RULE] Recorded as entered
    by "AI assistant"."""
    return dict(_dated().market_load(who=caller_name()), recorded_as=caller_name())


@tool(mirrors="GET /api/yarn-backfill")
def yarn_backfill_preview(from_month: str, to_month: str = "") -> dict:
    """What Market prices > Yarn prices' "Fill from web indices" would write for past months (from_month to to_month, YYYY-MM,
    from 2017-01, before the latest month with prices): per month and yarn the proposed Rs/kg (the latest month's price x the
    web index of that month / the index at the latest month), the series it follows and its two readings, or why none (a yarn
    priced in that month already is left as it is). Changes nothing."""
    from rules import yarn_backfill
    return yarn_backfill.preview(from_month, to_month or None, True)


@tool(mirrors="POST /api/yarn-backfill", writes=True)
def yarn_backfill_save(months: list) -> dict:
    """Write the proposals of yarn_backfill_preview for the chosen past months (a list of YYYY-MM) as those months' yarn prices,
    in one save, as the screen's Save does: only yarns with no price in the month (a backfilled one is replaced only when its
    figure changed); each Basis starts "⚠ From web". THIS CHANGES THE YARN RATES PURCHASE ORDERS OF THOSE MONTHS ARE COSTED
    ON, FOR EVERYONE; show the person the preview first: the person must confirm. [RATE RULE] Recorded as entered by the caller."""
    from rules import yarn_backfill
    return dict(yarn_backfill.save({"months": months}, who=caller_name()), recorded_as=caller_name())


@tool(mirrors="POST /api/intake/add-dated", writes=True)
def intake_add_dated_rates(rows: list, read_token: str = "", source: str = "", month: str = "", month_undated: str = "",
                           preview: bool = False) -> dict:
    """Bring in prices, last step, as dated yarn rates instead of the market reference (Bring in prices > Add as dated
    yarn rates). rows: the reviewed rows as intake_map_columns (or step 1) returned them, each with two more values: the
    yarn of the yarn master it is, and whether its price includes GST (true or false): [Date, Yarn, Count, Low Rs/kg,
    High Rs/kg, Source, yarn key, GST]; a row given no yarn key ("") is left out. read_token: as that step returned it;
    the month of each row comes from the dates the server itself read of the document, never from today. month: one month
    (YYYY-MM) for every row instead; month_undated: the month for rows without a date of the document's. preview: true
    only says which month each row would take and which rows need a month, and changes nothing: call it first and show
    the person. Otherwise THIS CHANGES THE YARN RATES PURCHASE ORDERS OF THOSE MONTHS ARE COSTED ON, FOR EVERYONE; the
    person must confirm first. [RATE RULE] One rate per yarn and month (a range as its midpoint, several prices averaged,
    those without GST before those with). Recorded as entered by "AI assistant"."""
    payload = {"rows": rows or [], "read_token": read_token, "source": source, "month": month or None, "month_undated": month_undated or None,
               "preview": bool(preview)}
    return dict(_dated().intake_add(payload, who=caller_name()), recorded_as=None if preview else caller_name())


@tool(mirrors="POST /api/list/upload", writes=True)
def upload_to_fabric_list(file_base64: str, file_name: str) -> dict:
    """Upload a mill's price sheet as it comes, or a filled RightPrice template, to the fabric list (Bulk upload): an .xlsx
    file sent as base64 with its name. THIS ADDS ROWS TO THE PERSON'S OWN RIGHT COST (with the fixed key: rows only admins
    see) (Right cost, the negotiation pack, quote alerts); the person must confirm the file and the mill
    first. Only complete lines that cost are added; a line with an input missing or that could not be costed is not added,
    with the reason in plain words. A row already in the person's own Right cost is not added twice. Each row is costed on
    today's rates; the answer gives the rows added, those already there, those not added, and the quote alerts raised at
    once. Recorded as "AI assistant" on the database."""
    out = _s().fabric_list.list_upload(file_name, _file_bytes(file_base64, file_name), who=caller_name())
    return {"added": out["added"], "already_on_the_list": out["already"], "read_as": out["kind"], "not_costed": out["not_costed"],
            "alerts": [{"key": f"Fabric list|{a['id']}", "code": a["code"], "flags": [f["text"] for f in a["flags"]]} for a in out["alerts"]],
            "recorded_as": _recorded(), "next": "find_fabrics (source 'Fabric list') or fabric_list gives the rows and their keys."}


def _check_choices(choices, values=True):
    """cost_fabric's checks of the choices: a field it does not know (which the costing would silently leave out), and
    with `values`, a value not among the choices or a typed number that is not one. The words of the refusal, or None."""
    import cost_table
    choices = cost_table.shades_on_table(choices)       # an old shade word (Heavy dark, Bleaching) is its new name
    known = _fields()
    unknown = [k for k in choices if k not in known]
    if unknown:
        return f"Unknown field(s): {', '.join(map(str, unknown))}. Nothing was costed. Use the field names of list_choices: {', '.join(known)}."
    if not values:
        return None
    bad =[f"{k}: {choices[k]!r}" for k, f in known.items() if k in choices and f["choose_from"] and str(choices[k]) not in map(str, f["choose_from"])]
    if bad:
        return "Not among the choices of list_choices: " + "; ".join(bad) + ". Nothing was costed."
    wrong = []
    for k in ("EPI", "PPI", "Finished width (in)", "Reed space (in)", "Quoted price (Rs/m)", "Order quantity (m)"):
        if k in choices and choices[k] not in (None, ""):
            try:
                v = float(choices[k])
                if not math.isfinite(v) or v <= 0:
                    raise ValueError
            except (TypeError, ValueError):
                wrong.append(f"{k}: {choices[k]!r}")
    if wrong:
        return "These must be plain positive numbers (no units, no commas): " + "; ".join(wrong) + ". Nothing was costed."
    return None


@tool(mirrors="POST /api/list/add", writes=True)
def add_fabric_to_list(choices: dict, replaces_key: str = "") -> dict:
    """Add one fabric to the fabric list, as Cost a fabric's "Add to list" does: `choices` as for cost_fabric (with
    "Fabric code", "Supplier", "Quoted price (Rs/m)" and "Order quantity (m)" for a quote). THIS ADDS ROWS TO THE PERSON'S
    OWN RIGHT COST (with the fixed key: rows only admins see); the person must confirm the fabric, the
    mill and the price first. replaces_key: a fabric-list row's key, one of the person's own lines, to update in place (the same
    key; its mill columns, status, remarks and steps stay; each choice changed goes in its Log), as saving it in New cost does. The fabric must cost, or nothing is added
    (the costing's own refusal says why). Recorded as "AI assistant" on the database."""
    s = _s()
    words = _check_choices(choices, values=False)        # a misspelt field would be kept on the row and never costed
    if words:
        return {"error": words.replace("Nothing was costed.", "Nothing was added.")}
    sel = dict(choices)
    old = _id_of(replaces_key) if replaces_key else ""
    if old and _find(f"Fabric list|{old}") is None and old in s.rightcost.line_owners():
        return {"error": "No fabric with that key. Use find_fabrics to get the key."}      # H9: another person's line
    log = s.common.read_log()
    had = bool(old) and "Id" in log.columns and old in set(log["Id"].astype(str))
    if old:
        sel["_id"] = old
    out = s.fabric_list.list_add(sel, who=caller_name())
    return {"added": True, "key": f"Fabric list|{out['id']}", "replaced": f"Fabric list|{old}" if had else None,
            "note": None if had or not old else "No row with that key was on the list, so this was added as a new row.", "recorded_as": _recorded()}


@tool(mirrors="POST /api/list/remove", writes=True)
def remove_fabric_list_rows(keys: list[str]) -> dict:
    """Remove rows from the fabric list, as Bulk upload and Right cost do. THIS REMOVES THE PERSON'S OWN ROWS (whoever sees
    everyone: anyone's), for everyone, with their quote alerts; the person must confirm which rows first (say each code
    and mill). A key of a line the person may not see is not removed: it is listed as not on the list. keys: from find_fabrics, fabric_list or
    quote_alerts ("Fabric list|<id>"). A removed row is kept in the database, marked removed by "AI assistant"."""
    s = _s()
    ids = [_id_of(k) for k in keys or [] if _id_of(k)]
    log = s.common.read_log()
    on = {i: (c, sp) for i, c, sp in zip(log["Id"].astype(str), log["Fabric code"], log["Supplier"])} if "Id" in log.columns else {}
    v, own = s.rightcost.viewer_now(), s.rightcost.line_owners()       # H6/H9: only the lines the person sees
    on = {i: x for i, x in on.items() if v.sees(own.get(i, ""))}
    ids = [i for i in ids if i in on] + [i for i in ids if i not in on]
    if ids and not any(i in on for i in ids):
        return {"removed": 0, "rows": [], "not_on_the_list": [f"Fabric list|{i}" for i in ids], "recorded_as": _recorded()}
    gone = [i for i in ids if i not in on]
    ids = [i for i in ids if i in on]
    out = s.fabric_list.list_remove({"ids": ids}, who=caller_name())
    return {"removed": out["removed"], "rows": [{"key": f"Fabric list|{i}", "code": s.common.clean(on[i][0]), "supplier": s.common.clean(on[i][1])} for i in ids if i in on],
            "not_on_the_list": [f"Fabric list|{i}" for i in gone], "recorded_as": _recorded()}


@tool(mirrors="POST /api/costsheet/upload", writes=True)
def upload_mill_cost_sheet(file_base64: str, file_name: str) -> dict:
    """Upload a mill cost sheet (Rates and settings > Mill rate card > Mill cost sheets): an .xlsx on RightPrice's cost sheet template, sent as base64
    with its name. THIS ADDS ROWS EVERYONE SEES on Mill cost sheets, and may make new drafts; it changes no rate. A mill's
    sheet sent again takes the place of that mill's earlier rows for the same fabric codes. The person must confirm the
    file first. Recorded as "AI assistant" on the database."""
    out = _s().costsheets.costsheet_upload(file_name, _file_bytes(file_base64, file_name), who=caller_name())
    return dict(out, recorded_as=_recorded(), next="mill_cost_sheets shows the rows and the drafts.")


@tool(mirrors="POST /api/costsheet/remove", writes=True)
def remove_mill_cost_sheet_rows(ids: list[str] | None = None, upload: str = "") -> dict:
    """Remove rows from Mill cost sheets, as its screen does: by row id (mill_cost_sheets), or every row of one upload
    (its `upload` name). THIS REMOVES THE ROWS FOR EVERYONE (they are not kept, and who removed them is not recorded, on
    the screen too), and the drafts resting on them; it changes no rate. The person must confirm which rows first."""
    return dict(_s().costsheets.costsheet_remove({"ids": ids or [], "upload": upload or None}),
                recorded_as="nobody: removed mill cost sheet rows are deleted, with no record of who removed them (on the screen too)")


@tool(mirrors="POST /api/costsheet/apply", writes=True)
def apply_cost_sheet_drafts(drafts: list[dict], large_change_confirmed: bool = False, base_version: int | None = None) -> dict:
    """Apply drafts from Mill cost sheets to the rate master, as its screen does when the person ticks drafts and applies
    them. THIS CHANGES THE RATES EVERY COSTING USES, FOR EVERYONE; the person must confirm first. [RATE RULE] For each
    draft tell them the rate, its figure now and the proposed figure (mill_cost_sheets), and which mills it comes from.
    drafts: each {"id": ..., "now": ..., "proposed": ...}, with the two figures exactly as mill_cost_sheets gave them and
    you told the person; a draft whose figures have changed since (more sheets came in, or a rate was changed) is refused
    and nothing is applied. A draft that moves a rate to more than twice, or under half, what it is is refused unless
    large_change_confirmed is true: set it only after the person confirms that figure. base_version (optional): the
    rate_version rate_table gave; if anyone saved the rates since, nothing is applied (409). The rate master as it was is
    kept first. Recorded as "AI assistant" on the database."""
    from rules.common import Refused
    if not isinstance(drafts, list) or not all(isinstance(d, dict) and {"id", "now", "proposed"} <= set(d) for d in drafts):
        raise Refused(400, 'Give each draft as {"id", "now", "proposed"}: the figures you told the person. Nothing was applied.')
    far = [f"{d['id']}: {_num(d['now']):g} to {_num(d['proposed']):g}" for d in drafts
           if _num(d["now"]) is not None and _num(d["proposed"]) is not None and _far(_num(d["now"]), _num(d["proposed"]))]
    if far and not large_change_confirmed:
        raise Refused(409, "These drafts move a rate to more than twice, or under half, what it is: " + "; ".join(far) + ". Tell the person the "
                           "old and the new figure; only if they confirm it, call again with large_change_confirmed true. Nothing was applied.")
    out = _s().costsheets.costsheet_apply({"ids": [str(d["id"]) for d in drafts],
                                           "expect": {str(d["id"]): {"now": d["now"], "proposed": d["proposed"]} for d in drafts},
                                           "base_version": base_version}, who=caller_name())
    return dict(out, recorded_as=_recorded())


@tool(mirrors="POST /api/item-status", writes=True)
def set_fabric_status(key: str, status: str | None = None, remarks: str | None = None) -> dict:
    """Set a fabric's Status and/or Remarks in Right cost, as its Item tab does. THIS CHANGES WHAT EVERYONE SEES: status and
    remarks are kept on the server for every user. The person must confirm first. key: from find_fabrics. status: one of
    "Not started", "To negotiate", "In negotiation", "Agreed", "Dropped" (left out: kept as it is). remarks: the note
    (left out: kept as it is; "" clears it). Recorded as "AI assistant", with when."""
    from rules import items
    from rules.common import Refused
    if _find(key) is None:
        return {"error": "No fabric with that key. Use find_fabrics to get the key."}
    change = {k: v for k, v in (("status", status), ("remarks", remarks)) if v is not None}
    if not change:
        raise Refused(400, "Give a status or remarks (or both). Nothing was changed.")
    d = items.change({"changes": {key: change}}, who=caller_name())
    return {"done": "changed" if d["changed"] else "nothing changed (already so)", "now": d["items"].get(key), "recorded_as": caller_name()}


@tool(mirrors="POST /api/app-settings", writes=True)
def set_trust_settings(values: dict) -> dict:
    """Change Right cost's "Tool unsure" thresholds, as Rates and settings > Calculation settings does (GP, 30 Nov 2026: they are
    settings). THIS CHANGES WHAT EVERYONE SEES: which verdicts are Firm, and so the firm rupee figures on the supplier pages,
    the Suppliers tab and the Dashboard. No costing number or rate changes. Change one only when the person explicitly asked for that change, telling them the old figure and the new one first; the person must confirm.
    values: any of "trust_group_far" (times the should-cost, default 1.5), "trust_group_orders" (orders, default 3),
    "trust_gap_pct" (% above should-cost, default 30), "trust_gap_purchases" (purchases, default 3). Recorded as "AI assistant"."""
    from rules import app_settings
    d = app_settings.change({"values": values}, who=caller_name())
    return {"now": {x["name"]: x["value"] for x in d["settings"]}, "recorded_as": caller_name()}


@tool(mirrors="POST /api/alerts/seen", writes=True)
def mark_alerts_seen(keys: list[str] | None = None, bring_back: bool = False, bring_all_back: bool = False) -> dict:
    """Mark quote alerts seen, or bring them back, as the Dashboard and Right cost do. THIS CHANGES WHAT EVERYONE SEES: an
    alert marked seen leaves the Dashboard, the Right cost count and Bulk upload for every user. The person must confirm
    which alerts first. keys: from quote_alerts ("Fabric list|<id>"). bring_back: true brings those back. bring_all_back:
    true brings every seen alert back. Recorded as "AI assistant" on the database."""
    from rules.common import Refused
    s = _s()
    ids = [_id_of(k) for k in keys or [] if _id_of(k)]
    if not bring_all_back:
        every = s.alerts.alerts()["all"]
        if not ids:
            raise Refused(400, "Say which alerts (their keys from quote_alerts). Nothing was changed.")
        unknown = [i for i in ids if i not in every]
        wrong = [i for i in ids if i in every and every[i]["state"] != ("seen" if bring_back else "live")]
        if unknown:
            raise Refused(400, "Not an alert now: " + ", ".join(f"Fabric list|{i}" for i in unknown) + " (no such row, or its flags have gone). "
                               "Use quote_alerts for the keys. Nothing was changed.")
        if wrong:
            raise Refused(400, ("Not marked seen, so there is nothing to bring back: " if bring_back else "Already marked seen, or cleared by "
                                "an agreed price: ") + ", ".join(f"Fabric list|{i}" for i in wrong) + ". Nothing was changed.")
    a = s.alerts.alerts_seen({"ids": ids, "undo": bool(bring_back), "restore": bool(bring_all_back)}, who=caller_name())
    return {"done": "all seen alerts brought back" if bring_all_back else ("brought back: " if bring_back else "marked seen: ") + (", ".join(ids) or "nothing (no keys given)"),
            "alerts_to_look_at_now": a["count"], "marked_seen": a["seen"], "cleared_by_agreement": a["agreed"], "recorded_as": _recorded()}


@tool(mirrors="POST /api/draft", writes=True, destructive=False, outside=True)
def draft_message_to_mill(mill: str = "", keys: list[str] | None = None, ask: str = "both", writer: str = "", contact: str = "") -> dict:
    """Draft an e-mail and a WhatsApp message to one mill, as "Draft a message to the mill" does: on the fabrics worth
    raising with it, following the tracker (a counter already made is the price named; an agreed fabric is left out).
    NOTHING IS SENT AND NOTHING IS KEPT: give the draft to the person to read, change and send themselves. mill: a mill's
    name, for every fabric worth raising with it; or keys: fabrics of one mill (from find_fabrics). ask: "breakup" (the
    cost break-up), "price" (a revised price) or "both". writer: the buyer's name; contact: the mill's contact. With the
    Claude key set on the server the wording is written by Claude (the figures go to Anthropic's API, as on the screen);
    otherwise a fixed template is filled, and the answer says so. WITH THE KEY SET, THE FIGURES OF THOSE FABRICS LEAVE
    RIGHTPRICE for Anthropic's API: confirm with the person first."""
    scope = {"type": "rows", "keys": list(keys)} if keys else ({"type": "supplier", "mill": mill} if mill else {})
    return _s().drafts.draft_message({"scope": scope, "ask": ask, "writer": writer, "contact": contact})


@tool(mirrors="POST /api/negotiations/remove", writes=True)
def remove_tracker_step(key: str, step_id: str) -> dict:
    """Remove any negotiation step from a fabric, as an admin can on the fabric's Negotiation tab, whoever recorded it
    (step ids from tracker_steps). THIS CHANGES DATA EVERYONE SHARES, and what was won: removing the mill's first quote
    makes its next quote the first. The person must confirm the fabric and the step (kind, price, date, who recorded it)
    first. The step is kept in the fabric's Log, marked removed by "AI assistant"."""
    s = _s()
    s.rightcost.owned_or_404([key])         # H9
    rec = s.tracker._negos().get(key) or {}
    step = next((e for e in rec.get("events", []) if str(e.get("id")) == str(step_id)), None)
    s.tracker.negotiation_remove({"key": key, "id": step_id}, who=caller_name())
    rec = s.tracker._negos().get(key) or {}
    return {"removed": True, "removed_step": None if step is None else {"kind": step["kind"], "price_per_m": step["price"], "date": step["date"], "recorded_by": step.get("by") or ""},
            "now": _nego(rec, s.tracker.nego_summary(rec)) if rec.get("events") else {"status": "Not tracked", "steps": []}, "recorded_as": _recorded()}


@tool(mirrors="POST /api/users/add", writes=True)
def add_person(email: str, role: str, name: str = "") -> dict:
    """Let a person into RightPrice (Users and roles > Add): their Microsoft sign-in address, a role (Admin, Rates editor,
    Buyer or Viewer) and their name. THIS CHANGES WHO MAY USE RIGHTPRICE AND WHAT THEY MAY DO; the person must confirm the
    address, the name and the role first (Admin can do everything, users included). Only while permissions are on (the app
    setting RIGHTPRICE_ADMINS), on a database. Recorded in the change record as made by "AI assistant"."""
    from rules import access
    return dict(access.add_person({"email": email, "name": name, "role": role}, assistant=True), recorded_as=caller_name())


@tool(mirrors="POST /api/users/change", writes=True)
def change_person(email: str, role: str | None = None, name: str | None = None, active: bool | None = None) -> dict:
    """Change a person on Users and roles: their role (Admin, Rates editor, Buyer, Viewer), their name, or switch their
    access off (active false) or on again. Only what is given changes. THIS CHANGES WHAT THAT PERSON MAY DO, AT ONCE; the
    person asking must confirm first. The last admin in the list stays an admin, and this tool does not switch off an admin
    or take Admin away (a person does that on Users and roles). Recorded in the change record as made by "AI assistant"."""
    from rules import access
    payload = {"email": email}
    payload.update({k: v for k, v in (("role", role), ("name", name), ("active", active)) if v is not None})
    return dict(access.change_person(payload, assistant=True), recorded_as=caller_name())


@tool(mirrors="POST /api/users/permissions", writes=True)
def change_role_permissions(changes: list[dict]) -> dict:
    """Give a role a permission or take one away, as the grid on Users and roles does: changes, each {"role": "Buyer",
    "permission": "page:forecast", "allowed": false} (permission keys from users_and_roles). THIS CHANGES WHAT EVERYONE IN
    THAT ROLE MAY DO, AT ONCE; the person must confirm first. Admin always has everything, and user admin stays Admin's
    alone. Recorded in the change record as made by "AI assistant"."""
    from rules import access
    return dict(access.set_permissions({"changes": changes}, assistant=True), recorded_as=caller_name())


# ------------------------------------------------------------------ stage 2: the purchase history and Fab groups (a database only)
def _purch():
    from rules import fab_groups, purchases
    return purchases, fab_groups


@tool(mirrors="GET /api/purchases/uploads/{upload_id}")
def purchase_upload_status(upload_id: int) -> dict:
    """Where one purchase-file upload stands, as Purchase files shows it: waiting, being read, read or failed; what it
    covers (its latest document date) and when it was saved; the order lines kept, new, changed, already in, not used, the
    lines it shows removed and the rows left out with why (the first 300); which uploads covering the same orders it won
    over because it was saved later, or lost to because they were (summary.saved_later_than, saved_earlier_than, with
    their saved times); and what it and the purchase history disagree on where even the saved dates cannot tell (the
    history's figures kept until a person settles them). Changes nothing."""
    up = _purch()[0].upload_detail(upload_id)
    up.pop("skipped", None)
    return up


@tool(mirrors="POST /api/purchases/upload", writes=True)
def upload_purchase_file(file_base64: str, file_name: str) -> dict:
    """Upload a purchase-order file as SAP exports it (.xlsx, sent as base64 with its name), as Purchase files does: it is
    read in the background (purchase_upload_status says where it stands). THIS ADDS TO AND CHANGES THE PURCHASE HISTORY
    EVERYONE SEES (each order line once; a file newer than what is held, or covering the same orders and saved later,
    changes or removes lines; Fab groups, price over time, and every purchase's costing and verdict follow: the brain costs
    what moved in the background, purchase_costing_status); the person must confirm the file first. Recorded as uploaded by "AI assistant"."""
    out = _purch()[0].upload(file_name, _file_bytes(file_base64, file_name), who=caller_name())
    return dict(out, recorded_as=caller_name(), next="purchase_upload_status with this upload_id says where it stands")


@tool(mirrors="GET /api/freight-rates")
def freight_rates() -> dict:
    """Freight rates by lane (Rates and settings > Freight charges; GP, 1 Dec 2026: prices paid include freight and exclude GST): every lane
    seen in the bulk purchases (mill group, SAP supplier code, factory location, receiving plant) with the rate in force today
    and how it was found, every rate entered (never overwritten), the suppliers' factory locations, and the rule a purchase
    line finds its rate by."""
    from rules import freight
    return freight.page()


@tool(mirrors="POST /api/freight-rates", writes=True)
def set_freight_rate(plant: str, rs_per_kg: float, supplier_code: str = "", mill_group: str = "", location: str = "",
                     valid_from: str = "", note: str = "") -> dict:
    """Enter a freight rate (Rs a kg) for a lane: a supplier code (and a factory location where one code serves several) or a
    whole mill group, to a receiving plant, holding from valid_from (today if not given), as Rates and settings > Freight charges does. THIS
    CHANGES EVERY COMPARISON OF THAT LANE'S PRICES PAID WITH SHOULD-COST (a rate is added beside the earlier ones, never over
    them). Change one only when the person explicitly asked for that change, telling them the old figure and the new one
    first; the person must confirm. Recorded as "AI assistant"."""
    from rules import freight
    out = freight.add({"plant": plant, "rs_per_kg": rs_per_kg, "supplier_code": supplier_code, "mill_group": mill_group, "location": location,
                       "valid_from": valid_from, "note": note}, who=caller_name())
    return {"added": out["added"], "recorded_as": caller_name()}


@tool(mirrors="POST /api/freight-rates/location", writes=True)
def set_supplier_location(supplier_code: str, location: str = "") -> dict:
    """A supplier code's factory location (empty: none), so its lines find the freight rate of that location, as Rates and
    settings > Freight charges does. THIS CHANGES WHICH FREIGHT RATE THAT SUPPLIER'S PURCHASES TAKE. Change it only when the person
    explicitly asked for that change, telling them the old figure and the new one first; the person must confirm.
    Recorded as "AI assistant"."""
    from rules import freight
    freight.set_location({"supplier_code": supplier_code, "location": location}, who=caller_name())
    return {"supplier_code": supplier_code, "location": location, "recorded_as": caller_name()}


@tool(mirrors="GET /api/purchases/samples")
def samples_vs_bulk(group: str = "", mill: str = "") -> dict:
    """Samples (orders 321, M70: never in prices) against bulk purchases and should-cost over time, for a Fab group (F0001)
    and optionally one mill, as Purchases > Samples vs bulk shows them; with no group, the groups that have samples."""
    return _purch()[0].samples_vs_bulk(group, mill)


@tool(mirrors="GET /api/purchases/purge")
def purge_other_series_dry_run() -> dict:
    """The dry run of deleting the purchase lines of the series not kept (GP, 1 Dec 2026: only bulk 331/M33, sample 321/M70
    and return to supplier 930 are kept): how many lines would go, per series (the order number's start), the mills left
    with no line, the backups taken so far, and `plan`: the fingerprint purge_other_series must be given. Changes nothing."""
    return _purch()[0].purge_plan()


@tool(mirrors="POST /api/purchases/purge", writes=True)
def purge_other_series(plan: str = "", confirm: str = "") -> dict:
    """Delete FOR GOOD every purchase line of a series not kept (GP's explicit instruction, 1 Dec 2026), and the mills left
    with no line, after writing every deleted row (all its columns) into a backup kept in the database (its download address
    is in the answer: /api/purchases/purge/backup/<id>, for GP). Two steps: run purge_other_series_dry_run, show the person
    what goes, then call this with its `plan` and confirm="DELETE"; a plan that no longer matches is refused. Fabric codes
    and Fab groups stay. THIS REMOVES PURCHASE LINES EVERYONE SEES AND CANNOT BE UNDONE (only the backup holds them); the
    person must confirm. Recorded as "AI assistant"."""
    return dict(_purch()[0].purge_other_series({"plan": plan, "confirm": confirm}, who=caller_name()), recorded_as=caller_name())


@tool(mirrors="GET /api/purchases/plm-missing")
def purchase_codes_missing_in_fab_library(limit: int = 200) -> dict:
    """The purchase codes (bulk and sample) the Fab library does not have, or has without a construction field the costing
    needs (which ones), and the other codes not costed with why: what GP completes in the Fab library (Purchases > Fabric
    has it as an Excel). `limit` rows (the count is of all)."""
    rows = _purch()[0].plm_missing()
    n = max(1, min(int(limit or 200), 5000))
    return {"codes": len(rows), "rows": rows[:n], "download": "/api/purchases/plm-missing"}


@tool(mirrors="POST /api/purchases/read-again", writes=True)
def read_purchase_files_again(upload_id: int | None = None) -> dict:
    """Read again, from the files kept, the purchase files read before every row of a file was stored (GP, 28 Nov 2026:
    they hold only the lines that count), as Purchase files' "Read them again with every line" does; or one upload
    (upload_id). In the background, oldest first; each line keeps the newest file's word. THIS CHANGES THE PURCHASE
    HISTORY EVERYONE SEES (Purchase lines, imports, per-kg lines); the person must confirm first. Recorded as asked by
    "AI assistant"."""
    return dict(_purch()[0].read_again({"upload_id": upload_id} if upload_id is not None else None, who=caller_name()), recorded_as=caller_name(),
                next="purchase_upload_status with each upload_id says where it stands")


@tool(mirrors="POST /api/purchases/disagreements", writes=True)
def settle_purchase_disagreements(upload_id: int, take: str) -> dict:
    """Settle what an upload and the purchase history disagree on (which is newer could not be told from what they cover,
    nor from when they were saved: the same moment, or one without a saved date that can be used; so the history's
    figures were kept): take "file" to use this file's figures for every line the history still holds as it did then, or "kept" to
    keep the history's. THIS CHANGES THE PURCHASE HISTORY EVERYONE SEES (and the price paid, metres and verdicts that follow
    from it); the person must confirm which upload and which way first. Recorded as settled by "AI assistant"."""
    return dict(_purch()[0].settle({"upload_id": upload_id, "take": take}, who=caller_name()), recorded_as=caller_name())


@tool(mirrors="POST /api/purchases/price-check", writes=True)
def count_price_to_check(line_id: int, count: bool = True) -> dict:
    """Count a purchase line held apart as a "price to check in SAP" (priced more than ten times, or under a tenth of, its
    code's other purchases) after all (count true), or hold it apart again (count false), as Purchase files and the price
    popup do; line_id as purchase_upload_status (summary.price_checks) lists it. THIS CHANGES THE PRICE PAID, METRES AND
    VERDICTS EVERYONE SEES for that fabric code; the person must have checked the price in SAP and confirm first.
    Recorded as counted by "AI assistant"."""
    return dict(_purch()[0].count_held_price({"line_id": line_id, "count": count}, who=caller_name()), recorded_as=caller_name())


@tool(mirrors="POST /api/groups/merge", writes=True)
def merge_fab_groups(code: str, into: str, confirm: bool = False) -> dict:
    """Merge one Fab group into another, as Fab groups does: its fabric codes count in the other from then on; its code is
    kept and never handed out again. When the two differ in more than width or finish nothing is merged and the answer
    lists the differences: call again with confirm true only after the person has seen them and said yes. THIS CHANGES
    THE FAB GROUPS EVERYONE SEES (their ranges and "priced above the group"); the person must confirm first. Recorded as
    merged by "AI assistant"."""
    return dict(_purch()[1].merge({"code": code, "into": into, "confirm": confirm is True}, who=caller_name()), recorded_as=caller_name())


@tool(mirrors="POST /api/groups/unmerge", writes=True)
def unmerge_fab_group(code: str) -> dict:
    """Undo a merge of Fab groups (code: the group that was merged into another): it counts on its own again. THIS CHANGES
    THE FAB GROUPS EVERYONE SEES; the person must confirm first. Recorded on the group's page as undone by "AI assistant"."""
    return dict(_purch()[1].unmerge({"code": code}, who=caller_name()), recorded_as=caller_name())



# ------------------------------------------------------------------ the Fab library: the PLM fabric code list (a database only)
def _library():
    from rules import fab_library
    return fab_library


@tool(mirrors="GET /api/fab-library/code/{code}")
def fab_library_code(code: str) -> dict:
    """One fabric code of the Fab library (the PLM fabric code list), as the Fab library page shows it: its 26 values as
    the PLM gives them (content, dye method, weave, counts, EPI, PPI, finished width, finish ...), its construction in one
    line, its Fab group (the one it is in, or, for a code never bought, the group its construction is), its purchases
    (ZLOI left out), which upload gave its specification, and every change a later upload made to it. Changes nothing."""
    return _library().code_page(code)


@tool(mirrors="GET /api/fab-library/search")
def find_in_fab_library(search: str, limit: int = 20) -> dict:
    """Find codes in the Fab library: every word must match the code or its construction ('twill 40s', '136 x 90',
    'yarn dyed oxford'); each with its construction, its Fab group and its purchases. Changes nothing."""
    # as before part F3: nothing searched finds nothing (not every code), and at most 200 codes
    if not str(search or "").strip():
        lib = _library().search("", 1)
        return dict(lib, results=[], total=0, more=False, limit=max(1, min(int(limit or 20), 200)))
    return _library().search(search, max(1, min(int(limit or 20), 200)))


@tool(mirrors="GET /api/fab-library/uploads/{upload_id}")
def fab_library_upload_status(upload_id: int) -> dict:
    """Where one upload of the PLM fabric code list stands, as the Fab library page shows it: waiting, being read, read or
    failed; the codes new, corrected, the same, kept from earlier uploads, the rows repeated or without a code, the codes
    with blank EPI, PPI, width or counts; and the purchase history grouped and costed again on it. Changes nothing."""
    up = _library().upload_detail(upload_id)
    return up


@tool(mirrors="POST /api/fab-library/upload", writes=True)
def upload_fab_library(file_base64: str, file_name: str) -> dict:
    """Upload the PLM fabric code list to the Fab library, as the Fab library page does: a .csv with the 26 columns
    of the PLM extract, a .zip holding that one .csv (send the .zip: the full list is about 4 MB zipped, and a file sent
    here may be at most 25 MB), or an .xlsx; sent as base64 with its name, read in the background
    (fab_library_upload_status says where it stands). THIS CHANGES THE SPECIFICATIONS EVERYONE SEES: from then on the
    purchase history takes every code's PLM specification from the library; codes whose specification changed are moved to
    their Fab group and costed again at once (the Fab groups, the price popup and Right cost's purchase-order rows follow).
    The person must confirm the file first. Recorded as uploaded by "AI assistant"."""
    out = _library().upload(file_name, _file_bytes(file_base64, file_name), who=caller_name())
    return dict(out, recorded_as=caller_name(), next="fab_library_upload_status with this id says where it stands")



# ------------------------------------------------------------------ every purchase line, order types, exchange rates (GP, 28 Nov 2026)
@tool(mirrors="GET /api/purchases/lines")
def purchase_lines(order_type: str = "", sourcing: str = "", unit: str = "", currency: str = "", mill: str = "", month: str = "",
                   group: str = "", code: str = "", counts: str = "", page: int = 1, size: int = 100) -> dict:
    """Every stored line of the purchase files, as Purchase lines shows it, filtered: order_type (Bulk, Letter of intent,
    Sampling, Stock transfer, Return, Other), sourcing (Domestic or Import), unit (M, KG ...), currency (INR, USD ...), mill
    (its name), month (YYYY-MM), group (a Fab group code), code (a fabric code), counts ("counts": in the figures; "apart":
    not). Each line with its SAP type and order type, quantity and unit, price in the PO's currency per its unit, the exchange
    rate of its month and its price and value in rupees (blank, with why, where no rate is entered), its Fab group and its
    construction. Only domestic bulk orders per metre count in prices, ranges and verdicts. Changes nothing."""
    from rules import purchase_lines as pl
    args = {"order_type": order_type, "sourcing": sourcing, "unit": unit, "currency": currency, "mill": mill, "month": month, "group": group,
            "code": code, "counts": counts, "page": page, "size": size}
    return pl.listing({k: v for k, v in args.items() if v not in ("", None)})


@tool(mirrors="GET /api/purchases/order-types")
def order_types() -> dict:
    """The table of order types (Purchase lines): each SAP purchasing document type, its order type (Bulk counts; ZLOI, a
    letter of intent, is kept apart; Sampling, Stock transfer, Return, Other are stored and shown, in no figure), where the
    mapping is from and how many lines have it; and the types the history has that the table does not (Other). Changes nothing."""
    return _purch()[0].order_types_page()


@tool(mirrors="POST /api/purchases/order-types", writes=True)
def set_order_type(sap_type: str, category: str) -> dict:
    """Put a SAP purchasing document type in an order type (Bulk, Letter of intent, Sampling, Stock transfer, Return, Other),
    as Purchase lines does. THIS CHANGES WHAT COUNTS IN EVERY PRICE, RANGE AND VERDICT EVERYONE SEES: the lines of that type
    are counted again at once (a type moved into Bulk counts from then on). The person must confirm the type and the order
    type first. Recorded as changed by "AI assistant". [RATE RULE]"""
    return dict(_purch()[0].set_order_type({"sap_type": sap_type, "category": category}, who=caller_name()), recorded_as=caller_name())


@tool(mirrors="GET /api/fx-rates")
def exchange_rates() -> dict:
    """The exchange rates by month (Market prices > Exchange rates): rupees per unit of each currency, each with its source (the RBI
    reference rate by default; the rate actually paid where one is entered, which holds for that month), the ones kept but
    replaced, and the months and currencies the purchase history's import lines need, with or without a rate. Changes nothing."""
    from rules import fx
    return fx.rates()


@tool(mirrors="GET /api/fx-daily")
def exchange_rates_daily() -> dict:
    """The exchange rates fetched every working day (Market prices > Exchange rates, GP 17 Dec 2026): FBIL's reference rate (the
    RBI reference rate) for USD and EUR by day, ECB's where FBIL could not be read (marked "ECB (backup)"); each currency's
    last rate with its change against the working day before; the last 7 fetches and their status; the two switches
    (fetch every working day, USD and EUR in the 7 AM message). Each month's rate (exchange_rates) is the average of its
    daily FBIL rates. Changes nothing."""
    from rules import fx_daily
    return fx_daily.page()


@tool(mirrors="POST /api/fx-rates", writes=True)
def add_exchange_rate(currency: str, month: str, rate: float, source: str = "", note: str = "") -> dict:
    """Enter an exchange rate, as Market prices > Exchange rates does: currency (USD, EUR ...), month (YYYY-MM), rate (rupees per unit
    of the currency), source ("RBI reference rate", or "rate paid" for the rate actually paid; none: a Placeholder), note
    (where the figure is from). It takes the place of the month's rate of the same source (kept, marked replaced); a rate
    paid holds over the RBI rate. THIS CHANGES THE RUPEE PRICES OF IMPORT LINES EVERYONE SEES. RULE: enter a rate only when
    the person has given it and its source; never make one up. The person must confirm the rate first. Recorded as entered by
    "AI assistant". [RATE RULE]"""
    from rules import fx
    return dict(fx.add({"currency": currency, "month": month, "rate": rate, "source": source, "note": note}, who=caller_name()), recorded_as=caller_name())



@tool(mirrors="POST /api/fx-rates/import", writes=True)
def import_exchange_rates(file_base64: str, file_name: str) -> dict:
    """Bring in a table of exchange rates as it is (.csv or .xlsx, sent as base64 with its name), as Market prices > Exchange rates
    does: one rate per row, with the columns month (YYYY-MM), currency, rate or rate_inr (rupees per unit), and a source
    column, or days or method for RBI's monthly average ("RBI reference rate (average of 19 daily FBIL rates)"), and a note
    or source_url. Every row is checked first; nothing is entered unless all read. THIS CHANGES THE RUPEE PRICES OF IMPORT
    LINES EVERYONE SEES. RULE: bring in only a table the person has given, from its source; never make one up. The person
    must confirm the table first. Recorded as entered by "AI assistant". [RATE RULE]"""
    from rules import fx
    return dict(fx.import_file(file_name, _file_bytes(file_base64, file_name), who=caller_name()), recorded_as=caller_name())


# ------------------------------------------------------------------ Create cost checks (UI package D): weave merges and limits
@tool(mirrors="GET /api/cost-checks")
def create_cost_checks() -> dict:
    """Create cost's checks (Rates and settings > Calculation settings > Create cost checks): every suggested near-duplicate pair of
    weave names with whether the two cost the same on every route (and by how much where not) and the decision in force
    (kept separate, or merged with the name kept); each typed figure's limits (EPI, PPI, width, reed space, yarn count,
    quote, quantity, extra charge, weaving override) with their defaults; the record of decisions. Changes nothing."""
    from rules import choices
    return choices.view()


@tool(mirrors="POST /api/cost-checks/weave", writes=True)
def decide_weave_pair(a: str, b: str, decision: str, keep: str = "") -> dict:
    """Decide a suggested pair of weave names, as Create cost checks does: decision "separate" (both stay in Create cost's
    drop-down) or "merge" with keep (the name that stays: the other is no longer offered and a costing that had it is
    costed as the kept one). It never changes the rate master. THIS CHANGES WHAT CREATE COST OFFERS EVERYONE. RULE: decide
    only what the person has decided; the person must confirm first. Recorded as decided by "AI assistant". [RATE RULE]"""
    from rules import choices
    return dict(choices.decide_weave({"a": a, "b": b, "decision": decision, "keep": keep}, who=caller_name()), recorded_as=caller_name())


@tool(mirrors="POST /api/cost-checks/limits", writes=True)
def set_create_cost_limit(field: str, lo: float, hi: float) -> dict:
    """Set the range Create cost accepts for one typed figure (field: "EPI", "PPI", "Finished width (in)", "Reed space (in)",
    "Yarn count (Ne)", "Quoted price (Rs/m)", "Order quantity (m)", "Extra charge (Rs/m)", "Weaving rate override (Rs/pick)"),
    lowest lo and highest hi. It changes no rate and no cost. THIS CHANGES WHAT EVERYONE MAY TYPE IN CREATE COST. RULE: set
    only limits the person has given; the person must confirm first. Recorded as set by "AI assistant". [RATE RULE]"""
    from rules import choices
    return dict(choices.set_limit({"field": field, "lo": lo, "hi": hi}, who=caller_name()), recorded_as=caller_name())


@tool(mirrors="POST /api/cost-checks/undo", writes=True)
def undo_create_cost_check(name: str) -> dict:
    """Undo a decision of Create cost checks in force, by its name from create_cost_checks ("weave_pair:Ribstop|Ripstop",
    "cost_limit:EPI"): the pair is not decided again, a limit goes back to its default. The record keeps both.
    THIS CHANGES WHAT CREATE COST OFFERS EVERYONE. The person must confirm first. Recorded as undone by "AI assistant". [RATE RULE]"""
    from rules import choices
    return dict(choices.undo({"name": name}, who=caller_name()), recorded_as=caller_name())


# ------------------------------------------------------------------ stage 6: the yarn forecast and the budget view (a database only)
def _fc():
    from rules import forecast, yarn_data
    return forecast, yarn_data


FORECAST_RULE = FORECAST_RULE_TEXT


@tool(mirrors="GET /api/forecast")
def yarn_forecast() -> dict:
    """The yarn forecast (Market prices > Yarn prices > Yarn forecast): for each yarn of the yarn master and raw cotton, its fibre and scope,
    the series it rests on (and why), the model used or 'price stays as today' with why (GP's rule: a model only where
    its MAPE over the 12 months ahead is at least 2 points smaller than the naive baseline's with the 95% interval of the
    gain above zero), its backtest, and its rate for each of the next 12 months with the 95% interval; every series'
    backtest; the training shown (when, data through which month). [FORECAST RULE]"""
    p = _fc()[0].page()
    for y in p["yarns"]:
        y.pop("candidates", None)
    return dict(p, forecast_rule=FORECAST_RULE)


@tool(mirrors="GET /api/forecast/status")
def yarn_forecast_status() -> dict:
    """The latest trainings of the yarn forecast (when, why, by whom, data through which month, failed or done), whether
    one is running, and whether the data has changed since the one shown."""
    return _fc()[0].status()


@tool(mirrors="GET /api/forecast/series")
def yarn_forecast_series(key: str) -> dict:
    """One series of the yarn forecast (key from yarn_forecast's series): its monthly history with its source, its
    forecast with the interval, and every model's backtest against the baseline."""
    return _fc()[0].series_detail(key)


@tool(mirrors="GET /api/forecast/report")
def yarn_forecast_report() -> dict:
    """The disagreement and backtest report: every series, each model against the baseline (MAPE, gain, 95% interval),
    which pass GP's rule, where a model and the baseline disagree by 5% or more about the year ahead, and each yarn's
    reference series. (The screen also gives it as Excel.)"""
    return _fc()[0].report()


@tool(mirrors="GET /api/budget/choices")
def budget_choices() -> dict:
    """What the budget view offers: the 12 months ahead, the previous months, the Fab groups and the fabric list's rows."""
    return _fc()[0].budget_choices()


@tool(mirrors="POST /api/budget")
def budget_costing(month: str, codes: list[str] | None = None, group: str = "", list_ids: list[str] | None = None,
                   previous: str = "") -> dict:
    """The budget view (Market prices > Yarn prices > Yarn forecast > Fabric cost ahead): the fabrics asked for (fabric codes of Right cost, a Fab group's code such as
    F0001, or fabric-list row ids) costed on a previous month's yarn prices (default a year ago), today's (the yarn
    price setting's: a fibre's scope that holds a price in rupees a kilo, else the rate master) and the chosen month ahead's (YYYY-MM, one of the next 12), and with the latest mill cost sheets' inputs:
    each cost, the change and how much of it is yarn, and the yarn prices each figure rests on. Changes nothing.
    [FORECAST RULE]"""
    return _fc()[0].budget({"month": month, "codes": codes or [], "group": group, "list_ids": list_ids or [], "previous": previous})


@tool(mirrors="GET /api/yarn-data")
def yarn_data_sources() -> dict:
    """The yarn forecast's data sources: each source (on or off, and why it is off; its terms; the copy saved with the
    code), what is kept from it (series, months), the readings lately (their ids for yarn_source_review), and our mills'
    and the price sites' figures held."""
    return _fc()[1].page()


@tool(mirrors="GET /api/yarn-data/settings")
def yarn_forecast_settings() -> dict:
    """The forecast's settings: each source's switch, each fibre's scope (1 RightPrice's combined dataset, 2 a price
    site's data, 3 our mills' prices), the price sites, and the record of changes."""
    return _fc()[1].settings_view()


@tool(mirrors="POST /api/yarn-data/settings", writes=True)
def change_yarn_forecast_settings(sources: dict | None = None, fibres: dict | None = None, add_fibre: str = "",
                                  sites: list[dict] | None = None) -> dict:
    """Change the forecast's settings, as Settings on the Yarn forecast page does: sources {source id: true/false} (CAI and
    the Textile Commissioner are off until GP turns them on: their terms ask for consent or permission; never turn one on
    unless GP has said so in his own words), fibres {fibre: {"scope": 1|2|3, "site": name for 2}}, add_fibre (a new
    fibre's name), sites (the whole list of price sites: [{"name", "address", "api_url", "header_name"}]; a site's key is
    never given here or kept: GP types it on the screen). Changes which yarn prices the forecast and the budget view rest
    on, and today's should-cost of a fibre whose scope holds a price in rupees a kilo, for everyone, and starts a
    training: THIS CHANGES THE FORECAST'S SETTINGS AND TODAY'S SHOULD-COST FOR EVERYONE (only GP decides a scope: never on
    your own initiative); [RATE RULE] the person must confirm
    first. Recorded as changed by "AI assistant"."""
    payload = {k: v for k, v in (("sources", sources), ("fibres", fibres), ("add_fibre", add_fibre)) if v}
    if sites is not None:
        payload["sites"] = sites
    return dict(_fc()[1].change_settings(payload, who=caller_name()), recorded_as=caller_name())


@tool(mirrors="POST /api/yarn-data/fetch", writes=True, destructive=False, outside=True)
def read_yarn_source(source: str, how: str = "web") -> dict:
    """Read one source into a review table, in the background on the server, as the Data sources tab does: source one of
    worldbank, wpi, txc_note, txc_lint, cai, market_file, rate_master_cotton; how 'web' (public addresses only) or
    'saved copy' (the copy saved with the code). A source that is off is refused. Nothing is kept until keep_yarn_source.
    The server fetches the source's public address: the person must confirm first. Returns the reading's id; see
    yarn_source_review. Recorded as asked by "AI assistant"."""
    return dict(_fc()[1].start_fetch({"source": source, "how": how}, who=caller_name()), recorded_as=caller_name())


@tool(mirrors="GET /api/yarn-data/fetch/{fetch_id}")
def yarn_source_review(fetch_id: int) -> dict:
    """A reading of a source: whether it is still reading, failed (and why), or waiting for review; then each series it
    gives (months, first and last, how many figures are new, changed or the same as those held) and its figures."""
    return _fc()[1].review(fetch_id)


@tool(mirrors="POST /api/yarn-data/keep", writes=True)
def keep_yarn_source(fetch_id: int) -> dict:
    """Keep a reading's figures (show the person yarn_source_review first): each series and month it gives takes the place
    of the one held from that source (kept, marked replaced); then the forecast is trained again. THIS CHANGES THE DATA THE
    FORECAST AND THE BUDGET VIEW REST ON, FOR EVERYONE; the person must confirm first. Recorded as kept by "AI assistant"."""
    return dict(_fc()[1].keep({"fetch_id": fetch_id}, who=caller_name()), recorded_as=caller_name())


@tool(mirrors="POST /api/yarn-data/discard", writes=True)
def discard_yarn_source(fetch_id: int) -> dict:
    """Discard a reading waiting for review (nothing of it is kept). THIS CHANGES THE READING'S STATE FOR EVERYONE (it can
    no longer be kept); the person must confirm first. Recorded as discarded by "AI assistant"."""
    return dict(_fc()[1].discard({"fetch_id": fetch_id}, who=caller_name()), recorded_as=caller_name())


@tool(mirrors="POST /api/forecast/train", writes=True)
def train_yarn_forecast() -> dict:
    """Train the yarn forecast again now, in the background (one at a time; asked while one runs, it runs again after).
    THIS CHANGES THE FORECAST EVERYONE SEES once it ends (no rate or verdict); the person must confirm first. Recorded as
    asked by "AI assistant"."""
    return dict(_fc()[0].start("asked for", who=caller_name()), recorded_as=caller_name())


@tool(mirrors="GET /api/yarn-data/prices")
def yarn_scope_prices(scope: str = "mills") -> dict:
    """Our mills' prices (scope 'mills') or the price sites' (scope 'site'): every figure in force (yarn, month, Rs/kg,
    mill or site, GST, note, who entered it, its id for remove_yarn_scope_price)."""
    return _fc()[1].prices(scope)


@tool(mirrors="POST /api/yarn-data/prices", writes=True)
def add_yarn_scope_prices(rows: list[dict], scope: str = "mills", site: str = "") -> dict:
    """Add yarn prices to our mills' prices (scope 'mills': each row {"yarn_key", "month" YYYY-MM, "rate" Rs/kg, "mill",
    "gst", "note"}) or to a price site's data (scope 'site', with the site's name). THIS ADDS YARN PRICES the forecast of
    the fibres whose scope is 'our mills' prices' (or that site) rests on, AND TODAY'S SHOULD-COST of those fibres' yarns
    (the latest month's price is today's rate: every costing, verdict and brief moves with it), for everyone; the rate
    master itself is not changed. [RATE RULE] The person must confirm each figure first. Recorded as entered by "AI assistant"."""
    return dict(_fc()[1].add_prices({"scope": scope, "site": site, "rows": rows, "via": "AI assistant"}, who=caller_name()), recorded_as=caller_name())


@tool(mirrors="POST /api/yarn-data/prices/remove", writes=True)
def remove_yarn_scope_price(price_id: int) -> dict:
    """Take one of our mills' or a price site's figures out (kept, marked removed); the forecast is trained again. THIS
    REMOVES A YARN PRICE the forecast rests on, and today's should-cost where it was the latest, for everyone. [RATE RULE] The person must confirm the yarn, month and
    figure first. Recorded as removed by "AI assistant"."""
    return dict(_fc()[1].remove_price({"id": price_id}, who=caller_name()), recorded_as=caller_name())


import mcp_calculator; mcp_calculator.register(__import__("sys").modules[__name__])   # noqa: E402,E702  part F2: its tools (mcp_calculator.py)
__import__("foundation.parts", fromlist=["tools"]).tools(tool, caller_name, "mcp_blends")     # Market prices > Yarn prices (3 Dec 2026)
# part F0: the error log, the change record, the deep health check and the feature switches (foundation/mcp_tools.py)
from foundation import mcp_tools as _f0_tools  # noqa: E402
_f0_tools.register(tool, caller_name)
import foundation.parts; foundation.parts.tools(tool, caller_name, "rules.home_money")  # noqa: E402,E702  part Home money: home_money_tiles
import foundation.parts; foundation.parts.tools(tool, caller_name, "rules.negotiate_routes")  # noqa: E402,E702  part F2.5: walk-away, meeting sheet, quote history, club orders
import foundation.parts; foundation.parts.tools(tool, caller_name, "rules.fabric_detail")  # noqa: E402,E702  part P2: fabric_cost_lines, fabric_quotes_side_by_side
import foundation.parts; foundation.parts.tools(tool, caller_name, "rules.notify_routes")  # noqa: E402,E702  BE-Notifications: no tool (NOT_MIRRORED: a device's own)
import foundation.parts; foundation.parts.tools(tool, caller_name, "rules.rate_versions")  # noqa: E402,E702  part P2: rate_versions, go_back_to_rate_version
import foundation.parts; foundation.parts.tools(tool, caller_name, "rules.uploads_routes")  # noqa: E402,E702  BE-Uploads: uploads_log, upload_batch
import foundation.parts; foundation.parts.tools(tool, caller_name, "rules.check_inputs")  # noqa: E402,E702  Check the inputs: no tool (NOT_MIRRORED: a click on the page)
import foundation.parts; foundation.parts.tools(tool, caller_name, "rules.line_share")  # noqa: E402,E702  Share lines: no tool (NOT_MIRRORED: a click on the list)
import foundation.parts; foundation.parts.tools(tool, caller_name, "rules.messages_routes")  # noqa: E402,E702  BE-Messages: no tool (NOT_MIRRORED: a person's own messages)


if __name__ == "__main__":
    from rules import access as _access
    _access.assistant_as(_access.TOKEN_CALLER)      # stdio: the fixed role, said outright (unset, every tool is refused)
    mcp.run()           # stdio: for an assistant on the same machine as the data
