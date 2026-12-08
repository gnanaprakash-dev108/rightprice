"""The AI assistant's tools for part F0 (registered by mcp_server.py at its end: register(tool, caller_name)). Each
mirrors the screen's address and goes through its permission, as every tool does (mcp_server.tool).

- recent_errors(limit, since): the error log, newest first: after each deploy, the assistant checks that nothing broke.
- change_record(limit, entity, entity_id, since): the record of admin changes.
- deep_health(): the database, its tables and rules, the brain, the errors, Application Insights (GET /api/health/deep;
  mirrors the error log's address, whose permission it needs: the health address itself is open at the gate and checks
  the token or the admin in its route).
- feature_switches() and set_feature_switch(name, enabled): the switches, and an admin's flip of one."""


def register(tool, assistant):
    from foundation import audit, errors, flags, health

    @tool(mirrors="GET /api/admin/errors")
    def recent_errors(limit: int = 50, since: str = "") -> dict:
        """The newest server errors and failed background jobs on the live site (error_log), newest first, at most 500:
        time, request id, method and address, status, error type, message, the last frames of the traceback, the
        signed-in address. since: an ISO date or time (2026-12-03 or 2026-12-03T10:00:00) to see only those after it.
        Also how many in the last 24 hours. Use it after each deploy. Read only."""
        return errors.recent(limit, since)

    @tool(mirrors="GET /api/admin/audit")
    def change_record(limit: int = 100, entity: str = "", entity_id: str = "", since: str = "") -> dict:
        """The record of admin changes, newest first: who, when, what kind of thing (entity: setting, freight_rate,
        supplier_location, order_type, purchase_purge, user, role, feature_flag), which one, what was done, and what it
        was and became. Read only."""
        return audit.rows(limit, entity, entity_id, None, since)

    @tool(mirrors="GET /api/admin/errors")
    def deep_health() -> dict:
        """Is everything behind the site well: the database (reached, how quickly), every table file applied, the
        database's own rules (validated, pending, broken), the brain (working, pending, last run, error), errors in the
        last 24 hours, Application Insights, the feature switches; "ok" overall. Read only."""
        return health.deep()

    @tool(mirrors="GET /api/admin/flags")
    def feature_switches() -> dict:
        """The feature switches: each one's name, what it does, its default, whether it is on, and who set it when."""
        return flags.view()

    @tool(mirrors="POST /api/admin/flags", writes=True)
    def set_feature_switch(name: str, enabled: bool | None = None, note: str = "") -> dict:
        """Switch a feature on (enabled true) or off (false), or back to its default (null), for everyone, at once
        (within 15 seconds on every server). THIS CHANGES WHAT EVERYONE SEES. The person must confirm the switch and the
        new state first. Recorded in the change record as "AI assistant"."""
        return dict(flags.change({"name": name, "enabled": enabled, "note": note}, who=assistant()), recorded_as=assistant())

    return [recent_errors, change_record, deep_health, feature_switches, set_feature_switch]
tools = register      # the name foundation.parts.tools() calls (docs/adr/0017)
