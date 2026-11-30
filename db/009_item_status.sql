-- RightPrice database: each fabric's Status and Remarks in Right cost, kept on the server (UI review of 30 Nov 2026).
--
-- Applied once, at start, by store.py (see 001_files_moved_in.sql for the @...@ words). Read and written by store.py
-- (read_items, change_items); the rules (which statuses, how long a remark, a browser's own values moved in once) are in
-- rules/items.py. Until now Status and Remarks were kept in each person's browser only, while the negotiation steps
-- beside them were kept on the server: everyone now sees the same, with who changed it and when. On the files store the
-- same is kept in item_status.json beside the other files, and copied in with them.
-- Times are kept as text in ISO form (2026-11-30T15:02:11), as in the other tables.

-- the version counter (store.KINDS 'items'): writers of it wait for each other
INSERT INTO store_state (kind, version) VALUES ('items', 0);

-- each fabric's status and remarks as they are now: one row per Right cost row ("Purchase orders|<code>" or
-- "Fabric list|<row id>", the key the tracker uses too)
CREATE TABLE item_status (
    key         TEXT PRIMARY KEY,
    status      TEXT NOT NULL DEFAULT '',         -- Not started | To negotiate | In negotiation | Agreed | Dropped ('' none set)
    remarks     TEXT NOT NULL DEFAULT '',
    changed_at  TEXT NOT NULL,
    changed_by  TEXT NOT NULL DEFAULT ''
);

-- every change, only added to: what it became, who, when, and how (typed on a page, or moved in from a browser)
CREATE TABLE item_status_change (
    id          @ID@,
    key         TEXT NOT NULL,
    status      TEXT NOT NULL DEFAULT '',
    remarks     TEXT NOT NULL DEFAULT '',
    at          TEXT NOT NULL,
    by_whom     TEXT NOT NULL DEFAULT '',
    how         TEXT NOT NULL DEFAULT 'typed'     -- typed | moved from a browser | copied in from item_status.json
);
CREATE INDEX item_status_change_key ON item_status_change (key, id);
