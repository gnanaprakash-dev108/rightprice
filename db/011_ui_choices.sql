-- RightPrice database, UI package D (30 Nov 2026): choices made on the screens about how Create cost asks, never about a
-- rate. Two areas today (rules/choices.py):
--   weave   a near-duplicate pair of weave names: kept separate, or merged (which name Create cost's drop-down shows;
--           the rate master's weave list itself is never changed)
--   limit   Create cost's range for a typed figure (EPI, PPI, width, ...): its lowest and highest
-- Every decision is a row with who and when; the one in force is the latest not undone, and an undo marks it, so the
-- record stays whole. On the files the same rows are kept in ui_choices.json, and copied in with the other files.
-- Same words as 001: @ID@ is filled in by store.py for PostgreSQL or SQLite.

CREATE TABLE ui_choice (
    id          @ID@,
    area        TEXT NOT NULL,               -- weave | limit
    key         TEXT NOT NULL,               -- the pair ('Ribstop|Ripstop', names sorted) or the field ('EPI')
    value       TEXT NOT NULL,               -- JSON: {"decision": "merge", "keep": "Ripstop"} or {"lo": 20, "hi": 400}
    decided_by  TEXT NOT NULL DEFAULT '',
    decided_at  TEXT NOT NULL,
    undone_at   TEXT,
    undone_by   TEXT
);
CREATE INDEX ui_choice_key ON ui_choice (area, key);

INSERT INTO store_state (kind, version) VALUES ('choices', 0);
