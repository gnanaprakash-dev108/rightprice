# Dec 11 build: questions for GP after the check round (12 Dec 2026)

Only what changes a should-cost or a rate, who may see or do something, or deletes or rewrites data, or a rule the
code shows cannot work (CLAUDE.md rule 8). Reply "all R", or "all R except 3b". The first option is the recommended one.

1. Negotiation desk when two people quote the same fabric from the same mill. The desk keeps one shared row per
   group and mill, built on the newest quote across everyone (desk.py sync, _live, view). If B quotes after A, the
   row holds only B's line, while A's own line stays in A's own Right cost totals (H7).
   a. (R) Keep the desk as today (D5): the row follows the newest quote, so it shows to B (and admins), not to A.
   b. Work the desk out per person, so A also sees a row for A's own quote (this is "a desk row per buyer", on the
      Later list).
2. A Placeholder row on the rate sheets where only one figure is changed. Basis is kept per row, not per figure
   (Class_Defaults' Default / Any row holds 7 figures). Saving one changed figure with a source marks the whole row
   as real, so fabrics on its other, unchanged figures can move from Ask break-up to a verdict.
   a. (R) As your Settled line: the row takes the source and is no longer a Placeholder; the sheet warns before Save
      "This row's other figures will count as checked too".
   b. The row stays a Placeholder until every figure on it has been changed and saved.
3. Freight's Factory location is stored per supplier code, not per lane (freight.py supplier_location). Typing it on
   one lane changes it for every lane of that code, and so which freight rate their purchases find.
   a. (R) Typing it on one lane fills the same location on every lane of that code at once (shown before Save); two
      different locations for one code in one Save are refused.
   b. Keep the location off the sheet (only through the Excel template, as today).
4. × on a Standard row that a mill's card has its own figures for: the card's figures for that row would be dropped
   without a word (mill_cards.apply skips rows that are gone).
   a. (R) Refuse the ×, naming the mills whose cards use that row.
   b. Warn, then remove the row and those card figures.
5. Supplier cost ratios: + Row for a second year of a supplier already listed is refused today ("appears twice"),
   because repeats are checked on Supplier alone (rules/rates.py:174).
   a. (R) Check repeats on Supplier and Year together, so each supplier can have one row per year.
   b. Keep one row per supplier; a new year replaces the old figures.
6. Owner of lines with no clear record.
   a. (R) A batch still "Ready to import" when this goes live: its lines are the batch owner's when imported (not the
      importer's). A line with no costing row yet takes the e-mail in its quote's "added by", else nobody's.
   b. Both nobody's (seen only by those who see everyone).
7. A bulk file that names no mill, with the Mill box left blank: today its lines are added with no supplier; under
   I2 every line fails "Supplier missing".
   a. (R) As I2: not added, "Supplier missing".
   b. Added with no supplier, as today.
8. A mill's own price sheet (not the RightPrice template), checked through the column mapping: which columns must a
   line have?
   a. (R) The same inputs as the template (fabric code, route, weave, warp and weft yarn, EPI, PPI, finished width,
      supplier), read through the sheet's mapped columns; a line missing one is not added, with its reason.
   b. Mill sheets keep today's rule: a line that cannot be costed is kept as Not costed.
9. "Uploaded by" names (Right cost and Uploads).
   a. (R) Only whoever sees everyone gets the column, the filter and people's names; others' answers carry no owner
      names (names otherwise reach people without Users and roles).
   b. Everyone sees the column (only their own name would show).
10. "Upload purchase file" button on Order › Order: the upload needs do:upload_purchases, but the page it opens
    (#purchase-files) needs page:purchase_files.
    a. (R) Show the button only to someone who has both.
    b. Show it for do:upload_purchases and give that permission the page too.
11. Side effects of part L (no shrinkage on the warp), checked on the made-up rates. Every should-cost per metre goes
    down (all 32 of the golden set, by 1.4% to 2.6%), but the cloth's weight goes down more, so:
    - should-cost per kg goes up a little for every fabric (G02 529.78 to 531.91): per-kg purchase lines and Rs/kg
      columns move up;
    - a quote typed in Rs/kg turns into a lower Rs/m (about 2.7% less), as kg/m comes from GSM; freight per metre too;
    - GSM against the PLM weight moves about 2.7%, so some 5% weight warnings may switch on or off.
    a. (R) Accept: they follow from your rule (the cloth weighs less). Each is listed in the PR, not treated as a bug.
    b. Stop and keep per-kg figures on the old weight (two weights in the method: not recommended).
12. Figures stored when they were made: an upload's line-by-line Should-cost (Uploads side panel) and quote history's
    should-cost at the time. The brain re-costs saved costings, not these.
    a. (R) Leave them as written: they record what was shown that day. Right cost and every live figure update.
    b. Rewrite them on the new method.
13. "Bring in a yarn list" with a Rs/kg in the file. K16 says both "every added row gets Rs/kg blank" and "a Rs/kg in
    the file needs a source; without one it is kept as a Placeholder" (and the blend template, unlike K16 says,
    refuses a price with no source).
    a. (R) A Rs/kg in the file is saved: with the source typed beside the file as its Basis; with no source, kept as
       "Placeholder: from <file name>". Rows with no Rs/kg are blank.
    b. Refuse rows with a Rs/kg and no source, as the blend template does.
    c. Ignore the file's prices: every added row is blank; prices are added later one by one.

## GP's answer (12 Dec 2026)
"ok start Build": the build goes on with every recommended answer (R) above, as rule B6 says. GP can change any of them
before the merge. Azure "Always on" is already on (GP, 12 Dec 2026).
