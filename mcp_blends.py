"""The AI assistant's tools for Market prices > Yarn prices (3 Dec 2026, blends.py, rules/blend_rates.py), in their own module:
mcp_server.py registers them with one line (foundation.parts.tools(tool, caller_name, "mcp_blends")), so each goes through
the same decorator as every other tool (its mirrored address's permission first, read-only or not, the rate rule in its words)."""
import sys


def _file_bytes(file_base64, file_name):
    # mcp_server's own reading of a file sent as base64 (its refusals in its words), whether it runs as a module or as __main__
    ms = sys.modules.get("mcp_server") or sys.modules["__main__"]
    return ms._file_bytes(file_base64, file_name)


def tools(tool, assistant):
    file_bytes = _file_bytes
    @tool(mirrors="GET /api/blend-yarns")
    def blend_yarn_rates() -> dict:
        """Blend yarn prices (Market prices > Yarn prices; 3 Dec 2026): the fibre and blended yarns a blend is costed on (polyester,
        viscose, linen, elastane, wool, PV and PC ...), each with its rate in use, date, Basis and whether it is confirmed (a
        Basis starting "Placeholder" is not: every blend costed on it says "Tool unsure: rates not confirmed yet" and stays out
        of every firm total); the fibre factors; the yarn families; the prices GP is asked for; the record of every change; and
        the `stamp` a change must give as based_on."""
        from rules import blend_rates
        return blend_rates.page()

    @tool(mirrors="POST /api/blend-yarns", writes=True)
    def set_blend_yarn_rate(rate_per_kg: float, source: str, based_on: str, yarn_key: str = "", family: str = "", count: str = "",
                            date: str = "", large_change_confirmed: bool = False) -> dict:
        """Enter a blend yarn's price (Rs a kg, ex-spinner, without GST), as Market prices > Yarn prices does: an existing yarn by its
        yarn_key, or a new one by its family (a family blend_yarn_rates lists) and count ("40s", "2/40", "60 lea", "36 Nm",
        "75D"). source: what the price rests on (a quote, a price list); required (rule 4). date: YYYY-MM-DD the price is for
        (today if blank). based_on: the stamp blend_yarn_rates gave (if the blend yarns changed since, nothing is saved). THIS
        CHANGES THE RATE MASTER FOR EVERYONE and every blend costed on that yarn (a new rate version; the old one kept); the
        person must confirm first. [RATE RULE] A rate moved to more than twice, or under half, the rate in use is refused unless
        large_change_confirmed is true: set it only after the person confirmed both figures. Recorded as "AI assistant"."""
        from rules import blend_rates
        out = blend_rates.set_rate({"key": yarn_key, "family": family, "count": count, "rate": rate_per_kg, "date": date, "source": source,
                                    "based_on": based_on, "large_change_confirmed": large_change_confirmed}, who=assistant(), how="assistant")
        return {"saved": out["saved"], "rate_version": out["rate_version"], "stamp_now": out["stamp"], "recorded_as": assistant()}

    @tool(mirrors="POST /api/blend-yarns/upload", writes=True)
    def upload_blend_yarn_prices(file_base64: str, file_name: str, large_change_confirmed: bool = False) -> dict:
        """The blend yarn prices template (Market prices > Yarn prices > Download the template), filled in Excel, sent as base64 with
        its name, as the screen's upload does: each row with a new rate is checked (a yarn of the master, or a family and a
        count that reads; a rate above 0; a date not to come; a source) and the good ones saved as one new rate version; the
        rest come back by row number with why. A template downloaded before the blend yarns last changed is refused (its
        stamp). THIS CHANGES THE RATE MASTER FOR EVERYONE; the person must confirm the file first. [RATE RULE] If any row moves a
        rate to more than twice, or under half, and large_change_confirmed is not true, NOTHING is saved and those rows come
        back marked large: tell the person the figures, and only after they confirm send the same file again with
        large_change_confirmed true (every good row is then saved at once). Recorded as "AI assistant"."""
        from rules import blend_rates
        out = blend_rates.upload(file_name, file_bytes(file_base64, file_name), who=assistant(),
                                 large_change_confirmed=large_change_confirmed, how="assistant")
        return {"taken": out["taken"], "saved": out["saved"], "held_back": out["held"], "refused": out["refused"],
                "rate_version": out["rate_version"], "recorded_as": assistant()}
