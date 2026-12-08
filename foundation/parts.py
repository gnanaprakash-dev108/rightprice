"""How a new part plugs into RightPrice with one line in each shared file (part F0, 3 Dec 2026; docs/adr/0017).

A part keeps its code in modules of its own and touches server.py, mcp_server.py and the checks with one line each:

    # in the part's own module, e.g. rules/negotiation_routes.py
    from foundation.parts import Router
    router = Router("F2")
    @router.get("/api/negotiation/rounds", "page:rightcost")
    def rounds(): ...
    def tools(tool, assistant):                 # optional: its AI assistant tools, each mirroring one of its routes (who=assistant())
        @tool(mirrors="GET /api/negotiation/rounds")
        def negotiation_rounds() -> dict: ...

    server.py:      foundation.parts.include(app, "rules.negotiation_routes")
    mcp_server.py:  foundation.parts.tools(tool, caller_name, "rules.negotiation_routes")
    check_server.py, inside a tagged unit:  import <part>_checks; <part>_checks.run(c, check, server)

Why not FastAPI's APIRouter and app.include_router: server.py's permission gate and its list of addresses
(server.route_keys, the check "every address has a permission") read app.router.routes one route at a time, and an
included router breaks that. Router keeps each route and its permission, and include() puts each on the app as a route
of its own and its permission in rules/access.py ROUTES, so a part never edits access.py's table either."""
import importlib


class Router:
    """A part's addresses, each with its permission (access.PUBLIC, access.MEMBER, "page:...", "do:...", or a tuple of
    pages), kept until include() puts them on the app."""

    def __init__(self, part=""):
        self.part, self.items = part, []        # [(method, path, fn, permission)]

    def route(self, method, path, permission):
        def put(fn):
            self.items.append((method.upper(), path, fn, permission))
            return fn
        return put

    def get(self, path, permission):
        return self.route("GET", path, permission)

    def post(self, path, permission):
        return self.route("POST", path, permission)

    def put(self, path, permission):
        return self.route("PUT", path, permission)

    def delete(self, path, permission):
        return self.route("DELETE", path, permission)

    def install(self, app):
        """Each address on the app as its own route, and its permission in access.ROUTES (an entry already there wins)."""
        from rules import access
        for method, path, fn, permission in self.items:
            access.ROUTES.setdefault(f"{method} {path}", permission)
            app.add_api_route(path, fn, methods=[method])


def _module(name):
    return importlib.import_module(name) if isinstance(name, str) else name


def include(app, module):
    """server.py's one line for a part: its module's `router` (a Router) on the app, and its `install(app)` if it has one."""
    m = _module(module)
    if getattr(m, "router", None) is not None:
        m.router.install(app)
    if callable(getattr(m, "install", None)):
        m.install(app)
    return m


def tools(tool, assistant, module):
    """mcp_server.py's one line for a part: its module's `tools(tool, assistant)`, which adds its AI assistant tools.
    `assistant` is a function: assistant() is the name a change is recorded under in this request, "AI assistant" for
    the fixed token or "<the person> via Claude" for Claude's sign-in (BE-Connect, 8 Dec 2026), so a tool passes
    who=assistant()."""
    m = _module(module)
    m.tools(tool, assistant)
    return m
