"""Made-up test data for the checks (part F1, 1 Dec 2026: the checks no longer read GP's files: the first test's 1,696
fabrics, the 3-month purchase file and the PLM extract were retired from the repository). Every code, mill, price and
date here is invented; nothing is taken from GP's data. Deterministic: the same files every run.

    library_csv()      a PLM fabric code list in the Fab library's 26 columns (rules/fab_library.py COLUMNS), as a .csv
    po_xlsx()          a purchase-order export in SAP's shape (the columns rules/purchases.py reads), as an .xlsx

The purchases (GP's series of 1 Dec 2026): bulk orders (331...), samples (321...), returns to the supplier (930...), and
rows of series that are not kept (530 stock transfers, 371 letters of intent, 441) which an upload skips and counts.
Seven fabric types (route and weave group) with 24 fabrics each, so the fit by fabric type has its categories (20 or more
fabrics each), and the special codes below for the rules the checks test."""
import csv
import io
import random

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
# finer cloth dearer by the factor in CONSTRUCTIONS). Made up, chosen so most fabrics land within 10% of should-cost
TYPES = [("Yarn Dyed", "Plain", 177), ("Yarn Dyed", "Twill", 168), ("Yarn Dyed", "Oxford", 177), ("Yarn Dyed", "Dobby", 181),
         ("Piece Dyed", "Plain", 173), ("Piece Dyed", "Twill", 152), ("Piece Dyed", "Satin", 156)]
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
               (_spec(CHAMBRAY, "Yarn Dyed", "Plain", "40", "40", 132, 84, pattern="Yarn Dyed Chambray"), 175),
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
        line("930", "RK", code, "RETURN TO SUPPLIER", MILLS[0], f"2026-0{3 + k}-20", 200.0, 150.0)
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
