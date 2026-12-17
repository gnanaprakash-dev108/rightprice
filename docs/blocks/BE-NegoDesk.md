# BE-NegoDesk: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#be-negodesk). The Negotiation desk and Plan purchases.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Quote history shows shared lines (17 Dec 2026, branch claude/share-lines; not merged)

rules/quote_history.py history_view keeps the quotes of lines shared with the viewer (Viewer.sees_line). The desk rows stay as
they were (a desk row mixing people's lines is still shown only to whoever sees everyone).

## Names, not e-mails, track 14 package C (13 Dec 2026, branch look14-c; GP approved, with the server change; not merged)

GET /api/desk: each row's `updated_by_name` (after the viewer's blanking); GET /api/desk/log: each change's `by_whom_name`; GET /api/plan: `added_by_name`, `updated_by_name` and each history change's `by_whom_name`; the "changed since you opened it" refusal names the person by name where Users and roles has one. The e-mails stay. Checked: check_server for this block.

## Stage 2 review fix: a quote kept with no owner (12 Dec 2026, branch claude/dec12-stage2; not merged)

rules/quote_history.py keep / keep_in send dqh.add a quote kept with no owner whose line now has one; data_quote_history.add fills a blank owner_email then (a kept owner is never changed or blanked). Checked: check_server per_person.

## The desk, meeting sheets, club orders, walk-away and quote history per person (12 Dec 2026, dec11-t4-server; GP's Dec 11 job, parts H and I)

Confirm review fixes (12 Dec 2026): for whoever does not see everyone, the desk's history also leaves out every change
made by another person (only theirs and the app's: the Calculator, the move at start); "changed by" is blank unless it is
them, in the list, in a change's answer and in a stale change's 409 ("Someone changed this row"); Plan purchases gives no
price or history on a code another person also quoted at that mill, and no other person's name.

Cold review fixes (12 Dec 2026): for whoever does not see everyone, a desk row's history leaves out every change made up to
the last time another person's quote came into the row and every change naming another person's fabric code (quote_history's
owners); remarks naming such a code are shown blank (the row's stamp stays the stored one); Plan purchases shows only the
codes whose quotes were theirs.

desk.sync and the nego_desk table unchanged. A person sees a desk row when they see everyone, or when every live line in it is
theirs (`desk.sees`, `live_owners`); a row with no live line left shows only to whoever sees everyone; Update, Agree and the
log of a row not seen are 404. Meeting sheets, Club orders and Plan purchases follow; `walkaway.rows(viewer)`, `latest`,
`ladders`; `quote_history.history_view` and `requote_view` per viewer (the re-quote flags worked out over every owner's latest
quote); kept snapshots carry their line's owner (Q12a: stored rows stay as written). Checks: per_person part (item 9).

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

Tracker steps, the meeting sheet's date and the desk's times use the one clock; "their break-up of" says the day in India. Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## Part P1, the cold review of PR 68 (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "P1"; not merged)

`rules/walkaway.py`: latest() keeps a quote with no code, on its own, as quote_totals counts it (one rule for the meeting sheet and the totals); such a quote is no rival of another with no code; the "Rival offers ..." sentence is also in walk_from.cheaper_not_counted.words, so the screens say it once. `rules/meeting.py`: a row's Rs above the top of the range is quote_totals', and "Rs X on N fabrics" adds up on the sheet (X the sum of the rows', N the rows adding to it; the quotes above the range without metres said apart: sure_no_metres, unsure_no_metres; the Excel's About line the same).
Checked: check_server part p1 (the sheet adds up), BE-NegoDesk's parts.

## Part P1, figures a buyer can trust in a meeting (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "P1"; not merged)

Walk-away (`walkaway.py`): `latest` leaves older quotes out (quote_totals.current); a rival itself above its own range (Push, or Ask break-up above the range) caps the walk-away at the top of this fabric's range, with words (`over_range`); a cheaper rival rival_test never counts is said first, "Rival offers Rs X (not counted: why)" (`cheaper_not_counted`), and the uncounted ones listed apart (`not_counted`); with none counted but unsure ones there, "No other quote the tool is sure of; N unsure quotes from M mills below, not counted" in place of "No other mill quotes this construction". rival_test stays the one rule. Desk (`desk.py`): its figures on current quotes; `stake`/`stake_unsure` are now the Rs above should-cost + freight on quotes above the range, sure and unsure apart, as the tiles (was every positive gap), with `rs_above_range` beside; a live row shows the mill's one name. Meeting sheet: its sums are quote_totals' for the mill; the download's column "Rs above the top of the range". Value changes: walk-aways resting on an over-range rival drop to the top of the range (the F2.5 sheets: MU25A1 245.00 to 201.73, MILL_B's MU25A1 240.00 to 195.26); the desk's stake.
Checked: check_server's new part p1 (19 checks) and the parts of BE-NegoDesk (calculator, walkaway, meeting, quote_history, club, p1, with stage2, brain, costsheets) and BE-Engine (saved, list, brief, blends, p2 ...), the suite only; its assistant part (BE-Assistant); check_browser's new section p1 (desktop and iPhone 13), and f25 and p2; check_engine; tools/blocks_check.py; ruff. The one mismatch in the BE-NegoDesk run (the brain's Fab library download, run without the library part) is the same on origin/main.

## Part F2.5, the cold review of PR 63 (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-f25)

The coordinator's cold review of PR 63 found nine problems; each is fixed with a check (checks/negotiate_checks.py).
- **Wrong-mill writes**: a duplicate is the same mill's order typed twice (rightcost.py keys on the mill); the meeting
  sheet's `_tracker_key` never falls back to another mill's row: with no row of the same mill it is refused in words
  ("record it on the fabric's own page") and the sheet's box is off.
- **Rival quotes** (`walkaway.rival_why`): only a sure, costed quote, not more than 30% below its own should-cost (`FLOOR`),
  never a blend or route not sure, sets a walk-away. One older than calc_requote_days or flagged to re-quote never does:
  the next sure rival or the top of the usual range does, and the stale ones that would have are named ("Left out, as
  stale").
- **Own index** (`quote_history.own_move`): every yarn of the mix needs a dated rate on or before both days; else no flag, and
  a note "Can't tell whether its yarn rates moved: no rate for X on <day>".
- **Speed**: a rival index by code and Items group built once a request, each list sorted, each ladder reading only up to its
  first usable rival; the engine's costings kept across requests while Right cost's figures and the dated rates stay (re-quote
  flags and club orders). Measured on a synthetic set (20,000 quotes, 10,000 codes, 40 mills, 400 groups): the desk load
  (`/api/walkaway` 0.7 s and `/api/quotes/requote` 0.1 s with the flags kept; the flags cold 2.7 s, after a settings or index
  change 0.3 s); club orders 8.5 s cold, 0.6 s after; the old scan of every row per fabric about 86 s.
- **Meeting stamp**: a hash of the desk rows' stamps and the tracker's steps (ids, step ids, removed) of the sheet's keys, read
  in the same transaction as the sheet's figures.
- **Quote history**: the quotes from before it kept once at start (`backfill`, idempotent; a failure in the error log);
  Clear keeps the history of the quotes it removes in its own transaction (`keep_in`), so a failed keep refuses the Clear.
- **Club orders**: the same mill's order typed twice under two codes counts once (`club.same_order`).
Checked: check_server (full), check_engine, check_browser's three shards.

## Part F2.5, the walk-away price, meeting sheets, quote history, club orders (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-f25)

GP's brief of 4 Dec 2026, built as parts (`rules/negotiate_routes.py`, plugged in through `foundation/parts.py`: one line in
server.py and one in mcp_server.py). Every figure leaves out the rows whose should-cost is not to be relied on, or whose
blend or route is unsure; sure and unsure rupees are added apart.

- **Walk-away** (`rules/walkaway.py`, `GET /api/walkaway`, tool `walkaway_prices`): three figures a fabric. Opening is the
  brief's counter (`open_at`), aim the brief's "settle up to", walk-away the best other mill's latest quote of the same code
  or Items group (the same footing: delivered, before GST, a metre), never below should-cost, naming the mill and the quote;
  with no other mill, said so, and the top of the usual range. None is above the mill's own quote (aim held at the walk-away,
  opening at the aim).
- **Meeting sheet** (`rules/meeting.py`, `GET /api/meeting/mills`, `GET /api/meeting`, `GET /api/meeting/download`,
  `POST /api/meeting/agreed`; tools `meeting_sheet_mills`, `meeting_sheet`, `meeting_agreed_prices`): a mill's fabrics in the
  order of the rupees above the range; quote, should-cost, gap, the ladder, the asks (the saved break-up's lines above ours,
  else our three biggest lines), a blank for the agreed price. The agreed prices typed back are saved in one transaction
  (do:record_steps, `whatif.positive`, Rs 1 to 50,000, a date not ahead of today): the tracker's Agreed step (the mill's
  quote as its first step when none is recorded), a line on the desk row whose step moves to Confirm; audited; a stale
  sheet (the desk rows or the tracker changed since it was read) is refused with 409 and nothing changes. Marking a desk
  row Agreed stays an admin's.
- **Quote history** (`rules/quote_history.py`, `GET /api/quotes/history`, `GET /api/quotes/requote`; tools
  `quote_history_of`, `quotes_to_requote`): every quote kept in quote_history when the desk syncs (a quote cleared from Right
  cost keeps its figures); a mill's latest (by id) is flagged Re-quote when older than the setting calc_requote_days (90),
  or when the yarn rates it rests on (RightPrice's own index) or a published index moved beyond the band since (the index
  clause's band rule, calc_index_band; calc_requote_band_pct, 3%), each reason in words.
- **Club orders** (`rules/club.py`, `GET /api/club`, tool `club_orders`): fabrics of one Items group from one mill, each
  costed alone at its own metres' band and together at all their metres' band (the rate master's order size, or the
  mill's rate card band when every fabric has one); the upcharge on conversion only. Shown only where some code saves.

Checked: check_server's parts walkaway, meeting, quote_history and club (checks/negotiate_checks.py, exact figures on
made-up sheets); check_browser's section f25.

## Part F2, GP's additions (3 Dec 2026, branch claude/sleepy-dirac-dknzrp-f2)

The mill sheet's status, quality comment and merchandiser's comment go into a desk row's remarks (when the row is made, or
while nobody has written remarks on it), recorded as "the Calculator (from the mill's sheet)". The desk's routes wait for the
feature switch (admins first). Checked: calculator_checks.

## Part F2, the Calculator (3 Dec 2026, branch claude/sleepy-dirac-dknzrp-f2)

A desk row for every Items group and mill an upload brings (unique, kept for good; figures last seen kept for after Clear). Each change kept with who and when. Agreed: an admin's only (fixed; refused while user roles are off); its codes go to Plan purchases, one row per fabric code and mill (agreed again: that row changes, with its history). Drafts in GP's voice ("Hi <first name>," or "Dear team,"/"Dear sir,"; the ask first with "today itself"; Plz, Kindly, will validate internally; a table only for the figures; "Regards,\nGnanaprakash M"; WhatsApp one or two lines, no sign-off); a not-reliable code is named as left out, never with a figure. The old tracker is left as it was and copied into the desk's history once. Checked: check_server calculator_checks.
