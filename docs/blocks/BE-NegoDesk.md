# BE-NegoDesk: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#be-negodesk). The Negotiation desk and Plan purchases.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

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
