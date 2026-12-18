"""Messages between the people on Users and roles (db/220_messages.sql, GP 18 Dec 2026): only SQL; what it means is
rules/messages.py. Every function takes the cursor of a transaction opened with store.get().tx(); writes are made under KIND,
which takes no lock of a kind and moves no version (store.LOCKS_WITH: no page's figures rest on these rows)."""
import store

KIND = "messages"
COLS = ["id", "sender", "everyone", "line_id", "body", "cells", "table_rows", "table_cols", "reply_to", "sent_at",
        "applied_by", "applied_at", "applied_count", "applied_version"]
_SEL = "SELECT " + ", ".join("m." + x for x in COLS) + " FROM message m"


def _row(r):
    d = dict(zip(COLS, r))
    d["everyone"] = bool(d["everyone"])
    return d


def add(c, sender, everyone, line_id, body, cells, rows, cols, reply_to, at):
    """A new message; its id."""
    return int(c.one("INSERT INTO message (sender, everyone, line_id, body, cells, table_rows, table_cols, reply_to, sent_at) "
                     "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id",
                     (sender, int(bool(everyone)), line_id, body, cells, int(rows), int(cols), reply_to, at))[0])


def add_to(c, message_id, emails):
    """The message delivered to each of these people (not read yet)."""
    c.many("INSERT INTO message_to (message_id, email) VALUES (%s, %s) ON CONFLICT DO NOTHING",
           [(int(message_id), str(e).lower()) for e in sorted(set(emails))])


def get(c, ids):
    """{id: message} of these ids (those still there)."""
    ids = sorted({int(i) for i in ids})
    if not ids:
        return {}
    return {d["id"]: d for d in (_row(r) for r in c.all(f"{_SEL} WHERE m.id IN {store._in(len(ids))}", ids))}


def to_of(c, ids):
    """{id: [(email, read_at)]} of the people each message is delivered to."""
    ids = sorted({int(i) for i in ids})
    out = {i: [] for i in ids}
    if ids:
        for mid, email, read_at in c.all(f"SELECT message_id, email, read_at FROM message_to WHERE message_id IN {store._in(len(ids))} "
                                         "ORDER BY message_id, email", ids):
            out[int(mid)].append((email, read_at))
    return out


def inbox(c, email, before=None, limit=50):
    """The messages delivered to this person, the newest first, below id `before`; limit + 1 asked (the caller says "more")."""
    args = [email] + ([int(before)] if before else []) + [int(limit) + 1]
    return [_row(r) for r in c.all(f"{_SEL} JOIN message_to t ON t.message_id = m.id WHERE t.email = %s"
                                   + (" AND m.id < %s" if before else "") + " ORDER BY m.id DESC LIMIT %s", args)]


def sent(c, email, before=None, limit=50):
    """The messages this person sent, the newest first, below id `before`; limit + 1 asked."""
    args = [email] + ([int(before)] if before else []) + [int(limit) + 1]
    return [_row(r) for r in c.all(f"{_SEL} WHERE m.sender = %s" + (" AND m.id < %s" if before else "")
                                   + " ORDER BY m.id DESC LIMIT %s", args)]


def on_line(c, line_id, limit=200):
    """The messages on a Right cost line, the newest first."""
    return [_row(r) for r in c.all(f"{_SEL} WHERE m.line_id = %s ORDER BY m.id DESC LIMIT %s", (str(line_id), int(limit)))]


def unread(c, email):
    return int(c.one("SELECT count(*) FROM message_to WHERE email = %s AND read_at IS NULL", (email,))[0])


def mark_read(c, email, ids, at):
    """These messages read by this person (those delivered to them and not read yet)."""
    ids = sorted({int(i) for i in ids})
    if not ids:
        return 0
    return c.run(f"UPDATE message_to SET read_at = %s WHERE email = %s AND read_at IS NULL AND message_id IN {store._in(len(ids))}",
                 [at, email] + ids).rowcount


def set_applied(c, message_id, by, at, count, version):
    c.run("UPDATE message SET applied_by = %s, applied_at = %s, applied_count = %s, applied_version = %s WHERE id = %s",
          (by, at, int(count), version, int(message_id)))


def applied_to(c, message_id, month):
    """(who, when) applied this message's yarn prices to this month; None when not yet."""
    r = c.one("SELECT applied_by, applied_at FROM message_applied WHERE message_id = %s AND month = %s", (int(message_id), str(month)))
    return (r[0], r[1]) if r else None


def add_applied(c, message_id, month, by, at, count, version):
    """This message applied to this month (one row a month); False when it was already (the row is there)."""
    return c.run("INSERT INTO message_applied (message_id, month, applied_by, applied_at, applied_count, applied_version) "
                 "VALUES (%s, %s, %s, %s, %s, %s) ON CONFLICT DO NOTHING",
                 (int(message_id), str(month), by, at, int(count), version)).rowcount == 1


def unread_on_lines(c, email):
    """[(id, line id)] of the messages on a Right cost line delivered to this person and not read yet."""
    return [(int(i), str(lid)) for i, lid in c.all("SELECT m.id, m.line_id FROM message_to t JOIN message m ON m.id = t.message_id "
                                                   "WHERE t.email = %s AND t.read_at IS NULL AND m.line_id IS NOT NULL", (email,))]


def delete(c, ids):
    """These messages and their deliveries, for good. Returns how many messages went."""
    ids = sorted({int(i) for i in ids})
    return c.run(f"DELETE FROM message WHERE id IN {store._in(len(ids))}", ids).rowcount if ids else 0


def drop_lines(c, ids):
    """Every message on these Right cost lines (Delete forever of the lines)."""
    ids = sorted({str(i) for i in ids})
    return c.run(f"DELETE FROM message WHERE line_id IN {store._in(len(ids))}", ids).rowcount if ids else 0


def drop_people(c, emails):
    """Every delivery to these people (Delete forever of the people); what they sent stays."""
    emails = sorted({str(e).lower() for e in emails})
    return c.run(f"DELETE FROM message_to WHERE email IN {store._in(len(emails))}", emails).rowcount if emails else 0
