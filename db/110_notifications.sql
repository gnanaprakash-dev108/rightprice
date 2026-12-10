-- RightPrice database: notifications, first the yarn prices at 7 AM (BE-Notifications and DB-Notifications, IA v3 part I,
-- 9 Dec 2026). Web Push inside the app: the server's own VAPID key, each device that turned it on, each person's choice
-- of figures, each morning's claim per device (never two), and the figures each person's last morning message carried.
--
-- Times are seconds since 1970 (UTC). Written by data_notify.py, decided by rules/notify.py. Idempotent (IF NOT EXISTS)
-- and safe on the live database: new tables only. Nothing here is copied out to files or back in (a database begun from
-- files has no device: each turns on again).

-- the server's VAPID key pair (one row, id 1): the public half as the browsers use it, the private half sealed with a key
-- kept in the app's data folder (RIGHTPRICE_DATA), never here. A pair that cannot be unsealed is replaced by a new one.
CREATE TABLE IF NOT EXISTS notify_key (
    id              INTEGER PRIMARY KEY,            -- always 1
    public_key      TEXT NOT NULL,                  -- base64url, the 65-byte P-256 point (applicationServerKey)
    private_sealed  TEXT NOT NULL,                  -- AES-GCM with the data folder's key: nonce and sealed bytes, base64url
    created_at      @REAL@ NOT NULL
);

-- a device (a browser, or the home-screen app) that turned the 7 AM yarn prices on: removed for good by Turn off, a 404 or
-- 410 from its push service, Log out, or its person switched off
CREATE TABLE IF NOT EXISTS notify_device (
    id              @ID@,
    email           TEXT NOT NULL,                  -- the person (Microsoft sign-in), '' while sign-in is off
    endpoint        TEXT NOT NULL UNIQUE,           -- the push service's address for this device
    p256dh          TEXT NOT NULL,                  -- the device's key, base64url
    auth            TEXT NOT NULL,                  -- its auth secret, base64url
    vapid_key       TEXT NOT NULL,                  -- the server's public key it subscribed with
    site            TEXT NOT NULL DEFAULT '',       -- the site's address it turned on from (the VAPID contact)
    label           TEXT NOT NULL DEFAULT '',       -- "Safari on iPhone"
    created_at      @REAL@ NOT NULL,
    last_sent_at    @REAL@,                         -- the push service last took a message for it
    test_at         @REAL@,                         -- the last Send a test (one per 10 seconds)
    test_token      TEXT,
    test_result     TEXT,                           -- refused | taken | shown
    test_detail     TEXT
);
CREATE INDEX IF NOT EXISTS notify_device_email ON notify_device (email);

-- each person's choice of figures (none: the defaults): a JSON list of "yarn:<Yarn key>", "cotton:Shankar-6", "fx:<code>"
CREATE TABLE IF NOT EXISTS notify_choice (
    email           TEXT PRIMARY KEY,
    picks           TEXT NOT NULL,
    changed_at      @REAL@ NOT NULL
);

-- one morning's message for one device, claimed before it is sent ("yarn-alert-<date>-<device>"): the first to write the
-- row sends it, so two copies of the app running at once never send twice. A refusal for now (429, 5xx) or a network
-- error before sending deletes it for the next run; sent, timed out after sending, or refused for good, it stays. It is
-- marked 'sending' (committed) before the message goes out: only a row still 'claimed' after 10 minutes is freed, so a
-- copy of the app that stops while sending loses at most that message, never sends it twice.
CREATE TABLE IF NOT EXISTS notify_claim (
    claim           TEXT PRIMARY KEY,
    device_id       BIGINT NOT NULL,
    day             TEXT NOT NULL,                  -- India's date, YYYY-MM-DD
    claimed_at      @REAL@ NOT NULL,
    state           TEXT NOT NULL,                  -- claimed | sending | sent | unknown (no answer after sending) | refused
    status          INTEGER,
    detail          TEXT
);
CREATE INDEX IF NOT EXISTS notify_claim_day ON notify_claim (day);

-- the figures a person's morning message carried, kept when the push service took it (the (+2) compares with the latest)
CREATE TABLE IF NOT EXISTS notify_morning (
    email           TEXT NOT NULL,
    day             TEXT NOT NULL,                  -- India's date, YYYY-MM-DD
    figures         TEXT NOT NULL,                  -- JSON {pick: value}
    title           TEXT NOT NULL,
    body            TEXT NOT NULL,
    sent_at         @REAL@ NOT NULL,
    PRIMARY KEY (email, day)
);
