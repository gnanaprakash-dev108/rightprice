"""The data layer: where RightPrice keeps what people add and change.

A PostgreSQL database, named by the setting DATABASE_URL (postgresql://...; Azure Database for PostgreSQL on the live
site). It is the only store (GP, 1 Dec 2026: the files store and the SQLite store are gone). Without the setting, or with
one that is not PostgreSQL, the app still starts but keeps nothing: every page says "RightPrice needs a PostgreSQL
database: set DATABASE_URL (see README)", and /mcp/health says so as store_unavailable.

The data files the app kept before the database, and what each became:
  what               the file                       the tables (db/001_files_moved_in.sql)
  rate master        Rate_Master.xlsx               rate_version: every saved version, the whole workbook
  fabric list        costing_log.csv                quote (each row's saved costing with its rate version)
  tracker            negotiations.json              negotiation, negotiation_step
  alerts seen        alerts_seen.json               alert_seen
  mill cost sheets   cost_sheets.json               cost_sheet_row
  status and remarks item_status.json               item_status, item_status_change (db/009_item_status.sql)
  app settings       app_settings.json              app_setting, app_setting_change (db/010_app_settings.sql)

With the database empty (a fresh install), the app copies the data files in the data folder (RIGHTPRICE_DATA, or the
project's data/) in at its first start (one transaction), checks that every file reads back from the database exactly as
it reads from the file, and that every fabric on the list costs the same to the paisa; anything different and nothing is
kept. With no files, it begins from the rate master that came with the code (data/Rate_Master.xlsx). The files are only
read, never changed, and never used again after that: a note, moved_to_database.json, is left beside them, and an empty
database named for files already copied in is refused (DATABASE_URL naming the wrong database). A database that already
holds the data (the live site) copies nothing. `python store.py export <new folder>` writes what the database holds in
the files' own form (a backup, readable without RightPrice).

Nothing here decides anything about fabrics or prices: that is rules/. The costing is engine.py and masters.py.

    python store.py status            the database this setting names, and what it holds
    python store.py export <folder>   the database's contents as files, in a new empty folder
"""
import contextlib
import datetime as dt
import glob
import hashlib
import io
import json
import os
import re
import sys
import threading
import time

import pandas as pd

from foundation import clock

HERE = os.path.dirname(os.path.abspath(__file__))
SHIPPED_MASTER = os.path.join(HERE, "data", "Rate_Master.xlsx")
DB_DIR = os.path.join(HERE, "db")
# the fabric list's columns when there is no list yet (what the first screens saved)
LOG_COLS = ["Saved on", "Fabric code", "Description", "Supplier", "Should-cost Rs/m", "Should-cost Rs/kg",
            "Quoted Rs/m", "Gap Rs/m", "Gap %"]
# the list file's columns and the quote table's: everything else a file had goes into `extra`
QUOTE_COLUMNS = {"Saved on": "saved_on", "Fabric code": "fabric_code", "Description": "description", "Supplier": "supplier",
                 "Should-cost Rs/m": "should_cost_per_m", "Should-cost Rs/kg": "should_cost_per_kg", "Quoted Rs/m": "quoted_per_m",
                 "Gap Rs/m": "gap_per_m", "Gap %": "gap_pct", "Id": "legacy_id", "Inputs": "choices", "Result": "costing",
                 "Mill": "sheet_row", "Problems": "problems", "Notes": "notes", "Upload": "upload"}
KINDS = ("rates", "list", "negotiations", "seen", "sheets")
KINDS += ("users",)         # stage 3: the people let in and what each role may do (db/003_users_and_roles.sql, data_users.py)
KINDS += ("dated",)         # stage 5: dated yarn rates (db/005_dated_rates.sql); kept in a database only, never in a file
KINDS += ("purchases",)     # stage 2: the purchase history and Fab groups (db/002_purchases_and_fab_groups.sql), on a database only
KINDS += ("library",)       # the Fab library: the PLM fabric code list (db/006_fab_library.sql), on a database only
KINDS += ("fx",)            # exchange rates by month (db/007_every_po_line.sql), on a database only
KINDS += ("yarndata", "forecast")   # stage 6: the yarn price data and settings, the forecast's trainings (db/008_yarn_forecast.sql)
KINDS += ("items",)         # each fabric's Status and Remarks in Right cost, with who and when (db/009_item_status.sql)
KINDS += ("settings",)      # the app's own settings that are not rates, with who and when (db/010_app_settings.sql)
KINDS += ("costings",)      # the brain (part F1): every purchase costed, kept (db/011_po_costing.sql, rules/brain.py)
KINDS += ("freight",)       # freight rates by lane and the suppliers' factory locations (db/013_freight_rates.sql, rules/freight.py)
KINDS += ("desk",)          # part F2: the Negotiation desk and Plan purchases (db/020_calculator.sql, rules/desk.py)
# writes that move no version of their own (no page needs redoing for them) but wait for the writers of a kind: stage 2's
# progress of a purchase file being read takes the purchase history's lock, never the one of adding tables and copying in;
# a running job's sign of life (alive_at, one row) takes no lock of a kind at all: it must land while the job itself
# holds that kind's lock in a long write (else another process takes the job for stopped, and the beat waited on it)
LOCKS_WITH = {"purchase_status": "purchases", "library_status": "library", "purchase_alive": None, "library_alive": None,
              "yarn_progress": "yarndata", "forecast_progress": "forecast",
              # the brain's job writes its costings under the kind's lock without moving its version (the pages work their figures
              # out again once, when a run ends); its progress takes no lock at all
              "costing_work": "costings", "costing_status": None,
              # part F2: an Items group made for an uploaded construction no purchase has (rules/calculator.py) takes the purchase
              # history's lock (so its number is never handed out twice) without moving its version (no costing rests on it)
              "calc_groups": "purchases",
              # Claude's sign-in (BE-Connect, db/080): its own rows only, each change one statement on its rows (no page rests
              # on them, so no version moves and no other writer waits)
              "claude": None,
              # the 7 AM yarn prices (BE-Notifications, db/110): a person's own devices and choices, each morning's claims (no page
              # rests on them, so no version moves and no other writer waits)
              "notify": None,
              # messages between people (BE-Messages, db/220): each change one statement on its own rows (no page's figures rest
              # on them, so no version moves and no other writer waits)
              "messages": None,
              # the Uploads page's log (DB-Uploads, db/100): each change one statement on its own rows (a batch, its lines); no
              # page's figures rest on it, so no version moves and no other writer waits
              "uploads": None, "uploads_alive": None,
              # the exchange rates fetched every working day (rules/fx_daily.py): the daily rates, the fetch log and its switches wait
              # for the rate writers of "fx" but move no version (no page's figures rest on them: the months' rates do, written as "fx")
              "fx_daily": "fx"}
MOVED_NOTE = "moved_to_database.json"      # left beside the files once they are copied into a database (they stay as they were)
NEEDS_POSTGRES = "RightPrice needs a PostgreSQL database: set DATABASE_URL (see README)"
FILES = {"rates": "Rate_Master.xlsx", "list": "costing_log.csv", "negotiations": "negotiations.json",
         "seen": "alerts_seen.json", "sheets": "cost_sheets.json", "items": "item_status.json",
         "settings": "app_settings.json"}


class StoreUnavailable(Exception):
    """The store cannot be used: the database cannot be reached, or the copying in did not succeed. The web layer
    answers 503 with this text."""


class Refusal(StoreUnavailable):
    """The app will not use the database as things stand (no DATABASE_URL, one that is not PostgreSQL or cannot be read,
    the copying in did not check out, an empty database where one was expected). The words say why and what to do."""


class Busy(StoreUnavailable):
    """Waited too long for another request or another writer; nothing is wrong with the database."""


class Conflict(Exception):
    """Someone else changed it since the page read it (the tracker's 'seen' count)."""


def data_dir():
    return os.environ.get("RIGHTPRICE_DATA") or os.path.join(HERE, "data")


def _now():
    """The time now as kept: UTC, no zone (foundation/clock.py)."""
    return clock.stamp()


def _mtime(path):
    try:
        return os.path.getmtime(path)
    except OSError:
        return None


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _write_atomic(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, path)


def _list_texts(rows):
    """Each cell of these rows as the list file writes it (pandas' own rendering), None for an empty cell. Kept as
    this text, a row reads back exactly as it would from the file."""
    if not rows:
        return [], []
    df = pd.DataFrame(rows)
    back = pd.read_csv(io.StringIO(df.to_csv(index=False)), dtype=str, keep_default_na=False)
    cols = [str(c) for c in df.columns]
    return cols, [{c: (v if v != "" else None) for c, v in zip(cols, r)} for r in back.itertuples(index=False, name=None)]


def _list_frame(header, texts):
    """The fabric list as the screens read it: the cells' text, read the way the list file is read."""
    if header is None:
        return pd.DataFrame(columns=LOG_COLS)
    df = pd.DataFrame([[t.get(c) for c in header] for t in texts], columns=header, dtype=object)
    return pd.read_csv(io.StringIO(df.to_csv(index=False)), dtype={"Id": str})


# ===================================================================== the data files: read once, written by export
class DataFiles:
    """The data files in a folder (FILES), in the form the app kept them in before the database. Never a live store: they
    are read once, to copy them into an empty database at its first start (a fresh install begins from them, or from the
    rate master that came with the code), and written by `python store.py export <folder>` as a backup."""

    def __init__(self, folder=None):
        self.folder = folder or data_dir()
        self.paths = {k: os.path.join(self.folder, f) for k, f in FILES.items()}

    def _json(self, what, empty):
        try:
            with open(self.paths[what], encoding="utf8") as f:
                return json.load(f)
        except (OSError, ValueError):
            return empty

    def read_list(self):
        if os.path.exists(self.paths["list"]):
            return pd.read_csv(self.paths["list"], dtype={"Id": str})
        return pd.DataFrame(columns=LOG_COLS)

    def read_negotiations(self):
        return self._json("negotiations", {})

    def read_seen(self):
        return set(self._json("seen", []))

    def read_sheets(self):
        return self._json("sheets", [])

    def _items_file(self):
        d = self._json("items", {})
        return {"items": dict(d.get("items") or {}), "log": list(d.get("log") or [])} if isinstance(d, dict) else {"items": {}, "log": []}

    def read_items(self):
        """{key: {"status", "remarks", "at", "by"}}: each fabric's status and remarks."""
        return self._items_file()["items"]

    def read_item_log(self, key=None, limit=200):
        """Every change (newest first), of one fabric or all: {"key", "status", "remarks", "at", "by", "how"}."""
        log = [e for e in self._items_file()["log"] if key is None or e["key"] == key]
        return log[::-1][:limit]

    def _settings_file(self):
        d = self._json("settings", {})
        return {"settings": dict(d.get("settings") or {}), "log": list(d.get("log") or [])} if isinstance(d, dict) else {"settings": {}, "log": []}

    def read_settings(self):
        """{name: {"value", "at", "by"}}: each setting someone has set."""
        return self._settings_file()["settings"]

    def read_setting_log(self, limit=200):
        """Every change, newest first: {"name", "old", "new", "at", "by"}."""
        return self._settings_file()["log"][::-1][:limit]

    # ------------------------------------------------ written only by export(), into a new empty folder
    def write(self, what, data):
        """One file: bytes as they are, a frame as the list's CSV, anything else as JSON."""
        os.makedirs(self.folder, exist_ok=True)
        if isinstance(data, pd.DataFrame):
            data.to_csv(self.paths[what], index=False)
        else:
            _write_atomic(self.paths[what], data if isinstance(data, bytes) else json.dumps(data, default=str).encode("utf8"))


# ===================================================================== the database: PostgreSQL
class _Cursor:
    """A transaction's cursor: run, many, all, one."""
    kind = "postgres"

    def __init__(self, cur):
        self.cur = cur

    def run(self, sql, params=()):
        self.cur.execute(sql, tuple(params))
        return self

    def many(self, sql, rows):
        """One statement for many rows (stage 6: a source's figures kept in one go, not one round trip each)."""
        rows = [tuple(r) for r in rows]
        if rows:
            self.cur.executemany(sql, rows)
        return self

    def all(self, sql, params=()):
        return self.run(sql, params).cur.fetchall()

    def one(self, sql, params=()):
        return self.run(sql, params).cur.fetchone()

    @property
    def rowcount(self):
        return self.cur.rowcount


def _in(n):
    return "(" + ", ".join(["%s"] * n) + ")"


POOL_ENV, POOL_DEFAULT, POOL_MAX = "RIGHTPRICE_DB_POOL", 4, 20


def pool_size():
    """How many connections the pages share: the app setting RIGHTPRICE_DB_POOL (1 to 20), else 4. Four because the
    live site is one process on App Service B1 (one core) beside a Burstable B1ms database (50 connections, about 35 of
    them for the app): at most the pages' 4 and a dozen background workers' own (16), twice over while a deploy starts
    the new process beside the old one (32), stay inside it; and idle connections are closed (IDLE_CLOSE, IDLE_CLOSE_OWN),
    so the usual count is far lower. More would not run faster on one core."""
    raw = os.environ.get(POOL_ENV, "").strip()
    try:
        n = int(raw) if raw else POOL_DEFAULT
    except ValueError:
        n = POOL_DEFAULT
    return max(1, min(POOL_MAX, n))


_after_write = {}       # kind -> [fn]: run in this process after a transaction that changed that kind is committed


def after_write(kind, fn):
    """fn() runs after every committed transaction of this process that writes `kind` (tx(write=kind)): a cache kept
    elsewhere is forgotten at once (rules/access.py: the people let in)."""
    _after_write.setdefault(kind, []).append(fn)


class SqlStore:
    """PostgreSQL. The pages share a small pool of connections (pool_size(); a background worker's store, within
    own_connection, has one of its own): each transaction takes one for its length and gives it back, so a slow page no
    longer holds up the others (until 10 Dec 2026 one connection served every page, and pages waited up to WAIT behind
    a slow one, then failed "busy"). A connection is checked before every transaction that writes, and before a read
    after a quiet spell (PING), so one the database or the network dropped while idle is replaced before a save, not
    after; a read that still finds its connection gone is tried once more on a fresh one. Writers of a kind wait for
    each other through the database's advisory locks (as across processes), whichever connection they hold. If the
    database cannot be reached when the app starts, it is tried again every RETRY seconds, so an outage passes by itself."""
    LOCK_KEY = 727274190        # PostgreSQL advisory locks: this one for adding tables and copying in, +1 ... +5 for each kind
    RETRY, RETRY_REFUSED = 15, 300      # seconds between tries to start: while unreachable; after a refusal
    WAIT = 20                   # seconds a request waits for a free connection or another writer before it is told to try again
    WAIT_OWN = 600              # the same for a background worker on a connection of its own (own_connection): no page waits on it
    SLICE = 0.25                # seconds a writer waits in the database for its kind's lock before it gives the connection back a moment
    PING = 5                    # seconds a connection may sit idle before a read checks it first (a write: past PING_FRESH)
    PING_FRESH = 1.0            # ... except one given back from a transaction less than this long ago (a writer's SLICE retries)
    PING_LIMIT = 3.0            # seconds the check waits for an answer before the connection is taken for dead
    IDLE_CLOSE, KEEP_OPEN = 60, 1       # the pages' pool: a connection idle this long is closed, keeping at least this many open
    IDLE_CLOSE_OWN = 300        # a background worker's own connection: closed after this long idle (made again at its next use)

    def __init__(self, url, folder=None, start=True, size=None):
        self.url, self.folder = url, folder or data_dir()
        self.size = size or pool_size()
        # _lock guards the pool (and a start): _idle, the connections free (the last given back first, with when); _out,
        # how many are taken (or being opened); _gen moves on when the pool is let go (_drop), so a connection taken before
        # is closed when it comes back; _mine, this thread's transaction on this store (a tx() within it joins it)
        self._lock, self.imported, self._secret = threading.Condition(threading.RLock()), None, ""
        self._idle, self._out, self._gen, self._mine = [], 0, 0, threading.local()
        self.idle_close, self.keep_open = self.IDLE_CLOSE, self.KEEP_OPEN
        self.error, self.refused, self._tried, self._starter, self._unreadable = None, False, time.monotonic(), None, False
        self.kind, self._pg = "postgres", {}
        self.started, self._wait = not start, None
        try:
            self._parse(url)
        except Refusal as e:
            self.started, self.error, self.refused, self._unreadable = False, str(e), True, True
            print(f"RightPrice: the database is not in use: {self.error}", file=sys.stderr)
            return
        if start:
            self._start()

    def _parse(self, url):
        """Read the setting: postgresql://USER:PASSWORD@HOST:5432/DATABASE?sslmode=require, the password typed as it is
        (any characters, not percent-encoded). Everything after the password is read by PostgreSQL's own library."""
        if not url:
            raise Refusal(NEEDS_POSTGRES)
        if not url.startswith(("postgresql://", "postgres://")):
            raise Refusal("DATABASE_URL does not name a PostgreSQL database (postgresql://...). RightPrice keeps its data in "
                          "PostgreSQL only: files and SQLite are no longer used. " + NEEDS_POSTGRES)
        from urllib.parse import quote
        from psycopg.conninfo import conninfo_to_dict
        scheme, rest = url.split("://", 1)
        host = r"(\[[0-9A-Fa-f:.]+\]|[A-Za-z0-9._\-]+)(:\d+)?"
        cut = next((i for i, ch in enumerate(rest) if ch == "@" and re.fullmatch(rf"{host}(,{host})*", re.split(r"[/?]", rest[i + 1:], 1)[0])), None)
        userinfo, hostpart = (rest[:cut], rest[cut + 1:]) if cut is not None else ("", rest)
        user, colon, pw = userinfo.partition(":")
        self._secret = pw
        login = (quote(user, safe="") + (":" + quote(pw, safe="") if colon else "") + "@") if userinfo else ""
        try:
            self._pg = conninfo_to_dict(f"{scheme}://{login}{hostpart}")
        except Exception:
            raise Refusal("DATABASE_URL could not be read. It should be postgresql://rpadmin:PASSWORD@rightprice-db."
                          "postgres.database.azure.com:5432/postgres?sslmode=require, with the password typed as it is") from None

    def _start(self):
        """Add any new tables, and copy the data files in on the first start (a fresh install)."""
        self._tried, self._starter = time.monotonic(), threading.get_ident()
        error, refused = None, False
        try:
            self.migrate()
            self.imported = self.copy_files_in()
        except Refusal as e:
            error, refused = str(e), True
        except StoreUnavailable as e:
            error = str(e)
        except Exception as e:
            error = f"{type(e).__name__}: {e}"
        finally:
            self._starter = None
        self.error, self.refused, self.started = (self.scrub(error) if error else None), refused, error is None
        if error:
            print(f"RightPrice: the database is not in use yet: {self.error}", file=sys.stderr)

    # ------------------------------------------------ connection and transactions
    def where(self):
        """Where the database is (host and database), never the user or the password."""
        return f"{self._pg.get('host', 'localhost')}:{self._pg.get('port', 5432)}/{self._pg.get('dbname', '')}" if self._pg else "PostgreSQL"

    def scrub(self, text):
        """An error's words with the password, and the whole setting, taken out."""
        text = str(text).replace(self.url, "<DATABASE_URL>")
        from urllib.parse import quote
        for s in sorted({self._secret, quote(self._secret, safe=""), self._pg.get("password", "")} - {""}, key=len, reverse=True):
            text = text.replace(s, "***")
        return text

    def _open(self):
        """A new connection; StoreUnavailable when the database cannot be reached."""
        try:
            import psycopg
            # keepalives and a user timeout: a connection a network device has dropped without a word is noticed
            # in about a minute, not the quarter of an hour the operating system would wait
            params = dict(connect_timeout=15, keepalives=1, keepalives_idle=30, keepalives_interval=10, keepalives_count=3,
                          tcp_user_timeout=30000, application_name="rightprice")
            params.update(self._pg)
            # timeouts first; any options in the setting come after them (and win only where they name the same one)
            # (no wait for a lock longer than a page waits for the store: tx() sets it lower still, to what is left)
            params["options"] = (f"-c statement_timeout=120000 -c lock_timeout={self.WAIT * 1000} " + self._pg.get("options", "")).strip()
            return psycopg.connect(**params)
        except Exception as e:
            first = str(e).splitlines()[0] if str(e) else ""
            raise StoreUnavailable(self.scrub(f"The database at {self.where()} could not be reached ({type(e).__name__}: {first}). "
                                              f"The app tries again by itself; nothing is lost.")) from None

    @staticmethod
    def _close(conn):
        try:
            conn.close()
        except Exception:
            pass

    @staticmethod
    def _idle_ok(conn):
        """Whether a connection is open and between transactions, as far as this side knows (no round trip)."""
        from psycopg.pq import TransactionStatus
        try:
            return not conn.closed and conn.info.transaction_status == TransactionStatus.IDLE
        except Exception:
            return False

    def _alive(self, conn):
        """Whether the database still answers on this connection: one SELECT 1 outside any transaction, waited for at most
        PING_LIMIT seconds (sent and read without blocking, so a network that swallows it does not hold the page)."""
        if not self._idle_ok(conn):
            return False
        import select
        from psycopg import pq
        pg, end = conn.pgconn, time.monotonic() + self.PING_LIMIT

        def ready(read):
            left = end - time.monotonic()
            if left <= 0:
                return False
            r, w, _ = select.select([pg.socket] if read else [], [] if read else [pg.socket], [], left)
            return bool(r if read else w)
        try:
            pg.send_query(b"SELECT 1")
            while pg.flush():
                if not ready(False):
                    return False
            good = True
            while True:
                pg.consume_input()
                if pg.is_busy():
                    if not ready(True):
                        return False
                    continue
                res = pg.get_result()
                if res is None:
                    break
                good = good and res.status == pq.ExecStatus.TUPLES_OK
            return good and self._idle_ok(conn)
        except Exception:
            return False

    def _take(self, end, write):
        """A connection for one transaction, waiting until `end` at most for one to be free: (connection, generation).
        One that sat idle (past PING_FRESH before a write; past PING before a read) is checked first and, gone, replaced."""
        if not self._lock.acquire(timeout=max(0.0, end - time.monotonic())):
            raise Busy("The database is busy with other requests; try again in a moment")
        try:
            while not self._idle and self._out >= self.size:
                left = end - time.monotonic()
                if left <= 0:
                    raise Busy("The database is busy with other requests; try again in a moment")
                self._lock.wait(timeout=left)
            self._out += 1
            conn, since = self._idle.pop() if self._idle else (None, 0.0)
            gen = self._gen
            old = self._old_idle()
        finally:
            self._lock.release()
        for c_ in old:
            self._close(c_)
        try:
            quiet = time.monotonic() - since
            if conn is not None and quiet >= self.PING_FRESH and (write or quiet >= self.PING) and not self._alive(conn):
                self._close(conn)           # died while idle: replaced now, before the transaction
                conn = None
            if conn is None:
                conn = self._open()
        except BaseException:
            self._give(conn, gen)
            raise
        return conn, gen

    def _give(self, conn, gen):
        """A connection back to the pool; closed instead when it is not between transactions, or the pool was let go."""
        with self._lock:
            self._out -= 1
            if conn is not None and gen == self._gen and self._idle_ok(conn):
                self._idle.append((conn, time.monotonic()))
                conn = None
            self._lock.notify()
        if conn is not None:
            self._close(conn)

    def _old_idle(self):
        """(under _lock) The idle connections past idle_close, taken off the pool to be closed, keeping keep_open open."""
        cutoff, old = time.monotonic() - self.idle_close, []
        while self._idle and self._idle[0][1] < cutoff and len(self._idle) + self._out > self.keep_open:
            old.append(self._idle.pop(0)[0])
        return old

    def reap(self):
        """Close the connections idle past idle_close (the reaper thread, every REAP seconds). How many."""
        with self._lock:
            old = self._old_idle()
        for c_ in old:
            self._close(c_)
        return len(old)

    def _drop(self):
        """Let every connection go: the idle ones closed now, the ones in use when they come back."""
        with self._lock:
            idle, self._idle = self._idle, []
            self._gen += 1
            self._lock.notify_all()
        for conn, _ in idle:
            self._close(conn)

    def pool(self):
        """How the pool stands: its size, the connections open, how many are in use now."""
        with self._lock:
            return {"size": self.size, "open": len(self._idle) + self._out, "in_use": self._out}

    def _broken(self, e):
        import psycopg
        from psycopg import errors
        if isinstance(e, (errors.LockNotAvailable, errors.QueryCanceled, errors.DeadlockDetected, errors.SerializationFailure)):
            return False            # waited too long for another writer, or made to give way in a deadlock: the connection is fine
        return isinstance(e, (psycopg.OperationalError, psycopg.InterfaceError))

    def _ready(self):
        """Not started yet (unreachable, or refused): try to start again once its wait is over; else say why not."""
        if self.started or self._starter == threading.get_ident():
            return
        due = lambda: not self._unreadable and time.monotonic() - self._tried >= (self.RETRY_REFUSED if self.refused else self.RETRY)
        if due() and self._lock.acquire(timeout=self.WAIT):
            try:
                if not self.started and due():          # another request may have tried while this one waited
                    self._start()
            finally:
                self._lock.release()
        if not self.started:
            raise (Refusal if self.refused else StoreUnavailable)(
                self.error or "The database is being made ready (tables added, or the files copied in): try again in a moment")

    @property
    def wait(self):
        """Seconds a transaction waits in all: WAIT (as the class or this store says it now), or what own_connection set."""
        return self.WAIT if self._wait is None else self._wait

    @wait.setter
    def wait(self, v):
        self._wait = v

    def _waited(self, e):
        """Whether this error is a wait for another writer that ran out, or a transaction the database rolled back to end a
        deadlock or a clash (DeadlockDetected, SerializationFailure): the connection is fine; Busy. Not any other
        TransactionRollback (40003: a commit whose outcome is unknown must not be retried as "busy")."""
        from psycopg import errors
        return isinstance(e, (errors.LockNotAvailable, errors.QueryCanceled, errors.DeadlockDetected, errors.SerializationFailure))

    def _begin(self, conn, write, end):
        """Begin a transaction; for a writer, with its kind's lock. Waits in the database at most SLICE (and never past
        `end`) for that lock: None when it is still held by another writer, so tx() lets the connection go meanwhile (a
        page waiting on a background job's lock otherwise held this process's connection, and every page waited behind it).
        Every later wait for a lock in this transaction ends by `end` too."""
        left = lambda: max(1, int((end - time.monotonic()) * 1000))
        cur = conn.cursor()
        if not write:
            # and no wait for a table's lock longer than is left of the wait (another writer's lock: Busy, not 20 s)
            cur.execute(f"SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY; SET LOCAL lock_timeout = {min(left(), self.WAIT * 1000)}")
            return cur
        lock = LOCKS_WITH.get(write, write)
        if lock is not None:
            from psycopg import errors
            cur.execute("SELECT set_config('lock_timeout', %s, true)", (f"{min(left(), int(self.SLICE * 1000))}ms",))
            try:
                cur.execute("SELECT pg_advisory_xact_lock(%s)", (self.LOCK_KEY + 1 + KINDS.index(lock) if lock in KINDS else self.LOCK_KEY,))
            except errors.LockNotAvailable:
                conn.rollback()
                return None
        cur.execute("SELECT set_config('lock_timeout', %s, true)", (f"{min(left(), self.WAIT * 1000)}ms",))
        return cur

    def _failed(self, conn, e):
        """After an error in a transaction: rolled back, and what to raise instead (None: the error as it is). A connection
        found broken is let go with every idle one (a database restarted, or a network dropped, took them all)."""
        try:
            conn.rollback()
        except Exception:
            self._drop()
        if self._waited(e):
            return Busy("The database is busy with another change; try again in a moment")
        if self._broken(e):
            self._drop()
            return StoreUnavailable(self.scrub(f"The database at {self.where()} stopped answering ({type(e).__name__}: "
                                               f"{str(e).splitlines()[0] if str(e) else ''}); try again"))
        return None

    @contextlib.contextmanager
    def tx(self, write=None):
        """A transaction, on a connection of the pool taken for its length. write names the kind being changed: writers of
        a kind wait for each other, across connections and processes (the kind's advisory lock). A read sees one moment of
        the database throughout. Waits at most self.wait in all (WAIT for a page: Busy after), for a free connection and
        for any lock in the database, and never holds a connection while it waits for another writer's lock longer than
        SLICE. A tx() within a transaction of the same thread on this store is part of that transaction."""
        self._ready()
        mine = getattr(self._mine, "now", None)
        if mine is not None:
            yield from self._joined(mine, write)
            return
        end = time.monotonic() + self.wait
        while True:
            conn, gen = self._take(end, write)
            try:
                cur = self._begin(conn, write, end)
            except BaseException as e:
                instead = self._failed(conn, e)
                self._give(conn, gen)
                if instead is not None:
                    raise instead from e
                raise
            if cur is not None:
                break
            self._give(conn, gen)        # another writer holds this kind: the connection back to the pool meanwhile
            if time.monotonic() >= end:
                raise Busy("The database is busy with another change; try again in a moment")
            time.sleep(0.005)
        mine = self._mine.now = {"conn": conn, "thread": threading.get_ident(), "store": self, "write": write,
                                 "lock": self._lock_of(write), "wrote": {write} if write else set()}
        try:
            yield _Cursor(cur)
            if write and write in KINDS:
                cur.execute("UPDATE store_state SET version = version + 1 WHERE kind = %s", (write,))
            conn.commit()
        except BaseException as e:
            instead = self._failed(conn, e)
            if instead is not None:
                raise instead from e
            raise
        finally:
            self._mine.now = None
            self._give(conn, gen)
        for kind in mine["wrote"]:
            for fn in _after_write.get(kind, ()):
                try:
                    fn()
                except Exception:
                    pass

    def _lock_of(self, write):
        """The advisory lock a writer of `write` takes (None: no lock of a kind; "" for a read)."""
        if not write:
            return ""
        lock = LOCKS_WITH.get(write, write)
        return None if lock is None else (self.LOCK_KEY + 1 + KINDS.index(lock) if lock in KINDS else self.LOCK_KEY)

    def _joined(self, mine, write):
        """A tx() within this thread's transaction on this store: a cursor on the same connection, committed with the
        transaction it is part of (one connection served every transaction until 10 Dec 2026, and such a tx() committed
        the outer one early). A read joins anything. A write joins only a write that holds its kind's lock already, or a
        write when it takes no lock of a kind; a write needing another kind's lock is refused (waiting for it while
        holding one could deadlock with a writer doing the reverse, and SLICE cannot give the connection back in the middle
        of a transaction). No such nesting happens today: this is the guard."""
        if mine.get("thread") != threading.get_ident() or mine.get("store") is not self or mine["conn"].closed:
            raise RuntimeError("store.tx(): a transaction marker that is not this thread's on this store")
        if write:
            lock = self._lock_of(write)
            if not mine["write"] or (lock is not None and lock != mine["lock"]):
                raise RuntimeError(f"store.tx(write={write!r}) within tx(write={mine['write']!r}) of the same thread: a write of "
                                   "another kind is made in a transaction of its own, after this one")
        cur = mine["conn"].cursor()
        yield _Cursor(cur)
        if write:
            mine["wrote"].add(write)
            if write in KINDS:
                cur.execute("UPDATE store_state SET version = version + 1 WHERE kind = %s", (write,))

    def _read(self, fn):
        """A read, tried once more on a fresh connection if the first one had gone stale."""
        try:
            with self.tx() as c:
                return fn(c)
        except (Refusal, Busy):
            raise                       # a refusal stands, and a wait is not made twice
        except StoreUnavailable:
            if not self.started:
                raise
            with self.tx() as c:
                return fn(c)

    # ------------------------------------------------ the tables
    def _sql_file(self, path):
        # (the files in db/ name these types by a word of their own, from when they were written for SQLite too)
        words = {"@ID@": "bigint GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY", "@BLOB@": "bytea", "@REAL@": "double precision"}
        text = open(path, encoding="utf8").read()
        for k, v in words.items():
            text = text.replace(k, v)
        text = "\n".join(line.split("--", 1)[0] for line in text.splitlines())   # no comments: no ';' inside one
        return [s.strip() for s in text.split(";") if s.strip()]

    def migrate(self):
        """Apply the numbered files in db/ not yet applied, each once, in order, each in its own transaction."""
        files = sorted(glob.glob(os.path.join(DB_DIR, "[0-9][0-9][0-9]_*.sql")))
        with self.tx(write="migrate") as c:
            c.run("CREATE TABLE IF NOT EXISTS schema_migration (name TEXT PRIMARY KEY, applied_at TEXT NOT NULL)")
        for path in files:
            name = os.path.basename(path)
            with self.tx(write="migrate") as c:
                if c.one("SELECT name FROM schema_migration WHERE name = %s", (name,)):
                    continue
                for stmt in self._sql_file(path):
                    c.run(stmt)
                c.run("INSERT INTO schema_migration (name, applied_at) VALUES (%s, %s)", (name, _now()))

    def version(self, what):
        kept = getattr(_local, "versions", None)
        if kept is None:
            return self._read(lambda c: c.one("SELECT version FROM store_state WHERE kind = %s", (what,))[0])
        if what not in kept:            # within same_versions(): every kind's version read once, in one statement
            kept.update(self._read(lambda c: dict(c.all("SELECT kind, version FROM store_state"))))
        return kept.get(what)

    def describe(self):
        def get(c):
            counts = {"rate versions": c.one("SELECT count(*) FROM rate_version")[0],
                      "fabric list rows": c.one("SELECT count(*) FROM quote WHERE removed_at IS NULL")[0],
                      "fabric list rows removed (kept)": c.one("SELECT count(*) FROM quote WHERE removed_at IS NOT NULL")[0],
                      "fabrics in the tracker": c.one("SELECT count(*) FROM negotiation")[0],
                      "tracker steps": c.one("SELECT count(*) FROM negotiation_step WHERE removed_at IS NULL")[0],
                      "alerts seen": c.one("SELECT count(*) FROM alert_seen")[0],
                      "mill cost sheet rows": c.one("SELECT count(*) FROM cost_sheet_row")[0],
                      "dated yarn rates": c.one("SELECT count(*) FROM yarn_rate_dated WHERE removed_at IS NULL")[0]}
            run = c.one("SELECT started_at, finished_at, folder, files, checked FROM import_run ORDER BY id DESC LIMIT 1")
            rate = c.one("SELECT id, created_at, created_by, reason FROM rate_version ORDER BY id DESC LIMIT 1")
            migs = [r[0] for r in c.all("SELECT name FROM schema_migration ORDER BY name")]
            return counts, run, rate, migs
        out = {"store": self.kind, "where": self.where(), "pool": self.pool()}
        if not self.started:
            try:
                self._ready()
            except StoreUnavailable:
                pass
        if not self.started:
            return dict(out, ok=False, error=self.error, advice=self._advice())
        counts, run, rate, migs = self._read(get)
        out.update(ok=True, counts=counts, tables_from=migs,
                   rate_master_in_use=None if not rate else {"version": rate[0], "saved": rate[1], "by": rate[2], "reason": rate[3]})
        if run:
            out["copied_in"] = {"started": run[0], "finished": run[1], "folder": run[2],
                                "files": json.loads(run[3]), "checked": json.loads(run[4])}
        return out

    def _advice(self):
        if not self.refused:
            return ("The app tries the database again by itself every few seconds; nothing is lost. If this lasts, look at the "
                    "database in the Azure portal (is it running?). Do not remove DATABASE_URL for this: RightPrice keeps its "
                    "data in the database only.")
        return "See the error: it says what to do."

    def _moved(self):
        """The note left in the data folder when its files were copied into a database, or None."""
        try:
            with open(os.path.join(self.folder, MOVED_NOTE), encoding="utf8") as f:
                return json.load(f)
        except (OSError, ValueError):
            return None

    # ------------------------------------------------ rate master
    def _rates(self, c):
        r = c.one("SELECT workbook FROM rate_version ORDER BY id DESC LIMIT 1")
        return None if r is None else bytes(r[0])

    def read_rates(self):
        return self._read(self._rates)

    def _insert_rates(self, c, data, reason, who="", at=None):
        c.run("INSERT INTO rate_version (created_at, created_by, reason, workbook, sha256) VALUES (%s, %s, %s, %s, %s)",
              (at or _now(), who or "", reason or "Saved", data, _sha(data)))

    def keep_copy(self, backup, if_absent=False):
        """A dated copy of the rate master as it is: in a database every version is kept anyway."""
        return None

    def begin_rates(self, data, reason):
        """The first rate version of an empty database, and only of an empty one: inside one transaction, nothing is written
        when any rate version is there already (another worker began it, or the database holds a rate master). The only way
        the rate master that comes with the code (made up since 4 Dec 2026) reaches a database. True when it was written."""
        with self.tx(write="rates") as c:
            if c.one("SELECT 1 FROM rate_version LIMIT 1"):
                return False
            self._insert_rates(c, data, reason)
        return True

    def write_rates(self, data, reason="", who="", backup=None, backup_if_absent=False):
        """A new version. The one before is kept as it was: that is the dated copy, named in what comes back."""
        with self.tx(write="rates") as c:
            prev = c.one("SELECT id FROM rate_version ORDER BY id DESC LIMIT 1")
            self._insert_rates(c, data, reason, who)
        return f"rate version {prev[0]}, kept in the database" if backup and prev else None

    # ------------------------------------------------ fabric list
    SQL_COLS = list(QUOTE_COLUMNS.values())

    def _header(self, c):
        r = c.one("SELECT value FROM store_meta WHERE key = 'list_columns'")
        return None if r is None else json.loads(r[0])

    def _list(self, c):
        header = self._header(c)
        texts = []
        for row in c.all(f"SELECT {', '.join(self.SQL_COLS)}, extra FROM quote WHERE removed_at IS NULL ORDER BY id"):
            t = {col: v for col, v in zip(QUOTE_COLUMNS, row[:-1])}
            t.update(json.loads(row[-1] or "{}"))
            texts.append(t)
        return header, texts

    def read_list(self):
        return _list_frame(*self._read(self._list))

    def _append(self, c, rows, who, at=None, rate_version=True):
        cols, texts = _list_texts(rows)
        header = self._header(c)
        new = list(header if header is not None else LOG_COLS)
        new += [k for k in cols if k not in new]
        if new != header:
            c.run("DELETE FROM store_meta WHERE key = 'list_columns'")
            c.run("INSERT INTO store_meta (key, value) VALUES ('list_columns', %s)", (json.dumps(new),))
        rv = c.one("SELECT max(id) FROM rate_version")[0] if rate_version else None
        for t in texts:
            extra = {k: v for k, v in t.items() if k not in QUOTE_COLUMNS}
            c.run(f"INSERT INTO quote ({', '.join(self.SQL_COLS)}, extra, rate_version_id, added_at, added_by) "
                  f"VALUES ({', '.join(['%s'] * (len(self.SQL_COLS) + 4))})",
                  [t.get(k) for k in QUOTE_COLUMNS] + [json.dumps(extra), rv, at or _now(), who or ""])

    def append_list(self, rows, who=""):
        with self.tx(write="list") as c:
            self._append(c, rows, who)

    def _remove(self, c, ids, who):
        ids = sorted({str(i) for i in ids})
        if not ids:
            return 0
        return c.run(f"UPDATE quote SET removed_at = %s, removed_by = %s WHERE removed_at IS NULL AND legacy_id IN {_in(len(ids))}",
                     [_now(), who or ""] + ids).rowcount

    def remove_list(self, ids, who=""):
        with self.tx(write="list") as c:
            return self._remove(c, ids, who)

    def update_list_row(self, line_id, fields, who="", c=None):
        """A line changed in place (GP, 16 Dec 2026: a line saved again from New cost keeps its Id and everything else): only
        `fields` ({column: value}, written as _append writes them) change. Within the caller's list transaction (c), else
        its own. True when the line was there (not removed)."""
        if c is None:
            with self.tx(write="list") as c2:
                return self.update_list_row(line_id, fields, who, c2)
        got = c.one(f"SELECT id, {', '.join(self.SQL_COLS)}, extra FROM quote WHERE removed_at IS NULL AND legacy_id = %s "
                    "ORDER BY id DESC LIMIT 1 FOR UPDATE", (str(line_id),))
        if got is None:
            return False
        t = {col: v for col, v in zip(QUOTE_COLUMNS, got[1:-1])}
        t.update(json.loads(got[-1] or "{}"))
        cols, texts = _list_texts([fields])
        t.update(texts[0])
        header = self._header(c)
        new = list(header if header is not None else LOG_COLS)
        new += [k for k in cols if k not in new]
        if new != header:
            c.run("DELETE FROM store_meta WHERE key = 'list_columns'")
            c.run("INSERT INTO store_meta (key, value) VALUES ('list_columns', %s)", (json.dumps(new),))
        extra = {k: v for k, v in t.items() if k not in QUOTE_COLUMNS}
        c.run(f"UPDATE quote SET {', '.join(f'{col} = %s' for col in self.SQL_COLS)}, extra = %s WHERE id = %s",
              [t.get(k) for k in QUOTE_COLUMNS] + [json.dumps(extra), got[0]])
        return True

    # ------------------------------------------------ negotiation tracker
    STEP = ["step_id", "at", "step_date", "kind", "price", "note", "recorded_by"]
    STEP_KEYS = ["id", "at", "date", "kind", "price", "note", "by"]

    def _step(self, row):
        e = dict(zip(self.STEP_KEYS, row[:7]))
        extra = json.loads(row[7] or "{}")
        for k in extra.pop("_absent", []):         # a step saved by an earlier version without this field
            e.pop(k, None)
        e.update(extra)
        return e

    def _negos(self, c, only=None):
        recs = {}
        where = "" if only is None else " WHERE key = %s"
        for key, fields in c.all("SELECT key, fields FROM negotiation" + where + " ORDER BY id", () if only is None else (only,)):
            recs[key] = dict({"key": key, "events": []}, **json.loads(fields or "{}"))
        where = "" if only is None else " AND negotiation_key = %s"
        cols = ", ".join(self.STEP) + ", extra, negotiation_key"
        for row in c.all(f"SELECT {cols} FROM negotiation_step WHERE removed_at IS NULL{where} ORDER BY id", () if only is None else (only,)):
            if row[-1] in recs:
                recs[row[-1]]["events"].append(self._step(row))
        removed = {}
        for row in c.all(f"SELECT {cols}, removed_at, removed_by FROM negotiation_step WHERE removed_at IS NOT NULL{where} "
                         "ORDER BY removed_seq, id", () if only is None else (only,)):
            removed.setdefault(row[8], []).append(dict(self._step(row), removed_at=row[9], removed_by=row[10]))
        for key, gone in removed.items():
            if key in recs:
                recs[key]["removed"] = gone[-100:]
        return recs

    def read_negotiations(self):
        return self._read(self._negos)

    def _insert_step(self, c, key, e, removed=None):
        extra = {k: v for k, v in e.items() if k not in self.STEP_KEYS and k not in ("removed_at", "removed_by")}
        absent = [k for k in self.STEP_KEYS if k not in e]
        if absent:
            extra["_absent"] = absent
        price = e.get("price")
        vals = [str(e.get("id")), e.get("at"), e.get("date"), e.get("kind"), None if price is None else float(price),
                e.get("note"), e.get("by"), json.dumps(extra, default=str), key]
        cols = ", ".join(self.STEP) + ", extra, negotiation_key"
        if removed is None:
            c.run(f"INSERT INTO negotiation_step ({cols}) VALUES ({', '.join(['%s'] * 9)})", vals)
        else:
            c.run(f"INSERT INTO negotiation_step ({cols}, removed_at, removed_by, removed_seq) VALUES ({', '.join(['%s'] * 12)})",
                  vals + [e.get("removed_at"), e.get("removed_by"), removed])

    def add_step(self, key, fields, event, seen=None):
        with self.tx(write="negotiations") as c:
            n = c.one("SELECT count(*) FROM negotiation_step WHERE negotiation_key = %s AND removed_at IS NULL", (key,))[0]
            if seen is not None and int(seen) != n:
                raise Conflict()
            row = c.one("SELECT fields FROM negotiation WHERE key = %s", (key,))
            if row is None:
                c.run("INSERT INTO negotiation (key, fields) VALUES (%s, %s)", (key, json.dumps(fields, default=str)))
            elif fields:
                c.run("UPDATE negotiation SET fields = %s WHERE key = %s", (json.dumps(dict(json.loads(row[0] or "{}"), **fields), default=str), key))
            self._insert_step(c, key, event)
            return self._negos(c, only=key)[key]

    def remove_step(self, key, step_id, removed_at, removed_by):
        with self.tx(write="negotiations") as c:
            ids = [r[0] for r in c.all("SELECT id FROM negotiation_step WHERE negotiation_key = %s AND step_id = %s AND removed_at IS NULL "
                                       "ORDER BY id", (key, str(step_id)))]
            seq = c.one("SELECT coalesce(max(removed_seq), 0) FROM negotiation_step")[0]
            for n, i in enumerate(ids):
                c.run("UPDATE negotiation_step SET removed_at = %s, removed_by = %s, removed_seq = %s WHERE id = %s",
                      (removed_at, removed_by, seq + n + 1, i))
            return len(ids)

    # ------------------------------------------------ alerts seen
    def read_seen(self):
        return self._read(lambda c: {r[0] for r in c.all("SELECT quote_id FROM alert_seen")})

    def change_seen(self, ids=(), undo=False, restore=False, who=""):
        ids = sorted({str(i) for i in ids})
        with self.tx(write="seen") as c:
            if restore:
                c.run("DELETE FROM alert_seen")
            elif undo:
                if ids:
                    c.run(f"DELETE FROM alert_seen WHERE quote_id IN {_in(len(ids))}", ids)
            else:
                for i in ids:
                    c.run("INSERT INTO alert_seen (quote_id, seen_at, seen_by) VALUES (%s, %s, %s) ON CONFLICT (quote_id) DO NOTHING",
                          (i, _now(), who or ""))

    # ------------------------------------------------ mill cost sheets
    def read_sheets(self):
        return self._read(lambda c: [json.loads(r[0]) for r in c.all("SELECT row FROM cost_sheet_row ORDER BY id")])

    def _put_sheets(self, c, rows):
        c.run("DELETE FROM cost_sheet_row")
        for r in rows:
            c.run("INSERT INTO cost_sheet_row (row) VALUES (%s)", (json.dumps(r, default=str),))

    def write_sheets(self, rows):
        with self.tx(write="sheets") as c:
            self._put_sheets(c, rows)

    # ------------------------------------------------ status and remarks of each fabric (Right cost)
    def _items(self, c):
        return {r[0]: {"status": r[1], "remarks": r[2], "at": r[3], "by": r[4]}
                for r in c.all("SELECT key, status, remarks, changed_at, changed_by FROM item_status ORDER BY key")}

    def read_items(self):
        return self._read(self._items)

    def _item_log(self, c, key=None, limit=None):
        where = "" if key is None else " WHERE key = %s"
        rows = c.all(f"SELECT key, status, remarks, at, by_whom, how FROM item_status_change{where} ORDER BY id DESC"
                     + ("" if limit is None else f" LIMIT {int(limit)}"), () if key is None else (key,))
        return [{"key": r[0], "status": r[1], "remarks": r[2], "at": r[3], "by": r[4], "how": r[5]} for r in rows]

    def read_item_log(self, key=None, limit=200):
        return self._read(lambda c: self._item_log(c, key, limit))

    def _put_item(self, c, key, status, remarks, at, who, how):
        c.run("INSERT INTO item_status (key, status, remarks, changed_at, changed_by) VALUES (%s, %s, %s, %s, %s) ON CONFLICT (key) DO UPDATE "
              "SET status = excluded.status, remarks = excluded.remarks, changed_at = excluded.changed_at, changed_by = excluded.changed_by",
              (key, status, remarks, at, who or ""))

    def change_items(self, changes, who="", how="typed", only_new=False):
        with self.tx(write="items") as c:
            at, done, skipped = _now(), [], []
            held = set(self._items(c)) if only_new else set()
            for key, v in changes.items():
                if key in held:
                    skipped.append(key)
                    continue
                self._put_item(c, key, v["status"], v["remarks"], at, who, how)
                c.run("INSERT INTO item_status_change (key, status, remarks, at, by_whom, how) VALUES (%s, %s, %s, %s, %s, %s)",
                      (key, v["status"], v["remarks"], at, who or "", how))
                done.append(key)
            return done, skipped

    # ------------------------------------------------ the app's own settings (not rates: rules/app_settings.py)
    def _settings(self, c):
        return {r[0]: {"value": json.loads(r[1]), "at": r[2], "by": r[3]}
                for r in c.all("SELECT name, value, changed_at, changed_by FROM app_setting ORDER BY name")}

    def read_settings(self):
        return self._read(self._settings)

    def _setting_log(self, c, limit=None):
        rows = c.all("SELECT name, old_value, new_value, at, by_whom FROM app_setting_change ORDER BY id DESC"
                     + ("" if limit is None else f" LIMIT {int(limit)}"))
        return [{"name": r[0], "old": None if r[1] is None else json.loads(r[1]), "new": json.loads(r[2]), "at": r[3], "by": r[4]} for r in rows]

    def read_setting_log(self, limit=200):
        return self._read(lambda c: self._setting_log(c, limit))

    def _put_setting(self, c, name, value, at, who):
        c.run("INSERT INTO app_setting (name, value, changed_at, changed_by) VALUES (%s, %s, %s, %s) ON CONFLICT (name) DO UPDATE "
              "SET value = excluded.value, changed_at = excluded.changed_at, changed_by = excluded.changed_by",
              (name, json.dumps(value), at, who or ""))

    def change_settings(self, values, who=""):
        with self.tx(write="settings") as c:
            at, done, held = _now(), [], self._settings(c)
            for name, v in values.items():
                old = held.get(name)
                if old is not None and old["value"] == v:
                    continue
                self._put_setting(c, name, v, at, who)
                c.run("INSERT INTO app_setting_change (name, old_value, new_value, at, by_whom) VALUES (%s, %s, %s, %s, %s)",
                      (name, None if old is None else json.dumps(old["value"]), json.dumps(v), at, who or ""))
                import data_foundation      # part F0: the one record of admin changes, kept with the change
                data_foundation.add_audit(c, at, who, "setting", name, "back to its default" if v is None else "changed",
                                          None if old is None else old["value"], v)
                done.append(name)
            return done

    # ------------------------------------------------ copying the files in, once
    def _source_files(self):
        """The data files as they are now: name -> (bytes, sha256). Only read."""
        out = {}
        for k, name in FILES.items():
            p = os.path.join(self.folder, name)
            if os.path.exists(p):
                with open(p, "rb") as f:
                    data = f.read()
                out[name] = (data, _sha(data))
        return out

    def _empty(self, c):
        return (c.one("SELECT count(*) FROM rate_version")[0] == 0 and c.one("SELECT count(*) FROM import_run")[0] == 0
                and c.one("SELECT count(*) FROM quote")[0] == 0 and c.one("SELECT count(*) FROM negotiation")[0] == 0)

    def copy_files_in(self):
        """With the database empty: every data file in, in one transaction, then checked. Returns what was done, or None
        when the database already holds the data."""
        started = _now()
        with self.tx(write="import") as c:
            if not self._empty(c):
                return None
            moved = self._moved()
            if moved is not None:
                raise Refusal(f"The files in {self.folder} were already copied into a database on {moved.get('when')} "
                              f"({moved.get('where')}), but the database the setting names now ({self.where()}) is empty. "
                              "Check that DATABASE_URL names the same database. Nothing was copied, so no work is lost. "
                              f"To copy these files into this empty database on purpose, delete {MOVED_NOTE} from that folder and restart.")
            src = self._source_files()
            fs = DataFiles(self.folder)
            files = []
            # the rate master: the dated copies beside it first, oldest first, as earlier versions; then the one in use
            copies = sorted((p for p in glob.glob(os.path.join(self.folder, "Rate_Master*.xlsx"))
                             if os.path.basename(p) != FILES["rates"]), key=lambda p: (os.path.getmtime(p), p))
            for p in copies:
                with open(p, "rb") as f:
                    data = f.read()
                at = dt.datetime.fromtimestamp(os.path.getmtime(p)).isoformat(timespec="seconds")
                self._insert_rates(c, data, f"Copied in from {os.path.basename(p)} (a dated copy kept before a change)", at=at)
                files.append({"name": os.path.basename(p), "bytes": len(data), "sha256": _sha(data), "as": "an earlier rate version"})
            if FILES["rates"] in src:
                data, sha = src[FILES["rates"]]
                self._insert_rates(c, data, f"Copied in from {FILES['rates']}")
                files.append({"name": FILES["rates"], "bytes": len(data), "sha256": sha, "as": "the rate master in use"})
            else:       # a first start with no rate master yet: begin from the one that came with the code, as the files did
                with open(SHIPPED_MASTER, "rb") as f:
                    data = f.read()
                self._insert_rates(c, data, "Begun from the rate master that came with the code")
                files.append({"name": "data/Rate_Master.xlsx (with the code)", "bytes": len(data), "sha256": _sha(data), "as": "the rate master in use"})
            if FILES["list"] in src:
                raw = pd.read_csv(io.BytesIO(src[FILES["list"]][0]), dtype=str, keep_default_na=False)
                header = [str(h) for h in raw.columns]
                c.run("INSERT INTO store_meta (key, value) VALUES ('list_columns', %s)", (json.dumps(header),))
                texts = [{h: (v if v != "" else None) for h, v in zip(header, r)} for r in raw.itertuples(index=False, name=None)]
                for t in texts:     # inserted as the cells' text, as the file holds it
                    extra = {k: v for k, v in t.items() if k not in QUOTE_COLUMNS}
                    c.run(f"INSERT INTO quote ({', '.join(self.SQL_COLS)}, extra, added_at, added_by) VALUES ({', '.join(['%s'] * (len(self.SQL_COLS) + 3))})",
                          [t.get(k) for k in QUOTE_COLUMNS] + [json.dumps(extra), started, "copied in from costing_log.csv"])
            negos = fs.read_negotiations()
            seq = 0
            for key, rec in negos.items():
                fields = {k: v for k, v in rec.items() if k not in ("key", "events", "removed")}
                c.run("INSERT INTO negotiation (key, fields) VALUES (%s, %s)", (key, json.dumps(fields, default=str)))
                for e in rec.get("events", []):
                    self._insert_step(c, key, e)
                for e in rec.get("removed", []):
                    seq += 1
                    self._insert_step(c, key, e, removed=seq)
            for i in sorted({str(i) for i in fs.read_seen()}):
                c.run("INSERT INTO alert_seen (quote_id, seen_at, seen_by) VALUES (%s, %s, %s)", (str(i), started, "copied in from alerts_seen.json"))
            self._put_sheets(c, fs.read_sheets())
            held = fs._items_file()
            for key, v in held["items"].items():
                self._put_item(c, key, v["status"], v["remarks"], v["at"], v.get("by") or "", "")
            for e in held["log"]:       # the record of changes as the file kept it, oldest first
                c.run("INSERT INTO item_status_change (key, status, remarks, at, by_whom, how) VALUES (%s, %s, %s, %s, %s, %s)",
                      (e["key"], e["status"], e["remarks"], e["at"], e.get("by") or "", e.get("how") or "typed"))
            kept = fs._settings_file()
            for name, v in kept["settings"].items():
                self._put_setting(c, name, v["value"], v["at"], v.get("by") or "")
            for e in kept["log"]:       # oldest first, as the file kept it
                c.run("INSERT INTO app_setting_change (name, old_value, new_value, at, by_whom) VALUES (%s, %s, %s, %s, %s)",
                      (e["name"], None if e.get("old") is None else json.dumps(e["old"]), json.dumps(e["new"]), e["at"], e.get("by") or ""))
            for name in (FILES["list"], FILES["negotiations"], FILES["seen"], FILES["sheets"], FILES["items"], FILES["settings"]):
                if name in src:
                    files.append({"name": name, "bytes": len(src[name][0]), "sha256": src[name][1]})
            checked = self._check_copy(c, fs, src)
            if self._source_files() != src:
                raise StoreUnavailable("The files changed while they were being copied in; nothing was kept. The app tries again by itself.")
            c.run("INSERT INTO import_run (started_at, finished_at, folder, files, checked) VALUES (%s, %s, %s, %s, %s)",
                  (started, _now(), self.folder, json.dumps(files), json.dumps(checked)))
            for k in KINDS:
                c.run("UPDATE store_state SET version = version + 1 WHERE kind = %s", (k,))
        try:        # a note beside the files (they themselves stay as they were): which database they went into
            _write_atomic(os.path.join(self.folder, MOVED_NOTE), json.dumps(
                {"when": started, "where": self.where(), "kind": self.kind, "files": files}, indent=1).encode("utf8"))
        except OSError as e:
            print(f"RightPrice: the note {MOVED_NOTE} could not be written ({e})", file=sys.stderr)
        print(f"RightPrice: the data files in {self.folder} were copied into the database at {self.where()} and checked: "
              + "; ".join(checked["summary"]), file=sys.stderr)
        return {"files": files, "checked": checked}

    def _check_copy(self, c, fs, src):
        """Inside the copying-in transaction: each file read back from the database exactly as the app reads the file,
        and every fabric on the list costed on both, as the app costs it. Anything different and nothing is kept."""
        import masters      # late: masters reads the rate master through this module
        import mill_sheet
        import rate_card
        import yarn_seed

        def fail(what):
            raise Refusal(f"Copying the files in was stopped and nothing was kept: {what}. The files were not changed and the "
                          "database was left empty. Send this message to whoever looks after RightPrice.")

        def as_used(data):          # the tables as the app uses them: read, and brought up to date as masters.load() does
            m = pd.read_excel(io.BytesIO(data), sheet_name=None)
            m = {k: v.copy() for k, v in m.items()}
            rate_card.apply(m)
            yarn_seed.apply(m)
            mill_sheet.apply(m)
            return m
        summary = []
        rates_file = src[FILES["rates"]][0] if FILES["rates"] in src else open(SHIPPED_MASTER, "rb").read()
        if self._rates(c) != rates_file:
            fail("the rate master read back differently")
        summary.append("rate master: the same workbook, byte for byte")
        m_db, m_file = as_used(self._rates(c)), as_used(rates_file)
        a, b = fs.read_list(), _list_frame(*self._list(c))
        try:
            pd.testing.assert_frame_equal(a, b, check_dtype=True)
        except AssertionError as e:
            fail(f"the fabric list read back differently ({str(e).splitlines()[0]})")
        costed, not_costed = 0, 0
        for raw in b.get("Inputs", pd.Series(dtype=object)).dropna():
            try:
                sel = json.loads(raw)
            except ValueError:
                continue
            got = []
            for m in (m_file, m_db):
                try:
                    got.append(masters.cost(dict(sel), m)["total_per_m"])
                except Exception as e:
                    got.append(f"not costed: {e}")
            if got[0] != got[1]:
                fail(f"a fabric on the list ({sel.get('Fabric code')}) costs {got[0]} from the file and {got[1]} from the database")
            costed, not_costed = (costed + 1, not_costed) if isinstance(got[0], float) else (costed, not_costed + 1)
        summary.append(f"fabric list: {len(a)} rows, the same; {costed} costed on both, equal to the paisa"
                       + (f"; {not_costed} not costed on either, for the same reason" if not_costed else ""))
        if self._negos(c) != fs.read_negotiations():
            fail("the negotiation tracker read back differently")
        summary.append(f"tracker: {len(fs.read_negotiations())} fabrics, the same")
        if {r[0] for r in c.all("SELECT quote_id FROM alert_seen")} != {str(i) for i in fs.read_seen()}:
            fail("the alerts marked seen read back differently")
        summary.append(f"alerts seen: {len(fs.read_seen())}, the same")
        if [json.loads(r[0]) for r in c.all("SELECT row FROM cost_sheet_row ORDER BY id")] != fs.read_sheets():
            fail("the mill cost sheets read back differently")
        summary.append(f"mill cost sheets: {len(fs.read_sheets())} rows, the same")
        if self._items(c) != fs.read_items() or self._item_log(c) != fs.read_item_log(limit=None):
            fail("the status and remarks of the fabrics read back differently")
        summary.append(f"status and remarks: {len(fs.read_items())} fabrics, the same")
        if self._settings(c) != fs.read_settings() or self._setting_log(c) != fs.read_setting_log(limit=10 ** 9):
            fail("the app's settings read back differently")
        summary.append(f"app settings: {len(fs.read_settings())} set, the same")
        return {"summary": summary, "equal": True}


# ===================================================================== the store, made once
_store = None
_store_lock = threading.Lock()


_local = threading.local()      # per thread: a background worker's own store (own_connection), versions kept (same_versions)
_own, _own_lock = {}, threading.Lock()


REAP = 30          # seconds between the reaper's rounds
_reaper = []


def _reap_forever():
    """Every REAP seconds: the connections idle too long closed, in the pages' pool and in every worker's own."""
    while True:
        time.sleep(REAP)
        with _own_lock:
            stores = [_store] + list(_own.values())
        for s in stores:
            try:
                if s is not None:
                    s.reap()
            except Exception:
                pass


def get():
    """The store this process uses: the database DATABASE_URL names (in a background worker within own_connection(), the
    same database through a connection of its own). With no setting, a store that refuses every use with NEEDS_POSTGRES."""
    global _store
    own = getattr(_local, "store", None)
    if own is not None:
        return own
    if _store is None:
        with _store_lock:
            if _store is None:
                url = os.environ.get("DATABASE_URL", "").strip()
                _store = SqlStore(url)
                if not _reaper:
                    _reaper.append(threading.Thread(target=_reap_forever, daemon=True, name="rightprice-store-reaper"))
                    _reaper[0].start()
    return _store


def reset():
    """Forget the store chosen (the checks use this after changing the setting)."""
    global _store
    if _store is not None:
        _store._drop()
    _store = None
    with _own_lock:
        for s in _own.values():
            s._drop()
        _own.clear()


@contextlib.contextmanager
def own_connection(role):
    """Meanwhile, the calling thread (a background worker: Right cost's rows pass or its verdicts, a file being read)
    reaches the database through a connection of its own for `role`, so no page's reading queues behind its
    transactions: the store serves one transaction at a time on each connection, and pages waited up to 17 s for the
    background work after a change of rates (GitHub run 46244727472). Before the database is in use: the store as it is."""
    main = get()
    if not main.started or getattr(_local, "store", None) is not None:
        yield main
        return
    with _own_lock:
        s = _own.get(role)
        if s is None or s.url != main.url:
            if s is not None:
                s._drop()
            s = _own[role] = SqlStore(main.url, folder=main.folder, start=False, size=1)    # one connection of its own
            s.wait = SqlStore.WAIT_OWN      # a background job waits its turn (and then tries again) rather than fail
            s.idle_close, s.keep_open = SqlStore.IDLE_CLOSE_OWN, 0      # closed after 5 minutes idle, made again at its next use
    _local.store = s
    try:
        yield s
    finally:
        _local.store = None


def in_own(role, fn):
    """fn, run within own_connection(role): a background thread's target."""
    def run(*a, **k):
        with own_connection(role):
            return fn(*a, **k)
    return run


@contextlib.contextmanager
def same_versions(on=True):
    """Meanwhile, in this thread, each kind's version is read from the database once (every kind in one statement) and
    kept: a page worked out from many parts asks for the versions many times (Right cost: about fifteen), and each was a
    transaction of its own, waiting its turn. on=False: read afresh meanwhile (a check of what is held now)."""
    prev = getattr(_local, "versions", None)
    _local.versions = {} if on else None
    try:
        yield
    finally:
        _local.versions = prev


def store_folder():
    return data_dir()


def missing():
    """No PostgreSQL named (no DATABASE_URL, or one that is not postgresql://...: an old sqlite:/// setting): the app has
    nowhere to keep anything, and server.py shows NEEDS_POSTGRES on every page."""
    return not os.environ.get("DATABASE_URL", "").strip().startswith(("postgresql://", "postgres://"))


def _database():
    """The database the setting names, opened only to read: no tables added, nothing copied in."""
    url = os.environ.get("DATABASE_URL", "").strip()
    if not url:
        raise SystemExit("DATABASE_URL is not set: there is no database to work on. " + NEEDS_POSTGRES)
    return SqlStore(url, start=False)


def export(folder, s=None):
    """What the database holds (the rate master in use, the fabric list, the tracker, alerts seen, mill cost sheets, status
    and remarks, the app's settings), written as the data files, into a new empty folder: a backup readable without
    RightPrice, and a folder a fresh install can be begun from (copied in at its first start)."""
    if s is None:
        s = _database()
    if os.path.isdir(folder) and os.listdir(folder):
        raise SystemExit(f"{folder} is not empty: give a new folder, so nothing is overwritten")
    os.makedirs(folder, exist_ok=True)
    fs = DataFiles(folder)
    rates = s.read_rates()
    if rates is not None:
        fs.write("rates", rates)
    frame = s.read_list()
    if len(frame) or len(frame.columns) != len(LOG_COLS) or list(frame.columns) != LOG_COLS:
        fs.write("list", frame)
    d = s.read_negotiations()
    if d:
        fs.write("negotiations", d)
    seen = s.read_seen()
    if seen:
        fs.write("seen", sorted(str(i) for i in seen))
    sheets = s.read_sheets()
    if sheets:
        fs.write("sheets", sheets)
    items = s.read_items()
    if items:
        fs.write("items", {"items": items, "log": s.read_item_log(limit=None)[::-1]})
    settings = s.read_settings()
    if settings:
        fs.write("settings", {"settings": settings, "log": s.read_setting_log(limit=10 ** 9)[::-1]})
    return sorted(os.listdir(folder))


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["export"] and len(args) == 2:
        print("Written:", ", ".join(export(args[1])))
    elif args == ["keep-database"]:
        print("Nothing to do: RightPrice keeps its data in the database only, and the data files no longer stop it starting.")
    elif args[:1] in (["status"], []):
        print(json.dumps(get().describe(), indent=1, default=str))
    else:
        raise SystemExit(__doc__)
