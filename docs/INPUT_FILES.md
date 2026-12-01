# Input files

Scripts look for these in `inputs/` (see `paths.py`). Since 1 Dec 2026 the repository keeps only the files the app or the
checks read (GP's clean-up, blocks step 3); the others were deleted from the repository and stay in its git history
(`git log --all -- "<path>"`, then `git show <commit>:"<path>" > file`).

## Kept, because the app or the checks read them

| File | What it is | Read by |
|---|---|---|
| `inputs/Fabric _ 3Months_4746.xlsx` | SAP purchase order export, 1 Aug–23 Nov 2026, 32,322 lines | The app (`rules/purchases.py`: "Load the shipped file", Right cost before any purchase file is loaded; `rules/dated.py`: the orders' months), `pilot.py`, `tools/plm_extract.py`, `tools/calibrate.py`; check_server |
| `inputs/Yarn_Inteliigence_Master.xlsx` | Sourcing platform's yarn and cotton price file | The app (`rules/dated.py`, the assistant: the market history offered as dated yarn rates), `tools/build_masters.py` (Shankar-6 cotton history) |
| `inputs/public_sources/` | Saved copies of the public price sources (World Bank, WPI, Textile Commissioner, CAI), 29 Nov 2026 | The app (`yarn_sources.py`, when a server cannot reach a source); check_server |
| `data/Rate_Master.xlsx` | The seed rate master | A fresh database's first rate version; the offline scripts; check_engine |
| `data/plm_specs_for_po.csv` | Specs for the 19,669 purchase-order codes, from the PLM list | The app (the Fab library's source until a list is uploaded; `pilot.py`); check_browser |
| `pilot/Pilot_Results.xlsx` | The pilot's 1,696 costed fabrics | The app (Right cost's purchase-order rows, Pilot results, the Dashboard); check_server |
| `pilot/Proposed_Rate_Changes.xlsx` | The calibration draft (never applied) | The app (Pilot results) |

## Deleted on 1 Dec 2026 (nothing read them; in git history)

| File | What it was |
|---|---|
| `inputs/Should be Cost V1 23rd Nov.xlsx` | The costing workbook the method comes from; its values are copied into `tools/build_masters.py` and `check_engine.py` |
| `inputs/Should be costing-11th Nov.xlsb` | Earlier version of the same workbook |
| `inputs/Fabric Costing_Final.xlsx` | Older prototype with placeholder prices |
| `inputs/SIS ICHALKARANJI 21.11.2026.pdf` | Yarn price circular, 15 pages, partly scanned (its rates are in the rate master) |
| `data/Rate_Master before ... .xlsx` (4) | Dated copies saved before the calibration, the rate card, the blend yarns and the mill sheet terms (the live database keeps every rate version) |
| `data/plm_value_counts.xlsx` | How often each blend, weave, finish, dye method and count occurs across all PLM codes (`tools/plm_extract.py` writes it; `tools/refresh_groups.py` reads it) |
| `pilot/Held_Back_Splits.xlsx` | The held-back test by construction and month (`tools/calibrate_splits.py` writes it; [HELD_BACK_SPLITS.md](HELD_BACK_SPLITS.md) has its findings) |
| `templates/Should_Cost_Upload_Template.xlsx` | The bulk upload template (the app makes it afresh: `/api/template`) |
| `docs/screens/*.png` | Six screenshots from 25 Nov 2026 |

The two public certificates check_server reads moved to `checks/fixtures/`.

## Too large for a repository (GitHub rejects files over 100 MB; these also expand to 300–780 MB when read)

| File | Size | What it is | Read by |
|---|---|---|---|
| `PLM FABRIC CODE LIST20261123-150404-815777.xls` | 81 MB | PLM fabric list, 418,877 codes, 44 columns. An `.xlsx` despite the name. | `tools/plm_extract.py` (the live app has it in its Fab library) |
| `Master Data- Pending to WFX New.xlsx` | 57 MB | PLM master data; only `BlendsMapping` and `FabricDropDown` are used | `tools/refresh_groups.py` |

Their useful content is already extracted: `data/plm_specs_for_po.csv`, and `data/Rate_Master.xlsx` sheets
`Content_Groups` and `Weaves`. To rerun the extraction, put both files in `inputs/` or point the environment variable
`SHOULD_COST_INPUTS` at their folder. Always stream them; never load them whole.

## Not copied

- `ABLBL SOURCING ZIP/` (the sourcing platform app and its vendor master). The first pilot used its
  vendor master for specs; PLM replaced it.
- `ablbl sourcing ppt 2.pptx`, `Textile Costing Guide_ Yarn, Fabric & Garment.mhtml`: background reading.

## Confidentiality

The purchase order file, the PLM extract and the pilot results hold prices paid, supplier names and fabric
specifications. Keep the repository private. Taking them out of GitHub too needs a decision from GP (PROGRESS.md, "Open
decisions"): the live app could read them from its database, but the checks use them as their test data.
