-- RightPrice database, stage 6 of the rebuild (29 Nov 2026): yarn price prediction, a year ahead, for budgeting.
--
-- GP's decision, 29 Nov 2026: yarn prices monthly from 2010 where they exist, each kept with its source; a comparison of
-- models backtested on months they never saw, a model used for a yarn only where it is clearly better than "price stays
-- as today"; fabric costs worked out from the predicted yarn prices for a chosen month (a budget view). A forecast
-- never changes a rate or a verdict: the rate master's yarn rates stay the source of today's should-cost.
-- Same words as 001: @ID@ @REAL@ are filled in by store.py for PostgreSQL or SQLite.

-- every monthly figure kept: a public source's (once a person has looked at it and kept it), our mills' prices and a
-- price site's (typed or brought in). A replaced or removed figure is kept, marked.
CREATE TABLE yarn_point (
    id           @ID@,
    series       TEXT NOT NULL,               -- 'wpi.cotton_yarn', 'mkt.<count, kind, spinner>', 'mills.Cotton 40S', 'site.<site>.Cotton 40S'
    month        TEXT NOT NULL,               -- 'YYYY-MM'
    value        @REAL@ NOT NULL,             -- in the unit below (the month's average where the source gives more than one)
    unit         TEXT NOT NULL,               -- Rs/kg, Rs/candy, Rs/quintal, index, US$ /kg ...
    source       TEXT NOT NULL,               -- worldbank | wpi | txc_note | txc_lint | cai | market_file | rate_master_cotton | mills | site
    fetch_id     INTEGER,                     -- the reading it was kept from (yarn_fetch), for a public source
    detail       TEXT NOT NULL DEFAULT '{}',  -- JSON: the values averaged, the base, the mill, the note typed
    entered_by   TEXT NOT NULL DEFAULT '',
    entered_at   TEXT NOT NULL,
    removed_at   TEXT,
    removed_by   TEXT,
    removed_why  TEXT                         -- replaced | removed
);
CREATE INDEX yarn_point_series ON yarn_point (series, month);

-- what each series is (its label, unit, fibre, whether it is a price, an index or a driver), from the reading that
-- last kept it
CREATE TABLE yarn_series (
    series       TEXT PRIMARY KEY,
    source       TEXT NOT NULL,
    meta         TEXT NOT NULL DEFAULT '{}'
);

-- a source read (from the web or the copy saved with the code) into a review table; nothing is kept until a person
-- keeps it
CREATE TABLE yarn_fetch (
    id           @ID@,
    source       TEXT NOT NULL,
    how          TEXT NOT NULL,               -- web | saved copy | the server's own data
    status       TEXT NOT NULL,               -- reading | review | kept | discarded | failed
    asked_by     TEXT NOT NULL DEFAULT '',
    asked_at     TEXT NOT NULL,
    beat_at      TEXT,                        -- the reading's sign of life
    progress     TEXT NOT NULL DEFAULT '',
    finished_at  TEXT,
    result       TEXT NOT NULL DEFAULT '{}',  -- JSON: the points read, the series' labels, where from
    error        TEXT,
    decided_by   TEXT,
    decided_at   TEXT
);

-- a training of the forecast: when, on data through which month, its backtest and its forecasts
CREATE TABLE yarn_forecast_run (
    id           @ID@,
    status       TEXT NOT NULL,               -- training | done | failed
    why          TEXT NOT NULL DEFAULT '',    -- asked for | new data
    asked_by     TEXT NOT NULL DEFAULT '',
    started_at   TEXT NOT NULL,
    beat_at      TEXT,
    progress     TEXT NOT NULL DEFAULT '',
    finished_at  TEXT,
    data_through TEXT,                        -- the latest month of any series it was trained on
    data_key     TEXT NOT NULL DEFAULT '',    -- what the data was (its version), so a page can say the forecast is out of date
    settings     TEXT NOT NULL DEFAULT '{}',  -- JSON: the sources on, the scope per fibre
    result       TEXT NOT NULL DEFAULT '{}',  -- JSON: every series' backtest (each model against the baseline) and forecast
    error        TEXT
);

-- the stage 6 settings: each source's on/off switch, the scope of each fibre, the price sites; and their record
CREATE TABLE yarn_setting (
    name         TEXT PRIMARY KEY,
    value        TEXT NOT NULL,               -- JSON
    changed_by   TEXT NOT NULL DEFAULT '',
    changed_at   TEXT NOT NULL
);
CREATE TABLE yarn_setting_log (
    id           @ID@,
    name         TEXT NOT NULL,
    old_value    TEXT,
    new_value    TEXT NOT NULL,
    changed_by   TEXT NOT NULL DEFAULT '',
    changed_at   TEXT NOT NULL
);

INSERT INTO store_state (kind, version) VALUES ('yarndata', 0);
INSERT INTO store_state (kind, version) VALUES ('forecast', 0);
