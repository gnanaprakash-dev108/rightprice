"""Cotton prices > Bring in prices: the sites read every day (GP, 17 Dec 2026, "Market prices like a trading app", stage 3).

- The sites: CAI's upcountry spot rates (caionline.in), CCI's daily sale prices (cotcorp.org.in), MCX's cotton candy and
  ICE cotton No. 2 / Cotlook A. Each has an on/off switch (an Admin's, do:edit_rates), off at first (CAI's terms allow
  personal, non-commercial use: GP's decision of 29 Nov 2026 kept CAI off until he turns it on).
- Read for real: CAI only. CAI publishes its "Upcountry Spot Rates" as a dated PDF each working day at about 3 PM, linked
  from its home page (https://caionline.in/uploads/cards/doc/<16th_December_2026>_CAI_Upcountry_Spot_Rates.pdf). The reader
  finds the newest link on the home page, reads the PDF (pymupdf) and takes Shankar-6: Gujarat (GUJ) ICS-105, 29 mm, rupees
  a candy, the current season's column (the same grade yarn_sources.cai_shankar6 reads from CAI's daily JSON).
  CCI, MCX and ICE / Cotlook have no free page a server may read (CCI's sale results come as daily notices that change form,
  MCX's and ICE's figures are licensed market data, Cotlook's A Index is for subscribers): a switch and a link only, and
  "Coming soon" when Read now is asked of them.
- When: on the notifications' timer (rules/notify.py, every 5 minutes), once a day from 4 PM India time, Monday to Saturday,
  for a site switched on (one claim a site and day: two copies of the app never read twice). "Read now" (Admin) at once.
- A person's OK the first time: a site's readings wait (cotton_reading, status 'waiting') until a person keeps or discards
  them on Bring in prices; once a site's readings have been kept once, its later readings go in by themselves. A kept
  reading is a row of the rate master's Cotton_Prices (rules/rates.add_cotton: one rate version, who and when), never a
  yarn rate.
- Network: only through price_import._get (public addresses only, checked); the checks replace it (use()) and never reach
  the network."""
import datetime as dt
import re

import store
from foundation import clock
from rules import common

KIND = "fx"         # the writers' lock shared with the exchange rates (Market prices' fetched figures)
AUTO_WHO = "CAI daily read"
CAI_HOME = "https://caionline.in/"
CAI_PDF = re.compile(r"""(?:https?://caionline\.in/)?(uploads/cards/doc/[^"'<>\s]*Upcountry_Spot_Rates\.pdf)""", re.I)
READ_FROM = (16, 0)            # India time: CAI publishes at about 3 PM
LIMITS = (20000.0, 200000.0)    # a candy's price that reads as one (rupees)

SITES = [
    {"id": "cai", "name": "CAI upcountry spot rates", "url": "https://caionline.in/details/cai/spot-rates", "how": "Daily, 3 PM",
     "what": "Shankar-6 (GUJ ICS-105, 29 mm), Rs per candy", "reader": True},
    {"id": "cci", "name": "CCI daily sale prices", "url": "https://cotcorp.org.in/", "how": "Daily", "what": "CCI's sale prices", "reader": False},
    {"id": "mcx", "name": "MCX cotton candy", "url": "https://www.mcxindia.com/", "how": "Daily close", "what": "MCX cotton candy futures", "reader": False},
    {"id": "ice", "name": "ICE cotton No. 2 / Cotlook A", "url": "https://www.cotlook.com/", "how": "Daily close", "what": "World cotton, US cents a pound", "reader": False},
]
BY_ID = {s["id"]: s for s in SITES}


def _real_get(url):
    import price_import
    reply, _ = price_import._get(url, timeout=30)
    return reply.content


_hooks = {"get": _real_get}


def use(get=None):
    """Replace the web read (a function of an address giving its bytes); None puts the real one back. The checks only."""
    _hooks["get"] = get or _real_get


def _st():
    return store.get()


# ------------------------------------------------------------------ CAI's PDF
MONTHS = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august", "september",
                                      "october", "november", "december"], 1)}


def _num(v):
    try:
        return float(str(v).replace(",", "").strip())
    except (TypeError, ValueError):
        return None


def cai_link(html):
    """The newest Upcountry Spot Rates PDF the home page links to (its full address), or None."""
    m = CAI_PDF.search(html or "")
    return CAI_HOME + m.group(1) if m else None


def parse_cai_text(text):
    """The words of CAI's Upcountry Spot Rates sheet -> (day 'YYYY-MM-DD' or None, rows [{growth, grade_standard, staple,
    per_quintal, per_candy}]), the current season's figures (None where the sheet says N.A.)."""
    lines = [x.strip() for x in str(text or "").splitlines() if x.strip()]
    day = None
    for m in re.finditer(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]+),?\s+(\d{4})\b", " ".join(lines)):
        mo = MONTHS.get(m.group(2).lower())
        if mo:
            try:
                day = dt.date(int(m.group(3)), mo, int(m.group(1))).isoformat()
                break
            except ValueError:
                continue
    rows, i = [], 0
    while i < len(lines) - 8:
        if re.fullmatch(r"\d{1,2}", lines[i]) and lines[i + 2].upper().startswith("ICS-"):
            growth, std = lines[i + 1], lines[i + 2]
            j, staple = i + 4, []
            while j < len(lines) and not re.search(r"\d+\s*mm$", lines[j], re.I) and len(staple) < 3:
                staple.append(lines[j])
                j += 1
            if j >= len(lines) - 3:
                break
            staple = " ".join(staple + [lines[j]])
            j += 4                      # past the staple, micronaire, trash % and strength
            if j < len(lines) and lines[j].upper().startswith("N.A"):
                q = c = None
                j += 2
            else:
                q, c = _num(lines[j] if j < len(lines) else None), _num(lines[j + 1] if j + 1 < len(lines) else None)
                j += 2
                if j < len(lines) and lines[j].startswith("("):
                    j += 1
            rows.append({"growth": re.sub(r"\s+", "", growth).upper(), "grade_standard": std.upper(), "staple": re.sub(r"\s", "", staple).lower(),
                         "per_quintal": q, "per_candy": c})
            i = j
            continue
        i += 1
    return day, rows


def shankar6(rows):
    """Shankar-6 from the sheet's rows: Gujarat ICS-105, 29 mm, rupees a candy (None when the sheet has none)."""
    for r in rows:
        if r["growth"] == "GUJ" and r["grade_standard"].startswith("ICS-105") and r["staple"] == "29mm":
            v = r["per_candy"]
            return v if v and LIMITS[0] <= v <= LIMITS[1] else None
    return None


def read_cai_pdf(data):
    """The PDF's bytes -> (day, Shankar-6 per candy)."""
    import pymupdf
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        text = "\n".join(p.get_text() for p in doc)
    day, rows = parse_cai_text(text)
    return day, shankar6(rows)


# ------------------------------------------------------------------ the switches and what was read
def _sites(c):
    got = {r[0]: r for r in c.all("SELECT site, on_off, trusted, last_read, last_status, changed_at, changed_by FROM cotton_site")}
    out = []
    for s in SITES:
        r = got.get(s["id"])
        out.append(dict(s, on=bool(r and r[1]), trusted=bool(r and r[2]), last_read=r and r[3], last_status=(r and r[4]) or "",
                        changed_at=(r and r[5]) or "", changed_by=(r and r[6]) or ""))
    return out


def _readings(c, status=None, limit=20):
    sql = "SELECT id, site, day, variety, price, unit, source, status, read_at, decided_at, decided_by FROM cotton_reading"
    rows = c.all(sql + (" WHERE status = %s" if status else "") + " ORDER BY day DESC, id DESC LIMIT %s", ((status, limit) if status else (limit,)))
    return [dict(zip(("id", "site", "day", "variety", "price", "unit", "source", "status", "read_at", "decided_at", "decided_by"), r)) for r in rows]


def page():
    """GET /api/cotton-sites: each site with its switch, how often, last read; the readings waiting for a person's OK; the last 10."""
    with _st().tx() as c:
        return {"sites": _sites(c), "waiting": _readings(c, "waiting", 50), "recent": _readings(c, None, 10)}


def set_switch(payload, who=""):
    """{site, on: bool}: an Admin's (do:edit_rates)."""
    p = payload if isinstance(payload, dict) else {}
    site, on = p.get("site"), p.get("on")
    if site not in BY_ID or not isinstance(on, bool):
        raise common.Refused(400, "Say which site (cai, cci, mcx or ice) and on (true) or off (false).")
    with _st().tx(write=KIND) as c:
        c.run("INSERT INTO cotton_site (site, on_off, changed_at, changed_by) VALUES (%s, %s, %s, %s) ON CONFLICT (site) DO UPDATE "
              "SET on_off = EXCLUDED.on_off, changed_at = EXCLUDED.changed_at, changed_by = EXCLUDED.changed_by", (site, on, store._now(), who or ""))
        return {"sites": _sites(c)}


def _mark(c, site, status, stamp=None):
    c.run("INSERT INTO cotton_site (site, last_read, last_status) VALUES (%s, %s, %s) ON CONFLICT (site) DO UPDATE "
          "SET last_read = EXCLUDED.last_read, last_status = EXCLUDED.last_status", (site, stamp or store._now(), status[:300]))


def _keep(reading, who):
    """A reading into the rate master's cotton prices (rules/rates.add_cotton: one rate version)."""
    from rules import rates
    return rates.add_cotton({"date": reading["day"], "price": reading["price"], "variety": reading["variety"],
                             "source": reading["source"]}, who=who or AUTO_WHO)


def read(site="cai", who="", today=None, stamp=None):
    """Read a site now: {site, status, day, price, kept, waiting}. A site with no reader says Coming soon."""
    if site not in BY_ID:
        raise common.Refused(400, "No such site.")
    if not BY_ID[site]["reader"]:
        raise common.Refused(400, f"Coming soon: {BY_ID[site]['name']} has no free page RightPrice may read yet.")
    today = today or clock.today_india()
    try:
        link = cai_link(_hooks["get"](CAI_HOME).decode("utf8", "replace"))
        if not link:
            raise ValueError("CAI's home page links no Upcountry Spot Rates sheet")
        day, price = read_cai_pdf(_hooks["get"](link))
        if not day or not price:
            raise ValueError("the sheet has no Shankar-6 (GUJ ICS-105, 29 mm) rate")
        if day > today.isoformat():
            raise ValueError(f"the sheet's date {day} is still to come")
    except Exception as e:
        status = f"Failed: {str(e)[:160] or type(e).__name__}"
        with _st().tx(write=KIND) as c:
            _mark(c, site, status, stamp)
        return {"site": site, "status": status, "ok": False}
    reading = {"day": day, "price": price, "variety": "Shankar-6", "source": f"CAI upcountry spot rates, {day} (caionline.in)"}
    with _st().tx(write=KIND) as c:
        trusted = bool((c.one("SELECT trusted FROM cotton_site WHERE site = %s", (site,)) or [False])[0])
        new = c.run("INSERT INTO cotton_reading (site, day, variety, price, unit, source, status, read_at) VALUES (%s, %s, %s, %s, %s, %s, %s, %s) "
                    "ON CONFLICT (site, day, variety) DO NOTHING", (site, day, "Shankar-6", price, "Rs per candy", reading["source"],
                                                                  "keeping" if trusted else "waiting", store._now())).rowcount
    kept = False
    if new and trusted:
        _keep(reading, AUTO_WHO)
        kept = True
    status = ("Kept" if kept else "Waiting for an OK") if new else "Nothing new"
    with _st().tx(write=KIND) as c:
        if kept:
            c.run("UPDATE cotton_reading SET status = 'kept', decided_at = %s, decided_by = %s WHERE site = %s AND day = %s AND variety = %s",
                  (store._now(), AUTO_WHO, site, day, "Shankar-6"))
        _mark(c, site, f"{status}: Shankar-6 Rs {common.inr(price, 0)} ({day})", stamp)
    return {"site": site, "status": status, "ok": True, "day": day, "price": price, "kept": kept, "waiting": bool(new and not trusted)}


def read_now(payload, who=""):
    return read(str((payload or {}).get("site") or "cai"), who=who)


def decide(payload, who=""):
    """{id, keep: bool}: a person's OK (keep: into the cotton prices; the site's later readings then go in by themselves) or
    discard of a waiting reading (do:edit_rates)."""
    p = payload if isinstance(payload, dict) else {}
    rid, keep = p.get("id"), p.get("keep")
    if not isinstance(keep, bool) or not isinstance(rid, int):
        raise common.Refused(400, "Say which reading (id) and keep (true) or discard (false).")
    with _st().tx(write=KIND) as c:
        got = c.one("SELECT site, day, variety, price, source FROM cotton_reading WHERE id = %s AND status = 'waiting'", (rid,))
        if not got:
            raise common.Refused(409, "That reading was decided already.")
        c.run("UPDATE cotton_reading SET status = %s, decided_at = %s, decided_by = %s WHERE id = %s",
              ("keeping" if keep else "discarded", store._now(), who or "", rid))
    site, day, variety, price, source = got
    if keep:
        try:
            _keep({"day": day, "price": float(price), "variety": variety, "source": source}, who)
        except Exception:
            with _st().tx(write=KIND) as c:
                c.run("UPDATE cotton_reading SET status = 'waiting', decided_at = NULL, decided_by = '' WHERE id = %s", (rid,))
            raise
        with _st().tx(write=KIND) as c:
            c.run("UPDATE cotton_reading SET status = 'kept' WHERE id = %s", (rid,))
            c.run("INSERT INTO cotton_site (site, trusted) VALUES (%s, TRUE) ON CONFLICT (site) DO UPDATE SET trusted = TRUE", (site,))
    return page()


# ------------------------------------------------------------------ the timer
def tick(t=None):
    """One wake of the timer (rules/notify.py's): from 4 PM India time, Monday to Saturday, each site switched on that has a
    reader and was not read today is read once (claimed by its day). Returns what it did (None: nothing due)."""
    at = dt.datetime.fromtimestamp(t, clock.IST) if t is not None else clock.now_india()
    if at.weekday() == 6 or (at.hour, at.minute) < READ_FROM:
        return None
    today = at.date()
    stamp = at.astimezone(dt.timezone.utc).replace(tzinfo=None).isoformat(timespec="seconds")          # the time the read is claimed at (the timer's clock)
    since = dt.datetime.combine(today, dt.time(*READ_FROM), clock.IST).astimezone(dt.timezone.utc).replace(tzinfo=None).isoformat(timespec="seconds")
    done = []
    with _st().tx() as c:
        on = [s for s in _sites(c) if s["on"] and s["reader"]]
    for s in on:
        with _st().tx(write=KIND) as c:
            n = c.run("UPDATE cotton_site SET last_read = %s, last_status = %s WHERE site = %s AND (last_read IS NULL OR last_read < %s)",
                      (stamp, "Reading", s["id"], since)).rowcount
        if n:
            done.append(read(s["id"], who=AUTO_WHO, today=today, stamp=stamp))
    return done or None
