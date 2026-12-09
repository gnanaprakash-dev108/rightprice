# IA v3: questions before the build (9 Dec 2026)

Found in the check round: the spec, the pictures and CLAUDE.md compared with the code. Each question has the
recommended answer first (**R**). Reply "all R", or "all R except 7b, 21c".

Checked and correct: Qlty-1 177.16 (made-up) and 177.43 (GP's rates); the Mill A test 180.19 (Sizing and weaving 36.36,
wastage 9.73, overhead 8.98, margin 11.79); 22 sheets = 4 + 14 + 4; Yarn prices 45 = 27 cotton + 18 blends (cotton =
starts with "Cotton" or "Organic Cotton", as the Blend yarns page counts today).

## Side panel, look, Right cost (B, C, G)

1. **Pop-up title.** Picture 01 shows "Market prices" at the top of its pop-up; B2 says no heading.
   **R a:** a title in every pop-up, no group headings in Market prices or Rates and settings. b: no title anywhere.
2. **Download Excel.** Today's "Download Excel ▾" button holds 6 files (break-up, Negotiate first, Mills, What-if,
   Desk, One workbook); the ⋮ only has one file.
   **R a:** the ⋮'s Download Excel opens today's ▾ menu; the Desk and What-if tabs get it in their own ⋮. b: one file only.
3. **Tabs shown to admins first** (the Calculator switch). While it is on "admins", a Buyer would lose the Negotiation pack.
   **R a:** Compare shows for whoever may Compare, Group items for everyone; a role with the pack but no Desk tab gets
   "Negotiation pack" in the Items ⋮. b: every tab after Items follows the switch.
4. **New cost on a phone.** After the change a phone has no way into New cost.
   **R a:** a small navy "+ New cost" at the right of Right cost's tab row. b: a round "+" above the bar. c: first line of the ⋮.
5. **Home-screen app start page.** Today it opens New cost over Home.
   **R a:** opens Home, nothing over it. b: opens Right cost with New cost open. c: as today.
6. **Ticked rows.** Today's ticked-rows bar has "Open in Create cost", "Negotiation pack for the ticked rows" and, with 2
   ticked, Compare.
   **R a:** keep all three in the ticked-rows bar. b: drop them.
7. **Right cost heading.** Today: crumb, "Right cost ▾" and a grey subtitle.
   **R a:** plain "Right cost" as picture 04; the "being brought up to date" note becomes a small chip by the count, only
   while true. b: crumb "Right cost › Items" like other pages. c: as today.
8. **New cost button elsewhere.** Today it shows on Home, the account pages, Quote uploads, Meeting sheet and Club orders.
   **R a:** only on Right cost. b: also on Home. c: everywhere but Market prices and Rates and settings.
9. **Link colour.** #0b7f83 on the cream page is 4.2:1, under the 4.5:1 the spec checks.
   **R a:** links #0a777b (looks the same); fabric codes in the link colour; in dark, links aqua #2bb9bd.
   b: #0b7f83 on white cards only, navy elsewhere. c: keep it and relax the check.
10. **Folded panel on hover.** **R a:** opens at once (no separate name label); on a touch screen the first tap opens the
    panel, the second opens the page. b: a name label first, the panel opens after 0.4 s. c: a tap opens the page.
11. **Phone card gap.** **R a:** Rs per metre and % as picture 08; the colour key of the 8 cost groups once above the
    cards; "Tool unsure: why" in grey on unsure cards. b: total Rs and %, no key.
12. **Should-cost's second line when freight is not set.** **R a:** "freight not set" in grey. b: the same figure "with freight". c: nothing.
13. **People's saved column choices.** **R a:** everyone starts from picture 04's Costing view (old choices dropped once).
    b: today's choices become their Costing view.
14. **Cost groups add up.** Each group is rounded to paisa, so on some fabrics the 8 shown figures add up 0.02 off
    (Qlty-1 is exact). **R a:** the check allows ± 0.05. b: nudge the biggest group so they add up (changes a figure).
15. **Word count "after 0".** The spec file itself and docs/QUESTIONS_FOR_GP.md (your past answers) contain "Prices >".
    **R a:** leave them as history, out of the count. b: rewrite them too.
16. **Old links to one table.** e.g. #rates/Weaves (now Calculation settings), #settings/Mill_Tier (now Rate card),
    #forecast/sources and /mills (now Bring in prices). **R a:** each opens the chip or tab that now holds it.
    b: the top of its new page.
17. **List view's template values** need one new read-only server address (each row's template columns).
    **R a:** add it under Right cost's permission, in track 5; no figure changes. b: read through Compare's address
    (roles without Compare see blanks).
18. **Conversion price by construction** (the second table on the Mills tab). **R a:** leaves the screen; the Claude tool and
    the Mills Excel keep it. b: a chip on the Negotiation desk. c: a folded card under What-if.
19. **App icon and browser bar.** Still green with an amber R. **R a:** aqua square, navy R, navy browser bar. b: as today.
20. **Label beside the initials** in the open panel. **R a:** "Profile" as picture 01. b: "Settings and account" as today.
21. **Phone bar with Rates hidden** (Viewer). **R a:** Right cost stays the raised centre, the others spaced evenly.
22. **Browser tab title.** **R a:** "Yarn prices · Market prices - RightPrice". b: "Yarn prices - RightPrice" as today.
23. **Account menu headings** ("Settings", "Purchases", "Account"). **R a:** drop all three. b: keep "Settings" and "Account".

## Market prices, Rates and settings, mill cards (D, E, F)

24. **When Standard rates change later, does a mill's card follow?** **R a:** the card keeps only the figures changed on
    it; every other figure (and any new row, e.g. a new finish) follows Standard. "3 rates differ" means only what was set
    for that mill. b: copied once, never follows (new Standard rows added at Standard's figure). c: copied once, never
    follows, rows included (a costing can then stop on a missing row).
25. **Basis on a mill's card** (a Placeholder basis makes "Tool unsure"). **R a:** a figure changed on a card asks its
    source, which becomes that row's Basis. b: copies Standard's Basis, edited separately. c: card rates never count as placeholder.
26. **Purchases bought from 2 mills.** The brain costs each code once. **R a:** the card of the mill most metres came from
    (the mill its row already shows). b: each mill's lines on its own card. c: Standard when more than one mill.
27. **Other places that cost with rates** (What-if, meeting sheet break-up, Club orders, supplier page, fabric page by
    month, Fab group pages, Fabric cost ahead rows with a Supplier, Compare, Cost template, Claude's cost_fabric).
    **R a:** all follow the mill named on the row, so a row's What-if and break-up start from the should-cost it shows.
    b: only the three in F5; the rest stay on Standard and say so.
28. **Mill cost sheets for a mill with a card.** **R a:** compared with that mill's card, and its drafts apply to that
    card; mills without a card as today. b: everything against Standard as today.
29. **Freight with Standard picked.** **R a:** every lane as today, plus the Default Rs per kg line. b: only the Default.
30. **Freight's picker.** **R a:** lists every mill with a lane. b: only mills with a card.
31. **When the Default freight applies.** **R a:** whenever no lane rate is found for that line. b: only for a mill with no lane.
32. **Default freight dated?** **R a:** yes, like a lane (valid from, history). b: one figure with versions.
33. **Mill sheet terms** (already one row per mill; never in a should-cost). **R a:** one table for all mills; with a mill
    picked that chip says "the same for every mill" (a card holds 13 tables). b: on each card.
34. **Viewer and Mill cost sheets.** A Viewer has Mill cost sheets today, now inside Rates and settings.
    **R a:** Viewer loses Mill cost sheets by default, so no Rates menu. b: Viewer sees the menu with Mill cost sheets only.
35. **Picker on Calculation settings** (only Finishing shrinkage is per mill). **R a:** General shows shrinkage as Standard,
    the mill and the difference; the rest says "one for all mills". b: only the shrinkage row. c: no picker there; edit a
    mill's shrinkage on its Rate card (Finishing chip).
36. **Parts of Blend yarns and Yarn forecast with no place.** **R a:** "Add a yarn" goes in the Blends Edit; "The prices
    asked for" and "Every change" become folded cards under the table; Confirmed and Ne in the Columns panel; "Price sites'
    data" goes with Our mills' prices on Bring in prices; Fibre shows the blend as written. b: drop what the spec doesn't list.
37. **Roles' saved choices for the new page:rates.** **R a:** worked out in code (no saved choice follows page:prices,
    Viewer left out); nothing written. b: a one-time write.
38. **"3 rates differ" and one Edit per chip.** **R a:** the count for the chip shown (whole card's in the picker); one
    chip's save is one version, all its tables or none. b: whole card; one version per table.
39. **Removing a card.** **R a:** whoever edits rates may remove one; the mill goes back to Standard and the card stays in its
    versions; Go back stays Admin-only. b: never removed.
40. **Matching a mill to its card.** **R a:** by mill key everywhere; Create cost's Supplier box suggests the supplier list
    and says "Mill A's card" when one matches. b: by name as typed.
41. **Two things named "rate card".** Quote uploads has a "Mills' rate cards" table (read from mills' own price sheets).
    **R a:** rename it "Mills' sheet terms read". b: keep.

## Uploads, Bulk upload, 7 AM alert (H, I)

42. **A quote sheet in a layout RightPrice doesn't know** (today it asks which column is which). **R a:** when dropped, the
    pop-up shows today's column form; Check the file starts once chosen. Validation Failed only when the file can't be read
    (not Excel, empty, no fabric rows, too big). b: a "Needs columns" status in the side panel. c: any other layout fails.
43. **A batch waiting for Import.** **R a:** the file is held on the server until Import; not imported in 30 days → "Expired";
    Import by the uploader or Admin; a file with nothing to import goes to Completed ⚠ with no Import button; after Import
    the side panel adds "Imported: N added". b: kept forever. c: plus a Discard button.
44. **Yarn Bring in prices** (read, choose columns, edit, Add). **R a:** the row is made when Add is pressed; lines = rows
    sent, passed = added, failed = left out; read but never added shows nothing. Web page and price service get rows too
    (the address as file name), dated rates too. b: row made when read, In Progress until Add.
45. **What Validation Failed means.** Picture 07 shows it with 18 | 18 lines. **R a:** nothing was saved because of the file
    (unreadable, wrong or out-of-date template, one bad exchange-rate row, too big, every line refused); lines counted where
    read. A blend file waiting for "confirm large changes" makes no row until confirmed. b: only an unreadable file; every
    line refused shows Completed ⚠ (picture 07 changes).
46. **Lines, failed and passed for other objects.** **R a:** Purchase file: rows / not read / rest; Fab library: rows / no
    code / rest; Mill cost sheet: rows / could not be read / rest; Freight: rows / rejected / added; Exchange rates: rows /
    0 / entered; Blend template: rows / refused / taken; Cost template: rows / error / costed; Fabric list: as quotes.
    "done | —" while a total isn't known yet; "read again" puts the same row back to In Progress.
47. **Uploads that keep rows at once** (Claude's quote upload, Fabric list). **R a:** straight to Completed with their counts;
    the side panel lists left-out lines with why. b: through the job with an Import step (changes Claude's tool).
48. **Detail from today's check** (what the file holds, New / Updates yours / Repeat, terms, the mill sheet's rate-card
    line, price and metres per line). **R a:** one summary line on top of the side panel; Status keeps the full why;
    Quoted Rs/m and New/Update as hidden columns in Columns. b: exactly picture 07.
49. **Mill box with Freight included ticked.** **R a:** fills rows with no Supplier, as today; a warning if rows name other
    mills. A file where some rows name no mill shows Mill. b: replaces every row's Supplier.
50. **The (+2) in the 7 AM message.** Yarn rates move rarely; cotton is entered on odd days; USD monthly. **R a:** against the
    figure this person's previous morning message carried; the date in "No new yarn prices since" = the day a chosen figure
    last changed; a cotton or USD figure older than 7 days shows its date. b: against the price at the end of the previous
    calendar day. c: against the previous different reading.
51. **Which yarn figure.** **R a:** the yarn master's rate (what the Yarn prices tab shows). b: today's costing rate where a
    price source gives one.
52. **Who may turn on the alert, and what they pick.** **R a:** anyone who may open Market prices; any yarn in the master,
    Shankar-6 and any currency with a rate; Log out (or a person removed) turns the device off. b: only the 5 named; devices
    stay on until Turn off.
53. **Times on the Uploads page.** **R a:** India time, 12-hour, as picture 07. b: as stored.
