-- RightPrice database: Claude's own sign-in to RightPrice (BE-Connect, 8 Dec 2026; MailHub's M14 design, ported).
--
-- RightPrice is its own OAuth 2.1 sign-in for /mcp: a person on Users and roles allows Claude on the "Allow Claude?" page,
-- and Claude then works as that person, with their role. One allowing is one connection (claude_grant), with its codes and
-- tokens. Tokens and codes are kept only as SHA-256 hashes, never as they are given out. Nothing here is copied out to
-- files or back in (a database begun from files has no connection: each person allows Claude again).
--
-- Times are seconds since 1970 (UTC), as the expiry checks use them. Written by data_connect.py, decided by
-- rules/connector.py. Idempotent (IF NOT EXISTS) and safe on the live database: new tables only.

-- an "Allow Claude?" page shown and not yet answered (at most 10 minutes): who it was shown to, and what Claude asked
CREATE TABLE IF NOT EXISTS claude_request (
    id              TEXT PRIMARY KEY,               -- 32 hex characters: 128 random bits
    email           TEXT NOT NULL,                  -- the person the page was shown to (Microsoft sign-in)
    client_id       TEXT NOT NULL,                  -- Claude's client document's address (CIMD)
    client_label    TEXT NOT NULL,                  -- "Claude", "Claude Code"
    redirect_uri    TEXT NOT NULL,
    loopback        INTEGER NOT NULL DEFAULT 0,     -- 1: back to a program on the person's own computer (Claude Code)
    state           TEXT,
    code_challenge  TEXT NOT NULL,                  -- PKCE S256
    resource        TEXT NOT NULL,                  -- this site's /mcp address
    csrf_hash       TEXT NOT NULL,                  -- the page's form key, hashed
    created_at      @REAL@ NOT NULL
);

-- one allowing = one connection: what the person allowed, when, and until when; withdrawn, never deleted
CREATE TABLE IF NOT EXISTS claude_grant (
    id              @ID@,
    email           TEXT NOT NULL,                  -- the person Claude works as
    client_id       TEXT NOT NULL,
    client_label    TEXT NOT NULL,
    redirect_host   TEXT NOT NULL DEFAULT '',       -- where the page sent the person back: claude.ai, or localhost
    loopback        INTEGER NOT NULL DEFAULT 0,
    device          TEXT NOT NULL DEFAULT '',       -- the browser it was allowed in ("Chrome on Windows")
    created_at      @REAL@ NOT NULL,
    consent_until   @REAL@ NOT NULL,                -- at most 180 days after the allowing
    last_used_at    @REAL@,
    revoked_at      @REAL@,
    revoked_why     TEXT,                           -- withdrawn | revoked by Claude | code used twice | token used twice
    revoked_by      TEXT
);
CREATE INDEX IF NOT EXISTS claude_grant_email ON claude_grant (email);

-- a sign-in code, given to Claude once the person allows it: good for 60 seconds, once
CREATE TABLE IF NOT EXISTS claude_code (
    code_hash       TEXT PRIMARY KEY,
    grant_id        BIGINT NOT NULL REFERENCES claude_grant (id),
    client_id       TEXT NOT NULL,
    redirect_uri    TEXT NOT NULL,
    code_challenge  TEXT NOT NULL,
    resource        TEXT NOT NULL,
    created_at      @REAL@ NOT NULL,
    used_at         @REAL@
);

-- Claude's access tokens (an hour) and refresh tokens (30 days from their last use, at most the connection's end); a
-- refresh token is used once: it is replaced, and the pair that replaced it is kept for a minute, locked with the old
-- token itself, so a second ask with it in that minute gets the same pair (successor)
CREATE TABLE IF NOT EXISTS claude_token (
    token_hash      TEXT PRIMARY KEY,
    kind            TEXT NOT NULL,                  -- access | refresh
    grant_id        BIGINT NOT NULL REFERENCES claude_grant (id),
    client_id       TEXT NOT NULL,
    resource        TEXT NOT NULL,
    created_at      @REAL@ NOT NULL,
    expires_at      @REAL@ NOT NULL,
    rotated_at      @REAL@,
    grace_until     @REAL@,
    successor       TEXT,
    revoked_at      @REAL@
);
CREATE INDEX IF NOT EXISTS claude_token_grant ON claude_token (grant_id);
