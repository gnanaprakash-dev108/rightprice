"""Part F2's assistant tools: the Calculator (Right cost's uploads), the Negotiation desk and Plan purchases. Kept in a module
of their own (the merge-safety rule of 3 Dec 2026): mcp_server.py registers them with one line, register(its module), so
they use its tool() (the AI assistant's fixed role must hold each address's permission), its file reading and its words."""


def register(ms):
    """Define the tools on mcp_server's MCP (ms: the mcp_server module), and its NOT_MIRRORED entries for F2's addresses."""
    tool, ASSISTANT = ms.tool, ms.ASSISTANT
    ms.NOT_MIRRORED.update({
        "POST /api/calculator/check": "Check the file keeps nothing: it is the screen's step before keeping a sheet; calculator_upload checks the "
                                      "same and names the rows left out",
        "POST /api/desk/draft": "a draft keeps nothing and is text for the screen to copy; negotiation_desk gives the same figures, and "
                                "draft_message_to_mill drafts a message for the assistant",
    })

    def _calc():
        from rules import calculator, desk
        return calculator, desk

    @tool(mirrors="GET /api/calculator")
    def calculator_overview() -> dict:
        """Right cost, the Calculator: the uploads kept (file, mill, terms, who and when, rows), the tiles (fabrics costed, quotes
        above the range, Rs above should-cost with the tool sure and unsure apart, the average gap over each fabric's latest
        quote), each mill's figures, the keys of the rows to negotiate first (the biggest gap in rupees times metres first), the
        price basis in use (Ex-mill + freight, or C2FO + freight), each mill's rate card worked back from its sheets, and the
        column-mapping templates kept. Changes nothing."""
        v = _calc()[0].view()
        return {"uploads": v["uploads"], "kpis": v["kpis"], "mills": v["mills"][:30], "negotiate_first": v["negotiate_first"][:30],
                "basis": v["basis"], "rate_cards": v["rate_cards"][:30], "templates": [{k: m[k] for k in ("mill", "name", "whose", "mapping", "saved_by", "saved_at")}
                                                                                     for m in v["mappings"]]}

    @tool(mirrors="POST /api/calculator/upload", writes=True)
    def calculator_upload(file_base64: str, file_name: str, mill: str = "", plant: str = "", freight_included: bool = True,
                          gst_included: bool = False, gst_pct: float = 5.0, mapping: dict | None = None, template: str = "",
                          per_kg: bool = False) -> dict:
        """Keep a mill's quote sheet in Right cost (the Calculator): an .xlsx (the mill's own price sheet, or the RightPrice
        template) as base64 with its name; mill: the mill where the sheet names none; plant: the receiving plant (its freight
        lane). The usual terms are delivered prices, freight included and GST excluded: say otherwise (freight_included false,
        gst_included true with gst_pct, per_kg true for prices a kilo) when the sheet differs; a mill's own price sheet is
        ex-mill, and its lane's freight is added whatever is said. A sheet in neither layout needs mapping: {field: the sheet's
        heading} for the fields Fab Code, Ex mill price, Warp, Weft, EPI, PPI, F.W., Weave, YD/NYD (or {"value": "YD"}), and
        optionally Material Type, Finish, Total order qnty, Variety, Brand, Del Date, Status, Quality comment, Rahul's comment,
        C2FO @2.84%, Receiving plant; template names it. The template kept for the mill (else the uploader's, else one whose
        columns are all on the sheet) is used when none is given, and a mapping used is kept as a template. Rows with an error
        are left out and named. THIS ADDS ROWS EVERYONE SEES (Right cost, the Negotiation desk, the pack, quote alerts); the
        person must confirm the file, mill and terms first. Recorded as "AI assistant"."""
        data = ms._file_bytes(file_base64, file_name)
        terms = {"mill": mill, "plant": plant, "freight_included": freight_included, "gst_included": gst_included, "gst_pct": gst_pct,
                 "mapping": mapping, "template": template, "per_kg": per_kg}
        out = _calc()[0].accept(file_name, data, terms, who=ASSISTANT)
        return dict({k: out.get(k) for k in ("kind", "added", "already", "left_out", "not_costed", "upload_id", "rate_card", "template")},
                    recorded_as=ASSISTANT)

    @tool(mirrors="POST /api/calculator/clear", writes=True)
    def calculator_clear(upload_id: int = 0, all_uploads: bool = False, confirm: str = "") -> dict:
        """Clear uploads from Right cost FOR GOOD: one upload (upload_id, from calculator_overview) or every one (all_uploads).
        THIS REMOVES ROWS FOR EVERYONE (the Negotiation desk keeps its rows, with the figures last seen) and cannot be undone; the person must
        confirm, then call with confirm="CLEAR". Recorded as "AI assistant"."""
        from rules.common import Refused
        if confirm != "CLEAR":
            raise Refused(400, 'Clearing removes the rows for good: confirm with the person, then call with confirm="CLEAR". Nothing was cleared.')
        return dict(_calc()[0].clear({"all": True} if all_uploads else {"upload_id": upload_id}, who=ASSISTANT), recorded_as=ASSISTANT)

    @tool(mirrors="GET /api/calculator/settings")
    def calculator_settings() -> dict:
        """The Calculator's settings: the price basis (ex-mill: Ex-mill + freight, the default; c2fo: C2FO, ex-mill x (1 + C2FO %),
        + freight), the C2FO %, and who sees the Negotiation desk, Mills, What-if, Uploads and Plan purchases (admins first, or
        everyone); who changed each and when. Changes nothing."""
        return _calc()[0].settings_view()

    @tool(mirrors="POST /api/calculator/settings", writes=True)
    def change_calculator_settings(price_basis: str = "", c2fo_pct: float | None = None, shown_to: str = "") -> dict:
        """Change the Calculator's settings (an admin's): price_basis "ex-mill" or "c2fo", c2fo_pct (0 to 10), shown_to "admins" or
        "everyone". THIS CHANGES EVERY GAP in Right cost, the tiles, the drafts and the Excel files for everyone (the basis), or who
        sees the new pages; the person must confirm. Recorded as "AI assistant"."""
        vals = {k: v for k, v in (("calc_price_basis", price_basis or None), ("calc_c2fo_pct", c2fo_pct), ("calc_feature", shown_to or None)) if v is not None}
        return dict(_calc()[0].settings_change({"values": vals}, who=ASSISTANT), recorded_as=ASSISTANT)

    @tool(mirrors="GET /api/desk")
    def negotiation_desk() -> dict:
        """The Negotiation desk: one row per Items group and mill: its fabric codes, quote (delivered, ex-GST) against
        should-cost + freight a metre, the gap, metres, Rs at stake, step (Sourcing leads, Negotiate, Confirm), status (Open,
        Negotiation completed, Agreed), remarks (the mill sheet's status and comments to begin with), who changed it last. A code
        whose should-cost is not reliable has no figure. Changes nothing."""
        return _calc()[1].view()

    @tool(mirrors="POST /api/desk/change", writes=True)
    def desk_change(id: int, step: str = "", status: str = "", remarks: str | None = None) -> dict:
        """Change a Negotiation desk row: its step (Sourcing leads, Negotiate, Confirm), its status (Open, Negotiation completed)
        or its remarks; each change is kept with who and when. Agreed is desk_agree's. THIS CHANGES A ROW EVERYONE SEES; the
        person must confirm. Recorded as "AI assistant"."""
        p = {"id": id, "step": step or None, "status": status or None, "remarks": remarks}
        return dict(_calc()[1].change(p, who=ASSISTANT), recorded_as=ASSISTANT)

    @tool(mirrors="POST /api/desk/agree", writes=True)
    def desk_agree(id: int, price: float | None = None, undo: bool = False) -> dict:
        """Mark a Negotiation desk row Agreed (an admin's action) at the agreed price (Rs a metre, delivered ex-GST; none: the
        quote now): its fabric codes move to Plan purchases (one row per code and mill). undo: open it again. THIS CHANGES WHAT
        EVERYONE PLANS TO BUY; the person must confirm the row and price. Recorded as "AI assistant"."""
        return dict(_calc()[1].agree({"id": id, "price": price, "undo": undo}, who=ASSISTANT), recorded_as=ASSISTANT)

    @tool(mirrors="GET /api/plan")
    def plan_purchases() -> dict:
        """Plan purchases (under Purchases): every fabric code and mill agreed on the Negotiation desk, with the agreed price,
        metres, value and history. Changes nothing."""
        return _calc()[1].plan_view()

    for f in (calculator_overview, calculator_upload, calculator_clear, calculator_settings, change_calculator_settings,
              negotiation_desk, desk_change, desk_agree, plan_purchases):
        setattr(ms, f.__name__, f)
