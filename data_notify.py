"""Notifications' tables (DB-Notifications, IA v3 part I, 9 Dec 2026): the SQL of db/110_notifications.sql.

Nothing here decides anything: rules/notify.py does, and calls these inside one transaction of the database store
(store.get().tx(write=KIND)). What must happen once (a key made, a morning claimed, a test sent) is one statement whose
WHERE or ON CONFLICT says what must still hold, so two copies of the app at the same moment cannot both win."""
import json

KIND = "notify"         # store.LOCKS_WITH: no lock of a kind and no version moved (no page rests on these rows)

DEVICE = ["id", "email", "endpoint", "p256dh", "auth", "vapid_key", "site", "label", "created_at", "last_sent_at", "test_at",
          "test_token", "test_result", "test_detail"]


def _row(cols, r):
    return dict(zip(cols, r)) if r else None


# ------------------------------------------------------------------ the server's key
def key(c):
    r = c.one("SELECT public_key, private_sealed, created_at FROM notify_key WHERE id = 1")
    return {"public_key": r[0], "private_sealed": r[1], "created_at": r[2]} if r else None


def add_key(c, public_key, sealed, now):
    """The first key, unless another copy of the app made one first: True if this call's was kept."""
    return c.one("INSERT INTO notify_key (id, public_key, private_sealed, created_at) VALUES (1, %s, %s, %s) ON CONFLICT (id) DO NOTHING "
                 "RETURNING id", (public_key, sealed, now)) is not None


def replace_key(c, old_public, public_key, sealed, now):
    """A new pair in place of one that cannot be unsealed, unless another copy replaced it first: True if this call did."""
    return c.one("UPDATE notify_key SET public_key = %s, private_sealed = %s, created_at = %s WHERE id = 1 AND public_key = %s RETURNING id",
                 (public_key, sealed, now, old_public)) is not None


# ------------------------------------------------------------------ devices
def devices(c, email=None):
    sql = f"SELECT {', '.join(DEVICE)} FROM notify_device"
    args = ()
    if email is not None:
        sql, args = sql + " WHERE email = %s", (email,)
    return [_row(DEVICE, r) for r in c.all(sql + " ORDER BY id", args)]


def device(c, device_id):
    return _row(DEVICE, c.one(f"SELECT {', '.join(DEVICE)} FROM notify_device WHERE id = %s", (device_id,)))


def device_at(c, endpoint):
    return _row(DEVICE, c.one(f"SELECT {', '.join(DEVICE)} FROM notify_device WHERE endpoint = %s", (endpoint,)))


def put_device(c, row, now):
    """The device turned on (a device already on for that address, the same person's, takes the new keys). Its id, or None
    when that address is another person's device (it is never taken over)."""
    got = c.one("INSERT INTO notify_device (email, endpoint, p256dh, auth, vapid_key, site, label, created_at) "
                 "VALUES (%s, %s, %s, %s, %s, %s, %s, %s) ON CONFLICT (endpoint) DO UPDATE SET email = EXCLUDED.email, "
                 "p256dh = EXCLUDED.p256dh, auth = EXCLUDED.auth, vapid_key = EXCLUDED.vapid_key, site = EXCLUDED.site, "
                 "label = EXCLUDED.label, created_at = EXCLUDED.created_at WHERE notify_device.email = EXCLUDED.email RETURNING id",
                 (row["email"], row["endpoint"], row["p256dh"], row["auth"], row["vapid_key"], row["site"], row["label"], now))
    return got[0] if got else None


def remove_device(c, device_id, email=None):
    """The device gone (only this person's, when email is given): True if there was one."""
    if email is None:
        return c.one("DELETE FROM notify_device WHERE id = %s RETURNING id", (device_id,)) is not None
    return c.one("DELETE FROM notify_device WHERE id = %s AND email = %s RETURNING id", (device_id, email)) is not None


def remove_devices_of(c, email):
    """Every device of a person gone (Log out on the last one, or the person switched off). How many."""
    return len(c.all("DELETE FROM notify_device WHERE email = %s RETURNING id", (email,)))


def sent_ok(c, device_id, now):
    c.run("UPDATE notify_device SET last_sent_at = %s WHERE id = %s", (now, device_id))


def start_test(c, device_id, token, now, every):
    """Send a test begun for this device, at most once per `every` seconds: True if this call may send."""
    return c.one("UPDATE notify_device SET test_at = %s, test_token = %s, test_result = NULL, test_detail = NULL WHERE id = %s "
                 "AND (test_at IS NULL OR test_at <= %s) RETURNING id", (now, token, device_id, now - every)) is not None


def test_result(c, device_id, token, result, detail=""):
    """What the push service said of a test (refused | taken); a later 'shown' from the device is never overwritten."""
    c.run("UPDATE notify_device SET test_result = %s, test_detail = %s WHERE id = %s AND test_token = %s "
          "AND (test_result IS NULL OR test_result <> 'shown')", (result, detail, device_id, token))


def test_shown(c, token, email):
    """The device showed the test (its service worker said so): True if the token is a test of this person's."""
    return c.one("UPDATE notify_device SET test_result = 'shown' WHERE test_token = %s AND email = %s RETURNING id",
                 (token, email)) is not None


def test_of(c, token, email):
    r = c.one("SELECT id, test_result, test_detail, test_at FROM notify_device WHERE test_token = %s AND email = %s", (token, email))
    return {"device_id": r[0], "result": r[1], "detail": r[2], "at": r[3]} if r else None


# ------------------------------------------------------------------ choices
def picks(c, email):
    r = c.one("SELECT picks FROM notify_choice WHERE email = %s", (email,))
    return json.loads(r[0]) if r else None


def set_picks(c, email, values, now):
    c.run("INSERT INTO notify_choice (email, picks, changed_at) VALUES (%s, %s, %s) ON CONFLICT (email) DO UPDATE SET "
          "picks = EXCLUDED.picks, changed_at = EXCLUDED.changed_at", (email, json.dumps(values), now))


# ------------------------------------------------------------------ the morning's claims and messages
def claim(c, name, device_id, day, now):
    """The morning's message for this device claimed: True if this call did (nobody had)."""
    return c.one("INSERT INTO notify_claim (claim, device_id, day, claimed_at, state) VALUES (%s, %s, %s, %s, 'claimed') "
                 "ON CONFLICT (claim) DO NOTHING RETURNING claim", (name, device_id, day, now)) is not None


def inherit_claims(c, old_id, new_id):
    """A device that replaces another (subscribed again) takes over its claims, each under its own name ("yarn-alert-<day>-",
    "fx-alert-<day>-", "yarn-move-<version>-" and the new device's id): the same message is never sent twice."""
    c.run("INSERT INTO notify_claim (claim, device_id, day, claimed_at, state, status, detail) SELECT regexp_replace(claim, '-[0-9]+$', '') || '-' || %s, %s, "
          "day, claimed_at, state, status, detail FROM notify_claim WHERE device_id = %s ON CONFLICT (claim) DO NOTHING",
          (str(new_id), new_id, old_id))


def free_stale(c, day, before):
    """Claims of this morning still 'claimed' since before `before` (the app stopped between claiming and sending): freed."""
    return len(c.all("DELETE FROM notify_claim WHERE day = %s AND state = 'claimed' AND claimed_at < %s RETURNING claim", (day, before)))


def sending(c, name, claimed_at):
    """The claim marked 'sending', committed before the message goes out: from here it is never freed as stale (a copy of
    the app that stops while sending loses at most that message, never sends it twice).
    True if this call marked it (it was still this run's 'claimed' claim); False: it was freed and taken by another run
    meanwhile, so this one must not send."""
    return c.one("UPDATE notify_claim SET state = 'sending' WHERE claim = %s AND state = 'claimed' AND claimed_at = %s RETURNING claim",
                 (name, claimed_at)) is not None


def free_claim(c, name):
    """The claim gone, for the next run: only after the push service said 'not now' or nothing was sent."""
    c.run("DELETE FROM notify_claim WHERE claim = %s AND state IN ('claimed', 'sending')", (name,))


def settle_claim(c, name, state, status=None, detail=""):
    c.run("UPDATE notify_claim SET state = %s, status = %s, detail = %s WHERE claim = %s", (state, status, (detail or "")[:300], name))


def claims(c, day):
    return {r[0]: {"device_id": r[1], "state": r[2], "status": r[3]}
            for r in c.all("SELECT claim, device_id, state, status FROM notify_claim WHERE day = %s", (day,))}


def clean(c, before_day):
    """Claims of days long gone, and messages older than the latest per person that are past `before_day`."""
    c.run("DELETE FROM notify_claim WHERE day < %s", (before_day,))
    c.run("DELETE FROM notify_morning m WHERE day < %s AND EXISTS (SELECT 1 FROM notify_morning n WHERE n.email = m.email AND n.day > m.day)",
          (before_day,))


def morning(c, email, day):
    r = c.one("SELECT figures, title, body FROM notify_morning WHERE email = %s AND day = %s", (email, day))
    return {"figures": json.loads(r[0]), "title": r[1], "body": r[2]} if r else None


def last_morning_before(c, email, day):
    r = c.one("SELECT day, figures FROM notify_morning WHERE email = %s AND day < %s ORDER BY day DESC LIMIT 1", (email, day))
    return {"day": r[0], "figures": json.loads(r[1])} if r else None


def keep_morning(c, email, day, figures, title, body, now):
    c.run("INSERT INTO notify_morning (email, day, figures, title, body, sent_at) VALUES (%s, %s, %s, %s, %s, %s) "
          "ON CONFLICT (email, day) DO NOTHING", (email, day, json.dumps(figures), title, body, now))
