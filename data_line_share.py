"""Right cost lines shared to look at (db/200_line_share.sql, GP 17 Dec 2026): only SQL; what it means is rules/line_share.py
and rules/rightcost.py (Viewer.shared). Every function takes the cursor of a transaction opened with store.get().tx().
Written under the "users" kind (who may see what): its version moves with each change, so each viewer's shared lines are
read again (rules/rightcost.py shared_of)."""
import store

KIND = "users"


def every(c):
    """[(line_id, email, shared_by, shared_at)] of every share, the oldest first."""
    return [tuple(r) for r in c.all("SELECT line_id, email, shared_by, shared_at FROM line_share ORDER BY shared_at, line_id, email")]


def of_lines(c, ids):
    """[(line_id, email, shared_by, shared_at)] of these lines."""
    ids = sorted({str(i) for i in ids})
    if not ids:
        return []
    return [tuple(r) for r in c.all(f"SELECT line_id, email, shared_by, shared_at FROM line_share WHERE line_id IN {store._in(len(ids))} "
                                    "ORDER BY line_id, email", ids)]


def add(c, ids, emails, by, at):
    """Each line shared with each person (a pair already shared is left as it was). Returns the pairs added."""
    added = []
    for i in sorted({str(x) for x in ids}):
        for e in sorted({str(x).lower() for x in emails}):
            n = c.run("INSERT INTO line_share (line_id, email, shared_by, shared_at) VALUES (%s, %s, %s, %s) "
                      "ON CONFLICT (line_id, email) DO NOTHING", (i, e, by, at)).rowcount
            if n:
                added.append((i, e))
    return added


def remove(c, ids, emails):
    """These lines no longer shared with these people. Returns the pairs taken away."""
    ids, emails = sorted({str(x) for x in ids}), sorted({str(x).lower() for x in emails})
    if not ids or not emails:
        return []
    return [tuple(r) for r in c.all(f"DELETE FROM line_share WHERE line_id IN {store._in(len(ids))} AND email IN {store._in(len(emails))} "
                                    "RETURNING line_id, email", ids + emails)]


def drop_lines(c, ids):
    """Every share of these lines (Delete forever of the lines)."""
    ids = sorted({str(i) for i in ids})
    return c.run(f"DELETE FROM line_share WHERE line_id IN {store._in(len(ids))}", ids).rowcount if ids else 0


def drop_people(c, emails):
    """Every share with these people (Delete forever of the people)."""
    emails = sorted({str(e).lower() for e in emails})
    return c.run(f"DELETE FROM line_share WHERE email IN {store._in(len(emails))}", emails).rowcount if emails else 0
