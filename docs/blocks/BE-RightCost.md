# BE-RightCost: history

What changed in this block and why, newest first. The block itself (its files, requests, tables, checks): [docs/BLOCKS.md](../BLOCKS.md#be-rightcost). Right cost: every costing in one list with its verdict on today's rates and whether the tool is sure of it (the trust flag); the fabric list (quotes from Create cost, Bulk upload and mill sheets); quote alerts; the negotiation tracker; each fabric's status and remarks.

Write a new entry at the top when a change is made in this block: the date, the branch or pull request, GP's words or decision, what changed and why, what was checked.

## A line's change log: should-cost was → now, Created, WFX's columns (18 Dec 2026, branch claude/project-thread-kysmiv; not merged)

GP, 18 Dec 2026: every line is one line forever; editing inputs never adds a line; a per-line log of who, when, which input
old → new and should-cost old → new, as WFX's log. `fabric_list._list_update` records, after a save that changed a choice and
moved the figure, one `list_line` entry "Should-cost Rs/m was → now" (SHOULD_FIELD; its "via" when made in Check the inputs).
`items.item_log` gives each entry action, field, from, to, kind (inputs / cost / status / check / share) and by_name, keeping the
old words; status and remarks rows say what they were (the entry before); a Fabric list line gets its Created row (the line's
Id is the India time it was added; its owner, else the uploader; New cost or the upload's name). Should-cost moves from a rate
change are not logged (only saves). Checked: check_server part same_line.

## Only a line's owner or an Admin saves it in New cost (17 Dec 2026, branch claude/share-lines; not merged)

GP, 17 Dec 2026: "Only a line's owner or an Admin saves a line in New cost". `rightcost.Viewer` holds `admin`;
`owned_or_404(..., owner_or_admin=True)`, used only by New cost's Save on a line (`fabric_list.list_add` with `_id`), refuses a
role that sees everyone's lines but neither owns the line nor is an Admin: 403 "Only this line's owner or an Admin can save
changes to it. Nothing was changed." (OWNER_WORDS). Every other change on a line is as before. Checked: check_server part share
(checks/share_checks.py: a Buyer given See everyone's Right cost is refused, the line unchanged; its owner and an Admin save it).

## Admin shares Right cost lines to look at (17 Dec 2026, branch claude/share-lines; not merged)

GP: "admin can select one or multiple style and share view permissions to any user". New `rules/line_share.py` (a part's
Router, do:share_lines): POST /api/lines/share and /api/lines/unshare {keys, emails}, GET /api/lines/shares?keys= (who each
line is shared with, and the people to pick from). `rightcost.Viewer` holds `shared` (the line ids shared with the viewer, read
from line_share when the "users" version moves); `sees_line` and `sees_row` let a shared line be read (costs_for marks it
`shared_by`, keys_seen, list_view, the tracker's read, the Log by `owned_or_404(read=True)`); every write keeps the owner test
(`sees`, owned_or_404), which now answers 403 "This line was shared with you to look at; only its owner or an Admin can change
it." for a shared line. Each share and stop is a change-record entry (entity list_share) on the line's Log (Admin only).
Shown apart (GP, 17 Dec 2026, "No, show them apart"): a shared line is on the person's Right cost list ("Showing X of Y"
counts it) and opens on the fabric page (its quote history too), but is in none of their own figures. `Viewer.own()` (the
viewer without `shared`) is the one place: `calculator._rows` (and so `walkaway.rows`, `quote_totals.view`) reads own lines
unless `shared=True` (the range download of the rows as shown, a code's quote history); `supplier.suppliers`/`supplier`,
`tracker.negotiations_summary`, `pack.pack`, `alerts`, `home_money.figures`, the dashboard's saved costings and the
assistant's negotiation_pack read through `own()`. So Right cost's tiles, mills and Negotiate first, Home's money, the
supplier list and page, alerts' totals, what negotiation won, the pack, re-quote, club orders, What-if and conversion, and the
meeting sheet (which lists no shared line) leave them out. Admin and see-everyone views are unchanged (no shared lines).
Checked: check_server part share (checks/share_checks.py), with "a Buyer's own figures are the same before and after a share".

## The refresh button's route (17 Dec 2026, branch claude/own-figure-recalc)

`POST /api/costs/recalculate` (`rightcost.recalculate`, page:rightcost, changes no data): asks the brain to look now and
drops the list's kept answer, so the next read prices every line afresh. The automatic run after a change stays.

## Check the inputs (16 Dec 2026, branch claude/check-inputs; GP's "Stage 2"; not merged)

`rules/check_inputs.py` (a part's Router): GET /api/check-inputs (the viewer's lines more than 10% off should-cost by the
list's Gap %, and not closed; the closes), GET /api/check-inputs/line (may change, closed, the mill sheet's own figures),
POST /api/check-inputs/close (a reason of three, or none to open it again; the line's owner or Admin, 403 otherwise). A close
is an entry of the change record (entity list_check), shown on the line's Log tab (rules/items.py) and deleted with the line
by Delete forever. `/api/list/add` takes `_via: "Check the inputs"` so the Log names where a change was made. No rate or
costing changed. Checked: check_server part check_inputs (checks/check_inputs_checks.py).

## Saving from New cost updates the same line (16 Dec 2026, branch claude/newcost-save-same-line; GP's "Stage 1"; not merged)

Two faults on made-up data: a line saved again from New cost got a new Id (`_list_add` built a fresh row and
`replace_list_row`, now gone, removed the old one), so its status, remarks, tracker steps, log and page address were lost; and a line of
a code the brain holds kept showing the purchase's should-cost whatever its own choices said. Now `rules/fabric_list.py`
`_list_update` changes the line in place (`store.update_list_row`): its Id, owner, upload, Items group, status, remarks,
tracker, mill columns and day added stay; each choice changed is one entry in the change record (entity `list_line`), shown on
the fabric page's Log tab by `rules/items.py item_log` ("EPI 162 → 150", who, when). The save answers the should-cost before
and after (the list's figures) for New cost's toast. A line so changed is marked "Own choices". Checked: check_server part
same_line (`checks/same_line_checks.py`), RIGHTPRICE_CHECK_BLOCKS=FE-CreateCost, all OK.

## GP's cost table, stage 2 (14 Dec 2026, branch rc14-tables; FE-Rates-Ratecard brief parts T, M; GP's answers Q1-Q6; not merged)

A print method's own line no longer hides the Normal print. `mill_sheet.py`: shafts and top beam read for the two dobby weave
types.

## Rs 1 says Ask break-up (14 Dec 2026, branch yarn-month-rules; GP's Yarn prices by month, R3; not merged)

`rules/costing.py` brief: a costing resting on a yarn at Rs 1 (no price yet, a placeholder) is weak, so its verdict is Ask break-up
however small that yarn's share of the price (`rs1_yarns`). `mill_sheet.py`: a sheet's count is never matched to a Rs 1 yarn.

## Stage 2 review fix: a line and its owner in one transaction (12 Dec 2026, branch claude/dec12-stage2; not merged)

rules/fabric_list.py list_add writes the line inside calculator.add_one's transaction (keep()), so a desk sync never sees a line from New cost without its owner. Checked: check_server per_person (a failure writing the owner row leaves no line).

## Right cost per person (12 Dec 2026, dec11-t4-server; GP's Dec 11 job, parts H and I)

Confirm review fixes (12 Dec 2026): `said_by`/`by_viewer` tell whether a "who" text is the viewer by e-mail ("<name> via
Claude" is the one person of that name); owned_or_404 lets a person act on their own line removed since (its last owner in
the quote history).

Cold review fix (12 Dec 2026): owned_or_404 refuses (404) a line that is nobody's, or no line at all, to whoever does not
see everyone, as the reads do.

GP: "Right cost per person". Each quote line has an owner (db/180, `calc_row.owner_email`); a line is seen by its owner and
by whoever has the new permission do:see_everyone. One rule, after the cache, in `rules/rightcost.py`: `Viewer`,
`viewer_now()` (Claude's caller first, else the screen request's sign-in, held by server.py's ViewerContext; no request:
everyone's), `costs_for(viewer)` (the memo for whoever sees everyone; else copies of the viewer's rows with the repeat and
replaced step run again on them, `restep`, from order keys kept beside the memo), `line_or_404`, `owned_or_404`, `keys_seen`,
`line_owners`. Rows carry `owner_email` and `owner_name` to whoever sees everyone only. `fabric_list.list_view(options,
viewer)` filters after its memo; list_add sets the owner (an Update keeps the line's owner, and another's line is 404);
list_upload goes through `quote_job.keep_passed` (I9). `tracker`, `alerts`, `items` and `fabric_detail` read the viewer's lines;
every action by key on another person's line answers 404. "Bring every alert back" brings back the person's own. Checks:
checks/per_person_checks.py (items 7-10, H3).
## A yarn with no price yet after the cold review (12 Dec 2026, part K; track 6, branch dec11-t6-yarn; not merged)

`mill_sheet._yarn` tries the priced yarns first; a yarn with no price yet is matched only when no priced one is.

## Yarn prices in GP's yarn list format; a yarn with no price yet (12 Dec 2026, GP, part K; track 6, branch dec11-t6-yarn; not merged)

Part K: the fabric list's what-if leaves a yarn with no price yet alone (`rules/fabric_list.py`).

## Faster costing: lookups kept per table (10 Dec 2026, track 3 of the improvement round, branch worktree-agent-aaaea7718d749df23 for claude/improve-1796887453; not merged)

The fabric list with yarn moves (`list_view` with `yarn_pct`: What-if's, the pack's, Claude's) was costed again for
every row on each ask. The last eight moves asked are kept, each while what the list rests on (`_memo_key`: the list, the
rates and cards, today's yarn prices, the brain, freight, Fab groups, the calculator's settings) stays, as the list without
moves already was. A move over 50% is refused before anything kept is looked at. Checked: check_server suite for BE-RightCost.
A check (checks/calculator_v2_checks.py, server): the moved list is kept (the same object asked twice), equal to the
list worked out again, and worked out again when its key moves.

## One clock: India's today, India time shown (10 Dec 2026, improvement round track 2; not merged)

Every "today" here is India's (`foundation/clock.py` `today_india`/`today_iso`), times kept stay UTC (`store._now`, now `clock.stamp`), and a time or day said in words is in the one style (`clock.when`/`clock.day`, `common._day`). Why: the server runs in UTC (Azure), so from midnight to 05:30 India time "today" was still yesterday (today's price or step refused as "still to come"), and pages wrote times in UTC and dates four ways. Checked: blocks_check ALL OK, ruff, node --check; check_server part foundation (checks/clock_checks.py, "One clock:").

## IA v3, part G: Right cost (9 Dec 2026, branch claude/peaceful-gates-22pf80-t5-rightcost; GP's spec docs/specs/ia-v3.md part G and answers 2, 3, 6, 7, 11-14, 17, 18, 41; not merged)

`GET /api/costs/template` (`rules/fabric_detail.py`, page:rightcost, GP's answer 17): each fabric-list row's quote template values as kept with it, for Right cost's List view; read only, no figure worked out; not a tool of Claude's connector (NOT_MIRRORED: fabric_list and find_fabrics give the same). Checked: check_browser g-rc.

## A step's sign-in address, recorded through Claude (8 Dec 2026, branch claude/claude-connector-179670146619623; the cold security review, GP's answers; not merged)

`tracker.negotiation_event(..., by_email=)`: the AI assistant's tools pass the address of the person Claude acts for; it
is kept in the step's extra fields (no new column), never read from a page's payload. Checked: check_server connector, access and assistant parts.

## Repo clean-up (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "Repo clean-up"; not merged)

GP: no real supplier or mill name, vendor number or business figure stays in the repository, so that a later history rewrite can scrub old commits with one fixed list; real mill names were replaced by made-up ones ("MU ...") throughout. `mill_sheet.py` names no mill: the reference column is the slot "Mill Ref" filled from the rate master's
Mill_Sheet_Terms (`columns(m)`, `groups(m)`, `ref_columns(m)`); the per-end and per-pick rates come only from that table
(the code constants PER_END, PER_PICK, C2FO and DEFAULT_TERMS are gone; with no table, no mill is known and only the
additions are checked). `rules/fabric_list.py` gives the table's columns. Checked: check_server calculator parts, calculator_v2_checks.

## Part P1, the cold review of PR 68 (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "P1"; not merged)

`rules/rightcost.py`: one "newest" rule (calculator.id_order, the highest numeric id) in the duplicate loop and in replaced(); a quote with no mill is never another's repeat or older quote. `rules/fabric_detail.py`: the brief's Rs above the top of the range by one rule at the row's own price and a typed one (the stance: Push, or Ask break-up above the range; quote_totals.above_range_rs); a blank price (spaces) 400 in words. `rules/alerts.py`: the totals carry above_sure_no_metres, above_unsure_no_metres and blend_unsure for Home's caveats.
Checked: check_server part p1.

## Part P1, figures a buyer can trust in a meeting (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; GP's decision "P1"; not merged)

Right cost's rows now carry one mill name and key, one basis and where each row stands in the totals. `_costs`: a quote's supplier is the mill's one name (`one_name`: the purchase side's spelling first; the sheet's own kept as `supplier_written`); every row has `should_delivered` and `basis_label` ("should-cost + freight", or "should-cost" where freight is 0); a quote has the brief's `open_at` and `top_of_range`, `above_range_rs` and `tally` (rules/quote_totals.py). `replaced`: an older quote (a newer one of the same mill and code, or a repeat of the same mill's order) carries `replaced_by` and `replaced_words` ("Older quote, replaced by Rs X on <date>") and is in no total; `duplicate_of` now sits on the older row with the newer row's code. `trust`: Firm beside placeholder rates has `note` ("N placeholder rate(s), does not change the advice") and `note_why` (the brief's caveat). Download Excel: the freight, the basis and the gap against it named, Rs above the top of the range, the older quote's words, "In the totals". `fabric_detail`: `GET /api/costs/brief` (and the tool `fabric_brief_at_price`), a fabric's brief on the one basis, at its own price the ladder's very brief; the quotes compared leave older quotes out and mark "Lowest" only among two or more that count ("Lowest that counts" when a quote set aside is cheaper), with a summary of the unsure ones set aside. `alerts`: Home's totals are quote_totals'.
Checked: check_server's new part p1 (19 checks) and the parts of BE-NegoDesk (calculator, walkaway, meeting, quote_history, club, p1, with stage2, brain, costsheets) and BE-Engine (saved, list, brief, blends, p2 ...), the suite only; its assistant part (BE-Assistant); check_browser's new section p1 (desktop and iPhone 13), and f25 and p2; check_engine; tools/blocks_check.py; ruff. The one mismatch in the BE-NegoDesk run (the brain's Fab library download, run without the library part) is the same on origin/main.

## Part F3-A, one table tool on the big lists (4 Dec 2026, branch claude/bold-goldberg-0v4g5t; not merged)

GP's decision: grow Right cost's table into one shared table tool and use it on the five big lists (Right cost's list, the Supplier list, the Fab groups, Purchase lines, the Fab library). No figure, rule or permission changed; the desktop side panel is as it was. `POST /api/costs/download` takes `{shown: {fmt, heads, rows}}`: the list as the page shows it, written as CSV or Excel by `rules/table_tool.py shown_file` (plain values only, the formula guard, a cap). Without `shown`, as before. Same permission (page:rightcost). Checked: check_server part f3.

## Part F2.5, one rule for repeats and for which quotes count (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-f25)

The coordinator, before merging PR 63: the negotiation pack decided a repeat without the mill, so it dropped mill B's quote
when two mills quoted one code and quantity. Right cost and the pack now share `mills.order_keys` (the mill, the code and
metres; or the mill and the sheet's row). "Every mill's quote" (`fabric_detail.quotes`) marks Lowest and "above the lowest"
only on a quote that counts for the walk-away (`walkaway.rival_test`, shared, not copied: sure, costed, not more than 30%
below its should-cost, recent); any other says "Not compared: stale: ..." or "Not compared: unsure: ...". New field
`counts`; `sure` stays the tool's sureness. Checked: check_server meeting (the pack) and p2 (a made-up stale quote).

## Part F2.5, the cold review of PR 63 (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-f25)

A quote is a duplicate (`duplicate_of`) only of the same mill's order: the key is the mill, the code and the metres (or
the mill and the sheet's choices). Two mills quoting one code at the same metres are two quotes, each in the sums; the mill
key is worked out before the duplicates. Checked: check_server (full).

## Part P2, the review of 3394deb (4 Dec 2026, PR 62, branch claude/sleepy-dirac-dknzrp-p2; not merged)

Every mill's quote: "above the lowest" for a quote the tool is sure of only (an unsure Rs 195 against a sure Rs 199 was "Rs −4.00 above"); an unsure one says why it is not set against it (`not_compared`). The quote as the mill wrote it has its unit and terms (`written_words`: "Rs 410 a kg, GST of 5% included, freight included"). The quote's label and how follow the price basis used: ex-mill + freight ("delivered") or C2FO + freight ("payment terms"). Download Excel's Cost lines cost again at most 200 fabrics within 2 s of costing (1,000 took 6 to 10 s), Notes saying how many they cover. The note no longer claims an upload template column for the spec GSM (there is none, by decision). Checked: check_server part p2 (made-up rows for the quotes; the budget at 0 s; every purchase downloaded under 15 s; the template's columns).

## Part P2, the gap study's rows 7 to 16 (4 Dec 2026, branch claude/sleepy-dirac-dknzrp-p2; not merged)

`rules/fabric_detail.py`, a part's Router: `GET /api/costs/lines` (a fabric's cost lines, costed exactly as its should-cost: the brain's own choices and order month for a code it holds, else the row's choices on today's rates; a not-reliable row has none, and says why), `GET /api/costs/quotes` (each mill's latest quote of the code and its Items group, on GP's terms, the lowest only among the sure ones, a not-reliable row's price alone), `GET /api/costs/groups` (the list's cost-group columns). Download Excel (`costs_download`) is written by part F2's injection-safe writer and gains Cost lines, Rate card and Notes (at first the first 1,000 costed fabrics; 200 within 2 s since the review). Add to list refuses a spec GSM that is not a number above zero. The assistant's `fabric_cost_lines` and `fabric_quotes_side_by_side` mirror the first two. Checked: check_server part p2 (exact values on made-up quotes against the engine's own costing of the example).

## Part F1, "the brain" (1 Dec 2026, branch claude/sleepy-dirac-dknzrp-f1; GP's decisions of 1 Dec 2026)

The purchases' rows come from the brain (`rightcost.po_rows`, from `brain.held()`): no verdict thread of its own any more
(`_pilot_briefs`, `_verdicts` gone). `/api/costs` serves the fabric list to Right cost's own page (part F2 rebuilds it);
`?source=*` every row, `?key=Purchase orders|<code>` one purchase's row (its page). Each purchase row carries its freight
(`freight`, `freight_line`: kg a metre x Rs a kg) and its gap is against should-cost plus freight. The trust flag's group
test uses should-cost plus freight. Status, remarks and tracker entries of the old pilot rows are untouched (same keys).

## UI package B: numbers that could mislead a buyer (30 Nov 2026, branch claude/sleepy-dirac-dknzrp-uiB)

From two cold UI reviews of the running app with GP's real data. No costing number or rate changed.
- **Trust flag on every Right cost row** (`rules/rightcost.py` `trust`): "Firm", or "Tool unsure: <why>" from the brief's
  own reasons (placeholder rates, a type it fits poorly or has too few purchases of, an order size outside the cost's band),
  a placeholder that could change the advice (`brief()["ask_first"]`), a quote far below should-cost, or a Fab group whose
  cheapest purchase in the last 12 months (on 3 or more orders) is at least `GROUP_FAR` = 1.5 times the should-cost
  (MUFAB0006: should-cost Rs 135, its group's 12 purchases Rs 278 to 287). 1.5 was the build session's choice; GP
  asked to keep it as a setting (see the second round below). A "Tool sure?" column and the cards show it; the
  default sort is "Push on firm verdicts first"; the rupee sort puts unsure rows after firm ones ("firm and unsure
  together" is offered); a saved search "Firm verdicts only"; the Excel has the column. Supplier pages count money above
  the range and above should-cost on Push rows only where firm, the unsure Push rows apart (`push_unsure`,
  `above_range_unsure`); the suppliers' list ranks by the firm figure; the Dashboard's quote alerts keep a placeholder
  that could change the advice apart (`above_unsure_money`).
- **Cheapest regular mill** (`rules/fab_groups.py` `benchmark`): on the group page and the price popup, beside GP's usual
  range (unchanged): the cheapest mill with purchases on 3 or more orders in the period, each mill's median against it,
  and what the other mills' metres would have cost less at its median, said to be an upper bound (capacity, colour,
  timing, order size ignored). Fab-1993: Arama Tessile Rs 174; Krishna Alkali +38.5% against it (0.0% against the
  group); Rs 41,17,260 in all.
- **Forecast and Budget with no training**: "No forecast yet — no model has been trained", Train now for an admin, no
  figure ahead and no interval; Budget gives no predicted cost. After a training a yarn no model beat "price stays as
  today" for says "No better than today's price: shown flat" in the main text. Budget says when the previous month equals
  today only because no dated yarn rate (or series) reaches it.
- **Status and remarks on the server** (`db/009_item_status.sql`, `store.py` `read_items`/`change_items`/`read_item_log`,
  `rules/items.py`, `/api/item-status`): files (`item_status.json`, copied in at a move, exported back), SQLite and
  PostgreSQL; who and when kept, every change logged (the Log tab). Changing them needs "Record and remove negotiation
  steps" (Viewers no longer can). A browser's own earlier values are moved in once on opening Right cost, never over a
  value the server holds (those are listed and the browser keeps its copy as `rc-edits-moved`).
- Checks: `check_server.py` `package_b_checks` and an upgraded-database migration check in `store_checks`;
  `check_browser.py` "Package B" checks. **Not yet run: a cold review of these screens (rule 7), and the PostgreSQL
  checks (GitHub's job runs them).**

## UI package B, second round (30 Nov 2026, same branch, after main's UI package A was merged in)

- **Merged main (package A, pull request 39)** into the branch (a merge, no rebase). Conflicts kept both: "Tool sure?" sits in
  A's money-first default columns right after the verdict; the badge is on A's cards and beside the title of a fabric's
  page; the default sort "Push on firm verdicts first" is in A's sort control (with "Gap Rs (total, firm first)", "...firm and
  unsure together" and "Gap % (any verdict)"); the supplier page's rupees are summed unrounded (A) and split firm/unsure
  (B); the price popup keeps A's "Fab group price range" and B's cheapest-regular-mill tile. A's range names are in B's text.
- **GP's decisions of 30 Nov:** (a) the thresholds are settings ("keep all as in setting"): `rules/app_settings.py`,
  `store.py` `read_settings`/`change_settings`/`read_setting_log` (files: `app_settings.json`, copied in and exported like
  the rest; databases: `db/010_app_settings.sql`), `/api/app-settings` (read with Prices, changed with "Edit rates": an
  admin or a rates editor), shown and edited on Prices > Calculation settings with who and when and a log. Defaults as built:
  1.5 times on 3 orders; (b) the new rule "Over 30%, under 3 buys": more than `trust_gap_pct` (30) % above should-cost and
  its Fab group with fewer than `trust_gap_purchases` (3) purchases in the last 12 months -> "Tool unsure: few purchases
  behind a large gap" (the reasons name the figures and the settings). The rows of no Fab group are not judged by it. (c)
  Viewers still cannot change status and remarks.
- **On GP's data:** the rule marks 43 purchase-order rows (21 of them Push rows with no other reason), the review's
  MU Ridgeway 2/80s and 2/100s rows among them. MU Ridgeway: firm Rs 18,40,612 on 26 Push before, **Rs 7,25,904 on 20 Push**
  now, with Rs 29,63,418 on 16 unsure Push apart. MU Arc: firm Rs 38,12,407 on 55 before, **Rs 31,56,082 on 51** now, Rs
  23,40,249 on 18 unsure apart; the same on the Suppliers tab, the supplier page and the Dashboard.
- **The cold review of 25aefd6, fixed:** the Dashboard's "Which suppliers are above should-cost?" gives the five mills'
  firm rupees above the range on purchases with the unsure apart (from `/api/suppliers`' new `bought_*` fields, now read
  with the Dashboard's permission), and the median sentence no longer contradicts it; the Suppliers tab shows "Push, firm",
  "Rs paid above range (Push, firm)" and "Push, tool unsure: fabrics, Rs above range (apart)", all sortable, equal to the
  supplier page; the Log tab shows each change once (the browser's own copy of a change is marked as one the server holds),
  "unknown user" where no one is named, times as "30 Nov 2026 at 06:13"; Fab group pages warn when the cheapest regular
  mill is 15% or more below the tool's should-cost (Fab-1993: Arama Tessile Rs 174, -25.3% against Rs 233.05; the popup
  too), the Outliers (ZLOI) cell is a count with "show", and the long ZLOI and other-lines lists are folded (Fab-1993's
  "By mill" from 10,566 px to 489 px); the Fab group search finds Fab-1993's rows (A's); Budget's "With the mill cost sheets"
  says the real reason, a change of either month works the figures out again; the forecast's caveat no longer says "none
  passes today"; the popup's grey dots name the codes actually bought.
- Checks added: `check_server.py` package B (the settings and their defaults, refusals, a change with who/when and the flag
  following it, the new rule on made-up rows and on the data, the suppliers' list bought figures equal to the supplier page,
  db/010 on an upgraded database); `check_browser.py` (the Log tab without duplicates and with the date form, the Suppliers
  tab's firm/unsure columns against the supplier page, the settings card); the assistant's tool `set_trust_settings` (mirrors POST /api/app-settings). **Not yet run: a cold review of this round
  (rule 7); PostgreSQL checks (GitHub's job).**

## UI package B, third round: the second cold review of 5a4fdf6 (30 Nov 2026)

- **HIGH, a new trust reason** (`rules/rightcost.py` `printed_unpriced`): a row whose pattern or description says print but
  whose costing has no printing (not the Printed route, no print method) is "Tool unsure: printed cloth costed without
  printing". The costing is left as it is (costing print-pattern rows on the Printed route would be a costing change: GP's
  word first). On GP's data 149 purchase-order rows carry the reason (134 Piece Dyed, 15 Yarn Dyed); 19 became unsure by it
  alone, 12 of them MU Arc's Push rows (MUFAB0002, +48.3%, among them), so their questions leave the supplier page.
  **MU Arc: firm Rs 19,84,326 on 39 Push, unsure apart Rs 12,34,567 on 30. MU Ridgeway unchanged: firm Rs 7,25,904 on 20,
  unsure Rs 29,63,418 on 16.**
- Benchmark copy leads with "Up to Rs … (an upper bound)", the warnings above it; a group whose median paid is 15% or more
  below should-cost is warned whatever its number of mills (Fab-0456, one mill, −30.8%), on the group page and the popup.
- Phone cards: an unsure row's gap is "Gap Rs (total)", not "Overpaid" in red; the badge wraps.
- Who: off Azure there is no sign-in (`/api/me` says signed_in false), so the Log and the Item tab say "(not signed in)";
  on Azure the record uses `access.identity`, the same header as every other record and the permission check.
- Dashboard: every mill with firm or unsure rupees above the range is listed (not five); the median sentence says its
  "fits poorly" list is about the median, and that the mill's firm Push rows are still counted above (Geervani). While the
  verdicts are worked out after a start it says so, with the seconds waited.
- Supplier page: the second "unsure" is now "Ask break-up, above range". Group page: says Right cost lists only the pilot's
  1,696 purchase-order fabrics (why MUFAB0005 of Fab-1993 is not there); "Codes moved since" folded; the table by mill
  fits at 1280 px ("ZLOI lines"). Fab groups list: "Purchases (all dates)". Exchange rates' "Rates in force" fits at 1280.
  The duplicated "Default" saved search is gone (a merge slip, which had also dropped "Above the range against
  should-cost": restored). Plainer words for the group range's middle half and the order size slab.
- **GitHub's checks on 5a4fdf6 failed in the PostgreSQL move proof**: the SQLite and PostgreSQL moves ran side by side on
  one data folder; the app leaves a note of the move and by design refuses a second, empty database for a moved folder, so
  the two raced for the note and PostgreSQL lost (then everything after it, written out of an empty database, differed).
  Each database now takes its own copy of the folder (`check_server.py` 2b). The move proof now also sets two app settings
  and checks they come in with who and their log, and the write-out gives the same answers. Run here with PostgreSQL
  (port 54329, RIGHTPRICE_CHECK_REQUIRE_POSTGRES=1): ALL OK on files, SQLite and PostgreSQL.
- **Left:** the Prices section's row of page tabs is 41 px wider than 1280 px (it scrolls); it is the shell's navigation, left
  to its owner. Rule 7: this round not yet cold-reviewed.
- **On main (package C) merged in: a tap beside the phone's sheet decided by the finger's position** (GP approved on 30 Nov
  2026, as his Mailhub app does it). Chromium retargets a touch on the dimmed strip just outside the sheet onto the sheet,
  so `web/rightcost.js`'s phone `pointerdown` took it as inside and the sheet stayed open (B's card order exposed it on the
  iPhone SE). It now counts a touch as on the sheet, or on the side panel, only if `clientX`/`clientY` lies inside its box;
  phones only, the computer's side panel unchanged, the click still swallowed. `check_browser.py` taps the strip 4 px left
  of and below the sheet (Prices and the account's menu, iPhone SE and iPhone 13 on its side), for real and as a touch
  aimed at the sheet's own link: the sheet folds and nothing opens.

## UI package B, fourth round: the third cold review of 9c19945 (30 Nov 2026)

"Merge after one fix". All seen on GP's data at :8020; no costing number or rate changed, no server code changed.
- **A fabric's page on the iPhone SE** ran to x 379 on a 320 px screen (title, the "Tool unsure" badge, the Negotiation and
  Log tabs cut off): the header's text column shrinks (`min-width: 0`), the title wraps anywhere, the badge wraps, the four
  tabs wrap to a second row on a phone (44 px each).
- **MU Jade's unsure rupees**: Suppliers tab Rs 3,16,442, supplier page and Dashboard Rs 3,16,446. The tab rounded each row
  to the paisa with `Math.round` (174.35 x 1.1 = 191.785 went up), the server with Python's `round` (191.78). The tab's
  `paisa()` now rounds as Python does (the number's exact decimal value, a tie to even), summed unrounded and rounded once:
  Rs 3,16,446 everywhere.
- **Phone card of an unsure row**: gap % and rupees grey (`.mv.soft`), the band's stripe muted (`.bar.soft`).
- **Suppliers tab with "Tool sure?: Firm" on** (the saved search "Firm verdicts only"): the unsure column says "filtered out"
  and a line above says why, not 0.
- **Phone: Back with the side panel open** left the page. Opening the panel on a phone is now a history step (as the sheets
  are): Back folds it and stays; a sheet opened over it shares its step (one Back closes both); a page picked from the open
  panel takes its step, so Back returns to the page before it. Phones only; the computer's panel unchanged.
- **Phone supplier page**: the unsure rupees beside the tile's big figure are said short as the big figure is (Rs 3.2 lakh,
  the full figure a tap away).
- **Price chart (Fab-1993)**: "x45" sat on "Median paid 241.00". The lines' labels are now measured as drawn (not guessed
  from their letters), and a count tries eight places round its pile, else the one that covers least.
- Left as it is: the Log's "(not signed in)" locally (no sign-in here). Checks: `check_browser.py` "Package B, third
  review" and the phone Back check.
- **Found by the new strip check on a phone on its side** (now branch claude/sleepy-dirac-dknzrp-uiB2, after pull request 41
  merged package B): a tap on the dimmed strip just left of the Prices sheet folded it, but Chromium's touch adjustment
  moved the tap's click onto the side panel's Prices item 2 px away, which the swallowing let through, so the sheet opened
  again. The click of a tap beside is now swallowed wherever it lands; a new tap on the panel clears it (phones only).

## Quote alerts (26 Nov, pull request 19)

A row of the fabric list that needs a look before its price is accepted is flagged: above its usual range (by
at least half a per cent of should-cost, `ALERT_MIN_ABOVE`), the mill's own sums off, repeating an order already
on the list, or quoted more than 30% below should-cost. Shown on the Bulk upload screen as soon as the sheet is
read, first on the Dashboard (three uploads, three rows each, the rest folded), as a count on the Right cost
rail item, as a column, filter and chip in Right cost, and on the fabric's Negotiation tab. `/api/alerts`,
`/api/alerts/seen`; the seen list is `alerts_seen.json` beside the rate master. No e-mail or push.

- An alert goes when marked seen (shared; one or all can be brought back), when its row is removed, or when its
  price is agreed in the tracker. Recording the mill's quote alone does not clear it.
- Alerts are worked out afresh from the list as it stands, on today's rates: a corrected sheet makes the older
  row say "an older row ... a newer row is on the list at Rs ...".
- A repeated row keeps its price flags; its rupees are not added to the totals. The two totals (above the ranges;
  the mills' own sums) overlap and the heading says so.
- Both rows of a repeated order carry the warning: the older one ("repeats" or "an older row"), and the newer
  one ("the same order is already on the list as ...", saying if that row is agreed or seen), so a sheet just
  uploaded says so at once. A fabric agreed before a re-quote arrived keeps its gain in "Won"; a repeated row is
  left out only when the row it repeats has a negotiation of its own (`_list_duplicates(blocking=True)`).
- Quantities typed as text ("5000 mtr", "3,333") are read (`_qty`).
- Left as they are: the pack and Right cost still call the *older* of two identical rows the duplicate; a repeat
  row cannot have its own negotiation unless it had steps before the repeat arrived; a quote a paisa above its
  range shows Push in the list though it raises no alert; a negative quantity changes the should-cost; the upload
  notice does not say which older rows a corrected sheet has turned into "older row" alerts; removing a row on
  the Bulk upload screen moves the rail count only at the next half-minute look.
- **Speed**: `list_view` and `costs` keep their answer while the fabric list, the rate master and the purchase
  history are unchanged (`_state_key`, `_list_memo`, `_costs_memo` in `server.py`). Anything that changes rows it
  got from them must work on copies. Before this, pages polling every half minute cost 3 to 6 seconds each time.

## Negotiation tracker: how it behaves now

- The **first quote** is the mill's first "Mill's quote" or revised quote, never our counter or the agreed price.
  Steps run by date; on one day the mill's quote comes first and the agreed price last. A step after an
  agreement opens it again ("Open again").
- **Not counted as won**: open negotiations; an agreed price with no mill quote, or no metres; a fabric with a
  step to check (a price more than twice or under half the should-cost or the first quote, `FAR` in `server.py`;
  a counter above the mill's price; an agreed price dated before the first quote); a list row that repeats
  another order (its tracker sends the buyer to the other row). The Dashboard names the fabrics to check.
- Entry: prices outside Rs 1 to 50,000 and dates in the future or more than two years back are refused; a
  price more than 1.5 times or under two thirds of the should-cost, or a quarter away from the first quote, is
  asked about once ("press Record again"). A page that has not seen the latest step cannot record over it (409).
- A mill written two ways is one mill (`mill_key`). Losses inside a net gain are shown apart.
- The brief on the Negotiation tab follows the tracker's price (agreed, or the mill's latest) and says so; with
  a counter recorded it says "do not open above it". Removed steps are kept for the Log tab; on Azure each step
  carries the signed-in person's name.
- Pages re-read the shared steps every half minute and when the window is looked at again.
- GP's decision, 26 Nov: the per-browser Status column stays as it is (a personal label), though it can disagree
  with the tracker.

Left as they are (told to GP): the list's "Against range" verdict is on the row's own price, so a fabric agreed
lower still shows Push there (the Negotiation column beside it shows the agreement); the mirror rule for the
opening price can give an opening figure only paise below a quote that is just above the range; a plausible
typo inside the thresholds above is not caught; the Negotiation column needs a sideways scroll in the phone's
list view (cards show it); the Log timestamps are in the browser's format.
- `python check_engine.py` and `python check_server.py` both print ALL OK.
- GP confirmed the live site by eye after pull request 15 ("looking fine"). **Not confirmed by eye since.**

## Negotiation tracker (26 Nov)

GP asked on 26 Nov for five builds in order: the negotiation tracker, a supplier page, quote alerts, email
drafting with the Claude API, and an MCP server so an AI assistant can use RightPrice.

The tracker: on each fabric's Negotiation tab in Right cost, record each step (the mill's quote, our
counter, a revised quote, the agreed price) with date and note. It shows where it stands, what was won
against the first quote (per metre and on the metres), and where the price ended against should-cost.
A "Negotiation" column in Right cost, and a "Won in negotiation" panel on the Dashboard by mill. Kept on
the server (`negotiations.json` beside the rate master), so everyone sees the same steps.

## Also in other notes and the history

Sections that mention this block's files (`rightcost.py`, `fabric_list.py`, `alerts.py`, `tracker.py`, `items.py`, `mill_sheet.py`):

- [New front end (started 24 Nov 2026)](FE-Shell.md#new-front-end-started-24-nov-2026) (FE-Shell)
- [What the tool is now](../HISTORY.md#what-the-tool-is-now) (history)
- [Waiting on the owner](../HISTORY.md#waiting-on-the-owner) (history)
