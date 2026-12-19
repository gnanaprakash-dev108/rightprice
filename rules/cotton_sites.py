"""Cotton prices > Bring in prices: the sites read every day (GP, 17 Dec 2026, "Market prices like a trading app", stage 3).

- The sites: CAI's upcountry spot rates (caionline.in), CCI's daily sale prices (cotcorp.org.in), MCX's cotton candy and
  ICE cotton No. 2 / Cotlook A. Each has an on/off switch (an Admin's, do:edit_rates), off at first (CAI's terms allow
  personal, non-commercial use: GP's decision of 29 Nov 2026 kept CAI off until he turns it on).
- Read for real (18 Dec 2026): CAI, CCI and Cotlook's A Index.
  - CAI publishes its "Upcountry Spot Rates" as a dated PDF each working day at about 3 PM, linked from its home page
    (https://caionline.in/uploads/cards/doc/<16th_December_2026>_CAI_Upcountry_Spot_Rates.pdf). The reader finds the newest
    link on the home page, reads the PDF (pymupdf) and takes Shankar-6: Gujarat (GUJ) ICS-105, 29 mm, rupees a candy, the
    current season's column (the same grade yarn_sources.cai_shankar6 reads from CAI's daily JSON).
  - CCI posts its "Floor price for e-auction" (its daily sale price) as a dated PDF linked from its home page
    (https://cotcorp.org.in/storage/AnnouncementDocument/Announcement_<n>_FLOOR_PRICE__<17.12.2026>_<season>.pdf): a row per
    branch and variety, rupees a candy. Each row is its own series, "CCI <branch> <variety> <staple> mm" (robots.txt allows all).
  - Cotlook's home page (https://www.cotlook.com/) shows the A Index, US cents a pound, with its date (about 2:30 PM GMT, so
    the 4 PM India time read finds the day before's): its own series, "Cotlook A Index", never mixed with the rupee ones.
    Cotlook's terms allow reasonable automated reading, the content for personal, non-commercial use (as CAI's): off at first.
  - MCX and ICE: no free page a server may read (MCX's site answers 403 to a program, its figures are licensed market data;
    ICE's terms forbid robots and data mining): a switch and a link only, and "Coming soon" when Read now is asked of them.
- Gujcot first (GP, 19 Dec 2026, "Ok follow gujcot", after the check of the chart against Gujcot day by day): Shankar-6
  follows Gujcot Trade Association's daily spot rate (https://www.gujcot.com/, its card "Shankar 6, 29 mm": a low, a high and
  their average, Rs a candy, ex-gin, at 3 PM; ?date=YYYY-MM-DD gives an earlier day's card, and a day with no market shows
  the day before's, so a card is taken only for the day it is dated). The average is the price; the range goes in its Source.
  Gujcot's price of a day takes the place of any other Shankar-6 price of that day; CAI's is the backup, put in only for a
  day that has no price yet (Gujcot's, read later the same day, then takes its place). The fill goes over the last FILL_BACK
  days, newest first: every working day whose Shankar-6 is not Gujcot's is asked of Gujcot (a day Gujcot has none of keeps
  what it has; a day with nothing at all is asked of CAI).
- When: on the notifications' timer (rules/notify.py, every 5 minutes), from 4 PM India time, Monday to Saturday, for a
  site switched on (each try claimed: two copies of the app never read twice). "Read now" (Admin) at once.
- CAI's Shankar-6 goes in by itself (AUTO_SITES, GP 18 Dec 2026, "why cotton price is not fetching"), and a gap of more than
  GAP days in it is filled from CAI's rates by date, a few days a wake (fill). The other sites:
- A person's OK, always: every reading waits (cotton_reading, status 'waiting') until a person keeps or discards it on
  Bring in prices (GP's rule: never change a rate unless GP asks). AUTO_KEEP_AFTER_FIRST (off) would let a site whose
  reading was kept once put its later readings in by themselves; it stays off unless GP says so. A kept reading is a row
  of the rate master's Cotton_Prices (rules/rates.add_cotton: one rate version, who and when), never a yarn rate.
- A read that finds nothing new (or fails) is tried again every RETRY_EVERY minutes until READ_UNTIL (8 PM India time).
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
READ_UNTIL = (20, 0)           # nothing new yet (or a failed read): tried again until 8 PM
RETRY_EVERY = 30               # minutes between those tries
# GP's rule "never change a rate unless GP asks": every reading waits for a person's Keep. True: once a site's reading was
# kept, its later readings go into the cotton prices by themselves (off until GP says so).
AUTO_KEEP_AFTER_FIRST = False
# GP, 18 Dec 2026 ("why cotton price is not fetching"): CAI's Shankar-6 goes into the cotton prices by itself, with no OK
AUTO_SITES = ("gujcot", "cai")
PRIMARY = "gujcot"              # GP, 19 Dec 2026, "Ok follow gujcot": its Shankar-6 takes the place of any other of the day
GUJCOT_HOME = "https://www.gujcot.com/"
FILL_DAYS = 30                  # days asked of CAI per wake while a gap is filled (rules/cotton_sites.fill)
FILL_BACK = 400                 # never further back than this many days
GAP = 7                         # days with no Shankar-6 price that make a gap to fill
CAI_DAY = "https://caionline.in/details/cai/spot-rates/by/date"
LIMITS = (20000.0, 200000.0)    # a candy's price that reads as one (rupees)
CENTS = (20.0, 400.0)           # US cents a pound that read as the A Index
CANDY, CENTS_LB = "Rs per candy", "US cents/lb"
CCI_HOME = "https://cotcorp.org.in/"
CCI_PDF = re.compile(r"""(?:https?://cotcorp\.org\.in/)?/?(storage/[^"'<>\s]*FLOOR_PRICE[^"'<>\s]*\.pdf)""", re.I)
COTLOOK_HOME = "https://www.cotlook.com/"

SITES = [
    {"id": "gujcot", "name": "Gujcot spot rates", "url": "https://www.gujcot.com/desk/spot-rates", "how": "Daily, 3 PM",
     "what": "Shankar-6 (29 mm), ex-gin, the average of the day's range, Rs per candy", "reader": True},
    {"id": "cai", "name": "CAI upcountry spot rates", "url": "https://caionline.in/details/cai/spot-rates", "how": "Daily, 3 PM",
     "what": "Shankar-6 (GUJ ICS-105, 29 mm), Rs per candy", "reader": True},
    {"id": "cci", "name": "CCI daily sale prices", "url": "https://cotcorp.org.in/", "how": "Daily",
     "what": "Floor price for e-auction by branch and variety, Rs per candy", "reader": True},
    {"id": "mcx", "name": "MCX cotton candy", "url": "https://www.mcxindia.com/", "how": "Daily close", "what": "MCX cotton candy futures", "reader": False},
    {"id": "ice", "name": "ICE cotton No. 2", "url": "https://www.ice.com/products/254/Cotton-No-2-Futures", "how": "Daily close",
     "what": "World cotton futures, US cents a pound", "reader": False},
    {"id": "cotlook", "name": "Cotlook A Index", "url": "https://www.cotlook.com/", "how": "Daily, 2:30 PM GMT",
     "what": "World cotton, US cents a pound", "reader": True},
]
BY_ID = {s["id"]: s for s in SITES}


def _real_get(url):
    import price_import
    reply, _ = price_import._get(url, timeout=30)
    return reply.content


def _real_post(url, form):
    import price_import
    reply, _ = price_import._get(url, timeout=30, method="POST", fields=form)
    return reply.content


_hooks = {"get": _real_get, "post": _real_post}


def use(get=None, post=None):
    """Replace the web read (a function of an address giving its bytes; post: of an address and a form); None puts the real
    one back. The checks only."""
    _hooks["get"] = get or _real_get
    _hooks["post"] = post or (_real_post if get is None else _no_post)         # a check's stand-in never reaches the web


def _no_post(url, form):
    raise OSError("no web in the checks")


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


def name_day(link):
    """The date in a sheet's file name (..._16th_December_2026_CAI_Upcountry_Spot_Rates.pdf) as 'YYYY-MM-DD', or None."""
    for m in re.finditer(r"(\d{1,2})(?:st|nd|rd|th)?(?:[_\s,-]|%20)+([A-Za-z]+)(?:[_\s,-]|%20)+(\d{4})", str(link or "")):
        mo = MONTHS.get(m.group(2).lower())
        if mo:
            try:
                return dt.date(int(m.group(3)), mo, int(m.group(1))).isoformat()
            except ValueError:
                continue
    return None


def cai_link(html):
    """The newest Upcountry Spot Rates PDF the home page links to (by the date in its file name; the first link when none
    is dated), its full address, or None."""
    links = [m.group(1) for m in CAI_PDF.finditer(html or "")]
    if not links:
        return None
    dated = [(name_day(x), -i, x) for i, x in enumerate(links) if name_day(x)]
    return CAI_HOME + (max(dated)[2] if dated else links[0])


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


# ------------------------------------------------------------------ CCI's floor price PDF
def dotted_day(text):
    """The first dd.mm.yyyy date in a text (CCI's file names and sheets) as 'YYYY-MM-DD', or None."""
    for m in re.finditer(r"(?<!\d)(\d{1,2})[.](\d{1,2})[.](\d{4})(?!\d)", str(text or "")):
        try:
            return dt.date(int(m.group(3)), int(m.group(2)), int(m.group(1))).isoformat()
        except ValueError:
            continue
    return None


def cci_link(html, today=None):
    """The newest floor price PDF CCI's home page links to (by the date in its file name), or None. With today, a sheet
    dated still to come (CCI posts some ahead of their auction) is passed over for the newest one up to today."""
    links = list(dict.fromkeys(CCI_HOME + m.group(1) for m in CCI_PDF.finditer(html or "")))
    # the floor price for export (CFR, US cents a pound) sits beside the e-auction one since 18 Dec 2026: never read it
    links = [x for x in links if "export" not in x.rsplit("/", 1)[-1].lower()]
    dated = [(dotted_day(x), -i, x) for i, x in enumerate(links) if dotted_day(x)]
    if today is not None:
        dated = [d for d in dated if d[0] <= today.isoformat()]
    return max(dated)[2] if dated else (links[0] if links else None)


def parse_cci_text(text):
    """The words of CCI's floor price sheet -> (day or None, rows [{branch, variety, staple, price}]): each row is a branch
    written "<Hindi>/<English>", its variety, staple (mm), micronaire range and price in rupees a candy."""
    lines = [x.strip() for x in str(text or "").splitlines() if x.strip()]
    day = dotted_day(" ".join(lines))
    rows = []
    for i in range(len(lines) - 4):
        br = re.search(r"/\s*([A-Za-z][A-Za-z .()-]*?)\s*$", lines[i])
        staple, mic, price = lines[i + 2], lines[i + 3], _num(lines[i + 4])
        if not br or not re.fullmatch(r"\d{2}(?:\.\d)?\+?", staple) or not re.fullmatch(r"\d(?:\.\d+)?\s*-\s*\d(?:\.\d+)?", mic):
            continue
        if price is None or not LIMITS[0] <= price <= LIMITS[1]:
            continue
        rows.append({"branch": br.group(1).strip(), "variety": re.sub(r"\s+", " ", lines[i + 1]), "staple": staple, "price": price})
    return day, rows


def read_cci_pdf(data):
    import pymupdf
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        return parse_cci_text("\n".join(p.get_text() for p in doc))


def cci_name(r):
    return f"CCI {r['branch']} {r['variety']} {r['staple']} mm"


# ------------------------------------------------------------------ Cotlook's A Index (its home page)
def parse_cotlook(html):
    """Cotlook's home page -> (day 'YYYY-MM-DD' or None, the A Index in US cents a pound or None)."""
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html or "", "lxml")
    when = soup.find(id="indexDate")
    row = soup.find(id="aIndex")
    parts = [x.get_text(" ").strip() for x in (when, row) if x]
    text = " ".join(parts) if any(parts) else soup.get_text(" ")       # the whole page only when neither part is there
    day = None
    m = re.search(r"(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]{3,9})\.?,?\s+(\d{4})", text)
    if m:
        mo = next((v for k, v in MONTHS.items() if k.startswith(m.group(2).lower()[:3])), None)
        try:
            day = dt.date(int(m.group(3)), mo, int(m.group(1))).isoformat() if mo else None
        except ValueError:
            day = None
    v = re.search(r"A Index\s+(\d{2,3}(?:\.\d+)?)", text)
    value = float(v.group(1)) if v else None
    return day, (value if value is not None and CENTS[0] <= value <= CENTS[1] else None)


# ------------------------------------------------------------------ Gujcot's spot rate card (its home page)
def parse_gujcot(html):
    """Gujcot's page -> (day 'YYYY-MM-DD' or None, {low, high, price} of Shankar 6, 29 mm, Rs a candy, or None). The card
    reads "Date : 18-12-2026" and a row "Shankar 6 | 29 | 3.8 | 67,900 - 68,200 | 68,050 | ..." (variety, staple, mic., the
    range, the average); the average is the price."""
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " | ", str(html or "")).replace("&nbsp;", " ").replace("&#160;", " "))
    d = re.search(r"Date\s*:[\s|]*(\d{1,2})-(\d{1,2})-(\d{4})", text)
    day = None
    if d:
        try:
            day = dt.date(int(d.group(3)), int(d.group(2)), int(d.group(1))).isoformat()
        except ValueError:
            day = None
    row = re.search(r"Shankar[\s-]*6[\s|]+29[\s|]+[\d.]+[\s|]+([\d,]+)\s*-\s*([\d,]+)[\s|]+([\d,]+)", text[d.end():] if d else text, re.I)
    if not row:
        return day, None
    low, high, avg = (_num(x) for x in row.groups())
    if not all(v and LIMITS[0] <= v <= LIMITS[1] for v in (low, high, avg)) or not low <= avg <= high:
        return day, None
    return day, {"low": low, "high": high, "price": avg}


def gujcot_source(day, got):
    return f"Gujcot spot rate, {day} (gujcot.com): average of Rs {common.inr(got['low'], 0)} to {common.inr(got['high'], 0)}"


def gujcot_day(d):
    """Gujcot's Shankar-6 of one day (a date): {low, high, price}, or None when its card for that day is not there (a day
    with no market shows the day before's card)."""
    day, got = parse_gujcot(_text(f"{GUJCOT_HOME}?date={d.isoformat()}"))
    if not day:                     # no dated card at all (an error page, a new layout): a failure, asked again later
        raise ValueError("Gujcot's page shows no dated spot rate card")
    return got if day == d.isoformat() else None


# ------------------------------------------------------------------ each site's reader: today -> its readings
def _text(url):
    return _hooks["get"](url).decode("utf8", "replace")


def _read_cai(today):
    link = cai_link(_text(CAI_HOME))
    if not link:
        raise ValueError("CAI's home page links no Upcountry Spot Rates sheet")
    sheet_day, price = read_cai_pdf(_hooks["get"](link))
    day = name_day(link) or sheet_day          # the file name's date first: the sheet's words can carry other dates
    if not day or not price:
        raise ValueError("the sheet has no Shankar-6 (GUJ ICS-105, 29 mm) rate")
    return [{"day": day, "variety": "Shankar-6", "price": price, "unit": CANDY, "source": f"CAI upcountry spot rates, {day} (caionline.in)"}]


def _read_gujcot(today):
    day, got = parse_gujcot(_text(GUJCOT_HOME))
    if not day or not got:
        raise ValueError("Gujcot's page shows no Shankar-6 (29 mm) spot rate with its date")
    return [{"day": day, "variety": "Shankar-6", "price": got["price"], "unit": CANDY, "source": gujcot_source(day, got)}]


def _read_cci(today):
    link = cci_link(_text(CCI_HOME), today)
    if not link:
        raise ValueError("CCI's home page links no floor price sheet")
    sheet_day, rows = read_cci_pdf(_hooks["get"](link))
    day = dotted_day(link.rsplit("/", 1)[-1]) or sheet_day
    if not day or not rows:
        raise ValueError("the floor price sheet has no price a candy")
    return [{"day": day, "variety": cci_name(r), "price": r["price"], "unit": CANDY, "source": f"CCI floor price for e-auction, {day} (cotcorp.org.in)"}
            for r in rows]


def _read_cotlook(today):
    day, value = parse_cotlook(_text(COTLOOK_HOME))
    if not day or value is None:
        raise ValueError("Cotlook's home page shows no A Index with its date")
    return [{"day": day, "variety": "Cotlook A Index", "price": value, "unit": CENTS_LB, "source": f"Cotlook A Index, {day} (cotlook.com)"}]


READERS = {"gujcot": _read_gujcot, "cai": _read_cai, "cci": _read_cci, "cotlook": _read_cotlook}


def money(price, unit):
    """A reading's figure in words: "Rs 61,700" for rupees, "98.50 US cents/lb" for the A Index."""
    return f"Rs {common.inr(price, 0)}" if "candy" in str(unit).lower() or str(unit).startswith("Rs") else f"{price:.2f} {unit}"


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


def page(can_edit=False):
    """GET /api/cotton-sites: each site with its switch, how often, last read; the readings waiting for a person's OK; the last 10.
    Who changed a switch or decided a reading: for whoever may edit rates, with their names beside the addresses
    (access.add_names); left out for everyone else."""
    with _st().tx() as c:
        out = {"sites": _sites(c), "waiting": _readings(c, "waiting", 50), "recent": _readings(c, None, 10)}
    from rules import access
    if can_edit:
        access.add_names(out["sites"], "changed_by")
        access.add_names(out["waiting"] + out["recent"], "decided_by")
    else:
        for r in out["sites"]:
            r.pop("changed_by", None)
        for r in out["waiting"] + out["recent"]:
            r.pop("decided_by", None)
    return out


def set_switch(payload, who=""):
    """{site, on: bool}: an Admin's (do:edit_rates)."""
    p = payload if isinstance(payload, dict) else {}
    site, on = p.get("site"), p.get("on")
    if site not in BY_ID or not isinstance(on, bool):
        raise common.Refused(400, "Say which site (" + ", ".join(BY_ID) + ") and on (true) or off (false).")
    with _st().tx(write=KIND) as c:
        c.run("INSERT INTO cotton_site (site, on_off, changed_at, changed_by) VALUES (%s, %s, %s, %s) ON CONFLICT (site) DO UPDATE "
              "SET on_off = EXCLUDED.on_off, changed_at = EXCLUDED.changed_at, changed_by = EXCLUDED.changed_by", (site, on, store._now(), who or ""))
        sites = _sites(c)
    from rules import access
    return {"sites": access.add_names(sites, "changed_by")}


def _mark(c, site, status, stamp=None):
    c.run("INSERT INTO cotton_site (site, last_read, last_status) VALUES (%s, %s, %s) ON CONFLICT (site) DO UPDATE "
          "SET last_read = EXCLUDED.last_read, last_status = EXCLUDED.last_status", (site, stamp or store._now(), status[:300]))


def _keep(reading, who, site=None):
    """A reading into the rate master's cotton prices (one rate version). A Shankar-6 reading of a site that goes in by itself
    (AUTO_SITES): Gujcot's takes the place of the day's other Shankar-6 price, CAI's goes in only for a day with none
    (rules/rates.add_cottons; None: nothing changed). Any other: rules/rates.add_cotton."""
    from rules import rates
    if site in AUTO_SITES and common.cotton_variety(reading["variety"]) == common.SHANKAR6:
        return rates.add_cottons([{"date": reading["day"], "price": reading["price"], "variety": reading["variety"], "unit": reading.get("unit") or CANDY,
                                   "source": reading["source"], "replace": site == PRIMARY}], who=who or AUTO_WHO,
                                 reason=f"Cotton price added: {reading['day']}, {money(reading['price'], reading.get('unit') or CANDY)} ({BY_ID[site]['name']})")
    return rates.add_cotton({"date": reading["day"], "price": reading["price"], "variety": reading["variety"],
                             "unit": reading.get("unit") or CANDY, "source": reading["source"]}, who=who or AUTO_WHO)


def read(site="cai", who="", today=None, stamp=None):
    """Read a site now: {site, status, day, price, kept, waiting, readings}. A site with no reader says Coming soon. Each of its
    readings (a variety on a day) waits for a person's OK; one already read is not read again."""
    if site not in BY_ID:
        raise common.Refused(400, "No such site.")
    if not BY_ID[site]["reader"] or site not in READERS:
        raise common.Refused(400, f"Coming soon: {BY_ID[site]['name']} has no free page RightPrice may read yet.")
    today = today or clock.today_india()
    try:
        got = READERS[site](today)
        if not got:
            raise ValueError("nothing to read")
        ahead = [r for r in got if r["day"] > today.isoformat()]
        got = [r for r in got if r["day"] <= today.isoformat()]      # a row dated still to come is left out, the rest kept
        if not got:
            raise ValueError(f"the sheet's date {max(r['day'] for r in ahead)} is still to come")
        day = max(r["day"] for r in got)
    except Exception as e:
        status = f"Failed: {str(e)[:160] or type(e).__name__}"
        with _st().tx(write=KIND) as c:
            _mark(c, site, status, stamp)
        return {"site": site, "status": status, "ok": False}
    with _st().tx(write=KIND) as c:
        trusted = site in AUTO_SITES or (AUTO_KEEP_AFTER_FIRST and bool((c.one("SELECT trusted FROM cotton_site WHERE site = %s", (site,)) or [False])[0]))
        new = [r for r in got if c.run(
            "INSERT INTO cotton_reading (site, day, variety, price, unit, source, status, read_at) VALUES (%s, %s, %s, %s, %s, %s, %s, %s) "
            "ON CONFLICT (site, day, variety) DO NOTHING", (site, r["day"], r["variety"], r["price"], r["unit"], r["source"],
                                                          "keeping" if trusted else "waiting", store._now())).rowcount]
    kept, passed = [], []
    if new and trusted:
        for r in new:
            try:
                (kept if _keep(r, AUTO_WHO, site) is not None or site not in AUTO_SITES else passed).append(r)
            except Exception as e:             # this reading and the rest wait for a person instead; the site says why
                with _st().tx(write=KIND) as c:
                    c.run("UPDATE cotton_reading SET status = 'waiting' WHERE site = %s AND status = 'keeping'", (site,))
                    for k in kept:
                        c.run("UPDATE cotton_reading SET status = 'kept', decided_at = %s, decided_by = %s WHERE site = %s AND day = %s AND variety = %s",
                              (store._now(), AUTO_WHO, site, k["day"], k["variety"]))
                    status = f"Failed: keeping {r['variety']} ({r['day']}): {str(e)[:120] or type(e).__name__}"
                    _mark(c, site, status, stamp)
                return {"site": site, "status": status, "ok": False, "day": r["day"], "price": r["price"], "kept": False, "waiting": True}
    first = got[0]
    status = ("Kept" if kept else "Not needed: the day's price is held" if passed else "Waiting for an OK") if new \
        else ("Nothing new" if day < today.isoformat() else "Already read")
    what = f"{first['variety']} {money(first['price'], first['unit'])}" if len(got) == 1 else f"{len(new) or len(got)} prices"
    with _st().tx(write=KIND) as c:
        for k in kept:
            c.run("UPDATE cotton_reading SET status = 'kept', decided_at = %s, decided_by = %s WHERE site = %s AND day = %s AND variety = %s",
                  (store._now(), AUTO_WHO, site, k["day"], k["variety"]))
        for k in passed:
            c.run("UPDATE cotton_reading SET status = 'not needed', decided_at = %s, decided_by = %s WHERE site = %s AND day = %s AND variety = %s",
                  (store._now(), AUTO_WHO, site, k["day"], k["variety"]))
        _mark(c, site, f"{status}: {what} ({day})", stamp)
    return {"site": site, "status": status, "ok": True, "day": day, "price": first["price"], "kept": bool(kept),
            "waiting": bool(new and not trusted), "readings": len(new)}


def read_now(payload, who=""):
    return read(str((payload or {}).get("site") or "cai"), who=who)


def decide(payload, who=""):
    """{id, keep: bool}: a person's OK (keep: into the cotton prices) or discard of a waiting reading (do:edit_rates). With
    AUTO_KEEP_AFTER_FIRST on (off: GP's rule), the site's later readings would then go in by themselves."""
    p = payload if isinstance(payload, dict) else {}
    rid, keep = p.get("id"), p.get("keep")
    if not isinstance(keep, bool) or not isinstance(rid, int):
        raise common.Refused(400, "Say which reading (id) and keep (true) or discard (false).")
    with _st().tx(write=KIND) as c:
        got = c.one("SELECT site, day, variety, price, source, unit FROM cotton_reading WHERE id = %s AND status = 'waiting'", (rid,))
        if not got:
            raise common.Refused(409, "That reading was decided already.")
        c.run("UPDATE cotton_reading SET status = %s, decided_at = %s, decided_by = %s WHERE id = %s",
              ("keeping" if keep else "discarded", store._now(), who or "", rid))
    site, day, variety, price, source, unit = got
    if keep:
        try:
            _keep({"day": day, "price": float(price), "variety": variety, "source": source, "unit": unit}, who)
        except Exception:
            with _st().tx(write=KIND) as c:
                c.run("UPDATE cotton_reading SET status = 'waiting', decided_at = NULL, decided_by = '' WHERE id = %s", (rid,))
            raise
        with _st().tx(write=KIND) as c:
            c.run("UPDATE cotton_reading SET status = 'kept' WHERE id = %s", (rid,))
            if AUTO_KEEP_AFTER_FIRST:
                c.run("INSERT INTO cotton_site (site, trusted) VALUES (%s, TRUE) ON CONFLICT (site) DO UPDATE SET trusted = TRUE", (site,))
    return page(can_edit=True)          # do:edit_rates only


# ------------------------------------------------------------------ the gap (GP, 18 Dec 2026)
_asked_empty = set()            # days CAI had no Shankar-6 for (a holiday), in this run of the app: not asked again


def gap_days(today):
    """The working days (Monday to Saturday) with no Shankar-6 price, from the start of the newest gap of more than GAP days
    (else the day after the newest price) up to yesterday, at most FILL_BACK days back."""
    from rules import common as cm
    cot = cm.shankar6_prices(cm.get_masters()["Cotton_Prices"])
    held = sorted({str(x)[:10] for x in cot["Date"]}) if len(cot) else []
    floor = (today - dt.timedelta(days=FILL_BACK)).isoformat()
    held = [d for d in held if floor <= d < today.isoformat()]
    start = None
    for a, b in zip(held, held[1:]):
        if (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days > GAP:
            start = dt.date.fromisoformat(a) + dt.timedelta(days=1)
    if start is None:
        start = dt.date.fromisoformat(held[-1]) + dt.timedelta(days=1) if held else dt.date.fromisoformat(floor)
    have = set(held)
    out, d = [], start
    while d < today:
        if d.weekday() != 6 and d.isoformat() not in have and d.isoformat() not in _asked_empty:
            out.append(d)
        d += dt.timedelta(days=1)
    return out


def gujcot_due(today):
    """The working days (Monday to Saturday) of the last FILL_BACK days, newest first, whose Shankar-6 price is not Gujcot's
    and that were not asked of Gujcot yet (a reading of it held, or no card that day in this run of the app)."""
    from rules import common as cm
    cot = cm.shankar6_prices(cm.get_masters()["Cotton_Prices"])
    src = {}
    for d, s in zip(cot["Date"], cot["Source"] if "Source" in cot.columns else [""] * len(cot)):
        src.setdefault(str(d)[:10], []).append(str(s or ""))
    with _st().tx() as c:
        asked = {str(r[0])[:10] for r in c.all("SELECT day FROM cotton_reading WHERE site = %s", (PRIMARY,))}
    out, d = [], today - dt.timedelta(days=1)
    while d >= today - dt.timedelta(days=FILL_BACK):
        k = d.isoformat()
        if d.weekday() != 6 and k not in asked and k not in _asked_gujcot and not (len(src.get(k, [])) == 1 and src[k][0].startswith("Gujcot")):
            out.append(d)
        d -= dt.timedelta(days=1)
    return out


_asked_gujcot = set()           # days Gujcot had no card for (no market), in this run of the app: not asked again


def fill(today=None, limit=FILL_DAYS):
    """Shankar-6 of the days gone by, `limit` days a wake, as one rate version (AUTO_SITES), else as readings waiting for a
    person's OK. With Gujcot switched on (GP, 19 Dec 2026): every day gujcot_due finds is asked of Gujcot, newest first, and its
    price takes the place of the day's other one; a day Gujcot has no card for and that has no price at all is asked of CAI
    (when CAI is on). With Gujcot off: the gap in Shankar-6 (gap_days) from CAI's rates by date, as before. Returns what it did."""
    import json
    import yarn_sources as ys
    today = today or clock.today_india()
    with _st().tx() as c:
        on = {s["id"] for s in _sites(c) if s["on"]}
        read = {str(r[0])[:10] for r in c.all("SELECT day FROM cotton_reading WHERE site = 'cai' AND status <> 'discarded'")}
    if PRIMARY not in on and "cai" not in on:
        return None
    from rules import common as cm
    held = {str(x)[:10] for x in cm.shankar6_prices(cm.get_masters()["Cotton_Prices"])["Date"]}
    if PRIMARY in on:
        days = gujcot_due(today)[:limit]
    else:
        days = [d for d in gap_days(today) if d.isoformat() not in read or "cai" in AUTO_SITES][:limit]
    if not days:
        return None

    def cai(d):
        if "cai" not in on:
            return None
        try:
            v = ys.cai_shankar6(json.loads(_hooks["post"](CAI_DAY, {"date": d.strftime("%d-%m-%Y")}).decode("utf8")))
        except (ValueError, OSError):
            v = None
        return v if v and LIMITS[0] <= v <= LIMITS[1] else None

    got, failed = [], 0
    for d in days:
        k = d.isoformat()
        if PRIMARY in on:
            if failed >= 2:                 # Gujcot is down or changed: the rest of this wake's days wait for a later wake
                break
            try:
                g = gujcot_day(d)
            except Exception:
                failed += 1
                continue                    # Gujcot did not answer: asked again at a later wake
            if g:
                got.append({"site": PRIMARY, "day": k, "variety": "Shankar-6", "price": g["price"], "unit": CANDY, "source": gujcot_source(k, g), "replace": True})
                continue
            _asked_gujcot.add(k)
            if k in held:
                continue
        v = cai(d)
        if v:
            got.append({"site": "cai", "day": k, "variety": "Shankar-6", "price": v, "unit": CANDY, "source": f"CAI spot rates, {k} (caionline.in)"})
        elif PRIMARY not in on:
            _asked_empty.add(k)
    if not got:
        return {"asked": len(days), "found": 0}
    sites = {r["site"] for r in got}
    auto = all(x in AUTO_SITES for x in sites)
    with _st().tx(write=KIND) as c:
        for r in got:
            c.run("INSERT INTO cotton_reading (site, day, variety, price, unit, source, status, read_at) VALUES (%s, %s, %s, %s, %s, %s, %s, %s) "
                  "ON CONFLICT (site, day, variety) DO NOTHING", (r["site"], r["day"], r["variety"], r["price"], r["unit"], r["source"],
                                                                "keeping" if auto else "waiting", store._now()))
    if auto:
        from rules import rates
        span = f"{min(r['day'] for r in got)} to {max(r['day'] for r in got)}"
        names = " and ".join(BY_ID[x]["name"].split()[0] for x in sorted(sites, key=lambda x: x != PRIMARY))
        try:
            rates.add_cottons([{"date": r["day"], "price": r["price"], "variety": r["variety"], "unit": r["unit"], "source": r["source"],
                                "replace": bool(r.get("replace"))} for r in got],
                              who=AUTO_WHO, reason=f"Cotton prices filled from {names}: Shankar-6, {span}")
        except Exception:           # the batch's readings taken out again: its days are asked again at a later wake
            with _st().tx(write=KIND) as c:
                for r in got:
                    c.run("DELETE FROM cotton_reading WHERE site = %s AND day = %s AND variety = %s AND status = 'keeping'", (r["site"], r["day"], r["variety"]))
            raise
        with _st().tx(write=KIND) as c:
            for r in got:
                c.run("UPDATE cotton_reading SET status = 'kept', decided_at = %s, decided_by = %s WHERE site = %s AND day = %s "
                      "AND variety = %s AND status IN ('keeping', 'waiting')", (store._now(), AUTO_WHO, r["site"], r["day"], r["variety"]))
    return {"asked": len(days), "found": len(got), "kept": auto}


# ------------------------------------------------------------------ the timer
def tick(t=None):
    """One wake of the timer (rules/notify.py's): from 4 PM India time, Monday to Saturday, each site switched on that has a
    reader and was not read today is read (claimed by its stamp); one that found nothing new or failed is read again every
    RETRY_EVERY minutes until 8 PM. One site's error never skips the others. Returns what it did (None: nothing due)."""
    at = dt.datetime.fromtimestamp(t, clock.IST) if t is not None else clock.now_india()
    try:                # the gap first, any hour (GP, 18 Dec 2026): a few days of it each wake until it is filled
        fill(at.date())
    except Exception as e:
        from foundation import errors
        errors.note(e, source="cotton gap fill")
    if at.weekday() == 6 or (at.hour, at.minute) < READ_FROM:
        return None
    today = at.date()
    stamp = at.astimezone(dt.timezone.utc).replace(tzinfo=None).isoformat(timespec="seconds")          # the time the read is claimed at (the timer's clock)
    utc = lambda x: x.astimezone(dt.timezone.utc).replace(tzinfo=None).isoformat(timespec="seconds")
    since = utc(dt.datetime.combine(today, dt.time(*READ_FROM), clock.IST))
    again = utc(at - dt.timedelta(minutes=RETRY_EVERY)) if (at.hour, at.minute) < READ_UNTIL else since     # a retry's claim
    done = []
    with _st().tx() as c:
        on = [s for s in _sites(c) if s["on"] and s["reader"]]
    for s in on:
        try:
            with _st().tx(write=KIND) as c:
                n = c.run("UPDATE cotton_site SET last_read = %s, last_status = %s WHERE site = %s AND (last_read IS NULL OR last_read < %s "
                          "OR (last_read < %s AND (last_status LIKE 'Failed%%' OR last_status LIKE 'Nothing new%%')))",
                          (stamp, "Reading", s["id"], since, again)).rowcount
            if n:
                done.append(read(s["id"], who=AUTO_WHO, today=today, stamp=stamp))
        except Exception as e:         # one site's error: noted on it, the other sites still read
            status = f"Failed: {str(e)[:160] or type(e).__name__}"
            try:
                with _st().tx(write=KIND) as c:
                    _mark(c, s["id"], status, stamp)
            except Exception:
                pass
            done.append({"site": s["id"], "status": status, "ok": False})
    return done or None
