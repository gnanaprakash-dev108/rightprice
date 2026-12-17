"""Market today at 7 AM (GP, 17 Dec 2026: was "Yarn prices today"; its first line USD and EUR, the last FBIL rate with its
change % against the working day before, rules/fx_daily.py; then Shankar-6 and the chosen yarns with their change %; the
same timer fetches the exchange rates, rules/fx_daily.tick). What follows is the earlier note, still true but for the words.

Yarn prices at 7 AM (BE-Notifications, IA v3 part I, 9 Dec 2026; GP's answers Q50-Q52): one notification each morning on
every device that turned it on, by Web Push inside the app (rules/webpush.py), like MailHub's morning summary.

- Who: anyone who may open Market prices (page:prices) turns it on for a device (Turn on), off (Turn off, Log out, or the
  person switched off), picks the figures (any yarn of the yarn master, Shankar-6, any currency with a rate; at first
  Cotton 30S, 40S, 60S, Shankar-6 and USD), and sends a test (one per 10 seconds per device).
- What: title "Yarn prices today"; text "Cotton 40S Rs 342 (+2) · 30S Rs 302 · 60S Rs 440 · Shankar-6 Rs 66,134 a candy ·
  USD Rs 84.20". A yarn's figure is the yarn master's rate (Q51), Shankar-6 the latest cotton price, a currency its latest
  month's rate. The bracket compares with the figure this person's previous morning message carried (Q50); a figure it
  did not carry has none. Nothing changed: "No new yarn prices since <the day a chosen figure last changed>" with the same
  figures. A cotton or currency figure older than 7 days shows its date. Names and figures only (the lock screen).
- When: a timer inside the app wakes every 5 minutes (start_timer). From 7:00 to 10:00 India time a run sends each device
  that morning's message unless it is claimed ("yarn-alert-<date>-<device>", one row in the database: two copies of the
  app during a deploy never send twice); after 10:00 that day's is dropped. 429 or 5xx, or a network error before
  sending, frees the claim for the next run; no answer after sending keeps it (never two); 404 or 410 removes the device;
  any other refusal keeps the claim and goes to the error log. Each claim is marked 'sending' (committed) before its
  message goes out, and only a claim still 'claimed' after 10 minutes is freed: a copy of the app that stops while
  sending loses at most that device's message that day, never sends it twice.
- Safeguard: it reads prices only (the rate master, the exchange rates), changes no rate, and never writes a key, an
  address of a device or a figure to a log.

The clock and the request to the push service can be replaced (use()): the checks run on a made-up clock and a fake push
service, with no network."""
import datetime as dt
import json
import os
import re
import secrets
import threading
import time

import data_notify as dn
import store
from foundation import clock
from rules import common, webpush

TITLE = "Market today"           # GP, 17 Dec 2026 (was "Yarn prices today")
YARN_URL = "/#yarn"             # Market prices > Yarn prices
DEFAULTS = ["yarn:Cotton 30S", "yarn:Cotton 40S", "yarn:Cotton 60S", "cotton:Shankar-6", "fx:USD"]
START, END = 7, 10              # India time: from 7:00, until 10:00 (that day's is dropped after)
EVERY = 300                     # the timer: every 5 minutes
STALE = 600                     # a claim still 'claimed' after 10 minutes (stopped before sending) is freed; 'sending' never
TEST_EVERY = 10                 # Send a test: one per 10 seconds per device
OLD_DAYS = 7                    # a cotton or currency figure older than this shows its date
MAX_DEVICES, MAX_PICKS = 20, 40
KEY_FILE = "push-key.bin"       # in the data folder (RIGHTPRICE_DATA): the key the VAPID private key is sealed with
WORDS = {"refused": "The push service refused it.", "taken": "The push service took it.", "shown": "This device showed it."}

_hooks = {"clock": time.time, "post": webpush.post}
_key_cache = {}
_key_lock = threading.Lock()
_timer = {"thread": None}


def use(clock=None, post=None):
    """Replace the clock (a function giving seconds since 1970) or the request to the push service (webpush.post's
    signature); None puts the real one back. The checks only."""
    _hooks["clock"] = clock or time.time
    _hooks["post"] = post or webpush.post


def now():
    return _hooks["clock"]()


def india(t):
    return dt.datetime.fromtimestamp(t, clock.IST)


def _st():
    return store.get()


# ------------------------------------------------------------------ the server's VAPID key
def _seal_key():
    """The 32-byte key in the data folder the private half is sealed with: made once (by whichever copy of the app comes
    first), never written anywhere else. Written whole to a file of its own, then linked into place only if none is there,
    so a reader never sees half of one; where links are refused (Azure's /home is a network share) it is created in place
    with O_EXCL instead, and a reader that finds it short waits a moment for the writer. A file that stays short is
    replaced (and the pair with it)."""
    folder = store.data_dir()
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, KEY_FILE)
    for _ in range(2):
        got = None
        for _ in range(10):
            try:
                with open(path, "rb") as f:
                    got = f.read()
            except FileNotFoundError:
                got = None
                break
            if len(got) == 32:
                return got
            time.sleep(0.05)            # another copy may be writing it (the O_EXCL way)
        else:
            try:                        # once more after the last wait, before taking it for spoilt
                with open(path, "rb") as f:
                    got = f.read()
            except FileNotFoundError:
                got = None
            if got is not None and len(got) == 32:
                return got
        key = os.urandom(32)
        if got is None:
            _new_key_file(path, key)
        else:
            tmp = f"{path}.{os.getpid()}.{secrets.token_hex(4)}.new"
            with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as f:
                f.write(key)
            os.replace(tmp, path)
    with open(path, "rb") as f:
        got = f.read()
    if len(got) != 32:
        raise OSError(f"the notification key file in the data folder is not 32 bytes ({len(got)})")
    return got


def _new_key_file(path, key):
    """The key file made where there is none (another copy's, made first, wins)."""
    tmp = f"{path}.{os.getpid()}.{secrets.token_hex(4)}.new"
    with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as f:
        f.write(key)
    try:
        os.link(tmp, path)
        return
    except FileExistsError:
        return
    except OSError:                     # links refused (a network share): an exclusive create instead
        pass
    finally:
        os.remove(tmp)
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        return
    with os.fdopen(fd, "wb") as f:
        f.write(key)


def server_key():
    """(private key, public key as base64url): made on first use; a pair whose private half cannot be unsealed (the data
    folder's key lost) is replaced by a new one, and each device turns on again by itself when next opened."""
    seal = _seal_key()
    st = _st()
    for _ in range(3):
        with st.tx() as c:
            row = dn.key(c)
        if row is not None:
            hit = _key_cache.get("k")
            if hit and hit[0] == (row["public_key"], row["private_sealed"], seal):
                return hit[1], row["public_key"]
            raw = webpush.unseal(seal, row["private_sealed"])
            if raw is not None:
                priv = webpush.private_from_bytes(raw)
                if webpush.b64u(webpush.public_bytes(priv.public_key())) == row["public_key"]:
                    with _key_lock:
                        _key_cache["k"] = ((row["public_key"], row["private_sealed"], seal), priv)
                    return priv, row["public_key"]
        priv = webpush.new_vapid()
        pub, sealed = webpush.b64u(webpush.public_bytes(priv.public_key())), webpush.seal(seal, webpush.private_bytes(priv))
        with st.tx(write=dn.KIND) as c:
            if row is None:
                dn.add_key(c, pub, sealed, now())
            else:
                dn.replace_key(c, row["public_key"], pub, sealed, now())
    raise store.StoreUnavailable("The notification key could not be made; try again")


def public_key():
    return {"public_key": server_key()[1]}


# ------------------------------------------------------------------ the figures (prices read only)
def _norm(text):
    return re.sub(r"[^a-z0-9]", "", str(text or "").lower())


def _iso(v):
    """A date as YYYY-MM-DD, or None when it is not one."""
    v = common.clean(v)
    try:
        return dt.date.fromisoformat(str(v)[:10]).isoformat() if v else None
    except ValueError:
        return None


def figures(today=None):
    """Every figure a person may pick: {pick: {name, kind, value, date (YYYY-MM-DD, when it last changed), blend, count,
    label (the date shown when it is old)}}, in the yarn master's order, then Shankar-6, then the currencies."""
    import pandas as pd
    from rules import fx
    today = today or india(now()).date()
    m = common.get_masters()
    out = {}
    for _, y in m["Yarn_Rates"].iterrows():
        rate = common.clean(pd.to_numeric(y.get("Rate Rs/kg"), errors="coerce"))
        key = str(y.get("Yarn key") or "").strip()
        if not key or rate is None:
            continue
        out["yarn:" + key] = {"name": key, "kind": "yarn", "value": float(rate), "date": _iso(y.get("Rate date")),
                              "blend": str(y.get("Blend") or "").strip(), "count": str(y.get("Count") or "").strip()}
    cot = m["Cotton_Prices"].copy()
    if "Variety" in cot.columns:            # "Shankar 6" or "Shankar-6"
        cot = cot[cot["Variety"].map(_norm) == "shankar6"]
    cot = cot.assign(Date=pd.to_datetime(cot["Date"], errors="coerce"), Price=pd.to_numeric(cot["Price"], errors="coerce"))
    cot = cot.dropna(subset=["Date", "Price"]).sort_values("Date", kind="stable")
    if len(cot):
        last = cot.iloc[-1]
        day = last["Date"].date()
        out["cotton:Shankar-6"] = {"name": "Shankar-6", "kind": "cotton", "value": float(last["Price"]), "date": day.isoformat(),
                                   "label": _old(day, today)}
    tab = fx.table()
    latest = {}
    for (cur, month), r in tab.items():
        if cur and (cur not in latest or month > latest[cur][0]):
            latest[cur] = (month, r)
    entered = {}
    if latest:
        with _st().tx() as c:
            ids = [r["id"] for _, r in latest.values()]
            entered = dict(c.all("SELECT id, entered_at FROM fx_rate WHERE id = ANY(%s)", (ids,)))
    for cur in sorted(latest):
        month, r = latest[cur]
        y, mo = int(month[:4]), int(month[5:7])
        end = (dt.date(y + (mo == 12), mo % 12 + 1, 1) - dt.timedelta(days=1))
        shown = min(end, today)
        out["fx:" + cur] = {"name": cur, "kind": "fx", "value": float(r["rate"]), "date": _iso(entered.get(r["id"])) or month + "-01",
                            "label": (f"{dt.date(y, mo, 1):%b}" + (f" {y}" if y != today.year else "")) if (today - shown).days > OLD_DAYS else None}
    try:                                # GP, 17 Dec 2026: USD and EUR are the last FBIL rate, with its change vs the working day before
        from rules import fx_daily
        daily = fx_daily.latest()
    except Exception:
        daily = {}
    for cur, v in daily.items():
        day = dt.date.fromisoformat(v["day"])
        out["fx:" + cur] = {"name": cur, "kind": "fx", "value": float(v["rate"]), "date": v["day"], "pct": v["pct"],
                            "daily": True, "label": _old(day, today)}
    return out


def _old(day, today):
    """The date shown beside a figure older than OLD_DAYS ("24 Jun", "24 Jun 2025"), else None."""
    if (today - day).days <= OLD_DAYS:
        return None
    return f"{day.day} {day:%b}" + (f" {day.year}" if day.year != today.year else "")


def _money(v, kind):
    return common.inr(v, 2) if kind == "fx" else (common.inr(v, 0) if abs(v - round(v)) < 0.005 else common.inr(v, 2))


def _change(new, old, kind):
    d = round(new - old, 2)
    if abs(d) < 0.005:
        return None
    text = _money(abs(d), kind)
    return ("+" if d > 0 else "−") + text


def _pct(p):
    """A change in per cent as the message writes it: "+0.18%", "−1.10%", "0.00%"."""
    if p is None:
        return None
    p = round(float(p), 2)
    return ("+" if p > 0 else "−" if p < 0 else "") + f"{abs(p):.2f}%"


def _pct_of(new, old):
    if old in (None, 0) or abs(round(new - old, 2)) < 0.005:
        return None
    return _pct((new - old) / old * 100)


FX_FIRST = ("USD", "EUR")


def message(picks, figs, prev=None, today=None, fx_first=FX_FIRST):
    """{title, body, figures, quiet}: the morning's "Market today" (GP, 17 Dec 2026) for these picks. Its first line: USD and
    EUR (fx_first; () when the 7 AM switch for them is off: only this added line goes, a person's own pick of them stays in
    the second line), the last FBIL rate with its change % against the working day
    before. Its second: Shankar-6 and the chosen yarns (a yarn that moved first), each with its change % against the figure
    the previous morning message carried (prev: {pick: value}, or None for a first message), then any other currency picked."""
    today = today or india(now()).date()
    first = [f"fx:{c}" for c in fx_first if f"fx:{c}" in figs]
    chosen = [p for p in picks if p in figs and p not in first]      # a person's own USD or EUR pick stays when the switch is off
    carried = {p: figs[p]["value"] for p in first + chosen}
    changes = {p: _pct_of(figs[p]["value"], prev[p]) if prev and p in prev else None for p in chosen}
    quiet = bool(prev) and bool(chosen) and all(p in prev and changes[p] is None for p in chosen)
    yarns = [p for p in chosen if figs[p]["kind"] == "yarn"]
    yarns = [p for p in yarns if changes[p]] + [p for p in yarns if not changes[p]]       # a yarn that moved first
    cotton = [p for p in chosen if figs[p]["kind"] == "cotton"]
    rest = [p for p in chosen if figs[p]["kind"] not in ("yarn", "cotton")]
    line1 = []
    for p in first:
        f = figs[p]
        extra = [x for x in (_pct(f.get("pct")) if f.get("daily") else None, f.get("label")) if x]
        line1.append(f"{f['name']} Rs {_money(f['value'], 'fx')}" + (f" ({', '.join(extra)})" if extra else ""))
    parts, blend = [], None
    for p in cotton + yarns + rest:
        f = figs[p]
        if f["kind"] == "yarn":
            short = f["blend"] and f["blend"] == blend and f["name"] == f"{f['blend']} {f['count']}"
            text = f"{f['count'] if short else f['name']} Rs {_money(f['value'], 'yarn')}"
            blend = f["blend"]
        elif f["kind"] == "cotton":
            text = f"{f['name']} Rs {_money(f['value'], 'cotton')} a candy"
        else:
            text = f"{f['name']} Rs {_money(f['value'], 'fx')}"
        extra = [x for x in (changes[p], f.get("label")) if x]
        parts.append(text + (f" ({', '.join(extra)})" if extra else ""))
    lines = [x for x in (" · ".join(line1), " · ".join(parts)) if x]
    body = "\n".join(lines) or "No figures chosen: pick them on Notifications."
    if quiet:
        since = max((figs[p]["date"] for p in chosen if figs[p].get("date")), default=None)
        if since:
            d = dt.date.fromisoformat(since)
            body = f"No new yarn prices since {d.day} {d:%b}" + (f" {d.year}" if d.year != today.year else "") + "\n" + body
        else:
            body = "No new yarn prices\n" + body
    return {"title": TITLE, "body": body, "figures": carried, "quiet": quiet}


def fx_first():
    """USD and EUR on the message's first line, unless an Admin switched "7 AM notification" off (Bring in exchange rates)."""
    try:
        from rules import fx_daily
        return FX_FIRST if fx_daily.settings()["notify"] else ()
    except Exception:
        return FX_FIRST


# ------------------------------------------------------------------ people
def _email(headers):
    from rules import access
    return access.identity(headers)["email"][:254]


def _may(email):
    """'yes', 'no' (may not open Market prices now: skipped) or 'gone' (not let in as a person: their devices go), or
    'unknown' (the database did not answer: skipped this run)."""
    from rules import access
    p = access.person_by_email(email)
    if p["let_in"]:
        return "yes" if "page:prices" in p["allowed"] else "no"
    return "gone" if p.get("why_kind") == "person" else "unknown"


def picks_of(c, email):
    got = dn.picks(c, email)
    return list(DEFAULTS) if got is None else got


def remove_person(c, email, why=""):
    """Every device of a person off (BE-Access calls it when a person is switched off, in its own transaction)."""
    return dn.remove_devices_of(c, str(email or "").strip().lower())


# ------------------------------------------------------------------ the screen's requests (Notifications)
def _label(ua):
    ua = str(ua or "")
    os_ = ("iPhone" if "iPhone" in ua else "iPad" if "iPad" in ua else "Android" if "Android" in ua else "Windows" if "Windows" in ua
           else "Mac" if "Macintosh" in ua else "Linux" if "Linux" in ua else "")
    br = ("Edge" if "Edg/" in ua else "Firefox" if "Firefox/" in ua else "Chrome" if ("Chrome/" in ua or "CriOS/" in ua) else
          "Safari" if "Safari/" in ua or "Mobile/" in ua else "Browser")
    return f"{br} on {os_}" if os_ else br


def _device_view(d, pub, endpoint=None):
    return {"id": d["id"], "label": d["label"], "created_at": d["created_at"], "last_sent_at": d["last_sent_at"],
            "this_device": endpoint is not None and d["endpoint"] == endpoint, "turn_on_again": d["vapid_key"] != pub}


def overview(headers, endpoint=None):
    """Notifications' "Yarn prices at 7 AM": the server's public key, whether this device is on, this person's devices, the
    figures picked and every figure that can be picked, and today's message as it would be sent now."""
    email = _email(headers)
    _, pub = server_key()
    figs = figures()
    today = india(now()).date().isoformat()
    with _st().tx() as c:
        devs = dn.devices(c, email)
        picks = picks_of(c, email)
        prev = dn.last_morning_before(c, email, today)
    choices = [{"pick": p, "name": f["name"], "kind": f["kind"], "value": f["value"]} for p, f in figs.items()]
    msg = message(picks, figs, prev and prev["figures"], fx_first=fx_first())
    return {"public_key": pub, "on_this_device": any(d["endpoint"] == endpoint and d["vapid_key"] == pub for d in devs) if endpoint else None,
            "devices": [_device_view(d, pub, endpoint) for d in devs], "picks": picks, "defaults": DEFAULTS, "choices": choices,
            "missing": [p for p in picks if p not in figs], "preview": {"title": msg["title"], "body": msg["body"]},
            "window": "Every day at 7:00 India time", "test_every_seconds": TEST_EVERY}


def _subscription(body):
    sub = body.get("subscription") if isinstance(body.get("subscription"), dict) else body
    endpoint = str(sub.get("endpoint") or "")
    keys = sub.get("keys") if isinstance(sub.get("keys"), dict) else {}
    if not webpush.push_host_ok(endpoint):
        raise common.Refused(400, "That is not a browser's push service address: turn it on from the browser.")
    try:
        p256dh, auth = webpush.unb64u(keys.get("p256dh") or ""), webpush.unb64u(keys.get("auth") or "")
        webpush.public_from_bytes(p256dh)
    except Exception:
        raise common.Refused(400, "The browser's keys for this device could not be read: turn it on again.")
    if len(auth) != 16:
        raise common.Refused(400, "The browser's keys for this device could not be read: turn it on again.")
    return endpoint, webpush.b64u(p256dh), webpush.b64u(auth)


def turn_on(headers, body, site=""):
    """Turn on (this device): its subscription, made with the server's public key. replaces: the address it had before
    (the browser changed it, or the server's key changed), turned off."""
    email = _email(headers)
    endpoint, p256dh, auth = _subscription(body if isinstance(body, dict) else {})
    _, pub = server_key()
    if body.get("public_key") and body["public_key"] != pub:
        raise common.Refused(409, "The server's notification key has changed: turn it on again.")
    old = str(body.get("replaces") or "")
    with _st().tx(write=dn.KIND) as c:
        mine = dn.devices(c, email)
        if len(mine) >= MAX_DEVICES and all(d["endpoint"] != endpoint for d in mine):
            raise common.Refused(400, f"At most {MAX_DEVICES} devices per person: turn one off first.")
        did = dn.put_device(c, {"email": email, "endpoint": endpoint, "p256dh": p256dh, "auth": auth, "vapid_key": pub,
                                "site": site[:200], "label": _label(headers.get("user-agent"))[:60]}, now())
        if did is None:
            raise common.Refused(409, "This device is turned on by another person: they turn it off first.")
        if old and old != endpoint:
            gone = dn.device_at(c, old)
            if gone and gone["email"] == email:
                dn.inherit_claims(c, gone["id"], did)       # this morning's message is not sent again
                dn.remove_device(c, gone["id"])
    return {"on": True, "device_id": did}


def turn_off(headers, body):
    """Turn off: this device (its address) or one of this person's devices (its id) removed."""
    email = _email(headers)
    body = body if isinstance(body, dict) else {}
    with _st().tx(write=dn.KIND) as c:
        if body.get("id") is not None:
            try:
                did = int(body["id"])
            except (TypeError, ValueError):
                raise common.Refused(400, "Which device? Its id is a number.")
            done = dn.remove_device(c, did, email)
        else:
            d = dn.device_at(c, str(body.get("endpoint") or ""))
            done = bool(d and d["email"] == email and dn.remove_device(c, d["id"]))
    return {"removed": done}


def set_picks(headers, body):
    """Which figures this person's message carries: any yarn of the yarn master, Shankar-6, any currency with a rate."""
    email = _email(headers)
    picks = (body or {}).get("picks")
    if not isinstance(picks, list) or not all(isinstance(p, str) for p in picks) or len(picks) > MAX_PICKS:
        raise common.Refused(400, f"Send the figures as a list (at most {MAX_PICKS}).")
    figs = figures()
    unknown = [p for p in picks if p not in figs]
    if unknown:
        raise common.Refused(400, f"Not a figure that can be picked: {', '.join(unknown[:5])}.")
    clean = list(dict.fromkeys(picks))
    with _st().tx(write=dn.KIND) as c:
        dn.set_picks(c, email, clean, now())
    return {"picks": clean}


def _payload(d):
    return json.dumps(d, separators=(",", ":"), ensure_ascii=False).encode("utf8")


def _subject(device):
    s = os.environ.get("RIGHTPRICE_PUSH_SUBJECT", "").strip()
    if s:
        return s
    if str(device.get("site") or "").startswith("https://"):
        return device["site"].rstrip("/")
    host = os.environ.get("WEBSITE_HOSTNAME", "").strip()
    return f"https://{host}" if host else "https://localhost"


def _send(device, payload, ttl, priv):
    """One message to one device: the push service's Outcome (never raises)."""
    try:
        body = webpush.encrypt(_payload(payload), webpush.unb64u(device["p256dh"]), webpush.unb64u(device["auth"]))
        headers = {"TTL": str(int(max(0, ttl))), "Content-Encoding": "aes128gcm", "Content-Type": "application/octet-stream",
                   "Urgency": "normal", "Authorization": webpush.vapid_header(device["endpoint"], priv, _subject(device), now())}
    except Exception as e:      # made here, before any sending: never tried again today (it would fail the same way)
        return webpush.Outcome(kind="local", status=None, error=type(e).__name__)
    try:
        return _hooks["post"](device["endpoint"], headers, body)
    except Exception as e:      # a replaced poster that raised: taken as nothing sent
        return webpush.Outcome(kind="before", status=None, error=type(e).__name__)


def _host(endpoint):
    from urllib.parse import urlsplit
    return urlsplit(endpoint).hostname or ""


def send_test(headers, body):
    """Send a test to this device: one per TEST_EVERY seconds. The answer says what the push service did (refused or
    took it); the device's service worker then says it showed it (test_shown), which test_status() gives."""
    email = _email(headers)
    endpoint = str((body or {}).get("endpoint") or "")
    priv, pub = server_key()
    token = secrets.token_urlsafe(18)
    with _st().tx(write=dn.KIND) as c:
        d = dn.device_at(c, endpoint)
        if not d or d["email"] != email:
            raise common.Refused(404, "Notifications are not on for this device: Turn on first.")
        if d["vapid_key"] != pub:
            raise common.Refused(409, "The server's notification key has changed: turn it on again.")
        if not dn.start_test(c, d["id"], token, now(), TEST_EVERY):
            raise common.Refused(429, f"One test every {TEST_EVERY} seconds: try again in a moment.")
    out = _send(d, {"kind": "test", "title": "RightPrice", "body": "Test: yarn prices at 7 AM are on for this device.",
                    "url": YARN_URL, "tag": "rightprice-test", "test": token}, 60, priv)
    status = out.get("status")
    if out["kind"] == "answer" and 200 <= status < 300:
        result, detail = "taken", ""
    elif out["kind"] == "after":
        result, detail = "taken", "sent; the push service did not answer"
    elif out["kind"] == "local":
        result, detail = "refused", "the message could not be made on the server"
    else:
        result = "refused"
        detail = (f"the push service answered {status}" if status else "the push service could not be reached")
        if status in (404, 410):
            detail += ": it no longer knows this device. Turn it on again."
    with _st().tx(write=dn.KIND) as c:
        if status in (404, 410):
            dn.remove_device(c, d["id"])
        else:
            dn.test_result(c, d["id"], token, result, detail)
    return {"token": token, "result": result, "words": WORDS[result], "detail": detail}


def test_status(headers, token):
    with _st().tx() as c:
        t = dn.test_of(c, str(token or ""), _email(headers))
    if not t:
        raise common.Refused(404, "No such test.")
    return {"token": token, "result": t["result"], "words": WORDS.get(t["result"] or "", "Sending..."), "detail": t["detail"] or ""}


def test_shown(headers, body):
    """The device's service worker showed the test: its answer is 'this device showed it'."""
    with _st().tx(write=dn.KIND) as c:
        ok = dn.test_shown(c, str((body or {}).get("token") or ""), _email(headers))
    return {"shown": ok}


# ------------------------------------------------------------------ the morning run
def run(t=None):
    """One wake of the timer: from 7:00 to 10:00 India time, the morning's message to every device not yet claimed today.
    What it did: {day, window, sent, freed, kept, removed, refused, skipped}."""
    t = now() if t is None else t
    at = india(t)
    day = at.date().isoformat()
    out = {"day": day, "window": START <= at.hour < END, "sent": 0, "freed": 0, "kept": 0, "removed": 0, "refused": 0, "skipped": 0}
    if not out["window"]:
        return out
    st = _st()
    with st.tx(write=dn.KIND) as c:
        out["freed"] += dn.free_stale(c, day, now() - STALE)
    with st.tx() as c:
        devs = dn.devices(c)
        taken = dn.claims(c, day)
    todo = [d for d in devs if f"yarn-alert-{day}-{d['id']}" not in taken]
    if not todo:
        return out
    from foundation import errors
    priv, pub = server_key()
    figs, may, msgs, first = None, {}, {}, None
    ttl = int((at.replace(hour=END, minute=0, second=0, microsecond=0) - at).total_seconds())
    for d in todo:
        email = d["email"]
        if d["vapid_key"] != pub:           # made with a key that is gone: it turns on again when next opened
            out["skipped"] += 1
            continue
        if email not in may:
            may[email] = _may(email)
        if may[email] == "gone":
            with st.tx(write=dn.KIND) as c:
                out["removed"] += remove_person(c, email)
            may[email] = "removed"
        if may[email] != "yes":
            out["skipped"] += 1
            continue
        if email not in msgs:           # the person's message, worked out once a run and before any claim (it reads the prices)
            try:
                with st.tx() as c:
                    kept = dn.morning(c, email, day)
                    prev = dn.last_morning_before(c, email, day) if kept is None else None
                    picks = picks_of(c, email)
                if kept is None:
                    if figs is None:
                        figs = figures(at.date())
                    if first is None:
                        first = fx_first()
                    kept = message(picks, figs, prev and prev["figures"], at.date(), fx_first=first)
                msgs[email] = kept
            except Exception as e:      # nothing claimed: the next run tries again
                errors.note(e, source="yarn alert", who=email)
                may[email] = "failed"
                out["skipped"] += 1
                continue
        msg = msgs[email]
        name = f"yarn-alert-{day}-{d['id']}"
        at_claim = now()
        with st.tx(write=dn.KIND) as c:
            if not dn.claim(c, name, d["id"], day, at_claim):
                continue
        with st.tx(write=dn.KIND) as c:     # committed before the request: a stop from here on never sends it twice
            mine = dn.sending(c, name, at_claim)
        if not mine:                        # this run stalled, its claim was freed and another run took it: that one sends
            continue
        try:
            res = _send(d, {"kind": "yarn", "title": msg["title"], "body": msg["body"], "url": YARN_URL, "tag": f"yarn-{day}"}, ttl, priv)
        except Exception as e:          # never sent: the claim is freed for the next run
            res = webpush.Outcome(kind="before", status=None, error=type(e).__name__)
        status, refused = res.get("status"), None
        with st.tx(write=dn.KIND) as c:
            if res["kind"] == "answer" and 200 <= status < 300:
                dn.settle_claim(c, name, "sent", status)
                dn.sent_ok(c, d["id"], now())
                dn.keep_morning(c, email, day, msg["figures"], msg["title"], msg["body"], now())
                out["sent"] += 1
            elif res["kind"] == "before" or status == 429 or (status and status >= 500):
                dn.free_claim(c, name)
                out["freed"] += 1
            elif res["kind"] == "after":
                dn.settle_claim(c, name, "unknown", None, res.get("error", ""))
                out["kept"] += 1
            elif res["kind"] == "local":
                dn.settle_claim(c, name, "refused", None, f"could not be made: {res.get('error', '')}")
                out["refused"] += 1
                refused = (f"The 7 AM yarn prices could not be made on the server for a device ({res.get('error', '')}); it is not "
                           "sent again today.")
            elif status in (404, 410):
                dn.settle_claim(c, name, "refused", status, "device gone")
                dn.remove_device(c, d["id"])
                out["removed"] += 1
            else:
                dn.settle_claim(c, name, "refused", status, (res.get("text") or "")[:200])
                out["refused"] += 1
                refused = (f"The push service ({_host(d['endpoint'])}) refused the 7 AM yarn prices for a device ({status}); it is not "
                           "sent again today.")
        if refused:             # any other refusal: kept (not sent again today), and in the error log once
            errors.note(source="yarn alert", status=status, path="", who=email, message=refused)
    return out


def tidy(t=None):
    """Claims more than a week old go, and morning messages older than each person's latest."""
    day = (india(now() if t is None else t).date() - dt.timedelta(days=7)).isoformat()
    with _st().tx(write=dn.KIND) as c:
        dn.clean(c, day)


def _on(name):
    return os.environ.get(name, "").strip().lower() != "off"


def wake(n, notify_on=True, fx_on=True):
    """One wake of the timer: the exchange rates' fetch (fx_on), then the morning message (notify_on); n counts the wakes."""
    try:
        with store.own_connection("notify"):
            if fx_on:
                try:            # GP, 17 Dec 2026: USD and EUR fetched every working day (1:45 PM, 6:30 AM), before the 7 AM run
                    from rules import fx_daily
                    fx_daily.tick()
                except Exception as e:
                    from foundation import errors
                    errors.note(e, source="exchange rate fetch")
            if notify_on:
                run()
                if n % 288 == 0:            # once a day
                    tidy()
    except Exception as e:
        try:
            from foundation import errors
            errors.note(e, source="yarn alert timer")
        except Exception:
            pass


def start_timer():
    """The timer inside the app: a run now and every EVERY seconds (one uvicorn process; a deploy's second copy is kept
    from sending twice by the claims). Two switches, each on unless set to off: RIGHTPRICE_NOTIFY_TIMER (the morning
    message) and RIGHTPRICE_FX_TIMER (the exchange rates fetched every working day, rules/fx_daily.tick); the checks run
    both on their own clock."""
    notify_on, fx_on = _on("RIGHTPRICE_NOTIFY_TIMER"), _on("RIGHTPRICE_FX_TIMER")
    if not (notify_on or fx_on) or _timer["thread"] is not None:
        return False

    def loop():
        n = 0
        while True:
            wake(n, notify_on, fx_on)
            n += 1
            time.sleep(EVERY)
    _timer["thread"] = threading.Thread(target=loop, daemon=True, name="rightprice-yarn-alert")
    _timer["thread"].start()
    return True
