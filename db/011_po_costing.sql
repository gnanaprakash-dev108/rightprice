-- RightPrice database: the brain (part F1, GP's decision of 1 Dec 2026). Every fabric code bought on a line that counts in
-- prices (a domestic bulk order in rupees per metre, priced; letters of intent, stock transfers, imports and per-kg lines
-- stay apart) in the last 12 months is costed once, on the yarn rates of its order month, by a background job
-- (rules/brain.py), and kept here. Right cost's verdicts, the supplier pages, Purchases > Supplier, the Dashboard and the
-- fit by fabric type are read from these rows; nothing here is typed by a person, and every row can be worked out again
-- from the purchase history, the Fab library and the rates (a lost row is only costed again).
--
-- Applied once, at start, by store.py (see 001_files_moved_in.sql for the @...@ words). The SQL is in data_po_costing.py.

-- the version counter (store.KINDS 'costings'): moves once at the end of each run of the job, so the pages work their
-- figures out again once, from a complete set
INSERT INTO store_state (kind, version) VALUES ('costings', 0);

-- one costing for every distinct set of costing choices and order month on the rates in force: fabrics of one construction
-- costed on the same month share it (each is costed once)
CREATE TABLE po_cost (
    basis      TEXT PRIMARY KEY,        -- SHA-256 of what it rests on: the choices, the order month, today's rates, that month's dated yarn rates
    month      TEXT,                    -- the order month its yarn is costed on (YYYY-MM); empty: today's rates
    choices    TEXT NOT NULL,           -- JSON: the costing choices (construction, route, finish, quantity terms), no code, mill or price
    shown      TEXT,                    -- JSON: the figures a row shows (should-cost, per kg, GSM, cost groups, placeholders, rates of)
    res        TEXT,                    -- JSON: what the negotiation brief reads of the costing (inputs, rates used, cost lines)
    error      TEXT,                    -- why it could not be costed on these rates (a choice no longer on a list)
    costed_at  TEXT NOT NULL
);

-- every fabric code bought in the last 12 months: its costing (or why none), and the verdict on its price paid
CREATE TABLE po_costing (
    fabric_code    TEXT PRIMARY KEY,
    description    TEXT NOT NULL DEFAULT '',    -- the purchase order's short text, the latest received
    supplier       TEXT,                -- the mill most of its metres were bought from, as written
    price          @REAL@,              -- rupees a metre paid: the lines' value over their metres
    metres         @REAL@,
    po_lines       BIGINT,              -- the lines that count
    basis          TEXT,                -- its po_cost; empty: not costed (why in problems)
    problems       TEXT NOT NULL DEFAULT '[]',
    extra          TEXT,                -- JSON: its order month, the PLM pattern, why it is costed with printing
    code_basis     TEXT NOT NULL,       -- the costing's basis, the code's specification and its purchases: written again when one moves
    verdict        TEXT,                -- JSON: the brief's verdict on the price paid (stance, range against should-cost, why unsure)
    verdict_basis  TEXT,                -- what the verdict rests on: the costing, the price, the metres, the fit by fabric type
    at             TEXT NOT NULL
);

-- each run of the job: why it ran, how far it got, how long it took
CREATE TABLE po_costing_run (
    id             @ID@,
    reason         TEXT NOT NULL,       -- what changed: purchases, rates, dated yarn rates, the Fab library, the period ...
    status         TEXT NOT NULL,       -- working | done | failed
    step           TEXT NOT NULL DEFAULT '',
    started_at     TEXT NOT NULL,
    finished_at    TEXT,
    alive_at       TEXT,
    runner         TEXT,
    codes          BIGINT,              -- fabric codes bought in the period
    costs_total    BIGINT,              -- distinct costings they need
    costs_new      BIGINT,              -- of them costed in this run (the rest were kept)
    costs_done     BIGINT,              -- costed so far
    verdicts_new   BIGINT,              -- verdicts worked out in this run
    seconds        @REAL@,
    error          TEXT,
    fit            TEXT,                -- JSON: the fit by fabric type worked out from these costings (the ranges the verdicts rest on)
    inputs         TEXT                 -- what it ran on (the versions of the purchases, the rates and the dated rates; the period)
);
