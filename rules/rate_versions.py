"""The rate master's versions, part P2 (the iFactory gap study's row 13, 4 Dec 2026): who saved the rates in use and when,
the versions before it, and an admin's "Go back to this version".

Every save of Rate tables, Mill rate card and Calculation settings is already a new version in the database (rate_version:
the whole workbook, when, by whom, why), so nothing new is stored here. Going back copies an earlier version's workbook in as
a NEW version: the one in use before it is kept, so going back can itself be undone the same way. It is an admin's alone
(do:restore_rates), refused while user roles are off (then anyone could, as Clear), confirmed on the screen, and kept in the
change record (foundation/audit.py) in the same transaction as the version it makes. The earlier version must still cost
the example fabric, or it is refused; the person names the version in use as they saw it, and a newer save meanwhile is
refused (409) rather than gone back over. An older version is brought up to date as the app brings any older rates up to
date (masters.up_to_date), and kept so: reading the rates afterwards saves nothing more. A version holding the same rates
as the one in use is refused."""
import io

from fastapi import Body, Request

from foundation import clock
from foundation.parts import Router
from rules import access, common

router = Router("P2")
AUDIT = "rate_version"
SHOWN = 20                          # the versions listed before the one in use
ROLES_OFF = ("Turn on user roles to go back to an earlier version of the rates: until then anyone could. Nothing was changed.")


def _audit_label():
    from foundation import audit
    audit.ENTITIES.setdefault(AUDIT, "Rate master versions")


_audit_label()


def when_words(at):
    """'04 Dec 26 7:35 PM' in India time from the database's UTC time (foundation/clock.py); the text as it is when it is not one."""
    return clock.when(at) if at else ""


# a reason the app itself wrote, in a buyer's words (the database keeps it as written)
REASON_WORDS = {"Begun from the rate master that came with the code": "The rates the app started with"}


def reason_words(reason):
    return REASON_WORDS.get((reason or "").strip(), reason or "")


def _row(r, current_sha):
    vid, at, by, reason, sha = r
    return {"id": int(vid), "saved_at": str(at), "saved_words": when_words(at), "by": by or "", "by_words": f"by {by}" if by else "with no one signed in",
            "reason": reason_words(reason), "same_as_in_use": sha == current_sha}


def versions(limit=SHOWN, headers=None):
    """The version in use (who saved it, when, why) and the ones before it, newest first; can_go_back: this person may go back."""
    import store
    limit = max(1, min(200, int(limit or SHOWN)))

    def get(c):
        rows = c.all("SELECT id, created_at, created_by, reason, sha256 FROM rate_version ORDER BY id DESC LIMIT %s", (limit + 1,))
        n = c.one("SELECT count(*) FROM rate_version")[0]
        return rows, n
    rows, n = store.get()._read(get)
    if not rows:
        return {"in_use": None, "earlier": [], "count": 0, "can_go_back": False, "roles_on": access.enforced()}
    sha = rows[0][4]
    p = access.person(headers or {}) if headers is not None else None
    can = bool(p and p["on"] and p["let_in"] and "do:restore_rates" in p["allowed"])
    names = access.names_of(r[2] for r in rows)          # who saved it: by name on screen, the address in its hover (GP, 13 Dec 2026)
    named = lambda x: dict(x, by_name=names.get((x["by"] or "").lower(), ""))
    return {"in_use": named(_row(rows[0], sha)), "earlier": [named(_row(r, sha)) for r in rows[1:]], "count": int(n), "more": n > len(rows),
            "can_go_back": can, "roles_on": access.enforced(),
            "note": "Every save of the rates is kept. Going back makes the earlier one the rates in use again, as a new version; "
                    "the one in use now is kept too."}


def _int_or_400(v, what):
    try:
        x = int(str(v).strip())
    except (TypeError, ValueError):
        raise common.Refused(400, f"Say which {what} by its number")
    if x <= 0:
        raise common.Refused(400, f"Say which {what} by its number")
    return x


def newest_terms(st, below=None):
    """(the Mill_Sheet_Terms table, "version N") of the newest rate version that holds one with rows, or (None, None).
    Each version's workbook is read once, newest first, only this sheet."""
    import pandas as pd
    import mill_sheet
    try:
        ids = st._read(lambda c: c.all("SELECT id FROM rate_version ORDER BY id DESC"))
    except Exception:           # no database of versions (a files store): nothing to carry
        return None, None
    for (i,) in ids:
        if below is not None and int(i) == int(below):
            continue
        wb = st._read(lambda c: c.one("SELECT workbook FROM rate_version WHERE id = %s", (i,)))
        try:
            t = pd.read_excel(io.BytesIO(bytes(wb[0])), sheet_name=mill_sheet.TERMS_SHEET)
        except ValueError:          # no such sheet in that version
            continue
        if not t.empty:
            return t, f"version {int(i)}"
    return None, None


def brought_up_to_date(data, terms_from=None):
    """The workbook of a version as the rates in use would read it: an older version brought up to date (the tables, yarns
    and terms a newer code adds, masters.up_to_date), saving nothing. (bytes to keep, the changes made). Unchanged, the
    version's own bytes; changed, the workbook written again, so that reading it changes nothing more (masters.load would
    otherwise save one more version by itself, during a read, with no change record). Refused unless it costs the example
    fabric."""
    import pandas as pd
    import masters
    try:
        m = pd.read_excel(io.BytesIO(data), sheet_name=None)
        log = masters.up_to_date(m, terms_from)[0]
        masters.cost(dict(masters.EXAMPLE_ROW), m)
        out = masters.workbook(m) if log else data
        if log and masters.up_to_date(pd.read_excel(io.BytesIO(out), sheet_name=None))[0]:
            raise ValueError("it would still change on reading")
    except Exception as e:
        raise common.Refused(400, f"That version cannot cost a fabric any more ({str(e)[:200]}), so it was not brought back. "
                                  "Nothing was changed.")
    return out, log


SAME = "That version holds the same rates as the one in use. Nothing was changed."


def restore(payload: dict, who: str = ""):
    """Go back to version payload.version_id: its workbook (brought up to date, if older than the code) becomes a new version,
    the rates in use. payload.in_use_id is the version the person saw in use; a newer save since is refused (409). A version
    holding the same rates as the one in use is refused (400)."""
    import store
    payload = payload or {}
    vid = _int_or_400(payload.get("version_id"), "version to go back to")
    seen = _int_or_400(payload.get("in_use_id"), "version in use you saw")
    st = store.get()
    old = st._read(lambda c: c.one("SELECT id, created_at, created_by, reason, workbook, sha256 FROM rate_version WHERE id = %s", (vid,)))
    if old is None:
        raise common.Refused(404, f"There is no version {vid} of the rates")
    data, log = brought_up_to_date(bytes(old[4]), lambda: newest_terms(st, below=vid))
    from foundation import audit
    with st.tx(write="rates") as c:
        cur = c.one("SELECT id, created_at, created_by, reason, sha256 FROM rate_version ORDER BY id DESC LIMIT 1")
        if cur is None or int(cur[0]) != seen:
            raise common.Refused(409, "The rates were saved again since you looked (by "
                                      f"{(cur[2] if cur else '') or 'someone'}, {when_words(cur[1]) if cur else ''}). Look again "
                                      "before going back. Nothing was changed.")
        if vid == int(cur[0]):
            raise common.Refused(400, "That version is the one in use already. Nothing was changed.")
        if old[5] == cur[4] or store._sha(data) == cur[4]:
            raise common.Refused(400, SAME)
        reason = f"Gone back to version {vid} (saved {when_words(old[1])} {f'by {old[2]}' if old[2] else 'with no one signed in'})"
        if log:
            reason += ", brought up to date: " + "; ".join(log)
        st._insert_rates(c, data, reason[:900], who)
        new = int(c.one("SELECT max(id) FROM rate_version")[0])          # ours: written under the lock, in this transaction
        audit.record(AUDIT, str(new), "gone back", {"version": int(cur[0]), "saved_at": str(cur[1]), "by": cur[2] or "", "reason": cur[3] or ""},
                     {"version": new, "copy_of": vid, "copy_of_saved_at": str(old[1]), "copy_of_by": old[2] or "", "copy_of_reason": old[3] or "",
                      "brought_up_to_date": list(log)},
                     who=who, c=c)
    common._cache.pop("#rates", None)
    try:
        from rules import brain
        brain.ensure("rates gone back to an earlier version")      # every purchase costed again on them
    except Exception:
        pass
    words = f"The rates in use are now version {vid}'s, kept as version {new}. Version {int(cur[0])} is kept too."
    if log:
        words += " It was brought up to date first, as the app does with older rates: " + "; ".join(log) + "."
    return {"done": True, "version": new, "copy_of": vid, "was": int(cur[0]), "reason": reason, "brought_up_to_date": list(log), "words": words}


def _who(request):
    return access.identity(request.headers)["email"][:120] if request is not None else ""


@router.get("/api/rates/versions", "page:rates")          # Rates and settings (IA v3 part E7)
def versions_route(limit: int = SHOWN, request: Request = None):
    return versions(limit, headers=request.headers if request is not None else None)


@router.post("/api/rates/restore", "do:restore_rates")
def restore_route(payload: dict = Body(...), request: Request = None):
    if not access.enforced():
        raise common.Refused(403, ROLES_OFF)
    return restore(payload, who=_who(request))


def tools(tool, assistant):
    """The AI assistant's tools: the rates' versions (read only), and going back to one (writes; the person confirms)."""

    @tool(mirrors="GET /api/rates/versions")
    def rate_versions(limit: int = SHOWN) -> dict:
        """The rate master's versions: the one in use (who saved it, when, and why) and the ones before it, newest first,
        each with its number. Every save of Rate tables, Mill rate card and Calculation settings is a version. Read only."""
        out = versions(limit)
        out.pop("can_go_back", None)
        return out

    @tool(mirrors="POST /api/rates/restore", writes=True)
    def go_back_to_rate_version(version_id: int, in_use_id: int, confirm: str = "") -> dict:
        """Make an earlier version of the rate master (version_id, from rate_versions) the rates in use again. It is copied in
        as a new version; the one in use now (in_use_id, from rate_versions) is kept. THIS CHANGES EVERY SHOULD-COST for
        everyone. The person must confirm the version first, then call with confirm="GO BACK". Recorded as "AI assistant"."""
        if confirm != "GO BACK":
            raise common.Refused(400, 'Going back changes every should-cost: confirm the version with the person, then call with '
                                      'confirm="GO BACK". Nothing was changed.')
        return dict(restore({"version_id": version_id, "in_use_id": in_use_id}, who=assistant()), recorded_as=assistant())

    return [rate_versions, go_back_to_rate_version]
