"""The pages' pool of database connections (DB-Store, 10 Dec 2026) and the people's look-up kept for a moment (BE-Access).

Until 10 Dec 2026 every page shared one connection: one slow query held up the rest, which failed "busy" after 20 s
(the live StoreUnavailable of 3-4 Dec fits it), and a save on a connection that had died while idle failed at once.

    layer(check, url)              store.py on its own: many requests at once beside a long transaction, the kinds' write
                                   locks as before, a connection killed while idle replaced before a save, the brain's watch
                                   on a connection of its own (called from check_server.py's layer part)
    people(check, c, H, gp, tag)   rules/access.py: the users table read once per person per PEOPLE_TTL, forgotten at once
                                   when Users and roles changes someone (called from check_server.py's access part)

Made-up data only: an empty database of the checks' own, and the made-up people of the access part.
"""
import os
import tempfile
import threading
import time


def _pids(s, n):
    """The backend of each of n connections of the pool, taken at once (so n different ones)."""
    out, ready, go = [], threading.Barrier(n + 1), threading.Event()

    def hold():
        with s.tx() as c:
            out.append(c.one("SELECT pg_backend_pid()")[0])
            ready.wait(10)
            go.wait(10)
    ts = [threading.Thread(target=hold) for _ in range(n)]
    [t.start() for t in ts]
    ready.wait(10)
    go.set()
    [t.join(10) for t in ts]
    return out


def layer(check, url):
    import psycopg
    import store
    tag = "[postgres] Pool: "
    # the setting
    was = os.environ.get(store.POOL_ENV)
    try:
        got = {}
        for v in ("", "3", "0", "99", "six"):
            os.environ[store.POOL_ENV] = v
            got[v] = store.pool_size()
    finally:
        os.environ.pop(store.POOL_ENV, None) if was is None else os.environ.__setitem__(store.POOL_ENV, was)
    check(tag + "the pages' connections: 5 unless the app setting RIGHTPRICE_DB_POOL says otherwise (1 to 20)",
          got == {"": 5, "3": 3, "0": 1, "99": 20, "six": 5}, str(got))

    s = store.SqlStore(url, folder=tempfile.mkdtemp(prefix="rightprice-pool-"), size=4)
    check(tag + "a store of its own, started", s.started and s.error is None, str(s.error))

    # 1. many requests at once while one long transaction runs: none waits for it, and no more than the pool is opened
    held, release = threading.Event(), threading.Event()

    def long_read():
        with s.tx() as c:
            c.one("SELECT 1")
            held.set()
            release.wait(10)
    t = threading.Thread(target=long_read)
    t.start()
    held.wait(5)
    times, errors, peak = [], [], [0]

    def page():
        t0 = time.monotonic()
        try:
            s.version("rates")
            times.append(time.monotonic() - t0)
        except Exception as e:
            errors.append(e)
        peak[0] = max(peak[0], s.pool()["open"])
    ps = [threading.Thread(target=page) for _ in range(30)]
    [p.start() for p in ps]
    [p.join(15) for p in ps]
    release.set()
    t.join(10)
    check(tag + "30 requests at once while one long transaction runs: every one answered at once, on no more connections than the pool",
          not errors and len(times) == 30 and max(times) < 2 and peak[0] <= s.size,
          f"slowest {max(times or [0]):.2f} s, errors {errors[:2]}, {peak[0]} open of {s.size}")

    # 2. every connection busy: a request waits for a free one only as long as its wait, then Busy; one with time is served
    hold_s, held2, outs = 1.5, threading.Barrier(s.size + 1), {}

    def busy():
        with s.tx() as c:
            c.one("SELECT 1")
            held2.wait(10)
            time.sleep(hold_s)
    hs = [threading.Thread(target=busy) for _ in range(s.size)]
    [h.start() for h in hs]
    held2.wait(10)
    s.wait = 0.4
    t0 = time.monotonic()
    try:
        s.version("rates")
        outs["short"] = "served"
    except store.Busy:
        outs["short"] = "busy"
    outs["short_s"] = time.monotonic() - t0
    s.wait = 10
    t0 = time.monotonic()
    try:
        s.version("rates")
        outs["long"] = "served"
    except store.Busy:
        outs["long"] = "busy"
    outs["long_s"] = time.monotonic() - t0
    s.wait = None
    [h.join(10) for h in hs]
    check(tag + "every connection in use: a request is told Busy when its wait is over, and one that may wait is served as soon as one is free",
          outs["short"] == "busy" and outs["short_s"] < 1.2 and outs["long"] == "served" and outs["long_s"] < hold_s + 1, str(outs))

    # 3. the kinds' write locks as before: a writer of the kind waits for the one holding it; a writer of another kind and the
    # readers do not
    marks, held3 = {}, threading.Event()

    def writer_a():
        with s.tx(write="seen") as c:
            c.run("INSERT INTO alert_seen (quote_id, seen_at, seen_by) VALUES ('pool-a', 'x', 'check')")
            held3.set()
            time.sleep(1.5)
            marks["a_end"] = time.monotonic()

    def writer_b():
        with s.tx(write="seen") as c:
            marks["b_in"] = time.monotonic()
            c.run("INSERT INTO alert_seen (quote_id, seen_at, seen_by) VALUES ('pool-b', 'x', 'check')")

    def writer_other():
        t0 = time.monotonic()
        with s.tx(write="items"):
            pass
        marks["other_s"] = time.monotonic() - t0
    v0 = s.version("seen")
    a = threading.Thread(target=writer_a)
    a.start()
    held3.wait(5)
    b, o = threading.Thread(target=writer_b), threading.Thread(target=writer_other)
    b.start()
    o.start()
    for x in (a, b, o):
        x.join(15)
    check(tag + "writers of a kind still wait for each other (the second goes in after the first commits); a writer of another kind does not wait",
          marks.get("b_in", 0) >= marks.get("a_end", 1) and marks.get("other_s", 9) < 1 and {"pool-a", "pool-b"} <= s.read_seen()
          and s.version("seen") == v0 + 2, str(marks))

    # 4. a tx() within a transaction of the same thread is part of it: committed with it, or not at all
    v1 = s.version("seen")
    with s.tx(write="seen") as c:
        c.run("INSERT INTO alert_seen (quote_id, seen_at, seen_by) VALUES ('pool-n1', 'x', 'check')")
        with s.tx() as c2:
            inside = c2.one("SELECT count(*) FROM alert_seen WHERE quote_id = 'pool-n1'")[0]
        with s.tx(write="seen") as c3:
            c3.run("INSERT INTO alert_seen (quote_id, seen_at, seen_by) VALUES ('pool-n2', 'x', 'check')")
        unseen = threading.Thread(target=lambda: marks.__setitem__("outside", "pool-n2" in s.read_seen()))
        unseen.start()
        unseen.join(10)
    try:
        with s.tx(write="seen") as c:
            c.run("INSERT INTO alert_seen (quote_id, seen_at, seen_by) VALUES ('pool-n3', 'x', 'check')")
            with s.tx(write="seen") as c3:
                c3.run("INSERT INTO alert_seen (quote_id, seen_at, seen_by) VALUES ('pool-n4', 'x', 'check')")
            raise RuntimeError("stop")
    except RuntimeError:
        pass
    seen = s.read_seen()
    check(tag + "a transaction within another of the same thread is part of it: it sees it, commits with it, and is undone with it",
          inside == 1 and marks.get("outside") is False and {"pool-n1", "pool-n2"} <= seen and not {"pool-n3", "pool-n4"} & seen
          and s.version("seen") == v1 + 2, f"{inside} {marks.get('outside')} {sorted(seen)}")

    # 5. connections the database dropped while idle: replaced before a save, not after (no failed attempt at all)
    pids = _pids(s, s.size)          # every connection of the pool
    failed, real = [], s._failed
    s._failed = lambda conn, e: (failed.append(type(e).__name__), real(conn, e))[1]
    try:
        with psycopg.connect(url, autocommit=True) as conn:
            for pid in pids:
                conn.execute("SELECT pg_terminate_backend(%s)", (pid,))
        time.sleep(0.3)
        try:
            s.change_seen(["pool-after-drop"], who="check")
            saved = True
        except Exception as e:
            saved = e
        now = s._read(lambda c: c.one("SELECT pg_backend_pid()")[0])
    finally:
        s._failed = real
    check(tag + "every idle connection killed by the database (pg_terminate_backend): the next save works at once, on a new connection, "
          "with no failed attempt", saved is True and not failed and "pool-after-drop" in s.read_seen() and now not in pids,
          f"{saved} failed: {failed} pids {pids} now {now}")
    # a read after a quiet spell is checked first too
    pids = _pids(s, 1)
    with psycopg.connect(url, autocommit=True) as conn:
        conn.execute("SELECT pg_terminate_backend(%s)", (pids[0],))
    ping_was, s.PING = s.PING, 0.2
    time.sleep(0.4)
    s._failed = lambda conn, e: (failed.append(type(e).__name__), real(conn, e))[1]
    try:
        ok_read = s.read_seen() and True
    finally:
        s._failed, s.PING = real, ping_was
    check(tag + "an idle connection killed: a read after a quiet spell is served on a new one, with no failed attempt", ok_read and not failed, str(failed))

    # 6. let go (as reset() does): idle connections closed now, one in use closed when it comes back
    inuse, held6, release6 = {}, threading.Event(), threading.Event()

    def using():
        with s.tx() as c:
            inuse["pid"] = c.one("SELECT pg_backend_pid()")[0]
            held6.set()
            release6.wait(10)
    u = threading.Thread(target=using)
    u.start()
    held6.wait(5)
    s._drop()
    mid = s.pool()
    release6.set()
    u.join(10)
    after = s.pool()
    check(tag + "the pool let go: idle connections closed at once, the one in use when its transaction ends",
          mid == {"size": s.size, "open": 1, "in_use": 1} and after == {"size": s.size, "open": 0, "in_use": 0}, f"{mid} {after}")
    s._drop()

    # 7. the brain's watch reads on a connection of its own, never the pages'
    from rules import brain
    seen_on, pages = [], store._store
    store._store = s
    real_ensure, real_stale, real_watch = brain.ensure, brain.stop_stale_runs, brain._job["watch"]

    def ensure(reason=None):
        seen_on.append(store.get())
        raise SystemExit        # ends the watch's loop after its first look
    brain.ensure, brain.stop_stale_runs, brain._job["watch"] = ensure, (lambda: 0), None
    try:
        brain.watch()
        brain._job["watch"].join(10)
    finally:
        brain.ensure, brain.stop_stale_runs, brain._job["watch"] = real_ensure, real_stale, real_watch
        store._store = pages
        with store._own_lock:
            own = store._own.pop("brain-watch", None)
        if own is not None:
            own._drop()
    check(tag + "the brain's watch looks on a connection of its own (not the pages')",
          len(seen_on) == 1 and seen_on[0] is not s and seen_on[0] is own and own.size == 1, str(seen_on))
    s._drop()


def people(check, c, H, gp, tag):
    """In the access part, with permissions on and b@example.com a Buyer: the users table read once per person while kept,
    a change on Users and roles counted at once, the look-up read again once PEOPLE_TTL is over."""
    import data_users
    from rules import access
    reads, real = [], data_users.find
    data_users.find = lambda cur, emails: (reads.append(list(emails)), real(cur, emails))[1]
    try:
        access.forget_people()
        first = [c.get("/api/me", headers=H("b@example.com")).json()["role"] for _ in range(5)]
        n_kept = len(reads)
        c.post("/api/users/change", json={"email": "b@example.com", "role": "Viewer"}, headers=gp)
        changed = c.get("/api/me", headers=H("b@example.com")).json()["role"]
        c.post("/api/users/change", json={"email": "b@example.com", "role": "Buyer"}, headers=gp)
        back = c.get("/api/me", headers=H("b@example.com")).json()["role"]
        ttl, access.PEOPLE_TTL = access.PEOPLE_TTL, 0.2
        access.forget_people()          # the look-up kept 30 s before is not the one to time out
        try:
            c.get("/api/me", headers=H("b@example.com"))
            time.sleep(0.3)
            before = len(reads)
            c.get("/api/me", headers=H("b@example.com"))
            expired = len(reads) - before
        finally:
            access.PEOPLE_TTL = ttl
    finally:
        data_users.find = real
        access.forget_people()
    check(tag + "Who may use RightPrice is read from the database once per person for 30 s, not on every request; a role changed on "
                "Users and roles counts at the next request; read again once the 30 s are over",
          first == ["Buyer"] * 5 and n_kept == 1 and changed == "Viewer" and back == "Buyer" and expired == 1,
          f"{first} reads {n_kept} {changed} {back} expired {expired}")
