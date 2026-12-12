"""The addresses of a rate card per mill (IA v3 part F; the rule is rules/mill_cards.py), each with its permission, put on the
app by one line of server.py. Looking needs Rates and settings (page:rates, IA v3 E7: only its pages read the cards). Changing a card is do:edit_rates; going back on one is do:restore_rates, an admin's alone, refused while user
roles are off (as the rate master's)."""
from fastapi import Body, Request

from foundation.parts import Router
from rules import access, common, freight, mill_cards

router = Router("IA3-F")
# the cards are read by Rates and settings' pages only (Rate card, Freight charges): page:rates (IA v3 E7)
VIEW = "page:rates"


def _who(request):
    return access.identity(request.headers)["email"][:120] if request is not None else ""


@router.get("/api/mill-cards", VIEW)
def cards_route():
    """The Mill picker: Standard rates, each mill with a card and its count of rates that differ, the supplier list to add
    a card from, the chips."""
    return dict(mill_cards.list_cards(), suppliers=mill_cards.supplier_list())


@router.post("/api/mill-cards", "do:edit_rates")
def add_route(payload: dict = Body(...), request: Request = None):
    return mill_cards.add(payload, who=_who(request))


@router.get("/api/mill-cards/{key}", VIEW)
def card_route(key: str, chip: str = ""):
    return mill_cards.view(key, chip or None)


@router.post("/api/mill-cards/{key}/chip/{chip}", "do:edit_rates")
def chip_route(key: str, chip: str, payload: dict = Body(...), request: Request = None):
    return mill_cards.save_chip(key, chip, payload, who=_who(request))


@router.post("/api/mill-cards/{key}/save", "do:edit_rates")
def save_route(key: str, payload: dict = Body(...), request: Request = None):
    """The mill's sheet's one Save (D2): every changed table in one card version, all or none (check: true, nothing saved)."""
    return mill_cards.save(key, payload, who=_who(request))


@router.post("/api/mill-cards/{key}/remove", "do:edit_rates")
def remove_route(key: str, payload: dict = Body(default={}), request: Request = None):
    return mill_cards.remove(key, payload, who=_who(request))


@router.get("/api/mill-cards/{key}/versions", VIEW)
def versions_route(key: str, limit: int = 50, request: Request = None):
    return mill_cards.versions(key, limit, headers=request.headers if request is not None else None)


@router.post("/api/mill-cards/{key}/restore", "do:restore_rates")
def restore_route(key: str, payload: dict = Body(...), request: Request = None):
    if not access.enforced():
        raise common.Refused(403, mill_cards.ROLES_OFF)
    return mill_cards.restore(key, payload, who=_who(request))


@router.post("/api/freight-rates/default", "do:edit_rates")
def freight_default_route(payload: dict = Body(...), request: Request = None):
    """Standard rates' default freight (F4): a dated Rs per kg for every line whose lane has no rate."""
    return freight.add_default(payload, who=_who(request))


@router.post("/api/freight-rates/batch", "do:edit_rates")
def freight_batch_route(payload: dict = Body(...), request: Request = None):
    """Freight charges' one Save (D4): lanes, the Default and factory locations in one transaction, all or none."""
    return freight.batch(payload, who=_who(request))
