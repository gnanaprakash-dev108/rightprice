# BE-Pack: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#be-pack). The negotiation pack's figures and questions.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## The pack per person (12 Dec 2026, dec11-t4-server; GP's Dec 11 job, parts H and I)

`pack.pack(options, viewer)` reads `fabric_list.list_view(..., viewer)`: the person's own lines, its repeats judged among them.
Checks: per_person part (item 7).

## Part F2.5, a repeat is the same mill's only (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-f25)

The pack decided "the same order twice" on the code and quantity alone, so two mills quoting one code and quantity lost
the older mill's quote from the pack's rows and totals. It now uses `mills.order_keys`, the rule Right cost uses: the mill
is in the key. Checked: check_server meeting (two made-up mills' MU25A1 for 600 m, both in the pack).

## Negotiation pack (25 Nov, pull request 11)

One printable page (A4 landscape, about 20 rows) for a whole mill sheet, one upload, or the rows
ticked on the list: totals counted on Push and in-line rows only (rows the tool is unsure of shown
apart), "lead with" the money above the usual range, every row with open and aim prices, the mill's
own sums done again (`mill_sheet.own_sums`), questions per row (the whole gap and what would explain
it, a missing volume discount from 2,000 m except on 40s, the second yarn, an unknown finish), and
rows not costed. A row repeating an order is counted once. With a yarn move on the list every figure
follows it. Two cold reviews; the second's last three points (duplicates, uploads, a Push only paise
over its range) were fixed after it and checked by `check_server.py`, not by a third reviewer.

## Also in other notes and the history

Sections that mention this block's files (`pack.py`):

- [UI package A: Right cost made readable (30 Nov, branch claude/sleepy-dirac-dknzrp-uiA)](FE-RightCost-List.md#ui-package-a-right-cost-made-readable-30-nov-branch-claudesleepy-dirac-dknzrp-uia) (FE-RightCost-List)
