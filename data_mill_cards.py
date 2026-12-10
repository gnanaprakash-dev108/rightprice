"""A rate card per mill (db/090_mill_cards.sql). Only SQL: what a card is, how it is read into a costing and who may change it
is rules/mill_cards.py. Every function takes the cursor of a transaction opened with store.get().tx(); a change is written
under the rates' kind (store.KINDS 'rates'), so every page and the brain read it as a change of rates."""
import json

KIND = "rates"
COLS = "id, mill_key, mill_name, figures, removed, action, chip, reason, rates_version, saved_by, saved_at"


def _row(r):
    d = dict(zip([c.strip() for c in COLS.split(",")], r))
    d["figures"] = json.loads(d["figures"] or "{}")
    d["removed"] = bool(d["removed"])
    d["id"] = int(d["id"])
    return d


def latest(c):
    """{mill key: its newest version} for every mill that ever had a card (a removed one too: its newest version says so)."""
    rows = c.all(f"SELECT {COLS} FROM mill_card_version v WHERE id = (SELECT max(id) FROM mill_card_version w "
                 "WHERE w.mill_key = v.mill_key)")
    return {r[1]: _row(r) for r in rows}


def newest_id(c):
    got = c.one("SELECT max(id) FROM mill_card_version")
    return int(got[0]) if got and got[0] is not None else 0


def versions(c, mill_key, limit=50):
    return [_row(r) for r in c.all(f"SELECT {COLS} FROM mill_card_version WHERE mill_key = %s ORDER BY id DESC LIMIT %s",
                                   (mill_key, int(limit)))]


def count(c, mill_key):
    return int(c.one("SELECT count(*) FROM mill_card_version WHERE mill_key = %s", (mill_key,))[0])


def version(c, vid):
    r = c.one(f"SELECT {COLS} FROM mill_card_version WHERE id = %s", (int(vid),))
    return _row(r) if r else None


def add(c, mill_key, mill_name, figures, removed, action, chip, reason, rates_version, who, at):
    """A new version of a mill's card; its id."""
    c.run("INSERT INTO mill_card_version (mill_key, mill_name, figures, removed, action, chip, reason, rates_version, saved_by, saved_at) "
          "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
          (mill_key, mill_name, json.dumps(figures, sort_keys=True, default=str), bool(removed), action, chip or "", (reason or "")[:900],
           rates_version, who or "", at))
    return int(c.one("SELECT max(id) FROM mill_card_version WHERE mill_key = %s", (mill_key,))[0])
