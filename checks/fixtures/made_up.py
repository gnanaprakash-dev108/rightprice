"""Made-up test data for the checks (part F1, 1 Dec 2026: the checks no longer read GP's files: the first test's 1,696
fabrics, the 3-month purchase file and the PLM extract were retired from the repository). Every code, mill, price and
date here is invented; nothing is taken from GP's data. Deterministic: the same files every run.

    library_csv()      a PLM fabric code list in the Fab library's 26 columns (rules/fab_library.py COLUMNS), as a .csv
    po_xlsx()          a purchase-order export in SAP's shape (the columns rules/purchases.py reads), as an .xlsx
    mill_sheet_xlsx()  a mill's own price sheet in its 41 columns (mill_sheet.COLUMNS, part F2), as an .xlsx
    own_layout_xlsx()  a quote sheet in a mill's own layout, read through a column mapping (part F2), as an .xlsx

The purchases (GP's series of 1 Dec 2026): bulk orders (331...), samples (321...), returns to the supplier (930...), and
rows of series that are not kept (530 stock transfers, 371 letters of intent, 441) which an upload skips and counts.
Seven fabric types (route and weave group) with 24 fabrics each, so the fit by fabric type has its categories (20 or more
fabrics each), and the special codes below for the rules the checks test."""
import csv
import io
import random

# The example fabric (Qlty-1, masters.EXAMPLE_ROW) on a FRESH made-up rate master (tools/make_up_masters.py), Rs a metre: the one
# copy every check shares (10 Dec 2026). For golden checks on a new database only (check_engine.py, the smoke test, a check app of
# its own before it changes anything); a check on a database other checks share compares with /api/cost's figure at the time.
# GP's cost table, 14 Dec 2026: the cost table's rates and rules; Class_Defaults' rows moved to the weave types (Dobby/Matt's to
# "Satin, sateen, dobby up to 8 shafts" and "Dobby above 8 shafts"), so Qlty-1's overhead, margin and process wastage come from
# its own row. GP, 15 Dec 2026 (wastage in three stages): its 6.5% wastage is the weaving wastage, on the woven cloth (Rs 153.15)
# only, not on its finishing (Rs 12.46): wastage 10.76 -> 9.95, margin 13.04 -> 12.98; yarn dyed takes no final process wastage
QLTY1 = 198.48
# its 8 cost groups, in /api/costs/groups' order (Right cost's Costing view, IA v3 part G14), on the same fresh master; they add
# to 198.48 (GP's answer 14: within +-0.05, each group rounded on its own)
QLTY1_GROUPS = (70.60, 29.48, 53.07, 12.46, 9.95, 9.94, 12.98, 0.00)

COLUMNS = ["article_code", "article_lifecyclestage_name", "article_productgroup_name",
           "article_productsubcategory_name", "article_division_name", "article_cust_dyemethod_name",
           "article_cust_blend_name", "article_cust_weight", "article_cust_weight_uom",
           "article_cust_weavetype_name", "article_cust_developmentpurchasecost",
           "article_cust_developmentpurchasecost_currency", "article_cust_source_name",
           "article_cust_finishedwidth", "article_cust_finishedwidth_uom", "article_cust_genericname_name",
           "article_supplier_name", "article_cust_patterndetails_name", "article_cust_pattern_name",
           "article_cust_finish_name", "article_cust_rfdindigo_name", "article_cust_epi", "article_cust_ppi",
           "article_cust_yarndetails_name", "article_cust_warpcount", "article_cust_weftcount"]
PO_COLUMNS = ["Purchasing Document", "Plant", "Document Date", "Item", "Material", "Short Text", "Purchasing Doc. Type", "Order Quantity",
              "Order Unit", "Net Price", "Name of Supplier", "Currency", "Deletion Indicator"]

# invented mills, as SAP writes "Name of Supplier": a vendor number and a name; one mill under two vendor numbers
MILLS = ["1290001    KAVERI WEAVES LTD", "1290002    TUNGA COTTON MILLS", "1290003    SHARDA LOOMS PVT LTD",
         "1290004    NILGIRI FABRICS LIMITED", "1290005    KOSI TEXTILES", "1290006    PALAR MILLS LIMITED", "1290007    PALAR MILLS LIMITED"]
PLANT = "F011 MADE UP PLANT ONE"            # a receiving plant: what a stock transfer's supplier column holds

# the seven fabric types: (dye method, weave, base price Rs/m), each in three constructions (warp, weft, EPI, PPI)
# (each type's typical price of its 40s cloth, near the tool's should-cost on the rate master that comes with the code; a
# finer cloth dearer by the factor in CONSTRUCTIONS). Made up, chosen so most fabrics land within 10% of should-cost.
# About 2.2% lower since GP, 12 Dec 2026 (no finishing shrinkage on the warp), as the should-costs went: until then
# 177, 168, 177, 181, 173, 152, 156. GP's cost table, 14 Dec 2026 (Class_Defaults' rows moved to the weave types): the yarn
# dyed twill, oxford and dobby up by their should-costs' move (+2.8%, +2.8%, +6.1%), from 164, 173 and 177
TYPES = [("Yarn Dyed", "Plain", 173), ("Yarn Dyed", "Twill", 169), ("Yarn Dyed", "Oxford", 178), ("Yarn Dyed", "Dobby", 188),
         ("Piece Dyed", "Plain", 169), ("Piece Dyed", "Twill", 149), ("Piece Dyed", "Satin", 153)]
CONSTRUCTIONS = [("40", "40", 132, 84, 1.0), ("2/80", "2/80", 144, 100, 1.73), ("30", "30", 110, 76, 1.06)]
PER_TYPE = 24           # fabric codes of each type (8 colours of each construction)

# the special codes and what each is for
PRINT_PD = "MUPRT001"       # Piece Dyed, PLM pattern Print: costed on the Printed route (GP, 30 Nov 2026)
PRINT_YD = "MUYDP001"       # Yarn Dyed, "Yarn Dyed Checks With Print": Yarn Dyed with a Rotary print added
CHAMBRAY = "MUCHB001"       # a PLM pattern not on the tool's list: costed as Solid, "the fabric's pattern fields disagree"
INCOMPLETE = "MUINC001"     # no EPI in the PLM: not grouped, not costed, on the codes-to-complete list
BLEND = "MUPVB001"          # polyester viscose: not 100% cotton, not costed
KNIT = "MUKNT001"           # a knit: not a woven fabric
NOT_IN_LIBRARY = "MUNOL001"  # bought, but not in the Fab library
SAMPLE_ONLY = "MUSMP001"    # only sampled (321): kept apart, no price
RETURNED = ("MUYD0101", "MUPD0201")    # codes with lines returned to the supplier (930)
TIE = "MUTIE001"            # bought in two months with the same metres: costed on the earlier month, and says so
SLUB = ("MUSLB001", "MUSLB002", "MUSLB003")     # Cotton Slub 20S (a placeholder yarn), bought in Oct 2026: the dated rates' checks
# codes in the library but never bought here: stage 2's checks buy them in their own made-up files
STAGE2 = {"A1": "MUS2A001", "A2": "MUS2A002", "A3": "MUS2A003", "B1": "MUS2B001", "INC": "MUS2I001"}


def _code(route, i):
    return ("MUYD" if route == "Yarn Dyed" else "MUPD") + f"{i:04d}"


def _spec(code, route, weave, warp, weft, epi, ppi, width_cm=147, finish="Normal", pattern="Solid", blend="100%Cotton", group="Woven"):
    return {"article_code": code, "article_lifecyclestage_name": "Bulk", "article_productgroup_name": group, "article_productsubcategory_name": "Shirt",
            "article_division_name": "Made Up Division", "article_cust_dyemethod_name": route, "article_cust_blend_name": blend,
            "article_cust_weight": "130", "article_cust_weight_uom": "gsm", "article_cust_weavetype_name": weave,
            "article_cust_developmentpurchasecost": "", "article_cust_developmentpurchasecost_currency": "INR", "article_cust_source_name": "",
            "article_cust_finishedwidth": str(width_cm), "article_cust_finishedwidth_uom": "cm", "article_cust_genericname_name": weave,
            "article_supplier_name": "Made Up Mill", "article_cust_patterndetails_name": pattern, "article_cust_pattern_name": pattern,
            "article_cust_finish_name": finish, "article_cust_rfdindigo_name": "Not Applicable", "article_cust_epi": "" if epi is None else str(epi),
            "article_cust_ppi": str(ppi), "article_cust_yarndetails_name": "Single Ply", "article_cust_warpcount": warp, "article_cust_weftcount": weft}


def fabrics():
    """[(spec, base price, the type's route and weave)] of every fabric of the seven types, then the special ones."""
    out, n = [], {"Yarn Dyed": 0, "Piece Dyed": 0}
    for route, weave, base in TYPES:
        for k in range(PER_TYPE):
            warp, weft, epi, ppi, dear = CONSTRUCTIONS[k % 3]
            n[route] += 1
            pattern = "Check" if route == "Yarn Dyed" and k % 2 else "Solid"
            out.append((_spec(_code(route, n[route] + (100 if route == "Yarn Dyed" else 200)), route, weave, warp, weft, epi, ppi, pattern=pattern),
                        round(base * dear), (route, weave)))
    special = [(_spec(PRINT_PD, "Piece Dyed", "Plain", "40", "40", 132, 84, pattern="Print"), 205),
               (_spec(PRINT_YD, "Yarn Dyed", "Plain", "40", "40", 132, 84, pattern="Yarn Dyed Checks With Print"), 215),
               # above its range (Push, the tool unsure): Rs 175 until the rate master was made up (repo clean-up, 4 Dec 2026)
               (_spec(CHAMBRAY, "Yarn Dyed", "Plain", "40", "40", 132, 84, pattern="Yarn Dyed Chambray"), 195),
               (_spec(INCOMPLETE, "Yarn Dyed", "Plain", "40", "40", None, 84), 170),
               (_spec(BLEND, "Piece Dyed", "Plain", "40", "40", 132, 84, blend="65%Polyester 35%Viscose"), 150),
               (_spec(KNIT, "Piece Dyed", "Plain", "40", "40", 132, 84, group="Knit"), 120),
               (_spec(SAMPLE_ONLY, "Yarn Dyed", "Twill", "40", "40", 132, 84), 190)]
    # three codes each alone in its Fab group (a construction of its own), widths in centimetres: a check corrects their specification
    special += [(_spec(f"MUONE00{k}", "Yarn Dyed", "Twill", "40", "40", 150 + 4 * k, 96, width_cm=148 + k), 190) for k in (1, 2, 3)]
    special += [(_spec(TIE, "Piece Dyed", "Twill", "40", "40", 128, 80), 150)]
    special += [(_spec(code, "Yarn Dyed", "Plain", "20SLUB", "20SLUB", 96, 60), 160) for code in SLUB]
    out += [(s, p, None) for s, p in special]
    return out


def library_rows():
    rows = [f[0] for f in fabrics()]
    rows += [_spec(STAGE2["A1"], "Piece Dyed", "Twill", "40", "40", 136, 90, width_cm=145),
             _spec(STAGE2["A2"], "Piece Dyed", "Twill", "40", "40", 136, 90, width_cm=145),
             _spec(STAGE2["A3"], "Piece Dyed", "Twill", "40", "40", 136, 90, width_cm=145),
             _spec(STAGE2["B1"], "Yarn Dyed", "Oxford", "2/80", "2/80", 150, 90, width_cm=147),
             _spec(STAGE2["INC"], "Yarn Dyed", "Oxford", "2/80", "2/80", None, 90, width_cm=147)]
    return rows


def library_csv(rows=None):
    """The made-up PLM fabric code list, as a .csv the Fab library reads."""
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=COLUMNS)
    w.writeheader()
    for r in rows if rows is not None else library_rows():
        w.writerow(r)
    return buf.getvalue().encode()


def _desc(spec):
    return f"100% COTTON {spec['article_cust_warpcount']}X{spec['article_cust_weftcount']} {spec['article_cust_epi']}X{spec['article_cust_ppi']} {spec['article_cust_weavetype_name'].upper()}"


def po_rows():
    """The made-up purchase-order lines: (series, doc type, code, supplier, date, metres, price) as SAP rows."""
    rnd = random.Random(20261201)
    months = ["2025-12", "2026-01", "2026-02", "2026-03", "2026-04", "2026-05", "2026-06", "2026-07", "2026-08", "2026-09", "2026-10", "2026-11"]
    rows, po = [], {"331": 3310000000, "321": 3210000000, "930": 9300000000, "530": 5300000000, "371": 3710000000, "441": 4410000000}

    def line(series, dtype, spec_code, desc, sup, day, qty, price, item=10):
        po[series] += 1
        rows.append({"Purchasing Document": str(po[series]), "Plant": "F006", "Document Date": day, "Item": item, "Material": spec_code,
                     "Short Text": desc, "Purchasing Doc. Type": dtype, "Order Quantity": qty, "Order Unit": "M", "Net Price": price,
                     "Name of Supplier": sup, "Currency": "INR", "Deletion Indicator": None})
    for i, (spec, base, kind) in enumerate(fabrics()):
        code = spec["article_code"]
        if code == SAMPLE_ONLY:
            continue
        if code == TIE:                     # the same metres in Sep and Oct 2026
            line("331", "BO", code, _desc(spec), MILLS[3], "2026-09-10", 1000.0, 150.0)
            line("331", "BO", code, _desc(spec), MILLS[3], "2026-10-10", 1000.0, 152.0)
            continue
        if code in SLUB:
            line("331", "BO", code, _desc(spec), MILLS[4], f"2026-10-{12 + SLUB.index(code)}", 800.0, 160.0)
            continue
        mills = MILLS[i % 5], MILLS[(i + 2) % 7]
        for j in range(1 + i % 3):              # one to three purchases, in different months, from one or two mills
            day = f"{months[(i * 5 + j * 4) % 12]}-{5 + (i + j) % 20:02d}"
            # most within a few per cent of their type's price; one fabric in eight priced well above it (a Push to find)
            price = round(base * ((1.32 if i % 8 == 3 else 0.97) + 0.07 * rnd.random()), 2)
            line("331", "BO", code, _desc(spec), mills[j % 2], day, float(500 + 250 * ((i + j) % 9)), price)
    line("331", "BO", NOT_IN_LIBRARY, "100% COTTON 40X40 FABRIC", MILLS[0], "2026-06-10", 900.0, 180.0)
    for k, (spec, base, kind) in enumerate(fabrics()[:12] + [f for f in fabrics() if f[0]["article_code"] == SAMPLE_ONLY]):
        line("321", "BA", spec["article_code"], _desc(spec), MILLS[k % 5], f"2026-0{1 + k % 9}-12", 30.0, round(base * 1.3, 2))
    for k, code in enumerate(RETURNED * 2):
        # below 0, as SAP's file gives a return (GP, 17 Dec 2026: kept as given, shown in brackets)
        line("930", "RK", code, "RETURN TO SUPPLIER", MILLS[0], f"2026-0{3 + k}-20", -200.0, 150.0)
    for k in range(6):                          # stock transfers between plants, letters of intent, and a 441 BF: not kept
        line("530", "YB", _code("Yarn Dyed", 101 + k), "TRANSFER", PLANT, f"2026-07-{10 + k}", 100.0, 160.0)
    for k in range(4):
        line("371", "ZLOI", _code("Piece Dyed", 201 + k), "LETTER OF INTENT", MILLS[1], f"2026-08-{10 + k}", 1000.0, 150.0)
    line("441", "BF", _code("Piece Dyed", 205), "BF ORDER", MILLS[2], "2026-09-10", 300.0, 155.0)
    return rows


def po_xlsx(rows=None):
    """The made-up purchase-order export, as an .xlsx in SAP's shape."""
    import pandas as pd
    buf = io.BytesIO()
    pd.DataFrame(rows if rows is not None else po_rows(), columns=PO_COLUMNS).to_excel(buf, index=False)
    return buf.getvalue()


# ------------------------------------------------------------------ part F2: a mill's own price sheet (GP, 3 Dec 2026)
# The same 41 columns as the mill price sheet GP showed (mill_sheet.COLUMNS, heading 19 the mill's reference column), every
# value invented. The mill, its reference column and its per-end and per-pick figures are the made-up rate master's
# (Mill_Sheet_Terms, tools/make_up_masters.py): Rs 0.70 an end, Rs 1.05 a pick up to 90 picks, Rs 1.15 above.
# Rows: a plain one (its status and comments filled in), a mixed warp "40+2/80 (98/2)", one whose sums do not add up and
# whose EPI upcharge uses another rate an end, one whose warp cannot be read as a count, and one priced at a small lot.
MILL_SHEET_MILL = "MU Arc"          # the column MILL_SHEET_REF names the mill (mill_sheet.terms_for), as on GP's sheet
MILL_SHEET_REF = "MU Arc Ref"
PER_END, PER_PICK, PER_PICK_ABOVE_90 = 0.70, 1.05, 1.15


def _ms_row(code, warp, epi, ppi, std_epi, std_ppi, base, per_end=PER_END, per_pick=None, price=None, qty=3000, small=0.0, disc=0.0,
            status="", quality="", comment="", weft="40", width=58):
    per_pick = (PER_PICK_ABOVE_90 if ppi > 90 else PER_PICK) if per_pick is None else per_pick       # the card's rate for its picks
    d_e, d_p = epi - std_epi, ppi - std_ppi
    e_u, p_u = round(d_e * per_end, 2), round(d_p * per_pick, 2)
    built = round(base + e_u + p_u, 2)
    price = built if price is None else price
    total = round(price + small - disc, 2)
    return {"Brand": "MU Shirts", "Fab Code": code, "YD/NYD": "YD", "Material Type": "100% Cotton", "Warp": warp, "Weft": weft,
            "EPI": epi, "PPI": ppi, "Variety": "YDS", "Weave": "2/1 RHT", "F.W.": width, "Finish": "Normal", "Sort": "S-" + code[-3:],
            "Shaft": 4, "Quality comment": quality or None, "Sales order No": "SO-" + code[-3:], "Order Issue Date": "2026-11-20",
            "Status": status or None, MILL_SHEET_REF: "MU/" + code[-3:], "Total order qnty": qty, "Del Date": "2027-01-15",
            "Rahul's comment": comment or None, "Base Price": base, "Std EPI": std_epi, "Std PPI": std_ppi, "Actual EPI": epi,
            "Actual PPI": ppi, "Diff EPI": d_e, "Diff PPI": d_p, "EPI Upch": e_u, "PPI Upch": p_u, "Finish Upch": 0, "Dobby Upch": 0,
            "Upcharge/Print/Mcount": 0, "Double beam": 0, "Price": price, "Upcharge for less qnty": small, "Discoun>2000 mts": disc,
            "Total price with qnty disc/upcharge": total, "Ex mill price": total, "C2FO @2.84%": round(total * 1.0284, 2)}


def mill_sheet_rows():
    """Five made-up rows of a mill's price sheet, in its 41 columns."""
    return [_ms_row("MUAR001", "40", 132, 92, 120, 84, 150.0, status="Approved", quality="Slight shade variation on lot 2",
                    comment="Plz confirm hand feel before bulk"),
            _ms_row("MUAR002", "40+2/80 (98/2)", 128, 88, 120, 84, 160.0),
            _ms_row("MUAR003", "40", 140, 90, 120, 84, 150.0, per_end=0.5, price=175.0),      # 0.50 an end, and a price not built up
            _ms_row("MUAR004", "40x40", 132, 92, 120, 84, 150.0),                               # a warp no count reads
            _ms_row("MUAR005", "40", 124, 86, 120, 84, 150.0, qty=600, small=6.0, status="Sample approved")]


def mill_sheet_columns():
    """The 41 headings as the made-up mill writes them: heading 19 its reference column."""
    import mill_sheet
    return [MILL_SHEET_REF if c == mill_sheet.REF_SLOT else c for c in mill_sheet.COLUMNS]


def mill_sheet_xlsx(rows=None):
    """The made-up mill price sheet as an .xlsx, its columns in the mill's order."""
    import pandas as pd
    buf = io.BytesIO()
    pd.DataFrame(rows if rows is not None else mill_sheet_rows(), columns=mill_sheet_columns()).to_excel(buf, index=False)
    return buf.getvalue()


def own_layout_xlsx():
    """A made-up quote sheet in a mill's own layout (not the 41 columns): GP's synonyms for the headings (Article, Ends,
    Picks, Rate, Qty, Finished width, Del Date), a status and a comment, and a column no field takes (Shade card)."""
    import pandas as pd
    rows = [{"Article": "MUOWN01", "Warp": "40", "Weft": "40", "Ends": 132, "Picks": 92, "Finished width": 58, "Weave": "2/1 RHT",
             "YD/NYD": "YD", "Rate": 182.5, "Qty": 2500, "Del Date": "2027-02-01", "Status": "Offered", "Remark": "Kindly revert today itself",
             "Shade card": "SC-7"},
            {"Article": "MUOWN02", "Warp": "2/80", "Weft": "40", "Ends": 144, "Picks": 80, "Finished width": 58, "Weave": "Plain",
             "YD/NYD": "YD", "Rate": 205.0, "Qty": 1800, "Del Date": "2027-02-10", "Status": "Offered", "Remark": "",
             "Shade card": "SC-9"}]
    buf = io.BytesIO()
    pd.DataFrame(rows).to_excel(buf, index=False)
    return buf.getvalue()
