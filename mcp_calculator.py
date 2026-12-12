"""Part F2's assistant tools: the Calculator (Right cost's uploads), the Negotiation desk and Plan purchases. Kept in a module
of their own (the merge-safety rule of 3 Dec 2026): mcp_server.py registers them with one line, register(its module), so
they use its tool() (the caller's role must hold each address's permission), its file reading and its words."""


def register(ms):
    """Define the tools on mcp_server's MCP (ms: the mcp_server module), and its NOT_MIRRORED entries for F2's addresses."""
    tool, who = ms.tool, ms.caller_name        # who(): "AI assistant", or "<the person> via Claude" (BE-Connect)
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
        """Right cost, the Calculator: the uploads kept (file, mill, terms, who and when, rows), the tiles (part P1, one rule with
        every screen, rules/quote_totals.py: the current quotes, each mill's latest of each code, older quotes in no total; those
        above the range; the Rs above the top of the range and the Rs above should-cost + freight on them, the tool sure and unsure
        apart, never added; the average gap; `words` says each), each mill's figures on the same rule, the keys of the rows to negotiate first (the biggest gap in rupees times metres first), the
        price basis in use (Ex-mill + freight, or C2FO + freight), each mill's rate card worked back from its sheets, and the
        column-mapping templates kept. Changes nothing. While the Calculator's new parts are shown to admins first, someone
        else's Claude gets what their screen shows: the tiles, the rows to negotiate first and the basis, without the uploads,
        mills, rate cards and templates (`hidden` says so)."""
        from rules import access
        calculator = _calc()[0]
        v = calculator.view()
        if not calculator.feature_shown_to(access.assistant_caller()):
            v = dict(v, mills=[], uploads=[], rate_cards=[], mappings=[], hidden=calculator.FEATURE_WORDS)
        return {"uploads": v["uploads"], "kpis": v["kpis"], "mills": v["mills"][:30], "negotiate_first": v["negotiate_first"][:30],
                "basis": v["basis"], "rate_cards": v["rate_cards"][:30], "templates": [{k: m[k] for k in ("mill", "name", "whose", "mapping", "saved_by", "saved_at")}
                                                                                     for m in v["mappings"]], **({"hidden": v["hidden"]} if "hidden" in v else {})}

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
        columns are all on the sheet) is used when none is given, and a mapping used is kept as a template. Only complete lines
        that cost are added, as Bulk upload adds them: a line with an input missing, that cannot be costed or has an error is
        not added, and is named with why in plain words (not_imported, left_out). THIS ADDS ROWS TO THE PERSON'S OWN RIGHT COST
        (with the fixed key: rows only those who see everyone's see) (Right cost, the Negotiation desk, the pack, quote alerts);
        the person must confirm the file, mill and terms first. Recorded as "AI assistant"."""
        data = ms._file_bytes(file_base64, file_name)
        terms = {"mill": mill, "plant": plant, "freight_included": freight_included, "gst_included": gst_included, "gst_pct": gst_pct,
                 "mapping": mapping, "template": template, "per_kg": per_kg}
        from rules import quote_job        # only the rows that pass, as Bulk upload's Import (BE-Uploads' rule, 10 Dec 2026)
        out = quote_job.keep_passed(file_name, data, terms, who=who())
        return dict({k: out.get(k) for k in ("kind", "added", "already", "left_out", "not_imported", "not_costed", "upload_id", "rate_card", "template")},
                    recorded_as=who())

    @tool(mirrors="POST /api/calculator/clear", writes=True)
    def calculator_clear(upload_id: int = 0, all_uploads: bool = False, confirm: str = "", dry_run: bool = False) -> dict:
        """Clear uploads from Right cost FOR GOOD: one upload (upload_id, from calculator_overview) or every one (all_uploads).
        dry_run=true first: how many uploads and rows would go, nothing removed; tell the person those counts. THIS REMOVES ROWS
        FOR EVERYONE (the Negotiation desk keeps its rows, with the figures last seen; a backup of every row is kept for an admin
        to download) and cannot be undone from here; the person must confirm, then call with confirm="CLEAR". Recorded as "AI assistant"."""
        from rules.common import Refused
        if dry_run:
            return _calc()[0].clear({"all": True, "dry_run": True} if all_uploads else {"upload_id": upload_id, "dry_run": True}, who=who())
        if confirm != "CLEAR":
            raise Refused(400, 'Clearing removes the rows for good: confirm with the person, then call with confirm="CLEAR". Nothing was cleared.')
        return dict(_calc()[0].clear({"all": True} if all_uploads else {"upload_id": upload_id}, who=who()), recorded_as=who())

    @tool(mirrors="GET /api/calculator/settings")
    def calculator_settings() -> dict:
        """The Calculator's settings: the price basis (ex-mill: Ex-mill + freight, the default; c2fo: C2FO, ex-mill x (1 + C2FO %),
        + freight), the C2FO %, and who sees the Negotiation desk, Mills, What-if, Uploads and Plan purchases (admins first, or
        everyone); who changed each and when. Changes nothing."""
        return _calc()[0].settings_view()

    @tool(mirrors="POST /api/calculator/settings", writes=True)
    def change_calculator_settings(price_basis: str = "", c2fo_pct: float | None = None, shown_to: str = "", index_band: str = "",
                                   requote_days: int | None = None, requote_band_pct: float | None = None) -> dict:
        """Change the Calculator's settings (an admin's): price_basis "ex-mill" or "c2fo", c2fo_pct (0 to 10), shown_to "admins" or
        "everyone", index_band "beyond" (an index clause moves the price by only the part of the move beyond its band, the
        default) or "whole" (the whole move, iFactory's), requote_days (a quote older than this is flagged Re-quote: 1 to 3,650,
        90 by default) and requote_band_pct (a quote whose yarn rates or index moved beyond this band since its date is flagged
        Re-quote: 0.5 to 25, 3 by default; part F2.5). THIS CHANGES EVERY GAP in Right cost, the tiles, the drafts and the Excel files for everyone (the basis), or who
        sees the new pages; the person must confirm. Recorded as "AI assistant"."""
        vals = {k: v for k, v in (("calc_price_basis", price_basis or None), ("calc_c2fo_pct", c2fo_pct), ("calc_feature", shown_to or None), ("calc_index_band", index_band or None),
                                                 ("calc_requote_days", requote_days), ("calc_requote_band_pct", requote_band_pct)) if v is not None}
        return dict(_calc()[0].settings_change({"values": vals}, who=who()), recorded_as=who())

    @tool(mirrors="GET /api/desk")
    def negotiation_desk() -> dict:
        """The Negotiation desk: one row per Items group and mill: its fabric codes, quote (delivered, ex-GST) against
        should-cost + freight a metre, the gap, metres, Rs at stake, step (Sourcing leads, Negotiate, Confirm), status (Open,
        Negotiation completed, Agreed), remarks (the mill sheet's status and comments to begin with), who changed it last. A code
        whose should-cost is not reliable has no figure. Changes nothing."""
        return _calc()[1].view()

    @tool(mirrors="POST /api/desk/change", writes=True)
    def desk_change(id: int, step: str = "", status: str = "", remarks: str | None = None, stamp: str = "") -> dict:
        """Change a Negotiation desk row: its step (Sourcing leads, Negotiate, Confirm), its status (Open, Negotiation completed)
        or its remarks; each change is kept with who and when. Agreed is desk_agree's. stamp: the row's stamp as negotiation_desk
        gave it (refused when someone changed the row since: read it again and tell the person). THIS CHANGES A ROW EVERYONE
        SEES; the person must confirm. Recorded as "AI assistant"."""
        p = {"id": id, "step": step or None, "status": status or None, "remarks": remarks, "stamp": stamp or None}
        return dict(_calc()[1].change(p, who=who()), recorded_as=who())

    @tool(mirrors="POST /api/desk/agree", writes=True)
    def desk_agree(id: int, price: float | None = None, undo: bool = False) -> dict:
        """Mark a Negotiation desk row Agreed (an admin's action) at the agreed price (Rs a metre, delivered ex-GST; none: the
        quote now): its fabric codes move to Plan purchases (one row per code and mill). undo: open it again. THIS CHANGES WHAT
        EVERYONE PLANS TO BUY; the person must confirm the row and price. Recorded as "AI assistant"."""
        return dict(_calc()[1].agree({"id": id, "price": price, "undo": undo}, who=who()), recorded_as=who())

    @tool(mirrors="GET /api/plan")
    def plan_purchases() -> dict:
        """Plan purchases (under Purchases): every fabric code and mill agreed on the Negotiation desk, with the agreed price,
        metres, value and history. Changes nothing."""
        return _calc()[1].plan_view()

    # ---- part F2 stage two (iFactory v2, GP 3 Dec 2026): the reference indexes, a fabric's mill break-up, conversion by construction
    def _wi():
        from rules import whatif
        return whatif

    @tool(mirrors="GET /api/calculator/indexes")
    def yarn_indexes() -> dict:
        """The reference indexes the What-if's index-linked price clause (step 5) can follow: each with its kind (published: its
        readings typed in, with their dates, source notes, who and when; own: RightPrice's own dated yarn rates for a count or a
        basket, weighted by each fabric's yarn mix), source and unit. Changes nothing."""
        return _wi().indexes_view()

    @tool(mirrors="POST /api/calculator/indexes", writes=True)
    def add_yarn_index(name: str, kind: str = "published", source: str = "", unit: str = "", basket: list[str] | None = None) -> dict:
        """Add a reference index for the What-if's index-linked price clause: kind "published" (an index published elsewhere; its
        readings are typed in with add_index_reading) or "own" (RightPrice's own dated yarn rates: basket, the yarn keys of a
        count or a basket, blank for each fabric's own yarns); source and unit as published. THIS ADDS AN INDEX EVERYONE SEES; the
        person must confirm. Add one only when the person has explicitly asked for it; say the old figure and the new one (none
        before: the index's name, kind and source) first. Recorded as "AI assistant"."""
        return dict(_wi().index_add({"name": name, "kind": kind, "source": source, "unit": unit, "basket": basket or []}, who=who()), recorded_as=who())

    @tool(mirrors="POST /api/calculator/indexes/reading", writes=True)
    def add_index_reading(index_id: int, on_date: str, value: float, source_note: str = "") -> dict:
        """Add a reading of a published reference index (yarn_indexes gives the ids): its date (YYYY-MM-DD), its value and where
        it was read. An index clause takes its base reading on or before the order date and its latest reading. THIS ADDS A
        READING EVERYONE'S CLAUSES USE; the person must confirm the figure and its source. Add one only when the person has
        explicitly asked for it; say the old figure and the new one (the index's latest reading and this one) first. Recorded as
        "AI assistant"."""
        return dict(_wi().reading_add({"index_id": index_id, "on_date": on_date, "value": value, "source_note": source_note}, who=who()),
                    recorded_as=who())

    @tool(mirrors="POST /api/calculator/indexes/reading/remove", writes=True)
    def remove_index_reading(reading_id: int) -> dict:
        """Remove a reading of a published reference index typed wrong (yarn_indexes gives each reading's id): it is marked
        removed, with who and when, and the change record keeps what it was. THIS CHANGES EVERYONE'S INDEX CLAUSES; the person
        must confirm which reading (its date and value) first. Remove one only when the person has explicitly asked for it; say
        the old figure and the new one (the reading and the index's reading before it) first. Recorded as "AI assistant"."""
        return dict(_wi().reading_remove({"id": reading_id}, who=who()), recorded_as=who())

    @tool(mirrors="GET /api/calculator/breakup")
    def mill_breakup(key: str) -> dict:
        """A Right cost fabric's cost lines (key: "Fabric list|<row id>", from calculator_overview or the desk) beside the mill's own
        break-up saved for it, line by line: the gap on each line the mill gave (mill less should-cost), and the totals over
        those lines only; every break-up saved, with who and when. Changes nothing."""
        return _wi().breakup_view(key)

    @tool(mirrors="POST /api/calculator/breakup", writes=True)
    def save_mill_breakup(key: str, lines: dict) -> dict:
        """Save the mill's own cost break-up of a fabric's latest quote: lines {cost line name, as mill_breakup names them: Rs a
        metre}, only the lines the mill gave. THIS ADDS A BREAK-UP EVERYONE SEES on the fabric's page; the person must confirm
        the figures. Recorded as "AI assistant"."""
        return dict(_wi().breakup_save({"key": key, "lines": lines}, who=who()), recorded_as=who())

    @tool(mirrors="GET /api/calculator/conversion")
    def conversion_by_construction() -> dict:
        """Mills' conversion price by construction: each mill's latest quote per Items group, ex-mill (the lane's freight taken
        out; marked incl. freight where no lane is set), less the yarn in it (yarn lines x the construction's carry), set against
        the should-cost's conversion (against = mill / should - 1); the lowest per construction marked. Changes nothing."""
        return _calc()[0].conversion()

    for f in (calculator_overview, calculator_upload, calculator_clear, calculator_settings, change_calculator_settings,
              negotiation_desk, desk_change, desk_agree, plan_purchases, yarn_indexes, add_yarn_index, add_index_reading,
              remove_index_reading, mill_breakup, save_mill_breakup, conversion_by_construction):
        setattr(ms, f.__name__, f)
