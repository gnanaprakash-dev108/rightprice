"""The app's one clock (10 Dec 2026): what "today" is, the time to keep, and how a time is written for a person.

The server runs in UTC (Azure), the buyers in India. So:
- "today" is always India's day (today_india): between midnight and 05:30 India time UTC's day is still yesterday, and a
  price, a tracker step or a rate dated today was refused as "still to come";
- the time kept in the database stays UTC, as before (stamp: naive ISO text, to the second); nothing stored is rewritten;
- every time shown to a person is India time, in the one style the Uploads page set (GP accepted it, picture 07):
  when() "09 Dec 26 9:05 PM", day() "09 Dec 26". A stored time without a zone is UTC.

The checks run on a made-up clock: use(clock) takes a function giving seconds since 1970, None puts the real one back. It
holds for the calling thread only, so the app's background threads (the brain, uploads, heartbeats) keep the real clock
meanwhile (rules/notify.py keeps its own hook for its morning run, on the same IST)."""
import datetime as dt
import threading
import time

UTC = dt.timezone.utc
IST = dt.timezone(dt.timedelta(hours=5, minutes=30), "IST")
_local = threading.local()          # the made-up clock of this thread (the checks), else None


def use(clock=None):
    """Replace the clock (a function giving seconds since 1970) for the calling thread only; None puts the real one back.
    The checks only."""
    _local.clock = clock


def now_utc():
    """The time now, an aware UTC datetime."""
    return dt.datetime.fromtimestamp((getattr(_local, "clock", None) or time.time)(), UTC)


def utc_naive():
    """The time now as a naive UTC datetime, to compare with or count back from a kept time."""
    return now_utc().replace(tzinfo=None)


def stamp():
    """The time now as the database keeps it: UTC, no zone, to the second ('2026-12-10T05:28:59')."""
    return utc_naive().isoformat(timespec="seconds")


def now_india():
    return now_utc().astimezone(IST)


def today_india():
    """Today, as a day in India: the day every "today" and "not after today" in the app means."""
    return now_india().date()


def today_iso():
    return today_india().isoformat()


def instant(v):
    """A kept time as an aware datetime: without a zone it is UTC (the app keeps UTC); with one, as it says. None when blank,
    a day alone (a date is not a time) or not a time."""
    if v is None or v == "":
        return None
    if isinstance(v, dt.datetime):
        t = v
    elif isinstance(v, dt.date):
        return None
    else:
        s = str(v).strip()
        if len(s) <= 10:
            return None
        try:
            t = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
        except ValueError:
            return None
    return t if t.tzinfo else t.replace(tzinfo=UTC)


def india(v):
    """A kept time in India time (aware), or None."""
    t = instant(v)
    return t.astimezone(IST) if t else None


def day_iso(v):
    """The ISO day of a kept time in India ('2026-12-09T19:00:00' -> '2026-12-10'); a day alone as it is; '' when blank."""
    t = india(v)
    if t:
        return t.date().isoformat()
    return str(v)[:10] if v not in (None, "") else ""


def day(v):
    """'09 Dec 26': a day as it is, a time as its day in India; text that is neither, as it is."""
    if v is None or v == "":
        return ""
    t = india(v)
    if t:
        return f"{t:%d %b %y}"
    try:
        d = v if isinstance(v, dt.date) else dt.date.fromisoformat(str(v).strip()[:10])
        return f"{d:%d %b %y}"
    except ValueError:
        return str(v)


def when(v):
    """'09 Dec 26 9:05 PM' in India time, as the Uploads page writes it; a day alone as day(); text that is neither, as it is."""
    t = india(v)
    if t is None:
        return day(v)
    return t.strftime("%d %b %y ") + t.strftime("%I:%M %p").lstrip("0")
