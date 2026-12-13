"""Claude's own sign-in to RightPrice (BE-Connect, 8 Dec 2026): the OAuth 2.1 sign-in behind /mcp, so a person adds
RightPrice as a connector in Claude (web, phone, desktop), clicks Connect, allows it on RightPrice's "Allow Claude?"
page, and Claude then works as that person, with that person's role. MailHub's M14 design, ported to Python with the
standard library only.

What it follows:
- RFC 9728 (where /mcp's sign-in is) and RFC 8414 (what the sign-in supports): metadata(), resource_metadata().
- Clients by their client document only (CIMD): a client_id is an https address on an allowed host (claude.ai,
  claude.com; RIGHTPRICE_CLAUDE_CLIENT_HOSTS), fetched once a day (at most 16 KB, 5 seconds, no redirects).
- The redirect lock: back only to Claude's own callback (RIGHTPRICE_CLAUDE_REDIRECTS) or a program on the person's own
  computer (http://localhost or 127.0.0.1, any port, /callback), and only one the client document lists.
- PKCE S256 only; RFC 8707 resource (this site's /mcp); RFC 9207 iss in every answer sent back to Claude.
- Tokens are random, given once and kept only as SHA-256 hashes. An access token lasts an hour. A refresh token is used
  once: each use gives a new pair; it lasts 30 days from its last use, and never past 180 days from the allowing. A
  second ask with the same refresh token within a minute (a lost answer, two asks at once) gets the same new pair; after
  that minute it is taken as stolen and the whole connection is withdrawn. A code used twice withdraws it too.
- RFC 7009 revoke: Claude's "disconnect" withdraws the connection.

Who may allow: a person in Users and roles who is switched on and has a role (or an admin named in RIGHTPRICE_ADMINS),
with permissions on. Every request through a connection reads the person again (rules/access.py person_caller), so a
person switched off or given another role counts at the next request.

The one switch: all of this answers only while the app setting RIGHTPRICE_MCP_TOKEN is set (the same switch as /mcp
itself). Without it /mcp, /oauth/* and /.well-known/oauth-* answer 404, and no token works.

The HTTP side is rules/connector_routes.py; the SQL is data_connect.py; the pages are web/connect/ (FE-Connect-Allow)
and web/pages/connections.js (FE-Connections)."""
import base64
import hashlib
import hmac
import html
import json
import os
import re
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

import data_connect as dc
import store
from foundation import audit
from rules import access
from rules.common import Refused

SCOPE = "rightprice"
ACCESS_TTL = 3600                   # an access token: an hour
REFRESH_TTL = 30 * 86400            # a refresh token: 30 days from its last use
CONSENT_MAX = 180 * 86400           # a connection: at most 180 days from the allowing
CODE_TTL = 60                       # a sign-in code: a minute
REQUEST_TTL = 600                   # an "Allow Claude?" page: ten minutes
GRACE = 60                          # a refresh token asked with again within a minute gets the same new pair
CIMD_MAX_BYTES = 16 * 1024
CIMD_TIMEOUT = 5                    # each wait on the socket
CIMD_DEADLINE = 8                   # the whole fetch: connecting, the headers and the body together
CIMD_AT_ONCE = 4                    # fetches running at one time (one that runs past its deadline ends on its socket timeout)
CIMD_CACHE = 86400

HOSTS_ENV = "RIGHTPRICE_CLAUDE_CLIENT_HOSTS"
REDIRECTS_ENV = "RIGHTPRICE_CLAUDE_REDIRECTS"
PUBLIC_URL_ENV = "RIGHTPRICE_PUBLIC_URL"
DEFAULT_HOSTS = "claude.ai,claude.com"
DEFAULT_REDIRECTS = "https://claude.ai/api/mcp/auth_callback"

ACCESS_RE = re.compile(r"^rpc_at_[A-Za-z0-9_-]{43}$")
REFRESH_RE = re.compile(r"^rpc_rt_[A-Za-z0-9_-]{43}$")
CODE_RE = re.compile(r"^rpc_cd_[A-Za-z0-9_-]{43}$")
REQUEST_RE = re.compile(r"^[a-f0-9]{32}$")
CHALLENGE_RE = re.compile(r"^[A-Za-z0-9_-]{43}$")
VERIFIER_RE = re.compile(r"^[A-Za-z0-9._~-]{43,128}$")
LOOPBACK_HOSTS = ("localhost", "127.0.0.1")
CLIENT_LABELS = {"https://claude.ai/oauth/claude-code-client-metadata": "Claude Code"}
ENTITY = "claude_connection"        # how allowing and withdrawing are kept in the change record
audit.ENTITIES.setdefault(ENTITY, "Claude connections (allowed, withdrawn)")

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES = os.path.join(HERE, "web", "connect")


def now():
    """The time, in seconds (the checks move it on to see a code or a token run out)."""
    return time.time()


# ------------------------------------------------------------------ the switch and this site's addresses
def switched_on():
    """Claude's sign-in answers only while /mcp is on: the app setting RIGHTPRICE_MCP_TOKEN (mcp_server.token())."""
    try:
        import mcp_server
    except Exception:           # the MCP package missing: /mcp is off, so this is too
        return False
    return mcp_server.token() is not None


def _list(env, default):
    return [s.strip() for s in (os.environ.get(env) or default).split(",") if s.strip()]


def client_hosts():
    return [h.lower() for h in _list(HOSTS_ENV, DEFAULT_HOSTS)]


def hosted_redirects():
    return _list(REDIRECTS_ENV, DEFAULT_REDIRECTS)


def base_url(request_base=""):
    """This site's own address, as Claude reaches it: RIGHTPRICE_PUBLIC_URL; else https:// and WEBSITE_HOSTNAME (Azure
    sets it); else the request's own (a laptop, the checks)."""
    set_ = (os.environ.get(PUBLIC_URL_ENV) or "").strip().rstrip("/")
    if set_:
        return set_
    host = (os.environ.get("WEBSITE_HOSTNAME") or "").strip()
    if host:
        return "https://" + host
    return str(request_base or "").rstrip("/")


def resource_of(base):
    return base + "/mcp"


def resource_metadata(base):
    """RFC 9728: /mcp, and where it is signed in to."""
    return {"resource": resource_of(base), "authorization_servers": [base], "scopes_supported": [SCOPE],
            "bearer_methods_supported": ["header"], "resource_name": "RightPrice"}


def metadata(base):
    """RFC 8414: Claude's sign-in to RightPrice. Clients by their document (CIMD), no secret, S256 only."""
    return {"issuer": base, "authorization_endpoint": base + "/oauth/authorize", "token_endpoint": base + "/oauth/token",
            "revocation_endpoint": base + "/oauth/revoke", "response_types_supported": ["code"],
            "grant_types_supported": ["authorization_code", "refresh_token"], "token_endpoint_auth_methods_supported": ["none"],
            "revocation_endpoint_auth_methods_supported": ["none"], "code_challenge_methods_supported": ["S256"],
            "scopes_supported": [SCOPE], "client_id_metadata_document_supported": True,
            "authorization_response_iss_parameter_supported": True}


def challenge_header(base, presented=False):
    """/mcp's WWW-Authenticate when no good token came: where to sign in (RFC 9728), and invalid_token if one was sent."""
    words = f'Bearer resource_metadata="{base}/.well-known/oauth-protected-resource/mcp", scope="{SCOPE}"'
    return words + ', error="invalid_token"' if presented else words


# ------------------------------------------------------------------ small helpers
def _mint(prefix):
    return prefix + base64.urlsafe_b64encode(secrets.token_bytes(32)).rstrip(b"=").decode()


def digest(value):
    return hashlib.sha256(str(value).encode()).hexdigest()


def pkce_s256(verifier):
    return base64.urlsafe_b64encode(hashlib.sha256(verifier.encode("ascii")).digest()).rstrip(b"=").decode()


def _same(a, b):
    return hmac.compare_digest(str(a).encode(), str(b).encode())


def with_params(uri, params):
    """The address with these added to its query (None left out): never by joining strings."""
    parts = urllib.parse.urlsplit(uri)
    q = urllib.parse.parse_qsl(parts.query, keep_blank_values=True) + [(k, v) for k, v in params.items() if v is not None]
    return urllib.parse.urlunsplit((parts.scheme, parts.netloc, parts.path, urllib.parse.urlencode(q), ""))


def _seal(token, data):
    """The new pair, locked with the refresh token it replaced, so only a holder of that token can open it (SHA-256 in
    counter mode, and an HMAC over it): nothing on the server's side opens it without the old token."""
    key = hashlib.sha256(b"rightprice-successor|" + token.encode()).digest()
    nonce, plain = secrets.token_bytes(16), json.dumps(data).encode()
    stream = b"".join(hashlib.sha256(key + nonce + i.to_bytes(4, "big")).digest() for i in range(len(plain) // 32 + 1))
    body = bytes(a ^ b for a, b in zip(plain, stream))
    tag = hmac.new(key, nonce + body, hashlib.sha256).digest()
    return base64.urlsafe_b64encode(nonce + body + tag).decode()


def _open(token, sealed):
    try:
        raw = base64.urlsafe_b64decode(sealed.encode())
        key = hashlib.sha256(b"rightprice-successor|" + token.encode()).digest()
        nonce, body, tag = raw[:16], raw[16:-32], raw[-32:]
        if not hmac.compare_digest(tag, hmac.new(key, nonce + body, hashlib.sha256).digest()):
            return None
        stream = b"".join(hashlib.sha256(key + nonce + i.to_bytes(4, "big")).digest() for i in range(len(body) // 32 + 1))
        return json.loads(bytes(a ^ b for a, b in zip(body, stream)))
    except Exception:
        return None


def device_of(agent):
    """A browser's short name from its User-Agent ("Chrome on Windows"), only to tell connections apart on the page."""
    a = str(agent or "")
    browser = next((n for k, n in (("Edg/", "Edge"), ("OPR/", "Opera"), ("Firefox/", "Firefox"), ("CriOS", "Chrome"),
                                   ("Chrome/", "Chrome"), ("Safari/", "Safari")) if k in a), "")
    system = next((n for k, n in (("iPhone", "iPhone"), ("iPad", "iPad"), ("Android", "Android"), ("Windows", "Windows"),
                                  ("Mac OS X", "Mac"), ("Linux", "Linux")) if k in a), "")
    return " on ".join(x for x in (browser, system) if x)[:60]


# ------------------------------------------------------------------ clients (CIMD) and the redirect lock
class ClientError(Exception):
    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


REFUSED_WORDS = {
    "client_id_host_not_allowed": "This app is not one RightPrice accepts. Only Claude can connect.",
    "redirect_not_listed": "This app asked to go back to an address it does not list.",
    "redirect_not_allowed": "This app asked to go back to an address RightPrice does not allow.",
}


def parse_client_id(raw):
    """A client_id RightPrice will fetch: https, an allowed host, no port, user or fragment, at most 512 characters, and
    written as the parser writes it back (so the cache, the fetch and the document's own client_id are one string)."""
    if not isinstance(raw, str) or not raw or len(raw) > 512:
        raise ClientError("client_id_invalid")
    try:
        u = urllib.parse.urlsplit(raw)
        port = u.port
    except ValueError:
        raise ClientError("client_id_invalid") from None
    if u.scheme != "https":
        raise ClientError("client_id_not_https")
    if (u.hostname or "") not in client_hosts():
        raise ClientError("client_id_host_not_allowed")
    if port is not None or u.username or u.password or u.fragment or "#" in raw or not u.path:
        raise ClientError("client_id_invalid")
    if u.netloc != u.hostname or urllib.parse.urlunsplit(u) != raw:
        raise ClientError("client_id_not_canonical")
    return raw


def _loopback(uri):
    """http://localhost or 127.0.0.1, any port, path /callback, no query, fragment or user: the parsed address, or None."""
    if not isinstance(uri, str) or "?" in uri or "#" in uri:
        return None
    try:
        u = urllib.parse.urlsplit(uri)
        u.port
    except ValueError:
        return None
    if u.scheme != "http" or u.hostname not in LOOPBACK_HOSTS or u.path != "/callback" or u.username or u.password:
        return None
    return u


def redirect_locked(uri):
    """The one check every way back passes: Claude's own callback exactly, or a loopback /callback. [::1] is refused."""
    return isinstance(uri, str) and (uri in hosted_redirects() or _loopback(uri) is not None)


def redirect_listed(uri, listed):
    """The client document lists this way back: exactly, or a loopback /callback on any port."""
    if uri in listed:
        return True
    want = _loopback(uri)
    return want is not None and any((have := _loopback(e)) is not None and have.hostname == want.hostname for e in listed)


def label_of(client_id, redirect_uris):
    if client_id in CLIENT_LABELS:
        return CLIENT_LABELS[client_id]
    return "Claude" if any(u in hosted_redirects() for u in redirect_uris) else "Claude Code"


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


# claude.ai answers 403 to Python's own "Python-urllib/3.x" (8 Dec 2026, the first live connect), so the fetch names itself
USER_AGENT = "RightPrice/1.0 (Claude connector sign-in)"

_fetching = threading.BoundedSemaphore(CIMD_AT_ONCE)


def fetch_document(url):
    """The real fetcher of a client document: https only, no redirects, JSON, at most 16 KB, and done within
    CIMD_DEADLINE seconds in all (each socket wait CIMD_TIMEOUT): a server that answers a byte at a time is cut off."""
    if not url.startswith("https://"):
        raise ClientError("client_id_not_https")
    if not _fetching.acquire(blocking=False):
        raise ClientError("fetch_busy")
    box = {}

    def work():
        try:
            box["doc"] = _fetch(url, time.monotonic() + CIMD_DEADLINE)
        except BaseException as e:       # noqa: BLE001 - handed to the waiting request below
            box["error"] = e
        finally:
            _fetching.release()
    t = threading.Thread(target=work, name="rightprice-client-document", daemon=True)
    t.start()
    t.join(CIMD_DEADLINE)
    if t.is_alive():
        raise ClientError("fetch_timeout")
    if "error" in box:
        raise box["error"] if isinstance(box["error"], ClientError) else ClientError("fetch_failed")
    return box["doc"]


def _fetch(url, deadline):
    opener = urllib.request.build_opener(_NoRedirect)
    try:
        with opener.open(urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": USER_AGENT}), timeout=CIMD_TIMEOUT) as r:
            kind = (r.headers.get("content-type") or "").split(";")[0].strip().lower()
            if kind != "application/json" and not re.match(r"^application/[\w.+-]*\+json$", kind):
                raise ClientError("not_json")
            body = b""
            while len(body) <= CIMD_MAX_BYTES:
                if time.monotonic() > deadline:
                    raise ClientError("fetch_timeout")
                part = r.read1(CIMD_MAX_BYTES + 1 - len(body))
                if not part:
                    break
                body += part
    except ClientError:
        raise
    except urllib.error.HTTPError as e:
        raise ClientError("fetch_redirect" if 300 <= e.code < 400 else f"fetch_http_{e.code}") from None
    except Exception:
        raise ClientError("fetch_failed") from None
    if len(body) > CIMD_MAX_BYTES:
        raise ClientError("too_large")
    try:
        return json.loads(body.decode("utf8"))
    except ValueError:
        raise ClientError("not_json") from None


FETCHER = fetch_document            # the checks put a fake one here (no network)
_clients, _clients_lock = {}, threading.Lock()


def check_document(doc, client_id):
    if not isinstance(doc, dict):
        raise ClientError("document_invalid")
    if doc.get("client_id") != client_id:
        raise ClientError("client_id_mismatch")
    if doc.get("token_endpoint_auth_method", "none") != "none":
        raise ClientError("auth_method_not_none")
    uris = doc.get("redirect_uris")
    if not isinstance(uris, list) or not uris or len(uris) > 50 or not all(isinstance(u, str) and len(u) <= 2048 for u in uris):
        raise ClientError("redirect_uris_invalid")
    return uris


def client(client_id):
    """The client as RightPrice knows it: {client_id, label, name, redirect_uris}, from memory (a day) or fetched."""
    parse_client_id(client_id)
    t = now()
    with _clients_lock:
        hit = _clients.get(client_id)
    if hit and hit[0] > t - CIMD_CACHE:
        return hit[1]
    doc = FETCHER(client_id)
    uris = check_document(doc, client_id)
    name = doc.get("client_name") if isinstance(doc.get("client_name"), str) else ""
    out = {"client_id": client_id, "label": label_of(client_id, uris), "name": name.strip()[:80], "redirect_uris": uris}
    with _clients_lock:
        if len(_clients) > 100:
            _clients.clear()
        _clients[client_id] = (t, out)
    return out


def forget_clients():
    with _clients_lock:
        _clients.clear()


# ------------------------------------------------------------------ the pages (web/connect/, FE-Connect-Allow)
def _template(name, values):
    text = open(os.path.join(PAGES, name), encoding="utf8").read()
    for k, v in values.items():
        text = text.replace("{{" + k + "}}", html.escape(str(v), quote=True))
    return text


def message_page(title, words):
    return _template("message.html", {"title": title, "words": words})


def page_headers(form_to=""):
    """The pages' own headers: no framing (clickjacking), the form may post here and be sent on only to Claude's way
    back, nothing kept, no Referer to another site (the address carries Claude's state; "no-referrer" made the browser send
    "Origin: null" with Allow, and that post met a blank 403 before reaching RightPrice: 8 Dec 2026, the first live
    connect), and a window Claude opened stays linked."""
    action = "'self'" + (" " + form_to if form_to else "")
    csp = (f"default-src 'none'; style-src 'self'; font-src 'self' data:; img-src 'self' data:; form-action {action}; "
           "frame-ancestors 'none'; base-uri 'none'")
    return {"Content-Security-Policy": csp, "X-Frame-Options": "DENY", "Cache-Control": "no-store",
            "Referrer-Policy": "same-origin", "Cross-Origin-Opener-Policy": "unsafe-none"}


def _origin(uri):
    u = urllib.parse.urlsplit(uri)
    return f"{u.scheme}://{u.netloc}"


def _role_words(role, allowed):
    verbs = [access.VERB.get(p, p) for p in access.ALL if p in allowed]
    return f"{role}: " + "; ".join(verbs) if verbs else role


# ------------------------------------------------------------------ GET /oauth/authorize: the "Allow Claude?" page
def authorize(params, headers, base, agent=""):
    """GET /oauth/authorize. params: [(key, value)]; headers: lower-case names (the Microsoft sign-in's). Answers
    {"page": html, "status", "form_to"} (the "Allow Claude?" page, or plain words), or {"redirect": address} (back to
    Claude with an error)."""
    keys = [k for k, _ in params]
    if len(keys) != len(set(keys)) or any(len(v) > 4096 for _, v in params):
        return _words(400, "RightPrice cannot read this sign-in link", "The sign-in link is malformed (a part of it appears twice, or is too long).")
    q = dict(params)
    try:
        c = client(q.get("client_id", ""))
    except ClientError as e:
        return _words(400, "RightPrice cannot connect this app", REFUSED_WORDS.get(e.reason, "RightPrice could not read this app's identity."))
    uri = q.get("redirect_uri", "")
    if not redirect_listed(uri, c["redirect_uris"]):
        return _words(400, "RightPrice cannot connect this app", REFUSED_WORDS["redirect_not_listed"])
    if not redirect_locked(uri):
        return _words(400, "RightPrice cannot connect this app", REFUSED_WORDS["redirect_not_allowed"])
    # from here a fault goes back to Claude, with its state and who answered (RFC 9207)
    state = q.get("state")
    if state is not None and len(state) > 1024:
        state = None

    def back(error):
        return {"redirect": with_params(uri, {"error": error, "state": state, "iss": base})}
    if q.get("response_type") != "code":
        return back("unsupported_response_type")
    if q.get("code_challenge_method") != "S256" or not CHALLENGE_RE.match(q.get("code_challenge", "")):
        return back("invalid_request")
    if "resource" in q and q["resource"] != resource_of(base):
        return back("invalid_target")
    scopes = (q.get("scope") or "").split()
    if any(s not in (SCOPE, "offline_access") for s in scopes):
        return back("invalid_scope")
    p = access.person(headers)
    if not p["on"]:
        return _words(403, "Claude cannot be allowed yet", "Claude's sign-in to RightPrice needs Users and roles switched "
                      f"on (the app setting {access.ADMINS_ENV}), so RightPrice knows whose role Claude works with.")
    caller, why = access.person_caller(p["email"]) if p["let_in"] else (None, p["why"])
    if caller is None:
        return _words(p["status"] or 403, "You cannot allow Claude", why or "You may not use RightPrice now, so you cannot allow Claude.")
    rid, csrf, t = secrets.token_hex(16), secrets.token_urlsafe(32), now()
    with store.get().tx(write=dc.KIND) as cur:
        dc.clean(cur, t)
        dc.add_request(cur, {"id": rid, "email": caller["email"], "client_id": c["client_id"], "client_label": c["label"],
                             "redirect_uri": uri, "loopback": 1 if _loopback(uri) else 0, "state": q.get("state"),
                             "code_challenge": q["code_challenge"], "resource": resource_of(base), "csrf_hash": digest(csrf),
                             "created_at": t})
    host = urllib.parse.urlsplit(uri).hostname or ""
    page = _template("consent.html", {
        "app": c["name"] or c["label"], "label": c["label"], "host": host, "client_id": c["client_id"],
        "who": caller["shown"], "email": caller["email"], "role": caller["role"],
        "can": _role_words(caller["role"], caller["allowed"]), "recorded": caller["name"], "req": rid, "csrf": csrf,
        "days": CONSENT_MAX // 86400})
    return {"page": page, "status": 200, "form_to": _origin(uri)}


def _words(status, title, words):
    return {"page": message_page(title, words), "status": status, "form_to": ""}


# ------------------------------------------------------------------ POST /oauth/consent: Allow or Deny
def answer(form, headers, base, agent=""):
    """POST /oauth/consent. form: {req, csrf, choice}. Answers like authorize(): back to Claude with a code (Allow) or
    access_denied (Deny), or plain words when the page is old, answered already, or not this person's."""
    rid, csrf, choice = form.get("req", ""), form.get("csrf", ""), form.get("choice", "")
    gone = _words(400, "This page has run out", "This \"Allow Claude?\" page is older than ten minutes or was answered "
                  "already. Go back to Claude and connect again.")
    if not REQUEST_RE.match(rid) or not csrf or choice not in ("allow", "deny"):
        return gone
    p = access.person(headers)
    t = now()
    with store.get().tx(write=dc.KIND) as cur:
        req = dc.request(cur, rid, t - REQUEST_TTL)
        if req is None or not _same(digest(csrf), req["csrf_hash"]) or req["email"] != p.get("email"):
            return gone
        if dc.take_request(cur, rid, t - REQUEST_TTL) is None:
            return gone
    back = {"state": req["state"], "iss": base}
    if choice == "deny":
        return {"redirect": with_params(req["redirect_uri"], dict(back, error="access_denied"))}
    caller, why = access.person_caller(req["email"])
    if caller is None:
        return _words(403, "You cannot allow Claude", why or "You may not use RightPrice now, so you cannot allow Claude.")
    code = _mint("rpc_cd_")
    with store.get().tx(write=dc.KIND) as cur:
        gid = dc.add_grant(cur, {"email": req["email"], "client_id": req["client_id"], "client_label": req["client_label"],
                                 "redirect_host": urllib.parse.urlsplit(req["redirect_uri"]).hostname or "",
                                 "loopback": req["loopback"], "device": device_of(agent), "created_at": t,
                                 "consent_until": t + CONSENT_MAX})
        dc.add_code(cur, {"code_hash": digest(code), "grant_id": gid, "client_id": req["client_id"],
                          "redirect_uri": req["redirect_uri"], "code_challenge": req["code_challenge"],
                          "resource": req["resource"], "created_at": t})
        audit.record(ENTITY, str(gid), "allowed", after={"app": req["client_label"], "role": caller["role"]},
                     who=req["email"], c=cur, detail={"app": req["client_label"], "host": urllib.parse.urlsplit(req["redirect_uri"]).hostname or ""})
    return {"redirect": with_params(req["redirect_uri"], dict(back, code=code))}


# ------------------------------------------------------------------ POST /oauth/token
class GrantError(Exception):
    def __init__(self, error, status=400):
        super().__init__(error)
        self.error, self.status = error, status


def _withdraw(cur, gid, why, by=""):
    if dc.revoke_grant(cur, gid, now(), why, by):
        audit.record(ENTITY, str(gid), why, who=by or "RightPrice", c=cur)
        return True
    return False


def _open_grant(g, t):
    return g is not None and g["revoked_at"] is None and g["consent_until"] > t


def _live(gid, t):
    """The connection, if it can still be used: not withdrawn, not past its end, and its person may use RightPrice now.
    (connection, caller), or (None, None). Outside any transaction: the person is read with a transaction of its own
    (the store has one connection a process, and a transaction inside another would end the outer one)."""
    g = store.get()._read(lambda c: dc.grant(c, gid))
    if not _open_grant(g, t):
        return None, None
    caller, _ = access.person_caller(g["email"])
    return (g, caller) if caller else (None, None)


def _issue(cur, g, resource, t):
    access_token, refresh = _mint("rpc_at_"), _mint("rpc_rt_")
    base = {"grant_id": g["id"], "client_id": g["client_id"], "resource": resource, "created_at": t}
    dc.add_tokens(cur, [dict(base, token_hash=digest(access_token), kind="access", expires_at=t + ACCESS_TTL),
                        dict(base, token_hash=digest(refresh), kind="refresh", expires_at=min(t + REFRESH_TTL, g["consent_until"]))])
    dc.used(cur, g["id"], t, every=0)
    return {"access_token": access_token, "token_type": "Bearer", "expires_in": ACCESS_TTL, "scope": SCOPE, "refresh_token": refresh}


def token(form):
    """POST /oauth/token (form fields, each once). (status, JSON answer)."""
    try:
        kind = form.get("grant_type")
        if kind == "authorization_code":
            need = ("code", "redirect_uri", "code_verifier", "client_id")
            if not all(form.get(k) for k in need):
                raise GrantError("invalid_request")
            return 200, exchange_code(form["code"], form["redirect_uri"], form["code_verifier"], form["client_id"], form.get("resource"))
        if kind == "refresh_token":
            if not form.get("refresh_token") or not form.get("client_id"):
                raise GrantError("invalid_request")
            if any(s not in (SCOPE, "offline_access") for s in (form.get("scope") or "").split()):
                raise GrantError("invalid_scope")
            return 200, refresh(form["refresh_token"], form["client_id"], form.get("resource"))
        raise GrantError("unsupported_grant_type" if kind else "invalid_request")
    except GrantError as e:
        return e.status, {"error": e.error}
    except store.StoreUnavailable:
        return 503, {"error": "temporarily_unavailable"}


def exchange_code(code, redirect_uri, verifier, client_id, resource=None):
    """A code for a pair of tokens. Everything is checked before the code is spent, so a caller without the verifier
    cannot spend it; a code shown again after it was spent withdraws the connection it made."""
    if not CODE_RE.match(code):
        raise GrantError("invalid_grant")
    t = now()
    with store.get().tx(write=dc.KIND) as cur:
        row = dc.code(cur, digest(code))
        replayed = row is not None and row["used_at"] is not None
        if replayed:            # the withdrawal must stand, so the refusal comes after the transaction
            _withdraw(cur, row["grant_id"], "code used twice")
    if row is None or replayed:
        raise GrantError("invalid_grant")
    if row["created_at"] <= t - CODE_TTL or row["client_id"] != client_id or row["redirect_uri"] != redirect_uri:
        raise GrantError("invalid_grant")
    if resource is not None and resource != row["resource"]:
        raise GrantError("invalid_target")
    if not VERIFIER_RE.match(verifier) or not _same(pkce_s256(verifier), row["code_challenge"]):
        raise GrantError("invalid_grant")
    g, _ = _live(row["grant_id"], t)
    if g is None:
        raise GrantError("invalid_grant")
    with store.get().tx(write=dc.KIND) as cur:
        if not dc.use_code(cur, row["code_hash"], t, t - CODE_TTL) or not _open_grant(dc.grant(cur, g["id"]), t):
            raise GrantError("invalid_grant")
        return _issue(cur, g, row["resource"], t)


def refresh(token_, client_id, resource=None):
    """A refresh token for a new pair, once. Asked with again within a minute: the same new pair. After that: taken as
    stolen, and the connection is withdrawn."""
    if not REFRESH_RE.match(token_):
        raise GrantError("invalid_grant")
    t, h = now(), digest(token_)
    row = store.get()._read(lambda c: dc.token(c, h))
    if row is None or row["kind"] != "refresh" or row["client_id"] != client_id:
        raise GrantError("invalid_grant")
    if resource is not None and resource != row["resource"]:
        raise GrantError("invalid_target")
    g, _ = _live(row["grant_id"], t)
    if g is None:
        raise GrantError("invalid_grant")
    with store.get().tx(write=dc.KIND) as cur:
        if dc.rotate(cur, h, t, t + GRACE):
            if not _open_grant(dc.grant(cur, g["id"]), t):
                raise GrantError("invalid_grant")       # the whole transaction rolls back: nothing was turned in
            pair = _issue(cur, g, row["resource"], t)
            dc.keep_successor(cur, h, g["id"], _seal(token_, pair))
            return pair
        # not current: withdrawn, run out, or turned in already
        cur_row = dc.token(cur, h)
        if cur_row is None or cur_row["revoked_at"] is not None or cur_row["rotated_at"] is None:
            raise GrantError("invalid_grant")
        if t < (cur_row["grace_until"] or 0):
            pair = _open(token_, cur_row["successor"]) if cur_row["successor"] else None
            nxt = dc.token(cur, digest(pair["refresh_token"])) if pair else None
            if nxt is None or nxt["revoked_at"] is not None:
                raise GrantError("invalid_grant")
            return dict(pair, expires_in=max(1, int(nxt["created_at"] + ACCESS_TTL - t)))
        dc.forget_successor(cur, h)
        _withdraw(cur, row["grant_id"], "token used twice")
    raise GrantError("invalid_grant")


def revoke(form):
    """POST /oauth/revoke (RFC 7009): a known token of either kind withdraws its connection. Always 200 for a token."""
    t = form.get("token", "")
    if not t or len(t) > 4096:
        return 400, {"error": "invalid_request"}
    if not (ACCESS_RE.match(t) or REFRESH_RE.match(t)):
        return 200, {}
    try:
        with store.get().tx(write=dc.KIND) as cur:
            row = dc.token(cur, digest(t))
            if row is not None:
                _withdraw(cur, row["grant_id"], "disconnected in Claude")
    except store.StoreUnavailable:
        return 503, {"error": "temporarily_unavailable"}
    return 200, {}


# ------------------------------------------------------------------ /mcp with an access token
def caller_for(token_, base):
    """The caller an access token acts for (rules/access.py person_caller), or None: unknown, run out, withdrawn, for
    another address, or its person may not use RightPrice now. Read afresh on every request."""
    if not ACCESS_RE.match(token_ or "") or not switched_on():
        return None
    t = now()
    try:
        row = store.get()._read(lambda c: dc.token(c, digest(token_)))
        if row is None or row["kind"] != "access" or row["revoked_at"] is not None or row["expires_at"] <= t:
            return None
        if row["resource"] != resource_of(base):
            return None
        g, caller = _live(row["grant_id"], t)
        if g is None:
            return None
        if g["last_used_at"] is None or g["last_used_at"] < t - 300:
            with store.get().tx(write=dc.KIND) as cur:
                dc.used(cur, g["id"], t)
    except store.StoreUnavailable:
        return None
    return dict(caller, grant=g["id"])


# ------------------------------------------------------------------ the Claude connections page (FE-Connections)
def _iso(ts):
    import datetime as dt
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).isoformat() if ts else None


def connections(headers):
    """GET /api/connections: the person's own connections; an admin sees everyone's."""
    p = access.person(headers)
    out = {"on": p["on"], "switched_on": switched_on(), "admin": False, "connections": [], "why": None}
    if not p["on"]:
        out["why"] = ("Claude's sign-in needs Users and roles switched on (the app setting "
                      f"{access.ADMINS_ENV}), so there are no connections to show.")
        return out
    admin = "do:manage_users" in p["allowed"]
    out["admin"] = admin
    rows = store.get()._read(lambda c: dc.grants(c, None if admin else p["email"], now()))
    out["connections"] = [{"id": g["id"], "email": g["email"], "mine": g["email"] == p["email"], "app": g["client_label"],
                           "host": g["redirect_host"], "device": g["device"], "allowed_at": _iso(g["created_at"]),
                           "last_used_at": _iso(g["last_used_at"]), "until": _iso(g["consent_until"])} for g in rows]
    # whom each works as: by name (Users and roles), the e-mail in its hover; only the addresses this person already sees
    # (their own, or everyone's for an admin) (GP, 13 Dec 2026: names, not e-mails)
    access.add_names(out["connections"], "email")
    return out


def withdraw_person(cur, email, by=""):
    """Every connection of a person switched off on Users and roles, withdrawn for good (in the caller's own users
    transaction, cur): switched on again, they allow Claude again; none comes back. How many were withdrawn."""
    return sum(_withdraw(cur, g["id"], "person switched off", by) for g in dc.grants(cur, email, now()))


def withdraw(headers, gid):
    """POST /api/connections/withdraw: the person's own connection, or anyone's for an admin. Raises Refused."""
    p = access.person(headers)
    if not p["on"]:
        raise Refused(409, "Claude's sign-in needs Users and roles switched on, so there is nothing to withdraw.")
    if not isinstance(gid, int) or isinstance(gid, bool):
        raise Refused(400, "Say which connection to withdraw.")
    admin = "do:manage_users" in p["allowed"]
    with store.get().tx(write=dc.KIND) as cur:
        g = dc.grant(cur, gid)
        if g is None or (g["email"] != p["email"] and not admin):
            raise Refused(404, "There is no such connection of yours.")
        if g["revoked_at"] is not None:
            return {"ok": True, "already": True}
        _withdraw(cur, gid, "withdrawn", by=p["email"])
    return {"ok": True}
