"""Brings the PLM master data's lists into the rate master without touching any rate.

Reads 'Master Data- Pending to WFX New.xlsx' (BlendsMapping, FabricDropDown) and
data/plm_value_counts.xlsx, then:
  * adds the sheet Content_Groups: every blend spelling folded into a short list of groups
  * adds any PLM weave type missing from the Weaves sheet, with its weave group
Existing rows and all rates are left as they are.   Run: python tools/refresh_groups.py
"""
import os
import sys

import pandas as pd
from openpyxl import load_workbook

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))      # the app's modules are one folder up

import grouping
import masters
import paths

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))      # the project folder (this script is in tools/)
MASTER_DATA = paths.find("Master Data- Pending to WFX New.xlsx")
PLM_COUNTS = os.path.join(HERE, "data", "plm_value_counts.xlsx")
COSTED_NOW = {"100% cotton"}


def main():
    at, m = masters.load_at()          # the version read: the save below is refused if anyone saved since
    m = dict(m)
    wb = load_workbook(open(MASTER_DATA, "rb"), read_only=True)
    blends = {str(r[4]).strip() for n, r in enumerate(wb["BlendsMapping"].iter_rows(values_only=True)) if n and r[4]}
    rows = [r for r in wb["FabricDropDown"].iter_rows(values_only=True)]
    wcol = rows[0].index("Weave Type")
    plm_weaves = {str(r[wcol]).strip() for r in rows[1:] if r[wcol]}

    plm_blend = pd.read_excel(PLM_COUNTS, sheet_name="blend_name").dropna(subset=["Value"])
    plm_blend["Group"] = plm_blend["Value"].map(grouping.blend_group)
    # the purchase orders' codes by content group: as the rate master last recorded them (the PLM extract for the purchase
    # orders, data/plm_specs_for_po.csv, was retired on 1 Dec 2026; the Fab library holds the PLM list now)
    prev = m.get("Content_Groups")
    po_counts = (prev.set_index("Content group")["Fabric codes in purchase orders"] if prev is not None
                 and "Fabric codes in purchase orders" in prev.columns else pd.Series(dtype=int))

    md = pd.Series([grouping.blend_group(b) for b in blends]).value_counts()
    stretch = pd.Series([grouping.blend_group(b) for b in blends if grouping.has_stretch(b)]).value_counts()
    cg = pd.DataFrame({"Blend spellings in master data": md,
                       "...of which with stretch": stretch,
                       "PLM fabric codes": plm_blend.groupby("Group")["Rows"].sum(),
                       "Fabric codes in purchase orders": po_counts}).fillna(0).astype(int)
    cg = cg.sort_values("Fabric codes in purchase orders", ascending=False).rename_axis("Content group").reset_index()
    cg["Costed in this version"] = cg["Content group"].map(lambda g: "Yes" if g in COSTED_NOW else "Not yet")
    m["Content_Groups"] = cg

    wv = m["Weaves"]
    have = set(wv["Weave"])
    plm_w = pd.read_excel(PLM_COUNTS, sheet_name="weavetype_name").dropna(subset=["Value"])
    plm_weaves |= {str(v).strip() for v in plm_w["Value"]}
    add, skipped = [], []
    for w in sorted(plm_weaves - have):
        g = grouping.weave_group(w)
        (add if g else skipped).append((w, g))
    if add:
        m["Weaves"] = pd.concat([wv, pd.DataFrame(add, columns=["Weave", "Weave group"])], ignore_index=True)
    from rules import rates
    rates.save_masters(m, reason="Content groups and weaves refreshed (tools/refresh_groups.py)", base=at)
    print(cg.to_string(index=False))
    print(f"Weaves: {len(have)} before, {len(add)} added. Not woven or not recognised, left out:",
          [w for w, _ in skipped])


if __name__ == "__main__":
    if {"-h", "--help"} & set(sys.argv[1:]):
        sys.exit(print(__doc__))
    main()
