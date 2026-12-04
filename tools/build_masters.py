"""Creates data/Rate_Master.xlsx with starting values, when there is none.

Run once (python tools/build_masters.py). It will NOT overwrite an existing rate master unless run with --force, so
rates edited in the app are safe. Never run it with --force on GP's rate master (PROGRESS.md, rule 2).

Since 4 Dec 2026 (GP, "Repo clean-up") the starting values are the made-up rate master of tools/make_up_masters.py: the
repository carries no real rate. The app calls build() only when data/Rate_Master.xlsx is missing altogether
(masters._build_starting_master).

Basis column meaning (as in the rate master):
  V1 workbook  = a starting figure of the costing workbook's shape (made up here)
  Placeholder  = a starting guess with no data behind it; replace after mill cost sheets or calibration
  Not set      = left at zero on purpose until there is data
"""
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))      # the project folder (this script is in tools/)
sys.path.insert(0, HERE)      # the app's modules are one folder up
sys.path.insert(0, os.path.join(HERE, "tools"))
OUT = os.path.join(HERE, "data", "Rate_Master.xlsx")


def build(force=False):
    if os.path.exists(OUT) and not force:
        print("Rate master already exists, left untouched:", OUT)
        return OUT
    import make_up_masters
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "wb") as f:
        f.write(make_up_masters.workbook_bytes(make_up_masters.rate_master()))
    print("Created", OUT, "(made-up starting values)")
    return OUT


if __name__ == "__main__":
    if {"-h", "--help"} & set(sys.argv[1:]):
        sys.exit(print(__doc__))
    build(force="--force" in sys.argv)
