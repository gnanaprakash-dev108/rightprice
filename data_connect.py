"""Claude's own sign-in to RightPrice (BE-Connect, 8 Dec 2026): the SQL of its tables (db/080_claude_connections.sql).

Nothing here decides anything: rules/connector.py does, and calls these inside one transaction of the database store
(store.get().tx(write=KIND)). Every change that must happen once (a code used, a refresh token turned in, a page answered)
is one statement whose WHERE says what must still hold, so two requests at the same moment cannot both win.
"""
KIND = "claude"         # store.LOCKS_WITH: no lock of a kind and no version moved (no page rests on these rows)

REQUEST = ["id", "email", "client_id", "client_label", "redirect_uri", "loopback", "state", "code_challenge", "resource",
           "csrf_hash", "created_at"]
GRANT = ["id", "email", "client_id", "client_label", "redirect_host", "loopback", "device", "created_at", "consent_until",
         "last_used_at", "revoked_at", "revoked_why", "revoked_by"]
CODE = ["code_hash", "grant_id", "client_id", "redirect_uri", "code_challenge", "resource", "created_at", "used_at"]
TOKEN = ["token_hash", "kind", "grant_id", "client_id", "resource", "created_at", "expires_at", "rotated_at", "grace_until",
         "successor", "revoked_at"]


def _row(cols, r):
    return dict(zip(cols, r)) if r else None


# ------------------------------------------------------------------ an "Allow Claude?" page waiting for an answer
def add_request(c, row):
    c.run(f"INSERT INTO claude_request ({', '.join(REQUEST)}) VALUES ({', '.join(['%s'] * len(REQUEST))})", [row[k] for k in REQUEST])


def request(c, rid, since):
    return _row(REQUEST, c.one(f"SELECT {', '.join(REQUEST)} FROM claude_request WHERE id = %s AND created_at > %s", (rid, since)))


def take_request(c, rid, since):
    """The page's request, gone for good (answered once): None if it was answered already or is too old."""
    return _row(REQUEST, c.one(f"DELETE FROM claude_request WHERE id = %s AND created_at > %s RETURNING {', '.join(REQUEST)}", (rid, since)))


def clean(c, now):
    """What can no longer be used, gone: pages older than an hour, codes older than a day, tokens a week past their end
    (a refresh token is kept that long after it ended, so one presented again is still known)."""
    c.run("DELETE FROM claude_request WHERE created_at < %s", (now - 3600,))
    c.run("DELETE FROM claude_code WHERE created_at < %s", (now - 86400,))
    c.run("DELETE FROM claude_token WHERE expires_at < %s", (now - 7 * 86400,))


# ------------------------------------------------------------------ connections (one allowing each)
def add_grant(c, row):
    cols = [k for k in GRANT if k != "id" and k in row]
    return c.one(f"INSERT INTO claude_grant ({', '.join(cols)}) VALUES ({', '.join(['%s'] * len(cols))}) RETURNING id", [row[k] for k in cols])[0]


def grant(c, gid):
    return _row(GRANT, c.one(f"SELECT {', '.join(GRANT)} FROM claude_grant WHERE id = %s", (gid,)))


def grants(c, email=None, now=None):
    """The connections still in force (not withdrawn, not past their end), newest first: one person's, or everyone's."""
    sql = f"SELECT {', '.join(GRANT)} FROM claude_grant WHERE revoked_at IS NULL AND consent_until > %s"
    args = [now]
    if email is not None:
        sql += " AND email = %s"
        args.append(email)
    return [_row(GRANT, r) for r in c.all(sql + " ORDER BY created_at DESC, id DESC", args)]


def revoke_grant(c, gid, now, why, by=""):
    """Withdraw a connection and every token of it (kept, marked, so a token shown again is known). True if this call did."""
    done = c.one("UPDATE claude_grant SET revoked_at = %s, revoked_why = %s, revoked_by = %s WHERE id = %s AND revoked_at IS NULL "
                 "RETURNING id", (now, why, by, gid))
    c.run("UPDATE claude_token SET revoked_at = %s, successor = NULL WHERE grant_id = %s AND revoked_at IS NULL", (now, gid))
    c.run("UPDATE claude_code SET used_at = %s WHERE grant_id = %s AND used_at IS NULL", (now, gid))
    return done is not None


def used(c, gid, now, every=300):
    """When the connection was last used, written at most every five minutes."""
    c.run("UPDATE claude_grant SET last_used_at = %s WHERE id = %s AND (last_used_at IS NULL OR last_used_at < %s)", (now, gid, now - every))


# ------------------------------------------------------------------ codes
def add_code(c, row):
    c.run(f"INSERT INTO claude_code ({', '.join(CODE)}) VALUES ({', '.join(['%s'] * len(CODE))})", [row.get(k) for k in CODE])


def code(c, code_hash):
    return _row(CODE, c.one(f"SELECT {', '.join(CODE)} FROM claude_code WHERE code_hash = %s", (code_hash,)))


def use_code(c, code_hash, now, since):
    """The code marked used, once: True if this call did (it was unused and young enough)."""
    return c.one("UPDATE claude_code SET used_at = %s WHERE code_hash = %s AND used_at IS NULL AND created_at > %s RETURNING code_hash",
                 (now, code_hash, since)) is not None


# ------------------------------------------------------------------ tokens
def add_tokens(c, rows):
    c.many(f"INSERT INTO claude_token ({', '.join(TOKEN)}) VALUES ({', '.join(['%s'] * len(TOKEN))})", [[r.get(k) for k in TOKEN] for r in rows])


def token(c, token_hash):
    return _row(TOKEN, c.one(f"SELECT {', '.join(TOKEN)} FROM claude_token WHERE token_hash = %s", (token_hash,)))


def rotate(c, token_hash, now, grace_until):
    """A refresh token turned in, once: True if this call did (it was current, not withdrawn, not past its end)."""
    return c.one("UPDATE claude_token SET rotated_at = %s, grace_until = %s WHERE token_hash = %s AND kind = 'refresh' AND rotated_at IS NULL "
                 "AND revoked_at IS NULL AND expires_at > %s RETURNING token_hash", (now, grace_until, token_hash, now)) is not None


def keep_successor(c, token_hash, grant_id, sealed):
    """The pair that replaced this refresh token, sealed, on its row for the grace minute; the connection's older turned-in
    tokens lose theirs now."""
    c.run("UPDATE claude_token SET successor = NULL WHERE grant_id = %s AND kind = 'refresh' AND token_hash <> %s AND successor IS NOT NULL",
          (grant_id, token_hash))
    c.run("UPDATE claude_token SET successor = %s WHERE token_hash = %s", (sealed, token_hash))


def forget_successor(c, token_hash):
    c.run("UPDATE claude_token SET successor = NULL WHERE token_hash = %s", (token_hash,))
