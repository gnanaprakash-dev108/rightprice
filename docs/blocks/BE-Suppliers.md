# BE-Suppliers: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#be-suppliers). Mills: one mill however it is written, the Suppliers list, a supplier's page for the meeting, and the e-mail and WhatsApp drafts to a mill.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## Quote figures per person (12 Dec 2026, dec11-t4-server; GP's Dec 11 job, parts H and I)

`supplier.suppliers(viewer)` and `supplier(mill, viewer)`: the purchases are everyone's; the quotes, their negotiations, pack
and questions the viewer's (rightcost.costs_for). `drafts` reads the same. GET /api/suppliers (table_tool) follows through
viewer_now(). Checks: per_person part (item 7).

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

Every "today" here is India's (`foundation/clock.py` `today_india`/`today_iso`), times kept stay UTC (`store._now`, now `clock.stamp`), and a time or day said in words is in the one style (`clock.when`/`clock.day`, `common._day`). Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## Repo clean-up (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "Repo clean-up"; not merged)

GP: no real supplier or mill name, vendor number or business figure stays in the repository, so that a later history rewrite can scrub old commits with one fixed list; real mill names were replaced by made-up ones ("MU ...") throughout. `rules/mills.py`: comments and examples only (made-up names); mill_key unchanged.

## Part P1, the re-check of f83ea1c (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "P1"; not merged)

`rules/mills.py`: a vendor number is five digits or more followed by any whitespace (one space, a no-break space, a tab, two spaces), as the purchase side and freight stripped before ("1290201 MU ARC LTD"-style one space was no longer stripped in f83ea1c); a name starting with a shorter number keeps it.
Checked: check_server part p1 (each of the four gaps stripped; made-up names only).

## Part P1, the cold review of PR 68 (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "P1"; not merged)

`rules/mills.py`: a vendor number is SAP's shape only (VENDOR_NO: five digits or more, then two spaces or more, or a tab), split off once by `split_vendor`, the one function freight.split_supplier, plain_name and mill_key share: "786 Textiles" and "999 Textiles" stay two mills, "555 Mills Ltd" keeps its number, and "1290201    786 TEXTILES" is "786 textile" on the purchase side and on a quote alike (it was stripped twice on the purchase side). `_mill_base(name, strip=False)` gives the old key, for rules/mill_rekey.py. `rules/supplier.py`: `_above_range` of a quote is quote_totals' (Push or Ask break-up above the range, older quotes and blends on rates not confirmed in no sum); a purchase's is as before.
Checked: check_server part p1 (the names above), BE-NegoDesk's parts.

## Part P1, figures a buyer can trust in a meeting (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "P1"; not merged)

`mills.mill_key` strips a leading SAP vendor number ("1290002    TUNGA COTTON MILLS" and "Tunga Cotton Mills" are one key), as the purchase side and freight already did; `plain_name` and `display_name` (no vendor number, no runs of spaces). The supplier list and page count current quotes only (`quote_totals.is_current` in place of `duplicate_of`).
Checked: check_server's new part p1 (19 checks) and the parts of BE-NegoDesk (calculator, walkaway, meeting, quote_history, club, p1, with stage2, brain, costsheets) and BE-Engine (saved, list, brief, blends, p2 ...), the suite only; its assistant part (BE-Assistant); check_browser's new section p1 (desktop and iPhone 13), and f25 and p2; check_engine; tools/blocks_check.py; ruff. The one mismatch in the BE-NegoDesk run (the brain's Fab library download, run without the library part) is the same on origin/main.

## Part F3-A, one table tool on the big lists (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

GP's decision: grow Right cost's table into one shared table tool and use it on the five big lists (Right cost's list, the Supplier list, the Fab groups, Purchase lines, the Fab library). No figure, rule or permission changed; the desktop side panel is as it was. `GET /api/suppliers` (server.py) goes through `rules/table_tool.py suppliers_view`: unchanged when the page asks for no window; else one page, searched by name, filtered by `against` (above, inside, below its own band), sorted on the server, with `total`, the bars' shared `span` and `empty_cols`. The figures are `rules/supplier.py`'s, untouched. New `GET /api/suppliers/download` (page:rightcost; BE-Server's table_tool). Checked: check_server part f3.

## Part F2.5, mills.order_keys (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-f25)

`rules/mills.py` `order_keys(mill, code, metres, sheet)`: the keys that make two quotes the same order typed twice, the
mill always in them; Right cost's duplicate_of and the negotiation pack both use it. Checked: check_server meeting.

## Part P2, the review of 3394deb (4 Dec 2026, PR 62, branch claude/sleepy-dirac-dknzrp-p2; not merged)

A mill's band is worked out over exactly the rows its gap is over and weighted as the gap is (the rupees of should-cost + freight on the metres; it was metres alone, over the rows with a range only). While any of those rows has no range yet, there is no band and `band_note` says it is still being worked out, so `against` cannot flip as the brain goes on. Checked: check_server part p2 (gap 7.5%, band −2.5 to 15 worked by hand; every mill against Right cost's own rows).

## Part P2, the gap study's rows 7 to 16 (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-p2; not merged)

`_bought_line` gives each mill's own band (`band_lo`, `band_hi`: the metres-weighted range against should-cost of the same reliable costed purchases its gap is over, data conflicts and unconfirmed blends left out) and where its gap sits (`against`: above, inside, below). Checked: check_server part p2 (made-up lines worked by hand, and every mill against Right cost's own rows).

## Blends: the cold review of PR 59 (3 Dec 2026, branch claude/sleepy-dirac-dknzrp-blends)

A blend on rates not confirmed yet (a fibre on a placeholder yarn, or a fibre factor still a placeholder: `blends.unconfirmed`)
sets no bar anywhere: it is left out of the fit by fabric type (`brain.stats_rows`, so the usual range every cotton verdict
uses is the cotton's own; on the seed copy every cotton code's band and trust are the same before and after the branch), out of
a Fab group's reliable should-costs (`fab_groups.not_reliable`: classify's bar, the codes relied on, the weighted should-cost),
and out of a mill's should-cost and gap (`supplier._bought_line`, with `rightcost.blend_unsure`; the list, the mill's page and
Home agree). A blend joins all of them once all its fibres and factors are confirmed. Cotton is unchanged. Checked:
checks/check_blends.py reliability_checks.

## Part F1, "the brain" (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-f1; GP's decisions of 1 Dec 2026)

`/api/suppliers` gives Purchases > Supplier's list from the server (metres, paid and should-cost over the same metres,
average gap, firm and unsure Push, Ask break-up, not costed, returned to supplier, ZLOI-only mills): the list and each
supplier page count the same rows. A supplier page shows "Returned to supplier" (series 930) with the constructions and asks
about them among the questions for the next meeting; the money above the range is against should-cost plus freight; the
basis is said once ("Prices paid include freight and exclude GST"; "Freight not set: the difference includes freight").

## E-mail drafting (26 Nov, pull request 20)

"Draft a message to the mill" on a fabric's Negotiation tab, on a supplier page, and for the rows ticked in Right
cost (one mill at a time): a subject, an e-mail and a WhatsApp-length message, edited and copied in the dialog.
Nothing is sent by the tool. `draft.py` (the Claude call, the reply's layout, the fixed template) and
`_draft_facts`, `/api/draft` in `server.py`.

- Claude Opus 5.5 through the `anthropic` SDK (2.x), effort low, thinking left adaptive, the default server-side
  fallback on (`betas=["server-side-fallback-2026-07-01"]`, `fallbacks="default"`): if the model declines, the API
  re-runs the request on its fallback model. Only the fabrics asked about are sent, with their figures and points.
- **No real draft from Claude has been seen.** The build session had no API key. The request is checked against
  a stand-in for the SDK client; the first real call is on the live site once GP sets the app setting
  `ANTHROPIC_API_KEY`. Without a key, on a refusal, a reply out of layout or any failure, a fixed template is
  filled from the same figures and a note says why. **When a key exists, read several real drafts before trusting
  them**: the rules below are enforced in the template and only *instructed* in the prompt.
- What a message may tell the mill (`purpose` on each fabric): "revise" (too high: ask; name only a counter already
  made, or the mill's own build-up when lower; with neither, name no price of ours), "breakup_only" (tool unsure:
  only the break-up, no claim), "confirm_price" (far below should-cost), "correct_sheet" (in range, sums off),
  "confirm_spec" (below range), "next_order" (already bought). Never the top of our range, never the should-cost,
  never an opening figure.
- The buyer's working ("Your notes, not for the mill") is shown beside the draft and is never copied. A ticked
  fabric left out is named with the reason; a message carries at most 12 fabrics.
- Two cold reviews (template drafts only). The second confirmed 8 of 11 fixes and found more, four on money; they
  were fixed after it and checked by `check_server.py` and through the API by the build session, not by a third
  reviewer.

Left as they are: the Negotiation pack screen has no draft button (use the ticked rows in Right cost); two rows
with one code share their notes; closing the dialog discards the draft; the dialog's title uses the row's spelling
of the mill; agreed fabrics show no draft button and do not say why.

## Supplier page (26 Nov, pull request 18)

`#supplier/<mill>`, from Right cost's Suppliers tab and the mill names on the Dashboard; printable. One mill for
the meeting with it: every fabric bought and quoted with its verdict; the money above the top of the usual range
(Push rows only; "looks high but the tool is unsure", below-range and check-quote money each shown apart, never
netted); the mill's sheets' sums that are off; where each tracked negotiation stands; and one question list
(`/api/supplier`, `/api/suppliers` in `server.py`).

- A quoted fabric with a mill price in the tracker is judged on that price: an agreed one is closed and counted
  apart; an open one is asked about at the price the mill is at now, and with a counter recorded the question
  is "hold our counter", never a higher figure.
- Purchase questions: the five cloths (same price and should-cost, whatever the code) with the most money above
  the range. They are paid; the page says so and that the rates are today's.
- Mill identity (`mill_key`, `_learn_mill_names`): Ltd, Limited, Mills, Pvt and a final s are dropped; a
  purchase-order name cut at 24 characters joins the one fuller name it is the start of.
- Two cold reviews. The second confirmed 7 of 10 fixes and found more; the money ones were fixed after it and
  checked by `check_server.py` and through the API by the build session, not by a third reviewer.

Left as they are: a tracker kept on a purchase-order fabric shows as "won" while the Bought table still shows the
price paid; misspelt or abbreviated mill names stay apart ("MU Cord Industires", "MU Reliant Inds"); the list's
verdict for a fabric is on its row price, the supplier page's on the tracker's price; the first load of a
supplier page waits about 20 seconds for the purchase-order verdicts after a server start.

## Also in other notes and the history

Sections that mention this block's files (`supplier.py`, `mills.py`, `drafts.py`, `draft.py`):

- [UI package A: Right cost made readable (30 Nov, branch claude/sleepy-dirac-dknzrp-uiA)](FE-RightCost-List.md#ui-package-a-right-cost-made-readable-30-nov-branch-claudesleepy-dirac-dknzrp-uia) (FE-RightCost-List)
- [Where things stand](../HISTORY.md#where-things-stand) (history)
