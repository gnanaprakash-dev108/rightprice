-- RightPrice database: messages between the people on Users and roles (GP, 18 Dec 2026; BE-Messages, written by
-- data_messages.py and decided by rules/messages.py).
--
-- message: one message, from one person (their e-mail, lower case), with its words, at most one table (its cells as JSON),
-- to the people it names, or to everyone (an Admin's alone), and on a Right cost line or not (the line's quote id,
-- calc_row.quote_id). A reply keeps the message it answers (reply_to; a deleted one leaves it empty). Applied: an Admin saved
-- its table's yarn prices to Yarn prices (who, when, how many, the rate version written).
-- message_to: each person a message is delivered to, with when they read it (empty: not read yet).
-- message_applied: each month a message's yarn prices were applied to (once a month: a second Apply to it is refused).
--
-- Delete forever of a message takes its rows; of a line, its messages; of a person, the rows delivering to them.
-- Additive and safe on the live database: three new tables, nothing else changed.
-- Applied once, at start, by store.py (no semicolon or double dash inside a string below: the file is split on them).

CREATE TABLE IF NOT EXISTS message (
    id              @ID@,
    sender          TEXT NOT NULL,
    everyone        INTEGER NOT NULL DEFAULT 0,
    line_id         TEXT,
    body            TEXT NOT NULL DEFAULT '',
    cells           TEXT,
    table_rows      INTEGER NOT NULL DEFAULT 0,
    table_cols      INTEGER NOT NULL DEFAULT 0,
    reply_to        BIGINT REFERENCES message (id) ON DELETE SET NULL,
    sent_at         TEXT NOT NULL,
    applied_by      TEXT,
    applied_at      TEXT,
    applied_count   INTEGER,
    applied_version BIGINT
);
CREATE INDEX IF NOT EXISTS message_sender ON message (sender, id);
CREATE INDEX IF NOT EXISTS message_line ON message (line_id, id);

CREATE TABLE IF NOT EXISTS message_to (
    message_id      BIGINT NOT NULL REFERENCES message (id) ON DELETE CASCADE,
    email           TEXT NOT NULL,
    read_at         TEXT,
    PRIMARY KEY (message_id, email)
);
CREATE INDEX IF NOT EXISTS message_to_email ON message_to (email, message_id);

CREATE TABLE IF NOT EXISTS message_applied (
    message_id      BIGINT NOT NULL REFERENCES message (id) ON DELETE CASCADE,
    month           TEXT NOT NULL,
    applied_by      TEXT NOT NULL,
    applied_at      TEXT NOT NULL,
    applied_count   INTEGER NOT NULL DEFAULT 0,
    applied_version BIGINT,
    PRIMARY KEY (message_id, month)
);
