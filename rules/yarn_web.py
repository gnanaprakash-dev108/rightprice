"""Yarn prices > Bring in prices > Web sites (GP, 17 Dec 2026, "Market prices like a trading app", stage 4; FE-Market-BringIn;
the readers are yarn_sources.py's, the readings and their review rules/yarn_data.py's).

W1. The table of yarn web sites: the readers built into the code that give yarn prices or indices (yarn_sources.SOURCES:
    the wholesale price index's yarn items, the Textile Commissioner's cotton yarn prices) and the web addresses a person added
    (db/212_yarn_sheets.sql yarn_web_site). Each: name, web address, what it gives, how often, last read, prices held, on/off.
    A last reading that failed says so in a few words beside its time ("Failed: certificate", failed_words), the error in full
    on hover; the next week's reading tries again.
    Cotton's sites are Cotton's (GP: cotton and yarn never mix), so they are not listed here.
W2. On/off (do:edit_rates, an Admin's alone): a built-in reader's switch is the yarn data's own source switch (rules/yarn_data.py
    change_settings: off, it is not read and what was kept from it is left out of the forecast); an added address's is its own.
W3. + Add a web address (do:edit_rates): a name, a public http(s) address (as written; no name looked up), what it gives. No reader
    is built for it yet: it is stored and marked "Reader to be built"; nothing reads it.
W4. Readings wait for a person's OK: a reading of a built-in reader is a yarn_data reading in review; Keep keeps it
    (yarn_data.keep), Skip discards it (yarn_data.discard). Nothing read goes into a price by itself.
W5. Weekly: each built-in reader that is on is read once a week, in the background, on the server (yarn_data.start_fetch, the
    web through price_import's safe fetch: public addresses only), into the review of W4. A claim per reader and week
    (yarn_web_run) keeps two copies of the app from reading twice. Off with RIGHTPRICE_YARN_WEB_TIMER=off, and whenever the
    clock is a made-up one (RIGHTPRICE_TODAY, the checks): no check reaches the network."""
import os
import re
import threading
import time

import data_yarn
import store
import yarn_sources as ys
from foundation import audit, clock
from rules import common, yarn_data, yarn_sheets

YARN_READERS = ("wpi", "txc_note")          # W1: the built-in readers that give yarn figures
EVERY = 3600                                # the weekly timer wakes every hour
FIRST_WAIT = 600                            # and first 10 minutes after the app starts
AUDIT = "yarn_web_site"
audit.ENTITIES.setdefault(AUDIT, "Yarn prices: a web site")
_timer = {"thread": None}


def _now():
    return store._now()


def _added(c=None):
    def read(cc):
        return [{"id": int(i), "name": n, "url": u, "gives": g, "on": bool(o), "added_by": b, "added_at": a}
                for i, n, u, g, o, b, a in cc.all("SELECT id, name, url, gives, is_on, added_by, added_at FROM yarn_web_site "
                                                    "WHERE removed_at IS NULL ORDER BY id")]
    if c is not None:
        return read(c)
    with store.get().tx() as cc:
        return read(cc)


def waiting():
    """W4: the readings of the yarn web sites waiting for a person's OK, newest first."""
    out = []
    for f in data_yarn.fetches(60):
        if f["source"] not in YARN_READERS or f["status"] != "review":
            continue
        try:
            r = yarn_data.review(f["id"], limit=0)
        except common.Refused:
            continue
        last = max((s["last"] for s in r.get("series") or []), default=None)
        out.append({"fetch_id": f["id"], "site": ys.SOURCES[f["source"]]["name"], "source": f["source"], "read_at": f["asked_at"],
                    "by": f["asked_by"], "how": f["how"], "series": len(r.get("series") or []), "points": r.get("points", 0),
                    "counts": r.get("counts") or {}, "last": last})
    return out


def sites_page(can_edit=False):
    """GET /api/yarn-web/sites (W1, W4)."""
    st = yarn_data._settings()
    held = yarn_data.held_summary()
    last, why = {}, {}
    for f in data_yarn.fetches(200):            # newest first: each reader's last reading that ended
        if f["status"] in ("review", "kept", "discarded", "failed") and f["source"] not in last:
            last[f["source"]] = f["asked_at"]
            if f["status"] == "failed":
                why[f["source"]] = (failed_words(f.get("error")), str(f.get("error") or "")[:300])
    rows = []
    for k in YARN_READERS:
        s = ys.SOURCES[k]
        rows.append({"id": "src:" + k, "name": s["name"], "url": s["url"], "gives": s["what"], "how_often": "Weekly",
                     "last_read": last.get(k), "last_status": why.get(k, ("", ""))[0], "last_error": why.get(k, ("", ""))[1], "prices": sum(x["months"] for x in held.get(k, [])), "on": yarn_data.source_on(k, st),
                     "reader": True, "why_off": "" if yarn_data.source_on(k, st) else (s["why_off"] or "")})
    for a in _added():
        rows.append({"id": f"web:{a['id']}", "name": a["name"], "url": a["url"], "gives": a["gives"], "how_often": "Reader to be built",
                     "last_read": None, "prices": 0, "on": a["on"], "reader": False, "why_off": ""})
    return {"sites": rows, "waiting": waiting(), "can_edit": bool(can_edit)}


def failed_words(error):
    """W1: a failed reading in a few plain words for Last read ("Failed: certificate"); the whole error is kept beside it."""
    e = str(error or "")
    if re.search(r"CERTIFICATE_VERIFY_FAILED|SSLError|certificate", e, re.I):
        return "Failed: certificate"
    if re.search(r"timed? ?out|Timeout", e, re.I):
        return "Failed: timed out"
    hit = re.search(r"answered (\d{3})", e)
    if hit:
        return f"Failed: the site answered {hit.group(1)}"
    if re.search(r"could not be found|NameResolution|getaddrinfo|ConnectionError|Connection refused|NewConnectionError", e, re.I):
        return "Failed: site not reached"
    return "Failed: could not read"


def _not_public(url):
    """W3: an address is stored only when it is a public http(s) one, read as written (no name looked up: nothing reads it until
    its reader is built). ANY FUTURE READER OF THESE ADDRESSES MUST FETCH THROUGH price_import's SAFE FETCH (it looks the name up
    and checks every address again, redirects too): this check alone does not make an address safe to fetch."""
    from urllib.parse import urlsplit
    if any(ch.isspace() or ord(ch) < 32 for ch in url) or "\\" in url:
        return "no spaces or backslashes."
    try:
        p = urlsplit(url)
        host = (p.hostname or "").lower().rstrip(".")
    except ValueError:
        return "it is not a web address."
    if p.scheme.lower() not in ("http", "https") or not host or "." not in host:
        return "give an address starting http:// or https://, with its site's name."
    if p.username or p.password or "@" in p.netloc:
        return "no user name or password in the address."
    if host == "localhost" or host.endswith((".localhost", ".local", ".internal")):
        return f"{host} is not a public address."
    ip = _as_ip(host)
    if ip is False or (ip is not None and not ip.is_global):
        return f"{host} is not a public address."
    return None


def _as_ip(host):
    """The address a host written as numbers stands for, its short and odd forms read as a fetcher would (127.1, 0x7f.1,
    0177.0.0.1, 2130706433, [::ffff:127.0.0.1]); None for a site's name; False for numbers that are no address."""
    import ipaddress
    import socket
    h = host.strip("[]")
    try:
        ip = ipaddress.ip_address(h)
    except ValueError:
        if not re.fullmatch(r"(0x[0-9a-f]*|[0-9]+)", h.split(".")[-1]):
            return None                     # a name (no top-level domain is a number)
        try:
            ip = ipaddress.IPv4Address(socket.inet_aton(h))
        except (OSError, ValueError):
            return False
    if ip.version == 6 and (ip.ipv4_mapped or ip.sixtofour):
        return ip.ipv4_mapped or ip.sixtofour
    return ip


def add_site(payload, who=""):
    """POST /api/yarn-web/sites (do:edit_rates, W3)."""
    p = payload if isinstance(payload, dict) else {}
    name = re.sub(r"\s+", " ", str(p.get("name") or "")).strip()
    url = str(p.get("url") or "").strip()
    gives = re.sub(r"\s+", " ", str(p.get("gives") or "")).strip()[:200]
    if not name or len(name) > 80:
        raise common.Refused(400, "Give the site a name (up to 80 characters).")
    if not url:
        raise common.Refused(400, "Give the site's web address.")
    if not re.match(r"^https?://", url, re.I):
        url = "https://" + url
    why = _not_public(url)
    if why:
        raise common.Refused(400, f"That web address is not kept: {why}")
    with store.get().tx(write=yarn_sheets.WRITE) as c:
        if any(a["url"].rstrip("/").lower() == url.rstrip("/").lower() for a in _added(c)):
            raise common.Refused(409, "That web address is in the list already.")
        c.run("INSERT INTO yarn_web_site (name, url, gives, is_on, added_by, added_at) VALUES (%s, %s, %s, TRUE, %s, %s)",
              (name, url, gives, who, _now()))
        audit.record(AUDIT, url, "site added", None, {"name": name, "url": url, "gives": gives}, who=who, c=c)
    return sites_page(True)


def switch(payload, who=""):
    """POST /api/yarn-web/sites/switch {id, on} (do:edit_rates, W2)."""
    p = payload if isinstance(payload, dict) else {}
    sid, on = str(p.get("id") or ""), bool(p.get("on"))
    if sid.startswith("src:") and sid[4:] in YARN_READERS:
        yarn_data.change_settings({"sources": {sid[4:]: on}}, who=who)
        return sites_page(True)
    if sid.startswith("web:") and sid[4:].isdigit():
        with store.get().tx(write=yarn_sheets.WRITE) as c:
            n = c.run("UPDATE yarn_web_site SET is_on = %s WHERE id = %s AND removed_at IS NULL", (on, int(sid[4:]))).rowcount
            if not n:
                raise common.Refused(404, "There is no such web site")
            audit.record(AUDIT, sid, "switched " + ("on" if on else "off"), None, {"on": on}, who=who, c=c)
        return sites_page(True)
    raise common.Refused(404, "There is no such web site")


def _ours(payload):
    try:
        fid = int((payload if isinstance(payload, dict) else {}).get("fetch_id") or 0)
    except (TypeError, ValueError):
        raise common.Refused(400, "Say which reading (its id)")
    f = data_yarn.fetch(fid, full=False)
    if f is None or f["source"] not in YARN_READERS:
        raise common.Refused(404, "There is no such reading of a yarn web site")
    return {"fetch_id": fid}


def keep(payload, who=""):
    """POST /api/yarn-web/keep {fetch_id} (do:edit_rates, W4)."""
    return yarn_data.keep(_ours(payload), who=who)


def skip(payload, who=""):
    """POST /api/yarn-web/skip {fetch_id} (do:edit_rates, W4)."""
    return yarn_data.discard(_ours(payload), who=who)


# ------------------------------------------------------------------ W5: once a week
def week_slot(source, day=None):
    y, w, _ = (day or clock.today_india()).isocalendar()
    return f"{source}:{y}-W{w:02d}"


def tick(day=None, start=None):
    """One wake: each built-in reader that is on, not yet claimed this week, is claimed and read into the review. start: the
    reading's start (yarn_data.start_fetch; the checks give a fake). Returns the sources started."""
    start = start or yarn_data.start_fetch
    st = yarn_data._settings()
    done = []
    for k in YARN_READERS:
        if not yarn_data.source_on(k, st):
            continue
        slot = week_slot(k, day)
        with store.get().tx(write=yarn_sheets.WRITE) as c:
            got = c.run("INSERT INTO yarn_web_run (slot, at) VALUES (%s, %s) ON CONFLICT (slot) DO NOTHING", (slot, _now())).rowcount
        if not got:
            continue
        try:
            r = start({"source": k, "how": "web"}, who="Weekly reading")
        except Exception:
            # not started: the week's claim is given back, so the next wake tries again
            with store.get().tx(write=yarn_sheets.WRITE) as c:
                c.run("DELETE FROM yarn_web_run WHERE slot = %s AND fetch_id IS NULL", (slot,))
            raise
        with store.get().tx(write=yarn_sheets.WRITE) as c:
            c.run("UPDATE yarn_web_run SET fetch_id = %s WHERE slot = %s", (r.get("fetch_id"), slot))
        done.append(k)
    return done


def timer_off():
    return (os.environ.get("RIGHTPRICE_YARN_WEB_TIMER", "").strip().lower() in ("off", "0", "no")
            or bool(os.environ.get("RIGHTPRICE_TODAY", "").strip()))


def start_timer():
    """W5's timer inside the app (its own thread, as the 7 AM timer has its own). Not when timer_off()."""
    if timer_off() or _timer["thread"] is not None or store.missing():
        return False

    def loop():
        time.sleep(FIRST_WAIT)
        while True:
            try:
                with store.own_connection("yarn-web"):
                    tick()
            except Exception as e:
                try:
                    from foundation import errors
                    errors.note(e, source="yarn web sites' weekly reading")
                except Exception:
                    pass
            time.sleep(EVERY)
    _timer["thread"] = threading.Thread(target=loop, daemon=True, name="rightprice-yarn-web")
    _timer["thread"].start()
    return True
