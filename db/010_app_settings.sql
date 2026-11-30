-- RightPrice database: the app's own settings that are not rates (GP's decision of 30 Nov 2026: the thresholds of
-- Right cost's "Tool unsure" flag are settings, changed by an admin or a rates editor on Prices > Calculation settings).
--
-- Applied once, at start, by store.py (see 001_files_moved_in.sql for the @...@ words). Read and written by store.py
-- (read_settings, read_setting_log, change_settings); which settings there are, their defaults and their limits are in
-- rules/app_settings.py. A setting never set holds no row: its default applies. On the files store the same is kept in
-- app_settings.json beside the other files, and copied in with them. Times are kept as text in ISO form.

-- the version counter (store.KINDS 'settings'): writers of it wait for each other
INSERT INTO store_state (kind, version) VALUES ('settings', 0);

-- each setting as it is now (its value as JSON text), who set it and when
CREATE TABLE app_setting (
    name        TEXT PRIMARY KEY,
    value       TEXT NOT NULL,
    changed_at  TEXT NOT NULL,
    changed_by  TEXT NOT NULL DEFAULT ''
);

-- every change, only added to: what it was, what it became, who, when
CREATE TABLE app_setting_change (
    id          @ID@,
    name        TEXT NOT NULL,
    old_value   TEXT,
    new_value   TEXT NOT NULL,
    at          TEXT NOT NULL,
    by_whom     TEXT NOT NULL DEFAULT ''
);
